"""E1: v2 testbed topology vs the v1 prototype (structure + route diversity)."""
import matplotlib.pyplot as plt

from config import RESULTS_DIR, FIGURES_DIR
from src.layout import build_topology, build_v1_topology, topology_stats, path_diversity
from experiments.common import write_csv
from experiments.plotting import style, save, TEXT2

SLACKS = [1.0001, 1.1, 1.2]


def draw(ax, g, title):
    pos = {n: g.nodes[n]["pos"] for n in g.nodes}
    for u, v in g.edges:
        (x1, y1), (x2, y2) = pos[u], pos[v]
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#b5b5b5", lw=0.8, mutation_scale=6))
    ports = g.graph["ports"]
    forks = [n for n in g.nodes if g.out_degree(n) > 1]
    ax.scatter([pos[n][0] for n in forks], [pos[n][1] for n in forks], s=14, c="#f47230",
               label=f"fork / decision point ({len(forks)})", zorder=3)
    ax.scatter([pos[n][0] for n in ports], [pos[n][1] for n in ports], s=18, c="#00b894",
               marker="s", label=f"load port ({len(ports)})", zorder=3)
    ax.set_title(title)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=9)


def main():
    style()
    rows = []
    gs = {"v1 (first prototype)": build_v1_topology(), "v2 (this work)": build_topology()}
    for name, g in gs.items():
        s = topology_stats(g)
        s["name"] = name
        for sl in SLACKS:
            s[f"routes_within_{round((sl - 1) * 100)}pct"] = round(path_diversity(g, 150, sl), 2)
        rows.append(s)
        print(s)
    write_csv(RESULTS_DIR / "e1_topology.csv", rows)

    fig, axes = plt.subplots(1, 2, figsize=(15, 6.5), gridspec_kw={"width_ratios": [1, 1.7]})
    for ax, (name, g) in zip(axes, gs.items()):
        draw(ax, g, f"{name}: {g.number_of_nodes()} cells, {g.number_of_edges()} one-way edges")
    save(fig, FIGURES_DIR / "e1_topologies")

    # diversity bar chart
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    labels = ["equal-length", "within +10%", "within +20%"]
    w = 0.38
    for j, (row, col) in enumerate(zip(rows, ["#8a8a8a", "#257de0"])):
        vals = [row[f"routes_within_{round((sl - 1) * 100)}pct"] for sl in SLACKS]
        xs = [i + (j - 0.5) * w for i in range(3)]
        ax.bar(xs, vals, width=w - 0.03, color=col, label=row["name"])
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.15, f"{v:.1f}", ha="center", fontsize=9, color=TEXT2)
    ax.set_xticks(range(3), labels)
    ax.set_ylabel("distinct routes per port pair")
    ax.set_title("Route redundancy between load ports")
    ax.legend()
    save(fig, FIGURES_DIR / "e1_route_diversity")


if __name__ == "__main__":
    main()

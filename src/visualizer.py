"""
Live / recorded visualisation of one or more environments side by side.

Track segments are coloured by the live congestion signal (EMA of blocked
vehicles, one sequential hue light -> dark); vehicles are dots (filled = carrying
a FOUP); an obstacle (stalled vehicle) is a black cross. No simulation logic here.

    python -m src.visualizer            # records results/figures/demo_fault.gif
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap

CONG = LinearSegmentedColormap.from_list("cong", ["#e6e6e6", "#f4a582", "#d6604d", "#67001f"])


class FabVisualizer:
    def __init__(self, envs, titles, steps_per_frame=2):
        self.envs, self.titles, self.spf = envs, titles, steps_per_frame
        n = len(envs)
        self.fig, axes = plt.subplots(1, n, figsize=(7.5 * n, 6.2))
        self.axes = np.atleast_1d(axes)
        self.art = []
        for ax, env, title in zip(self.axes, envs, titles):
            g = env.g
            segs = [(g.nodes[u]["pos"], g.nodes[v]["pos"]) for u, v in g.edges]
            dst = np.array([env.idx[v] for _, v in g.edges])
            lc = LineCollection(segs, cmap=CONG, linewidths=3, capstyle="round")
            lc.set_clim(0, 0.5)
            lc.set_array(np.zeros(len(segs)))
            ax.add_collection(lc)
            ports = np.array(g.graph["ports"])
            ax.scatter(ports[:, 0], ports[:, 1], s=16, marker="s", c="#00b894", zorder=2)
            veh = ax.scatter([], [], s=34, zorder=4, edgecolors="#1a5aa6", linewidths=1.2)
            obs = ax.scatter([], [], s=140, marker="X", c="#191919", zorder=5)
            txt = ax.text(0.01, -0.06, "", transform=ax.transAxes, fontsize=10, color="#666666")
            ax.set_title(title)
            ax.set_aspect("equal")
            ax.autoscale_view()
            ax.axis("off")
            self.art.append((lc, dst, veh, obs, txt))
        self.fig.tight_layout()

    def update(self, _frame):
        out = []
        for env, (lc, dst, veh, obs, txt) in zip(self.envs, self.art):
            for _ in range(self.spf):
                env.step()
            lc.set_array(env.ema[dst])
            xy = np.array([o.node for o in env.ohts.values()], dtype=float)
            loaded = np.array([o.state in ("TO_DROPOFF", "UNLOADING") for o in env.ohts.values()])
            veh.set_offsets(xy)
            veh.set_facecolors(np.where(loaded[:, None], np.array([[0.145, 0.49, 0.878, 1]]),
                                        np.array([[1, 1, 1, 1]])))
            obs.set_offsets(np.array(list(env.obstacles), dtype=float).reshape(-1, 2))
            m = env.get_metrics()
            txt.set_text(f"tick {env.tick}   deliveries {m['throughput']}   "
                         f"blocked vehicle-ticks {m['blocked_ticks']}")
            out += [lc, veh, obs, txt]
        return out

    def record(self, path, frames=200, fps=15):
        anim = FuncAnimation(self.fig, self.update, frames=frames, blit=False)
        anim.save(path, writer=PillowWriter(fps=fps))
        plt.close(self.fig)

    def snapshot(self, path):
        self.update(0)
        self.fig.savefig(path, dpi=160, bbox_inches="tight")


if __name__ == "__main__":
    from config import FIGURES_DIR, SimConfig
    from experiments.common import graph, make_router
    from experiments.e4_fault_scenario import FAULT_CELL, FAULT_START, FAULT_LEN

    from src.fab_env import FabEnvironment
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    names = ["Static A*", "Joint-QiEA"]

    def make_envs(run_to):
        out = []
        for name in names:
            e = FabEnvironment(graph(), make_router(name), SimConfig(num_ohts=60, seed=1))
            e.schedule(FAULT_START, "block", FAULT_CELL, FAULT_LEN)
            e.run(run_to)
            out.append(e)
        return out

    viz = FabVisualizer(make_envs(FAULT_START - 40),
                        [f"{n}  (60 OHTs, stalled vehicle on spine)" for n in names])
    viz.record(FIGURES_DIR / "demo_fault.gif", frames=170, fps=15)
    # still frame from the middle of the fault, for slides / thesis
    FabVisualizer(make_envs(FAULT_START + 200), names, steps_per_frame=1).snapshot(
        FIGURES_DIR / "demo_fault_frame.png")
    print("saved", FIGURES_DIR / "demo_fault.gif")

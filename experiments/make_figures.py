"""Build every figure + summary table used in the slides / thesis from results/*.csv."""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import wilcoxon

from config import RESULTS_DIR, FIGURES_DIR
from experiments.common import mean_ci, write_csv, N_VALUES
from experiments.plotting import style, save, COLORS, ABLATION, TEXT2

MAIN = ["QiEA (pop 10)", "GA (pop 10)", "GA (pop 50)", "GA (pop 100)", "Random search"]
ABL = ["A0 vanilla QiEA", "A1 +warm start", "A2 +adaptive dtheta", "A3 +copula (full)", "A4 +re-superpose"]
ROUTERS = ["Static A*", "Dynamic A*", "Joint-GA", "Joint-QiEA"]


def _line_ci(ax, df, xcol, ycol, group, order, colors, label_last=True):
    for g in order:
        d = df[df[group] == g]
        xs, ms, hs = [], [], []
        for x, dd in d.groupby(xcol):
            m, h = mean_ci(dd[ycol])
            xs.append(x); ms.append(m); hs.append(h)
        xs, ms, hs = map(np.array, (xs, ms, hs))
        ax.plot(xs, ms, marker="o", ms=5, color=colors[g], label=g)
        ax.fill_between(xs, ms - hs, ms + hs, color=colors[g], alpha=0.15, lw=0)


def e2():
    df = pd.read_csv(RESULTS_DIR / "e2_optimizers.csv")
    curves = np.load(RESULTS_DIR / "e2_curves.npy", allow_pickle=True)
    # --- statistics: QiEA vs GA(pop 10), paired over (snapshot, seed)
    stats = []
    for n in N_VALUES:
        for budget_col in ("improvement_at_300", "improvement_pct"):
            a = df[(df.N == n) & (df.optimizer == "QiEA (pop 10)")].sort_values(["snapshot", "seed"])[budget_col].values
            b = df[(df.N == n) & (df.optimizer == "GA (pop 10)")].sort_values(["snapshot", "seed"])[budget_col].values
            diff = a - b
            p = wilcoxon(a, b).pvalue if np.any(diff != 0) else 1.0
            stats.append(dict(N=n, budget="300 evals" if budget_col.endswith("300") else "2000 evals",
                              qiea_mean=a.mean(), ga10_mean=b.mean(), qiea_wins=int((diff > 0).sum()),
                              ga_wins=int((diff < 0).sum()), ties=int((diff == 0).sum()), wilcoxon_p=p))
    write_csv(RESULTS_DIR / "e2_stats.csv", stats)
    summ = (df.groupby(["N", "optimizer"])[["improvement_at_300", "improvement_pct",
                                            "conflict_reduction_pct", "seconds"]]
            .mean().round(2).reset_index())
    summ.to_csv(RESULTS_DIR / "e2_summary.csv", index=False)

    # F2a: improvement at the closed-loop budget vs N
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, col, title in zip(axes, ["improvement_at_300", "improvement_pct"],
                              ["Budget 300 evaluations (closed-loop setting)", "Budget 2000 evaluations"]):
        _line_ci(ax, df[df.optimizer.isin(MAIN)], "N", col, "optimizer", MAIN, COLORS)
        ax.set_title(title)
        ax.set_xlabel("number of OHTs")
        ax.set_xticks(N_VALUES)
    axes[0].set_ylabel("joint cost reduction vs\nuncoordinated A* assignment (%)")
    axes[1].legend(loc="upper left")
    save(fig, FIGURES_DIR / "e2_improvement_vs_N")

    # F2b/c: convergence + diversity at N = 80 and 100
    grid = np.arange(0, 2001, 50)
    for n in (80, 100):
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
        for name in MAIN:
            cs = np.array([c["curve"] for c in curves if c["N"] == n and c["optimizer"] == name])
            m = cs.mean(0)
            h = 1.96 * cs.std(0, ddof=1) / np.sqrt(len(cs))
            axes[0].plot(grid, m, color=COLORS[name], label=name)
            axes[0].fill_between(grid, m - h, m + h, color=COLORS[name], alpha=0.15, lw=0)
        axes[0].axvline(300, color=TEXT2, lw=1, ls="--")
        axes[0].text(310, axes[0].get_ylim()[0] + 0.05, "closed-loop budget", color=TEXT2, fontsize=9)
        axes[0].set_xlabel("fitness evaluations")
        axes[0].set_ylabel("cost reduction (%)")
        axes[0].set_title(f"Convergence, N = {n} OHTs (mean, 95% CI)")
        axes[0].legend(loc="center right")
        for name, pop in [("QiEA (pop 10)", 10), ("GA (pop 10)", 10), ("GA (pop 50)", 50), ("GA (pop 100)", 100)]:
            es = [c["entropy"] for c in curves if c["N"] == n and c["optimizer"] == name]
            L = min(len(e) for e in es)
            e = np.array([x[:L] for x in es]).mean(0)
            axes[1].plot(1 + pop * np.arange(L), e, color=COLORS[name], label=name)
        axes[1].set_xlabel("fitness evaluations")
        axes[1].set_ylabel("normalised population entropy")
        axes[1].set_title("Diversity: Q-bit vs allele entropy")
        axes[1].set_ylim(0, 1.02)
        axes[1].legend(loc="upper right")
        save(fig, FIGURES_DIR / f"e2_convergence_N{n}")

    # F2d: ablation ladder
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, col, title in zip(axes, ["improvement_at_300", "improvement_pct"], ["300 evaluations", "2000 evaluations"]):
        ns = [60, 80, 100]
        w = 0.16
        for j, name in enumerate(ABL):
            vals, errs = [], []
            for n in ns:
                m, h = mean_ci(df[(df.N == n) & (df.optimizer == name)][col])
                vals.append(m); errs.append(h)
            xs = np.arange(len(ns)) + (j - 2) * w
            ax.bar(xs, vals, width=w - 0.02, color=ABLATION[j], label=name, yerr=errs,
                   error_kw=dict(ecolor=TEXT2, lw=1, capsize=2))
        ax.set_xticks(range(len(ns)), [f"N = {n}" for n in ns])
        ax.set_title(f"QiEA ablation, {title}")
    axes[0].set_ylabel("cost reduction (%)")
    axes[1].legend(loc="upper left", fontsize=9)
    save(fig, FIGURES_DIR / "e2_ablation")

    # F2e: conflict reduction
    fig, ax = plt.subplots(figsize=(6.5, 4))
    _line_ci(ax, df[df.optimizer.isin(MAIN[:2] + ["Random search"])], "N", "conflict_reduction_pct",
             "optimizer", ["QiEA (pop 10)", "GA (pop 10)", "Random search"], COLORS)
    ax.set_xlabel("number of OHTs"); ax.set_xticks(N_VALUES)
    ax.set_ylabel("predicted conflicts removed (%)")
    ax.set_title("Space-time conflicts resolved (2000 evals)")
    ax.legend()
    save(fig, FIGURES_DIR / "e2_conflicts")
    print(pd.DataFrame(stats).round(4).to_string())


def e3():
    p = RESULTS_DIR / "e3_closed_loop.csv"
    if not p.exists():
        return
    df = pd.read_csv(p)
    metrics = [("throughput", "deliveries in 1500 ticks"), ("blocked_ticks", "blocked vehicle-ticks"),
               ("stops", "stop-start events (energy/jerk)"), ("turns", "90° turns (vibration)")]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.4))
    for ax, (col, lab) in zip(axes.ravel(), metrics):
        _line_ci(ax, df, "N", col, "router", ROUTERS, COLORS)
        ax.set_title(lab); ax.set_xlabel("number of OHTs"); ax.set_xticks(N_VALUES)
    axes[0, 0].legend()
    fig.tight_layout(h_pad=2.0)
    save(fig, FIGURES_DIR / "e3_closed_loop")
    # relative to Static A*
    rows = []
    base = df[df.router == "Static A*"].set_index(["N", "seed"])
    for r in ROUTERS[1:]:
        d = df[df.router == r].set_index(["N", "seed"])
        for n in N_VALUES:
            row = dict(router=r, N=n)
            for col, _ in metrics:
                rel = 100 * (d.loc[n][col] - base.loc[n][col]) / base.loc[n][col]
                m, h = mean_ci(rel)
                row[f"{col}_vs_static_pct"] = round(m, 2)
                row[f"{col}_ci"] = round(h, 2)
            row["planner_ms_per_tick"] = round(d.loc[n]["planner_ms_per_tick"].mean(), 2)
            rows.append(row)
    write_csv(RESULTS_DIR / "e3_relative.csv", rows)
    summ = df.groupby(["N", "router"])[[m for m, _ in metrics] + ["mean_service_time", "planner_ms_per_tick"]].mean().round(1)
    summ.to_csv(RESULTS_DIR / "e3_summary.csv")
    print(pd.DataFrame(rows).to_string())


def e4():
    p = RESULTS_DIR / "e4_fault.csv"
    if not p.exists():
        return
    from experiments.e4_fault_scenario import FAULT_START, FAULT_LEN
    df = pd.read_csv(p)
    series, _ = np.load(RESULTS_DIR / "e4_series.npy", allow_pickle=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    ax.axvspan(FAULT_START, FAULT_START + FAULT_LEN, color="#e6e6e6", lw=0)
    ax.text(FAULT_START + 8, 0.97, "stalled vehicle on spine", transform=ax.get_xaxis_transform(),
            color=TEXT2, fontsize=9, va="top")
    for r in ROUTERS:
        arr = np.array([[b for _, b, _ in series[(r, s)]] for s in range(5)])
        t = [x for x, _, _ in series[(r, 0)]]
        ax.plot(t, arr.mean(0), color=COLORS[r], label=r)
    ax.set_xlabel("tick"); ax.set_ylabel("blocked vehicle-ticks per 25 ticks")
    ax.set_title("Congestion through the fault (N = 60, mean of 5 seeds)")
    ax.legend(loc="upper right")
    ax = axes[1]
    for i, r in enumerate(ROUTERS):
        m, h = mean_ci(df[df.router == r]["throughput"])
        ax.bar(i, m, yerr=h, color=COLORS[r], width=0.7, error_kw=dict(ecolor=TEXT2, capsize=3))
        ax.text(i, m + h + 8, f"{m:.0f}", ha="center", color=TEXT2, fontsize=10)
    ax.set_xticks(range(4), [r.replace(" ", "\n").replace("-", "-\n") for r in ROUTERS])
    ax.set_title("Deliveries in 1200 ticks")
    save(fig, FIGURES_DIR / "e4_fault")
    summ = df.groupby("router")[["throughput", "blocked_ticks", "stops", "service_time_during_fault",
                                 "stall_events"]].agg(["mean", "std"]).round(1)
    summ.to_csv(RESULTS_DIR / "e4_summary.csv")
    print(summ.to_string())


if __name__ == "__main__":
    style()
    e2()
    e3()
    e4()

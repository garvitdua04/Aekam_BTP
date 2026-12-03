"""
E2: optimiser benchmark on frozen joint-routing problems (the core QiEA result).

For each fleet size N, 5 independent simulator snapshots are frozen and every
optimiser gets the same fitness-evaluation budget, 5 random seeds each.
Reported:
  * improvement (%) of the joint cost over the uncoordinated assignment
    (every vehicle on its individually best route = the A*-style incumbent);
  * predicted space-time conflicts of the returned assignment;
  * convergence curves and population-entropy (diversity) curves;
  * wall-clock time per optimisation.
"""
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from config import RESULTS_DIR
from experiments.common import (N_VALUES, WORKERS, snapshot, optimizers, write_csv,
                                save_config)

BUDGET = 2000
SNAPSHOTS = 5
OPT_SEEDS = 5
GRID = np.arange(0, BUDGET + 1, 50)


def _curve_on_grid(curve, c0):
    ev = np.array([e for e, _ in curve])
    cs = np.array([c for _, c in curve])
    out = []
    for g in GRID:
        m = ev <= max(g, ev[0])
        out.append(100 * (c0 - cs[m][-1]) / c0)
    return out


def task(args):
    n, snap = args
    env, prob = snapshot(n, seed=1000 + snap)
    zero = np.zeros((1, prob.N), dtype=np.int64)
    c0, f0 = prob.evaluate(zero)
    c0, f0 = float(c0[0]), float(f0[0])
    rows, curves = [], []
    for name, opt in optimizers().items():
        for s in range(OPT_SEEDS):
            prob.evals = 0
            t0 = time.perf_counter()
            r = opt.optimize(prob, BUDGET, np.random.default_rng(s))
            dt = time.perf_counter() - t0
            curve = _curve_on_grid(r["curve"], c0)
            rows.append(dict(N=n, snapshot=snap, seed=s, optimizer=name, vehicles=prob.N,
                             cost0=c0, conflicts0=f0, cost=r["best_cost"],
                             conflicts=r["best_conf"],
                             improvement_pct=100 * (c0 - r["best_cost"]) / c0,
                             improvement_at_300=curve[int(300 / 50)],
                             conflict_reduction_pct=100 * (f0 - r["best_conf"]) / max(f0, 1),
                             evals=prob.evals, seconds=dt))
            curves.append(dict(N=n, snapshot=snap, seed=s, optimizer=name, curve=curve,
                               entropy=r["entropy"]))
    return rows, curves


def main():
    save_config("e2")
    jobs = [(n, s) for n in N_VALUES for s in range(SNAPSHOTS)]
    rows, curves = [], []
    t0 = time.time()
    with ProcessPoolExecutor(WORKERS) as ex:
        for r, c in ex.map(task, jobs):
            rows += r
            curves += c
            print(f"  done N={r[0]['N']} snap={r[0]['snapshot']}  ({time.time() - t0:.0f}s)", flush=True)
    write_csv(RESULTS_DIR / "e2_optimizers.csv", rows)
    np.save(RESULTS_DIR / "e2_curves.npy", np.array(curves, dtype=object), allow_pickle=True)
    import pandas as pd
    df = pd.DataFrame(rows)
    print(df.groupby(["N", "optimizer"])[["improvement_pct", "improvement_at_300",
                                          "conflict_reduction_pct", "seconds"]].mean().round(2).to_string())


if __name__ == "__main__":
    main()

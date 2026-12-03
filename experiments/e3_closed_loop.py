"""
E3: closed-loop simulation, all routers, fleet size 10..100 (preliminary, 5 seeds).

Every run uses the same topology, job stream (seeded) and dispatch policy;
only the router differs.
"""
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from config import RESULTS_DIR, SimConfig
from experiments.common import (N_VALUES, WORKERS, ROUTERS, graph, make_router,
                                write_csv, save_config)
from src.fab_env import FabEnvironment

TICKS = 1500
SEEDS = 5


def task(args):
    name, n, seed = args
    router = make_router(name, seed=seed)
    env = FabEnvironment(graph(), router, SimConfig(num_ohts=n, seed=seed))
    t0 = time.perf_counter()
    m = env.run(TICKS)
    m.update(router=name, N=n, seed=seed, wall_s=time.perf_counter() - t0)
    log = getattr(router, "log", None)
    if log:
        m["epoch_improvement_pct"] = 100 * float(np.mean([l["improvement"] for l in log]))
        m["epoch_ms"] = float(np.mean([l["ms"] for l in log]))
        m["epoch_ms_p95"] = float(np.percentile([l["ms"] for l in log], 95))
    return m


def main():
    save_config("e3")
    jobs = [(r, n, s) for n in reversed(N_VALUES) for r in ROUTERS for s in range(SEEDS)]
    rows = []
    t0 = time.time()
    with ProcessPoolExecutor(WORKERS) as ex:
        for m in ex.map(task, jobs):
            rows.append(m)
            print(f"  {m['router']:<11} N={m['N']:<3} seed={m['seed']} thr={m['throughput']} "
                  f"blk={m['blocked_ticks']} ({time.time() - t0:.0f}s)", flush=True)
    write_csv(RESULTS_DIR / "e3_closed_loop.csv", rows)
    import pandas as pd
    df = pd.DataFrame(rows)
    cols = ["throughput", "mean_service_time", "blocked_ticks", "stops", "turns", "planner_ms_per_tick"]
    print(df.groupby(["N", "router"])[cols].mean().round(1).to_string())


if __name__ == "__main__":
    main()

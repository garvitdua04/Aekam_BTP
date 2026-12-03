"""
E4: fault scenario (cf. Ao et al.'s "faulty stationary OHT").

A busy east-bound spine cell is blocked by a stalled vehicle from tick 300 to
tick 600. Fleet N = 60, 5 seeds. Static A* is unaware of the fault; Dynamic A*
and the joint routers see it (the AMHS controller reports stalled vehicles)
and the congestion EMA.
"""
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from config import RESULTS_DIR, SimConfig
from experiments.common import WORKERS, ROUTERS, graph, make_router, write_csv, save_config
from src.fab_env import FabEnvironment

N = 60
TICKS = 1200
SEEDS = 5
FAULT_CELL = (29, 6)
FAULT_START, FAULT_LEN = 300, 300
BIN = 25


def task(args):
    name, seed = args
    env = FabEnvironment(graph(), make_router(name, seed=seed), SimConfig(num_ohts=N, seed=seed))
    env.schedule(FAULT_START, "block", FAULT_CELL, FAULT_LEN)
    series, last_blk, last_done = [], 0, 0
    for t in range(1, TICKS + 1):
        env.step()
        if t % BIN == 0:
            b, d = env.total("blocked"), len(env.jobs_done)
            series.append((t, b - last_blk, d - last_done))
            last_blk, last_done = b, d
    m = env.get_metrics()
    m.update(router=name, seed=seed)
    in_fault = [j for j in env.jobs_done if FAULT_START <= j.t_done < FAULT_START + FAULT_LEN + 100]
    m["service_time_during_fault"] = float(np.mean([j.t_done - j.t_assigned for j in in_fault])) if in_fault else np.nan
    return m, series, env.dwell.copy()


def main():
    save_config("e4")
    jobs = [(r, s) for r in ROUTERS for s in range(SEEDS)]
    rows, series, dwell = [], {}, {}
    t0 = time.time()
    with ProcessPoolExecutor(WORKERS) as ex:
        for (m, ser, dw) in ex.map(task, jobs):
            rows.append(m)
            series[(m["router"], m["seed"])] = ser
            dwell[(m["router"], m["seed"])] = dw
            print(f"  {m['router']:<11} seed={m['seed']} thr={m['throughput']} "
                  f"blk={m['blocked_ticks']} ({time.time() - t0:.0f}s)", flush=True)
    write_csv(RESULTS_DIR / "e4_fault.csv", rows)
    np.save(RESULTS_DIR / "e4_series.npy", np.array([series, dwell], dtype=object), allow_pickle=True)
    import pandas as pd
    df = pd.DataFrame(rows)
    print(df.groupby("router")[["throughput", "blocked_ticks", "stops", "service_time_during_fault",
                                "stall_events"]].mean().round(1).to_string())


if __name__ == "__main__":
    main()

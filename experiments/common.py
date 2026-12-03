"""Shared helpers for experiments: snapshots, router factories, statistics, IO."""
from __future__ import annotations

import csv
import json
import os
from dataclasses import replace
from pathlib import Path

import numpy as np

from config import (RESULTS_DIR, FIGURES_DIR, SimConfig, CostConfig, QiEAConfig,
                    GAConfig, JointConfig, LayoutConfig, to_dict)
from src.layout import build_topology
from src.fab_env import FabEnvironment
from src.routers.astar import StaticAStar, DynamicAStar
from src.routers.candidates import CandidateGenerator
from src.routers.joint_fitness import JointProblem
from src.routers.joint_router import JointRouter
from src.routers.qiea import AdaptiveQiEA
from src.routers.ga import StandardGA, RandomSearch

RESULTS_DIR.mkdir(exist_ok=True)
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
N_VALUES = [10, 20, 40, 60, 80, 100]
WORKERS = max(1, min(12, (os.cpu_count() or 2) - 2))

_GRAPH = None


def graph():
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_topology()
    return _GRAPH


def snapshot(n, seed, warmup=300, horizon=JointConfig.horizon):
    """Freeze a Static-A* simulation and return its joint routing problem."""
    env = FabEnvironment(graph(), StaticAStar(), SimConfig(num_ohts=n, seed=seed))
    env.run(warmup)
    gen = CandidateGenerator(env, JointConfig.k_routes, JointConfig.k_generate)
    ids = [o.oid for o in env.ohts.values() if not o.stationary and o.node != o.target]
    return env, JointProblem(env, ids, gen, horizon)


Q = QiEAConfig(pop_size=10)


def optimizers():
    """Main comparison + QiEA ablation ladder (all on the same budget)."""
    return {
        "QiEA (pop 10)": AdaptiveQiEA(Q),
        "GA (pop 10)": StandardGA(GAConfig(pop_size=10)),
        "GA (pop 50)": StandardGA(GAConfig(pop_size=50)),
        "GA (pop 100)": StandardGA(GAConfig(pop_size=100)),
        "Random search": RandomSearch(),
        # ablation ladder
        "A0 vanilla QiEA": AdaptiveQiEA(replace(Q, warm_start=False, adaptive=False, copula=False)),
        "A1 +warm start": AdaptiveQiEA(replace(Q, adaptive=False, copula=False)),
        "A2 +adaptive dtheta": AdaptiveQiEA(replace(Q, copula=False)),
        "A3 +copula (full)": AdaptiveQiEA(Q),
        "A4 +re-superpose": AdaptiveQiEA(replace(Q, resuperpose=0.1)),
    }


def make_router(name, seed=0, budget=300):
    if name == "Static A*":
        return StaticAStar()
    if name == "Dynamic A*":
        return DynamicAStar()
    if name == "Joint-QiEA":
        return JointRouter(AdaptiveQiEA(Q), budget, seed=seed, name=name)
    if name == "Joint-GA":
        return JointRouter(StandardGA(GAConfig(pop_size=10)), budget, seed=seed, name=name)
    raise ValueError(name)


ROUTERS = ["Static A*", "Dynamic A*", "Joint-GA", "Joint-QiEA"]


def mean_ci(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return np.nan, np.nan
    if len(x) == 1:
        return float(x[0]), 0.0
    from scipy import stats
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return float(x.mean()), float(h)


def write_csv(path: Path, rows):
    if not rows:
        return
    keys = list(rows[0].keys())
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def save_config(name):
    cfg = to_dict(LayoutConfig(), SimConfig(), CostConfig(), JointConfig(), Q, GAConfig())
    (RESULTS_DIR / f"{name}_config.json").write_text(json.dumps(cfg, indent=2, default=str))

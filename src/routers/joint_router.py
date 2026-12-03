"""
Rolling-horizon joint router: plugs any joint optimiser (QiEA, GA, random)
into the simulator.

* A vehicle that needs a path immediately gets its best individual candidate.
* Every `epoch_ticks`, all movable vehicles are re-assigned jointly by the
  optimiser (each starts from its current cell, so a switch takes effect at
  the vehicle's next fork).
"""
from __future__ import annotations

import time

import numpy as np

from config import JointConfig
from src.routers.base import BaseRouter
from src.routers.candidates import CandidateGenerator
from src.routers.joint_fitness import JointProblem


class JointRouter(BaseRouter):
    def __init__(self, optimizer, budget=300, cfg: JointConfig = JointConfig(), seed=0, name=None):
        self.opt, self.budget, self.cfg = optimizer, budget, cfg
        self.rng = np.random.default_rng(seed)
        self.name = name or f"Joint-{optimizer.name}"
        self.log = []

    def reset(self, env):
        self.gen = CandidateGenerator(env, self.cfg.k_routes, self.cfg.k_generate)

    def plan(self, env, oht_ids):
        out = {}
        for oid in oht_ids:
            o = env.ohts[oid]
            out[oid] = self.gen.routes(o.node, o.target, o.prev)[0]
        return out

    def periodic(self, env):
        if env.tick % self.cfg.epoch_ticks != 0:
            return {}
        ids = [o.oid for o in env.ohts.values()
               if not o.stationary and o.target is not None and o.node != o.target]
        if not ids:
            return {}
        t0 = time.perf_counter()
        prob = JointProblem(env, ids, self.gen, self.cfg.horizon)
        res = self.opt.optimize(prob, self.budget, self.rng)
        c0 = res["curve"][0][1]
        self.log.append(dict(tick=env.tick, n=len(ids), cost0=c0, cost=res["best_cost"],
                             improvement=(c0 - res["best_cost"]) / max(c0, 1e-9),
                             conflicts=res["best_conf"], ms=1000 * (time.perf_counter() - t0)))
        return prob.paths(res["best"])

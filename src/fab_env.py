"""
Discrete-time OHT simulator for the AMHS testbed (v2).

Physics
    * one vehicle per cell, no overtaking, one cell per tick;
    * a turning move costs `turn_ticks` ticks (vehicle slows before the turn);
    * moves are resolved in dependency order, so a follower may enter a cell
      vacated in the same tick ("train" motion), and closed rotating cycles
      move together (no artificial gridlock);
    * a blocked vehicle raises its cell's dwell time (Ao et al. S(3) channel):
      raw dwell += eta, plus an exponentially decaying congestion signal (EMA).

Logistics
    * seeded Poisson FOUP job arrivals between random load ports;
    * nearest-idle-vehicle dispatch (identical for every router);
    * idle vehicles reposition to random load ports;
    * faults: vehicle stalls and track-cell obstacles (scheduled or manual).

The environment never draws anything and never chooses routes: a router
object returns paths through `plan()` / `periodic()`.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import networkx as nx

from config import SimConfig, CostConfig
from src.layout import build_topology, is_turn


@dataclass
class Job:
    jid: int
    pickup: tuple
    dropoff: tuple
    t_created: int
    t_assigned: int = -1
    t_picked: int = -1
    t_done: int = -1


@dataclass
class OHT:
    oid: int
    node: tuple
    prev: Optional[tuple] = None
    state: str = "IDLE"            # IDLE, TO_PICKUP, LOADING, TO_DROPOFF, UNLOADING
    target: Optional[tuple] = None
    path: Optional[list] = None    # path[0] == node, path[-1] == target
    job: Optional[Job] = None
    timer: int = 0
    fault_ticks: int = 0
    turn_ready: bool = False
    blocked_streak: int = 0
    was_moving: bool = False
    # counters
    distance: int = 0
    turns: int = 0
    blocked: int = 0
    stops: int = 0

    @property
    def stationary(self) -> bool:
        return self.fault_ticks > 0 or self.state in ("LOADING", "UNLOADING")


class FabEnvironment:
    def __init__(self, graph: nx.DiGraph | None = None, router=None,
                 sim: SimConfig = SimConfig(), cost: CostConfig = CostConfig(),
                 check_invariants: bool = False):
        self.g = graph if graph is not None else build_topology()
        self.sim, self.cost = sim, cost
        self.rng = np.random.default_rng(sim.seed)
        self.check_invariants = check_invariants
        self.nodes = self.g.graph["nodes"]
        self.idx = self.g.graph["index"]
        self.ports = self.g.graph["ports"]
        self.V = len(self.nodes)
        # dwell / congestion channels
        self.dwell = np.zeros(self.V)          # raw cumulative dwell (S(3))
        self.ema = np.zeros(self.V)            # decaying congestion signal in [0, 1]
        self.obstacles: dict = {}              # cell -> tick until which it is blocked
        self.fault_schedule: list = []         # (tick, kind, arg, duration)
        # hop distances to every port (for dispatch)
        rev = self.g.reverse(copy=False)
        self.dist_to = {p: nx.single_source_shortest_path_length(rev, p) for p in self.ports}
        # vehicles on distinct random non-port cells
        free = [n for n in self.nodes if not self.g.nodes[n]["port"]]
        start = self.rng.choice(len(free), size=sim.num_ohts, replace=False)
        self.ohts = {i: OHT(i, free[j]) for i, j in enumerate(start)}
        for o in self.ohts.values():
            self._new_idle_target(o)
        self.tick = 0
        self.queue: list[Job] = []
        self.jobs_done: list[Job] = []
        self.next_jid = 0
        self.metrics_extra = {"planner_time": 0.0, "planner_calls": 0, "stall_events": 0}
        self.history = []
        self.router = router
        if router is not None:
            router.reset(self)

    # ------------------------------------------------------------------ jobs
    def _new_idle_target(self, o: OHT):
        o.state = "IDLE"
        o.job = None
        choices = [p for p in self.ports if p != o.node]
        o.target = choices[self.rng.integers(len(choices))]
        o.path = None

    def _spawn_jobs(self):
        lam = self.sim.job_rate_per_oht * self.sim.num_ohts
        for _ in range(self.rng.poisson(lam)):
            a, b = self.rng.choice(len(self.ports), size=2, replace=False)
            self.queue.append(Job(self.next_jid, self.ports[a], self.ports[b], self.tick))
            self.next_jid += 1

    def _dispatch(self):
        idle = [o for o in self.ohts.values() if o.state == "IDLE" and o.fault_ticks == 0]
        while self.queue and idle:
            job = self.queue.pop(0)
            d = self.dist_to[job.pickup]
            best = min(idle, key=lambda o: (d.get(o.node, 10 ** 9), o.oid))
            idle.remove(best)
            job.t_assigned = self.tick
            best.job, best.state, best.target, best.path = job, "TO_PICKUP", job.pickup, None

    def _update_tasks(self, o: OHT):
        if o.fault_ticks > 0:
            return
        if o.state in ("LOADING", "UNLOADING"):
            o.timer -= 1
            if o.timer > 0:
                return
            if o.state == "LOADING":
                o.job.t_picked = self.tick
                o.state, o.target, o.path = "TO_DROPOFF", o.job.dropoff, None
            else:
                o.job.t_done = self.tick
                self.jobs_done.append(o.job)
                self._new_idle_target(o)
            return
        if o.node == o.target:
            if o.state == "TO_PICKUP":
                o.state, o.timer = "LOADING", self.sim.load_ticks
            elif o.state == "TO_DROPOFF":
                o.state, o.timer = "UNLOADING", self.sim.load_ticks
            else:
                self._new_idle_target(o)

    # ---------------------------------------------------------------- faults
    def inject_stall(self, oid: int, duration: int):
        self.ohts[oid].fault_ticks = duration

    def block_cell(self, cell, duration: int):
        self.obstacles[cell] = self.tick + duration

    def schedule(self, tick: int, kind: str, arg, duration: int):
        self.fault_schedule.append((tick, kind, arg, duration))

    def _faults(self):
        for ev in [e for e in self.fault_schedule if e[0] == self.tick]:
            _, kind, arg, dur = ev
            (self.inject_stall if kind == "stall" else self.block_cell)(arg, dur)
        self.obstacles = {c: t for c, t in self.obstacles.items() if t > self.tick}
        for o in self.ohts.values():
            if o.fault_ticks > 0:
                o.fault_ticks -= 1

    # -------------------------------------------------------------- planning
    def needs_path(self, o: OHT) -> bool:
        return (not o.stationary and o.target is not None and o.node != o.target and
                (o.path is None or len(o.path) < 2 or o.path[0] != o.node or o.path[-1] != o.target))

    def _plan(self):
        if self.router is None:
            return
        t0 = time.perf_counter()
        updates = self.router.periodic(self) or {}
        need = [o.oid for o in self.ohts.values() if o.oid not in updates and self.needs_path(o)]
        if need:
            updates.update(self.router.plan(self, need) or {})
        for oid, p in updates.items():
            o = self.ohts[oid]
            if p and p[0] == o.node and p[-1] == o.target:
                if o.path is None or len(o.path) < 2 or p[1] != o.path[1]:
                    o.turn_ready = False
                o.path = list(p)
        self.metrics_extra["planner_time"] += time.perf_counter() - t0
        self.metrics_extra["planner_calls"] += 1

    # -------------------------------------------------------------- movement
    def _resolve_moves(self):
        occ = {o.node: o.oid for o in self.ohts.values()}
        for c in self.obstacles:
            occ.setdefault(c, -1)                      # phantom stalled vehicle
        want = {}
        for o in self.ohts.values():
            if o.stationary or o.path is None or len(o.path) < 2 or o.path[0] != o.node:
                continue
            nxt = o.path[1]
            if (self.cost.turn_ticks > 1 and not o.turn_ready
                    and is_turn(self.g, o.prev, o.node, nxt)):
                o.turn_ready = True                    # decelerate this tick
                continue
            want[o.oid] = nxt
        # one winner per target cell: longest waiting first, then lowest id
        groups = {}
        for oid, t in want.items():
            groups.setdefault(t, []).append(oid)
        winner = {}
        for t, ids in groups.items():
            w = max(ids, key=lambda i: (self.ohts[i].blocked_streak, -i))
            winner[w] = t
        movers = set()
        changed = True
        while changed:
            changed = False
            for oid, t in winner.items():
                if oid in movers:
                    continue
                occ_id = occ.get(t)
                if occ_id is None or occ_id in movers:
                    movers.add(oid)
                    changed = True
            if not changed:
                # rotate closed cycles of winners (everyone moves together)
                for oid in winner:
                    if oid in movers:
                        continue
                    chain, cur = [], oid
                    while cur in winner and cur not in movers and cur not in chain:
                        chain.append(cur)
                        cur = occ.get(winner[cur])
                    if cur in chain:
                        movers.update(chain[chain.index(cur):])
                        changed = True
                        break
        return want, movers

    def step(self):
        self.tick += 1
        self._faults()
        self._spawn_jobs()
        self._dispatch()
        for o in self.ohts.values():
            self._update_tasks(o)
        self._plan()
        want, movers = self._resolve_moves()
        blocked_now = np.zeros(self.V)
        for o in self.ohts.values():
            if o.oid in movers:
                nxt = o.path[1]
                if is_turn(self.g, o.prev, o.node, nxt):
                    o.turns += 1
                o.prev, o.node = o.node, nxt
                o.path.pop(0)
                o.distance += 1
                o.turn_ready = False
                o.blocked_streak = 0
                o.was_moving = True
            elif o.oid in want or o.fault_ticks > 0:
                i = self.idx[o.node]
                blocked_now[i] = 1.0
                self.dwell[i] += self.sim.eta
                o.blocked += 1
                o.blocked_streak += 1
                if o.blocked_streak == self.sim.long_block_ticks:
                    self.metrics_extra["stall_events"] += 1
                if o.was_moving:
                    o.stops += 1
                o.was_moving = False
        d = self.sim.ema_decay
        self.ema = d * self.ema + (1 - d) * blocked_now
        if self.check_invariants:
            cells = [o.node for o in self.ohts.values()]
            assert len(set(cells)) == len(cells), f"collision at tick {self.tick}"
        if self.tick % 50 == 0:
            self.history.append((self.tick, len(self.jobs_done), self.total("blocked")))

    def run(self, steps: int):
        for _ in range(steps):
            self.step()
        return self.get_metrics()

    # --------------------------------------------------------------- metrics
    def total(self, attr):
        return sum(getattr(o, attr) for o in self.ohts.values())

    def get_metrics(self) -> dict:
        lat = np.array([j.t_done - j.t_created for j in self.jobs_done]) if self.jobs_done else np.array([np.nan])
        trav = np.array([j.t_done - j.t_assigned for j in self.jobs_done]) if self.jobs_done else np.array([np.nan])
        m = self.metrics_extra
        return {
            "ticks": self.tick,
            "num_ohts": len(self.ohts),
            "throughput": len(self.jobs_done),
            "queue_len": len(self.queue),
            "mean_latency": float(np.nanmean(lat)),
            "p95_latency": float(np.nanpercentile(lat, 95)),
            "mean_service_time": float(np.nanmean(trav)),
            "blocked_ticks": self.total("blocked"),
            "turns": self.total("turns"),
            "stops": self.total("stops"),
            "distance": self.total("distance"),
            "stall_events": m["stall_events"],
            "planner_time_s": m["planner_time"],
            "planner_ms_per_tick": 1000 * m["planner_time"] / max(1, m["planner_calls"]),
        }

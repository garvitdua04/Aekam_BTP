"""
A* baselines.

Search runs over (cell, incoming-heading) states so turn costs are exact.

StaticAStar   cost = travel time + alpha * turns            (ignores traffic)
DynamicAStar  cost = StaticAStar + beta * congestion EMA + obstacle penalty,
              re-planned only at fork cells and only if the new route is at
              least `hysteresis` cheaper (prevents herding / oscillation, which
              the v1 every-tick re-planning suffered from).
"""
from __future__ import annotations

import heapq
import itertools

from src.routers.base import BaseRouter

OBSTACLE_PENALTY = 1000.0


def astar(env, source, target, prev, cell_cost, turn_cost):
    """Generic A* over (node, prev) states. Returns (path, cost)."""
    g = env.g
    tx, ty = target
    h = lambda n: abs(n[0] - tx) + abs(n[1] - ty)
    tie = itertools.count()
    start = (source, prev)
    best = {start: 0.0}
    parent = {start: None}
    pq = [(h(source), next(tie), 0.0, start)]
    while pq:
        _, _, c, st = heapq.heappop(pq)
        node, pv = st
        if node == target:
            path = []
            while st is not None:
                path.append(st[0])
                st = parent[st]
            return path[::-1], c
        if c > best.get(st, float("inf")):
            continue
        for nxt in g.successors(node):
            step = 1.0 + cell_cost(nxt)
            if pv is not None and g.edges[pv, node]["dir"] != g.edges[node, nxt]["dir"]:
                step += turn_cost
            ns = (nxt, node)
            nc = c + step
            if nc < best.get(ns, float("inf")):
                best[ns] = nc
                parent[ns] = st
                heapq.heappush(pq, (nc + h(nxt), next(tie), nc, ns))
    return None, float("inf")


def path_cost(env, path, prev, cell_cost, turn_cost):
    g = env.g
    c, pv = 0.0, prev
    for u, v in zip(path, path[1:]):
        c += 1.0 + cell_cost(v)
        if pv is not None and g.edges[pv, u]["dir"] != g.edges[u, v]["dir"]:
            c += turn_cost
        pv = u
    return c


class StaticAStar(BaseRouter):
    name = "StaticA*"

    def _turn_cost(self, env):
        return (env.cost.turn_ticks - 1) + env.cost.alpha

    def plan(self, env, oht_ids):
        out = {}
        tc = self._turn_cost(env)
        for oid in oht_ids:
            o = env.ohts[oid]
            p, _ = astar(env, o.node, o.target, o.prev, lambda n: 0.0, tc)
            out[oid] = p
        return out


class DynamicAStar(StaticAStar):
    name = "DynamicA*"

    def __init__(self, hysteresis: float = 0.1):
        self.hysteresis = hysteresis

    def _cell_cost(self, env):
        # known obstacles cost their remaining blocked duration (same as the joint fitness)
        beta, ema, idx, obs, now = env.cost.beta, env.ema, env.idx, env.obstacles, env.tick
        return lambda n: beta * ema[idx[n]] + (obs[n] - now if n in obs else 0.0)

    def plan(self, env, oht_ids):
        out = {}
        cc, tc = self._cell_cost(env), self._turn_cost(env)
        for oid in oht_ids:
            o = env.ohts[oid]
            out[oid], _ = astar(env, o.node, o.target, o.prev, cc, tc)
        return out

    def periodic(self, env):
        out = {}
        cc, tc = self._cell_cost(env), self._turn_cost(env)
        for o in env.ohts.values():
            if o.stationary or not env.g.nodes[o.node]["fork"] or env.needs_path(o):
                continue
            new, new_c = astar(env, o.node, o.target, o.prev, cc, tc)
            old_c = path_cost(env, o.path, o.prev, cc, tc)
            if new is not None and new_c < (1 - self.hysteresis) * old_c:
                out[o.oid] = new
        return out

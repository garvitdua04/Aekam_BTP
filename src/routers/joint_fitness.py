"""
Joint multi-OHT route-assignment problem (a Multiple-Choice Knapsack Problem).

Each vehicle i chooses exactly one of its k candidate routes (genome g_i).

    F(g) = sum_i base[i, g_i]  +  gamma * sum_t  d^t * conflicts_t(g)

base[i, c]   = free-flow time + alpha * turns + beta * sum(congestion EMA on route)
               + remaining duration of any known obstacle the route crosses
conflicts_t  = number of (cell, tick) clashes in the free-flow space-time
               occupancy of the chosen routes (incl. stationary vehicles and
               obstacles), discounted by d^t over the look-ahead horizon H.

Genome g = 0 for every vehicle means "everyone takes their individually best
route", i.e. the uncoordinated A*-style assignment. Any improvement over it
is the value of coordinating vehicles jointly.

Evaluation is vectorised over a whole population with NumPy.
"""
from __future__ import annotations

import numpy as np

from src.layout import is_turn


def timeline(env, path, prev, H, hold_at_end):
    """Cell index occupied at each tick 0..H-1 under free flow (-1 = gone)."""
    idx, g = env.idx, env.g
    extra = env.cost.turn_ticks - 1
    out = np.full(H, -1, dtype=np.int64)
    t = 0
    pv = prev
    for u, v in zip(path, path[1:]):
        if t >= H:
            break
        out[t] = idx[u]
        t += 1
        if extra and is_turn(g, pv, u, v):
            for _ in range(extra):
                if t < H:
                    out[t] = idx[u]
                t += 1
        pv = u
    end = idx[path[-1]]
    for _ in range(1 + hold_at_end):
        if t < H:
            out[t] = end
        t += 1
    return out


class JointProblem:
    def __init__(self, env, oht_ids, generator, horizon=60):
        self.env, self.ids, self.H = env, list(oht_ids), horizon
        self.V = env.V
        c = env.cost
        k = generator.k
        N = len(self.ids)
        self.N, self.k = N, k
        self.routes = []
        self.n_cand = np.zeros(N, dtype=np.int64)
        self.base = np.zeros((N, k))
        self.pos = np.full((N, k, horizon), -1, dtype=np.int64)
        ema, idx = env.ema, env.idx
        obs_pen = {cell: until - env.tick for cell, until in env.obstacles.items()}
        tt = c.turn_ticks - 1
        for i, oid in enumerate(self.ids):
            o = env.ohts[oid]
            rs = generator.routes(o.node, o.target, o.prev)
            self.routes.append(rs)
            self.n_cand[i] = len(rs)
            hold = env.sim.load_ticks if o.state in ("TO_PICKUP", "TO_DROPOFF") else 0
            for j in range(k):
                p = rs[j % len(rs)]
                turns = sum(is_turn(env.g, a, b, d) for a, b, d in
                            zip([o.prev] + p[:-2], p[:-1], p[1:])) if len(p) > 1 else 0
                cong = float(sum(ema[idx[n]] for n in p[1:]))
                pen = float(sum(obs_pen.get(n, 0) for n in p[1:]))
                self.base[i, j] = (len(p) - 1) + (tt + c.alpha) * turns + c.beta * cong + pen
                self.pos[i, j] = timeline(env, p, o.prev, horizon, hold)
        # stationary vehicles and obstacles are fixed occupants
        fixed = np.zeros((horizon, self.V), dtype=bool)
        moving = set(self.ids)
        for o in env.ohts.values():
            if o.oid in moving:
                continue
            # stays put for its remaining fault / hoist time (afterwards unknown)
            dur = min(horizon, max(o.fault_ticks, o.timer if o.stationary else 0, 1))
            fixed[:dur, idx[o.node]] = True
        for cell, d in obs_pen.items():
            fixed[:min(horizon, d), idx[cell]] = True
        self.fixed = fixed.reshape(-1)
        self.w = c.conflict_discount ** np.arange(horizon)
        self.gamma = c.gamma
        self.evals = 0
        self.max_cand = int(self.n_cand.max()) if N else 1
        # extra cost of each vehicle's 2nd-best route (inf if it has no alternative)
        self.detour = np.where(self.n_cand > 1, self.base[:, 1 % k] - self.base[:, 0], np.inf)

    # ------------------------------------------------------------------
    def evaluate(self, genomes: np.ndarray):
        """genomes: (P, N) ints in [0, k). Returns (cost (P,), conflicts (P,))."""
        genomes = np.atleast_2d(genomes)
        P = genomes.shape[0]
        self.evals += P
        N, H, V = self.N, self.H, self.V
        if N == 0:
            return np.zeros(P), np.zeros(P)
        rows = np.arange(N)[None, :]
        base = self.base[rows, genomes].sum(axis=1)
        sel = self.pos[rows, genomes]                       # (P, N, H)
        t = np.broadcast_to(np.arange(H), sel.shape)
        p = np.broadcast_to(np.arange(P)[:, None, None], sel.shape)
        valid = sel >= 0
        cell, tt, pp = sel[valid], t[valid], p[valid]
        tv = tt * V + cell
        keys = pp * (H * V) + tv
        order = np.argsort(keys, kind="stable")
        ks = keys[order]
        dup = np.flatnonzero(ks[1:] == ks[:-1]) + 1
        wconf = np.bincount(pp[order][dup], weights=self.w[tt[order][dup]], minlength=P).astype(float)
        nconf = np.bincount(pp[order][dup], minlength=P).astype(float)
        hit = self.fixed[tv]
        wconf += np.bincount(pp[hit], weights=self.w[tt[hit]], minlength=P)
        nconf += np.bincount(pp[hit], minlength=P)
        return base + self.gamma * wconf, nconf

    def conflict_pairs(self, genome, limit=None):
        """Vehicle-index pairs that clash in the given assignment (earliest first)."""
        sel = self.pos[np.arange(self.N), genome]          # (N, H)
        first = {}
        pairs = []
        for t in range(self.H):
            col = sel[:, t]
            seen = {}
            for i in np.flatnonzero(col >= 0):
                c = col[i]
                if c in seen:
                    pr = (seen[c], int(i))
                    if pr not in first:
                        first[pr] = t
                        pairs.append(pr)
                else:
                    seen[c] = int(i)
        return pairs[:limit] if limit else pairs

    def paths(self, genome):
        return {oid: self.routes[i][int(genome[i]) % len(self.routes[i])]
                for i, oid in enumerate(self.ids)}

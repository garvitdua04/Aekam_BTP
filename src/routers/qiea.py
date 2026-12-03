"""
Adaptive Quantum-inspired Evolutionary Algorithm (QiEA) for joint OHT routing.

Representation (Han & Kim, IEEE TEC 2002)
    Each vehicle owns a 2-Q-bit register; Q-bit j is an angle theta with
    |alpha|^2 = cos^2(theta) = P(0), |beta|^2 = sin^2(theta) = P(1).
    Observing ("collapsing") the register gives 2 bits -> Gray decode -> one of
    k = 4 candidate routes (00 -> the vehicle's best individual route).
    A population of Q Q-chromosomes is a population of probability
    distributions over the 4^N joint assignments.

Evolution
    observe -> decode -> batch fitness -> rotation gate U(dtheta) that turns
    each Q-bit toward the individual's attractor solution B_j; local
    migration inside groups, periodic global migration (Han & Kim).

Extensions (each switchable for the ablation study)
    warm_start : logistic bias of van Dam et al. (2021), p = [1 + C e^{-k(q - q*)}]^-1,
                 applied to the route quality q = c_min / c_route, instead of the
                 uniform theta = pi/4 start.
    adaptive   : rotation step decays from dtheta_max to dtheta_min over the run and
                 doubles while the search stagnates.
    copula     : "collapse" conflict resolution. For vehicle pairs that clash in
                 the current best solution, their bits are sampled jointly from a
                 Farlie-Gumbel-Morgenstern copula with theta = -1 (anti-correlated),
                 so the pair tends to split onto different routes (van Dam et al.).
    An epsilon-clamp keeps every P(1) in [eps, 1-eps] so Q-bits never fully
    collapse (diversity guard).
"""
from __future__ import annotations

import math

import numpy as np

from config import QiEAConfig


def gray_decode(b1, b0):
    return 2 * b1 + (b1 ^ b0)          # 00->0, 01->1, 11->2, 10->3


def gray_encode(idx):
    b1 = (idx >> 1) & 1
    b0 = b1 ^ (idx & 1)
    return b1, b0


def route_entropy(P1):
    """Mean normalised entropy (0..1) of the route distribution implied by Q-bits.

    P1: (..., N, 2) probabilities of bit=1. Returns scalar in [0, 1]."""
    p1, p0 = P1[..., 0], P1[..., 1]
    probs = []
    for idx in range(4):
        b1, b0 = gray_encode(idx)
        a = p1 if b1 else 1 - p1
        b = p0 if b0 else 1 - p0
        probs.append(a * b)
    pr = np.clip(np.stack(probs, -1), 1e-12, 1)
    return float((-(pr * np.log2(pr)).sum(-1) / 2.0).mean())


class AdaptiveQiEA:
    name = "QiEA"

    def __init__(self, cfg: QiEAConfig = QiEAConfig(), label=None):
        self.cfg = cfg
        if label:
            self.name = label

    # ------------------------------------------------------------------
    def _init_theta(self, prob, Q):
        cfg, N = self.cfg, prob.N
        if not cfg.warm_start:
            return np.full((Q, N, 2), math.pi / 4)
        base = prob.base                                  # (N, k)
        q = base.min(1, keepdims=True) / np.maximum(base, 1e-9)    # quality in (0, 1]
        w = 1.0 / (1.0 + cfg.warm_c * np.exp(-cfg.warm_k * 10 * (q - 0.9)))
        pi = w / w.sum(1, keepdims=True)                  # route distribution (N, k)
        k = pi.shape[1]
        P1 = np.zeros((N, 2))
        for idx in range(k):
            b1, b0 = gray_encode(idx)
            P1[:, 0] += pi[:, idx] * b1
            P1[:, 1] += pi[:, idx] * b0
        P1 = np.clip(P1, cfg.eps, 1 - cfg.eps)
        theta = np.arcsin(np.sqrt(P1))
        return np.broadcast_to(theta, (Q, N, 2)).copy()

    def _observe(self, theta, rng, pairs):
        P1 = np.sin(theta) ** 2                           # (Q, N, 2)
        U = rng.random(P1.shape)
        X = (U < P1).astype(np.int64)
        if pairs is not None and len(pairs):
            I, J = pairs[:, 0], pairs[:, 1]
            th = self.cfg.copula_theta
            pi, pj = P1[:, I, :], P1[:, J, :]
            xi = X[:, I, :]
            p11 = pi * pj * (1 + th * (1 - pi) * (1 - pj))
            cond = np.where(xi == 1, p11 / pi, (pj - p11) / (1 - pi))
            X[:, J, :] = (rng.random(cond.shape) < cond).astype(np.int64)
        return X

    # ------------------------------------------------------------------
    def optimize(self, prob, budget: int, rng: np.random.Generator):
        cfg = self.cfg
        Q, N = cfg.pop_size, prob.N
        lo, hi = math.asin(math.sqrt(cfg.eps)), math.asin(math.sqrt(1 - cfg.eps))
        zero = np.zeros((1, N), dtype=np.int64)
        inc_cost, inc_conf = prob.evaluate(zero)
        best_g, best_c, best_conf = zero[0].copy(), float(inc_cost[0]), float(inc_conf[0])
        curve = [(prob.evals, best_c)]
        if N == 0:
            return dict(best=best_g, best_cost=best_c, best_conf=best_conf, curve=curve, entropy=[0.0])
        theta = self._init_theta(prob, Q)
        gens = max(1, (budget - 1) // Q)
        # attractors B_j (bit form) and their costs
        if cfg.warm_start:
            b1, b0 = gray_encode(zero[0])
            B = np.broadcast_to(np.stack([b1, b0], -1), (Q, N, 2)).copy()
            Bc = np.full(Q, best_c)
        else:
            B, Bc = None, np.full(Q, np.inf)
        entropy = [route_entropy(np.sin(theta) ** 2)]
        stagnant = 0
        pairs = None
        for gen in range(gens):
            X = self._observe(theta, rng, pairs)
            G = gray_decode(X[..., 0], X[..., 1]) % prob.n_cand[None, :]
            cost, conf = prob.evaluate(G)
            if B is None:
                B, Bc = X.copy(), cost.copy()
            better = cost < Bc
            B[better], Bc[better] = X[better], cost[better]
            j = int(np.argmin(cost))
            if cost[j] < best_c - 1e-9:
                best_c, best_g, best_conf = float(cost[j]), G[j].copy(), float(conf[j])
                stagnant = 0
            else:
                stagnant += 1
            # migration (Han & Kim): local every generation, global periodically
            gs = max(1, cfg.group_size)
            for s in range(0, Q, gs):
                grp = slice(s, s + gs)
                m = s + int(np.argmin(Bc[grp]))
                B[grp], Bc[grp] = B[m], Bc[m]
            if (gen + 1) % cfg.global_migration == 0:
                m = int(np.argmin(Bc))
                B[:], Bc[:] = B[m], Bc[m]
            # rotation gate U(dtheta) toward the attractor where bits disagree
            if cfg.adaptive:
                frac = gen / max(1, gens - 1)
                dth = cfg.dtheta_max - (cfg.dtheta_max - cfg.dtheta_min) * frac
                if stagnant >= 3:
                    dth *= 2.0
            else:
                dth = 0.025 * math.pi
            direction = np.where(B == 1, 1.0, -1.0) * (X != B)
            theta = np.clip(theta + dth * direction, lo, hi)
            # conflict "collapse" mechanism, driven by the current best solution:
            #  (1) re-superpose: Q-bits of vehicles that clash are pulled back toward
            #      pi/4 (maximal uncertainty) so only they explore alternatives,
            #      while conflict-free vehicles stay collapsed on their route;
            #  (2) FGM copula (theta=-1) couples each clashing pair's next sample.
            if cfg.copula:
                pr = prob.conflict_pairs(best_g, limit=N)
                used, keep = set(), []
                for a, b in pr:
                    if a not in used and b not in used:
                        keep.append((a, b))
                        used.update((a, b))
                pairs = np.array(keep, dtype=np.int64) if keep else None
                if pr and cfg.resuperpose > 0:
                    # per clashing pair, the vehicle with the cheaper detour yields;
                    # only its low bit (best -> 2nd-best route) is re-opened
                    pa = np.array(pr)
                    detour = prob.detour
                    yield_ = np.where(detour[pa[:, 0]] <= detour[pa[:, 1]], pa[:, 0], pa[:, 1])
                    yv = np.unique(yield_[np.isfinite(detour[yield_])])
                    theta[:, yv, 1] += cfg.resuperpose * (math.pi / 4 - theta[:, yv, 1])
            curve.append((prob.evals, best_c))
            entropy.append(route_entropy(np.sin(theta) ** 2))
        return dict(best=best_g, best_cost=best_c, best_conf=best_conf, curve=curve, entropy=entropy)

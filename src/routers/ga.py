"""
Classical baselines on the identical encoding / fitness / evaluation budget.

StandardGA    integer genome (route index per vehicle), tournament selection,
              uniform crossover, per-gene mutation 1/N, elitism. The incumbent
              (all-zeros = every vehicle on its best individual route) is seeded
              into the initial population, as is standard practice.
RandomSearch  uniform random assignments (sanity floor).
"""
from __future__ import annotations

import numpy as np

from config import GAConfig


def allele_entropy(pop, k):
    """Mean normalised per-gene entropy of a population (0..1)."""
    P, N = pop.shape
    if N == 0:
        return 0.0
    counts = np.stack([(pop == a).sum(0) for a in range(k)], -1) / P
    pr = np.clip(counts, 1e-12, 1)
    return float((-(pr * np.log2(pr)).sum(-1) / np.log2(k)).mean())


class StandardGA:
    name = "GA"

    def __init__(self, cfg: GAConfig = GAConfig(), label=None):
        self.cfg = cfg
        if label:
            self.name = label

    def optimize(self, prob, budget, rng):
        cfg = self.cfg
        P, N, k = cfg.pop_size, prob.N, prob.k
        zero = np.zeros((1, N), dtype=np.int64)
        c0, f0 = prob.evaluate(zero)
        best_g, best_c, best_conf = zero[0].copy(), float(c0[0]), float(f0[0])
        curve = [(prob.evals, best_c)]
        if N == 0:
            return dict(best=best_g, best_cost=best_c, best_conf=best_conf, curve=curve, entropy=[0.0])
        nc = prob.n_cand[None, :]
        pop = rng.integers(0, k, size=(P, N)) % nc
        pop[0] = 0
        gens = max(1, (budget - 1) // P)
        entropy = [allele_entropy(pop, k)]
        cost, conf = prob.evaluate(pop)
        for gen in range(gens):
            j = int(np.argmin(cost))
            if cost[j] < best_c - 1e-9:
                best_c, best_g, best_conf = float(cost[j]), pop[j].copy(), float(conf[j])
            curve.append((prob.evals, best_c))
            entropy.append(allele_entropy(pop, k))
            if gen == gens - 1:
                break
            elite = pop[np.argsort(cost)[: cfg.elitism]]
            # tournament selection
            cand = rng.integers(0, P, size=(P, cfg.tournament))
            winners = cand[np.arange(P), np.argmin(cost[cand], axis=1)]
            parents = pop[winners]
            # uniform crossover on consecutive pairs
            children = parents.copy()
            for a in range(0, P - 1, 2):
                if rng.random() < cfg.crossover_rate:
                    m = rng.random(N) < 0.5
                    children[a, m], children[a + 1, m] = parents[a + 1, m], parents[a, m]
            # mutation
            mut = rng.random((P, N)) < (1.0 / N)
            children[mut] = rng.integers(0, k, size=int(mut.sum()))
            children %= nc
            children[: cfg.elitism] = elite
            pop = children
            cost, conf = prob.evaluate(pop)
        return dict(best=best_g, best_cost=best_c, best_conf=best_conf, curve=curve, entropy=entropy)


class RandomSearch:
    name = "Random"

    def __init__(self, batch=20):
        self.batch = batch

    def optimize(self, prob, budget, rng):
        N, k = prob.N, prob.k
        zero = np.zeros((1, N), dtype=np.int64)
        c0, f0 = prob.evaluate(zero)
        best_g, best_c, best_conf = zero[0].copy(), float(c0[0]), float(f0[0])
        curve = [(prob.evals, best_c)]
        used = 1
        while used < budget and N:
            b = min(self.batch, budget - used)
            G = rng.integers(0, k, size=(b, N)) % prob.n_cand[None, :]
            c, f = prob.evaluate(G)
            used += b
            j = int(np.argmin(c))
            if c[j] < best_c:
                best_c, best_g, best_conf = float(c[j]), G[j].copy(), float(f[j])
            curve.append((prob.evals, best_c))
        return dict(best=best_g, best_cost=best_c, best_conf=best_conf, curve=curve, entropy=[1.0])

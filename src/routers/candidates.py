"""
Candidate route generation for the joint (multi-OHT) problem.

A vehicle's route is forced until it reaches its first fork cell, so the
candidates are   forced_prefix(node -> fork) + Yen k-shortest(fork -> target).
The Yen part is cached per (fork, target) and reused for the whole run.
"""
from __future__ import annotations

import itertools

import networkx as nx

from src.layout import count_turns


class CandidateGenerator:
    def __init__(self, env, k: int = 4, k_generate: int = 6):
        self.env, self.k, self.k_generate = env, k, k_generate
        self.cache = {}

    def forced_prefix(self, node, target):
        g = self.env.g
        pre = [node]
        while node != target and g.out_degree(node) == 1:
            node = next(iter(g.successors(node)))
            pre.append(node)
            if len(pre) > len(self.env.nodes):
                break
        return pre

    def _suffixes(self, fork, target):
        key = (fork, target)
        if key not in self.cache:
            gen = nx.shortest_simple_paths(self.env.g, fork, target)
            self.cache[key] = [list(p) for p in itertools.islice(gen, self.k_generate)]
        return self.cache[key]

    def routes(self, node, target, prev):
        """Up to k distinct routes from node to target, sorted by time + alpha*turns."""
        if node == target:
            return [[node]]
        pre = self.forced_prefix(node, target)
        if pre[-1] == target:
            return [pre]
        routes = [pre[:-1] + s for s in self._suffixes(pre[-1], target)]
        env = self.env
        tt, a = env.cost.turn_ticks - 1, env.cost.alpha

        def score(p):
            t = count_turns(env.g, p, prev)
            return (len(p) - 1) + (tt + a) * t

        routes.sort(key=score)
        return routes[: self.k]

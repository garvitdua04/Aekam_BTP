"""
Cleanroom track topologies.

v2 (this project): a unit-cell directed graph.
    * Central double-lane spine (east-bound lane y=+1, west-bound lane y=-1)
      closed into a racetrack, with E->W and W->E crossovers in every gap
      between bays (real fabs use such shortcuts on the interbay spine).
    * Bays above and below the spine. Each bay is a one-way "ladder":
      an up-lane, a top crossing, a down-lane, and intermediate bypass
      rungs. Load ports sit on the vertical lanes.
    * Every node is one cell of equal length, so "one cell per tick" in the
      simulator is physically consistent with route length.

v1 (chat prototype, rebuilt from its spec for comparison):
    16-node interbay ring + 8 one-way 20-node bay loops (176 nodes, 192 edges).
"""
from __future__ import annotations

import itertools
import math
import random

import networkx as nx

from config import LayoutConfig

DIRS = {(1, 0): "E", (-1, 0): "W", (0, 1): "N", (0, -1): "S"}


# --------------------------------------------------------------------------
# v2 topology
# --------------------------------------------------------------------------
def build_topology(cfg: LayoutConfig = LayoutConfig()) -> nx.DiGraph:
    g = nx.DiGraph(name="AMHS-v2")
    w, H, gap = cfg.bay_width, cfg.bay_height, cfg.bay_gap
    margin = 2
    pitch = w + 1 + gap
    bays = []
    for i in range(cfg.bays_per_side):
        xa = margin + i * pitch
        bays.append((xa, xa + w + 1))
    L = bays[-1][1] + margin

    def add_chain(cells, kind="lane", **attrs):
        for c in cells:
            if c not in g:
                g.add_node(c, pos=c, kind=kind, **attrs)
        for u, v in zip(cells, cells[1:]):
            g.add_edge(u, v)

    # ---- interbay spine: one-way Manhattan mesh --------------------------
    # rows at y = 0, 2, ..., 2(R-1); alternating W/E with the top row east-bound
    R = cfg.spine_rows
    ytop = 2 * (R - 1)
    for r in range(R):
        y = 2 * r
        east = (R - 1 - r) % 2 == 0
        xs = range(0, L + 1) if east else range(L, -1, -1)
        add_chain([(x, y) for x in xs], kind="spine")
    # columns every `col_pitch` cells, alternating N/S; x=0 goes N, x=L goes S
    cols = sorted(set(list(range(0, L + 1, cfg.col_pitch)) + [L]))
    for j, x in enumerate(cols):
        north = (x == 0) or (x != L and j % 2 == 0)
        ys = range(0, ytop + 1) if north else range(ytop, -1, -1)
        add_chain([(x, y) for y in ys], kind="spine")

    ports = []
    bay_id = 0
    for side in (+1, -1):          # +1 = top bays (east-bound row), -1 = bottom
        anchor = ytop if side == +1 else 0
        s = side
        for xa, xb in bays:
            top = anchor + s * (2 + H - 1)
            if side == +1:
                up_x, down_x = xa, xb              # enter left, leave right
            else:
                up_x, down_x = xb, xa              # west-bound row: enter right, leave left
            lane_y = [anchor + s * (2 + h) for h in range(H)]
            out_lane = [(up_x, anchor + s)] + [(up_x, y) for y in lane_y]
            step = 1 if down_x > up_x else -1
            across = [(x, top) for x in range(up_x + step, down_x, step)]
            back_lane = [(down_x, y) for y in reversed(lane_y)] + [(down_x, anchor + s)]
            add_chain([(up_x, anchor)] + out_lane, kind="bay", bay=bay_id)
            add_chain([out_lane[-1]] + across + [back_lane[0]], kind="bay", bay=bay_id)
            add_chain(back_lane + [(down_x, anchor)], kind="bay", bay=bay_id)
            for r in cfg.rungs:
                y = anchor + s * (2 + r)
                rung = [(up_x, y)] + [(x, y) for x in range(up_x + step, down_x, step)] + [(down_x, y)]
                add_chain(rung, kind="bay", bay=bay_id)
            # load ports on both vertical lanes, away from rung junctions
            for x in (up_x, down_x):
                for h in _port_heights(H, cfg.rungs, cfg.ports_per_side):
                    c = (x, anchor + s * (2 + h))
                    g.nodes[c]["port"] = True
                    ports.append(c)
            bay_id += 1

    for n in g.nodes:
        g.nodes[n].setdefault("port", False)
        g.nodes[n].setdefault("bay", -1)
    _finalise(g, ports)
    return g


def _port_heights(H, rungs, k):
    candidates = [h for h in range(1, H - 1) if all(abs(h - r) > 1 for r in rungs)]
    if len(candidates) <= k:
        return candidates
    idx = [round(i * (len(candidates) - 1) / (k - 1)) for i in range(k)]
    return [candidates[i] for i in idx]


def _finalise(g: nx.DiGraph, ports):
    for u, v in g.edges:
        (x1, y1), (x2, y2) = g.nodes[u]["pos"], g.nodes[v]["pos"]
        d = (x2 - x1, y2 - y1)
        g.edges[u, v]["length"] = math.hypot(*d)
        g.edges[u, v]["dir"] = _unit(d)
    nodes = sorted(g.nodes)
    g.graph["nodes"] = nodes
    g.graph["index"] = {n: i for i, n in enumerate(nodes)}
    g.graph["ports"] = sorted(ports)
    for n in g.nodes:
        g.nodes[n]["fork"] = g.out_degree(n) > 1
        g.nodes[n]["merge"] = g.in_degree(n) > 1


def _unit(d):
    dx, dy = d
    n = math.hypot(dx, dy) or 1.0
    return (round(dx / n, 6), round(dy / n, 6))


def is_turn(g: nx.DiGraph, a, b, c) -> bool:
    """True if the move a->b->c changes heading (a 90-degree turn on the grid)."""
    if a is None:
        return False
    return g.edges[a, b]["dir"] != g.edges[b, c]["dir"]


def count_turns(g: nx.DiGraph, path, prev=None) -> int:
    if len(path) < 2:
        return 0
    seq = ([prev] if prev is not None else []) + list(path)
    return sum(is_turn(g, a, b, c) for a, b, c in zip(seq, seq[1:], seq[2:]))


def path_time(g, path, prev=None, turn_ticks=2) -> int:
    """Free-flow traversal time in ticks (1 per cell, turns slower)."""
    return (len(path) - 1) + (turn_ticks - 1) * count_turns(g, path, prev)


def topology_stats(g: nx.DiGraph) -> dict:
    n_turn_nodes = sum(
        1 for n in g.nodes
        if any(g.edges[p, n]["dir"] != g.edges[n, s]["dir"]
               for p in g.predecessors(n) for s in g.successors(n))
    )
    return {
        "name": g.graph.get("name", ""),
        "nodes": g.number_of_nodes(),
        "edges": g.number_of_edges(),
        "forks": sum(1 for n in g.nodes if g.out_degree(n) > 1),
        "merges": sum(1 for n in g.nodes if g.in_degree(n) > 1),
        "load_ports": len(g.graph["ports"]),
        "turn_nodes": n_turn_nodes,
        "strongly_connected": nx.is_strongly_connected(g),
    }


def path_diversity(g: nx.DiGraph, n_pairs=200, slack=1.3, cap=30, seed=0) -> float:
    """Mean number of distinct simple routes within `slack` x shortest length."""
    rng = random.Random(seed)
    ports = g.graph["ports"]
    pairs = [p for p in itertools.permutations(ports, 2)]
    rng.shuffle(pairs)
    counts = []
    for s, t in pairs[:n_pairs]:
        best = None
        c = 0
        for p in nx.shortest_simple_paths(g, s, t, weight="length"):
            cost = sum(g.edges[u, v]["length"] for u, v in zip(p, p[1:]))
            if best is None:
                best = cost
            if cost > slack * best or c >= cap:
                break
            c += 1
        counts.append(c)
    return sum(counts) / len(counts)


# --------------------------------------------------------------------------
# v1 prototype topology (rebuilt from the ChatGPT-chat spec)
# --------------------------------------------------------------------------
def build_v1_topology(num_bays=8, nodes_per_bay=20, ring_nodes=16,
                      ring_r=10.0, bay_r=15.0, half=3.0) -> nx.DiGraph:
    g = nx.DiGraph(name="AMHS-v1")
    for i in range(ring_nodes):
        a = 2 * math.pi * i / ring_nodes
        g.add_node(f"R{i}", pos=(ring_r * math.cos(a), ring_r * math.sin(a)), kind="ring")
    for i in range(ring_nodes):
        g.add_edge(f"R{i}", f"R{(i + 1) % ring_nodes}")
    ports = []
    for b in range(num_bays):
        a = 2 * math.pi * (2 * b + 0.5) / ring_nodes
        cx, cy = bay_r * math.cos(a), bay_r * math.sin(a)
        for k in range(nodes_per_bay):
            t = 2 * math.pi * k / nodes_per_bay
            g.add_node(f"B{b}_N{k}", pos=(cx + half * math.cos(t), cy + half * math.sin(t)),
                       kind="bay", bay=b)
        for k in range(nodes_per_bay):
            g.add_edge(f"B{b}_N{k}", f"B{b}_N{(k + 1) % nodes_per_bay}")
        g.add_edge(f"R{2 * b}", f"B{b}_N0")
        g.add_edge(f"B{b}_N4", f"R{(2 * b + 1) % ring_nodes}")
        for k in (7, 12, 17):
            g.nodes[f"B{b}_N{k}"]["port"] = True
            ports.append(f"B{b}_N{k}")
    for n in g.nodes:
        g.nodes[n].setdefault("port", False)
        g.nodes[n].setdefault("bay", -1)
    for u, v in g.edges:
        (x1, y1), (x2, y2) = g.nodes[u]["pos"], g.nodes[v]["pos"]
        g.edges[u, v]["length"] = math.hypot(x2 - x1, y2 - y1)
        g.edges[u, v]["dir"] = _unit((x2 - x1, y2 - y1))
    nodes = sorted(g.nodes)
    g.graph["nodes"] = nodes
    g.graph["index"] = {n: i for i, n in enumerate(nodes)}
    g.graph["ports"] = sorted(ports)
    return g


if __name__ == "__main__":
    for builder in (build_v1_topology, build_topology):
        G = builder()
        print(topology_stats(G))

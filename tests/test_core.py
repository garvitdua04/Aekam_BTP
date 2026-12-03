import networkx as nx
import numpy as np
import pytest

from config import SimConfig, QiEAConfig, GAConfig, CostConfig
from src.layout import build_topology, build_v1_topology, topology_stats, count_turns
from src.fab_env import FabEnvironment
from src.routers.astar import StaticAStar, DynamicAStar, astar
from src.routers.candidates import CandidateGenerator
from src.routers.joint_fitness import JointProblem
from src.routers.joint_router import JointRouter
from src.routers.qiea import AdaptiveQiEA, gray_decode, gray_encode
from src.routers.ga import StandardGA, RandomSearch


@pytest.fixture(scope="module")
def graph():
    return build_topology()


def test_v1_matches_chat_spec():
    s = topology_stats(build_v1_topology())
    assert (s["nodes"], s["edges"], s["forks"], s["load_ports"]) == (176, 192, 16, 24)
    assert s["strongly_connected"]


def test_v2_layout_invariants(graph):
    s = topology_stats(graph)
    assert s["strongly_connected"]
    assert all(abs(d["length"] - 1.0) < 1e-9 for _, _, d in graph.edges(data=True))
    assert s["load_ports"] == 72


@pytest.mark.parametrize("router", [StaticAStar, DynamicAStar])
def test_no_collisions_high_density(graph, router):
    env = FabEnvironment(graph, router(), SimConfig(num_ohts=100, seed=7), check_invariants=True)
    env.run(600)                      # check_invariants asserts every tick
    assert env.get_metrics()["throughput"] > 0


def test_determinism(graph):
    a = FabEnvironment(graph, StaticAStar(), SimConfig(num_ohts=30, seed=3)).run(400)
    b = FabEnvironment(graph, StaticAStar(), SimConfig(num_ohts=30, seed=3)).run(400)
    a.pop("planner_time_s"); b.pop("planner_time_s")
    a.pop("planner_ms_per_tick"); b.pop("planner_ms_per_tick")
    assert a == b


def test_static_astar_is_shortest_when_no_turn_cost(graph):
    env = FabEnvironment(graph, None, SimConfig(num_ohts=1, seed=0))
    ports = graph.graph["ports"]
    for s, t in [(ports[0], ports[40]), (ports[10], ports[60]), (ports[71], ports[3])]:
        p, c = astar(env, s, t, None, lambda n: 0.0, 0.0)
        assert c == nx.shortest_path_length(graph, s, t)
        assert p[0] == s and p[-1] == t


def test_gray_code_roundtrip():
    for i in range(4):
        b1, b0 = gray_encode(i)
        assert gray_decode(b1, b0) == i


def _problem(graph, n=60, seed=4):
    env = FabEnvironment(graph, StaticAStar(), SimConfig(num_ohts=n, seed=seed))
    env.run(200)
    gen = CandidateGenerator(env)
    ids = [o.oid for o in env.ohts.values() if not o.stationary and o.node != o.target]
    return env, JointProblem(env, ids, gen, 60)


def test_candidates_are_valid_routes(graph):
    env, prob = _problem(graph)
    for i, oid in enumerate(prob.ids):
        o = env.ohts[oid]
        for r in prob.routes[i]:
            assert r[0] == o.node and r[-1] == o.target
            assert all(graph.has_edge(u, v) for u, v in zip(r, r[1:]))


@pytest.mark.parametrize("opt", [AdaptiveQiEA(QiEAConfig()), StandardGA(GAConfig(pop_size=10)), RandomSearch()])
def test_optimizers_respect_budget_and_never_worse(graph, opt):
    env, prob = _problem(graph)
    c0 = prob.evaluate(np.zeros((1, prob.N), int))[0][0]
    prob.evals = 0
    r = opt.optimize(prob, 300, np.random.default_rng(0))
    assert prob.evals <= 300
    assert r["best_cost"] <= c0 + 1e-9
    assert np.all(r["best"] < prob.k)
    for oid, p in prob.paths(r["best"]).items():
        assert p[0] == env.ohts[oid].node


def test_fitness_detects_conflict(graph):
    # two vehicles placed so that their shortest routes overlap in space-time
    env = FabEnvironment(graph, None, SimConfig(num_ohts=2, seed=0))
    row = [n for n in graph.graph["nodes"] if n[1] == 6 and 3 <= n[0] <= 30]   # east-bound top row
    a, b = env.ohts[0], env.ohts[1]
    a.node, a.prev, a.target, a.state = (12, 6), (11, 6), (30, 6), "TO_PICKUP"
    b.node, b.prev, b.target, b.state = (13, 6), (12, 6), (30, 6), "TO_PICKUP"
    gen = CandidateGenerator(env)
    prob = JointProblem(env, [0, 1], gen, 30)
    # b is ahead of a: no free-flow clash, but if b is stationary it must clash
    b.state, b.timer = "LOADING", 20
    prob2 = JointProblem(env, [0], gen, 30)
    _, conf = prob2.evaluate(np.zeros((1, 1), int))
    assert conf[0] >= 1


def test_joint_router_runs_without_collisions(graph):
    r = JointRouter(AdaptiveQiEA(QiEAConfig()), budget=100)
    env = FabEnvironment(graph, r, SimConfig(num_ohts=60, seed=2), check_invariants=True)
    env.run(200)
    assert r.log and env.get_metrics()["throughput"] > 0

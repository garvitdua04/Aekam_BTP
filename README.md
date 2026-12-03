# AMHS-QiEA: joint OHT path planning with a Quantum-inspired Evolutionary Algorithm

B.Tech Project, Department of Physics, IIT Patna (supervisor: Prof. A. D. Thakur).

## Layout

```
config.py                     all parameters (dataclasses)
src/layout.py                 v2 unit-cell fab topology (+ v1 prototype for comparison)
src/fab_env.py                discrete-time OHT simulator (collisions, jobs, dwell/congestion, faults)
src/visualizer.py             side-by-side animated renderer (GIF)
src/routers/astar.py          Static A*, Dynamic (congestion-aware) A*
src/routers/candidates.py     k candidate routes per vehicle (Yen, cached)
src/routers/joint_fitness.py  joint multi-OHT problem (MCKP) + vectorised space-time fitness
src/routers/qiea.py           Adaptive QiEA (warm start, adaptive rotation, FGM copula)
src/routers/ga.py             Standard GA, random search
src/routers/joint_router.py   rolling-horizon wrapper that runs a joint optimiser in the simulator
experiments/e1..e4_*.py       experiments; make_figures.py builds every figure + stats table
tests/                        pytest suite (invariants, determinism, optimality, budgets)
```

## Reproduce everything

```bash
python -m venv .venv && .venv/Scripts/activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m experiments.e1_topology               # topology + route diversity
python -m experiments.e2_optimizer_benchmark    # QiEA vs GA vs random, ablation (~2 min, parallel)
python -m experiments.e3_closed_loop            # closed-loop 10..100 OHTs, 4 routers, 5 seeds
python -m experiments.e4_fault_scenario         # stalled vehicle on the spine
python -m experiments.make_figures              # results/figures/*.png|pdf, results/*_summary.csv
python -m src.visualizer                        # results/figures/demo_fault.gif
```

All runs are seeded; every number in the slides traces to a CSV in `results/`.

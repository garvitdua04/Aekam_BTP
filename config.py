"""
AMHS-QiEA configuration (v2).

All tunable parameters live here as dataclasses so that every experiment
records exactly which settings produced its numbers. The legacy module-level
constants (ALPHA, BETA, ETA, ...) from the v1 prototype are kept as aliases.
"""
from dataclasses import dataclass, field, asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"
FIGURES_DIR = RESULTS_DIR / "figures"


@dataclass(frozen=True)
class LayoutConfig:
    bays_per_side: int = 6        # bays above and below the central spine
    bay_width: int = 4            # cells between the up-lane and down-lane
    bay_height: int = 12          # cells of the bay ladder
    bay_gap: int = 3              # spine cells between neighbouring bays
    spine_rows: int = 4           # one-way rows of the interbay mesh (alternating E/W)
    col_pitch: int = 4            # spacing of one-way N/S connector columns
    rungs: tuple = (4, 8)         # heights of the intra-bay bypass rungs
    ports_per_side: int = 3       # load ports on each vertical lane of a bay


@dataclass(frozen=True)
class CostConfig:
    alpha: float = 2.0            # vibration penalty per 90-degree turn
    beta: float = 6.0             # congestion penalty (ticks) per fully congested cell
    gamma: float = 4.0            # predicted delay (ticks) per space-time conflict
    turn_ticks: int = 2           # a turning move takes this many ticks (slow-down)
    conflict_discount: float = 0.97   # far-future conflicts are less certain


@dataclass(frozen=True)
class SimConfig:
    num_ohts: int = 20
    seed: int = 42
    load_ticks: int = 3           # hoist time at pickup / drop-off
    job_rate_per_oht: float = 0.012   # Poisson job arrivals per tick per vehicle
    ema_decay: float = 0.95       # congestion memory (EMA of blocked-at-cell)
    eta: float = 1.0              # dwell increment per blocked tick (Ao et al.)
    long_block_ticks: int = 30    # a vehicle blocked this long counts as a stall event


@dataclass(frozen=True)
class JointConfig:
    k_routes: int = 4             # candidate routes per vehicle (2 Q-bits)
    k_generate: int = 6           # Yen paths generated before keeping the best k
    horizon: int = 60             # space-time look-ahead (ticks)
    epoch_ticks: int = 10         # rolling-horizon re-optimisation period


@dataclass(frozen=True)
class QiEAConfig:
    pop_size: int = 10
    generations: int = 30
    dtheta_max: float = 0.05 * 3.141592653589793
    dtheta_min: float = 0.005 * 3.141592653589793
    eps: float = 0.005            # Q-bit probabilities clamped to [eps, 1-eps]
    resuperpose: float = 0.0      # optional: pull yielding vehicles' Q-bits toward pi/4
                                  # (explored variant; hurt in the BTP-1 ablation)
    group_size: int = 5           # local-migration group (Han & Kim 2002)
    global_migration: int = 5     # generations between global migrations
    warm_start: bool = True
    adaptive: bool = True
    copula: bool = True
    copula_theta: float = -1.0    # FGM anti-correlation (van Dam et al. 2021)
    warm_k: float = 8.0           # logistic steepness
    warm_c: float = 1.0           # logistic offset constant


@dataclass(frozen=True)
class GAConfig:
    pop_size: int = 30
    generations: int = 10
    crossover_rate: float = 0.9
    tournament: int = 2
    elitism: int = 1


def to_dict(*cfgs):
    out = {}
    for c in cfgs:
        out.update({f"{type(c).__name__}.{k}": v for k, v in asdict(c).items()})
    return out


# ---- legacy aliases (v1 prototype names) -------------------------------
ALPHA = CostConfig.alpha
BETA = CostConfig.beta
ETA = SimConfig.eta
NUM_OHTS = SimConfig.num_ohts
DT = 1.0

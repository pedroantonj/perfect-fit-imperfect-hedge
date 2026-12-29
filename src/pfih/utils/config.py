"""Experiment configuration loaded from TOML (stdlib only, no extra deps)."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from pfih.models.heston import HestonParams


@dataclass(frozen=True)
class MarketConfig:
    spot: float
    rate: float
    div_yield: float
    drift: float  # real-world drift mu (measure P), used to simulate paths


@dataclass(frozen=True)
class OptionConfig:
    moneyness: list[float]  # K / S0
    maturities: list[float]  # years


@dataclass(frozen=True)
class HedgingConfig:
    rebalances: list[int]  # N, number of rebalancing dates
    n_sim_steps: int  # fine simulation grid; every N in `rebalances` must divide it
    cost_rate: float  # primary proportional transaction cost (0 = none)
    secondary_cost_rate: float  # cost level for the secondary analysis


@dataclass(frozen=True)
class RunConfig:
    seed: int
    n_paths: int


@dataclass(frozen=True)
class ExperimentConfig:
    market: MarketConfig
    heston: HestonParams
    option: OptionConfig
    hedging: HedgingConfig
    run: RunConfig


def load_config(path: str | Path) -> ExperimentConfig:
    """Parse a TOML file into a validated, immutable ExperimentConfig."""
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    cfg = ExperimentConfig(
        market=MarketConfig(**raw["market"]),
        heston=HestonParams(**raw["heston"]),
        option=OptionConfig(**raw["option"]),
        hedging=HedgingConfig(**raw["hedging"]),
        run=RunConfig(**raw["run"]),
    )
    _validate(cfg)
    return cfg


def _validate(cfg: ExperimentConfig) -> None:
    h = cfg.heston
    if min(h.v0, h.kappa, h.theta, h.xi) <= 0:
        raise ValueError("Heston v0, kappa, theta, xi must be positive")
    if not -1.0 < h.rho < 1.0:
        raise ValueError("Heston rho must be in (-1, 1)")
    if cfg.market.spot <= 0:
        raise ValueError("spot must be positive")
    if cfg.hedging.cost_rate < 0:
        raise ValueError("cost_rate must be non-negative")
    if cfg.run.n_paths <= 0 or any(n <= 0 for n in cfg.hedging.rebalances):
        raise ValueError("n_paths and rebalances must be positive")
    if any(cfg.hedging.n_sim_steps % n for n in cfg.hedging.rebalances):
        raise ValueError("every rebalance count must divide n_sim_steps")

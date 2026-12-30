"""Daily delta hedge of a short BTC call with the perpetual, in USD.

The perpetual is treated as a linear contract. r = 0. The forward used for the delta is
the perpetual price plus the sale-day basis, decaying linearly to zero at expiry.
Parameters and variance are those of the sale day. Delta is taken with respect to the
forward and the same number of units is held in the perpetual.
"""

from dataclasses import dataclass

import numpy as np

from pfih.hedging.delta_hedge import BSDelta, HestonDelta, MinVarianceDelta
from pfih.models import heston as hs

STRATEGIES = ("bs", "heston", "minvar")
COST_RATE = 0.00035  # per traded notional: taker_commission of BTC-PERPETUAL (2026-12-30)
DAYS_PER_YEAR = 365.0


@dataclass(frozen=True)
class Case:
    premium: float            # USD, received at the sale
    strike: float
    forward0: float
    perp: np.ndarray          # perpetual at 08:00, sale date to expiry date (N + 1)
    funding: np.ndarray       # USD paid by a long of 1 BTC in each of the N days
    delivery: float           # settlement price at expiry


@dataclass(frozen=True)
class Outcome:
    gross: float    # P&L of the seller without costs or funding
    funding: float  # paid (positive) by the hedge
    costs: float

    @property
    def net(self) -> float:
        return self.gross - self.funding - self.costs


def daily_forward(perp: np.ndarray, forward0: float) -> np.ndarray:
    n = len(perp) - 1
    return perp + (forward0 - perp[0]) * np.arange(n, -1, -1) / n


def strategy(name: str, strike: float, sigma: float, params: hs.HestonParams):
    if name == "bs":
        return BSDelta(strike, 0.0, 0.0, sigma)
    cls = {"heston": HestonDelta, "minvar": MinVarianceDelta}[name]
    return cls(strike, 0.0, 0.0, params)


def deltas(name: str, forward: np.ndarray, strike: float, tau: np.ndarray, sigma: float,
           params: hs.HestonParams) -> np.ndarray:
    """Delta per date. Called in moneyness (strike 1); delta is scale invariant."""
    v = np.full(forward.shape, params.v0)
    units, _ = strategy(name, 1.0, sigma, params).decide(forward / strike, v, tau)
    return np.asarray(units, float)


def settle(case: Case, units: np.ndarray, cost_rate: float = COST_RATE) -> Outcome:
    """P&L of holding `units[i]` perpetuals from date i to date i + 1."""
    trades = np.abs(np.diff(units, prepend=0.0))
    costs = cost_rate * (np.sum(trades * case.perp[:-1]) + abs(units[-1]) * case.perp[-1])
    gross = (case.premium + np.sum(units * np.diff(case.perp))
             - max(case.delivery - case.strike, 0.0))
    return Outcome(float(gross), float(np.sum(units * case.funding)), float(costs))


def hedge(case: Case, name: str, sigma: float, params: hs.HestonParams,
          cost_rate: float = COST_RATE) -> Outcome:
    n = len(case.perp) - 1
    forward = daily_forward(case.perp, case.forward0)[:-1]
    tau = np.arange(n, 0, -1) / DAYS_PER_YEAR
    return settle(case, deltas(name, forward, case.strike, tau, sigma, params), cost_rate)


def rmse(errors: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(errors))))


def paired_difference(errors_a, errors_b, months, seed: int = 12345, n_boot: int = 10000,
                      alpha: float = 0.05) -> tuple[float, float, float]:
    """RMSE(a) - RMSE(b) on the same cases, with a bootstrap interval resampling months."""
    a, b, months = np.asarray(errors_a), np.asarray(errors_b), np.asarray(months)
    groups = [np.flatnonzero(months == m) for m in np.unique(months)]
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(n_boot):
        idx = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        draws.append(rmse(a[idx]) - rmse(b[idx]))
    low, high = np.quantile(draws, [alpha / 2, 1 - alpha / 2])
    return rmse(a) - rmse(b), float(low), float(high)

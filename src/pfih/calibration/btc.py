"""Heston calibration to one day of BTC option trades.

Everything is priced on the forward of each expiry with r = q = 0, so the repository's
pricers are evaluated with spot = F and no drift (Black-76 for Black-Scholes). Prices are
homogeneous in (F, K), so Heston is called with spot = F/K and strike 1.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from pfih.models import black_scholes as bs
from pfih.models import heston as hs
from pfih.utils.seeding import make_rng

NAMES = ("v0", "kappa", "theta", "xi", "rho")
LOWER = np.array([0.01, 0.1, 0.01, 0.05, -0.99])
UPPER = np.array([4.0, 20.0, 4.0, 10.0, 0.99])
SEED = 12345
N_STARTS = 5
# Vega floor, as a fraction of the at-the-money vega: stops far wings from dominating.
VEGA_FLOOR = 0.01
FAILED_RESIDUAL = 10.0


@dataclass(frozen=True)
class Quote:
    forward: float
    strike: float
    tau: float  # years
    iv: float   # decimal
    is_call: bool


@dataclass(frozen=True)
class Calibration:
    params: hs.HestonParams
    rmse_iv: float  # root mean square of (model price - market price) / market vega
    n_options: int
    at_bound: tuple[str, ...]
    feller: bool


def _arrays(quotes):
    f, k, t, iv = (np.array([getattr(q, a) for q in quotes], float)
                   for a in ("forward", "strike", "tau", "iv"))
    call = np.array([q.is_call for q in quotes])
    market = np.array([bs.price(q.forward, q.strike, q.tau, 0.0, 0.0, q.iv, q.is_call)
                       for q in quotes])
    atm_vega = f * np.sqrt(t) / np.sqrt(2.0 * np.pi)
    vega = np.maximum(bs.vega(f, k, t, 0.0, 0.0, iv), VEGA_FLOOR * atm_vega)
    return f, k, t, call, market, vega


def model_prices(forward, strike, tau, is_call, params: hs.HestonParams):
    """Heston prices on the forward, vectorised over quotes."""
    moneyness = forward / strike
    v = np.full(moneyness.shape, params.v0)
    calls = strike * hs.price(moneyness, 1.0, tau, 0.0, 0.0, v, params)
    return np.where(is_call, calls, calls - forward + strike)


def iv_rmse(quotes: list[Quote], sigma: float) -> float:
    """Same error measure as the calibration, for one Black-Scholes volatility."""
    f, k, t, call, market, vega = _arrays(quotes)
    model = np.array([bs.price(q.forward, q.strike, q.tau, 0.0, 0.0, sigma, q.is_call)
                      for q in quotes])
    return float(np.sqrt(np.mean(((model - market) / vega) ** 2)))


def calibrate(quotes: list[Quote], seed: int = SEED, n_starts: int = N_STARTS) -> Calibration:
    """Least squares on the approximate implied-volatility error, from several starts."""
    if len(quotes) < len(NAMES):
        raise ValueError("fewer quotes than parameters")
    f, k, t, call, market, vega = _arrays(quotes)

    def residuals(x):
        try:
            model = model_prices(f, k, t, call, hs.HestonParams(*x))
        except hs.QuadratureError:
            return np.full(len(quotes), FAILED_RESIDUAL)
        return (model - market) / vega

    level = float(np.clip(np.median([q.iv for q in quotes]) ** 2, 0.02, 3.0))
    rng = make_rng(seed)
    starts = [np.array([level, 2.0, level, 1.0, -0.3])]
    low, high = [0.02, 0.5, 0.02, 0.3, -0.8], [2.0, 8.0, 2.0, 4.0, 0.5]
    starts += [rng.uniform(low, high) for _ in range(n_starts - 1)]

    best = min((least_squares(residuals, x0, bounds=(LOWER, UPPER), diff_step=1e-5,
                              x_scale=[0.3, 3.0, 0.3, 1.5, 0.4], max_nfev=200)
                for x0 in starts), key=lambda s: s.cost)
    params = hs.HestonParams(*map(float, best.x))
    edge = 1e-3 * (UPPER - LOWER)
    hit = (best.x - LOWER < edge) | (UPPER - best.x < edge)
    return Calibration(
        params=params,
        rmse_iv=float(np.sqrt(np.mean(best.fun**2))),
        n_options=len(quotes),
        at_bound=tuple(n for n, h in zip(NAMES, hit) if h),
        feller=bool(params.feller_satisfied),
    )

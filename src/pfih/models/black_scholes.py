"""Black-Scholes-Merton European option pricing."""

import math

import numpy as np
from scipy.optimize import brentq
from scipy.special import ndtr


def _norm_cdf(x: float) -> float:
    """Standard normal CDF, N(x) = 0.5 * erfc(-x / sqrt(2))."""
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def price(spot: float, strike: float, maturity: float, rate: float,
          div_yield: float, vol: float, is_call: bool = True) -> float:
    """Return the price of a European option (maturity in years).

    Closed form under geometric Brownian motion with continuous dividend
    yield q (see docs/theory.md, section 3):

        C = S e^{-qT} N(d1) - K e^{-rT} N(d2)
        P = K e^{-rT} N(-d2) - S e^{-qT} N(-d1)
        d1 = [ln(S/K) + (r - q + vol^2/2) T] / (vol sqrt(T)),  d2 = d1 - vol sqrt(T)
    """
    disc_spot = spot * math.exp(-div_yield * maturity)
    disc_strike = strike * math.exp(-rate * maturity)

    # Degenerate limits: no time or no randomness left, the payoff is
    # deterministic given the forward, so price = discounted intrinsic value.
    if maturity <= 0.0 or vol <= 0.0:
        intrinsic = disc_spot - disc_strike if is_call else disc_strike - disc_spot
        return max(intrinsic, 0.0)

    sd = vol * math.sqrt(maturity)
    d1 = (math.log(spot / strike) + (rate - div_yield + 0.5 * vol**2) * maturity) / sd
    d2 = d1 - sd

    if is_call:
        return disc_spot * _norm_cdf(d1) - disc_strike * _norm_cdf(d2)
    return disc_strike * _norm_cdf(-d2) - disc_spot * _norm_cdf(-d1)


# ---------------------------------------------------------------------------
# Vectorised Greeks and implied volatility (docs/theory.md, sections 3-4)
# ---------------------------------------------------------------------------

def _d1(spot, strike, maturity, rate, div_yield, vol):
    sd = vol * np.sqrt(maturity)
    return (np.log(spot / strike) + (rate - div_yield + 0.5 * vol**2) * maturity) / sd


def delta(spot, strike, maturity, rate, div_yield, vol, is_call: bool = True):
    """BS delta, vectorised over `spot`. Requires maturity > 0 and vol > 0."""
    d1 = _d1(spot, strike, maturity, rate, div_yield, vol)
    disc = np.exp(-div_yield * maturity)
    return disc * ndtr(d1) if is_call else -disc * ndtr(-d1)


def gamma(spot, strike, maturity, rate, div_yield, vol):
    """BS gamma (same for calls and puts)."""
    d1 = _d1(spot, strike, maturity, rate, div_yield, vol)
    pdf = np.exp(-0.5 * d1**2) / np.sqrt(2.0 * np.pi)
    return np.exp(-div_yield * maturity) * pdf / (spot * vol * np.sqrt(maturity))


def vega(spot, strike, maturity, rate, div_yield, vol):
    """BS vega, derivative of the price with respect to vol (not variance)."""
    d1 = _d1(spot, strike, maturity, rate, div_yield, vol)
    pdf = np.exp(-0.5 * d1**2) / np.sqrt(2.0 * np.pi)
    return spot * np.exp(-div_yield * maturity) * pdf * np.sqrt(maturity)


def implied_vol(target_price: float, spot: float, strike: float, maturity: float,
                rate: float, div_yield: float, is_call: bool = True,
                lo: float = 1e-6, hi: float = 5.0) -> float:
    """Invert BS for the volatility (Brent root-finder; price is increasing in vol).

    Raises ValueError if the price is outside the no-arbitrage bounds.
    """
    def f(v: float) -> float:
        return price(spot, strike, maturity, rate, div_yield, v, is_call) - target_price

    if f(lo) > 0 or f(hi) < 0:
        raise ValueError("price outside no-arbitrage bounds for vol in [lo, hi]")
    return brentq(f, lo, hi, xtol=1e-12, rtol=1e-12)

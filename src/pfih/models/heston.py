"""Heston (1993) stochastic volatility model: European option pricing by Fourier.

Implements docs/theory.md section 6: Gil-Pelaez inversion with the "Little
Heston Trap" characteristic function, vectorised over (spot, variance, maturity)
with a Gauss-Legendre rule whose upper limit adapts to each maturity.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class HestonParams:
    """Risk-neutral Heston parameters. `v0` is the initial variance."""

    v0: float
    kappa: float
    theta: float
    xi: float
    rho: float

    @property
    def feller_satisfied(self) -> bool:
        return 2.0 * self.kappa * self.theta >= self.xi**2


_GL_CACHE: dict[int, tuple[np.ndarray, np.ndarray]] = {}


def _gauss_legendre_01(n: int) -> tuple[np.ndarray, np.ndarray]:
    """Nodes and weights of the n-point Gauss-Legendre rule on [0, 1]."""
    if n not in _GL_CACHE:
        x, w = np.polynomial.legendre.leggauss(n)
        _GL_CACHE[n] = (0.5 * (x + 1.0), 0.5 * w)
    return _GL_CACHE[n]


def _cd(u, tau, p: HestonParams):
    """C(u,tau), D(u,tau) of the Heston characteristic function (Little Trap form)."""
    kappa, theta, xi, rho = p.kappa, p.theta, p.xi, p.rho
    a = kappa - 1j * rho * xi * u
    d = np.sqrt(a * a + xi**2 * (1j * u + u * u))
    g = (a - d) / (a + d)
    e = np.exp(-d * tau)
    c = (kappa * theta / xi**2) * ((a - d) * tau - 2.0 * np.log((1.0 - g * e) / (1.0 - g)))
    dd = ((a - d) / xi**2) * (1.0 - e) / (1.0 - g * e)
    return c, dd


def _upper_limit(v, tau, p: HestonParams, cutoff: float = 12.0):
    """Integration upper limit: the integrand decays like exp(-vbar*tau*u^2/2)."""
    vbar = p.theta + (v - p.theta) * (1.0 - np.exp(-p.kappa * tau)) / (p.kappa * tau)
    return cutoff / np.sqrt(np.maximum(vbar, 1e-4) * tau)


def _probabilities(spot, strike, tau, rate, div_yield, v, p: HestonParams, n: int):
    """Return P1, P2 and their derivatives with respect to the variance v."""
    spot, v, tau = np.broadcast_arrays(
        np.asarray(spot, float), np.asarray(v, float), np.asarray(tau, float))
    x = np.log(spot / strike)
    m = (x + (rate - div_yield) * tau)[..., None]  # log-forward moneyness
    nodes, weights = _gauss_legendre_01(n)
    upper = _upper_limit(v, tau, p)[..., None]
    u = upper * nodes  # (..., n), real and > 0
    w = upper * weights
    vv = v[..., None]
    tt = tau[..., None]

    c2, d2 = _cd(u, tt, p)
    phi2 = np.exp(1j * u * m + c2 + d2 * vv)
    integrand2 = phi2 / (1j * u)

    c1, d1 = _cd(u - 1j, tt, p)
    c0, d0 = _cd(-1j + 0.0 * u, tt, p)
    phi1 = np.exp(1j * u * m + c1 - c0 + (d1 - d0) * vv)
    integrand1 = phi1 / (1j * u)

    def integ(f):
        return np.sum(f.real * w, axis=-1) / np.pi

    p2 = 0.5 + integ(integrand2)
    p1 = 0.5 + integ(integrand1)
    dp2 = integ(integrand2 * d2)
    dp1 = integ(integrand1 * (d1 - d0))
    return p1, p2, dp1, dp2


def price(spot, strike, maturity, rate, div_yield, v, params: HestonParams,
          is_call: bool = True, n: int = 64):
    """Heston price of a European option. Vectorised over spot, v, maturity (> 0)."""
    p1, p2, _, _ = _probabilities(spot, strike, maturity, rate, div_yield, v, params, n)
    disc_s = np.asarray(spot) * np.exp(-div_yield * np.asarray(maturity))
    disc_k = strike * np.exp(-rate * np.asarray(maturity))
    call = disc_s * p1 - disc_k * p2
    return call if is_call else call - disc_s + disc_k


def delta(spot, strike, maturity, rate, div_yield, v, params: HestonParams,
          is_call: bool = True, n: int = 64):
    """Heston delta, dV/dS = exp(-q tau) P1 for a call."""
    p1, _, _, _ = _probabilities(spot, strike, maturity, rate, div_yield, v, params, n)
    d_call = np.exp(-div_yield * np.asarray(maturity)) * p1
    return d_call if is_call else d_call - np.exp(-div_yield * np.asarray(maturity))


def delta_and_variance_sensitivity(spot, strike, maturity, rate, div_yield, v,
                                   params: HestonParams, n: int = 64):
    """Call delta and dV/dv from a single Fourier evaluation (cheaper than two calls)."""
    p1, _, dp1, dp2 = _probabilities(spot, strike, maturity, rate, div_yield, v, params, n)
    spot = np.asarray(spot, float)
    tau = np.asarray(maturity, float)
    d = np.exp(-div_yield * tau) * p1
    vs = spot * np.exp(-div_yield * tau) * dp1 - strike * np.exp(-rate * tau) * dp2
    return d, vs


def variance_sensitivity(spot, strike, maturity, rate, div_yield, v,
                         params: HestonParams, n: int = 64):
    """dV/dv (sensitivity to the *variance* state), same for calls and puts."""
    _, _, dp1, dp2 = _probabilities(spot, strike, maturity, rate, div_yield, v, params, n)
    spot = np.asarray(spot, float)
    tau = np.asarray(maturity, float)
    return spot * np.exp(-div_yield * tau) * dp1 - strike * np.exp(-rate * tau) * dp2

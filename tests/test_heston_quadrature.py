"""Accuracy tests for the Fourier quadrature, including hard (extreme) states.

The reference uses scipy.integrate.quad (adaptive Gauss-Kronrod, scipy.integrate.quad_vec) instead of
Gauss-Legendre, with the same characteristic function (which is validated
separately against Black-Scholes and Monte Carlo in test_heston.py).
"""

import numpy as np
import pytest
from scipy.integrate import quad_vec

from pfih.models import heston as hs

R, Q = 0.02, 0.0
BASE = hs.HestonParams(0.04, 2.0, 0.04, 0.3, -0.7)
HIGHVOL = hs.HestonParams(0.04, 3.0, 0.04, 0.45, -0.7)

# (params, strike, spot, v, tau): short maturity, far from the strike, tiny variance
HARD_STATES = [
    (BASE, 100.0, 116.0, 0.0044, 0.0083),
    (BASE, 100.0, 116.46, 0.0038, 0.0062),
    (BASE, 100.0, 95.0, 0.002, 0.004),
    (HIGHVOL, 90.0, 117.2, 0.001, 0.004),
    (HIGHVOL, 90.0, 100.0, 0.04, 0.25),
    (BASE, 110.0, 100.0, 0.04, 0.0833),
]


def quad_reference(spot, strike, tau, v, p, cutoff=16.0):
    """P1, P2, dP1/dv, dP2/dv by adaptive Gauss-Kronrod (quad_vec) on [0, U]."""
    m = np.log(spot / strike) + (R - Q) * tau
    vbar = p.theta + (v - p.theta) * (1 - np.exp(-p.kappa * tau)) / (p.kappa * tau)
    upper = cutoff / np.sqrt(max(vbar, 1e-4) * tau)
    c0, d0 = hs._cd(-1j, tau, p)

    def f(u):
        c2, d2 = hs._cd(u, tau, p)
        c1, d1 = hs._cd(u - 1j, tau, p)
        ph = np.exp(1j * u * m) / (1j * u)
        g2 = ph * np.exp(c2 + d2 * v)
        g1 = ph * np.exp(c1 - c0 + (d1 - d0) * v)
        return np.array([g1.real, g2.real, (g1 * (d1 - d0)).real, (g2 * d2).real])

    val, _ = quad_vec(f, 0.0, upper, epsabs=1e-9, epsrel=1e-9, limit=5000, norm="max")
    p1, p2, dp1, dp2 = val / np.pi
    return 0.5 + p1, 0.5 + p2, dp1, dp2


@pytest.mark.parametrize("p,strike,spot,v,tau", HARD_STATES)
def test_converged_quadrature_matches_quad_on_hard_states(p, strike, spot, v, tau):
    hs.clear_cache()
    got = hs._probabilities(np.array([spot]), strike, np.array([tau]), R, Q, np.array([v]), p)
    ref = quad_reference(spot, strike, tau, v, p)
    obs_got = hs._observables([g[0] for g in got], spot, strike, tau, R, Q)
    obs_ref = hs._observables(ref, spot, strike, tau, R, Q)
    for g, r, (atol, rtol) in zip(obs_got, obs_ref, (hs.TOL_PRICE, hs.TOL_DELTA, hs.TOL_VAR_SENS)):
        assert g == pytest.approx(r, abs=10 * atol, rel=10 * rtol)


def test_truncation_error_is_negligible():
    """Raising the integration limit U (CUTOFF 12 -> 16 -> 20) must not change results."""
    spot = np.array([85.0, 100.0, 116.0])
    v = np.array([0.04, 0.04, 0.0044])
    tau = np.array([0.0833, 0.25, 0.0083])
    results = {}
    old = hs.CUTOFF
    try:
        for cut in (12.0, 16.0, 20.0):
            hs.CUTOFF = cut
            hs.clear_cache()
            results[cut] = hs._observables(
                hs._probabilities(spot, 100.0, tau, R, Q, v, BASE), spot, 100.0, tau, R, Q)
    finally:
        hs.CUTOFF = old
        hs.clear_cache()
    for a, b, (atol, rtol) in zip(results[12.0], results[20.0],
                                  (hs.TOL_PRICE, hs.TOL_DELTA, hs.TOL_VAR_SENS)):
        assert np.all(np.abs(a - b) <= 10 * (atol + rtol * np.abs(b)))


def test_raises_instead_of_returning_unconverged_values(monkeypatch):
    monkeypatch.setattr(hs, "MAX_NODES", 128)
    hs.clear_cache()
    with pytest.raises(hs.QuadratureError):
        hs.price(np.array([116.0]), 100.0, 0.0083, R, Q, np.array([0.0044]), BASE)
    hs.clear_cache()


def test_cache_returns_identical_values():
    hs.clear_cache()
    s, v, t = np.array([100.0, 104.0]), np.array([0.04, 0.05]), 0.25
    a = hs.delta(s, 100.0, t, R, Q, v, BASE)
    b = hs.delta_and_variance_sensitivity(s, 100.0, t, R, Q, v, BASE)[0]
    assert np.array_equal(a, b)


def test_regression_state_that_broke_the_2048_node_cap():
    """Exact state from the first quadrature validation failure (2026-12-29).

    Last hedging date before expiry (k=159, tau = T/160), variance truncated to 0,
    deep in the money: the integral needs ~8192 nodes. A cap of 2048 nodes gave
    errors of 3e-2 (price), 1.1e-3 (delta) and 5e2 (dV/dv). Simulation: HIGHVOL
    parameters, K=90, 5000 paths, SeedSequence(1).spawn(64)[19], 960 steps.
    """
    spot, v, tau, strike = 118.03916341983673, 0.0, 0.0015624999999999944, 90.0
    s, vv, t = np.array([spot]), np.array([v]), np.array([tau])
    hs.clear_cache()
    got = hs._observables([x[0] for x in hs._probabilities(s, strike, t, R, Q, vv, HIGHVOL)],
                          spot, strike, tau, R, Q)
    # Analytical benchmark (independent of any quadrature): with v = 0 and a few hours
    # to expiry, a call 31% in the money is worth its discounted intrinsic value,
    # with delta 1 and no sensitivity to the variance.
    # The pricer must be within its own declared accuracy (TOL_*) of the exact values.
    assert got[0] == pytest.approx(spot - strike * np.exp(-R * tau), abs=hs.TOL_PRICE[0])
    assert got[1] == pytest.approx(1.0, abs=hs.TOL_DELTA[0])
    assert abs(got[2]) < hs.TOL_VAR_SENS[0]
    capped = hs._observables(
        [x[0] for x in hs._probabilities_fixed(s, strike, t, R, Q, vv, HIGHVOL, 2048)],
        spot, strike, tau, R, Q)
    assert abs(capped[2]) > 1.0  # the old rule is badly wrong here (dV/dv should be ~0)

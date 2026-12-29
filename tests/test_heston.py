import numpy as np
import pytest

from pfih.models import black_scholes as bs
from pfih.models import heston as hs
from pfih.models.heston_sim import simulate

P = hs.HestonParams(v0=0.04, kappa=2.0, theta=0.04, xi=0.3, rho=-0.7)
R, Q = 0.02, 0.01


def test_limit_to_black_scholes_when_vol_of_vol_vanishes():
    p = hs.HestonParams(v0=0.04, kappa=2.0, theta=0.04, xi=0.01, rho=0.0)  # rho != 0 gives an O(rho*xi) skew, not O(xi^2)
    for k in (90.0, 100.0, 110.0):
        h = hs.price(100.0, k, 0.5, R, Q, 0.04, p)
        assert h == pytest.approx(bs.price(100.0, k, 0.5, R, Q, 0.2), abs=5e-4)


def test_put_call_parity_and_monotone_in_strike():
    c = hs.price(100.0, 95.0, 0.5, R, Q, 0.04, P, True)
    pu = hs.price(100.0, 95.0, 0.5, R, Q, 0.04, P, False)
    assert c - pu == pytest.approx(100.0 * np.exp(-Q * 0.5) - 95.0 * np.exp(-R * 0.5), abs=1e-10)
    prices = [float(hs.price(100.0, k, 0.5, R, Q, 0.04, P)) for k in (80, 90, 100, 110, 120)]
    assert all(a > b for a, b in zip(prices, prices[1:]))


@pytest.mark.parametrize("tau", [0.01, 0.0833, 0.5, 2.0])
def test_converged_quadrature_matches_wide_fixed_rule(tau):
    """Default (converged) price vs a fixed 2048-node rule on a doubled integration range."""
    spot, v = np.array([100.0]), np.array([0.04])
    a = float(hs.price(spot, 95.0, tau, R, Q, v, P)[0])
    p1, p2, _, _ = hs._probabilities_fixed(spot, 95.0, np.array([tau]), R, Q, v, P, 2048, umult=2.0)
    b = float((spot * np.exp(-Q * tau) * p1 - 95.0 * np.exp(-R * tau) * p2)[0])
    assert a == pytest.approx(b, abs=2e-8)


def test_delta_and_variance_sensitivity_match_finite_differences():
    f = lambda s: hs.price(s, 100.0, 0.25, R, Q, 0.05, P)
    h = 1e-3
    assert hs.delta(100.0, 100.0, 0.25, R, Q, 0.05, P) == pytest.approx(
        (f(100 + h) - f(100 - h)) / (2 * h), abs=1e-6)
    g = lambda v: hs.price(100.0, 100.0, 0.25, R, Q, v, P)
    hv = 1e-5
    assert hs.variance_sensitivity(100.0, 100.0, 0.25, R, Q, 0.05, P) == pytest.approx(
        (g(0.05 + hv) - g(0.05 - hv)) / (2 * hv), rel=1e-5)


def test_fourier_price_agrees_with_monte_carlo():
    rng = np.random.default_rng(123)
    s, _ = simulate(P, 100.0, R - Q, 0.5, 200, 200_000, rng)
    payoff = np.exp(-R * 0.5) * np.maximum(s[:, -1] - 100.0, 0.0)
    se = payoff.std(ddof=1) / np.sqrt(len(payoff))
    exact = float(hs.price(100.0, 100.0, 0.5, R, Q, 0.04, P))
    # tolerance: 4 standard errors plus a small allowance for Euler bias
    assert abs(payoff.mean() - exact) < 4 * se + 0.03


JUMPS = hs.JumpParams(lam=0.4, mean=-0.12, std=0.15)


def test_zero_intensity_jumps_reproduce_heston():
    zero = hs.JumpParams(lam=0.0, mean=-0.1, std=0.2)
    a = hs.price(np.array([100.0]), 100.0, 0.5, R, Q, np.array([0.04]), P)
    b = hs.price(np.array([100.0]), 100.0, 0.5, R, Q, np.array([0.04]), P, jumps=zero)
    assert float(a[0]) == pytest.approx(float(b[0]), abs=1e-9)


def test_bates_fourier_price_agrees_with_monte_carlo():
    rng = np.random.default_rng(321)
    s, _ = simulate(P, 100.0, R - Q, 0.5, 200, 200_000, rng, jumps=JUMPS)
    payoff = np.exp(-R * 0.5) * np.maximum(s[:, -1] - 100.0, 0.0)
    se = payoff.std(ddof=1) / np.sqrt(len(payoff))
    exact = float(hs.price(np.array([100.0]), 100.0, 0.5, R, Q, np.array([0.04]), P, jumps=JUMPS)[0])
    assert abs(payoff.mean() - exact) < 4 * se + 0.03
    # martingale check: the compensated discounted price has the right mean
    assert abs(np.exp(-(R - Q) * 0.5) * s[:, -1].mean() - 100.0) < 4 * s[:, -1].std() / np.sqrt(len(s))

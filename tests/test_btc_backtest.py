import numpy as np
import pytest

from pfih.hedging import btc_backtest as bt
from pfih.models import heston as hs

FLAT = hs.HestonParams(v0=0.36, kappa=5.0, theta=0.36, xi=0.01, rho=0.0)


def test_basis_decays_linearly_to_zero():
    forward = bt.daily_forward(np.array([100.0, 110.0, 120.0]), forward0=104.0)
    assert forward == pytest.approx([104.0, 112.0, 120.0])


def test_accounting_on_a_hand_computed_case():
    case = bt.Case(premium=10.0, strike=100.0, forward0=101.0, perp=np.array([100.0, 110.0, 120.0]),
                   funding=np.array([0.1, 0.2]), delivery=121.0)
    out = bt.settle(case, np.array([0.5, 1.0]), cost_rate=0.01)
    assert out.gross == pytest.approx(10 + 0.5 * 10 + 1.0 * 10 - 21)
    assert out.funding == pytest.approx(0.5 * 0.1 + 1.0 * 0.2)
    assert out.costs == pytest.approx(0.01 * (0.5 * 100 + 0.5 * 110 + 1.0 * 120))
    assert out.net == pytest.approx(out.gross - out.funding - out.costs)


def test_flat_variance_heston_deltas_match_black_scholes():
    forward, tau = np.array([55000.0, 60000.0, 70000.0]), np.array([0.1, 0.05, 0.01])
    ref = bt.deltas("bs", forward, 60000.0, tau, 0.6, FLAT)
    for name in ("heston", "minvar"):
        assert bt.deltas(name, forward, 60000.0, tau, 0.6, FLAT) == pytest.approx(ref, abs=2e-3)


def test_delta_hedge_reduces_error_in_a_black_scholes_world():
    rng, n, sigma = np.random.default_rng(1), 30, 0.6
    premium = 4135.0  # about Black-76 for F = K = 60000, 30 days, vol 0.6
    hedged, unhedged = [], []
    for _ in range(400):
        steps = sigma / np.sqrt(365) * rng.standard_normal(n) - 0.5 * sigma**2 / 365
        perp = 60000.0 * np.exp(np.concatenate(([0.0], np.cumsum(steps))))
        case = bt.Case(premium, 60000.0, 60000.0, perp, np.zeros(n), perp[-1])
        hedged.append(bt.hedge(case, "bs", sigma, FLAT, cost_rate=0.0).net)
        unhedged.append(bt.settle(case, np.zeros(n), cost_rate=0.0).net)
    assert bt.rmse(hedged) < 0.3 * bt.rmse(unhedged)
    assert abs(np.mean(hedged)) < 150.0


def test_paired_difference_of_identical_errors_is_zero():
    errors = np.array([0.1, -0.2, 0.3, 0.1])
    assert bt.paired_difference(errors, errors, ["a", "a", "b", "b"], n_boot=100) == (0, 0, 0)

import numpy as np
import pytest

from pfih.evaluation import metrics
from pfih.hedging.delta_hedge import BSDelta, DeltaVega, HestonDelta, MinVarianceDelta, hedge_pnl
from pfih.models import heston as hs
from pfih.models.heston_sim import simulate

R, Q, K, T, S0, MU = 0.02, 0.0, 100.0, 0.25, 100.0, 0.05
NEAR_BS = hs.HestonParams(v0=0.04, kappa=5.0, theta=0.04, xi=0.01, rho=0.0)
HESTON = hs.HestonParams(v0=0.04, kappa=2.0, theta=0.04, xi=0.3, rho=-0.7)


def _paths(params, n_paths=4000, steps=320, seed=1):
    return simulate(params, S0, MU, T, steps, n_paths, np.random.default_rng(seed))


def test_error_scales_like_one_over_sqrt_n_in_black_scholes_world():
    """Pipeline test: with the true vol the std of the hedging error ~ N^(-1/2)."""
    s, v = _paths(NEAR_BS)
    prem = float(hs.price(S0, K, T, R, Q, NEAR_BS.v0, NEAR_BS))
    strat = BSDelta(K, R, Q, 0.2)
    ns = [5, 10, 20, 40, 80]
    stds = [hedge_pnl(s, v, K, T, R, Q, prem, strat, n).pnl.std() for n in ns]
    slope = np.polyfit(np.log(ns), np.log(stds), 1)[0]
    assert -0.62 < slope < -0.38
    pnl = hedge_pnl(s, v, K, T, R, Q, prem, strat, 80).pnl
    assert abs(pnl.mean()) < 4 * pnl.std() / np.sqrt(len(pnl))  # zero mean


def test_net_pnl_plus_costs_equals_costless_pnl():
    """Justifies running once with costs: costs do not change the decisions."""
    s, v = _paths(HESTON, n_paths=500, steps=80)
    prem = float(hs.price(S0, K, T, R, Q, HESTON.v0, HESTON))
    strat = DeltaVega(K, K, T, R, Q, HESTON)
    free = hedge_pnl(s, v, K, T, R, Q, prem, strat, 20, 0.0)
    paid = hedge_pnl(s, v, K, T, R, Q, prem, strat, 20, 0.001)
    assert np.allclose(paid.pnl + paid.costs, free.pnl, atol=1e-10)


def test_costs_reduce_pnl_and_increase_with_frequency():
    s, v = _paths(HESTON, n_paths=2000, steps=160)
    prem = float(hs.price(S0, K, T, R, Q, HESTON.v0, HESTON))
    strat = HestonDelta(K, R, Q, HESTON)
    free = hedge_pnl(s, v, K, T, R, Q, prem, strat, 20, 0.0)
    paid = hedge_pnl(s, v, K, T, R, Q, prem, strat, 20, 0.001)
    assert np.all(paid.pnl < free.pnl)
    assert paid.costs.mean() > 0 and np.allclose(free.costs, 0)
    more = hedge_pnl(s, v, K, T, R, Q, prem, strat, 80, 0.001)
    assert more.turnover.mean() > paid.turnover.mean()


def test_min_variance_delta_does_not_increase_dispersion_vs_pure_delta():
    """Theory guarantees this (Delta_MV minimises Var(dV - Delta dS)).

    Whether Heston delta beats BS delta is NOT asserted: it is a hypothesis
    (H1) for the experiments, and exploratory runs suggest it can fail.
    """
    s, v = _paths(HESTON, n_paths=4000, steps=160, seed=5)
    prem = float(hs.price(S0, K, T, R, Q, HESTON.v0, HESTON))
    he_r = hedge_pnl(s, v, K, T, R, Q, prem, HestonDelta(K, R, Q, HESTON), 40).pnl
    mv_r = hedge_pnl(s, v, K, T, R, Q, prem, MinVarianceDelta(K, R, Q, HESTON), 40).pnl
    assert mv_r.std() < he_r.std()


def test_delta_vega_runs_and_reduces_dispersion():
    s, v = _paths(HESTON, n_paths=1000, steps=80, seed=9)
    prem = float(hs.price(S0, K, T, R, Q, HESTON.v0, HESTON))
    d = hedge_pnl(s, v, K, T, R, Q, prem, HestonDelta(K, R, Q, HESTON), 20).pnl
    dv = hedge_pnl(s, v, K, T, R, Q, prem, DeltaVega(K, K, T, R, Q, HESTON), 20).pnl
    assert np.all(np.isfinite(dv)) and dv.std() < d.std()


def test_metrics_on_known_values():
    x = np.arange(1.0, 101.0)  # losses are the lowest P&L values
    assert metrics.expected_shortfall(-x, 0.95) == pytest.approx(98.0)
    assert metrics.rmse_over_premium(np.array([3.0, -4.0]), 5.0) == pytest.approx(np.sqrt(12.5) / 5)


def test_notionals_reconstruct_costs_exactly():
    s, v = _paths(HESTON, n_paths=400, steps=80)
    prem = float(hs.price(S0, K, T, R, Q, HESTON.v0, HESTON))
    strat = DeltaVega(K, K, T, R, Q, HESTON)
    free = hedge_pnl(s, v, K, T, R, Q, prem, strat, 20, 0.0)
    paid = hedge_pnl(s, v, K, T, R, Q, prem, strat, 20, 0.002)
    assert np.allclose(paid.costs, 0.002 * (free.stock_notional_pv + free.option_notional_pv), atol=1e-10)
    assert np.all(free.closeout_stock_pv >= 0) and np.all(free.closeout_option_pv >= 0)

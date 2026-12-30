import numpy as np
import pytest

from pfih.calibration import btc
from pfih.models import black_scholes as bs
from pfih.models import heston as hs

TRUE = hs.HestonParams(v0=0.25, kappa=3.0, theta=0.36, xi=1.5, rho=-0.3)
FORWARDS = {7: 60000.0, 30: 60300.0, 90: 61000.0, 180: 62000.0}  # days to expiry: forward


def _quotes(params=TRUE):
    quotes = []
    for days, forward in FORWARDS.items():
        tau = days / 365.0
        for moneyness in (0.85, 0.92, 0.98, 1.02, 1.08, 1.18):
            strike = moneyness * forward
            is_call = strike >= forward
            price = btc.model_prices(np.array([forward]), np.array([strike]), np.array([tau]),
                                     np.array([is_call]), params)[0]
            iv = bs.implied_vol(price, forward, strike, tau, 0.0, 0.0, is_call)
            quotes.append(btc.Quote(forward, strike, tau, iv, is_call))
    return quotes


def test_heston_is_priced_on_the_forward_without_drift():
    """Nearly constant variance must give Black-76, and put-call parity is C - P = F - K."""
    flat = hs.HestonParams(v0=0.36, kappa=5.0, theta=0.36, xi=0.01, rho=0.0)
    f, k, t = np.full(2, 60000.0), np.full(2, 66000.0), np.full(2, 0.25)
    call, put = btc.model_prices(f, k, t, np.array([True, False]), flat)
    assert call == pytest.approx(bs.price(60000, 66000, 0.25, 0, 0, 0.6), rel=1e-4)
    assert call - put == pytest.approx(60000 - 66000, abs=1e-6)


def test_calibration_recovers_known_parameters():
    fit = btc.calibrate(_quotes())
    assert fit.rmse_iv < 1e-4
    for name in btc.NAMES:
        assert getattr(fit.params, name) == pytest.approx(getattr(TRUE, name), rel=0.05)
    assert fit.n_options == 24
    assert fit.at_bound == ()
    assert fit.feller == TRUE.feller_satisfied


def test_black_scholes_error_is_zero_only_for_a_flat_smile():
    flat = [btc.Quote(60000.0, k, 0.1, 0.6, k >= 60000.0) for k in (54000.0, 60000.0, 66000.0)]
    assert btc.iv_rmse(flat, 0.6) == pytest.approx(0.0, abs=1e-12)
    assert btc.iv_rmse(flat, 0.7) == pytest.approx(0.1, rel=0.1)

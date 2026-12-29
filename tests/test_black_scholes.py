import math

import pytest

from pfih.models.black_scholes import price


def test_put_call_parity():
    s, k, t, r, q, v = 100.0, 95.0, 0.5, 0.03, 0.01, 0.2
    call = price(s, k, t, r, q, v, True)
    put = price(s, k, t, r, q, v, False)
    forward = s * math.exp(-q * t) - k * math.exp(-r * t)
    assert call - put == pytest.approx(forward, abs=1e-10)


def test_reference_value():
    # S=K=100, T=1, r=5%, q=0, vol=20%
    assert price(100, 100, 1, 0.05, 0.0, 0.2) == pytest.approx(10.450584, abs=1e-6)

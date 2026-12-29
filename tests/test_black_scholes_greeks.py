import pytest

from pfih.models import black_scholes as bs

ARGS = dict(strike=100.0, maturity=0.5, rate=0.03, div_yield=0.01, vol=0.25)


def _fd(f, x, h=1e-4):
    return (f(x + h) - f(x - h)) / (2 * h)


@pytest.mark.parametrize("is_call", [True, False])
def test_delta_matches_finite_difference(is_call):
    f = lambda s: bs.price(s, ARGS["strike"], ARGS["maturity"], ARGS["rate"],
                           ARGS["div_yield"], ARGS["vol"], is_call)
    assert bs.delta(105.0, is_call=is_call, **ARGS) == pytest.approx(_fd(f, 105.0), abs=1e-6)


def test_gamma_matches_finite_difference_of_delta():
    f = lambda s: bs.delta(s, **ARGS)
    assert bs.gamma(95.0, **{k: v for k, v in ARGS.items()}) == pytest.approx(_fd(f, 95.0), abs=1e-6)


def test_vega_matches_finite_difference_and_gamma_identity():
    f = lambda v: bs.price(100.0, 100.0, 0.5, 0.03, 0.01, v)
    vega = bs.vega(100.0, **ARGS)
    assert vega == pytest.approx(_fd(f, 0.25), abs=1e-5)
    assert vega == pytest.approx(100.0**2 * 0.25 * 0.5 * bs.gamma(100.0, **ARGS), rel=1e-10)


def test_implied_vol_roundtrip_and_bounds():
    p = bs.price(100, 110, 0.3, 0.02, 0.0, 0.37)
    assert bs.implied_vol(p, 100, 110, 0.3, 0.02, 0.0) == pytest.approx(0.37, abs=1e-9)
    with pytest.raises(ValueError):
        bs.implied_vol(1e-12 - 5.0, 100, 110, 0.3, 0.02, 0.0)

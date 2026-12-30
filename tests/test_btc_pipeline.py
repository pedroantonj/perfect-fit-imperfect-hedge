"""End-to-end run of the BTC backtest on synthetic data in a temporary directory (no network)."""
import csv
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

from pfih.calibration import btc
from pfih.models import heston as hs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import build_btc_sales as sales  # noqa: E402
import run_btc_backtest as runner  # noqa: E402


def _ms(day, hour=8):
    return int(datetime(day.year, day.month, day.day, hour, tzinfo=timezone.utc).timestamp() * 1000)


def _write(path, header, rows):
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def _month(folder, day, expiry, atm_age_min=1,
           strikes=(52000.0, 56000.0, 60000.0, 64000.0, 66000.0)):
    """Write one synthetic sale date priced by a known Heston model; return cache entries."""
    forward, spot = 60300.0, 60000.0
    sale_ms, expiry_ms = _ms(day), _ms(expiry)
    params = hs.HestonParams(v0=0.3, kappa=3.0, theta=0.36, xi=1.0, rho=-0.3)
    code = f"{expiry:%d%b%y}".upper()
    options, trades = [], []
    for i, strike in enumerate(strikes):
        for side in ("call", "put"):
            name = f"BTC-{code}-{strike:.0f}-{side[0].upper()}"
            options.append(dict(instrument_name=name, strike=strike, option_type=side,
                                expiration_timestamp=expiry_ms, creation_timestamp=0))
            if (side == "call") == (strike >= forward):
                tau = (expiry_ms - sale_ms) / sales.YEAR_MS
                price = btc.model_prices(np.array([forward]), np.array([strike]), np.array([tau]),
                                         np.array([side == "call"]), params)[0]
                iv = btc.bs.implied_vol(price, forward, strike, tau, 0, 0, side == "call")
                age = atm_age_min if strike == 60000.0 else 1
                trades.append([sale_ms - age * 60_000, i, name, 100 * iv, spot])
    _write(folder / f"deribit_btc_option_trades_{day}_0800.csv",
           ["timestamp", "trade_seq", "instrument_name", "iv", "index_price"], trades)
    future = dict(instrument_name=f"BTC-{code}", expiration_timestamp=expiry_ms,
                  creation_timestamp=0)
    return options, future, {f"BTC-{code}@{sale_ms}": [forward, 1.0]}


def test_pipeline_on_synthetic_data(tmp_path, monkeypatch):
    months = [(date(2025, 1, 1), date(2025, 1, 31), 1), (date(2025, 2, 1), date(2025, 2, 28), 1),
              (date(2025, 3, 1), date(2025, 3, 28), 600),  # ATM trade 10 h old
              (date(2025, 4, 1), date(2025, 4, 25), 1)]  # only 4 options
    monkeypatch.setattr(sales, "DATA_DIR", tmp_path)
    monkeypatch.setattr(runner, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(runner, "SALE_DATES", [m[0] for m in months])

    options, futures, prices = [], [], {}
    for day, expiry, age in months:
        extra = {"strikes": (56000.0, 60000.0, 64000.0, 66000.0)} if day.month == 4 else {}
        o, f, p = _month(tmp_path, day, expiry, age, **extra)
        options += o
        futures.append(f)
        prices.update(p)
    (tmp_path / "deribit_instruments_option.json").write_text(json.dumps(options))
    (tmp_path / "deribit_instruments_future.json").write_text(json.dumps(futures))
    (tmp_path / "deribit_future_prices.json").write_text(json.dumps(prices))

    start, end = months[0][0], months[-1][1]
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    _write(tmp_path / "btc_perp_0800.csv", ["date", "price"],
           [(d, 60000 + 500 * np.sin(i / 5)) for i, d in enumerate(days)])
    _write(tmp_path / "btc_funding.csv", ["timestamp", "interest_1h", "index_price"],
           [(_ms(start) + h * 3_600_000, 1e-5, 60000) for h in range(1, 24 * len(days))])
    _write(tmp_path / "btc_delivery.csv", ["date", "price"], [(m[1], 63000.0) for m in months])

    runner.main()

    def rows(name):
        with (tmp_path / "results" / name).open() as handle:
            return list(csv.DictReader(handle))

    calib = rows("calibration_maxage360.csv")
    assert [m["status"] for m in calib] == ["ok", "ok", "excluded", "excluded"]
    assert calib[2]["reason"] == "no recent ATM trade"
    assert [m["status"] for m in rows("calibration_maxage1440.csv")] == ["ok", "ok", "ok", "excluded"]
    assert calib[3]["reason"] == "too few options"
    assert len(rows("funding_costs_maxage360.csv")) == 3 * 2
    assert all(float(m["rmse_iv"]) < float(m["rmse_iv_bs"]) for m in calib[:2])
    assert len(rows("cases_maxage360.csv")) == 2 * 3 * 3  # months, strikes, strategies
    assert {r["pnl"] for r in rows("metrics_maxage360.csv")} == {"net", "gross"}
    assert "2025-03-01 (no recent ATM trade)" in (tmp_path / "results" / "summary.md").read_text()
    assert (tmp_path / "results" / "main_figure.png").stat().st_size > 10_000


def test_expected_shortfall_is_the_mean_of_the_worst_5_percent_as_a_positive_loss():
    cases = [{"sale_date": "m", "strategy": s, "premium": 100.0, "net": float(x), "gross": float(x),
              "funding": 1.0, "costs": 2.0}
             for s in ("bs", "heston", "minvar") for x in range(-50, 50)]
    first = runner.summarize(cases)[0]
    assert first["es95"] == pytest.approx((50 + 49 + 48 + 47 + 46) / 5 / 100)
    assert first["mean"] == pytest.approx(-0.005)
    assert first["std"] == pytest.approx(np.std(np.arange(-50, 50) / 100, ddof=1))
    paid = {(r["strategy"], r["item"]): r["mean"] for r in runner.cost_summary(cases)}
    assert paid["bs", "funding"] == pytest.approx(0.01)
    assert paid["bs", "costs"] == pytest.approx(0.02)


def test_verdict_follows_the_interval():
    assert runner.verdict("a", "b", -0.2, -0.1) == "a hedges better"
    assert runner.verdict("a", "b", 0.1, 0.2) == "b hedges better"
    assert runner.verdict("a", "b", -0.1, 0.1) == "inconclusive"

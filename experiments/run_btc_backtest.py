"""PART B: calibrate and hedge every cached month. Produces REAL results.

Do not run before HYPOTHESES.md is committed.
Usage: PYTHONPATH=src python experiments/run_btc_backtest.py
Runs the main window (6 h) and the 2 h and 24 h sensitivities. The window applies to the
premiums, the Black-Scholes volatility and the calibration options alike.
"""
import csv
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import requests

import build_btc_sales as sales
from fetch_btc_history import SALE_DATES
from pfih.calibration import btc as calibration
from pfih.evaluation import metrics
from pfih.hedging import btc_backtest as bt
from pfih.visualization.btc_figure import main_figure

RESULTS = Path(__file__).resolve().parents[1] / "results" / "btc"
AGES = (360, 120, 1440)  # main window first
COMPARISONS = (("heston", "bs"), ("minvar", "bs"), ("minvar", "heston"))


def read(name):
    with (sales.DATA_DIR / name).open(newline="") as handle:
        return list(csv.DictReader(handle))


def load_market():
    perp = {date.fromisoformat(r["date"]): float(r["price"]) for r in read("btc_perp_0800.csv")}
    delivery = {date.fromisoformat(r["date"]): float(r["price"]) for r in read("btc_delivery.csv")}
    funding = [(int(r["timestamp"]), float(r["interest_1h"]) * float(r["index_price"]))
               for r in read("btc_funding.csv")]
    return perp, delivery, np.array(funding)


def calibration_quotes(session, day, max_age_min):
    """Last trade of each contract within the window, OTM against its expiry's forward."""
    sale_ms = int(datetime(day.year, day.month, day.day, 8, tzinfo=timezone.utc).timestamp() * 1000)
    trades = [t for t in read(f"deribit_btc_option_trades_{day}_0800.csv")
              if int(t["timestamp"]) < sale_ms]
    trades.sort(key=lambda t: (int(t["timestamp"]), int(t["trade_seq"])))
    index = float(trades[-1]["index_price"])
    last = {t["instrument_name"]: t for t in trades}
    futures = sales.instruments(session, "future", sale_ms)
    listed = {o["instrument_name"]: o for o in sales.instruments(session, "option", sale_ms)}

    forwards, quotes, no_forward = {}, [], 0
    for name, trade in sorted(last.items()):
        option = listed.get(name)
        recent = sale_ms - int(trade["timestamp"]) <= max_age_min * 60_000
        if option is None or not recent or option["expiration_timestamp"] <= sale_ms:
            continue
        expiry_ms = option["expiration_timestamp"]
        if expiry_ms not in forwards:
            forwards[expiry_ms] = sales.forward_price(session, futures, index, sale_ms, expiry_ms)[0]
        forward = forwards[expiry_ms]
        if forward is None:
            no_forward += 1
            continue
        strike, is_call = float(option["strike"]), option["option_type"] == "call"
        iv = float(trade["iv"] or 0.0) / 100.0
        if iv > 0 and is_call == (strike >= forward):
            tau = (expiry_ms - sale_ms) / sales.YEAR_MS
            quotes.append(calibration.Quote(forward, strike, tau, iv, is_call))
    return quotes, no_forward


def build_case(row, day, perp, delivery, funding):
    expiry = row["expiry"]
    dates = [day + timedelta(days=i) for i in range((expiry - day).days + 1)]
    edges = [datetime(d.year, d.month, d.day, 8, tzinfo=timezone.utc).timestamp() * 1000
             for d in dates]
    paid = []
    for start, stop in zip(edges[:-1], edges[1:]):
        hours = funding[(funding[:, 0] > start) & (funding[:, 0] <= stop)]
        if len(hours) != 24:
            raise ValueError(f"funding hours missing for {day}: {len(hours)} of 24")
        paid.append(hours[:, 1].sum())
    return bt.Case(row["premium_usd"], row["strike"], row["forward"],
                   np.array([perp[d] for d in dates]), np.array(paid), delivery[expiry])


def run(days, max_age_min, n_starts=calibration.N_STARTS):
    """Return (one row per month, one row per case and strategy)."""
    perp, delivery, funding = load_market()
    months, cases = [], []
    with requests.Session() as session:
        for day in days:
            sold = sales.build(session, day, max_age_min)
            quotes, no_forward = calibration_quotes(session, day, max_age_min)
            month = {"sale_date": day, "n_options": len(quotes), "no_forward": no_forward,
                     "cases_excluded": sum(r["status"] != "ok" for r in sold),
                     "cases_interpolated": sum(r["forward_source"] == "interpolated" for r in sold)}
            months.append(month)
            atm = next(r for r in sold if r["moneyness"] == 1.0)
            if atm["status"] != "ok" or len(quotes) < len(calibration.NAMES):
                month["status"] = "excluded"
                month["reason"] = "no recent ATM trade" if atm["status"] != "ok" else "too few options"
                continue
            fit = calibration.calibrate(quotes, n_starts=n_starts)
            sigma = float(atm["iv"]) / 100.0
            month.update(status="ok", sigma_bs=sigma, rmse_iv=fit.rmse_iv, feller=fit.feller,
                         rmse_iv_bs=calibration.iv_rmse(quotes, sigma),
                         at_bound=" ".join(fit.at_bound),
                         **{n: getattr(fit.params, n) for n in calibration.NAMES})
            for row in (r for r in sold if r["status"] == "ok"):
                case = build_case(row, day, perp, delivery, funding)
                for name in bt.STRATEGIES:
                    out = bt.hedge(case, name, sigma, fit.params)
                    cases.append({"sale_date": day, "moneyness": row["moneyness"],
                                  "strategy": name, "premium": case.premium, "net": out.net,
                                  "gross": out.gross, "funding": out.funding, "costs": out.costs})
            print(f"{day}: done", flush=True)
    return months, cases


def write(path, rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def summarize(cases):
    """One row per strategy and P&L definition; everything is in units of the premium."""
    rows = []
    for column in ("net", "gross"):
        for name in bt.STRATEGIES:
            mine = [c for c in cases if c["strategy"] == name]
            ratio = np.array([c[column] / c["premium"] for c in mine])
            stats = metrics.summary(ratio, 1.0)
            rows.append({"pnl": column, "strategy": name, "cases": len(mine),
                         "rmse": stats["rmse_over_premium"], "mean": stats["mean"],
                         "std": stats["std"], "es95": stats["es95"]})
    return rows


def cost_summary(cases):
    """Funding and costs on their own, in units of the premium (positive: paid)."""
    rows = []
    for name in bt.STRATEGIES:
        mine = [c for c in cases if c["strategy"] == name]
        for item in ("funding", "costs"):
            ratio = np.array([c[item] / c["premium"] for c in mine])
            rows.append({"strategy": name, "item": item, "mean": float(ratio.mean()),
                         "std": float(ratio.std(ddof=1)), "min": float(ratio.min()),
                         "max": float(ratio.max())})
    return rows


def verdict(a, b, low, high):
    if high < 0:
        return f"{a} hedges better"
    if low > 0:
        return f"{b} hedges better"
    return "inconclusive"


def differences(cases):
    """Paired RMSE differences with the month bootstrap and the pre-registered verdict."""
    rows = []
    for column in ("net", "gross"):
        for a, b in COMPARISONS:
            ea, eb = ([c[column] / c["premium"] for c in cases if c["strategy"] == s]
                      for s in (a, b))
            months = [str(c["sale_date"]) for c in cases if c["strategy"] == a]
            diff, low, high = bt.paired_difference(ea, eb, months)
            rows.append({"pnl": column, "a": a, "b": b, "diff": diff, "low": low, "high": high,
                         "verdict": verdict(a, b, low, high) if column == "net" else ""})
    return rows


def fit_summary(months):
    ok = [m for m in months if m["status"] == "ok"]
    return {"months": len(ok),
            "heston_better": sum(m["rmse_iv"] < m["rmse_iv_bs"] for m in ok),
            "median_rmse_iv_heston": float(np.median([m["rmse_iv"] for m in ok])),
            "median_rmse_iv_bs": float(np.median([m["rmse_iv_bs"] for m in ok])),
            "at_bound": sum(bool(m["at_bound"]) for m in ok),
            "feller_violated": sum(not m["feller"] for m in ok)}


def table(rows):
    fields = list(rows[0])
    lines = ["| " + " | ".join(fields) + " |", "|" + "---|" * len(fields)]
    for row in rows:
        lines.append("| " + " | ".join(
            f"{v:.4f}" if isinstance(v, float) else str(v) for v in row.values()) + " |")
    return "\n".join(lines)


def window_report(months, cases, age):
    excluded = [f"{m['sale_date']} ({m['reason']})" for m in months if m["status"] != "ok"]
    counts = {"months_total": len(months),
              "cases_used": len(cases) // len(bt.STRATEGIES),
              "cases_excluded_by_rule": sum(m["cases_excluded"] for m in months),
              "cases_interpolated": sum(m["cases_interpolated"] for m in months)}
    return "\n\n".join([
        f"## Maximum trade age {age / 60:g} h",
        "Excluded months: " + (", ".join(excluded) or "none"),
        table([counts]), table([fit_summary(months)]),
        table(summarize(cases)), table(cost_summary(cases)), table(differences(cases))])


def sign_stability(by_age):
    """H4: does each net difference keep the sign of the main window?"""
    rows = []
    for a, b in COMPARISONS:
        row = {"comparison": f"{a} - {b}"}
        for age, diffs in by_age.items():
            row[f"{age / 60:g}h"] = next(
                d["diff"] for d in diffs if (d["pnl"], d["a"], d["b"]) == ("net", a, b))
        values = [v for k, v in row.items() if k != "comparison"]
        row["same_sign"] = len({np.sign(v) for v in values}) == 1
        rows.append(row)
    return rows


def main():
    sections, by_age, fits = [], {}, None
    for age in AGES:
        months, cases = run(SALE_DATES, age)
        write(RESULTS / f"calibration_maxage{age}.csv", months)
        write(RESULTS / f"cases_maxage{age}.csv", cases)
        write(RESULTS / f"metrics_maxage{age}.csv", summarize(cases))
        write(RESULTS / f"funding_costs_maxage{age}.csv", cost_summary(cases))
        by_age[age] = differences(cases)
        write(RESULTS / f"differences_maxage{age}.csv", by_age[age])
        sections.append(window_report(months, cases, age))
        fits = fits or months
    sections.append("## Sign of the net differences across windows\n\n"
                    + table(sign_stability(by_age)))
    (RESULTS / "summary.md").write_text(
        "# BTC extension: empirical results\n\n" + "\n\n".join(sections) + "\n")
    main_figure(fits, by_age, RESULTS / "main_figure.png")

    print(f"Summary: {RESULTS / 'summary.md'}")
    for row in by_age[AGES[0]][:len(COMPARISONS)]:
        print(f"{row['a']} - {row['b']}: {row['diff']:+.3f} "
              f"[{row['low']:+.3f}, {row['high']:+.3f}] {row['verdict']}")


if __name__ == "__main__":
    main()

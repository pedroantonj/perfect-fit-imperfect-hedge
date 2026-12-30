"""Text of the empirical BTC section, built from the files in results/btc/."""
import csv
from pathlib import Path

from pfih.hedging import btc_backtest as bt

BTC = Path("results/btc")
NAMES = {"bs": "BS", "heston": "Heston", "minvar": "Min-variance"}
PAIRS = (("heston", "bs"), ("minvar", "bs"), ("minvar", "heston"))
WINDOWS = ((360, "6 h (main)"), (120, "2 h"), (1440, "24 h"))


def _read(name):
    with (BTC / name).open() as handle:
        return list(csv.DictReader(handle))


def _leave_out(cases, month):
    """Exploratory: paired differences without one sale date."""
    out = []
    keep = [c for c in cases if c["sale_date"] != month]
    for a, b in PAIRS:
        ea, eb = ([float(c["net"]) / float(c["premium"]) for c in keep if c["strategy"] == s]
                  for s in (a, b))
        months = [c["sale_date"] for c in keep if c["strategy"] == a]
        out.append((a, b, *bt.paired_difference(ea, eb, months)))
    return out


def _largest_share(cases, strategy):
    total = {}
    for c in cases:
        if c["strategy"] == strategy:
            ratio = float(c["net"]) / float(c["premium"])
            total[c["sale_date"]] = total.get(c["sale_date"], 0.0) + ratio**2
    month = max(total, key=total.get)
    return month, total[month] / sum(total.values())


def btc_section():
    calib = [m for m in _read("calibration_maxage360.csv") if m["status"] == "ok"]
    cases = _read("cases_maxage360.csv")
    metrics = {(r["pnl"], r["strategy"]): r for r in _read("metrics_maxage360.csv")}
    diffs = {age: {(r["a"], r["b"]): r for r in _read(f"differences_maxage{age}.csv")
                   if r["pnl"] == "net"} for age, _ in WINDOWS}
    n_cases = {age: len(_read(f"cases_maxage{age}.csv")) // 3 for age, _ in WINDOWS}
    n_months = {age: sum(m["status"] == "ok" for m in _read(f"calibration_maxage{age}.csv"))
                for age, _ in WINDOWS}

    def median(key):
        v = sorted(float(m[key]) for m in calib)
        return (v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2

    better = sum(float(m["rmse_iv"]) < float(m["rmse_iv_bs"]) for m in calib)
    feller = sum(m["feller"] == "False" for m in calib)
    bound = sum(bool(m["at_bound"]) for m in calib)
    main_rows = "\n".join(
        f"| {NAMES[s]} | {float(metrics['net', s]['rmse']):.3f} | "
        f"{float(metrics['gross', s]['rmse']):.3f} | {float(metrics['net', s]['mean']):+.3f} | "
        f"{float(metrics['net', s]['es95']):.2f} |" for s in bt.STRATEGIES)

    def cell(r):
        return f"{float(r['diff']):+.3f} [{float(r['low']):+.3f}, {float(r['high']):+.3f}]"

    diff_rows = "\n".join(
        f"| {NAMES[a]} - {NAMES[b]} | " + " | ".join(cell(diffs[age][a, b]) for age, _ in WINDOWS)
        + " |" for a, b in PAIRS)
    head = " | ".join(f"{label}: {n_months[age]} months, {n_cases[age]} calls"
                      for age, label in WINDOWS)
    month, _ = _largest_share(cases, "bs")
    shares = [_largest_share(cases, s)[1] for s in bt.STRATEGIES]
    left = "; ".join(f"{NAMES[a]} - {NAMES[b]} {d:+.3f} [{lo:+.3f}, {hi:+.3f}]"
                     for a, b, d, lo, hi in _leave_out(cases, month))

    return f"""Data: Deribit BTC option trades, **empirical**; nothing is mixed with the simulated results.
Sale on the 1st of each month from 2024-12 to 2026-12, three monthly calls (0.9, 1.0, 1.1 of the forward),
hedged daily with the perpetual. Rules and hypotheses were committed before any result
([HYPOTHESES.md](../HYPOTHESES.md), deviations in [DECISIONS.md](../DECISIONS.md)).

**Assumptions and their bias**
- Trades, not quotes. The premium comes from an IV up to 6 h old, assumed unchanged: not an executable price.
- No bid-ask spread anywhere and no option fee, so the seller's P&L level is optimistic.
- The current perpetual fee is applied to the whole period. The inverse perpetual is treated as linear.
- Sale-day parameters and variance are kept until expiry; the basis is assumed to decay linearly.
- Payoff uses the delivery price (an average before 08:00); the hedge closes at the 08:00 price.
- Months without a recent ATM trade are dropped. This depends on liquidity and may not be random.
- Sample limited by data availability. The IV rule was changed after seeing the liquidity of 2026-12-01.

**Fit (6 h).** Heston had a smaller implied-volatility error than one ATM Black-Scholes volatility in
{better} of {len(calib)} months (median {100 * median("rmse_iv"):.1f} against {100 * median("rmse_iv_bs"):.1f}
volatility points). The fits are often extreme: {bound} of {len(calib)} touch a parameter bound and
{feller} violate the Feller condition.

**Hedging error (6 h).** P&L divided by premium.

| Delta | RMSE, net | RMSE, without costs and funding | Mean, net | ES95, net (loss) |
|---|---|---|---|---|
{main_rows}

**Paired RMSE differences, net, with 95% month-bootstrap intervals** (negative: the first is better).

| Comparison | {head} |
|---|---|---|---|
{diff_rows}

![Fit error by month and paired hedging differences](../results/btc/main_figure.png)

**Reading under the pre-registered rules**
- H1 (Heston fits better): supported in the sample.
- H2 (Heston delta does not beat BS): **inconclusive**. The sign changes with the 2 h window.
- H3 (min-variance beats Heston): **not supported**; the 6 h point estimate goes the other way and the
  interval contains zero.
- H4 (signs stable across windows): not met for Heston - BS nor for Min-variance - Heston.
- No difference is established. This is not evidence that the deltas are equal: power is low.

**Exploratory, added after seeing the results.** The sale of {month} carries {100 * min(shares):.0f}% to
{100 * max(shares):.0f}% of the squared error at 6 h (a large rally against a cheap 1.1 call). Without it:
{left}. The primary metric is dominated by a few outcomes with small premiums."""

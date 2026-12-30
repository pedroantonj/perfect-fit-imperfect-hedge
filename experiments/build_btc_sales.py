"""Build the BTC call sales (forward, strikes, premium) for the given sale dates.

Usage: python experiments/build_btc_sales.py YYYY-MM-DD [...] [--max-age-min 360]
Run fetch_deribit_trades.py for each date first.

For a sale at 08:00 UTC and the monthly expiry of that month (last Friday, 08:00):
  F       last trade before 08:00 of the future with that expiry (looked up over 24 h).
          Without one: linear interpolation in time between the index (taken from the
          last option trade) and the next future, flagged in `forward_source`.
  K       listed call strikes closest to 0.9 F, F and 1.1 F.
  iv      from the last trade before 08:00 of the OTM option at K (put if K < F,
          call if K >= F). Older than the maximum age (default 6 h): excluded.
  premium Black-76 call price (F, K, T, iv) in USD, undiscounted.

Limitations: there are no quotes or mids, and iv is assumed unchanged between
the last trade and 08:00.
"""
import argparse
import calendar
import csv
import json
import math
import sys
from datetime import date, datetime, timezone
from statistics import NormalDist

import requests

from fetch_deribit_trades import DATA_DIR, get_page

API = "https://history.deribit.com/api/v2/public/"
MONEYNESS = (0.9, 1.0, 1.1)
DAY_MS = 86_400_000
YEAR_MS = 365 * DAY_MS
FIELDS = [
    "sale_date", "expiry", "moneyness", "forward", "forward_source", "forward_age_min",
    "strike", "instrument_name", "iv_instrument", "iv", "trade_age_min", "premium_usd", "status",
]


def black76_call(forward, strike, years, vol):
    d1 = (math.log(forward / strike) + 0.5 * vol**2 * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    cdf = NormalDist().cdf
    return forward * cdf(d1) - strike * cdf(d2)


def monthly_expiry_ms(day):
    last = calendar.monthrange(day.year, day.month)[1]
    friday = last - (date(day.year, day.month, last).weekday() - calendar.FRIDAY) % 7
    return int(datetime(day.year, day.month, friday, 8, tzinfo=timezone.utc).timestamp() * 1000)


def instruments(session, kind, sale_ms):
    """Inverse BTC instruments, expired and live, cached in data/."""
    path = DATA_DIR / f"deribit_instruments_{kind}.json"
    if not path.exists() or path.stat().st_mtime * 1000 < sale_ms:
        found = {}
        for expired in ("true", "false"):
            params = {"currency": "BTC", "kind": kind, "expired": expired, "include_old": "true"}
            for item in get_page(session, params, API + "get_instruments"):
                found[item["instrument_name"]] = item
        path.write_text(json.dumps(list(found.values())))
    return [i for i in json.loads(path.read_text()) if i["instrument_name"].startswith("BTC-")]


def future_price(session, name, sale_ms):
    """(price, age in minutes) of the last trade in the 24 h before the sale, or None."""
    path = DATA_DIR / "deribit_future_prices.json"
    cache = json.loads(path.read_text()) if path.exists() else {}
    key = f"{name}@{sale_ms}"
    if key not in cache:
        params = {
            "instrument_name": name,
            "start_timestamp": sale_ms - DAY_MS,
            "end_timestamp": sale_ms - 1,
            "count": 1,
            "sorting": "desc",
            "include_old": "true",
        }
        trades = get_page(session, params, API + "get_last_trades_by_instrument_and_time")["trades"]
        cache[key] = (
            [trades[0]["price"], (sale_ms - trades[0]["timestamp"]) / 60_000] if trades else None
        )
        path.write_text(json.dumps(cache))
    return cache[key]


def forward_price(session, futures, index, sale_ms, expiry_ms):
    """(F, source, age of the future trade in minutes); F is None if it cannot be built."""
    listed = sorted(
        (f["expiration_timestamp"], f["instrument_name"])
        for f in futures
        if f.get("settlement_period") != "perpetual"
        and f["creation_timestamp"] <= sale_ms
        and f["expiration_timestamp"] >= expiry_ms
    )
    for future_expiry, name in listed:
        found = future_price(session, name, sale_ms)
        if found is None:
            continue
        price, age = found
        if future_expiry == expiry_ms:
            return price, "future", age
        weight = (expiry_ms - sale_ms) / (future_expiry - sale_ms)
        return index + weight * (price - index), "interpolated", age
    return None, "unavailable", None


def build(session, day, max_age_min):
    sale_ms = int(datetime(day.year, day.month, day.day, 8, tzinfo=timezone.utc).timestamp() * 1000)
    expiry_ms = monthly_expiry_ms(day)
    expiry = datetime.fromtimestamp(expiry_ms / 1000, tz=timezone.utc).date()

    path = DATA_DIR / f"deribit_btc_option_trades_{day}_0800.csv"
    if not path.exists():
        sys.exit(f"Missing {path.name}: run fetch_deribit_trades.py {day} first.")
    with path.open(newline="") as handle:
        trades = [t for t in csv.DictReader(handle) if int(t["timestamp"]) < sale_ms]
    trades.sort(key=lambda t: (int(t["timestamp"]), int(t["trade_seq"])))
    last = {t["instrument_name"]: t for t in trades}  # later trades overwrite earlier ones
    index = float(trades[-1]["index_price"])

    chain = [
        o for o in instruments(session, "option", sale_ms)
        if o["expiration_timestamp"] == expiry_ms and o["creation_timestamp"] <= sale_ms
    ]
    calls, puts = (
        {float(o["strike"]): o["instrument_name"] for o in chain if o["option_type"] == side}
        for side in ("call", "put")
    )
    if not calls:
        sys.exit(f"No listed calls for {expiry} on {day}.")
    forward, source, forward_age = forward_price(
        session, instruments(session, "future", sale_ms), index, sale_ms, expiry_ms
    )

    rows = []
    for moneyness in MONEYNESS:
        row = dict.fromkeys(FIELDS, "")
        row.update(sale_date=day, expiry=expiry, moneyness=moneyness, forward_source=source)
        rows.append(row)
        if forward is None:
            row["status"] = "excluded_no_forward"
            continue
        strike = min(calls, key=lambda k: abs(k - moneyness * forward))
        otm = (puts if strike < forward else calls).get(strike)
        row.update(forward=forward, forward_age_min=round(forward_age, 1),
                   strike=strike, instrument_name=calls[strike], iv_instrument=otm or "")
        trade = last.get(otm)
        if trade is None:
            row["status"] = "excluded_no_trade"
            continue
        age = (sale_ms - int(trade["timestamp"])) / 60_000
        row.update(iv=trade.get("iv", ""), trade_age_min=round(age, 1))
        if age > max_age_min:
            row["status"] = "excluded_stale"
        elif not row["iv"] or float(row["iv"]) <= 0:
            row["status"] = "excluded_no_iv"
        else:
            years = (expiry_ms - sale_ms) / YEAR_MS
            premium = black76_call(forward, strike, years, float(row["iv"]) / 100)
            row.update(premium_usd=premium, status="ok")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dates", nargs="+", type=date.fromisoformat)
    parser.add_argument("--max-age-min", type=int, default=360)
    args = parser.parse_args()

    with requests.Session() as session:
        rows = [row for day in args.dates for row in build(session, day, args.max_age_min)]

    path = DATA_DIR / f"deribit_btc_sales_maxage{args.max_age_min}min.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    def count(status):
        return sum(r["status"] == status for r in rows)

    print(f"File: {path}")
    print(f"Cases: {len(rows)} | included: {count('ok')} | max age: {args.max_age_min} min")
    print(f"Excluded, stale: {count('excluded_stale')}")
    print(f"Excluded, no trade in 24 h: {count('excluded_no_trade')}")
    print(f"Excluded, no iv: {count('excluded_no_iv')}")
    print(f"Excluded, no forward: {count('excluded_no_forward')}")
    print(f"Interpolated forward: {sum(r['forward_source'] == 'interpolated' for r in rows)} cases")


if __name__ == "__main__":
    main()

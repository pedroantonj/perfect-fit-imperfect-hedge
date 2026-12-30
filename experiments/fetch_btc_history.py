"""Download and cache everything the BTC backtest needs. Safe to re-run: cached files are kept.

Usage: python experiments/fetch_btc_history.py
Sale dates are the 1st of each month, oldest first (the public trade history appears to be a
rolling window). Then the perpetual price at 08:00, hourly funding and delivery prices.
"""
import csv
import json
from datetime import date, datetime, timedelta, timezone

import requests

import build_btc_sales as sales
import fetch_deribit_trades as trades_api
from fetch_deribit_trades import DATA_DIR, get_page

SALE_DATES = [date(2024 + (11 + i) // 12, (11 + i) % 12 + 1, 1) for i in range(25)]
END = datetime(2026, 12, 26, tzinfo=timezone.utc)
PUBLIC = "https://www.deribit.com/api/v2/public/"
HOUR_MS = 3_600_000


def to_ms(moment):
    return int(moment.timestamp() * 1000)


def fetch_month(session, day):
    """Option trades of the 24 h before the sale and every listed future's price at 08:00."""
    sale = datetime(day.year, day.month, day.day, 8, tzinfo=timezone.utc)
    sale_ms = to_ms(sale)
    path = DATA_DIR / f"deribit_btc_option_trades_{day}_0800.csv"
    if not path.exists():
        rows = trades_api.download(sale_ms - 24 * HOUR_MS, sale_ms - 1)
        if not rows:
            print(f"{day}: NO OPTION TRADES", flush=True)
            return
        trades_api.save(rows, path)
    for future in sales.instruments(session, "future", sale_ms):
        if (future.get("settlement_period") != "perpetual"
                and future["creation_timestamp"] <= sale_ms < future["expiration_timestamp"]):
            sales.future_price(session, future["instrument_name"], sale_ms)
    sales.instruments(session, "option", sale_ms)
    print(f"{day}: ok", flush=True)


def fetch_chunks(session, name, method, params):
    """Fetch `method` in 30-day windows, one cache file per window."""
    folder = DATA_DIR / "market"
    folder.mkdir(parents=True, exist_ok=True)
    start = datetime(2024, 11, 30, tzinfo=timezone.utc)
    pages = []
    while start < END:
        stop = min(start + timedelta(days=30), END)
        path = folder / f"{name}_{start.date()}.json"
        if not path.exists():
            window = dict(params, start_timestamp=to_ms(start), end_timestamp=to_ms(stop) - 1)
            result = get_page(session, window, PUBLIC + method)
            path.write_text(json.dumps(result))
        pages.append(json.loads(path.read_text()))
        start = stop
    return pages


def fill_funding_gaps(session, hours):
    """The endpoint can leave out the hour at a window edge; request only those hours."""
    first, last = min(hours), max(hours)
    for stamp in range(first, last, HOUR_MS):
        if stamp in hours:
            continue
        path = DATA_DIR / "market" / f"funding_gap_{stamp}.json"
        if not path.exists():
            params = {"instrument_name": "BTC-PERPETUAL", "start_timestamp": stamp - HOUR_MS,
                      "end_timestamp": stamp + HOUR_MS}
            path.write_text(json.dumps(
                get_page(session, params, PUBLIC + "get_funding_rate_history")))
        for r in json.loads(path.read_text()):
            hours.setdefault(r["timestamp"], (r["interest_1h"], r["index_price"]))


def write(path, header, rows):
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def fetch_market(session):
    candles = fetch_chunks(session, "perp_1h", "get_tradingview_chart_data",
                           {"instrument_name": "BTC-PERPETUAL", "resolution": "60"})
    # The 07:00 candle closes at 08:00, so its close is the price at 08:00.
    perp = {}
    for page in candles:
        for tick, close in zip(page["ticks"], page["close"]):
            moment = datetime.fromtimestamp(tick / 1000, tz=timezone.utc)
            if moment.hour == 7:
                perp[moment.date()] = close
    write(DATA_DIR / "btc_perp_0800.csv", ["date", "price"], sorted(perp.items()))

    funding = fetch_chunks(session, "funding", "get_funding_rate_history",
                           {"instrument_name": "BTC-PERPETUAL"})
    hours = {r["timestamp"]: (r["interest_1h"], r["index_price"]) for page in funding for r in page}
    fill_funding_gaps(session, hours)
    write(DATA_DIR / "btc_funding.csv", ["timestamp", "interest_1h", "index_price"],
          [(t, *v) for t, v in sorted(hours.items())])

    path = DATA_DIR / "btc_delivery.csv"
    delivery, offset = {}, 0
    while True:
        page = get_page(session, {"index_name": "btc_usd", "count": 1000, "offset": offset},
                        PUBLIC + "get_delivery_prices")["data"]
        delivery.update({r["date"]: r["delivery_price"] for r in page})
        offset += len(page)
        if not page or min(r["date"] for r in page) < "2024-11-30":
            break
    write(path, ["date", "price"], sorted(delivery.items()))
    print(f"perp days: {len(perp)} | funding hours: {len(hours)} | delivery days: {len(delivery)}")


def main():
    with requests.Session() as session:
        for day in SALE_DATES:
            fetch_month(session, day)
        fetch_market(session)


if __name__ == "__main__":
    main()

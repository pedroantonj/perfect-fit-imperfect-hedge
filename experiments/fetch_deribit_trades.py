"""Download Deribit BTC option trades for the 24 h before 08:00 UTC on a given date.

Usage:    python experiments/fetch_deribit_trades.py [YYYY-MM-DD]   (default: 2026-12-01)
Requires: requests

These are executed trades, not quotes: there is no bid, ask or mid.
Trade `price` is in BTC, `iv` is in percent and `index_price` is in USD.
The window is [day-1 08:00, day 08:00). An existing CSV is reused, not downloaded again.
"""
import csv
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

URL = "https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
PAGE_SIZE = 1000
PAUSE_S = 0.5  # Deribit publishes no figure for per-IP public limits; stay well below.
MAX_RETRIES = 6


def get_page(session, params, url=URL):
    """Return one result page, backing off on rate limits and transient errors."""
    for attempt in range(MAX_RETRIES):
        try:
            response = session.get(url, params=params, timeout=60)
            limited = response.status_code == 429 or response.status_code >= 500
            if not limited:
                payload = response.json()
                error = payload.get("error")
                if not error:
                    return payload["result"]
                if error.get("code") != 10028:  # too_many_requests
                    sys.exit(f"Deribit error: {error}")
        except (requests.ConnectionError, requests.Timeout):
            pass
        time.sleep(2 ** (attempt + 1))
    sys.exit("Deribit did not answer after several retries; nothing was saved.")


def download(start_ms, end_ms):
    """Page forward in time; trades repeated at page edges are removed by trade_id."""
    trades = {}
    cursor = start_ms
    with requests.Session() as session:
        while True:
            page = get_page(
                session,
                {
                    "currency": "BTC",
                    "kind": "option",
                    "start_timestamp": cursor,
                    "end_timestamp": end_ms,
                    "count": PAGE_SIZE,
                    "sorting": "asc",
                    "include_old": "true",
                },
            )
            before = len(trades)
            for trade in page["trades"]:
                trades[trade["trade_id"]] = trade
            if not page["has_more"]:
                break
            if len(trades) == before:
                sys.exit("Pagination stalled; nothing was saved.")
            cursor = max(t["timestamp"] for t in page["trades"])
            time.sleep(PAUSE_S)
    return sorted(trades.values(), key=lambda t: (t["timestamp"], t["trade_seq"]))


def save(trades, path):
    fields = sorted({key for trade in trades for key in trade})
    path.parent.mkdir(exist_ok=True)
    partial = path.with_suffix(".tmp")
    with partial.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(trades)
    partial.replace(path)


def summarize(path):
    """Print at most 15 lines."""
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    names = {row["instrument_name"] for row in rows}
    parts = [name.split("-") for name in names]  # BTC-25DEC26-90000-C
    expiries = sorted({datetime.strptime(p[1], "%d%b%y").date() for p in parts})
    strikes = sorted({float(p[2]) for p in parts})
    calls = sum(p[3] == "C" for p in parts)
    times = [int(row["timestamp"]) for row in rows]
    first, last = (
        datetime.fromtimestamp(ms / 1000, tz=timezone.utc) for ms in (min(times), max(times))
    )

    print(f"File: {path}")
    print(f"Trades: {len(rows)}")
    print(f"First / last trade (UTC): {first:%m-%d %H:%M} / {last:%m-%d %H:%M}")
    print(f"Contracts: {len(names)} (calls {calls}, puts {len(names) - calls})")
    print(f"Expiries: {len(expiries)} ({expiries[0]} to {expiries[-1]})")
    print(f"Strikes: {len(strikes)} ({strikes[0]:,.0f} to {strikes[-1]:,.0f})")


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-12-01"
    end = datetime.strptime(day, "%Y-%m-%d").replace(hour=8, tzinfo=timezone.utc)
    if end > datetime.now(timezone.utc):
        sys.exit("The window has not closed yet.")

    path = DATA_DIR / f"deribit_btc_option_trades_{day}_0800.csv"
    if not path.exists():
        start_ms = int((end - timedelta(days=1)).timestamp() * 1000)
        trades = download(start_ms, int(end.timestamp() * 1000) - 1)
        if not trades:
            sys.exit("No trades returned for that window.")
        save(trades, path)
    summarize(path)


if __name__ == "__main__":
    main()

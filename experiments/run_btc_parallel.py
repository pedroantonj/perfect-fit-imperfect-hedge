"""Run run_btc_backtest.py with one process per (window, month). Same rules, same outputs.

Usage: PYTHONPATH=src python experiments/run_btc_parallel.py
Months are independent, so only the order of computation changes.
"""
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

import run_btc_backtest as runner

WORKERS = 6
serial_run = runner.run


def one(task):
    age, day = task
    return task, serial_run([day], age)


def main():
    tasks = [(age, day) for age in runner.AGES for day in runner.SALE_DATES]
    done = {}
    with ProcessPoolExecutor(WORKERS) as pool:
        for future in as_completed([pool.submit(one, t) for t in tasks]):
            task, result = future.result()
            done[task] = result
            print(f"progress {len(done)}/{len(tasks)}", flush=True)

    def collected(days, age):
        parts = [done[age, day] for day in days]
        return [m for p in parts for m in p[0]], [c for p in parts for c in p[1]]

    runner.run = collected
    runner.main()


if __name__ == "__main__":
    os.environ.update(OMP_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1")
    main()

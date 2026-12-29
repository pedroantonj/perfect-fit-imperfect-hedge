"""Cost stress test: same paths as the main experiment (N = 40), traded notionals saved so that
any stock / option cost level, and the cost of closing positions at maturity, can be applied
afterwards (costs do not change the hedging decisions).

Usage: python experiments/run_cost_stress.py run | analyze
"""

import itertools
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

from pfih.hedging.delta_hedge import (BSDelta, DeltaVega, HestonDelta,  # noqa: E402
                                      MinVarianceDelta, hedge_pnl)
from pfih.models import black_scholes as bs  # noqa: E402
from pfih.models import heston as hs  # noqa: E402
from pfih.models.heston_sim import simulate  # noqa: E402
from pfih.utils.config import load_config  # noqa: E402
from pfih.utils.seeding import spawn_rngs  # noqa: E402

OUT = Path("results/cost_stress")
N = 40
STRATS = ["BS", "HESTON", "MV", "DV", "MIS"]


def run_cell(task):
    cfg, m, T, stream = task
    p = cfg.heston
    spot, r, q = cfg.market.spot, cfg.market.rate, cfg.market.div_yield
    strike = m * spot
    s, v = simulate(p, spot, cfg.market.drift, T, cfg.hedging.n_sim_steps, cfg.run.n_paths,
                    spawn_rngs(cfg.run.seed, 12)[stream])  # same stream as run_main.py
    hs.clear_cache()
    prem = float(hs.price(spot, strike, T, r, q, p.v0, p))
    mis = hs.HestonParams(p.v0, p.kappa, p.theta, 0.2, -0.3)
    strat = {"BS": BSDelta(strike, r, q, bs.implied_vol(prem, spot, strike, T, r, q)),
             "HESTON": HestonDelta(strike, r, q, p), "MV": MinVarianceDelta(strike, r, q, p),
             "DV": DeltaVega(strike, strike, T, r, q, p), "MIS": HestonDelta(strike, r, q, mis)}
    out = {"premium": prem}
    for name, st in strat.items():
        res = hedge_pnl(s, v, strike, T, r, q, prem, st, N, 0.0)
        for key in ("pnl", "stock_notional_pv", "option_notional_pv", "closeout_stock_pv",
                    "closeout_option_pv"):
            out[f"{name}|{key}"] = getattr(res, key)
    path = OUT / "raw" / f"m{m}_T{T:.4f}.npz"
    np.savez_compressed(path, **out)
    return str(path)


def analyze():
    import pandas as pd
    rows = []
    scenarios = [(0.001, 0.001, False), (0.001, 0.001, True), (0.001, 0.01, True),
                 (0.001, 0.02, True), (0.001, 0.05, True)]
    breakeven = []
    for f in sorted((OUT / "raw").glob("*.npz")):
        d = np.load(f)
        prem = float(d["premium"])
        m, T = f.stem.split("_")
        for cs, co, close in scenarios:
            for s in STRATS:
                cost = cs * (d[f"{s}|stock_notional_pv"] + (d[f"{s}|closeout_stock_pv"] if close else 0)) \
                    + co * (d[f"{s}|option_notional_pv"] + (d[f"{s}|closeout_option_pv"] if close else 0))
                net = d[f"{s}|pnl"] - cost
                rows.append(dict(cell=f"{m}, {T}", stock_cost=cs, option_cost=co, closeout=close,
                                 strategy=s, rmse_net=float(np.sqrt(np.mean(net**2)) / prem)))
        # option cost at which delta-vega stops beating minimum-variance (stock cost 0.1%, with close-out)
        def gap(co):
            f_ = lambda s: np.sqrt(np.mean((d[f"{s}|pnl"] - 0.001 * (d[f"{s}|stock_notional_pv"] + d[f"{s}|closeout_stock_pv"])
                                            - co * (d[f"{s}|option_notional_pv"] + d[f"{s}|closeout_option_pv"]))**2))
            return f_("DV") - f_("MV")
        grid = np.linspace(0, 0.5, 501)
        g = np.array([gap(c) for c in grid])
        cross = grid[np.argmax(g > 0)] if np.any(g > 0) else np.nan
        breakeven.append(dict(cell=f"{m}, {T}", dv_stops_winning_at_option_cost=cross))
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "summary.csv", index=False)
    pd.DataFrame(breakeven).to_csv(OUT / "breakeven.csv", index=False)
    wins = {}
    for (cs, co, close), g in df.groupby(["stock_cost", "option_cost", "closeout"]):
        piv = g.pivot(index="cell", columns="strategy", values="rmse_net")
        wins[(cs, co, close)] = int((piv.DV < piv[["BS", "HESTON", "MV"]].min(axis=1)).sum())
    print("cells (of 9) where delta-vega still beats the best stock-only hedge:")
    for k, w in wins.items():
        print(f"  stock {k[0]:.3%} option {k[1]:.1%} close-out={k[2]!s:5}: {w}/9")
    print(pd.DataFrame(breakeven).round(3).to_string(index=False))


if __name__ == "__main__":
    OUT.joinpath("raw").mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "run":
        cfg = load_config("configs/default.toml")
        cells = list(itertools.product(cfg.option.moneyness, cfg.option.maturities))
        tasks = [(cfg, m, T, i) for i, (m, T) in enumerate(cells)]
        with ProcessPoolExecutor(9) as ex:
            for p_ in ex.map(run_cell, tasks):
                print("done", p_, flush=True)
    else:
        analyze()

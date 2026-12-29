"""Phase 4 experiment runner (follows docs/preregistration.md exactly).

Usage: python experiments/run_main.py [--config configs/default.toml]
Writes raw per-path results to results/raw/ (git-ignored, reproducible from the seed).
"""

import argparse
import itertools
import logging
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one thread per worker process

import numpy as np  # noqa: E402

from pfih.hedging.delta_hedge import (BSDelta, DeltaVega, HestonDelta,  # noqa: E402
                                      MinVarianceDelta, hedge_pnl)
from pfih.models import black_scholes as bs  # noqa: E402
from pfih.models import heston as hs  # noqa: E402
from pfih.models.heston_sim import simulate  # noqa: E402
from pfih.utils.config import load_config  # noqa: E402
from pfih.utils.log import setup_logging  # noqa: E402
from pfih.utils.seeding import spawn_rngs  # noqa: E402

MIS = dict(rho=-0.3, xi=0.2)  # misspecified parameters (pre-registered)


def run_cell(task: dict) -> str:
    """Simulate one (parameter set, moneyness, maturity) cell and hedge with all strategies."""
    cfg, params = task["cfg"], task["params"]
    m, T, ns, cost = task["moneyness"], task["maturity"], task["ns"], task["cost"]
    spot, r, q = cfg.market.spot, cfg.market.rate, cfg.market.div_yield
    strike = m * spot
    rng = spawn_rngs(task["seed"], task["n_streams"])[task["stream"]]
    s, v = simulate(params, spot, cfg.market.drift, T, cfg.hedging.n_sim_steps,
                    cfg.run.n_paths, rng)
    premium = float(hs.price(spot, strike, T, r, q, params.v0, params))
    sigma_hat = bs.implied_vol(premium, spot, strike, T, r, q)
    mis = hs.HestonParams(params.v0, params.kappa, params.theta, MIS["xi"], MIS["rho"])
    strategies = {
        "BS": BSDelta(strike, r, q, sigma_hat),
        "HESTON": HestonDelta(strike, r, q, params),
        "MV": MinVarianceDelta(strike, r, q, params),
        "DV": DeltaVega(strike, strike, T, r, q, params),
        "MIS": HestonDelta(strike, r, q, mis),
    }
    out = {"premium": premium, "sigma_hat": sigma_hat}
    for n in ns:
        for name, strat in strategies.items():
            res = hedge_pnl(s, v, strike, T, r, q, premium, strat, n, cost)
            out[f"{name}|{n}|pnl_net"] = res.pnl
            out[f"{name}|{n}|cost"] = res.costs  # pnl_free = pnl_net + cost
            out[f"{name}|{n}|turnover"] = res.turnover
    path = Path(task["outdir"]) / f"{task['tag']}_m{m}_T{T:.4f}.npz"
    np.savez_compressed(path, **out)
    return str(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.toml")
    ap.add_argument("--outdir", default="results/raw")
    args = ap.parse_args()
    cfg = load_config(args.config)
    Path(args.outdir).mkdir(parents=True, exist_ok=True)
    log = setup_logging(logging.INFO, Path("results/run_main.log"))
    cost = cfg.hedging.secondary_cost_rate  # one run with costs; pnl_free = pnl_net + cost

    cells = list(itertools.product(cfg.option.moneyness, cfg.option.maturities))
    robust = {
        "rho0": hs.HestonParams(0.04, 2.0, 0.04, 0.3, 0.0),
        "rho-0.3": hs.HestonParams(0.04, 2.0, 0.04, 0.3, -0.3),
        "xi0.45": hs.HestonParams(0.04, 3.0, 0.04, 0.45, -0.7),
    }
    n_streams = len(cells) + len(robust)
    base = dict(cfg=cfg, seed=cfg.run.seed, n_streams=n_streams, cost=cost, outdir=args.outdir)
    tasks = [dict(base, tag="main", params=cfg.heston, moneyness=m, maturity=T,
                  ns=cfg.hedging.rebalances, stream=i) for i, (m, T) in enumerate(cells)]
    tasks += [dict(base, tag=f"robust_{name}", params=p, moneyness=1.0, maturity=0.25,
                   ns=[20, 80], stream=len(cells) + j)
              for j, (name, p) in enumerate(robust.items())]
    log.info("config=%s seed=%d paths=%d tasks=%d", args.config, cfg.run.seed,
             cfg.run.n_paths, len(tasks))
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=min(8, len(tasks))) as ex:
        for path in ex.map(run_cell, tasks):
            log.info("done %s (%.0fs)", path, time.time() - t0)


if __name__ == "__main__":
    main()

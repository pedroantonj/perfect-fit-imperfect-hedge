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
    """Run one task; a QuadratureError is reported as a string (never swallowed silently)."""
    try:
        return _run_cell(task)
    except hs.QuadratureError as exc:
        return f"FAILED {task['tag']} m={task['moneyness']} T={task['maturity']} N={task['ns']}: {exc}"


def _run_cell(task: dict) -> str:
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
    hs.clear_cache()
    out = {"premium": premium, "sigma_hat": sigma_hat}
    for n in ns:
        for name, strat in strategies.items():
            res = hedge_pnl(s, v, strike, T, r, q, premium, strat, n, cost)
            out[f"{name}|{n}|pnl_net"] = res.pnl
            out[f"{name}|{n}|cost"] = res.costs  # pnl_free = pnl_net + cost
            out[f"{name}|{n}|turnover"] = res.turnover
    out["node_evals"] = hs.STATS["node_evals"]
    out["max_nodes"] = hs.STATS["max_nodes"]
    out["max_umult"] = hs.STATS["max_umult"]
    path = Path(task["outdir"]) / f"{task['tag']}_m{m}_T{T:.4f}_N{ns[0]}.npz"
    np.savez_compressed(path, **out)
    return str(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.toml")
    ap.add_argument("--outdir", default="results/raw")
    ap.add_argument("--only-n", type=int, nargs="*", default=None, help="restrict to these N")
    ap.add_argument("--workers", type=int, default=0, help="processes (default: all cores)")
    ap.add_argument("--sample", type=int, default=0, help="cost sample: first k ATM T=0.25 tasks")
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
    # one task per (cell, N): independent, balanced across cores; every task of a cell
    # re-simulates the same paths (same spawned stream), so strategies stay paired.
    tasks = [dict(base, tag="main", params=cfg.heston, moneyness=m, maturity=T,
                  ns=[n], stream=i) for i, (m, T) in enumerate(cells)
             for n in cfg.hedging.rebalances]
    tasks += [dict(base, tag=f"robust_{name}", params=p, moneyness=1.0, maturity=0.25,
                   ns=[n], stream=len(cells) + j)
              for j, (name, p) in enumerate(robust.items()) for n in (20, 80)]
    if args.only_n:
        tasks = [t for t in tasks if t["ns"][0] in args.only_n]
    if args.sample:
        tasks = [t for t in tasks if t["tag"] == "main" and t["moneyness"] == 1.0
                 and t["maturity"] == 0.25][: args.sample]
    # priority order (design unchanged): pre-registered primary N=40 first, then N=160
    # (H3), then the rest, so the confirmatory analyses finish first if time runs out
    # cheap and informative first; N=80 and N=160 (hardest states, near-expiry dates) last
    prio = {40: 0, 5: 1, 10: 1, 20: 2, 80: 5, 160: 6}

    def key(t):
        if t["tag"] != "main":
            return 3 if t["ns"][0] == 20 else 7
        if t["ns"][0] == 160 and t["moneyness"] == 1.0 and t["maturity"] == 0.25:
            return 0.5  # the only N=160 cell H3 needs
        return prio[t["ns"][0]]

    tasks.sort(key=key)
    # resume: skip tasks whose output already exists
    tasks = [t for t in tasks if not (Path(args.outdir) / (
        f"{t['tag']}_m{t['moneyness']}_T{t['maturity']:.4f}_N{t['ns'][0]}.npz")).exists()]
    log.info("config=%s seed=%d paths=%d tasks=%d", args.config, cfg.run.seed,
             cfg.run.n_paths, len(tasks))
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=min(args.workers or os.cpu_count() or 8, len(tasks))) as ex:
        for path in ex.map(run_cell, tasks):
            log.info("done %s (%.0fs)", path, time.time() - t0)


if __name__ == "__main__":
    main()

"""Why does a wrong-parameter Heston delta (MIS) hedge better than the true one (H5)?

Hypothesis to test: MIS is closer to the minimum-variance delta (MV) than the true Heston delta
is, and it wins exactly where that is so. Writes results/h5_diagnosis.csv.
"""

import itertools

import numpy as np
import pandas as pd

from pfih.models import black_scholes as bs
from pfih.models import heston as hs
from pfih.models.heston_sim import simulate
from pfih.utils.config import load_config
from pfih.utils.seeding import spawn_rngs

cfg = load_config("configs/default.toml")
p, r, q, S0 = cfg.heston, cfg.market.rate, cfg.market.div_yield, cfg.market.spot
mis = hs.HestonParams(p.v0, p.kappa, p.theta, 0.2, -0.3)

print("Initial deltas (t=0, v=v0), T = 3 months:")
print("K/S0   BS(impl vol)  HESTON   MIS     MV")
init_rows = []
for m in cfg.option.moneyness:
    K, T = m * S0, 0.25
    prem = float(hs.price(S0, K, T, r, q, p.v0, p))
    d, vs = (float(x) for x in hs.delta_and_variance_sensitivity(S0, K, T, r, q, p.v0, p))
    row = dict(moneyness=m, BS=float(bs.delta(S0, K, T, r, q, bs.implied_vol(prem, S0, K, T, r, q))), HESTON=d,
               MIS=float(hs.delta(S0, K, T, r, q, p.v0, mis)), MV=d + p.rho * p.xi / S0 * vs)
    init_rows.append(row)
    print(f"{m:4.1f}   {row['BS']:.3f}         {row['HESTON']:.3f}    {row['MIS']:.3f}   {row['MV']:.3f}")
pd.DataFrame(init_rows).to_csv("results/h5_initial_deltas.csv", index=False)

summ = pd.read_csv("results/tables/summary.csv")
summ = summ[(summ.tag == "main") & (summ.N == 40)]
rows = []
cells = list(itertools.product(cfg.option.moneyness, cfg.option.maturities))
for i, (m, T) in enumerate(cells):
    K = m * S0
    s, v = simulate(p, S0, cfg.market.drift, T, cfg.hedging.n_sim_steps, 1000, spawn_rngs(cfg.run.seed, 12)[i])
    prem = float(hs.price(S0, K, T, r, q, p.v0, p))
    sig = bs.implied_vol(prem, S0, K, T, r, q)
    n_h = 20
    st = cfg.hedging.n_sim_steps // n_h
    dist = {"HESTON": [], "MIS": [], "BS": []}
    bias = {"HESTON": [], "MIS": [], "BS": []}
    for k in range(n_h):
        S, vv, tau = s[:, k * st], v[:, k * st], T - k * T / n_h
        d, vs = hs.delta_and_variance_sensitivity(S, K, tau, r, q, vv, p)
        mv = d + p.rho * p.xi / S * vs
        cand = {"HESTON": d, "MIS": hs.delta(S, K, tau, r, q, vv, mis), "BS": bs.delta(S, K, tau, r, q, sig)}
        for nme, x in cand.items():
            dist[nme].append(np.mean(np.abs(x - mv)))
            bias[nme].append(np.mean(x - mv))
    g = summ[(summ.moneyness == m) & np.isclose(summ.maturity, T)].set_index("strategy").rmse_free
    rows.append(dict(moneyness=m, maturity=round(T, 4),
                     dist_HESTON=np.mean(dist["HESTON"]), dist_MIS=np.mean(dist["MIS"]), dist_BS=np.mean(dist["BS"]),
                     mis_closer_to_MV=np.mean(dist["MIS"]) < np.mean(dist["HESTON"]),
                     rmse_MIS_lt_HESTON=bool(g["MIS"] < g["HESTON"]),
                     bias_HESTON=np.mean(bias["HESTON"]), bias_MIS=np.mean(bias["MIS"])))
df = pd.DataFrame(rows)
df.to_csv("results/h5_diagnosis.csv", index=False)
print("\nMean |delta - delta_MV| along paths (20 dates, 1000 paths) and the H5 outcome per cell:")
print(df.round(4).to_string(index=False))
print("\nAgreement: MIS closer to MV  <=>  MIS hedges better:",
      int((df.mis_closer_to_MV == df.rmse_MIS_lt_HESTON).sum()), "/ 9 cells")

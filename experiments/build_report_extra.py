"""Markdown for report sections 5 (calibration), 6.5 (cost stress) and 6.6 (H5 diagnosis),
generated from results/calibration, results/cost_stress and results/h5_*.csv."""

import json

import numpy as np
import pandas as pd


def _md(df, fmt="{:.4f}", index=True):
    cols = list(df.columns)
    head = ["" ] + cols if index else cols
    lines = ["| " + " | ".join(map(str, head)) + " |", "|" + "---|" * len(head)]
    for idx, row in df.iterrows():
        vals = [fmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in row]
        lines.append("| " + " | ".join(([str(idx)] if index else []) + vals) + " |")
    return "\n".join(lines)


def extras() -> dict:
    out = {}
    # ---------------- calibration ----------------
    fit = json.load(open("results/calibration/fit.json"))
    sm = pd.read_csv("results/calibration/summary.csv")
    pdif = pd.read_csv("results/calibration/paired_differences.csv")

    def cnt(comp):
        g = pdif[pdif.comparison == comp]
        return int(g.a_better.sum()), int(g.a_worse.sum())

    par = pd.DataFrame({"calibrated plain Heston": fit["params"], "diffusive part of the market": fit["true_heston_part"]}).T
    par.index.name = ""
    tab = sm.set_index("cell")[["premium", "BS", "CAL", "CALMV", "CALDV", "TRUE"]]
    tab.index.name = "cell"
    n_cal_bs, w_cal_bs = cnt("CAL - BS")
    n_true_bs, w_true_bs = cnt("TRUE - BS")
    n_mv_cal, _ = cnt("CALMV - CAL")
    n_mv_bs, _ = cnt("CALMV - BS")
    n_dv_mv, _ = cnt("CALDV - CALMV")
    n_dv_bs, _ = cnt("CALDV - BS")
    out["cal"] = dict(cal_worse_bs=w_cal_bs, cal_better_bs=n_cal_bs, true_worse_bs=w_true_bs, dv_better_mv=n_dv_mv)
    out["calibration"] = f'''## 5. Perfect fit, imperfect hedge: calibration to a surface from a different model
**Design.** The "market" is a Bates model: the Heston dynamics of section 3 plus log-normal jumps
(intensity {fit["jumps"]["lam"]} per year, mean log jump {fit["jumps"]["mean"]}, standard deviation
{fit["jumps"]["std"]}). We compute at t = 0 the prices of {fit["n_options"]} calls (7 strikes, K/S0 from 0.85
to 1.15, at 1, 3, 6 and 12 months). A plain Heston model, which has no jumps, is calibrated to them by least
squares on price errors divided by the Black-Scholes vega (approximately implied-volatility errors), from
{fit["starts"]} starting points. The short call is then hedged in the Bates world (N = 40, 3000 paths, seed
20270117, no costs) with: the BS delta at the option's implied vol; the calibrated Heston delta (CAL); its
minimum-variance version (CALMV); delta-vega built on the calibrated model (CALDV), with the second option
valued at the true market price; and the true Bates delta (TRUE, an oracle that knows the jump process).

**Fit.** Implied-volatility RMSE {fit["iv_rmse_volpts"]:.2f} volatility points, largest error
{fit["iv_max_abs_volpts"]:.2f} points: a close fit, not a perfect one (figure below). All starting points reached
the same optimum. The calibrated parameters are far from the diffusive part of the market, because plain Heston
absorbs the jumps with a very large vol-of-vol and fast mean reversion (the Feller condition fails):

{_md(par.astype(float), "{:.3f}")}

![Calibration fit](../results/figures/calibration_fit.png)

**Hedging.** RMSE of the discounted hedging P&L divided by the premium (lower is better):

{_md(tab, "{:.4f}")}

![Calibration hedging](../results/figures/calibration_hedge.png)

Paired bootstrap comparisons (95% intervals, per cell): the calibrated Heston delta was worse than the BS delta in
{w_cal_bs} of 9 cells and better in {n_cal_bs}; the true Bates delta was worse than the BS delta in {w_true_bs}
of 9 and better in {n_true_bs}; the calibrated minimum-variance delta was better than the calibrated Heston
delta in {n_mv_cal} of 9 and better than BS in {n_mv_bs}; delta-vega on the calibrated model was better than
its minimum-variance version in {n_dv_mv} of 9 and better than BS in {n_dv_bs}. Per-cell numbers:
`results/calibration/paired_differences.csv`.

**Reading** (interpretation, not additional tests). A surface fit to within about 0.4 volatility points did not
translate into a better hedge than the naive BS delta at the implied vol; the model delta was worse in most
cells. Even the true model's delta did not help, which fits the finding of section 6 that a model delta is not the
variance-minimising hedge, and delta hedging cannot remove jump risk. Using the variance-aware correction and, much
more, a second option reduced the error, so a calibrated model was useful through those corrections rather than
through its delta. This is one jump specification, one calibration date and one seed.
'''
    # ---------------- cost stress ----------------
    cs = pd.read_csv("results/cost_stress/summary.csv")
    be = pd.read_csv("results/cost_stress/breakeven.csv")
    rows = {}
    for (sc, oc, cl), g in cs.groupby(["stock_cost", "option_cost", "closeout"]):
        piv = g.pivot(index="cell", columns="strategy", values="rmse_net")
        rows[(sc, oc, cl)] = int((piv.DV < piv[["BS", "HESTON", "MV"]].min(axis=1)).sum())
    wt = pd.DataFrame([dict(option_cost=f"{oc:.1%}", closeout="yes" if cl else "no", cells=f"{w}/9")
                       for (sc, oc, cl), w in rows.items()])
    be2 = be.copy()
    be2["dv_stops_winning_at_option_cost"] = (be2.dv_stops_winning_at_option_cost * 100).map("{:.1f}%".format)
    be2 = be2.set_index("cell")
    be2.index.name = "cell"
    out["cost"] = f'''### 6.5 Cost stress test (N = 40)
The costs of sections 6.1-6.3 charge 0.1% on stock and on option trades and nothing to close positions at
maturity, which is optimistic for delta-vega (options usually cost far more to trade than stock). This test
reuses the main run's paths and charges 0.1% on stock throughout, a higher rate on option notional (0.1%, 1%, 2%,
5%), and the same rates to close the final stock and option positions at maturity. Cells (of 9) where delta-vega
still has a lower net RMSE/premium than the best stock-only hedge:

{_md(wt, index=False)}

Break-even: the option cost at which delta-vega stops beating the minimum-variance delta (stock 0.1%, with
close-out), by cell:

{_md(be2, "{}")}

![Cost stress](../results/figures/cost_stress.png)

Delta-vega's advantage holds while option trading is cheap and disappears at option costs of roughly 1% to 3% in
most cells (about 3% for the ATM 3-month call); at 5% it still wins in only 3 of 9 cells. In the (0.9, 1 month)
cell it already loses once closing costs are charged. The stock-only hedges do not trade options, so their results
do not change with the option cost.
'''
    # ---------------- H5 diagnosis ----------------
    d0 = pd.read_csv("results/h5_initial_deltas.csv").set_index("moneyness")
    d0.index.name = "K/S0 (T = 3 months)"
    dg = pd.read_csv("results/h5_diagnosis.csv")
    agree = int((dg.mis_closer_to_MV == dg.rmse_MIS_lt_HESTON).sum())
    closer = int(dg.mis_closer_to_MV.sum())
    dg2 = dg.assign(cell=[f"{m}, {t}" for m, t in zip(dg.moneyness, dg.maturity)]).set_index("cell")[
        ["dist_HESTON", "dist_MIS", "mis_closer_to_MV", "rmse_MIS_lt_HESTON"]]
    dg2 = dg2.rename(columns={"dist_HESTON": "mean abs(Heston - MV)", "dist_MIS": "mean abs(MIS - MV)",
                              "mis_closer_to_MV": "MIS closer to MV", "rmse_MIS_lt_HESTON": "MIS hedges better"})
    out["h5_agree"] = agree
    out["h5"] = f'''### 6.6 Why does the wrong-parameter Heston delta win? (diagnostic for H5)
Conjecture: shrinking rho and xi moves the delta towards the minimum-variance delta (MV), which is the better
hedge. Initial deltas of the 3-month call (t = 0, v = v0):

{_md(d0, "{:.3f}")}

For the ATM call the wrong-parameter delta (0.553) is between the Heston delta (0.585) and MV (0.503), as
conjectured. For K/S0 = 1.1 it is not (0.193 against 0.188, MV 0.134). Along the simulated paths (20 hedge dates,
1000 paths per cell) the average distance to MV and the outcome at N = 40 are:

{_md(dg2, "{:.4f}")}

The wrong-parameter delta is closer to MV in {closer} of 9 cells, and being closer coincides with hedging better in
{agree} of 9 cells; the exception is (1.1, 3 months), where it hedges better without being closer. The Heston delta
is also systematically above MV (positive bias in every cell), and the BS delta is closer to MV than the Heston delta
in most cells, which is consistent with H2. This supports the conjecture without proving it (descriptive, one seed,
1000 paths).
'''
    return out


if __name__ == "__main__":
    for v in extras().values():
        print(v if isinstance(v, str) else v)

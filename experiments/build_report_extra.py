"""Tables and counts for docs/report.md taken from results/calibration, results/cost_stress,
results/h5_*.csv and the ES95 / cost columns of results/tables/summary.csv."""

import json

import numpy as np
import pandas as pd

STRATS = ["BS", "HESTON", "MV", "DV", "MIS"]


def _md(df, fmt="{:.4f}", index=True):
    cols = list(df.columns)
    head = ([df.index.name or ""] if index else []) + cols
    lines = ["| " + " | ".join(map(str, head)) + " |", "|" + "---|" * len(head)]
    for idx, row in df.iterrows():
        vals = [fmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in row]
        lines.append("| " + " | ".join(([str(idx)] if index else []) + vals) + " |")
    return "\n".join(lines)


def _calibration() -> dict:
    fit = json.load(open("results/calibration/fit.json"))
    sm = pd.read_csv("results/calibration/summary.csv")
    pdif = pd.read_csv("results/calibration/paired_differences.csv")
    par = pd.DataFrame({"calibrated plain Heston": fit["params"],
                        "diffusive part of the market": fit["true_heston_part"]}).T
    par.index.name = "parameters"
    tab = sm.set_index("cell")[["premium", "BS", "CAL", "CALMV", "CALDV", "TRUE"]]
    counts = []
    for comp in ("CAL - BS", "TRUE - BS", "CAL - TRUE", "CALMV - CAL", "CALMV - BS",
                 "CALDV - CALMV", "CALDV - BS"):
        g = pdif[pdif.comparison == comp]
        b, w = int(g.a_better.sum()), int(g.a_worse.sum())
        counts.append({"comparison (first vs second)": comp.replace(" - ", " vs "),
                       "first better": f"{b}/9", "first worse": f"{w}/9",
                       "interval includes 0": f"{9 - b - w}/9"})
    return dict(fit=fit, params=_md(par.astype(float), "{:.3f}"), table=_md(tab),
                counts=_md(pd.DataFrame(counts), index=False))


def _cost_stress() -> dict:
    cs = pd.read_csv("results/cost_stress/summary.csv")
    be = pd.read_csv("results/cost_stress/breakeven.csv")
    wins = []
    for (_, oc, cl), g in cs.groupby(["stock_cost", "option_cost", "closeout"]):
        piv = g.pivot(index="cell", columns="strategy", values="rmse_net")
        w = int((piv.DV < piv[["BS", "HESTON", "MV"]].min(axis=1)).sum())
        wins.append({"option cost": f"{oc:.1%}", "positions closed at T": "yes" if cl else "no",
                     "cells where DV is lowest": f"{w}/9"})
    b = be.set_index("cell")
    b.index.name = "cell"
    col = "break-even option cost"
    b[col] = (b.pop("dv_stops_winning_at_option_cost") * 100).map("{:.1f}%".format)
    return dict(wins=_md(pd.DataFrame(wins), index=False), breakeven=_md(b, "{}"))


def _h5() -> dict:
    d0 = pd.read_csv("results/h5_initial_deltas.csv").set_index("moneyness")
    d0.index.name = "K/S0 (T = 3 months)"
    dg = pd.read_csv("results/h5_diagnosis.csv")
    dg2 = dg.assign(cell=[f"{m}, {t}" for m, t in zip(dg.moneyness, dg.maturity)]).set_index("cell")[
        ["dist_HESTON", "dist_MIS", "mis_closer_to_MV", "rmse_MIS_lt_HESTON"]]
    dg2 = dg2.rename(columns={"dist_HESTON": "mean abs(Heston - MV)", "dist_MIS": "mean abs(MIS - MV)",
                              "mis_closer_to_MV": "MIS closer to MV", "rmse_MIS_lt_HESTON": "MIS hedges better"})
    return dict(initial=_md(d0, "{:.3f}"), paths=_md(dg2), atm=d0.loc[1.0], otm=d0.loc[1.1],
                closer=int(dg.mis_closer_to_MV.sum()),
                agree=int((dg.mis_closer_to_MV == dg.rmse_MIS_lt_HESTON).sum()),
                bs_closer=int((dg.dist_BS < dg.dist_HESTON).sum()),
                bias_positive=int((dg.bias_HESTON > 0).sum()))


def _secondary() -> dict:
    d = pd.read_csv("results/tables/summary.csv")
    n40 = d[(d.tag == "main") & (d.N == 40)]
    es = n40.pivot_table(index=["moneyness", "maturity"], columns="strategy", values="es95_free")[STRATS]
    counts = {f"{a}<{b}": int((es[a] < es[b]).sum())
              for a, b in (("MV", "HESTON"), ("BS", "HESTON"), ("DV", "MV"), ("MIS", "HESTON"))}
    es.index = [f"{m}, {t:.4f}" for m, t in es.index]
    es.index.name = "K/S0, T"
    atm = n40[(n40.moneyness == 1.0) & np.isclose(n40.maturity, 0.25)].set_index("strategy")
    return dict(es=_md(es), es_counts=counts, cost=atm.cost_over_premium)


def extras() -> dict:
    return dict(cal=_calibration(), cost=_cost_stress(), h5=_h5(), sec=_secondary())

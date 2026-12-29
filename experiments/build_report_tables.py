"""Markdown tables for docs/report.md, generated from results/tables/summary.csv."""

import numpy as np
import pandas as pd

S = ["BS", "HESTON", "MV", "DV", "MIS"]
MAT = {0.0833: "1m", 0.25: "3m", 0.5: "6m"}


def md(df, fmt="{:.4f}"):
    cols = list(df.columns)
    lines = ["| " + " | ".join([df.index.name or ""] + [str(c) for c in cols]) + " |",
             "|" + "---|" * (len(cols) + 1)]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [fmt.format(v) if isinstance(v, (float, np.floating)) else str(v)
                                                    for v in row]) + " |")
    return "\n".join(lines)


def build(path="results/tables/summary.csv") -> dict:
    d = pd.read_csv(path)
    m = d[d.tag == "main"]
    out = {}
    n40 = m[m.N == 40]
    lines = ["| K/S0 | T (years) | Premium | " + " | ".join(S) + " |", "|---|---|---|" + "---|" * len(S)]
    for (mo, ma), g in n40.groupby(["moneyness", "maturity"]):
        g = g.set_index("strategy")
        lines.append(f"| {mo} | {ma:.4f} | {g.premium.iloc[0]:.3f} | "
                     + " | ".join(f"{g.loc[s, 'rmse_free']:.4f}" for s in S) + " |")
    out["n40"] = "\n".join(lines) + "\n"
    a = m[(m.moneyness == 1.0) & np.isclose(m.maturity, 0.25)]
    out["grid_free"] = md(a.pivot(index="N", columns="strategy", values="rmse_free")[S])
    out["grid_net"] = md(a.pivot(index="N", columns="strategy", values="rmse_net")[S])
    best = m.loc[m.groupby(["moneyness", "maturity", "strategy"]).rmse_net.idxmin()]
    t = best.pivot_table(index=["moneyness", "maturity"], columns="strategy", values="N")[S].astype(int)
    t.index = [f"{mo}, {MAT[min(MAT, key=lambda k: abs(k - ma))]}" for mo, ma in t.index]
    t.index.name = "K/S0, T"
    out["best_n"] = md(t, "{}")
    p = m[m.N.isin([40, 160])].pivot_table(index=["moneyness", "maturity", "strategy"], columns="N",
                                           values="rmse_free").reset_index()
    p["slope"] = np.log(p[160] / p[40]) / np.log(4)
    sl = p.pivot_table(index=["moneyness", "maturity"], columns="strategy", values="slope")[S]
    sl.index = [f"{mo}, {MAT[min(MAT, key=lambda k: abs(k - ma))]}" for mo, ma in sl.index]
    sl.index.name = "K/S0, T"
    out["slopes"] = md(sl, "{:+.2f}")
    r = d[d.tag != "main"].copy()
    r["set"] = r.tag.str.replace("robust_", "")
    base = m[(m.moneyness == 1.0) & np.isclose(m.maturity, 0.25) & m.N.isin([20, 80])].assign(set="base (rho=-0.7)")
    r = pd.concat([base, r])
    rb = r.pivot_table(index=["set", "N"], columns="strategy", values="rmse_free")[S]
    rb["MV/HESTON"] = rb.MV / rb.HESTON
    rb["BS/HESTON"] = rb.BS / rb.HESTON
    rb.index = [f"{s}, N={n}" for s, n in rb.index]
    rb.index.name = "parameter set"
    out["robust"] = md(rb, "{:.3f}")
    return out


if __name__ == "__main__":
    for k, v in build().items():
        print(f"## {k}\n{v}\n")

"""Phase 4/5 analysis: tables and hypothesis verdicts (rules written before the runs).

Reads results/raw/*.npz and writes results/tables/*.csv and results/hypotheses.md.
Decision rules are exactly those of docs/preregistration.md.
"""

import re
from pathlib import Path

import numpy as np
import pandas as pd

from pfih.evaluation.metrics import expected_shortfall
from pfih.utils.seeding import make_rng

RAW, OUT, HYP = Path("results/raw"), Path("results/tables"), Path("results/hypotheses.md")
STRATS = ["BS", "HESTON", "MV", "DV", "MIS"]
N_BOOT, N_PRIMARY, N_SECOND = 1000, 40, 160


def rmse(x, prem):
    return float(np.sqrt(np.mean(x**2)) / prem)


def _cells():
    """Group per-(cell, N) files into one dict of arrays per cell."""
    groups = {}
    for path in sorted(RAW.glob("*.npz")):
        tag, m, t = re.match(r"(.+?)_m([\d.]+)_T([\d.]+)_N\d+\.npz", path.name).groups()
        groups.setdefault((tag, float(m), float(t)), []).append(path)
    for (tag, m, t), paths in groups.items():
        merged = {}
        for p in paths:
            d = np.load(p)
            merged.update({k: d[k] for k in d.files if "|" in k or k in ("premium", "sigma_hat")})
        yield tag, m, t, merged


def paired_diff(a, b, prem, rng):
    """RMSE/premium of a minus that of b, with a path-level paired bootstrap 95% CI."""
    n = len(a)
    vals = np.empty(N_BOOT)
    for k in range(N_BOOT):
        idx = rng.integers(0, n, n)
        vals[k] = rmse(a[idx], prem) - rmse(b[idx], prem)
    return rmse(a, prem) - rmse(b, prem), *np.quantile(vals, [0.025, 0.975])


def tables():
    rows = []
    for tag, m, t, d in _cells():
        prem = float(d["premium"])
        ns = sorted({int(k.split("|")[1]) for k in d if "|" in k})
        for n in ns:
            for s in STRATS:
                net, cost = d[f"{s}|{n}|pnl_net"], d[f"{s}|{n}|cost"]
                free = net + cost
                rows.append(dict(
                    tag=tag, moneyness=m, maturity=t, N=n, strategy=s, premium=prem,
                    rmse_free=rmse(free, prem), rmse_net=rmse(net, prem),
                    es95_free=expected_shortfall(free) / prem,
                    mean_free=free.mean() / prem, std_free=free.std(ddof=1) / prem,
                    cost_over_premium=cost.mean() / prem,
                    turnover=d[f"{s}|{n}|turnover"].mean()))
    df = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "summary.csv", index=False)
    return df


def hypotheses():
    rng = make_rng(12345)
    res = {k: [] for k in ("H1", "H2", "H4a", "H4b", "H5")}
    detail = []
    for tag, m, t, d in _cells():
        if tag != "main":
            continue
        prem, n = float(d["premium"]), N_PRIMARY
        f = {s: d[f"{s}|{n}|pnl_net"] + d[f"{s}|{n}|cost"] for s in STRATS}
        nt = {s: d[f"{s}|{n}|pnl_net"] for s in STRATS}
        for key, (a, b, sign) in {"H1": ("MV", "HESTON", -1), "H2": ("BS", "HESTON", -1),
                                  "H4a": ("DV", "MV", -1), "H5": ("MIS", "HESTON", 1)}.items():
            diff, lo, hi = paired_diff(f[a], f[b], prem, rng)
            ok = (hi < 0) if sign < 0 else (lo > 0)
            res[key].append(ok)
            detail.append((key, m, t, f"{a}-{b}", diff, lo, hi, ok))
        r_free = rmse(f["DV"], prem) / rmse(f["MV"], prem)
        r_net = rmse(nt["DV"], prem) / rmse(nt["MV"], prem)
        res["H4b"].append(r_net > r_free)
        detail.append(("H4b", m, t, "ratio DV/MV net vs free", r_net - r_free, np.nan, np.nan, r_net > r_free))
    # H3: slope N=40 -> 160 at ATM, T=0.25
    h3 = {}
    atm = [d for tag, m, t, d in _cells() if (tag, m, t) == ("main", 1.0, 0.25)]
    if atm:
        d = atm[0]
        prem = float(d["premium"])
        for s in ("BS", "HESTON", "MV"):
            if f"{s}|{N_SECOND}|pnl_net" not in d:
                continue  # N=160 not run yet: H3 reported as NOT RUN
            r40 = rmse(d[f"{s}|{N_PRIMARY}|pnl_net"] + d[f"{s}|{N_PRIMARY}|cost"], prem)
            r160 = rmse(d[f"{s}|{N_SECOND}|pnl_net"] + d[f"{s}|{N_SECOND}|cost"], prem)
            h3[s] = float(np.log(r160 / r40) / np.log(N_SECOND / N_PRIMARY))
    return res, detail, h3


def report(res, detail, h3):
    need = {"H1": 8, "H2": 6, "H4a": 8, "H4b": 6, "H5": 8}
    L = ["# Hypothesis verdicts (auto-generated; rules from docs/preregistration.md)\n",
         "| Hypothesis | Cells holding | Required | Verdict |", "|---|---|---|---|"]
    for k, req in need.items():
        n_ok = sum(res[k])
        L.append(f"| {k} | {n_ok}/{len(res[k])} | {req}/9 | {'SUPPORTED' if n_ok >= req else 'NOT SUPPORTED'} |")
    if not h3:
        L.append("| H3 | NOT RUN (N=160 not available) | all > -0.25 | NOT RUN |")
    if h3:
        ok = len(h3) == 3 and all(v > -0.25 for v in h3.values())
        L.append(f"| H3 | slopes {', '.join(f'{k}={v:.2f}' for k, v in h3.items())} | all > -0.25 | "
                 f"{'SUPPORTED' if ok else 'NOT SUPPORTED'} |")
    L += ["", "H2 is pilot-derived (exploratory). Per-cell paired differences "
          "(RMSE/premium, N=40, no costs):", "",
          "| H | m | T | comparison | diff | CI low | CI high | holds |", "|---|---|---|---|---|---|---|---|"]
    for h, m, t, c, dff, lo, hi, ok in detail:
        L.append(f"| {h} | {m} | {t} | {c} | {dff:.4f} | {lo:.4f} | {hi:.4f} | {ok} |")
    HYP.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="results/raw")
    ap.add_argument("--out", default="results/tables")
    ap.add_argument("--hyp", default="results/hypotheses.md")
    a = ap.parse_args()
    RAW, OUT, HYP = Path(a.raw), Path(a.out), Path(a.hyp)
    df = tables()
    report(*hypotheses())
    print(df[(df.tag == "main") & (df.N == N_PRIMARY) & (df.moneyness == 1.0)]
          .round(4).to_string(index=False))
    print(HYP.read_text().split("\n\n")[0])

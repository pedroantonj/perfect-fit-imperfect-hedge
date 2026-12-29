"""Figures for the cost stress test and the calibration experiment (same style as the main figures)."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "experiments")
from pfih.models import black_scholes as bs  # noqa: E402
from pfih.models import heston as hs  # noqa: E402
from pfih.visualization import figures as F  # noqa: E402
import run_calibration as rc  # noqa: E402

OUT = Path("results/figures")


def cost_stress():
    d = pd.read_csv("results/cost_stress/summary.csv")
    d = d[d.closeout & (d.stock_cost == 0.001)]
    be = pd.read_csv("results/cost_stress/breakeven.csv")
    fig, axes = F._fig(1, 2, figsize=(11.5, 4.3))
    g = d[d.cell == "m1.0, T0.2500"]
    for s in F.STRATS:
        h = g[g.strategy == s].sort_values("option_cost")
        F._line(axes[0], h.option_cost * 100, h.rmse_net, s)
    axes[0].set_xscale("log")
    axes[0].set_xticks([0.1, 1, 2, 5]); axes[0].set_xticklabels(["0.1%", "1%", "2%", "5%"])
    axes[0].set_xlabel("Transaction cost on option trades (stock: 0.1%)", color=F.INK2, fontsize=9)
    axes[0].set_ylabel("RMSE of P&L net of costs / premium", color=F.INK2, fontsize=9)
    axes[0].set_title("ATM call, T = 3 months, N = 40, positions closed at maturity", color=F.INK, fontsize=9.5, loc="left")
    ax = axes[1]
    ax.grid(axis="y", visible=False); ax.grid(axis="x", color=F.GRID, linewidth=0.8)
    be = be.iloc[::-1].reset_index(drop=True)
    ax.plot(be.dv_stops_winning_at_option_cost * 100, range(len(be)), marker=F.MARKER["DV"], color=F.COLOR["DV"],
            markersize=8, markeredgecolor=F.SURFACE, markeredgewidth=1.2, linestyle="none")
    ax.set_yticks(range(len(be)))
    ax.set_yticklabels([c.replace("m", "K/S0 ").replace(", T", ", T=") for c in be.cell], color=F.INK, fontsize=8.5)
    ax.set_xlabel("Option cost (%) at which delta-vega stops beating minimum-variance", color=F.INK2, fontsize=9)
    ax.set_title("Break-even option cost by cell", color=F.INK, fontsize=9.5, loc="left")
    F._legend(fig, axes[0])
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT / "cost_stress.png", dpi=170, facecolor=F.SURFACE)


def calibration_fit():
    fit = json.load(open("results/calibration/fit.json"))
    cal = hs.HestonParams(**fit["params"])
    mkt = rc.surface_prices(rc.TRUE_H, rc.TRUE_H.v0, rc.JUMPS)
    mod = rc.surface_prices(cal, cal.v0)
    k = rc.KK * rc.S0
    iv_m = np.array([bs.implied_vol(p, rc.S0, kk, t, rc.R, rc.Q) for p, kk, t in zip(mkt, k, rc.TT)])
    iv_f = np.array([bs.implied_vol(p, rc.S0, kk, t, rc.R, rc.Q) for p, kk, t in zip(mod, k, rc.TT)])
    fig, axes = F._fig(1, 4, figsize=(13, 3.6), sharey=True)
    names = {1 / 12: "1 month", 0.25: "3 months", 0.5: "6 months", 1.0: "1 year"}
    for ax, t in zip(axes, rc.SURF_T):
        sel = np.isclose(rc.TT, t)
        ax.plot(rc.KK[sel], iv_m[sel] * 100, "o", color=F.COLOR["BS"], markersize=7, markeredgecolor=F.SURFACE,
                label="Market (Heston + jumps)")
        ax.plot(rc.KK[sel], iv_f[sel] * 100, "-", color=F.COLOR["HESTON"], linewidth=1.8, label="Calibrated plain Heston")
        ax.set_title(names[t], color=F.INK, fontsize=9.5, loc="left")
        ax.set_xlabel("K / S0", color=F.INK2, fontsize=9)
    axes[0].set_ylabel("Implied volatility (%)", color=F.INK2, fontsize=9)
    F._legend(fig, axes[0], ncol=2)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(OUT / "calibration_fit.png", dpi=170, facecolor=F.SURFACE)


def calibration_hedge():
    d = pd.read_csv("results/calibration/summary.csv")
    panels = [("CAL", "Calibrated Heston delta", "HESTON"), ("CALMV", "Calibrated min-variance", "MV"),
              ("CALDV", "Calibrated delta-vega", "DV"), ("TRUE", "True-model delta (oracle)", "MIS")]
    fig, axes = F._fig(1, 4, figsize=(12.5, 4.6), sharey=True, sharex=True)
    for ax, (col, title, key) in zip(axes, panels):
        ax.grid(axis="y", visible=False); ax.grid(axis="x", color=F.GRID, linewidth=0.8)
        ax.plot(d[col] / d["BS"], range(len(d)), marker=F.MARKER[key], color=F.COLOR[key], markersize=8,
                markeredgecolor=F.SURFACE, markeredgewidth=1.2, linestyle="none")
        ax.axvline(1.0, color=F.INK2, linewidth=1.0, linestyle=(0, (4, 3)))
        ax.set_title(title, color=F.INK, fontsize=9, loc="left")
        ax.set_xlabel("RMSE/premium vs BS delta", color=F.INK2, fontsize=9)
    axes[0].set_yticks(range(len(d)))
    axes[0].set_yticklabels(d.cell, color=F.INK, fontsize=8.5)
    axes[0].set_ylim(len(d) - 0.5, -0.5)
    fig.suptitle("Market with jumps, N = 40, no costs. Dashed line = BS delta at implied vol (1.0); below it is better.",
                 color=F.INK2, fontsize=9, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(OUT / "calibration_hedge.png", dpi=170, facecolor=F.SURFACE)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    cost_stress(); calibration_fit(); calibration_hedge()
    print("figures written")

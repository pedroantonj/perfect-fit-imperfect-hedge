"""Figures for the report (static, light surface).

Style follows the dataviz skill: categorical hues assigned in fixed order by strategy
(never cycled), thin marks with distinct marker shapes as secondary encoding, one
y-axis per panel (small multiples instead of dual axes), recessive grid, text in ink
colours (never in the series colour). The palette is the skill's reference palette,
slots 1-5. experiments/validate_palette.py (light surface) passes it for adjacent pairs,
with a contrast warning for three colours, and fails the normal-vision floor when all
pairs are compared, so identity never relies on colour alone: marker shapes, legends
and report tables carry it too.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e1"
STRATS = ["BS", "HESTON", "MV", "DV", "MIS"]
LABEL = {"BS": "BS delta (implied vol)", "HESTON": "Heston delta", "MV": "Min-variance delta",
         "DV": "Delta-vega", "MIS": "Heston delta, wrong parameters"}
COLOR = {"BS": "#2a78d6", "HESTON": "#eb6834", "MV": "#1baf7a", "DV": "#eda100", "MIS": "#e87ba4"}
MARKER = {"BS": "o", "HESTON": "s", "MV": "^", "DV": "D", "MIS": "v"}
MATS = {0.0833: "1 month", 0.25: "3 months", 0.5: "6 months"}


def _style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK2)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=INK2, labelsize=9, length=3)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _plain_log_y(ax, ticks):
    """Readable ticks on a log axis (0.04, 0.1, ...) instead of 4x10^-2."""
    ax.set_yticks(ticks)
    ax.set_yticklabels([f"{t:g}" for t in ticks])
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())


def _fig(*args, **kw):
    fig, axes = plt.subplots(*args, **kw)
    fig.patch.set_facecolor(SURFACE)
    for ax in np.atleast_1d(axes).ravel():
        _style(ax)
    return fig, axes


def _legend(fig, handles_ax, ncol=5, y=-0.02):
    h, lab = handles_ax.get_legend_handles_labels()
    keep = [(a, b) for a, b in zip(h, lab) if not b.startswith("_")]
    fig.legend(*zip(*keep), loc="lower center", ncol=ncol, frameon=False, fontsize=9,
               labelcolor=INK, bbox_to_anchor=(0.5, y))


def _line(ax, x, y, s, **kw):
    ax.plot(x, y, color=COLOR[s], marker=MARKER[s], markersize=6, linewidth=1.8,
            markeredgecolor=SURFACE, markeredgewidth=1.2, label=LABEL[s], **kw)


def rmse_vs_n(summary: pd.DataFrame, out: Path) -> None:
    """RMSE/premium against the number of rebalances (ATM), one panel per maturity."""
    d = summary[(summary.tag == "main") & (summary.moneyness == 1.0)]
    fig, axes = _fig(1, 3, figsize=(11, 4.2), sharey=True)
    for ax, (t, name) in zip(axes, MATS.items()):
        g = d[np.isclose(d.maturity, t)]
        for s in STRATS:
            h = g[g.strategy == s].sort_values("N")
            _line(ax, h.N, h.rmse_free, s)
        bs = g[(g.strategy == "BS")].sort_values("N")
        if len(bs):
            n0, y0 = bs.N.iloc[0], bs.rmse_free.iloc[0]
            nn = np.array([n0, bs.N.iloc[-1]])
            ax.plot(nn, y0 * (nn / n0) ** -0.5, color=INK2, linestyle=(0, (4, 3)), linewidth=1.2,
                    label="1/sqrt(N) reference")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        _plain_log_y(ax, [0.04, 0.06, 0.1, 0.15, 0.2, 0.3])
        ax.set_xticks(sorted(g.N.unique()))
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_title(f"ATM call, T = {name}", color=INK, fontsize=10, loc="left")
        ax.set_xlabel("Rebalancing dates N", color=INK2, fontsize=9)
    axes[0].set_ylabel("RMSE of hedging P&L / premium (no costs)", color=INK2, fontsize=9)
    _legend(fig, axes[0])
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(out, dpi=170, facecolor=SURFACE)
    plt.close(fig)


def costs_vs_n(summary: pd.DataFrame, out: Path, maturity: float = 0.25) -> None:
    """Net-of-cost RMSE and cost paid against N (ATM): two panels, no dual axis."""
    d = summary[(summary.tag == "main") & (summary.moneyness == 1.0)
                & np.isclose(summary.maturity, maturity)]
    fig, axes = _fig(1, 2, figsize=(9.5, 4.2))
    for s in STRATS:
        h = d[d.strategy == s].sort_values("N")
        _line(axes[0], h.N, h.rmse_net, s)
        _line(axes[1], h.N, h.cost_over_premium, s)
    for ax in axes:
        ax.set_xscale("log", base=2)
        ax.set_xticks(sorted(d.N.unique()))
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_xlabel("Rebalancing dates N", color=INK2, fontsize=9)
    axes[0].set_ylabel("RMSE of P&L net of costs / premium", color=INK2, fontsize=9)
    axes[1].set_ylabel("Mean transaction cost paid / premium", color=INK2, fontsize=9)
    axes[0].set_title(f"Net of 0.1% costs (ATM, T = {MATS[maturity]})", color=INK, fontsize=10, loc="left")
    axes[1].set_title("Costs paid", color=INK, fontsize=10, loc="left")
    _legend(fig, axes[0])
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(out, dpi=170, facecolor=SURFACE)
    plt.close(fig)


def relative_to_bs(summary: pd.DataFrame, out: Path, n: int = 40) -> None:
    """Small multiples (one strategy per panel): RMSE/premium divided by that of BS delta.

    One strategy per panel keeps hues from competing in a single plot (the 4-colour
    all-pairs check fails the normal-vision floor, see experiments/validate_palette.py).
    """
    d = summary[(summary.tag == "main") & (summary.N == n)]
    cells = sorted(d[["moneyness", "maturity"]].drop_duplicates().itertuples(index=False))
    panels = STRATS[1:]
    fig, axes = _fig(1, len(panels), figsize=(12.5, 4.8), sharey=True, sharex=True)
    for ax, s in zip(axes, panels):
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        for i, (m, t) in enumerate(cells):
            g = d[(d.moneyness == m) & np.isclose(d.maturity, t)].set_index("strategy")
            ax.plot(g.loc[s, "rmse_free"] / g.loc["BS", "rmse_free"], i, marker=MARKER[s],
                    color=COLOR[s], markersize=8, markeredgecolor=SURFACE,
                    markeredgewidth=1.2, linestyle="none")
        ax.axvline(1.0, color=INK2, linewidth=1.0, linestyle=(0, (4, 3)))
        ax.set_title(LABEL[s], color=INK, fontsize=9, loc="left")
        ax.set_xlabel("RMSE/premium vs BS delta", color=INK2, fontsize=9)
    axes[0].set_yticks(range(len(cells)))
    axes[0].set_yticklabels([f"K/S0 = {m}, T = {MATS[min(MATS, key=lambda k: abs(k - t))]}"
                             for m, t in cells], color=INK, fontsize=9)
    axes[0].set_ylim(len(cells) - 0.5, -0.5)
    fig.suptitle(f"N = {n}, no costs. Dashed line = BS delta (1.0); below it is better.",
                 color=INK2, fontsize=9, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out, dpi=170, facecolor=SURFACE)
    plt.close(fig)


def pnl_histograms(raw_file: Path, out: Path, n: int = 40) -> None:
    """Distribution of the hedging P&L / premium per strategy (same axes in every panel)."""
    d = np.load(raw_file)
    prem = float(d["premium"])
    fig, axes = _fig(1, len(STRATS), figsize=(13, 3.6), sharex=True, sharey=True)
    pnl = {s: (d[f"{s}|{n}|pnl_net"] + d[f"{s}|{n}|cost"]) / prem for s in STRATS}
    lim = np.quantile(np.concatenate(list(pnl.values())), [0.001, 0.999])
    bins = np.linspace(lim[0], lim[1], 70)
    for ax, s in zip(axes, STRATS):
        ax.hist(pnl[s], bins=bins, color=COLOR[s], alpha=0.85, edgecolor=SURFACE, linewidth=0.4)
        ax.axvline(0, color=INK2, linewidth=0.8)
        ax.set_title(LABEL[s], color=INK, fontsize=9, loc="left")
        ax.set_xlabel("P&L / premium", color=INK2, fontsize=9)
    axes[0].set_ylabel("Paths", color=INK2, fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=170, facecolor=SURFACE)
    plt.close(fig)


def make_all(summary_csv: str = "results/tables/summary.csv", raw_dir: str = "results/raw",
             out_dir: str = "results/figures") -> list[str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary = pd.read_csv(summary_csv)
    rmse_vs_n(summary, out / "rmse_vs_n.png")
    costs_vs_n(summary, out / "costs_vs_n.png")
    relative_to_bs(summary, out / "relative_to_bs.png")
    f = Path(raw_dir) / "main_m1.0_T0.2500_N40.npz"
    pnl_histograms(f, out / "pnl_histograms.png")
    return sorted(str(p) for p in out.glob("*.png"))

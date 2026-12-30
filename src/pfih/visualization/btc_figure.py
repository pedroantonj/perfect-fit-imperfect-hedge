"""Main figure of the BTC extension: does the better fit hedge better?"""

from pathlib import Path

import numpy as np

from pfih.visualization.figures import COLOR, INK, INK2, SURFACE, _fig, plt

WINDOWS = {360: ("6 h (main)", "o", INK), 120: ("2 h", "s", INK2), 1440: ("24 h", "^", INK2)}


def main_figure(months: list[dict], by_age: dict, path: Path) -> None:
    """Left: fit error per month. Right: paired hedging differences with 95% intervals."""
    ok = [m for m in months if m["status"] == "ok"]
    fig, (fit, hedge) = _fig(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.4, 1]})

    x = np.arange(len(ok))
    for key, label, color, marker in (("rmse_iv_bs", "Black-Scholes, one ATM vol", COLOR["BS"], "o"),
                                      ("rmse_iv", "Heston", COLOR["HESTON"], "s")):
        fit.plot(x, [m[key] for m in ok], color=color, marker=marker, lw=2, ms=6, label=label)
    fit.set_xticks(x[::2], [f"{m['sale_date']:%Y-%m}" for m in ok][::2], rotation=45, ha="right")
    fit.set_ylim(bottom=0)
    fit.set_title("Fit: implied-vol RMSE by month (6 h)", color=INK, fontsize=10, loc="left")
    fit.legend(frameon=False, fontsize=9, labelcolor=INK2)

    names = {"bs": "BS", "heston": "Heston", "minvar": "Min-var"}
    pairs = [(d["a"], d["b"]) for d in next(iter(by_age.values())) if d["pnl"] == "net"]
    for offset, (age, diffs) in zip((0.0, -0.22, 0.22), by_age.items()):
        label, marker, color = WINDOWS[age]
        net = [d for d in diffs if d["pnl"] == "net"]
        y = np.arange(len(net)) + offset
        for yi, d in zip(y, net):
            hedge.plot([d["low"], d["high"]], [yi, yi], color=color, lw=2)
        hedge.plot([d["diff"] for d in net], y, ls="", marker=marker, ms=8, color=color,
                   markeredgecolor=SURFACE, label=label)
    hedge.axvline(0, color=INK2, lw=0.8)
    hedge.set_yticks(range(len(pairs)), [f"{names[a]} − {names[b]}" for a, b in pairs])
    hedge.invert_yaxis()
    hedge.grid(False)
    hedge.set_xlabel("RMSE difference / premium, net (negative: first is better)",
                     color=INK2, fontsize=9)
    hedge.set_title("Hedge: paired differences, 95% interval", color=INK, fontsize=10, loc="left")
    hedge.legend(frameon=False, fontsize=9, labelcolor=INK2, ncol=3, loc="upper center",
                 bbox_to_anchor=(0.5, -0.16))

    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)

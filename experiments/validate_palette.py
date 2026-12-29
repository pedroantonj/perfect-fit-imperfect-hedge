"""Python port of the dataviz skill's categorical palette validator (same thresholds).

The original is a JavaScript script and this machine has no JS runtime. Checks: OKLCH
lightness band, chroma floor, CVD separation (Machado et al. 2009, severity 1) on the
adjacent or all pairs, normal-vision floor, WCAG contrast against the surface.

    python experiments/validate_palette.py "#2a78d6,#eb6834,#1baf7a" --mode light [--pairs all]
"""

import argparse
import itertools
import math
import sys

BAND = {"light": (0.43, 0.77), "dark": (0.48, 0.67)}
CHROMA_FLOOR, CVD_TARGET, CVD_FLOOR, NORMAL_FLOOR, CONTRAST_MIN = 0.10, 8.0, 6.0, 15.0, 3.0
SURFACE = {"light": "#fcfcfb", "dark": "#1a1a19"}
MACHADO = {
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}


def lin(h):
    h = h.strip().lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def oklab(rgb):
    r, g, b = rgb
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def simulate(h, kind):
    r, g, b = lin(h)
    return [min(1.0, max(0.0, sum(M * v for M, v in zip(row, (r, g, b))))) for row in MACHADO[kind]]


def delta_e(h1, h2, kind=None):
    a = oklab(simulate(h1, kind) if kind else lin(h1))
    b = oklab(simulate(h2, kind) if kind else lin(h2))
    return 100 * math.dist(a, b)


def contrast(a, b):
    lum = lambda h: 0.2126 * lin(h)[0] + 0.7152 * lin(h)[1] + 0.0722 * lin(h)[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def validate(palette, mode="light", pairs="adjacent", surface=None):
    surface = surface or SURFACE[mode]
    lo, hi = BAND[mode]
    ok, rows = True, []
    Ls = [(c, oklab(lin(c))[0], math.hypot(*oklab(lin(c))[1:])) for c in palette]
    off = [(c, round(L, 3)) for c, L, _ in Ls if not lo <= L <= hi]
    ok &= not off
    rows.append(("Lightness band", "PASS" if not off else f"FAIL {off}"))
    low = [(c, round(C, 3)) for c, _, C in Ls if C < CHROMA_FLOOR]
    ok &= not low
    rows.append(("Chroma floor", "PASS" if not low else f"FAIL {low}"))
    idx = (list(itertools.combinations(range(len(palette)), 2)) if pairs == "all"
           else [(i, i + 1) for i in range(len(palette) - 1)])
    worst = min(((delta_e(palette[i], palette[j], k), k, palette[i], palette[j])
                 for k in ("protan", "deutan") for i, j in idx), key=lambda t: t[0])
    state = "PASS" if worst[0] >= CVD_TARGET else "WARN (floor, needs secondary encoding)" if worst[0] >= CVD_FLOOR else "FAIL"
    ok &= not state.startswith("FAIL")
    rows.append(("CVD separation", f"{state}: worst {pairs} {worst[2]}-{worst[3]} dE {worst[0]:.1f} ({worst[1]})"))
    nw = min((delta_e(palette[i], palette[j]), palette[i], palette[j]) for i, j in idx)
    ok &= nw[0] >= NORMAL_FLOOR
    rows.append(("Normal-vision floor", f"{'PASS' if nw[0] >= NORMAL_FLOOR else 'FAIL'}: worst {pairs} "
                 f"{nw[1]}-{nw[2]} dE {nw[0]:.1f}"))
    lowc = [(c, round(contrast(c, surface), 2)) for c in palette if contrast(c, surface) < CONTRAST_MIN]
    rows.append(("Contrast vs surface", "PASS" if not lowc else f"RELIEF (labels/table required): {lowc}"))
    return rows, ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("palette")
    ap.add_argument("--mode", default="light")
    ap.add_argument("--pairs", default="adjacent")
    a = ap.parse_args()
    rows, ok = validate([c.strip() for c in a.palette.split(",") if c.strip()], a.mode, a.pairs)
    for name, res in rows:
        print(f"{name:20s} {res}")
    sys.exit(0 if ok else 1)

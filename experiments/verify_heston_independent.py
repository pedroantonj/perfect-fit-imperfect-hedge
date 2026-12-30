"""Independent check of the Heston-world results at 40 rebalances, without costs.

Imports nothing from pfih. Differences in method from the main code:
  prices/deltas : Lewis (2001) single integral with a Black-Scholes control variate
  paths         : Andersen (2008) QE scheme, 20,000 paths, another seed
  accounting    : written again here
It reads only the parameters (configs/default.toml) and the saved table it is compared with.
"""
import csv
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import ndtr, roots_legendre

CFG = tomllib.loads(Path("configs/default.toml").read_text())
S0, R, MU = (CFG["market"][k] for k in ("spot", "rate", "drift"))
H = CFG["heston"]
MIS = dict(H, rho=-0.3, xi=0.2)
N, SUB, PATHS, SEED = 40, 8, 20_000, 987_654
NODES, WEIGHTS = roots_legendre(256)
NAMES = ("BS", "HESTON", "MV", "DV", "MIS")


def bs_call(s, k, tau, vol):
    sd = vol * np.sqrt(tau)
    d1 = (np.log(s / k) + (R + 0.5 * vol**2) * tau) / sd
    return s * ndtr(d1) - k * np.exp(-R * tau) * ndtr(d1 - sd), ndtr(d1), d1, sd


def exponent(u, tau, p):
    """C and D of log E[exp(i (u - i/2) X)] = C + D v, X the martingale log-return."""
    z = u - 0.5j
    b = p["kappa"] - 1j * p["rho"] * p["xi"] * z
    d = np.sqrt(b**2 + p["xi"]**2 * (z**2 + 1j * z))
    g = (b - d) / (b + d)
    e = np.exp(-d * tau)
    D = (b - d) / p["xi"]**2 * (1 - e) / (1 - g * e)
    C = p["kappa"] * p["theta"] / p["xi"]**2 * ((b - d) * tau - 2 * np.log((1 - g * e) / (1 - g)))
    return C, D


def expected_variance(v, tau, p):
    slope = (1 - np.exp(-p["kappa"] * tau)) / p["kappa"]
    return p["theta"] * tau + (v - p["theta"]) * slope, slope


def heston(s, k, tau, v, p):
    """Call price, delta and dPrice/dv for arrays s, v at one maturity tau."""
    out = np.empty((3, len(s)))
    # The integration limit depends on the total variance, so work in groups of similar variance.
    order = np.argsort(v)
    for idx in np.array_split(order, max(1, len(s) // 500)):
        si, vi = s[idx], v[idx]
        w, slope = expected_variance(vi, tau, p)
        upper = min(14.0 / np.sqrt(w.min()), 4000.0)
        u = 0.5 * upper * (NODES + 1)
        wt = 0.5 * upper * WEIGHTS
        C, D = exponent(u, tau, p)
        phi = np.exp(C + D * vi[:, None])
        ctrl = np.exp(-0.5 * w[:, None] * (u**2 + 0.25))
        x = np.log(si / k) + R * tau
        wave = np.exp(1j * u * x[:, None])
        weight = wt / (u**2 + 0.25)
        scale = np.sqrt(si * k) * np.exp(-0.5 * R * tau) / np.pi
        base, base_delta, d1, sd = bs_call(si, k, tau, np.sqrt(w / tau))
        diff = wave * (phi - ctrl)
        out[0, idx] = base - scale * (diff.real @ weight)
        out[1, idx] = base_delta - scale / si * (((0.5 + 1j * u) * diff).real @ weight)
        base_dv = si * np.exp(-0.5 * d1**2) / np.sqrt(2 * np.pi) / (2 * np.sqrt(w)) * slope
        dphi = D * phi + 0.5 * (u**2 + 0.25) * slope * ctrl
        out[2, idx] = base_dv - scale * ((wave * dphi).real @ weight)
    return out


def qe_paths(maturity, rng):
    """Spot and variance at the N + 1 hedging dates, under the real-world drift."""
    k, th, xi, rho = H["kappa"], H["theta"], H["xi"], H["rho"]
    dt = maturity / (N * SUB)
    e = np.exp(-k * dt)
    K0 = -rho * k * th * dt / xi
    K1 = 0.5 * dt * (k * rho / xi - 0.5) - rho / xi
    K2 = 0.5 * dt * (k * rho / xi - 0.5) + rho / xi
    K3 = 0.5 * dt * (1 - rho**2)
    logs, v = np.full(PATHS, np.log(S0)), np.full(PATHS, H["v0"])
    spot, var = [np.exp(logs)], [v]
    for step in range(N * SUB):
        m = th + (v - th) * e
        s2 = v * xi**2 * e / k * (1 - e) + th * xi**2 / (2 * k) * (1 - e) ** 2
        psi = s2 / m**2
        low = psi <= 1.5
        inv = 2 / np.where(low, psi, 1.0)
        b2 = inv - 1 + np.sqrt(inv * np.maximum(inv - 1, 0))
        quad_v = m / (1 + b2) * (np.sqrt(b2) + rng.standard_normal(PATHS)) ** 2
        prob = (psi - 1) / (psi + 1)
        uni = rng.random(PATHS)
        tail = np.where(uni > prob, np.log(np.maximum(1 - prob, 1e-300) /
                                           np.maximum(1 - uni, 1e-300)) * m / (1 - prob), 0.0)
        nxt = np.where(low, quad_v, tail)
        logs = logs + MU * dt + K0 + K1 * v + K2 * nxt + np.sqrt(K3 * (v + nxt)) * rng.standard_normal(PATHS)
        v = nxt
        if (step + 1) % SUB == 0:
            spot.append(np.exp(logs))
            var.append(v)
    return np.array(spot).T, np.array(var).T


def cell(task):
    number, moneyness, maturity = task
    k = moneyness * S0
    rng = np.random.default_rng([SEED, number])
    spot, var = qe_paths(maturity, rng)
    start = (np.array([float(S0)]), np.array([H["v0"]]))
    premium = heston(start[0], k, maturity, start[1], H)[0, 0]
    sigma = brentq(lambda x: bs_call(S0, k, maturity, x)[0] - premium, 1e-4, 3.0)
    dt = maturity / N
    cash = {n: np.full(PATHS, premium) for n in NAMES}
    stock = {n: np.zeros(PATHS) for n in NAMES}
    option = np.zeros(PATHS)
    for i in range(N):
        s, v, tau = spot[:, i], var[:, i], maturity - i * dt
        _, d, dv = heston(s, k, tau, v, H)
        price2, d2, dv2 = heston(s, k, tau + maturity, v, H)
        ratio = dv / dv2
        target = {"BS": bs_call(s, k, tau, sigma)[1], "HESTON": d,
                  "MV": d + H["rho"] * H["xi"] * dv / s, "DV": d - ratio * d2,
                  "MIS": heston(s, k, tau, v, MIS)[1]}
        for n in NAMES:
            if i:
                cash[n] *= np.exp(R * dt)
            cash[n] -= (target[n] - stock[n]) * s
            stock[n] = target[n]
        cash["DV"] -= (ratio - option) * price2
        option = ratio
    s_end, v_end = spot[:, -1], var[:, -1]
    errors = {}
    for n in NAMES:
        value = cash[n] * np.exp(R * dt) + stock[n] * s_end
        if n == "DV":
            value = value + option * heston(s_end, k, maturity, v_end, H)[0]
        errors[n] = np.exp(-R * maturity) * (value - np.maximum(s_end - k, 0)) / premium
    boot = np.random.default_rng([SEED, number, 1])
    draws = boot.integers(0, PATHS, (400, PATHS))
    rows = []
    for n in NAMES:
        e = errors[n]
        low, high = np.quantile(
            np.sqrt((e[draws] ** 2).mean(1)) - np.sqrt((errors["HESTON"][draws] ** 2).mean(1)),
            [0.025, 0.975])
        worst = np.sort(e * premium)[: int(np.ceil(0.05 * PATHS - 1e-9))]
        rows.append(dict(moneyness=moneyness, maturity=maturity, strategy=n, premium=premium,
                         rmse=float(np.sqrt(np.mean(e**2))), es95=float(-worst.mean()),
                         minus_heston_low=float(low), minus_heston_high=float(high),
                         mc_price=mc_price(k, maturity, spot_q(maturity, number), premium)))
    return rows


def spot_q(maturity, number):
    """Terminal spot under Q (same QE scheme, drift r), for a model-free price check."""
    global MU
    real_world, MU = MU, R
    terminal = qe_paths(maturity, np.random.default_rng([SEED, number, 2]))[0][:, -1]
    MU = real_world
    return terminal


def mc_price(k, maturity, terminal, premium):
    """Distance between the integral price and Monte Carlo, in standard errors."""
    pay = np.exp(-R * maturity) * np.maximum(terminal - k, 0)
    return float((pay.mean() - premium) / (pay.std(ddof=1) / np.sqrt(len(pay))))


def quadrature_check():
    """Largest price gap against scipy.quad on the raw Lewis integral, over extreme states."""
    worst = 0.0
    for tau in (0.0833 / 40, 0.05, 0.5, 1.0):
        for v in (1e-4, 0.01, 0.04, 0.2):
            for s in (85.0, 100.0, 115.0):
                k = 100.0
                x = np.log(s / k) + R * tau
                w = expected_variance(v, tau, H)[0]

                def f(u):
                    C, D = exponent(u, tau, H)
                    gap = np.exp(C + D * v) - np.exp(-0.5 * w * (u**2 + 0.25))
                    return (np.exp(1j * u * x) * gap).real / (u**2 + 0.25)

                integral = quad(f, 0, 14 / np.sqrt(w) * 3, limit=2000)[0]
                ref = bs_call(s, k, tau, np.sqrt(w / tau))[0] - np.sqrt(s * k) * np.exp(-0.5 * R * tau) / np.pi * integral
                got = heston(np.array([s]), k, tau, np.array([v]), H)[0, 0]
                worst = max(worst, abs(got - ref))
    return worst


def main():
    print(f"quadrature vs scipy.quad, max price gap: {quadrature_check():.2e}")
    tasks = [(i, m, t) for i, (m, t) in enumerate(
        (m, t) for m in CFG["option"]["moneyness"] for t in CFG["option"]["maturities"])]
    with ProcessPoolExecutor(6) as pool:
        rows = [r for part in pool.map(cell, tasks) for r in part]
    out = Path("results/verification")
    out.mkdir(parents=True, exist_ok=True)
    with open("results/tables/summary.csv") as handle:
        saved = {(float(r["moneyness"]), float(r["maturity"]), r["strategy"]): r
                 for r in csv.DictReader(handle) if r["tag"] == "main" and int(r["N"]) == N}
    for r in rows:
        old = saved[r["moneyness"], r["maturity"], r["strategy"]]
        r["saved_rmse"] = float(old["rmse_free"])
        r["saved_premium"] = float(old["premium"])
        r["rel_gap"] = r["rmse"] / r["saved_rmse"] - 1
    with (out / "heston_40.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    get = {(r["moneyness"], r["maturity"], r["strategy"]): r for r in rows}
    cells = sorted({(r["moneyness"], r["maturity"]) for r in rows})

    def wins(a, b, key="rmse"):
        return sum(get[(*c, a)][key] < get[(*c, b)][key] for c in cells)

    cut = [1 - get[(*c, "DV")]["rmse"] / get[(*c, "MV")]["rmse"] for c in cells]
    print(f"premium max rel gap: {max(abs(r['premium'] / r['saved_premium'] - 1) for r in rows):.1e}")
    print(f"MC price check, max |z|: {max(abs(r['mc_price']) for r in rows):.2f}")
    print(f"RMSE vs saved, max |rel gap|: {max(abs(r['rel_gap']) for r in rows):.1%} "
          f"(median {np.median([abs(r['rel_gap']) for r in rows]):.1%})")
    print(f"MV beats HESTON: {wins('MV', 'HESTON')}/9 | DV beats MV: {wins('DV', 'MV')}/9, "
          f"cut {min(cut):.0%} to {max(cut):.0%}")
    print(f"MIS vs HESTON: worse {sum(get[(*c, 'MIS')]['minus_heston_low'] > 0 for c in cells)}, "
          f"better {sum(get[(*c, 'MIS')]['minus_heston_high'] < 0 for c in cells)}")
    print(f"BS beats HESTON: {wins('BS', 'HESTON')}/9 | ES95 MV beats HESTON: {wins('MV', 'HESTON', 'es95')}/9")


if __name__ == "__main__":
    main()

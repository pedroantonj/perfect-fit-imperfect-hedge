"""Heston (1993) stochastic volatility model: European option pricing by Fourier.

Implements docs/theory.md section 6: Gil-Pelaez inversion with the "Little
Heston Trap" characteristic function, vectorised over (spot, variance, maturity)
with a Gauss-Legendre rule whose upper limit adapts to each maturity.
"""

import hashlib
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.special import roots_legendre


@dataclass(frozen=True)
class HestonParams:
    """Risk-neutral Heston parameters. `v0` is the initial variance."""

    v0: float
    kappa: float
    theta: float
    xi: float
    rho: float

    @property
    def feller_satisfied(self) -> bool:
        return 2.0 * self.kappa * self.theta >= self.xi**2


@dataclass(frozen=True)
class JumpParams:
    """Merton log-normal jumps added to the price (Bates model): intensity `lam`, jump
    log-size ~ N(`mean`, `std`^2). The drift is compensated so the discounted price stays a
    martingale under the pricing measure."""

    lam: float
    mean: float
    std: float

    @property
    def kappa(self) -> float:
        """E[exp(J) - 1], the compensator per unit intensity."""
        return float(np.exp(self.mean + 0.5 * self.std**2) - 1.0)


CUTOFF = 12.0  # integration limit U = CUTOFF / sqrt(vbar * tau)
MAX_NODES = 131072  # largest rule tried; failing to converge by then raises an error

# Convergence tolerances (atol, rtol) for |I(n) - I(2n)| <= atol + rtol * |I(2n)|.
# Derived from the effect on the primary metric (RMSE of hedging P&L / premium ~ 2-6):
#  - a delta error d accumulates to about 20 d in the P&L over 160 rebalances, so
#    d <= 1e-5 keeps the effect below 1e-4 of the premium;
#  - a price error of the second hedging option enters the P&L once: 1e-5;
#  - a dV/dv error enters through h = V_v / V_v2 with V_v2 >~ 0.1: 1e-6.
# Stricter values (1e-8) were tried first and are unattainable in double precision
# for deep in-the-money, near-expiry states, where floating-point noise in the
# integral (not discretisation) grows with the node count (see docs/preregistration.md,
# D2, decided after seeing that failure).
TOL_PRICE = (1e-5, 1e-8)
TOL_DELTA = (1e-5, 1e-8)
TOL_VAR_SENS = (1e-6, 1e-8)


STATS = {"node_evals": 0, "calls": 0, "max_nodes": 0, "max_umult": 1.0}  # cost diagnostics


class QuadratureError(RuntimeError):
    """The Fourier integral did not converge within MAX_NODES nodes."""

_GL_CACHE: dict[int, tuple[np.ndarray, np.ndarray]] = {}


_NODE_DIR = Path.home() / ".cache" / "pfih"


def _gauss_legendre_01(n: int) -> tuple[np.ndarray, np.ndarray]:
    """Nodes and weights of the n-point Gauss-Legendre rule on [0, 1] (memory + disk cache)."""
    if n not in _GL_CACHE:
        f = _NODE_DIR / f"gl_{n}.npz"
        if n >= 4096 and f.exists():
            d = np.load(f)
            _GL_CACHE[n] = (d["x"], d["w"])
        else:
            x, w = roots_legendre(n)  # numpy's leggauss is O(n^3): 190 s for n = 8192
            _GL_CACHE[n] = (0.5 * (x + 1.0), 0.5 * w)
            if n >= 4096:
                _NODE_DIR.mkdir(parents=True, exist_ok=True)
                np.savez(f, x=_GL_CACHE[n][0], w=_GL_CACHE[n][1])
    return _GL_CACHE[n]


def _cd(u, tau, p: HestonParams):
    """C(u,tau), D(u,tau) of the Heston characteristic function (Little Trap form)."""
    kappa, theta, xi, rho = p.kappa, p.theta, p.xi, p.rho
    a = kappa - 1j * rho * xi * u
    d = np.sqrt(a * a + xi**2 * (1j * u + u * u))
    g = (a - d) / (a + d)
    e = np.exp(-d * tau)
    c = (kappa * theta / xi**2) * ((a - d) * tau - 2.0 * np.log((1.0 - g * e) / (1.0 - g)))
    dd = ((a - d) / xi**2) * (1.0 - e) / (1.0 - g * e)
    return c, dd


def _upper_limit(v, tau, p: HestonParams, cutoff: float | None = None):
    """Integration upper limit: the integrand decays like exp(-vbar*tau*u^2/2)."""
    cutoff = CUTOFF if cutoff is None else cutoff
    vbar = p.theta + (v - p.theta) * (1.0 - np.exp(-p.kappa * tau)) / (p.kappa * tau)
    return cutoff / np.sqrt(np.maximum(vbar, 1e-4) * tau)


def _nodes_hint(spot, strike, tau, rate, div_yield, v, p: HestonParams,
                umult=1.0) -> np.ndarray:
    """Starting node count per element (power of two >= 64). EFFICIENCY HINT ONLY.

    The integrand oscillates like exp(i u m) on [0, U], so resolving it takes
    roughly U |m| / 2 nodes (m = log-forward moneyness). Correctness never relies
    on this heuristic: `_probabilities` only accepts a result after the n- and
    2n-node rules agree, and otherwise doubles n.
    """
    m = np.log(spot / strike) + (rate - div_yield) * tau
    a = _upper_limit(v, tau, p) * umult * np.abs(m)
    need = np.maximum(64.0, a + 64.0)
    return np.minimum(MAX_NODES // 2, 2 ** np.ceil(np.log2(need))).astype(int)


def _observables(res, spot, strike, tau, rate, div_yield):
    """(call price, delta, dV/dv) from (P1, P2, dP1, dP2)."""
    p1, p2, dp1, dp2 = res
    ds = spot * np.exp(-div_yield * tau)
    dk = strike * np.exp(-rate * tau)
    return ds * p1 - dk * p2, np.exp(-div_yield * tau) * p1, ds * dp1 - dk * dp2


def _agree(oa, ob):
    """True where the (price, delta, dV/dv) of two rules agree within tolerance."""
    ok = True
    for x, y, (atol, rtol) in zip(oa, ob, (TOL_PRICE, TOL_DELTA, TOL_VAR_SENS)):
        ok = ok & (np.abs(x - y) <= atol + rtol * np.abs(y))
    return ok


_CACHE: "OrderedDict[tuple, tuple]" = OrderedDict()
_CACHE_MAX = 1500


def clear_cache() -> None:
    _CACHE.clear()


def _digest(x) -> bytes:
    return hashlib.blake2b(np.ascontiguousarray(x, dtype=float).tobytes(), digest_size=16).digest()


def _probabilities(spot, strike, tau, rate, div_yield, v, p: HestonParams, n: int | None = None,
                   jumps: JumpParams | None = None):
    """Return P1, P2 and their v-derivatives.

    `n` given: fixed n-node rule (used for references and tests). `n=None`: every
    element is integrated with n and 2n Gauss-Legendre nodes, accepted only when
    price, delta and dV/dv agree within the tolerances, else n is doubled; raises
    QuadratureError beyond MAX_NODES. Results are memoised (strategies that share
    a state, e.g. Heston delta and minimum-variance delta, reuse one integral).
    """
    if n is not None:
        return _probabilities_fixed(spot, strike, tau, rate, div_yield, v, p, n, jumps=jumps)
    spot, v, tau = np.broadcast_arrays(
        np.asarray(spot, float), np.asarray(v, float), np.asarray(tau, float))
    key = (_digest(spot), _digest(v), _digest(tau), spot.shape, float(strike), rate,
           div_yield, p, CUTOFF, jumps)
    if key in _CACHE:
        _CACHE.move_to_end(key)
        return _CACHE[key]
    shape = spot.shape
    STATS["calls"] += 1
    sf, vf, tf = spot.ravel(), v.ravel(), tau.ravel()
    umult = np.ones(sf.shape)  # per-element multiplier of the integration limit U
    n_cur = _nodes_hint(sf, strike, tf, rate, div_yield, vf, p)
    out = [np.empty(sf.shape) for _ in range(4)]
    active = np.arange(sf.size)
    while active.size:
        todo, next_active = active, []
        for nn in np.unique(n_cur[todo]):
            where = todo[n_cur[todo] == nn]
            chunk = max(1, int(4_000_000 // (4 * nn)))  # bound memory: elements x nodes
            for a in range(0, len(where), chunk):
                idx = where[a:a + chunk]
                args = (sf[idx], strike, tf[idx], rate, div_yield, vf[idx], p)
                obs = lambda r: _observables(r, sf[idx], strike, tf[idx], rate, div_yield)
                um = umult[idx]
                STATS["node_evals"] += int(len(idx) * nn * 5)  # n + 2n + 2n nodes per element
                STATS["max_nodes"] = max(STATS["max_nodes"], int(2 * nn))
                STATS["max_umult"] = max(STATS["max_umult"], float(um.max()))
                r1 = _probabilities_fixed(*args, int(nn), umult=um, jumps=jumps)        # [0, U], n nodes
                r2 = _probabilities_fixed(*args, int(2 * nn), umult=um, jumps=jumps)    # [0, U], 2n nodes
                tail = _probabilities_fixed(*args, int(2 * nn), 1.0, 2.0, umult=um, jumps=jumps)  # [U, 2U]
                # integrals are linear: P(0, 2U) = P(0, U) + P(U, 2U), up to the constant 1/2
                r3 = tuple(x + (y - (0.5 if i < 2 else 0.0))
                           for i, (x, y) in enumerate(zip(r2, tail)))
                resolved = _agree(obs(r1), obs(r2))          # enough nodes for [0, U]
                truncated_ok = _agree(obs(r2), obs(r3))      # contribution of [U, 2U] negligible
                ok = resolved & truncated_ok
                for o, r in zip(out, r3):
                    o[idx[ok]] = r[ok]
                bad = idx[~ok]
                if bad.size:
                    if 2 * nn >= MAX_NODES:
                        raise QuadratureError(
                            f"{bad.size} state(s) did not converge with {2 * nn} nodes "
                            f"(U x{umult[bad[0]]:g}); first: spot={sf[bad[0]]!r}, "
                            f"v={vf[bad[0]]!r}, tau={tf[bad[0]]!r}, strike={strike!r}")
                    bad_res = ~resolved[~ok]
                    n_cur[bad] = 2 * nn
                    # enough nodes but the tail matters: widen U (n doubled keeps node density)
                    umult[bad[~bad_res]] *= 2.0
                    next_active.append(bad)
        active = np.concatenate(next_active) if next_active else np.array([], dtype=int)
    res = tuple(o.reshape(shape) for o in out)
    _CACHE[key] = res
    if len(_CACHE) > _CACHE_MAX:
        _CACHE.popitem(last=False)
    return res


def _probabilities_fixed(spot, strike, tau, rate, div_yield, v, p: HestonParams, n: int,
                         lo: float = 0.0, hi: float = 1.0, umult=1.0, jumps: JumpParams | None = None):
    """P1, P2 and derivatives with respect to v with `n` Gauss-Legendre nodes.

    Integrates over u in [lo, hi] * U * umult (default [0, U]). The additive
    constant 1/2 of P1, P2 is included whatever the interval (callers that add
    sub-interval results must remove it).
    """
    spot, v, tau = np.broadcast_arrays(
        np.asarray(spot, float), np.asarray(v, float), np.asarray(tau, float))
    x = np.log(spot / strike)
    m = (x + (rate - div_yield) * tau)[..., None]  # log-forward moneyness
    nodes, weights = _gauss_legendre_01(n)
    upper = (_upper_limit(v, tau, p) * umult)[..., None]
    u = upper * (lo + (hi - lo) * nodes)  # (..., n), real and > 0
    w = upper * (hi - lo) * weights
    vv = v[..., None]
    tt = tau[..., None]

    c2, d2 = _cd(u, tt, p)
    phi2 = np.exp(1j * u * m + c2 + d2 * vv)
    if jumps is not None:
        kj = jumps.kappa

        def jump_cf(z):  # compensated jump factor; equals 1 at z = -i by construction
            return np.exp(jumps.lam * tt * (np.exp(1j * z * jumps.mean - 0.5 * jumps.std**2 * z * z)
                                            - 1.0 - 1j * z * kj))

        phi2 = phi2 * jump_cf(u)
    integrand2 = phi2 / (1j * u)

    c1, d1 = _cd(u - 1j, tt, p)
    c0, d0 = _cd(-1j + 0.0 * u, tt, p)
    phi1 = np.exp(1j * u * m + c1 - c0 + (d1 - d0) * vv)
    if jumps is not None:
        phi1 = phi1 * jump_cf(u - 1j)
    integrand1 = phi1 / (1j * u)

    def integ(f):
        return np.sum(f.real * w, axis=-1) / np.pi

    p2 = 0.5 + integ(integrand2)
    p1 = 0.5 + integ(integrand1)
    dp2 = integ(integrand2 * d2)
    dp1 = integ(integrand1 * (d1 - d0))
    return p1, p2, dp1, dp2


def price(spot, strike, maturity, rate, div_yield, v, params: HestonParams,
          is_call: bool = True, n: int | None = None, jumps: JumpParams | None = None):
    """Heston price of a European option. Vectorised over spot, v, maturity (> 0)."""
    p1, p2, _, _ = _probabilities(spot, strike, maturity, rate, div_yield, v, params, n, jumps)
    disc_s = np.asarray(spot) * np.exp(-div_yield * np.asarray(maturity))
    disc_k = strike * np.exp(-rate * np.asarray(maturity))
    call = disc_s * p1 - disc_k * p2
    return call if is_call else call - disc_s + disc_k


def delta(spot, strike, maturity, rate, div_yield, v, params: HestonParams,
          is_call: bool = True, n: int | None = None, jumps: JumpParams | None = None):
    """Heston delta, dV/dS = exp(-q tau) P1 for a call."""
    p1, _, _, _ = _probabilities(spot, strike, maturity, rate, div_yield, v, params, n, jumps)
    d_call = np.exp(-div_yield * np.asarray(maturity)) * p1
    return d_call if is_call else d_call - np.exp(-div_yield * np.asarray(maturity))


def delta_and_variance_sensitivity(spot, strike, maturity, rate, div_yield, v,
                                   params: HestonParams, n: int | None = None,
                                   jumps: JumpParams | None = None):
    """Call delta and dV/dv from a single Fourier evaluation (cheaper than two calls)."""
    p1, _, dp1, dp2 = _probabilities(spot, strike, maturity, rate, div_yield, v, params, n, jumps)
    spot = np.asarray(spot, float)
    tau = np.asarray(maturity, float)
    d = np.exp(-div_yield * tau) * p1
    vs = spot * np.exp(-div_yield * tau) * dp1 - strike * np.exp(-rate * tau) * dp2
    return d, vs


def variance_sensitivity(spot, strike, maturity, rate, div_yield, v,
                         params: HestonParams, n: int | None = None):
    """dV/dv (sensitivity to the *variance* state), same for calls and puts."""
    _, _, dp1, dp2 = _probabilities(spot, strike, maturity, rate, div_yield, v, params, n)
    spot = np.asarray(spot, float)
    tau = np.asarray(maturity, float)
    return spot * np.exp(-div_yield * tau) * dp1 - strike * np.exp(-rate * tau) * dp2

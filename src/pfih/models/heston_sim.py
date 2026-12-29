"""Monte Carlo simulation of the Heston model (Euler, full truncation)."""

import numpy as np

from pfih.models.heston import HestonParams


def simulate(params: HestonParams, spot: float, drift: float, maturity: float,
             n_steps: int, n_paths: int, rng: np.random.Generator,
             antithetic: bool = True, jumps=None) -> tuple[np.ndarray, np.ndarray]:
    """Simulate (S, v) on a uniform grid of `n_steps` steps over [0, maturity].

    `drift` is the expected growth rate of the spot price (mu under P, r - q
    under Q). Returns arrays of shape (n_paths, n_steps + 1); the variance
    returned is v^+ = max(v, 0), the state used by the hedger.
    Full-truncation Euler (Lord et al. 2010) has discretisation bias when the
    Feller condition fails: refine `n_steps` and check convergence.
    """
    if antithetic and n_paths % 2:
        raise ValueError("n_paths must be even with antithetic variates")
    half = n_paths // 2 if antithetic else n_paths
    dt = maturity / n_steps
    sq = np.sqrt(dt)
    rho_c = np.sqrt(1.0 - params.rho**2)

    s = np.empty((n_paths, n_steps + 1))
    v_out = np.empty((n_paths, n_steps + 1))
    log_s = np.full(n_paths, np.log(spot))
    v = np.full(n_paths, params.v0)
    s[:, 0] = spot
    v_out[:, 0] = params.v0

    for i in range(n_steps):
        z_perp = rng.standard_normal(half)
        z1 = rng.standard_normal(half)
        if antithetic:
            z1 = np.concatenate([z1, -z1])
            z_perp = np.concatenate([z_perp, -z_perp])
        z2 = params.rho * z1 + rho_c * z_perp
        vp = np.maximum(v, 0.0)
        log_s += (drift - 0.5 * vp) * dt + np.sqrt(vp) * sq * z1
        if jumps is not None:  # Bates: compensated Poisson log-normal jumps (one per step at most)
            log_s -= jumps.lam * jumps.kappa * dt
            hit = rng.random(n_paths) < jumps.lam * dt
            log_s += hit * (jumps.mean + jumps.std * rng.standard_normal(n_paths))
        v = v + params.kappa * (params.theta - vp) * dt + params.xi * np.sqrt(vp) * sq * z2
        s[:, i + 1] = np.exp(log_s)
        v_out[:, i + 1] = np.maximum(v, 0.0)
    return s, v_out

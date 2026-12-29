"""Hedging-error metrics (docs/theory.md, section 8)."""

import numpy as np


def rmse_over_premium(pnl: np.ndarray, premium: float) -> float:
    """PRIMARY metric: sqrt(mean(E^2)) / premium (captures bias and dispersion)."""
    return float(np.sqrt(np.mean(pnl**2)) / premium)


def expected_shortfall(pnl: np.ndarray, level: float = 0.95) -> float:
    """Mean loss in the worst (1 - level) fraction of paths, as a positive number."""
    k = max(1, int(np.ceil(round((1.0 - level) * len(pnl), 9))))  # round: avoid 5.0000000004 -> 6
    return float(-np.mean(np.sort(pnl)[:k]))


def summary(pnl: np.ndarray, premium: float) -> dict[str, float]:
    """Mean, std, standard error of the mean, primary metric and ES95."""
    return {
        "mean": float(np.mean(pnl)),
        "std": float(np.std(pnl, ddof=1)),
        "se_mean": float(np.std(pnl, ddof=1) / np.sqrt(len(pnl))),
        "rmse_over_premium": rmse_over_premium(pnl, premium),
        "es95": expected_shortfall(pnl, 0.95),
    }


def bootstrap_ci(pnl: np.ndarray, stat, rng: np.random.Generator,
                 n_boot: int = 1000, alpha: float = 0.05) -> tuple[float, float]:
    """Percentile bootstrap confidence interval for `stat(pnl)`."""
    n = len(pnl)
    vals = [stat(pnl[rng.integers(0, n, n)]) for _ in range(n_boot)]
    return float(np.quantile(vals, alpha / 2)), float(np.quantile(vals, 1 - alpha / 2))

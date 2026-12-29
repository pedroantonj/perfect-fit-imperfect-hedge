"""Reproducible random number generation."""

import numpy as np


def make_rng(seed: int) -> np.random.Generator:
    """Return a NumPy Generator seeded explicitly (never use global state)."""
    return np.random.default_rng(seed)


def spawn_rngs(seed: int, n: int) -> list[np.random.Generator]:
    """Return `n` statistically independent generators derived from one seed.

    Use for parallel or per-strategy streams while keeping one master seed.
    """
    children = np.random.SeedSequence(seed).spawn(n)
    return [np.random.default_rng(c) for c in children]

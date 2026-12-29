import logging
from pathlib import Path

import numpy as np
import pytest

from pfih.utils.config import load_config
from pfih.utils.log import setup_logging
from pfih.utils.seeding import make_rng, spawn_rngs

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "default.toml"


def test_same_seed_same_numbers():
    assert np.array_equal(make_rng(1).normal(size=5), make_rng(1).normal(size=5))


def test_spawned_streams_differ_but_are_reproducible():
    a1, b1 = spawn_rngs(7, 2)
    a2, _ = spawn_rngs(7, 2)
    assert not np.array_equal(a1.normal(size=5), b1.normal(size=5))
    assert np.array_equal(spawn_rngs(7, 2)[0].normal(size=5), a2.normal(size=5))


def test_default_config_loads_and_satisfies_feller():
    cfg = load_config(CONFIG)
    assert cfg.heston.feller_satisfied
    assert cfg.option.moneyness == [0.9, 1.0, 1.1]


def test_invalid_config_rejected(tmp_path):
    bad = CONFIG.read_text().replace("rho = -0.7", "rho = -1.5")
    p = tmp_path / "bad.toml"
    p.write_text(bad)
    with pytest.raises(ValueError):
        load_config(p)


def test_logging_writes_file(tmp_path):
    log = tmp_path / "run.log"
    logger = setup_logging(logging.INFO, log)
    logger.info("hello")
    for h in logger.handlers:
        h.flush()
    assert "hello" in log.read_text()

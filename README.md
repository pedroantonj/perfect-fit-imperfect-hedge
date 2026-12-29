# Perfect Fit, Imperfect Hedge

Model misspecification and the economics of hedging error.

> Does a model that accurately reproduces observed option prices
> necessarily provide reliable dynamic hedging performance?

**Status:** Phase 2 (repository architecture). No results yet.

## Scope
Core experiments use **synthetic** Heston data (clearly labelled). Conclusions
are about models in simulated worlds, not evidence about the S&P 500.

## Setup
```
pip install -e ".[dev]"
pytest
```

Configuration lives in `configs/*.toml`; theory in `docs/theory.md`.

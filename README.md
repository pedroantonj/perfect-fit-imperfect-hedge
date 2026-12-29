# Perfect Fit, Imperfect Hedge

Model misspecification and the economics of hedging error.

> Does a model that accurately reproduces observed option prices necessarily provide
> reliable dynamic hedging performance?

**Status:** experiments complete, report drafted (`docs/report.md`).

## Scope (read this first)
All experiments use **synthetic Heston data** with illustrative parameters, so the true model
is known. Nothing here is evidence about the S&P 500 or any real market. Calibration to market
surfaces and real data were planned extensions and are **not** implemented.

## What is in the repository
- `src/pfih/models`: Black-Scholes (price, Greeks, implied vol), Heston (Fourier pricer with
  convergence-controlled quadrature, delta, dV/dv) and a Heston path simulator.
- `src/pfih/hedging`: discrete hedging loop with BS delta, Heston delta, minimum-variance
  delta, delta-vega and proportional costs. `src/pfih/evaluation`: metrics.
- `experiments/`: runner, analysis, figures, report tables, palette validator.
- `docs/theory.md` (derivations), `docs/preregistration.md` (hypotheses frozen before the
  confirmatory runs, with a log of deviations), `docs/report.md` (results).
- `notebooks/`: three executed notebooks with the mathematics and the numerical validation
  (Black-Scholes and the 1/sqrt(N) hedging error; Heston Fourier pricing and quadrature;
  the hedging experiment and its results). To rerun them:
  `pip install -e ".[notebooks]" && python -m ipykernel install --user --name pfih`.
- `tests/`: 36 tests (analytic limits, finite differences, Fourier vs Monte Carlo,
  quadrature accuracy on extreme states, the 1/sqrt(N) law, costs).

## Main results (N = 40, 9 cells, pre-registered metric RMSE(P&L)/premium)
Minimum-variance delta beat the pure Heston delta in 9/9 cells; delta-vega beat
minimum-variance in 9/9 and is the only strategy near the 1/sqrt(N) error rate; stock-only
hedges flatten as N grows; a Heston delta with wrong parameters did *not* hedge worse (H5
failed); with 0.1% costs the best frequency is interior. See `results/README.md` for the verdicts and findings, and `docs/report.md` for the full report.
A first full run was invalidated by a numerical defect in the pricer and repeated; this is
documented as deviation D1 in the pre-registration.

## Setup
```
pip install -e ".[dev]"
pytest
python experiments/run_main.py --workers 4   # resumable; hours of CPU
python experiments/analyze_main.py
python experiments/make_figures.py
```
Configuration lives in `configs/*.toml`. Raw results (`results/raw/`) are git-ignored and
reproducible from the seed.

## License
MIT, see `LICENSE`.

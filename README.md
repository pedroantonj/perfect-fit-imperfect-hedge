# Perfect Fit, Imperfect Hedge

Does a model that fits option prices well also hedge well? A simulation study of delta hedging a European call.

## Headline finding
A plain Heston model calibrated to within **0.4 volatility points** of a surface generated with jumps still hedged
**worse than the Black-Scholes delta in 8 of 9 cells**, and so did the true model's own delta. Fitting today's prices
did not buy a better hedge; the variance-aware correction and, much more, a second option did (synthetic data, one
jump specification; see [`docs/report.md`](docs/report.md), section 5).

![RMSE/premium of each hedge relative to the Black-Scholes delta, market with jumps](results/figures/calibration_hedge.png)

## Also found
- In a pure Heston world with rho = -0.7, the Heston delta is **not** the best stock-only hedge; adding the
  minimum-variance correction always improved it. A Heston delta with *wrong* parameters even beat the right one
  in 7 of 9 cells, and a diagnostic suggests why (it is closer to the minimum-variance delta).
- Delta-vega (a second option) cuts the error by 28% to 58% and is the only strategy close to the 1/sqrt(N) rate,
  **but** its advantage disappears when option trades cost roughly 1% to 3% (it wins in only 3 of 9 cells at 5%).
- With 0.1% costs the best rebalancing frequency is interior (N between 20 and 160).

Details, tables and every limitation: [`results/README.md`](results/README.md) and [`docs/report.md`](docs/report.md).

## Scope
All data are **simulated**, with illustrative parameters; nothing here is evidence about real markets. Results rest on
one main parameter set, a single jump specification and one simulation seed per cell (plus a fresh-seed replication at
N = 40). The hedger is assumed to observe the variance state. Hypotheses and decision rules were written before the
confirmatory runs (self-reported, no external timestamp); deviations, including an invalidated first run, are logged in
[`docs/preregistration.md`](docs/preregistration.md).

## Repository
- `src/pfih/models`: Black-Scholes, Heston and Bates (jumps) pricing by Fourier inversion with convergence-controlled
  quadrature, and a path simulator. `src/pfih/hedging`, `src/pfih/evaluation`: hedging loop and metrics.
- `experiments/`: runners, analysis, calibration, cost stress, figures, report generator.
- `notebooks/`: six executed notebooks with the mathematics, numerical validation and the calibration,
  cost-stress and H5-diagnosis experiments.
- `docs/`: `theory.md` (derivations), `report.md` (full write-up), `preregistration.md` (hypotheses and deviations).
- `tests/`: 39 tests (analytic limits, finite differences, Fourier vs Monte Carlo with and without jumps, quadrature
  accuracy on extreme states, the 1/sqrt(N) law, cost accounting).

## Setup
```
pip install -e ".[dev]"
pytest
python experiments/run_main.py --workers 4        # hours of CPU, resumable
python experiments/analyze_main.py
python experiments/run_cost_stress.py run && python experiments/run_cost_stress.py analyze
python experiments/run_calibration.py fit && python experiments/run_calibration.py hedge && python experiments/run_calibration.py analyze
python experiments/make_figures.py && python experiments/make_extra_figures.py
python experiments/build_report.py
```
Notebooks: `pip install -e ".[notebooks]" && python -m ipykernel install --user --name pfih`.
Raw per-path results are git-ignored and reproducible from the seeds in `configs/`.

## Author
pedroanton ([GitHub profile](https://github.com/pedroantonj)).

## License
MIT, see `LICENSE`.

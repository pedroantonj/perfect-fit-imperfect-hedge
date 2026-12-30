# Perfect Fit, Imperfect Hedge

## Project overview
A simulation study of delta hedging a short European call: which hedge ratio works best, what rebalancing and
trading costs do to it, and what happens when the hedger's model is not the true one. The main study uses
**simulated** data. A separate extension uses **real** Deribit BTC option trades.

> **BTC extension, assumptions and biases:** trades, not quotes (IV up to 6 h old); no bid-ask spread or option
> fee; inverse perpetual treated as linear; months without a recent ATM trade dropped (liquidity, possibly not
> random); 20 months and 54 calls, so power is low.

## Research question
Does a model that fits option prices well also hedge well?

## Motivation
Pricing gives a value today under a pricing measure Q. Hedging is judged by the profit and loss along the path the
market takes, under the real-world measure P. A close fit to today's prices does not by itself pin down those
dynamics, so it need not give good hedge ratios.

## Experiments
| Experiment | Design | Evidence |
|---|---|---|
| Heston world | 9 moneyness-maturity cells, 5 to 160 rebalances, 5000 paths | Hypotheses written before the runs (self-reported) |
| Replication | 40 rebalances, fresh seed, 3000 paths | Same decision rules |
| Cost stress | Option trading cost from 0.1% to 5% | Exploratory |
| Jump world (Bates) | Plain Heston calibrated to 28 call prices, then used to hedge | Exploratory |

## Models and hedging strategies
Black-Scholes, Heston and Bates (Heston plus price jumps), priced by Fourier inversion.

- **BS:** Black-Scholes delta at the option's initial implied volatility.
- **Heston delta:** model delta, with true or deliberately wrong parameters.
- **Minimum-variance delta:** stock only, adjusted for the correlation between price and variance.
- **Delta-vega:** stock plus a second option, to offset variance exposure as well.

## Main verified results
The metric is the RMSE of the discounted hedging P&L divided by the premium (lower is better), with 40 rebalances
and no costs unless stated. "Verified" means read from the saved result files of this simulation.

**Heston world**
- Minimum-variance beat the pure Heston delta in 9 of 9 cells.
- Delta-vega beat minimum-variance in 9 of 9 cells, lowering the metric by 28% to 58%.
- At the money with 3 months to expiry, stock-only errors fell much more slowly than 1/sqrt(N).
- **Negative result:** the hypothesis that wrong parameters hedge worse was not supported. The wrong-parameter
  delta was significantly worse in 2 cells and significantly better in 7.
- The BS delta beat the Heston delta in 7 of 9 cells (exploratory; it did not with rho = -0.3 or 0 in the cell tested).
- On the secondary tail metric (ES95) the minimum-variance delta beat the Heston delta in only 6 of 9 cells.

**Costs (exploratory for the stress test)**
- With 0.1% costs, more frequent rebalancing stops paying off in many cells; in others the best value is the
  edge of the grid (160).
- The option cost at which delta-vega stops beating minimum-variance ranges from 0% to 7.1% across cells. At 5%
  it beats the best stock-only hedge in only 3 of 9 cells.

**Jump world (exploratory)**
- The calibrated Heston model had an implied-volatility RMSE of 0.41 points (largest error 1.11).
- Its delta was worse than the BS delta in 8 of 9 cells; so was the delta of the true Bates model.
- Minimum-variance and, much more, delta-vega on the calibrated model reduced the error.

![Hedges relative to the BS delta in the market with jumps](results/figures/calibration_hedge.png)

## Empirical extension: BTC options (real data)
Monthly calls sold on the 1st (2024-12 to 2026-12) and hedged daily with the perpetual. Rules were committed
before the results ([HYPOTHESES.md](HYPOTHESES.md), [DECISIONS.md](DECISIONS.md)).

- Heston fitted option prices better than one Black-Scholes volatility in 20 of 20 months.
- **No hedging difference was established:** every 95% interval for the paired RMSE differences contains zero.
- The sign of Heston minus Black-Scholes changes with the 2 h trade-age window.
- One month (2026-08) carries most of the squared error (exploratory check).

Details and tables: [report, section 16](docs/report.md#16-empirical-extension-btc-options).

## Repository structure
```
src/pfih/     pricing models, path simulator, hedging loop, metrics
experiments/  runners, analysis, figures, report generator
configs/      main and replication settings
results/      saved tables, verdicts and figures (summary: results/README.md)
docs/         report.md, preregistration.md, theory.md
notebooks/    seven notebooks: mathematics, validation, experiments and the BTC extension
tests/        pytest suite
```

## Installation and execution
Python 3.11 or newer.
```
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
python experiments/build_report.py   # rebuild docs/report.md from the saved results
```
The commands for a full rerun (hours of CPU, overwrites `results/`) are in the report's
[Reproducibility section](docs/report.md#15-reproducibility).
For the notebooks: `pip install -e ".[notebooks]" && python -m ipykernel install --user --name pfih`.

## Limitations
- Main study: synthetic data with illustrative parameters, no evidence about real markets or profitability.
- BTC extension: see the assumptions at the top; nothing about profitability.
- One main parameter set and one jump specification; the hedger observes the variance, which is not possible in practice.
- In the jump experiment the calibrated strategies use the true model's variance state, not one filtered with the
  calibrated parameters.
- The hypotheses have no external timestamp, and a first run was invalidated by a numerical defect. Deviations are
  logged in [`docs/preregistration.md`](docs/preregistration.md).

## Full technical report
[`docs/report.md`](docs/report.md)

## Author
pedroanton ([GitHub profile](https://github.com/pedroantonj)).

## License
MIT, see [`LICENSE`](LICENSE).

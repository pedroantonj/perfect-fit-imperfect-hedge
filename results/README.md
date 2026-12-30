# Results

All results come from **simulated data** (Heston, and Bates for the jump experiment) with illustrative parameters. They say nothing about
real markets. Full discussion and limitations: [`docs/report.md`](../docs/report.md). Hypotheses and
decision rules were written in [`docs/preregistration.md`](../docs/preregistration.md) before the confirmatory
runs (self-reported, no external timestamp); deviations (an invalidated first run, loosened quadrature tolerances, a smaller replication) are logged there.

## Verdicts on the hypotheses written before the confirmatory runs (N = 40, 9 cells; metric: RMSE of hedging P&L / premium)

| H | Statement | Original run | Fresh-seed replication | Verdict |
|---|---|---|---|---|
| H1 | Minimum-variance delta beats the pure Heston delta | 9/9 cells | 9/9 | **Supported** |
| H2 | BS delta beats the Heston delta (derived from a pilot, exploratory) | 7/9 | 7/9 | Supported (exploratory) |
| H3 | Stock-only hedges do not reach the 1/sqrt(N) error rate (ATM, T = 3 months) | slopes -0.14 / -0.11 / -0.17 | not run (needs N = 160) | **Supported**, one seed |
| H4 | Delta-vega beats minimum-variance; costs erode its edge | 9/9 and 7/9 | 9/9 and 8/9 | **Supported** |
| H5 | A Heston delta with wrong parameters hedges worse | 2/9 | 2/9 | **Not supported** (it was significantly *better* in 7/9 of the original cells) |

"x/9" is the number of cells where the stated ordering holds with a paired-bootstrap 95% interval;
thresholds (for example 8/9 for H1) were fixed in advance. Per-cell numbers: [`hypotheses.md`](hypotheses.md)
and [`replication/hypotheses.md`](replication/hypotheses.md).

## What was found
1. The pure Heston delta is **not** the best stock-only hedge when rho = -0.7; the minimum-variance
   correction improved the primary metric in all 9 cells. On the secondary tail metric (ES95) it did so in only 6.
2. Delta-vega lowered the error by 28% to 58% relative to minimum-variance (N = 40) and is the only
   strategy close to the 1/sqrt(N) rate (log-log slope -0.45 to -0.49). Stock-only slopes are -0.08 to -0.36.
3. Whether BS delta beats Heston delta depends on rho: ratio BS/Heston RMSE of 0.91, 1.02 and 1.04 for
   rho = -0.7, -0.3 and 0 (ATM, 3 months, N = 20).
4. With 0.1% transaction costs the best rebalancing frequency is interior in many cells; in the others it is 160,
   the edge of the grid, so there the optimum is 160 or higher.
5. For far out-of-the-money options with a tiny premium the metric is dominated by the premium (K/S0 = 1.1, 1 month).
6. **Calibration to a market with jumps** (`calibration/`): Heston calibrated with an implied-volatility RMSE of
   0.41 points (largest error 1.11) hedged worse than the BS delta in 8 of 9 cells, and the true Bates delta did too (8 of 9); the
   minimum-variance correction and delta-vega on the calibrated model helped (delta-vega better than BS in 9 of 9).
   Exploratory; the calibrated strategies were fed the true model's variance state (report, section 8).
7. **Cost stress** (`cost_stress/`): delta-vega still beats the best stock-only hedge in 8/9, 7/9, 6/9 and 3/9 cells at
   option costs of 0.1%, 1%, 2% and 5% (stock 0.1%, positions closed at maturity); break-even about 3% for the ATM
   3-month call.
8. **H5 diagnosis** (`h5_*.csv`): the wrong-parameter Heston delta is closer to the minimum-variance delta in 6 of 9
   cells, and closeness coincides with hedging better in 8 of 9.

## Files
| Path | What it is |
|---|---|
| `hypotheses.md` | Verdicts and paired differences per cell (original run) |
| `tables/summary.csv` | Every strategy, cell and N: RMSE/premium, ES95, costs, turnover |
| `calibration/` | Calibration experiment: fit (`fit.json`), hedging summary and paired differences |
| `cost_stress/` | Cost stress test: net RMSE by cost scenario and break-even option costs |
| `h5_initial_deltas.csv`, `h5_diagnosis.csv` | Diagnostic for H5 |
| `replication/` | Fresh-seed replication at N = 40 (`configs/replication.toml`): verdicts and tables |
| `figures/` | The seven report figures |
| `raw/` (not in git) | Per-path results, reproducible from the seed |

## Software tests
39 tests pass (`pytest`): analytic limits, finite differences, Fourier vs Monte Carlo, quadrature accuracy
on extreme states, the 1/sqrt(N) law, costs and metrics.

## Regenerate
Rebuild the report from the saved results:
```
python experiments/build_report.py
```
The full list of commands for a rerun is in the [report, section 15](../docs/report.md#15-reproducibility).

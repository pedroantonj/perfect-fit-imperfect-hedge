# Results

All results come from **simulated Heston data** with illustrative parameters. They say nothing about
real markets. Full discussion and limitations: [`docs/report.md`](../docs/report.md). Hypotheses and
decision rules were fixed in [`docs/preregistration.md`](../docs/preregistration.md) before the confirmatory
runs; deviations (an invalidated first run, loosened quadrature tolerances, a smaller replication) are logged there.

## Verdicts on the pre-registered hypotheses (N = 40, 9 cells; metric: RMSE of hedging P&L / premium)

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
   correction always improved it.
2. Delta-vega lowered the error by 28% to 58% relative to minimum-variance (N = 40) and is the only
   strategy close to the 1/sqrt(N) rate (log-log slope -0.45 to -0.49). Stock-only slopes are -0.08 to -0.36.
3. Whether BS delta beats Heston delta depends on rho: ratio BS/Heston RMSE of 0.91, 1.02 and 1.04 for
   rho = -0.7, -0.3 and 0 (ATM, 3 months, N = 20).
4. With 0.1% transaction costs the best rebalancing frequency is interior (N between 20 and 160; 160 is the edge
   of the grid, so there the optimum is 160 or higher).
5. For far out-of-the-money options with a tiny premium the metric is dominated by the premium (K/S0 = 1.1, 1 month).

## Files
| Path | What it is |
|---|---|
| `hypotheses.md` | Verdicts and paired differences per cell (original run) |
| `tables/summary.csv` | Every strategy, cell and N: RMSE/premium, ES95, costs, turnover |
| `replication/` | Fresh-seed replication at N = 40 (`configs/replication.toml`): verdicts and tables |
| `figures/` | The four report figures |
| `raw/` (not in git) | Per-path results, reproducible from the seed |

## Software tests
36 tests pass (`pytest`): analytic limits, finite differences, Fourier vs Monte Carlo, quadrature accuracy
on extreme states, the 1/sqrt(N) law, costs and metrics.

## Regenerate
```
python experiments/run_main.py --workers 4        # hours of CPU, resumable
python experiments/analyze_main.py
python experiments/make_figures.py
python experiments/build_report.py
```

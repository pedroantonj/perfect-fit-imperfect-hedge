"""Regenerate docs/report.md from the saved results (run from the repository root:
PYTHONPATH=src python experiments/build_report.py)."""
import sys
sys.path.insert(0, "experiments")  # run from the repository root
from build_report_tables import build
from build_report_extra import extras
from build_report_btc import btc_section

T = build()
EX = extras()
BTC = btc_section()
CAL, FIT, COST, H5, SEC = EX["cal"], EX["cal"]["fit"], EX["cost"], EX["h5"], EX["sec"]
J = FIT["jumps"]

doc = f'''# Perfect Fit, Imperfect Hedge: Model Misspecification and Delta Hedging in Simulated Markets

Author: pedroanton

> All numbers come from the files saved in `results/`. Sections 1-15 use **simulated** data with
> illustrative parameters and are not evidence about any real market. Section 16 is a separate **empirical**
> study on Deribit BTC option trades (2024-12 to 2026-12): trades instead of quotes, no spreads, months
> dropped for low liquidity, and low power. Its assumptions and biases are listed there. Nothing here is
> evidence about profitability.
> Evidence labels: **confirmatory** (rule written before the runs, self-reported), **exploratory**
> (designed or added without such a rule) and **pending** (not done).

## Abstract
We study how well the seller of a European call hedges it under discrete rebalancing, in two simulated
worlds. In a Heston world (9 moneyness-maturity cells) we compare a Black-Scholes (BS) delta, the Heston
delta, the minimum-variance (MV) delta, a delta-vega hedge and a Heston delta with wrong parameters (MIS).
The primary metric is the RMSE of the discounted hedging P&L divided by the premium. Confirmatory results
at 40 rebalances: MV beat the Heston delta in 9 of 9 cells; delta-vega beat MV in 9 of 9; stock-only errors
did not fall at the 1/sqrt(N) rate in the at-the-money (ATM) 3-month cell; and the hypothesis that wrong
parameters hurt was **not supported** (MIS was significantly worse in 2 cells and significantly better in 7).
Exploratory results: with expensive option trading delta-vega loses its advantage, and in a world with jumps
(Bates) a plain Heston model fitted to the initial option prices (implied-volatility RMSE
{FIT["iv_rmse_volpts"]:.2f} points, largest error {FIT["iv_max_abs_volpts"]:.2f}) gave a delta that was worse
than the BS delta in 8 of 9 cells. The delta of the true Bates model was also worse in 8 of 9.

## 1. Introduction
Pricing and hedging are different problems. **Pricing** assigns a value today, computed as a discounted
expectation under a pricing measure Q. **Hedging** is about the profit and loss of a trading strategy along
the path the market actually takes, which is governed by the real-world measure P. A model can reproduce
today's prices and still prescribe poor hedge ratios, because a single price surface does not determine the
dynamics. Working with simulated markets lets us know the true model and attribute hedging errors.

## 2. Research questions and hypotheses
- **Q1.** Which delta hedges a short call best when the true dynamics are Heston?
- **Q2.** How do rebalancing frequency and transaction costs change the answer?
- **Q3.** Does a plain Heston model that fits option prices from a jump model also hedge well in it?

The hypotheses below and their decision rules were written in `docs/preregistration.md`. A comparison
"holds" in a cell if it has the stated sign and its 95% paired-bootstrap interval excludes zero.

| H | Statement | Rule | Status |
|---|---|---|---|
| H1 | MV has a lower metric than the Heston delta (N = 40) | at least 8 of 9 cells | confirmatory |
| H2 | BS has a lower metric than the Heston delta (N = 40) | at least 6 of 9 cells | exploratory (derived from a pilot) |
| H3 | BS, Heston and MV do not reach the 1/sqrt(N) rate (ATM, T = 3 months) | log-log slope N = 40 to 160 above -0.25 for all three | confirmatory |
| H4 | Delta-vega beats MV, and costs erode the advantage | 8 of 9 cells, and 6 of 9 cells | confirmatory |
| H5 | The wrong-parameter delta has a higher metric than the true Heston delta | at least 8 of 9 cells | confirmatory |

Q3, the cost stress test and the diagnostic for H5 were not part of the written plan and are exploratory.
The evidential weight of the plan is limited (deviation D5): it was written and committed by the author on
the same day as the runs, has no external timestamp, and the git history was rewritten before publication.

## 3. Related literature
Black and Scholes (1973) and Merton (1973) give the benchmark model, Heston (1993) stochastic volatility,
and Bates (1996) stochastic volatility with jumps. Option prices are obtained by Gil-Pelaez (1951)
inversion with the stable form of the characteristic function discussed by Albrecher et al. (2007). Paths
use a full-truncation Euler scheme, one of the schemes compared by Lord et al. (2010); Andersen (2008)
proposes a more accurate alternative that was not used. El Karoui, Jeanblanc and Shreve (1998) study the
robustness of Black-Scholes hedging under a misspecified volatility. Bakshi, Cao and Chen (1997) compare
option models empirically and report that, for hedging, stochastic volatility alone performed best among
their models. Hull and White (2017) study a minimum-variance delta. This is a short orientation, not a
literature review, and our synthetic results do not test any of these empirical findings.

## 4. Mathematical framework
We sell one European call with strike K and maturity T, receive the premium V0, and rebalance at
`t_i = i T / N`, `i = 0..N-1`. Cash earns the risk-free rate r. The discounted hedging P&L is
`E = e^(-rT) (terminal value of the hedge portfolio - max(S_T - K, 0))`, and the primary metric is
`sqrt(mean(E^2)) / V0`, which penalises both bias and dispersion.

**Measures.** Prices and hedge ratios are computed under Q. Paths, and therefore P&L statistics, are
simulated under P, where the stock has expected growth mu = 0.05 against r = 0.02. The variance dynamics
(and in section 9.6 the jump intensity and size) are the same under both measures, which amounts to
assuming zero variance and jump risk premia.

**Why errors do not vanish.** With Black-Scholes dynamics and the true volatility, the local error between
rebalances is `1/2 Gamma S^2 sigma^2 dt (Z^2 - 1)` with mean zero, so the standard deviation of the total
error scales as `1/sqrt(N)`. With stochastic volatility there are two sources of risk and one traded stock,
so a stock-only hedge keeps a residual risk that more frequent rebalancing does not remove. A price jump is
not small over a short interval, so delta hedging cannot remove jump risk either. Derivations are in
`docs/theory.md` (a reading guide; its own reference list is not the checked one of section 14).

## 5. Pricing models
- **Black-Scholes:** `C = S e^(-qT) N(d1) - K e^(-rT) N(d2)`, constant volatility.
- **Heston:** under Q, `dS = (r - q) S dt + sqrt(v) S dW1`, `dv = kappa (theta - v) dt + xi sqrt(v) dW2`,
  `corr(dW1, dW2) = rho`. Priced by Fourier inversion.
- **Bates:** Heston plus compensated log-normal jumps in the price; the characteristic function is the
  Heston one times the jump factor.

## 6. Hedging strategies
V is the model price of the call as a function of the stock S and the variance v.

| Code | Strategy | Stock holding |
|---|---|---|
| BS | Black-Scholes delta, implied volatility of the premium at t = 0, held fixed | BS delta |
| HESTON | Heston delta, true parameters | `dV/dS` |
| MV | Minimum-variance delta, true parameters | `dV/dS + (rho xi / S) dV/dv` |
| DV | Delta-vega with a second call (same strike, maturity 2T), true parameters | `dV/dS - h dO/dS`, plus `h = (dV/dv) / (dO/dv)` options |
| MIS | Heston delta with rho = -0.3 and xi = 0.2 (other parameters true) | `dV/dS` |

**MV against delta-vega.** The MV delta still uses only the stock: it chooses the holding that minimises the
instantaneous variance of the hedged position, exploiting the correlation between stock and variance. It
equals the Heston delta when rho = 0. **Delta-vega** adds a second instrument whose price depends on the
variance and neutralises both first-order exposures, at the price of trading an option.

## 7. Numerical methodology
- **Fourier pricer:** Gauss-Legendre quadrature that compares n and 2n nodes and checks the tail; it raises
  an error instead of returning an unconverged value. Absolute tolerances are 1e-5 (price, delta) and 1e-6
  (`dV/dv`), loosened from 1e-8 after a failure (deviation D2).
- **Simulation:** Euler full truncation, 960 steps per path, antithetic normals. Jumps use at most one
  Bernoulli jump per step. Discretisation bias and step-size convergence were not studied.
- **Tests** (`pytest`): Black-Scholes values and Greeks, the Black-Scholes limit of Heston, put-call parity,
  finite differences, Fourier against Monte Carlo (Heston and Bates), adaptive quadrature on hard states,
  the 1/sqrt(N) law in a near-Black-Scholes world, and cost accounting.

## 8. Experimental design
**Main experiment.** S0 = 100, r = 0.02, q = 0, mu = 0.05; v0 = theta = 0.04, kappa = 2, xi = 0.3,
rho = -0.7 (illustrative, not calibrated). K/S0 in {{0.9, 1.0, 1.1}}, T in {{1, 3, 6}} months, N in
{{5, 10, 20, 40, 80, 160}} with N = 40 primary. 5000 paths per cell, master seed 20270115; all strategies
in a cell share the same paths. The premium is the true Heston price for every strategy, and the hedger
observes the variance exactly. Secondary metrics: ES95 (mean loss in the worst 5% of paths), and results
net of 0.1% proportional costs on stock and option trades, with no charge to close positions at maturity.

**Replication.** N = 40 only, seed 20270116, 3000 paths per cell (deviation D4).

**Calibration experiment (exploratory).** The "market" is a Bates model: the Heston parameters above plus
jumps with intensity {J["lam"]} per year, mean log jump {J["mean"]} and standard deviation {J["std"]}. A plain Heston
model is calibrated to {FIT["n_options"]} call prices at t = 0 (7 strikes, K/S0 from 0.85 to 1.15; maturities 1, 3, 6
and 12 months) by least squares on price errors divided by Black-Scholes vega, from {FIT["starts"]} starting points.
The short call is then hedged in the Bates world (N = 40, 3000 paths, seed 20270117, no costs) with the BS
delta, the calibrated Heston delta (CAL), its MV version (CALMV), a delta-vega hedge with calibrated hedge
ratios (CALDV) whose second option trades at the true Bates price, and the delta of the true Bates model
(TRUE). The premium is the true Bates price.

**A caveat on this design.** The calibrated strategies are fed the simulated variance of the true model,
which starts at 0.040, whereas the calibrated initial variance is {FIT["params"]["v0"]:.3f}. They therefore combine
calibrated parameters with a state variable from a different model. A hedger who filtered the variance with
the calibrated model could obtain different results; this was not tested.

## 9. Results

### 9.1 Primary metric, N = 40, no costs (lower is better)

{T["n40"]}
![RMSE/premium relative to the BS delta](../results/figures/relative_to_bs.png)

For K/S0 = 1.1 and T = 1 month the premium is very small (0.066) and the ratio is dominated by it.

| H | Original run | Outcome |
|---|---|---|
| H1 | 9/9 cells | Supported |
| H2 | 7/9 cells; reverses for (0.9, 1m) and (1.1, 1m) | Supported (exploratory) |
| H3 | slopes BS -0.14, HESTON -0.11, MV -0.17 (DV -0.47) | Supported |
| H4 | DV beats MV in 9/9; DV/MV ratio is larger net of costs in 7/9 | Supported |
| H5 | MIS significantly worse in 2/9, significantly better in 7/9 | **Not supported** |

Across cells, delta-vega lowered the metric by 28% to 58% relative to MV. The second part of H4 compares
point estimates of two ratios and has no confidence interval.

### 9.2 Secondary metric: ES95 / premium, N = 40, no costs (lower is better)

{SEC["es"]}

The ranking depends on the metric. On ES95, MV is below the Heston delta in {SEC["es_counts"]["MV<HESTON"]} of 9 cells (9 of 9 on
the primary metric), BS is below the Heston delta in {SEC["es_counts"]["BS<HESTON"]} (7), MIS is below it in {SEC["es_counts"]["MIS<HESTON"]} (7), and
delta-vega is below MV in {SEC["es_counts"]["DV<MV"]} (9). These counts compare point estimates without intervals.

### 9.3 Rebalancing frequency (ATM, T = 3 months)
No costs:

{T["grid_free"]}

Net of 0.1% costs:

{T["grid_net"]}

![RMSE against N](../results/figures/rmse_vs_n.png)
![Costs against N](../results/figures/costs_vs_n.png)

Log-log slopes between N = 40 and N = 160 (only the ATM 3-month cell is covered by H3):

{T["slopes"]}

Delta-vega is close to -0.5 in every cell. Stock-only slopes are flatter, between -0.08 and -0.36, so the
flattening is stronger in some cells than in others.

### 9.4 Frequency that minimises the cost-net metric (exploratory, 0.1% costs)

{T["best_n"]}

The minimum is between 20 and 80 rebalances in many cases. A value of 160 is the edge of the grid, so there
the optimum is 160 or higher and an interior optimum is not established. In the ATM 3-month cell at N = 40,
mean costs are {SEC["cost"]["DV"]:.3f} of the premium for delta-vega against {SEC["cost"]["MV"]:.3f} for MV.

![P&L distributions](../results/figures/pnl_histograms.png)

### 9.5 Cost stress test (exploratory, N = 40)
Stock trades cost 0.1%; the cost on option notional is raised from 0.1% to 5%, and final positions are
closed at the same rates. Paths are regenerated with the seed and streams of the main run. A cell counts if
delta-vega has a lower net metric than the best of BS, HESTON and MV (point estimates).

{COST["wins"]}

Option cost at which delta-vega stops beating MV (positions closed at maturity):

{COST["breakeven"]}

![Cost stress](../results/figures/cost_stress.png)

The break-even varies widely: it is between 0.9% and 3.3% in five cells, above 5% in the three cells with
K/S0 = 1.1, and 0% in the (0.9, 1 month) cell, where delta-vega already loses once closing is charged.

### 9.6 Jump world: fit and hedging (exploratory)
**Fit.** Implied-volatility RMSE {FIT["iv_rmse_volpts"]:.2f} points, largest error {FIT["iv_max_abs_volpts"]:.2f} points: close, not exact.
All {FIT["starts"]} starts reached the same objective value. The calibrated parameters differ strongly from the diffusive
part of the market, and the Feller condition fails:

{CAL["params"]}

![Calibration fit](../results/figures/calibration_fit.png)

**Hedging** (RMSE/premium, lower is better):

{CAL["table"]}

![Hedging in the jump world](../results/figures/calibration_hedge.png)

Paired bootstrap comparisons, counted over the 9 cells:

{CAL["counts"]}

The calibrated Heston delta, and also the true Bates delta, did worse than the BS delta in most cells. The
MV correction and, much more, the second option reduced the error. These results hold for one jump
specification, one calibration date, one seed and the variance caveat of section 8.

### 9.7 Why did the wrong-parameter delta win? (exploratory diagnostic for H5)
Conjecture: lowering rho and xi moves the delta towards the MV delta. Initial deltas (t = 0):

{H5["initial"]}

In the ATM case the MIS delta ({H5["atm"]["MIS"]:.3f}) lies between the Heston ({H5["atm"]["HESTON"]:.3f}) and MV ({H5["atm"]["MV"]:.3f}) deltas. For
K/S0 = 1.1 it does not ({H5["otm"]["MIS"]:.3f} against {H5["otm"]["HESTON"]:.3f}, MV {H5["otm"]["MV"]:.3f}). Average distances along 1000 paths and 20
hedge dates, next to the outcome at N = 40:

{H5["paths"]}

MIS is closer to MV in {H5["closer"]} of 9 cells, and being closer coincides with hedging better in {H5["agree"]} of 9. The Heston
delta is above MV on average in {H5["bias_positive"]} of 9 cells, and the BS delta is closer to MV than the Heston delta in
{H5["bs_closer"]} of 9. This is consistent with the conjecture and does not prove it.

## 10. Statistical analysis and robustness
**Intervals.** Comparisons use a percentile bootstrap of paired differences on common paths (1000
resamples in the main experiment, 500 in the calibration experiment). Paths are resampled individually,
ignoring the antithetic pairing. No multiplicity correction is applied: cell counts are descriptive
decision rules, not a joint test. Seed-to-seed variability was not measured beyond the replication.

**Replication with a fresh seed** (N = 40; H3 needs N = 160 and was not replicated):

| Rule | Original | Replication | Required | Verdict |
|---|---|---|---|---|
| H1 | 9/9 | 9/9 | 8/9 | unchanged (supported) |
| H2 | 7/9 | 7/9 | 6/9 | unchanged (supported) |
| H4, first part | 9/9 | 9/9 | 8/9 | unchanged (supported) |
| H4, second part | 7/9 | 8/9 | 6/9 | unchanged (supported) |
| H5 | 2/9 | 2/9 | 8/9 | unchanged (not supported) |

**Other parameter sets** (ATM, T = 3 months, no costs; descriptive, no intervals). `xi0.45` also changes
kappa to 3:

{T["robust"]}

With rho = 0 the MV and Heston deltas coincide by construction, which checks the code. The BS delta beat
the Heston delta with rho = -0.7 and was slightly worse than it with rho = -0.3 and rho = 0, so H2 should
not be read as a general property.

**History of the runs.** The first full run used a defective pricer and was invalidated (D1). Its verdicts
were seen before the defect was diagnosed; according to the deviation log, no design choice was changed.

## 11. Discussion
These are interpretations, not additional tests.
1. In this Heston world the pure delta is not the best stock-only hedge: it ignores that the variance moves
   with the stock. The MV correction improved the primary metric in every cell, but not the ES95 in every cell.
2. Using the true parameters in the wrong hedge formula can do worse than using wrong ones. This does not
   mean that parameter errors are harmless: one perturbation was tried.
3. A second instrument addresses a risk that faster rebalancing does not, and its value depends on what
   trading it costs.
4. In the jump experiment, a close fit to today's prices did not produce a better delta than BS. The true
   model's delta did not either, so the result cannot be attributed to calibration error alone: the delta of
   a jump model is not designed to minimise the variance of the hedging error.

## 12. Limitations
- Simulated data only; one main parameter set, three variations in one cell, one jump specification.
- The hedger observes the variance exactly. Real variance is latent; see also the caveat in section 8.
- Zero variance and jump risk premia.
- Premium equal to the true price for all strategies; the second option trades at its true-model price.
- Euler discretisation bias not studied.
- The primary metric is unstable for options with very small premiums.
- Costs are proportional only, with no bid-ask asymmetry or market impact.
- Loosened quadrature tolerances (D2) and a self-reported plan (D5).
- **Pending (simulation study):** filtering of the latent variance, several calibration dates and jump
  specifications, replication of H3, and seed variability.

## 13. Conclusion
Within these simulated worlds, the MV correction and especially a second option reduced hedging error
relative to the pure model delta; the second option's advantage depended on cheap option trading; and a
close price fit did not by itself give a better delta hedge. Whether any of this carries over to other
specifications or to real markets is open.

## 14. References
Bibliographic data of entries with a DOI were checked against the Crossref record of that DOI.

- Albrecher, H., Mayer, P., Schoutens, W. and Tistaert, J. (2007). The little Heston trap. *Wilmott
  Magazine*, January 2007, 83-92. No DOI found;
  [author version](https://www.ma.imperial.ac.uk/~ajacquie/IC_Num_Methods/IC_Num_Methods_Docs/Literature/HestonTrap.pdf).
- Andersen, L. (2008). Simple and efficient simulation of the Heston stochastic volatility model. *Journal
  of Computational Finance*, 11(3), 1-42. [doi:10.21314/JCF.2008.189](https://doi.org/10.21314/JCF.2008.189)
- Bakshi, G., Cao, C. and Chen, Z. (1997). Empirical performance of alternative option pricing models.
  *Journal of Finance*, 52(5), 2003-2049.
  [doi:10.1111/j.1540-6261.1997.tb02749.x](https://doi.org/10.1111/j.1540-6261.1997.tb02749.x)
- Bates, D. S. (1996). Jumps and stochastic volatility: exchange rate processes implicit in Deutsche Mark
  options. *Review of Financial Studies*, 9(1), 69-107.
  [doi:10.1093/rfs/9.1.69](https://doi.org/10.1093/rfs/9.1.69)
- Black, F. and Scholes, M. (1973). The pricing of options and corporate liabilities. *Journal of Political
  Economy*, 81(3), 637-654. [doi:10.1086/260062](https://doi.org/10.1086/260062)
- El Karoui, N., Jeanblanc-Picqué, M. and Shreve, S. E. (1998). Robustness of the Black and Scholes
  formula. *Mathematical Finance*, 8(2), 93-126.
  [doi:10.1111/1467-9965.00047](https://doi.org/10.1111/1467-9965.00047)
- Gil-Pelaez, J. (1951). Note on the inversion theorem. *Biometrika*, 38(3-4), 481-482.
  [doi:10.1093/biomet/38.3-4.481](https://doi.org/10.1093/biomet/38.3-4.481)
- Heston, S. L. (1993). A closed-form solution for options with stochastic volatility with applications to
  bond and currency options. *Review of Financial Studies*, 6(2), 327-343.
  [doi:10.1093/rfs/6.2.327](https://doi.org/10.1093/rfs/6.2.327)
- Hull, J. and White, A. (2017). Optimal delta hedging for options. *Journal of Banking & Finance*, 82,
  180-190. [doi:10.1016/j.jbankfin.2017.05.006](https://doi.org/10.1016/j.jbankfin.2017.05.006)
- Lord, R., Koekkoek, R. and Van Dijk, D. (2010). A comparison of biased simulation schemes for stochastic
  volatility models. *Quantitative Finance*, 10(2), 177-194.
  [doi:10.1080/14697680802392496](https://doi.org/10.1080/14697680802392496)
- Merton, R. C. (1973). Theory of rational option pricing. *Bell Journal of Economics and Management
  Science*, 4(1), 141-183. [doi:10.2307/3003143](https://doi.org/10.2307/3003143)

## 15. Reproducibility
Python 3.11 or newer. Run from the repository root.

```
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The report can be regenerated from the saved results alone:

```
python experiments/build_report.py
```

Full rerun, in this order. It overwrites files in `results/`; the main run takes hours of CPU and skips
tasks whose raw output already exists in `results/raw/` (git-ignored).

```
python experiments/run_main.py --workers 4
python experiments/analyze_main.py
python experiments/run_main.py --config configs/replication.toml --outdir results/replication/raw --only-n 40
python experiments/analyze_main.py --raw results/replication/raw --out results/replication/tables --hyp results/replication/hypotheses.md
python experiments/run_cost_stress.py run
python experiments/run_cost_stress.py analyze
python experiments/run_calibration.py fit
python experiments/run_calibration.py hedge
python experiments/run_calibration.py analyze
python experiments/diagnose_h5.py
python experiments/make_figures.py
python experiments/make_extra_figures.py
python experiments/build_report.py
```

## 16. Empirical extension: BTC options
{BTC}

To reproduce (public API; Deribit may stop serving the oldest months):

```
python experiments/fetch_btc_history.py
python experiments/run_btc_parallel.py
python experiments/build_report.py
```
'''
open("docs/report.md", "w").write(doc)
print(len(doc.splitlines()), "lines")

# Perfect Fit, Imperfect Hedge: Model Misspecification and Delta Hedging in Simulated Markets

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
0.41 points, largest error 1.11) gave a delta that was worse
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
rho = -0.7 (illustrative, not calibrated). K/S0 in {0.9, 1.0, 1.1}, T in {1, 3, 6} months, N in
{5, 10, 20, 40, 80, 160} with N = 40 primary. 5000 paths per cell, master seed 20270115; all strategies
in a cell share the same paths. The premium is the true Heston price for every strategy, and the hedger
observes the variance exactly. Secondary metrics: ES95 (mean loss in the worst 5% of paths), and results
net of 0.1% proportional costs on stock and option trades, with no charge to close positions at maturity.

**Replication.** N = 40 only, seed 20270116, 3000 paths per cell (deviation D4).

**Calibration experiment (exploratory).** The "market" is a Bates model: the Heston parameters above plus
jumps with intensity 0.4 per year, mean log jump -0.12 and standard deviation 0.15. A plain Heston
model is calibrated to 28 call prices at t = 0 (7 strikes, K/S0 from 0.85 to 1.15; maturities 1, 3, 6
and 12 months) by least squares on price errors divided by Black-Scholes vega, from 6 starting points.
The short call is then hedged in the Bates world (N = 40, 3000 paths, seed 20270117, no costs) with the BS
delta, the calibrated Heston delta (CAL), its MV version (CALMV), a delta-vega hedge with calibrated hedge
ratios (CALDV) whose second option trades at the true Bates price, and the delta of the true Bates model
(TRUE). The premium is the true Bates price.

**A caveat on this design.** The calibrated strategies are fed the simulated variance of the true model,
which starts at 0.040, whereas the calibrated initial variance is 0.052. They therefore combine
calibrated parameters with a state variable from a different model. A hedger who filtered the variance with
the calibrated model could obtain different results; this was not tested.

## 9. Results

### 9.1 Primary metric, N = 40, no costs (lower is better)

| K/S0 | T (years) | Premium | BS | HESTON | MV | DV | MIS |
|---|---|---|---|---|---|---|---|
| 0.9 | 0.0833 | 10.274 | 0.0161 | 0.0156 | 0.0147 | 0.0106 | 0.0160 |
| 0.9 | 0.2500 | 11.308 | 0.0505 | 0.0523 | 0.0458 | 0.0263 | 0.0512 |
| 0.9 | 0.5000 | 12.749 | 0.0776 | 0.0873 | 0.0708 | 0.0348 | 0.0818 |
| 1.0 | 0.0833 | 2.370 | 0.1610 | 0.1760 | 0.1545 | 0.0953 | 0.1661 |
| 1.0 | 0.2500 | 4.170 | 0.1997 | 0.2248 | 0.1851 | 0.0940 | 0.2065 |
| 1.0 | 0.5000 | 5.986 | 0.2090 | 0.2429 | 0.1919 | 0.0833 | 0.2191 |
| 1.1 | 0.0833 | 0.066 | 2.2367 | 2.0468 | 1.8020 | 1.2677 | 2.2551 |
| 1.1 | 0.2500 | 0.718 | 0.8856 | 0.9253 | 0.7440 | 0.3696 | 0.9122 |
| 1.1 | 0.5000 | 1.913 | 0.6208 | 0.6851 | 0.5488 | 0.2312 | 0.6450 |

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

| K/S0, T | BS | HESTON | MV | DV | MIS |
|---|---|---|---|---|---|
| 0.9, 0.0833 | 0.0530 | 0.0521 | 0.0421 | 0.0294 | 0.0541 |
| 0.9, 0.2500 | 0.1604 | 0.1597 | 0.1267 | 0.0718 | 0.1540 |
| 0.9, 0.5000 | 0.2322 | 0.2500 | 0.1893 | 0.0899 | 0.2314 |
| 1.0, 0.0833 | 0.3925 | 0.3962 | 0.3597 | 0.2268 | 0.3788 |
| 1.0, 0.2500 | 0.5013 | 0.5025 | 0.4458 | 0.2290 | 0.4746 |
| 1.0, 0.5000 | 0.5455 | 0.5509 | 0.4710 | 0.2085 | 0.5128 |
| 1.1, 0.0833 | 4.8957 | 4.3883 | 5.2242 | 3.2878 | 3.9121 |
| 1.1, 0.2500 | 2.1445 | 1.9029 | 2.0027 | 0.9633 | 1.8114 |
| 1.1, 0.5000 | 1.5581 | 1.4191 | 1.4574 | 0.6208 | 1.3583 |

The ranking depends on the metric. On ES95, MV is below the Heston delta in 6 of 9 cells (9 of 9 on
the primary metric), BS is below the Heston delta in 4 (7), MIS is below it in 8 (7), and
delta-vega is below MV in 9 (9). These counts compare point estimates without intervals.

### 9.3 Rebalancing frequency (ATM, T = 3 months)
No costs:

| N | BS | HESTON | MV | DV | MIS |
|---|---|---|---|---|---|
| 5 | 0.3799 | 0.3998 | 0.3698 | 0.2222 | 0.3849 |
| 10 | 0.2970 | 0.3164 | 0.2849 | 0.1732 | 0.3012 |
| 20 | 0.2372 | 0.2599 | 0.2244 | 0.1281 | 0.2432 |
| 40 | 0.1997 | 0.2248 | 0.1851 | 0.0940 | 0.2065 |
| 80 | 0.1776 | 0.2041 | 0.1604 | 0.0681 | 0.1841 |
| 160 | 0.1640 | 0.1920 | 0.1459 | 0.0491 | 0.1712 |

Net of 0.1% costs:

| N | BS | HESTON | MV | DV | MIS |
|---|---|---|---|---|---|
| 5 | 0.3842 | 0.4034 | 0.3739 | 0.2253 | 0.3885 |
| 10 | 0.3034 | 0.3217 | 0.2909 | 0.1777 | 0.3064 |
| 20 | 0.2475 | 0.2680 | 0.2337 | 0.1351 | 0.2513 |
| 40 | 0.2163 | 0.2375 | 0.2002 | 0.1068 | 0.2195 |
| 80 | 0.2058 | 0.2257 | 0.1867 | 0.0951 | 0.2066 |
| 160 | 0.2123 | 0.2302 | 0.1928 | 0.1041 | 0.2116 |

![RMSE against N](../results/figures/rmse_vs_n.png)
![Costs against N](../results/figures/costs_vs_n.png)

Log-log slopes between N = 40 and N = 160 (only the ATM 3-month cell is covered by H3):

| K/S0, T | BS | HESTON | MV | DV | MIS |
|---|---|---|---|---|---|
| 0.9, 1m | -0.27 | -0.30 | -0.36 | -0.48 | -0.28 |
| 0.9, 3m | -0.18 | -0.16 | -0.24 | -0.47 | -0.17 |
| 0.9, 6m | -0.14 | -0.11 | -0.17 | -0.45 | -0.13 |
| 1.0, 1m | -0.24 | -0.19 | -0.27 | -0.49 | -0.22 |
| 1.0, 3m | -0.14 | -0.11 | -0.17 | -0.47 | -0.14 |
| 1.0, 6m | -0.11 | -0.08 | -0.14 | -0.49 | -0.10 |
| 1.1, 1m | -0.16 | -0.18 | -0.28 | -0.45 | -0.15 |
| 1.1, 3m | -0.09 | -0.09 | -0.14 | -0.46 | -0.10 |
| 1.1, 6m | -0.10 | -0.08 | -0.13 | -0.48 | -0.09 |

Delta-vega is close to -0.5 in every cell. Stock-only slopes are flatter, between -0.08 and -0.36, so the
flattening is stronger in some cells than in others.

### 9.4 Frequency that minimises the cost-net metric (exploratory, 0.1% costs)

| K/S0, T | BS | HESTON | MV | DV | MIS |
|---|---|---|---|---|---|
| 0.9, 1m | 80 | 80 | 80 | 20 | 80 |
| 0.9, 3m | 80 | 80 | 80 | 40 | 80 |
| 0.9, 6m | 160 | 160 | 160 | 80 | 160 |
| 1.0, 1m | 40 | 40 | 40 | 40 | 40 |
| 1.0, 3m | 80 | 80 | 80 | 80 | 80 |
| 1.0, 6m | 160 | 160 | 160 | 80 | 160 |
| 1.1, 1m | 80 | 80 | 80 | 80 | 80 |
| 1.1, 3m | 80 | 80 | 80 | 160 | 160 |
| 1.1, 6m | 160 | 160 | 80 | 160 | 160 |

The minimum is between 20 and 80 rebalances in many cases. A value of 160 is the edge of the grid, so there
the optimum is 160 or higher and an interior optimum is not established. In the ATM 3-month cell at N = 40,
mean costs are 0.042 of the premium for delta-vega against 0.059 for MV.

![P&L distributions](../results/figures/pnl_histograms.png)

### 9.5 Cost stress test (exploratory, N = 40)
Stock trades cost 0.1%; the cost on option notional is raised from 0.1% to 5%, and final positions are
closed at the same rates. Paths are regenerated with the seed and streams of the main run. A cell counts if
delta-vega has a lower net metric than the best of BS, HESTON and MV (point estimates).

| option cost | positions closed at T | cells where DV is lowest |
|---|---|---|
| 0.1% | no | 8/9 |
| 0.1% | yes | 8/9 |
| 1.0% | yes | 7/9 |
| 2.0% | yes | 6/9 |
| 5.0% | yes | 3/9 |

Option cost at which delta-vega stops beating MV (positions closed at maturity):

| cell | break-even option cost |
|---|---|
| m0.9, T0.0833 | 0.0% |
| m0.9, T0.2500 | 0.9% |
| m0.9, T0.5000 | 1.4% |
| m1.0, T0.0833 | 2.6% |
| m1.0, T0.2500 | 3.3% |
| m1.0, T0.5000 | 3.2% |
| m1.1, T0.0833 | 7.1% |
| m1.1, T0.2500 | 6.7% |
| m1.1, T0.5000 | 5.1% |

![Cost stress](../results/figures/cost_stress.png)

The break-even varies widely: it is between 0.9% and 3.3% in five cells, above 5% in the three cells with
K/S0 = 1.1, and 0% in the (0.9, 1 month) cell, where delta-vega already loses once closing is charged.

### 9.6 Jump world: fit and hedging (exploratory)
**Fit.** Implied-volatility RMSE 0.41 points, largest error 1.11 points: close, not exact.
All 6 starts reached the same objective value. The calibrated parameters differ strongly from the diffusive
part of the market, and the Feller condition fails:

| parameters | v0 | kappa | theta | xi | rho |
|---|---|---|---|---|---|
| calibrated plain Heston | 0.052 | 10.065 | 0.055 | 1.318 | -0.524 |
| diffusive part of the market | 0.040 | 2.000 | 0.040 | 0.300 | -0.700 |

![Calibration fit](../results/figures/calibration_fit.png)

**Hedging** (RMSE/premium, lower is better):

| cell | premium | BS | CAL | CALMV | CALDV | TRUE |
|---|---|---|---|---|---|---|
| K/S0 0.9, T 0.083 | 10.4476 | 0.1271 | 0.1309 | 0.1264 | 0.1001 | 0.1307 |
| K/S0 0.9, T 0.250 | 11.7171 | 0.1711 | 0.1861 | 0.1660 | 0.1025 | 0.1814 |
| K/S0 0.9, T 0.500 | 13.3976 | 0.1857 | 0.2065 | 0.1807 | 0.0936 | 0.2015 |
| K/S0 1.0, T 0.083 | 2.5576 | 0.5840 | 0.6409 | 0.5696 | 0.3185 | 0.6250 |
| K/S0 1.0, T 0.250 | 4.6407 | 0.5091 | 0.5533 | 0.4911 | 0.2737 | 0.5489 |
| K/S0 1.0, T 0.500 | 6.7709 | 0.4287 | 0.4751 | 0.4101 | 0.1874 | 0.4771 |
| K/S0 1.1, T 0.083 | 0.1040 | 5.8343 | 5.6558 | 5.7111 | 5.2917 | 5.7353 |
| K/S0 1.1, T 0.250 | 0.9640 | 1.3794 | 1.4602 | 1.3331 | 0.7543 | 1.5199 |
| K/S0 1.1, T 0.500 | 2.5160 | 0.9459 | 1.0452 | 0.8738 | 0.5455 | 1.0776 |

![Hedging in the jump world](../results/figures/calibration_hedge.png)

Paired bootstrap comparisons, counted over the 9 cells:

| comparison (first vs second) | first better | first worse | interval includes 0 |
|---|---|---|---|
| CAL vs BS | 1/9 | 8/9 | 0/9 |
| TRUE vs BS | 1/9 | 8/9 | 0/9 |
| CAL vs TRUE | 3/9 | 4/9 | 2/9 |
| CALMV vs CAL | 8/9 | 0/9 | 1/9 |
| CALMV vs BS | 7/9 | 0/9 | 2/9 |
| CALDV vs CALMV | 9/9 | 0/9 | 0/9 |
| CALDV vs BS | 9/9 | 0/9 | 0/9 |

The calibrated Heston delta, and also the true Bates delta, did worse than the BS delta in most cells. The
MV correction and, much more, the second option reduced the error. These results hold for one jump
specification, one calibration date, one seed and the variance caveat of section 8.

### 9.7 Why did the wrong-parameter delta win? (exploratory diagnostic for H5)
Conjecture: lowering rho and xi moves the delta towards the MV delta. Initial deltas (t = 0):

| K/S0 (T = 3 months) | BS | HESTON | MIS | MV |
|---|---|---|---|---|
| 0.9 | 0.855 | 0.879 | 0.878 | 0.836 |
| 1.0 | 0.540 | 0.585 | 0.553 | 0.503 |
| 1.1 | 0.162 | 0.188 | 0.193 | 0.134 |

In the ATM case the MIS delta (0.553) lies between the Heston (0.585) and MV (0.503) deltas. For
K/S0 = 1.1 it does not (0.193 against 0.188, MV 0.134). Average distances along 1000 paths and 20
hedge dates, next to the outcome at N = 40:

| cell | mean abs(Heston - MV) | mean abs(MIS - MV) | MIS closer to MV | MIS hedges better |
|---|---|---|---|---|
| 0.9, 0.0833 | 0.0061 | 0.0083 | False | False |
| 0.9, 0.25 | 0.0229 | 0.0223 | True | True |
| 0.9, 0.5 | 0.0354 | 0.0308 | True | True |
| 1.0, 0.0833 | 0.0305 | 0.0229 | True | True |
| 1.0, 0.25 | 0.0468 | 0.0351 | True | True |
| 1.0, 0.5 | 0.0556 | 0.0417 | True | True |
| 1.1, 0.0833 | 0.0065 | 0.0114 | False | False |
| 1.1, 0.25 | 0.0341 | 0.0356 | False | True |
| 1.1, 0.5 | 0.0542 | 0.0484 | True | True |

MIS is closer to MV in 6 of 9 cells, and being closer coincides with hedging better in 8 of 9. The Heston
delta is above MV on average in 9 of 9 cells, and the BS delta is closer to MV than the Heston delta in
7 of 9. This is consistent with the conjecture and does not prove it.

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

| parameter set | BS | HESTON | MV | DV | MIS | MV/HESTON | BS/HESTON |
|---|---|---|---|---|---|---|---|
| base (rho=-0.7), N=20 | 0.237 | 0.260 | 0.224 | 0.128 | 0.243 | 0.863 | 0.913 |
| base (rho=-0.7), N=80 | 0.178 | 0.204 | 0.160 | 0.068 | 0.184 | 0.786 | 0.870 |
| rho-0.3, N=20 | 0.265 | 0.259 | 0.254 | 0.132 | 0.258 | 0.983 | 1.023 |
| rho-0.3, N=80 | 0.207 | 0.200 | 0.194 | 0.068 | 0.199 | 0.970 | 1.033 |
| rho0, N=20 | 0.262 | 0.253 | 0.253 | 0.129 | 0.253 | 1.000 | 1.038 |
| rho0, N=80 | 0.214 | 0.200 | 0.200 | 0.066 | 0.200 | 1.000 | 1.073 |
| xi0.45, N=20 | 0.278 | 0.314 | 0.253 | 0.123 | 0.283 | 0.806 | 0.884 |
| xi0.45, N=80 | 0.223 | 0.264 | 0.199 | 0.067 | 0.231 | 0.753 | 0.846 |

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
Data: Deribit BTC option trades, **empirical**; nothing is mixed with the simulated results.
Sale on the 1st of each month from 2024-12 to 2026-12, three monthly calls (0.9, 1.0, 1.1 of the forward),
hedged daily with the perpetual. Rules and hypotheses were committed before any result
([HYPOTHESES.md](../HYPOTHESES.md), deviations in [DECISIONS.md](../DECISIONS.md)).

**Assumptions and their bias**
- Trades, not quotes. The premium comes from an IV up to 6 h old, assumed unchanged: not an executable price.
- No bid-ask spread anywhere and no option fee, so the seller's P&L level is optimistic.
- The current perpetual fee is applied to the whole period. The inverse perpetual is treated as linear.
- Sale-day parameters and variance are kept until expiry; the basis is assumed to decay linearly.
- Payoff uses the delivery price (an average before 08:00); the hedge closes at the 08:00 price.
- Months without a recent ATM trade are dropped. This depends on liquidity and may not be random.
- Sample limited by data availability. The IV rule was changed after seeing the liquidity of 2026-12-01.

**Fit (6 h).** Heston had a smaller implied-volatility error than one ATM Black-Scholes volatility in
20 of 20 months (median 3.0 against 6.2
volatility points). The fits are often extreme: 13 of 20 touch a parameter bound and
19 violate the Feller condition.

**Hedging error (6 h).** P&L divided by premium.

| Delta | RMSE, net | RMSE, without costs and funding | Mean, net | ES95, net (loss) |
|---|---|---|---|---|
| BS | 0.937 | 0.892 | -0.122 | 2.85 |
| Heston | 0.877 | 0.818 | -0.122 | 2.94 |
| Min-variance | 1.169 | 1.109 | -0.147 | 3.82 |

**Paired RMSE differences, net, with 95% month-bootstrap intervals** (negative: the first is better).

| Comparison | 6 h (main): 20 months, 54 calls | 2 h: 17 months, 43 calls | 24 h: 25 months, 75 calls |
|---|---|---|---|
| Heston - BS | -0.059 [-0.197, +0.188] | +0.102 [-0.047, +0.319] | -0.058 [-0.168, +0.124] |
| Min-variance - BS | +0.232 [-0.137, +0.460] | +0.077 [-0.171, +0.371] | +0.167 [-0.176, +0.370] |
| Min-variance - Heston | +0.292 [-0.087, +0.606] | -0.024 [-0.135, +0.055] | +0.225 [-0.104, +0.485] |

![Fit error by month and paired hedging differences](../results/btc/main_figure.png)

**Reading under the pre-registered rules**
- H1 (Heston fits better): supported in the sample.
- H2 (Heston delta does not beat BS): **inconclusive**. The sign changes with the 2 h window.
- H3 (min-variance beats Heston): **not supported**; the 6 h point estimate goes the other way and the
  interval contains zero.
- H4 (signs stable across windows): not met for Heston - BS nor for Min-variance - Heston.
- No difference is established. This is not evidence that the deltas are equal: power is low.

**Exploratory, added after seeing the results.** The sale of 2026-08-01 carries 57% to
77% of the squared error at 6 h (a large rally against a cheap 1.1 call). Without it:
Heston - BS +0.056 [-0.076, +0.237]; Min-variance - BS +0.041 [-0.163, +0.289]; Min-variance - Heston -0.015 [-0.107, +0.059]. The primary metric is dominated by a few outcomes with small premiums.

To reproduce (public API; Deribit may stop serving the oldest months):

```
python experiments/fetch_btc_history.py
python experiments/run_btc_parallel.py
python experiments/build_report.py
```

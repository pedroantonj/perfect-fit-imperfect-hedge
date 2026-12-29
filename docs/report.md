# Perfect Fit, Imperfect Hedge: Model Misspecification and the Economics of Hedging Error

> Status: complete draft. All numbers come from `results/` (valid re-run, seed 20270115)
> and can be regenerated with the commands in section 12. Everything is on **synthetic**
> Heston data: nothing here is evidence about the S&P 500 or any real market.
> References were checked by web search (see section 11); Andersen's year/volume and some DOIs are not confirmed.

## Abstract
We study how well a seller of a European call hedges it when the true dynamics are
Heston, comparing Black-Scholes delta, Heston delta, minimum-variance delta, delta-vega
and a Heston delta with wrong parameters, over 9 moneyness-maturity cells, six
rebalancing frequencies (5 to 160) and proportional costs. The primary metric (RMSE of
the discounted hedging P&L over the premium, pre-registered) shows that: delta-vega
cuts the error by 28% to 58% relative to the minimum-variance stock hedge (N = 40) and is the only
strategy whose error falls close to the 1/sqrt(N) rate (log-log slope -0.45 to -0.49);
stock-only hedges flatten (slopes -0.08 to -0.36), as expected in an incomplete market;
the pure Heston delta is not the best stock-only hedge when rho = -0.7 (BS delta at the
implied vol and a wrong-parameter Heston delta can beat it), while the minimum-variance
delta always improves on it; and with 0.1% costs the error-minimising frequency is
interior (N = 20 to 160 depending on the cell and strategy). Of five pre-registered hypotheses four
were supported (one of them derived from a pilot run) and one (misspecification hurts) was
not. The N = 40 verdicts were re-checked on new paths (section 6.4: all confirmed).
Deviations from the pre-registration are disclosed in sections 4 and 9. No calibration to market data was performed.

## 1. Introduction
Research question: does a model that reproduces option prices necessarily hedge well?
Here the question is studied in a laboratory where the true model is known, so hedging
errors can be attributed. We do **not** calibrate any model to a surface, so the "perfect
fit" half of the question is only addressed indirectly, through strategies that use
correct, incorrect or partial information about the dynamics (section 6). Contribution:
a reproducible comparison, pre-registered with disclosed deviations and a full test suite,, including the
numerical pitfalls of Fourier pricing in the hedging region near expiry.

## 2. Literature
The pricing models are Black and Scholes (1973) and Merton (1973) for the benchmark and
Heston (1993) for stochastic volatility; the numerical inversion uses Gil-Pelaez (1951) with
the branch-stable characteristic function of Albrecher et al. (2007), and paths are simulated
with Euler full truncation (Andersen's scheme, listed in section 11, is the more accurate
alternative and was not used). El Karoui, Jeanblanc and Shreve (1998) show that hedging
with a wrong volatility leaves a P&L driven by gamma and the difference of variances, a
mechanism related to our misspecification results (their setting has constant true volatility;
ours is stochastic). Bakshi, Cao and Chen (1997) compare the
hedging performance of option models empirically and report that stochastic volatility alone
gave the best hedging among the models they considered; Hull and White (2017) study the
minimum-variance delta; ours is the Heston-specific form of the same idea. Gatheral (2006) is the general reference
for the volatility surface. This section is a short orientation, not a full literature review.

## 3. Framework
Full derivations are in `docs/theory.md`. Summary:
- Black-Scholes: price `C = S e^(-qT) N(d1) - K e^(-rT) N(d2)`. Hedged at N dates with the
  true vol, the local error is `1/2 Gamma S^2 sigma^2 dt (Z^2 - 1)`, mean zero, so the
  hedging-error standard deviation scales as `1/sqrt(N)`.
- Heston: `dS = mu S dt + sqrt(v) S dW1`, `dv = kappa (theta - v) dt + xi sqrt(v) dW2`,
  `corr(dW1, dW2) = rho`. Two risk sources and one traded asset: the market is
  incomplete, so a stock-only hedge has irreducible residual risk.
- Minimum-variance delta: `Delta_MV = dV/dS + (rho xi / S) dV/dv`. With rho = 0 it equals
  the Heston delta exactly.
- Delta-vega: add a second call (same strike, maturity 2T) and solve for stock and option
  holdings that neutralise `dV/dS` and `dV/dv`.

## 4. Data and methodology
- **Data:** none from markets. Simulated paths (Euler, full truncation, 960 steps, 5000
  paths with antithetic variates). Illustrative parameters (not calibrated): v0 = theta =
  0.04, kappa = 2, xi = 0.3, rho = -0.7, r = 0.02, mu = 0.05.
- **Design:** K/S0 in {0.9, 1.0, 1.1}, T in {1, 3, 6} months, N in {5, 10, 20, 40, 80, 160},
  primary N = 40. The seller receives the true Heston price; the hedger observes the
  variance state. BS uses the option's implied vol at t = 0, held fixed. MIS uses
  rho = -0.3, xi = 0.2.
- **Metric (pre-registered):** `RMSE(P&L)/premium`, discounted P&L, no costs. Secondary:
  ES95, results net of 0.1% proportional costs, turnover.
- **Pre-registration:** `docs/preregistration.md`, SHA-256 in `docs/preregistration.sha256`.
  Deviations D1 (first run invalidated) and D2 (quadrature tolerances loosened after a
  failure) are appended there.
- **Numerics and validation:** Fourier inversion (Gil-Pelaez, "Little Trap" form) with
  convergence-controlled Gauss-Legendre quadrature (n vs 2n nodes plus a truncation check;
  errors raised, never returned). Tests: limit to Black-Scholes, put-call parity, finite
  differences of price, Fourier vs Monte Carlo, adaptive quadrature (`scipy` `quad_vec`),
  an analytic benchmark on the hardest state, and the 1/sqrt(N) law in a near-BS world.
  36 tests. Figures use a palette checked by `experiments/validate_palette.py`.

## 5. Scope and future work: calibration
Not part of this work. A calibration experiment would fit Heston to a surface generated by a
*different* model (for example Heston with jumps), then hedge with the calibrated parameters.
That is the experiment that directly tests "perfect fit, imperfect hedge", and it is the main
planned extension. Here the question is addressed only through the wrong-parameter strategy
(section 6) and the robustness sets (section 7).

## 6. Hedging experiments

### 6.1 Primary result (N = 40, no costs)
RMSE of the discounted hedging P&L divided by the initial premium (lower is better).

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

![Relative to BS delta](../results/figures/relative_to_bs.png)

For K/S0 = 1.1 and T = 1 month the premium is 0.066 and the metric exceeds 2: the ratio
is dominated by the tiny premium (a known weakness of the metric for far-OTM options).

**Pre-registered hypotheses:**

| H | Statement | Outcome |
|---|---|---|
| H1 | MV beats the pure Heston delta (N = 40) | Supported, 9/9 cells |
| H2 | BS delta beats the Heston delta (pilot-derived, exploratory) | Supported, 7/9; reverses for (0.9, 1m) and (1.1, 1m) |
| H3 | Stock-only strategies do not reach 1/sqrt(N) (ATM, T = 3m, N = 40 to 160) | Supported: slopes BS -0.14, HESTON -0.11, MV -0.17 (DV -0.47) |
| H4 | DV beats MV; costs erode the advantage | Supported: 9/9 and 7/9 |
| H5 | The wrong-parameter Heston delta is worse than the true one | **Not supported**: significantly worse in 2/9 cells, significantly *better* in 7/9 |

Paired bootstrap differences per cell are in `results/hypotheses.md`.

Status of these verdicts: H1, H3, H4 and H5 were fixed before the confirmatory runs; H2 was derived
from a pilot and is exploratory. The experiment was run twice with the same design and seed (the
first run had a defective pricer), so a fresh-seed replication is reported in 6.4. Uncertainty: the bootstrap relative standard error of each RMSE/premium is
1.2% to 3.7% (5000 paths), so unpaired differences of a few percent should not be read; the
hypothesis tests above use paired differences on common paths, which are much tighter.

### 6.2 Rebalancing frequency (ATM, T = 3 months)
No costs:

| N | BS | HESTON | MV | DV | MIS |
|---|---|---|---|---|---|
| 5 | 0.3799 | 0.3998 | 0.3698 | 0.2222 | 0.3849 |
| 10 | 0.2970 | 0.3164 | 0.2849 | 0.1732 | 0.3012 |
| 20 | 0.2372 | 0.2599 | 0.2244 | 0.1281 | 0.2432 |
| 40 | 0.1997 | 0.2248 | 0.1851 | 0.0940 | 0.2065 |
| 80 | 0.1776 | 0.2041 | 0.1604 | 0.0681 | 0.1841 |
| 160 | 0.1640 | 0.1920 | 0.1459 | 0.0491 | 0.1712 |

Net of 0.1% proportional costs:

| N | BS | HESTON | MV | DV | MIS |
|---|---|---|---|---|---|
| 5 | 0.3842 | 0.4034 | 0.3739 | 0.2253 | 0.3885 |
| 10 | 0.3034 | 0.3217 | 0.2909 | 0.1777 | 0.3064 |
| 20 | 0.2475 | 0.2680 | 0.2337 | 0.1351 | 0.2513 |
| 40 | 0.2163 | 0.2375 | 0.2002 | 0.1068 | 0.2195 |
| 80 | 0.2058 | 0.2257 | 0.1867 | 0.0951 | 0.2066 |
| 160 | 0.2123 | 0.2302 | 0.1928 | 0.1041 | 0.2116 |

![RMSE vs N](../results/figures/rmse_vs_n.png)
![Costs vs N](../results/figures/costs_vs_n.png)

The error of stock-only hedges falls slowly with N (it is not 1/sqrt(N)); delta-vega
falls close to it. Log-log slopes between N = 40 and N = 160, all cells (descriptive;
H3 only pre-registered the ATM 3-month cell):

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

Stock-only slopes are flatter at longer maturities and strikes away from the money; at
1 month they are steeper (down to -0.36), so the "plateau" of H3 is cell-dependent.

### 6.3 Optimal frequency with costs (exploratory)
N in the grid that minimises the cost-net RMSE/premium (0.1% costs). A value of 160 is
the edge of the grid: the optimum there is 160 or higher.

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

![P&L distributions](../results/figures/pnl_histograms.png)

### 6.4 Replication with a fresh seed (N = 40)
The N = 40 experiment was repeated on new paths: seed 20270116 (original 20270115), 3000 paths per
cell instead of 5000 (a time budget, deviation D4 in the pre-registration), everything else and the
decision rules unchanged. H3 needs N = 160 and was not replicated.

| H | Original (cells holding) | Replication | Required | Replication verdict | vs original |
|---|---|---|---|---|---|
| H1 | 9/9 | 9/9 | 8/9 | supported | same verdict |
| H2 | 7/9 | 7/9 | 6/9 | supported | same verdict |
| H4a | 9/9 | 9/9 | 8/9 | supported | same verdict |
| H4b | 7/9 | 8/9 | 6/9 | supported | same verdict |
| H5 | 2/9 | 2/9 | 8/9 | not supported | same verdict |

All five verdicts that can be checked at N = 40 are unchanged. Per-cell paired differences are in `results/replication/hypotheses.md`.

## 7. Robustness (ATM, T = 3 months, no costs, descriptive)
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

With rho = 0 the MV and Heston deltas coincide (ratio 1.000), as the formula implies;
this checks the code but is not an empirical finding. The advantage of BS over Heston
delta in H2 depends on rho: BS wins for rho = -0.7, it is roughly tied at -0.3 and loses
at 0.

## 8. Discussion
These are interpretations of the results above, not additional tests.
1. **The pure Heston delta is not the best stock-only hedge.** With rho < 0 the spot and
   variance move together, so a hedge that treats variance as fixed misses part of the
   delta of the option. The `rho xi / S dV/dv` correction (MV) removes this and always
   helped; BS delta at the implied vol absorbs part of it implicitly (H1, H2).
2. **A wrong-parameter Heston delta can beat the right one (H5 failed).** Plausibly
   because shrinking rho and xi moves the delta towards the minimum-variance one, but
   this explanation was not tested.
3. **Incompleteness.** Hedging more often reduces the error of a stock-only hedge only slowly (H3,
   section 6.2); a second instrument (delta-vega) brings the error close to the 1/sqrt(N) rate.
4. **Costs create an interior optimum**, between N = 20 and 160 for 0.1% costs. At N = 40
   (ATM, T = 3m) DV pays less in total costs than the stock-only hedges (0.043 vs 0.059 of
   the premium) because its stock position is smaller, even though it also trades a second
   option; costs still erode its relative advantage slightly (H4b).
5. "Perfect fit" is not tested here: we saw that using the correct model delta is not the best
   stock-only hedge, but we did not calibrate any model to prices, so we cannot say whether a
   model that fits market prices hedges worse.

## 9. Limitations
- Synthetic data, one main parameter set (plus three robustness sets), no calibration,
  no market data.
- The hedger observes the variance exactly; real variance is latent.
- Premium is the true price for all strategies; BS uses a fixed vol; the delta-vega
  option is closed at its true-model value.
- Euler full truncation has discretisation bias; step-size convergence was not studied.
- The primary metric is unstable for far-OTM short options (K/S0 = 1.1, T = 1 month).
- Quadrature tolerances were loosened after a failure (D2). The first, invalid run was
  seen before it was diagnosed (D1); the fresh-seed replication (6.4) is the independent check.
- No multiplicity correction; decision rules are cell counts and descriptive.
- Optimal-frequency results at the grid edge (N = 160) are censored.
- One simulation seed per cell (5000 paths, antithetic): seed-to-seed variability was not
  measured, and the path bootstrap ignores the antithetic pairing (it is conservative if the
  pairs are negatively correlated).

## 10. Conclusions
Within this synthetic Heston world with rho = -0.7: (i) knowing the model is not enough to
hedge best with the stock alone: the variance-aware correction matters; (ii) a second
instrument is worth a lot: delta-vega at N = 40 beats the best stock-only hedge at N = 160 in 7 of
9 cells (not in the two 1-month cells at K/S0 = 0.9 and 1.1), although at N = 5 it does not; (iii) transaction
costs make an intermediate frequency optimal. Whether these patterns survive calibration
to real surfaces, latent variance or jumps is open.

## 11. References
Bibliographic details checked by web search on 2026-12-29. A DOI is given only where a
source listed it; "not located" means none appeared in the results, not that none exists.

- Albrecher, H., Mayer, P., Schoutens, W. and Tistaert, J. (2007). The little Heston trap.
  *Wilmott Magazine*, 2007(1), 83-92. No DOI located;
  [working copy](https://www.ma.imperial.ac.uk/~ajacquie/IC_Num_Methods/IC_Num_Methods_Docs/Literature/HestonTrap.pdf).
- Andersen, L. Simple and efficient simulation of the Heston stochastic volatility model.
  *Journal of Computational Finance*. Year and volume NOT confirmed; no DOI located;
  [Risk.net record](https://www.risk.net/journal-of-computational-finance/2160370/simple-and-efficient-simulation-of-the-heston-stochastic-volatility-model).
  (An earlier working paper circulated as "Efficient simulation of the Heston stochastic volatility model", 2006.)
- Bakshi, G., Cao, C. and Chen, Z. (1997). Empirical performance of alternative option pricing
  models. *Journal of Finance*, 52(5), 2003-2049. DOI 10.1111/j.1540-6261.1997.tb02749.x
  (as listed by one bibliographic database; not resolved here);
  [EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:52:y:1997:i:5:p:2003-49).
- Black, F. and Scholes, M. (1973). The pricing of options and corporate liabilities.
  *Journal of Political Economy*, 81(3), 637-654. [doi:10.1086/260062](https://doi.org/10.1086/260062).
- El Karoui, N., Jeanblanc, M. and Shreve, S. E. (1998). Robustness of the Black and Scholes
  formula. *Mathematical Finance*, 8(2), 93-126.
  [doi:10.1111/1467-9965.00047](https://doi.org/10.1111/1467-9965.00047).
- Gatheral, J. (2006). *The Volatility Surface: A Practitioner's Guide*. Wiley.
  ISBN 978-0-471-79251-2.
- Gil-Pelaez, J. (1951). Note on the inversion theorem. *Biometrika*, 38(3-4), 481-482.
  [doi:10.1093/biomet/38.3-4.481](https://doi.org/10.1093/biomet/38.3-4.481).
- Heston, S. L. (1993). A closed-form solution for options with stochastic volatility with
  applications to bond and currency options. *Review of Financial Studies*, 6(2), 327-343.
  [doi:10.1093/rfs/6.2.327](https://doi.org/10.1093/rfs/6.2.327).
- Hull, J. and White, A. (2017). Optimal delta hedging for options. *Journal of Banking &
  Finance*, 82, 180-190. No DOI located;
  [EconPapers](https://econpapers.repec.org/RePEc:eee:jbfina:v:82:y:2017:i:c:p:180-190).
- Merton, R. C. (1973). Theory of rational option pricing. *Bell Journal of Economics and
  Management Science*, 4(1), 141-183. No DOI located;
  [JSTOR](https://www.jstor.org/stable/3003143).

## 12. Reproducibility
```
pip install -e ".[dev]" && pytest
python experiments/run_main.py --workers 4     # about 2-3 h, resumable
python experiments/analyze_main.py
python experiments/make_figures.py
python experiments/build_report.py
```
Raw per-path results are written to `results/raw/` (git-ignored, reproducible from the seed).

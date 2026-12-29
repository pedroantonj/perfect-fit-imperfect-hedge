# Perfect Fit, Imperfect Hedge: Model Misspecification and the Economics of Hedging Error

> DRAFT SKELETON. Numbers marked (final) come from `results/` produced by the
> valid re-run; everything marked TODO is not written or not yet computed.
> All results are on **synthetic** Heston data and are not evidence about the S&P 500.

## Abstract
TODO (write last). Must state: synthetic setting, what was implemented (Black-Scholes,
Heston, delta / minimum-variance / delta-vega hedging, proportional costs), the
pre-registered hypotheses and which were supported, and the main limitation (no market
data, no calibration experiment).

## 1. Introduction
Research question: does a model that reproduces option prices well necessarily hedge
well? TODO: motivation (model risk, hedging error, incompleteness), contribution
(controlled experiment where the true model is known), and scope. Be explicit that the
"perfect fit" half of the title is NOT tested here with calibration to a surface (see
Limitations); the experiment compares hedging strategies when the data-generating model
is known, including a misspecified-parameter strategy.

## 2. Literature review
TODO. Candidate references (ALL UNVERIFIED, verify with DOI/link before citing):
Black & Scholes (1973); Merton (1973); Heston (1993); Albrecher, Mayer, Schoutens,
Tistaert (2007); Andersen (2008); El Karoui, Jeanblanc-Picque, Shreve (1998);
Bakshi, Cao, Chen (1997); Hull & White (2017); Gatheral (2006); Gil-Pelaez (1951).

## 3. Mathematical framework
See `docs/theory.md` (sections 1-8). TODO: condense: GBM and Black-Scholes PDE; discrete
hedging error `1/2 Gamma S^2 sigma^2 dt (Z^2 - 1)` and the `1/sqrt(N)` law; Heston dynamics,
Feller condition, incompleteness; Fourier pricing (Gil-Pelaez, Little Trap form);
minimum-variance delta `Delta + (rho xi / S) dV/dv`; delta-vega.

## 4. Data and methodology
- **Data:** none from markets. Simulated Heston paths (Euler, full truncation, 960 steps,
  5000 paths with antithetic variates, seed 20270115). Parameters are illustrative,
  not calibrated: v0 = theta = 0.04, kappa = 2, xi = 0.3, rho = -0.7, r = 0.02, mu = 0.05.
- **Design:** 9 cells (K/S0 in 0.9, 1.0, 1.1; T = 1, 3, 6 months), N in
  {5, 10, 20, 40, 80, 160} rebalances; primary N = 40. Strategies: BS (delta at the
  implied vol of the option, fixed), HESTON (true parameters), MV (minimum variance),
  DV (delta-vega with a second call of maturity 2T), MIS (Heston delta with rho = -0.3,
  xi = 0.2).
- **Metric (pre-registered):** RMSE of the discounted hedging P&L over the initial premium,
  without costs; secondary: ES95, results with 0.1% proportional costs, turnover.
- **Pre-registration:** `docs/preregistration.md` (hash in `docs/preregistration.sha256`),
  written before the confirmatory runs. Deviations D1 (first run invalidated by a
  quadrature defect) and D2 (quadrature tolerances loosened after a failure) are logged
  there and must be summarised in the paper.
- **Numerics:** Heston prices and Greeks by Fourier inversion with convergence-controlled
  Gauss-Legendre quadrature (n vs 2n nodes plus a truncation check; errors raised, never
  returned), validated against `scipy.integrate.quad_vec`, a Black-Scholes limit,
  put-call parity, finite differences and Monte Carlo. 36 unit tests.

## 5. Calibration results
NOT IMPLEMENTED. Calibration of Heston to a surface (price vs implied-vol objective,
multi-start, parameter stability) was a planned extension and is not part of this work.
TODO: decide whether to drop this section or state it as future work.

## 6. Hedging experiments (final, N = 40, no costs)
RMSE of the discounted hedging P&L divided by the initial premium. Lower is better.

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

Paired bootstrap differences per cell are in `results/hypotheses.md`.

**Pre-registered hypotheses (N = 40 unless stated):**

| H | Statement | Outcome |
|---|---|---|
| H1 | MV beats the pure Heston delta | Supported, 9/9 cells |
| H2 | BS delta beats the Heston delta (pilot-derived, exploratory) | Supported, 7/9; reverses for K/S0 = 1.1, T = 1 month and for K/S0 = 0.9, T = 1 month |
| H3 | Stock-only strategies do not reach the 1/sqrt(N) rate (ATM, T = 3 months, N = 40 to 160) | Supported: slopes BS -0.14, HESTON -0.11, MV -0.17 (DV -0.47, MIS -0.14) |
| H4 | DV beats MV; costs reduce the advantage | Supported: 9/9 and 7/9 |
| H5 | The misspecified Heston delta is worse than the true one | **Not supported**, 2/9: it was better in 7/9 cells |

TODO: figures (RMSE vs N with the -1/2 reference slope; hedging-error distributions;
costs vs frequency; turnover), the secondary metrics, and the N = 5..160 grid
(running when this skeleton was written).

## 7. Robustness
TODO (descriptive only): rho = 0, rho = -0.3, (kappa = 3, xi = 0.45) at ATM, T = 3 months,
N in {20, 80}. Pre-registered prediction: with rho = 0 the gap between MV and HESTON vanishes.

## 8. Discussion
TODO. Points to develop, each with the caveat that it is an interpretation:
1. The pure Heston delta is not variance-minimising when rho < 0; BS delta at the
   implied vol and the misspecified-parameter delta can beat it (H2, H5). Explain via
   the `rho xi / S * dV/dv` term.
2. Rebalancing more often does not remove the error of stock-only hedges (H3):
   incompleteness. Delta-vega is the only strategy near the 1/sqrt(N) rate.
3. The primary metric is unstable for far OTM short options (K/S0 = 1.1, T = 1 month:
   premium 0.066, RMSE about 2 premiums); results there are dominated by the ratio.

## 9. Limitations (must stay in the paper)
- Synthetic data, one parameter set (plus three robustness sets), no calibration and no
  market data: nothing here is evidence about real markets.
- The hedger observes the variance state exactly; in practice it is latent.
- Premium received is the true model price for all strategies; the BS hedger uses a fixed
  vol; delta-vega closes the second option at its true-model value.
- Euler full truncation has discretisation bias; step-size convergence was not studied.
- Quadrature tolerances were loosened after seeing a failure (D2); the first, invalid run
  was seen before it was diagnosed (D1), so the confirmatory verdicts are not independent
  of it.
- No multiplicity correction; cell-count decision rules are descriptive.

## 10. Conclusions
TODO (write last, only from supported results).

## 11. References
All UNVERIFIED until checked (see section 2).

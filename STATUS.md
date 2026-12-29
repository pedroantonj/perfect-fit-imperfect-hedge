# Status

## Phase
3 - Mathematical implementation: done, awaiting approval for Phase 4.

## Decisions
- One flagship project: model misspecification and hedging error on SPX options.
- Start with Black-Scholes, then Heston. Extensions only after the core works.
- Core on SYNTHETIC Heston data (always labelled). Real SPX data only as an
  optional extension, never presented as S&P 500 evidence.
  SVI/local vol/barriers out of scope.
- Primary metric: RMSE of discounted hedging error / initial premium, no costs.
  Secondary: ES95, results with costs, turnover. Restrict moneyness
  K/S0 in [0.9, 1.1] (to be pre-registered together with H1-H3).


## Plan (17 days)
Dec 29-Jan 1 theory + BS | Jan 2-5 Heston pricer | Jan 6-8 simulation + hedging
| Jan 9-12 costs, min-variance, delta-vega, robustness | Jan 13-15 report.

## Done
- git init, venv in `.venv`, `pytest` passes (2 tests).
- `black_scholes.price` written by Claude at the user's explicit request
  (exception to the "user writes core math" rule).
- docs/theory.md written. The user will read it and explain it in own words.

- Phase 2: `utils/{config,log,seeding}.py`, `configs/default.toml` (illustrative
  Heston params, Feller satisfied), README with scope note. (AI-use note removed from README at user's request; user declares it in the applications.)
  7 tests pass. Rule change: no quizzing during work; 1-on-1 check at the end.

- Phase 3 (all written by Claude at user's request; 25 tests pass):
  `models/black_scholes.py` (+delta, gamma, vega, implied_vol),
  `models/heston.py` (Fourier pricer, delta, dV/dv; Gauss-Legendre with
  maturity-adaptive limit, converged to 1e-8), `models/heston_sim.py`
  (Euler full truncation, antithetic), `hedging/delta_hedge.py` (BS delta,
  Heston delta, min-variance, delta-vega, proportional costs, dividends),
  `evaluation/metrics.py` (RMSE/premium, ES95, bootstrap CI).
- Validated: Heston -> BS limit (rho=0), parity, strike monotonicity, delta and
  dV/dv vs finite differences, Fourier vs Monte Carlo, 1/sqrt(N) error slope in
  a near-BS world (end-to-end pipeline test), costs, metrics. A real ES bug
  (float rounding in the tail count) was found and fixed by a test.
- EXPLORATORY ONLY (1 seed, 1 parameter set, rho=-0.7, N=40, T=0.25): pure
  Heston delta had HIGHER hedging std (0.93) than BS delta at vol 0.2 (0.82);
  min-variance delta lowest (0.76). This contradicts the naive H1. Do not
  report as a result; test it properly in Phase 4 and pre-register H1 with
  this in mind (BS-delta-at-implied-vol absorbs part of the skew).
- Modelling choices to document: premium received = true Heston price for all
  strategies; hedger observes the variance state v; BS hedger uses a fixed
  vol; delta-vega uses a second call (same strike, maturity 2T) priced by the
  true model at close-out; drift mu is a price drift (r - q under Q).

## Next steps
1. Approve Phase 4 (data and experiments): write and freeze the pre-registration
   (H1-H3, primary metric, ranges, N grid, seeds) in docs/preregistration.md
   BEFORE running, then run experiments/ with config files and save results.

## Open questions
- AI-use policy of the target programmes (user: not a priority).
- Verify references (all UNVERIFIED so far).

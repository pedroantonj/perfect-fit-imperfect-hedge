# Status

## Phase
6 - Publication: all 60 tasks done, report drafted with verified references, figures made. Pending: final skeptical read, 1-on-1 with the user, publish.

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

- !! FIRST EXPERIMENT RUN IS INVALID (2026-12-29). The Heston Fourier pricer used a
  fixed 64-node rule that fails on states far from the strike with short
  maturity (delta errors up to 0.2, dV/dv errors in the hundreds). Results moved
  to docs/D1_invalid_first_run.md (with README). The hypothesis verdicts produced from it
  (e.g. "H1-H4 supported", DV net RMSE 14.8) must NOT be used. The cause was found
  from an implausible DV-with-costs figure, not from the verdicts.
- Pricer fix DONE and tested (36 tests pass): convergence-controlled quadrature
  (n vs 2n nodes + truncation tail check on [U, 2U]); raises QuadratureError instead
  of returning unconverged values (ceiling 131072 nodes, built once, cached in
  ~/.cache/pfih); nodes via scipy.special.roots_legendre (numpy leggauss was O(n^3)).
  Tolerances: price 1e-5, delta 1e-5, dV/dv 1e-6 (derived from effect on the primary
  metric; loosened from 1e-8 AFTER seeing floating-point noise at an extreme state,
  disclosed as D2 in docs/preregistration.md). Original failure reproduced exactly
  (old 2048-node cap: price 3e-2, delta 1.1e-3, dV/dv 5e2 at k=159, v=0, S=118.04,
  K=90, tau=T/160) and kept as a regression test with an analytical benchmark.
  Truncation (cutoff 12 gave dV/dv error 2e-4 that n-refinement cannot see) is
  controlled by the tail test; independent check with scipy quad_vec on 6 hard states.
- Runner split per (cell, N) with failures logged; analysis merges files per cell.
- Measured cost (single core, N=20, all strategies, final code): 102-147 s per task
  (m=0.9/T=1m: 102 s; ATM/3m: 137 s; m=1.1/6m: 147 s, with 3 jobs + tests in parallel).
  Projection for the full re-run: ~3135 hedging dates x ~5-7 s / 8 cores = 40-55 min.
- RE-RUN (valid pricer) started 2026-12-29 14:56. Throughput is memory-bound: 8
  processes are no faster than ~4 (my 40-55 min estimate was wrong; the full run is
  ~80 min). Restarted with 4 workers at 15:10, ATM T=3m N=160 first (needed for H3).
- N=40 (primary N) DONE for all 9 cells, no QuadratureError; max nodes per task
  1024-8192, U widened at most x2. Verdicts (RMSE/premium, no costs; synthetic data;
  descriptive): H1 SUPPORTED 9/9 (MV beats pure Heston delta); H2 SUPPORTED 7/9 (BS
  delta beats Heston delta; pilot-derived, exploratory); H4a SUPPORTED 9/9 (delta-vega
  beats MV); H4b SUPPORTED 7/9; H5 NOT SUPPORTED 2/9: the misspecified Heston delta
  (rho=-0.3, xi=0.2) hedged BETTER than the true-parameter Heston delta in 7/9 cells
  (pre-registered prediction failed; consistent with the pure delta not minimising
  variance when rho<0). H3 SUPPORTED (ATM, T=3m, N=40->160, log-log slope of RMSE/
  premium: BS -0.14, HESTON -0.11, MV -0.17, all > -0.25; for reference DV -0.47 and
  MIS -0.14; pure 1/sqrt(N) would be -0.50). Delta-vega, which hedges the variance
  risk, is the only strategy close to the 1/sqrt(N) rate, as incompleteness predicts.
  All five pre-registered hypotheses are now evaluated (H1,H2,H3,H4a,H4b supported;
  H5 not supported).
- Caveat: the first (invalid) run's verdicts had been seen before the defect was
  diagnosed; the valid run reproduces them almost exactly except DV with costs
  (14.8 -> 0.13), so the defect mainly corrupted tails and DV-with-costs. Disclosed
  in D1; the verdicts above are therefore not independent of the first run.
- ALL 60 experiment tasks done (54 main + 6 robustness), 0 quadrature failures; 36 tests pass.
- Extra findings (exploratory, in the report): stock-only log-log slopes N=40->160 are
  -0.08..-0.36 depending on cell (flatter for long maturities), DV -0.45..-0.49; with 0.1% costs
  the best N is interior (20-160; 160 is the grid edge); the Heston-vs-BS ordering in H2 depends
  on rho (BS/HESTON = 0.91, 1.02, 1.04 for rho = -0.7, -0.3, 0 at N=20); with rho=0, MV == HESTON
  exactly (identity, not a finding).
- Figures: results/figures/*.png (experiments/make_figures.py). Palette checked with
  experiments/validate_palette.py (Python port of the skill's JS validator; the 4-colour dot plot
  failed the normal-vision floor, so it was replaced by small multiples).
- References verified by web search on 2026-12-29 (DOIs/links in docs/report.md section 11). Andersen's
  title was wrong in my first list (journal title is 'Simple and efficient simulation...'); his year/volume
  and some DOIs (Merton, Albrecher, Hull-White) were not located: do not add them without checking.
- DONE 2026-12-29: skeptical re-read (fixed: false conclusion (ii), H5 wording, MC uncertainty, stale
  note, independence framing); calibration section now 'scope and future work'; invalid run removed (D3).
- TODO: optional fresh-seed replication of N=40 to make the verdicts independent; publish; 1-on-1.
- Committed as P (noreply email): code, tests, pre-registration D1/D2. Report and figures: commit below.


## Next steps
1. Re-run the experiment (python experiments/run_main.py; then experiments/analyze_main.py). Original plan: write and freeze the pre-registration
   (H1-H3, primary metric, ranges, N grid, seeds) in docs/preregistration.md
   BEFORE running, then run experiments/ with config files and save results.

## Open questions
- AI-use policy of the target programmes (user: not a priority).
- Verify references (all UNVERIFIED so far).

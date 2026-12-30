# Decisions

## 2026-12-30: BTC extension, source of each strike's IV and maximum trade age

- Previous rule: IV from the call's last trade before 08:00 UTC, at most 2 h old; sensitivity 30 min and 6 h.
- New rule: IV from the last trade of the OTM option at that strike (put if K < F, call if K >= F),
  at most 6 h old. The premium is the Black-76 call price with that IV. Sensitivity 2 h and 24 h.
  Heston is calibrated on OTM options traded within 6 h.
- When: changed after seeing the liquidity of 2026-12-01 (under the previous rule only 1 of 3 calls
  qualified) and before any hedging result.

## 2026-12-30: BTC extension, daily forward and hedge instrument

- Rule: forward on day t = perpetual at 08:00 + sale-day basis (F0 - perpetual), decaying linearly
  to zero at expiry. Delta with respect to that forward, r = 0. The hedge is held in the perpetual
  and pays or receives its funding. Payoff uses the delivery price.
- Reason: the sale-day future is the only forward priced into the premium, the decay uses no
  information after the sale, and the perpetual exists on every hedge date.
- When: decided before any hedging result.

## 2026-12-30: BTC extension, sample

- Planned: the 1st of each month from 2020. Used: 2024-12 to 2026-12 (25 sale dates).
- Reason: data availability. Deribit's public trade endpoints returned nothing for the dates tried
  before 2024-12-01. A rolling retention window is suspected but not verified.
- When: decided before any hedging result.

## 2026-12-30: BTC extension, Part B execution

- No rule, parameter or code of the frozen pipeline changed.
- The serial run was stopped part way through the 24 h window and restarted with
  `experiments/run_btc_parallel.py` (one process per window and month). The 6 h and 2 h calibration
  and case files were byte-identical to the serial ones.
- Added after seeing the results (exploratory, not pre-registered): share of squared error by month
  and paired differences without the largest month (2026-08).

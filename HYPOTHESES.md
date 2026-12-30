# BTC extension: hypotheses, metrics and decision rules

Written before any real hedging result. Changes after this commit go to DECISIONS.md as deviations.
Already seen when writing: option liquidity of 2026-12-01 (see DECISIONS.md), data availability.

## Question

Does the model that fits option prices best also hedge best?

## Hypotheses

- H1 (fit): Heston has a smaller implied-volatility error than a single ATM Black-Scholes
  volatility on the calibration options of each month.
- H2 (hedge, main): the Heston delta does not improve on the Black-Scholes delta, despite H1.
- H3: the Heston minimum-variance delta has a lower hedging error than the Heston delta.
- H4: H2 and H3 keep their sign with maximum trade ages of 2 h and 24 h.

## Metrics

- Fit: per month, RMSE of (model price - market price) / market vega, for Heston and for the
  Black-Scholes ATM volatility, on the same OTM options.
- Hedge, primary: RMSE of (seller P&L / premium), pooled over cases, net of funding and costs.
- Secondary: the same without funding and costs; mean, standard deviation and 95% expected
  shortfall of P&L / premium (the mean of the worst 5%, reported as a positive loss); funding and costs reported separately.
- Differences: paired on the same cases, 95% percentile interval from 10,000 bootstrap draws
  resampling months (seed 12345).

- The sensitivity windows (2 h, 24 h) apply to premiums, the Black-Scholes volatility and the
  calibration options alike, so the set of months and cases differs between windows.

## Decision rules

- "A hedges better than B" only if the interval of RMSE(A) - RMSE(B), net, excludes zero.
- Otherwise the result is "inconclusive". This is not evidence of no difference.
- H2 cannot be confirmed by an interval containing zero: report the point estimate and interval.
- H3 and the secondary metrics are not corrected for multiple comparisons.

## Power

Power is low: at most 25 months and 75 calls, and the three strikes of a month share one price
path. Differences are reported with their intervals.

## Fixed rules

- Data: Deribit public API, BTC option trades in the 24 h before 08:00 UTC on the 1st, 2024-12 to
  2026-12. Sale at 08:00; calls on the monthly expiry (last Friday of the month).
- Forward F: price at 08:00 of the future with the same expiry (its last trade); without one,
  interpolated in time between the index and the next future, and flagged.
- Strikes: the listed ones closest to 0.9 F, F and 1.1 F.
- IV per strike: last trade before 08:00 of the OTM option (put if K < F, call if K >= F), at most
  6 h old. Premium: Black-76 call price with that IV, in USD.
- Calibration options: OTM contracts traded within 6 h, last IV per contract.
- Month excluded for all strategies if the ATM option has no trade in the window or there are
  fewer than 5 calibration options. A case is excluded if its strike has no recent OTM trade.
- Calibration: v0 [0.01, 4], kappa [0.1, 20], theta [0.01, 4], xi [0.05, 10], rho [-0.99, 0.99];
  5 starts, seed 12345; vega floored at 1% of the ATM vega. Fits at a bound or violating Feller
  are kept and reported.
- Black-Scholes delta: the sale-day OTM volatility of the listed strike nearest the forward.
- Hedge: daily at 08:00, parameters and variance fixed at the sale day, ACT/365.
- Costs: 0.035% (current Deribit taker fee) of traded notional on the perpetual, including the close-out. The current fee is
  applied to the whole period (historical fees are not reconstructed). No spread on the perpetual.
  The option is sold with no spread or fee: this affects the P&L level, not the P&L difference
  between deltas on a case. RMSE differences can shift slightly if mean errors differ.

## Excluded months (known before any hedging result)

- With the 6 h rule, 5 of 25 sale dates drop out because the ATM option had no recent enough trade:
  2024-12-01, 2026-03-01, 2026-09-01, 2026-10-01 and 2026-11-01. The 6 h rule is kept.
- The exclusion depends on liquidity, so it may not be random: results may not carry over to
  less liquid months.
- The 24 h sensitivity is reported next to the main result.

## Limitations

- Trades, not quotes: no bid, ask or mid. IV is assumed stable from the last trade to 08:00.
- The perpetual is treated as linear (approximation); Deribit's contract is inverse.
- The delivery price is a 30-minute average before 08:00; the hedge closes at the 08:00 price.
- No delta-vega strategy.

# BTC extension: empirical results

## Maximum trade age 6 h

Excluded months: 2024-12-01 (no recent ATM trade), 2026-03-01 (no recent ATM trade), 2026-09-01 (no recent ATM trade), 2026-10-01 (no recent ATM trade), 2026-11-01 (no recent ATM trade)

| months_total | cases_used | cases_excluded_by_rule | cases_interpolated |
|---|---|---|---|
| 25 | 54 | 11 | 0 |

| months | heston_better | median_rmse_iv_heston | median_rmse_iv_bs | at_bound | feller_violated |
|---|---|---|---|---|---|
| 20 | 20 | 0.0300 | 0.0618 | 13 | 19 |

| pnl | strategy | cases | rmse | mean | std | es95 |
|---|---|---|---|---|---|---|
| net | bs | 54 | 0.9366 | -0.1216 | 0.9373 | 2.8459 |
| net | heston | 54 | 0.8774 | -0.1222 | 0.8770 | 2.9415 |
| net | minvar | 54 | 1.1690 | -0.1474 | 1.1705 | 3.8223 |
| gross | bs | 54 | 0.8923 | -0.0471 | 0.8994 | 2.5405 |
| gross | heston | 54 | 0.8185 | -0.0478 | 0.8248 | 2.5534 |
| gross | minvar | 54 | 1.1085 | -0.0779 | 1.1162 | 3.5165 |

| strategy | item | mean | std | min | max |
|---|---|---|---|---|---|
| bs | funding | 0.0502 | 0.0823 | -0.0117 | 0.4353 |
| bs | costs | 0.0243 | 0.0265 | 0.0054 | 0.1472 |
| heston | funding | 0.0496 | 0.0816 | -0.0126 | 0.4387 |
| heston | costs | 0.0248 | 0.0281 | 0.0054 | 0.1440 |
| minvar | funding | 0.0463 | 0.0764 | -0.0126 | 0.4082 |
| minvar | costs | 0.0233 | 0.0270 | 0.0033 | 0.1430 |

| pnl | a | b | diff | low | high | verdict |
|---|---|---|---|---|---|---|
| net | heston | bs | -0.0592 | -0.1971 | 0.1882 | inconclusive |
| net | minvar | bs | 0.2324 | -0.1371 | 0.4600 | inconclusive |
| net | minvar | heston | 0.2916 | -0.0873 | 0.6060 | inconclusive |
| gross | heston | bs | -0.0738 | -0.1941 | 0.1350 |  |
| gross | minvar | bs | 0.2162 | -0.1403 | 0.4509 |  |
| gross | minvar | heston | 0.2900 | -0.0863 | 0.6083 |  |

## Maximum trade age 2 h

Excluded months: 2024-12-01 (no recent ATM trade), 2025-01-01 (no recent ATM trade), 2026-01-01 (no recent ATM trade), 2026-03-01 (no recent ATM trade), 2026-08-01 (no recent ATM trade), 2026-09-01 (no recent ATM trade), 2026-10-01 (no recent ATM trade), 2026-11-01 (no recent ATM trade)

| months_total | cases_used | cases_excluded_by_rule | cases_interpolated |
|---|---|---|---|
| 25 | 43 | 27 | 0 |

| months | heston_better | median_rmse_iv_heston | median_rmse_iv_bs | at_bound | feller_violated |
|---|---|---|---|---|---|
| 17 | 17 | 0.0321 | 0.0615 | 13 | 16 |

| pnl | strategy | cases | rmse | mean | std | es95 |
|---|---|---|---|---|---|---|
| net | bs | 43 | 0.5252 | -0.0533 | 0.5287 | 1.2408 |
| net | heston | 43 | 0.6269 | -0.0752 | 0.6297 | 1.7095 |
| net | minvar | 43 | 0.6024 | -0.0364 | 0.6085 | 1.6411 |
| gross | bs | 43 | 0.5012 | 0.0097 | 0.5071 | 0.9718 |
| gross | heston | 43 | 0.5739 | -0.0120 | 0.5806 | 1.4352 |
| gross | minvar | 43 | 0.5418 | 0.0216 | 0.5478 | 1.3905 |

| strategy | item | mean | std | min | max |
|---|---|---|---|---|---|
| bs | funding | 0.0412 | 0.0792 | -0.0117 | 0.4353 |
| bs | costs | 0.0219 | 0.0215 | 0.0054 | 0.1224 |
| heston | funding | 0.0407 | 0.0792 | -0.0126 | 0.4389 |
| heston | costs | 0.0225 | 0.0245 | 0.0054 | 0.1465 |
| minvar | funding | 0.0372 | 0.0733 | -0.0126 | 0.4086 |
| minvar | costs | 0.0208 | 0.0236 | 0.0044 | 0.1455 |

| pnl | a | b | diff | low | high | verdict |
|---|---|---|---|---|---|---|
| net | heston | bs | 0.1017 | -0.0472 | 0.3188 | inconclusive |
| net | minvar | bs | 0.0772 | -0.1710 | 0.3707 | inconclusive |
| net | minvar | heston | -0.0244 | -0.1349 | 0.0547 | inconclusive |
| gross | heston | bs | 0.0727 | -0.0451 | 0.2649 |  |
| gross | minvar | bs | 0.0406 | -0.1675 | 0.3121 |  |
| gross | minvar | heston | -0.0321 | -0.1346 | 0.0515 |  |

## Maximum trade age 24 h

Excluded months: none

| months_total | cases_used | cases_excluded_by_rule | cases_interpolated |
|---|---|---|---|
| 25 | 75 | 0 | 0 |

| months | heston_better | median_rmse_iv_heston | median_rmse_iv_bs | at_bound | feller_violated |
|---|---|---|---|---|---|
| 25 | 25 | 0.0302 | 0.0636 | 14 | 24 |

| pnl | strategy | cases | rmse | mean | std | es95 |
|---|---|---|---|---|---|---|
| net | bs | 75 | 0.8328 | -0.0469 | 0.8371 | 2.3609 |
| net | heston | 75 | 0.7748 | -0.0582 | 0.7778 | 2.5090 |
| net | minvar | 75 | 1.0003 | -0.0763 | 1.0041 | 3.1165 |
| gross | bs | 75 | 0.8079 | 0.0264 | 0.8129 | 2.0843 |
| gross | heston | 75 | 0.7361 | 0.0150 | 0.7409 | 2.2114 |
| gross | minvar | 75 | 0.9528 | -0.0084 | 0.9592 | 2.8430 |

| strategy | item | mean | std | min | max |
|---|---|---|---|---|---|
| bs | funding | 0.0494 | 0.0727 | -0.0117 | 0.4353 |
| bs | costs | 0.0238 | 0.0249 | 0.0054 | 0.1472 |
| heston | funding | 0.0488 | 0.0725 | -0.0126 | 0.4398 |
| heston | costs | 0.0244 | 0.0269 | 0.0054 | 0.1451 |
| minvar | funding | 0.0451 | 0.0672 | -0.0127 | 0.4070 |
| minvar | costs | 0.0228 | 0.0254 | 0.0034 | 0.1440 |

| pnl | a | b | diff | low | high | verdict |
|---|---|---|---|---|---|---|
| net | heston | bs | -0.0580 | -0.1676 | 0.1242 | inconclusive |
| net | minvar | bs | 0.1674 | -0.1756 | 0.3703 | inconclusive |
| net | minvar | heston | 0.2254 | -0.1038 | 0.4850 | inconclusive |
| gross | heston | bs | -0.0717 | -0.1650 | 0.0763 |  |
| gross | minvar | bs | 0.1449 | -0.1874 | 0.3576 |  |
| gross | minvar | heston | 0.2167 | -0.1158 | 0.4844 |  |

## Sign of the net differences across windows

| comparison | 6h | 2h | 24h | same_sign |
|---|---|---|---|---|
| heston - bs | -0.0592 | 0.1017 | -0.0580 | False |
| minvar - bs | 0.2324 | 0.0772 | 0.1674 | True |
| minvar - heston | 0.2916 | -0.0244 | 0.2254 | False |

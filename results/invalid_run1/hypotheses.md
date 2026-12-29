# Hypothesis verdicts (auto-generated; rules from docs/preregistration.md)

| Hypothesis | Cells holding | Required | Verdict |
|---|---|---|---|
| H1 | 9/9 | 8/9 | SUPPORTED |
| H2 | 7/9 | 6/9 | SUPPORTED |
| H4a | 9/9 | 8/9 | SUPPORTED |
| H4b | 8/9 | 6/9 | SUPPORTED |
| H5 | 2/9 | 8/9 | NOT SUPPORTED |
| H3 | slopes BS=-0.14, HESTON=-0.11, MV=-0.17 | all > -0.25 | SUPPORTED |

H2 is pilot-derived (exploratory). Per-cell paired differences (RMSE/premium, N=40, no costs):

| H | m | T | comparison | diff | CI low | CI high | holds |
|---|---|---|---|---|---|---|---|
| H1 | 0.9 | 0.0833 | MV-HESTON | -0.0008 | -0.0011 | -0.0004 | True |
| H2 | 0.9 | 0.0833 | BS-HESTON | 0.0005 | 0.0001 | 0.0010 | False |
| H4a | 0.9 | 0.0833 | DV-MV | -0.0036 | -0.0040 | -0.0032 | True |
| H5 | 0.9 | 0.0833 | MIS-HESTON | 0.0004 | 0.0003 | 0.0005 | True |
| H4b | 0.9 | 0.0833 | ratio DV/MV net vs free | 31312.1451 | nan | nan | True |
| H1 | 0.9 | 0.25 | MV-HESTON | -0.0060 | -0.0069 | -0.0050 | True |
| H2 | 0.9 | 0.25 | BS-HESTON | -0.0018 | -0.0027 | -0.0007 | True |
| H4a | 0.9 | 0.25 | DV-MV | -0.0184 | -0.0197 | -0.0173 | True |
| H5 | 0.9 | 0.25 | MIS-HESTON | -0.0011 | -0.0014 | -0.0008 | False |
| H4b | 0.9 | 0.25 | ratio DV/MV net vs free | 174.4119 | nan | nan | True |
| H1 | 0.9 | 0.5 | MV-HESTON | -0.0155 | -0.0171 | -0.0138 | True |
| H2 | 0.9 | 0.5 | BS-HESTON | -0.0097 | -0.0112 | -0.0081 | True |
| H4a | 0.9 | 0.5 | DV-MV | -0.0342 | -0.0359 | -0.0326 | True |
| H5 | 0.9 | 0.5 | MIS-HESTON | -0.0054 | -0.0060 | -0.0049 | False |
| H4b | 0.9 | 0.5 | ratio DV/MV net vs free | 14.2340 | nan | nan | True |
| H1 | 1.0 | 0.0833 | MV-HESTON | -0.0215 | -0.0233 | -0.0196 | True |
| H2 | 1.0 | 0.0833 | BS-HESTON | -0.0150 | -0.0170 | -0.0130 | True |
| H4a | 1.0 | 0.0833 | DV-MV | -0.0592 | -0.0615 | -0.0566 | True |
| H5 | 1.0 | 0.0833 | MIS-HESTON | -0.0099 | -0.0106 | -0.0093 | False |
| H4b | 1.0 | 0.0833 | ratio DV/MV net vs free | 75.3519 | nan | nan | True |
| H1 | 1.0 | 0.25 | MV-HESTON | -0.0396 | -0.0424 | -0.0371 | True |
| H2 | 1.0 | 0.25 | BS-HESTON | -0.0251 | -0.0284 | -0.0219 | True |
| H4a | 1.0 | 0.25 | DV-MV | -0.0910 | -0.0947 | -0.0874 | True |
| H5 | 1.0 | 0.25 | MIS-HESTON | -0.0183 | -0.0193 | -0.0174 | False |
| H4b | 1.0 | 0.25 | ratio DV/MV net vs free | 4.2229 | nan | nan | True |
| H1 | 1.0 | 0.5 | MV-HESTON | -0.0504 | -0.0537 | -0.0470 | True |
| H2 | 1.0 | 0.5 | BS-HESTON | -0.0339 | -0.0378 | -0.0299 | True |
| H4a | 1.0 | 0.5 | DV-MV | -0.1071 | -0.1115 | -0.1026 | True |
| H5 | 1.0 | 0.5 | MIS-HESTON | -0.0238 | -0.0249 | -0.0226 | False |
| H4b | 1.0 | 0.5 | ratio DV/MV net vs free | 0.7038 | nan | nan | True |
| H1 | 1.1 | 0.0833 | MV-HESTON | -0.2448 | -0.3167 | -0.1718 | True |
| H2 | 1.1 | 0.0833 | BS-HESTON | 0.1899 | 0.1034 | 0.2723 | False |
| H4a | 1.1 | 0.0833 | DV-MV | -0.5342 | -0.5944 | -0.4817 | True |
| H5 | 1.1 | 0.0833 | MIS-HESTON | 0.2083 | 0.1846 | 0.2309 | True |
| H4b | 1.1 | 0.0833 | ratio DV/MV net vs free | -0.0452 | nan | nan | False |
| H1 | 1.1 | 0.25 | MV-HESTON | -0.1816 | -0.1987 | -0.1646 | True |
| H2 | 1.1 | 0.25 | BS-HESTON | -0.0397 | -0.0584 | -0.0212 | True |
| H4a | 1.1 | 0.25 | DV-MV | -0.3741 | -0.3924 | -0.3565 | True |
| H5 | 1.1 | 0.25 | MIS-HESTON | -0.0131 | -0.0185 | -0.0079 | False |
| H4b | 1.1 | 0.25 | ratio DV/MV net vs free | 0.3181 | nan | nan | True |
| H1 | 1.1 | 0.5 | MV-HESTON | -0.1363 | -0.1477 | -0.1239 | True |
| H2 | 1.1 | 0.5 | BS-HESTON | -0.0644 | -0.0776 | -0.0501 | True |
| H4a | 1.1 | 0.5 | DV-MV | -0.3175 | -0.3296 | -0.3046 | True |
| H5 | 1.1 | 0.5 | MIS-HESTON | -0.0401 | -0.0437 | -0.0365 | False |
| H4b | 1.1 | 0.5 | ratio DV/MV net vs free | 0.0265 | nan | nan | True |

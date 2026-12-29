# Hypothesis verdicts (auto-generated; rules from docs/preregistration.md)

| Hypothesis | Cells holding | Required | Verdict |
|---|---|---|---|
| H1 | 9/9 | 8/9 | SUPPORTED |
| H2 | 7/9 | 6/9 | SUPPORTED |
| H4a | 9/9 | 8/9 | SUPPORTED |
| H4b | 8/9 | 6/9 | SUPPORTED |
| H5 | 2/9 | 8/9 | NOT SUPPORTED |
| H3 | NOT RUN (N=160 not available) | all > -0.25 | NOT RUN |

H2 is pilot-derived (exploratory). Per-cell paired differences (RMSE/premium, N=40, no costs):

| H | m | T | comparison | diff | CI low | CI high | holds |
|---|---|---|---|---|---|---|---|
| H1 | 0.9 | 0.0833 | MV-HESTON | -0.0012 | -0.0016 | -0.0007 | True |
| H2 | 0.9 | 0.0833 | BS-HESTON | 0.0006 | -0.0000 | 0.0013 | False |
| H4a | 0.9 | 0.0833 | DV-MV | -0.0039 | -0.0044 | -0.0035 | True |
| H5 | 0.9 | 0.0833 | MIS-HESTON | 0.0004 | 0.0002 | 0.0005 | True |
| H4b | 0.9 | 0.0833 | ratio DV/MV net vs free | 0.3060 | nan | nan | True |
| H1 | 0.9 | 0.25 | MV-HESTON | -0.0070 | -0.0082 | -0.0055 | True |
| H2 | 0.9 | 0.25 | BS-HESTON | -0.0028 | -0.0042 | -0.0014 | True |
| H4a | 0.9 | 0.25 | DV-MV | -0.0195 | -0.0208 | -0.0182 | True |
| H5 | 0.9 | 0.25 | MIS-HESTON | -0.0013 | -0.0017 | -0.0009 | False |
| H4b | 0.9 | 0.25 | ratio DV/MV net vs free | 0.1059 | nan | nan | True |
| H1 | 0.9 | 0.5 | MV-HESTON | -0.0153 | -0.0171 | -0.0136 | True |
| H2 | 0.9 | 0.5 | BS-HESTON | -0.0063 | -0.0095 | -0.0031 | True |
| H4a | 0.9 | 0.5 | DV-MV | -0.0367 | -0.0392 | -0.0342 | True |
| H5 | 0.9 | 0.5 | MIS-HESTON | -0.0049 | -0.0056 | -0.0042 | False |
| H4b | 0.9 | 0.5 | ratio DV/MV net vs free | 0.0452 | nan | nan | True |
| H1 | 1.0 | 0.0833 | MV-HESTON | -0.0217 | -0.0240 | -0.0194 | True |
| H2 | 1.0 | 0.0833 | BS-HESTON | -0.0123 | -0.0149 | -0.0097 | True |
| H4a | 1.0 | 0.0833 | DV-MV | -0.0581 | -0.0616 | -0.0547 | True |
| H5 | 1.0 | 0.0833 | MIS-HESTON | -0.0101 | -0.0110 | -0.0093 | False |
| H4b | 1.0 | 0.0833 | ratio DV/MV net vs free | 0.0367 | nan | nan | True |
| H1 | 1.0 | 0.25 | MV-HESTON | -0.0379 | -0.0417 | -0.0344 | True |
| H2 | 1.0 | 0.25 | BS-HESTON | -0.0203 | -0.0250 | -0.0152 | True |
| H4a | 1.0 | 0.25 | DV-MV | -0.0900 | -0.0946 | -0.0854 | True |
| H5 | 1.0 | 0.25 | MIS-HESTON | -0.0187 | -0.0200 | -0.0174 | False |
| H4b | 1.0 | 0.25 | ratio DV/MV net vs free | 0.0252 | nan | nan | True |
| H1 | 1.0 | 0.5 | MV-HESTON | -0.0476 | -0.0516 | -0.0438 | True |
| H2 | 1.0 | 0.5 | BS-HESTON | -0.0297 | -0.0352 | -0.0243 | True |
| H4a | 1.0 | 0.5 | DV-MV | -0.1126 | -0.1176 | -0.1070 | True |
| H5 | 1.0 | 0.5 | MIS-HESTON | -0.0219 | -0.0234 | -0.0205 | False |
| H4b | 1.0 | 0.5 | ratio DV/MV net vs free | 0.0187 | nan | nan | True |
| H1 | 1.1 | 0.0833 | MV-HESTON | -0.2606 | -0.3437 | -0.1813 | True |
| H2 | 1.1 | 0.0833 | BS-HESTON | 0.2410 | 0.1323 | 0.3620 | False |
| H4a | 1.1 | 0.0833 | DV-MV | -0.5024 | -0.5690 | -0.4315 | True |
| H5 | 1.1 | 0.0833 | MIS-HESTON | 0.2174 | 0.1833 | 0.2513 | True |
| H4b | 1.1 | 0.0833 | ratio DV/MV net vs free | -0.0551 | nan | nan | False |
| H1 | 1.1 | 0.25 | MV-HESTON | -0.1887 | -0.2126 | -0.1649 | True |
| H2 | 1.1 | 0.25 | BS-HESTON | -0.0439 | -0.0705 | -0.0158 | True |
| H4a | 1.1 | 0.25 | DV-MV | -0.3709 | -0.3960 | -0.3458 | True |
| H5 | 1.1 | 0.25 | MIS-HESTON | -0.0078 | -0.0141 | -0.0014 | False |
| H4b | 1.1 | 0.25 | ratio DV/MV net vs free | 0.0041 | nan | nan | True |
| H1 | 1.1 | 0.5 | MV-HESTON | -0.1386 | -0.1537 | -0.1234 | True |
| H2 | 1.1 | 0.5 | BS-HESTON | -0.0702 | -0.0871 | -0.0519 | True |
| H4a | 1.1 | 0.5 | DV-MV | -0.3075 | -0.3251 | -0.2905 | True |
| H5 | 1.1 | 0.5 | MIS-HESTON | -0.0426 | -0.0470 | -0.0379 | False |
| H4b | 1.1 | 0.5 | ratio DV/MV net vs free | 0.0125 | nan | nan | True |

# Interim scorecard, as of 2026-12-03

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 248 in 26 states. **Certified and scoreable: 53** (MA, MN, NC, ND, NE, SC, UT, VT, WY). Ledger snapshots used: 18.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 53 | 0.0995 | 0.1316 | 0.3828 | 0.925 | 0.774 |
| shrinkage=0.33 | 53 | 0.0960 | 0.1273 | 0.3728 | 0.906 | 0.774 |
| shrinkage=0.5 | 53 | 0.0891 | 0.1191 | 0.3544 | 0.906 | 0.774 |
| shrinkage=0.75 | 53 | 0.0817 | 0.1096 | 0.3353 | 0.906 | 0.774 |
| shrinkage=1 | 53 | 0.0776 | 0.1048 | 0.3269 | 0.906 | 0.792 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 53 | 0.0930 | 0.1214 | 0.3645 | 0.906 | 0.811 |
| shrinkage=0.33 | 53 | 0.0895 | 0.1172 | 0.3545 | 0.906 | 0.811 |
| shrinkage=0.5 | 53 | 0.0829 | 0.1097 | 0.3379 | 0.906 | 0.811 |
| shrinkage=0.75 | 53 | 0.0764 | 0.1034 | 0.3249 | 0.906 | 0.811 |
| shrinkage=1 | 53 | 0.0764 | 0.1035 | 0.3251 | 0.906 | 0.868 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 53 | 0.0939 | 0.1226 | 0.3657 | 0.906 | 0.792 |
| shrinkage=0.33 | 53 | 0.0904 | 0.1181 | 0.3553 | 0.906 | 0.811 |
| shrinkage=0.5 | 53 | 0.0838 | 0.1100 | 0.3378 | 0.906 | 0.811 |
| shrinkage=0.75 | 53 | 0.0769 | 0.1028 | 0.3235 | 0.906 | 0.811 |
| shrinkage=1 | 53 | 0.0759 | 0.1020 | 0.3225 | 0.906 | 0.887 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 53 | 0.0939 | 0.1226 | 0.3657 | 0.906 | 0.792 |
| shrinkage=0.33 | 53 | 0.0904 | 0.1181 | 0.3553 | 0.906 | 0.811 |
| shrinkage=0.5 | 53 | 0.0838 | 0.1100 | 0.3378 | 0.906 | 0.811 |
| shrinkage=0.75 | 53 | 0.0769 | 0.1028 | 0.3235 | 0.906 | 0.811 |
| shrinkage=1 | 53 | 0.0759 | 0.1020 | 0.3225 | 0.906 | 0.887 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


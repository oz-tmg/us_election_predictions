# Interim scorecard, as of 2026-12-01

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 248 in 26 states. **Certified and scoreable: 49** (MA, MN, NC, ND, SC, UT, VT, WY). Ledger snapshots used: 16.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 49 | 0.0934 | 0.1306 | 0.3801 | 0.939 | 0.776 |
| shrinkage=0.33 | 49 | 0.0895 | 0.1263 | 0.3697 | 0.918 | 0.776 |
| shrinkage=0.5 | 49 | 0.0821 | 0.1180 | 0.3506 | 0.918 | 0.776 |
| shrinkage=0.75 | 49 | 0.0740 | 0.1082 | 0.3299 | 0.918 | 0.776 |
| shrinkage=1 | 49 | 0.0695 | 0.1028 | 0.3196 | 0.918 | 0.796 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 49 | 0.0865 | 0.1200 | 0.3610 | 0.918 | 0.816 |
| shrinkage=0.33 | 49 | 0.0826 | 0.1157 | 0.3507 | 0.918 | 0.816 |
| shrinkage=0.5 | 49 | 0.0754 | 0.1083 | 0.3333 | 0.918 | 0.816 |
| shrinkage=0.75 | 49 | 0.0684 | 0.1017 | 0.3186 | 0.918 | 0.816 |
| shrinkage=1 | 49 | 0.0683 | 0.1010 | 0.3166 | 0.918 | 0.857 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 49 | 0.0874 | 0.1213 | 0.3623 | 0.918 | 0.796 |
| shrinkage=0.33 | 49 | 0.0835 | 0.1167 | 0.3515 | 0.918 | 0.816 |
| shrinkage=0.5 | 49 | 0.0763 | 0.1086 | 0.3332 | 0.918 | 0.816 |
| shrinkage=0.75 | 49 | 0.0689 | 0.1009 | 0.3169 | 0.918 | 0.816 |
| shrinkage=1 | 49 | 0.0677 | 0.0993 | 0.3135 | 0.918 | 0.878 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 49 | 0.0874 | 0.1213 | 0.3623 | 0.918 | 0.796 |
| shrinkage=0.33 | 49 | 0.0835 | 0.1167 | 0.3515 | 0.918 | 0.816 |
| shrinkage=0.5 | 49 | 0.0763 | 0.1086 | 0.3332 | 0.918 | 0.816 |
| shrinkage=0.75 | 49 | 0.0689 | 0.1009 | 0.3169 | 0.918 | 0.816 |
| shrinkage=1 | 49 | 0.0677 | 0.0993 | 0.3135 | 0.918 | 0.878 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


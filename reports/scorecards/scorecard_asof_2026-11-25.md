# Interim scorecard, as of 2026-11-25

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 209 in 24 states. **Certified and scoreable: 39** (MN, NC, ND, SC, UT, VT, WY). Ledger snapshots used: 10.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 39 | 0.0856 | 0.1637 | 0.4726 | 0.974 | 0.718 |
| shrinkage=0.33 | 39 | 0.0808 | 0.1584 | 0.4601 | 0.974 | 0.718 |
| shrinkage=0.5 | 39 | 0.0711 | 0.1481 | 0.4371 | 0.974 | 0.718 |
| shrinkage=0.75 | 39 | 0.0598 | 0.1359 | 0.4122 | 0.974 | 0.718 |
| shrinkage=1 | 39 | 0.0529 | 0.1291 | 0.4001 | 0.974 | 0.744 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 39 | 0.0770 | 0.1504 | 0.4490 | 0.974 | 0.769 |
| shrinkage=0.33 | 39 | 0.0722 | 0.1451 | 0.4367 | 0.974 | 0.769 |
| shrinkage=0.5 | 39 | 0.0624 | 0.1359 | 0.4158 | 0.974 | 0.769 |
| shrinkage=0.75 | 39 | 0.0523 | 0.1277 | 0.3985 | 0.974 | 0.769 |
| shrinkage=1 | 39 | 0.0508 | 0.1269 | 0.3967 | 0.974 | 0.821 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 39 | 0.0784 | 0.1521 | 0.4506 | 0.974 | 0.744 |
| shrinkage=0.33 | 39 | 0.0735 | 0.1464 | 0.4375 | 0.974 | 0.769 |
| shrinkage=0.5 | 39 | 0.0637 | 0.1363 | 0.4156 | 0.974 | 0.769 |
| shrinkage=0.75 | 39 | 0.0531 | 0.1267 | 0.3963 | 0.974 | 0.769 |
| shrinkage=1 | 39 | 0.0503 | 0.1248 | 0.3928 | 0.974 | 0.846 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 39 | 0.0784 | 0.1521 | 0.4506 | 0.974 | 0.744 |
| shrinkage=0.33 | 39 | 0.0735 | 0.1464 | 0.4375 | 0.974 | 0.769 |
| shrinkage=0.5 | 39 | 0.0637 | 0.1363 | 0.4156 | 0.974 | 0.769 |
| shrinkage=0.75 | 39 | 0.0531 | 0.1267 | 0.3963 | 0.974 | 0.769 |
| shrinkage=1 | 39 | 0.0503 | 0.1248 | 0.3928 | 0.974 | 0.846 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


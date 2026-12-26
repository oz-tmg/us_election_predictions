# Interim scorecard, as of 2026-11-24

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 209 in 24 states. **Certified and scoreable: 20** (MN, ND, SC, VT, WY). Ledger snapshots used: 9.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 20 | 0.0648 | 0.0727 | 0.2462 | 1.000 | 0.900 |
| shrinkage=0.33 | 20 | 0.0608 | 0.0711 | 0.2421 | 1.000 | 0.900 |
| shrinkage=0.5 | 20 | 0.0525 | 0.0684 | 0.2365 | 1.000 | 0.900 |
| shrinkage=0.75 | 20 | 0.0460 | 0.0674 | 0.2386 | 1.000 | 0.900 |
| shrinkage=1 | 20 | 0.0450 | 0.0712 | 0.2524 | 1.000 | 0.900 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 20 | 0.0608 | 0.0792 | 0.2686 | 1.000 | 0.900 |
| shrinkage=0.33 | 20 | 0.0571 | 0.0777 | 0.2648 | 1.000 | 0.900 |
| shrinkage=0.5 | 20 | 0.0501 | 0.0764 | 0.2625 | 1.000 | 0.900 |
| shrinkage=0.75 | 20 | 0.0460 | 0.0791 | 0.2722 | 1.000 | 0.900 |
| shrinkage=1 | 20 | 0.0480 | 0.0894 | 0.2980 | 1.000 | 0.850 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 20 | 0.0606 | 0.0748 | 0.2558 | 1.000 | 0.900 |
| shrinkage=0.33 | 20 | 0.0568 | 0.0732 | 0.2518 | 1.000 | 0.900 |
| shrinkage=0.5 | 20 | 0.0498 | 0.0715 | 0.2493 | 1.000 | 0.900 |
| shrinkage=0.75 | 20 | 0.0458 | 0.0734 | 0.2578 | 1.000 | 0.900 |
| shrinkage=1 | 20 | 0.0477 | 0.0827 | 0.2824 | 1.000 | 0.900 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 20 | 0.0606 | 0.0748 | 0.2558 | 1.000 | 0.900 |
| shrinkage=0.33 | 20 | 0.0568 | 0.0732 | 0.2518 | 1.000 | 0.900 |
| shrinkage=0.5 | 20 | 0.0498 | 0.0715 | 0.2493 | 1.000 | 0.900 |
| shrinkage=0.75 | 20 | 0.0458 | 0.0734 | 0.2578 | 1.000 | 0.900 |
| shrinkage=1 | 20 | 0.0477 | 0.0827 | 0.2824 | 1.000 | 0.900 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


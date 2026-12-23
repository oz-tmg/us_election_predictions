# Interim scorecard, as of 2026-12-16

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 248 in 26 states. **Certified and scoreable: 92** (CO, MA, MD, MN, NC, ND, NE, SC, UT, VA, VT, WA, WY). Ledger snapshots used: 31.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 92 | 0.0849 | 0.1115 | 0.3319 | 0.946 | 0.815 |
| shrinkage=0.33 | 92 | 0.0817 | 0.1075 | 0.3209 | 0.935 | 0.815 |
| shrinkage=0.5 | 92 | 0.0762 | 0.0998 | 0.3009 | 0.935 | 0.815 |
| shrinkage=0.75 | 92 | 0.0712 | 0.0907 | 0.2788 | 0.935 | 0.815 |
| shrinkage=1 | 92 | 0.0693 | 0.0853 | 0.2664 | 0.935 | 0.837 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 92 | 0.0813 | 0.1049 | 0.3193 | 0.935 | 0.837 |
| shrinkage=0.33 | 92 | 0.0781 | 0.1006 | 0.3078 | 0.935 | 0.837 |
| shrinkage=0.5 | 92 | 0.0727 | 0.0932 | 0.2882 | 0.935 | 0.837 |
| shrinkage=0.75 | 92 | 0.0682 | 0.0858 | 0.2693 | 0.935 | 0.837 |
| shrinkage=1 | 92 | 0.0690 | 0.0836 | 0.2628 | 0.935 | 0.880 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 92 | 0.0817 | 0.1056 | 0.3200 | 0.935 | 0.826 |
| shrinkage=0.33 | 92 | 0.0786 | 0.1012 | 0.3081 | 0.935 | 0.837 |
| shrinkage=0.5 | 92 | 0.0732 | 0.0934 | 0.2881 | 0.935 | 0.837 |
| shrinkage=0.75 | 92 | 0.0684 | 0.0854 | 0.2684 | 0.935 | 0.837 |
| shrinkage=1 | 92 | 0.0687 | 0.0828 | 0.2613 | 0.935 | 0.891 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 92 | 0.0817 | 0.1056 | 0.3200 | 0.935 | 0.826 |
| shrinkage=0.33 | 92 | 0.0786 | 0.1012 | 0.3081 | 0.935 | 0.837 |
| shrinkage=0.5 | 92 | 0.0732 | 0.0934 | 0.2881 | 0.935 | 0.837 |
| shrinkage=0.75 | 92 | 0.0684 | 0.0854 | 0.2684 | 0.935 | 0.837 |
| shrinkage=1 | 92 | 0.0687 | 0.0828 | 0.2613 | 0.935 | 0.891 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


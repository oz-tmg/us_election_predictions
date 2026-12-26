# Interim scorecard, as of 2026-12-13

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 248 in 26 states. **Certified and scoreable: 83** (MA, MD, MN, NC, ND, NE, SC, UT, VA, VT, WA, WY). Ledger snapshots used: 28.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 83 | 0.0864 | 0.1011 | 0.3069 | 0.940 | 0.831 |
| shrinkage=0.33 | 83 | 0.0832 | 0.0976 | 0.2976 | 0.928 | 0.831 |
| shrinkage=0.5 | 83 | 0.0779 | 0.0910 | 0.2809 | 0.928 | 0.831 |
| shrinkage=0.75 | 83 | 0.0731 | 0.0835 | 0.2634 | 0.928 | 0.831 |
| shrinkage=1 | 83 | 0.0713 | 0.0800 | 0.2555 | 0.928 | 0.843 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 83 | 0.0826 | 0.0944 | 0.2949 | 0.928 | 0.855 |
| shrinkage=0.33 | 83 | 0.0795 | 0.0907 | 0.2853 | 0.928 | 0.855 |
| shrinkage=0.5 | 83 | 0.0744 | 0.0845 | 0.2694 | 0.928 | 0.855 |
| shrinkage=0.75 | 83 | 0.0701 | 0.0793 | 0.2560 | 0.928 | 0.855 |
| shrinkage=1 | 83 | 0.0710 | 0.0794 | 0.2546 | 0.928 | 0.904 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 83 | 0.0832 | 0.0951 | 0.2957 | 0.928 | 0.843 |
| shrinkage=0.33 | 83 | 0.0801 | 0.0913 | 0.2857 | 0.928 | 0.855 |
| shrinkage=0.5 | 83 | 0.0749 | 0.0847 | 0.2693 | 0.928 | 0.855 |
| shrinkage=0.75 | 83 | 0.0704 | 0.0789 | 0.2550 | 0.928 | 0.855 |
| shrinkage=1 | 83 | 0.0706 | 0.0785 | 0.2529 | 0.928 | 0.916 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 83 | 0.0832 | 0.0951 | 0.2957 | 0.928 | 0.843 |
| shrinkage=0.33 | 83 | 0.0801 | 0.0913 | 0.2857 | 0.928 | 0.855 |
| shrinkage=0.5 | 83 | 0.0749 | 0.0847 | 0.2693 | 0.928 | 0.855 |
| shrinkage=0.75 | 83 | 0.0704 | 0.0789 | 0.2550 | 0.928 | 0.855 |
| shrinkage=1 | 83 | 0.0706 | 0.0785 | 0.2529 | 0.928 | 0.916 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


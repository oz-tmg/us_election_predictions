# Interim scorecard, as of 2026-12-09

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 248 in 26 states. **Certified and scoreable: 75** (MA, MN, NC, ND, NE, SC, UT, VA, VT, WA, WY). Ledger snapshots used: 24.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 75 | 0.0898 | 0.1111 | 0.3325 | 0.933 | 0.813 |
| shrinkage=0.33 | 75 | 0.0866 | 0.1073 | 0.3226 | 0.920 | 0.813 |
| shrinkage=0.5 | 75 | 0.0812 | 0.0999 | 0.3045 | 0.920 | 0.813 |
| shrinkage=0.75 | 75 | 0.0759 | 0.0915 | 0.2854 | 0.920 | 0.813 |
| shrinkage=1 | 75 | 0.0740 | 0.0872 | 0.2763 | 0.920 | 0.827 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 75 | 0.0847 | 0.1034 | 0.3178 | 0.920 | 0.840 |
| shrinkage=0.33 | 75 | 0.0817 | 0.0995 | 0.3076 | 0.920 | 0.840 |
| shrinkage=0.5 | 75 | 0.0766 | 0.0926 | 0.2907 | 0.920 | 0.840 |
| shrinkage=0.75 | 75 | 0.0725 | 0.0866 | 0.2763 | 0.920 | 0.840 |
| shrinkage=1 | 75 | 0.0741 | 0.0862 | 0.2743 | 0.920 | 0.893 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 75 | 0.0853 | 0.1043 | 0.3186 | 0.920 | 0.827 |
| shrinkage=0.33 | 75 | 0.0823 | 0.1001 | 0.3081 | 0.920 | 0.840 |
| shrinkage=0.5 | 75 | 0.0772 | 0.0928 | 0.2906 | 0.920 | 0.840 |
| shrinkage=0.75 | 75 | 0.0729 | 0.0861 | 0.2752 | 0.920 | 0.840 |
| shrinkage=1 | 75 | 0.0737 | 0.0851 | 0.2724 | 0.920 | 0.907 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 75 | 0.0853 | 0.1043 | 0.3186 | 0.920 | 0.827 |
| shrinkage=0.33 | 75 | 0.0823 | 0.1001 | 0.3081 | 0.920 | 0.840 |
| shrinkage=0.5 | 75 | 0.0772 | 0.0928 | 0.2906 | 0.920 | 0.840 |
| shrinkage=0.75 | 75 | 0.0729 | 0.0861 | 0.2752 | 0.920 | 0.840 |
| shrinkage=1 | 75 | 0.0737 | 0.0851 | 0.2724 | 0.920 | 0.907 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


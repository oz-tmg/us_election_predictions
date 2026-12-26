# Interim scorecard, as of 2026-12-06

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 248 in 26 states. **Certified and scoreable: 63** (MA, MN, NC, ND, NE, SC, UT, VT, WA, WY). Ledger snapshots used: 21.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 63 | 0.0954 | 0.1122 | 0.3353 | 0.921 | 0.810 |
| shrinkage=0.33 | 63 | 0.0927 | 0.1085 | 0.3261 | 0.905 | 0.810 |
| shrinkage=0.5 | 63 | 0.0879 | 0.1015 | 0.3093 | 0.905 | 0.810 |
| shrinkage=0.75 | 63 | 0.0829 | 0.0936 | 0.2921 | 0.905 | 0.810 |
| shrinkage=1 | 63 | 0.0807 | 0.0899 | 0.2848 | 0.905 | 0.825 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 63 | 0.0900 | 0.1036 | 0.3194 | 0.905 | 0.841 |
| shrinkage=0.33 | 63 | 0.0875 | 0.0999 | 0.3102 | 0.905 | 0.841 |
| shrinkage=0.5 | 63 | 0.0830 | 0.0935 | 0.2950 | 0.905 | 0.841 |
| shrinkage=0.75 | 63 | 0.0791 | 0.0885 | 0.2832 | 0.905 | 0.841 |
| shrinkage=1 | 63 | 0.0805 | 0.0893 | 0.2837 | 0.905 | 0.889 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 63 | 0.0908 | 0.1046 | 0.3204 | 0.905 | 0.825 |
| shrinkage=0.33 | 63 | 0.0883 | 0.1007 | 0.3108 | 0.905 | 0.841 |
| shrinkage=0.5 | 63 | 0.0837 | 0.0938 | 0.2949 | 0.905 | 0.841 |
| shrinkage=0.75 | 63 | 0.0795 | 0.0880 | 0.2820 | 0.905 | 0.841 |
| shrinkage=1 | 63 | 0.0801 | 0.0880 | 0.2815 | 0.905 | 0.905 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 63 | 0.0908 | 0.1046 | 0.3204 | 0.905 | 0.825 |
| shrinkage=0.33 | 63 | 0.0883 | 0.1007 | 0.3108 | 0.905 | 0.841 |
| shrinkage=0.5 | 63 | 0.0837 | 0.0938 | 0.2949 | 0.905 | 0.841 |
| shrinkage=0.75 | 63 | 0.0795 | 0.0880 | 0.2820 | 0.905 | 0.841 |
| shrinkage=1 | 63 | 0.0801 | 0.0880 | 0.2815 | 0.905 | 0.905 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


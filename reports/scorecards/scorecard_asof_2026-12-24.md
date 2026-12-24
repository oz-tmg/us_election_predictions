# Interim scorecard, as of 2026-12-24

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 470 in 50 states. **Certified and scoreable: 146** (CA, CO, HI, MA, MD, MN, NC, ND, NE, SC, UT, VA, VT, WA, WY). Ledger snapshots used: 39.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 146 | 0.0956 | 0.0912 | 0.2955 | 0.897 | 0.863 |
| shrinkage=0.33 | 146 | 0.0926 | 0.0878 | 0.2851 | 0.890 | 0.856 |
| shrinkage=0.5 | 146 | 0.0881 | 0.0816 | 0.2659 | 0.890 | 0.856 |
| shrinkage=0.75 | 146 | 0.0842 | 0.0747 | 0.2444 | 0.890 | 0.856 |
| shrinkage=1 | 146 | 0.0834 | 0.0710 | 0.2316 | 0.890 | 0.870 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 146 | 0.0929 | 0.0844 | 0.2819 | 0.890 | 0.870 |
| shrinkage=0.33 | 146 | 0.0901 | 0.0809 | 0.2709 | 0.890 | 0.870 |
| shrinkage=0.5 | 146 | 0.0858 | 0.0751 | 0.2520 | 0.890 | 0.870 |
| shrinkage=0.75 | 146 | 0.0830 | 0.0699 | 0.2331 | 0.890 | 0.870 |
| shrinkage=1 | 146 | 0.0854 | 0.0690 | 0.2249 | 0.890 | 0.897 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 146 | 0.0932 | 0.0848 | 0.2823 | 0.890 | 0.863 |
| shrinkage=0.33 | 146 | 0.0904 | 0.0813 | 0.2711 | 0.890 | 0.870 |
| shrinkage=0.5 | 146 | 0.0861 | 0.0753 | 0.2520 | 0.890 | 0.870 |
| shrinkage=0.75 | 146 | 0.0832 | 0.0697 | 0.2326 | 0.890 | 0.870 |
| shrinkage=1 | 146 | 0.0852 | 0.0685 | 0.2240 | 0.890 | 0.904 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | MAE (share) | Brier | Log score | 90% coverage | Winner accuracy |
|---|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | 146 | 0.0932 | 0.0848 | 0.2823 | 0.890 | 0.863 |
| shrinkage=0.33 | 146 | 0.0904 | 0.0813 | 0.2711 | 0.890 | 0.870 |
| shrinkage=0.5 | 146 | 0.0861 | 0.0753 | 0.2520 | 0.890 | 0.870 |
| shrinkage=0.75 | 146 | 0.0832 | 0.0697 | 0.2326 | 0.890 | 0.870 |
| shrinkage=1 | 146 | 0.0852 | 0.0685 | 0.2240 | 0.890 | 0.904 |

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.


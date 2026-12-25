# Interim scorecard, as of 2026-12-25

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 470 in 50 states. **Certified and scoreable: 250** (AK, AL, AZ, CA, CO, HI, IL, KS, MA, MD, MN, MO, NC, ND, NE, NM, NV, OR, SC, TX, UT, VA, VT, WA, WY). Ledger snapshots used: 40.

Every assumption is shown and none is preferred. MAE is the mean error of the two-party Democratic share; Brier, log score and ECE (calibration over ten bins) judge the win probability; lower is better for all four. The coverage columns should be near 0.90 and 0.95. "Called" is the part of the winners called right; it is not a registered measure. The calibration curves and the other figures of the comparators are in the JSON file beside this page.

**No longer certified:** an earlier day counted these seats and this page does not: MN-01.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 235 | 232 | 0.0884 | 0.0868 | 0.3119 | 0.1001 | 0.909 | 0.922 | 0.894 |
| shrinkage=0.33 | House, all | 235 | 232 | 0.0851 | 0.0847 | 0.3043 | 0.1039 | 0.905 | 0.922 | 0.889 |
| shrinkage=0.5 | House, all | 235 | 232 | 0.0799 | 0.0814 | 0.2914 | 0.0638 | 0.905 | 0.922 | 0.889 |
| shrinkage=0.75 | House, all | 235 | 232 | 0.0747 | 0.0794 | 0.2794 | 0.1090 | 0.914 | 0.927 | 0.889 |
| shrinkage=1 | House, all | 235 | 232 | 0.0737 | 0.0812 | 0.2762 | 0.0842 | 0.922 | 0.966 | 0.889 |
| shrinkage=0.25 | Senate | 15 | 15 | 0.1065 | 0.1890 | 0.5177 | 0.2832 | 0.933 | 0.933 | 0.667 |
| shrinkage=0.33 | Senate | 15 | 15 | 0.1070 | 0.1799 | 0.4931 | 0.2735 | 0.933 | 0.933 | 0.667 |
| shrinkage=0.5 | Senate | 15 | 15 | 0.1080 | 0.1612 | 0.4449 | 0.2530 | 0.933 | 0.933 | 0.667 |
| shrinkage=0.75 | Senate | 15 | 15 | 0.1119 | 0.1355 | 0.3845 | 0.2235 | 0.933 | 0.933 | 0.667 |
| shrinkage=1 | Senate | 15 | 15 | 0.1166 | 0.1150 | 0.3396 | 0.2490 | 0.933 | 0.933 | 0.733 |

House seats by what the forecast knew about them:

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | own history | 120 | 117 | 0.0704 | 0.0662 | 0.2562 | 0.0905 | 0.940 | 0.949 | 0.908 |
| shrinkage=0.25 | state-lean fallback | 115 | 115 | 0.1067 | 0.1084 | 0.3700 | 0.1861 | 0.878 | 0.896 | 0.878 |
| shrinkage=0.25 | - of which Texas | 38 | 38 | 0.0996 | 0.1152 | 0.4071 | 0.2036 | 0.921 | 0.974 | 0.921 |
| shrinkage=0.25 | - of which other states | 77 | 77 | 0.1102 | 0.1050 | 0.3517 | 0.1815 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.33 | own history | 120 | 117 | 0.0677 | 0.0640 | 0.2470 | 0.0973 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.33 | state-lean fallback | 115 | 115 | 0.1029 | 0.1063 | 0.3640 | 0.1727 | 0.878 | 0.896 | 0.870 |
| shrinkage=0.33 | - of which Texas | 38 | 38 | 0.0951 | 0.1164 | 0.4108 | 0.2081 | 0.921 | 0.974 | 0.921 |
| shrinkage=0.33 | - of which other states | 77 | 77 | 0.1067 | 0.1014 | 0.3409 | 0.1577 | 0.857 | 0.857 | 0.844 |
| shrinkage=0.5 | own history | 120 | 117 | 0.0636 | 0.0603 | 0.2316 | 0.0810 | 0.932 | 0.940 | 0.908 |
| shrinkage=0.5 | state-lean fallback | 115 | 115 | 0.0966 | 0.1034 | 0.3538 | 0.1085 | 0.878 | 0.904 | 0.870 |
| shrinkage=0.5 | - of which Texas | 38 | 38 | 0.0863 | 0.1208 | 0.4215 | 0.2186 | 0.921 | 1.000 | 0.921 |
| shrinkage=0.5 | - of which other states | 77 | 77 | 0.1017 | 0.0948 | 0.3204 | 0.1371 | 0.857 | 0.857 | 0.844 |
| shrinkage=0.75 | own history | 120 | 117 | 0.0606 | 0.0570 | 0.2156 | 0.0891 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.75 | state-lean fallback | 115 | 115 | 0.0891 | 0.1028 | 0.3461 | 0.1526 | 0.896 | 0.904 | 0.870 |
| shrinkage=0.75 | - of which Texas | 38 | 38 | 0.0748 | 0.1328 | 0.4462 | 0.2373 | 0.974 | 1.000 | 0.921 |
| shrinkage=0.75 | - of which other states | 77 | 77 | 0.0962 | 0.0880 | 0.2967 | 0.1109 | 0.857 | 0.857 | 0.844 |
| shrinkage=1 | own history | 120 | 117 | 0.0621 | 0.0567 | 0.2076 | 0.0625 | 0.940 | 0.949 | 0.908 |
| shrinkage=1 | state-lean fallback | 115 | 115 | 0.0854 | 0.1068 | 0.3478 | 0.1269 | 0.904 | 0.983 | 0.870 |
| shrinkage=1 | - of which Texas | 38 | 38 | 0.0687 | 0.1513 | 0.4817 | 0.2592 | 1.000 | 1.000 | 0.921 |
| shrinkage=1 | - of which other states | 77 | 77 | 0.0937 | 0.0849 | 0.2817 | 0.1152 | 0.857 | 0.974 | 0.844 |

House seats by how races without a real opponent are treated. The first row of each assumption repeats the table above; the share error never uses an uncontested seat.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | uncontested included | 235 | 232 | 0.0884 | 0.0868 | 0.3119 | 0.1001 | 0.909 | 0.922 | 0.894 |
| shrinkage=0.25 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0004 | 0.0004 | - | - | 1.000 |
| shrinkage=0.25 | uncontested excluded | 232 | 232 | 0.0884 | 0.0880 | 0.3159 | 0.1014 | 0.909 | 0.922 | 0.892 |
| shrinkage=0.33 | uncontested included | 235 | 232 | 0.0851 | 0.0847 | 0.3043 | 0.1039 | 0.905 | 0.922 | 0.889 |
| shrinkage=0.33 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0003 | 0.0003 | - | - | 1.000 |
| shrinkage=0.33 | uncontested excluded | 232 | 232 | 0.0851 | 0.0858 | 0.3082 | 0.1052 | 0.905 | 0.922 | 0.888 |
| shrinkage=0.5 | uncontested included | 235 | 232 | 0.0799 | 0.0814 | 0.2914 | 0.0638 | 0.905 | 0.922 | 0.889 |
| shrinkage=0.5 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0002 | 0.0002 | - | - | 1.000 |
| shrinkage=0.5 | uncontested excluded | 232 | 232 | 0.0799 | 0.0824 | 0.2952 | 0.0646 | 0.905 | 0.922 | 0.888 |
| shrinkage=0.75 | uncontested included | 235 | 232 | 0.0747 | 0.0794 | 0.2794 | 0.1090 | 0.914 | 0.927 | 0.889 |
| shrinkage=0.75 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0001 | 0.0001 | - | - | 1.000 |
| shrinkage=0.75 | uncontested excluded | 232 | 232 | 0.0747 | 0.0805 | 0.2830 | 0.1104 | 0.914 | 0.927 | 0.888 |
| shrinkage=1 | uncontested included | 235 | 232 | 0.0737 | 0.0812 | 0.2762 | 0.0842 | 0.922 | 0.966 | 0.889 |
| shrinkage=1 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0000 | 0.0000 | - | - | 1.000 |
| shrinkage=1 | uncontested excluded | 232 | 232 | 0.0737 | 0.0823 | 0.2798 | 0.0853 | 0.922 | 0.966 | 0.888 |

The share figures again, without every race that had only one large party on the ballot. The backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as an opponent here; a row "by votes" appears where counting them changes the seats.

| Assumption | Seats | Shares | MAE | 90% cov. | 95% cov. |
|---|---|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 220 | 0.0753 | 0.955 | 0.968 |
| shrinkage=0.25 | House, all, by votes | 221 | 0.0761 | 0.950 | 0.964 |
| shrinkage=0.25 | own history | 115 | 0.0683 | 0.948 | 0.957 |
| shrinkage=0.25 | state-lean fallback | 105 | 0.0829 | 0.962 | 0.981 |
| shrinkage=0.25 | - of which Texas | 38 | 0.0996 | 0.921 | 0.974 |
| shrinkage=0.25 | - of which other states | 67 | 0.0735 | 0.985 | 0.985 |
| shrinkage=0.25 | Senate | 14 | 0.0858 | 1.000 | 1.000 |
| shrinkage=0.33 | House, all | 220 | 0.0721 | 0.950 | 0.968 |
| shrinkage=0.33 | House, all, by votes | 221 | 0.0730 | 0.946 | 0.964 |
| shrinkage=0.33 | own history | 115 | 0.0656 | 0.939 | 0.957 |
| shrinkage=0.33 | state-lean fallback | 105 | 0.0793 | 0.962 | 0.981 |
| shrinkage=0.33 | - of which Texas | 38 | 0.0951 | 0.921 | 0.974 |
| shrinkage=0.33 | - of which other states | 67 | 0.0703 | 0.985 | 0.985 |
| shrinkage=0.33 | Senate | 14 | 0.0858 | 1.000 | 1.000 |
| shrinkage=0.5 | House, all | 220 | 0.0673 | 0.950 | 0.968 |
| shrinkage=0.5 | House, all, by votes | 221 | 0.0681 | 0.946 | 0.964 |
| shrinkage=0.5 | own history | 115 | 0.0617 | 0.939 | 0.948 |
| shrinkage=0.5 | state-lean fallback | 105 | 0.0734 | 0.962 | 0.990 |
| shrinkage=0.5 | - of which Texas | 38 | 0.0863 | 0.921 | 1.000 |
| shrinkage=0.5 | - of which other states | 67 | 0.0662 | 0.985 | 0.985 |
| shrinkage=0.5 | Senate | 14 | 0.0858 | 1.000 | 1.000 |
| shrinkage=0.75 | House, all | 220 | 0.0628 | 0.959 | 0.968 |
| shrinkage=0.75 | House, all, by votes | 221 | 0.0635 | 0.955 | 0.968 |
| shrinkage=0.75 | own history | 115 | 0.0590 | 0.939 | 0.948 |
| shrinkage=0.75 | state-lean fallback | 105 | 0.0669 | 0.981 | 0.990 |
| shrinkage=0.75 | - of which Texas | 38 | 0.0748 | 0.974 | 1.000 |
| shrinkage=0.75 | - of which other states | 67 | 0.0624 | 0.985 | 0.985 |
| shrinkage=0.75 | Senate | 14 | 0.0882 | 1.000 | 1.000 |
| shrinkage=1 | House, all | 220 | 0.0625 | 0.968 | 0.968 |
| shrinkage=1 | House, all, by votes | 221 | 0.0632 | 0.964 | 0.968 |
| shrinkage=1 | own history | 115 | 0.0609 | 0.948 | 0.948 |
| shrinkage=1 | state-lean fallback | 105 | 0.0644 | 0.990 | 0.990 |
| shrinkage=1 | - of which Texas | 38 | 0.0687 | 1.000 | 1.000 |
| shrinkage=1 | - of which other states | 67 | 0.0619 | 0.985 | 0.985 |
| shrinkage=1 | Senate | 14 | 0.0916 | 1.000 | 1.000 |

The comparators named in the registration, each beside the model on the same House seats. The first repeats a seat's own 2024 share and leaves out the seats without an opponent in 2024, whose share would be 100-0; the second uses only the state's lean. The in-sample reference, 0.0787, comes from seats with an earlier result on the same lines, so it belongs beside "own history".

| Assumption | Seats | Shares | Model MAE | Own 2024 share MAE | Shares | Model MAE | State lean MAE | Winners | Model Brier | State lean Brier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | all House seats | 218 | 0.0864 | 0.1043 | 232 | 0.0884 | 0.0949 | 235 | 0.0868 | 0.1015 |
| shrinkage=0.25 | own history | 112 | 0.0644 | 0.0800 | 117 | 0.0704 | 0.0832 | 120 | 0.0662 | 0.0951 |
| shrinkage=0.25 | state-lean fallback | 106 | 0.1096 | 0.1300 | 115 | 0.1067 | 0.1067 | 115 | 0.1084 | 0.1081 |
| shrinkage=0.25 | - of which Texas | 32 | 0.1047 | 0.1301 | 38 | 0.0996 | 0.0996 | 38 | 0.1152 | 0.1153 |
| shrinkage=0.25 | - of which other states | 74 | 0.1117 | 0.1300 | 77 | 0.1102 | 0.1102 | 77 | 0.1050 | 0.1046 |
| shrinkage=0.33 | all House seats | 218 | 0.0829 | 0.1043 | 232 | 0.0851 | 0.0921 | 235 | 0.0847 | 0.0998 |
| shrinkage=0.33 | own history | 112 | 0.0615 | 0.0800 | 117 | 0.0677 | 0.0815 | 120 | 0.0640 | 0.0938 |
| shrinkage=0.33 | state-lean fallback | 106 | 0.1054 | 0.1300 | 115 | 0.1029 | 0.1029 | 115 | 0.1063 | 0.1060 |
| shrinkage=0.33 | - of which Texas | 32 | 0.0993 | 0.1301 | 38 | 0.0951 | 0.0951 | 38 | 0.1164 | 0.1164 |
| shrinkage=0.33 | - of which other states | 74 | 0.1080 | 0.1300 | 77 | 0.1067 | 0.1067 | 77 | 0.1014 | 0.1009 |
| shrinkage=0.5 | all House seats | 218 | 0.0771 | 0.1043 | 232 | 0.0799 | 0.0878 | 235 | 0.0814 | 0.0978 |
| shrinkage=0.5 | own history | 112 | 0.0571 | 0.0800 | 117 | 0.0636 | 0.0792 | 120 | 0.0603 | 0.0926 |
| shrinkage=0.5 | state-lean fallback | 106 | 0.0982 | 0.1300 | 115 | 0.0966 | 0.0966 | 115 | 0.1034 | 0.1031 |
| shrinkage=0.5 | - of which Texas | 32 | 0.0881 | 0.1301 | 38 | 0.0863 | 0.0863 | 38 | 0.1208 | 0.1210 |
| shrinkage=0.5 | - of which other states | 74 | 0.1026 | 0.1300 | 77 | 0.1017 | 0.1017 | 77 | 0.0948 | 0.0943 |
| shrinkage=0.75 | all House seats | 218 | 0.0712 | 0.1043 | 232 | 0.0747 | 0.0841 | 235 | 0.0794 | 0.0985 |
| shrinkage=0.75 | own history | 112 | 0.0538 | 0.0800 | 117 | 0.0606 | 0.0793 | 120 | 0.0570 | 0.0945 |
| shrinkage=0.75 | state-lean fallback | 106 | 0.0895 | 0.1300 | 115 | 0.0891 | 0.0891 | 115 | 0.1028 | 0.1027 |
| shrinkage=0.75 | - of which Texas | 32 | 0.0732 | 0.1301 | 38 | 0.0748 | 0.0748 | 38 | 0.1328 | 0.1332 |
| shrinkage=0.75 | - of which other states | 74 | 0.0966 | 0.1300 | 77 | 0.0962 | 0.0962 | 77 | 0.0880 | 0.0877 |
| shrinkage=1 | all House seats | 218 | 0.0696 | 0.1043 | 232 | 0.0737 | 0.0837 | 235 | 0.0812 | 0.1035 |
| shrinkage=1 | own history | 112 | 0.0552 | 0.0800 | 117 | 0.0621 | 0.0820 | 120 | 0.0567 | 0.1003 |
| shrinkage=1 | state-lean fallback | 106 | 0.0848 | 0.1300 | 115 | 0.0854 | 0.0854 | 115 | 0.1068 | 0.1068 |
| shrinkage=1 | - of which Texas | 32 | 0.0642 | 0.1301 | 38 | 0.0687 | 0.0687 | 38 | 0.1513 | 0.1518 |
| shrinkage=1 | - of which other states | 74 | 0.0937 | 0.1300 | 77 | 0.0937 | 0.0937 | 77 | 0.0849 | 0.0846 |

The registration says "each seat". Read to the letter, with the unopposed 2024 seats repeated as 100-0, all House seats:

| Assumption | Shares | Model MAE | Own 2024 share MAE |
|---|---:|---:|---:|
| shrinkage=0.25 | 232 | 0.0884 | 0.1196 |
| shrinkage=0.33 | 232 | 0.0851 | 0.1196 |
| shrinkage=0.5 | 232 | 0.0799 | 0.1196 |
| shrinkage=0.75 | 232 | 0.0747 | 0.1196 |
| shrinkage=1 | 232 | 0.0737 | 0.1196 |

House seats with a certified winner: 235 of 435.

Senate seats with a certified winner: 15 of 33. This run made no forecast for the special elections in FL and OH. The Senate seat error waits for all of them.

Directional claim (House favoured Democratic at every assumption): `not_evaluable_incomplete_chamber`.

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 235 | 232 | 0.0824 | 0.0787 | 0.2881 | 0.1178 | 0.914 | 0.927 | 0.889 |
| shrinkage=0.33 | House, all | 235 | 232 | 0.0790 | 0.0766 | 0.2805 | 0.1057 | 0.914 | 0.927 | 0.894 |
| shrinkage=0.5 | House, all | 235 | 232 | 0.0735 | 0.0739 | 0.2681 | 0.0888 | 0.918 | 0.927 | 0.898 |
| shrinkage=0.75 | House, all | 235 | 232 | 0.0694 | 0.0738 | 0.2598 | 0.0994 | 0.918 | 0.927 | 0.877 |
| shrinkage=1 | House, all | 235 | 232 | 0.0711 | 0.0786 | 0.2633 | 0.1017 | 0.922 | 0.966 | 0.898 |
| shrinkage=0.25 | Senate | 15 | 15 | 0.0839 | 0.1642 | 0.4846 | 0.2538 | 0.933 | 0.933 | 0.800 |
| shrinkage=0.33 | Senate | 15 | 15 | 0.0856 | 0.1569 | 0.4632 | 0.2803 | 0.933 | 0.933 | 0.800 |
| shrinkage=0.5 | Senate | 15 | 15 | 0.0892 | 0.1439 | 0.4245 | 0.2102 | 0.933 | 0.933 | 0.733 |
| shrinkage=0.75 | Senate | 15 | 15 | 0.1015 | 0.1298 | 0.3821 | 0.1688 | 0.933 | 0.933 | 0.733 |
| shrinkage=1 | Senate | 15 | 15 | 0.1174 | 0.1223 | 0.3571 | 0.1994 | 0.933 | 0.933 | 0.667 |

House seats by what the forecast knew about them:

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | own history | 120 | 117 | 0.0693 | 0.0650 | 0.2513 | 0.1035 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.25 | transferred | 38 | 38 | 0.0720 | 0.0875 | 0.3149 | 0.2114 | 0.974 | 1.000 | 0.895 |
| shrinkage=0.25 | state-lean fallback | 77 | 77 | 0.1074 | 0.0958 | 0.3321 | 0.1559 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.33 | own history | 120 | 117 | 0.0666 | 0.0626 | 0.2420 | 0.1042 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.33 | transferred | 38 | 38 | 0.0660 | 0.0896 | 0.3205 | 0.1520 | 0.974 | 1.000 | 0.921 |
| shrinkage=0.33 | state-lean fallback | 77 | 77 | 0.1041 | 0.0921 | 0.3207 | 0.1436 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.5 | own history | 120 | 117 | 0.0626 | 0.0590 | 0.2258 | 0.0718 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.5 | transferred | 38 | 38 | 0.0552 | 0.0965 | 0.3370 | 0.1985 | 1.000 | 1.000 | 0.947 |
| shrinkage=0.5 | state-lean fallback | 77 | 77 | 0.0991 | 0.0860 | 0.3001 | 0.1598 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.75 | own history | 120 | 117 | 0.0607 | 0.0565 | 0.2115 | 0.0878 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.75 | transferred | 38 | 38 | 0.0446 | 0.1133 | 0.3735 | 0.2087 | 1.000 | 1.000 | 0.816 |
| shrinkage=0.75 | state-lean fallback | 77 | 77 | 0.0948 | 0.0812 | 0.2789 | 0.1175 | 0.857 | 0.857 | 0.857 |
| shrinkage=1 | own history | 120 | 117 | 0.0645 | 0.0585 | 0.2092 | 0.0946 | 0.940 | 0.957 | 0.933 |
| shrinkage=1 | transferred | 38 | 38 | 0.0398 | 0.1383 | 0.4252 | 0.2409 | 1.000 | 1.000 | 0.789 |
| shrinkage=1 | state-lean fallback | 77 | 77 | 0.0966 | 0.0806 | 0.2678 | 0.1082 | 0.857 | 0.961 | 0.896 |

House seats by how races without a real opponent are treated. The first row of each assumption repeats the table above; the share error never uses an uncontested seat.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | uncontested included | 235 | 232 | 0.0824 | 0.0787 | 0.2881 | 0.1178 | 0.914 | 0.927 | 0.889 |
| shrinkage=0.25 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0004 | 0.0004 | - | - | 1.000 |
| shrinkage=0.25 | uncontested excluded | 232 | 232 | 0.0824 | 0.0797 | 0.2918 | 0.1193 | 0.914 | 0.927 | 0.888 |
| shrinkage=0.33 | uncontested included | 235 | 232 | 0.0790 | 0.0766 | 0.2805 | 0.1057 | 0.914 | 0.927 | 0.894 |
| shrinkage=0.33 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0003 | 0.0003 | - | - | 1.000 |
| shrinkage=0.33 | uncontested excluded | 232 | 232 | 0.0790 | 0.0776 | 0.2841 | 0.1070 | 0.914 | 0.927 | 0.892 |
| shrinkage=0.5 | uncontested included | 235 | 232 | 0.0735 | 0.0739 | 0.2681 | 0.0888 | 0.918 | 0.927 | 0.898 |
| shrinkage=0.5 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0002 | 0.0002 | - | - | 1.000 |
| shrinkage=0.5 | uncontested excluded | 232 | 232 | 0.0735 | 0.0749 | 0.2716 | 0.0900 | 0.918 | 0.927 | 0.897 |
| shrinkage=0.75 | uncontested included | 235 | 232 | 0.0694 | 0.0738 | 0.2598 | 0.0994 | 0.918 | 0.927 | 0.877 |
| shrinkage=0.75 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0001 | 0.0000 | - | - | 1.000 |
| shrinkage=0.75 | uncontested excluded | 232 | 232 | 0.0694 | 0.0747 | 0.2631 | 0.1007 | 0.918 | 0.927 | 0.875 |
| shrinkage=1 | uncontested included | 235 | 232 | 0.0711 | 0.0786 | 0.2633 | 0.1017 | 0.922 | 0.966 | 0.898 |
| shrinkage=1 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0000 | 0.0000 | - | - | 1.000 |
| shrinkage=1 | uncontested excluded | 232 | 232 | 0.0711 | 0.0796 | 0.2667 | 0.1030 | 0.922 | 0.966 | 0.897 |

The share figures again, without every race that had only one large party on the ballot. The backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as an opponent here; a row "by votes" appears where counting them changes the seats.

| Assumption | Seats | Shares | MAE | 90% cov. | 95% cov. |
|---|---|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 220 | 0.0684 | 0.959 | 0.973 |
| shrinkage=0.25 | House, all, by votes | 221 | 0.0692 | 0.955 | 0.968 |
| shrinkage=0.25 | own history | 115 | 0.0672 | 0.939 | 0.957 |
| shrinkage=0.25 | transferred | 38 | 0.0720 | 0.974 | 1.000 |
| shrinkage=0.25 | state-lean fallback | 67 | 0.0682 | 0.985 | 0.985 |
| shrinkage=0.25 | Senate | 14 | 0.0616 | 1.000 | 1.000 |
| shrinkage=0.33 | House, all | 220 | 0.0651 | 0.959 | 0.973 |
| shrinkage=0.33 | House, all, by votes | 221 | 0.0659 | 0.955 | 0.968 |
| shrinkage=0.33 | own history | 115 | 0.0646 | 0.939 | 0.957 |
| shrinkage=0.33 | transferred | 38 | 0.0660 | 0.974 | 1.000 |
| shrinkage=0.33 | state-lean fallback | 67 | 0.0654 | 0.985 | 0.985 |
| shrinkage=0.33 | Senate | 14 | 0.0628 | 1.000 | 1.000 |
| shrinkage=0.5 | House, all | 220 | 0.0601 | 0.964 | 0.973 |
| shrinkage=0.5 | House, all, by votes | 221 | 0.0609 | 0.959 | 0.968 |
| shrinkage=0.5 | own history | 115 | 0.0608 | 0.939 | 0.957 |
| shrinkage=0.5 | transferred | 38 | 0.0552 | 1.000 | 1.000 |
| shrinkage=0.5 | state-lean fallback | 67 | 0.0616 | 0.985 | 0.985 |
| shrinkage=0.5 | Senate | 14 | 0.0654 | 1.000 | 1.000 |
| shrinkage=0.75 | House, all | 220 | 0.0568 | 0.964 | 0.968 |
| shrinkage=0.75 | House, all, by votes | 221 | 0.0575 | 0.959 | 0.968 |
| shrinkage=0.75 | own history | 115 | 0.0593 | 0.939 | 0.948 |
| shrinkage=0.75 | transferred | 38 | 0.0446 | 1.000 | 1.000 |
| shrinkage=0.75 | state-lean fallback | 67 | 0.0594 | 0.985 | 0.985 |
| shrinkage=0.75 | Senate | 14 | 0.0767 | 1.000 | 1.000 |
| shrinkage=1 | House, all | 220 | 0.0597 | 0.968 | 0.977 |
| shrinkage=1 | House, all, by votes | 221 | 0.0602 | 0.964 | 0.977 |
| shrinkage=1 | own history | 115 | 0.0635 | 0.948 | 0.957 |
| shrinkage=1 | transferred | 38 | 0.0398 | 1.000 | 1.000 |
| shrinkage=1 | state-lean fallback | 67 | 0.0643 | 0.985 | 1.000 |
| shrinkage=1 | Senate | 14 | 0.0918 | 1.000 | 1.000 |

The comparators named in the registration, each beside the model on the same House seats. The first repeats a seat's own 2024 share and leaves out the seats without an opponent in 2024, whose share would be 100-0; the second uses only the state's lean. The in-sample reference, 0.0787, comes from seats with an earlier result on the same lines, so it belongs beside "own history".

| Assumption | Seats | Shares | Model MAE | Own 2024 share MAE | Shares | Model MAE | State lean MAE | Winners | Model Brier | State lean Brier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | all House seats | 218 | 0.0803 | 0.1043 | 232 | 0.0824 | 0.0930 | 235 | 0.0787 | 0.1038 |
| shrinkage=0.25 | own history | 112 | 0.0633 | 0.0800 | 117 | 0.0693 | 0.0828 | 120 | 0.0650 | 0.0950 |
| shrinkage=0.25 | transferred | 32 | 0.0742 | 0.1301 | 38 | 0.0720 | 0.0952 | 38 | 0.0875 | 0.1491 |
| shrinkage=0.25 | state-lean fallback | 74 | 0.1087 | 0.1300 | 77 | 0.1074 | 0.1074 | 77 | 0.0958 | 0.0954 |
| shrinkage=0.33 | all House seats | 218 | 0.0767 | 0.1043 | 232 | 0.0790 | 0.0904 | 235 | 0.0766 | 0.1025 |
| shrinkage=0.33 | own history | 112 | 0.0604 | 0.0800 | 117 | 0.0666 | 0.0810 | 120 | 0.0626 | 0.0938 |
| shrinkage=0.33 | transferred | 32 | 0.0679 | 0.1301 | 38 | 0.0660 | 0.0917 | 38 | 0.0896 | 0.1515 |
| shrinkage=0.33 | state-lean fallback | 74 | 0.1052 | 0.1300 | 77 | 0.1041 | 0.1041 | 77 | 0.0921 | 0.0917 |
| shrinkage=0.5 | all House seats | 218 | 0.0711 | 0.1043 | 232 | 0.0735 | 0.0871 | 235 | 0.0739 | 0.1016 |
| shrinkage=0.5 | own history | 112 | 0.0561 | 0.0800 | 117 | 0.0626 | 0.0796 | 120 | 0.0590 | 0.0934 |
| shrinkage=0.5 | transferred | 32 | 0.0571 | 0.1301 | 38 | 0.0552 | 0.0855 | 38 | 0.0965 | 0.1595 |
| shrinkage=0.5 | state-lean fallback | 74 | 0.0998 | 0.1300 | 77 | 0.0991 | 0.0991 | 77 | 0.0860 | 0.0857 |
| shrinkage=0.75 | all House seats | 218 | 0.0667 | 0.1043 | 232 | 0.0694 | 0.0849 | 235 | 0.0738 | 0.1051 |
| shrinkage=0.75 | own history | 112 | 0.0538 | 0.0800 | 117 | 0.0607 | 0.0803 | 120 | 0.0565 | 0.0973 |
| shrinkage=0.75 | transferred | 32 | 0.0462 | 0.1301 | 38 | 0.0446 | 0.0787 | 38 | 0.1133 | 0.1786 |
| shrinkage=0.75 | state-lean fallback | 74 | 0.0950 | 0.1300 | 77 | 0.0948 | 0.0948 | 77 | 0.0812 | 0.0809 |
| shrinkage=1 | all House seats | 218 | 0.0683 | 0.1043 | 232 | 0.0711 | 0.0886 | 235 | 0.0786 | 0.1138 |
| shrinkage=1 | own history | 112 | 0.0576 | 0.0800 | 117 | 0.0645 | 0.0858 | 120 | 0.0585 | 0.1061 |
| shrinkage=1 | transferred | 32 | 0.0408 | 0.1301 | 38 | 0.0398 | 0.0812 | 38 | 0.1383 | 0.2059 |
| shrinkage=1 | state-lean fallback | 74 | 0.0965 | 0.1300 | 77 | 0.0966 | 0.0966 | 77 | 0.0806 | 0.0804 |

The registration says "each seat". Read to the letter, with the unopposed 2024 seats repeated as 100-0, all House seats:

| Assumption | Shares | Model MAE | Own 2024 share MAE |
|---|---:|---:|---:|
| shrinkage=0.25 | 232 | 0.0824 | 0.1196 |
| shrinkage=0.33 | 232 | 0.0790 | 0.1196 |
| shrinkage=0.5 | 232 | 0.0735 | 0.1196 |
| shrinkage=0.75 | 232 | 0.0694 | 0.1196 |
| shrinkage=1 | 232 | 0.0711 | 0.1196 |

House seats with a certified winner: 235 of 435.

Senate seats with a certified winner: 15 of 35. The Senate seat error waits for all of them.

Directional claim (House favoured Democratic at every assumption): `not_evaluable_incomplete_chamber`.

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 235 | 232 | 0.0824 | 0.0787 | 0.2881 | 0.1178 | 0.914 | 0.927 | 0.889 |
| shrinkage=0.33 | House, all | 235 | 232 | 0.0790 | 0.0766 | 0.2805 | 0.1057 | 0.914 | 0.927 | 0.894 |
| shrinkage=0.5 | House, all | 235 | 232 | 0.0735 | 0.0739 | 0.2681 | 0.0888 | 0.918 | 0.927 | 0.898 |
| shrinkage=0.75 | House, all | 235 | 232 | 0.0694 | 0.0738 | 0.2598 | 0.0994 | 0.918 | 0.927 | 0.877 |
| shrinkage=1 | House, all | 235 | 232 | 0.0711 | 0.0786 | 0.2633 | 0.1017 | 0.922 | 0.966 | 0.898 |
| shrinkage=0.25 | Senate | 15 | 15 | 0.0888 | 0.1719 | 0.4918 | 0.2492 | 0.933 | 0.933 | 0.667 |
| shrinkage=0.33 | Senate | 15 | 15 | 0.0905 | 0.1626 | 0.4668 | 0.2752 | 0.933 | 0.933 | 0.733 |
| shrinkage=0.5 | Senate | 15 | 15 | 0.0943 | 0.1449 | 0.4209 | 0.1732 | 0.933 | 0.933 | 0.733 |
| shrinkage=0.75 | Senate | 15 | 15 | 0.1031 | 0.1234 | 0.3668 | 0.1205 | 0.933 | 0.933 | 0.800 |
| shrinkage=1 | Senate | 15 | 15 | 0.1119 | 0.1100 | 0.3324 | 0.1911 | 0.933 | 0.933 | 0.733 |

House seats by what the forecast knew about them:

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | own history | 120 | 117 | 0.0693 | 0.0650 | 0.2513 | 0.1035 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.25 | transferred | 38 | 38 | 0.0720 | 0.0875 | 0.3149 | 0.2114 | 0.974 | 1.000 | 0.895 |
| shrinkage=0.25 | state-lean fallback | 77 | 77 | 0.1074 | 0.0958 | 0.3321 | 0.1559 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.33 | own history | 120 | 117 | 0.0666 | 0.0626 | 0.2420 | 0.1042 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.33 | transferred | 38 | 38 | 0.0660 | 0.0896 | 0.3205 | 0.1520 | 0.974 | 1.000 | 0.921 |
| shrinkage=0.33 | state-lean fallback | 77 | 77 | 0.1041 | 0.0921 | 0.3207 | 0.1436 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.5 | own history | 120 | 117 | 0.0626 | 0.0590 | 0.2258 | 0.0718 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.5 | transferred | 38 | 38 | 0.0552 | 0.0965 | 0.3370 | 0.1985 | 1.000 | 1.000 | 0.947 |
| shrinkage=0.5 | state-lean fallback | 77 | 77 | 0.0991 | 0.0860 | 0.3001 | 0.1598 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.75 | own history | 120 | 117 | 0.0607 | 0.0565 | 0.2115 | 0.0878 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.75 | transferred | 38 | 38 | 0.0446 | 0.1133 | 0.3735 | 0.2087 | 1.000 | 1.000 | 0.816 |
| shrinkage=0.75 | state-lean fallback | 77 | 77 | 0.0948 | 0.0812 | 0.2789 | 0.1175 | 0.857 | 0.857 | 0.857 |
| shrinkage=1 | own history | 120 | 117 | 0.0645 | 0.0585 | 0.2092 | 0.0946 | 0.940 | 0.957 | 0.933 |
| shrinkage=1 | transferred | 38 | 38 | 0.0398 | 0.1383 | 0.4252 | 0.2409 | 1.000 | 1.000 | 0.789 |
| shrinkage=1 | state-lean fallback | 77 | 77 | 0.0966 | 0.0806 | 0.2678 | 0.1082 | 0.857 | 0.961 | 0.896 |

House seats by how races without a real opponent are treated. The first row of each assumption repeats the table above; the share error never uses an uncontested seat.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | uncontested included | 235 | 232 | 0.0824 | 0.0787 | 0.2881 | 0.1178 | 0.914 | 0.927 | 0.889 |
| shrinkage=0.25 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0004 | 0.0004 | - | - | 1.000 |
| shrinkage=0.25 | uncontested excluded | 232 | 232 | 0.0824 | 0.0797 | 0.2918 | 0.1193 | 0.914 | 0.927 | 0.888 |
| shrinkage=0.33 | uncontested included | 235 | 232 | 0.0790 | 0.0766 | 0.2805 | 0.1057 | 0.914 | 0.927 | 0.894 |
| shrinkage=0.33 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0003 | 0.0003 | - | - | 1.000 |
| shrinkage=0.33 | uncontested excluded | 232 | 232 | 0.0790 | 0.0776 | 0.2841 | 0.1070 | 0.914 | 0.927 | 0.892 |
| shrinkage=0.5 | uncontested included | 235 | 232 | 0.0735 | 0.0739 | 0.2681 | 0.0888 | 0.918 | 0.927 | 0.898 |
| shrinkage=0.5 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0002 | 0.0002 | - | - | 1.000 |
| shrinkage=0.5 | uncontested excluded | 232 | 232 | 0.0735 | 0.0749 | 0.2716 | 0.0900 | 0.918 | 0.927 | 0.897 |
| shrinkage=0.75 | uncontested included | 235 | 232 | 0.0694 | 0.0738 | 0.2598 | 0.0994 | 0.918 | 0.927 | 0.877 |
| shrinkage=0.75 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0001 | 0.0000 | - | - | 1.000 |
| shrinkage=0.75 | uncontested excluded | 232 | 232 | 0.0694 | 0.0747 | 0.2631 | 0.1007 | 0.918 | 0.927 | 0.875 |
| shrinkage=1 | uncontested included | 235 | 232 | 0.0711 | 0.0786 | 0.2633 | 0.1017 | 0.922 | 0.966 | 0.898 |
| shrinkage=1 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0000 | 0.0000 | - | - | 1.000 |
| shrinkage=1 | uncontested excluded | 232 | 232 | 0.0711 | 0.0796 | 0.2667 | 0.1030 | 0.922 | 0.966 | 0.897 |

The share figures again, without every race that had only one large party on the ballot. The backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as an opponent here; a row "by votes" appears where counting them changes the seats.

| Assumption | Seats | Shares | MAE | 90% cov. | 95% cov. |
|---|---|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 220 | 0.0684 | 0.959 | 0.973 |
| shrinkage=0.25 | House, all, by votes | 221 | 0.0692 | 0.955 | 0.968 |
| shrinkage=0.25 | own history | 115 | 0.0672 | 0.939 | 0.957 |
| shrinkage=0.25 | transferred | 38 | 0.0720 | 0.974 | 1.000 |
| shrinkage=0.25 | state-lean fallback | 67 | 0.0682 | 0.985 | 0.985 |
| shrinkage=0.25 | Senate | 14 | 0.0666 | 1.000 | 1.000 |
| shrinkage=0.33 | House, all | 220 | 0.0651 | 0.959 | 0.973 |
| shrinkage=0.33 | House, all, by votes | 221 | 0.0659 | 0.955 | 0.968 |
| shrinkage=0.33 | own history | 115 | 0.0646 | 0.939 | 0.957 |
| shrinkage=0.33 | transferred | 38 | 0.0660 | 0.974 | 1.000 |
| shrinkage=0.33 | state-lean fallback | 67 | 0.0654 | 0.985 | 0.985 |
| shrinkage=0.33 | Senate | 14 | 0.0679 | 1.000 | 1.000 |
| shrinkage=0.5 | House, all | 220 | 0.0601 | 0.964 | 0.973 |
| shrinkage=0.5 | House, all, by votes | 221 | 0.0609 | 0.959 | 0.968 |
| shrinkage=0.5 | own history | 115 | 0.0608 | 0.939 | 0.957 |
| shrinkage=0.5 | transferred | 38 | 0.0552 | 1.000 | 1.000 |
| shrinkage=0.5 | state-lean fallback | 67 | 0.0616 | 0.985 | 0.985 |
| shrinkage=0.5 | Senate | 14 | 0.0706 | 1.000 | 1.000 |
| shrinkage=0.75 | House, all | 220 | 0.0568 | 0.964 | 0.968 |
| shrinkage=0.75 | House, all, by votes | 221 | 0.0575 | 0.959 | 0.968 |
| shrinkage=0.75 | own history | 115 | 0.0593 | 0.939 | 0.948 |
| shrinkage=0.75 | transferred | 38 | 0.0446 | 1.000 | 1.000 |
| shrinkage=0.75 | state-lean fallback | 67 | 0.0594 | 0.985 | 0.985 |
| shrinkage=0.75 | Senate | 14 | 0.0782 | 1.000 | 1.000 |
| shrinkage=1 | House, all | 220 | 0.0597 | 0.968 | 0.977 |
| shrinkage=1 | House, all, by votes | 221 | 0.0602 | 0.964 | 0.977 |
| shrinkage=1 | own history | 115 | 0.0635 | 0.948 | 0.957 |
| shrinkage=1 | transferred | 38 | 0.0398 | 1.000 | 1.000 |
| shrinkage=1 | state-lean fallback | 67 | 0.0643 | 0.985 | 1.000 |
| shrinkage=1 | Senate | 14 | 0.0858 | 1.000 | 1.000 |

The comparators named in the registration, each beside the model on the same House seats. The first repeats a seat's own 2024 share and leaves out the seats without an opponent in 2024, whose share would be 100-0; the second uses only the state's lean. The in-sample reference, 0.0787, comes from seats with an earlier result on the same lines, so it belongs beside "own history".

| Assumption | Seats | Shares | Model MAE | Own 2024 share MAE | Shares | Model MAE | State lean MAE | Winners | Model Brier | State lean Brier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | all House seats | 218 | 0.0803 | 0.1043 | 232 | 0.0824 | 0.0930 | 235 | 0.0787 | 0.1038 |
| shrinkage=0.25 | own history | 112 | 0.0633 | 0.0800 | 117 | 0.0693 | 0.0828 | 120 | 0.0650 | 0.0950 |
| shrinkage=0.25 | transferred | 32 | 0.0742 | 0.1301 | 38 | 0.0720 | 0.0952 | 38 | 0.0875 | 0.1491 |
| shrinkage=0.25 | state-lean fallback | 74 | 0.1087 | 0.1300 | 77 | 0.1074 | 0.1074 | 77 | 0.0958 | 0.0954 |
| shrinkage=0.33 | all House seats | 218 | 0.0767 | 0.1043 | 232 | 0.0790 | 0.0904 | 235 | 0.0766 | 0.1025 |
| shrinkage=0.33 | own history | 112 | 0.0604 | 0.0800 | 117 | 0.0666 | 0.0810 | 120 | 0.0626 | 0.0938 |
| shrinkage=0.33 | transferred | 32 | 0.0679 | 0.1301 | 38 | 0.0660 | 0.0917 | 38 | 0.0896 | 0.1515 |
| shrinkage=0.33 | state-lean fallback | 74 | 0.1052 | 0.1300 | 77 | 0.1041 | 0.1041 | 77 | 0.0921 | 0.0917 |
| shrinkage=0.5 | all House seats | 218 | 0.0711 | 0.1043 | 232 | 0.0735 | 0.0871 | 235 | 0.0739 | 0.1016 |
| shrinkage=0.5 | own history | 112 | 0.0561 | 0.0800 | 117 | 0.0626 | 0.0796 | 120 | 0.0590 | 0.0934 |
| shrinkage=0.5 | transferred | 32 | 0.0571 | 0.1301 | 38 | 0.0552 | 0.0855 | 38 | 0.0965 | 0.1595 |
| shrinkage=0.5 | state-lean fallback | 74 | 0.0998 | 0.1300 | 77 | 0.0991 | 0.0991 | 77 | 0.0860 | 0.0857 |
| shrinkage=0.75 | all House seats | 218 | 0.0667 | 0.1043 | 232 | 0.0694 | 0.0849 | 235 | 0.0738 | 0.1051 |
| shrinkage=0.75 | own history | 112 | 0.0538 | 0.0800 | 117 | 0.0607 | 0.0803 | 120 | 0.0565 | 0.0973 |
| shrinkage=0.75 | transferred | 32 | 0.0462 | 0.1301 | 38 | 0.0446 | 0.0787 | 38 | 0.1133 | 0.1786 |
| shrinkage=0.75 | state-lean fallback | 74 | 0.0950 | 0.1300 | 77 | 0.0948 | 0.0948 | 77 | 0.0812 | 0.0809 |
| shrinkage=1 | all House seats | 218 | 0.0683 | 0.1043 | 232 | 0.0711 | 0.0886 | 235 | 0.0786 | 0.1138 |
| shrinkage=1 | own history | 112 | 0.0576 | 0.0800 | 117 | 0.0645 | 0.0858 | 120 | 0.0585 | 0.1061 |
| shrinkage=1 | transferred | 32 | 0.0408 | 0.1301 | 38 | 0.0398 | 0.0812 | 38 | 0.1383 | 0.2059 |
| shrinkage=1 | state-lean fallback | 74 | 0.0965 | 0.1300 | 77 | 0.0966 | 0.0966 | 77 | 0.0806 | 0.0804 |

The registration says "each seat". Read to the letter, with the unopposed 2024 seats repeated as 100-0, all House seats:

| Assumption | Shares | Model MAE | Own 2024 share MAE |
|---|---:|---:|---:|
| shrinkage=0.25 | 232 | 0.0824 | 0.1196 |
| shrinkage=0.33 | 232 | 0.0790 | 0.1196 |
| shrinkage=0.5 | 232 | 0.0735 | 0.1196 |
| shrinkage=0.75 | 232 | 0.0694 | 0.1196 |
| shrinkage=1 | 232 | 0.0711 | 0.1196 |

House seats with a certified winner: 235 of 435.

Senate seats with a certified winner: 15 of 35. The Senate seat error waits for all of them.

Directional claim (House favoured Democratic at every assumption): `not_evaluable_incomplete_chamber`.

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 235 | 232 | 0.0822 | 0.0782 | 0.2866 | 0.1171 | 0.918 | 0.927 | 0.889 |
| shrinkage=0.33 | House, all | 235 | 232 | 0.0788 | 0.0761 | 0.2791 | 0.1051 | 0.918 | 0.927 | 0.894 |
| shrinkage=0.5 | House, all | 235 | 232 | 0.0734 | 0.0734 | 0.2668 | 0.0944 | 0.918 | 0.927 | 0.898 |
| shrinkage=0.75 | House, all | 235 | 232 | 0.0692 | 0.0733 | 0.2587 | 0.0994 | 0.918 | 0.927 | 0.877 |
| shrinkage=1 | House, all | 235 | 232 | 0.0710 | 0.0783 | 0.2624 | 0.1012 | 0.922 | 0.966 | 0.898 |
| shrinkage=0.25 | Senate | 15 | 15 | 0.0887 | 0.1715 | 0.4911 | 0.2489 | 0.933 | 0.933 | 0.667 |
| shrinkage=0.33 | Senate | 15 | 15 | 0.0904 | 0.1623 | 0.4661 | 0.2749 | 0.933 | 0.933 | 0.733 |
| shrinkage=0.5 | Senate | 15 | 15 | 0.0942 | 0.1446 | 0.4203 | 0.1729 | 0.933 | 0.933 | 0.733 |
| shrinkage=0.75 | Senate | 15 | 15 | 0.1030 | 0.1232 | 0.3664 | 0.1203 | 0.933 | 0.933 | 0.800 |
| shrinkage=1 | Senate | 15 | 15 | 0.1118 | 0.1099 | 0.3321 | 0.1909 | 0.933 | 0.933 | 0.733 |

House seats by what the forecast knew about them:

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | own history | 120 | 117 | 0.0693 | 0.0650 | 0.2513 | 0.1035 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.25 | transferred | 38 | 38 | 0.0709 | 0.0841 | 0.3059 | 0.2073 | 1.000 | 1.000 | 0.895 |
| shrinkage=0.25 | state-lean fallback | 77 | 77 | 0.1074 | 0.0958 | 0.3321 | 0.1559 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.33 | own history | 120 | 117 | 0.0666 | 0.0626 | 0.2420 | 0.1042 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.33 | transferred | 38 | 38 | 0.0651 | 0.0863 | 0.3117 | 0.1508 | 1.000 | 1.000 | 0.921 |
| shrinkage=0.33 | state-lean fallback | 77 | 77 | 0.1041 | 0.0921 | 0.3207 | 0.1436 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.5 | own history | 120 | 117 | 0.0626 | 0.0590 | 0.2258 | 0.0718 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.5 | transferred | 38 | 38 | 0.0543 | 0.0934 | 0.3288 | 0.2115 | 1.000 | 1.000 | 0.947 |
| shrinkage=0.5 | state-lean fallback | 77 | 77 | 0.0991 | 0.0860 | 0.3001 | 0.1598 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.75 | own history | 120 | 117 | 0.0607 | 0.0565 | 0.2115 | 0.0878 | 0.932 | 0.949 | 0.908 |
| shrinkage=0.75 | transferred | 38 | 38 | 0.0438 | 0.1106 | 0.3668 | 0.2083 | 1.000 | 1.000 | 0.816 |
| shrinkage=0.75 | state-lean fallback | 77 | 77 | 0.0948 | 0.0812 | 0.2789 | 0.1175 | 0.857 | 0.857 | 0.857 |
| shrinkage=1 | own history | 120 | 117 | 0.0645 | 0.0585 | 0.2092 | 0.0946 | 0.940 | 0.957 | 0.933 |
| shrinkage=1 | transferred | 38 | 38 | 0.0390 | 0.1361 | 0.4196 | 0.2379 | 1.000 | 1.000 | 0.789 |
| shrinkage=1 | state-lean fallback | 77 | 77 | 0.0966 | 0.0806 | 0.2678 | 0.1082 | 0.857 | 0.961 | 0.896 |

House seats by how races without a real opponent are treated. The first row of each assumption repeats the table above; the share error never uses an uncontested seat.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | uncontested included | 235 | 232 | 0.0822 | 0.0782 | 0.2866 | 0.1171 | 0.918 | 0.927 | 0.889 |
| shrinkage=0.25 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0004 | 0.0004 | - | - | 1.000 |
| shrinkage=0.25 | uncontested excluded | 232 | 232 | 0.0822 | 0.0792 | 0.2903 | 0.1186 | 0.918 | 0.927 | 0.888 |
| shrinkage=0.33 | uncontested included | 235 | 232 | 0.0788 | 0.0761 | 0.2791 | 0.1051 | 0.918 | 0.927 | 0.894 |
| shrinkage=0.33 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0003 | 0.0003 | - | - | 1.000 |
| shrinkage=0.33 | uncontested excluded | 232 | 232 | 0.0788 | 0.0771 | 0.2827 | 0.1064 | 0.918 | 0.927 | 0.892 |
| shrinkage=0.5 | uncontested included | 235 | 232 | 0.0734 | 0.0734 | 0.2668 | 0.0944 | 0.918 | 0.927 | 0.898 |
| shrinkage=0.5 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0002 | 0.0002 | - | - | 1.000 |
| shrinkage=0.5 | uncontested excluded | 232 | 232 | 0.0734 | 0.0743 | 0.2702 | 0.0956 | 0.918 | 0.927 | 0.897 |
| shrinkage=0.75 | uncontested included | 235 | 232 | 0.0692 | 0.0733 | 0.2587 | 0.0994 | 0.918 | 0.927 | 0.877 |
| shrinkage=0.75 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0001 | 0.0000 | - | - | 1.000 |
| shrinkage=0.75 | uncontested excluded | 232 | 232 | 0.0692 | 0.0743 | 0.2620 | 0.1006 | 0.918 | 0.927 | 0.875 |
| shrinkage=1 | uncontested included | 235 | 232 | 0.0710 | 0.0783 | 0.2624 | 0.1012 | 0.922 | 0.966 | 0.898 |
| shrinkage=1 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0000 | 0.0000 | - | - | 1.000 |
| shrinkage=1 | uncontested excluded | 232 | 232 | 0.0710 | 0.0793 | 0.2658 | 0.1025 | 0.922 | 0.966 | 0.897 |

The share figures again, without every race that had only one large party on the ballot. The backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as an opponent here; a row "by votes" appears where counting them changes the seats.

| Assumption | Seats | Shares | MAE | 90% cov. | 95% cov. |
|---|---|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 220 | 0.0682 | 0.964 | 0.973 |
| shrinkage=0.25 | House, all, by votes | 221 | 0.0690 | 0.959 | 0.968 |
| shrinkage=0.25 | own history | 115 | 0.0672 | 0.939 | 0.957 |
| shrinkage=0.25 | transferred | 38 | 0.0709 | 1.000 | 1.000 |
| shrinkage=0.25 | state-lean fallback | 67 | 0.0682 | 0.985 | 0.985 |
| shrinkage=0.25 | Senate | 14 | 0.0665 | 1.000 | 1.000 |
| shrinkage=0.33 | House, all | 220 | 0.0649 | 0.964 | 0.973 |
| shrinkage=0.33 | House, all, by votes | 221 | 0.0658 | 0.959 | 0.968 |
| shrinkage=0.33 | own history | 115 | 0.0646 | 0.939 | 0.957 |
| shrinkage=0.33 | transferred | 38 | 0.0651 | 1.000 | 1.000 |
| shrinkage=0.33 | state-lean fallback | 67 | 0.0654 | 0.985 | 0.985 |
| shrinkage=0.33 | Senate | 14 | 0.0678 | 1.000 | 1.000 |
| shrinkage=0.5 | House, all | 220 | 0.0599 | 0.964 | 0.973 |
| shrinkage=0.5 | House, all, by votes | 221 | 0.0607 | 0.959 | 0.968 |
| shrinkage=0.5 | own history | 115 | 0.0608 | 0.939 | 0.957 |
| shrinkage=0.5 | transferred | 38 | 0.0543 | 1.000 | 1.000 |
| shrinkage=0.5 | state-lean fallback | 67 | 0.0616 | 0.985 | 0.985 |
| shrinkage=0.5 | Senate | 14 | 0.0705 | 1.000 | 1.000 |
| shrinkage=0.75 | House, all | 220 | 0.0566 | 0.964 | 0.968 |
| shrinkage=0.75 | House, all, by votes | 221 | 0.0573 | 0.959 | 0.968 |
| shrinkage=0.75 | own history | 115 | 0.0593 | 0.939 | 0.948 |
| shrinkage=0.75 | transferred | 38 | 0.0438 | 1.000 | 1.000 |
| shrinkage=0.75 | state-lean fallback | 67 | 0.0594 | 0.985 | 0.985 |
| shrinkage=0.75 | Senate | 14 | 0.0781 | 1.000 | 1.000 |
| shrinkage=1 | House, all | 220 | 0.0595 | 0.968 | 0.977 |
| shrinkage=1 | House, all, by votes | 221 | 0.0601 | 0.964 | 0.977 |
| shrinkage=1 | own history | 115 | 0.0635 | 0.948 | 0.957 |
| shrinkage=1 | transferred | 38 | 0.0390 | 1.000 | 1.000 |
| shrinkage=1 | state-lean fallback | 67 | 0.0643 | 0.985 | 1.000 |
| shrinkage=1 | Senate | 14 | 0.0857 | 1.000 | 1.000 |

The comparators named in the registration, each beside the model on the same House seats. The first repeats a seat's own 2024 share and leaves out the seats without an opponent in 2024, whose share would be 100-0; the second uses only the state's lean. The in-sample reference, 0.0787, comes from seats with an earlier result on the same lines, so it belongs beside "own history".

| Assumption | Seats | Shares | Model MAE | Own 2024 share MAE | Shares | Model MAE | State lean MAE | Winners | Model Brier | State lean Brier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | all House seats | 218 | 0.0801 | 0.1043 | 232 | 0.0822 | 0.0930 | 235 | 0.0782 | 0.1038 |
| shrinkage=0.25 | own history | 112 | 0.0633 | 0.0800 | 117 | 0.0693 | 0.0828 | 120 | 0.0650 | 0.0950 |
| shrinkage=0.25 | transferred | 32 | 0.0728 | 0.1301 | 38 | 0.0709 | 0.0952 | 38 | 0.0841 | 0.1491 |
| shrinkage=0.25 | state-lean fallback | 74 | 0.1087 | 0.1300 | 77 | 0.1074 | 0.1074 | 77 | 0.0958 | 0.0954 |
| shrinkage=0.33 | all House seats | 218 | 0.0766 | 0.1043 | 232 | 0.0788 | 0.0904 | 235 | 0.0761 | 0.1025 |
| shrinkage=0.33 | own history | 112 | 0.0604 | 0.0800 | 117 | 0.0666 | 0.0810 | 120 | 0.0626 | 0.0938 |
| shrinkage=0.33 | transferred | 32 | 0.0669 | 0.1301 | 38 | 0.0651 | 0.0917 | 38 | 0.0863 | 0.1515 |
| shrinkage=0.33 | state-lean fallback | 74 | 0.1052 | 0.1300 | 77 | 0.1041 | 0.1041 | 77 | 0.0921 | 0.0917 |
| shrinkage=0.5 | all House seats | 218 | 0.0709 | 0.1043 | 232 | 0.0734 | 0.0871 | 235 | 0.0734 | 0.1016 |
| shrinkage=0.5 | own history | 112 | 0.0561 | 0.0800 | 117 | 0.0626 | 0.0796 | 120 | 0.0590 | 0.0934 |
| shrinkage=0.5 | transferred | 32 | 0.0561 | 0.1301 | 38 | 0.0543 | 0.0855 | 38 | 0.0934 | 0.1595 |
| shrinkage=0.5 | state-lean fallback | 74 | 0.0998 | 0.1300 | 77 | 0.0991 | 0.0991 | 77 | 0.0860 | 0.0857 |
| shrinkage=0.75 | all House seats | 218 | 0.0665 | 0.1043 | 232 | 0.0692 | 0.0849 | 235 | 0.0733 | 0.1051 |
| shrinkage=0.75 | own history | 112 | 0.0538 | 0.0800 | 117 | 0.0607 | 0.0803 | 120 | 0.0565 | 0.0973 |
| shrinkage=0.75 | transferred | 32 | 0.0452 | 0.1301 | 38 | 0.0438 | 0.0787 | 38 | 0.1106 | 0.1786 |
| shrinkage=0.75 | state-lean fallback | 74 | 0.0950 | 0.1300 | 77 | 0.0948 | 0.0948 | 77 | 0.0812 | 0.0809 |
| shrinkage=1 | all House seats | 218 | 0.0682 | 0.1043 | 232 | 0.0710 | 0.0886 | 235 | 0.0783 | 0.1138 |
| shrinkage=1 | own history | 112 | 0.0576 | 0.0800 | 117 | 0.0645 | 0.0858 | 120 | 0.0585 | 0.1061 |
| shrinkage=1 | transferred | 32 | 0.0399 | 0.1301 | 38 | 0.0390 | 0.0812 | 38 | 0.1361 | 0.2059 |
| shrinkage=1 | state-lean fallback | 74 | 0.0965 | 0.1300 | 77 | 0.0966 | 0.0966 | 77 | 0.0806 | 0.0804 |

The registration says "each seat". Read to the letter, with the unopposed 2024 seats repeated as 100-0, all House seats:

| Assumption | Shares | Model MAE | Own 2024 share MAE |
|---|---:|---:|---:|
| shrinkage=0.25 | 232 | 0.0822 | 0.1196 |
| shrinkage=0.33 | 232 | 0.0788 | 0.1196 |
| shrinkage=0.5 | 232 | 0.0734 | 0.1196 |
| shrinkage=0.75 | 232 | 0.0692 | 0.1196 |
| shrinkage=1 | 232 | 0.0710 | 0.1196 |

House seats with a certified winner: 235 of 435.

Senate seats with a certified winner: 15 of 35. The Senate seat error waits for all of them.

Directional claim (House favoured Democratic at every assumption): `not_evaluable_incomplete_chamber`.

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

A scenario, scored for information only: nothing here counts for or against it.

## Texas Senate polls

For information only. Status: scored. Certified share 0.5619; error of the poll averages: half_life_21d_all 0.0492, half_life_21d_likely_voters_only 0.0494, half_life_10d_all 0.0475, half_life_10d_likely_voters_only 0.0475.

# Interim scorecard, as of 2026-12-26

Scores on seats certified by the as-of date only. Not a verdict on any run: the certified subset is not a random sample of seats, and chamber-level error and the registered failure condition are not evaluable until every House seat is scoreable.

Seats observed: 470 in 50 states. **Certified and scoreable: 258** (AK, AL, AZ, CA, CO, HI, ID, IL, KS, MA, MD, MN, MO, NC, ND, NE, NM, NV, OR, RI, SC, SD, TX, UT, VA, VT, WA, WY). Ledger snapshots used: 41.

Every assumption is shown and none is preferred. MAE is the mean error of the two-party Democratic share; Brier, log score and ECE (calibration over ten bins) judge the win probability; lower is better for all four. The coverage columns should be near 0.90 and 0.95. "Called" is the part of the winners called right; it is not a registered measure. The calibration curves and the other figures of the comparators are in the JSON file beside this page.

**Not counted:** the state is certified, but the outcome of the seat is open: MN-01.

## preregistration_2026-11-03

scored holdout (sealed 2026-09-30). sealed registration: digest verified.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 240 | 237 | 0.0873 | 0.0851 | 0.3068 | 0.0978 | 0.911 | 0.924 | 0.896 |
| shrinkage=0.33 | House, all | 240 | 237 | 0.0841 | 0.0831 | 0.2994 | 0.1022 | 0.907 | 0.924 | 0.892 |
| shrinkage=0.5 | House, all | 240 | 237 | 0.0789 | 0.0798 | 0.2870 | 0.0628 | 0.907 | 0.924 | 0.892 |
| shrinkage=0.75 | House, all | 240 | 237 | 0.0739 | 0.0780 | 0.2756 | 0.1078 | 0.916 | 0.928 | 0.892 |
| shrinkage=1 | House, all | 240 | 237 | 0.0731 | 0.0799 | 0.2730 | 0.0848 | 0.924 | 0.966 | 0.892 |
| shrinkage=0.25 | Senate | 18 | 18 | 0.1286 | 0.1597 | 0.4512 | 0.2545 | 0.833 | 0.833 | 0.722 |
| shrinkage=0.33 | Senate | 18 | 18 | 0.1300 | 0.1525 | 0.4319 | 0.2474 | 0.833 | 0.833 | 0.722 |
| shrinkage=0.5 | Senate | 18 | 18 | 0.1335 | 0.1380 | 0.3949 | 0.2106 | 0.833 | 0.833 | 0.722 |
| shrinkage=0.75 | Senate | 18 | 18 | 0.1406 | 0.1187 | 0.3506 | 0.2129 | 0.833 | 0.833 | 0.722 |
| shrinkage=1 | Senate | 18 | 18 | 0.1485 | 0.1050 | 0.3216 | 0.2404 | 0.833 | 0.833 | 0.778 |

House seats by what the forecast knew about them:

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | own history | 125 | 122 | 0.0690 | 0.0638 | 0.2487 | 0.0864 | 0.943 | 0.951 | 0.912 |
| shrinkage=0.25 | state-lean fallback | 115 | 115 | 0.1067 | 0.1084 | 0.3700 | 0.1861 | 0.878 | 0.896 | 0.878 |
| shrinkage=0.25 | - of which Texas | 38 | 38 | 0.0996 | 0.1152 | 0.4071 | 0.2036 | 0.921 | 0.974 | 0.921 |
| shrinkage=0.25 | - of which other states | 77 | 77 | 0.1102 | 0.1050 | 0.3517 | 0.1815 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.33 | own history | 125 | 122 | 0.0663 | 0.0617 | 0.2400 | 0.0943 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.33 | state-lean fallback | 115 | 115 | 0.1029 | 0.1063 | 0.3640 | 0.1727 | 0.878 | 0.896 | 0.870 |
| shrinkage=0.33 | - of which Texas | 38 | 38 | 0.0951 | 0.1164 | 0.4108 | 0.2081 | 0.921 | 0.974 | 0.921 |
| shrinkage=0.33 | - of which other states | 77 | 77 | 0.1067 | 0.1014 | 0.3409 | 0.1577 | 0.857 | 0.857 | 0.844 |
| shrinkage=0.5 | own history | 125 | 122 | 0.0622 | 0.0581 | 0.2255 | 0.0784 | 0.934 | 0.943 | 0.912 |
| shrinkage=0.5 | state-lean fallback | 115 | 115 | 0.0966 | 0.1034 | 0.3538 | 0.1085 | 0.878 | 0.904 | 0.870 |
| shrinkage=0.5 | - of which Texas | 38 | 38 | 0.0863 | 0.1208 | 0.4215 | 0.2186 | 0.921 | 1.000 | 0.921 |
| shrinkage=0.5 | - of which other states | 77 | 77 | 0.1017 | 0.0948 | 0.3204 | 0.1371 | 0.857 | 0.857 | 0.844 |
| shrinkage=0.75 | own history | 125 | 122 | 0.0596 | 0.0552 | 0.2108 | 0.0876 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.75 | state-lean fallback | 115 | 115 | 0.0891 | 0.1028 | 0.3461 | 0.1526 | 0.896 | 0.904 | 0.870 |
| shrinkage=0.75 | - of which Texas | 38 | 38 | 0.0748 | 0.1328 | 0.4462 | 0.2373 | 0.974 | 1.000 | 0.921 |
| shrinkage=0.75 | - of which other states | 77 | 77 | 0.0962 | 0.0880 | 0.2967 | 0.1109 | 0.857 | 0.857 | 0.844 |
| shrinkage=1 | own history | 125 | 122 | 0.0615 | 0.0552 | 0.2042 | 0.0645 | 0.943 | 0.951 | 0.912 |
| shrinkage=1 | state-lean fallback | 115 | 115 | 0.0854 | 0.1068 | 0.3478 | 0.1269 | 0.904 | 0.983 | 0.870 |
| shrinkage=1 | - of which Texas | 38 | 38 | 0.0687 | 0.1513 | 0.4817 | 0.2592 | 1.000 | 1.000 | 0.921 |
| shrinkage=1 | - of which other states | 77 | 77 | 0.0937 | 0.0849 | 0.2817 | 0.1152 | 0.857 | 0.974 | 0.844 |

House seats by how races without a real opponent are treated. The first row of each assumption repeats the table above; the share error never uses an uncontested seat.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | uncontested included | 240 | 237 | 0.0873 | 0.0851 | 0.3068 | 0.0978 | 0.911 | 0.924 | 0.896 |
| shrinkage=0.25 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0004 | 0.0004 | - | - | 1.000 |
| shrinkage=0.25 | uncontested excluded | 237 | 237 | 0.0873 | 0.0862 | 0.3107 | 0.0991 | 0.911 | 0.924 | 0.895 |
| shrinkage=0.33 | uncontested included | 240 | 237 | 0.0841 | 0.0831 | 0.2994 | 0.1022 | 0.907 | 0.924 | 0.892 |
| shrinkage=0.33 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0003 | 0.0003 | - | - | 1.000 |
| shrinkage=0.33 | uncontested excluded | 237 | 237 | 0.0841 | 0.0841 | 0.3032 | 0.1035 | 0.907 | 0.924 | 0.890 |
| shrinkage=0.5 | uncontested included | 240 | 237 | 0.0789 | 0.0798 | 0.2870 | 0.0628 | 0.907 | 0.924 | 0.892 |
| shrinkage=0.5 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0002 | 0.0002 | - | - | 1.000 |
| shrinkage=0.5 | uncontested excluded | 237 | 237 | 0.0789 | 0.0808 | 0.2906 | 0.0636 | 0.907 | 0.924 | 0.890 |
| shrinkage=0.75 | uncontested included | 240 | 237 | 0.0739 | 0.0780 | 0.2756 | 0.1078 | 0.916 | 0.928 | 0.892 |
| shrinkage=0.75 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0001 | 0.0001 | - | - | 1.000 |
| shrinkage=0.75 | uncontested excluded | 237 | 237 | 0.0739 | 0.0790 | 0.2791 | 0.1091 | 0.916 | 0.928 | 0.890 |
| shrinkage=1 | uncontested included | 240 | 237 | 0.0731 | 0.0799 | 0.2730 | 0.0848 | 0.924 | 0.966 | 0.892 |
| shrinkage=1 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0000 | 0.0000 | - | - | 1.000 |
| shrinkage=1 | uncontested excluded | 237 | 237 | 0.0731 | 0.0809 | 0.2765 | 0.0859 | 0.924 | 0.966 | 0.890 |

The share figures again, without every race that had only one large party on the ballot. The backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as an opponent here; a row "by votes" appears where counting them changes the seats.

| Assumption | Seats | Shares | MAE | 90% cov. | 95% cov. |
|---|---|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 225 | 0.0744 | 0.956 | 0.969 |
| shrinkage=0.25 | House, all, by votes | 226 | 0.0752 | 0.951 | 0.965 |
| shrinkage=0.25 | own history | 120 | 0.0669 | 0.950 | 0.958 |
| shrinkage=0.25 | state-lean fallback | 105 | 0.0829 | 0.962 | 0.981 |
| shrinkage=0.25 | - of which Texas | 38 | 0.0996 | 0.921 | 0.974 |
| shrinkage=0.25 | - of which other states | 67 | 0.0735 | 0.985 | 0.985 |
| shrinkage=0.25 | Senate | 15 | 0.0802 | 1.000 | 1.000 |
| shrinkage=0.33 | House, all | 225 | 0.0713 | 0.951 | 0.969 |
| shrinkage=0.33 | House, all, by votes | 226 | 0.0721 | 0.947 | 0.965 |
| shrinkage=0.33 | own history | 120 | 0.0643 | 0.942 | 0.958 |
| shrinkage=0.33 | state-lean fallback | 105 | 0.0793 | 0.962 | 0.981 |
| shrinkage=0.33 | - of which Texas | 38 | 0.0951 | 0.921 | 0.974 |
| shrinkage=0.33 | - of which other states | 67 | 0.0703 | 0.985 | 0.985 |
| shrinkage=0.33 | Senate | 15 | 0.0804 | 1.000 | 1.000 |
| shrinkage=0.5 | House, all | 225 | 0.0665 | 0.951 | 0.969 |
| shrinkage=0.5 | House, all, by votes | 226 | 0.0672 | 0.947 | 0.965 |
| shrinkage=0.5 | own history | 120 | 0.0604 | 0.942 | 0.950 |
| shrinkage=0.5 | state-lean fallback | 105 | 0.0734 | 0.962 | 0.990 |
| shrinkage=0.5 | - of which Texas | 38 | 0.0863 | 0.921 | 1.000 |
| shrinkage=0.5 | - of which other states | 67 | 0.0662 | 0.985 | 0.985 |
| shrinkage=0.5 | Senate | 15 | 0.0815 | 1.000 | 1.000 |
| shrinkage=0.75 | House, all | 225 | 0.0622 | 0.960 | 0.969 |
| shrinkage=0.75 | House, all, by votes | 226 | 0.0628 | 0.956 | 0.969 |
| shrinkage=0.75 | own history | 120 | 0.0580 | 0.942 | 0.950 |
| shrinkage=0.75 | state-lean fallback | 105 | 0.0669 | 0.981 | 0.990 |
| shrinkage=0.75 | - of which Texas | 38 | 0.0748 | 0.974 | 1.000 |
| shrinkage=0.75 | - of which other states | 67 | 0.0624 | 0.985 | 0.985 |
| shrinkage=0.75 | Senate | 15 | 0.0853 | 1.000 | 1.000 |
| shrinkage=1 | House, all | 225 | 0.0622 | 0.969 | 0.969 |
| shrinkage=1 | House, all, by votes | 226 | 0.0628 | 0.965 | 0.969 |
| shrinkage=1 | own history | 120 | 0.0604 | 0.950 | 0.950 |
| shrinkage=1 | state-lean fallback | 105 | 0.0644 | 0.990 | 0.990 |
| shrinkage=1 | - of which Texas | 38 | 0.0687 | 1.000 | 1.000 |
| shrinkage=1 | - of which other states | 67 | 0.0619 | 0.985 | 0.985 |
| shrinkage=1 | Senate | 15 | 0.0900 | 1.000 | 1.000 |

The comparators named in the registration, each beside the model on the same House seats. The first repeats a seat's own 2024 share and leaves out the seats without an opponent in 2024, whose share would be 100-0; the second uses only the state's lean. The in-sample reference, 0.0787, comes from seats with an earlier result on the same lines, so it belongs beside "own history".

| Assumption | Seats | Shares | Model MAE | Own 2024 share MAE | Shares | Model MAE | State lean MAE | Winners | Model Brier | State lean Brier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | all House seats | 223 | 0.0853 | 0.1034 | 237 | 0.0873 | 0.0938 | 240 | 0.0851 | 0.0999 |
| shrinkage=0.25 | own history | 117 | 0.0632 | 0.0793 | 122 | 0.0690 | 0.0817 | 125 | 0.0638 | 0.0923 |
| shrinkage=0.25 | state-lean fallback | 106 | 0.1096 | 0.1300 | 115 | 0.1067 | 0.1067 | 115 | 0.1084 | 0.1081 |
| shrinkage=0.25 | - of which Texas | 32 | 0.1047 | 0.1301 | 38 | 0.0996 | 0.0996 | 38 | 0.1152 | 0.1153 |
| shrinkage=0.25 | - of which other states | 74 | 0.1117 | 0.1300 | 77 | 0.1102 | 0.1102 | 77 | 0.1050 | 0.1046 |
| shrinkage=0.33 | all House seats | 223 | 0.0818 | 0.1034 | 237 | 0.0841 | 0.0911 | 240 | 0.0831 | 0.0983 |
| shrinkage=0.33 | own history | 117 | 0.0604 | 0.0793 | 122 | 0.0663 | 0.0801 | 125 | 0.0617 | 0.0911 |
| shrinkage=0.33 | state-lean fallback | 106 | 0.1054 | 0.1300 | 115 | 0.1029 | 0.1029 | 115 | 0.1063 | 0.1060 |
| shrinkage=0.33 | - of which Texas | 32 | 0.0993 | 0.1301 | 38 | 0.0951 | 0.0951 | 38 | 0.1164 | 0.1164 |
| shrinkage=0.33 | - of which other states | 74 | 0.1080 | 0.1300 | 77 | 0.1067 | 0.1067 | 77 | 0.1014 | 0.1009 |
| shrinkage=0.5 | all House seats | 223 | 0.0761 | 0.1034 | 237 | 0.0789 | 0.0870 | 240 | 0.0798 | 0.0963 |
| shrinkage=0.5 | own history | 117 | 0.0560 | 0.0793 | 122 | 0.0622 | 0.0780 | 125 | 0.0581 | 0.0901 |
| shrinkage=0.5 | state-lean fallback | 106 | 0.0982 | 0.1300 | 115 | 0.0966 | 0.0966 | 115 | 0.1034 | 0.1031 |
| shrinkage=0.5 | - of which Texas | 32 | 0.0881 | 0.1301 | 38 | 0.0863 | 0.0863 | 38 | 0.1208 | 0.1210 |
| shrinkage=0.5 | - of which other states | 74 | 0.1026 | 0.1300 | 77 | 0.1017 | 0.1017 | 77 | 0.0948 | 0.0943 |
| shrinkage=0.75 | all House seats | 223 | 0.0704 | 0.1034 | 237 | 0.0739 | 0.0835 | 240 | 0.0780 | 0.0972 |
| shrinkage=0.75 | own history | 117 | 0.0531 | 0.0793 | 122 | 0.0596 | 0.0782 | 125 | 0.0552 | 0.0921 |
| shrinkage=0.75 | state-lean fallback | 106 | 0.0895 | 0.1300 | 115 | 0.0891 | 0.0891 | 115 | 0.1028 | 0.1027 |
| shrinkage=0.75 | - of which Texas | 32 | 0.0732 | 0.1301 | 38 | 0.0748 | 0.0748 | 38 | 0.1328 | 0.1332 |
| shrinkage=0.75 | - of which other states | 74 | 0.0966 | 0.1300 | 77 | 0.0962 | 0.0962 | 77 | 0.0880 | 0.0877 |
| shrinkage=1 | all House seats | 223 | 0.0691 | 0.1034 | 237 | 0.0731 | 0.0831 | 240 | 0.0799 | 0.1023 |
| shrinkage=1 | own history | 117 | 0.0549 | 0.0793 | 122 | 0.0615 | 0.0810 | 125 | 0.0552 | 0.0982 |
| shrinkage=1 | state-lean fallback | 106 | 0.0848 | 0.1300 | 115 | 0.0854 | 0.0854 | 115 | 0.1068 | 0.1068 |
| shrinkage=1 | - of which Texas | 32 | 0.0642 | 0.1301 | 38 | 0.0687 | 0.0687 | 38 | 0.1513 | 0.1518 |
| shrinkage=1 | - of which other states | 74 | 0.0937 | 0.1300 | 77 | 0.0937 | 0.0937 | 77 | 0.0849 | 0.0846 |

The registration says "each seat". Read to the letter, with the unopposed 2024 seats repeated as 100-0, all House seats:

| Assumption | Shares | Model MAE | Own 2024 share MAE |
|---|---:|---:|---:|
| shrinkage=0.25 | 237 | 0.0873 | 0.1184 |
| shrinkage=0.33 | 237 | 0.0841 | 0.1184 |
| shrinkage=0.5 | 237 | 0.0789 | 0.1184 |
| shrinkage=0.75 | 237 | 0.0739 | 0.1184 |
| shrinkage=1 | 237 | 0.0731 | 0.1184 |

House seats with a certified winner: 240 of 435.

Senate seats with a certified winner: 18 of 33. This run made no forecast for the special elections in FL and OH. The Senate seat error waits for all of them.

Directional claim (House favoured Democratic at every assumption): `not_evaluable_incomplete_chamber`.

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-22

comparison: last refresh before the Senate specification change. frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 240 | 237 | 0.0814 | 0.0772 | 0.2835 | 0.1158 | 0.916 | 0.928 | 0.892 |
| shrinkage=0.33 | House, all | 240 | 237 | 0.0780 | 0.0752 | 0.2762 | 0.1045 | 0.916 | 0.928 | 0.896 |
| shrinkage=0.5 | House, all | 240 | 237 | 0.0726 | 0.0725 | 0.2643 | 0.0872 | 0.920 | 0.928 | 0.900 |
| shrinkage=0.75 | House, all | 240 | 237 | 0.0688 | 0.0725 | 0.2566 | 0.0994 | 0.920 | 0.928 | 0.879 |
| shrinkage=1 | House, all | 240 | 237 | 0.0708 | 0.0775 | 0.2608 | 0.1023 | 0.924 | 0.966 | 0.900 |
| shrinkage=0.25 | Senate | 18 | 18 | 0.1097 | 0.1389 | 0.4231 | 0.2296 | 0.833 | 0.833 | 0.833 |
| shrinkage=0.33 | Senate | 18 | 18 | 0.1123 | 0.1333 | 0.4067 | 0.2529 | 0.833 | 0.833 | 0.833 |
| shrinkage=0.5 | Senate | 18 | 18 | 0.1183 | 0.1236 | 0.3781 | 0.1752 | 0.833 | 0.833 | 0.778 |
| shrinkage=0.75 | Senate | 18 | 18 | 0.1330 | 0.1146 | 0.3502 | 0.1685 | 0.833 | 0.833 | 0.778 |
| shrinkage=1 | Senate | 18 | 18 | 0.1507 | 0.1124 | 0.3392 | 0.2011 | 0.833 | 0.833 | 0.722 |

House seats by what the forecast knew about them:

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | own history | 125 | 122 | 0.0679 | 0.0626 | 0.2441 | 0.1004 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.25 | transferred | 38 | 38 | 0.0720 | 0.0875 | 0.3149 | 0.2114 | 0.974 | 1.000 | 0.895 |
| shrinkage=0.25 | state-lean fallback | 77 | 77 | 0.1074 | 0.0958 | 0.3321 | 0.1559 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.33 | own history | 125 | 122 | 0.0652 | 0.0603 | 0.2353 | 0.1008 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.33 | transferred | 38 | 38 | 0.0660 | 0.0896 | 0.3205 | 0.1520 | 0.974 | 1.000 | 0.921 |
| shrinkage=0.33 | state-lean fallback | 77 | 77 | 0.1041 | 0.0921 | 0.3207 | 0.1436 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.5 | own history | 125 | 122 | 0.0613 | 0.0569 | 0.2201 | 0.0694 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.5 | transferred | 38 | 38 | 0.0552 | 0.0965 | 0.3370 | 0.1985 | 1.000 | 1.000 | 0.947 |
| shrinkage=0.5 | state-lean fallback | 77 | 77 | 0.0991 | 0.0860 | 0.3001 | 0.1598 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.75 | own history | 125 | 122 | 0.0599 | 0.0548 | 0.2073 | 0.0883 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.75 | transferred | 38 | 38 | 0.0446 | 0.1133 | 0.3735 | 0.2087 | 1.000 | 1.000 | 0.816 |
| shrinkage=0.75 | state-lean fallback | 77 | 77 | 0.0948 | 0.0812 | 0.2789 | 0.1175 | 0.857 | 0.857 | 0.857 |
| shrinkage=1 | own history | 125 | 122 | 0.0641 | 0.0571 | 0.2066 | 0.0960 | 0.943 | 0.959 | 0.936 |
| shrinkage=1 | transferred | 38 | 38 | 0.0398 | 0.1383 | 0.4252 | 0.2409 | 1.000 | 1.000 | 0.789 |
| shrinkage=1 | state-lean fallback | 77 | 77 | 0.0966 | 0.0806 | 0.2678 | 0.1082 | 0.857 | 0.961 | 0.896 |

House seats by how races without a real opponent are treated. The first row of each assumption repeats the table above; the share error never uses an uncontested seat.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | uncontested included | 240 | 237 | 0.0814 | 0.0772 | 0.2835 | 0.1158 | 0.916 | 0.928 | 0.892 |
| shrinkage=0.25 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0004 | 0.0004 | - | - | 1.000 |
| shrinkage=0.25 | uncontested excluded | 237 | 237 | 0.0814 | 0.0781 | 0.2871 | 0.1173 | 0.916 | 0.928 | 0.890 |
| shrinkage=0.33 | uncontested included | 240 | 237 | 0.0780 | 0.0752 | 0.2762 | 0.1045 | 0.916 | 0.928 | 0.896 |
| shrinkage=0.33 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0003 | 0.0003 | - | - | 1.000 |
| shrinkage=0.33 | uncontested excluded | 237 | 237 | 0.0780 | 0.0761 | 0.2797 | 0.1058 | 0.916 | 0.928 | 0.895 |
| shrinkage=0.5 | uncontested included | 240 | 237 | 0.0726 | 0.0725 | 0.2643 | 0.0872 | 0.920 | 0.928 | 0.900 |
| shrinkage=0.5 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0002 | 0.0002 | - | - | 1.000 |
| shrinkage=0.5 | uncontested excluded | 237 | 237 | 0.0726 | 0.0734 | 0.2676 | 0.0883 | 0.920 | 0.928 | 0.899 |
| shrinkage=0.75 | uncontested included | 240 | 237 | 0.0688 | 0.0725 | 0.2566 | 0.0994 | 0.920 | 0.928 | 0.879 |
| shrinkage=0.75 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0001 | 0.0000 | - | - | 1.000 |
| shrinkage=0.75 | uncontested excluded | 237 | 237 | 0.0688 | 0.0734 | 0.2599 | 0.1007 | 0.920 | 0.928 | 0.878 |
| shrinkage=1 | uncontested included | 240 | 237 | 0.0708 | 0.0775 | 0.2608 | 0.1023 | 0.924 | 0.966 | 0.900 |
| shrinkage=1 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0000 | 0.0000 | - | - | 1.000 |
| shrinkage=1 | uncontested excluded | 237 | 237 | 0.0708 | 0.0785 | 0.2641 | 0.1036 | 0.924 | 0.966 | 0.899 |

The share figures again, without every race that had only one large party on the ballot. The backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as an opponent here; a row "by votes" appears where counting them changes the seats.

| Assumption | Seats | Shares | MAE | 90% cov. | 95% cov. |
|---|---|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 225 | 0.0676 | 0.960 | 0.973 |
| shrinkage=0.25 | House, all, by votes | 226 | 0.0684 | 0.956 | 0.969 |
| shrinkage=0.25 | own history | 120 | 0.0659 | 0.942 | 0.958 |
| shrinkage=0.25 | transferred | 38 | 0.0720 | 0.974 | 1.000 |
| shrinkage=0.25 | state-lean fallback | 67 | 0.0682 | 0.985 | 0.985 |
| shrinkage=0.25 | Senate | 15 | 0.0576 | 1.000 | 1.000 |
| shrinkage=0.33 | House, all | 225 | 0.0644 | 0.960 | 0.973 |
| shrinkage=0.33 | House, all, by votes | 226 | 0.0652 | 0.956 | 0.969 |
| shrinkage=0.33 | own history | 120 | 0.0633 | 0.942 | 0.958 |
| shrinkage=0.33 | transferred | 38 | 0.0660 | 0.974 | 1.000 |
| shrinkage=0.33 | state-lean fallback | 67 | 0.0654 | 0.985 | 0.985 |
| shrinkage=0.33 | Senate | 15 | 0.0591 | 1.000 | 1.000 |
| shrinkage=0.5 | House, all | 225 | 0.0594 | 0.964 | 0.973 |
| shrinkage=0.5 | House, all, by votes | 226 | 0.0602 | 0.960 | 0.969 |
| shrinkage=0.5 | own history | 120 | 0.0596 | 0.942 | 0.958 |
| shrinkage=0.5 | transferred | 38 | 0.0552 | 1.000 | 1.000 |
| shrinkage=0.5 | state-lean fallback | 67 | 0.0616 | 0.985 | 0.985 |
| shrinkage=0.5 | Senate | 15 | 0.0627 | 1.000 | 1.000 |
| shrinkage=0.75 | House, all | 225 | 0.0565 | 0.964 | 0.969 |
| shrinkage=0.75 | House, all, by votes | 226 | 0.0571 | 0.960 | 0.969 |
| shrinkage=0.75 | own history | 120 | 0.0586 | 0.942 | 0.950 |
| shrinkage=0.75 | transferred | 38 | 0.0446 | 1.000 | 1.000 |
| shrinkage=0.75 | state-lean fallback | 67 | 0.0594 | 0.985 | 0.985 |
| shrinkage=0.75 | Senate | 15 | 0.0750 | 1.000 | 1.000 |
| shrinkage=1 | House, all | 225 | 0.0596 | 0.969 | 0.978 |
| shrinkage=1 | House, all, by votes | 226 | 0.0601 | 0.965 | 0.978 |
| shrinkage=1 | own history | 120 | 0.0632 | 0.950 | 0.958 |
| shrinkage=1 | transferred | 38 | 0.0398 | 1.000 | 1.000 |
| shrinkage=1 | state-lean fallback | 67 | 0.0643 | 0.985 | 1.000 |
| shrinkage=1 | Senate | 15 | 0.0909 | 1.000 | 1.000 |

The comparators named in the registration, each beside the model on the same House seats. The first repeats a seat's own 2024 share and leaves out the seats without an opponent in 2024, whose share would be 100-0; the second uses only the state's lean. The in-sample reference, 0.0787, comes from seats with an earlier result on the same lines, so it belongs beside "own history".

| Assumption | Seats | Shares | Model MAE | Own 2024 share MAE | Shares | Model MAE | State lean MAE | Winners | Model Brier | State lean Brier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | all House seats | 223 | 0.0793 | 0.1034 | 237 | 0.0814 | 0.0920 | 240 | 0.0772 | 0.1022 |
| shrinkage=0.25 | own history | 117 | 0.0620 | 0.0793 | 122 | 0.0679 | 0.0813 | 125 | 0.0626 | 0.0922 |
| shrinkage=0.25 | transferred | 32 | 0.0742 | 0.1301 | 38 | 0.0720 | 0.0952 | 38 | 0.0875 | 0.1491 |
| shrinkage=0.25 | state-lean fallback | 74 | 0.1087 | 0.1300 | 77 | 0.1074 | 0.1074 | 77 | 0.0958 | 0.0954 |
| shrinkage=0.33 | all House seats | 223 | 0.0757 | 0.1034 | 237 | 0.0780 | 0.0895 | 240 | 0.0752 | 0.1009 |
| shrinkage=0.33 | own history | 117 | 0.0592 | 0.0793 | 122 | 0.0652 | 0.0797 | 125 | 0.0603 | 0.0911 |
| shrinkage=0.33 | transferred | 32 | 0.0679 | 0.1301 | 38 | 0.0660 | 0.0917 | 38 | 0.0896 | 0.1515 |
| shrinkage=0.33 | state-lean fallback | 74 | 0.1052 | 0.1300 | 77 | 0.1041 | 0.1041 | 77 | 0.0921 | 0.0917 |
| shrinkage=0.5 | all House seats | 223 | 0.0702 | 0.1034 | 237 | 0.0726 | 0.0863 | 240 | 0.0725 | 0.1001 |
| shrinkage=0.5 | own history | 117 | 0.0550 | 0.0793 | 122 | 0.0613 | 0.0785 | 125 | 0.0569 | 0.0909 |
| shrinkage=0.5 | transferred | 32 | 0.0571 | 0.1301 | 38 | 0.0552 | 0.0855 | 38 | 0.0965 | 0.1595 |
| shrinkage=0.5 | state-lean fallback | 74 | 0.0998 | 0.1300 | 77 | 0.0991 | 0.0991 | 77 | 0.0860 | 0.0857 |
| shrinkage=0.75 | all House seats | 223 | 0.0661 | 0.1034 | 237 | 0.0688 | 0.0842 | 240 | 0.0725 | 0.1038 |
| shrinkage=0.75 | own history | 117 | 0.0533 | 0.0793 | 122 | 0.0599 | 0.0793 | 125 | 0.0548 | 0.0951 |
| shrinkage=0.75 | transferred | 32 | 0.0462 | 0.1301 | 38 | 0.0446 | 0.0787 | 38 | 0.1133 | 0.1786 |
| shrinkage=0.75 | state-lean fallback | 74 | 0.0950 | 0.1300 | 77 | 0.0948 | 0.0948 | 77 | 0.0812 | 0.0809 |
| shrinkage=1 | all House seats | 223 | 0.0681 | 0.1034 | 237 | 0.0708 | 0.0880 | 240 | 0.0775 | 0.1127 |
| shrinkage=1 | own history | 117 | 0.0575 | 0.0793 | 122 | 0.0641 | 0.0848 | 125 | 0.0571 | 0.1042 |
| shrinkage=1 | transferred | 32 | 0.0408 | 0.1301 | 38 | 0.0398 | 0.0812 | 38 | 0.1383 | 0.2059 |
| shrinkage=1 | state-lean fallback | 74 | 0.0965 | 0.1300 | 77 | 0.0966 | 0.0966 | 77 | 0.0806 | 0.0804 |

The registration says "each seat". Read to the letter, with the unopposed 2024 seats repeated as 100-0, all House seats:

| Assumption | Shares | Model MAE | Own 2024 share MAE |
|---|---:|---:|---:|
| shrinkage=0.25 | 237 | 0.0814 | 0.1184 |
| shrinkage=0.33 | 237 | 0.0780 | 0.1184 |
| shrinkage=0.5 | 237 | 0.0726 | 0.1184 |
| shrinkage=0.75 | 237 | 0.0688 | 0.1184 |
| shrinkage=1 | 237 | 0.0708 | 0.1184 |

House seats with a certified winner: 240 of 435.

Senate seats with a certified winner: 18 of 35. The Senate seat error waits for all of them.

Directional claim (House favoured Democratic at every assumption): `not_evaluable_incomplete_chamber`.

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## refresh_2026-10-29

comparison: final pre-election refresh (v1_open_seat_holder). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 240 | 237 | 0.0814 | 0.0772 | 0.2835 | 0.1158 | 0.916 | 0.928 | 0.892 |
| shrinkage=0.33 | House, all | 240 | 237 | 0.0780 | 0.0752 | 0.2762 | 0.1045 | 0.916 | 0.928 | 0.896 |
| shrinkage=0.5 | House, all | 240 | 237 | 0.0726 | 0.0725 | 0.2643 | 0.0872 | 0.920 | 0.928 | 0.900 |
| shrinkage=0.75 | House, all | 240 | 237 | 0.0688 | 0.0725 | 0.2566 | 0.0994 | 0.920 | 0.928 | 0.879 |
| shrinkage=1 | House, all | 240 | 237 | 0.0708 | 0.0775 | 0.2608 | 0.1023 | 0.924 | 0.966 | 0.900 |
| shrinkage=0.25 | Senate | 18 | 18 | 0.1148 | 0.1456 | 0.4300 | 0.2265 | 0.833 | 0.833 | 0.722 |
| shrinkage=0.33 | Senate | 18 | 18 | 0.1170 | 0.1383 | 0.4106 | 0.2494 | 0.833 | 0.833 | 0.778 |
| shrinkage=0.5 | Senate | 18 | 18 | 0.1232 | 0.1248 | 0.3764 | 0.1459 | 0.833 | 0.833 | 0.778 |
| shrinkage=0.75 | Senate | 18 | 18 | 0.1349 | 0.1099 | 0.3393 | 0.1298 | 0.833 | 0.833 | 0.833 |
| shrinkage=1 | Senate | 18 | 18 | 0.1467 | 0.1034 | 0.3213 | 0.1961 | 0.833 | 0.833 | 0.778 |

House seats by what the forecast knew about them:

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | own history | 125 | 122 | 0.0679 | 0.0626 | 0.2441 | 0.1004 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.25 | transferred | 38 | 38 | 0.0720 | 0.0875 | 0.3149 | 0.2114 | 0.974 | 1.000 | 0.895 |
| shrinkage=0.25 | state-lean fallback | 77 | 77 | 0.1074 | 0.0958 | 0.3321 | 0.1559 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.33 | own history | 125 | 122 | 0.0652 | 0.0603 | 0.2353 | 0.1008 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.33 | transferred | 38 | 38 | 0.0660 | 0.0896 | 0.3205 | 0.1520 | 0.974 | 1.000 | 0.921 |
| shrinkage=0.33 | state-lean fallback | 77 | 77 | 0.1041 | 0.0921 | 0.3207 | 0.1436 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.5 | own history | 125 | 122 | 0.0613 | 0.0569 | 0.2201 | 0.0694 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.5 | transferred | 38 | 38 | 0.0552 | 0.0965 | 0.3370 | 0.1985 | 1.000 | 1.000 | 0.947 |
| shrinkage=0.5 | state-lean fallback | 77 | 77 | 0.0991 | 0.0860 | 0.3001 | 0.1598 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.75 | own history | 125 | 122 | 0.0599 | 0.0548 | 0.2073 | 0.0883 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.75 | transferred | 38 | 38 | 0.0446 | 0.1133 | 0.3735 | 0.2087 | 1.000 | 1.000 | 0.816 |
| shrinkage=0.75 | state-lean fallback | 77 | 77 | 0.0948 | 0.0812 | 0.2789 | 0.1175 | 0.857 | 0.857 | 0.857 |
| shrinkage=1 | own history | 125 | 122 | 0.0641 | 0.0571 | 0.2066 | 0.0960 | 0.943 | 0.959 | 0.936 |
| shrinkage=1 | transferred | 38 | 38 | 0.0398 | 0.1383 | 0.4252 | 0.2409 | 1.000 | 1.000 | 0.789 |
| shrinkage=1 | state-lean fallback | 77 | 77 | 0.0966 | 0.0806 | 0.2678 | 0.1082 | 0.857 | 0.961 | 0.896 |

House seats by how races without a real opponent are treated. The first row of each assumption repeats the table above; the share error never uses an uncontested seat.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | uncontested included | 240 | 237 | 0.0814 | 0.0772 | 0.2835 | 0.1158 | 0.916 | 0.928 | 0.892 |
| shrinkage=0.25 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0004 | 0.0004 | - | - | 1.000 |
| shrinkage=0.25 | uncontested excluded | 237 | 237 | 0.0814 | 0.0781 | 0.2871 | 0.1173 | 0.916 | 0.928 | 0.890 |
| shrinkage=0.33 | uncontested included | 240 | 237 | 0.0780 | 0.0752 | 0.2762 | 0.1045 | 0.916 | 0.928 | 0.896 |
| shrinkage=0.33 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0003 | 0.0003 | - | - | 1.000 |
| shrinkage=0.33 | uncontested excluded | 237 | 237 | 0.0780 | 0.0761 | 0.2797 | 0.1058 | 0.916 | 0.928 | 0.895 |
| shrinkage=0.5 | uncontested included | 240 | 237 | 0.0726 | 0.0725 | 0.2643 | 0.0872 | 0.920 | 0.928 | 0.900 |
| shrinkage=0.5 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0002 | 0.0002 | - | - | 1.000 |
| shrinkage=0.5 | uncontested excluded | 237 | 237 | 0.0726 | 0.0734 | 0.2676 | 0.0883 | 0.920 | 0.928 | 0.899 |
| shrinkage=0.75 | uncontested included | 240 | 237 | 0.0688 | 0.0725 | 0.2566 | 0.0994 | 0.920 | 0.928 | 0.879 |
| shrinkage=0.75 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0001 | 0.0000 | - | - | 1.000 |
| shrinkage=0.75 | uncontested excluded | 237 | 237 | 0.0688 | 0.0734 | 0.2599 | 0.1007 | 0.920 | 0.928 | 0.878 |
| shrinkage=1 | uncontested included | 240 | 237 | 0.0708 | 0.0775 | 0.2608 | 0.1023 | 0.924 | 0.966 | 0.900 |
| shrinkage=1 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0000 | 0.0000 | - | - | 1.000 |
| shrinkage=1 | uncontested excluded | 237 | 237 | 0.0708 | 0.0785 | 0.2641 | 0.1036 | 0.924 | 0.966 | 0.899 |

The share figures again, without every race that had only one large party on the ballot. The backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as an opponent here; a row "by votes" appears where counting them changes the seats.

| Assumption | Seats | Shares | MAE | 90% cov. | 95% cov. |
|---|---|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 225 | 0.0676 | 0.960 | 0.973 |
| shrinkage=0.25 | House, all, by votes | 226 | 0.0684 | 0.956 | 0.969 |
| shrinkage=0.25 | own history | 120 | 0.0659 | 0.942 | 0.958 |
| shrinkage=0.25 | transferred | 38 | 0.0720 | 0.974 | 1.000 |
| shrinkage=0.25 | state-lean fallback | 67 | 0.0682 | 0.985 | 0.985 |
| shrinkage=0.25 | Senate | 15 | 0.0626 | 1.000 | 1.000 |
| shrinkage=0.33 | House, all | 225 | 0.0644 | 0.960 | 0.973 |
| shrinkage=0.33 | House, all, by votes | 226 | 0.0652 | 0.956 | 0.969 |
| shrinkage=0.33 | own history | 120 | 0.0633 | 0.942 | 0.958 |
| shrinkage=0.33 | transferred | 38 | 0.0660 | 0.974 | 1.000 |
| shrinkage=0.33 | state-lean fallback | 67 | 0.0654 | 0.985 | 0.985 |
| shrinkage=0.33 | Senate | 15 | 0.0635 | 1.000 | 1.000 |
| shrinkage=0.5 | House, all | 225 | 0.0594 | 0.964 | 0.973 |
| shrinkage=0.5 | House, all, by votes | 226 | 0.0602 | 0.960 | 0.969 |
| shrinkage=0.5 | own history | 120 | 0.0596 | 0.942 | 0.958 |
| shrinkage=0.5 | transferred | 38 | 0.0552 | 1.000 | 1.000 |
| shrinkage=0.5 | state-lean fallback | 67 | 0.0616 | 0.985 | 0.985 |
| shrinkage=0.5 | Senate | 15 | 0.0673 | 1.000 | 1.000 |
| shrinkage=0.75 | House, all | 225 | 0.0565 | 0.964 | 0.969 |
| shrinkage=0.75 | House, all, by votes | 226 | 0.0571 | 0.960 | 0.969 |
| shrinkage=0.75 | own history | 120 | 0.0586 | 0.942 | 0.950 |
| shrinkage=0.75 | transferred | 38 | 0.0446 | 1.000 | 1.000 |
| shrinkage=0.75 | state-lean fallback | 67 | 0.0594 | 0.985 | 0.985 |
| shrinkage=0.75 | Senate | 15 | 0.0761 | 1.000 | 1.000 |
| shrinkage=1 | House, all | 225 | 0.0596 | 0.969 | 0.978 |
| shrinkage=1 | House, all, by votes | 226 | 0.0601 | 0.965 | 0.978 |
| shrinkage=1 | own history | 120 | 0.0632 | 0.950 | 0.958 |
| shrinkage=1 | transferred | 38 | 0.0398 | 1.000 | 1.000 |
| shrinkage=1 | state-lean fallback | 67 | 0.0643 | 0.985 | 1.000 |
| shrinkage=1 | Senate | 15 | 0.0849 | 1.000 | 1.000 |

The comparators named in the registration, each beside the model on the same House seats. The first repeats a seat's own 2024 share and leaves out the seats without an opponent in 2024, whose share would be 100-0; the second uses only the state's lean. The in-sample reference, 0.0787, comes from seats with an earlier result on the same lines, so it belongs beside "own history".

| Assumption | Seats | Shares | Model MAE | Own 2024 share MAE | Shares | Model MAE | State lean MAE | Winners | Model Brier | State lean Brier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | all House seats | 223 | 0.0793 | 0.1034 | 237 | 0.0814 | 0.0920 | 240 | 0.0772 | 0.1022 |
| shrinkage=0.25 | own history | 117 | 0.0620 | 0.0793 | 122 | 0.0679 | 0.0813 | 125 | 0.0626 | 0.0922 |
| shrinkage=0.25 | transferred | 32 | 0.0742 | 0.1301 | 38 | 0.0720 | 0.0952 | 38 | 0.0875 | 0.1491 |
| shrinkage=0.25 | state-lean fallback | 74 | 0.1087 | 0.1300 | 77 | 0.1074 | 0.1074 | 77 | 0.0958 | 0.0954 |
| shrinkage=0.33 | all House seats | 223 | 0.0757 | 0.1034 | 237 | 0.0780 | 0.0895 | 240 | 0.0752 | 0.1009 |
| shrinkage=0.33 | own history | 117 | 0.0592 | 0.0793 | 122 | 0.0652 | 0.0797 | 125 | 0.0603 | 0.0911 |
| shrinkage=0.33 | transferred | 32 | 0.0679 | 0.1301 | 38 | 0.0660 | 0.0917 | 38 | 0.0896 | 0.1515 |
| shrinkage=0.33 | state-lean fallback | 74 | 0.1052 | 0.1300 | 77 | 0.1041 | 0.1041 | 77 | 0.0921 | 0.0917 |
| shrinkage=0.5 | all House seats | 223 | 0.0702 | 0.1034 | 237 | 0.0726 | 0.0863 | 240 | 0.0725 | 0.1001 |
| shrinkage=0.5 | own history | 117 | 0.0550 | 0.0793 | 122 | 0.0613 | 0.0785 | 125 | 0.0569 | 0.0909 |
| shrinkage=0.5 | transferred | 32 | 0.0571 | 0.1301 | 38 | 0.0552 | 0.0855 | 38 | 0.0965 | 0.1595 |
| shrinkage=0.5 | state-lean fallback | 74 | 0.0998 | 0.1300 | 77 | 0.0991 | 0.0991 | 77 | 0.0860 | 0.0857 |
| shrinkage=0.75 | all House seats | 223 | 0.0661 | 0.1034 | 237 | 0.0688 | 0.0842 | 240 | 0.0725 | 0.1038 |
| shrinkage=0.75 | own history | 117 | 0.0533 | 0.0793 | 122 | 0.0599 | 0.0793 | 125 | 0.0548 | 0.0951 |
| shrinkage=0.75 | transferred | 32 | 0.0462 | 0.1301 | 38 | 0.0446 | 0.0787 | 38 | 0.1133 | 0.1786 |
| shrinkage=0.75 | state-lean fallback | 74 | 0.0950 | 0.1300 | 77 | 0.0948 | 0.0948 | 77 | 0.0812 | 0.0809 |
| shrinkage=1 | all House seats | 223 | 0.0681 | 0.1034 | 237 | 0.0708 | 0.0880 | 240 | 0.0775 | 0.1127 |
| shrinkage=1 | own history | 117 | 0.0575 | 0.0793 | 122 | 0.0641 | 0.0848 | 125 | 0.0571 | 0.1042 |
| shrinkage=1 | transferred | 32 | 0.0408 | 0.1301 | 38 | 0.0398 | 0.0812 | 38 | 0.1383 | 0.2059 |
| shrinkage=1 | state-lean fallback | 74 | 0.0965 | 0.1300 | 77 | 0.0966 | 0.0966 | 77 | 0.0806 | 0.0804 |

The registration says "each seat". Read to the letter, with the unopposed 2024 seats repeated as 100-0, all House seats:

| Assumption | Shares | Model MAE | Own 2024 share MAE |
|---|---:|---:|---:|
| shrinkage=0.25 | 237 | 0.0814 | 0.1184 |
| shrinkage=0.33 | 237 | 0.0780 | 0.1184 |
| shrinkage=0.5 | 237 | 0.0726 | 0.1184 |
| shrinkage=0.75 | 237 | 0.0688 | 0.1184 |
| shrinkage=1 | 237 | 0.0708 | 0.1184 |

House seats with a certified winner: 240 of 435.

Senate seats with a certified winner: 18 of 35. The Senate seat error waits for all of them.

Directional claim (House favoured Democratic at every assumption): `not_evaluable_incomplete_chamber`.

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

## scenario_south_texas_2026-10-29

scenario, scored for information only (not a forecast). frozen run: file SHA-256 verified against the comparison set.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 240 | 237 | 0.0812 | 0.0766 | 0.2821 | 0.1152 | 0.920 | 0.928 | 0.892 |
| shrinkage=0.33 | House, all | 240 | 237 | 0.0778 | 0.0746 | 0.2748 | 0.1039 | 0.920 | 0.928 | 0.896 |
| shrinkage=0.5 | House, all | 240 | 237 | 0.0725 | 0.0720 | 0.2630 | 0.0927 | 0.920 | 0.928 | 0.900 |
| shrinkage=0.75 | House, all | 240 | 237 | 0.0687 | 0.0721 | 0.2556 | 0.0994 | 0.920 | 0.928 | 0.879 |
| shrinkage=1 | House, all | 240 | 237 | 0.0707 | 0.0772 | 0.2600 | 0.1018 | 0.924 | 0.966 | 0.900 |
| shrinkage=0.25 | Senate | 18 | 18 | 0.1148 | 0.1453 | 0.4294 | 0.2263 | 0.833 | 0.833 | 0.722 |
| shrinkage=0.33 | Senate | 18 | 18 | 0.1169 | 0.1380 | 0.4101 | 0.2492 | 0.833 | 0.833 | 0.778 |
| shrinkage=0.5 | Senate | 18 | 18 | 0.1231 | 0.1246 | 0.3759 | 0.1456 | 0.833 | 0.833 | 0.778 |
| shrinkage=0.75 | Senate | 18 | 18 | 0.1349 | 0.1097 | 0.3390 | 0.1296 | 0.833 | 0.833 | 0.833 |
| shrinkage=1 | Senate | 18 | 18 | 0.1466 | 0.1032 | 0.3210 | 0.1959 | 0.833 | 0.833 | 0.778 |

House seats by what the forecast knew about them:

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | own history | 125 | 122 | 0.0679 | 0.0626 | 0.2441 | 0.1004 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.25 | transferred | 38 | 38 | 0.0709 | 0.0841 | 0.3059 | 0.2073 | 1.000 | 1.000 | 0.895 |
| shrinkage=0.25 | state-lean fallback | 77 | 77 | 0.1074 | 0.0958 | 0.3321 | 0.1559 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.33 | own history | 125 | 122 | 0.0652 | 0.0603 | 0.2353 | 0.1008 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.33 | transferred | 38 | 38 | 0.0651 | 0.0863 | 0.3117 | 0.1508 | 1.000 | 1.000 | 0.921 |
| shrinkage=0.33 | state-lean fallback | 77 | 77 | 0.1041 | 0.0921 | 0.3207 | 0.1436 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.5 | own history | 125 | 122 | 0.0613 | 0.0569 | 0.2201 | 0.0694 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.5 | transferred | 38 | 38 | 0.0543 | 0.0934 | 0.3288 | 0.2115 | 1.000 | 1.000 | 0.947 |
| shrinkage=0.5 | state-lean fallback | 77 | 77 | 0.0991 | 0.0860 | 0.3001 | 0.1598 | 0.857 | 0.857 | 0.857 |
| shrinkage=0.75 | own history | 125 | 122 | 0.0599 | 0.0548 | 0.2073 | 0.0883 | 0.934 | 0.951 | 0.912 |
| shrinkage=0.75 | transferred | 38 | 38 | 0.0438 | 0.1106 | 0.3668 | 0.2083 | 1.000 | 1.000 | 0.816 |
| shrinkage=0.75 | state-lean fallback | 77 | 77 | 0.0948 | 0.0812 | 0.2789 | 0.1175 | 0.857 | 0.857 | 0.857 |
| shrinkage=1 | own history | 125 | 122 | 0.0641 | 0.0571 | 0.2066 | 0.0960 | 0.943 | 0.959 | 0.936 |
| shrinkage=1 | transferred | 38 | 38 | 0.0390 | 0.1361 | 0.4196 | 0.2379 | 1.000 | 1.000 | 0.789 |
| shrinkage=1 | state-lean fallback | 77 | 77 | 0.0966 | 0.0806 | 0.2678 | 0.1082 | 0.857 | 0.961 | 0.896 |

House seats by how races without a real opponent are treated. The first row of each assumption repeats the table above; the share error never uses an uncontested seat.

| Assumption | Seats | Winners | Shares | MAE | Brier | Log score | ECE | 90% cov. | 95% cov. | Called |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | uncontested included | 240 | 237 | 0.0812 | 0.0766 | 0.2821 | 0.1152 | 0.920 | 0.928 | 0.892 |
| shrinkage=0.25 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0004 | 0.0004 | - | - | 1.000 |
| shrinkage=0.25 | uncontested excluded | 237 | 237 | 0.0812 | 0.0776 | 0.2857 | 0.1166 | 0.920 | 0.928 | 0.890 |
| shrinkage=0.33 | uncontested included | 240 | 237 | 0.0778 | 0.0746 | 0.2748 | 0.1039 | 0.920 | 0.928 | 0.896 |
| shrinkage=0.33 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0003 | 0.0003 | - | - | 1.000 |
| shrinkage=0.33 | uncontested excluded | 237 | 237 | 0.0778 | 0.0756 | 0.2783 | 0.1052 | 0.920 | 0.928 | 0.895 |
| shrinkage=0.5 | uncontested included | 240 | 237 | 0.0725 | 0.0720 | 0.2630 | 0.0927 | 0.920 | 0.928 | 0.900 |
| shrinkage=0.5 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0002 | 0.0002 | - | - | 1.000 |
| shrinkage=0.5 | uncontested excluded | 237 | 237 | 0.0725 | 0.0729 | 0.2663 | 0.0938 | 0.920 | 0.928 | 0.899 |
| shrinkage=0.75 | uncontested included | 240 | 237 | 0.0687 | 0.0721 | 0.2556 | 0.0994 | 0.920 | 0.928 | 0.879 |
| shrinkage=0.75 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0001 | 0.0000 | - | - | 1.000 |
| shrinkage=0.75 | uncontested excluded | 237 | 237 | 0.0687 | 0.0730 | 0.2588 | 0.1006 | 0.920 | 0.928 | 0.878 |
| shrinkage=1 | uncontested included | 240 | 237 | 0.0707 | 0.0772 | 0.2600 | 0.1018 | 0.924 | 0.966 | 0.900 |
| shrinkage=1 | uncontested alone | 3 | 0 | - | 0.0000 | 0.0000 | 0.0000 | - | - | 1.000 |
| shrinkage=1 | uncontested excluded | 237 | 237 | 0.0707 | 0.0781 | 0.2632 | 0.1031 | 0.924 | 0.966 | 0.899 |

The share figures again, without every race that had only one large party on the ballot. The backtest behind the reference 0.0787 kept such races. A write-in candidate does not count as an opponent here; a row "by votes" appears where counting them changes the seats.

| Assumption | Seats | Shares | MAE | 90% cov. | 95% cov. |
|---|---|---:|---:|---:|---:|
| shrinkage=0.25 | House, all | 225 | 0.0674 | 0.964 | 0.973 |
| shrinkage=0.25 | House, all, by votes | 226 | 0.0682 | 0.960 | 0.969 |
| shrinkage=0.25 | own history | 120 | 0.0659 | 0.942 | 0.958 |
| shrinkage=0.25 | transferred | 38 | 0.0709 | 1.000 | 1.000 |
| shrinkage=0.25 | state-lean fallback | 67 | 0.0682 | 0.985 | 0.985 |
| shrinkage=0.25 | Senate | 15 | 0.0625 | 1.000 | 1.000 |
| shrinkage=0.33 | House, all | 225 | 0.0642 | 0.964 | 0.973 |
| shrinkage=0.33 | House, all, by votes | 226 | 0.0650 | 0.960 | 0.969 |
| shrinkage=0.33 | own history | 120 | 0.0633 | 0.942 | 0.958 |
| shrinkage=0.33 | transferred | 38 | 0.0651 | 1.000 | 1.000 |
| shrinkage=0.33 | state-lean fallback | 67 | 0.0654 | 0.985 | 0.985 |
| shrinkage=0.33 | Senate | 15 | 0.0634 | 1.000 | 1.000 |
| shrinkage=0.5 | House, all | 225 | 0.0593 | 0.964 | 0.973 |
| shrinkage=0.5 | House, all, by votes | 226 | 0.0601 | 0.960 | 0.969 |
| shrinkage=0.5 | own history | 120 | 0.0596 | 0.942 | 0.958 |
| shrinkage=0.5 | transferred | 38 | 0.0543 | 1.000 | 1.000 |
| shrinkage=0.5 | state-lean fallback | 67 | 0.0616 | 0.985 | 0.985 |
| shrinkage=0.5 | Senate | 15 | 0.0672 | 1.000 | 1.000 |
| shrinkage=0.75 | House, all | 225 | 0.0563 | 0.964 | 0.969 |
| shrinkage=0.75 | House, all, by votes | 226 | 0.0570 | 0.960 | 0.969 |
| shrinkage=0.75 | own history | 120 | 0.0586 | 0.942 | 0.950 |
| shrinkage=0.75 | transferred | 38 | 0.0438 | 1.000 | 1.000 |
| shrinkage=0.75 | state-lean fallback | 67 | 0.0594 | 0.985 | 0.985 |
| shrinkage=0.75 | Senate | 15 | 0.0760 | 1.000 | 1.000 |
| shrinkage=1 | House, all | 225 | 0.0595 | 0.969 | 0.978 |
| shrinkage=1 | House, all, by votes | 226 | 0.0600 | 0.965 | 0.978 |
| shrinkage=1 | own history | 120 | 0.0632 | 0.950 | 0.958 |
| shrinkage=1 | transferred | 38 | 0.0390 | 1.000 | 1.000 |
| shrinkage=1 | state-lean fallback | 67 | 0.0643 | 0.985 | 1.000 |
| shrinkage=1 | Senate | 15 | 0.0849 | 1.000 | 1.000 |

The comparators named in the registration, each beside the model on the same House seats. The first repeats a seat's own 2024 share and leaves out the seats without an opponent in 2024, whose share would be 100-0; the second uses only the state's lean. The in-sample reference, 0.0787, comes from seats with an earlier result on the same lines, so it belongs beside "own history".

| Assumption | Seats | Shares | Model MAE | Own 2024 share MAE | Shares | Model MAE | State lean MAE | Winners | Model Brier | State lean Brier |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shrinkage=0.25 | all House seats | 223 | 0.0791 | 0.1034 | 237 | 0.0812 | 0.0920 | 240 | 0.0766 | 0.1022 |
| shrinkage=0.25 | own history | 117 | 0.0620 | 0.0793 | 122 | 0.0679 | 0.0813 | 125 | 0.0626 | 0.0922 |
| shrinkage=0.25 | transferred | 32 | 0.0728 | 0.1301 | 38 | 0.0709 | 0.0952 | 38 | 0.0841 | 0.1491 |
| shrinkage=0.25 | state-lean fallback | 74 | 0.1087 | 0.1300 | 77 | 0.1074 | 0.1074 | 77 | 0.0958 | 0.0954 |
| shrinkage=0.33 | all House seats | 223 | 0.0756 | 0.1034 | 237 | 0.0778 | 0.0895 | 240 | 0.0746 | 0.1009 |
| shrinkage=0.33 | own history | 117 | 0.0592 | 0.0793 | 122 | 0.0652 | 0.0797 | 125 | 0.0603 | 0.0911 |
| shrinkage=0.33 | transferred | 32 | 0.0669 | 0.1301 | 38 | 0.0651 | 0.0917 | 38 | 0.0863 | 0.1515 |
| shrinkage=0.33 | state-lean fallback | 74 | 0.1052 | 0.1300 | 77 | 0.1041 | 0.1041 | 77 | 0.0921 | 0.0917 |
| shrinkage=0.5 | all House seats | 223 | 0.0700 | 0.1034 | 237 | 0.0725 | 0.0863 | 240 | 0.0720 | 0.1001 |
| shrinkage=0.5 | own history | 117 | 0.0550 | 0.0793 | 122 | 0.0613 | 0.0785 | 125 | 0.0569 | 0.0909 |
| shrinkage=0.5 | transferred | 32 | 0.0561 | 0.1301 | 38 | 0.0543 | 0.0855 | 38 | 0.0934 | 0.1595 |
| shrinkage=0.5 | state-lean fallback | 74 | 0.0998 | 0.1300 | 77 | 0.0991 | 0.0991 | 77 | 0.0860 | 0.0857 |
| shrinkage=0.75 | all House seats | 223 | 0.0660 | 0.1034 | 237 | 0.0687 | 0.0842 | 240 | 0.0721 | 0.1038 |
| shrinkage=0.75 | own history | 117 | 0.0533 | 0.0793 | 122 | 0.0599 | 0.0793 | 125 | 0.0548 | 0.0951 |
| shrinkage=0.75 | transferred | 32 | 0.0452 | 0.1301 | 38 | 0.0438 | 0.0787 | 38 | 0.1106 | 0.1786 |
| shrinkage=0.75 | state-lean fallback | 74 | 0.0950 | 0.1300 | 77 | 0.0948 | 0.0948 | 77 | 0.0812 | 0.0809 |
| shrinkage=1 | all House seats | 223 | 0.0679 | 0.1034 | 237 | 0.0707 | 0.0880 | 240 | 0.0772 | 0.1127 |
| shrinkage=1 | own history | 117 | 0.0575 | 0.0793 | 122 | 0.0641 | 0.0848 | 125 | 0.0571 | 0.1042 |
| shrinkage=1 | transferred | 32 | 0.0399 | 0.1301 | 38 | 0.0390 | 0.0812 | 38 | 0.1361 | 0.2059 |
| shrinkage=1 | state-lean fallback | 74 | 0.0965 | 0.1300 | 77 | 0.0966 | 0.0966 | 77 | 0.0806 | 0.0804 |

The registration says "each seat". Read to the letter, with the unopposed 2024 seats repeated as 100-0, all House seats:

| Assumption | Shares | Model MAE | Own 2024 share MAE |
|---|---:|---:|---:|
| shrinkage=0.25 | 237 | 0.0812 | 0.1184 |
| shrinkage=0.33 | 237 | 0.0778 | 0.1184 |
| shrinkage=0.5 | 237 | 0.0725 | 0.1184 |
| shrinkage=0.75 | 237 | 0.0687 | 0.1184 |
| shrinkage=1 | 237 | 0.0707 | 0.1184 |

House seats with a certified winner: 240 of 435.

Senate seats with a certified winner: 18 of 35. The Senate seat error waits for all of them.

Directional claim (House favoured Democratic at every assumption): `not_evaluable_incomplete_chamber`.

Chamber-level failure condition: `not_evaluable_incomplete_chamber`.

A scenario, scored for information only: nothing here counts for or against it.

## Texas Senate polls

For information only. Status: scored. Certified share 0.5619; error of the poll averages: half_life_21d_all 0.0492, half_life_21d_likely_voters_only 0.0494, half_life_10d_all 0.0475, half_life_10d_likely_voters_only 0.0475.

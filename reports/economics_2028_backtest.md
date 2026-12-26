# Economic Data in the 2028 Forecast: Result of the Test

_Third run, 2026-12-24, with corrected inputs. The [first run](./economics_2028_2026-12-24/economics_2028_backtest.md) and the [second run](./economics_2028_2026-12-24_run2/economics_2028_backtest.md) are kept. The formulas and the rule were fixed in the [plan](../docs/economics-2028-plan.md) before the first run (commit `cf403a2`) and did not change; its section 12 lists the corrections (commit `7d8ac35`, before this run). This order can be seen only in the git history of the project, not by an outsider. No result of 2026 was used._

## In Short

**No national formula passed.** All six were tested as planned, and each one missed at least one condition. **No state formula passed,** neither for the Senate nor for the House. So nothing is promoted. In the 2028 forecast the economy stays a side figure. That is a full result, not a missing one. This is the third run, with corrected inputs. It leads to the same decision as the two runs before it.

## What Failed

National formulas. The error is the average distance from the result, in points of vote share. They had to beat three simple rules: 'same as last time'; 'midterm rule only', which knows just whether it is a midterm; and the 'stand-in of the backtests'. That last one is the number that the project's tests on past elections use for the national vote: the last result, plus, in a midterm, the average change in earlier midterms under a president of the same party. The plan calls it 'the present rule'. It is **not** the national number of the live forecast; in 2026 that was a band made from special elections.

A formula that does not beat the midterm rule at all also fails point 5 of the rule; this is not repeated here.

- **E1 real income, one year**: error on the House vote 2.04, that is 0.28 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 1.00 (needed: 0.10 or less); error on the presidential vote 4.45, that is 2.09 larger than the best simple rule.
- **E2 inflation, one year (not new)**: error on the House vote 1.83, that is 0.07 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 0.97 (needed: 0.10 or less); expected sign in 55% of the estimates (needed: 90%); error on the presidential vote 3.66, that is 1.30 larger than the best simple rule.
- **E3 unemployment, one year (not new)**: error on the House vote 1.89, that is 0.13 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 1.00 (needed: 0.10 or less); error on the presidential vote 3.98, that is 1.62 larger than the best simple rule.
- **E4 inflation since the term began**: error on the House vote 1.86, that is 0.09 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 0.97 (needed: 0.10 or less); expected sign in 75% of the estimates (needed: 90%); error on the presidential vote 3.91, that is 1.54 larger than the best simple rule.
- **E5 real income since the term began**: error on the House vote 2.84, that is 1.08 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 1.00 (needed: 0.10 or less); error on the presidential vote 5.05, that is 2.69 larger than the best simple rule.
- **E6 average of E1, E2, E3 (two parts not new)**: error on the House vote 1.83, that is 0.07 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 1.00 (needed: 0.10 or less); expected sign of E2 in 55% of the estimates (needed: 90%).

State formulas, compared with the present model of the same office:

- **S1 state unemployment, Senate**: error 0.2 percent larger than the present model (needed: 2 percent smaller); adjusted p 1.00 (needed: 0.10 or less); expected sign in 0% of the estimates (needed: 90%).
- **S1 state unemployment, House**: error 0.1 percent smaller than the present model (needed: 2 percent smaller); adjusted p 0.78 (needed: 0.10 or less); its gain depends on one election.
- **S2 state jobs, Senate**: error 0.2 percent larger than the present model (needed: 2 percent smaller); also larger before the average miss of each election is taken out; adjusted p 1.00 (needed: 0.10 or less); expected sign in 0% of the estimates (needed: 90%).
- **S2 state jobs, House**: error 0.2 percent larger than the present model (needed: 2 percent smaller); also larger before the average miss of each election is taken out; adjusted p 1.00 (needed: 0.10 or less); expected sign in 14% of the estimates (needed: 90%).

![Average error of each method](./economics_2028_backtest.png)

## What Stands Out

- The smallest error of a formula on the House vote is 1.83 (E2). The midterm rule, which knows no economic number, has 1.76. The formula is 0.07 points worse.
- On the presidential vote E6 (2.19) did better than the best simple rule (2.36). These are only 8 elections, and the House vote is the main test.
- Unsteady direction on the House vote: the expected sign appeared for E2 in 55%, E4 in 75% of the estimates. When it appeared, and what the presidential vote shows, stands below under 'In Which Direction'.
- Steady direction on the House vote: E1, E3, E5. A steady direction alone did not make the predictions better.
- The 90 percent ranges of the formulas held nearly every result. They may be too wide; so few elections cannot settle that.
- On the House vote the stand-in of the backtests (2.63) was farther off than the midterm rule (1.76). It was only a benchmark here. This test does not decide about it, and it says nothing about the national number of the live forecast.
- The state formulas changed the error of the Senate and House models by at most 0.21 percent. For President, where nothing can be promoted, the error became 12.3 percent larger with S1 and 2.7 percent larger with S2.

## The Three Runs Side by Side

The [first run](./economics_2028_2026-12-24/economics_2028_backtest.md) used two prices that BLS had corrected later (June 1974 and June 2016) and past results with errors that were found afterwards. The rules, the formulas and the benchmarks are the same. What changed in the national inputs: E2 in 1974 from 10.392 to 10.528; E2 in 2016 from 0.992 to 1.001; E4 in 1974 from 9.887 to 9.983; E4 in 2016 from 1.334 to 1.336; Democratic share of the House vote in 2006 from 54.07 to 54.03 percent. The change of 2006 is one race, Texas 22, and it is a judgement: Shelley Sekula Gibbs was a write-in there, and the official book prints no party for a write-in. She counts as a Republican, because on the same day she won the special election for the same seat as a Republican. The first run did not count her. The figures from the state releases did not change. The past results behind the state formulas changed in many races, and with them the national House share that the present House model uses (section 12 of the [plan](../docs/economics-2028-plan.md)).

The [second run](./economics_2028_2026-12-24_run2/economics_2028_backtest.md) still had a wrong input. Why the test ran again: The Republican Alan Simpson won the Senate contest of Wyoming in 1978. The source has the two numbers exchanged, and the corrected history now has them right (step 16), so in 1984 he counts as the sitting member. The three consumer prices that were still open are proven, with the same values. National inputs that differ from the second run: none. Of the four tables of past results, 2 differ: `race_results`, `senate_panel`.

| Average error in points | House vote, first | House vote, second | House vote, third | President, first | President, second | President, third | Conditions met, first | Conditions met, second | Conditions met, third |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 2.840 | 2.840 | 2.840 | 2.364 | 2.364 | 2.364 | - | - | - |
| Midterm rule only | 1.765 | 1.764 | 1.764 | 2.391 | 2.391 | 2.391 | - | - | - |
| Stand-in of the backtests | 2.628 | 2.629 | 2.629 | 2.364 | 2.364 | 2.364 | - | - | - |
| E1 real income, one year | 2.047 | 2.044 | 2.044 | 4.452 | 4.452 | 4.452 | 2 of 6 | 2 of 6 | 2 of 6 |
| E2 inflation, one year (not new) | 1.835 | 1.833 | 1.833 | 3.663 | 3.663 | 3.663 | 1 of 6 | 1 of 6 | 1 of 6 |
| E3 unemployment, one year (not new) | 1.894 | 1.892 | 1.892 | 3.984 | 3.984 | 3.984 | 2 of 6 | 2 of 6 | 2 of 6 |
| E4 inflation since the term began | 1.857 | 1.856 | 1.856 | 3.906 | 3.906 | 3.906 | 1 of 6 | 1 of 6 | 1 of 6 |
| E5 real income since the term began | 2.838 | 2.839 | 2.839 | 5.051 | 5.051 | 5.051 | 2 of 6 | 2 of 6 | 2 of 6 |
| E6 average of E1, E2, E3 (two parts not new) | 1.835 | 1.833 | 1.833 | 2.189 | 2.188 | 2.188 | 2 of 6 | 2 of 6 | 2 of 6 |

| State formulas: error within each election | Present model, first | Present model, second | Present model, third | With the formula, first | With the formula, second | With the formula, third | Change, first | Change, second | Change, third |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S1 state unemployment, Senate | 5.391 | 5.498 | 5.496 | 5.426 | 5.510 | 5.506 | +0.7% | +0.2% | +0.2% |
| S1 state unemployment, House | 5.456 | 5.466 | 5.466 | 5.451 | 5.460 | 5.460 | -0.1% | -0.1% | -0.1% |
| S1 state unemployment, President | 2.243 | 2.243 | 2.243 | 2.520 | 2.520 | 2.520 | +12.3% | +12.3% | +12.3% |
| S2 state jobs, Senate | 5.391 | 5.498 | 5.496 | 5.422 | 5.512 | 5.507 | +0.6% | +0.2% | +0.2% |
| S2 state jobs, House | 5.456 | 5.466 | 5.466 | 5.466 | 5.477 | 5.477 | +0.2% | +0.2% | +0.2% |
| S2 state jobs, President | 2.243 | 2.243 | 2.243 | 2.305 | 2.305 | 2.305 | +2.7% | +2.7% | +2.7% |

A plus in the last three columns means: the formula made the error larger.

The corrected past results changed the error of the present models in this test: for the Senate from 5.391 to 5.498 (larger) and then to 5.496 (smaller), for the House from 5.456 to 5.466 (larger). The corrections stay as they are. They follow documents, written rules and in one case a judgement (Texas 22 in 2006), not their effect on a score.

## National Formulas

What is predicted: the share of the president's party in the two-party vote. House vote: 20 elections, 1986 to 2024, each from earlier elections only (from 1970). Presidential vote: 8 elections, 1996 to 2024 (from 1972). Smaller is better in every column except 'inside'. An average miss above zero means the method gave the president's party too much.

Formulas marked 'not new' are close to formulas whose scores were seen in October 2026.

**House vote, all years**

| Method | Elections | Average error | Root mean square error | Average miss | Inside 90% range | Width of range | Interval score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 20 | 2.84 | 3.62 | +0.99 | 85% | 12.03 | 16.53 |
| Midterm rule only | 20 | 1.76 | 2.34 | -0.80 | 100% | 13.40 | 13.40 |
| Stand-in of the backtests | 20 | 2.63 | 3.06 | -0.90 | 90% | 11.09 | 11.70 |
| E1 real income, one year | 20 | 2.04 | 2.51 | -0.77 | 100% | 13.91 | 13.91 |
| E2 inflation, one year (not new) | 20 | 1.83 | 2.41 | -0.91 | 100% | 14.44 | 14.44 |
| E3 unemployment, one year (not new) | 20 | 1.89 | 2.42 | -0.84 | 100% | 14.66 | 14.66 |
| E4 inflation since the term began | 20 | 1.86 | 2.30 | -0.47 | 100% | 14.70 | 14.70 |
| E5 real income since the term began | 20 | 2.84 | 4.12 | -1.34 | 95% | 12.25 | 16.49 |
| E6 average of E1, E2, E3 (two parts not new) | 20 | 1.83 | 2.37 | -0.84 | 100% | 14.34 | 14.34 |

**House vote, presidential years**

| Method | Elections | Average error | Root mean square error | Average miss | Inside 90% range | Width of range | Interval score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 10 | 1.88 | 2.30 | -1.34 | 100% | 12.11 | 12.11 |
| Midterm rule only | 10 | 1.92 | 2.32 | -0.94 | 100% | 13.16 | 13.16 |
| Stand-in of the backtests | 10 | 1.88 | 2.30 | -1.34 | 100% | 11.14 | 11.14 |
| E1 real income, one year | 10 | 2.43 | 2.68 | -0.69 | 100% | 13.68 | 13.68 |
| E2 inflation, one year (not new) | 10 | 1.84 | 2.28 | -0.93 | 100% | 13.92 | 13.92 |
| E3 unemployment, one year (not new) | 10 | 2.11 | 2.39 | -1.12 | 100% | 14.71 | 14.71 |
| E4 inflation since the term began | 10 | 1.68 | 2.09 | -0.56 | 100% | 14.03 | 14.03 |
| E5 real income since the term began | 10 | 2.55 | 2.88 | -0.89 | 100% | 11.68 | 11.68 |
| E6 average of E1, E2, E3 (two parts not new) | 10 | 2.00 | 2.35 | -0.91 | 100% | 14.10 | 14.10 |

**House vote, midterms**

| Method | Elections | Average error | Root mean square error | Average miss | Inside 90% range | Width of range | Interval score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 10 | 3.80 | 4.57 | +3.33 | 70% | 11.95 | 20.95 |
| Midterm rule only | 10 | 1.61 | 2.37 | -0.67 | 100% | 13.64 | 13.64 |
| Stand-in of the backtests | 10 | 3.37 | 3.67 | -0.45 | 80% | 11.05 | 12.26 |
| E1 real income, one year | 10 | 1.66 | 2.33 | -0.84 | 100% | 14.14 | 14.14 |
| E2 inflation, one year (not new) | 10 | 1.82 | 2.52 | -0.90 | 100% | 14.97 | 14.97 |
| E3 unemployment, one year (not new) | 10 | 1.68 | 2.45 | -0.57 | 100% | 14.62 | 14.62 |
| E4 inflation since the term began | 10 | 2.03 | 2.49 | -0.39 | 100% | 15.38 | 15.38 |
| E5 real income since the term began | 10 | 3.13 | 5.06 | -1.80 | 90% | 12.82 | 21.30 |
| E6 average of E1, E2, E3 (two parts not new) | 10 | 1.66 | 2.39 | -0.77 | 100% | 14.58 | 14.58 |

**Presidential vote**

| Method | Elections | Average error | Root mean square error | Average miss | Inside 90% range | Width of range | Interval score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 8 | 2.36 | 2.79 | +1.67 | 100% | 24.10 | 24.10 |
| Midterm rule only | 8 | 2.39 | 2.98 | +1.78 | 100% | 22.84 | 22.84 |
| Stand-in of the backtests | 8 | 2.36 | 2.79 | +1.67 | 100% | 24.10 | 24.10 |
| E1 real income, one year | 8 | 4.45 | 6.61 | +3.04 | 88% | 20.33 | 30.31 |
| E2 inflation, one year (not new) | 8 | 3.66 | 4.07 | +3.66 | 100% | 21.72 | 21.72 |
| E3 unemployment, one year (not new) | 8 | 3.98 | 6.62 | -1.11 | 88% | 21.13 | 27.27 |
| E4 inflation since the term began | 8 | 3.91 | 4.39 | +3.91 | 100% | 24.02 | 24.02 |
| E5 real income since the term began | 8 | 5.05 | 6.25 | +2.57 | 88% | 21.03 | 21.42 |
| E6 average of E1, E2, E3 (two parts not new) | 8 | 2.19 | 2.57 | +1.86 | 100% | 21.06 | 21.06 |

For the presidential vote 'midterm rule only' means the average of earlier elections, and the stand-in of the backtests gives the same numbers as 'same as last time'. In all tables the ranges of these two come from their own earlier errors and are shown as information.

### The Rule, Point by Point

All six must be 'yes'.

| Formula | 1. House error 0.2 smaller than each benchmark | 2. Adjusted p at most 0.10 | 3. 85% inside | 4. Expected sign in 90% | 5. Holds without any one election | 6. Presidential error smaller |
|---|---:|---:|---:|---:|---:|---:|
| E1 real income, one year | **no** (-0.28) | **no** (1.00) | yes (100%) | yes (100%) | **no** (-0.34) | **no** (-2.09) |
| E2 inflation, one year (not new) | **no** (-0.07) | **no** (0.97) | yes (100%) | **no** (55%) | **no** (-0.14) | **no** (-1.30) |
| E3 unemployment, one year (not new) | **no** (-0.13) | **no** (1.00) | yes (100%) | yes (95%) | **no** (-0.15) | **no** (-1.62) |
| E4 inflation since the term began | **no** (-0.09) | **no** (0.97) | yes (100%) | **no** (75%) | **no** (-0.16) | **no** (-1.54) |
| E5 real income since the term began | **no** (-1.08) | **no** (1.00) | yes (95%) | yes (100%) | **no** (-1.21) | **no** (-2.69) |
| E6 average of E1, E2, E3 (two parts not new) | **no** (-0.07) | **no** (1.00) | yes (100%) | **no** (55%) | **no** (-0.08) | yes (+0.18) |

Columns 1 and 6 show the lead over the best benchmark in points; below zero the benchmark was better. Adjusted p: how often the best of six useless formulas would look at least this good against the midterm rule. It is corrected for having tried six.

**Elections in which the formula was closer than the midterm rule**

| Formula | Closer | Of |
|---|---:|---:|
| E1 real income, one year | 9 | 20 |
| E2 inflation, one year (not new) | 8 | 20 |
| E3 unemployment, one year (not new) | 6 | 20 |
| E4 inflation since the term began | 8 | 20 |
| E5 real income since the term began | 7 | 20 |
| E6 average of E1, E2, E3 (two parts not new) | 8 | 20 |

### In Which Direction Did the Numbers Count?

The rule counts the expected sign on the House vote only. The plan promised the share for the presidential vote too. The estimates over all elections are information; no rule uses them. They are in points of vote share for one percentage point more, with the 90 percent range in brackets.

| Formula | Expected sign | House: seen in | House: steady | House: all 28 elections | President: seen in | President: all 14 elections |
|---|---:|---:|---:|---:|---:|---:|
| E1 real income, one year | plus | 20 of 20 | always | +0.15 (-0.22 to +0.51) | 8 of 8 | +0.39 (-0.45 to +1.24) |
| E2 inflation, one year (not new) | minus | 11 of 20 | since 2004 | -0.12 (-0.45 to +0.21) | 8 of 8 | -0.55 (-1.31 to +0.21) |
| E3 unemployment, one year (not new) | minus | 19 of 20 | since 2006 | -0.08 (-0.62 to +0.46) | 8 of 8 | -1.06 (-1.97 to -0.14) |
| E4 inflation since the term began | minus | 15 of 20 | since 1998 | -0.26 (-0.62 to +0.11) | 8 of 8 | -0.44 (-1.40 to +0.53) |
| E5 real income since the term began | plus | 20 of 20 | always | +0.12 (-0.22 to +0.45) | 8 of 8 | +0.65 (-0.68 to +1.98) |

Ranges that do not include zero: 1 of 10: E3 on the presidential vote (-1.97 to -0.14). If no number had any effect, about 1 of 10 such ranges would still miss zero by chance.

**Inflation.** 'Expected sign' means here: more inflation, fewer votes for the president's party.

- House vote: seen in 55% of the estimates for E2 and 75% for E4. The sign was the expected one in every estimate since 2004 (E2) and since 1998 (E4). The other sign came in earlier elections.
- Presidential vote: seen in 8 of 8 estimates for E2 and 8 of 8 for E4.
- These estimates overlap. Each one uses all elections before it, so neighbours share nearly all their data. Many equal signs in a row are not as many separate proofs.
- Over all elections the effect cannot be told from zero for E2 on the House vote, E4 on the House vote, E2 on the presidential vote, E4 on the presidential vote: the range reaches from a loss of votes to a gain.
- So the test does not show that inflation cost the president's party votes, and it does not show that it cost none. As a forecast, neither inflation formula beat the simple rules.

## State Formulas

Each formula corrects the present model of the office. Every election counts the same. 'Within' means that the average miss of each election was taken out first, because the state formulas cannot change it.

**Senate**: 10 elections, 335 races

| Version | Average error within | Average error | Root mean square error | Average miss | Inside 90% range | Width | Interval score | Brier score | Log score | Expected sign | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Present model | 5.496 | 5.942 | 7.564 | +0.51 | 94.0% | 28.57 | 34.11 | 0.0984 | 0.3139 | - | - |
| S1 state unemployment | 5.506 | 5.940 | 7.570 | +0.51 | 94.3% | 28.57 | 34.24 | 0.0987 | 0.3142 | 0% | 1.00 |
| S2 state jobs | 5.507 | 5.965 | 7.597 | +0.51 | 94.0% | 28.57 | 34.33 | 0.0992 | 0.3163 | 0% | 1.00 |

**House**: 7 elections, 2691 races

| Version | Average error within | Average error | Root mean square error | Average miss | Inside 90% range | Width | Interval score | Brier score | Log score | Expected sign | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Present model | 5.466 | 5.995 | 7.782 | +0.22 | 92.0% | 27.66 | 34.74 | 0.0656 | 0.2394 | - | - |
| S1 state unemployment | 5.460 | 5.988 | 7.773 | +0.22 | 92.2% | 27.66 | 34.71 | 0.0656 | 0.2392 | 100% | 0.78 |
| S2 state jobs | 5.477 | 6.009 | 7.798 | +0.22 | 91.9% | 27.66 | 34.78 | 0.0657 | 0.2400 | 14% | 1.00 |

**President** (description only, nothing can be promoted): 4 elections, 204 races

| Version | Average error within | Average error | Root mean square error | Average miss | Inside 90% range | Width | Interval score | Brier score | Log score | Expected sign | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Present model | 2.243 | 3.559 | 4.258 | +2.48 | 96.1% | 18.43 | 19.87 | 0.0752 | 0.2476 | - | - |
| S1 state unemployment | 2.520 | 3.893 | 4.555 | +2.48 | 97.1% | 18.43 | 19.84 | 0.0755 | 0.2455 | 100% | - |
| S2 state jobs | 2.305 | 3.597 | 4.316 | +2.48 | 96.1% | 18.43 | 20.29 | 0.0748 | 0.2473 | 50% | - |

Here the average miss is in points of the Democratic share: above zero means too much for the Democrats.

## Without 2020 (Information Only)

In 2020 income jumped because of the relief payments, and unemployment jumped because of the pandemic. The plan does not allow a version without 2020 to be promoted. House vote, average error with 2020 taken out of the estimates and of the average:

| Method | Elections | Average error | Inside 90% range |
|---|---:|---:|---:|
| Same as last time | 19 | 2.84 | 84% |
| Midterm rule only | 19 | 1.84 | 100% |
| Stand-in of the backtests | 19 | 2.62 | 89% |
| E1 real income, one year | 19 | 2.04 | 100% |
| E2 inflation, one year (not new) | 19 | 1.91 | 100% |
| E3 unemployment, one year (not new) | 19 | 1.89 | 100% |
| E4 inflation since the term began | 19 | 1.93 | 100% |
| E5 real income since the term began | 19 | 2.94 | 95% |
| E6 average of E1, E2, E3 (two parts not new) | 19 | 1.92 | 100% |

## What This Does Not Say

- A formula that failed is 'not shown to help'. It is not 'shown to have no effect'. 20 elections are few.
- Prediction is not cause. The test does not show what moved voters.
- The test does not answer whether inflation decided the election of 2026. One election cannot show that, and 2026 was not used.
- The person who wrote the plan knew the results of all these elections and the scores of October 2026. The formulas marked 'not new' are the clearest case.
- Many House seats had only one candidate, mostly in older years. The national House vote is therefore an imperfect measure.
- The state release of June 1994 warns that the unemployment rates of 1994 and 1993 are not directly comparable, because the household survey was new.

## Data and Checks

- Income, the price index of consumer spending, unemployment and the state figures were read in the files or releases of the summer of each election year. Each row of the input tables names them.
- Consumer prices: 84 values, three for each election, from today's file of BLS. Three of them were corrected by BLS after August 15 of their election year (June 1974, June 2000, June 2016); the test uses the value printed first. For 81 values a print of the time or a statement of BLS shows that they were known then. The other three, all for the election of 1970, were read in a print half a year later. [List with document, page and checksum](../data/reference/cpi_known_on_august_15.csv).
- Gaps in the national inputs: 0. State releases: 16, each with 51 rows.
- National votes of 1970, 1972 and 1974 come from the Clerk of the House, read by hand. For 1976 to 1984 the Clerk and the project's returns differ by at most 0.35 points (limit 0.5).
- Points where the plan could not be followed word for word stand in its sections 11 and 12, written before the run. The part 'Added After the Third Run' of section 12 was added after it.
- **Second calculation** with other software (statsmodels, scipy and pandas, without the code of the test): the inputs, predictions, errors and adjusted p are the same to at least nine decimals. The 90 percent ranges differ by at most 0.0009 points, because the code uses t values with four decimals.
  - It covered: the five national numbers, read again from the stored files, and the national shares; every prediction, estimate, range and score of the nine national methods, and the scores without 2020; the present models of the three offices, fitted again from the tables of past results; every estimate, prediction and score of S1 and S2; the adjusted p with all patterns of signs, and each yes or no of the rule; the shares of the expected sign and the estimates over all elections.
  - It did not cover: the reading of the 16 state releases (25 of their 816 rows were compared by eye after the first run); the numbers read by hand from the scans of the Clerk; the way the tables of past results are built from the source files.
- All predictions and inputs: [economics_2028_2026-12-24_run3](./economics_2028_2026-12-24_run3/). All numbers: [economics_2028_backtest.json](./economics_2028_backtest.json).

Sources: Bureau of Economic Analysis and Bureau of Labor Statistics, through the Real-Time Data Set of the Philadelphia Fed (Croushore and Stark, 2001); Bureau of Labor Statistics, consumer price index and state releases, the latter through FRASER; Clerk of the House; MIT Election Data and Science Lab. The Philadelphia Fed does not endorse this work. BLS cannot vouch for data after they were taken from its site.

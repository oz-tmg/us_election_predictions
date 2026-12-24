# Economic Data in the 2028 Forecast: Result of the Test

> **This is the first run. It is kept, but a second run replaces it.** Two prices and some past results were wrong; the
> [plan](../../docs/economics-2028-plan.md) lists them in section 12. The current page is
> [economics_2028_backtest.md](../economics_2028_backtest.md). Below, only two links were adapted to this folder. Three
> sentences are now known to be wrong or too short: the state formulas made the error for *President* larger by 12.3 and
> 2.7 percent, so "at most 0.7 percent" holds only for Senate and House; not "every" price was the one known on August
> 15; and the "present rule of the project" is only a stand-in inside the tests on past elections.

_Run once on 2026-12-24. The formulas, the data and the rule were fixed before in the [plan](../../docs/economics-2028-plan.md) (first commit `cf403a2`, last commit before the run `cb5e653`). No result of 2026 was used._

## In Short

**No national formula passed.** All six were tested as planned, and each one missed at least one condition. **No state formula passed,** neither for the Senate nor for the House. So nothing is promoted. In the 2028 forecast the economy stays a side figure. That is a full result, not a missing one.

## What Failed

National formulas. The error is the average distance from the result, in points of vote share. A formula that does not beat the midterm rule at all also fails point 5 of the rule; this is not repeated here.

- **E1 real income, one year**: error on the House vote 2.05, that is 0.28 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 1.00 (needed: 0.10 or less); error on the presidential vote 4.45, that is 2.09 larger than the best simple rule.
- **E2 inflation, one year (not new)**: error on the House vote 1.84, that is 0.07 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 0.97 (needed: 0.10 or less); expected sign in 55% of the estimates (needed: 90%); error on the presidential vote 3.66, that is 1.30 larger than the best simple rule.
- **E3 unemployment, one year (not new)**: error on the House vote 1.89, that is 0.13 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 1.00 (needed: 0.10 or less); error on the presidential vote 3.98, that is 1.62 larger than the best simple rule.
- **E4 inflation since the term began**: error on the House vote 1.86, that is 0.09 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 0.97 (needed: 0.10 or less); expected sign in 75% of the estimates (needed: 90%); error on the presidential vote 3.91, that is 1.54 larger than the best simple rule.
- **E5 real income since the term began**: error on the House vote 2.84, that is 1.07 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 1.00 (needed: 0.10 or less); error on the presidential vote 5.05, that is 2.69 larger than the best simple rule.
- **E6 average of E1, E2, E3 (two parts not new)**: error on the House vote 1.84, that is 0.07 larger than 'midterm rule only' (needed: 0.20 smaller); adjusted p 1.00 (needed: 0.10 or less); expected sign of E2 in 55% of the estimates (needed: 90%).

State formulas, compared with the present model of the same office:

- **S1 state unemployment, Senate**: error 0.7 percent larger than the present model (needed: 2 percent smaller); also larger before the average miss of each election is taken out; adjusted p 1.00 (needed: 0.10 or less); expected sign in 10% of the estimates (needed: 90%).
- **S1 state unemployment, House**: error 0.1 percent smaller than the present model (needed: 2 percent smaller); adjusted p 0.82 (needed: 0.10 or less); its gain depends on one election.
- **S2 state jobs, Senate**: error 0.6 percent larger than the present model (needed: 2 percent smaller); also larger before the average miss of each election is taken out; adjusted p 1.00 (needed: 0.10 or less); expected sign in 0% of the estimates (needed: 90%).
- **S2 state jobs, House**: error 0.2 percent larger than the present model (needed: 2 percent smaller); also larger before the average miss of each election is taken out; adjusted p 1.00 (needed: 0.10 or less); expected sign in 14% of the estimates (needed: 90%).

![Average error of each method](./economics_2028_backtest.png)

## What Stands Out

- The smallest error of a formula on the House vote is 1.84 (E6). The midterm rule, which knows no economic number, has 1.77. The formula is 0.07 points worse.
- On the presidential vote E6 (2.19) did better than the best simple rule (2.36). These are only 8 elections, and the House vote is the main test.
- Unsteady direction: the expected sign appeared for E2 in 55%, E4 in 75% of the estimates. Whether the number counted for or against the president's party depended on the elections used.
- Steady direction: E1, E3, E5. A steady direction alone did not make the predictions better.
- The 90 percent ranges of the formulas held nearly every result. They may be too wide; so few elections cannot settle that.
- The present rule of the project (2.63) was farther off than the midterm rule (1.77). It was only a benchmark here. This test does not decide about it.
- The state formulas changed the error of the present models by at most 0.7 percent.

## National Formulas

What is predicted: the share of the president's party in the two-party vote. House vote: 20 elections, 1986 to 2024, each from earlier elections only (from 1970). Presidential vote: 8 elections, 1996 to 2024 (from 1972). Smaller is better in every column except 'inside'. An average miss above zero means the method gave the president's party too much.

Formulas marked 'not new' are close to formulas whose scores were seen in October 2026.

**House vote, all years**

| Method | Elections | Average error | Root mean square error | Average miss | Inside 90% range | Width of range | Interval score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 20 | 2.84 | 3.62 | +0.99 | 85% | 12.03 | 16.57 |
| Midterm rule only | 20 | 1.77 | 2.35 | -0.80 | 100% | 13.40 | 13.40 |
| Present rule | 20 | 2.63 | 3.06 | -0.90 | 90% | 11.10 | 11.70 |
| E1 real income, one year | 20 | 2.05 | 2.51 | -0.77 | 100% | 13.91 | 13.91 |
| E2 inflation, one year (not new) | 20 | 1.84 | 2.41 | -0.92 | 100% | 14.44 | 14.44 |
| E3 unemployment, one year (not new) | 20 | 1.89 | 2.42 | -0.84 | 100% | 14.67 | 14.67 |
| E4 inflation since the term began | 20 | 1.86 | 2.30 | -0.48 | 100% | 14.71 | 14.71 |
| E5 real income since the term began | 20 | 2.84 | 4.12 | -1.34 | 95% | 12.25 | 16.50 |
| E6 average of E1, E2, E3 (two parts not new) | 20 | 1.84 | 2.37 | -0.84 | 100% | 14.34 | 14.34 |

**House vote, presidential years**

| Method | Elections | Average error | Root mean square error | Average miss | Inside 90% range | Width of range | Interval score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 10 | 1.88 | 2.30 | -1.35 | 100% | 12.11 | 12.11 |
| Midterm rule only | 10 | 1.92 | 2.32 | -0.94 | 100% | 13.16 | 13.16 |
| Present rule | 10 | 1.88 | 2.30 | -1.35 | 100% | 11.14 | 11.14 |
| E1 real income, one year | 10 | 2.43 | 2.68 | -0.69 | 100% | 13.68 | 13.68 |
| E2 inflation, one year (not new) | 10 | 1.85 | 2.29 | -0.94 | 100% | 13.92 | 13.92 |
| E3 unemployment, one year (not new) | 10 | 2.11 | 2.39 | -1.12 | 100% | 14.71 | 14.71 |
| E4 inflation since the term began | 10 | 1.68 | 2.10 | -0.56 | 100% | 14.04 | 14.04 |
| E5 real income since the term began | 10 | 2.55 | 2.88 | -0.89 | 100% | 11.68 | 11.68 |
| E6 average of E1, E2, E3 (two parts not new) | 10 | 2.01 | 2.35 | -0.92 | 100% | 14.10 | 14.10 |

**House vote, midterms**

| Method | Elections | Average error | Root mean square error | Average miss | Inside 90% range | Width of range | Interval score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 10 | 3.80 | 4.57 | +3.33 | 70% | 11.95 | 21.03 |
| Midterm rule only | 10 | 1.61 | 2.37 | -0.67 | 100% | 13.64 | 13.64 |
| Present rule | 10 | 3.38 | 3.67 | -0.45 | 80% | 11.05 | 12.26 |
| E1 real income, one year | 10 | 1.67 | 2.33 | -0.84 | 100% | 14.15 | 14.15 |
| E2 inflation, one year (not new) | 10 | 1.82 | 2.53 | -0.91 | 100% | 14.96 | 14.96 |
| E3 unemployment, one year (not new) | 10 | 1.68 | 2.45 | -0.56 | 100% | 14.62 | 14.62 |
| E4 inflation since the term began | 10 | 2.03 | 2.49 | -0.40 | 100% | 15.39 | 15.39 |
| E5 real income since the term began | 10 | 3.13 | 5.06 | -1.80 | 90% | 12.82 | 21.32 |
| E6 average of E1, E2, E3 (two parts not new) | 10 | 1.66 | 2.39 | -0.77 | 100% | 14.58 | 14.58 |

**Presidential vote**

| Method | Elections | Average error | Root mean square error | Average miss | Inside 90% range | Width of range | Interval score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same as last time | 8 | 2.36 | 2.79 | +1.67 | 100% | 24.10 | 24.10 |
| Midterm rule only | 8 | 2.39 | 2.98 | +1.78 | 100% | 22.84 | 22.84 |
| Present rule | 8 | 2.36 | 2.79 | +1.67 | 100% | 24.10 | 24.10 |
| E1 real income, one year | 8 | 4.45 | 6.61 | +3.04 | 88% | 20.33 | 30.31 |
| E2 inflation, one year (not new) | 8 | 3.66 | 4.07 | +3.66 | 100% | 21.72 | 21.72 |
| E3 unemployment, one year (not new) | 8 | 3.98 | 6.62 | -1.11 | 88% | 21.13 | 27.27 |
| E4 inflation since the term began | 8 | 3.91 | 4.39 | +3.91 | 100% | 24.02 | 24.02 |
| E5 real income since the term began | 8 | 5.05 | 6.25 | +2.57 | 88% | 21.03 | 21.42 |
| E6 average of E1, E2, E3 (two parts not new) | 8 | 2.19 | 2.57 | +1.86 | 100% | 21.06 | 21.06 |

For the presidential vote 'midterm rule only' means the average of earlier elections, and the present rule gives the same numbers as 'same as last time'. In all tables the ranges of 'same as last time' and of the present rule come from their own earlier errors and are shown as information.

### The Rule, Point by Point

All six must be 'yes'.

| Formula | 1. House error 0.2 smaller than each benchmark | 2. Adjusted p at most 0.10 | 3. 85% inside | 4. Expected sign in 90% | 5. Holds without any one election | 6. Presidential error smaller |
|---|---:|---:|---:|---:|---:|---:|
| E1 real income, one year | **no** (-0.28) | **no** (1.00) | yes (100%) | yes (100%) | **no** (-0.35) | **no** (-2.09) |
| E2 inflation, one year (not new) | **no** (-0.07) | **no** (0.97) | yes (100%) | **no** (55%) | **no** (-0.14) | **no** (-1.30) |
| E3 unemployment, one year (not new) | **no** (-0.13) | **no** (1.00) | yes (100%) | yes (95%) | **no** (-0.15) | **no** (-1.62) |
| E4 inflation since the term began | **no** (-0.09) | **no** (0.97) | yes (100%) | **no** (75%) | **no** (-0.16) | **no** (-1.54) |
| E5 real income since the term began | **no** (-1.07) | **no** (1.00) | yes (95%) | yes (100%) | **no** (-1.21) | **no** (-2.69) |
| E6 average of E1, E2, E3 (two parts not new) | **no** (-0.07) | **no** (1.00) | yes (100%) | **no** (55%) | **no** (-0.09) | yes (+0.18) |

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

## State Formulas

Each formula corrects the present model of the office. Every election counts the same. 'Within' means that the average miss of each election was taken out first, because the state formulas cannot change it.

**Senate**: 10 elections, 335 races

| Version | Average error within | Average error | Root mean square error | Average miss | Inside 90% range | Width | Interval score | Brier score | Log score | Expected sign | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Present model | 5.391 | 5.843 | 7.463 | +0.46 | 95.5% | 29.84 | 34.60 | 0.0959 | 0.3091 | - | - |
| S1 state unemployment | 5.426 | 5.864 | 7.488 | +0.46 | 95.2% | 29.84 | 34.76 | 0.0959 | 0.3091 | 10% | 1.00 |
| S2 state jobs | 5.422 | 5.878 | 7.500 | +0.46 | 95.8% | 29.84 | 34.74 | 0.0967 | 0.3114 | 0% | 1.00 |

**House**: 7 elections, 2691 races

| Version | Average error within | Average error | Root mean square error | Average miss | Inside 90% range | Width | Interval score | Brier score | Log score | Expected sign | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Present model | 5.456 | 5.962 | 7.773 | +0.23 | 92.9% | 28.56 | 35.19 | 0.0669 | 0.2451 | - | - |
| S1 state unemployment | 5.451 | 5.956 | 7.764 | +0.23 | 93.1% | 28.56 | 35.17 | 0.0669 | 0.2450 | 100% | 0.82 |
| S2 state jobs | 5.466 | 5.976 | 7.788 | +0.23 | 92.8% | 28.56 | 35.23 | 0.0670 | 0.2457 | 14% | 1.00 |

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
| Present rule | 19 | 2.62 | 89% |
| E1 real income, one year | 19 | 2.05 | 100% |
| E2 inflation, one year (not new) | 19 | 1.92 | 100% |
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

- Every economic value is the one known on August 15 of its election year. The file or release is named in each row of the input tables.
- Gaps in the national inputs: 0. State releases: 16, each with 51 rows.
- National votes of 1970, 1972 and 1974 come from the Clerk of the House, read by hand. For 1976 to 1984 the Clerk and the project's returns differ by at most 0.35 points (limit 0.5).
- Points where the plan could not be followed word for word stand in its section 'Deviations', written before the run.
- All predictions and inputs: [economics_2028_2026-12-24](./). All numbers: [economics_2028_backtest.json](./economics_2028_backtest.json).

Sources: Bureau of Economic Analysis and Bureau of Labor Statistics, through the Real-Time Data Set of the Philadelphia Fed (Croushore and Stark, 2001); Bureau of Labor Statistics, consumer price index and state releases, the latter through FRASER; Clerk of the House; MIT Election Data and Science Lab. The Philadelphia Fed does not endorse this work. BLS cannot vouch for data after they were taken from its site.

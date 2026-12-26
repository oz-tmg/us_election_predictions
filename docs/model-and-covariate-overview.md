# Models and Covariates: What Was Tried, How It Did, What Was Chosen

_As of December 24, 2026. "Final model" means the run of October 29, 2026. The sealed forecast of September 30 is a
separate, older run. No 2026 result is used here: 2026 is scored after every seat is certified, under the
[registered rules](../reports/preregistration_2026-11-03.md)._

**How to read the errors.** An error is the average distance between prediction and result, in points of the two-party
vote share. Smaller is better. Unless a line says otherwise, each election was predicted only from earlier ones. Compare
errors only inside one row or one table section: the models were tested on different sets of races.

## In Short

- Past partisan lean and incumbency do nearly all the work.
- The national vote helps the House model only if it is known well. With the estimate used in the backtest it makes the
  error slightly larger.
- Polls did well where races were polled, but their publication dates could not be verified. No economic formula passed.
- Fundraising, race, income and age were collected. No recorded test of them in a forecast was found.

## Models

### Vote-share models

| Model | Error | Simple rule it must beat | Does well | Falls short | Chosen? |
|---|---:|---:|---|---|---|
| House, linear regression | 6.43 | 7.94, repeat the district's last result | Names 92.4% of winners; 90.3% of results inside the 90% range | Needs a good national number; blind in redrawn districts | **Yes** |
| Senate v0, incumbent and lean | 6.27 | 8.41, vote as the state did for President | Simple; 93.6% inside the 90% range | Treats every open seat as neutral | Sealed run only |
| Senate v1, plus who holds an open seat | 6.21 | 8.41 | Lower error on open seats when it was promoted (6.38 against 6.63) | The gain is small, and it helped in 11 of 21 elections | **Yes**, since October 29 |
| President by state, linear regression | 4.67 | 3.21, repeat the state's last result | Beats the simple rule only when later elections are allowed into the training data | Loses to the simple rule in the honest test | No. Not needed in 2026 |

### Seats whose map changed

Nine states voted on another House map in 2026 than in 2024 (173 seats).

| Method | Error in a past test | Does well | Falls short | Chosen? |
|---|---:|---|---|---|
| Vote transfer, Texas | 8.38, against 21.29 for the state average | Uses the votes cast inside the new lines | Its measured uncertainty is wide (12.2 points) | **Yes**, 38 seats |
| Vote transfer, Virginia (trial) | 3.14, against 12.53 for the state average | Shows that the method works with good precinct codes | Virginia did not change its map for 2026 | Trial only |
| Vote transfer, the other eight states | Not admitted | - | Incomplete or badly placed precinct data, or worse than the state average | No |
| State average plus incumbency | See the two rows above | Covers every seat | Knows nothing about the district itself | **Yes**, 135 seats, with a wider range |
| President-to-House conversion | 3.58, against 3.51 without it | - | Does not lower the error | No |

### The national vote

| Method | Error, national House vote | Does well | Falls short | Chosen? |
|---|---:|---|---|---|
| Special elections, five assumptions | Cannot be measured yet | Real votes, close to the election | Eight contests. How much of the swing carries over is assumed, so the forecast is a band | **Yes** |
| Midterm rule only | 1.76 | Beats every economic formula tested | Knows only whether it is a midterm | Benchmark |
| Six economic formulas | 1.83 to 2.84 | The average of three did best for President (2.19 against 2.36, 8 elections) | None met all six conditions | No |
| Generic-ballot polls | 2.16 in eleven older averages | Close to the simple rules | No verified archive, so the lean of pollsters could not be estimated | Cross-check only |

### Race polls

Polled races only, so these errors cannot be compared with the first table. Each election counts equally.

| Method | Senate, 10 elections | House, 7 elections | Does well | Falls short | Chosen? |
|---|---:|---:|---|---|---|
| Polls only | 2.44 | 3.40 | Strong where there are polls | Few House seats are polled | No |
| Polls and fundamentals | 2.40 | 3.22 | Beats polls alone in both chambers | Publication dates unverified; no reviewed set of 2026 race polls | No |
| The same, corrected for partisan lean | 2.25 | 3.27 | Best for the Senate | Worse for the House | No |

### How errors are shared between seats

| Method | Does well | Falls short | Chosen? |
|---|---|---|---|
| Assumed split: 45% national, 25% regional, 30% seat | Contained the result in all five complete House tests | An assumption; its ranges are very wide | **Yes** |
| Split estimated from past errors | Better score for its ranges in the same five House tests (97.6 against 192.2; smaller is better) | Five elections only. In the Senate test 82% of results were inside the 90% range, below the 85% the project asks for | No |

The South Texas run of October 29 is a what-if scenario, not a candidate model.

## Covariates

### In the final model

Each covariate was left out in turn and the same races were predicted again. "Lowers the error by" is what the model
loses without it. A minus means the model did better without it.

| Model | Covariate | Lowers the error by | Winners named, without → with | Helped in |
|---|---|---:|---:|---:|
| House | District's past lean | 1.90 | 88.5% → 92.4% | 15 of 15 elections |
| House | Incumbent running, by party | 0.88 | 91.8% → 92.4% | 12 of 15 |
| House | National vote, as estimated in the backtest | **-0.18** | 92.5% → 92.4% | 5 of 15 |
| House | National vote, if it had been known | 0.25 | - | - |
| Senate | Incumbent running, by party | 1.28 | 76.6% → 85.5% | 15 of 21 |
| Senate | State's presidential lean | 1.04 | 82.3% → 85.5% | 19 of 21 |
| Senate | Party that holds an open seat | 0.05 | 84.3% → 85.5% | 11 of 21 |
| Senate | Midterm, against the President's party | 0.00 | 84.0% → 85.5% | 9 of 21 |

The backtest estimates the national vote from the last result and earlier midterms. The live forecast took it from
special elections. So the minus above is a warning about a poor national number; it does not grade the one used in 2026.

Filings with the Federal Election Commission are used too, but only to help decide whether the incumbent is running.

### Tested and not in the final model

| Covariate | Tested in | Effect | Why not |
|---|---|---|---|
| Share with a college degree | President | Error 4.16 → 3.68 | Later elections were in the training data, and one recent survey stood in for all years |
| National vote | President | Error 1.26 larger with it | The presidential model is not used |
| Real income, one year / since the term began | National House vote | 2.04 / 2.84, against 1.76 for the midterm rule | Did not pass |
| Inflation, one year / since the term began | National House vote | 1.83 / 1.86, against 1.76 | Did not pass; its direction was not steady |
| Unemployment, one year | National House vote | 1.89, against 1.76 | Did not pass |
| State unemployment | Senate / House / President | Error +0.2% / -0.1% / +12.3% | Did not pass |
| State jobs | Senate / House / President | Error +0.2% / +0.2% / +2.7% | Did not pass |
| Partisan lean as a correction of polls | Senate / House | Error 2.40 → 2.25 / 3.22 → 3.27 | Polls are not in the model |

"Did not pass" means "not shown to help". It does not mean "has no effect".

### Collected or planned, without a recorded test

| Covariate | State |
|---|---|
| Fundraising | Collected for federal races; never tested in a forecast |
| Race and ethnicity, household income, age | Collected by state; never tested in a forecast |
| Candidate quality | Not built |
| Expert race ratings | Not built |

## What This Suggests for 2028

1. A better national number, because the House model depends on it.
2. Race polls with verified dates, starting with the Senate.
3. A test of fundraising, with only the reports known on the forecast date.
4. Precinct data for redrawn states, so that fewer seats fall back on the state average.

Each needs its rules written down before the first run, like the [economic plan](./economics-2028-plan.md).

## Limits

- The covariate test and the errors of the vote-share models use the
  [corrected history](../reports/history_corrections_2026-12-24.md). Numbers printed in October, in post 7 and in the
  dated run folders are slightly different. The polling, transfer and error-sharing tests are older and were not repeated.
- Covariates overlap. Leaving one out shows what it adds to the others, not its full weight.
- These are associations in past results, not causes.
- Who was running, and on which map, was reconstructed from the final returns.

## Sources

| Part | Where |
|---|---|
| Covariate test; House, Senate v1 and President errors | [covariate_ablation.json](../reports/covariate_ablation.json), made by `scripts/covariate_ablation.py` (`--check` compares) |
| President with college share | [Backtest report](../reports/forecast_backtest_report.md) |
| Choice of the Senate model, error sharing in the Senate | [Run of October 29](../reports/refresh_2026-10-29/README.md) |
| Vote transfer | [Refresh status](./refresh-2026-status.md), [backlog, RD-003](./modeling-backlog.md) |
| President-to-House conversion | [basis_map.json](../reports/basis_map.json) |
| Economic formulas | [Report](../reports/economics_2028_backtest.md), [model card](../reports/model_cards/economics_2028.md) |
| Generic ballot, error sharing in the House | [Cross-checks of October 21](../reports/model_cards/cross_checks_2026-10-21.md) |
| Race polls | [Polling study](../reports/polling_lean_2026-10-25_senate2024_final/README.md) |
| Specification of the published model | [Post 7](../blog/posts/07-what-the-model-says-and-how-i-will-grade-it.md) |

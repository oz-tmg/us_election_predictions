# Model Card: Economic Formulas for 2028

**Status: tested on December 24, 2026. Nothing is promoted.** The economy is a side figure in the 2028 forecast.

| | |
|---|---|
| Question | Do inflation, real income or unemployment predict an election better than simple rules? Do state unemployment or state jobs improve the Senate, House or presidential models? |
| Rules | [Plan](../../docs/economics-2028-plan.md), fixed before the test |
| Result | [Report](../economics_2028_backtest.md), [all numbers](../economics_2028_backtest.json), [all predictions](../economics_2028_2026-12-24/) |
| Data | Values as known on August 15 of each election year: income and prices (BEA) and unemployment (BLS) from the Philadelphia Fed, consumer prices and 16 state releases (BLS) |
| Elections | House vote 1970 to 2024, 20 predicted. Presidential vote 1972 to 2024, 8 predicted. State formulas: 10 Senate, 7 House and 4 presidential elections |
| Not used | Any result of 2026 |

## Result

| Formula | Error, House vote | Error, presidential vote | Conditions met |
|---|---:|---:|---:|
| Midterm rule only | 1.77 | 2.39 | - |
| Best simple rule | 1.77 | 2.36 | - |
| E1 real income, one year | 2.05 | 4.45 | 2 of 6 |
| E2 inflation, one year (not new) | 1.84 | 3.66 | 1 of 6 |
| E3 unemployment, one year (not new) | 1.89 | 3.98 | 2 of 6 |
| E4 inflation since the term began | 1.86 | 3.91 | 1 of 6 |
| E5 real income since the term began | 2.84 | 5.05 | 2 of 6 |
| E6 average of E1, E2, E3 | 1.84 | 2.19 | 2 of 6 |

Average error in points of vote share. The two state formulas change the error of the present models by less than one
percent. In the Senate both have the wrong direction in almost every estimate.

## How It May Be Used

- E1, E2 and E3 may be shown beside the forecast of 2028 as side figures, with their errors. They never change the
  main number.
- No other version may be promoted before the election of 2028. The list in the plan is closed.
- "Not shown to help" is the right wording. "Has no effect" is not.

## Limits

- Few elections. Only a large and steady gain could have passed.
- Not blind: the plan was written by somebody who knew all these results. E2 and E3 come close to formulas whose
  scores were seen in October 2026.
- Prediction is not cause. The test says nothing about the reasons for the result of 2026.
- The plan gave the owner until January 31, 2027 to read and change it. The run came before that. The scores are now
  known, so a later change would be a new plan.

## Check

A second calculation with other tools (statsmodels, simple loops, inputs read again from the stored files) gave the
same average error for every method and the same adjusted p values. The stored report can be calculated again from its
own tables: `tests/data_quality/test_economics_2028_stored_report.py`.

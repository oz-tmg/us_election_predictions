# Model Card: Economic Formulas for 2028

**Status: tested on December 24, 2026, in three runs. Nothing is promoted.** The economy is a side figure in the 2028
forecast. The numbers below are those of the third run, which has corrected inputs. The first and the second run led to
the same decision.

| | |
|---|---|
| Question | Do inflation, real income or unemployment predict an election better than simple rules? Do state unemployment or state jobs improve the Senate, House or presidential models? |
| Rules | [Plan](../../docs/economics-2028-plan.md), fixed before the first run and not changed after it. Section 12 lists the corrected inputs |
| Result | [Report](../economics_2028_backtest.md), [all numbers](../economics_2028_backtest.json), [all predictions](../economics_2028_2026-12-24_run3/), [first run](../economics_2028_2026-12-24/economics_2028_backtest.md), [second run](../economics_2028_2026-12-24_run2/economics_2028_backtest.md) |
| Data | Values as known on August 15 of each election year: income and prices (BEA) and unemployment (BLS) from the Philadelphia Fed, consumer prices and 16 state releases (BLS). For 81 of the 84 consumer prices a print of the time or a statement of BLS shows that they were known then. The three of 1970 were read in a print half a year later ([list](../../data/reference/cpi_known_on_august_15.csv)) |
| Elections | House vote 1970 to 2024, 20 predicted. Presidential vote 1972 to 2024, 8 predicted. State formulas: 10 Senate, 7 House and 4 presidential elections |
| Not used | Any result of 2026 |

## Result

| Formula | Error, House vote | Error, presidential vote | Conditions met |
|---|---:|---:|---:|
| Same as last time | 2.84 | 2.36 | - |
| Midterm rule only | 1.76 | 2.39 | - |
| Stand-in of the backtests | 2.63 | 2.36 | - |
| E1 real income, one year | 2.04 | 4.45 | 2 of 6 |
| E2 inflation, one year (not new) | 1.83 | 3.66 | 1 of 6 |
| E3 unemployment, one year (not new) | 1.89 | 3.98 | 2 of 6 |
| E4 inflation since the term began | 1.86 | 3.91 | 1 of 6 |
| E5 real income since the term began | 2.84 | 5.05 | 2 of 6 |
| E6 average of E1, E2, E3 | 1.83 | 2.19 | 2 of 6 |

Average error in points of vote share. The 'stand-in of the backtests' is the number that the project's tests on past
elections use for the national vote. The plan calls it 'the present rule'. It is not the national number of the live
forecast.

**State formulas.** They change the error of the present Senate and House models by at most 0.21 percent. For President,
where nothing can be promoted, the error became 12.3 percent larger with unemployment (S1) and 2.7 percent larger with
jobs (S2). In the Senate both have the wrong direction in every estimate. Of its six conditions S1 meets 2 for the Senate
(in the second run 1) and 3 for the House. S2 meets 1 for each.

**Inflation.** The rule asks for the expected sign (more inflation, fewer votes for the president's party) in 90 percent
of the estimates for the House vote. It came in 55 percent (E2) and 75 percent (E4). It came in every estimate since 2004
(E2) and since 1998 (E4), and in 8 of 8 estimates for the presidential vote for both. These estimates overlap, so they are
not separate proofs. Over all elections the effect of E2 and of E4 cannot be told from zero, for either vote. So the test
does not show that inflation cost votes, and it does not show that it cost none.

## How It May Be Used

- E1, E2 and E3 may be shown beside the forecast of 2028 as side figures, with their errors. They never change the
  main number.
- No other version may be promoted before the election of 2028. The list in the plan is closed.
- "Not shown to help" is the right wording. "Has no effect" is not.

## Limits

- Few elections. Only a large and steady gain could have passed.
- Not blind: the plan was written by somebody who knew all these results. E2 and E3 come close to formulas whose
  scores were seen in October 2026.
- One correction of the past results is a judgement, because no document prints the party of a write-in: Texas 22 in
  2006 (section 12 of the plan, "Added After the Second Run"). It moves the House vote of 2006 from 54.07 to 54.03
  percent.
- Prediction is not cause. The test says nothing about the reasons for the result of 2026.
- The plan gave the owner until January 31, 2027 to read and change it. The run came before that. The scores are now
  known, so a later change would be a new plan.
- The order of plan and runs stands only in the git history of the project. A person outside cannot check it.

## Check

A second calculation without the code of the test (`scripts/check_economics_2028.py`, with statsmodels) gave the same
inputs, predictions, errors and adjusted p to at least nine decimals. It also fitted the present Senate, House and
presidential models again. It did not cover the reading of the 16 state releases (25 of their 816 rows were compared by
eye after the first run), the numbers read by hand from the scans of the Clerk, and the way the tables of past results
are built. The stored reports can be calculated again from their own tables:
`tests/data_quality/test_economics_2028_stored_report.py`.

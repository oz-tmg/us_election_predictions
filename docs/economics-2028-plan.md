# Economic Data in the 2028 Forecast: The Plan

_Written 2026-12-24, before any of the formulas below was tested. The commit time of this file is
the proof. Changes are allowed only until the first score is seen. This plan continues Track D (NE-004) of the
[national environment plan](national-environment-plan.md). Where the two differ, this one holds._

> **Result, December 24, 2026:** the test ran three times, with the same rules. After the first run, errors were found in
> two prices and in the past results. After the second run, a document proved one more past result wrong. Each time the
> error was corrected as section 12 says, and the test ran again. All three runs lead to the same decision: no national
> formula and no state formula passed. Nothing is promoted. See the
> [report](../reports/economics_2028_backtest.md) with the three runs side by side, the
> [first run](../reports/economics_2028_2026-12-24/economics_2028_backtest.md), the
> [second run](../reports/economics_2028_2026-12-24_run2/economics_2028_backtest.md) and the
> [model card](../reports/model_cards/economics_2028.md). Since the first run, only section 12 and one note in
> deviation 2 were added below. In section 12 the part [Added After the Second Run](#added-after-the-second-run)
> and all that follows it came after the second run, and so did the notes in brackets that point there. The order of plan
> and runs stands only in the git history of the project; nobody outside can check it.

**In short.** Six national formulas and two state formulas are fixed here. They are tested on past
elections, always predicting a later election from earlier ones. The rule for using one of them in
2028 is fixed here too. All results are published, also the bad ones. If nothing passes, the economy
stays a side figure in the 2028 forecast.

## 1. What Was Already Known

This plan is not written by somebody who knows nothing. The reader should know what was seen.

- **October 2026 test** ([file](../reports/refresh_2026-10-21/economic_cross_check.json), target: the
  House vote). Average error in points of vote share; smaller is better.

  | Formula in October | Elections tested | Its error | Same as last time | Midterm rule only |
  |---|---|---|---|---|
  | Income growth | 2 | 3.3 | 1.5 | 1.5 |
  | Change in unemployment | 17 | 2.2 | 3.1 | 1.9 |
  | Inflation | 17 | 2.2 | 3.1 | 1.9 |

  So all three lost to the simple midterm rule. Inflation and unemployment are **not new ideas** for the
  elections 1992-2024. Formulas E2 and E3 below come close to them and carry this mark in every report.
- The results of all past elections are public, and so are many studies of them. The question about inflation came
  up **after** the election of November 2026, whose outcome was known.
- The October report shows old economic values beside election results, and it was read for this plan. For the
  new series only dates, terms of use and "is this value there: yes or no" were checked. No new formula was run.

## 2. The Questions

1. **National.** Do inflation, real income or unemployment predict the vote of the president's party in an
   election that was not used to build the formula? Answered for all even years, and shown separately for
   presidential years and for midterms.
2. **State.** Do state unemployment and state jobs make the Senate, House or presidential predictions better
   than the inputs these models already use (past vote, sitting member, national vote, midterm)?
3. **Sentiment.** It cannot be tested now. See section 8.

## 3. The Data

**One date for all.** The information date is **August 15** of the election year, about twelve weeks before
election day. Every value is for **June**, or for the **second quarter**. A value published after August 15 is
not used. Values are the ones known on that day, not today's corrected ones.

Why not October 20, as before: a number from August is useful for longer; the historical files below are
dated mid-August; and "the newest month" was August in some old elections and September in others.
Price of this choice: news from late summer and autumn, such as in 2008, is missed.

| Input | Publisher and series | First usable mid-August file | Usual publication | Terms |
|---|---|---|---|---|
| Income after tax, current dollars (`D`) | Bureau of Economic Analysis (BEA), kept by the Philadelphia Fed as [NDPI][ndpi] | 1966 | Second quarter: end of July (2027: July 29) | Site content is for information, education and research |
| Consumer spending price index (`P`) | BEA, Philadelphia Fed [PCON][pcon] | 1970; the 1966 and 1968 files lack the second quarter | Same day | Same |
| Unemployment rate, seasonally adjusted (`U`) | Bureau of Labor Statistics (BLS), Philadelphia Fed [RUC][ruc] | 1966 | June: early July | Same |
| Consumer prices, all items, not seasonally adjusted (`C`) | BLS `CUUR0000SA0`; before 1988 the old-base series `CUUR0000AA0`, because one decimal on the new base is too coarse | Not needed: BLS calls this index [final when issued][cpi] | June: mid-July | Federal work, public domain; cite BLS |
| State unemployment and state jobs, seasonally adjusted | BLS state release for June, tables on unemployment and payrolls, kept by [FRASER][fraser] | 1994 (published August 2, 1994) | Second half of July | Marked "No Copyright - United States" |
| Votes before 1976 | Clerk of the U.S. House, [Election Statistics][clerk], 1970, 1972, 1974 | Not a forecast input | - | Official federal publication |
| Votes 1976-2024 | The project's own returns (`race_results`) | Not a forecast input | - | Already registered |

- Each state release shows June of its own year beside June of the year before. Both numbers come from the same
  release, so no later correction gets in. A June release is listed for every election year 1994-2026.
- `www.bls.gov` refused our automated request on December 24, 2026. It is not asked again. A person downloads
  the price table in a browser.
- **FRED and its archive ALFRED are not the source here.** Their [terms][fred] forbid storing their content, and
  using it to develop software, without written consent. The same page says that public-domain series may be used
  without permission. The October files came from there. The owner decides whether to ask for consent.
- A missing value stays missing. It is never filled from today's data. October 2025 has no unemployment or price
  figure because of the federal shutdown; June values are not touched by this.

## 4. The Formulas

**What is predicted.** `y` is the share of the president's party in the votes for the two main parties. It is
changed to a Democratic share only at the end, so no formula knows a party.

- **House vote**, all even years, the main test: `y = a + b*midterm + c*x`
- **Presidential vote**, presidential years only: `y = a + c*x`

`midterm` is 1 in a midterm and 0 otherwise. `a`, `b`, `c` are estimated by ordinary least squares. Each formula
adds **one** economic number `x`, in percent or percentage points. `R = D / P` is real income. `ln` is the
natural logarithm. `s` is the first year of the running presidential term.

| Name | `x` in election year `t` | Reason | Expected sign of `c` |
|---|---|---|---|
| **E1** Real income, one year | `100*ln(R[Q2,t] / R[Q2,t-1])` | What people can buy with their income | plus |
| **E2** Inflation, one year | `100*ln(C[Jun,t] / C[Jun,t-1])` | Price rises are visible to all | minus |
| **E3** Unemployment, change in one year | `U[Jun,t] - U[Jun,t-1]` | Risk of losing work | minus |
| **E4** Inflation since the term began, per year | `100*(12/k)*ln(C[Jun,t] / C[Jan,s])`, `k` = 17 months in midterms, 41 in presidential years | Voters may compare prices with those when the president took office, not with last year. Fair's vote equation also uses inflation over the term | minus |
| **E5** Real income since the term began, per year | `100*(4/q)*ln(R[Q2,t] / R[Q1,s])`, `q` = 5 quarters or 13 | The whole record, not only the last year, as in Hibbs's work | plus |
| **E6** Plain average | One third each of the predictions of E1, E2 and E3 | Averages of simple forecasts are often hard to beat; nothing new is estimated | none |

The two state formulas correct the **present** model of each office. They do not replace it.
`prediction = present model + c * (z - average of z over the races of that election)`

| Name | `z` for state `i` | Reason | Expected sign of `c` |
|---|---|---|---|
| **S1** | `w * (change of the state unemployment rate, June to June)` | Local jobs may count for or against the president's party | minus |
| **S2** | `w * 100 * ln(state payroll jobs, June / June a year before)` | Same, from the survey of employers | plus |

`w` is +1 if the president is a Democrat and -1 if a Republican, because these models predict the Democratic
share. A House seat gets the value of its state. `c` is estimated only from the present model's own errors in
earlier elections, after each election's average error is taken out. The national part is therefore not counted
twice.

**The list is closed.** No other series, delay, combination, start year or "without 2020" version can be promoted
before the election of 2028. Leaving out 2020 may be shown as information only.

**How many elections there are**

| Test | Elections | Needed before the first prediction | Predicted |
|---|---|---|---|
| E1-E6, House vote | 28 (1970-2024) | 8 | **20** (1986-2024): 10 presidential years, 10 midterms |
| E1-E6, presidential vote | 14 (1972-2024) | 6 | **8** (1996-2024) |
| S1, S2, Senate | 16 (1994-2024) | 6 | **10** (2006-2024) |
| S1, S2, House | 13 (the present test has no 2002, 2012 and 2022, after new maps) | 6 | **7** (2008-2024) |
| S1, S2, president | 8 (1996-2024) | 4 | **4** (2012-2024): description only |

The project's own returns hold 25 elections (1976-2024). The three before 1976 count only if the Clerk's totals
for 1976-1984 agree with ours within half a point in each year, for both offices. This is checked before any
score. If it fails or is not done, the test uses the 25: 17 predicted for the House vote, 7 for the president.

## 5. The Test

**Order of time.** For each election the formula is estimated from earlier elections only, then predicts that one.
Whole elections are held out, never single states or seats. **What the formulas must beat:**

1. *Same as last time:* the Democratic share of the last election for the same office.
2. *Midterm rule only:* `y = a + b*midterm`. For the presidential vote this is the average of earlier elections.
3. *The present rule* (`national_history_forecast`): last result, plus, in a midterm, the average change in earlier
   midterms under a president of the same party. For the presidential vote this equals the first one.
4. For S1 and S2: the present model of that office, tested in the same order of time.

**What is measured.** Average error (main measure), root mean square error, average miss with its direction, share
of results inside the 90 percent range, width of the range, and interval score. For states also Brier and log
score. The range is the normal prediction range of the regression with the t-distribution; for E6 it is the average
prediction plus and minus the average half-width of its three parts.

**The rule for the national formulas.** A formula is promoted only if **all** of this is true.

1. House vote: its average error is at least 0.2 points smaller than that of **each** of the three benchmarks.
2. The gain over the midterm rule is unlikely to be luck: adjusted p at most 0.10 (see below).
3. At least 85 percent of the results are inside the 90 percent range.
4. `c` has the expected sign in at least 90 percent of the estimates. For E6 this must hold for all three parts.
5. It still beats the midterm rule when any single predicted election is left out.
6. Presidential vote: its average error is smaller than that of both benchmarks.

If several pass, the one with the smallest average error on the House vote is used. The others stay side figures.

**The rule for S1 and S2,** for the Senate and the House separately: average error at least 2 percent smaller than
the present model, after the average error of each election is taken out of both, and not larger without this step;
adjusted p at most 0.10; the expected sign in at least 90 percent of the estimates; the 90 percent range loses at
most two points of coverage; and still better when any one election is left out. Each election counts the same.
For president nothing can be promoted: four elections cannot carry a decision.

**Correction for trying several.** Six national formulas are one family. Two state formulas for two offices are a
second family of four. For each family the largest gain is compared with chance: the sign of every election's gain
is switched in all possible ways, the same way for all formulas, and the largest gain (average gain divided by its
standard error) is noted each time. The adjusted p is the share of these cases that are at least as large as the
real one. If a formula cannot be run, the adjusted p of the others is multiplied by 6 (or 4) and divided by the
number that ran. The comparison slightly favours the simpler model; that is wanted.

**What a promotion means.** The formula may give the national number of the 2028 presidential forecast from August
15, 2028, until an estimate from polls has passed its own test. It is never the main number in a midterm and is
never mixed with polls or special elections.

**Reporting.** The code is written and tested with invented numbers first and committed. Then it runs once. Every
prediction of every formula and every benchmark goes into one dated report folder, with this plan's commit. The
report starts with what failed. If an error is found later, it is corrected, the test runs again, and both versions
stay. "No formula passed" is a full result and is published as such.

## 6. Honest Limits

- **Few elections.** 25 in our own data, 28 at most. Only a large and steady gain can pass. As a picture: a single
  formula judged by counting wins, with the same strictness, needs to win 16 of 20 elections, or 8 of 8 for the
  presidential vote. A formula that fails is "not shown to help". It is not "shown to have no effect".
- **Not blind.** See section 1. The writer knew the results of all elections and the October scores.
- **Prediction is not cause.** A formula that predicts well does not prove that prices moved votes.
- **The House vote is an imperfect target.** Many seats had one candidate only, mostly in older years.
- **Real income is not per person,** because the per-person series has no historical files before 2010.
- **2026 is not used** to choose, build or adjust anything, and not for the 2028 coefficients, which use elections
  up to 2024. When the owner has recorded every state as certified, 2026 is scored **once** with the finished
  formulas. The result is published and changes no decision. It is untouched by the code, but not by the idea,
  because the question came from 2026.

## 7. "Inflation Clearly Played a Role in 2026"

**This plan cannot test that sentence.** It is about one election. The test can show whether inflation helped to
predict many elections, and later whether 2026 was close to what such a formula says. Other causes were present at
the same time. And the president's party got less than half of the two-party House vote in 10 of the 11 midterms
from 1982 to 2022, with high inflation and with low inflation.

What bears on it is what voters said. In 2026 AP, ABC, CBS, CNN, Fox, NBC and MS Now used [one shared survey][ap] by
the firm SSRS: about 75,000 interviews before and 25,000 on election day. Their reports are therefore not
independent of each other.

- [NBC][nbc]: 39 percent called the economy the most important issue; 32 percent the state of democracy. Just under
  8 in 10 said inflation causes hardship for their family.
- [ABC][abc]: about 8 in 10 House voters reported severe or moderate hardship from inflation in the past year, and
  most of them voted for Democrats.
- [CBS][cbs]: about nine in ten called the cost of living a major factor. About as many said so of corruption.

The limits of such answers: when 8 in 10 say the same thing, the answer separates voters poorly. Party loyalty also
colours what people say about the economy. And a stated reason is not a measured effect. So the evidence fits the
sentence, but does not show how many votes inflation changed. This is not a statement for or against anybody.

## 8. Left Out on Purpose

- **Consumer sentiment** (University of Michigan). Its [terms][mich] allow free use for researchers at universities,
  government and nonprofits, or for internal use without passing the data on. A public forecast is not clearly
  covered. Files with the values known at the time start only in 1998. It needs written permission and a new plan.
- **Output (GDP).** Track D had named it as a second check. It is dropped: each extra try raises the bar for all.
- **President on the ballot, number of terms.** Used in October. Dropped, because each one is another number to
  estimate from few elections. This choice was made after the October scores were seen.
- **State income and the state coincident index.** The files we found start only in 2010 and 2008.
- **Presidential approval, fuel prices, stock prices.** Not part of the question.

## 9. What Must Be True by When

| Date | Condition | If not |
|---|---|---|
| January 31, 2027 | The owner has read this plan and agreed or changed it. No score has been seen | Later changes make a new plan |
| February 28, 2027 | All files of section 3 are stored with date, checksum and terms. The Clerk check is done | 25 elections instead of 28; a formula without data counts as failed |
| March 31, 2027 | Code and tests are committed, then the one run and its full report | The date moves; the rules do not |
| April 30, 2027 | The decision by the rule of section 5 is written into the backlog and a model card | No promotion |
| August 31, 2027 | 2026 is scored once, if the owner has recorded all states as certified | Wait for certification |
| December 31, 2027 | The 2028 calendars of BEA and BLS show all June values before August 15, 2028 | Name a missing value openly; no replacement |
| January 31, 2028 | Code and coefficients (elections up to 2024) are frozen and marked in git | No economic number in 2028 |
| August 15, 2028 | The number is computed once and sealed. If nothing was promoted, E1-E3 are shown as side figures only | No economic number in 2028 |
| November 7, 2028 | Election day. Nothing changes after the seal | - |
| After certification | The number is scored, whatever the result | - |

## 10. Details Fixed Before the Run

_Written 2026-12-24, after the data were collected and before any formula was run on real numbers. The rules
above are not changed. These points only say how a rule is carried out where the text left it open._

- **President's party** on election day: the winner of the last presidential election before it. For 1970-1976
  that is Republican (elections of 1968 and 1972).
- **Votes.** House: all Democratic votes divided by all votes for the two main parties, in all races of the 50
  states, without DC. President: the same, with DC. 1970, 1972 and 1974 come from the Clerk.
- **Estimates** start with 1970 (House vote) and 1972 (presidential vote). Every formula and the midterm rule use
  the same earlier elections. Nothing is rounded. A prediction below 0 or above 1 is cut there.
- **Ranges of the benchmarks.** The midterm rule has the normal range of its regression. "Same as last time" and
  "the present rule" have no range of their own. They get the t value times the root mean square of their own
  earlier errors. This is information; no rule uses it.
- **Expected sign** (national rule, point 4) is counted on the 20 estimates for the House vote. The share for the
  presidential vote is printed too.
- **Present models for S1 and S2.** Senate: the version with open seats by party, chosen on October 29, 2026
  (`v1_open_seat_holder`). House: the current one. President: the current regression. All three run in the order of
  time, on the corrected returns of December 24, 2026. The two Georgia runoffs of January 2021 are not a regular
  election year and are left out.
- **How `c` is estimated for S1 and S2.** Least squares without a constant, over all races of the earlier elections
  from 1994, after the average of each election is taken out of the errors and of `z`. Each race counts the same
  here. In the scores each election counts the same.
- **Averages for S1 and S2** are taken over the races that the present model predicts in that election.
- **The gain for the adjusted p and for "any one election left out"** is, for S1 and S2, the gain after the average
  error of the election is taken out. The range keeps the width of the present model.
- **If S1 and S2 both pass for one office,** the one with the smaller error is used. They are never used together.
- **Without 2020** means: 2020 is taken out of the estimates and of the average. It is information only.
- **Consumer prices before 1978.** The index for all urban consumers starts in 1978. Before that BLS continues it
  with the index for wage earners, which is the number that was printed at the time.

## 11. Deviations

_Written 2026-12-24, before any formula was run on real numbers._

1. **Prices came from the data interface of BLS, not from a person with a browser.** `www.bls.gov` was not asked
   again. BLS offers `api.bls.gov` for programs, without registration. It answered six requests, one for each ten
   years. The years 2025 and 2026 were not asked for.
2. **One price is not today's price.** BLS calls the index final when issued. On September 28, 2000 it corrected
   January to August 2000. Today's value for June 2000 is 172.4. The value known on August 15, 2000 was 172.3
   (CPI Detailed Report, June 2000, on FRASER). The test uses 172.3. All monthly values from 1970 to 1999 were
   compared with the same report and are equal. The old-base series fits them in all 228 months of 1969 to 1987.
   Later years were not compared with old prints.
   _(This point is not complete: June 2000 was not the only later correction. See section 12.)_
3. **Unemployment in 1994.** The household survey was changed in January 1994. The release of June 1994 warns that
   its rates are not directly comparable with those of 1993. The values are used as planned (E3 in 1994, S1 in 1994).
4. **South Dakota in 1994.** The seasonally adjusted table shows 4.6 percent more jobs in a year, the unadjusted
   table 2.9 percent. In both tables the printed industries stay below the total by nearly the same amount in every
   month (mining is not shown), so it is not a misprint of one digit. The adjusted figure is used, as planned. In all
   other 815 rows the two tables differ by at most 0.9 points.
   _(Exactly: 0.93. See [Added After the Second Run](#added-after-the-second-run) in section 12.)_
5. **The Clerk's print does not always add up.** The printed total of the House vote differs from the sum of the
   parties by 800 votes in 1974 and by 144,430 votes (0.2 percent) in 1976. The votes of the two parties are used as
   printed. The Clerk counts votes by the party line on the ballot.
6. **The Clerk check passed.** For 1976 to 1984 the largest difference from our returns is 0.35 points (House 1976).
   The limit was 0.5. So the test uses 28 elections.
7. **How FRASER files were fetched.** Our own download program got no answer twice. The files were then read once
   each with the web reading tool that was used for this plan. It stores the file unchanged.

No series was missing. The 16 state releases each have 51 rows; two separate readings of every page agree, and every
unemployment rate follows from its two printed counts.

## 12. Corrections Before the Second Run

_Written 2026-12-24, after the first run and before the second. The scores of the first run were known. The rules did
not change: the formulas, the benchmarks, the thresholds and sections 4, 5 and 10 hold word for word._

Section 5 says: "If an error is found later, it is corrected, the test runs again, and both versions stay." Checks of
the first run found errors in the inputs. Each correction follows from a document, not from its effect on a score.
_(This sentence and the table are not exact. See [Added After the Second Run](#added-after-the-second-run).)_

| Input | First run | Second run | What it enters | Document |
|---|---:|---:|---|---|
| Consumer prices, June 1974 (1967 = 100) | 146.9 | 147.1 | 1974: E2 from 10.39 to 10.53, E4 from 9.89 to 9.98 | BLS, Consumer Price Index for June 1974, file pages 2 and 11 ([FRASER][cpi1974]) |
| Consumer prices, June 2016 (1982-84 = 100) | 241.018 | 241.038 | 2016: E2 from 0.992 to 1.001, E4 from 1.334 to 1.336 | BLS, CPI Detailed Report, June 2016, file pages 6 and 74 ([FRASER][cpi2016]) |
| House vote 2006, Democratic share | 54.07% | 54.03% | The result of 2006, and "last time" for 2008 | Texas 22 in 2006, step 10 of the [corrected history][history] |
| Races behind S1 and S2 | History after step 5 | History after step 15 | House: 109 races change between contested and uncontested, one share changes, 399 seats change between open and defended. Senate: 49 seats change between open and defended | [Corrected history][history], steps 6 to 15, with a document for each |

- **Deviation 2 was not complete.** It named one price that BLS corrected after the information date. There are three.
  BLS recalculated April to October 1974 in December 1974, corrected January to August 2000 on September 28, 2000, and
  May to August 2016 on October 18, 2016. The comparison with the report of June 2000 could not show the first one,
  because that report already held the corrected number. June 2000 stays at 172.3 as in the first run.
- **What is compared now.** The test uses 84 prices: three for each of 28 elections. For 78 of them a print of the
  time shows the value, or BLS states that the index was not corrected in those years. The three of 1970 were read in a
  print of February 1971, half a year after the date. **Three are open:** June 1971 and June 1972 (election 1972) and
  January 1973 (election 1974). They were compared only with a print of 2000. If one proves wrong, it is corrected and
  the test runs again. The list with document, page and checksum is
  [`data/reference/cpi_known_on_august_15.csv`](../data/reference/cpi_known_on_august_15.csv).
  _(The three are no longer open: they were read in prints of the time and are right. See
  [Added Before the Third Run](#added-before-the-third-run).)_
- **The base of 1970.** Until the end of 1970 BLS printed the index with 1957-59 = 100. The plan names the series with
  1967 = 100, and that stays. The print of February 1971 is on this base (Economic Report of the President, table C-45).
- **A wrong label.** The input table of the first run says "release of July" beside each price. The values came from
  today's BLS file, with June 2000 replaced. The second table says for each election what was compared.
- **Nothing else changes.** The file with the rules, `src/election_prediction/evaluation/economics_2028.py`, is the
  same in both runs, byte for byte. The other economic values and the votes for President are the same.
- **What was known about the effect.** The check of the first run had tried the price of 2016 and the uncorrected
  history: no decision changed. The report on the history shows what steps 6 to 15 do to the present models. Their
  effect on S1 and S2, and the effect of the price of 1974, were not calculated before this was written.
- **Which run decides.** The second one, by the same rule. Both are published. If a formula passes now, that is
  reported first and the owner is asked before anything uses it.
- **Two more facts are shown, for information only.** For each formula with one number: in which elections the
  estimate had the expected sign, and the estimate over all elections with its 90 percent range.

**What the commit times prove.** The top of this page calls the commit time "the proof". That says too much. The plan
(`cf403a2`, 00:29), its additions (`cb5e653`, 01:56) and the first run (01:56 to 01:57) stand in this order in the git
history of one computer. Nothing had been pushed to a server when the test ran, and git takes its times from the
computer that makes the commit. So a person outside the project cannot check the order. The same holds for this section.

**A name.** This plan calls benchmark 3 "the present rule". It is only the stand-in for the national vote inside the
project's tests on past elections (`national_history_forecast`). It is not the national number of the live forecast:
in 2026 that was a band made from special elections. The reports now call it "stand-in of the backtests".

### Added After the Second Run

_Written 2026-12-24, after the second run. A check found four points above that are wrong or too short. No input, no
rule and no result changed, so there is no third run. Apart from two notes in brackets, the text of sections 11 and 12
above was left as it stood before the run._

1. **One correction is a judgement.** In Texas 22 in 2006 Shelley Sekula Gibbs was a write-in with 61,938 votes. The
   book of the Federal Election Commission prints no party for a write-in ([Federal Elections 2006][fec2006], PDF page
   120). The project counts her as a Republican. The reason: the Republican nominee had withdrawn, and on the same day
   she won the special election for the same seat as a Republican (PDF page 121). This is the only change of a national
   vote between the two runs. The first run did not count her, and it led to the same decision. All other corrections
   follow a document or a written rule. The rules are step 6 (a row that names nobody is no rival) and step 12 (a member
   counts for the party on today's ballot). One case of step 12 is still doubtful: New York 19 in 1988
   ([corrected history][history]).
2. **The table left out two changes behind S1 and S2.**
   - The House model also uses the national House share of the contested races. It changed in 20 of 25 elections,
     because of the 109 races and the one share in the table: by -1.20 points in 2006, -1.18 in 1984 and -0.80 in 2014.
     In 16 elections it fell by less than 0.80 points, and in 1992 it rose by 0.11. Two corrected totals (steps 7 and 8)
     move it by less than 0.001 points. The national formulas do not use this number. The [corrected history][history]
     lists every year, but counted from before step 1, so some numbers there are larger.
   - In 8 House and 2 Senate races the sitting member now counts for the other large party (step 12).
3. **18 prices fit their print only after conversion.** For the elections 1976 to 1986 the test uses the index with
   1967 = 100, for example 127.7 for January 1973. The page named in the list (CPI Detailed Report, June 2000, file
   page 76) prints only the index with 1982-84 = 100, for that month 42.6. All 18 fit after conversion. But one tenth
   there is about 0.3 points on the old base. So the last digit cannot be seen in that print; it comes from the BLS file
   of today. BLS states that the national index was not corrected between December 1974 and September 2000. The list
   said "Equal in this print" for these lines and now says what the page prints.
4. **A limit in deviation 4 was rounded down.** The largest difference between the two job tables, South Dakota aside,
   is 0.93 points (Maine, 1994), not "at most 0.9". These numbers, like the formula S2, use `100*ln`. In plain percent
   it is 0.94, and South Dakota has 4.7 percent more jobs in the adjusted table, not 4.6.

### Added Before the Third Run

_Written 2026-12-24, after the second run and before the third. The scores of the first two runs were known. The rules
did not change: the formulas, the benchmarks, the thresholds and sections 4, 5 and 10 hold word for word. Apart from one
note in brackets, the text above was left as it stood._

One past result behind S1 and S2 was still wrong. A second official document was found for it, so it is corrected, and
the test runs once more, as section 5 says.

| Input | Second run | Third run | What it enters | Document |
|---|---:|---:|---|---|
| Senate, Wyoming 1978, Democratic share | 62.2% | 37.8% | The present Senate model: this race, and the race of 1984, where the Republican Alan Simpson now counts as the sitting member and the seat no longer counts as open | Congressional Directory 1979, printed pages 197 and 383; Statistical Abstract 1979, printed page 502 (step 16 of the [corrected history][history]) |

- **How small the change is.** Four numbers change in the table of Senate races, in two races. The tables for the House
  and for President are the same, byte for byte. So are all economic values, all state figures and the national votes.
  The nine national methods and the House and presidential lines of S1 and S2 must therefore come out as in the second
  run. Only the Senate lines can move. S1 and S2 use elections from 1994 on; the two races enter only through the
  estimate of the present Senate model.
- **The three open prices are proven, and none changes.** June 1971 (121.5) and June 1972 (125.0) stand in the Economic
  Indicators of July 1972 (file page 28). January 1973 (127.7) stands in the Economic Report of the President of
  February 1974 (file page 306), which also prints June 1973 (132.4). The first prints of BLS show the same three values.
  So 81 of the 84 prices are shown to have been known on August 15 of their year. The other three, all for the election
  of 1970, were read in the print of February 1971.
- **What was known about the effect.** The report on the history shows what step 16 does to the present Senate model
  over all past elections, always predicting later from earlier ones: its average error goes from 6.225 to 6.213 points.
  The effect on S1 and S2 was not calculated before this was written.
- **Which run decides.** The third one, by the same rule. All three are published. If a formula passes now, that is
  reported first and the owner is asked before anything uses it.
- **The doubtful case of step 12.** Mario Biaggi's resignation of August 5, 1988 (New York 19) was now read in the
  Congressional Record. He still stood in November, and the rule asks who stands. So nothing changes here, and the
  question goes to the owner.

### Added After the Third Run

_Written 2026-12-24, after the third run. No input and no rule changed after it. Apart from three notes in brackets, the
text of sections 11 and 12 above was left as it stood before the run._

- **Result.** The same decision as in the first two runs: no formula passed, and nothing is promoted. Every number of the
  nine national methods is the same as in the second run.
- **What moved.** The error of the present Senate model in this test goes from 5.498 to 5.496 points. With S1 it goes
  from 5.510 to 5.506, with S2 from 5.512 to 5.507. Both still make the error larger, and both still have the wrong
  direction in every estimate. The errors of the House and presidential lines did not move.
- **S1 for the Senate now meets two of the six conditions, not one.** The new one: its error is "not larger without this
  step", that is, before the average error of each election is taken out. It is now 5.940 points with S1 and 5.942
  without. In the second run it was 5.942 with S1 and 5.938 without. The four other conditions still fail.
- **One sentence above was not exact.** It said that the House lines must come out as in the second run. All of them did,
  except one number: the adjusted p of S1 for the House went from 0.782 to 0.776 (both are 0.78 in the report). It is
  calculated for all four state formulas together, so the Senate has a part in it. The limit is 0.10.
- **Three notes in brackets now name the part they mean.** They stand in deviation 4 and at two places of this section.
  They said "the last part" or "the end" of the section. That was right until other parts followed.

[cpi1974]: https://fraser.stlouisfed.org/files/docs/publications/cpi/1970s/cpi_061974.pdf
[cpi2016]: https://fraser.stlouisfed.org/files/docs/publications/cpidr/cpi_201606.pdf
[history]: ../reports/history_corrections_2026-12-24.md
[fec2006]: https://www.fec.gov/resources/cms-content/documents/federalelections2006.pdf

## Pages Read on December 24, 2026

[Philadelphia Fed real-time data][rtdsm] and its terms, [BEA calendar 2027](https://www.bea.gov/news/schedule/next-year),
FRED terms, University of Michigan agreement, FRASER title page and the June 1994 release, House Clerk list of
statistics, and the news pages of section 7. The BLS pages were seen only as search results. The mid-August files of
NDPI, PCON and RUC were checked for every election 1966-2026: complete from 1970.

[rtdsm]: https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/real-time-data-set-for-macroeconomists
[ndpi]: https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/ndpi
[pcon]: https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/pcon
[ruc]: https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/ruc
[cpi]: https://www.bls.gov/opub/hom/cpi/presentation.htm
[fraser]: https://fraser.stlouisfed.org/title/state-employment-unemployment-9619
[clerk]: https://history.house.gov/Institution/Election-Statistics/Election-Statistics/
[fred]: https://fred.stlouisfed.org/legal/
[mich]: https://data.sca.isr.umich.edu/agreement.php
[ap]: https://www.ksat.com/news/politics/2026/10/28/what-to-know-about-the-ap-voter-poll/
[nbc]: https://www.nbcnews.com/politics/2026-election/exit-poll-trump-midterms-voters-economy-disapproval-rcna607045
[abc]: https://abc7news.com/20015855/
[cbs]: https://www.cbsnews.com/news/cbs-news-exit-polls-midterm-elections-2026/

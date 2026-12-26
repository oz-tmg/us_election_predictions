# Corrections to the Table of Past Results (December 24, 2026)

The table of past federal elections (MIT files, 1976 to 2024) held known errors. They are now corrected in code, in
sixteen steps. This page says what changed and by how much. No correction was kept or dropped because of its effect
on a score, and nothing here was compared with a result of 2026.

**The sealed forecast was made before these corrections and is not changed.** The errors themselves are described in
[data peculiarities](../docs/data-peculiarities.md). Three lists belong to this page:

- the [list of effects](history_corrections_2026-12-24_effect.csv): every changed race and every changed score, step
  by step, and for all steps together (before = before step 1, after = after step 16);
- the [list of names](history_corrections_2026-12-24_names.csv): 876 decisions about who is the sitting member;
- the [list of races with one named candidate](history_corrections_2026-12-24_one_name_races.csv), with the pages of
  the official books.

Steps 1 to 5 were made first. A second reader checked them and found more, which led to steps 6 to 14. An
independent check of all fourteen led to step 15. Step 16 waited for a second official document, which was found later
on the same day. Earlier versions of this page covered steps 1 to 5, 1 to 14 and 1 to 15. **Step 17 was added on December
25** and stands [apart](#step-17-virginia-2024). The lists and the tables of errors below end with step 16.

## What Was Corrected

| | Correction | What changed |
|---:|---|---|
| 1 | Blank, void, over- and undervoted ballots are not votes. They have a column of their own. | 262 races (207 House, 26 Senate, 29 President) lose these ballots from their totals. The runner-up changes in 28 House races. Three House races turn out to have had no named opponent. No two-party share changes. |
| 2 | Only a named person can win. The last round decides who holds a seat. | Maine 2 in 2022 was won by Jared Golden, not by "EXHAUSTED BALLOT", so in 2024 he is the sitting member. Louisiana 5 in 2004 stood twice in the House model, because the seat voted twice in 2002; now it stands once. |
| 3 | Party labels in seven Senate and two House races, each with an official document. | Two-party shares of nine races. Illinois 2022 goes from 0 to 0.578, Maryland 2022 from 0 to 0.659. |
| 4 | North Carolina 2020 in the table of governor and county votes. | 2,684,292 Democratic votes for President instead of 5,368,730. No other state changes. |
| 5 | Sitting members under another spelling: a middle initial, a suffix, a nickname in quotes, punctuation. | 353 House and 39 Senate races that read as open seats now have a sitting member. |
| 6 | A row that names nobody ("other", "scattering", a mixed row of blank ballots) makes no race contested. | 106 House races with one named candidate no longer count as contested. |
| 7 | Maine 2 in 2022 holds the last round alone. | The total is 311,278. It was 656,104 at first and 333,326 after step 1, which still counted the 21,655 first choices for Tiffany Bond and 393 write-ins of round 1. |
| 8 | California 36 in 1992 without the votes of district 37. | The total is 259,757 instead of 351,397. The two-party share does not change. |
| 9 | Printed candidates that the source marks as write-ins. | Four contests count as contested: Pennsylvania 3 in 1998, Virginia 9 in 2002, Arizona 6 in 2006, and President in the District of Columbia in 2020. |
| 10 | Texas 22 in 2006: Shelley Sekula Gibbs counts as a Republican. This is a judgement, see below. | The Democratic share goes from 1 to 0.553. |
| 11 | Two candidates with the full name of the member who left. | California 41 in 1980 and New York 19 in 1994 are open seats. |
| 12 | A member who runs for the other large party counts for the party on today's ballot. | 10 contests, among them Louisiana 5 in 2004. New Jersey 2 in 2020 and Missouri 8 in 1998 follow in step 13. |
| 13 | Sitting members under another first name, looked up one by one. | 329 House and 43 Senate races that read as open seats now have a sitting member. |
| 14 | Sitting members whose surname is misspelled, damaged or changed in the source. | 68 House and 5 Senate races, in the same way. |
| 15 | Paul Wellstone, senator for Minnesota, died on October 25, 2002, before the election. The source still has 11,381 votes for his name. | He no longer counts as a sitting member who ran and lost. The seat reads as open, last held by a Democrat. No vote changes. |
| 16 | Wyoming's Senate contest of 1978. The source and the Clerk's book print the two numbers exchanged. | The Republican Alan Simpson won with 82,908 votes to 50,456. The Democratic share goes from 0.622 to 0.378. In 1984 he is the sitting member; the seat had read as open. |

Steps 3, 7 to 11 and 13 to 16 follow tables in `data/reference`, which give a document, a page and a checksum for each
line.

## Before and After

Average error in points of vote share, and how often the 90 percent range held the result. "One year left out" fits
the model on all other years. "Forward only" fits it on earlier years.

| Model and test | Error before | After step 5 | After step 16 | Range before | Range after | Races |
|---|---:|---:|---:|---:|---:|---:|
| House, one year left out | 7.86 | 7.79 | 7.48 | 90.2% | 90.9% | 7,671 to 7,576 |
| House, forward only | 6.54 | 6.48 | 6.43 | 91.3% | 90.3% | 5,636 to 5,638 |
| Senate, one year left out | 8.52 | 8.27 | 8.02 | 92.8% | 92.7% | 858 to 860 |
| Senate, forward only | 6.45 | 6.43 | 6.27 | 93.5% | 93.6% | 661 to 667 |
| Senate with open-seat term, one year left out | 8.47 | 8.22 | 8.01 | 92.5% | 92.6% | 858 to 860 |
| Senate with open-seat term, forward only | 6.38 | 6.37 | 6.21 | 94.4% | 93.6% | 661 to 667 |
| President, one year left out | 4.17 | 4.16 | 4.16 | 84.5% | 84.5% | 612 |
| President, forward only | 4.67 | 4.67 | 4.67 | 88.7% | 88.7% | 408 |

The error for the President moves by less than 0.001 points, all of it in step 1.

**More than half of the House's gain in the first row is not a better forecast.** Step 6 takes 93 races out of the
test, and those had very large errors. On the 7,574 races that are scored before and after, the error goes from 7.64
to 7.48.

Which step moves what: the error after each step. The steps left out move no error by 0.01 points or more.

| After step | House, one year left out | House, forward only | Senate, one year left out | Senate, forward only |
|---|---:|---:|---:|---:|
| Before all | 7.858 | 6.538 | 8.523 | 6.454 |
| 1, blank ballots | 7.843 | 6.539 | 8.523 | 6.454 |
| 3, party labels | 7.829 | 6.526 | 8.319 | 6.479 |
| 5, spelling of members | 7.790 | 6.482 | 8.271 | 6.430 |
| 6, races with one name | 7.570 | 6.463 | 8.271 | 6.430 |
| 12, members who changed party | 7.557 | 6.451 | 8.243 | 6.390 |
| 13, members looked up | 7.498 | 6.430 | 8.063 | 6.285 |
| 14, damaged surnames | 7.481 | 6.431 | 8.052 | 6.265 |
| 15, a senator who had died | 7.481 | 6.431 | 8.043 | 6.255 |
| 16, Wyoming 1978 | 7.481 | 6.431 | 8.016 | 6.268 |

**Some corrections make a score worse, and they stay.** This table names every rise of an average error, also the
smallest. All other steps lower the eight errors or leave them as they are.

| Step | Model and test | Error before the step | After | Rise |
|---:|---|---:|---:|---:|
| 1 | House, forward only | 6.53772 | 6.53942 | 0.00170 |
| 1 | Senate, one year left out | 8.52258 | 8.52269 | 0.00011 |
| 1 | Senate, forward only | 6.45379 | 6.45381 | 0.00003 |
| 1 | Senate with open-seat term, one year left out | 8.46962 | 8.46975 | 0.00013 |
| 1 | Senate with open-seat term, forward only | 6.38027 | 6.38035 | 0.00008 |
| 3 | Senate, forward only | 6.45381 | 6.47863 | 0.02481 |
| 3 | Senate with open-seat term, forward only | 6.38035 | 6.39333 | 0.01298 |
| 8 | House, one year left out | 7.57010 | 7.57010 | less than 0.00001 |
| 8 | House, forward only | 6.46260 | 6.46261 | 0.00001 |
| 9 | House, one year left out | 7.57010 | 7.57277 | 0.00267 |
| 10 | House, forward only | 6.46223 | 6.46253 | 0.00030 |
| 11 | House, forward only | 6.46253 | 6.46469 | 0.00216 |
| 14 | House, forward only | 6.43024 | 6.43118 | 0.00094 |
| 16 | Senate, forward only | 6.25514 | 6.26791 | 0.01277 |

In step 3 six more Senate races are scored; on the others the error stays at 6.45. Step 9 adds two House races to the
test with one year left out, and step 10 adds one to the forward test. Other scores of the tests (Brier score, log
score, root mean square error) also rise in some steps. They stand in the [list of
effects](history_corrections_2026-12-24_effect.csv), which gives the errors as shares with six decimal places, so
that the smallest rises above read as zero there.

The ranges changed too. In the forward test of the House the 90 percent range held the result in 91.3 percent of the
races and now holds it in 90.3 percent; the 95 percent range fell from 95.5 to 94.8 percent. In the forward test of
the Senate with the open-seat term they fell from 94.4 to 93.6 and from 97.3 to 96.9 percent. In the forward test of
the Senate without that term the 95 percent range fell from 97.3 to 97.2 percent.

The Democratic share of the national House vote, which the House model uses, is lower in most years, mainly because
of step 6. In points: 1978 -0.11, 1984 -1.18, 1986 -0.66, 1988 -0.45, 1990 -0.69, 1992 +0.11, 1994 -0.34, 1996
-0.10, 1998 -0.41, 2000 -0.77, 2002 -0.78, 2004 -0.61, 2006 -1.20, 2008 -0.79, 2010 -0.08, 2012 -0.28, 2014 -1.05,
2016 -0.86, 2020 -0.31, 2022 -0.15 and 2024 -0.72. It does not change in 1976, 1980, 1982 and 2018.

| Fitted number | House before | House after | Senate with open-seat term before | after |
|---|---:|---:|---:|---:|
| Lean of the district or state | 0.541 | 0.489 | 0.529 | 0.553 |
| National House vote | 0.893 | 0.835 | | |
| Democratic member runs | 0.085 | 0.087 | 0.072 | 0.084 |
| Republican member runs | -0.074 | -0.084 | -0.126 | -0.124 |
| Open seat held by a Democrat | | | 0.029 | -0.007 |
| Open seat held by a Republican | | | -0.071 | -0.055 |
| Spread of the errors | 0.112 | 0.106 | 0.125 | 0.116 |

The advantage of an open Senate seat held by a Democrat is gone. It went away in steps 5 and 13, when members who ran
again were recognised.

In the history the last winner ran again in 88.4 percent of the House seats, not in 79.3, and in 75.7 percent of the
Senate seats, not in 63.7. 950 House and 177 Senate seats read as open; before it was 1,699 and 264.

## How the Names Were Checked

**The rule (step 5).** It is written down in [`same_person.py`](../src/election_prediction/features/same_person.py).
At first it changed 393 races. All were compared with a public list of the terms of the members of Congress. In 359
the same person sat before and after the election. In 33 the member left Congress; these were read one by one, and
all were the same person. One was wrong: in California 52 in 2008 Duncan D. Hunter followed his father Duncan
Hunter.

**The table (steps 11, 13 and 14).** 407 candidates with the last winner's surname did not fit the rule. They were
looked up in the files of the Federal Election Commission. A person keeps the same candidate number in every
election for the same office. 371 have one number in both contests, with a name, a party and a state that fit; for
Dan Quayle in 1978 the page of the House historian says that he was elected in 1976 and 1978. 35 are another person:
a son, a widow, another relative or a stranger. The same search found 73 members whose surname differs in the
source, such as "TODD KINARD" for Todd Tiahrt (Kansas 4 in 2004), and two pairs of namesakes. All 482 lines were
then read a second time against the stored files, and no line had to be changed.

**A member who had died (step 15).** The table got one more line, for Paul Wellstone. "Federal Elections 2002" of
the Federal Election Commission (PDF page 24) and the statistics of the Clerk of the House (PDF page 23, footnote 1)
both give the day of his death and name Walter F. Mondale as the new nominee. After that all 7,809 seats in which a
member was said to run, his included, were compared with the public list of terms. In no other seat had the person
left before election day. That list is not complete: it does not know that Mario Biaggi resigned in 1988 (see below).

**Alan Simpson (step 16).** The Congressional Directory of 1979 (printed page 383) gives the Democrat 50,456 and the
Republican 82,908 votes, and on page 197 it says that Simpson was elected on November 7, 1978. The Statistical Abstract
of 1979 (printed page 502) has the same numbers in thousands: 50 and 83 of 133, and 62.2 percent for the leading
party. The source calls him ALAN KOOI SIMPSON in 1978 and AL SIMPSON in 1984, so the table also got a line for 1984:
both contests have the candidate number S8WY00023, and the commission's file of 1984 marks him as the sitting member.
The comparison with the public list of terms was then repeated. In none of the 7,809 seats does it name a member who
had left before election day.

What is not covered: 161 of the seats that read as open were defended by somebody who had come to office by a special
election or an appointment. The table asks whether the last regular winner runs, so it does not count them.

## Side Study: Not a Forecast, Not a Correction of the Sealed Run

How far would the projection of October 29 have moved with these corrections? It was repeated from its frozen inputs,
and the repeat equals the original in every number. Then only the history was exchanged. The five rows are the five
assumptions of the published band.

| Assumption | House seats | Chance of the House | Senate seats | Chance of the Senate |
|---|---:|---:|---:|---:|
| 0.25 | 234.7 to 230.8 | 58.4% to 56.5% | 51.1 to 50.8 | 48.1% to 46.1% |
| 0.33 | 240.3 to 236.1 | 61.6% to 59.8% | 51.7 to 51.4 | 51.7% to 50.0% |
| 0.50 | 252.3 to 247.3 | 68.1% to 66.5% | 53.0 to 52.7 | 59.1% to 58.1% |
| 0.75 | 270.0 to 263.9 | 76.2% to 74.7% | 55.0 to 54.8 | 69.8% to 69.5% |
| 1.00 | 287.8 to 280.9 | 83.2% to 82.0% | 56.9 to 56.9 | 79.1% to 79.6% |

Seats and chances are those of the Democrats. In the House, steps 1 to 5 take 1.3 to 2.9 seats, step 6 another 2.3
to 2.6, and steps 7 to 16 together 0.3 to 1.4. In the Senate only steps 3, 12 to 14 and 16 matter, each by 0.1 to 0.3
seats; step 15 moves no seat's share by more than 0.1 points, step 16 none by more than 0.33 and no House seat at all.
All steps together move no House seat by more than 2.9 points and no Senate seat by more than 4.1 (Michigan, New
Hampshire, Minnesota and Illinois, open seats held by a Democrat). All of this is small beside the range of the
forecast, which is more than 200 House seats wide. The study also holds the correction of December 23 (votes on joint
party lines). By itself that one moves four House seats by up to 1.0 points and no average.

## Side Effects Outside the Main Table

- **County table.** Step 4 also changes 100 North Carolina rows in `coattails_county.parquet`, one for each county.
- **List of the seats of 2026.** The party of Wyoming's senator changes from "OTHER" to Republican in
  `race_universe_2026.parquet`. No other seat changes.
- **Massachusetts 3 to 7.** In 2024 each had one named candidate. So the model no longer uses these results for the
  practice run in the [backtest report](forecast_backtest_report.md), and the five seats fall back to the average
  lean.
- **Reports.** The build also rewrites five files that are in git: `data_quality_report.md`,
  `forecast_backtest_report.md`, `p1_results.json`, `source_validation_report.md` and
  `model_cards/presidential_fundamentals_v0.md`. They now show the corrected history. The stored ones of October 7
  were also older than the correction of December 23, so some of their numbers move a little for that reason. The
  figures of blog posts 1 to 3 are drawn from `p1_results.json`; drawn again, they would show other numbers than the posts.
- **Report on the county table.** The second build adds a section to `governor_ingestion_report.md`, about six state-years in
  which a large party shows no votes. The code has written it since September 4; the stored report is older. This does not come
  from the corrections, so the stored report is left as it is.

## Still Doubtful

- **Texas 22 in 2006 (step 10) is a judgement.** The commission prints no party for the write-in Shelley Sekula
  Gibbs in this contest. The Republican nominee had withdrawn, and on the same day she won the special election for
  the same seat as a Republican, one of four.
- **Alaska 2010.** Lisa Murkowski won as a write-in against her party's nominee. She is a Republican here, as in the
  commission's list of winners.
- **Blank ballots in mixed rows.** 554 races keep rows such as "BLANK VOTE/SCATTERING", or rows that are blank
  ballots under another name (New York 1990 and 1994 "write-in", Massachusetts 1986 and 1990 "other"). They stay in
  the totals and are flagged. Without them the national House share would be lower by 0.03 to 0.24 points in most
  elections from 1986 to 2014.
- **Maine 2 in 2018** stays set aside. The certified last round is known (142,440 to 138,931), but a recorded
  decision leaves the race out until the owner decides.
- **Wyoming's Senate contest of 1978 (step 16).** The state's own count of 1978 was not found online. The two books of
  1979 agree with each other, and the winner is certain.
- **New York 19 in 1988.** By the rule of step 12 Mario Biaggi counts as a sitting Republican, although he had left the
  House: he resigned by letters of August 5, 1988, "effective immediately" (Congressional Record of August 8, 1988,
  volume 134, part 15, page 21026). The case differs from step 15: he did stand. The commission's book prints him as the
  Republican with 37,454 votes ("Federal Elections 88", PDF page 64). The table asks whether the last regular winner
  runs, and he did. Whether a member who has resigned should count as sitting is a question for the owner.
- **Arizona 6 in 2006 (step 9).** The commission's book has the Libertarian on the ballot in November, the Clerk's
  book calls him a write-in. The project follows the commission.
- **New York 18 and 21 in 1996** show the same number of blank ballots, 27,852. The Clerk's book prints it for both.

## Step 17: Virginia 2024

The source has 2,333,778 votes for Kamala Harris and 2,074,097 for Donald Trump in Virginia in 2024. The Governor's
certificate and the book of the Clerk of the House have 2,335,395 and 2,075,085, together 2,605 more. The missing votes
are those of Rockingham County. The results sheet of the Federal Election Commission has the low numbers too. A test of
House districts found it, because one of two compilations had more votes there than the "certified" total. All seven rows
and the total are corrected, with document, page and checksum in `data/reference/vote_corrections.csv`.

Virginia's two-party share goes from 52.946 to 52.951 percent. The national share of 2024, which two of the model tables
use, moves by 0.0002 points, and no winner changes. The average error of the presidential and Senate
models moves by less than 0.001 points. All 51 totals of 2024 were compared with the Clerk's book. In the votes of the two
parties only Maine (301 and 140 votes) and New York, where the Clerk lists party lines apart, also differ. The sealed
forecast and the economic test of December 24 were made before this step and are not run again.

The step changes 8 of the 25 files: `race_results` and `election_returns` (each as `.parquet` and `.csv`),
`presidential_panel.parquet`, `senate_panel.parquet`, `race_universe_2026.parquet`, and only the date in
`quarantined_returns.parquet`. The files as they were are in
`data/raw/_backups/gold_and_silver_before_virginia_2024_2026-12-25`. Keep them.

## The Tables in the Main Folder

The corrected tables are 25 files in `data/gold` and `data/silver`. **They are not in git, so new commits do not bring
them.** They were not built in the main folder. The build ran in separate folders, from the stored source files and
without network. Its files are copied in, and their checksums are compared with the expected ones. The main folder got
the tables of steps 1 to 15 on December 24, 2026.

The tables of step 16 have to be copied there together with the commits of step 16. Before that, all 2,506 tests passed
on them in a separate folder, and none was skipped. One number shows which tables a folder holds: the Democratic share
(`two_party_dem_share`) of Wyoming's Senate contest of 1978 in `race_results`. It is 0.622 with steps 1 to 15 and 0.378
with step 16. The test `tests/data_quality/test_stored_past_results.py` reads the four `.parquet` files named in the next
paragraph. It fails where they are older than the corrections in git, or where only some of them were replaced. It is
skipped where they are not there.

Step 16 changes 6 of the 25 files: `race_results` and `election_returns` (each as `.parquet` and `.csv`),
`senate_panel.parquet` and `incumbency_us_senate.parquet`. The other 19 are the same, byte for byte. The economic test
reads four of the tables. Copies belong in `data/raw/_backups/gold_of_the_second_economics_run_2026-12-24` (steps 1 to
15) and `data/raw/_backups/gold_of_the_third_economics_run_2026-12-24` (step 16).

To build them again, run in the main folder:

1. `.venv/bin/ep-build-p1 --require-live` (it downloads the Census tables and maps again and needs the Census key);
2. `.venv/bin/python -m election_prediction.build_governor` (about 20 minutes).

The first command also leaves seven new files in `data/manifests`, which describe the files it read.

A copy of the old `data/gold` and `data/silver` exists in
`data/raw/_backups/gold_and_silver_before_history_corrections_2026-12-24`. **Keep it.** The tables behind the
October 29 projection and the registered comparators exist only there. The two tables behind the sealed forecast are
in `data/raw/_backups/sealed_panels_2026-11-03`; keep them too. `scripts/build_registered_comparators.py` finds its
inputs by checksum, and on December 24 it gave the committed files again, byte for byte. Other scripts of October do
not check; they are named in the [registry](../docs/dataset-registry.md). The sealed files themselves are in git and
do not change. The daily capture of results does not read these tables.

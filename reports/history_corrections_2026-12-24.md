# Corrections to the Table of Past Results (December 24, 2026)

The table of past federal elections (MIT files, 1976 to 2024) held known errors. Five of them are now corrected in
code. This page says what changed and by how much. No correction was kept or dropped because of its effect on a
score, and nothing here was compared with a result of 2026.

**The sealed forecast was made before these corrections and is not changed.** The errors themselves are described in
[data peculiarities](../docs/data-peculiarities.md). Every changed race stands in the
[list of effects](history_corrections_2026-12-24_effect.csv).

## What Was Corrected

| | Correction | What changed |
|---:|---|---|
| 1 | Blank, void, over- and undervoted ballots are not votes. They have a column of their own. | 262 races (207 House, 26 Senate, 29 President) lose 6.4 million ballots from their totals. The runner-up changes in 28 House races. Three House races turn out to have had no named opponent. No two-party share changes. |
| 2 | Only a named person can win. The last round decides who holds a seat. | Maine 2 in 2022 was won by Jared Golden, not by "EXHAUSTED BALLOT", so in 2024 he is the sitting member. Louisiana 5 in 2004 no longer stands twice in the House model. |
| 3 | Party labels in seven Senate and two House races, each with an official document. | Two-party shares of nine races. Illinois 2022 goes from 0 to 0.578, Maryland 2022 from 0 to 0.659. |
| 4 | North Carolina 2020 in the table of governor and county votes. | 2,684,292 Democratic votes for President instead of 5,368,730. No other row changes. |
| 5 | Sitting members under another spelling: a middle initial, a suffix, a nickname in quotes, punctuation. | 353 House and 39 Senate races that read as open seats now have a sitting member. |

## Before and After

Average error in points of vote share, and how often the 90 percent range held the result. "One year left out" fits
the model on all other years. "Forward only" fits it on earlier years.

| Model and test | Error before | Error after | Range before | Range after | Races |
|---|---:|---:|---:|---:|---:|
| House, one year left out | 7.86 | 7.79 | 90.2% | 90.5% | 7,671 to 7,667 |
| House, forward only | 6.54 | 6.48 | 91.3% | 91.3% | 5,636 |
| Senate, one year left out | 8.52 | 8.27 | 92.8% | 92.6% | 858 to 860 |
| Senate, forward only | 6.45 | 6.43 | 93.5% | 93.1% | 661 to 667 |
| Senate with open-seat term, one year left out | 8.47 | 8.22 | 92.5% | 92.4% | 858 to 860 |
| Senate with open-seat term, forward only | 6.38 | 6.37 | 94.4% | 94.3% | 661 to 667 |
| President, one year left out | 4.17 | 4.17 | 84.5% | 84.5% | 612 |
| President, forward only | 4.67 | 4.67 | 88.7% | 88.7% | 408 |

The set of races is not quite the same before and after, because a race without a share could not be scored. Step 3
makes the Senate's forward-only error a little larger (6.45 to 6.48), because six more races are scored; on the races
scored both times it stays at 6.45. Step 5 brings most of the gain in the House, step 3 in the Senate.

The Democratic share of the national House vote, which the House model uses, falls by up to 0.39 points: 1998 by
0.10, 2014 by 0.25, 2016 by 0.39, 2020 by 0.31, 2022 by 0.11, 2024 by 0.22. In all other years the change is below
0.01.

| Fitted number | House before | House after | Senate with open-seat term before | after |
|---|---:|---:|---:|---:|
| Lean of the district or state | 0.541 | 0.521 | 0.529 | 0.555 |
| National House vote | 0.893 | 0.869 | | |
| Democratic member runs | 0.085 | 0.087 | 0.072 | 0.080 |
| Republican member runs | -0.074 | -0.078 | -0.126 | -0.126 |
| Open seat held by a Democrat | | | 0.029 | 0.008 |
| Open seat held by a Republican | | | -0.071 | -0.068 |
| Spread of the errors | 0.112 | 0.111 | 0.125 | 0.118 |

## How the Names Were Checked

The rule is written down in [`same_person.py`](../src/election_prediction/features/same_person.py). At first it
changed 393 races. All were compared with a public list of the terms of the members of Congress.

- In 359 races the same person sat before and after the election. In 33 the member left Congress; these were read one
  by one, and all were the same person.
- One was wrong: in California 52 in 2008 Duncan D. Hunter followed his father Duncan Hunter. That is 1 in 393, or
  0.25 percent. It is now an exception in the code, so 392 changes remain.
- 70 random changes were also read by hand. The same case was the only error, 1 in 70 or 1.4 percent.
- The Federal Election Commission marks sitting members with "(I)". In the five of its books that could be searched
  (2006, 2008, 2010, 2016, 2022), 64 of 65 changes carry the mark. The one without it is the Hunter case.

407 candidates with the last winner's surname were left alone, because a first name, a full middle name, an initial
or a new "Jr." differs. At least 354 of them are the sitting member, and at least 23 are a son, a wife or somebody
else. So of the 1,570 seats that still read as open, more than one in five is not. The
[list](history_corrections_2026-12-24_names.csv) shows every case. A list of members with a fixed number for each
person would settle them; that is a decision for later.

## Side Study: Not a Forecast, Not a Correction of the Sealed Run

How far would the projection of October 29 have moved with these corrections? It was repeated from its frozen inputs,
and the repeat equals the original in every number. Then only the history was exchanged. The five rows are the five
assumptions of the published band.

| Assumption | House seats | Chance of the House | Senate seats | Chance of the Senate |
|---|---:|---:|---:|---:|
| 0.25 | 234.7 to 233.4 | 58.4% to 57.8% | 51.1 to 50.8 | 48.1% to 45.5% |
| 0.33 | 240.3 to 238.8 | 61.6% to 61.0% | 51.7 to 51.4 | 51.7% to 49.5% |
| 0.50 | 252.3 to 250.4 | 68.1% to 67.4% | 53.0 to 52.7 | 59.1% to 57.4% |
| 0.75 | 270.0 to 267.6 | 76.2% to 75.6% | 55.0 to 54.7 | 69.8% to 68.7% |
| 1.00 | 287.8 to 284.9 | 83.2% to 82.7% | 56.9 to 56.7 | 79.1% to 78.8% |

Seats and chances are those of the Democrats. In the House, step 1 takes 0.8 to 1.5 seats and step 5 another 0.5 to
1.3. In the Senate only step 3 matters, 0.2 to 0.3 seats. Steps 2 and 4 move nothing. No single seat moves by more
than 1.5 points in the House and 2.2 in the Senate. All of this is small beside the range of the forecast, which is
more than 200 House seats wide. The study also holds the correction of December 23 (votes on joint party lines). By
itself that one moves four House seats by up to 1.0 points and no average.

## Still Doubtful

- **Blank ballots in mixed rows.** 554 races keep rows such as "BLANK VOTE/SCATTERING", or rows that are blank ballots
  under another name (New York 1990 and 1994 "write-in", Massachusetts 1986 and 1990 "other"). They stay in the
  totals and are flagged. Without them the national House share of 1986 to 2014 would be lower by 0.06 to 0.43
  points. Official books show that the doubtful rows checked are blanks: for the New York Senate race of 1994, the
  row "SCATTER" is exactly the difference between the file and the official total.
- **Alaska 2010.** Lisa Murkowski won as a write-in against her party's nominee. She is now a Republican, as in the
  commission's list of winners. This is the most debatable label.
- **Texas 22 in 2006.** The commission prints no party for the write-in Shelley Sekula Gibbs in this contest. She is
  left without one, and the Democratic share reads 1. With a party it would be 0.553.
- **Races against unnamed people.** 22 House races count as contested only because of a mixed row or a row of unnamed
  write-ins.

## What Remains to Be Done

The stored tables in the main folder are still the old ones. They change when somebody runs
`ep-build-p1 --require-live` and `python -m election_prediction.build_governor` there. **Copy `data/gold` and
`data/silver` to another folder first.** The tables behind the October 29 projection and the registered comparators,
such as `house_panel.parquet`, exist only in `data/gold`, and a new build writes over them. The sealed files
themselves are in git and do not change. The daily capture of results does not read these tables.

# Data Peculiarities

What is odd in the data of this project, what it does to the numbers, and what the project does about it. Read
it before you quote a figure, add up a file or compare two years. _Position on December 24, 2026._

**The rule for this page.** Whoever finds an oddity adds it here on the same day, with what is odd (in figures),
what it does to a number, what the project does about it, and the source. A solved entry stays.

**Words.** The *two-party share* is the Democratic votes divided by the Democratic and Republican votes
together. The *history* is the project's table of certified results from 1976 to 2024, built from the files of
the MIT Election Data and Science Lab (here "the MIT files"). The *ledger* is the project's daily record of the
2026 results, explained in the [runbook][runbook]. A *canvass* is the final official count. A *precinct* is the
smallest area with a count of its own.

**Status.** *Handled in code*: a program corrects it or refuses the file. *Recorded decision*: a person decided,
and the reason is written down. *Known, not handled*: numbers are still affected or at risk; [listed at the
end](#open). *Watch for it*: the project is not affected, but a reader can be misled.

Errors of the history were corrected on December 24, 2026, in sixteen steps, and Virginia's vote for President in 2024
on December 25. The [report][history-report] shows
what each step changed, before and after. The sealed forecast was made before and stays as it is.

## The Ones That Change a Number

1. [Nevada hides some votes](#nv-rule). A hidden or missing county figure is not zero.
2. [Blank ballots are counted as votes](#blank) in 554 races of the history, mostly of New York and Massachusetts
   before 2016. In 262 others this is corrected since December 24.
3. [The winner's share is too low](#winner-share) in the same 554 races, by up to 40 points.
4. [One House seat was "won" by exhausted ballots](#me02-2022): Maine 2 in 2022, corrected on December 24.
5. [A party label was wrong or missing](#labels) in ten races; a clear win read as a total defeat. Corrected on
   December 24.
6. [A sitting member was not recognised](#incumbents) in 837 races, because the name was spelled in another way.
   Corrected on December 24.
7. [A race with one named candidate counted as contested](#one-name) in 106 House races. Corrected on December 24.
8. [A share of 0 or 100 percent](#one-party) often says who was on the ballot, not how a place votes.
9. [Ranked choice gives two results](#rcv), first choices and last round. Do not mix them.
10. [The easiest file can be the old one](#old-files). Alabama's was up to 1,789 votes off.
11. [Precinct files leave out or repeat votes](#precinct-gaps), often while the share still looks right.
12. [The same district number can mean another area](#new-lines). 173 House seats have new lines.

## Counts Hidden, Joined or Changed for Privacy

If very few people voted in a place, a full count can show how one person voted. States deal with this in
different ways. **The project's rule: a hidden count is unknown, not zero. It is not worked out by subtraction
and not filled in** ([checklist][checklist], [dataset registry][registry]).

<a id="nv-rule"></a>**Nevada: the rule and its threshold** (2018 to 2026). Keep three things apart.

- *The law* speaks of precincts, and of joining, not of hiding. If a precinct has "fewer than 10 returns" from
  early voting, or fewer than 10 of mail ballots, these must be reported together with the regular votes of the
  precinct ([NAC 293.357][nac357]). So the law counts ballots of one kind, not votes in one contest. The
  statutes behind it give no number: both kinds are reported separately unless that "would violate the secrecy"
  of a voter's ballot ([NRS 293.3606 and 293.269935][nrs]). In a county's abstract of votes, the clerk may also
  put all precincts with "less than 10 registered voters" into one ([NAC 293.358][nac358]).
- *The practice* of the Secretary of State goes further. The notes of the MIT files for 2018 and 2020 quote the
  state's files: an asterisk replaces the numbers where the turnout of a precinct for a race is "greater than 0
  but less than 10", "as required by Nevada Law". The law is not named. In the files of 2020 to 2024 the whole
  contest is then hidden, never one candidate alone.
- *Our reading:* the rules found do not order this hiding, and none speaks of a county's part of a district,
  which is what the state's 2026 results hide. A [news site][ban] says that the law allows it for "ten or fewer
  voters inside an area", without naming the law. "Nevada law hides county results under 10 votes" is therefore
  not a safe sentence.

<a id="nv-lincoln"></a>**Nevada: Lincoln County in U.S. House District 2** (2026). Only a tiny corner of the
county is in District 2. There the state's official abstract of votes, the certified document, prints
"Data Hidden *" for all three candidates, with the note "Insufficient Turnout, Data Hidden to Protect Voter
Privacy". Above the table it says "Totals and percentages exclude hidden county votes". The state's results page
of November 4 did the same.

- *Effect:* the district total leaves these votes out, and the counties cannot all be checked. If the practice
  for precincts applies here (our reading), at most 9 votes are missing. That moves the two-party share by less
  than 0.002 points and cannot change the winner. The certified total (324,866 votes, a lead of 20,437) is
  therefore not every vote that was cast.
- *Not uniform:* the same documents show other county parts with fewer than ten votes.
- *What the project does:* handled in code. The [Nevada reader][nv] accepts a hidden county only for the two
  small county parts it knows, leaves the votes out and names the county in a warning ([check][nv-check];
  [runbook][runbook], "Work of December 23"). Do not look for the missing number.

<a id="nv-2024"></a>**Nevada: the same corner in 2024.** The official 2024 page printed 0 there for every
candidate, without a mark, although votes were cast. They are inside the district total, which is higher than
its counties together by fewer than ten votes. So 2024 has a false zero and a full total, 2026 an open mark and
a short total. Handled in code: the [reader][nv] allows exactly this difference and keeps the votes unnamed.

<a id="nv-precincts"></a>**Nevada: hidden precincts** (2020, 2022, 2024). For President in 2024, 124 of 1,671
precincts are hidden, and the others add up to a few hundred votes less than the certified count. The exact
gap is left out on purpose: it would say how many votes are hidden, and for whom. The two-party share hardly
moves: by less than 0.01 points for the state and less than 0.1 for any county. For exact votes use certified
county totals. Known, not handled (next entry).

<a id="mask-code"></a>**The project's own readers take a hidden count for a number** (2020 to 2024). The MIT
files mark a hidden count with -1 in 2020 and with an asterisk in 2022 and 2024. Two readers turn the asterisk
into 0 without a message and add the -1 as if it were a vote. In Nevada 2020 this wrongly takes away 256
large-party votes, and the county table holds 98 New Mexico rows below zero. The large parties' shares hardly
move; small parties' counts are wrong. Known, not handled: `features/cd_baseline.py` and `data/governor.py` in
`src/election_prediction/`.

<a id="other-states"></a>**Other states that hide or join small counts.** The last column compares the precinct
sum for President 2024 with the certified total.

| State | What the file shows | The rule, where one was found | Votes short, D / R |
|---|---|---|---|
| New Mexico | Single candidates hidden; the smallest count shown is 6, and no zero is shown | Fewer than 5 voters: one total, not by way of voting (1.10.33.8 NMAC, read in a [paper][nm-paper]) | 47 / 10 |
| California | 4,684 of 50,034 precincts hidden | "fewer than ten voters" ([Statewide Database][swdb]); its DBF files print 0 instead | 6,765 / 9,979 |
| Kansas | 13 precincts with the law's number in place of votes, or blank | Fewer than 20 registered voters: joined with a neighbour ([K.S.A. 25-2701][ksa]) | 17 / 27 |
| Utah | 378 of 3,105 precincts show 0, none shows 1 to 8, no mark | None found | 184 / 401 |
| Washington | 349 of 5,356 precincts show 0, no mark | Precincts may be joined to protect secrecy; no number ([RCW 29A.60.230][rcw]) | 2,448 / 2,715, cause not known |
| Colorado | No precinct shows 1 to 9 votes, yet the sum fits | None found | none |
| New York | Gaps in Jefferson and Dutchess, "protected precincts" | Note of the [supplier][medsl24] | not measured |
| Florida | 0 for early, mail or election day votes can mean 1 to 9; "Total Votes" is right | [Rule 1S-2.053][fl-rule] | not measured |

A 0 in such a file can mean "unknown". Small parties suffer most: New Mexico's precincts show 321 of the 2,442
votes of one candidate. Take their votes from the state's result. Kansas is a recorded decision: the file is not
used for districts ([evidence review][evidence]). The others are known, not handled; the gaps are far inside the
project's limit of one percent, so nothing warns.

<a id="noise"></a>**Numbers changed on purpose** (North Carolina precinct files; 2020 Census blocks). North
Carolina also publishes files sorted back to home precincts, with small random changes to protect voters. They
are not the official count. The block counts of the 2020 Census carry such changes too: large sums are fine,
single small areas are not. Recorded decision: the project uses the original files and does not try to undo any
change ([review][evidence]).

## Totals That Count Different Things

<a id="blank"></a>**Blank and spoiled ballots counted as votes** (1976 to 2024). The MIT files list blank, void,
over- and undervoted ballots like candidates, and until December 24, 2026 the history added all of them to "other
votes" and "total votes". Since then three groups are kept apart, by the label of the row and not by its size:

- *No valid vote:* `BLANK`, `BLANKS`, `BLANK VOTE(S)`, `VOID`, `VOID VOTE`, `SPOILED`, `OVER VOTE(S)`,
  `OVERVOTES`, `UNDER VOTES`, `UNDERVOTES`, `EXHAUSTED`, `EXHAUSTED BALLOT(S)`. They stand in 207 House, 26 Senate
  and 29 presidential races from 2000 on, 6.1 million ballots. They are no votes any more: a column of their own
  (`no_vote_ballots`) holds them, and no total, share, runner-up or mark for a contested race counts them.
- *Mixed:* `BLANK VOTE/SCATTERING` and `BLANK VOTE/VOID VOTE/SCATTERING` hold blank ballots and write-in votes in one
  row: 427 House, 21 Senate and 15 presidential races from 1992 to 2014. The file does not say how many are which.
- *Doubtful:* the row "write-in" of New York's House races in 1990 and 1994, the row "other" of Massachusetts in
  1986 and 1990, and four Senate rows of the same kind (New York 1976, 1986 and 1994, Massachusetts 1990). For 1990
  and 1994 the books of the Federal Election Commission show what they are. In Massachusetts 1 in 1990 they
  list 145 write-in votes and the row holds 10,533. In New York's Senate race of 1994 they list none, and the row,
  538,150, is exactly what the file's total has too much ([1990][fec90], PDF pages 12, 35 and 43; [1994][fec94], PDF
  pages 23 and 103). So nearly all of it is blank ballots.

Mixed and doubtful rows still count as votes, as before: 554 races. The column `doubtful_votes` shows how many
votes that concerns. An unknown label that reads like a count of ballots stops the build. In the House of 2024:

| State | Ballots without a valid choice | Part of the total | State | Ballots | Part |
|---|---:|---:|---|---:|---:|
| Massachusetts | 536,767 | 15.3% | Maine | 25,377 | 3.0% |
| New York | 447,569 | 5.3% | Vermont | 22,269 | 6.0% |
| Idaho | 43,896 | 4.8% | District of Columbia | 14,335 | 4.4% |
| Hawaii | 43,470 | 8.3% | Wyoming | 9,575 | 3.5% |
| New Hampshire | 26,360 | 3.2% | | | |

- *Totals:* the totals of 2024 no longer hold these ballots, and those of the 2026 readers never did. In the 554
  races total votes and other votes are still too high, and so is any turnout worked out from them. The two-party
  share is not touched in any race.
- <a id="winner-share"></a>*The winner's share is too low* in the 554 races. `winner_share` and `margin_share` divide
  by a total with blank ballots. New York 18 in 2002 shows 52.1 percent; without the mixed row it is 92.0. The
  corrections moved the winner from under half to over half in 12 races; it would happen in 57 more if the mixed and
  doubtful rows were left out too. No model reads these columns. Do not publish them where `doubtful_votes` is not zero.
- <a id="nat-average"></a>*The national average leaned to New York and Massachusetts*, because each race weighs as
  much as its total votes. By the blank ballots the Democratic House share was too high by 0.25 points in 2014,
  0.39 in 2016, 0.31 in 2020, 0.10 in 2022 and 0.22 in 2024; this is corrected. By the mixed and doubtful rows it
  is still too high, by 0.03 to 0.24 points in most elections from 1986 to 2014 (0.24 in 2002). Races with [one
  named candidate](#one-name) moved it more; they are left out now.
- *Rivals:* in 27 House races the "runner-up" was a row of blank ballots, and in three of them (New York 17 in
  2016, New York 5 and Massachusetts 3 in 2020) there was no other rival, so an unopposed seat was marked as
  contested. Corrected. In 120 contested House races the column `runner_up` still names a row without a person (95
  times a mixed row), because it holds more votes than the second candidate. No model reads that column, and no
  such row makes a race contested any more.
- <a id="ny-2024"></a>*All of New York was once left out.* In 28 races of 2024, among them all 26 House races of
  New York, the printed total leaves the blank ballots out while the rows hold them. Until October 7, 2026 the
  project set such races aside. So the sealed forecast for 2026 rests on the New York results of 2022, and four
  seats that Democrats had won in 2024 got a chance below 30 percent. With the correction the same forecast counts
  4.6 to 4.7 more Democratic House seats on average. Handled in code since then; the sealed forecast stays
  ([findings, F-2 and F-3][findings]).
- *Status:* handled in code since December 24, 2026 for the rows that hold no valid vote
  ([list of labels][ballot-labels]). Known, not handled for the mixed and doubtful rows: whether they
  should leave the totals too is a decision for the owner. The rows of New York 18 and 21 in 1996 show the same number,
  27,852 blank ballots, and the Clerk's book prints it for both. Whether one of them is a slip is not settled. The
  sealed forecast of November 3 was made before the correction and is not rebuilt.

<a id="nv-none"></a>**"None of these candidates" is a real choice** (Nevada, statewide contests). It had 44,380
votes, 3.0 percent, for Senate in 2024. The line is not a person. Handled in code: it counts as other votes, and
the [Nevada reader][nv] refuses a contest that this line would win.

<a id="writeins"></a>**Write-in votes differ from state to state** (2024 and 2026). Arizona's 2026 workbook has
4,409 write-ins that belong to no candidate; the canvass and the project leave them out. The files of Oklahoma,
Kansas and Mississippi print none. Colorado's feed leaves out eight candidates with 342 votes, so the project
reads the certified document. Other votes cannot be compared between states. Handled in code for Arizona and
Colorado ([runbook][runbook]).

<a id="party-sum"></a>**A party's votes are all votes under its name, not only the nominee's** (2026). Where a
state prints a party beside a write-in candidate, those votes count for the party. In Arizona 3 no Republican was
on the ballot, and the 2,020 Republican votes in the ledger belong to a write-in candidate. The seat has the
Democratic share of a landslide (0.985) and is not marked as unopposed. In Wisconsin 1 the rule moves 6 votes. In
Alaska's Senate contest two Republicans stood in November, so the 138,129 Republican votes are 132,022 and 6,107;
a third candidate has no party in the report and counts as other. The winner always comes from the single
candidate with the most votes. Handled in code (`from_candidates` in `state_extraction.py`); that Arizona 3 was
in effect a race of [one large party](#one-party) is known, not handled.

<a id="georgia"></a>**Georgia's write-ins may be missing** (2026). All 15 Georgia contests in the ledger have
zero other votes, while a preview of a state document shows write-ins in five of them. The original could not be
opened. Known, not handled: read it before calling the state certified ([runbook][runbook]).

<a id="turnout"></a>**Voter and ballot counts that are not turnout** (2026). Michigan's "TOTAL VOTER TURNOUT:
105,411,299" is the sum of all votes in all contests, and its file of voters looks wrong in two counties. Three
Arizona counties give "Ballots Cast" as zero. Handled in code: these fields are only a check, not turnout
([runbook][runbook]).

<a id="wrong-rows"></a>**Votes in the wrong row or from another district** (California 36 in 1992, New York 7 in
2012, Wyoming 1978).

- *California 36 in 1992:* the rows are shifted by one, and 97,159 "write-in" votes are those of the winner in
  district 37. The total was 351,397 and is 259,757. The candidates of the two large parties were right. Handled
  in code since December 24, 2026: a [table with evidence][vote-corrections] gives the printed numbers. A search
  for equal numbers in two contests found 20 pairs above 1,000 votes; this is the only one that is proven wrong.
- *Wyoming's Senate contest of 1978:* the MIT file gives Raymond Whitaker (D) 82,908 votes and Alan Simpson (R)
  50,456, and the Clerk's book prints the same. The two numbers are exchanged in the book itself. The Congressional
  Directory of 1979 ([printed pages 197 and 383][directory79]) gives the Democrat 50,456 and the Republican 82,908 and
  says that Simpson was elected; the Statistical Abstract of 1979 ([printed page 502][abstract79]) has the same
  numbers in thousands, taken from the private yearbook "America Votes". The history named the wrong winner, and in 1984 the seat read as open although Simpson ran. Handled in code
  since December 24, 2026, by the same [table][vote-corrections].
- *New York 7 in 2012:* every row is about 2 percent lower than in the book of the Federal Election Commission
  (the winner has 132,456 votes against 134,802). Known, not handled. No Republican ran there, so the two-party
  share is 1 either way.

## Party Lines and Party Labels

<a id="fusion"></a>**One candidate on several party lines** (New York and Connecticut above all). The project
adds the lines of a candidate. In eight House contests of 2022 and 2024 the MIT files gave nine lines the name
of the party instead of the candidate, which put the two-party share off by 0.3 to 1.9 points. Handled in code:
a [correction table][corrections] lists them with evidence, and an unknown line of this kind stops the build.
The sealed 2026 forecast was made before the correction and is not rebuilt.

<a id="labels"></a>**Wrong or missing party labels in the history.** In these races the MIT files file a main
candidate as "other" or give no party.

| Race | What is odd in the source | Two-party share before | After |
|---|---|---|---|
| Illinois 2022, Maryland 2022 | The Democratic winner is "other" | 0 | 0.578 and 0.659 |
| Mississippi 2008, special | The Democrat has no party | 0 | 0.450 |
| Georgia 2000, special | The Republican is "other" | 1 | 0.606 |
| Wyoming 2020, Alaska 2022 | No candidate has a party | missing | 0.269 and 0.107 |
| Alaska 2010 | The winner, a write-in, has no party | 0.398 | 0.238 |
| House: Indiana 3 in 1998, Virginia 9 in 2002 | The rival's party reads "RE", or nothing | 1 | 0.581 and 0.658 |
| House: Texas 22 in 2006, a judgement | The rival, a write-in, has no party | 1 | 0.553 |

The first five rows are Senate races. The models saw total defeats, or nothing. Handled in code since December 24,
2026: a [table with evidence][label-corrections] gives the party that the Clerk of the House or the Federal
Election Commission prints. Georgia and Mississippi held these special elections without parties, so there it is
the party of the candidate's registration with the commission. A main candidate without a party who is not in the
table stops the build. The sealed forecast of 2026 was made before the correction and is not rebuilt.

- *Alaska 2010 is the most debatable entry.* The party had another nominee. The commission's list of winners gives
  Lisa Murkowski as a Republican, so the votes of both Republicans count, as in Alaska in 2022.
- *Texas 22 in 2006 is a judgement of the project*, and the table marks it so. The commission prints no party for
  Shelley Sekula Gibbs in this contest, because she was a write-in. But the Republican nominee had withdrawn, and
  on the same day she won the special election for the same seat as a Republican, one of four ([2006][fec06], PDF
  pages 120 and 121). So her votes count as Republican.
- *Virginia 9 in 2002:* the Clerk's book prints the rival as a write-in. The commission and the state list him as
  the Republican on the ballot, and so does the history now ([next entry](#printed-writeins)).
- *Georgia 2000 and Mississippi 2008:* the party stands in each candidate's own statement of candidacy, and both
  forms were read.
- *Alaska 2022 has two official counts.* The MIT files hold the first round of the ranked choice table, 621 to 1,088
  votes more for each candidate than the first choices that the Clerk prints. The votes are left as they are.

<a id="printed-writeins"></a>**Printed candidates marked as write-ins** (Pennsylvania 3 in 1998, Virginia 9 in
2002, Arizona 6 in 2006, and President in the District of Columbia in 2020). The MIT files mark a candidate who
was printed on the ballot as a write-in, and a race whose rivals are all write-ins reads as unopposed. Handled in
code since December 24, 2026: the [table with evidence][vote-corrections] takes the mark away. In Arizona 6 the
books differ: the Clerk prints "Libertarian (Write-in)"; the commission's "W(LBT)/LBT" means a write-in in the
primary and the Libertarian on the ballot in November. The project follows the commission.

<a id="party-names"></a>**State names for the two large parties** (Minnesota, North Dakota, Washington,
Vermont), such as "DFL", "Democratic-NPL" and "Prefers GOP Party". A name that is not recognised falls into
other votes. Handled in code. In the governor table 82 counties where a large party has no votes for this reason,
or because of a joint ticket, are flagged and left out of averages ([governor report][gov-report]).

<a id="independents"></a>**Independents in the place of a large party.** The independent senators of Vermont and
Maine sit with the Democrats, but by the ballot their 2024 two-party shares are 0.000 and 0.238. In the 2026
Senate contests of Nebraska, Idaho and South Dakota there was no Democrat. The share leaves out the real rival,
and a count of seats by ballot label is wrong. Handled in code for 2026: ballot party and party group are two
columns. The history has the ballot label only: known, not handled.

<a id="one-party"></a>**Contests with only one of the large parties.** In 635 of 10,089 contested House races of
the history the two-party share is exactly 0 or 1; 15 are from 2024. In California and Washington two candidates
of one party can meet in November, as in nine House contests of California in 2026. Averages and models read this
as a landslide. Two tests leave such races out; the House model of 2026 and the national averages keep them:
known, not handled.

<a id="one-name"></a>**One named candidate, and yet "contested"** (106 House races, 1978 to 2024). Beside the only
named candidate stood a row such as "other", "write-in" or "blank vote/scattering", and the history took it for a
rival. So the models learned a share of 0 or 1 from races nobody contested. Handled in code since December 24,
2026: a row that names nobody no longer makes a race contested. All 106 were looked up in the books of the Clerk
and the commission, and none had a second printed candidate ([list with pages][one-name-list]). Without them the
national Democratic House share moves by up to 1.18 points (down, in 1984). A candidate marked as a
write-in is no rival either, as before.

## Ranked Choice, Runoffs, Special Elections and Unopposed Seats

<a id="rcv"></a>**Ranked choice: first choices and last round** (Alaska from 2022, Maine 2). In the history
Alaska's rows hold first choices and Maine's the last round. In Alaska's House contest of 2026 the Democratic
share is 0.1429 on first choices, and there was no Democrat in the last round. In 2022 it was 0.498, and yet the
Democrat was elected. In Maine 2 in 2026 the count was 164,889 (D) to 170,419 (R) on first choices and 165,432 to
170,890 in the last round. Recorded decision of December 22: the ledger holds first choices with the winner of the
last round. The daily records of December 22 and 23 still hold Alaska's last round. The history was not changed,
so compare Maine 2 between years with care ([runbook][runbook]).

<a id="me02-2022"></a>**Maine 2 in 2022: the winner was not a person, and two rounds were mixed.** A row
"EXHAUSTED BALLOT" has 322,778 votes, more than either candidate, so the history named it as the winner. The
Clerk's book has the same wrong label. The [state's report][me22] shows that this is the number of all ballots;
only 1,328 were exhausted. The two leading candidates stood there with the votes of the last round, the third one
with 21,655 votes of the first. And the seat counted as open in 2024, although the member ran again. Handled in
code since December 24, 2026: only a named person can win, the build stops if a row of unnamed votes is the
largest (`winners.py` in `src/election_prediction/features/`), and a [table with evidence][vote-corrections] keeps
the last round alone: 165,136 to 146,142, a total of 311,278, and 11,500 ballots without a vote in that round. The
two-party share, 0.531, was always right. The sealed forecast of 2026 was made before the correction and learned
from the wrong mark of 2024. The member it names for the seat was right, because that is the winner of 2024.

<a id="me02-2018"></a>**Maine 2 in 2018 is set aside.** It is the only race of 12,393 that fails the project's
check of totals: its votes fall 5,814 short of the printed total. Recorded decision: the race stays out until a
person decides to correct the source ([quality report][quality], [registry][registry]). In 37 other races the
votes differ from the printed total too: in 28 by exactly the blank ballots, in nine by 1 to 874 votes. They are
kept.

<a id="runoffs"></a>**First rounds and runoffs are filed in odd places.** Louisiana posts its December runoff
files early, filled with zeros, and on November 20, 2026 the ledger stored those zeros for Districts 5 and 6.
Handled in code since then. In the history, Georgia's Senate runoffs of January 2021 stand under 2021. The row for
the regular seat in 2020 is the first round: it names as winner a senator who then lost the runoff. Ten Texas
House seats are missing in 1996, because the source calls their November vote a primary. Watch for it. Louisiana 5
voted twice in 2002, so its race of 2004 found two sitting members and stood twice in the table that teaches
the House model. Handled in code since December 24, 2026: the last round decides who holds the seat.

<a id="unopposed"></a>**Unopposed seats have stand-in numbers** (Florida, Louisiana, Arkansas, Oklahoma). Some
states leave an unopposed candidate off the ballot. In the history 183 House races have a total of exactly 1
vote, and three have no count at all (Florida 25 in 2020, Florida 20 and Oklahoma 3 in 2024). In 2026 Florida 10
is in no results file. Handled in code: the seats are marked and do not teach the models anything; for 2026 there
is a [list with evidence][unopposed].

<a id="specials"></a>**Special elections need a rule** (2024 to 2026). Texas 18 ended in a runoff between two
Democrats. Its margin would be 59.6 points better for them than in the vote for President in 2024, which means
nothing. Recorded decision: take the last round in which both parties ran ([how to enter them][transcribe]). The
[table][specials-table] holds eleven rows and counts eight House contests. There the margin was on average 21.2
points better for the Democrats than in 2024, which is used only as a range. For the Senate, Nebraska and
California held a short-term contest beside the full-term one in 2024, and Ohio's only contest of 2026 is headed
"Unexpired Term". The readers handle this state by state.

<a id="seat-counts"></a>**The House does not always have 435 rows** (history). 2020 and 2024 have 436, with the
delegate of the District of Columbia; 2018 has 434 and 1996 has 425. In 2002 and 2006 a runoff or a special
election adds rows (436 and 437). Another 25 races, House and Senate, are marked "not certified" by the source, 13
of them in North Carolina in 2018. Watch for it: the study of past poll errors leaves such races out
(`polling_archive.py` in `src/election_prediction/data/`); the forecast models do not look at the mark.

## Late, Amended and Unofficial Files

<a id="old-files"></a>**The easiest file can be the old one** (Alabama, Nevada, North Carolina, South Dakota).
Alabama's download stopped on November 4. The canvass of November 23 differs in all eight contests, by up to
1,789 votes for one candidate, and some county figures are lower, not higher. Nevada's older results page is the
unofficial count of November 4, 119,979 votes (11 percent) short of the certified abstract. North Carolina's precinct
file differs from the certified document in 9 of 15 contests, and South Dakota's 2024 page was never brought up
to the canvass. No winner changed. But an early count is not a fair sample of the rest: Nevada's two-party shares
moved by up to 0.55 points. Handled in code for Alabama and North Carolina, which are now read only from the
certified document; the daily records up to December 23 still hold Alabama's old figures. Nevada's old page was
replaced by the abstract before it entered a daily record ([check][nv-check], [runbook][runbook]).

<a id="ms-pike"></a>**A report made before a county's correction** (Mississippi). The "official" 2024 report
misses the corrected sheet that Pike County signed on December 3, 2024: 1,232 and 1,486 votes for Senate and
1,920 in District 3. The 2026 report is of November 30, so a later correction would be missing too. Recorded
decision: accepted as an exception ([check][ms-check]). Look for corrected sheets before calling it certified.

<a id="amended"></a>**Certified, with exceptions.** Recorded decisions, one for each case:

- *New York 2024:* the amended workbook corrects one county by 33 votes, but not the totals beside it. It is
  refused.
- *Ohio 2026:* certified "pending further reconciliation of records" in Lucas County.
- *Utah 2026:* House 1 is certified by its county; the state's document gives no votes for it.
- *Minnesota 1, 2026:* the state certified its results before the recount of this contest. The latest figures on
  file, with a margin of 317 votes, are marked incomplete and unofficial, so the seat has no winner in the
  ledger ([open seats][unresolved]).
- *Florida 26, 2026:* contested in court. The case names 2,553 votes, more than the margin of 1,670, so the
  seat has no winner in the ledger from December 26 on ([open seats][unresolved]).

<a id="labels-status"></a>**Status words and "100 percent reported" are not proof** (2026). South Dakota's page
says "Unofficial Results" even after the canvass, and Montana's download always does. South Dakota is therefore
read from its signed State Canvass, a scan with the same totals ([check][sd-check]). About ten states print no
such word. New York's page showed 100 percent in some districts while emergency ballots from Westchester were
missing. Handled in code: certification is never taken from a label; a person enters it ([runbook][runbook]).

<a id="id-label"></a>**An official label can disappear** (Idaho, 2026). The state announced its certification on
November 24. Its feed had shown the official flag four days before that, dropped it on December 4 and has not
restored it, and no vote changed. So the flag never followed the state's canvass. Recorded decision: the owner
accepts the announcement. Handled in code: the state is accepted only while every contest has the party totals
[listed that day][accepted-labels] ([runbook][runbook]).

<a id="weak-certs"></a>**23 seats counted as certified without a certificate** (Massachusetts 10, Virginia 12,
Vermont 1, in 2026). Their entries rest on a publication rule or on the word "Official". The scorecards since
December 9 count all of them, earlier ones fewer, and any quoted score should say so. Recorded decision: an
entry without a document is withdrawn on January 4, 2027 ([runbook][confirm]).

<a id="cert-date"></a>**"Certified on" is the day the project saw it** (2026), not the legal date. Colorado
announced its certification on November 27; the ledger says December 16. Do not use the dates to compare how
fast states count. Recorded decision: nothing is dated back ([runbook][interpretation]).

<a id="stale"></a>**A daily record can hold an older file** (2026). In the record of December 23, Florida's 29
seats come from a file of November 25 and Massachusetts's 10 from November 28. Recorded decision: the column
`retrieved_on` keeps the true day, and a person replaces the file.

## Gaps and Double Counting in Precinct Files

<a id="precinct-gaps"></a>**Precinct files that are incomplete or count twice** (2020 and 2024). The project
rebuilds the vote for President in each House district from precincts. Compared with the certified total, the
2024 files hold 52 percent of the votes in Louisiana, 88 in Oklahoma, 105 in Indiana and 113 in New Jersey,
where Bergen and Gloucester Counties are in the file twice. Kansas has no file in the set of 2024, and Louisiana
none in that of 2020. The share can look right while the count is wrong. In Indiana's file of 2020, with 53 of
92 counties, the share is wrong too, by 2.7 points. Whole districts can be missing without an error, such as
Florida 20 in 2024, where no House vote was held; the votes for President cast there then count in the districts
next to it. Handled in code: each district has a mark, `baseline_quality`. Read it first: 392 of 430 districts
are "ok" for [2024][cd2024] and 401 of 428 for [2020][cd2020].

<a id="county-wide"></a>**Early and mail votes reported for a whole county** (Virginia, Washington and Alabama
2020). They belong to no district. Leaving them out once gave Virginia a Democratic share of 0.492 instead of
0.552. They are now shared out over the county's districts. In a [test][alloc] with three quarters of the votes
shared out, the error was 1 point on average in North Carolina and 5.5 in Arizona. Handled in code: a district
is marked "heavily allocated" when more than half of its votes were shared out.

<a id="governor-table"></a>**The table of governor and county votes counted North Carolina twice** (2020). The MIT set
of 2020 has the state in two files. The table built on September 4, 2026 added both, so it showed 5,368,730
Democratic votes for President instead of 2,684,292. Handled in code since October 2026, when the reader began to
leave out the sorted copy. Since December 24, 2026 the build also stops when a state arrives in two files. A new
build on that day gives 2,684,292, and nothing else in the table changes. The main folder has the corrected table since
the same day. The sealed forecast does not use this table.

<a id="governor-more"></a>**The same table holds more than votes** (2018 to 2024). Counts of ballots stand in it as if
they were candidates: "STATE BALLOTS" with 1,680,975 in New York 2018, or "TOTAL BALLOTS CAST" in Maine 2024, which
nearly doubles the state's total. New York 2018 lacks five counties. In Oregon 2024 more than a third of the
Democratic votes stand without a party, so the two-party share is 4 points too low. For President, Louisiana 2024
holds about half of the votes and Indiana 2020 about 70 percent; New Jersey 2024 has 13 percent too many. Known,
not handled: `src/election_prediction/data/governor.py` and the [governor report][gov-report]. Some reports on
Texas use the table, and the Texas votes in it are within 0.03 percent of the certified ones.

<a id="odd-rows"></a>**Rows that are not a candidate or not a place.** Michigan's precinct "9999" (2018, 2020,
2024) holds corrections, some of them negative. With them the sums are exact in 2018 and 2024 but worse in 2020,
where they take away 2,567 Democratic and 625 Republican votes for President. A New York row of -1,249 votes
(2018) is in the governor table. Both are known, not handled. In the precinct files of Delaware and Indiana for
2024 a total stands beside its parts (early, mail, election day), so adding every row counts votes twice; other
states print only the parts. Handled in code, as are these cases in the files of 2026: repeated rows in Delaware,
the state total among Vermont's towns, write-ins listed twice in Utah. A Wisconsin row can be a group of wards, so
the number of rows is not the number of places. In Wisconsin's file for 2026 two rows of Clark County look
exchanged in the House sheet (Pine Valley wards 1-2 has 128 votes and Reseburg ward 1 has 582; the statewide
contests have about 580 and 130). Both are in House 7, so no total changes: known, not handled.

<a id="at-large"></a>**States with one House seat are numbered in different ways.** The project calls the seat
0; the source files write 000, 1, "STATEWIDE" or "AT-LARGE". Such a change once dropped six states and the
District of Columbia from a table without an error. Handled in code (`cd_baseline.py`).

## Districts That Changed

<a id="new-lines"></a>**Nine states voted on another House map in 2026 than in 2024** (Alabama, California,
Florida, Louisiana, North Carolina, Ohio, Tennessee, Texas and Utah; 173 of 435 seats). The 2024 result under the
same number is from another area. Missouri passed a new map but voted on that of 2022. For the 38 Texas seats the
past vote was moved to the new lines; the other 135 use the state's average lean, with a wider margin of error.
Handled in code: a [register][plans] says which map was in force ([worklist][plan-doc]).

<a id="old-lines"></a>**Older new maps are not in the register** (2016 to 2020, possibly earlier). Pennsylvania's
highest court drew a [new map][pa-map] in February 2018. A law school's guide also lists new maps between two
counts of the population in [Florida][fl-map] (December 2015), [Virginia][va-map] (January 2016) and [North
Carolina][nc-map] (February 2016 and November 2019). The project's table shows no change in any of the four
states, and compares each seat with the last vote under the same number, even if that was in another area. Known,
not handled: the register begins in 2022, and earlier changes have not been checked one by one.

<a id="vtd"></a>**Votes can be moved to new lines only where the precinct codes match.** The share of votes that
found a place on the Census map is 100 percent in Virginia, 86 in North Carolina, 82 in Florida, 5 in Alabama
and 0 in Texas, because the other states name their precincts in their own way. Handled in code: a state needs 90
percent, and only Virginia passed ([worklist][transfer]). Texas was moved later, with a map of its precincts from
the state's Legislative Council ([registry][registry]).

## Polls, Money, the Economy and Other Sources

<a id="polls"></a>**Poll files are not lists of polls** ([polling guide][polls]). The FiveThirtyEight ratings
file has 20,466 questions from 14,590 polls; questions of one poll share its weight. That file was put together
after the elections: it names the two candidates who finally came first and second and holds the result, so by a
recorded decision it serves only to study past errors. The file `senate_polls.csv` is about 2022, 2024 or 2026,
depending on the day it was saved; the reader looks at the election year in the rows. The 2026 generic ballot
rests on two polls. Handled in code.

<a id="licences"></a>**A public number is not always free to use** (polls). YouGov allows unpaid use of its data but
forbids using them "to train, fine-tune, or develop" machine learning, and its site forbids automatic copying. The
project therefore does not take its polls directly. Tables of polls from Wikipedia are avoided, because their
licence would bind the project's own results. Recorded decision ([registry][registry]).

<a id="addresses"></a>**Official files can hold candidates' addresses** (2026). New Jersey's results documents print the
address of each candidate, Connecticut's lookup file holds addresses, and so do the money totals of the Federal
Election Commission. Handled in code: the stored results files of both states leave the addresses out, and new
downloads from the commission drop them ([runbook][runbook], [registry][registry]). Look for them before you share
an original file.

<a id="fec-time"></a>**Files of the Federal Election Commission (FEC) describe a money period and the present
day.** "Cycle 2026" gives 98 sitting senators, though only 35 seats are up. Filtering the 2024 list by a
candidate's status, which is that of today, drops a winner. A filing is not a nomination, and a missing filing
is not a retirement. Totals of old elections run past election day, so later donations give the winner away.
Handled in code: `src/election_prediction/data/fec.py`, and `filings.py` and `fundraising.py` in `features/`.

<a id="fec-double"></a>**The same money under two candidate numbers** (House 2026). In the file of October 21,
74 names have more than one number, and 20 of them show the same receipts twice, about $4.3 million. The ratio
the project uses takes each party's top fundraiser and is right; the party sums are too high. Known, not handled.

<a id="incumbents"></a>**A sitting member can hide behind another name** (House and Senate history). The returns
do not say who holds the seat, so the project looks for the name of the last winner. Until December 24, 2026 the
letters had to be the same, and 837 races in which the member ran again read as open seats. This blurred the
measured advantage of sitting members. Handled in code since then, in three steps:

- *The written rule* ([`same_person.py`][same-person]): a middle initial, a suffix, a nickname in quotes and
  punctuation do not matter. This finds the member in 392 races.
- *A table of cases that were looked up* ([decisions][sitting-decisions]), 484 lines. In 373 races the first name, an initial or
  a suffix differs (BOB and ROBERT), and in 73 the surname is misspelled, damaged or changed (PERCY and PEREY). They are decided by the number that
  the Federal Election Commission gives each candidate; one of 1978 (Dan Quayle) by the page of the House
  historian. In 37 races the candidate with the same surname is somebody else: a son, a widow, another relative or
  a stranger. In two of these even the full name is the same (California 41 in 1980, New York 19 in 1994), and the
  seat had read as defended. The last line is for a member who had died ([below](#died)).
- *What is left* stands in `data/gold/open_seats_to_check.parquet`: 37 open seats with a candidate of the same
  surname. In 36 it is known to be another person, in one the member who had died. The build stops if an entry of the
  table no longer fits.

The [list][names-list] shows every case. The sealed forecast was made before; it used official rosters for 2026,
but its advantage of sitting members was measured with the old match.

<a id="died"></a>**A member can have votes and not be a candidate** (Minnesota's Senate seat in 2002). Senator Paul
Wellstone died on October 25, 2002, and Walter F. Mondale became the nominee of his party ([commission's
book][fec02], PDF page 24). The returns still hold 11,381 votes for Wellstone, so the history counted him as a
sitting member who ran and lost. Handled in code since December 24, 2026: the table of decisions marks him
`not_running`, and the seat reads as open. His votes still count for his party. The names alone do not show such a
case. In 7,809 seats a member is said to run; a comparison with a public list of terms finds no second one, but that
list does not know every resignation ([Mario Biaggi](#party-changers)).

<a id="party-changers"></a>**Members who changed party** (12 contests, 1984 to 2020). Rodney Alexander won
Louisiana 5 as a Democrat in 2002 and ran as a Republican in 2004. The history counted him as a sitting Democrat,
so the model's advantage went to the wrong side. Handled in code since December 24, 2026: a member who runs for
the other large party counts for the party on today's ballot; the column `last_win_party` keeps the old one. A
member who runs as an independent keeps the party of the last win. By this rule Mario Biaggi (New York 19 in 1988)
counts as a sitting Republican, although he had resigned from the House on August 5, 1988, before the election
([Congressional Record, printed page 21026][record88]). He did stand, and the rule asks only whether the last winner
runs. Known, not handled: a decision for the owner.

<a id="open-means"></a>**"Open" means that the last regular winner does not run** (House and Senate history). In
161 of the 1,127 open seats another person already held the seat, by a special election or an appointment, and
ran. The table does not count them as sitting members. That is its definition, not an error. What it does to the
measured advantage of sitting members was not tested. Known, not handled: a decision for the owner.

<a id="crosswalk"></a>**Wrong candidate numbers in the project's own table** (`candidate_crosswalk.parquet`). For
19 of about 7,300 checked candidates of 1978 to 2024 the table gives the number of another person: nine carry that
of the relative they followed. Known, not handled: the methods `surname_unique` and `token_set` accept a surname
although the first name does not fit. Do not use the table to decide who is the same person.

<a id="unknown-running"></a>**For most seats nobody checked whether the member runs again** (forecast of 2026).
203 of 470 were checked. For the other 267 the projection assumed it. Known, not handled: the count is printed
in the reports ([status page][refresh]).

<a id="acs"></a>**Census survey figures** (American Community Survey, 2023) are averages of five years. The
project does not download the margins of error, although `src/election_prediction/data/acs.py` says that it
does: known, not handled. The white and black shares include Hispanic people; with the Hispanic share they make
106 percent in Texas.

<a id="economy"></a>**Economic figures change after they are published, and October 2025 is missing.** For an
old election the project asks for the value known at that time. For income no such value exists before 2010, so
only 8 elections can be used. Because of the federal shutdown, unemployment ([statistics bureau][cps]) and
consumer prices ([news report][shutdown]) were not collected for October 2025, so a program that counts 12 rows
back gives a wrong 12-month change. Handled in code: a missing value stays missing
(`src/election_prediction/features/national_fundamentals.py`, [check][econ]).

<a id="final-prices"></a>**Consumer prices are "final when issued", but not always** (1974, 2000, 2016). The Bureau of
Labor Statistics corrected its national index for April to October 1974 (in December 1974), January to August 2000 (on
September 28, 2000) and May to August 2016 (on October 18, 2016). Its data service shows only the corrected numbers and
does not mark them. A later print cannot show an earlier correction either. For the 2028 plan the three values that were
known in the summer are put back in code, and a [list][prices] names the proof of each price used.

## Files That Cannot Prove Themselves Complete

<a id="no-total"></a>**Files with nothing to check against** (Florida, Indiana, Montana, North Carolina,
Pennsylvania, Utah, Virginia and two Washington districts; 2026). They print no total. If a candidate were
missing from the whole file, the file would not show it. In up to 79 seats that could change the winner; no such
file has been seen. Tennessee's workbook prints no totals either. Known, not handled: the [runbook][runbook]
proposes a daily rule that stops when a party's votes fall to none or a total falls by more than two percent.

<a id="layouts"></a>**A changed table moves votes without an error** (Wisconsin 2026; Missouri, Kentucky,
Oregon). Wisconsin's 2026 workbook has one column fewer than that of 2024, and the old reader dropped the first
candidate of every contest. In some PDF files the order of the text is not the order on the page. Handled in
code: every reader compares its votes with the totals or percentages in the file, if it prints any ([files that
print none](#no-total)). No wrong figure was stored. The project's test on 2024 calls a contest "exact" when the
two large parties match; other votes are not compared.

<a id="scans"></a>**Final results that exist only as a picture** (Alabama, Colorado and Arizona). They were
typed in from the page; for Arizona only to check the workbook that the ledger reads. In Arizona's 2024 document
the machine-made text lost 19 of 286 figures. Handled in code: a changed document is refused, and Alabama and
Arizona were read twice, separately, with the same result ([runbook][runbook]).

<a id="empty-answers"></a>**A file that is not the one you asked for.** Two files handed over for Wisconsin were
from 2024, and two named for one Ohio county were from another. Some sites answer with a security check or an
empty page. Handled in code: that is an error, and the last record stands. For Arizona, Florida, Iowa,
Massachusetts and Pennsylvania a person has to confirm the year by eye. The project's own default build uses
invented practice data when a download fails, so a run whose numbers are used needs the option `--require-live`
([pipelines][pipelines]).

<a id="old-texts"></a>**Old figures in the project's own texts** (December 24, 2026).
[pipelines/README.md][pipelines] speaks of 34 races set aside; it is 1. The page on [special
elections][transcribe] gives an average of +18.8 points and an old account of Georgia 13. Known, not handled.

<a id="open"></a>
## Known and Not Handled

By name, so that each can become a task. The first five change numbers that the models or readers use.

1. [Blank ballots in mixed and doubtful rows](#blank), with the [national average](#nat-average) of those years.
2. [Contests with only one of the large parties](#one-party), in the House model and the averages.
3. [Members who came by a special election or an appointment](#open-means) read as open seats, in 161 races. One who
   had [resigned](#party-changers) counts as sitting (Mario Biaggi, 1988).
4. [Older new maps are not in the register](#old-lines).
5. [Maine 2 in 2018](#me02-2018) is set aside, although the certified count is known.
6. [The project's own readers take a hidden count for a number](#mask-code), [several states](#other-states).
7. [The table of governor and county votes holds more than votes](#governor-more).
8. [Rows that are not a candidate or not a place](#odd-rows): Michigan's "9999" and one New York row.
9. [Independents in the place of a large party](#independents), in the history.
10. [Files with nothing to check against](#no-total): the daily rule is proposed, not built.
11. [Georgia's write-ins may be missing](#georgia).
12. [The same money under two candidate numbers](#fec-double), and [wrong numbers](#crosswalk) in the project's table.
13. [For most seats nobody checked whether the member runs again](#unknown-running).
14. [Census survey figures](#acs) without margins of error.
15. [Old figures in the project's own texts](#old-texts).

Not settled, so not to be stated as fact: which law Nevada means when it hides a whole contest, and which rule
covers a county's part of a district there; whether 27,852 blank ballots are right for both New York 18 and 21 in
1996; what caused the voter figures of the two Michigan counties.

[same-person]: ../src/election_prediction/features/same_person.py
[names-list]: ../reports/history_corrections_2026-12-24_names.csv
[history-report]: ../reports/history_corrections_2026-12-24.md
[runbook]: results-2026-runbook.md
[confirm]: results-2026-runbook.md#operator-confirmation-of-certification-rows-2026-12-22
[interpretation]: results-2026-runbook.md#interpretation
[registry]: dataset-registry.md
[checklist]: pre-election-2026-checklist.md
[polls]: polling-data-guide.md
[transcribe]: special-elections-how-to-transcribe.md
[refresh]: refresh-2026-status.md
[plan-doc]: plan-version-worklist.md
[transfer]: rd003-transfer-worklist.md
[pipelines]: ../pipelines/README.md
[nv]: ../src/election_prediction/data/state_layouts/nv.py
[corrections]: ../data/reference/party_line_corrections.csv
[label-corrections]: ../data/reference/party_label_corrections.csv
[vote-corrections]: ../data/reference/vote_corrections.csv
[sitting-decisions]: ../data/reference/sitting_member_decisions.csv
[directory79]: https://www.govinfo.gov/content/pkg/CDIR-1979-03-23/pdf/CDIR-1979-03-23.pdf
[abstract79]: https://www2.census.gov/library/publications/1979/compendia/statab/100ed/1979-08.pdf
[record88]: https://www.govinfo.gov/content/pkg/GPO-CRECB-1988-pt15/pdf/GPO-CRECB-1988-pt15-1-2.pdf
[fec02]: https://www.fec.gov/documents/1557/federalelections02.pdf
[one-name-list]: ../reports/history_corrections_2026-12-24_one_name_races.csv
[me22]: https://lldc.mainelegislature.org/Open/Elections/Returns/2022/20221108/elec_20221108v.pdf
[fec06]: https://www.fec.gov/resources/cms-content/documents/federalelections2006.pdf
[ballot-labels]: ../src/election_prediction/data/ballot_labels.py
[fec90]: https://www.fec.gov/documents/1551/federalelections90.pdf
[fec94]: https://www.fec.gov/documents/1553/federalelections94.pdf
[unopposed]: ../data/reference/unopposed_seats_2026.csv
[accepted-labels]: ../data/reference/accepted_labels_2026.csv
[unresolved]: ../data/reference/unresolved_seats_2026.csv
[specials-table]: ../data/reference/special_elections_2025_2026.csv
[plans]: ../data/reference/house_plan_versions.csv
[evidence]: ../reports/refresh_2026-10-22/evidence_review.md
[econ]: ../reports/refresh_2026-10-21/economic_cross_check.json
[prices]: ../data/reference/cpi_known_on_august_15.csv
[findings]: ../reports/preregistration_2026-11-03_findings.md
[quality]: ../reports/data_quality_report.md
[gov-report]: ../reports/governor_ingestion_report.md
[cd2024]: ../reports/cd_baseline_2024.json
[cd2020]: ../reports/cd_baseline_2020.json
[alloc]: ../reports/cd_allocation_backtest.json
[ms-check]: ../reports/extraction_cross_check_2026-12-23/MS.json
[sd-check]: ../reports/extraction_cross_check_2026-12-24/SD.json
[nv-check]: ../reports/extraction_cross_check_2026-12-23/NV.json
[nac357]: https://www.law.cornell.edu/regulations/nevada/NAC-293-357
[nac358]: https://www.law.cornell.edu/regulations/nevada/NAC-293-358
[nrs]: https://www.leg.state.nv.us/nrs/nrs-293.html
[ban]: https://ballot-access.org/2026/11/15/nevada-secretary-of-state-withholds-election-returns-for-u-s-house-2nd-district-that-is-inside-lincoln-county/
[nm-paper]: https://arxiv.org/html/2308.04100v3
[swdb]: https://www.statewidedatabase.org/d20/g24.html
[ksa]: https://ksrevisor.gov/statutes/chapters/ch25/025_027_0001.html
[rcw]: https://apps.leg.wa.gov/rcw/default.aspx?cite=29a.60.230
[medsl24]: https://github.com/MEDSL/2024-elections-official
[fl-rule]: https://www.law.cornell.edu/regulations/florida/Fla-Admin-Code-Ann-R-1S-2-053
[pa-map]: https://constitutioncenter.org/blog/new-pennsylvania-congressional-map-boosts-democrats
[fl-map]: https://redistricting.lls.edu/state/florida/?cycle=2010&level=Congress
[va-map]: https://redistricting.lls.edu/state/virginia/?cycle=2010&level=Congress
[nc-map]: https://redistricting.lls.edu/state/north-carolina/?cycle=2010&level=Congress
[cps]: https://www.bls.gov/cps/methods/2025-federal-government-shutdown-impact-cps.htm
[shutdown]: https://www.aljazeera.com/news/2025/11/21/us-government-to-nix-october-inflation-report-after-history-making-shutdown

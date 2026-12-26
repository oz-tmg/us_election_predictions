# 2026 Results Capture and Scoring

Owner: Alex Oswald. Updated and rehearsed 2026-10-22 with historical fixtures only. No real 2026
general-election results exist yet. Do not store rehearsals in the production capture directory.

## Capture Schedule

- November 3: retain the first official House/Senate aggregate release, labeled unofficial.
- November 4 onward: capture daily while totals or certification status change; retain each
  state's official source URL and actual retrieval date. Review every day through certification.
- Continue through any December runoff, recount, court decision or revised canvass. Do not
  mark a race certified merely because a news organization called it.
- Review map changes separately: a void geography requires an explicit sourced reason under
  the sealed rules. Candidate changes are not a carve-out from the registered forecast.

On October 21 the active thread automation `capture-official-2026-election-results`
was installed for **22:00 America/Vancouver daily**, through January 4, 2027. Before
November 3 it checks readiness only. From election night it attempts official aggregate
capture, validates append-only observations and reports missing/unreadable sources.
It must not claim a capture succeeded without a saved validated snapshot. Review initial
runs; this is not a guaranteed 50-state data feed. The computer and desktop app must be
running for local-project tasks ([official scheduling guidance](https://learn.chatgpt.com/docs/automations?surface=app)).
Owner: Alex Oswald; no third party was contacted or assigned work.

**The next actual trigger is not verified.** The October 22 heartbeat arrived at
22:02 UTC, about 15:02 Vancouver, rather than the intended 22:00 local. A separate
timezone field was rejected, but a recurrence with an explicit Vancouver timezone was
then accepted and read back from the existing automation's saved configuration. No
duplicate was created. Check the next actual trigger and keep the manual fallback;
saved configuration is not proof of unattended execution. See `scheduler_audit.json`
in the October 22 report. The prompt includes round/revocation safeguards and this checklist.

**Measured 2026-10-29: the automation fires at about 22:00 UTC, not 22:00 Vancouver.**
Its five readiness reports (October 25-29) are stamped 22:06, 22:01, 21:57, 21:59 and
22:02 UTC — about 15:00 Vancouver every day. The saved "22:00 America/Vancouver" setting
is not what executes. Consequences, unless it is fixed in the app:

- November 3 run: about 15:00 Vancouver, before any polls close. Readiness only.
- November 4 run: about 15:00 Vancouver on November 4 (UTC day November 4). It sees the
  morning-after unofficial totals, not the election-night release.
- The election-night release is therefore **manual**: run the capture on the night of
  November 3 Vancouver (after 05:00 UTC November 4 the UTC day is already November 4, so
  that manual capture and the automated 22:00 UTC run fall on the same UTC day and the
  ledger accepts only one; preserve both raw releases, capture the evening one, and keep
  the afternoon one as preserved evidence only).
- Fix options in the app: set the time to 05:00 UTC (22:00 Vancouver, since B.C. stays at
  UTC-7), or keep 22:00 UTC and treat election night as manual. Confirm with the next
  report's timestamp, not the saved configuration.

B.C. remains at UTC-7 this November; there is **no November 1 fall-back** in Vancouver.
The local timezone database agrees: November 3 at 22:00 is November 4 at 05:00 UTC,
not 06:00 UTC. Do not apply a U.S. Pacific winter offset to this schedule.
[B.C. government announcement](https://news.gov.bc.ca/releases/2026AG0013-000209)

## Source Inventory and Raw Evidence

`data/reference/results_sources_2026.csv` lists all 50 voting states, primary/fallback
landing URLs, expected formats and certification-document requirements. The October 22
probe saved HTML/checksums and explicit errors in
`reports/refresh_2026-10-22/results_source_checks.json`. Reachability is NOT verified
extraction or 2026 outcome availability; all extraction paths still need review. Discover
and retain the actual release link, not merely the portal's home page. No personal voter,
donor, absentee-request or voter-history records may be downloaded.

For every release, manually review that it is public aggregate data, preserve the actual
download with its retrieval timestamp, and retain the returned `.source.json` path:

```bash
.venv/bin/python -m election_prediction.build_results_2026 preserve-source \
  --file /absolute/path/official-aggregate.csv --state VA \
  --url https://official-authority.example/aggregate.csv \
  --retrieved-at ACTUAL_ISO_TIMESTAMP_WITH_TIMEZONE --aggregate-only
```

The URL/timestamp above are placeholders, not a source or an observed result. Capture
requires matching raw evidence for every row in the default production directory and
checks the preserved bytes' SHA-256. Retain intraday releases separately even though the
compiled ledger accepts only one observation per UTC day. Raw releases and observations
are never overwritten. Failed writes do not publish partial CSV snapshots. Repeated
same-day capture fails explicitly; do not invent a later retrieval date to bypass it.

## Input and Commands

Compile only public aggregates, one row per race, from state election authorities. Required
columns: `state_po,district_num,office,dem_votes,rep_votes,other_votes,certified,source_url,retrieved_on`.
Use `us_house` or `us_senate`; leave `district_num` blank for Senate, use 0 for an at-large
House seat. Votes must be nonnegative integers. Preserve unofficial versus certified status.
Supply optional `winner_party` (`DEMOCRAT`, `REPUBLICAN`, `OTHER`) from the official result
whenever a third party could have won. Aggregate `other_votes` cannot identify one candidate;
the actual-results builder refuses a certified possible third-party winner without that field.
The scorer uses explicit `actual_dem_win` for winner/chamber metrics while retaining two-party
share for vote-share error. Independent party identity is not inferred from a two-party share.
Use a complete status report per capture where feasible; partial snapshots carry unchanged
races forward. Do not silently substitute a same-state regular race for a special election.
The current schema refuses simultaneous same-office statewide races; extend its race keys
before capturing a future cycle with two Senate contests in the same state.

Optional fields are `election_round` (`general`, `first_round`, `runoff`, `rcv_first_choice`,
and `rcv_final`, which is read only from old snapshots and is never scored)
and boolean `outcome_resolved`. Both are **required for Louisiana House**. Louisiana
holds its first House round November 3 and, where necessary, a final round December 12;
its Senate election is an ordinary November general. A certified first-round tally with
an unresolved runoff has `outcome_resolved=False` and remains unscoreable. Do not merge
rounds or interpret a nomination-primary winner as an elected member.
[Louisiana SOS election types](https://www.sos.la.gov/elections-voting/types-of-elections)

All ledger dates (`retrieved_on`, `observed_on`, `--as-of`) use **UTC calendar days**.
For example, November 3 at 22:00 Vancouver is November 4 UTC. Raw retrieval timestamps
keep their explicit offsets; the preservation command derives `retrieved_on` in UTC.
This avoids silently comparing a UTC timestamp to a local midnight cutoff.

```bash
.venv/bin/python -m election_prediction.build_results_2026 capture \
  --snapshot /absolute/path/official-compiled.csv --observed-on 2026-11-04 \
  --source-evidence /absolute/path/release.source.json
.venv/bin/python -m election_prediction.build_results_2026 actual \
  --as-of 2026-11-20 --out data/gold/actual_2026_asof_2026-11-20.csv
python -m election_prediction.evaluation.score_preregistration \
  --actual data/gold/actual_2026_asof_2026-11-20.csv --as-of 2026-11-20 \
  --comparators-run preregistration_2026-11-03 \
  --no-void-geographies --out reports/scored_2026_asof_2026-11-20.json
python scripts/dry_run_scoring.py
```

The scorer takes the sealed JSON and actual CSV, refuses to overwrite a score report, and
requires either an explicit no-void assertion or `--void-geographies` with a sourced JSON
mapping. It also requires the registered comparators, or `--no-comparators` said on purpose. Use its `--as-of` cutoff. Never regenerate or edit
`reports/preregistration_2026-11-03.{json,md}` or its `_seats.csv` sibling.

## Scored Comparison Set (frozen 2026-10-29)

`reports/comparison_set_2026-11-03.json` fixes which runs are scored and records each
file's SHA-256 and the commit that holds it:

| Run | Role |
|---|---|
| `preregistration_2026-11-03` | The scored holdout, sealed 2026-09-30 |
| `refresh_2026-10-22` | Last refresh before the Senate specification change |
| `refresh_2026-10-29` | Final pre-election refresh (`v1_open_seat_holder`) |
| `scenario_south_texas_2026-10-29` | Scenario; scored for information only, not a forecast |

No further refresh joins this set. A rerun is allowed only to correct a registered data or
code defect: new dated directory, labelled a correction with the defect named, scored beside
(never instead of) the runs above. Every run is scored on the same certified returns and
`as_of` dates with every assumption reported; choosing the best run or assumption afterwards
is forking paths. The Texas poll cross-check is reported beside them for information.

## Rehearsal Log

**2026-10-29 (Vancouver; 2026-10-30 UTC).** Operator path rehearsed outside production,
in a scratch directory: a real historical aggregate file (Virginia 2024 certified House and
Senate, 12 seats, labelled with its true MEDSL provenance rather than an official state URL)
was preserved with `results_sources.preserve_source`, captured with `--source-evidence`
(observed on the UTC day, 2026-10-30), a same-day repeat was refused as designed, and
`actual` assembled 12/12 certified seats. `scripts/dry_run_scoring.py` passed end to end;
the chamber failure condition correctly reported `not_evaluable_incomplete_chamber`. The
seal verified unchanged and no production canvass directory was created.

Not rehearsed, and still the main risk: **state extraction**. All 50 extraction paths are
`manual_review_pending`, and the October 28 probe could read neither listed landing for 11
states (AK, AZ, ME, MA, MI, MO, MT, NH, OH, TN, WI). Certification status must be observed
as it happens; vote extraction for certified results can follow later from the preserved
releases.

## Daily Capture: One Command (from 2026-11-12)

```bash
python scripts/capture_daily.py --dry-run     # fetch, preserve to a temp dir, extract, validate
python scripts/capture_daily.py               # write today's UTC observation + reports/captures/
python scripts/capture_daily.py --certified NC=https://<certification evidence URL>
```

- Covers every state with a registered fetcher (`data/state_fetchers.py` and
  `data/state_layouts/`): its release downloads with the honest research client **and**
  its parser has a recorded check. As of 2026-11-13, 24 states, 209 seats.
  - `parser_tested_2024` (18 states, 131 seats): the parser that reads 2026 reproduced
    2024 certified results (exactly, except Colorado CD1 within tolerance). AR, CO, DE,
    GA, HI, IN, LA, MD, MN, MT, NC, PA, SC, UT, VA, VT, WV, WY.
  - `parser_cross_checked_2026` (6 states, 78 seats): the state changed its layout, so
    the 2026 parser cannot be run on certified data. The 2024-layout parser reproduced
    certified 2024 exactly, and the 2026 parser matched, race by race, a summary the
    state publishes separately (`reports/extraction_cross_check_2026-11-13/`). This is
    weaker: treat these seats' counts with that in mind, and re-run
    `scripts/record_cross_checks.py` if a state changes its page. AL, CA, ID, ND, NE, WA.
    Later additions: NC and CO (from their certified documents), RI, AZ and NV. For Nevada the second
    documents are the final documents of 12 counties, not a summary of the state. They cover Districts
    1 and 3 completely, and 91 and 99 percent of the votes of Districts 2 and 4. Since December 23
    Alabama is read from the certified canvass of November 23 by a reviewed transcription
    bound to the PDF; a changed PDF is refused until it is reviewed again.
  - `operator_exception` (since December 23): the operator accepted the state although it fails
    the rule above (MS). Its report must name the date, the rule that was not met, the reason, the limits and what was compared
    instead. It is not a passed test, and not a certification.
  - As of December 23 the ledger can take all 50 states and 470 seats. The status table
    below is the position of November 13; see "Work of December 23" for the present one.
  - Each capture report names every state's `parser_status`; a state whose catalog row
    is still `manual_review_pending` is refused.

  Other states are manual (preserve-source + capture) and must be compiled into the
  **same** snapshot, because the ledger takes one observation per UTC day: add their
  rows and evidence to one `build_results_2026 capture` call, or add their fetchers first.

  | Status (2026-11-13) | States |
  |---|---|
  | Parser tested, collection pending | WI, MO; MA first entered the daily ledger November 29 and was first observed certified November 30 |
  | Blocked to automated clients (manual browser download) | AK, AZ, FL (tested parser; first daily inclusion November 26 from the retained November 25 inbox file), KS, KY, ME, MI, NH, NM, NV, NY, OH, OK, RI, TN; PA from 2026-11-20 (November 25 recovery was preserved; retained fallback staged November 26 as recorded below) |
  | 2024 release unavailable to test against | IA, OR, TX (2024 blocked or timed out) |
  | 2026 release not yet published | IL (after the December canvass), MS, NJ |
  | Other | CT (lookup file holds candidate addresses; manual), SD (no party labels in the export) |

  Louisiana House rows are first rounds; CD5 and CD6 are unresolved until the
  December 12 runoff. The Louisiana fetcher reads the portal's election list on every
  run and adds the runoff's race files on or after its election day, once posted.
  Posting an election in advance can expose empty templates, not returns. The
  November 20 safeguard skips future elections; check the first capture after
  December 12 before allowing runoff rows to replace first-round tallies.
- The run refuses before fetching if today's UTC slot is taken, refuses a state whose
  races do not match the frozen universe (`reports/refresh_2026-10-29/projection_seats.csv`),
  and reports a failing state while still capturing the rest (exit 1 if any failed).
- **Certification is never inferred.** `--certified STATE=URL` is the operator's
  attestation, with the URL of the certification evidence; it is refused if the release
  labels itself unofficial (Montana's export always does: certify MT from its canvass).
  The one way around this is `data/reference/accepted_labels_2026.csv`: the operator accepts
  the label of a state, and the file lists the party totals of all its contests on that day. If
  one total differs later, the state fails and is not captured until someone has looked,
  whatever its release calls itself then. The ledger and the scorecard keep its last certified
  votes meanwhile. Only Idaho is listed.
- **An attestation carries forward.** A captured `--certified` state is written to
  `data/reference/certifications_2026.csv` and applied to every later run, so a plain
  `python scripts/capture_daily.py` keeps those seats certified. Without this the ledger
  would read the next plain capture as a revocation. Commit the file with the capture
  index. To revoke, delete the state's row and give the reason in the commit message.
  If today's slot is already occupied, an operator can record a sourced, reviewed
  attestation in this file with `first_captured_on` blank. This queues the attestation
  for the next capture; it does not change the current ledger or scores. Only a
  successful capture fills that blank with its actual observation date. Failed states
  and dry runs leave it blank, and an existing nonblank date is never replaced.
- **A recount keeps one seat unresolved.** A state can certify while one contest is
  being recounted or contested in court. List that seat in `data/reference/unresolved_seats_2026.csv`
  (state, office, district, reason, evidence URL) and it is captured with
  `outcome_resolved=False` and no winner, so certifying the state does not make it
  scoreable. Remove the row when the recount or the case is final.
- Each run writes `reports/captures/capture_<date>.json` (seats, certification flags and
  evidence URLs, release checksums, failures): commit it, as the index of the git-ignored
  ledger, and add a line to the Capture Log below.

### Hand-downloaded releases and unopposed seats (from 2026-11-25)

Some state sites refuse the research client and must be downloaded in a browser.

- Save the file as `data/raw/manual_inbox/<STATE>/<file>` with `<file>.source.json` beside
  it: `source_url` (https), `retrieved_at` (with a time zone) and `labelled` (`official`,
  `unofficial` or `unknown`, as the file or its page says). The state needs a tested
  parser. The capture then uses the inbox file instead of fetching, and names the state
  `manual_download` in its report.
- A file that carries no results of its own (a name lookup, a ranked-choice round report)
  gets `"role": "support"` in its sidecar. It is preserved like the others and passed to
  the parser alongside every results file of the state. If it belongs to one results file
  only (Maine's ranked-choice report), its sidecar names that file: `"supports": "<file>"`.
- The file stays in the inbox and is read again each day, with its true download date,
  until you replace it with a newer download. The inbox is git-ignored; the preserved
  evidence and the capture index are the record.
- A seat won without a contest on the ballot (Florida keeps unopposed candidates off
  it) appears in no results file. List it in `data/reference/unopposed_seats_2026.csv`
  with its winner's party and official evidence; it is captured with zero votes and that
  winner. Listing a seat that does have results fails that state.
- Florida: the tab-delimited file from https://floridaelectionwatch.gov/Downloads. Its
  parser reproduced certified 2024 from the same layout on the legacy site (28 of 28
  contested races exact; `reports/extraction_rehearsal_2026-11-25/`).
- Massachusetts: ten official 2026 general-election municipality CSVs were verified and
  staged under `data/raw/manual_inbox/MA/` on November 28. The existing tested parser
  reads nine House contests and the Senate contest. All totals match the official HTML
  index, and every municipality column sums to its printed contest total. The retained
  2024 files passed hash verification and a ten-contest parser replay. The November 29
  observation first included these files with their real November 28 source timestamps,
  initially uncertified and unscored. Later on November 29, the authority's explicit
  publication-after-certification policy and its specific link to the November 3 results
  were reviewed; a certification attestation was queued with its first-capture date
  blank. The successful November 30 observation applied it, recording November 30 as
  the first observed certification date; November 29 remains uncertified. The authority
  evidence is an explicitly labelled web-tool rendering because direct HTML retrieval
  returned HTTP 403; the linked results index and vote CSVs are preserved raw responses.
  No legal certification date is inferred. Recheck the archive for revised/recount
  exports before refreshing this retained inbox. See
  `reports/captures/MA_source_review_2026-11-28.json` and
  `reports/captures/MA_certification_review_2026-11-29.json`.
- Pennsylvania fallback staged November 26: `data/raw/manual_inbox/PA/PA_2026GE_county_USC.csv`
  is the already preserved November 25 research-client download, not a new download.
  Its sidecar keeps the true `2026-11-25T22:06:57.513928+00:00` retrieval and unknown
  status. This inbox **overrides live fetching** until refreshed or removed. Continue
  checking the live PA fetcher separately during intraday reviews; update the inbox
  only after verifying a newer official release. Do not describe repeated use as a
  fresh download. The November 27 daily capture applied this fallback and replaced
  the stale November 15 ledger values without changing any earlier observation.
  Its actual source retrieval remains November 25.

### Seven more states read from the inbox, four held (from 2026-12-21)

On December 21 the research client, running over a United States VPN connection, fetched
2026 releases from the official sites of nine states that had refused a Canadian egress or had never
been tried, and the operator handed over Tennessee's and Arizona's files. Every state
below has a parser in `data/state_layouts/` (Missouri: a second layout of the existing
parser). None has a fetcher: the daily capture re-reads an inbox file with its true
retrieval time until the file is replaced. **No state below is attested certified**; that
remains an operator decision.

Seven states passed the 2024 test and are in `data/raw/manual_inbox/<STATE>/`:

| State | Seats | File the parser reads | Recorded check | Release labels itself |
|---|---|---|---|---|
| AK | 2 | Election Summary Report PDF, with the House RCV Detailed Report as support | certified 2024, first-choice summary (1 of 1 exact) | official |
| IL | 18 | Official Canvass PDF | certified 2024 (17 of 17 exact) | official |
| KS | 5 | Official Vote Totals PDF | certified 2024 (4 of 4 exact) | official |
| MO | 8 | "Results by County" PDF | certified 2024, both layouts (9 of 9 exact each) | official |
| NJ | 13 | U.S. House and U.S. Senate "Official List", address-free text | certified 2024 (13 of 13 exact) | official |
| NM | 4 | saved "Federal" results page | certified 2024 (4 of 4 exact) | official |
| SD | 2 | saved "Statewide Races" results page | certified 2024 (1 of 1 within tolerance) | unofficial (replaced on December 24 by the signed canvass, see below) |

Four states were **held** that day (Iowa, Tennessee and Texas were released on December 23,
see "Work of December 23", and so was Arizona, on the evidence described there): their release, sidecar and a passed 2026
cross-check existed, but no 2024 file in the layout the parser reads could be obtained, and
`parser_cross_checked_2026` requires a 2024 reconciliation as well as the 2026 cross-check
(`scripts/record_cross_checks.py`; enforced by `tests/unit/test_results_sources.py`).
Their catalog rows stay `manual_review_pending`, which the capture refuses, and their
releases wait in `data/raw/manual_inbox_held/<STATE>/`, which the capture does not read.

| State | Seats | File the parser reads | 2026 cross-check (passed) | Release labels itself | 2024 file that would complete the test |
|---|---|---|---|---|---|
| AZ | 9 | "All Results" workbook from the results site | between the workbook's own sheets (9 of 9) | unknown | the 2024 general "All Results" export, and the 2026 State canvass PDF to compare |
| IA | 5 | `summary.zip` from the results site | with the detail report (5 of 5) | official | the 2024 general `summary.zip` from the results site |
| TN | 10 | Results by Precinct workbook | with the Results by Office PDF (10 of 10) | unknown | `20241105AllbyPrecinct.xlsx` from the results page |
| TX | 39 | Statement of Canvass PDF | with the County by County report (39 of 39) | official | the 2024 Statement of Canvass tabulation |

To release a held state: put its 2024 file through `scripts/test_state_extraction.py`
(add a `STATES` entry as for the seven above), set the catalog row from the result, and
move its folder from `manual_inbox_held/` to `manual_inbox/`. Admitting a state on a 2026
cross-check alone would be a change to the trust rule, not a data step.

The 2024 reconciliations are in `reports/extraction_rehearsal_2026-12-21/`, the 2026
cross-checks in `reports/extraction_cross_check_2026-12-21/`. Points to keep in mind:

- **What a file prints about itself is checked.** A layout module may register a reader
  of the election year and status word its file prints
  (`state_extraction.register_printed_facts`; AK, CT, IL, KS, KY, ME, MI, MO, MS, NH, NJ, NM, NY, OH, OK,
  OR, RI, SD, TN, TX and WI have one). The capture refuses a results file that prints a year other than
  2026, or no year where the state has a reader, and one whose printed status word
  differs from the `labelled` value in its sidecar (so a sidecar of South Dakota's results page edited to
  "official" does not pass, and a sidecar must say what the file says, not "unknown").
  The 2024 rehearsal requires 2024 the same way. A state without a reader (AZ, FL, IA,
  MA, PA) is not checked: the operator has to confirm the year by eye. The readers match
  the year, not the election type, so a 2026 primary file in the same layout would pass
  this check.
- **Support files are limited to seven parsers.** Only AK, AR, CT, ID, ME, ND and RI read a file
  that carries no results of its own; `"role": "support"` on a file of any other state
  is refused.
- **Same-day review.** The new parsers were reviewed and independently re-tested on
  December 21. Guards were added where a malformed file could have given wrong numbers
  without an error (Missouri contest names paired with tables by position, New Jersey
  party lines, Connecticut party codes, New York fusion lines without a printed candidate
  total, Alaska ranked-choice rounds, a results page saved before its counts load, blank
  or repeated cells in a Clarity summary). No number read from a real file changed: every
  parser's output on every file on hand was identical before and after.
- **Held states' cross-checks:** Iowa, Tennessee and Texas each agree with a second
  report the state publishes separately. Arizona's check is weaker: the parser reads the
  summary sheet and refuses the file unless the county sheet adds up to it, and an
  independent reader gets the same totals from the two by-group sheets, but all four are
  sheets of one export. That shows the file is read correctly, not that it equals the
  canvass: `azsos.gov` and `results.arizona.vote` both answer the research client with a
  challenge, so the State canvass PDF has not been compared. The Arizona workbook prints
  no election name, date or status word; its write-in tally lines ("Unassigned Write-in",
  "Unofficial Write-in") are not counted for any candidate; Gila, Pinal and Yavapai
  report "Ballots Cast" as zero, which the reader accepts.
- **Alaska (rule of December 22, applied December 23):** a ranked-choice contest is
  recorded with its first-choice votes, candidates of one party added together, and with
  the winner of the final round. The votes always come from the Election Summary Report.
  When the contest's RCV report is beside it, the row takes only its winner from that
  report's last round and is labelled `rcv_first_choice`; without the report, a contest
  with no first-choice majority stays `first_round`, unresolved, with no winner.
  - *Why:* the certified 2022 and 2024 Alaska House figures the forecast was fitted on are
    first-choice sums, so this compares like with like. The report's own round 1 is not
    used: it is a slightly different count (136,723 against 136,402 for the Republican in
    2026), because the tabulation passes over write-in rankings and a single skipped
    ranking.
  - *Effect on the 2026 House contest:* the Democratic two-party share is 0.1429 on first
    choices (22,734 of 159,136). The last round had no Democrat in it, so on that basis
    the share would have been zero, further from the forecast. Both figures are given here
    so the choice is on record before Alaska is attested.
  - *What is refused:* a report that elects a candidate who is neither a Democrat nor a
    Republican, and a report that is not of the same count as the summary (a candidate is
    missing from it, a candidate has fewer votes in round 1 than first choices, or round 1
    holds more ballots than the summary says were cast). A summary only slightly behind
    the report is not noticed: replace both files together.
  - `results_2026.to_actual` refuses to score a certified last-round row (`rcv_final`).
    The snapshots of December 22 and 23 hold one, not certified. Attest Alaska only after
    a daily capture has stored the `rcv_first_choice` row.
  - The rule is for the ledger. The certified history for Maine's District 2 holds
    last-round figures and was not changed.
- **South Dakota:** the results page keeps the heading "Unofficial Results" after the
  canvass, and the 2024 page was never updated to the canvassed totals. A capture from this
  page cannot be passed to `--certified`. Since December 24 the capture reads the State
  Canvass that the Board of Canvassers signed on November 10 instead. It is a scanned PDF, so
  it was transcribed with all its county rows (66 counties, both contests), bound to the PDF
  by checksum (`data/reference/SD_2026_certified_candidates.source.json`). The rows add up to
  the four printed totals, and those equal the page
  (`reports/extraction_cross_check_2026-12-24/SD.json`). The county figures were read once.
  If the state replaces the PDF, the reader stops until the new one is reviewed. The page can
  still be read, but not together with the PDF. The owner attested South Dakota on December 25
  on this document.
- **New Jersey:** the PDFs print each candidate's address. The inbox holds the text layer
  with those lines replaced by a marker (`state_layouts.nj.without_addresses`, which checks
  that it parses to the same rows); the PDFs themselves are not kept in the evidence store.
- **Missouri:** the registered parser now reads two layouts. The "Grand Totals" PDF it
  was first tested on had not been posted for 2026 as of December 21; when it is, either
  file can sit in the inbox, but not both.
- **Iowa:** the results host answered with a challenge later the same evening. A newer
  copy needs a browser.
- **Still outside the ledger that day:** New York (26 seats) and Connecticut (5), whose
  parsers were written. Connecticut's 2024 rehearsal failed three of six races, each by
  exactly a cross-endorsement line that the certified history left out of the candidate
  (`reports/extraction_rehearsal_2026-12-21/reconciliation_CT.csv`). That was settled on
  December 23: see "Work of December 23" below, also for New York.

### Oregon read from the inbox; Maine, Mississippi and Oklahoma held (2026-12-21, evening)

Later on December 21 the operator handed over browser downloads for six states (one, an
Ohio county report, was rejected: see the last point), with the pages they came from for
all but Oregon (its address was read the next day from the browser's download record
on the original file). Oregon was filed after the 2026-12-22 UTC capture had run, so the first
observation that reads it is the next one. Each new reader was written, then reviewed the same
evening by a second pass that re-tallied the file by another route and fed the reader
doctored files; the reviews added refusals and changed no number read from a real file.
**No state below is attested certified.**

| State | Seats | File the reader takes | Source page (browser download) | Recorded check | Release labels itself | Where it is |
|---|---|---|---|---|---|---|
| OR | 7 | General Election Abstract of Votes PDF | `sos.oregon.gov/elections/Documents/statistics/2026-November-General-Election-Official-Results.pdf` | certified 2024 (6 of 6 exact) | unknown (the title property reads "Official Results") | `manual_inbox/OR/` |
| MS | 5 | Statewide Recapitulation Report PDF | `sos.ms.gov/elections-voting/election-results/2026/2026-general-election-results` | independent re-tally of the 2026 file only (5 of 5) | official | `manual_inbox_held/MS/` |
| OK | 6 | county results export (zip holding one CSV) | `results.okelections.gov/OKER/?elecDate=20261103` | independent re-tally of the 2026 file only (6 of 6) | unknown | `manual_inbox_held/OK/` |
| ME | 2 of 3 | one workbook per contest (U.S. Senate, District 1) | `maine.gov/sos/elections-voting/election-results-data` | independent re-tally of the 2026 files only (2 of 2) | unknown | `manual_inbox_held/ME/` |

- **Oregon** (`state_layouts/or_abstract.py`; `or` is a Python keyword). The reader was
  tested against the 2024 abstract, taken from the State Library of Oregon's depository
  copy (`digitalcollections.library.oregon.gov/nodes/view/292513`), because the Secretary
  of State's own results list is loaded by script and gave the research client no
  document link. There was no Senate contest in 2024, so the certified test covers the
  six House tables; the statewide table is covered by unit tests. Columns are matched to
  parties by position on the page, not by the order of the text, and the reader refuses
  a federal table unless county rows add exactly to the totals row, the statewide table
  lists all 36 counties, and the one candidate marked `**` (elected) holds the largest
  total. The pages print the election date and **no status word**, so the sidecar says
  "unknown", as for the other files that print none. "Official" appears only in the
  document's title property ("2026 General Election Official Results") and in the file
  name; the operator describes the file as the official results. The research client fetched the same address on
  December 22 and received an identical file, so Oregon can have a fetcher; the matching
  2024 name on that path does not exist (404).
- **Mississippi, Oklahoma and Maine were held** (until December 23, when the operator's
  downloads arrived for Oklahoma and Maine and the operator accepted Mississippi) for a different reason from the four above:
  Oklahoma's and Maine's sites refused the research client's first request and
  Mississippi's results list refused the second (the page around it answered); none was
  retried, so no 2024 file has been read and there is no second 2026 document to compare. The
  recorded check in `reports/extraction_cross_check_2026-12-21/<STATE>.json` shows the file
  is read correctly, not that it equals another publication. To release one, the operator
  downloads the 2024 file in a browser and it goes through `scripts/test_state_extraction.py`:
  - MS: the 2024 general "Statewide Recapitulation Report" PDF from the 2024 results page;
  - OK: the 2024 county results export from `results.okelections.gov/OKER/?elecDate=20241105`;
  - ME: the 2024 general workbooks for U.S. Senate and Representative to Congress
    Districts 1 and 2, and the 2026 District 2 workbook, which was not handed over.
- **Mississippi:** "Statewide Recapitulation Report" is the download's name; the pages are
  headed "Official Recapitulation, Federal and Judicial Election". The report prints no contest totals or percentages, so a candidate row
  missing from every page of a contest could not be detected. It does not mark special
  elections in its headings; the reader refuses a federal contest with no Democrat and no
  Republican, or two candidates of one major party. The report's Senate figures have not
  been compared with a second source.
- **Oklahoma:** the export prints no contest totals, no write-ins and no status word. The
  reader refuses a federal race with precincts still out. An unopposed candidate is not on
  the Oklahoma ballot, so a seat with no rows is absent, not zero (as with District 3 in
  the 2024 reference).
- **Maine:** the workbooks are first-choice tabulations. A contest whose leader has no more
  than half of all ballots cast is refused unless its ranked-choice Summary Report (PDF or
  csv) is supplied with it; the row then holds the workbook's first choices and the winner of
  the report's last round, as for Alaska. The 2026 District 2 workbook and its report count
  the same 341,526 ballots, and the reader requires that. The report's first round has more
  votes than the workbook's first choices, because it counts ballots and write-in votes that
  the workbook has as blank. The Governor workbook is kept
  under `manual_inbox_held/_not_tracked_offices/ME/` and must never be placed in the inbox:
  read on its own, as the capture reads each inbox file, it is refused and would fail
  Maine (read together with the federal workbooks it is passed over). Each workbook
  prints the candidates' towns of residence, which no project text file copies; the
  workbooks themselves, kept under `data/raw` (not tracked), hold them.
- **New Mexico:** the state's separate "Federal Election Results for the Media" CSV
  (`electionresults.sos.nm.gov/ResultsMedia.aspx`) agrees exactly with the parsed page for
  all four contests (`reports/extraction_cross_check_2026-12-21/NM.json`). It prints no
  election date or status word, so it is kept as evidence and not placed in the inbox.
- **Rejected the same evening:** a Williams County, Ohio cumulative report (one county, an
  election-night run showing 0 of 36 precincts, absentee and early votes only) was not
  filed. Ohio prints "U.S. Senator (Unexpired term ending 1-3-2029)", which is the tracked
  seat, so an Ohio reader must not treat that wording as a contest to skip.

### Source checks on 2026-12-21: Kentucky, Michigan, Ohio, Wisconsin

(All four files arrived on December 23, see below.) On that day none of these four
had a 2026 file on hand. Each refuses the research client, also over
a United States connection, so each needs a browser download by the operator.

- **Kentucky:** `elect.ky.gov` answers HTTP 403 ("The request is blocked", Azure Front
  Door) on the 2026 General recap-sheet list page and on the county PDF path
  (`.../2026ElectionReports/GeneralRecaps/<County>.pdf`). Two requests were made and no
  file was fetched. A reader for 120 county PDFs would need them as one zip in the inbox
  (the capture parses each inbox file on its own); one statewide official results
  document would be far less work, if the State Board posts one.
- **Michigan (statewide file obtained on December 23, see below):** the catalog's `mielections.us` address is retired. The state index
  (`michigan.gov/sos/elections/election-results-and-data`) links the 2026 November General
  to `https://mvic.sos.state.mi.us/votehistory/Index?type=C&electionDate=11-3-2026`, which
  answers with a challenge. The page of county links is a directory of 83 county clerk
  sites. From official county files only U.S. House districts 8, 10 and 11 could be
  completed; the Senate contest had 8 of 83 counties.
- **Ohio:** every Secretary of State host answers with a challenge. A statewide file is
  probably linked under `ohiosos.gov/elections/election-results-and-data/2026/`. From
  county files only districts 3, 6 and 15 could be completed.
- **Wisconsin (2026 workbook obtained on December 23, see below):** the two files handed over on December 21 are 2024 files (every contest
  sheet reads "2024 General Election"; the PDF is a 2024 scan). The workbook is in the
  "County by County Report" layout, which `state_layouts.wi_county` now reads; it
  reproduces certified 2024 returns (9 of 9 exact) and equals the ward-by-ward parser row
  for row. The Elections Commission's results pages answer with a challenge, so a 2026
  workbook in either layout has to come from a browser; cell B2 of a contest sheet should
  read "2026 General Election".

### Work of December 23: sixteen more states, 163 seats

On December 22 the operator asked for the missing files to be collected over a United
States VPN connection. The project's client asked each official address once, stated what it
is, and stopped at every refusal. The operator then saved the refused files in a browser on
December 23. Sixteen more states now have a 2026 file in the inbox and a reader with a recorded
check. One of them, Mississippi, is a recorded exception. The next daily capture can
hold all 470 seats (307 before). **Of the sixteen, only Nevada is
attested certified**, since late that evening.

| State | Seats | 2024 test (`reports/extraction_rehearsal_2026-12-23/`) | 2026 file compared with a second document |
|---|---|---|---|
| AZ | 9 | the 2024 canvass, another layout: 9 House seats exact, Senate within tolerance | signed canvass of November 23, 9 of 9 (`parser_cross_checked_2026`) |
| CT | 5 | 6 of 6 exact, after the correction of the certified history below | no |
| IA | 5 | 4 of 4 exact | detail report, 5 of 5 |
| KY | 7 | 6 of 6 exact; no Senate contest in 2024 | no |
| ME | 3 | District 1 exact, Senate within tolerance, District 2 exact on the last round | District 2 with its ranked-choice report |
| MI | 14 | 14 of 14 exact | in part: eight county reports, 127 of 133 figures |
| MS | 5 | **not passed**: 3 of 5 exact; an exception the operator accepted, see below | no |
| NH | 3 | 2 of 2 House seats exact; the Senate table on the 2022 file, exact | no |
| NV | 4 | 5 of 5 exact, but on the other layout (results page) | official abstract against the final documents of 12 counties, 54 of 54 figures (`parser_cross_checked_2026`) |
| NY | 26 | 26 House seats exact, Senate within tolerance | no |
| OH | 16 | 16 of 16 exact | certified canvass of December 6, 16 of 16 |
| OK | 6 | 4 of 4 exact; District 3 was unopposed and not on the ballot | no |
| RI | 3 | 3 of 3 exact, but on the other layout (PDF) | precinct export, 3 of 3 (`parser_cross_checked_2026`) |
| TN | 10 | 10 of 10 exact | Results by Office PDF, 10 of 10 |
| TX | 39 | 39 of 39 exact | County by County report, 39 of 39 |
| WI | 8 | 9 of 9 exact | no |

The same run repeated the 2024 test for the 27 other states with a 2024 file on hand,
because most readers were tightened that day. With New Hampshire and Nevada, all 41 pass.

No state is left outside the ledger.

**Cross-endorsement lines in the certified history.** Connecticut and New York let one
candidate appear on several party lines. The academic source behind the certified history
files nine such lines, in eight House contests, under the name of the party instead of the
candidate, so those votes were counted as other votes: Connecticut 2022 (districts 1, 4
and 5), Connecticut 2024 (1, 3 and 5), New York 21 in 2022 and New York 5 in 2024. The
lines are now credited to the candidate the official document names, through
`data/reference/party_line_corrections.csv`, which gives the document, the page and the
votes for each row. The documents are the Connecticut Statement of Vote for 2022 and 2024,
the New York State Board's certified workbook for 2024 and the Clerk of the House's
election statistics.

- The build stops when it meets a candidate row named after a party that the file does not
  list, or a listed row that is no longer in the source. Look the row up in the official
  results and add it to the file, or remove the entry if the source has been corrected.
- The history was rebuilt on December 23. Only those eight contests changed; no winner and
  no race total changed, and all eight equal the Clerk's figures. The two-party share
  moved by 0.3 to 1.9 points.
- The sealed 2026 forecast was built on the earlier figures and is not rebuilt.
- *Correction:* an earlier note said that the 2024 difference in Connecticut's 3rd district
  was on the Democratic side. It is on the Republican side: 5,018 votes for the Republican
  candidate on the Independent Party line. The differences in districts 1 (10,861) and 5
  (8,931) are on the Democratic side, on the Working Families line.

**Ohio** (`state_layouts/oh.py`). The Secretary of State's data portal
(`data.ohiosos.gov/portal/past-election-results`) loads its list of files from a host that
sits behind a security check, so it showed no options until the operator's browser had passed
that check. The file is the statewide canvass workbook, `statewide-races-summary.xlsx`; its
"U.S. Congress" sheet has a column per candidate and a row per county. The reader requires 88
counties that add up to the Total row, the printed percentages, all 15 districts, and the same
figures on the "Master" sheet.

- The Senate contest is headed "Unexpired Term Ending 01/03/2029". That is the tracked
  special election, not a contest to skip.
- The certified canvass (a signed scan, "Amended Canvass of Votes", certified December 6)
  was transcribed separately and has the same votes for every federal candidate. The
  Secretary certified it "pending further reconciliation of records by the Lucas County Board
  of Elections". Weigh that before attesting Ohio, and look for a later amendment.
- Two PDFs in the operator's downloads named for Williams County are Adams County documents.
  Neither is used.

**Michigan** (`state_layouts/mi.py`). The state's results pages offer one tab-separated text
file for all contests, `2026STATE_GENERAL_MI_CENR_BY_COUNTY.txt`, with a row per candidate
and county. Its last line says "RESULTS: OFFICIAL". The first line is headed "TOTAL VOTER
TURNOUT", but its figure, 105,411,299, is the sum of every vote in the file and not a number of
voters. The reader uses it as the file's own total. It also requires the number of rows the
last line prints, all 83 counties, one row per candidate in each county of a contest, all 13
districts, and one Democrat and one Republican in each contest.

- The voters-by-county file (`..._TURNOUT.txt`) is kept as evidence and not read. For 2026 it
  lists 2,280 more voters than Senate votes in Clare County and 3,109 more in St. Joseph,
  about 12 to 14 percent where other counties have at most 4. The votes in both counties
  changed from 2024 as in the counties around them, so the voter figures look wrong, not the
  votes.
- The files came through chat, which drops the browser's record of the address. The record
  gives the state's results page for the election and the time of the hand-over.
- Eight official county reports (Bay, Genesee, Macomb, Midland, Oakland, Saginaw, St. Clair,
  Tuscola) agree with the 2026 file in 127 of 133 figures for candidates on the ballot. The
  other six are in Midland County, where the state's file is 1 to 13 votes higher; the
  county's site was last updated on November 4. House districts 10 and 11 are equal in every
  county, and House 8 differs only by the 15 votes in Midland. The Senate and House 2, 6, 7,
  9 and 12 were compared only in part, and House 1, 3, 4, 5 and 13 not at all
  (`reports/extraction_cross_check_2026-12-23/MI.json`).
- The draft minutes of the Board of State Canvassers of November 23 say that the election was
  certified, 4 to 0. They are unsigned and the certified reports are not attached. Petitions
  for a recount were due on November 25; no document on hand says whether one was filed.
  Look for the signed minutes before attesting Michigan.

**Texas and Tennessee.** The 2024 Texas report prints upright pages where the 2026 one is
rotated, and the 2024 Tennessee workbook has no column that marks a precinct's second row.
Both readers now take both years and refuse the cases the files cannot settle. The Tennessee
workbook prints no totals: compare a new one with the state's Results by Office or Results by
County PDF before it is used. From the workbook alone the reader cannot see a wrong tally, a
precinct or a contest's last candidate left out everywhere, or two party headings exchanged.

**New York.** The reader takes the wording of the first 2024 certification and of 2026. The
Senate differs by 371 and 576 votes: the corrections in Allegany, Nassau and Yates that the
Board made later, which the certified history already holds. The amended 2024 workbook is
refused, because on its District 4 sheet one county cell was corrected by 33 votes and the
totals beside it were not.

**Maine.** The District 2 workbook and its ranked-choice report arrived. First choices were
164,889 (D) to 170,419 (R); the last round was 165,432 to 170,890, so the winner is the
Republican. The ledger holds the first choices with the winner of the last round. No 2024
District 2 workbook was found, so the 2024 test takes that district from the last round of
the 2024 report, which is what the certified history holds. The District 2 rows of 2022 and
2024 in the history are last-round figures and the 2026 row is not; compare them with care.

**Rhode Island.** The file is the contest list of the Board of Elections' results
application, read with its election record. The Board's precinct export and its precinct
report, both separate downloads, give the same figures in every contest. All three are
publications of one count.

**Connecticut.** The 2026 results file and its lookup file come from the state's
election-night system. The lookup file as published holds addresses, so only a copy without
them is stored. The files print no status word.

**Wisconsin.** The 2026 workbook has one label column fewer than the 2024 one, which the
reader had assumed, so the old reader dropped the first candidate of every contest without
an error. The reader now finds the candidates from the "Total Votes Cast" heading and
requires all 72 counties and matching ward, county and office totals. No Wisconsin 2026
number was ever captured with the old reader.

**Alabama.** The ledger held the election-night export, last updated on November 4. The
State Canvassing Board's certified canvass of November 23 differs from it in all eight
contests, by up to 1,789 votes for one candidate; no winner changes. It is an image-only
PDF, so it was transcribed with all its county rows, bound to the PDF by checksum
(`data/reference/AL_2026_certified_candidates.source.json`), and read a second time
independently: all 444 cells agree. The next capture takes these figures. Alabama is not
attested certified. The document says the Board will meet again about one state Senate seat,
so the PDF may be replaced; the reader then stops until the new one is reviewed.

**Every reader now checks its sums.** Because of the Wisconsin fault, every row in the ledger
was counted again from its stored source file by a separate method: all 307 rows, in 34
states, match their files. Many older readers would have accepted a file with a missing
candidate, so each reader now compares its votes with the totals, percentages or county rows
the file prints. A refusal that names a sum means the file or its layout changed: keep the
file, compare it with the state's page, and do not loosen the check.

The new rows got the same recount after their first capture, that of December 24. Three separate programs,
written without sight of the project's readers or ledger, counted the 159 seats of the new states other than
Nevada and Alaska's two: 151 of 161 rows are equal in every figure. The other ten differ only by rule. For
Arizona's nine seats the recount took in the two tally lines that the canvass leaves out, and it gave the
votes of a Republican write-in candidate (2,020 in Arizona 3, 6 in Wisconsin 1) to other votes instead of the
party ([rule](data-peculiarities.md#party-sum)). No winner differs. Nevada's four seats had been read a second
time before. A recount shows that the file was read correctly, not that the state's file is right.

- *Still open:* some files print nothing to compare with. In FL, IN, MT, NC, PA, UT, VA and
  two Washington districts a candidate who is absent from the whole file is not noticed,
  which could change the winner in up to 79 seats if a state ever published such a file. The
  proposed remedy is a rule in the daily capture that stops when a party's votes for a seat
  fall to none, or a contest's total falls by more than two percent, against the day before.

**Mississippi.** The 2024 "Official Statewide Results" PDF gives districts 1, 2 and 4
exactly. The U.S. Senate (1,232 and 1,486 votes) and District 3 (1,920) differ by exactly
the change in one county's sheet: Pike County issued a revised sheet dated December 3, 2024,
after the PDF was made. With the revised sheet all five contests are exact. The rule counts
the PDF alone as a failure. On December 23 the operator accepted Mississippi as an exception, so
its status is `operator_exception` and not that of a passed test
(`reports/extraction_cross_check_2026-12-23/MS.json`).

- The limit to keep in mind: the 2026 report was made on November 30, 2026. A county sheet
  revised after that day would be missing from it, as Pike's was in 2024. Before attesting
  Mississippi, look at the state's page for revised county sheets.

**Arizona** (`state_layouts/az.py`). The results platform lists no 2024 election, so no 2024
file exists in the layout of the 2026 "All Results" workbook. The operator's browser copies of
the signed State canvass for both years closed the gap on December 23.

- The 2026 canvass is a scan without text. It was read twice from the page images, separately,
  and both readings agree in all 496 cells. The workbook then equals it for all 31 candidates, in every
  county and in every total. Both documents publish one count, so this checks the reading and
  the publication, not the count.
- The 2024 canvass gives the certified history exactly in the nine House contests. In the
  Senate contest it has 82 more Republican votes, all for a write-in candidate whom the source
  of the history does not list. That is 0.005 percent, inside the project's limit of 10 votes
  or 0.1 percent, under which Colorado, Maine, New York and South Dakota were also admitted.
- The workbook has two lines for write-ins credited to nobody, 4,409 votes. The canvass leaves
  them out, and so does the reader.
- The canvass prints its own certification, signed on November 23 by the Secretary of State,
  the Governor and the Attorney General, and nothing about a recount. It is in the evidence
  store. It would be the document to cite if the operator attests Arizona.

**Kentucky** (`state_layouts/ky.py`). The State Board posts one PDF of all contests by county,
so the 120 county sheets named above are not needed. The words "Certification", "Final" and
"Amended" are in the names of the files only; the pages say "Official 2026 General Election
Results" and carry no signature.

- The order of the text in the PDF misleads, so the reader uses the place of each figure on the
  page. It requires the printed total of every column, candidates in falling order of votes,
  120 counties for the Senate, and the known number of counties for each district.
- Both files were read a second time by another method, without the reader: every candidate and
  all 1,162 county figures are equal. No separate 2026 document was on hand to compare with.
- Kentucky had no Senate contest in 2024. The 2026 Senate table rests on its own totals and on
  the House votes, which are 96.9 to 101.8 percent of the Senate votes in every county.

**New Hampshire** (`state_layouts/nh.py`). The operator's browser copies of the 2024 and 2022
workbooks completed the test on December 23. The two 2024 House files give the certified result
exactly. There was no Senate contest in 2024, so the table by county was tried on the 2022 Senate
file, which also gives the certified result exactly.

- The 2026 files print no status word, and the House files were last changed on November 5 and 6.
  They were compared with the certified return of votes on December 25: see New Hampshire under
  "Work of December 25".
- The 2022 House workbooks leave the write-in cells empty, and the reader refuses them. They are
  not needed for the test.
- The certified history counts blank and spoiled ballots as votes in New Hampshire's 2024 House
  contests. Its 12,049 other votes in District 1 are 11,678 undervotes, 76 overvotes and 295
  write-ins; the 14,973 in District 2 are 14,548, 58 and 367. `total_votes` and `winner_share`
  are off by the same votes. The candidates' votes and the two-party share are right. The
  2026 reader leaves blank and spoiled ballots out. The history was not changed then. Since December 24
  these ballots are out of its totals, here and in 260 other races; in 554 more, mostly of New York and Massachusetts
  before 2016, the source mixes them with write-ins: see [Data peculiarities](data-peculiarities.md#blank).
- The files for Governor and President, and the 2022 ones, are kept for later in
  `data/raw/source=state_past_results/`, outside the inbox and outside git.

**Nevada** (`state_layouts/nv.py`). The operator handed over the state's official abstract of votes on
December 23 ("2026 Official General Election Returns", PDF, 37 sheets), saved in a browser because
the site refuses the project's client. It is the certified document: the cover says that the Justices
of the Supreme Court canvassed the votes on November 24.

| District | Winner | Votes in the abstract | Checked with final county documents |
|---|---|---|---|
| 1 | Titus (D) | 239,488 | all of them (Clark) |
| 2 | Benitez-Thompson (D) | 324,866 | 296,207, from 9 of 13 counties |
| 3 | Lee (D) | 272,539 | all of them (Clark) |
| 4 | Horsford (D) | 253,675 | 250,028, from 5 of 7 counties |

- All 54 figures that a county gives for a candidate in its own final document are the same in the
  abstract. The county figures had been written down before the abstract was on hand. For Carson City,
  Lander, Pershing, Lincoln and Mineral no document with figures by candidate was found.
- The status is `parser_cross_checked_2026`. The reader's other layout, a browser's print of the
  state's results page, gives certified 2024 exactly (5 of 5). The abstract is another layout, and
  that of 2024 is not on file. The check is a little less than the rule for this status asks: where
  a county of Districts 2 and 4 has no document, only the abstract's own sums and percentages speak
  for the reading.
- **Lincoln County stays hidden.** The abstract hides the county's votes in District 2 to protect
  voters' privacy, and leaves them out of the totals. The certified total of the district is therefore
  a few votes short. What is known of the rule is in [Data peculiarities](data-peculiarities.md#nv-rule).
- *To attest Nevada:* the abstract would be the document to cite. Two of its sheets are scans, which
  the reader cannot see. Read by eye, they are the signed certificate of the Secretary of State and that of the
  Justices as the State Board of Canvassers, dated November 24, 2026, with six signatures over seven
  names. Only the Justices' certificate has a date. The file itself was last changed on December 2,
  and does not say what was changed. The operator opened
  `https://www.nvsos.gov/home/showpublisheddocument/22548/639317976743400000` on December 23 and found
  the same document there. On December 23 the operator attested Nevada on this abstract
  (4 seats). The row is in `data/reference/certifications_2026.csv`; the first capture after that,
  the one of December 25 (UTC), applies it and writes its date.
- The abstract prints the parties. They agree with `data/reference/NV_2026_house_candidates.csv`, which
  gives a county document for each candidate and a campaign-finance record for 13 of the 14.
- *Earlier on the same day* only an older page of the state was on hand: "Unofficial results",
  prepared on November 4 and 119,979 votes (11 percent) short, with the same four winners. The
  operator accepted it as an exception. The abstract replaced it before any daily record was made, and
  the page is kept outside the inbox, in `data/raw/source=state_past_results/`. The reader still
  reads that layout.
- The details are in `reports/extraction_cross_check_2026-12-23/NV.json`.

**One request that should not have been made.** The Kentucky results host
`vrsws.sos.ky.gov` had refused in November and was asked once more on December 23. It refused
again. Treat it as closed.

**South Carolina and West Virginia.** In two trial runs on December 23, made over the VPN
connection, both states' results hosts answered HTTP 202 with no content, which is a
challenge and not a file. The daily captures up to that day had no such answer. A trial run
stores nothing, so the ledger keeps the last observation of both states. If the scheduled
capture gets the same answer without the VPN, move both to a browser download.
The scheduled capture over the VPN got the same answer on December 24 (UTC). The next one, with
the VPN off, read all 11 seats, with the votes of December 23. So the fetchers stay, and the VPN
must be off when the capture runs. One night without it fits that cause but does not prove it.

### Work of December 24: Illinois and Kansas compared with a second document

Both states already had a tested reader, but no cross-check record covered their 2026 figures. (For
Illinois, the note of December 5 below tells of a comparison by eye, with the same outcome.) Two
comparisons were made by script on December 24 from the stored files. They are in
`reports/extraction_cross_check_2026-12-24/`.

- **Illinois.** The Board's canvass book (the file the reader takes) against the Board's own web page
  of vote totals. All 18 federal contests are equal, and so are all 50 candidates, 11 write-in
  candidates among them. The county rows of the book also add up to its totals in every contest.
- **Kansas.** The official totals PDF (the file the reader takes) against the sum of the state's
  precinct workbooks for Senate and House. Four of the five contests are equal. In House District 2
  one candidate has one vote more in the precinct file (Coover, 112,473) than in the PDF (112,472).
  No document on hand explains it. The ledger keeps the figure of the PDF, and the winner is the same.
- In Johnson and Shawnee counties the Kansas workbooks leave out the figures of some precincts. The
  comparison takes the totals row of each county's sheet and works nothing out about those precincts.

In each state both documents come from one count. A comparison shows that the figures were read
correctly and that the two publications agree. It does not check the count, and it does not certify
a state. The certification register is unchanged.

On the same day, supporting documents for 23 states were filed in the evidence store: certification
notices, status pages, a few laws and county reports. Beside each file and its usual record there is a
note named `<file>.filing.json`. It says how the file was fetched, what status words it prints, and
what it does and does not show. The daily capture does not read these files. It takes a results file
only from the inbox or from a fetcher.

### Work of December 25: Idaho, Rhode Island and New Hampshire attested, Florida House 26 kept open

- **Idaho (3 seats).** The operator accepts the Secretary of State's release of November 24, 2026:
  "The Idaho Board of Canvassers officially certified the results of the November 3, 2026 General
  Election today"
  (<https://press.sos.idaho.gov/press-release/2026-results-certified-and-audit-report/>; a copy is in
  the evidence store). The release prints no vote totals. The certification rests on this release
  alone. The feed's own flag says little: it was already on in the capture of November 20, before the
  Board met, and has been off since December 4. The state's results page said "Official Results", but
  the saved copy was last edited on December 3, before the flag went off. The reason is not stated
  anywhere we found. The votes of all three
  contests are the same in every daily record from November 14 to December 25. They are listed in
  `data/reference/accepted_labels_2026.csv`, so a changed party total stops the state's capture.
- **Rhode Island (3 seats).** The operator accepts the minutes of the State Board of Elections of
  November 24, 2026: a 6 to 0 vote to certify the results of the general election, for state, federal and
  local contests (<https://opengov.sos.ri.gov/Common/DownloadMeetingFiles?FilePath=%5CMinutes%5C132%5C2026%5C573476.pdf>;
  a copy is in the evidence store). The minutes print no votes per candidate and the PDF is not signed; the
  open-meetings site lists them as approved. The 365,493 ballots they name equal the Board's own results
  export. The results on file carry the state's official flag and were last updated on the evening of that
  meeting.
- **New Hampshire (3 seats), accepted for now.** The Governor and Executive Council voted on December 2,
  2026 to accept and file the return of votes for US Senator and both US House districts: item 121, page 33
  of the minutes (<https://media.sos.nh.gov/govcouncil/2026/1202/GC-Minutes-120226.pdf>). The return itself,
  with a letter signed by the Secretary of State, prints the votes and declares the winners
  (<https://media.sos.nh.gov/govcouncil/2026/1202/121-GC-Agenda-120226.pdf>). Copies of the page and of the
  return are in the evidence store. Every candidate's votes equal the files on hand except one: the return
  gives Chris Pappas 356,426 votes for Senate, the state's workbook 356,425. The margin is over 87,000
  votes, and the operator called the one vote negligible. The ledger keeps the workbook's number, because the
  return has no votes by county. The operator will download the Senate file again; a new file is to be
  compared with both numbers before this entry is called final.
- **Georgia (15 seats), not accepted.** The only statement of certification found is a post of November 20
  on X by the Secretary of State's account
  (<https://x.com/GaSecofState/status/2123798710014660682>). The operator does not accept a post on social
  media as proof. Georgia stays uncertified until an official document is found; the state's own results page
  refuses the project's client.
- **Florida House 26.** The Democratic candidate contests the result in Leon County Circuit Court,
  saying that 2,553 votes were left out. The margin on file is 1,670 votes for the Republican candidate
  (114,581 to 112,911). On the operator's instruction the seat stays pending: it is in
  `data/reference/unresolved_seats_2026.csv`, so later captures give it no winner, and it is not
  scored even if Florida is attested. Until it is settled, no final House total can be stated. The
  source is a news report
  (<https://www.cbsnews.com/miami/news/democrat-nicole-locklin-files-lawsuit-contesting-floridas-district-26-results-claiming-2553-votes-were-left-out/>);
  the court's own file was not seen.

- **A line of the scorecards was untrue.** Pages up to December 25 say that Minnesota 1 is "no longer
  certified" and that an earlier day counted it. No day did: its state was certified while the seat
  was already open. The page now lists such seats as "not counted". The older pages stay as they are.
- **Reading the scorecard of December 26:** Idaho and South Dakota enter, and neither Senate contest had
  a Democrat. The Senate error over all seats therefore rises (in a trial, from 0.094 to 0.129 for the
  frozen final run at shrinkage 0.5), while the error over contests with both large parties stays at
  0.071. The forecast did not change.

### Operator confirmation of certification rows (2026-12-22)

Every row of `data/reference/certifications_2026.csv` was first written by an automated job.
On 2026-12-22, after a review of the preserved evidence behind the fifteen rows, the operator
confirmed twelve as the operator's own attestations: UT, NE, WA, CO, CA, WY, MN, ND, SC, NC, MD and HI (124 seats).
Minnesota House 1 stays unresolved in `data/reference/unresolved_seats_2026.csv`.

Massachusetts (10 seats), Virginia (12) and Vermont (1) were **not** confirmed. Their rows rest on a
publication policy or an "Official" label, not on a certification record. The operator's
instruction is to look for an official certification document for each, and to withdraw any row
that still lacks one on **2027-01-04**. Until then every scorecard counts these 23 seats, and any
figure quoted from a scorecard should say so.

Position on 2026-12-23:

- **Virginia.** The State Board of Elections certifies (Va. Code 24.2-679): its members sign a
  statement of the votes for each office. The signed statements were not found on the state pages
  checked, and the minutes of the December 7 meeting are not posted: the meeting record reads
  "Minutes document: agency has not posted". The meeting's agenda packet lists the U.S. Senate seat
  and all eleven U.S. House districts among the statements to be certified, but it was posted on
  December 6, before the meeting, and contains only a suggested motion. A Governor's proclamation says that the Board "met on December 7, 2026, and certified
  the results of the election". That proclamation concerns a constitutional amendment and names no
  federal contest. The Department's results page lists the election under "Official Results" and says
  that offices other than single-locality ones "become official after the State Board of Elections
  certifies the election". That is a label and a policy, and weaker than a certificate.
- **Massachusetts.** The Governor acts in the presence of at least five councillors (G.L. c. 54,
  s. 116). For Congress the instrument the statute names is a certificate of election issued by the
  Governor and countersigned by the state secretary, not before the fifteenth day after the
  election. No record was found that this has happened for 2026. The Governor's Council page answered
  HTTP 403; the Secretary's site had refused earlier and was not asked again. The results archive
  (`electionstats.state.ma.us`) carries the November 3 results, and the site's menu calls the whole
  archive "Certified Election Results". That is a general heading: the front page does not say who
  certified the November 3 results or when. The existing evidence is a rendering by a third-party tool and does not
  count.
- **Vermont.** The canvassing committee for state and national offices is the Secretary of State and the
  major-party chairs, or their designees. For Congress it signs a certificate of election, and it files
  a report of its findings, which the Secretary keeps as a permanent record (17 V.S.A. 2592). That report is linked from the state's
  results page as "2026 General Election Canvass Report". Its address refused the project's client in
  November, so its coverage of the U.S. House seat, its date and its signatures are unread.

### Scheduled run (from 2026-11-20)

`scripts/run_scheduled_capture.sh` is run once a day by a launchd agent on the operator's
Mac (`deploy/launchd/ca.savepointanalytics.elections-capture.plist`, installed under
`~/Library/LaunchAgents/`), at 22:05 by the Mac's clock, which is 05:05 UTC. It runs
`capture_daily.py` and then the interim scorecard for that UTC day, and logs to
`~/Library/Logs/elections-capture/capture_<UTC date>.log`.

- If the day's observation already exists it does nothing, so it coexists with a manual
  capture or the older heartbeat job: whoever runs first takes the day.
- It commits and pushes nothing. Review and commit `reports/captures/`,
  `reports/scorecards/` and any change to the two reference files above.
- It infers no new certification. New states need a sourced operator attestation,
  either `--certified STATE=URL` on a free day or a reviewed row with blank
  `first_captured_on` queued as described above. A later successful capture records
  the actual date; neither the review date nor an authority's earlier date is backdated.
- The Mac must be awake; a run missed while asleep fires at the next wake. Check the log
  after each morning. Remove with
  `launchctl bootout gui/$(id -u)/ca.savepointanalytics.elections-capture`.

## Interim Scorecards and the Results Page

```bash
python scripts/interim_scorecard.py --as-of 2026-11-20      # certified seats only
ep-export-dashboard results "data/raw/source=state_canvass/dataset=us_house_2026" --as-of 2026-11-20
```

- `interim_scorecard.py` scores all four frozen runs (seal, both refreshes, scenario) with
  the registered scorer on the as-of ledger. The seal is verified by digest and the other
  runs by the comparison set's checksums. Every assumption is reported; nothing is
  selected. Only **certified, resolved** seats count; chamber error and the failure
  condition stay `not_evaluable` until all 435 House seats are scoreable. Output goes to
  `reports/scorecards/scorecard_asof_<date>.{json,md}` and is never overwritten.
- **What was wrong or missing until December 24, 2026.** The scorecards before this date
  counted three uncontested House seats (Massachusetts 2, 5 and 7) as 100-0 in the share error and
  the interval coverage, which the registration forbids. On December 24 this moved the error by up
  to 0.0008 for the House and 0.0025 for the seats with their own history, and the coverage by up to
  0.003. The block "uncontested excluded" kept those seats and was wrong too. The other figures are right: a second
  grader, written separately, got the same numbers. They also lack figures that the registration
  and post 7 promise. Added after the election, from the words of those texts: the two seat-level
  comparators, the treatment of uncontested seats, the directional claim, the Senate seat error,
  the failure condition for the October runs, and Texas apart from the other redrawn seats for the
  sealed run too. The old scorecards stay as they are.
- **How the new scorer was checked.** On all 470 results, treated as certified for the test, 1,125
  figures were computed again from the second grader's own seat file, with no difference: winners,
  Brier score, share error and coverage, for the House, its three groups and the Senate, for three
  runs and five assumptions. The comparators, the directional claim, the seat errors and the failure
  condition are not among them; a hostile review recomputed a part of those by hand.
- **Rules settled after provisional scores were known**, so read them with care:
  - *Arizona 3*, whose only Republican was a write-in, keeps its share as a contested seat and is
    left out of the "both parties" figures. The second grader had written that rule down before it
    opened a 2026 result. But the project's own filter in `evaluation/chronological.py` reads votes
    alone and would keep the seat. Leaving it out lowers the model's error by 0.0003 to 0.0005; the
    page prints both once Arizona is certified.
  - *The "own 2024 share" comparator* leaves out 22 seats: 20 had no opponent in 2024 and 2 had no
    count. The registration says "each seat". Read to the letter, the comparator does worse, so the
    choice makes the test harder for the model. The page prints both.
- **One-party seats** are looked up one by one in `data/reference/uncontested_seats_2026.csv`:
  was anybody else printed on the ballot? The rule is the backtest's own flag (fewer than two
  candidates other than write-ins). An uncontested seat has a winner and no share: it counts
  in the House total and in the winner measures, never as 100-0. A contest with only one large
  party keeps its share, as in the backtest, and every share figure is also given without
  such seats. The page names a seat under "To review" when one large party has under 2% of the two-party
  vote and the seat is not on the list, or when the list says uncontested and both parties have
  votes: look at the state's file, correct the list, and run the scorecard again on the next day.
  *Florida 10* still needs better proof: its address is the state's candidate search form, and the
  stored copy names no district. The House cannot be complete without this seat.
- **Comparators** are in `reports/registered_comparators_2026-11-03/`, with checksums. They use
  no 2026 result. `scripts/build_registered_comparators.py` made them once and refuses to
  write unless it reproduces the frozen runs. It finds the panels of October by checksum, so it still works after the
  history has been built again, as long as a copy of the old
  tables is kept ([registry](dataset-registry.md)). The same folder holds the fitted coefficients
  with standard errors that post 7 promised. The 2024 shares are the corrected ones of
  December 23; four seats (Connecticut 1, 3 and 5, New York 5) differ from the file of October 29,
  by up to 0.019. This moves the error of the comparator by 0.0001 at most.
- **Maps.** No map changed after the seal in Alabama, Louisiana, Missouri or Tennessee, so no seat
  is void. `data/reference/house_maps_used_2026-11-03.csv` has one sourced line per state, and
  `house_maps_used_2026-11-03_evidence.csv` the documents behind it. The counties in each
  district's returns also match the Census file of the same plan in all four states. Several court
  papers are copies kept by case trackers, not files from a court's server. The scorecard reads
  the first file: a "yes" there voids that state's seats. A void seat would keep the House
  incomplete, and with it the chamber measures.
- **Runoffs.** Louisiana 5 and 6 are scored on the December runoff, once it is certified. The
  registration says "2026-11-03 certified returns"; post 7 says that runoffs are followed to
  their conclusion. The page names the seats that were scored this way.
- **The word "Interim"** leaves the title only when every House seat and every Senate seat is scored.
  The sealed run has 33 Senate races and the October runs 35 (Florida and Ohio were added).
- **Still open before a final grade:** all 435 House seats certified.
- A seat becomes certified in the ledger only through `capture_daily.py --certified
  STATE=<evidence URL>`. Dates to expect are in `data/reference/certification_calendar_2026.csv`.
- `ep-export-dashboard results` writes the vault's Results bundle: every observed seat
  with its status (certified or unofficial) beside the selected run. It displays; it
  does not score.

## Capture Log

The ledger lives in the git-ignored data lake; this log is its committed index.

| Observed (UTC) | States | Seats | Certified | Source evidence | Notes |
|---|---|---:|---:|---|---|
| 2026-11-03 to 2026-11-11 | none | 0 | 0 | none | **Gap.** The working checkout was on `post-poll-closing-updates`, cut from an unpulled pre-October `main`; the Nov 5 automation refused to capture without the evidence safeguards (`reports/results_capture_blocked_2026-11-05T192029Z.md`). Checkout restored to `origin/main` 2026-11-12. Certification first observed after this date cannot be backdated. |
| 2026-11-12 | MT, NC | 18 | 0 | `data/raw/source=state_canvass_evidence/state={MT,NC}/retrieved=20261112T06…/` | MT statewide export (labelled unofficial, 728/728 precincts); NC `results_pct_20261103.zip` (last-modified 2026-11-11 22:21 UTC, 100/100 counties, uncertified). Both parsers reproduce 2024 certified exactly. `winner_party` recorded for every row (MT Senate has an independent in second). |
| 2026-11-13 | MT, NC | 18 | 0 | `data/raw/source=state_canvass_evidence/state={MT,NC}/retrieved=20261113T2208…/` | Fresh official aggregate releases and NC unofficial-status page preserved with the module CLI; appended with matching source evidence. Historical parser replay and stored-byte validation passed. Counts revised in 14 NC and two MT contests versus the November 12 daily snapshot; no leading-party changes. Forty-eight states remain missing. See `reports/results_capture_2026-11-13T220413Z.md`. |
| 2026-11-14 | AL, AR, CA, CO, DE, GA, HI, ID, IN, LA, MD, MN, MT, NC, ND, NE, PA, SC, UT, VA, VT, WA, WV, WY | 209 | 0 | `data/raw/source=state_canvass_evidence/state=<ST>/retrieved=20261114T00…/`; index `reports/captures/capture_2026-11-14.json` | First `capture_daily.py` run (00:05 UTC), no failures. 18 states at `parser_tested_2024`, 6 (AL, CA, ID, ND, NE, WA) at the weaker `parser_cross_checked_2026`. Releases label themselves: 12 unofficial, 10 no statement, 2 official (VT, WY). No state marked certified: no operator attestation was given. LA CD5 and CD6 are first rounds. Interim scorecard `reports/scorecards/scorecard_asof_2026-11-14.md`: 0 scoreable seats. Re-verified by the November 15 scheduled run (schema, compiled hash and all 37 source receipts), which did not rewrite it. |
| 2026-11-15 | 24 states | 209 | 3 | 40 receipts in `snapshot=2026-11-15.manifest.json` | Fresh releases preserved and captured with the module CLI. VT House and WY House/Senate accepted as certified from preserved authority evidence, first observed November 15 UTC. Only those three resolved contests scored, across every frozen run/assumption. Twenty-six states remain missing; LA-05/06 first rounds unresolved. See `reports/results_capture_2026-11-15T015048Z.md` and `reports/captures/capture_2026-11-15.json`. |
| 2026-11-16 to 2026-11-19 | none | 0 | 0 | none | **Gap.** No observation was captured on these four UTC days; the scheduled job did not run after November 15. They cannot be backdated; a certification first seen on a later day is recorded on that day. |
| 2026-11-20 | 23 states (the November 14 list without PA) | 192 | 3 | index `reports/captures/capture_2026-11-20.json` | `capture_daily.py` at 19:46 UTC. Pennsylvania's Report Center returned HTTP 403 to the research client and was left out; its November 15 rows stand. VT House and WY House/Senate stay certified, carried forward from `data/reference/certifications_2026.csv`. Releases label themselves: 8 unofficial, 9 no statement, 6 official (AR, GA, ID, ND, VT, WY). No new state was marked certified: an official label is not an attestation. **Flawed rows:** LA-05 and LA-06 were recorded as zero-vote December 12 runoff templates instead of their November first rounds (fetcher fault, fixed the same day). Both seats were unresolved either way; the next capture restores the first-round tallies. |
| 2026-11-21 | 23 states, PA unavailable | 192 | 3 | index `reports/captures/capture_2026-11-21.json` | The launchd log records 05:05:02 UTC (22:05 Vancouver November 20). The saved snapshot, manifest and scorecard were verified by the later heartbeat. LA-05/06 are restored to positive November first-round tallies with `outcome_resolved=False`; November 20 remains unchanged. Pennsylvania still returned HTTP 403. Additional certification reviews were not in this earlier daily observation. |
| 2026-11-22 | 23 states, PA unavailable | 192 | 21 | 36 receipts in the daily manifest; index `reports/captures/capture_2026-11-22.json` | The validated launchd run started 05:05:05 UTC (22:05 Vancouver November 21). MN/ND/SC attestations were applied and first-capture dates filled with November 22. Minnesota House 1 is certified but unresolved and has no recorded winner, leaving **20 scoreable contests**. LA-05/06 remain unresolved November first rounds. Pennsylvania returned HTTP 403; the ledger retains its November 15 rows. |
| 2026-11-23 | 23 states, PA unavailable | 192 | 21 | 36 receipts in the daily manifest; index `reports/captures/capture_2026-11-23.json` | The validated launchd run started 05:05:03 UTC (22:05 Vancouver November 22). Twenty contests remain scoreable; MN House 1 and LA-05/06 remain unresolved. Certification dates and earlier observations were retained. Pennsylvania still returned HTTP 403. The later heartbeat preserved fresh evidence without overwriting the daily slot or scorecards. |
| 2026-11-24 | 23 states, PA unavailable | 192 | 21 | 36 receipts in the daily manifest; index `reports/captures/capture_2026-11-24.json` | The validated launchd run started 05:05:04 UTC (22:05 Vancouver November 23). Twenty contests remain scoreable; MN House 1 and LA-05/06 remain unresolved. Pennsylvania returned HTTP 403. The later NC/UT certification review is queued for the next successful daily capture, with first-capture dates blank; it does not change this observation or its scores. |
| 2026-11-25 | 23 states, PA unavailable overnight | 192 | 40 | 36 receipts in the daily manifest; index `reports/captures/capture_2026-11-25.json` | The validated launchd run started 05:05:01 UTC (22:05 Vancouver November 24). NC/UT were first observed certified on November 25, increasing the scoreable subset to **39**; MN House 1 and LA-05/06 remain unresolved. Florida was not yet in the inbox. PA returned HTTP 403 overnight but a fresh official export was preserved by the later intraday review. The occupied daily observation was not overwritten. |
| 2026-11-26 | 24 states, PA unavailable | 221 | 40 | 37 receipts in the daily manifest; index `reports/captures/capture_2026-11-26.json` | The validated launchd run started 05:05:05 UTC (22:05 Vancouver November 25). Florida's 29 contests were first captured, retaining their November 25 source date and uncertified status. The carried-forward ledger now covers 238 contests in 25 states, with **39 scoreable**. PA returned HTTP 403; its November 15 ledger values remain until a later capture. MN House 1 and LA-05/06 remain unresolved. |
| 2026-11-27 | 25 configured states | 238 | 40 | 38 receipts in the daily manifest; index `reports/captures/capture_2026-11-27.json` | The validated launchd run started 05:05:01 UTC (22:05 Vancouver November 26), with no configured-path failures. PA and FL used retained November 25 files, not fresh network downloads. The PA fallback replaced older ledger values in 14 contests without leading-party changes. **39 contests remain scoreable**; MN House 1 and LA-05/06 remain unresolved. Twenty-five states are still missing. |
| 2026-11-28 | 25 configured states | 238 | 40 | 38 receipts in the daily manifest; index `reports/captures/capture_2026-11-28.json` | The validated launchd run started 05:05:02 UTC (22:05 Vancouver November 27), with no configured-path failures. PA/FL retain their November 25 source dates. Eighteen uncertified CA contests have revised counts against November 27, without leading-party changes. **39 contests remain scoreable**; MN House 1 and LA-05/06 remain unresolved. MA files were staged only after this observation; 25 states remain missing from the production ledger. |
| 2026-11-29 | 26 configured states | 248 | 40 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-11-29.json` | The validated launchd run started 05:05:02 UTC (22:05 Vancouver November 28), with no configured-path failures. MA's ten contests were first included with their actual November 28 source dates; PA/FL retain November 25. **39 contests remain scoreable**. MA's later certification review is queued, not backdated into this observation. MN House 1 and LA-05/06 remain unresolved; 24 states are still missing. |
| 2026-11-30 | 25 states; NE timed out | 244 | 50 | 46 receipts in the daily manifest; index `reports/captures/capture_2026-11-30.json` | The validated launchd run started 05:05:04 UTC (22:05 Vancouver November 29), with exit status 1 for Nebraska's timeout. Its four November 29 observations carry forward, so the ledger still covers 248 contests in 26 states. MA's ten contests were first observed certified November 30, raising the scoreable subset to **49: 44 House and five Senate**. MA/PA/FL retain their actual source dates. MN House 1 and LA-05/06 remain unresolved; 24 states are still missing. |
| 2026-12-01 | 26 configured states | 248 | 50 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-01.json` | The validated launchd run started 05:05:02 UTC (22:05 Vancouver November 30), with no configured-path failures. Nebraska is included again. **49 contests remain scoreable: 44 House and five Senate**. MA/PA/FL retain their actual source retrieval dates; MA's first observed certification remains November 30. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. |
| 2026-12-02 | 26 configured states | 248 | 50 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-02.json` | The validated launchd run started 05:05:05 UTC (22:05 Vancouver December 1), with no configured-path failures. **49 contests remain scoreable: 44 House and five Senate**. NE's publisher label changed to official, but its later reviewed certification is queued for a subsequent successful observation, not backdated into this snapshot. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. |
| 2026-12-03 | 26 configured states | 248 | 54 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-03.json` | The validated launchd run started 05:05:00 UTC (22:05 Vancouver December 2), with no configured-path failures. NE's four contests were first observed certified December 3, increasing the scoreable subset to **53: 47 House and six Senate**. The earlier December 2 observation remains at 49 scoreable. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. |
| 2026-12-04 | 26 configured states | 248 | 54 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-04.json` | The validated launchd run started 05:05:02 UTC (22:05 Vancouver December 3), with no configured-path failures. **53 contests remain scoreable: 47 House and six Senate**. The later WA certification review is queued for a subsequent successful observation, not backdated into this snapshot. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. |
| 2026-12-05 | 26 configured states | 248 | 64 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-05.json` | The validated launchd run started 05:05:00 UTC (22:05 Vancouver December 4), with no configured-path failures. WA's reviewed attestation was applied, first observed certified December 5. **63 contests are scoreable: 57 House and six Senate**; December 4 remains at 53. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. Illinois's later 18-contest review is outside this occupied observation. |
| 2026-12-06 | 26 configured states | 248 | 64 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-06.json` | The validated launchd run started 05:05:07 UTC (22:05 Vancouver December 5), with no configured-path failures. **63 contests remain scoreable: 57 House and six Senate**. WA's first observed certification remains December 5. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. No new certification or final recount resolution was verified by the later review. |
| 2026-12-07 | 26 configured states | 248 | 64 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-07.json` | The validated launchd run started 05:05:04 UTC (22:05 Vancouver December 6), with no configured-path failures. **63 contests remain scoreable: 57 House and six Senate**. Earlier certification dates and scores are unchanged. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. The later MN recount-detail requests returned access challenges, so prior progress was not presented as a fresh result. |
| 2026-12-08 | 26 configured states | 248 | 64 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-08.json` | The validated launchd run started 05:05:01 UTC (22:05 Vancouver December 7), with no configured-path failures. **63 contests remain scoreable: 57 House and six Senate**. The later reviewed VA attestation is queued for its next successful daily observation and does not change this snapshot or its scores. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. |
| 2026-12-09 | 26 configured states | 248 | 76 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-09.json` | The validated launchd run started 05:05:04 UTC (22:05 Vancouver December 8), with no configured-path failures. VA's twelve reviewed contests were first observed certified December 9, raising the scoreable subset to **75: 68 House and seven Senate**. December 8 remains at 63. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. Later intraday revisions and source-access failures did not overwrite this observation. |
| 2026-12-10 | 26 configured states | 248 | 76 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-10.json` | The validated launchd run started 05:05:04 UTC (22:05 Vancouver December 9), with no configured-path failures. **75 contests remain scoreable: 68 House and seven Senate**. MN House 1 carries the previously reviewed aggregate revision but remains unresolved, as do LA-05/06. The later Maryland certification review is queued for its next successful daily observation and does not change this snapshot or its scores. Twenty-four states remain missing. |
| 2026-12-11 | 26 configured states | 248 | 84 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-11.json` | The validated launchd run started 05:05:02 UTC (22:05 Vancouver December 10), with no configured-path failures. Maryland's eight reviewed House contests were first observed certified December 11, raising the scoreable subset to **83: 76 House and seven Senate**. December 10 remains at 75. MN House 1 and LA-05/06 remain unresolved; 24 states remain missing. Later Minnesota certificate metadata did not overwrite this occupied observation. |
| 2026-12-12 | 26 configured states | 248 | 84 | 48 receipts in the daily manifest; index `reports/captures/capture_2026-12-12.json` | The validated launchd run started 05:05:05 UTC (22:05 Vancouver December 11), with no configured-path failures. **83 contests remain scoreable: 76 House and seven Senate**. LA-05/06 retain positive unresolved November first-round totals; empty December runoff templates were excluded. MN House 1 remains unresolved and 24 states remain missing. Later pre-close reviews did not overwrite this observation or its scores. |
| 2026-12-13 | 26 configured states | 248 | 84 | 50 receipts in the daily manifest; index `reports/captures/capture_2026-12-13.json` | The validated launchd run started 05:05:03 UTC (22:05 Vancouver December 12), with no configured-path failures. Positive **unofficial December 12 runoff returns for LA-05/06** replaced only those seats' current first-round rows. Their November observations remain unchanged. Neither runoff is certified or scored, so **83 contests remain scoreable: 76 House and seven Senate**. MN House 1 remains unresolved; 24 states remain missing. |
| 2026-12-14 | 26 configured states | 248 | 84 | 50 receipts in the daily manifest; index `reports/captures/capture_2026-12-14.json` | The validated launchd run started 05:05:02 UTC (22:05 Vancouver December 13), with no configured-path failures. **83 contests remain scoreable: 76 House and seven Senate**. LA-05/06 retain the same unofficial runoff counts and remain unscored. MN House 1 remains unresolved; 24 states remain missing. No earlier snapshot or score was overwritten. |
| 2026-12-15 | 26 configured states | 248 | 84 | 50 receipts in the daily manifest; index `reports/captures/capture_2026-12-15.json` | The validated launchd run started 05:05:03 UTC (22:05 Vancouver December 14), with no configured-path failures. **83 contests remain scoreable: 76 House and seven Senate**. The later Colorado certification review and Louisiana House 6 revision are separate intraday evidence; neither overwrote this occupied UTC observation or its scores. Colorado's nine-contest attestation remains pending its next successful daily capture. MN House 1 remains unresolved; 24 states remain missing. |
| 2026-12-16 | 26 configured states | 248 | 93 | 50 receipts in the daily manifest; index `reports/captures/capture_2026-12-16.json` | The validated launchd run started 05:05:02 UTC (22:05 Vancouver December 15), with no configured-path failures. Colorado's nine reviewed contests were first observed certified December 16, raising the scoreable subset to **92: 84 House and eight Senate**. December 15 remains at 83. Later CA/HI attestations queue 54 House contests for a subsequent successful capture and do not change this observation. LA-05/06 remain unofficial/unscored; MN House 1 remains unresolved; 24 states remain missing. |

One observation per UTC day: a capture early in a UTC day takes that day's slot, so
add states to the same compiled snapshot before capturing, never in a second run.

The November 15 acquisition reused the reviewed capture implementation at commit
`5845f08680f410fc48cfcea1adb91e517cac641e` from the separate `-capture-run` worktree,
read-only; preservation and the production append ran through the main checkout's
module CLI. Its catalog distinguishes historical parser tests from weaker 2026
summary cross-checks. The main checkout's catalog/code were not silently replaced
or promoted. The capture JSON records the implementation and source catalog used.
Integrating that broader implementation into the main automation checkout remains
operator-reviewed work; no branch switch or merge is implied by this capture.

That integration was done on 2026-11-16: the 24-state capture code, its catalog and the
scheduled run's November 12 to 15 reports are now in this checkout, so later captures
run `scripts/capture_daily.py` here and no longer need the `-capture-run` worktree.

The later November 15 UTC heartbeat preserved a further 40 intraday source receipts
for the same 24 states, including refreshed VT/WY certification context. Today's
compiled observation and scores were not overwritten: no new certification,
leading-party, coverage or Louisiana resolution change was verified. Four
uncertified IN/MD contests had revised counts. See
`reports/captures/intraday_2026-11-15T220056Z.json` and
`reports/results_intraday_2026-11-15T220056Z.md`; these are not a second daily capture.

**November 20 intraday review (trigger 19:39:52 UTC).** A separate capture completed
during the review and took today's slot. Its snapshot, manifest and scorecard were
verified and left unchanged. A further **57 source receipts** were preserved with the
module CLI, including authority certification statements, publisher flags and two
empty future runoff templates. The full evidence index and missing-state checks are
in `reports/captures/intraday_2026-11-20T193952Z.json`.

The review verified new certification evidence for **SC, MN and ND**, but these
certifications are **not yet recorded in a daily snapshot**. Recheck and include them
on the next actual UTC observation day; never backdate their ledger certification to
this evidence review or the authority's earlier board date. Minnesota's authority
explicitly reports a requested recount in **U.S. House District 1**, starting November
30, with the board reconvening December 8 if necessary. Compile that seat with
`outcome_resolved=False` while the recount remains pending. A blanket Minnesota
`--certified` invocation without that per-seat flag would incorrectly make it
scoreable. SC's authority also describes its recount returns as official; ND's
announced legislative District 41 recount concerns a state office, not its federal
at-large House seat. AR/GA/ID/LA publisher official flags were preserved separately
and were not treated as additional certification attestations.

**Two Louisiana rows in the already-saved November 20 snapshot require a later dated
correction.** The earlier capture replaced LA-05/06 November counts with zero-filled
December 12 templates. Those zeros are not observed runoff results. Both seats remain
uncertified and unscoreable, so the three scored contests are unaffected. The fetcher
now skips future elections; replay against today's preserved responses restores seven
November contests, with LA-05/06 still unresolved first rounds. Two regression cases
verify that future templates do not erase those counts and that actual runoff-day
returns can subsequently replace them. Preserve the flawed daily observation as
history and restore the verified November rows in the next dated capture.

Pennsylvania's aggregate export returned HTTP 403, leaving 17 November 15 contests
stale; the ledger still covers 209 contests in 24 states, with **26 states missing**.
Reachable landing pages for missing states were not promoted to validated feeds.
Today's existing four-run scorecard still scores only VT House and WY House/Senate
under all five assumptions; its primary scores were independently reproduced from
`data/gold/actual_2026_certified_asof_2026-11-20.csv`. Chamber evaluation remains
incomplete. Only the September registration is sealed: other scorecard runtime
digest checks do not create historical seals; their original files were verified
against the frozen comparison manifest. Ninety-two focused tests passed before the
guard change, 32 capture/extraction tests passed with it, and the two final regression
cases and changed-file lint/format checks passed. Sealed/frozen files and previous
observations remain unchanged. AGENTS.md and PROJECT_CONTEXT.md remain absent.

This heartbeat arrived at **12:39 Vancouver**, not the intended 22:00. Scheduler
execution remains unverified and the manual fallback remains necessary. No schedule
change, new certification append, overwrite, merge, commit or unattended complete
capture is claimed by this intraday review.

**November 21 review (trigger 21:56:56 UTC).** The overnight launchd log, saved daily
snapshot, all matching source receipts and existing scorecard were validated. This
verifies a partial unattended capture at 05:05 UTC, distinct from the heartbeat,
which again arrived early at 14:56 Vancouver. The new November 21 observation restores
LA-05/06 to their actual November tallies without rewriting November 20. Both seats
remain unresolved first rounds; the December templates were not fetched.

The later heartbeat preserved 46 fresh receipts for 23 states and certification
context. Pennsylvania still returned HTTP 403; 26 states remain absent from the
ledger, and its 17 Pennsylvania contests remain stale from November 15. See
`reports/captures/intraday_2026-11-21T215656Z.json` for the full evidence index.
Minnesota's supplementary recount page serves a CAPTCHA rather than usable content;
its readable certification announcement still explicitly confirms the requested
U.S. House District 1 recount. No access challenge was bypassed.

After rechecking and preserving authority evidence, **MN, ND and SC attestations are
now queued** in `data/reference/certifications_2026.csv`, with `first_captured_on`
blank. Their first capture dates will be filled only when a later daily observation
actually succeeds. Minnesota House District 1 is listed in
`data/reference/unresolved_seats_2026.csv`, so the next capture excludes it from
scoring and clears its winner while retaining its counts. No new certification was
inserted into today's occupied slot. Tests cover pending reviews, dry runs, failed
states, the first successful observation and preservation of an earlier capture date.
A pre-existing test that coupled live retrieval dates to fixed November 20 dates was
also corrected to use consistent fixture dates.

Today's certified-only actual table was built and its three-seat primary scores
reproduced the existing scorecard under every assumption. Four frozen runs still
score three contests each; chamber evaluation remains incomplete. The September
registration, forecast files, prior observations, today's scorecards and unrelated
edits were preserved. No schedule change, branch switch, merge, commit or push was
made during this review. Continue rechecking the queued certifications and recount
status; remove or revise an attestation if authority evidence changes before capture.

**November 22 review (trigger 22:04:40 UTC).** The overnight saved snapshot, its 36 raw
receipts, certification dates, recount exclusion and scorecards were validated. The
certified subset increased from three to **20 scoreable contests: 17 House and three
Senate**, across MN, ND, SC, VT and WY. Minnesota House 1 is excluded while its recount
is pending. MN/ND/SC first appear as eligible on November 22; replaying November 21
still yields only three scoreable contests. VT/WY retain their November 15 dates.

The certified-only actual table is
`data/gold/actual_2026_certified_asof_2026-11-22.csv`. Independently scoring it reproduces
all four saved frozen-run scorecards under all five assumptions. The registered
chamber failure condition remains `not_evaluable_incomplete_chamber`, with a null
trigger; this subset is not a complete chamber evaluation. Only the September run
has a historical seal; the other runs retain the frozen-file integrity guarantees
described above.

A further 46 receipts were preserved through the module CLI for fresh aggregate and
authority-status evidence. See `reports/captures/intraday_2026-11-22T220440Z.json`.
The occupied daily observation and existing scorecards were not overwritten. Minnesota's
supplementary recount page remains behind a CAPTCHA; its readable certification
announcement still explicitly confirms the pending congressional recount. The updated
Florida Election Watch catalog landing and Pennsylvania's aggregate download both
returned HTTP 403. Florida remains unvalidated and uncaptured; no substitute was used.
The ledger still covers 209 contests in 24 states, with 26 states missing and 17 PA
contests stale from November 15. Sealed forecasts, frozen inputs, prior observations
and existing unrelated edits were preserved.

The heartbeat arrived at **15:04 Vancouver**, distinct from the verified launchd run
at 22:05 local. Keep the manual fallback; neither schedule was changed. Continue
authority checks, certification/revocation review, the Minnesota recount and Louisiana
runoffs through final resolution or January 4, 2027.

**November 23 review (trigger 22:01:55 UTC).** The saved daily observation and its 36
raw receipts were validated. The 20-contest certified-only actual table again
reproduces all four frozen-run scorecards under all five assumptions; replaying
November 21 still yields three scoreable contests. First-observed certification
dates remain November 22 for MN/ND/SC and November 15 for VT/WY. No new certification,
resolution or leading-party change was verified in the captured states.

Forty-nine further raw receipts were preserved with the module CLI, including Utah
authority context. Retrieved Utah results/history/news pages did not establish a
2026 state certification; its scheduled deadline was not treated as evidence that
certification occurred. No Utah attestation was entered. Primary landings for all
26 missing states were checked again: reachable pages remain unvalidated, and access
errors are reported explicitly. Pennsylvania remains unavailable and its 17 contests
remain stale from November 15. The supplementary MN recount page still serves a
CAPTCHA; the primary authority announcement remains readable and confirms the
pending congressional recount. See `reports/captures/intraday_2026-11-23T220155Z.json`.
The heartbeat again arrived around 15:01 Vancouver, distinct from the verified 22:05
local launchd run; the manual fallback remains in place. No existing snapshots,
scorecards, attestations, forecasts or unrelated edits were overwritten.

**November 24 review (trigger 21:55:39 UTC).** The occupied daily observation,
compiled hash and all 36 raw receipts were validated. The certified-only table
`data/gold/actual_2026_certified_asof_2026-11-24.csv` contains 20 contests (17 House,
three Senate) and reproduces all four frozen-run scorecards under all five assumptions.
November 21 still replays to three scoreable contests; November 22 onward to 20.
Chamber evaluation and the registered failure condition remain unevaluable.

Two newly verified certifications are queued in `certifications_2026.csv`, with
`first_captured_on` blank until each state's next successful capture:

- **NC:** The November 24 State Board announcement certifies every federal contest.
  Its two exceptions concern state House 62 and District Attorney 21, not U.S. House
  contests. The certified 18-page contest abstract reconciles exactly with the separately
  published 195-page county abstract for all 15 federal contests. The current precinct
  ZIP differs in nine of those contests, so it must not be relabelled certified. The
  collector now selects the reviewed contest PDF from its actual publication date
  onward and fails if that file is unavailable; it never substitutes the old ZIP.
  Source selection does not itself attest certification. The old ZIP parser and all
  prior observations remain intact. The active PDF path is recorded at the weaker
  `parser_cross_checked_2026` level: its 15-race cross-check is in
  `reports/extraction_cross_check_2026-11-24/NC.json`. The retained ZIP parser's
  historical test does not establish a historical test of this new PDF format.
- **UT:** The signed November 23 statewide canvass establishes certification of its
  multi-county races. Its numerical House 2–4 tables match the official JSON export
  exactly. The appendix explicitly lists single-county House 1 as county-certified,
  with Ben McAdams elected; it supplies no numerical tally for that contest. House 1
  counts continue to come from the tested official JSON parser, not the appendix.

A cached rehearsal of these sources captured all 19 contests as certified and resolved
in a temporary ledger, leaving both queued dates blank. No additional production
observation was created and no existing scores changed. The active catalog now has
17 states/116 contests at the historical-test level and seven states/93 contests at
the current-cycle cross-check level; this change reflects NC's new source format.
The source/capture/scoring checks passed (103 focused tests), with the existing
Hawaii fixture warning; the new NC checks, lint and formatting also passed after
moving its retrieval timestamp to HTTP-response completion.

See `reports/captures/intraday_2026-11-24T215539Z.json` for the 63 further raw receipts,
scope, checksums and remaining gaps. All 26 missing-state primary landings were checked
again: 16 were unreadable; the other ten remain landings without validated aggregate
capture. Pennsylvania's 17 contests remain stale from November 15; 26 states remain
missing. The ND certification announcement returned HTTP 403 today:
that access failure is not a revocation, and the earlier preserved attestation remains.
The MN supplementary recount page still serves a CAPTCHA; its primary announcement
continues to confirm the pending House 1 recount. The heartbeat arrived at **14:55
Vancouver**, distinct from the verified 22:05 local launchd run. Keep the manual
fallback and continue certification, recount, revocation and December runoff review.
The sealed forecast, registration, frozen comparisons, parameters, past snapshots,
scorecards and unrelated working-tree edits were preserved.

**November 25 review (trigger 22:03:53 UTC).** The saved daily snapshot, its 36 raw
receipts and the launchd log were validated. The certified-only actual table is
`data/gold/actual_2026_certified_asof_2026-11-25.csv`: **39 contests, 35 House and four
Senate**, in MN, NC, ND, SC, UT, VT and WY. It reproduces all four frozen-run scorecards
under all five assumptions. NC/UT first-observed certification dates are November 25,
not their authority dates; November 24 still replays to 20 eligible contests and
November 21 to three. Chamber evaluation and the failure trigger remain unevaluable.

The later review preserved 64 additional raw receipts, with actual retrieval dates,
URLs and SHA-256, using `preserve-source`. The evidence index is
`reports/captures/intraday_2026-11-25T220353Z.json`. This is an intraday review, not a
second daily observation:

- **PA recovered:** its official aggregate export downloaded successfully, and all 17
  House contests passed the existing extraction/coverage checks. Fourteen have revised
  counts compared with the stale November 15 ledger rows, without a leading-party
  change. These fresh releases await the next successful daily capture; today's ledger
  still carries November 15 PA values.
- **FL is ready for its first daily inclusion:** the operator's manual download retains
  its actual November 25 06:56:49 UTC file-modification timestamp and unknown publisher
  status. Its 28 contested federal races plus FL-10 from the reviewed unopposed register
  pass coverage checks, but remain uncertified. The generic candidate-search landing
  was preserved; it alone is not a new district-specific verification of the existing
  FL-10 attestation. A zero-vote unopposed row denotes absence from the ballot, not a
  reported vote total. Florida is absent from today's earlier production observation.
- **NY remains outside the ledger:** the new county reader retrieved all 26 House
  contests, with county and party-line totals internally reconciled. The source says
  unofficial and explicitly warns that unscanned emergency ballots from Westchester
  are missing. Preserve that warning even where reporting districts show 100%. The
  raw House report and search form were preserved; no certified status or tested daily
  ledger integration was inferred from that successful retrieval.
- **AK official releases are now preserved:** the authority identifies the election as
  certified, and the official summary and final House ranked-choice PDFs were reviewed
  visually. The summary CSV omits write-ins, so it is not a complete substitute for the
  summary PDF. The summary is first-choice data; the House RCV final is a different
  round. A two-contest manual compilation with matching source evidence is staged at
  `data/bronze/results_review_2026-11-25/AK_verified_for_future_capture.csv`. It is not
  a daily observation and has not been scored or added to the automatic collector.
  Preserve the party identities, include the Senate write-ins and exclude the House
  final's blank/exhausted/overvote components from continuing-candidate totals. (Added
  December 23: that file holds the House contest as `rcv_final`, marked certified. It must
  not be captured: every later scorecard would be refused until a first-choice row
  replaced it.) Add a
  tested collection path or combine the reviewed rows manually into the next single
  daily observation; do not backdate first-observed certification. No ballot-level CVR
  was downloaded.

The first intraday extraction covers 218 contests in 22 states, including the manual
Florida file and recovered PA. CO, SC and WV source-version requests returned HTTP 202,
so no fresh counts from those paths were substituted; their saved daily observations
remain valid historical evidence. The ND certification announcement was readable again,
with no federal revocation verified. MN's supplementary recount page still serves a
CAPTCHA, while its primary announcement continues to confirm the requested House 1
recount. The production ledger still has 209 contests in 24 states and **26 missing
states**. All 26 primary landings were checked; reachable pages remain unvalidated
unless the separate extraction review above says otherwise. Ninety-seven focused
capture, extraction, NY-reader and scoring tests passed, with the existing Hawaii
fixture warning. The sealed forecast, registration, comparison files, collector code,
reference attestations, all prior observations and scorecards were preserved.

This heartbeat arrived at **15:03 Vancouver**, distinct from the verified 22:05 local
launchd partial capture. Keep the manual fallback. Next priorities are actual daily
inclusion of the recovered/manual releases, validated AK/NY ledger integration, the
remaining missing states, and continued certification, revocation, recount and December
runoff review through final resolution or January 4, 2027.

**November 26 review (trigger 22:00:37 UTC).** The saved snapshot, its 37 matching raw
receipts and launchd log were validated. Florida is now in the daily ledger: 28
contested federal races plus FL-10 from the existing unopposed register. Its true
November 25 retrieval date, unknown publisher status and uncertified flag are retained.
The ledger covers **238 contests in 25 states**, with **25 states still missing**.
The certified-only actual table `data/gold/actual_2026_certified_asof_2026-11-26.csv`
again reproduces all four frozen-run scorecards under all five assumptions: 39
scoreable contests (35 House and four Senate). Earlier as-of replays, certification
dates, recount/runoff exclusions and the unevaluable chamber condition are unchanged.

The intraday review rechecked 221 contests in 24 states, including the retained Florida
file. There were no count or leading-party changes against today's daily observation.
CO, SC and WV downloads recovered from yesterday's discovery failures; PA again returned
HTTP 403. Yesterday's verified PA export has now been staged in the manual inbox with
its original retrieval timestamp and existing raw receipt. A cached PA/FL rehearsal
validated 46 contests in a temporary ledger, without writing another production
observation or changing attestations. This queues the PA refresh for a later successful
daily capture; it does not update today's occupied slot. Follow the inbox instructions
above to avoid treating the retained file as a new daily download.

Washington's feed is now labelled official, but no new state certification was verified.
The preserved November 4 authority announcement distinguishes county certification
from state/federal certification and schedules the latter for December 3; the feed
flag alone was not promoted to certification. Minnesota's primary certification
announcement still confirms its pending House 1 recount. Both supplementary recount
URLs served CAPTCHA pages, which were classified unreadable rather than successful
content. AK official pages and PDFs returned HTTP 405, and NY's county reader stopped
at HTTP 403. Their previously preserved November 25 evidence/staging remains intact;
neither state was added to this daily ledger or scored. All 25 missing-state primary
landings were checked: ten were reachable but unvalidated, and 15 were unreadable.

See `reports/captures/intraday_2026-11-26T220037Z.json` for 61 newly preserved source
receipts and two verified reused receipts (FL and the queued PA fallback), source
timestamps, access errors and remaining work. No collector code, source catalog,
forecast, parameters, reference attestation, prior snapshot or existing scorecard was
changed. This heartbeat arrived at **15:00 Vancouver**, distinct from the verified
22:05 local launchd partial capture. Retain the manual fallback and continue through
certifications, revocations, the Minnesota recount and December runoffs, with the
January 4, 2027 stop/extension rule unchanged.

**November 27 review (trigger 22:03:51 UTC).** Today's saved 238-contest observation,
38 raw receipts, launchd log and scorecards were validated. All 25 configured states
were included, with 23 network-sourced states and retained PA/FL releases. Both retained
files keep their actual November 25 retrieval timestamps. The PA fallback was applied
for the first time: 14 contests have revised counts against the November 26 ledger,
without a leading-party change. It remains uncertified. A separate live PA attempt
still returned HTTP 403; a successful inbox capture does not establish live access.

The certified-only table `data/gold/actual_2026_certified_asof_2026-11-27.csv` again
reproduces every assumption of all four frozen-run scorecards: **39 scoreable contests,
35 House and four Senate**. Historical as-of replays, certification dates and the
MN House 1 / LA-05/06 exclusions remain unchanged. No chamber verdict is evaluable.
The occupied daily observation and scorecards were not overwritten.

The intraday review checked the same 238 contests, preserving later count revisions
in 17 uncertified California districts without leading-party changes. Those later
releases are evidence only until a later daily observation; they did not enter today's
scores. All 25 missing-state primary landings were checked: ten were reachable but
unvalidated, and 15 were unreadable. NY's county reader recovered and internally
reconciled all 26 House contests, but the page is still unofficial, last updated
November 25, and explicitly warns of missing Westchester emergency ballots. It remains
outside the daily ledger. AK's official pages/PDFs returned HTTP 405; its previously
reviewed staging has not been added to the daily collector. Both MN supplementary
recount URLs remain behind CAPTCHA pages, while its primary announcement still
confirms the requested congressional recount starting November 30.

The Idaho catalog primary link was corrected from the obsolete elections-division URL
to the verified authority page `https://voteidaho.gov/election-results/`. The current
general-election audit was preserved and reviewed; no separate state certification
attestation was verified from it. Primary-audit reports, calendar deadlines and an
official feed label were not substituted for state certification. Idaho's extraction
trust and certification status were not promoted. Eight source-catalog tests passed.

See `reports/captures/intraday_2026-11-27T220351Z.json` for 65 new raw receipts, two
verified reused receipts, the separate PA live-access check and remaining work. The
sealed registration, frozen forecast inputs/parameters, collector code, attestations,
manual inbox files, past observations, existing scorecards and earlier working-tree
edits were preserved. The heartbeat arrived at **15:03 Vancouver**, separate from the
verified 22:05 local launchd partial capture. Keep the manual fallback and continue
through certifications, revocations, recounts and December runoffs, stopping at final
resolution or January 4, 2027 and requesting any needed extension.

**November 28 review (trigger 21:57:35 UTC).** The saved daily snapshot, 38 matching raw
receipts and launchd log were validated. The production ledger still has 238 contests
in 25 states, with 39 certified and resolved contests (35 House, four Senate). Its
certified-only table `data/gold/actual_2026_certified_asof_2026-11-28.csv` reproduces
all four frozen-run scorecards under all five assumptions. Historical as-of replays,
first-observed certification dates and recount/runoff exclusions are unchanged. The
18 CA count revisions in today's snapshot remain uncertified and have no leading-party
changes. The later intraday check found no further count or leading-party changes in
the same configured set. Existing observations and scores were not overwritten.

Massachusetts's official archive now provides all ten 2026 federal general-election
exports. Each was checked against the official HTML party totals and winner identity;
municipality sums, blanks/write-ins and the frozen ten-race universe were verified.
Historical raw hashes and the existing ten-race 2024 parser replay also passed. The
ten CSVs were preserved with actual November 28 retrieval timestamps, URLs and SHA-256,
then staged with sidecars in the supported manual inbox. A cached rehearsal of MA, PA
and FL validated 56 contests in a temporary ledger with no certification promotions or
production write. MA is **queued for its first actual daily inclusion**, not captured
or scored today. The current production ledger therefore still has 25 missing states.

The live PA export still returned HTTP 403, independently of its retained inbox copy.
NY's reader again internally reconciled 26 House contests, but its page remains
unofficial, last updated November 25, and warns of missing Westchester emergency
ballots. It remains outside the ledger. AK's official detail page returned HTTP 405.
MN's primary announcement still confirms the pending House 1 recount; supplementary
pages serving CAPTCHA are treated as unreadable, not as successful evidence. Official
feed labels and planned certification dates were not promoted to attestations. All
25 missing-state primary landings were checked, with reachable-but-unvalidated pages
and errors distinguished in the audit.

See `reports/captures/intraday_2026-11-28T215735Z.json` and the linked MA source review
for 85 newly preserved raw receipts, two verified reused receipts, checksums, capture
readiness and remaining work. No collector code, catalog, attestation, sealed forecast,
parameters, earlier raw source compilation, past observation or existing scorecard was
changed. Existing PA/FL inbox files and earlier working-tree edits were preserved.
This heartbeat arrived at **14:57 Vancouver**, separate from the verified 22:05 local
launchd partial capture. Retain the manual fallback and continue through certification,
revocation, the Minnesota recount and December runoffs, with the January 4, 2027
stop/extension rule unchanged.

**November 29 review (trigger 21:58:20 UTC).** The saved snapshot, all 48 matching raw
receipts and launchd log were validated. Massachusetts's ten contests were captured for
the first time, increasing coverage to **248 contests in 26 states**, with **24 states
still missing**. MA source retrievals remain November 28; PA/FL remain November 25.
The certified-only table `data/gold/actual_2026_certified_asof_2026-11-29.csv` reproduces
all four frozen-run scorecards under all five assumptions: **39 scoreable contests,
35 House and four Senate**. Historical as-of replays, certification dates and the
MN House 1 / LA-05/06 exclusions are unchanged; chamber evaluation remains unevaluable.

MA certification is now queued for the next successful daily capture, with
`first_captured_on` blank. This operator attestation uses the Elections Division's
explicit policy that results are published after certification and its specific link
to the November 3, 2026 results. The linked raw index was fetched and cross-checked
against all ten retained federal contests, including winner identities and party totals.
This is a disclosed inference from the publisher's policy and current-election link,
not an assertion of a legal certification date. The authority's exact web-tool rendering
and retrieval time were archived with a checksum; it is explicitly **not raw HTTP HTML**.
Direct authority downloads returned HTTP 403, and the web tool describes its authority
page as crawled five days earlier. Raw vote CSVs and the linked aggregate index remain
separately preserved. See `reports/captures/MA_certification_review_2026-11-29.json`.

A cached MA/PA/FL rehearsal validated 56 contests, including ten MA contests with the
queued attestation, entirely outside production. It left the first-capture date blank
and did not overwrite today's occupied snapshot or scores. Nineteen capture tests
passed. No MA certification was inserted retrospectively into the November 29 daily
observation; its 39-contest scoreable subset is unchanged.

The initial intraday extraction preserved later revisions in three uncertified Maryland
House contests (4, 5 and 8), without leading-party changes. NY's 26-contest reader again
passed internal checks but remains unofficial and warns of missing Westchester ballots;
it is not a daily ledger path. The live PA export still returned HTTP 403 and AK's detail
page HTTP 405. MN's primary announcement continues to confirm the requested House 1
recount starting November 30; CAPTCHA responses on supplementary pages are not treated
as recount content. Continue checking actual recount progress and resolution, not merely
the calendar. All 24 missing-state primary landings were checked; reachable-but-untested
pages and access failures remain explicit.

The full evidence index is `reports/captures/intraday_2026-11-29T215820Z.json`: 64 new raw
HTTP-source receipts, one separately labelled rendered-authority-context receipt, and
12 reused raw receipts with their original retrieval dates. Only the documented MA
pending attestation and runbook were changed; sealed forecasts, parameters, source
compilations, collector code, catalog, inbox files, prior observations, existing scores
and earlier working-tree edits were preserved. This heartbeat arrived at **14:58
Vancouver**, separate from the verified 22:05 local launchd partial capture. Keep the
manual fallback and continue through certification, revocation, recounts and December
runoffs, with the January 4, 2027 stop/extension rule unchanged.

**November 30 review (trigger 22:05:05 UTC).** The saved 244-contest snapshot, all 46
matching raw receipts, capture log and existing scorecards were validated. Nebraska's
overnight fetch timed out, so its four November 29 observations carry forward; the
as-of ledger covers 248 contests in 26 states. The later Nebraska retry succeeded and
its counts match the retained ledger. Its fresh release is preserved as intraday
evidence without overwriting today's occupied daily slot.

MA's reviewed certification was applied by the successful daily observation, with
`first_captured_on=2026-11-30`. Its ten contests join the scoreable subset, now **49
contests: 44 House and five Senate**. The current official results index again matches
all ten retained November 28 CSV totals and winner identities. The November 29 policy
evidence remains the disclosed publisher-policy inference described above, not a legal
certification date; direct authority HTML remains HTTP 403. The certified-only table
`data/gold/actual_2026_certified_asof_2026-11-30.csv` independently reproduces all four
frozen-run scorecards under every assumption. Earlier as-of dates still produce three,
20 and 39 eligible contests as previously recorded. Chamber evaluation remains
`not_evaluable_incomplete_chamber`, with a null failure trigger.

Minnesota now publishes actual partial House 1 recount progress through its official
results site's recount page. The preserved November 30 release reports 13 of 750
precincts recounted and explicitly labels the results incomplete and unofficial. These
partial recount totals are separate evidence, not replacements for full-district
general-election counts. MN House 1 remains unresolved, with no winner and no scoreable
certification date. Supplementary SOS recount information pages still return CAPTCHA
content; that does not prevent the separate results-site release from being readable.
LA-05/06 remain unresolved November first rounds pending December 12 runoffs.

The intraday review verified 248 contests in 26 states, including 23 network-sourced
states and retained MA/PA/FL files. It preserved later revisions in 18 uncertified CA
House contests and IN House 9, without leading-party changes. The live PA export still
returns HTTP 403 independently of its retained November 25 inbox file. NY's reader
again internally reconciles 26 House contests and 809 rows, but the publisher still
labels the report unofficial, last updated November 25, and warns of missing
Westchester emergency ballots. It remains outside the daily ledger. AK's official
detail page returns HTTP 405; its previously reviewed staging remains outside capture.
All 24 missing-state primary landings were checked; reachable pages remain unvalidated.
No additional certification, revocation or final recount resolution was verified.

See `reports/captures/intraday_2026-11-30T220505Z.json` for source receipts, source dates,
access failures, recount progress, score reproduction and remaining work. The sealed
forecast, frozen inputs/parameters, source compilations, prior observations, existing
scorecards, collector code and earlier unrelated edits were preserved. This heartbeat
arrived at **15:05 Vancouver**, separate from the validated 22:05 local launchd partial
capture, which had the Nebraska failure. Keep the manual fallback and continue source,
certification/revocation, recount and runoff checks through final resolution or January
4, 2027, requesting an extension if still unresolved at that stop date.

**December 1 review (trigger 22:03:51 UTC).** The saved 248-contest snapshot, all 48
matching raw receipts, launchd log and scorecards were validated. All 26 configured
states were included, including Nebraska after yesterday's timeout. This is partial
national coverage, not complete capture. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-01.csv` reproduces all four frozen-run
scorecards under all five assumptions: 49 eligible contests, 44 House and five Senate.
The earlier as-of counts, certification dates and unresolved-seat exclusions remain
unchanged. Chamber evaluation remains unevaluable, with a null failure trigger.

Minnesota's preserved official House 1 recount release now reports **170 of 750
precincts recounted**, up from 13 yesterday. The publisher still labels the counts
incomplete and unofficial. Partial recount totals remain separate evidence and do not
replace full-district general-election totals or resolve the seat. The supplementary
`www.sos.mn.gov` recount information page was readable today; the non-www information
page and primary certification announcement served CAPTCHA content. Those access
failures are not revocations. The results-site recount release remains readable.
LA-05/06 remain unresolved November first rounds pending the December 12 runoffs.

**Georgia write-in review required.** The authority's current results landing links a
document described as November 3, 2026 certified write-in votes. Its web-tool text
preview instead says November 5, 2026 and shows qualified write-in tallies for the
Senate and House 10, 11, 13 and 14; the current aggregate feed records zero other votes
in those five contests. This is a possible omission requiring reconciliation, not a
verified correction. Both the landing and raw PDF download returned HTTP 403 to the
research client. The exact web-tool preview was preserved with a checksum and is
explicitly labelled **not raw PDF**, with no completed visual inspection. Do not add
these preview counts, attest the full state or treat a write-in-only document as a
complete statewide certification. Obtain the original document and authority
clarification or a corrected November 3 release, then reconcile it to the current
aggregate feed. The audit includes the exact URL and requested filename; do not put
an unparsed supplementary PDF in the manual inbox, which would override live fetching.

The later intraday review verified the same 248 configured contests and preserved
further count revisions in ten uncertified CA House contests, without leading-party
changes. MA's current index still matches all ten retained November 28 exports and
winner identities. PA's separate live fetch and NY's county reader both returned
HTTP 403; older preserved releases are retained with their true dates and status.
AK's official detail page returned HTTP 405. MO's readable authority page still links
unofficial November results and no 2026 general-election canvass PDF; WI's primary
landing remains HTTP 403. The linked MS general-results page exposes no aggregate
download in the received HTML. All 24 missing-state primary landings were checked;
reachable landings remain unvalidated. No additional certification, revocation or
final recount resolution was verified.

See `reports/captures/intraday_2026-12-01T220351Z.json` for evidence representations,
source receipts, access failures, the Georgia verification blocker and remaining work.
The sealed forecast, frozen inputs/parameters, collector code, attestations, inbox
files, prior observations, existing scorecards and earlier unrelated edits were
preserved. This heartbeat arrived at **15:03 Vancouver**, separate from the validated
22:05 local launchd partial capture. Keep the manual fallback and continue certification,
revocation, recount and runoff checks through final resolution or January 4, 2027,
requesting any necessary extension at that stop date.

**December 2 review (trigger 22:00:36 UTC).** The saved 248-contest snapshot, all 48
matching raw receipts, launchd log and scorecards were validated. The certified-only
table `data/gold/actual_2026_certified_asof_2026-12-02.csv` reproduces all four frozen
runs under all five assumptions: **49 eligible contests, 44 House and five Senate**.
Earlier as-of dates, certification episodes and recount/runoff exclusions remain
unchanged. Chamber evaluation remains unevaluable, with a null failure trigger.

**NE certification is queued.** Nebraska's newly official publisher label prompted a
separate certification review. The raw 88-page general-election canvass book was
downloaded and preserved, including its explicit November 30 certification statement
on page 88, four visible board signatures and state seal. The three House totals and
Senate total, party identities and explicitly marked winners exactly match the
separately retrieved official CSV reports. The Senate's combined other-party votes
exceed the Republican total, but no individual other candidate exceeds Pete Ricketts;
retain the explicitly sourced Republican winner when interpreting combined
other-party vote totals. This review does not upgrade the existing parser trust.

The pending attestation in `certifications_2026.csv` has `first_captured_on` blank.
It applies only after a later successful daily capture, with that observation's date;
neither the authority's November 30 date nor this review is backdated into December 2.
A four-contest capture rehearsal in a temporary ledger and a cached dry run of the
queued attestation passed. The dry run left the production cache's dates unchanged.
See `reports/captures/NE_certification_review_2026-12-02.json`. The source catalog's
obsolete NE results landing returned 404 and was corrected to the verified authority
elections page, with the separately preserved results portal as fallback. Existing
ID edits and all extraction statuses were retained. All 27 source-catalog and daily
capture tests passed.

MN House 1 remains unresolved. Its current direct recount page and publicly linked
aggregate-download landing returned CAPTCHA content; these responses were preserved
as access failures. The official web-tool rendering reports **475 of 750 precincts
recounted**, versus yesterday's readable raw release at 170. The exact rendering,
actual retrieval time and checksum were preserved and explicitly labelled **not raw
HTTP HTML**. It remains incomplete and unofficial; no partial recount totals replace
the full-district general-election counts or enter scoring. Supplementary `www` SOS
information and the recount index remain readable. LA-05/06 remain unresolved November
first rounds pending the December 12 runoffs.

The Georgia raw write-in PDF and authority landing still return HTTP 403. The web
preview still shows the November 5 date mismatch. Its prior December 1 preview
receipt retains its actual date and remains an unverified source for a possible
five-contest write-in omission; no counts or state certification were promoted.
The same original PDF and authority date clarification/corrected release remain
needed, as recorded in the December 1 audit. The later intraday review preserved
further revisions in three uncertified CA House contests (5, 19 and 24), without
leading-party changes. MA's current index still matches all ten retained exports.

PA's separate live fetch remains HTTP 403; its inbox retains the actual November 25
source date. NY's reader recovered and internally reconciled 26 House contests and
809 rows, but remains unofficial, last updated November 25, with the same missing
Westchester ballot warning and no daily integration. AK's official detail page is
HTTP 405. All 24 missing-state primary landings were checked; readable landings
remain unvalidated. MO's separate authority page timed out and WI's primary landing
remains blocked. The linked MS page still exposes no aggregate download. No other
certification, revocation or final recount resolution was verified.

See `reports/captures/intraday_2026-12-02T220036Z.json` for full evidence representations,
source receipts, blocked/untested states and remaining work. Only the NE pending
attestation, NE catalog links and this runbook were edited during the review; sealed
forecasts, parameters, source compilations, collector code, inbox files, prior
observations, existing scores and earlier unrelated edits were preserved. This
heartbeat arrived at **15:00 Vancouver**, separate from the validated 22:05 local
launchd partial capture. Keep the manual fallback and continue through certification,
revocation, recount and runoff resolution or January 4, 2027, requesting any needed
extension at that stop date.

**December 3 review (trigger 22:00:51 UTC).** The saved 248-contest snapshot, all 48
matching raw receipts, launchd log and scorecards were validated. NE's four reviewed
contests were first captured certified on December 3, increasing the eligible subset
to **53 contests: 47 House and six Senate**. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-03.csv` reproduces all four frozen runs
under all five assumptions. December 2 still replays to 49, and earlier certification
dates remain unchanged. NE's raw certification PDF hash matches the reviewed original;
its authority's November 30 date is not the ledger date. Chamber evaluation remains
unevaluable, with a null failure trigger.

**Washington certification proof is verified, with an automatic-feed status conflict.**
The authority-linked eight-page official canvass was preserved with actual retrieval
time, URL and SHA-256. Page 1 explicitly certifies congressional returns; page 8 is
signed and sealed December 3. All ten House totals, including write-ins, and candidate
identities on page 2 match the independently downloaded XLSX. A ten-contest capture
rehearsal from the signed PDF source passed in a temporary ledger. The verified
PDF-sourced compilation is staged at
`data/bronze/results_review_2026-12-03/WA_verified_from_signed_canvass_for_future_capture.csv`,
with matching source evidence and manifest. It is not a production observation and
has not entered scoring.

The earlier daily WA export was labelled official, but the intraday exporter and a
later separately preserved API response say unofficial (`isOfficialResults=False`).
The numerical totals still match the signed certificate. Do not queue an automatic
attestation against that currently unofficial feed or silently override the guard.
Reconcile the publisher status or combine the separately reviewed signed-PDF-source
rows into a later single daily capture. No legal revocation was inferred from the
conflicting API flag. See `reports/captures/WA_certification_review_2026-12-03.json`.

**Maryland changed its live result titles to official.** The authority also links a
December 3 state-certification meeting, video and public Box materials. The public
download permission and file index were checked, and the 183-page aggregate results
packet was preserved through its public download link. Its actual title is Maryland
Unofficial Results and its run date December 1, as confirmed by text extraction and
visual review. That earlier meeting packet is not a signed certification of the later
official live results. The agenda/meeting listing and new official label alone were
not treated as completed certification. No MD attestation was added; obtain readable
confirmation of the actual action and reconcile any remaining exceptions first.

MN House 1's direct results page is readable again. The preserved raw release reports
**736 of 750 precincts recounted**, last updated December 3 at 3:49 p.m.; an earlier
web rendering showed 701 at 3:47 p.m. The newer raw release is used for progress, not
the cached earlier rendering. It remains explicitly incomplete and unofficial. No
partial recount votes replace full-district counts or resolve the seat. Supplementary
`www` information and the recount index are readable; the non-www information and
primary certification pages still serve CAPTCHA content. These access failures are
not revocations. LA-05/06 remain unresolved first rounds pending December 12 runoffs.

The intraday review preserved a later uncertified CA House 2 count revision without a
leading-party change. MA's current index still matches all ten retained November 28
exports and winner identities. The live PA export and NY reader both return HTTP 403;
retained releases keep their original dates and status. AK's detail page is HTTP 405,
MO's separate authority page timed out, and WI's primary landing remains blocked. The
Georgia raw write-in PDF and authority landing remain HTTP 403; the earlier preview's
date mismatch and possible five-contest omission remain unverified, with no counts
promoted. All 24 missing-state primary landings were checked; reachable landings are
not validated feeds. No other certification, revocation or final recount resolution
was verified.

See `reports/captures/intraday_2026-12-03T220051Z.json` for source receipts, current
publisher-status conflicts, evidence representations and remaining work. Only this
runbook was edited during the review; no collector, parser, catalog or attestation
change was made. New dated raw evidence, reviews and WA staging preserve the sealed
forecast, parameters, previous source compilations, observations, scores and earlier
working-tree edits. This heartbeat arrived at **15:00 Vancouver**, separate from the
validated 22:05 local launchd partial capture. Keep the manual fallback and continue
through certification, revocation, recount and runoff resolution or January 4, 2027,
requesting any needed extension at that stop date.

**December 4 review (trigger 22:03:36 UTC).** The saved 248-contest snapshot, all 48
matching raw receipts, launchd log and scorecards were validated. The certified-only
table `data/gold/actual_2026_certified_asof_2026-12-04.csv` reproduces all four frozen
runs under all five assumptions: **53 eligible contests, 47 House and six Senate**.
Earlier as-of counts and first-observed certification dates remain unchanged. MN
House 1 and LA-05/06 remain excluded; chamber evaluation remains unevaluable with a
null failure trigger. The later configured-state extraction found no count or
leading-party changes against today's saved observation.

**Washington's status conflict is resolved and its certification is queued.** Both
the current aggregate export and the separately preserved API now state official
results (`isOfficialResults=True`). The current signed certification PDF hash is
identical to the eight-page document visually reviewed December 3. All ten current
House totals, including write-ins, and winner parties match that signed certificate.
The reviewed operator attestation is now in `certifications_2026.csv`, with
`first_captured_on` blank until a later successful daily capture records its actual
observation date. Neither the authority's December 3 date nor this review is backdated
into the ledger. Today's occupied snapshot and scores still exclude WA.

A ten-contest capture rehearsal and a cached dry run of the queued attestation
passed entirely outside production. The dry run left the new date blank and all
earlier dates unchanged. All 19 daily-capture tests passed. See
`reports/captures/WA_certification_review_2026-12-04.json`. The previous December 3
review and PDF-sourced staging remain unchanged as historical evidence; no parser,
collector, source catalog or forecast changes were needed.

MN House 1's readable raw recount release now reports **750 of 750 precincts**, last
updated December 4 at 2:55 p.m. The publisher still explicitly labels the recount
incomplete and unofficial, and challenged ballots may still be adjusted. Full
precinct reporting is not final certification or an outcome-resolution attestation.
Retain `outcome_resolved=False`, no recorded winner and no scoreable certification
date. Recount totals remain separate evidence and do not replace the full-district
general-election counts. Continue checking for the final board action rather than
assuming the December 8 scheduled meeting has occurred. LA-05/06 remain unresolved
November first rounds pending December 12 runoffs.

Maryland's live federal titles remain official, but no new readable confirmation of
the completed state-certification action was found. Its public December 3 meeting
folder has the same four file IDs, names, content-update timestamps and version
counts as yesterday; no new completed-action record was exposed. The earlier
December 1 unofficial aggregate packet remains separately preserved with its true
retrieval date. The press-room and meeting pages did not establish a new general
election certification. MD remains unscored and without a certification attestation.

MA's current index still matches all ten retained exports and winner identities.
PA's separate live export remains HTTP 403. NY's county reader recovered and passed
its internal 26-contest/809-row checks, but still says unofficial, last updated
November 25, and warns of missing Westchester emergency ballots; it remains outside
the daily ledger. AK's detail page is HTTP 405, MO's separate authority page timed
out, and WI's primary landing remains blocked. GA's raw write-in PDF and authority
landing remain HTTP 403, so the earlier date mismatch and possible five-contest
omission remain unverified, with no preview counts promoted. All 24 missing-state
primary landings were checked; readable landings are not validated feeds. No other
certification, revocation or final recount resolution was verified.

See `reports/captures/intraday_2026-12-04T220336Z.json` for source receipts, access
failures, the WA pending attestation and remaining work. Only the WA pending
attestation and this runbook were edited during the review. Sealed forecasts,
parameters, source compilations, code, catalog, inbox files, earlier snapshots,
existing scorecards and unrelated edits were preserved. This heartbeat arrived at
**15:03 Vancouver**, separate from the validated 22:05 local launchd partial capture.
Keep the manual fallback and continue certification, revocation, recount and runoff
checks through final resolution or January 4, 2027, requesting any needed extension
at that stop date.

**December 5 review (trigger 22:02:19 UTC).** The saved 248-contest snapshot,
all 48 matching raw receipts, successful launchd log and scorecards were validated.
WA's pending attestation was applied by this successful daily capture, recording
**December 5 as its first observed certification date**. All ten current WA House
totals, write-ins and winner parties match the previously reviewed signed canvass;
the separately retrieved current API remains official and the certificate's bytes
are unchanged. The authority's December 3 date and the December 4 review were not
backdated. The attestation cache already contained December 5 when this heartbeat
started and was not edited during this review.

The certified-only table `data/gold/actual_2026_certified_asof_2026-12-05.csv`
reproduces all four frozen runs under all five assumptions: **63 eligible contests,
57 House and six Senate**. There are 64 certified rows, with MN House 1 excluded
because its outcome remains unresolved. Historical as-of replay still yields 53
eligible contests for December 4. Chamber evaluation remains unevaluable and its
failure trigger null. The later configured-state extraction found no general-release
count or leading-party changes against today's saved observation. No second daily
capture or scorecard overwrite was attempted.

**Illinois now publishes federal aggregate returns.** Today's preserved HTML
selects the 2026 general election and contains all 17 House districts and the Senate
contest. All 50 candidate vote rows and party sums reconcile to their printed
contest footers. The authority's public download page, after selecting 2026, exposes
an `Official Canvass` PDF; its cover, Senate summary and all House pages were visually
reviewed. All 50 candidate names, party labels and vote totals match the HTML,
including minor parties and blank-party write-ins. This corrects the older November
13 availability table for Illinois; that dated table remains a historical record.

See `reports/captures/IL_source_review_2026-12-05.json` and the review-only files in
`data/bronze/results_review_2026-12-05/`. The PDF's publication does not supply a
verified legal certification date or a separately verified completed proclamation
action. No certification or outcome-resolution attestation was added. The catalog
remains `manual_review_pending`, and no historically tested parser or production
collector was added. Review certification evidence and the extraction path before
future combined daily integration. Illinois remains among the 24 missing production
states; its reviewed counts do not enlarge today's coverage or scoring denominator.

MN House 1 still reports **750 of 750 precincts**, explicitly incomplete and
unofficial. Today's raw release displays December 4 at 4:53 p.m.; both major-candidate
totals are unchanged from yesterday's review, while `All Other Ballots` is 3,067,
one lower. These are separate recount evidence, not replacement general-election
totals or final board action. Keep the outcome unresolved, winner blank and no
scoreable certification date. The December 8 board meeting remains a scheduled
checkpoint; LA-05/06 remain unresolved November first rounds pending December 12
runoff releases and final certification.

Maryland's live federal titles remain official, but no readable completed
state-certification action was verified. Its public meeting folder still has the
same four file IDs, names and version metadata as December 4. The earlier unofficial
aggregate packet keeps its actual December 3 retrieval date and was not downloaded
again. No MD attestation was added. MA's current index still matches all ten retained
exports and winner identities; its CSVs retain November 28, and PA/FL retain
November 25. PA's separate live export is still HTTP 403.

NY's reader passes its internal 26-contest/809-row checks but remains unofficial,
last updated November 25, with missing Westchester emergency ballots disclosed; it
is outside the daily ledger. AK's detail page is HTTP 405; MO's separate authority
page timed out. GA's authority landing and original write-in PDF remain HTTP 403,
so the earlier date mismatch and possible five-contest omission remain unverified.
No preview counts were promoted. All 24 missing-state primary landings were checked;
reachability alone does not validate an aggregate feed. No other certification,
revocation or final recount resolution was verified.

See `reports/captures/intraday_2026-12-05T220219Z.json` for receipts, source failures,
replay validation and remaining work. Only this runbook was edited among existing
baseline files during the heartbeat. The sealed forecasts, registration files,
parameters, previous source compilations, code, catalog, cache, inbox files, earlier
observations, existing scorecards and unrelated edits were preserved. This heartbeat
arrived at **15:02 Vancouver**, separate from the validated 22:05 local launchd
partial capture. The intended 22:00 heartbeat timing remains discrepant; retain the
manual fallback. Continue certification, revocation, recount and runoff checks until
final resolution or January 4, 2027; request an extension if still unresolved then.

**December 6 review (trigger 21:57:04 UTC).** The saved 248-contest snapshot,
its compiled SHA-256, all 48 matching raw-source receipts, successful launchd log and
scorecards validate. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-06.csv` reproduces all four frozen runs
under all five assumptions: **63 eligible contests, 57 House and six Senate**.
Historical as-of replay retains 53 eligible contests for December 4 and 63 for
December 5. WA's first observed certification remains December 5. Chamber evaluation
remains unevaluable, with a null failure trigger. The later configured-state review
found no general-release vote-count or leading-party changes; today's occupied
observation and scorecards were not overwritten.

MN House 1's raw recount release remains at **750 of 750 precincts**, explicitly
incomplete and unofficial, last updated December 4 at 4:53 p.m. Both major-candidate
totals and the 3,067 `All Other Ballots` are unchanged from yesterday's review.
The count does not establish final board certification or resolution of challenges.
The board's December 8 meeting remains a future checkpoint; a supplementary news
page returned an access challenge even though the aggregate recount release is
readable. Keep the outcome unresolved and winner blank. LA-05/06 remain unresolved
November first rounds pending December 12 runoff returns and final certification.

Maryland's live federal titles remain official, but no readable completed
state-certification action was verified. Its public meeting folder still has the
same four file IDs, names, content-update timestamps and version counts as December
5. The press-room's current releases do not establish November general-election
certification; its July primary certification is a separate election. The earlier
unofficial packet retains its actual December 3 retrieval date. No MD attestation
was added.

Illinois's current 18 federal web tables still contain the same 50 candidate, party
and vote totals reviewed December 5, and every candidate sum reconciles to its
printed contest footer. The newly preserved canvass PDF has exactly the same bytes
as the version visually reviewed yesterday. The board's December 4 agenda describes
a planned proclamation; no completed-action evidence was verified. Illinois remains
outside the production ledger, without a certification attestation or historically
validated parser. Its earlier review and source compilations were preserved.

MA's current index bytes differ from yesterday, but a new table-level check confirms
all ten federal party totals and winner identities still match the retained November
28 exports. PA/FL retain their true November 25 source dates; PA's separate live
export remains HTTP 403. NY's reader still passes its internal 26-contest/809-row
checks while reporting unofficial, incomplete November 25 data. AK's detail page is
HTTP 405, MO's separate authority page timed out, and GA's original write-in PDF and
authority landing remain HTTP 403. No GA preview counts or disputed source dates
were promoted. All 24 missing-state primary landings were checked; readable landings
remain distinct from validated feeds. No other certification, revocation or final
recount resolution was verified.

See `reports/captures/intraday_2026-12-06T215704Z.json` for preserved receipts,
unreadable sources, replay validation, all missing states and remaining work. The app
update interrupted the audit write-up after acquisition; the saved evidence was
recovered and the audit finalized without repeating the daily capture. Only this
runbook was edited among existing baseline files. The sealed forecasts,
registrations, parameters, prior source compilations, code, catalog, certification
cache, inbox files, earlier observations, existing scores and unrelated edits remain
unchanged. This heartbeat arrived at **14:57 Vancouver**, separate from the validated
22:05 local launchd partial capture. Keep the manual fallback because intended 22:00
heartbeat execution remains discrepant. Continue through final certification,
revocation, recount and runoff resolution or January 4, 2027; request any extension
needed at that stop date.

**December 7 review (trigger 22:00:23 UTC).** The saved 248-contest snapshot,
all 48 matching raw-source receipts, compiled hash, successful launchd log and
scorecards validate. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-07.csv` reproduces all four frozen runs
under all five assumptions: **63 eligible contests, 57 House and six Senate**.
Earlier as-of results and first-observed certification dates remain unchanged.
Chamber evaluation remains unevaluable with a null failure trigger. The later
configured-state extraction found no general-release count or leading-party changes;
today's occupied observation and scores were not overwritten.

MN House 1's current recount-detail request and one ordinary HTTP retry both returned
access challenges. Those responses were preserved as access-failure evidence, not
aggregate returns; no challenge was bypassed. The last readable raw recount evidence
is still the December 6 retrieval displaying December 4 at 4:53 p.m., with 750 of
750 precincts, explicit incomplete/unofficial status and 3,067 `All Other Ballots`.
Its source timestamp was retained and no claim of unchanged fresh recount counts was
made. The readable official recount-information page now explicitly confirms the
scheduled December 8 board review of challenged ballots and canvass. That future
meeting is not completed certification. Keep MN House 1 unresolved and its winner
blank; LA-05/06 remain unresolved November first rounds pending December 12 runoffs
and final certification.

Maryland's live federal titles remain official, while its public meeting folder
retains the same four file IDs, names and version metadata as December 6. The current
press-room and meeting pages do not establish a new completed November general
certification. No MD attestation was added. Illinois's current 18 federal tables and
all 50 candidate/party/vote rows still match the prior reviewed compilation and
printed contest footers. Its newly retrieved canvass bytes match the December 5
visual review; no completed proclamation action or historically validated parser was
verified. Its earlier review remains unchanged and outside production coverage.

Missouri's supplementary authority landing is readable again and labels its November
3 link `View Official Results`, but that link still leads to the primary portal,
which returned HTTP 403. The recovered landing is not a validated aggregate feed or
a certification attestation. MO remains missing from the ledger. MA's new index
check reconciles all ten federal party totals and winner identities to the retained
November 28 files. PA/FL retain their November 25 source dates; PA's separate live
export and GA's original write-in PDF remain HTTP 403. No GA preview count or source
date ambiguity was promoted. NY's internal 26-contest/809-row checks still pass on
unofficial, incomplete November 25 data, outside the ledger. AK's detail page remains
HTTP 405. All 24 missing-state primary landings were checked; readable landings do
not establish validated feeds. No new certification, revocation or final recount
resolution was verified.

See `reports/captures/intraday_2026-12-07T220023Z.json` for raw receipts, unreadable
and unvalidated source lists, replay verification and remaining work. Only this
runbook was edited among existing baseline files; sealed forecasts, registration
files, parameters, prior source compilations, code, catalog, certification cache,
inbox files, earlier snapshots, existing scores and unrelated edits were preserved.
The heartbeat arrived at **15:00 Vancouver**, separate from the validated 22:05 local
launchd partial capture. The timing discrepancy is unchanged; retain manual fallback.
Routine notification is suppressed because the monitored outcomes remain pending
with no new user action required. Continue through final certification, revocation,
recounts and runoffs or January 4, 2027, requesting an extension if unresolved then.

**December 8 review (trigger 22:04:09 UTC).** The saved 248-contest snapshot,
compiled hash, all 48 matching raw-source receipts, successful launchd log and
scorecards validate. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-08.csv` reproduces all four frozen runs
under all five assumptions: **63 eligible contests, 57 House and six Senate**.
Earlier as-of results and first-observed certification dates remain unchanged.
Chamber evaluation remains unevaluable with a null failure trigger. The later
configured-state extraction found no general-release count or leading-party changes.
Today's occupied observation and existing scorecards were not overwritten.

**Virginia's reviewed certification attestation is queued.** ELECT's current
authority home expressly identifies the November 3, 2026 general results as official.
Its published media policy states that official results are available after
certification, and its separately preserved current API has `isOfficialResults=True`.
These primary-authority statements support a **disclosed publication-policy
inference**, consistent with the earlier MA review. No legal certification date is
asserted, and no separate signed board certificate or completed-action minutes were
found. The policy, current home, API metadata, API ballot-item results and current
precinct aggregate CSV are preserved with their actual retrieval timestamps.

All **12 federal contests, 11 House and one Senate**, reconcile between the API and
the existing historically tested CSV parser. All 50 candidate totals match, including
write-ins read from the CSV's designated `WriteInVote` field. Each winner identity
and party matches an explicit official API `isWinner` flag. Senate and House round
identity remains ordinary general, with resolved outcomes. A twelve-contest module
CLI capture with matching source evidence and certified-only actual build passed in
an isolated temporary directory. No parser, collector or source catalog changed.

The pending VA row in `certifications_2026.csv` has `first_captured_on` blank. A dry
run using only the preserved VA release applied the queued attestation to all twelve
contests, with no failures, and left the cache bytes and blank date unchanged. Only
its next successful production daily capture may fill that date. The current
December 8 denominator stays at 63; no authority publication date or review date is
backdated. See `reports/captures/VA_certification_review_2026-12-08.json` for the
inference, source receipts, candidate reconciliation and both rehearsals.

MN House 1's raw recount detail is readable again. Its newly retrieved release still
explicitly says incomplete and unofficial, displays December 4 at 4:53 p.m., and
reports 750 of 750 precincts with the same candidate totals and 3,067 `All Other
Ballots` as the last verified December 6 response. December 7's blocked requests
remain access-failure evidence. The current information page still describes the
December 8 board review as scheduled; a completed final certification was not
verified. Direct newsroom and canvassing-board requests returned access challenges;
the web-rendered board page describes the earlier November 19 action. Keep MN House
1 unresolved and its winner blank. Recount `All Other Ballots` remain separate from
general-election vote totals. LA-05/06 remain unresolved first rounds pending
December 12 runoff returns and final certification.

MD's public meeting folder retains the same four files and version metadata as
December 7; no completed general-certification action was verified. IL's 18 federal
tables and all 50 candidate totals still match the prior reviewed compilation and
contest footers; its canvass bytes are unchanged from the December 5 visual review.
Both states retain their prior unscored status. MA's current index still reconciles
all ten federal party totals and winner identities to its retained November 28 CSVs.
PA/FL retain November 25 source dates; PA's separate live export and GA's original
write-in PDF remain HTTP 403. No GA preview counts were promoted. NY's reader still
passes its internal 26-contest/809-row checks on unofficial, incomplete November 25
data outside the ledger. AK's detail page is HTTP 405 and MO's supplementary authority
page timed out. All 24 missing-state primary landings were checked; reachable
landings remain distinct from validated aggregate feeds.

See `reports/captures/intraday_2026-12-08T220409Z.json` for current raw receipts,
access failures, all missing states and remaining work. The VA pending attestation
and this runbook are the only existing baseline files edited during this review.
Sealed forecasts, registrations, parameters, prior source compilations, code,
catalog, inbox files, earlier observations, existing scores and unrelated edits were
preserved. The heartbeat arrived at **15:04 Vancouver**, separate from the validated
22:05 local launchd partial capture. Keep manual fallback because the intended 22:00
heartbeat timing remains discrepant. Continue certification, revocation, recount
and runoff checks until final resolution or January 4, 2027; request any extension
needed at that stop date.

**December 9 review (trigger 21:57:25 UTC).** The saved 248-contest snapshot,
compiled hash, all 48 matching raw-source receipts, successful launchd log and
scorecards validate. VA's reviewed attestation was applied by this successful daily
capture, filling **December 9 as its first observed certification date**. The
certified-only table `data/gold/actual_2026_certified_asof_2026-12-09.csv` reproduces
all four frozen runs under all five assumptions: **75 eligible contests, 68 House
and seven Senate**. December 8 still replays to 63 eligible contests. Earlier
certification dates and scores remain unchanged; chamber evaluation remains
unevaluable with a null failure trigger.

VA's current CSV bytes match the source reviewed December 8. All 50 candidate names
and totals and all twelve explicit API winner identities were rechecked against the
fresh public API. The authority home, publication policy and official-status API
remain consistent with the disclosed publication-after-certification inference in
`reports/captures/VA_certification_review_2026-12-08.json`. That earlier review was
preserved as historical evidence. No legal certification date was inferred, and its
publication/review dates were not backdated. The attestation cache already contained
December 9 when this heartbeat began and was not edited during the review.

**A later MN House 1 general aggregate revision was preserved separately.** The
official statewide House file now reports 163,154 Democratic votes and 162,837
Republican votes, increases of 89 and 96 against today's saved early observation.
Its other-candidate votes remain 391. These are verified general-election file
counts, distinct from the recount's 3,067 `All Other Ballots`. The revised counts
match the last verified recount's two major-candidate totals but do not establish
completed certification or resolved ballot challenges. MN House 1 stays unresolved,
with no recorded winner or scoreable certification date. Today's production
observation and all scores retain their original values; the next daily capture may
observe the revised general totals under the existing as-of rules.

The current raw recount-detail request returned an access challenge, so the earlier
December 8 raw response keeps its true retrieval date. Direct newsroom and board
pages also returned challenges. The web-rendered board page still identifies the
earlier November 19 certificate. Its linked public document record is dated November
19, although its status-change field shows December 9; a metadata change alone does
not establish the recount's final certification. Public election-document searches
for November 1 through December 9 found that single `Canvass` record and no record
with `Recount` in its name. Those are bounded metadata searches, not proof that no
other filing exists. No final recount certification or revocation was verified, and
the unresolved-seat register was retained. LA-05/06 remain unresolved November
first rounds pending December 12 runoff returns and final certification.

**MD's index and certification-page requests returned HTTP 403.** The standard
intraday path initially reviewed 25 states and 240 contests. A subsequent ordinary
request to the known official federal-results release URL succeeded; its existing
tested parser recovered all eight House contests. The catalog's bare-host authority
landing is also readable. No challenge was solved or bypassed. The combined review
therefore covers all 248 configured contests across 26 states, while the failed
index/authority requests remain explicitly recorded. This recovery changes no
collector, parser, catalog or manual inbox. MD's public meeting folder retains the
same four files and version metadata as December 8, and no certification attestation
was added.

The combined intraday compilation and manifest are preserved as review-only files
under `data/bronze/results_review_2026-12-09/`, with matching source receipts. This is
separate from the already occupied daily observation. The one MN count revision had
no recorded winner change. IL's eighteen federal tables and fifty candidate totals
still reconcile to the prior review; it remains outside the ledger without completed
certification evidence or a historically validated extraction path. MA's current
index still matches all ten retained November 28 exports and winner identities.
PA/FL retain November 25 source dates, and PA's separate live export remains HTTP
403. GA's original write-in PDF remains HTTP 403, with no preview counts promoted.
NY's reader passes its internal 26-contest/809-row checks on unofficial, incomplete
November 25 data outside the ledger. AK's detail page remains HTTP 405 and MO's
supplementary page timed out. All 24 missing-state primary landings were checked;
reachability remains distinct from validated extraction.

See `reports/captures/intraday_2026-12-09T215725Z.json` for source receipts, the MN
revision, MD recovery and remaining work. Only this runbook was edited among
existing baseline files during the review. Sealed forecasts, registrations,
parameters, prior source compilations and gold tables, code, catalog, certification
cache, inbox files, earlier observations, existing scores and unrelated edits were
preserved. The heartbeat arrived at **14:57 Vancouver**, separate from the validated
22:05 local launchd partial capture. Keep manual fallback because the intended 22:00
heartbeat timing remains discrepant. Continue certification, revocation, recount
and runoff checks until final resolution or January 4, 2027; request any extension
needed at that stop date.

**December 10 review (trigger 21:55:42 UTC).** The saved 248-contest snapshot,
manifest, 48 matching aggregate receipts, successful launchd log and saved scorecards
validate. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-10.csv` reproduces all four frozen runs
under all five assumptions for **75 eligible contests: 68 House and seven Senate**.
Its SHA-256 remains `1f2e53adfa396c4dd7271cc725933392d96d7277e65df12c4908c703f0cdcd96`.
Earlier as-of scores and certification dates are unchanged. Chamber evaluation
remains incomplete, with no failure trigger determined.

**Maryland's certification is verified and queued.** The now-readable SBE press
index links a one-page primary announcement explicitly confirming that the Board
of State Canvassers certified the 2026 federal and statewide general-election
results on **December 3**. The raw PDF was actually retrieved **December 10 at
22:00:24 UTC**, preserved through `preserve-source` with its URL and SHA-256
`a5b42b8ff10ac68933960132d53d053e2d975e9764ecda359b3e96779aa63d04`, and visually
reviewed in full. This completed-action statement resolves the earlier evidence
blocker; the unchanged earlier unofficial meeting packet and scheduled agenda are
not the certification basis. No separately signed canvass is claimed.

The current official federal release passed the existing historically tested
parser. All **eight House contests and 30 candidate/write-in rows** reconcile to
the published totals and today's saved aggregates; each recorded winner is the
unique leading named candidate in these certified authority counts. No unresolved
Maryland federal exception was identified in the reviewed sources. A separate
review-only compilation is preserved under `data/bronze/results_review_2026-12-10/`.
An isolated module-CLI capture and actual build both passed for eight certified
contests. See `reports/captures/MD_certification_review_2026-12-10.json`.

The pending MD row in `certifications_2026.csv` has **`first_captured_on` blank**.
A dry run using only the preserved current release applied the queued attestation
to all eight contests without filling that date or changing the cache. Only the
next successful daily capture may establish its actual first-observed certification
date. December 10's occupied production snapshot remains at 75 eligible contests;
neither the December 3 announcement date nor today's review is backdated into the
ledger. Recheck publication status and any exceptions on the next capture.

All 26 configured intraday paths succeeded, including Maryland's normal index and
release path; no collector, parser, catalog or inbox change was needed. Intraday
counts and leading parties match today's saved snapshot. MN House 1's previously
reviewed revision is now in that daily observation: D 163,154, R 162,837 and other
candidate votes 391. The recount-detail raw HTML is readable again and still
explicitly **incomplete and unofficial**, showing 750/750 precincts, unchanged
major-candidate totals and `All Other Ballots` 3,067, with publisher update
December 8 at 11:16 AM. That broader ballot category does not replace the 391
other-candidate votes. The primary board and newsroom pages still serve CAPTCHA
content; no bypass was attempted. A scheduled December 8 board review is not proof
of completed final certification. MN House 1 stays unresolved with no recorded
winner or scoreable certification date. LA-05/06 retain positive November
first-round totals pending **December 12** runoff returns and final certification.

WA's current official API and identical signed-canvass PDF, and NE/UT certification
document hashes, remain consistent with prior reviews. VA's current official API,
all 50 candidate totals and twelve explicit winner identities match the reviewed
CSV. Its publication-policy URL had a DNS error this review; prior policy evidence
retains its original retrieval date and the disclosed policy inference. VA's first
observed certification stays December 9. MA's current ten totals and winner names
match the retained November 28 exports. Illinois's 18 current tables and identical
canvass PDF still reconcile outside the production ledger, without a historically
validated extraction path or verified completed proclamation.

PA/FL retain November 25 source dates. PA's separate live export remains HTTP 403;
NY's current reader also returned HTTP 403, so its December 9 review of incomplete,
unofficial November 25 data was not presented as a fresh retrieval. AK's detail
page remains HTTP 405, MO's supplementary landing timed out, and GA's original
write-in PDF remains HTTP 403 with its earlier date ambiguity unresolved. No
preview counts or additional state certification were promoted. All 24 missing
states are listed in the report; their primary landing checks yielded **15
unreadable and nine reachable but unvalidated** sources. National capture remains
incomplete.

See `reports/captures/intraday_2026-12-10T215542Z.json` for raw-source receipts,
validation, missing states and remaining work. Only this runbook's appended row
and review, and the pending MD cache row, changed existing baseline files. Sealed
forecasts, registrations, parameters, earlier source compilations and gold tables,
code, catalog, inbox, prior snapshots, scores and unrelated edits were preserved.
The heartbeat arrived at **14:55 Vancouver**, separate from the validated 22:05
local launchd partial capture. Retain manual fallback because intended 22:00
heartbeat timing remains discrepant. Continue through certification, revocation,
recounts and runoffs until final resolution or January 4, 2027; request any needed
extension then.

**December 11 review (trigger 22:03:58 UTC).** The saved 248-contest snapshot,
manifest, 48 matching source receipts, successful launchd log and saved scorecards
validate. Maryland's reviewed attestation was applied by the successful daily
capture, recording **December 11 as its first observed certification date**. The
certified-only table `data/gold/actual_2026_certified_asof_2026-12-11.csv` reproduces
all four frozen runs under all five assumptions for **83 eligible contests: 76
House and seven Senate**. Its SHA-256 is
`a51ffb717df2f1004e45103a7b94c156763533c52fceae09d79d31d486792e95`.
December 10 still replays to 75, December 8 to 63, and all earlier as-of dates and
certification episodes remain unchanged. Chamber evaluation remains incomplete,
with no failure trigger determined.

Maryland's current official federal release reconciles all eight House contests
and 30 candidate/write-in rows to the December 10 review. The current certification
PDF has the same bytes as the document fully reviewed December 10; it was preserved
again with its actual December 11 retrieval, without redating the earlier receipt
or asserting a new visual review. The original announcement reports a December 3
board action; that earlier authority date is distinct from the ledger's December
11 first observation. The attestation cache already contained December 11 when
this heartbeat began and was not edited. Supplementary `www` board/index requests
had TLS timeouts, while the configured bare-host index and federal release both
succeeded. The public meeting folder's four file/version records remain unchanged.

**A new Minnesota recount-certificate record is available; its contents remain
needed.** Bounded public Election-document searches for November 1 through December
11 returned document **20263930**, titled *2026 State Canvassing Board Certificate
Congressional District 1 and Senate District 4 Recounts*. Its public detail record
is [161176](https://officialdocuments.sos.mn.gov/Document/Details/161176), with
document date **December 8** and status-change date **December 10**. The actual
metadata was retrieved December 11 at 22:07:05 UTC and preserved raw with its URL
and SHA-256. The original November 19 certificate remains a separate record.

The current official recount-information page now explicitly says the board **met
on December 8** to review challenged ballots and canvass recount results. It also
announces a December 14 recanvass specifically for a typographic error in **State
Senate District 4**; this is not a federal Senate race, and no House 1 scope is
inferred from that notice. This new meeting statement and certificate filing are
recorded separately from verification of final House 1 counts and disposition.

The public document detail page exposes no certificate download or embedded copy;
its PDF link is only a request form. No email or other third-party message was
sent. The needed file is
**`MN_2026-12-08_canvassing_board_certificate_20263930.pdf`**, or an equivalent final
public authority release showing candidate counts, winner identity and recount
disposition. Review that content before removing House 1's unresolved-seat guard.
The current recount-detail request again served CAPTCHA content, with no bypass
attempted. Its last verified raw count evidence retains its **December 10** actual
retrieval and December 8 publisher-update display; it was not redated as current
progress. Today's general aggregate remains D 163,154, R 162,837 and other-candidate
votes 391. The recount's broader `All Other Ballots` 3,067 category does not replace
those 391 votes. House 1 stays unresolved, with no recorded winner or scoreable
certification date in the saved ledger.

LA-05/06 still contain positive November first-round totals and remain unresolved.
The runoffs are **tomorrow, December 12**. Capture genuine official runoff returns
when posted, retaining round identity and final certification evidence; future
empty templates must not displace the first-round counts.

All 26 configured intraday paths succeeded and their counts/winner parties match
today's snapshot. MA's ten current totals and winner names still match the retained
November 28 exports. PA/FL retain their actual November 25 source dates; PA's separate
live export remains HTTP 403. NY's separate reader recovered after yesterday's 403
and passed its 26-contest/809-row aggregate checks, but the publisher still labels
its November 25 returns **unofficial and incomplete**, including missing Westchester
emergency ballots. It stays outside production coverage and scores. The concurrent
NY primary landing probe was unreadable; that probe and the recovered reader are
separate observations.

Illinois's federal HTML request had a TLS timeout. Its current canvass PDF is
byte-identical to the previously reviewed document; the last successful HTML
reconciliation remains December 10 and was not presented as a new reconciliation.
Its 18 reviewed contests remain outside the daily ledger pending historical
extraction validation and completed certification evidence. WA's official API,
unchanged signed-canvass PDF, NE/UT document hashes, and VA's current policy/API/CSV
and all 50 candidate totals/twelve explicit winner identities remain consistent
with prior reviews. A separate VA policy request timed out, but the main policy
request succeeded and preserved the explicit publication-after-certification
statement; the prior disclosed policy inference is unchanged.

AK's detail page remains HTTP 405, MO's supplementary landing timed out, and GA's
original write-in PDF remains HTTP 403 with its earlier date ambiguity unresolved.
No preview counts or additional certification/outcome attestation were promoted.
All **24 missing states** are listed in the report. Their primary landing probes
yielded **16 unreadable and eight reachable but unvalidated** sources; national
capture remains incomplete.

See `reports/captures/intraday_2026-12-11T220358Z.json` for preserved source receipts,
the new Minnesota metadata, validation and remaining work. Only this runbook's new
row and review changed existing baseline files during the heartbeat. The sealed
forecasts, registrations, parameters, prior source compilations and gold tables,
code, catalog, attestation cache, inbox, prior snapshots, scores and unrelated edits
were preserved. The heartbeat arrived at **15:03 Vancouver**, separate from the
validated 22:05 local launchd partial capture. Retain manual fallback because the
intended 22:00 heartbeat timing remains discrepant. Continue certification,
revocation, recount and runoff checks until final resolution or January 4, 2027;
request any extension needed at that stop date.

**December 12 review (trigger 22:01:43 UTC).** The saved 248-contest snapshot,
manifest, 48 matching source receipts, successful launchd log and saved scorecards
validate. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-12.csv` reproduces all four frozen runs
under all five assumptions for **83 eligible contests: 76 House and seven Senate**.
Its SHA-256 is unchanged from December 11:
`a51ffb717df2f1004e45103a7b94c156763533c52fceae09d79d31d486792e95`.
Earlier as-of scores and certification dates remain unchanged, including Maryland's
December 11 first observation. Chamber evaluation remains incomplete, with no
failure trigger determined.

**Louisiana is still voting; the runoff files are empty templates.** The heartbeat
arrived at **16:01 CST / 15:01 Vancouver**. The preserved official election-date and
voting-hours pages confirm an **20:00 CST close, 02:00 UTC December 13**. Separate
raw downloads at 22:04 UTC preserve the posted December 12 election metadata
(`ResultsOfficial=0`), federal race index, and the two by-parish files:

- House 5, race **71423**: every reported vote cell is zero, SHA-256
  `1537937e9c46a7e0b5a494f17ea07c84e1f6d42a121d33a58c714439244437d6`.
- House 6, race **71424**: every reported vote cell is zero, SHA-256
  `77de9c2c9284dfe06cfc22000c68453087ff0d4fbc7a62cd092151cc3d411f66`.

These files were preserved through `preserve-source` with their actual URLs,
retrieval timestamps and checksums as pre-close context. They are **not verified
runoff returns**, were not compiled or scored, and do not replace the positive
November first-round tallies. Both the overnight capture and current configured
fetch exercised the existing empty-runoff safeguard successfully. LA-05/06 remain
unresolved with blank winners. No new parser or collector change was needed.

The next scheduled 22:05 Vancouver acquisition would be **05:05 UTC December 13**,
after the scheduled close. That is a plan, not a claimed future success. Retain
manual fallback after the close, preserve actual official releases, and use the
next free UTC observation date. Today's occupied December 12 snapshot and scores
must not be overwritten, and later runoff returns must not be backdated.

Minnesota's December 8 certificate record **20263930 / 161176** has identical public
metadata to December 11. Current bounded public election-document searches expose
the same recount record, and its detail page still provides no actual certificate
download or embed. The needed certificate or equivalent final authority release
remains the file specified in the December 11 review. The recount-detail request
still served CAPTCHA content; its last verified raw count evidence retains its
actual **December 10** retrieval, rather than being presented as today's progress.
The official information page continues to confirm the December 8 board meeting
and a December 14 typographic recanvass confined to **State Senate District 4**.
No final House 1 counts, winner or disposition were verified from the certificate
contents. House 1 remains unresolved and unscored. No third-party message was sent.

All 26 configured intraday paths succeeded, with no count or winner-party changes
from today's snapshot. MA's ten totals and winner names match the retained November
28 exports; PA/FL keep their actual November 25 source dates, and PA's separate
live export remains HTTP 403. Illinois's federal HTML recovered from yesterday's
timeout and all 18 contests/50 candidate rows reconcile unchanged to the prior
review; its current canvass PDF is byte-identical. It remains outside the ledger
pending historical extraction validation and completed certification evidence.
NY's readable 26-contest/809-row reader still reports **unofficial, incomplete
November 25** returns and remains outside production coverage and scores.

WA's official API and unchanged signed canvass, NE/UT certification document hashes,
MD's eight contests/30 candidate rows and unchanged certification PDF, and VA's
current publication policy/API/CSV and 50 candidate totals/twelve explicit winner
identities match prior reviews. Separate NE book and VA policy requests timed out,
but the main requests preserved both sources successfully; those failed attempts
are recorded separately. MD's meeting folder metadata is unchanged. No prior
visual-review or source timestamp was redated.

AK's detail request remains HTTP 405 and GA's original write-in PDF remains HTTP
403 with the earlier date ambiguity unresolved. MO's supplementary landing was
readable, while its linked production source remains blocked; no aggregate feed
or certification was promoted from that landing. The report lists all **24 missing
states**, with **15 unreadable primary landings and nine reachable but unvalidated**
sources. Capture remains incomplete nationally. These source/certification blockers
and the eligible subset are unchanged; the notification decision is **DONT_NOTIFY**.

See `reports/captures/intraday_2026-12-12T220143Z.json` for raw receipts, preserved
runoff templates, validation and remaining work. Only this runbook's appended row
and review changed existing baseline files during the heartbeat. Sealed forecasts,
registrations, parameters, prior source compilations and gold tables, code, catalog,
attestation cache, inbox, prior observations, scores and unrelated edits were
preserved. The heartbeat still differs from intended 22:00 Vancouver timing; the
separate saved 22:05 local launchd partial capture is validated. Continue through
certification, revocation, recount and runoff resolution or January 4, 2027, and
request any extension needed at that stop date.

**December 13 review (trigger 22:04:01 UTC).** The saved 248-contest snapshot,
manifest, **50 matching source receipts**, successful launchd log and saved
scorecards validate. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-13.csv` reproduces all four frozen runs
under all five assumptions for **83 eligible contests: 76 House and seven Senate**.
Its SHA-256 remains
`a51ffb717df2f1004e45103a7b94c156763533c52fceae09d79d31d486792e95`.
Earlier scores and certification dates are unchanged. Chamber evaluation remains
incomplete, with no failure trigger determined.

**Louisiana's positive runoff returns are preserved and captured as unofficial.**
The overnight acquisition preserved the actual December 12 runoff releases at
**05:05:23 UTC December 13**, after the scheduled poll close. The date is the true
UTC retrieval/observation date, not a backdated December 12 snapshot. The existing
fetcher/parser replaced only LA House 5 and 6's current first-round rows with their
nonempty runoff files. Other Louisiana contests retain their separate November
rounds; no rounds were pooled. The December 12 and earlier observations, including
positive unresolved first-round counts and the separately preserved zero-vote
templates, remain unchanged.

The current election metadata still has **`ResultsOfficial=0`**. Separate raw CSV
retrievals at 22:06 UTC, preserved with their actual timestamps, URLs and SHA-256,
match the overnight files byte for byte. Independent sums across the public parish
aggregate cells match the saved ledger and tested extraction, and each candidate
header matches the official runoff race index:

| Seat / official race ID | Democratic candidate and votes | Republican candidate and votes | Other votes | Reported leader, pending certification |
|---|---|---|---|---|
| House 5 / 71423 | Patricia "Pat" Moore: 60,718 | "Gabe" Firment: 83,499 | 0 | "Gabe" Firment |
| House 6 / 71424 | Chauna Banks: 62,091 | Blake Miguez: 80,132 | 0 | Blake Miguez |

The House 5 raw CSV SHA-256 is
`f34e637b1812509fb633fe120ca9acd10146d9774a1f3e403f83dda184eb5540`;
House 6 is `7956f48c31c53c773ed061c1bd8bce494baa0d2deec3ce683952adad5d6ce943`.
The source URLs are the authority's `Data?blob=20261212/csv/ByParish_71423.csv` and
`ByParish_71424.csv`, recorded in full in the receipts and review report. No complete
precinct-reporting or final-canvass claim is made from these aggregate files.

The existing parser records `election_round=runoff` and `outcome_resolved=True` for
each non-tied final-round count, with the reported leading candidate's party. That
round-status field does **not** certify the count or establish final canvass
disposition. Both rows remain **`certified=False`**, with no scoreable certification
date. No LA attestation was added, no media call was used, and neither runoff
contributes to scoring. Continue count revisions, certification and any recount,
court or outcome-revocation checks. Today's occupied production snapshot and scores
were not overwritten by the later review.

All 26 configured intraday paths succeeded; later counts and leader parties match
today's saved snapshot. MD's eight contests/30 candidate rows and unchanged
certification PDF, MA's ten current totals/winner identities, WA's official API and
unchanged signed canvass, NE/UT document hashes, and VA's current publication
policy/API/CSV and 50 candidate totals/twelve explicit winner identities remain
consistent with prior reviews. Separate NE book and VA policy attempts timed out,
while the main requests preserved both documents successfully. MD's meeting-folder
metadata is unchanged. First-observed certification dates and all prior source
retrieval/visual-review records were preserved.

Minnesota's certificate record **20263930 / 161176** is unchanged and still exposes
no actual certificate download or embed. Current bounded public searches found
the same record. Its contents or an equivalent final authority release remain
needed to verify House 1's final counts, winner and recount disposition; the exact
needed filename remains in the December 11 review. The current recount-detail
request again served CAPTCHA content, so the last verified raw count evidence
retains its actual December 10 retrieval. House 1 remains unresolved, with no
recorded winner or scoreable certification date. The December 14 typographic
recanvass notice still concerns **State Senate District 4**, with no federal scope
inferred. No third-party message was sent.

PA/FL retain actual November 25 source dates and MA retains November 28; PA's
separate live export remains HTTP 403. NY's readable 26-contest/809-row reader still
labels its November 25 returns **unofficial and incomplete**, outside the daily
ledger and scores. Illinois's federal HTML had a TLS timeout; its last successful
18-contest/50-row HTML reconciliation remains December 12, while the current
canvass PDF is unchanged. Its 18 reviewed contests remain outside production pending
historical extraction validation and completed certification evidence.

AK's detail request remains HTTP 405 and GA's original write-in PDF remains HTTP
403 with the earlier date ambiguity unresolved. MO's supplementary landing is
readable but its linked production source remains blocked; landing reachability
did not establish an aggregate feed or certification. The report lists all **24
missing states**, with **15 unreadable primary landings and nine reachable but
unvalidated** sources. National capture and chamber evaluation remain incomplete.

See `reports/captures/intraday_2026-12-13T220401Z.json` for raw receipts, reconciled
runoff candidates/counts, round transitions, validation and remaining work. The
checkout began at **a0400c8** after intervening commits; the working tree had
only today's untracked capture/scorecards. No commit, branch switch or push was
performed. Only this runbook's appended row and review changed existing baseline
files during the heartbeat. Sealed forecasts, registrations, parameters, prior
source compilations and gold tables, code, catalog, attestation cache, inbox, prior
observations, scores and unrelated edits were preserved. The heartbeat arrived at
**15:04 Vancouver**, separate from the validated 22:05 local launchd partial
capture. Retain manual fallback because intended 22:00 heartbeat timing remains
discrepant. Continue through final certification and runoff/recount resolution or
January 4, 2027, requesting any extension needed at that stop date.

**December 14 review (trigger 21:59:22 UTC).** The saved 248-contest snapshot,
manifest, 50 matching source receipts, successful launchd log and saved scorecards
validate. The certified-only table
`data/gold/actual_2026_certified_asof_2026-12-14.csv` reproduces all four frozen runs
under all five assumptions for **83 eligible contests: 76 House and seven Senate**.
Its SHA-256 remains
`a51ffb717df2f1004e45103a7b94c156763533c52fceae09d79d31d486792e95`.
Earlier as-of scores and certification dates are unchanged. Chamber evaluation
remains incomplete, with no failure trigger determined.

**Louisiana's runoff counts and unofficial status are unchanged.** The December
12 election metadata still reports `ResultsOfficial=0`. Fresh raw downloads at
22:00 UTC match the two December 13 runoff files byte for byte: House 5 has
"Gabe" Firment (REP) 83,499 and Patricia "Pat" Moore (DEM) 60,718; House 6 has
Blake Miguez (REP) 80,132 and Chauna Banks (DEM) 62,091. Both have zero other votes.
Independent public parish-cell sums and official race-index candidate identities
reconcile to the current snapshot and the prior review. The existing final-round
`outcome_resolved=True` flag remains separate from certification. Both rows are
**uncertified and unscored**. No new round transition, winner/certification
attestation or count correction was recorded. Earlier November first-round
observations and December 12 zero-vote templates were preserved.

Minnesota's raw House 1 recount-detail page is readable again, with an actual
**December 14 at 22:00:34 UTC** retrieval and preserved receipt. It still explicitly
labels the recount **incomplete and unofficial**, with 750/750 precincts, Finstad
162,837, Johnson 163,154 and `All Other Ballots` 3,067, and a publisher update of
December 8 at 11:16 AM. Those counts match the prior verified raw evidence; access
recovery did not resolve the contest. The general release's 391 other-candidate
votes remain distinct from the recount's broader ballot category. House 1 stays
unresolved, with no recorded winner or scoreable certification date.

Certificate record **20263930 / 161176** has unchanged public metadata and no
certificate download or embed. Current bounded Election-document searches expose
the same record. Its contents or an equivalent final authority release remain
needed to verify House 1's final counts, winner and recount disposition; the exact
needed file remains in the December 11 review. The official information page still
announces the December 14 typographic recanvass for **State Senate District 4**.
No completed action or federal effect was inferred from that scheduled notice.
The general board/newsroom pages still serve CAPTCHA content. No bypass or
third-party message was attempted.

All 26 configured intraday paths succeeded and their counts/leader parties match
today's snapshot. MD's eight contests/30 candidate rows, MA's ten totals/winner
identities, WA's official API and unchanged signed canvass, NE/UT document hashes,
and VA's current policy/API/CSV and 50 candidate totals/twelve explicit winner
identities remain consistent with prior reviews. MD's four public meeting-file
version records are unchanged. Illinois's HTML recovered from yesterday's timeout:
all 18 contests/50 candidate rows reconcile unchanged, and its canvass PDF remains
byte-identical. Its reviewed contests stay outside the ledger pending historical
extraction validation and completed certification evidence. Earlier source and
visual-review dates were preserved.

PA/FL retain their actual November 25 source dates and MA November 28. PA's separate
live export remains HTTP 403. NY's separate readable 26-contest/809-row reader still
labels November 25 returns **unofficial and incomplete**, outside production and
scores; today's primary landing probe was unreadable. AK's detail request remains
HTTP 405, MO's supplementary landing timed out, and GA's original write-in PDF
remains HTTP 403 with the earlier date ambiguity unresolved. The report lists all
**24 missing states**, with **16 unreadable primary landings and eight reachable
but unvalidated** sources. Capture remains incomplete nationally. The certified
subset, unofficial runoff results and substantive blockers are unchanged; the
notification decision is **DONT_NOTIFY**, with no new user action required.

See `reports/captures/intraday_2026-12-14T215922Z.json` for raw receipts, true
retrieval dates, reconciliations, validation and remaining work. Only this runbook's
appended row and review changed existing baseline files during the heartbeat.
Sealed forecasts, registrations, parameters, prior source compilations and gold
tables, code, catalog, attestation cache, inbox, earlier observations, scores and
unrelated edits were preserved. The heartbeat arrived at **14:59 Vancouver**,
separate from the validated 22:05 local launchd partial capture. Retain manual
fallback because intended 22:00 heartbeat timing remains discrepant. Continue
through final certification and runoff/recount resolution or January 4, 2027,
requesting any extension needed at that stop date.

**December 15 review (trigger 21:59:05 UTC).** The existing 248-contest snapshot,
its manifest and all 50 matching raw-source receipts were validated. The saved
observation has 84 certified rows and **83 certified, resolved, scoreable contests
(76 House, seven Senate)**. All four sealed forecast runs under all five scoring
assumptions reproduce the saved scorecards. Historical as-of subsets are
unchanged; chamber scores remain incomplete. No production snapshot, prior
source compilation, forecast parameter, registration or earlier score was
replaced. `AGENTS.md` and `PROJECT_CONTEXT.md` remain absent; this review did not
restore them.

Colorado's authority explicitly announced completed general-election
certification on November 27. The original announcement and signed, sealed
48-page abstract were preserved with actual December 15 retrieval timestamps
and SHA-256. The PDF has no text layer. Physical pages 1–5 were completely
visually reviewed: the certificate and all nine federal contests, with 47
candidate rows and explicit bold winner identities. All 39 ordinary candidate
rows reconcile to the legacy Clarity XML, including a reviewed quotation-mark
alias. **Eight qualified write-in candidates and 342 votes are absent from that
XML**: five Democratic, 97 Republican and 240 other votes, across the Senate
and House districts 1, 4 and 5. No reported winner changes.

The new Colorado capture path preserves the original certified PDF and uses a
reviewed public-aggregate candidate transcription bound to both the PDF and CSV
SHA-256 values. An unreadable or changed PDF or transcription requires review;
the fetcher does not fall back to the incomplete XML. Historical XML parsing
remains available for historical reconciliation. The catalog explicitly records
the new PDF path as `parser_cross_checked_2026`, not historically tested. The
reference CSV is a derivative manual transcription, not a downloaded release.
Evidence and all nine contest checks are in
`reports/captures/CO_certification_review_2026-12-15.json` and
`reports/extraction_cross_check_2026-12-15/CO.json`.

The isolated module-CLI capture with `--source-evidence`, certified-only actual
build and actual fetcher/parser offline rehearsal each validate nine Colorado
contests. The offline rehearsal reuses preserved PDF bytes with their original
retrieval timestamp; it is not a fresh download or unattended success. A single
CO attestation was appended with **blank `first_captured_on`**. Only a subsequent
successful actual daily observation may fill it and add those contests to
production scoring. Today's production subset remains 83. The original initial
intraday compilation and a separate corrected compilation are preserved under
`data/bronze/results_review_2026-12-15/`, with a source-evidence manifest.

Louisiana's later December 12 runoff release revises House 6 to **62,125
Democratic and 80,174 Republican votes**, adding 34 and 42 respectively to the
saved daily observation. House 5 remains 60,718 Democratic and 83,499 Republican
votes. The race-index identities reconcile to both raw CSVs. The publisher still
explicitly reports `ResultsOfficial=0`; both runoffs remain uncertified and
unscored. Final-round `outcome_resolved=True` under the existing structural rules
does not attest certification. November first rounds and the prior zero-vote
December templates remain preserved separately.

Minnesota's public record 161176, document 20263930, now shows a December 14
status-change date. It still exposes no certificate PDF or embed; the document
date remains December 8. Neither metadata change verifies final House 1 counts,
winner or recount disposition. Today's recount-detail attempt is access
challenged. The last verified aggregate detail remains the actual December 14
receipt (750/750 precincts; Finstad 162,837, Johnson 163,154, all other ballots
3,067; explicitly incomplete/unofficial), without redating it or replacing the
general-election other-candidate count of 391. House 1 remains unresolved and
unscored. The separate December 14 typographic recanvass notice concerns State
Senate District 4. The needed file remains
`MN_2026-12-08_canvassing_board_certificate_20263930.pdf`, or equivalent final
official aggregate evidence. No third-party request was sent.

MA's ten contests and winners match retained November 28 exports. MD's eight
contests and 30 candidates, VA's 50 candidates and 12 explicit winners, and WA's
ten signed-canvass contests were rechecked without changes. Illinois's 18
contests and 50 rows still reconcile to its retained signed canvass but remain
outside production pending historical extraction and certification validation.
NY's readable 26-contest, 809-row reader remains explicitly unofficial and
incomplete. PA live and GA's qualified-write-in PDF remain inaccessible. All 24
missing states and current unreadable versus unvalidated source attempts are
listed in `reports/captures/intraday_2026-12-15T215905Z.json`; reachable landings
are not validated feeds.

The bounded Colorado capture change passed **84 unit tests** across extraction,
daily capture, source evidence, result/as-of and Louisiana-round guards; Ruff
and `git diff --check` passed. Protected-file hashes exclude only the deliberate
CO fetcher/parser, single CO catalog row, pending attestation append and this
runbook addition. Unrelated working-tree edits and previous observations remain
unchanged. The heartbeat arrived at **14:59 Vancouver**, versus the intended
22:00; the independently saved partial capture started at 22:05 the previous
local evening. Timing remains discrepant and manual fallback is retained.
Continue certification, revocation, recount and runoff checks; stop after final
resolution or January 4, 2027 and request any required extension then.

**December 16 review (trigger 22:02:49 UTC).** The saved unattended observation
contains 248 contests in 26 states, 93 certified rows and **92 certified, resolved,
scoreable contests (84 House, eight Senate)**. Its snapshot, manifest and all 50
matching raw-source receipts validate. The reviewed Colorado PDF and complete
47-candidate transcription match yesterday's evidence; the successful capture
filled CO's `first_captured_on` with December 16. This adds eight House contests
and one Senate contest, with no backdating to the November 27 certificate or
December 15 review. All four frozen forecast runs under all five assumptions
reproduce the saved scores. Historical as-of subsets through December 15 remain
unchanged, and chamber evaluation remains incomplete. `AGENTS.md` and
`PROJECT_CONTEXT.md` remain absent and were not restored.

New official-source checks found California's completed Statement of Vote,
Hawaii's explicitly certified result files, Alabama's indexed canvass bundle and
Pennsylvania's explicit December 8 completed-certification announcement. Each raw
release was preserved with its actual retrieval timestamp, source URL and SHA-256.
The discovery and validation records are linked from
`reports/captures/intraday_2026-12-16T220249Z.json`.

California's signed, sealed certificate is dated **December 11**. Its one-page
certificate and all twelve House-result PDF pages were visually reviewed. The
native certified workbook holds all 52 House contests and 104 candidates. Every
county sum reconciles to its printed candidate district total, and all 104 totals
match the independent certified PDF. All candidate names and parties match the
legacy JSON, including nine same-party contests whose winners were checked by
individual candidate count. The sole count difference is **two additional votes
for Eric Jones in district 4** (136,450 instead of 136,448); no winner changes.
Coordinate-aware PDF text extraction and visual review resolved ordinary PDF text
ordering, rather than treating a misordered text stream as a vote discrepancy.

The CA fetcher/parser now reads that native workbook, bound to the exact reviewed
workbook SHA-256. It checks all 52 districts, candidate identities, party labels,
county sums, integer votes and unique individual winners. Changed or unreadable
workbook bytes require review, with no fallback to the older media feed. Legacy
JSON and historical parsing remain available for prior-source checks. The catalog
continues to disclose `parser_cross_checked_2026`; no historical test of this new
workbook layout is claimed. See
`reports/captures/CA_certification_review_2026-12-16.json` and
`reports/extraction_cross_check_2026-12-16/CA.json`.

Hawaii's current official November 3 index explicitly labels the linked statewide
summary PDF and text files **certified**. Both House contests and all six federal
candidate names, parties and counts reconcile; the complete federal section on
summary PDF page 1 was visually reviewed. Blank votes and overvotes were excluded
from candidate totals. The index's November 24 update and the summary's November
10 print date are preserved as publisher metadata, without asserting a legal
certification date. See `reports/captures/HI_certification_review_2026-12-16.json`.

CA and HI attestations were appended with **blank `first_captured_on`**, queuing
54 House contests for a subsequent successful actual daily capture. Isolated
module-CLI capture with source evidence and certified-only actual builds passed
for 52 and two contests respectively. Offline rehearsals of the actual fetchers,
parsers and pending cache also passed, reusing original source bytes with their
true retrieval timestamps. These checks do not assert unattended capture success
or change today's scoreable subset of 92. The initial 240-contest intraday file
and separate corrected 248-contest review compilation and evidence manifest are
preserved under `data/bronze/results_review_2026-12-16/`.

Alabama's first intraday export attempt failed; one standard retry recovered all
eight contests, whose totals match a separately preserved live results page.
No AL code change was needed. The live page/export still explicitly says
**unofficial**. The indexed November 23 canvass PDF is preserved (220 image-only
pages); only its initial cover, agenda and contents pages were visually reviewed.
Its federal certified candidate totals require reconciliation before any separate
certified-source path or attestation. Pennsylvania's December 8 certification
announcement is preserved, but the live export still returns HTTP 403 and its
retained November 25 counts have not been reconciled to a current certified
release. Neither AL nor PA was newly attested. The report specifies the current
certified PA federal aggregate file needed; an announcement alone does not
validate an older export.

Louisiana's two December 12 runoffs match the saved observation: House 5 has
60,718 Democratic and 83,499 Republican votes; House 6 has 62,125 Democratic and
80,174 Republican votes. The House 6 revision reviewed yesterday first appears
in today's daily snapshot. Both current raw files reconcile to the official race
index and explicitly remain `ResultsOfficial=0`; neither runoff is certified or
scored. Earlier November first rounds and December zero-vote templates remain
preserved. Minnesota House 1's detail page remains access challenged. Its last
verified aggregate receipt remains dated December 14, incomplete/unofficial.
Certificate record 20263930 / 161176 has unchanged metadata (status-change date
December 14) and still no downloadable certificate or embed. Its actual final
counts, winner and recount disposition remain unverified; House 1 stays excluded.
The official information page now explicitly confirms the December 14 typographic
recanvass was completed for State Senate District 4. That scoped change supplies
no House 1 final counts, winner or recount disposition.

MA's ten totals/winners, MD's eight contests/30 candidates and four meeting-file
versions, VA's 50 candidates/twelve explicit winners, WA's ten signed-canvass
contests and NE/UT document hashes were rechecked unchanged. Illinois's 18
contests/50 rows remain outside production pending historical extraction and
certification validation. NY's 26-contest/809-row reader remains explicitly
unofficial and incomplete. GA's qualified-write-in PDF remains inaccessible with
its date ambiguity unresolved. All **24 missing states** are listed in the report:
15 primary sources were unreadable and nine reachable but unvalidated. Retained
MA/PA/FL source retrieval dates were preserved.

The CA change passed **55 distinct targeted unit tests** (including seven new
source/count/winner guards), with those seven rerun after the numeric type guard.
Ruff, formatting, targeted mypy, the privacy scan and `git diff --check` passed.
Protected hashes verify all earlier observations, scores, source compilations,
sealed forecasts, registrations, parameters, prior CO review artifacts and
unrelated edits. Existing-file changes during this heartbeat are limited to the
CA layout module, the CA catalog row, two pending attestation rows and this
runbook addition. The heartbeat arrived at **15:02 Vancouver**, separate from the
validated 22:05 local launchd capture. Keep manual fallback and the schedule
discrepancy visible. Continue through certification, revocation and recount/runoff
resolution, stopping after final resolution or January 4, 2027 and requesting any
required extension then.

## State Extraction: the 11 Probe-Failure States (tested 2026-10-30)

`scripts/test_state_extraction.py` ran each state's parser (`data/state_parsers.py`) on
its own 2024 official release and reconciled race by race with certified 2024 returns
(`reports/extraction_rehearsal_2026-10-30/`). The catalog records the outcome in
`extraction_status` (`parser_tested_2024` only on a passed reconciliation) and
`download_access`.

| State | 2024 test | Access from this machine | Election-week plan |
|---|---|---|---|
| MA | 10/10 exact | automated (electionstats.state.ma.us) | Certified per-contest CSVs post after certification; parse with `MA`. |
| WI | 9/9 exact | automated (files under /sites/default/files) | WEC canvass workbook after certification; parse with `WI`. |
| MO | 9/9 exact | automated with the honest research UA | Certified canvass PDF after certification; parse with `MO`. |
| MT | 3/3 exact | automated (export page) | Export is labelled unofficial; certification from the canvass document. |
| MI | not run | **blocked** (site refuses connections; Akamai 403) | Manual download from a browser; no 2024 file URL confirmed. |
| NH | not run | **blocked** (Akamai 403) | Manual; town-level Excel per district must be summed. |
| OH | not run | **blocked** (Cloudflare challenge) | Manual: official `statewide-race-summary.xlsx`; layout uninspected. |
| TN | not run | **blocked** (CloudFront; may be geographic) | Manual `…AllbyPrecinct.xlsx`; retest from a U.S. network. |
| AK | not run | **blocked** (AWS WAF captcha) | Manual PDFs; RCV: record first and final rounds separately. |
| AZ | not run | **blocked** (Cloudflare challenge) | Manual statewide canvass PDF (URL unconfirmed). |
| ME | not run | **blocked** (CloudFront) | Manual town-level Excel; CD2 RCV rounds separately. |

*Update, December 23:* OH, TN, AK and ME now pass the 2024 test from files saved in a browser
or fetched over a United States connection.

What this does and does not settle: four states now have a parser proven against a past
certified result, so their certified 2026 releases can be parsed rather than retyped. The
other seven are blocked to automated clients by the sites themselves (a separate U.S.
fetcher was refused too), so their releases must be saved by hand from a browser and
preserved with `preserve-source`. For those states, write and test a parser on the first
hand-saved file before relying on it. No state here publishes a statewide election-night
feed that we have tested, so election-night numbers for all eleven are manual; the
parsers matter for the certified releases, which is what is scored.

## Interpretation

`certified_on` is the **first observation of certified status in our snapshots**, not an
asserted legal certification date. Missing observations cannot be reconstructed retrospectively.
If official certification is revoked or the outcome becomes unresolved, it is unscoreable
from that observation onward. A later recertification starts a new episode; earlier as-of
replays retain the state that was observed then. Certified vote revisions within an
uninterrupted episode retain its first-observed certification date.
The as-of ledger excludes later vote revisions as well as later certifications. Snapshots
are append-only and cannot overwrite another capture on the same date; the present CLI
supports daily rather than intraday observations.

Per-seat scores may be reported for the certified subset, with denominators and omissions.
House chamber error, interval coverage and the registered failure condition are **not
evaluable until every registered House seat has a scoreable outcome**. A partial count must
not produce a reassuring `false` failure flag. Senate chamber intervals are not part of the
original sealed chamber scoring rule. Missing-party historical fixtures can remain unscoreable.

The rehearsal covers both offices, delayed certification, an earlier as-of replay and seal
verification. Its numerical scores compare historical outcomes with a 2026 forecast and are
not evidence of forecasting quality.

## Continuous Integration

`.github/workflows/quality.yml` runs lint, formatting, mypy, unit/integration tests and the
privacy guard on hosted runners. Live-data reconciliation is an explicit manual job on a
self-hosted runner labeled `elections-data`, with repository variable `ELECTION_DATA_ROOT`
pointing at registered local data. That runner and variable still need operator setup.
The October 21 [runner handoff](live-data-ci-setup.md) specifies isolation, read-only
data outside the disposable checkout, default-branch-only manual dispatch and the
read-only `scripts/check_live_runner.py` preflight. No runner deployment is claimed.
`EP_REQUIRE_LIVE_DATA=1` makes missing raw inputs fail rather than skip; known quarantined
source defects remain explicitly documented exclusions, not silently repaired datasets.

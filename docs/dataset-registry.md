# Dataset Registry

## December 24 Economic Data for 2028 (registered before use)

Fixed before any test in [economics-2028-plan.md](economics-2028-plan.md). Status of every row: `validated` on
2026-12-24. The 74 source files belong under `data/raw/` (not in git). Each has a receipt in `data/manifests/` (in git):
34 before the first run of the test, 35 prints that check the prices before the second run, and five more prints before
the third. **Git does not bring the files.** They were collected in separate work folders and have to be copied into each
folder that is to hold them. The main folder got all of them on December 24, 2026: the first 69, and later that day the
five prints of the third run.
`tests/data_quality/test_economics_2028_stored_files.py` compares them with the receipts: it is skipped where none of
them is there, and it fails where some are missing or changed. All rows are Tier 0 public aggregates without personal
data. The project owner is the data steward. Each file is stored unchanged with its date, checksum and manifest; a wrong
copy is replaced by a new dated one, never edited. Information date: August 15 of the election year. Values: June or
second quarter.

The test also reads four tables of past results (`race_results`, `house_panel`, `senate_panel`, `presidential_panel`).
The result file of each run names their checksums. The three runs used different tables, because the history was corrected
between them. Copies belong in `data/raw/_backups/gold_of_the_first_economics_run_2026-12-24`,
`data/raw/_backups/gold_of_the_second_economics_run_2026-12-24` and
`data/raw/_backups/gold_of_the_third_economics_run_2026-12-24` (not in git).

| dataset_id | Primary provider/source | Terms and permitted use | Coverage and gate |
|---|---|---|---|
| `phil_fed_rtdsm_income` | Bureau of Economic Analysis figures in the Philadelphia Fed Real-Time Data Set: `NDPI` https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/ndpi and `PCON` https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/pcon | Site content may be used for information, education and research; the bank's name is not used as an endorsement. Cite BEA, the Philadelphia Fed, and Croushore and Stark (2001). | National, quarterly, seasonally adjusted. One column per quarter shows what was known in the middle of that quarter, from 1965 Q4. Use the third-quarter column of the election year only. Real income = NDPI / PCON. Checked 2026-12-24: complete for all election years 1970-2026; PCON lacks the second quarter in the 1966 and 1968 columns. Gate: the needed quarters are present; missing stays missing. |
| `phil_fed_rtdsm_unemployment` | Bureau of Labor Statistics rate in the same data set: `RUC` https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/ruc | Same as above; cite BLS and the Philadelphia Fed. | National, monthly, seasonally adjusted, columns from 1965 Q4. Change from June to June inside the third-quarter column. |
| `bls_cpi_u_unadjusted` | Bureau of Labor Statistics, `CUUR0000SA0` (1982-84 = 100) and `CUUR0000AA0` (1967 = 100), https://www.bls.gov/cpi/ | Federal work in the public domain; cite BLS and the date of access. | National, monthly, not seasonally adjusted. BLS calls the CPI-U final when issued, but it corrected the national index three times after the information date of an election year: April to October 1974 (in December 1974), January to August 2000 (on 2000-09-28) and May to August 2016 (on 2016-10-18). For June 1974, June 2000 and June 2016 the test uses the value printed first. Each of the 84 prices used has a line with its proof in `data/reference/cpi_known_on_august_15.csv`: 81 are shown to have been known on August 15 of their year, and the three of 1970 were read in a print of February 1971. Old base for elections before 1988, because of rounding. `www.bls.gov` refused our automated request on 2026-12-24 (HTTP 403). The data came from the BLS interface for programs, https://api.bls.gov/publicAPI/v1/timeseries/data/, without registration. |
| `bls_cpi_detailed_report` | Bureau of Labor Statistics, monthly reports on the Consumer Price Index, kept by FRASER under https://fraser.stlouisfed.org/files/docs/publications/cpidr/ (before 1975: https://fraser.stlouisfed.org/files/docs/publications/cpi/1970s/, for example `cpi_061974.pdf`) | Federal work in the public domain; cite BLS and FRASER. | 28 reports from June 1971 to June 2017. They show the prices as printed at the time: June 1971 = 121.5, June 1972 = 125.0, January 1973 = 127.7, June 1974 = 147.1, June 2000 = 172.3, June 2016 = 241.038. The report of June 2000 prints all months from 1970, but only with 1982-84 = 100; the report of September 2000 says when BLS had corrected the national index before. |
| `bls_cpi_news_release` | Bureau of Labor Statistics, news releases on the Consumer Price Index, kept by FRASER under https://fraser.stlouisfed.org/files/docs/publications/bls/newsreleases/cpi/ | Federal work in the public domain; cite BLS and FRASER. | 10 releases: July 2011, October 18, 2016 (the correction), and those with the prices used for 2018 to 2024. FRASER has no detailed report after June 2017. |
| `economic_report_of_the_president` | Council of Economic Advisers, Economic Report of the President, February 1971 and February 1974, kept by FRASER https://fraser.stlouisfed.org/files/docs/publications/ERP/1971/ERP_1971.pdf and https://fraser.stlouisfed.org/files/docs/publications/ERP/1974/ERP_1974.pdf | Federal work in the public domain; cite the report and FRASER. | Two tables with 1967 = 100. C-45 of 1971: the monthly price index of 1969 and 1970, for the elections of 1970 and 1972. C-44 of 1974 (file page 306): January 1973 = 127.7 and June 1973 = 132.4, for the election of 1974. |
| `economic_indicators` | Council of Economic Advisers for the Joint Economic Committee, Economic Indicators, July 1972, kept by FRASER https://fraser.stlouisfed.org/files/docs/publications/ei/1972/07-1972.pdf | Federal work in the public domain; cite the issue and FRASER. | One table (file page 28): June 1971 = 121.5 and June 1972 = 125.0, for the election of 1972. File page 38 says that other figures will "be available July 28", so the issue was written before that day. The BLS booklet on June 1972 prints the same value, but no date of issue was found in it. |
| `bls_state_employment_june_releases` | Bureau of Labor Statistics, state employment and unemployment release for June, kept by FRASER https://fraser.stlouisfed.org/title/state-employment-unemployment-9619 | FRASER marks the title "No Copyright - United States". Cite BLS and FRASER. | 50 states and DC, seasonally adjusted unemployment rate and payroll jobs, June and June of the year before from the same release. Election years 1994-2026. Gate: publication date not after August 15; 51 rows per table; two separate readings agree, because the older text files have shifted columns. |
| `house_clerk_election_statistics` | Clerk of the U.S. House, https://history.house.gov/Institution/Election-Statistics/Election-Statistics/ | Official federal publication; cite the Clerk, the election year and the page. | National votes by party for President and House, 1970, 1972 and 1974 as targets; 1976-1984 for comparison. The one file opened (1966) holds page images without text, so totals are read by hand and entered with page number in `data/reference/house_clerk_national_totals.csv`. Gate: agreement with the project's 1976-1984 returns within half a point per year and office, else the three elections are not used. Passed 2026-12-24: largest difference 0.35 points. |

**Documents behind the corrected history** (`history_correction_documents`, not in git): the books of the Clerk of the
House and of the Federal Election Commission, state results and biographies that the correction tables in
`data/reference/` and the [list of contests with one name](../reports/history_corrections_2026-12-24_one_name_races.csv)
cite as proof. The 52 files that no other folder held are in
`data/raw/source=history_correction_documents/retrieved=2026-12-24`, with `SHA256SUMS`; two on
Virginia's vote of 2024 (the Governor's certificate from the National Archives, a results sheet of the Federal Election
Commission) are in `retrieved=2026-12-25`. Each file name starts with the
first 12 signs of its checksum, so a checksum in one of the tables leads to its file. Official public documents, for
checking only: no build reads them.

Not used: `umich_consumer_sentiment` (https://data.sca.isr.umich.edu/agreement.php). Free use is for university,
government and nonprofit researchers, or internal use without passing the data on. Do not store it before written
permission.

**Open question on the `fred_*` rows below.** The FRED terms (https://fred.stlouisfed.org/legal/, read 2026-12-24)
forbid, without written consent, storing FRED content and using it to develop software. They also say that series
marked public domain may be used without permission. The rows below describe the figures as public domain, which is
true of the figures and does not settle the terms of the service. The owner decides: ask for consent, or stop
storing FRED files. The 2028 plan does not need FRED.

## October 30 Extraction Rehearsal Intake (registered before use)

| dataset_id | Primary provider/source | Terms and permitted use | Coverage and gate |
|---|---|---|---|
| `state_results_rehearsal_2024` | State election authorities' own 2024 general-election releases: Massachusetts electionstats.state.ma.us contest CSVs; Wisconsin Elections Commission `WardbyWard_byCD_20241105.xlsx`; Missouri SOS `2024GeneralElection.pdf`; Montana `electionresults.mt.gov` statewide export. Exact URLs and SHA-256 in `reports/extraction_rehearsal_2026-10-30/summary.json` | Tier 0 public official aggregate results; cite each authority. Fetched only with an honest research user agent, certificate checks on, no block evaded (states that refuse automated clients are recorded as `blocked_manual_download`, not worked around). Raw files kept under `data/raw/source=state_results_rehearsal_2024/` (git-ignored) with manifests. | 2024 U.S. House and Senate, MA/WI/MO/MT. **Rehearsal only**: used to prove each state's parser reproduces the certified 2024 result (`state_extraction.reconcile`); never a 2026 observation and never written to the production capture directory. Montana's export is labelled unofficial: it tests the parser, not certification. |

## October 29 Texas Poll Cross-Check Intake (registered before use)

| dataset_id | Primary provider/source | Terms and permitted use | Coverage and gate |
|---|---|---|---|
| `texas_polls_2026_compiled` | Savepoint Analytics, hand-compiled from each pollster's own release (Emerson College Polling, Fox News Poll / Beacon Research & Shaw & Company, UH Hobby School of Public Affairs, Texas Public Opinion Research, UT/Texas Politics Project); exact URL per row in `data/reference/texas_polls_2026.csv` | Route approved by NE-000: topline facts only, cited per row with retrieval date, no release prose or crosstab tables reproduced. Tier 0 public aggregate; no respondent records. News coverage, aggregators and Wikipedia are **not** sources: a row enters only if its toplines, field dates, sample size and population were read on the pollster's own release. UT/Texas Politics Project waves are fielded by YouGov but published by UT, which states it makes results available for public use and states no data licence; the YouGov Public Data License restrictions (NE-000) attach to YouGov's own publications, so these rows are admitted and flagged for steward confirmation. | 2026 Texas U.S. Senate and governor, statewide. **Cross-check only**: averaged and shown beside the fundamentals band, never blended into it — no backtested poll/fundamentals weight exists, and pollster house effects are not estimated. Campaign-released or partisan-sponsored polls are excluded from the average. Rows lacking sample size, field dates or population on the original release are excluded and listed in the file header. Snapshot copied to `data/raw/source=texas_polls_2026_compiled/` with SHA-256 manifest. |
| `certification_calendar_2026` | Savepoint Analytics, compiled 2026-11-13 from each state's election authority (published 2026 calendar, or statute on an official legislature site); U.S. EAC February 2022 certification guide as fallback for HI, TN. Exact URL per row in `data/reference/certification_calendar_2026.csv` | Public official calendars and statutes; facts only, no personal data. Planning aid for when to look for certification. **Not** evidence of certification: `reported_certified` is what an official page said on the retrieval date, and a seat is certified in the ledger only through `capture_daily.py --certified STATE=<evidence URL>` | 50 states, one row each; 40 with a state date (33 high confidence), 10 blank where no official source fixes one (AR, DE, HI, MA, NH, OH, PA, RI, TN, WV). About 23 states' pages were read through search retrieval of the official page because direct fetch was blocked; recount thresholds in the note column were not re-verified against statute. Gate: `tests/data_quality/test_certification_calendar.py` |

## October 25 Manual Polling Archive Intake

Later October 25 review: the supplied `senate_polls(1).csv` has 40 answer rows for
20 early hypothetical **2026** questions, fieldwork through March 1, 2025, from a
March 6, 2025 archive capture. It is inspected but not ingested into a model. The agent
subsequently acquired the correct November 29, 2024 `senate_polls.csv` directly from
the registered publisher's Wayback URL: 2,628 rows, 1,142 questions, all cycle 2024.
This is the same approved source/terms route, not a new pollster feed. Preserve actual
HTTP retrieval (October 26 UTC, October 25 Vancouver), archive date and SHA-256
separately. Receipt: `reports/senate_poll_2024_acquisition_2026-10-25.json`.
Consolidated inventory and granularity: [Polling Data Guide](polling-data-guide.md).

Extends `538_race_poll_history` below before modeling use. The owner supplied four
unmodified candidate-poll CSVs downloaded from Internet Archive. Browser download
metadata identifies November 29, 2024 captures for both House files and Senate history,
but a November 2, 2021 capture for `senate_polls.csv`. The latter contains early 2022-cycle
polls, not 2024 Senate polling. Preserve every file, exact Wayback URL, archive timestamp,
SHA-256 and actual project-ingestion time. The original browser retrieval time is unknown;
do not substitute filesystem times or archive dates. Browser metadata is provenance
evidence, not independent verification of the archive server's bytes.

Same publisher, CC BY 4.0 attribution and Tier 0 aggregate-only research restrictions
apply. Retrospective numeric grades, poll scores and eventual outcomes are not polling
predictors. Candidate-answer rows require unique D/R pairs, question-level conflict
checks, valid field dates/sample sizes, ordinary November general-election rounds and
unambiguous structural joins to certified targets. Exclude explicitly hypothetical
matchups and unverified RCV/Louisiana rounds. `created_at` is database entry, not proven
publication; use its date only as an additional conservative availability exclusion.
Replace overlapping ratings office-cycles rather than append duplicate surveys or
backfill rejected candidate questions from the less informative ratings archive.
Historical publication, House-map and fundamentals-vintage gates remain unverified.
No change to the sealed forecast or promotion is authorized by this intake.

## October 23 Polling-Lean Research Intake

Owner/data steward: Alex Oswald. Registered before acquisition. This is a separate,
unpromoted research experiment; no September registration, source compilation or live
forecast parameter may be replaced. Specification: `docs/polling-lean-experiment.md`.

| dataset_id | Provider and scope | Governance and acceptance |
|---|---|---|
| `538_race_poll_history` | FiveThirtyEight public repository `https://github.com/fivethirtyeight/data/tree/master/pollster-ratings`, `raw_polls.csv`, README and repository LICENSE; separately archived House/Senate candidate-poll CSVs linked by `https://github.com/fivethirtyeight/data/tree/master/polls` | Tier 0 public aggregate poll toplines and professional candidate identities; CC BY 4.0 publisher compilation, attribution FiveThirtyEight, transformations identified. No respondent, voter or donor records. Preserve actual UTC acquisition time, exact URL, raw bytes and SHA-256. Do not use retrospective numeric ratings or embedded outcomes as predictors. Compare embedded outcomes with registered certified returns. The ratings archive selects late polls/top-two eventual finishers, approximates some sample sizes, and supplies median field dates rather than publication timestamps; it permits retrospective diagnostics only, never a claim of archived real-time availability. Candidate-poll files require question/answer deduplication, explicit stage/round and publication review before admission. New source providers/mirrors need their own provenance/terms review. Retain through post-election audit; raw research files remain ignored, not wholesale republished. |

Required historical feature vintages and exclusions remain independent gates: lagged
presidential references only; House lean must match the election's actual boundaries.
An outcome-derived previous House share is a separately labeled proxy, not presidential
lean. Unreconciled, independent/same-party, runoff and ranked-choice contests must not be
silently treated as ordinary two-party general elections. No YouGov-specific collection
or respondent data is authorized by this registration.

Acquisition outcome: the publisher ratings CSV (20,466 rows, congressional cycles
1998-2022), both codebooks and CC BY license were preserved with actual UTC dates and
SHA-256. The four documented candidate-poll CSV endpoints returned HTML, not usable
data. The derived study reconciles source shares against certified outcomes and records
all exclusions; 2024 coverage and real-time promotion remain blocked. See the exact
manual request in `docs/polling-lean-downloads.md` and the separate model card/report.

## October 22 Readiness Intake

Registered before acquisition. Owner/data steward: Alex Oswald. These checks do not
admit new forecast estimators or general-election outcomes.

| dataset_id | Provider and scope | Governance and acceptance |
|---|---|---|
| `state_canvass_readiness_2026` | Official election-authority results landing pages for all 50 states; exact URLs in `data/reference/results_sources_2026.csv`; EAC certification guidance and Louisiana election-round guidance | Tier 0 public operational facts; cite authority, retain dated local HTML and SHA-256, no wholesale redistribution grant assumed. A reachable landing page is NOT a tested 2026 feed or certification evidence. Derived inventory contains links/formats/status only. No voter or donor records. Retain through final audit. |
| `candidate_identity_2026` | Official congressional member biographies/home pages and House Clerk/Senate rosters; exact reviewed pairs in `data/reference/candidate_identity_2026.csv` | Tier 2 professional candidate-name identity only; no contact fields in derived data, no solicitation or targeting. Raw public pages remain ignored/nonredistributable. An alias needs a cited same-person finding; an explicitly distinct person must never inherit incumbency. Hash evidence and apply only on/after its review date. |

Existing `official_ballots_2026` registration extends to the remaining states' official
November 3 general-election lists, with exact URLs retained per snapshot. Primary
candidate lists, pre-primary placeholders and financial filings are not general ballots.
Existing pollster route permits additional original national releases, but a question
about preferred House control is not automatically equivalent to district vote intention.

| dataset_id | Provider and scope | Governance and acceptance |
|---|---|---|
| `fl_official_precinct_returns` | Florida DOS official 2020/2024 precinct ZIPs linked from https://dos.fl.gov/elections/data-statistics/elections-data/precinct-level-election-results | Tier 1 public aggregate research. Preserve county/precinct counts locally; public output only state/district aggregates, no tiny-cell exports. Exclude candidate voter-registration IDs and polling-location/contact fields from derived tables. Cite DOS, exact ZIP and definition vintage. No unrestricted raw redistribution assumed. Must conserve each major party's certified state total and prove election-vintage precinct assignment before any transfer admission. |
| `nc_official_precinct_geography` | NCSBE https://www.ncsbe.gov/results-data/voting-maps-redistricting and linked https://dl.ncsbe.gov/?prefix=ShapeFiles/Precinct/ | Tier 0 public election-administration geography for nonpartisan audit. Exact election-date vintage, polygon validity, CRS and precinct identifiers required; today's boundaries do not establish 2020/2024 boundaries. No voter registration or voter history files acquired. Cite NCSBE. Raw local research only pending explicit redistribution terms. |
| `nc_official_precinct_returns` | NCSBE https://www.ncsbe.gov/results-data/election-results/historical-election-results-data and linked `ENRS/2024_11_05/results_pct_20241105.zip` / `ENRS/2020_11_03/results_pct_20201103.zip` on the official dl.ncsbe.gov S3 bucket | Tier 1 public aggregate research, no personal voter records. Use published original administrative-precinct results, not noise-added precinct-sort totals, for certified-total checks. Do not reverse privacy noise or infer suppressed cells. County-level early/mail batches require measured allocation uncertainty. Preserve raw, dates and hashes; no tiny-cell public outputs or unrestricted raw redistribution. |

## October 21 Acquisition Outcomes

The October 20 registrations below preceded all new pulls. Current accepted-use status:

- House Clerk XML (published October 1) and seven states' official general ballots are
  snapshotted; derived tables contain professional names/parties/offices only. Raw
  documents with contact fields are Tier 2, ignored and not redistributed. Candidacy
  matching verifies 182 races; ten ambiguous given-name identities remain unknown.
- CD120 BEFs are acquired, with all nine redrawn states. Census notes Missouri BEFs
  were regenerated after the September 23 court order; older shapefiles may be stale.
  This is geography evidence, not a guarantee that no later court order exists.
- ALFRED exact-cutoff snapshots acquired for all three registered series. Income
  vintages before 2010 unavailable; no backfill. Release dates remain unknown where
  clipped point-in-time responses do not supply them. No macro model promoted.
- Kansas official workbook acquired/parsed, 105 counties. Exact D/R totals fall short
  17/27 votes. Suppressed/blank small-precinct rows remain missing, not inferred.
  Raw Tier 1 retained; no precinct-cell public export or congressional prior admitted.
- CC BY 538 historical toplines acquired: September 2020 rebuild timestamps limit them
  to retrospective diagnostics. DataHub poll-list CSV is quarantined for inconsistent
  field counts. Hand-compiled Marist/Emerson facts, original releases and publication
  dates are acquired; thin coverage and unidentified house effects prevent promotion.
- FEC October 21 totals originally contained candidate address fields in ignored raw
  payloads: those manifests are Tier 2/nonredistributable, not falsely Tier 0. Derived
  tables exclude contacts. New snapshot writes strip those fields before persistence;
  immutable originals are not edited to hide intake history. Aggregate endpoints only.
- GA-13 official workbook, GA-14 April 7 official API metadata/linked workbook and NJ-11
  official canvass reverified. NJ raw candidate-list PDF is Tier 2; only aggregate totals
  extracted. NJ's signal is excluded for unvalidated geographic baseline, not its outcome.

Source-specific hashes and substantive gates: `reports/refresh_2026-10-21/`.

## October 20 Intake and Vintage Policy

Owner/data steward: Alex Oswald. Register before acquisition; immutable dated raw snapshots,
SHA-256 manifests and explicit validation results are mandatory. Public professional ballot
facts exclude contact/address fields from derived tables; aggregate precinct votes remain
Tier 1 with no tiny-cell public exports. Restricted personal data is not acquired.

| dataset_id | Primary provider/source | Terms and permitted use | Coverage and gate |
|---|---|---|---|
| `census_cd120_bef` | U.S. Census Bureau, https://www.census.gov/geographies/mapping-files/2027/dec/rdo/120-congressional-district-bef.html | Public-domain federal aggregate geography; cite Census Redistricting Data Program, date and CD120 vintage. Tier 0. | Official 2026 whole-2020-block district equivalencies; nine redrawn states. Use October 6 regenerated package, not superseded Missouri map. Import text IDs, verify per-state coverage/unique block keys and 2020 block vintages. Does not supply election-vintage precinct boundaries or prove future litigation resolved. |
| `house_current_roster` | Clerk of the U.S. House, https://clerk.house.gov/xml/lists/MemberData.xml | Public federal professional officeholder facts, attribution House Clerk; extract names, district, state and party only, no contact fields. Tier 0. | Current voting-seat holder or explicit vacancy, distinct from 2024 winners. Require all 435 voting districts and dated snapshot; never backfill historical training from current roster. |
| `official_ballots_2026` | State election authorities; California https://media.sos.ca.gov/ ; Texas https://www.sos.texas.gov/elections/laws/2026-november-general-election.shtml ; NC https://www.ncsbe.gov/results-data/candidate-lists ; individual official URLs retained per snapshot/row | Public candidate-name, party and office facts for nonpartisan research, citation required. Do not republish whole source documents where no redistribution grant exists. No addresses, phones or email in modeling tables. | General-election ballots only, not filing lists or primary rosters. Require election date, office/district coverage, explicit completeness review and incumbent identity match before setting running=False from absence. |
| `fred_bea_income_vintages` | BEA via FRED/ALFRED https://fred.stlouisfed.org/series/A229RX0 | Public domain, citation requested by BEA/FRED. Tier 0; aggregate research only. API terms apply; never record API key in files/logs. | Monthly real disposable personal income per capita, chained dollars SAAR. 12-month growth ending at latest observation available at October 20 cutoff in each election year. Query realtime_start=realtime_end=cutoff. Missing historical vintage is missing, never filled from today's revised series. |
| `fred_bls_unemployment_vintages` | BLS via FRED/ALFRED https://fred.stlouisfed.org/series/UNRATE | Public-domain federal aggregate statistics, cite BLS/FRED; no personal data. | Monthly seasonally adjusted unemployment rate; 12-month percentage-point change as an alternative specification, not another freely selected predictor. Same fixed real-time policy as income. |
| `fred_bls_cpi_vintages` | BLS via FRED/ALFRED https://fred.stlouisfed.org/series/CPIAUCSL | Public domain, citation requested by BLS/FRED. | Monthly seasonally adjusted CPI-U; 12-month log growth as an alternative check. Never mix today's seasonal revisions into a past cutoff. |
| `ks_official_president_precinct_2024` | Kansas SOS https://sos.ks.gov/elections/24elec/2024-General-Election-President-Precinct-Level-Results.xlsx | Public official aggregate vote facts, cite Kansas SOS; raw local research snapshot, no unrestricted document redistribution assumed. Tier 1; public output at district/state level only. | All 105 counties. Explicit largest-county sheet transforms; reconcile presidential totals to certified state totals and require a documented precinct-to-district map before replacing any flagged CD input. |
| `538_generic_ballot_archive` | FiveThirtyEight https://github.com/fivethirtyeight/data/tree/master/congress-generic-ballot ; original publisher or attributed CC BY mirrors | CC BY 4.0 for publisher data; retain source attribution and indicate transformations. No new YouGov source ingestion. | Historical aggregate toplines/trendline, record which is actually acquired. Publisher averages cannot masquerade as poll-level samples or train pollster effects. Backtest whole held-out cycles at a fixed horizon. |
| `pollster_generic_ballot_compiled` | Original public Marist/Quinnipiac/Emerson releases, per-row URLs and retrieval/publication dates | Hand-compiled public aggregate facts under existing NE-000 route. No copied article prose, respondent data or automated YouGov collection. Cite pollster and sponsor; source restrictions remain binding. | National generic House ballot, not state/race polls; unique survey IDs, completed fieldwork AND published by cutoff. House effects estimated only from earlier-cycle evidence; unidentified effects remain explicit. |

**NE-004 fixed specification, before acquisition:** incumbent-party national House
two-party share = intercept + income growth + president_on_ballot + consecutive_terms.
Map to Democratic share only after prediction. Benchmark chronologically against
incumbent-share persistence and midterm-only history. Unemployment/inflation are separate
robustness fits with all results reported, not selected after looking at scores. Exclude
cycles lacking actual as-of vintages. Report residual/predictive sigma and effective cycle
count. 2026 remains cross-check only; do not precision-blend correlated evidence.

Snapshot rows retain observation month, requested data_vintage, known-since release date
where the API supplies it, and retrieval date separately. A requested vintage label is
not itself a release timestamp. No forward fill of missing economic observations.

## October 18, 2026 Forecast Refresh Sources

These Tier 0 sources are registered before acquisition. Owner/data steward: Alex Oswald.
Retain immutable, query-dated raw snapshots and SHA-256 manifests for reproducibility;
delete superseded derived tables by rebuilding, never by rewriting a source snapshot.
No donor, voter, campaign contact, or respondent records are acquired.

| dataset_id | Provider / source | Permitted use and attribution | Coverage / validation |
|---|---|---|---|
| `senate_current_roster` | U.S. Senate, https://www.senate.gov/legislative/LIS_MEMBER/cvc_member_data.xml | Official public federal officeholder facts; cite U.S. Senate and retrieval date. Extract name, state, class and party only; no contact fields in silver/gold. | All current Senate seats. Require 100 distinct state/class seats, two per state; unknown caucus requires a sourced resolution. This is a dated roster, never historical training evidence. |
| `fec_election_schedule_2026` | FEC, https://www.fec.gov/documents/5910/2026pdates.pdf | Official public federal election calendar; cite FEC. Derived factual register redistributable with attribution. | November 3, 2026 congressional contests; FL/OH Senate special elections require state writ corroboration. |
| `state_ballot_rosters_2026` | State election authorities, URLs per compiled row | Public candidate/ballot facts for nonpartisan aggregate research, with per-row source URL/retrieval date. No contact fields; source-specific restrictive terms require review. | General-election nominees and incumbent running/open status. Missing rows remain unknown. Filing is never treated as nomination. |
| `candidate_candidacy_announcements_2026` | Official Senate releases and original reporting by AP, WyoFile, Semafor; URLs per row | Extract only factual public-office candidacy decisions, with citation/retrieval date. Do not redistribute article prose, photographs, allegations or contact information. | Incumbent retirements/withdrawals and nominations. Announcements are evidence of a decision, not a complete official ballot list; uncovered races stay unknown. |
| `senate_caucus_119` | U.S. Senate, https://www.senate.gov/history/partydiv.htm | Official public party-division facts; cite U.S. Senate. Independents' affiliations must be cited separately from ballot party. | Current caucus reconciliation; no historical backfill from current affiliation. |
| `tx_tlc_vtd_2024` | Texas Legislative Council, https://data.capitol.texas.gov/dataset/vtds | Open official aggregate election geography and vote data for nonpartisan analysis; cite Texas Legislative Council, package vintage, and report caveat that allocated totals can differ slightly from certified results. No personal fields. | 2024 precinct boundaries and election data; block transfer and per-state total checks required. |
| `tx_tlc_vtd_2020` | Texas Legislative Council, https://data.capitol.texas.gov/dataset/vtds | CC BY, attribution Texas Legislative Council and 2020 vintage. Aggregate precinct geography only; public nonpartisan research. | Historical 2020 election precincts on 2020 Census geography, solely for transfer backtests. |
| `tx_tlc_plan_election_analysis` | Texas Legislative Council, https://data.capitol.texas.gov/dataset/planc2333 | Open official aggregate plan analysis; cite TLC and plan/report identifiers. Counts on a new map are allocated historical votes, not certified results for that map. | PLANC2333 district election analysis for 2024; require 38 districts and state-total reconciliation before use. |
| `tx_tlc_plan_c2333` | Texas Legislative Council, https://data.capitol.texas.gov/dataset/planc2333 | CC BY attribution to Texas Legislative Council; official enacted-plan geometry for nonpartisan analysis. | PLANC2333 boundaries for the registered TX_2025 plan; verify current legal status separately from geometric validity. |

_Last updated: 2026-10-18 (older source decisions retained below)_

This registry is the control document for every dataset acquired, downloaded, licensed, scraped, requested, or generated for the U.S. election analytics project. Populate this before or during ingestion so the project does not become an undocumented folder of CSVs.

---

## Status values

| Status | Meaning |
|---|---|
| `identified` | Source identified but not acquired |
| `requested` | Public-records/licensing request submitted |
| `acquired_raw` | Raw data downloaded/received, not validated |
| `profiled` | Basic row counts, fields, date ranges, geography assessed |
| `validated` | Totals and keys checked against source documentation or official benchmarks |
| `modeled` | Used in features/models |
| `published` | Used in public/client-facing outputs |
| `deprecated` | Replaced or no longer suitable |

---

## Sensitivity levels

| Sensitivity | Examples | Handling |
|---|---|---|
| `public_aggregate` | County returns, ACS tables, FEC candidate totals | Standard project storage |
| `public_microdata` | CES/Pew public-use survey files | Respect terms; no re-identification |
| `public_pii_restricted` | State voter files, donor names/addresses | Access controls, encryption, no unnecessary exports |
| `licensed_confidential` | Vendor voter files, ad intelligence, polling microdata | Contract-specific controls |
| `client_confidential` | Campaign CRM, canvass/call/text/donor data | Strict separation by client; least-privilege access |
| `derived_safe` | Aggregated features, district-level estimates | Check minimum cell sizes and license terms |

---

## Registry schema

| Field | Description |
|---|---|
| `dataset_id` | Stable snake_case identifier |
| `dataset_name` | Human-readable dataset name |
| `provider` | Organization/vendor/source |
| `source_url` | Landing page/API/public-records source |
| `access_type` | Open, free account, public-records request, licensed, client-provided, derived |
| `status` | One of the status values above |
| `sensitivity` | One of the sensitivity levels above |
| `geography` | Finest reliable geography |
| `unit_of_observation` | Row meaning: voter, respondent, precinct, county, candidate, contribution, ad, etc. |
| `time_coverage` | Years/dates covered |
| `update_cadence` | Static, annual, biennial, daily, live, election-cycle, unknown |
| `format` | CSV, Parquet, JSON, API, PDF, shapefile, GeoJSON, database, etc. |
| `raw_storage_path` | Location of immutable raw data |
| `processed_storage_path` | Location of cleaned/standardized data |
| `license_terms` | Link or short summary of permitted use |
| `primary_keys` | Candidate keys / composite keys |
| `join_keys` | Geography, candidate ID, FEC ID, precinct ID, GEOID, etc. |
| `validation_checks` | Totals, row counts, official benchmarks, schema tests |
| `known_limitations` | Missing states, lag, sample bias, nonrepresentative cells, etc. |
| `owner` | Person responsible |
| `next_action` | Next step |

---

## Initial registry table

> **Live-acquisition status (2026-08-25).** The earlier note here claimed the real
> snapshots would land by re-running the builds in a networked environment "with no code
> changes". That was **wrong**, and the actual state is recorded below. Every endpoint was
> re-verified against the live sources on 2026-07-31; the fixes are in `data/acquire.py`,
> `data/medsl.py`, `data/acs.py`, and `geography/tiger.py`.
>
> - **All three MEDSL series now cover 1976-2024** (previously 1976-2020 / 1976-2022), so
>   the 2024 presidential cycle is available for backtesting.
> - **MEDSL Senate is validated** (3,749 silver rows, 860 races, 1976-2024,
>   **0/860 vote-total reconciliation mismatches**). Its 2022 Alabama, Arizona, and Ohio
>   general-election totals also match the FEC's certified-results workbook exactly.
> - **MEDSL President and House are behind a Harvard Dataverse guestbook** that the access
>   API refuses. They are a documented, checksum-verified **one-time manual download**
>   (`pipelines/README.md`), not an automated pull. **Both landed 2026-08-31** — president
>   md5-verified against the published checksum, house size-verified — so no source is
>   synthetic any more and the SYNTHETIC banner no longer appears in any report.
> - **The house file is comma-separated despite its `.tab` name.** Dataverse serves both an
>   original and an ingested representation; `expected_size` was recorded from the original.
>   The parser now confirms the delimiter from the file's header rather than its extension.
> - **One race (Maine 2 in 2018) is quarantined** for failing vote-total reconciliation, with a
>   documented exclusion, a reason in `data/silver/quarantined_races.csv`, and a sensitivity
>   test in the forecast report. Until October 7, 2026 it was 34 races (0.274%), most
>   of them only because the printed total left out blank ballots that the rows hold.
> - **Rows of blank, void, over- and undervoted ballots are not votes** (since 2026-12-24). The
>   labels are listed in `data/ballot_labels.py`. Silver marks each row in `ballot_kind`
>   (`vote`, `no_vote`, `doubtful`); the race table counts these ballots in `no_vote_ballots`
>   and leaves them out of totals, shares, runner-up and contested flag. Rows that mix blank
>   ballots with write-ins stay in the totals and are counted in `doubtful_votes`. An unlisted
>   label of this kind stops the build ([data peculiarities](data-peculiarities.md#blank)).
> - **A row that names nobody makes no race contested** (since 2026-12-24,
>   `data/medsl.py`). 106 House races with one named candidate lost the mark. Every
>   one was looked up; the pages stand in
>   `reports/history_corrections_2026-12-24_one_name_races.csv` ([data
>   peculiarities](data-peculiarities.md#one-name)).
> - **Wrong vote figures and write-in marks are corrected from official documents** (since
>   2026-12-24): `data/reference/vote_corrections.csv`, 18 lines for seven contests (Senate
>   in Wyoming in 1978, California 36 in 1992, Pennsylvania 3 in 1998, Virginia 9 in 2002,
>   Arizona 6 in 2006, President in the District of Columbia in 2020, Maine 2 in 2022), read by `data/vote_corrections.py`. Each
>   line holds the value of the source, the printed value, document, page and checksum. The
>   build stops if the source no longer holds the old value ([data
>   peculiarities](data-peculiarities.md#wrong-rows)).
> - **Only a named person can win, and the last round decides** (since 2026-12-24,
>   `features/winners.py`). The race table, the sitting members of the history and the 2026
>   list of seats use the same rule. A contest led by a row of unnamed votes stops the build.
> - **Missing and wrong party labels are corrected from official documents** (since
>   2026-12-24): `data/reference/party_label_corrections.csv`, 14 candidates in ten races, with
>   the document, page and checksum for each. One of them, Texas 22 in 2006, is marked
>   `judgement`: no document prints a party for her in that contest. The table also lists 16
>   strong candidates who were looked up and are left as filed. The documents are the Clerk of
>   the House's "Statistics of the Congressional Election", the Federal Election Commission's
>   "Federal Elections" and two statements of candidacy filed there, all public records of the
>   United States government. The two statements hold home addresses, so they are kept outside
>   git and no address is copied. A strong candidate without a party who is not listed stops
>   the build ([data peculiarities](data-peculiarities.md#labels)).
> - **Sitting members are found under another name** (since 2026-12-24) by the written rule in
>   `features/same_person.py` and by `data/reference/sitting_member_decisions.csv`, 484 cases
>   that were looked up: 446 the same person, 37 another one, and one member who had died before
>   the election (Paul Wellstone, 2002). The evidence is the candidate number in the stored
>   files of the Federal Election Commission (`source=fec_api`); one case of 1978 rests on a
>   page of the House historian, and that of 2002 on the books of the commission and of the
>   Clerk of the House. `incumbent_match` in the incumbency tables says `exact`, `by_rule` or
>   `looked_up`. `data/gold/open_seats_to_check.parquet` lists the open seats with a candidate
>   of the same surname: 37, of which 36 are known to be another person and one is the member
>   who had died. The rule was checked against the public list of members of Congress at
>   `unitedstates.github.io/congress-legislators` (public domain; two files fetched 2026-12-24,
>   SHA-256 `fe721d14f7a1...` and `bb62b4e82121...`). That list is a check, not an input ([data
>   peculiarities](data-peculiarities.md#incumbents)).
> - **A member who runs for the other large party counts for the party on today's ballot**
>   (since 2026-12-24). `incumbent_party` holds it, and the new column `last_win_party` keeps
>   the party of the last win ([data peculiarities](data-peculiarities.md#party-changers)).
> - **The tables of October are kept by checksum.** The panels behind the forecast of October
>   29 exist only as files outside git, and a new build writes other ones.
>   `scripts/build_registered_comparators.py` therefore looks for its inputs by checksum, first
>   in the usual place and then in a frozen copy (`--frozen-copy`, by default
>   `data/raw/_backups/gold_and_silver_before_history_corrections_2026-12-24`). The two tables behind
>   the sealed forecast are kept in `data/raw/_backups/sealed_panels_2026-11-03`; give that
>   folder with `--sealed-panels`. Eight other
>   scripts of October do not check. Run after a new build, they mix the corrected history into
>   dated work. **Do not run them for October again:**
>   - Three always write into a folder of October. `evaluate_full_chamber.py` and
>     `audit_map_transfers.py` write into `reports/refresh_2026-10-21`,
>     `audit_priority_transfers.py` into `reports/refresh_2026-10-22`.
>   - Five write under the date given with `--as-of`: `refresh_2026.py`, `project_2026.py`,
>     `scenario_south_texas.py`, `texas_context.py` and `poll_cross_check_texas.py`. The first
>     two take the present day if none is given; the other three ask for one. With a date in
>     October they write over what is stored for that day, also in sealed folders such as
>     `reports/refresh_2026-10-29` and `reports/scenario_south_texas_2026-10-29`.
>   - `refresh_2026.py` also writes files without a date, whatever date is given: the three
>     panels in `data/gold` (`presidential_panel`, `house_panel`, `senate_panel`) and
>     `data/reference/special_elections_2025_2026.csv`.
> - **MEDSL's `-1` is a 'not reported' sentinel, not zero.** It marks unopposed candidates in
>   states that elect without placing the race on the ballot. Those races keep their winner
>   and are flagged uncontested; the vote counts are null.
> - **Census ACS is validated** (key supplied 2026-08-03; vintage 2023, 52 state rows,
>   0 nulls). California, New York, and Texas population estimates match published
>   B01003 values exactly.
>   A keyless request returns HTTP 200 with an HTML "Missing Key" page, so response bodies
>   are validated before landing in `data/raw`.
> - **A Dataverse API token does not unlock the guestbook.** Verified 2026-08-03 with a
>   valid authenticated token, including `gbrecs=true`: still HTTP 400. The president and
>   house files require a browser guestbook response, once.
> - **TIGER is validated** for vintage 2024: 56 state/territory features, 3,235
>   counties/equivalents, and 440 congressional districts, with valid geometry, CRS,
>   present/unique GEOIDs, raw archive inventories, and manifests. Congressional
>   districts ship one zip per state, not as a national file.
>
> **Gubernatorial returns (added 2026-09-01).** An earlier note in this project claimed
> MEDSL publishes a gubernatorial returns dataset that simply had not been ingested. That
> was **wrong**. MEDSL publishes no multi-decade governor series comparable to its
> president/senate/house files. What exists, verified against the live Dataverse API:
>
> - **2016:** `State Office-Level Returns 2016` — state-level, CC0, and its variable list
>   is our exact silver schema including `candidatevotes`/`totalvotes`. **Guestbook-gated**
>   like president and house, so it is a one-time manual download. Note the API reports
>   `guestbook: false` and `restricted: false` for this dataset while the download still
>   returns HTTP 400 — the gate is not visible in metadata, same as the other two.
> - **2018-2024:** precinct-level, one file per state, ~2.5 GB per cycle, vote column named
>   `votes`. Requires aggregation to statewide totals.
> - **Neither** of the two obvious "governors" datasets on Dataverse (Kaplan, Klarner)
>   contains vote totals; both are officeholder/characteristics files.
>
> The Dataverse search API returns **HTTP 403 to a default Python user-agent**; it works
> with the project `USER_AGENT` from `data/acquire.py`.

> Use **`ep-build-p0 --require-live` / `ep-build-p1 --require-live`** for any run whose
> numbers will be published: it fails loudly instead of silently substituting synthetic
> fixtures. Flip a row to `validated` only after a `--require-live` run covers it.

| dataset_id | dataset_name | provider | access_type | status | sensitivity | geography | unit_of_observation | time_coverage | priority | next_action |
|---|---|---|---|---|---|---|---|---|---:|---|
| `mit_us_president_returns` | U.S. President 1976-2024 Returns (`medsl_president_1976_2024`) | MIT Election Data and Science Lab | Open, **guestbook-gated** (Harvard Dataverse doi:10.7910/DVN/42MVDX) | **validated** (manual snapshot 2026-08-31, md5-verified; 4,775 silver rows; reconciles after quarantine) | public_aggregate | State | Race/candidate result | 1976-2024 | High | One-time manual download per `pipelines/README.md`, then `ep-build-p0 --require-live` |
| `mit_us_senate_returns` | U.S. Senate 1976-2024 Returns (`medsl_senate_1976_2024`) | MIT Election Data and Science Lab | Open (Harvard Dataverse doi:10.7910/DVN/PEJ5QU) | **validated** (3,749 rows / 860 races; totals reconcile 860/860; AL/AZ/OH 2022 totals match FEC) | public_aggregate | State | Race/candidate result | 1976-2024 | High | Extend official spot-checks across cycles during model validation |
| `mit_us_house_returns` | U.S. House 1976-2024 Returns (`medsl_house_1976_2024`) | MIT Election Data and Science Lab | Open, **guestbook-gated** (Harvard Dataverse doi:10.7910/DVN/IG0UN2) | **validated** (manual snapshot 2026-08-31, size-verified; 32,141 silver rows; reconciles after quarantine) | public_aggregate | Congressional district | Race/candidate result | 1976-2024 | High | One-time manual download (tab-separated) per `pipelines/README.md`, then `ep-build-p0 --require-live` |
| `medsl_state_office_2016` | State Office-Level Returns 2016 (incl. governor) | MIT Election Data and Science Lab | Open **CC0**, but **guestbook-gated** (doi:10.7910/DVN/XSOFHD) | **acquired_raw + profiled** 2026-09-01 (manual guestbook download; 66 governor rows / 12 states, plus ~12.4k state-legislative rows) | public_aggregate | State | Race/candidate result | 2016 only | High | **One-time manual download** to `data/raw/source=medsl/dataset=governor/manual/stateoffices2016.tab`, then wire a `MedslSource`. Schema is our exact silver layout (`office, candidate, party, candidatevotes, totalvotes, stage, special, writein, mode`). `office` values unconfirmed — verify GOVERNOR is present on first download. |
| `medsl_precinct_by_state` | Precinct-Level Returns by Individual State, 2018/2020/2022/2024 | MIT Election Data and Science Lab | Open (doi:10.7910/DVN/NVQYMG, NT66Z3, UYQIEP, NYTPDU) | **acquired_raw + profiled** 2026-09-01 for 2020 and 2024 (53 + 50 state files, 5.3 GB; governor in 11 states each). 2018/2022 download pending | public_aggregate | Precinct | Precinct/candidate result | 2018, 2020, 2022, 2024 | Medium | Only route to governor returns for 2018-2024. ~53 files/cycle, **2.5 GB for 2022 alone**; vote column is `votes`, not `candidatevotes`. Needs precinct→state aggregation. 2022 filenames say `local`, so confirm statewide offices are included before committing to it. **Per-state coverage defects found 2026-10-02 while reconciling CD baselines** (`tests/data_quality/test_cd_baseline_reconciliation.py`): (a) **Indiana 2020 is incomplete at source** — 53 of 92 counties, 2,149,019 of ~3,030,000 presidential votes, and the gap is disproportionately Republican (Trump 1,168,807 of a certified 1,729,519; Biden 937,215 of 1,242,416). It fails the reconciliation gate and must not be used for 2020 district baselines; re-download or substitute before any use. (b) **North Carolina 2020 ships twice** — `2020-nc-precinct-general.csv` and a `-sorted` re-cut whose finer mode breakdown totals 5,548,545 against a certified 5,524,802. The canonical file reconciles exactly; the variant is excluded by `governor.REDUNDANT_STEM_MARKERS`. Since 2026-12-24 `build_governor` also stops when a state arrives in two files. The stored `governor_county_returns.parquet` of 2026-09-04 still holds the state twice until it is built again; a build on 2026-12-24 gives the certified 2,684,292 Democratic votes and changes no other row. (c) **Fusion voting is per state** — New York reports a candidate's Working Families and Conservative lines as separate rows with `party_simplified = OTHER`, so classifying by party label alone discarded 386,627 Biden and 296,360 Trump votes and recovered 92.2% of New York's certified two-party vote. `features/cd_baseline._major_party` now propagates a major-party label by candidate. (d) **A single-district state's district label changes between drops** — the 2020 files write Alaska, Delaware, Vermont and Wyoming as district `000`; the 2024 files write `STATEWIDE` (AK, VT) or `AT-LARGE` (DE, WY). Parsing the field as a number dropped seven states out of the 2024 national build while every other state reconciled; `cd_baseline.AT_LARGE_LABELS` maps them to 0, the convention the rest of the stack uses. (e) **Louisiana 2024 and Kansas 2024 are incomplete at source** — Louisiana's file carries 1,038,976 presidential votes against ~1,975,375 certified (its six districts recover 49–57% of their certified House vote) and Kansas has no 2024 file in the drop at all. Both are flagged, not used. (f) **Oklahoma 2024 omits its 3rd district's House race**, so no precinct in a county wholly inside OK-03 can be resolved and 191,273 presidential votes are reported unallocatable — which biases the state's recovered share toward the Democrats (0.339 against a certified 0.3253) because OK-03 is its most Republican seat. Flagged; a fix needs the district's own boundary, not an inference. (g) **New Jersey 2024 mixes two geographic levels** — Bergen County publishes 562 real precinct rows (`Allendale 1`, `Allendale 2`, …) carrying mode breakdowns and a matching `TOTAL`, **plus** 144 municipality rows (`Allendale`, `Allendale Provisional`) carrying only a `TOTAL`: the same 241,958 votes a second time. The state lands **+13.4%** over its certified two-party total while its *share* is within 0.4%, so a share-only gate passes it. Flagged `fails_vote_total`, never de-duplicated: the only structural discriminator is "a key with a `TOTAL` and no breakdowns in a county where other keys have both", and a genuine small precinct whose votes all arrived by one mode would match that rule and be deleted. (h) **Indiana 2024 is +5.1% over its certified two-party total** at a share of 0.4037 against 0.4035 — another proportional defect only the total check can see. (i) **A runoff is a separate contest and the flag for it was being discarded.** Louisiana's 2002 5th district ran an all-party primary in October and a runoff in December, both under `stage = GEN`. The file's `runoff` column separates them perfectly — seven candidates to 184,657 and two to 172,462, each matching its own reported total exactly — but neither `_race_id` nor `collapse_vote_modes` used it, so the rounds were merged and the race summed 357,119 against 184,657. **No new data was needed; a column that was already read was being thrown away.** Fixed 2026-10-07, and it matters forward because `score_preregistration` registered the rule that Georgia and Louisiana can run to a December runoff. (j) **Maine 2018's 2nd district candidate votes are wrong at source and the correct numbers are public.** MEDSL reports Golden 139,231 and Poliquin 136,326, summing to 275,557 against its own `totalvotes` of 281,371. The certified final-round result is **Golden 142,440 and Poliquin 138,931**, which sums to exactly 281,371 — so MEDSL's total is right and its candidate figures are short by precisely the 5,814 gap, matching neither round 1 nor the final round. Alaska's ranked-choice races reconcile exactly (2022 and 2024, five candidates), so this is specific to this row rather than inherent to ranked-choice reporting. It is the **last remaining quarantined race** of 12,392. Resolving it needs a decision, not data: see the note below. (k) **Early/absentee granularity varies by state and cycle** — VA/GA/MI/CO/NV/FL/PA/WI 2024 report one `TOTAL` per precinct, while AZ and NC 2024 break out early voting per precinct and VA/AL/WA 2020 report it only county-wide. County-wide blocks are allocated within their county by `features/cd_baseline.allocate_within_county`; the error that introduces is measured in `reports/cd_allocation_backtest.json`. |
| `kaplan_us_governors` | United States Governors 1775-2020 | Jacob Kaplan (Harvard Dataverse doi:10.7910/DVN/RYY3OW) | Open **CC BY 4.0**, ungated | profiled 2026-09-01 (12,345 x 5 downloaded and inspected) | public_aggregate | State | Governor-year officeholder | 1775-2020 | Low-Medium | **No vote totals** — `governor, state, time_in_office, party, year`. Useful for incumbency/party-control features, not for a vote-share baseline. Attribution required (CC BY). |
| `klarner_governors` | Governors Dataset | Carl Klarner (Harvard Dataverse doi:10.7910/DVN/PQ0Y1N) | Open **CC0**, ungated | profiled 2026-09-01 (4,600 x 81 downloaded and inspected) | public_aggregate | State | Governor-year characteristics | 1925-2016 | Low-Medium | **No vote totals.** Carries term limits, lame-duck status, years served, `state_midterm_penalty`, party control — good governor-model covariates. |
| `klarner_state_leg_returns` | State Legislative Election Returns, 1967-2016 | Carl Klarner (Harvard Dataverse doi:10.7910/DVN/3WZFK9) | Open | identified 2026-09-01 — **not yet inspected** | public_aggregate | State-legislative district | Race/candidate result | 1967-2016 | Medium | Candidate source for backlog SL-001, which currently has none. Verify columns and vote coverage before relying on it. |
| `mit_precinct_project` | Precinct-Level Election Results | MIT Election Data and Science Lab | Open | identified | public_aggregate | Precinct / county / state | Precinct result | Varies by state/year | High | Identify target states and available cycles |
| `openelections_results` | OpenElections Results | OpenElections | Open | identified | public_aggregate | State/county/precinct depending repo | Race result | Varies | High | Clone target-state repos |
| `census_acs_5yr` | ACS 5-Year Estimates | U.S. Census Bureau | Open API, **key required** | **validated** (vintage 2023; 52 rows, 0 nulls; CA/NY/TX match B01003) | public_aggregate | Block group and above (state ingested first) | Geography-variable estimate | Rolling 5-year (default vintage 2023) | High | Extend below state and carry margins of error |
| `census_cvap` | Citizen Voting Age Population Special Tabulation | U.S. Census Bureau | Open | identified | public_aggregate | Block group and above | Geography-race/ethnicity estimate | ACS 5-year vintages | High | Download latest and target-cycle vintages |
| `census_tiger_cd` | Congressional District / State / County TIGER Boundaries | U.S. Census Bureau | Open | **validated** (2024: 56 state/territory, 3,235 county, 440 CD features; geometry/CRS/GEOIDs pass) | public_aggregate | State / county / congressional district | Geometry | By Congress/year | High | Add vintage-aware district crosswalks |
| `fec_federal_elections_2022` | Federal Elections 2022 certified-results workbook | Federal Election Commission | Open | **validated** (validation-only benchmark; AL/AZ/OH Senate totals extracted) | public_aggregate | State | Candidate/race result | 2022 | High | Retain as an independent benchmark and extend sampled states/cycles |
| `public_poll_toplines` | Governed public presidential poll toplines | Mixed public pollster releases | Manual public-release collection | profiled (schema, validation, averaging, and lineage built; no real snapshot registered) | public_aggregate | State (v0) | One poll/race topline | Historical/current | High | Register row-level sources and terms, then run `ep-build-p2 --polls <csv>` on held-out historical cycles |
| `special_elections_compiled` | Hand-compiled special-election results 2025-2026 | Savepoint Analytics (compiled from state election boards + published trackers) | Derived / manual compilation | schema + validation built 2026-09-01; **no rows entered yet** | public_aggregate | State-legislative or congressional district | One special election | 2025-2026 | High | Compile per `docs/special-elections-sourcing.md`. Every row requires `source_url`, `retrieved_on`, and `baseline_source` or validation rejects it — there is no upstream checksum for hand-entered data. Feeds the national-environment estimate that P1-004 cannot supply for the 2022 plan era. |
| `ballotpedia_api` | Ballotpedia Data Client API | Ballotpedia | **Licensed, quote-on-request** | identified 2026-09-01 — **pricing not published**; terms not yet read | public_aggregate | District / candidate / officeholder | Varies by endpoint | Current + historical | Medium-High | Only complete source for specials *and* primary nominees. `developer.ballotpedia.org` documents geographic, ballot-measure, and bulk-data endpoints but publishes no rate card. `ballotpedia.org` returns HTTP 202 with an empty body to automated requests — **scraping is blocked and out of scope**; use the paid API under agreement or not at all. Human must read the Terms of Use (GitBook SPA, not machine-readable) before any commitment. |
| `downballot_split_ticket` | The Downballot / Split Ticket special-election trackers | The Downballot; Split Ticket | Open web (articles + spreadsheets) | identified 2026-09-01 (reachability confirmed; formats not inspected) | public_aggregate | District | One special election, with presidential baseline | 2025-2026 | High | Source for `baseline_dem_share` — they publish district presidential baselines this repo cannot compute below the congressional district. Cite per row. Free to read; The Downballot has a paid tier. |
| `mcdonald_pvld` | Presidential Vote within Legislative Districts | Michael P. McDonald (Harvard Dataverse doi:10.7910/DVN/24655) | Open **CC0** | identified 2026-09-01 — metadata read, files not downloaded | public_aggregate | State legislative district | District-cycle presidential vote | pre-2014 vintage | Low-Medium | Would close the district-baseline gap, but **released 2014-02-04**, so it predates both the 2012 and 2022 state-legislative redistricting rounds and cannot serve as a 2024 baseline. Useful for historical calibration of the overperformance metric only. |
| `rdh_precinct_boundaries` | Precinct Boundaries and Election Results | Redistricting Data Hub | Open with account/terms | identified | public_aggregate | Precinct | Geometry/result | Varies | High | Register/review terms and download target states |
| `fec_api` | FEC API Data | Federal Election Commission | Open API, **key required** (api.data.gov) | identified — **now on the critical path** | public_aggregate/public_pii_restricted | Candidate/committee/contributor geography | Contribution, disbursement, filing | Current + historical | High | Needed to fill `incumbent_status` and candidate rosters in `data/gold/race_universe_2026.parquet` (P0-001 ships the seat list without them) and for F-004/F-005. Obtain key, register permitted use, then build the filings join. Contributor fields are Tier 2: aggregate-only, never for solicitation. |
| `fec_bulk` | FEC Bulk Data / Raw .FEC Files | Federal Election Commission | Open | identified | public_aggregate/public_pii_restricted | Candidate/committee/contributor geography | Filing/transaction | Historical/current | Medium | Decide API vs bulk warehouse strategy |
| `ces_cumulative` | CES Cumulative File | Cooperative Election Study | Free account / Dataverse | identified | public_microdata | State/CD/ZIP/imputed county FIPS depending file | Respondent | 2006–2024 | High | Download and profile geography variables |
| `ces_current_cycle` | CES Current Election-Year File | Cooperative Election Study | Free account / Dataverse | identified | public_microdata | State/CD/ZIP depending release | Respondent | Current cycle | High | Monitor release schedule |
| `pew_atp` | American Trends Panel Datasets | Pew Research Center | Free account | identified | public_microdata | Public detailed geography masked | Respondent | 2014+ | Medium | Download election/validated-voter waves |
| `ap_votecast_puf` | AP VoteCast Public-Use Files | AP-NORC | Registration/terms | identified | public_microdata | State/national depending release | Respondent | 2017–2024 | Medium | Download latest PUF and codebook |
| `anes_public` | ANES Public-Use Data | ANES | Open | identified | public_microdata | State/CD/region typical | Respondent | Long historical | Medium | Download 2020/2024 and time-series files |
| `anes_restricted_geocodes` | ANES Restricted Geocode Files | ANES/ICPSR | Restricted application | identified | licensed_confidential | County/ZIP/tract depending study | Respondent geocode | Study-specific | Low-Medium | Decide whether restricted access is worth application |
| `nationscape` | Democracy Fund + UCLA Nationscape | Voter Study Group/UCLA | Free account/terms | identified | public_microdata | County/CD/city broad coverage | Respondent | 2019–2021 | Medium | Download for 2020 validation/MRP experiments |
| `prri_ava` | American Values Atlas / Religion Estimates | PRRI | Open/tools/data varies | identified | public_aggregate | State/county modeled | Geography estimate | Multi-year | Medium | Identify downloadable datasets and terms |
| `eac_eavs` | Election Administration and Voting Survey | U.S. Election Assistance Commission | Open | identified | public_aggregate | State/local jurisdiction | Election admin record | Biennial federal cycles | Medium | Download latest CSV/codebook |
| `uf_early_vote` | Early Vote / Turnout Data | UF Election Lab | Open | identified | public_aggregate | State/county/party/demographic where available | Aggregate count | Current/historical election cycle | Medium | Review current-cycle availability and fields |
| `voteview_nominate` | Voteview NOMINATE Data | Voteview | Open | identified | public_aggregate | Legislator/roll call | Member-vote/score | Historical/current Congress | Medium | Download members, votes, scores |
| `dime_cfscores` | DIME / CFscores | Stanford | Open/academic | identified | public_aggregate/public_microdata | Candidate/donor/committee | Contribution/network score | Historical | Medium | Download latest version and documentation |
| `meta_ad_library` | Meta Ad Library API | Meta | API/terms | identified | public_aggregate | Ad/page/location demographics ranges | Ad | Current + archive subject to retention | Medium | Create app/access and test query volume |
| `google_political_ads` | Google Political Ads Transparency Dataset | Google | Open / BigQuery | identified | public_aggregate | Advertiser/ad/region | Ad | Archive window | Medium | Connect BigQuery and inspect U.S. fields |
| `fcc_political_files` | FCC Political Files | FCC | Open web/PDF | identified | public_aggregate | Station/order/file | PDF/order record | Current + historical depending station | Medium | Build scraper/parser only after target races selected |
| `campaignview` | CampaignView House Candidate Websites | Academic dataset | Open | identified | public_microdata | Candidate/district | Platform point/biography | 2018–2022 | Medium | Download and map candidate IDs to FEC/results |
| `web_scores` | WEB-Scores | GitHub | Open | identified | public_aggregate | Candidate/district | Ideology/position score | 2018–2022 | Medium | Validate methodology and merge to CampaignView |
| `state_voter_file_target_state` | Target-State Official Voter File | State election authority | Public-records request / restricted | identified | public_pii_restricted | Individual voter/precinct/address | Registered voter | Current + vote history | High | Pick target state and review legal requirements |
| `ap_elections_api` | AP Elections API | Associated Press | Licensed | identified | licensed_confidential | Race/reporting unit | Live result | Live/certification | Medium | Defer until live newsroom product is justified |
| `commercial_voter_file` | Commercial National Voter File | L2/Catalist/TargetSmart/Data Trust/i360 | Licensed | identified | licensed_confidential | Individual voter/household | Voter | Current + historical snapshots depending vendor | Medium-High | Choose vendor based on client segment and budget |
| `adimpact` | AdImpact Political Ad Intelligence | AdImpact | Licensed | identified | licensed_confidential | Ad/market/race/sponsor | Ad occurrence/spend/creative | Current + historical | Medium | Defer until paid-media analytics is in scope |
| `statcast_public` | MLB Statcast Search CSV | MLB Baseball Savant | Open web CSV | identified | public_aggregate | Pitch/play/player/game | Pitch/event | 2008+ with feature caveats | Low | Keep as cross-domain pipeline reference, not election input |

---

## RD-003 geographic-reconciliation sources (registered 2026-09-30, before use)

`docs/redistricting-change-plan.md` makes registration a **hard gate**: P.L. 94-171
population, block-assignment files, and one precinct-boundary source must be registered
before any transfer code runs. These are the profiles. Nothing below has been downloaded
yet — status is `registered`, not `validated` — and `features/plan_transfer.py` refuses to
run against an unregistered source.

These three answer different questions and must not be conflated. P.L. 94-171 says **how
many people** live in a block. BAFs say **which district** a block is in. Precinct
boundaries say **how people voted** in an area that matches neither. The transfer is the
join across all three, and its confidence components exist because that join is lossy.

### `census_pl94171_2020`

| Field | Value |
|---|---|
| Owner / URL | U.S. Census Bureau · <https://www.census.gov/programs-surveys/decennial-census/about/rdo/summary-files.html> |
| Legal basis | U.S. Government work, **public domain** (17 U.S.C. §105). No licence required. |
| Permitted use | Unrestricted, including redistribution and derived products. |
| Prohibited use | None by licence. Census confidentiality protections (differential privacy in 2020) mean block counts are **noisy by construction** — see the caveat below. |
| Coverage | Census block · 2020 decennial · total population, voting-age population, race/ethnicity (P.L. tables P1–P4) |
| Sensitive fields | None at the published level. Block-level race data is Tier 1: public but sensitive, so small-cell results are suppressed in reporting. |
| Privacy tier | 1 (public but sensitive aggregate) |
| Attribution | "U.S. Census Bureau, 2020 Census P.L. 94-171 Redistricting Data Summary File." |
| Retention / deletion | Snapshot retained with checksum under `data/raw/source=census_pl94171/`; deletable at will (reacquirable). |
| Cost | Free |
| Status | **registered** — not yet acquired |

> **The 2020 file is differentially private.** Block-level counts carry injected noise and
> do not necessarily sum consistently across geographies. For allocation weights this is
> tolerable — errors are small relative to block size and partly cancel on aggregation —
> but it is a real error source and belongs in the transfer's stated uncertainty, not
> treated as ground truth. Use VAP rather than total population where the question is
> electoral.

### `census_baf_2020`

| Field | Value |
|---|---|
| Owner / URL | U.S. Census Bureau Block Assignment Files · <https://www.census.gov/geographies/reference-files/time-series/geo/block-assignment-files.html> |
| Legal basis | U.S. Government work, **public domain**. |
| Permitted use | Unrestricted. |
| Prohibited use | None by licence. |
| Coverage | Census block → congressional district, per state, per plan vintage |
| Sensitive fields | None — a crosswalk, no population or behaviour |
| Privacy tier | 0 (public aggregate) |
| Attribution | "U.S. Census Bureau Block Assignment Files." |
| Retention / deletion | `data/raw/source=census_baf/`, checksummed, per plan vintage |
| Cost | Free |
| Status | **registered** — not yet acquired |

> **Census publishes BAFs for plans it has ingested, which lags mid-decade redraws.** For
> the nine states that redrew for 2026 the authoritative assignment may only exist as a
> state legislative or court-published file. The register's `baf_url` column is empty on
> every row precisely because this is unresolved; filling it is RD-003's first collection
> task, and a state-published BAF must be registered individually before use.

### `rdh_precinct_boundaries`

Already present in the table above as `identified`; promoted to **registered** here because
its terms carry obligations the one-line row cannot hold. Full text captured at
`docs/terms_and_conditions/redistricting-datahub-data-download.md`.

| Field | Value |
|---|---|
| Owner / URL | Redistricting Data Hub (New Venture Fund) · <https://redistrictingdatahub.org/> |
| Legal basis | **Terms of use**, account required. Not public domain. |
| Permitted use | Noncommercial, **nonpartisan**, and explicitly **not for gerrymandering** — defined in the terms as drawing a map to favour or disfavour an incumbent, candidate, donor or party, or to deny racial or language minorities equal opportunity to participate. Copying permitted for those purposes with marks and notices retained. |
| Prohibited use | Resale; any commercial use; partisan use; map-drawing to advantage any party or incumbent; illegal or "nefarious" purposes. Any other use needs RDH's prior written consent. |
| **Required attribution (verbatim)** | Analysis: *"This analysis was conducted using data from the Redistricting Data Hub."* · Map: *"This map was created using data from the Redistricting Data Hub."* · Reposting: *"This data was obtained from the Redistricting Data Hub."* |
| Coverage | Precinct/VTD boundaries and precinct-level results; varies by state and cycle |
| Sensitive fields | None at precinct level; Tier 1 because small-area results can identify small populations |
| Privacy tier | 1 (public but sensitive aggregate) |
| Retention / deletion | `data/raw/source=rdh/`, per state and vintage; delete on request if terms change |
| Cost | Free with account |
| Status | **registered** — not yet acquired |

> **This project's use is squarely inside the permitted purposes and that is not an
> accident.** The redistricting module is audit-only by design (`PROJECT_CONTEXT.md` §12):
> it compares enacted plans to ensembles and never draws a map to advantage anyone. The
> terms and the project's own constitution happen to prohibit the same thing. The
> attribution strings above are **mandatory on any published output** that uses this data
> and must be added to `blog/README.md`'s attribution block before the first such post.

### Acquisition log — RD-003

| Source | Acquired | Path | What it supplies |
|---|---|---|---|
| `census_baf_2020` | 2026-10-02 | `data/raw/source=census_baf/vintage=2020/BlockAssign_ST51_VA_2020.zip` | block → VTD (precinct) and block → 116th-Congress district, Virginia |
| `census_baf_2020` | 2026-10-02 | `data/raw/source=census_baf/vintage=2010/BlockAssign_ST51_VA_2010.zip` | the 2010-vintage package, retained for the 2010-block comparison |
| `census_tiger_cd` | 2026-10-02 | `data/raw/source=census_tiger/dataset=cd118/vintage=2023/tl_2023_51_cd118.zip` | Virginia's 2022-round congressional districts (118th Congress) |
| `census_tiger_cd` | 2026-10-02 | `data/raw/source=census_tiger/dataset=tabblock20/vintage=2022/tl_2022_51_tabblock20.zip` | 2020 census blocks with `POP20` and Census-published interior points |

> **`rdh_precinct_boundaries` was not needed and remains unacquired.** The route planned for
> RD-003 assumed precinct boundary polygons would be required to geocode results to blocks.
> They are not: Census's own Block Assignment Files publish **block → VTD** directly, and a
> state's returns name precincts by the same number the VTD code carries. So the
> precinct-to-block link is an *authoritative assignment* rather than a spatial estimate,
> and no account-gated or commercial boundary file enters the chain. RDH stays in
> `plan_transfer.REQUIRED_SOURCES` anyway — the gate is about having reviewed a licence, and
> removing a source from the gate to make a run succeed is the move the gate exists to stop.

> **`census_pl94171_2020` was not needed either, and the substitution is measured.** The
> plan specifies VAP rather than total population, on the correct reasoning that the
> question is electoral. The build uses `POP20` from TIGER's block file instead, because
> population weights bind **only on precincts that straddle a new district line** — every
> other precinct is assigned whole. In the Virginia pilot the median district's
> `unsplit_share` is 0.791, and the same-office control puts the whole transfer's geography
> error at 0.016. Acquiring VAP would refine a weight that moves about a fifth of the vote
> by a few points; it is a real improvement and it is not what stands between the 173
> fallback seats and a prior. Recorded as a declared limitation, not as done.

### The last quarantined race: a decision, not a dataset

One race of 12,392 still fails reconciliation — `2018_us_house_me_02_gen` — and it cannot be
fixed by acquiring anything, because the authoritative numbers are already known:

| | Golden (D) | Poliquin (R) | sum | MEDSL `totalvotes` |
|---|---:|---:|---:|---:|
| MEDSL `candidatevotes` | 139,231 | 136,326 | 275,557 | 281,371 |
| Certified final round | **142,440** | **138,931** | **281,371** | 281,371 |

MEDSL's total is correct and its candidate figures are not; they are short by exactly the
5,814-vote gap and match neither the first round nor the final one. Maine's Secretary of
State certified the final-round count on 2018-11-15 and it is uncontested history.

So the question is a governance one. `data/quarantine.py` states the project's rule plainly:
"The causes are heterogeneous and state-specific … Patching each cause separately is where
quiet bias enters a returns table." That rule exists to stop *guessed* corrections, and this
is not a guess — but overriding a source's published values is still the most sensitive edit
this project can make, and CLAUDE.md §5 forbids presenting anything as certified that is not.

**Three options, none of them silent:**

1. **Leave it quarantined, with the discrepancy documented against the certified result.**
   One race of 12,392 is already excluded and the exclusion is now explained rather than
   merely labelled. Costs nothing and asserts nothing. *Recommended as the default.*
2. **Carry a registered override.** Since December 24, 2026 the place for it exists:
   `data/reference/vote_corrections.csv` corrects seven other contests in this way, with the source's
   value, the printed value, document, page and checksum, and is reversible by deleting the lines.
   Two lines would make this race usable.
3. Ask MEDSL to correct the row upstream. Right in the long run, useless on this timescale.

The modelling stake is nil either way — one district-cycle in 12,392 — so this is about what
the project is willing to assert, not about the number. **It needs the data steward's call,
not a code change.**

### `state_canvass_us_house_2026` — registered 2026-10-07, before use

The only source that can score the sealed pre-registration, and the only one in this
registry whose data **cannot be re-acquired later**.

| Field | Value |
|---|---|
| Owner / URL | The 51 state and territorial election authorities, each cited per row |
| Legal basis | Official government election returns; public records in every jurisdiction. No licence. |
| Permitted use | Unrestricted. |
| Prohibited use | None by licence. **Never present an uncertified count as certified** (CLAUDE.md §5) — which is why `certified` is captured as the source reported it, never inferred from how complete a count looks. |
| Coverage | Congressional district and state · 2026 general · U.S. House and U.S. Senate |
| Sensitive fields | None — aggregate returns |
| Privacy tier | 0 (public aggregate) |
| Attribution | Per row, via `source_url` |
| Retention / deletion | `data/raw/source=state_canvass/dataset=us_house_2026/snapshot=<date>.csv`, append-only. **Do not delete**: a snapshot is the only record of what was certified on its date. |
| Cost | Free |
| Status | **registered — capture not yet begun** (the election is 2026-11-03) |

> **This is the one dataset in the project that is time-perishable.** The registration
> pre-committed to "a seat with no certified result by `as_of` is excluded and counted",
> which requires knowing *which seats were certified on a given date*. A state's canvass page
> shows today's status, not last week's, so if nobody records that Pennsylvania had certified
> and Georgia had not on 12 November, no later download recovers it — and the scoring date
> silently becomes a free parameter, the exact failure the seal exists to prevent.
>
> So capture is a **ledger**: `ep-results-2026 capture` appends a dated snapshot that is
> never overwritten, and `certified_on` is derived as the earliest snapshot in which a seat
> was first seen certified. The evidence for "this seat certified on the 18th" is a file
> written on the 18th.
>
> October 22 correction: certification dates apply to the current uninterrupted,
> resolved certification episode. An observed revocation or unresolved runoff clears
> scoring eligibility; recertification starts a new first-observed date. Earlier as-of
> observations remain unchanged. Raw source evidence and UTC dates are required by the
> production CLI; see `docs/results-2026-runbook.md`.
>
> **Compiled by hand, with provenance per row**, like `special_elections_compiled`: fifty-one
> publishing authorities, no common API, no upstream checksum. Scraping is deliberately out
> of scope — live result pages change format mid-count, and a scraper silently returning
> yesterday's HTML would corrupt the one artefact that cannot be rebuilt.
>
> The path is rehearsed end to end by `scripts/dry_run_scoring.py`, which scores the seal
> against 2024 results reshaped into this schema. It has already earned its keep twice:
> it caught a missing required argument and a Senate geography key that would have left 33
> of the registration's 468 seats silently unscored.

## NE-000: poll topline redistribution — **answered 2026-10-02**

The gate `docs/national-environment-plan.md` sets on NE-003: nothing may store a real poll
topline until the terms are read and the answer written down. The reading, with verbatim
quotations and fetch dates, is at
`docs/terms_and_conditions/poll-topline-redistribution-terms.md`. The answer:

| Route | Store | Model on | Redistribute | Verdict |
|---|:--:|:--:|:--:|---|
| **538 archive** (CC BY 4.0) | ✅ | ✅ | ✅ with attribution | **Use — historical only.** The licence is clean and irrevocable; the data stops in 2025. |
| **Pollster releases, hand compiled** | ✅ | ✅ | ✅ per-row citation | **Use — the live route.** Facts, cited individually, as `special_elections_compiled` already does. |
| **YouGov / Economist** | ✅ | ⚠️ | ✅ with attribution | **Permitted non-commercially, except for one AI sentence.** Grant is **CC BY-NC 4.0**, and this project is non-commercial, so the grant's own terms apply and the licence states no permission is needed for "academic research" and unpaid publication. What remains is a single unqualified sentence in the "Additional restrictions" section — "you may not use the Licensed Data to train, fine-tune, or develop" AI/ML — which the licence says applies "independent of" CC BY-NC. Whether that describes fitting a poll average into a statistical forecast is arguable; `legal@yougov.com` is named for AI-related permissions and settles it. Derived work inherits CC BY-NC (costless here). Collection must be manual. See corrections of 2026-10-04 and 2026-10-05. |
| **Roper Center** | ❌ | ❌ | ❌ | **Refused.** Subscriber agreement; "compilations or manipulations of data or datasets" are excluded from permitted derivative works. |
| **Pew Research Center** | ✅ | ✅ | ✅ with attribution, not "in principal part" | Permitted, but Pew runs no regular congressional generic ballot — context and approval series only. |
| **Wikipedia tables** (CC BY-SA 4.0) | ✅ | ✅ | ⚠️ share-alike | **Avoid.** Share-alike would bind this project's own derived outputs. |

What this sets in code:

- `redistribution_allowed=True` **only** for a CC BY 4.0 snapshot or a hand-compiled table
  whose every row carries `source_url` and `retrieved_on`. `build_p2.py`'s current
  `redistribution_allowed=synthetic` stays correct for anything else.
- Required attribution on any published output using the 538 archive: *"Data from
  FiveThirtyEight, used under CC BY 4.0."* Add to `blog/README.md` before first use.
- The YouGov position was first recorded as a **structural refusal**, which was wrong twice
  over. The 2026-10-04 re-read established it is waivable in writing, not structural. The
  2026-10-05 correction establishes that **this project is non-commercial and unaffiliated**,
  which satisfies CC BY-NC's NonCommercial condition outright — and the licence says
  explicitly that permitted non-commercial use needs no permission at all. The copyleft
  condition and the "predictive analytics" bullet both fall away too (the latter is scoped to
  commercial contexts by its own heading).
- **One sentence remains**, and only one: "you may not use the Licensed Data to train,
  fine-tune, or develop artificial intelligence (AI), machine learning (ML), or large
  language models." It carries no commercial qualifier and is stated to apply "independent of"
  the licence. Read in context — a section about scraping and commercial AI datasets, beside
  a text-and-data-mining opt-out — its target is plainly ingestion as a training corpus
  rather than statistics published for exactly this purpose. That reading is reasonable and
  not certain; `legal@yougov.com` is named for AI-related permissions and one email settles
  it. Draft at `docs/terms_and_conditions/yougov-permission-request-draft.md`.
- **Collection must be manual regardless.** The website terms prohibit "bots, crawlers, or
  automated scripts" without express written permission, independently of the data licence.

**Correction, 2026-10-04.** The first pass read YouGov's licence from a summarised fetch
rather than the raw page. The quotations were accurate but the grant was not identified as
CC BY-NC 4.0 and the conclusion was stated too strongly. The decision table above is
corrected. The lesson is procedural and worth keeping: a licence is read from its own text,
not from a summary of it, because the whole value of the exercise is the exact wording.

**What remains a human sign-off, and it is narrow.** A CC BY 4.0 compilation grants the
compiler's rights; it cannot grant rights the compiler did not hold in the pollsters'
underlying releases. The analysis in the evidence file is that individual toplines are
uncopyrightable facts under *Feist* and that a pollster's site terms are a contract binding
only those who accept them — so taking a topline from a CC BY compilation is both the
standard practice and the basis of academic replication files. That is a **legal
conclusion**, and CLAUDE.md §5 makes the project owner the data steward. Sign off on that
one paragraph, or route the live estimator entirely through hand-compiled pollster releases,
which does not depend on it.

## Dataset profile template

Copy this section for each acquired dataset.

```markdown
## <dataset_id>

- **Dataset name:**
- **Provider:**
- **Source URL:**
- **Access type:**
- **Status:**
- **Sensitivity:**
- **Raw storage path:**
- **Processed storage path:**
- **Date acquired:**
- **Time coverage:**
- **Geography:**
- **Unit of observation:**
- **File formats:**
- **Primary keys:**
- **Join keys:**
- **Core fields:**
- **License / permitted use:**
- **PII present?**
- **Validation checks completed:**
- **Known limitations:**
- **Downstream tables/models:**
- **Owner:**
- **Next action:**
```

---

## Validation checklist

Before a dataset moves from `acquired_raw` to `validated`, run these checks where applicable:

- Row count and column count recorded.
- Schema saved.
- Source documentation downloaded or linked.
- Geographic keys checked for valid FIPS/GEOID/district codes.
- Election totals reconciled to official certified totals.
- Candidate names and parties standardized.
- Dates parsed and timezone handled.
- Duplicate records identified and explained.
- Missingness profile generated.
- Suppressed/small-cell values documented.
- License and terms recorded.
- PII classification assigned.
- Raw file preserved immutably.
- Processed file generated reproducibly.

---

## Storage convention

Recommended local/project layout:

```text
data/
  raw/
    <provider>/<dataset_id>/<version_or_acquired_date>/
  interim/
    <dataset_id>/
  processed/
    <dataset_id>/
  external/
    documentation/
    codebooks/
    licenses/
  derived/
    features/
    modeling_tables/
    aggregates/
```

Recommended filename convention:

```text
<dataset_id>__<geography_or_unit>__<year_or_cycle>__<version>.<ext>
```

Example:

```text
ces_cumulative__respondent__2006_2024__v1.parquet
fec_api__candidate_summary__2026_cycle__2026-07-04.parquet
census_cvap__block_group__2018_2022__raw.csv
```

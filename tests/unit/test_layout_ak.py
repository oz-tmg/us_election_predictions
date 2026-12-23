"""Alaska summary report and ranked-choice report: first choices, last round, guards (synthetic)."""

from pathlib import Path

import pypdf
import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ak

SENATE = "U.S. Senator"
HOUSE = "U.S. Representative"
PAGE_HEAD = ["11/23/2026 10:54:32 AM", "Page: ", "1", " of ", "2"]
PAGE_FOOT = ["Precincts Reported: ", "4", " of ", "4", " (", "100.00%", ")", "OFFICIAL RESULTS"]


def _block(contest: str, total: str, *candidates: tuple[str, str | None, str, str]) -> list[str]:
    """One contest as the summary's text layer prints it: one value per line, the name last."""
    lines = ["Candidate", "Party", "Total"]
    for name, party, votes, pct in candidates:
        lines += [name, " ", *([party] if party else []), votes, pct]
    lines += ["Total Votes", total, "Total", "Times Cast", "10,500", " ", "/ ", "20,000", " ", "52.50%"]
    return [*lines, "Precincts Reported: ", "4", " of ", "4", " ", "(100.00%)", contest, " ", " ", " "]


SENATE_BLOCK = _block(
    SENATE,
    "10,000",
    ("Em, Dee", "DEM", "6,000", "60.00%"),
    ("Ee, Arr", "REP", "3,500", "35.00%"),
    ("Enn, Pet", None, "400", "4.00%"),
    ("Write-in", None, "100", "1.00%"),
)
HOUSE_BLOCK = _block(
    HOUSE,
    "1,000",
    ("Ee, Arr B.", "REP", "475", "47.50%"),
    ("Em, Dee C.", "DEM", "80", "8.00%"),
    ("Enn, Non", "NON", "420", "42.00%"),
    ("Bee, Ell", "LIB", "20", "2.00%"),
    ("Write-in", None, "5", "0.50%"),
)
MEASURE_BLOCK = _block(
    "Ballot Measure No. 1", "1,000", ("YES", None, "610", "61.00%"), ("NO", None, "390", "39.00%")
)
# A judge's retention laid out in a way the reader cannot follow: no vote counts at all.
RETENTION_BLOCK = ["Candidate", "Party", "Total", "Shall Judge Jay Ess be retained?", "YES", "NO"]
SUMMARY = [*PAGE_HEAD, *SENATE_BLOCK, *HOUSE_BLOCK, *RETENTION_BLOCK, *MEASURE_BLOCK, *PAGE_FOOT]

NAMES = ["Ee, Arr B.", "Em, Dee C.", "Enn, Non", "Bee, Ell"]
ROUNDS = [
    (
        list(zip(NAMES, ["478", "81", "421", "20"], ["47.80%", "8.10%", "42.10%", "2.00%"], strict=True)),
        "1,000",
    ),
    (list(zip(NAMES, ["483", "85", "428", "0"], ["48.49%", "8.53%", "42.97%", "0.00%"], strict=True)), "996"),
    (list(zip(NAMES, ["490", "0", "498", "0"], ["49.60%", "0.00%", "50.40%", "0.00%"], strict=True)), "988"),
]
ELECTED = ["Enn, Non", " is ", "elected", " because ", "all other candidates have been eliminated."]


def _rcv(
    rounds: list[tuple[list[tuple[str, str, str]], str]],
    *,
    contest: str = HOUSE,
    numbers: tuple[int, ...] | None = None,
    closing: list[str] | None = None,
) -> list[str]:
    """An RCV Detailed Report's text layer: a cover page, then every round and its transfers."""
    lines = ["11/23/2026 11:07:13", "Page: ", "1", " / ", "2", "RCV Detailed Report", "State of Alaska"]
    lines += ["November 03, 2026", "General Election", contest, "Official results"]
    lines += ["Number of positions to elect is ", "1", ".", "Tabulation status:", "All Positions Filled"]
    for number, (entries, total) in zip(numbers or range(1, len(rounds) + 1), rounds, strict=True):
        lines += ["Round ", str(number), "Candidate", "Votes", "Percentage"]
        for entry in entries:
            lines += list(entry)
        lines += ["Continuing Ballots Total", total, "Blanks", "12", "Exhausted", "4", "Overvotes", "1"]
        lines += ["Non Transferable Total", "17"]
        if number < len(rounds):
            lines += ["Bee, Ell", " is ", "eliminated", " because ", "the candidate had the least votes."]
            lines += ["Transferred from", "Transferred to", "Ballots", "Fraction", "Votes"]
            lines += ["Bee, Ell", "Enn, Non", "7", "1", "7", "Bee, Ell", "Exhausted", "4", "1", "4"]
    return lines + (ELECTED if closing is None else closing)


RCV = _rcv(ROUNDS)


def _by_office(rows: list[dict]) -> dict:
    return {r["office"]: r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def test_the_summary_lists_each_federal_contest_with_party_and_first_choice_votes() -> None:
    contests = ak.summary_contests(SUMMARY, source="summary.pdf")
    assert set(contests) == {SENATE, HOUSE}  # the measure and the unreadable retention block are skipped
    assert [(c["name"], c["party"], c["votes"]) for c in contests[SENATE]] == [
        ("Em, Dee", "DEM", 6000),
        ("Ee, Arr", "REP", 3500),
        ("Enn, Pet", "", 400),
        ("Write-in", "", 100),
    ]
    assert [c["party"] for c in contests[HOUSE]] == ["REP", "DEM", "NON", "LIB", ""]


def test_a_first_choice_majority_settles_a_contest_and_no_majority_leaves_it_open() -> None:
    rows = _by_office(ak.alaska_rows(ak.summary_contests(SUMMARY), []))
    senate, house = rows["us_senate"], rows["us_house"]
    assert _votes(senate) == (6000, 3500, 500)  # no party label and write-in count as other
    assert (senate["winner_party"], senate["election_round"], senate["outcome_resolved"]) == (
        "DEMOCRAT",
        "general",
        True,
    )
    assert senate["district_num"] is None
    assert house["district_num"] == 0  # the at-large seat
    assert _votes(house) == (80, 475, 445)
    # 47.5% leads the first choices but is not a majority: first round only, nobody has won.
    assert (house["winner_party"], house["election_round"], house["outcome_resolved"]) == (
        None,
        "first_round",
        False,
    )
    assert all(r["state_po"] == "AK" for r in rows.values())


def test_exactly_half_of_the_first_choices_is_not_a_majority() -> None:
    summary = {
        HOUSE: [
            {"name": "Ee, Arr", "party": "REP", "votes": 500},
            {"name": "Em, Dee", "party": "DEM", "votes": 500},
        ]
    }
    (row,) = ak.alaska_rows(summary, [])
    assert (row["winner_party"], row["election_round"], row["outcome_resolved"]) == (
        None,
        "first_round",
        False,
    )


def test_the_ranked_choice_report_gives_the_last_round_and_the_elected_candidate() -> None:
    contest, final, elected = ak.rcv_final(RCV, source="rcv.pdf")
    assert contest == HOUSE
    # Eliminated candidates (0 votes) and blank, exhausted and overvoted ballots are left out.
    assert final == {"Ee, Arr B.": 490, "Enn, Non": 498}
    assert elected == "Enn, Non"


def test_a_report_settled_in_its_first_round_keeps_every_continuing_candidate() -> None:
    entries = list(zip(NAMES[:3], ["520", "80", "400"], ["52.00%", "8.00%", "40.00%"], strict=True))
    closing = ["Ee, Arr B.", " is ", "elected", " because ", "the candidate has a majority."]
    final = ak.rcv_final(_rcv([(entries, "1,000")], closing=closing))
    assert final == (HOUSE, {"Ee, Arr B.": 520, "Em, Dee C.": 80, "Enn, Non": 400}, "Ee, Arr B.")
    (row,) = ak.alaska_rows({HOUSE: ak.summary_contests(SUMMARY)[HOUSE]}, [final])
    assert _votes(row) == (80, 520, 400)
    assert (row["winner_party"], row["election_round"]) == ("REPUBLICAN", "rcv_final")


def test_the_last_round_replaces_the_first_choice_row_of_its_contest_only() -> None:
    rows = _by_office(ak.alaska_rows(ak.summary_contests(SUMMARY), [ak.rcv_final(RCV)]))
    house, senate = rows["us_house"], rows["us_senate"]
    # Last-round votes by the party the summary prints: REP 490, NON 498; the first-choice
    # leader lost, so the winner comes from the report's "is elected" line.
    assert _votes(house) == (0, 490, 498)
    assert (house["winner_party"], house["election_round"], house["outcome_resolved"]) == (
        "OTHER",
        "rcv_final",
        True,
    )
    assert house["district_num"] == 0
    assert _votes(senate) == (6000, 3500, 500)
    assert senate["election_round"] == "general"


class _Page:
    def __init__(self, lines: list[str]) -> None:
        self._lines = lines

    def extract_text(self) -> str:
        return "\n".join(self._lines)


def _stub_reader(monkeypatch: pytest.MonkeyPatch, texts: dict[str, list[list[str]]]) -> None:
    """Stand in for the PDF text layer: file name -> pages of lines."""

    class Reader:
        def __init__(self, path: Path) -> None:
            self.pages = [_Page(lines) for lines in texts[Path(path).name]]

    monkeypatch.setattr(pypdf, "PdfReader", Reader)


def test_the_registered_parser_tells_the_two_reports_apart(monkeypatch: pytest.MonkeyPatch) -> None:
    split = RCV.index("Round ")
    _stub_reader(monkeypatch, {"summary.pdf": [SUMMARY], "rcv.pdf": [RCV[:split], RCV[split:]]})
    out = se.extract("AK", [Path("rcv.pdf"), Path("summary.pdf")])
    assert list(out["office"]) == ["us_house", "us_senate"]
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [0, -1]
    assert list(out["dem_votes"]) == [0, 6000]
    assert list(out["rep_votes"]) == [490, 3500]
    assert list(out["other_votes"]) == [498, 500]
    assert list(out["winner_party"]) == ["OTHER", "DEMOCRAT"]
    assert list(out["election_round"]) == ["rcv_final", "general"]
    assert list(out["outcome_resolved"]) == [True, True]

    alone = se.extract("AK", [Path("summary.pdf")])
    assert list(alone["election_round"]) == ["first_round", "general"]
    assert list(alone["outcome_resolved"]) == [False, True]
    assert alone["winner_party"].isna().tolist() == [True, False]


def test_the_registered_parser_needs_exactly_one_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_reader(monkeypatch, {"summary.pdf": [SUMMARY], "again.pdf": [SUMMARY], "rcv.pdf": [RCV]})
    with pytest.raises(ValueError, match="more than one summary report"):
        ak.alaska([Path("summary.pdf"), Path("again.pdf")])
    with pytest.raises(ValueError, match="Election Summary Report is needed"):
        ak.alaska([Path("rcv.pdf")])


def test_summary_candidates_must_add_up_to_total_votes() -> None:
    lines = [*SENATE_BLOCK]
    lines[lines.index("Total Votes") + 1] = "10,001"
    with pytest.raises(ValueError, match="summary.pdf U.S. Senator: candidates do not add up to Total Votes"):
        ak.summary_contests(lines, source="summary.pdf")


def test_a_printed_percentage_that_does_not_match_its_votes_is_refused() -> None:
    lines = ["61.00%" if ln == "60.00%" else ln for ln in SENATE_BLOCK]
    with pytest.raises(ValueError, match="printed percentage does not match"):
        ak.summary_contests(lines)


def test_a_federal_contest_printed_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="U.S. Representative is printed twice"):
        ak.summary_contests([*HOUSE_BLOCK, *SENATE_BLOCK, *HOUSE_BLOCK])


def test_a_federal_block_that_cannot_be_read_is_refused() -> None:
    lines = [*HOUSE_BLOCK]
    lines.remove("47.50%")  # a candidate's votes without the percentage that follows them
    with pytest.raises(ValueError, match="its block is unreadable"):
        ak.summary_contests(lines)


def test_a_federal_block_without_its_total_or_its_reported_marker_is_refused() -> None:
    # The other federal contest is read in each case; the damaged one must not be dropped.
    at = HOUSE_BLOCK.index("Total Votes")
    no_total = [*HOUSE_BLOCK[:at], *HOUSE_BLOCK[at + 2 :]]
    message = "summary.pdf: U.S. Representative is printed, but its block has no Total Votes line"
    with pytest.raises(ValueError, match=message):
        ak.summary_contests([*PAGE_HEAD, *SENATE_BLOCK, *no_total, *PAGE_FOOT], source="summary.pdf")
    with pytest.raises(ValueError, match=message):
        ak.summary_contests([*no_total, *SENATE_BLOCK], source="summary.pdf")
    no_marker = [ln for ln in SENATE_BLOCK if ln != "(100.00%)"]
    for lines in (
        [*no_marker, *HOUSE_BLOCK],
        [*HOUSE_BLOCK, *no_marker],
        [*HOUSE_BLOCK, *no_marker, *PAGE_FOOT],
    ):
        with pytest.raises(ValueError, match="U.S. Senator is printed, but its block has no Total Votes"):
            ak.summary_contests(lines)
    # A federal contest's name with no block at all is refused too.
    with pytest.raises(ValueError, match="U.S. Senator is printed, but"):
        ak.summary_contests([*HOUSE_BLOCK, SENATE])


def test_a_ballot_measure_block_without_its_total_or_marker_is_still_skipped() -> None:
    at = MEASURE_BLOCK.index("Total Votes")
    no_total = [*MEASURE_BLOCK[:at], *MEASURE_BLOCK[at + 2 :]]
    no_marker = [ln for ln in MEASURE_BLOCK if ln != "(100.00%)"]
    expected = ak.summary_contests(SUMMARY)
    for measure in (no_total, no_marker):
        assert (
            ak.summary_contests([*PAGE_HEAD, *SENATE_BLOCK, *measure, *HOUSE_BLOCK, *PAGE_FOOT]) == expected
        )
        assert ak.summary_contests([*SENATE_BLOCK, *HOUSE_BLOCK, *measure, *PAGE_FOOT]) == expected


def test_a_summary_without_a_federal_contest_is_refused() -> None:
    assert ak.summary_contests([*PAGE_HEAD, *MEASURE_BLOCK, *PAGE_FOOT]) == {}
    with pytest.raises(ValueError, match="no U.S. Senate or House contest"):
        ak.alaska_rows({}, [], source="summary.pdf")


def test_a_file_that_is_not_a_ranked_choice_report_is_refused() -> None:
    with pytest.raises(ValueError, match="not an RCV Detailed Report"):
        ak.rcv_final(SUMMARY, source="summary.pdf")
    with pytest.raises(ValueError, match="not an RCV Detailed Report"):
        ak.rcv_final([ln for ln in RCV if ln != "General Election"])


def test_rounds_out_of_order_are_refused() -> None:
    with pytest.raises(ValueError, match="rounds out of order"):
        ak.rcv_final(_rcv([ROUNDS[0], ROUNDS[2]], numbers=(1, 3)))  # round 2 is missing
    with pytest.raises(ValueError, match="rounds out of order"):
        ak.rcv_final(_rcv(ROUNDS[1:], numbers=(2, 3)))


def test_a_round_that_does_not_add_up_is_refused() -> None:
    rounds = [*ROUNDS[:2], (ROUNDS[2][0], "989")]
    with pytest.raises(ValueError, match="round 3 does not add up to Continuing Ballots Total"):
        ak.rcv_final(_rcv(rounds), source="rcv.pdf")


def test_an_unreadable_candidate_entry_is_refused() -> None:
    lines = [*RCV]
    lines.remove("48.49%")  # round 2: votes without a percentage
    with pytest.raises(ValueError, match="unreadable candidate entry in round 2"):
        ak.rcv_final(lines)


def test_a_report_needs_a_round_and_exactly_one_elected_candidate() -> None:
    message = "at least one round and exactly one elected candidate"
    with pytest.raises(ValueError, match=message):
        ak.rcv_final(_rcv(ROUNDS, closing=[]))  # e.g. the last page is missing
    with pytest.raises(ValueError, match=message):
        ak.rcv_final(_rcv(ROUNDS, closing=[*ELECTED, "Ee, Arr B.", " is ", "elected"]))
    with pytest.raises(ValueError, match=message):
        ak.rcv_final(_rcv([]))


def test_the_elected_candidate_must_lead_the_last_round() -> None:
    message = "elected candidate does not lead the last round"
    with pytest.raises(ValueError, match=message):
        ak.rcv_final(_rcv(ROUNDS, closing=["Ee, Arr B.", " is ", "elected"]))
    with pytest.raises(ValueError, match=message):
        ak.rcv_final(_rcv(ROUNDS, closing=["Em, Dee C.", " is ", "elected"]))  # eliminated earlier
    # Every round lists the same candidates; a last round with another list was mis-read.
    short = (ROUNDS[2][0][:3], ROUNDS[2][1])  # the fourth candidate is not listed
    with pytest.raises(ValueError, match=message):
        ak.rcv_final(_rcv([*ROUNDS[:2], short]))


def test_a_last_round_without_a_majority_for_the_elected_candidate_is_refused() -> None:
    # The candidate elected in a later round already led round 2 with 483 of 996. If that later
    # round is not read (its heading broken up by a page top, say), round 2 is all the reader
    # has, and round 2 decided nothing: it must not be passed on as the result.
    lines = _rcv(ROUNDS[:2], closing=["Ee, Arr B.", " is ", "elected", " because ", "of the last round."])
    with pytest.raises(ValueError, match="rcv.pdf: the elected candidate does not hold a majority"):
        ak.rcv_final(lines, source="rcv.pdf")
    # Exactly half of the last round is not a majority either.
    tied = list(zip(NAMES, ["494", "0", "494", "0"], ["50.00%", "0.00%", "50.00%", "0.00%"], strict=True))
    with pytest.raises(ValueError, match="does not hold a majority of the last round"):
        ak.rcv_final(_rcv([*ROUNDS[:2], (tied, "988")]))


def test_a_round_heading_without_a_readable_table_is_refused() -> None:
    # Round 2 already gives the candidate elected in round 3 more than half (the count goes on
    # until two candidates are left), so a round 3 that is not read would go unnoticed by the
    # majority check: every "Round" line has to start a table that was read.
    rounds = [
        ROUNDS[0],
        (
            list(zip(NAMES, ["510", "46", "440", "0"], ["51.20%", "4.62%", "44.18%", "0.00%"], strict=True)),
            "996",
        ),
        (
            list(zip(NAMES, ["530", "0", "458", "0"], ["53.64%", "0.00%", "46.36%", "0.00%"], strict=True)),
            "988",
        ),
    ]
    lines = _rcv(rounds, closing=["Ee, Arr B.", " is ", "elected", " because ", "of the last round."])
    assert ak.rcv_final(lines) == (HOUSE, {"Ee, Arr B.": 530, "Enn, Non": 458}, "Ee, Arr B.")
    third = [k for k, ln in enumerate(lines) if ln == "Round "][2]
    page_top = ["11/23/2026 11:07:13", "Page: ", "2", " / ", "2"]
    message = "rcv.pdf: a Round heading after round 2 has no readable table under it"
    for at in (third + 1, third + 2):  # before the round's number, and between it and the headings
        with pytest.raises(ValueError, match=message):
            ak.rcv_final([*lines[:at], *page_top, *lines[at:]], source="rcv.pdf")
    with pytest.raises(ValueError, match="a Round heading after round 3 has no readable table"):
        ak.rcv_final([*lines, "Round "])


def test_a_ranked_choice_report_must_match_one_contest_of_the_summary() -> None:
    summary = ak.summary_contests(SUMMARY)
    final = ak.rcv_final(RCV)
    with pytest.raises(ValueError, match="no matching contest in the summary, or two share one"):
        ak.alaska_rows({SENATE: summary[SENATE]}, [final])
    with pytest.raises(ValueError, match="no matching contest in the summary, or two share one"):
        ak.alaska_rows(summary, [final, final])


def test_ranked_choice_candidates_must_be_the_summary_candidates() -> None:
    summary = ak.summary_contests(SUMMARY)
    renamed = (HOUSE, {"Ee, Arr B.": 490, "Enn, Nonn": 498}, "Enn, Nonn")
    with pytest.raises(ValueError, match="RCV candidates do not match the summary's"):
        ak.alaska_rows(summary, [renamed], source="summary.pdf + rcv.pdf")
    # Two summary candidates under one name cannot be given a party from the RCV report.
    twice = {HOUSE: [*summary[HOUSE], dict(summary[HOUSE][0], party="DEM")]}
    with pytest.raises(ValueError, match="RCV candidates do not match the summary's"):
        ak.alaska_rows(twice, [ak.rcv_final(RCV)])


# --- what the reports print about themselves ----------------------------------------------


def _foot(year: str = "2026", date_year: str = "2026", status: str = "OFFICIAL RESULTS") -> list[str]:
    """The end of the summary's first page: election, report title, election date, status."""
    lines = ["State of Alaska", year, " GENERAL ELECTION", "Election Summary Report"]
    return [*lines, "November ", "3", ", ", date_year, status]


def test_the_summary_prints_its_election_year_and_status_word() -> None:
    assert ak.printed_facts_of([*SUMMARY, *_foot()]) == ({2026}, {"official"})
    assert ak.printed_facts_of([*SUMMARY, *_foot("2024", "2024")]) == ({2024}, {"official"})
    # PAGE_FOOT prints the status word as well; every status line is reported.
    unofficial = [*PAGE_HEAD, *SENATE_BLOCK, *_foot(status="UNOFFICIAL RESULTS")]
    assert ak.printed_facts_of(unofficial) == ({2026}, {"unofficial"})
    assert ak.printed_facts_of([*SUMMARY, *_foot(status="UNOFFICIAL RESULTS")])[1] == {
        "official",
        "unofficial",
    }
    recount = [*PAGE_HEAD, *_foot(status="OFFICIAL RECOUNT RESULTS")]
    assert ak.printed_facts_of(recount) == ({2026}, {"official"})
    # The heading and the date are read separately; years that differ are both reported.
    assert ak.printed_facts_of([*SUMMARY, *_foot("2026", "2024")])[0] == {2024, 2026}
    # The page stamp is a print time, not the election: without the footer no year is read.
    assert ak.printed_facts_of([*PAGE_HEAD, "Election Summary Report"]) == (set(), set())


def test_the_ranked_choice_report_prints_its_election_date_and_status_word() -> None:
    assert ak.printed_facts_of(RCV) == ({2026}, {"official"})
    earlier = ["November 05, 2024" if ln == "November 03, 2026" else ln for ln in RCV]
    assert ak.printed_facts_of(earlier) == ({2024}, {"official"})
    unofficial = ["Unofficial results" if ln == "Official results" else ln for ln in RCV]
    assert ak.printed_facts_of(unofficial) == ({2026}, {"unofficial"})
    undated = [ln for ln in RCV if ln not in ("November 03, 2026", "Official results")]
    assert ak.printed_facts_of(undated) == (set(), set())


def test_a_file_in_neither_layout_has_no_printed_facts() -> None:
    with pytest.raises(ValueError, match="other.pdf: neither an Election Summary Report nor an RCV"):
        ak.printed_facts_of(SUMMARY, source="other.pdf")  # the report title is not printed


def test_the_registered_reader_pools_the_summary_and_the_ranked_choice_report(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    summary = [*SUMMARY, *_foot()]
    texts = {
        "summary.pdf": [summary, HOUSE_BLOCK],
        "rcv.pdf": [RCV],
        "rcv_2024.pdf": [["November 05, 2024" if ln == "November 03, 2026" else ln for ln in RCV]],
        "rcv_unofficial.pdf": [["Unofficial results" if ln == "Official results" else ln for ln in RCV]],
        "bare.pdf": [[*PAGE_HEAD, "Election Summary Report"]],
        "other.pdf": [["Some other report"]],
    }
    _stub_reader(monkeypatch, texts)
    official = {"election_years": {2026}, "label": "official"}
    assert se.printed_facts("AK", [Path("summary.pdf")]) == official
    assert se.printed_facts("AK", [Path("summary.pdf"), Path("rcv.pdf")]) == official
    # A report of another election beside the summary shows up as a second year.
    assert se.printed_facts("AK", [Path("summary.pdf"), Path("rcv_2024.pdf")]) == {
        "election_years": {2024, 2026},
        "label": "official",
    }
    # One unofficial file makes the pair unofficial.
    assert se.printed_facts("AK", [Path("summary.pdf"), Path("rcv_unofficial.pdf")]) == {
        "election_years": {2026},
        "label": "unofficial",
    }
    assert se.printed_facts("AK", [Path("bare.pdf")]) == {}
    with pytest.raises(ValueError, match="other.pdf: neither an Election Summary Report"):
        se.printed_facts("AK", [Path("summary.pdf"), Path("other.pdf")])

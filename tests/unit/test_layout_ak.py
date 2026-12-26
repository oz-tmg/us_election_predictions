"""Alaska summary report and ranked-choice report: first-choice votes, final-round winner, guards.

Every input is synthetic.
"""

from pathlib import Path

import pypdf
import pytest

from election_prediction.data import results_2026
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
    ("Ee, Arr B.", "REP", "420", "42.00%"),
    ("Em, Dee C.", "DEM", "80", "8.00%"),
    ("Enn, Non", "NON", "475", "47.50%"),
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
# Round 1 is not the summary's first choices: the tabulation leaves out the write-in line and
# counts five ballots without a listed first choice for the next candidate they rank, so no
# candidate has fewer votes here than in the summary. The first-choice leader, who has no
# party, loses the last round to the Republican.
ROUNDS = [
    (
        list(zip(NAMES, ["421", "81", "478", "20"], ["42.10%", "8.10%", "47.80%", "2.00%"], strict=True)),
        "1,000",
    ),
    (list(zip(NAMES, ["428", "85", "483", "0"], ["42.97%", "8.53%", "48.49%", "0.00%"], strict=True)), "996"),
    (list(zip(NAMES, ["498", "0", "490", "0"], ["50.40%", "0.00%", "49.60%", "0.00%"], strict=True)), "988"),
]
ELECTED = ["Ee, Arr B.", " is ", "elected", " because ", "all other candidates have been eliminated."]
FIRST_ROUND = {"Ee, Arr B.": 421, "Em, Dee C.": 81, "Enn, Non": 478, "Bee, Ell": 20}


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
    assert _votes(house) == (80, 420, 500)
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


def test_the_ranked_choice_report_gives_round_one_the_last_round_and_the_elected_candidate() -> None:
    report = ak.rcv_report(RCV, source="rcv.pdf")
    assert report.contest == HOUSE
    assert report.first_round == FIRST_ROUND
    # Eliminated candidates (0 votes) and blank, exhausted and overvoted ballots are left out.
    assert report.final_round == {"Ee, Arr B.": 498, "Enn, Non": 490}
    assert report.elected == "Ee, Arr B."


def test_the_report_gives_the_winner_and_the_summary_keeps_the_first_choice_votes() -> None:
    summary = ak.summary_contests(SUMMARY)
    rows = _by_office(ak.alaska_rows(summary, [ak.rcv_report(RCV)]))
    house, senate = rows["us_house"], rows["us_senate"]
    # First-choice votes by party, the same as without the report. The Democrat, eliminated
    # in round 2, keeps the 80 first choices; neither round 1 (81) nor the last round (0) is used.
    assert _votes(house) == (80, 420, 500)
    assert _votes(house) == _votes(_by_office(ak.alaska_rows(summary, []))["us_house"])
    # The first-choice leader has no party and lost the last round: the winner is the party
    # of the candidate the report says is elected, not the largest first-choice count.
    assert (house["winner_party"], house["election_round"], house["outcome_resolved"]) == (
        "REPUBLICAN",
        "rcv_first_choice",
        True,
    )
    assert house["district_num"] == 0
    # The report belongs to the House contest only: the Senate row is untouched.
    assert _votes(senate) == (6000, 3500, 500)
    assert (senate["winner_party"], senate["election_round"]) == ("DEMOCRAT", "general")


def test_candidates_of_one_party_are_added_together_and_the_winner_need_not_lead_them() -> None:
    # Two Republicans hold more first choices between them than the Democrat, who is elected
    # in the last round: more Republican than Democratic votes, and a Democratic winner.
    summary = {
        HOUSE: [
            {"name": "Em, Dee", "party": "DEM", "votes": 480},
            {"name": "Ee, Arr", "party": "REP", "votes": 260},
            {"name": "Ee, Second", "party": "REP", "votes": 240},
            {"name": "Write-in", "party": "", "votes": 20},
        ]
    }
    report = ak.RankedChoiceReport(
        HOUSE,
        {"Em, Dee": 486, "Ee, Arr": 266, "Ee, Second": 242},
        {"Em, Dee": 520, "Ee, Arr": 440},
        "Em, Dee",
        1000,
    )
    (row,) = ak.alaska_rows(summary, [report])
    assert _votes(row) == (480, 500, 20)
    assert (row["winner_party"], row["election_round"], row["outcome_resolved"]) == (
        "DEMOCRAT",
        "rcv_first_choice",
        True,
    )
    # Without the report the same contest has no winner: nobody holds a first-choice majority.
    (alone,) = ak.alaska_rows(summary, [])
    assert _votes(alone) == (480, 500, 20)
    assert (alone["winner_party"], alone["election_round"], alone["outcome_resolved"]) == (
        None,
        "first_round",
        False,
    )


def test_a_senate_contest_with_a_report_follows_the_same_rule() -> None:
    summary = ak.summary_contests(SUMMARY)
    entries = list(
        zip(
            ["Em, Dee", "Ee, Arr", "Enn, Pet"],
            ["6,040", "3,540", "420"],
            ["60.40%", "35.40%", "4.20%"],
            strict=True,
        )
    )
    closing = ["Em, Dee", " is ", "elected", " because ", "the candidate has a majority."]
    report = ak.rcv_report(_rcv([(entries, "10,000")], contest=SENATE, closing=closing))
    assert report.first_round == report.final_round == {"Em, Dee": 6040, "Ee, Arr": 3540, "Enn, Pet": 420}
    rows = _by_office(ak.alaska_rows(summary, [report]))
    # A report settled in its first round changes nothing but the label: first-choice votes
    # from the summary, the winner from the report.
    assert _votes(rows["us_senate"]) == (6000, 3500, 500)
    assert (rows["us_senate"]["winner_party"], rows["us_senate"]["election_round"]) == (
        "DEMOCRAT",
        "rcv_first_choice",
    )
    assert rows["us_senate"]["outcome_resolved"] is True
    assert rows["us_house"]["election_round"] == "first_round"  # no report for the House here


def test_a_final_round_winner_outside_both_parties_is_refused() -> None:
    summary = ak.summary_contests(SUMMARY)
    last = list(zip(NAMES, ["490", "0", "498", "0"], ["49.60%", "0.00%", "50.40%", "0.00%"], strict=True))
    closing = ["Enn, Non", " is ", "elected", " because ", "all other candidates have been eliminated."]
    report = ak.rcv_report(_rcv([*ROUNDS[:2], (last, "988")], closing=closing))
    assert report.elected == "Enn, Non"
    message = (
        "summary.pdf \\+ rcv.pdf U.S. Representative: the candidate the RCV report elects is listed "
        "by the summary as NON, neither a Democrat nor a Republican"
    )
    with pytest.raises(ValueError, match=message):
        ak.alaska_rows(summary, [report], source="summary.pdf + rcv.pdf")
    # A candidate the summary prints without any party is refused the same way.
    unlabelled = {HOUSE: [dict(c, party="") if c["name"] == "Enn, Non" else c for c in summary[HOUSE]]}
    with pytest.raises(ValueError, match="listed by the summary as no party, neither a Democrat nor"):
        ak.alaska_rows(unlabelled, [report])


def test_a_report_that_is_not_of_the_same_count_as_the_summary_is_refused() -> None:
    summary = ak.summary_contests(SUMMARY)
    # Round 1 can only add to a candidate's first choices. A report with fewer (an earlier
    # tabulation beside a later summary, say) cannot give this summary's winner.
    earlier = ak.rcv_report(RCV)._replace(first_round={**FIRST_ROUND, "Em, Dee C.": 79})
    message = "U.S. Representative: round 1 of the RCV report gives 1 candidate\\(s\\) fewer votes than"
    with pytest.raises(ValueError, match=message):
        ak.alaska_rows(summary, [earlier], source="summary.pdf + rcv.pdf")
    # Equal counts are accepted: nothing was added to that candidate in round 1.
    same = ak.rcv_report(RCV)._replace(first_round={**FIRST_ROUND, "Em, Dee C.": 80})
    assert _by_office(ak.alaska_rows(summary, [same]))["us_house"]["winner_party"] == "REPUBLICAN"


def test_a_summary_that_is_behind_the_report_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    # A summary saved during the count has fewer first choices than round 1, as every summary
    # has; what gives it away is that the report tabulates more ballots than it says were cast.
    assert ak.rcv_report(RCV).ballots == 1017  # 1,000 continuing and 17 non-transferable
    assert ak.times_cast(SUMMARY) == {SENATE: 10500, HOUSE: 10500}
    behind = ["1,016" if ln == "10,500" else ln for ln in SUMMARY]
    level = ["1,017" if ln == "10,500" else ln for ln in SUMMARY]
    at = SUMMARY.index("Times Cast", SUMMARY.index(SENATE))  # the House block's own line
    unprinted = [*SUMMARY[:at], *SUMMARY[at + 2 :]]
    assert ak.times_cast(unprinted) == {SENATE: 10500}  # not taken from the block before it
    texts = {"behind.pdf": [behind], "level.pdf": [level], "unprinted.pdf": [unprinted], "rcv.pdf": [RCV]}
    _stub_reader(monkeypatch, texts)
    message = "U.S. Representative: round 1 of the RCV report holds 1,017 ballots and the summary prints "
    with pytest.raises(ValueError, match=f"behind.pdf \\+ rcv.pdf {message}1,016 times cast"):
        ak.alaska([Path("behind.pdf"), Path("rcv.pdf")])
    with pytest.raises(ValueError, match=f"{message}no Times Cast"):
        ak.alaska([Path("unprinted.pdf"), Path("rcv.pdf")])
    assert list(ak.alaska([Path("level.pdf"), Path("rcv.pdf")])["election_round"]) == [
        "general",
        "rcv_first_choice",
    ]
    # Without a report there is no winner to pair with the votes, and nothing is compared.
    assert len(ak.alaska([Path("unprinted.pdf")])) == 2


def test_round_one_needs_its_non_transferable_total() -> None:
    at = RCV.index("Non Transferable Total")
    message = "rcv.pdf: round 1 has no readable Non Transferable Total"
    for lines in ([*RCV[:at], *RCV[at + 2 :]], [*RCV[: at + 1], *RCV[at + 2 :]]):  # the line, its figure
        with pytest.raises(ValueError, match=message):
            ak.rcv_report(lines, source="rcv.pdf")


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
    assert list(out["dem_votes"]) == [80, 6000]
    assert list(out["rep_votes"]) == [420, 3500]
    assert list(out["other_votes"]) == [500, 500]
    assert list(out["winner_party"]) == ["REPUBLICAN", "DEMOCRAT"]
    assert list(out["election_round"]) == ["rcv_first_choice", "general"]
    assert list(out["outcome_resolved"]) == [True, True]

    alone = se.extract("AK", [Path("summary.pdf")])
    assert list(alone["election_round"]) == ["first_round", "general"]
    assert list(alone["outcome_resolved"]) == [False, True]
    assert alone["winner_party"].isna().tolist() == [True, False]
    # The report changes the winner and the label, never a vote.
    votes = ["dem_votes", "rep_votes", "other_votes"]
    assert out[votes].to_numpy().tolist() == alone[votes].to_numpy().tolist()


def test_the_rows_of_the_registered_parser_are_accepted_by_the_ledger(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_reader(monkeypatch, {"summary.pdf": [SUMMARY], "rcv.pdf": [RCV]})
    out = se.extract("AK", [Path("summary.pdf"), Path("rcv.pdf")])
    snapshot = se.to_snapshot(
        out, source_url="https://example.gov/summary.pdf", retrieved_on="2026-12-21", certified=False
    )
    checked = results_2026.validate_snapshot(snapshot)
    assert list(checked["election_round"]) == ["rcv_first_choice", "general"]
    assert list(checked["winner_party"]) == ["REPUBLICAN", "DEMOCRAT"]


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
        ak.rcv_report(SUMMARY, source="summary.pdf")
    with pytest.raises(ValueError, match="not an RCV Detailed Report"):
        ak.rcv_report([ln for ln in RCV if ln != "General Election"])


def test_rounds_out_of_order_are_refused() -> None:
    with pytest.raises(ValueError, match="rounds out of order"):
        ak.rcv_report(_rcv([ROUNDS[0], ROUNDS[2]], numbers=(1, 3)))  # round 2 is missing
    with pytest.raises(ValueError, match="rounds out of order"):
        ak.rcv_report(_rcv(ROUNDS[1:], numbers=(2, 3)))


def test_a_round_that_does_not_add_up_is_refused() -> None:
    rounds = [*ROUNDS[:2], (ROUNDS[2][0], "989")]
    with pytest.raises(ValueError, match="round 3 does not add up to Continuing Ballots Total"):
        ak.rcv_report(_rcv(rounds), source="rcv.pdf")


def test_an_unreadable_candidate_entry_is_refused() -> None:
    lines = [*RCV]
    lines.remove("48.49%")  # round 2: votes without a percentage
    with pytest.raises(ValueError, match="unreadable candidate entry in round 2"):
        ak.rcv_report(lines)


def test_a_report_needs_a_round_and_exactly_one_elected_candidate() -> None:
    message = "at least one round and exactly one elected candidate"
    with pytest.raises(ValueError, match=message):
        ak.rcv_report(_rcv(ROUNDS, closing=[]))  # e.g. the last page is missing
    with pytest.raises(ValueError, match=message):
        ak.rcv_report(_rcv(ROUNDS, closing=[*ELECTED, "Enn, Non", " is ", "elected"]))
    with pytest.raises(ValueError, match=message):
        ak.rcv_report(_rcv([]))


def test_the_elected_candidate_must_lead_the_last_round() -> None:
    message = "elected candidate does not lead the last round"
    with pytest.raises(ValueError, match=message):
        ak.rcv_report(_rcv(ROUNDS, closing=["Enn, Non", " is ", "elected"]))
    with pytest.raises(ValueError, match=message):
        ak.rcv_report(_rcv(ROUNDS, closing=["Em, Dee C.", " is ", "elected"]))  # eliminated earlier
    # Every round lists the same candidates; a last round with another list was mis-read.
    short = (ROUNDS[2][0][:3], ROUNDS[2][1])  # the fourth candidate is not listed
    with pytest.raises(ValueError, match=message):
        ak.rcv_report(_rcv([*ROUNDS[:2], short]))


def test_a_last_round_without_a_majority_for_the_elected_candidate_is_refused() -> None:
    # A candidate led round 2 with 483 of 996. If the round after it is not read (its heading
    # broken up by a page top, say), round 2 is all the reader has, and round 2 decided
    # nothing: it must not be passed on as the result.
    lines = _rcv(ROUNDS[:2], closing=["Enn, Non", " is ", "elected", " because ", "of the last round."])
    with pytest.raises(ValueError, match="rcv.pdf: the elected candidate does not hold a majority"):
        ak.rcv_report(lines, source="rcv.pdf")
    # Exactly half of the last round is not a majority either.
    tied = list(zip(NAMES, ["494", "0", "494", "0"], ["50.00%", "0.00%", "50.00%", "0.00%"], strict=True))
    with pytest.raises(ValueError, match="does not hold a majority of the last round"):
        ak.rcv_report(_rcv([*ROUNDS[:2], (tied, "988")]))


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
    read = ak.rcv_report(lines)
    assert (read.final_round, read.elected) == ({"Ee, Arr B.": 530, "Enn, Non": 458}, "Ee, Arr B.")
    third = [k for k, ln in enumerate(lines) if ln == "Round "][2]
    page_top = ["11/23/2026 11:07:13", "Page: ", "2", " / ", "2"]
    message = "rcv.pdf: a Round heading after round 2 has no readable table under it"
    for at in (third + 1, third + 2):  # before the round's number, and between it and the headings
        with pytest.raises(ValueError, match=message):
            ak.rcv_report([*lines[:at], *page_top, *lines[at:]], source="rcv.pdf")
    with pytest.raises(ValueError, match="a Round heading after round 3 has no readable table"):
        ak.rcv_report([*lines, "Round "])


def test_a_ranked_choice_report_must_match_one_contest_of_the_summary() -> None:
    summary = ak.summary_contests(SUMMARY)
    report = ak.rcv_report(RCV)
    with pytest.raises(ValueError, match="no matching contest in the summary, or two share one"):
        ak.alaska_rows({SENATE: summary[SENATE]}, [report])
    with pytest.raises(ValueError, match="no matching contest in the summary, or two share one"):
        ak.alaska_rows(summary, [report, report])


def test_ranked_choice_candidates_must_be_the_summary_candidates() -> None:
    summary = ak.summary_contests(SUMMARY)
    report = ak.rcv_report(RCV)
    renamed = report._replace(
        final_round={"Ee, Arr B.": 498, "Enn, Nonn": 490},
        first_round={("Enn, Nonn" if n == "Enn, Non" else n): v for n, v in FIRST_ROUND.items()},
    )
    with pytest.raises(ValueError, match="RCV candidates do not match the summary's"):
        ak.alaska_rows(summary, [renamed], source="summary.pdf + rcv.pdf")
    # A candidate eliminated before the last round has to be the summary's as well.
    stranger = report._replace(first_round={**FIRST_ROUND, "Cee, Other": 3})
    with pytest.raises(ValueError, match="RCV candidates do not match the summary's"):
        ak.alaska_rows(summary, [stranger])
    # A report that leaves out a candidate of the summary is not that contest's report. Only
    # the write-in line, which the state keeps out of the tabulation, may be missing from it.
    fewer = report._replace(first_round={n: v for n, v in FIRST_ROUND.items() if n != "Em, Dee C."})
    with pytest.raises(ValueError, match="RCV candidates do not match the summary's"):
        ak.alaska_rows(summary, [fewer])
    assert "Write-in" in {c["name"] for c in summary[HOUSE]} and "Write-in" not in FIRST_ROUND
    # Two summary candidates under one name cannot be given a party from the RCV report.
    twice = {HOUSE: [*summary[HOUSE], dict(summary[HOUSE][0], party="DEM")]}
    with pytest.raises(ValueError, match="RCV candidates do not match the summary's"):
        ak.alaska_rows(twice, [report])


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

"""Synthetic checks for the Ohio statewide canvass workbook."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import oh

COUNTIES = [f"County {n:02d}" for n in range(1, 89)]
HEADINGS = list(oh._HEADINGS)
BALLOTS = 1000
HEADING_2026 = "November 3, 2026 General Official Canvass\n*Write-in candidates"
HEADING_2024 = "November 5, 2024 General Election Official Canvass\n*Write-in candidates"
SENATE_2026 = "U.S. Senator\nUnexpired Term Ending 01/03/2029"
FIRST = len(HEADINGS)

Contests = list[tuple[str, dict[str, int]]]


def _contests(senate: str = SENATE_2026) -> Contests:
    """Votes per county: a Senate contest, then the 15 House districts."""
    house = [
        (f"Representative to Congress - District {n:02d}\n", {"Ann Dee (D)": 300 + n, "Bob Arr (R)": 400})
        for n in range(1, 16)
    ]
    house[6][1]["Wes Rite (WI)*"] = 2
    return [(senate, {"Sue Dee (D)": 420, "Jon Arr (R)": 400, "Lib Ell (L)": 20, "Ida Pen": 10}), *house]


def _sheet(contests: Contests, heading: str = HEADING_2026) -> list[list[object]]:
    titles: list[object] = [heading] + [None] * (FIRST - 1)
    names: list[object] = list(HEADINGS)
    total: list[object] = ["Total", None, None, 88 * 2000, 88 * BALLOTS, 0.5]
    share: list[object] = ["Percentage", None, None, None, None, None]
    county: list[object] = ["Region", "Market", 2000, BALLOTS, 0.5]
    for title, candidates in contests:
        cast = sum(candidates.values())
        for i, (name, votes) in enumerate(candidates.items()):
            titles.append(title if i == 0 else None)
            names.append(name)
            total.append(88 * votes)
            share.append(votes / cast)
            county.append(votes)
    return [titles, names, total, share, *([name, *county] for name in COUNTIES)]


def _pair(contests: Contests | None = None, heading: str = HEADING_2026) -> tuple[list, list]:
    contests = contests or _contests()
    extra: Contests = [
        ("Governor and Lieutenant Governor\n", {"Gov Dee (D)": 500, "Gov Arr (R)": 480}),
        ("State Senator - District 33\nUnexpired Term Ending 12/31/2026", {"Len Arr (R)": 90}),
    ]
    return _sheet(contests, heading), _sheet([*extra, *contests], heading)


def _change(rows: list, row: int, column: int, value: object) -> list:
    rows = copy.deepcopy(rows)
    rows[row][column] = value
    return rows


def _without_column(rows: list, column: int) -> list:
    return [[c for i, c in enumerate(row) if i != column] for row in rows]


def test_reads_every_contest_of_a_2026_workbook() -> None:
    races = {(r["office"], r["district_num"]): r for r in oh.ohio_rows(*_pair())}
    assert len(races) == 16
    senate = races["us_senate", None]
    assert (senate["dem_votes"], senate["rep_votes"], senate["other_votes"]) == (88 * 420, 88 * 400, 88 * 30)
    seventh = races["us_house", 7]
    assert (seventh["dem_votes"], seventh["rep_votes"], seventh["other_votes"]) == (88 * 307, 88 * 400, 176)


def test_reads_the_2024_wording_and_a_file_on_disk(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    book = openpyxl.Workbook()
    book.remove(book.active)
    for name, rows in zip(
        ("U.S. Congress", "Master"), _pair(_contests("U.S. Senator\n"), HEADING_2024), strict=True
    ):
        sheet = book.create_sheet(name)
        for row in rows:
            sheet.append(row)
    path = tmp_path / "statewide-race-summary.xlsx"
    book.save(path)
    assert len(se.extract("OH", [path])) == 16
    assert se.printed_facts("OH", [path]) == {"election_years": {2024}, "label": "official"}


@pytest.mark.parametrize(
    ("heading", "message"),
    [
        ("November 3, 2026 General Unofficial Results", "not an official canvass"),
        ("November 3, 2026 General Official Canvassing Draft", "not an official canvass"),
        ("May 5, 2026 Primary Election Official Canvass", "not an official canvass"),
        ("August 4, 2026 General Election Official Canvass", "not a November general"),
    ],
)
def test_refuses_another_election_or_an_unofficial_file(heading: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        oh.ohio_rows(*_pair(heading=heading))


def test_refuses_sheets_of_different_elections() -> None:
    with pytest.raises(ValueError, match="different elections"):
        oh.ohio_rows(_pair()[0], _pair(heading=HEADING_2024)[1])


def test_refuses_a_missing_county_even_when_the_totals_are_adjusted() -> None:
    congress, master = _pair()
    with pytest.raises(ValueError, match="87 counties"):
        oh.ohio_rows(congress[:-1], master)


def test_refuses_counties_that_do_not_add_up() -> None:
    congress, master = _pair()
    with pytest.raises(ValueError, match="Total row says"):
        oh.ohio_rows(_change(congress, 10, FIRST, 419), master)


def test_refuses_a_lost_candidate_column() -> None:
    congress, master = _pair()
    with pytest.raises(ValueError, match="column may be missing"):
        oh.ohio_rows(_without_column(congress, FIRST + 1), _without_column(master, FIRST + 4))


@pytest.mark.parametrize("lost", [0, 9])
def test_refuses_a_contest_lost_from_both_sheets(lost: int) -> None:
    contests = _contests()
    del contests[lost]
    with pytest.raises(ValueError, match="expected a U.S. Senate contest and then House districts 1 to 15"):
        oh.ohio_rows(*_pair(contests))


def test_refuses_a_senate_contest_titled_as_a_state_office_in_both_sheets() -> None:
    with pytest.raises(ValueError, match="expected a U.S. Senate contest"):
        oh.ohio_rows(*_pair(_contests("Auditor of State\n")))


@pytest.mark.parametrize("other", [0, 4])
def test_refuses_contest_titles_exchanged_in_both_sheets(other: int) -> None:
    contests = _contests()
    (first, a), (second, b) = contests[other], contests[8]
    contests[other], contests[8] = (second, a), (first, b)
    with pytest.raises(ValueError, match="in order"):
        oh.ohio_rows(*_pair(contests))


def test_refuses_one_changed_vote_that_both_sheets_and_the_total_row_repeat() -> None:
    # 7.5 million votes in the Senate contest: one vote moves a share by less than 1e-6.
    congress, master = (
        [[c * 100 if isinstance(c, int) else c for c in row] for row in sheet] for sheet in _pair()
    )
    assert len(oh.ohio_rows(congress, master)) == 16
    for sheet, column in ((congress, FIRST), (master, FIRST + 3)):
        sheet[10][column] += 1
        sheet[2][column] += 1
    with pytest.raises(ValueError, match="a count changed"):
        oh.ohio_rows(congress, master)


@pytest.mark.parametrize("name", ["Ann Dee", "Ann Dee (R)", "Ann Dee (L)", "Ann Dee (WI)*"])
def test_refuses_a_party_letter_lost_or_changed_in_both_sheets(name: str) -> None:
    contests = _contests()
    contests[1] = (contests[1][0], {name: 301, "Bob Arr (R)": 400})
    with pytest.raises(ValueError, match="expected one of each"):
        oh.ohio_rows(*_pair(contests))


def test_refuses_a_master_sheet_with_other_figures() -> None:
    contests = _contests()
    contests[3][1]["Ann Dee (D)"] += 1
    with pytest.raises(ValueError, match="does not repeat"):
        oh.ohio_rows(_pair()[0], _pair(contests)[1])


def test_refuses_more_votes_than_ballots() -> None:
    contests = _contests()
    contests[0][1]["Sue Dee (D)"] = BALLOTS
    with pytest.raises(ValueError, match="more votes than ballots"):
        oh.ohio_rows(*_pair(contests))


@pytest.mark.parametrize("value", [None, "", "300", 300.0, -1, True])
def test_refuses_a_cell_that_is_not_a_count(value: object) -> None:
    congress, master = _pair()
    with pytest.raises(ValueError, match="not a whole number"):
        oh.ohio_rows(_change(congress, 10, FIRST, value), master)


@pytest.mark.parametrize(
    ("title", "message"),
    [
        (
            "Representative to Congress - District 01\nUnexpired Term Ending 01/03/2027",
            "unrecognised federal",
        ),
        ("United States Senator", "unrecognised federal"),
        ("Representative to Congress - District 02\n", "two contests"),
        ("U.S. Senator\n", "two contests"),
    ],
)
def test_refuses_an_unknown_or_repeated_federal_title(title: str, message: str) -> None:
    contests = _contests()
    contests[1] = (title, contests[1][1])
    with pytest.raises(ValueError, match=message):
        oh.ohio_rows(*_pair(contests))


@pytest.mark.parametrize("name", ["Ann Dee (X)", "Ann Dee (D) (R)", "Ann Dee (WI)", "Ann (Annie) Dee"])
def test_refuses_an_unknown_candidate_heading(name: str) -> None:
    contests = _contests()
    contests[1] = (contests[1][0], {name: 301, "Bob Arr (R)": 400})
    with pytest.raises(ValueError, match="not a candidate heading"):
        oh.ohio_rows(*_pair(contests))

"""Synthetic checks for New Hampshire's workbooks, one contest per sheet."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from openpyxl import Workbook

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import nh

Rows = list[list[object]]
TITLE = "State of New Hampshire - General Election"
COUNTIES = (
    "Belknap Carroll Cheshire Coos Grafton Hillsborough Merrimack Rockingham Strafford Sullivan".split()
)
#: The first two places of every district workbook here; the second has no voters.
WARD, GRANT = "Derry Ward 1", "Bean's Grant"


def _with_totals(rows: Rows) -> Rows:
    """The rows under three heading rows, then their sums."""
    body = rows[3:]
    sums = [sum(r[k] or 0 for r in body) for k in range(1, len(body[0]))]
    return [*rows, ["TOTALS", *sums]]


def _house(number: int = 1, day: object = "NOVEMBER 03, 2026") -> Rows:
    """30 votes for d, 20 for r, 3 for i and 1 write-in in each place, and one blank column."""
    blank: list[object] = [None] * 5
    names = [WARD, GRANT, *(f"Town {n}" for n in range(nh.PLACES[number] - 2))]
    return _with_totals(
        [
            [TITLE, *blank],
            [f"Congressional District {number}", *blank],
            [day, "Ann Dee, d", "Al Arr, r", "Ida Eye, i", None, "Write-Ins"],
            *([n, 0, 0, 0, None, 0] if n == GRANT else [n, 30, 20, 3, None, 1] for n in names),
        ]
    )


def _senate() -> Rows:
    return _with_totals(
        [
            [None, TITLE, None, None, None],
            ["November 03, 2026", "United States Senator", None, None, None],
            ["Summary By Counties", "Ann Dee, d", "Al Arr, r", "Cy Cee, c", "Write-Ins"],
            *([name, 300, 400, 30, 2] for name in COUNTIES),
        ]
    )


def _file(folder: Path, name: str, *sheets: Rows) -> Path:
    book = Workbook()
    for rows in sheets:
        sheet = book.create_sheet()
        for row in rows:
            sheet.append(row)
    path = folder / name
    book.save(path)  # the empty first sheet of a new workbook stays in it
    return path


def _votes(rows: Rows) -> dict[str, int]:
    out: dict[str, int] = {}
    for party, votes in nh.contest(rows).votes:
        out[party] = out.get(party, 0) + votes
    return out


def _headed(old: str, new: object) -> Rows:
    """District 1 with one heading changed."""
    rows = _house()
    row = next(r for r in rows if old in r)
    row[row.index(old)] = new
    return rows


def test_the_three_contests_are_read_one_file_at_a_time_and_together(tmp_path: Path) -> None:
    files = [
        _file(tmp_path, "cd1.xlsx", _house(1)),
        _file(tmp_path, "cd2.xlsx", _house(2)),
        _file(tmp_path, "sen.xlsx", _senate()),
    ]
    out = se.extract("NH", files)
    assert [None if number is None else int(number) for number in out["district_num"][:2]] == [1, 2]
    assert list(out["office"]) == ["us_house", "us_house", "us_senate"]
    assert list(out["dem_votes"]) == [30 * 108, 30 * 210, 3000]
    assert list(out["rep_votes"]) == [20 * 108, 20 * 210, 4000]
    assert list(out["other_votes"]) == [4 * 108, 4 * 210, 320]
    assert list(out["winner_party"]) == ["DEMOCRAT", "DEMOCRAT", "REPUBLICAN"]
    for n, path in enumerate(files):
        assert se.extract("NH", [path])["dem_votes"][0] == out["dem_votes"][n]
    assert se.printed_facts("NH", files) == {"election_years": {2026}}, "no status word, so no label"


@pytest.mark.parametrize(
    "day", ["November 05, 2024", "NOVEMBER 5, 2024", "Nov. 5, 2024", "11/5/2024", datetime(2024, 11, 5)]
)
def test_a_file_of_the_year_before_with_small_differences_is_read(tmp_path: Path, day: object) -> None:
    """Other date text, the contest in other words, counts of no vote, and both districts in one file."""
    books = []
    for number in (1, 2):
        rows = _house(number, day)
        rows[1][0] = f"Representative in Congress - District {number}"
        books.append([[None, *row, None if n < 2 else 7] for n, row in enumerate(rows)])
        books[-1][2][-1] = "Undervotes"
        books[-1][2][5] = "Over Votes"
        for row in books[-1][3:]:
            row[5] = 9
        for k in (5, 7):
            books[-1][-1][k] = sum(int(str(r[k])) for r in books[-1][3:-1])
    path = _file(tmp_path, "2024.xlsx", *books)
    out = se.extract("NH", [path])
    assert list(out["dem_votes"]) == [30 * 108, 30 * 210]
    assert list(out["other_votes"]) == [4 * 108, 4 * 210], "undervotes and overvotes are no votes"
    assert se.printed_facts("NH", [path]) == {"election_years": {2024}}


def test_workbooks_of_two_elections_are_refused(tmp_path: Path) -> None:
    old = _file(tmp_path, "old.xlsx", _house(1, "NOVEMBER 05, 2024"))
    new = _file(tmp_path, "new.xlsx", _house(2))
    with pytest.raises(ValueError, match="several elections: 2024-11-05, 2026-11-03"):
        se.extract("NH", [old, new])
    assert se.printed_facts("NH", [old, new]) == {"election_years": {2024, 2026}}


def test_the_same_contest_twice_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("NH", [_file(tmp_path, "a.xlsx", _house()), _file(tmp_path, "b.xlsx", _house())])


def test_a_file_that_is_no_workbook_or_an_empty_one_is_refused(tmp_path: Path) -> None:
    text = tmp_path / "a.xlsx"
    text.write_text("<html>")
    with pytest.raises(ValueError, match="not an .xlsx workbook"):
        se.extract("NH", [text])
    old = tmp_path / "a.xls"
    old.write_bytes(b"\xd0\xcf\x11\xe0")
    with pytest.raises(ValueError, match="not an .xlsx workbook"):
        se.extract("NH", [old])
    with pytest.raises(ValueError, match="an empty workbook"):
        se.extract("NH", [_file(tmp_path, "empty.xlsx")])


def test_formulas_without_a_saved_value_are_refused(tmp_path: Path) -> None:
    rows = _house()
    rows[-1][1] = "=SUM(B4:B112)"
    with pytest.raises(ValueError, match="TOTALS: column 2 holds None"):
        se.extract("NH", [_file(tmp_path, "a.xlsx", rows)])


@pytest.mark.parametrize(
    "office", ["Governor", "Executive Council District 1", "State Senate District 1", "UNOFFICIAL RESULTS"]
)
def test_another_office_or_an_unknown_text_is_refused(office: str) -> None:
    with pytest.raises(ValueError, match=f"unknown heading '{office}'"):
        nh.contest(_headed("Congressional District 1", office))


@pytest.mark.parametrize("heading", ["Ballots Cast", "Ann Dee", "Ann Dee, dem", "Ann Dee, Jr", 2026])
def test_an_unknown_column_is_refused(heading: object) -> None:
    with pytest.raises(ValueError, match=f"unknown heading '{heading}'"):
        nh.contest(_headed("Ida Eye, i", heading))


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (TITLE, None, "name 0 general elections"),
        (TITLE, "State of New Hampshire - Primary Election", "unknown heading"),
        ("Congressional District 1", None, "0 U.S. House or Senate contests"),
        ("NOVEMBER 03, 2026", None, "0 dates"),
        ("NOVEMBER 03, 2026", "SEPTEMBER 08, 2026", "not a November general election day"),
        ("NOVEMBER 03, 2026", "NOVEMBER 10, 2026", "not a November general election day"),
        ("NOVEMBER 03, 2026", "Summary By Counties", "0 dates"),
        ("Write-Ins", None, "no heading row"),
        ("Ida Eye, i", "Write-in", "two columns have one heading"),
        ("Ida Eye, i", "Ann Dee, l", "two columns have one heading"),
        ("Ida Eye, i", "Ida Eye, x", "unknown party letter x"),
        ("Ida Eye, i", "Ida Eye, d", "2 Democratic and 1 Republican"),
        ("Ann Dee, d", "Ann Dee, i", "0 Democratic and 1 Republican"),
        ("Ann Dee, d", "Ann Dee, d & r", "a candidate of both parties"),
        ("Ann Dee, d", "Ann Dee, r, d", "a candidate of both parties"),
        ("Ida Eye, i", None, "3 stands under no heading"),
        ("Congressional District 1", "Congressional District 2", "109 places in District 2, expected 211"),
        ("Congressional District 1", "United States Senator", "Senate votes by county"),
    ],
)
def test_headings_that_do_not_prove_the_contest_are_refused(old: str, new: object, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        nh.contest(_headed(old, new))


def test_a_candidate_of_two_parties_counts_for_the_major_one() -> None:
    assert _votes(_headed("Al Arr, r", "Al Arr, Jr., r & l")) == {"d": 3240, "r": 2160, "": 432}
    assert _votes(_headed("Ida Eye, i", "Ida Eye, i/l")) == {"d": 3240, "r": 2160, "": 432}


@pytest.mark.parametrize("value", [None, "", "30", "1,325", -1, 3.5, True])
def test_a_place_needs_a_whole_number_under_every_heading(value: object) -> None:
    rows = _house()
    rows[3][1] = value
    with pytest.raises(ValueError, match="not a whole number of votes|expected one name and then numbers"):
        nh.contest(rows)


def test_a_place_printed_twice_is_refused() -> None:
    rows = _house()
    rows[5][0] = "DERRY  WARD 1"
    with pytest.raises(ValueError, match="DERRY WARD 1: printed twice"):
        nh.contest(rows)


def test_a_row_without_a_name_or_with_two_is_refused() -> None:
    rows = _house()
    rows[5][0] = None
    with pytest.raises(ValueError, match="expected one name"):
        nh.contest(rows)
    rows[5][0], rows[5][4] = "Town 1", "recount"
    with pytest.raises(ValueError, match="expected one name"):
        nh.contest(rows)


def test_a_missing_place_is_refused_though_the_totals_add_up() -> None:
    rows = _house()[:-1]
    del rows[7]
    with pytest.raises(ValueError, match="108 places in District 1, expected 109"):
        nh.contest(_with_totals(rows))


def test_totals_must_be_there_last_and_right() -> None:
    rows = _house()
    with pytest.raises(ValueError, match="no TOTALS row"):
        nh.contest(rows[:-1])
    with pytest.raises(ValueError, match="stands below the TOTALS row"):
        nh.contest([*rows, ["* recounted", *[None] * 5]])
    assert nh.contest([*rows, [None] * 6]).day.year == 2026
    rows[-1][5] = 107
    with pytest.raises(ValueError, match="the rows add up to .* TOTALS says"):
        nh.contest(rows)


@pytest.mark.parametrize("name", ["Hart's Location", "Grantham", WARD])
def test_a_town_or_ward_without_votes_is_refused(name: str) -> None:
    rows = _house()[:-1]
    rows[3] = [name, 0, 0, 0, None, 0]
    with pytest.raises(ValueError, match=f"no votes in {name}"):
        nh.contest(_with_totals(rows))


@pytest.mark.parametrize("name", ["Thomp. and Mes's Pur.", "Thompson & Meserve's", "At. & Gil Ac. Gt"])
def test_an_unincorporated_place_may_have_no_votes_however_it_is_shortened(name: str) -> None:
    rows = _house()[:-1]
    rows[3] = [name, 0, 0, 0, None, 0]
    nh.contest(_with_totals(rows))


def test_the_senate_summary_needs_the_ten_counties_with_votes() -> None:
    assert _votes(_senate()) == {"d": 3000, "r": 4000, "": 320}
    with pytest.raises(ValueError, match="not the ten counties"):
        nh.contest(_with_totals([r for r in _senate()[:-1] if r[0] != "Coos"]))
    rows = _senate()[:-1]
    rows[3] = ["Belknap", 0, 0, 0, 0]
    with pytest.raises(ValueError, match="no votes in Belknap"):
        nh.contest(_with_totals(rows))

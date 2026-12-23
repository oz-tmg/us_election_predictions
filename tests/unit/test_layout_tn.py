"""Tennessee Results by Precinct workbook: precinct rows added up per candidate (synthetic)."""

import datetime
from pathlib import Path

import pytest
from openpyxl import Workbook

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import tn

KEYS = ["COUNTY", "PRCTSEQ", "PRECINCT", "CANDGROUP", "OFFICENAME", "ELECTDATE", "ELECTTYPE"]
SLOTS = [f"{field}{n}" for n in (1, 2, 3) for field in ("COL", "RNAME", "PARTY", "PVTALLY")]
HEADER = KEYS + [name + "HDG" if name.startswith("COL") else name for name in SLOTS]
HOUSE = "United States House of Representatives District 4"
SENATE = "United States Senate"


def _row(
    county: str, seq: str, office: str, group: str, *candidates: tuple[str, str, str | None, int]
) -> list:
    cells: list[object] = []
    for position, name, party, votes in candidates:
        cells += [position, name, party, votes]
    cells += [None] * (len(SLOTS) - len(cells))
    return [county, seq, f"Precinct {seq}", group, office, "2026-11-03", "State General", *cells]


ROWS = [
    HEADER,
    _row("Alpha", "0001", "Constitutional Amendment # 1", "0", ("1", "Yes", None, 50), ("2", "No", None, 20)),
    _row("Alpha", "0001", HOUSE, "0", ("1", "Arr Ee", "Republican", 100), ("2", "Dee Em", "Democratic", 120)),
    _row("Beta", "0001", HOUSE, "0", ("1", "Arr Ee", "Republican", 90), ("2", "Dee Em", "Democratic", 60)),
    _row(
        "Alpha",
        "0001",
        SENATE,
        "1",
        ("1", "Sen Arr", "Republican", 130),
        ("2", "Sen Dee", "Democratic", 80),
        ("3", "Ind Ee", "Independent", 7),
    ),
    _row("Alpha", "0001", SENATE, "2", ("4", "Write-In - Wright Inn", None, 2)),
    _row(
        "Beta",
        "0001",
        SENATE,
        "1",
        ("1", "Sen Arr", "Republican", 70),
        ("2", "Sen Dee", "Democratic", 75),
        ("3", "Ind Ee", "Independent", 1),
    ),
    _row("Beta", "0001", SENATE, "2", ("4", "Write-In - Wright Inn", None, 0)),
]


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def test_precinct_rows_are_added_up_per_candidate_across_groups() -> None:
    races = _by_race(tn.tennessee_rows(ROWS, source="book.xlsx"))
    house, senate = races[("us_house", 4)], races[("us_senate", None)]
    assert (house["dem_votes"], house["rep_votes"], house["other_votes"]) == (180, 190, 0)
    assert house["winner_party"] == "REPUBLICAN"
    assert (senate["dem_votes"], senate["rep_votes"], senate["other_votes"]) == (155, 200, 10)
    assert len(races) == 2  # the ballot question is not a federal contest


def test_the_workbook_is_read_through_the_registered_parser(tmp_path: Path) -> None:
    book = Workbook()
    for row in ROWS:
        book.active.append(row)
    path = tmp_path / "20261103ResultsbyPrecinct.xlsx"
    book.save(path)
    out = se.extract("TN", [path])
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [4, -1]
    assert list(out["rep_votes"]) == [190, 200]


def test_a_ballot_position_that_changes_candidate_is_refused() -> None:
    rows = [
        *ROWS,
        _row("Gamma", "0001", HOUSE, "0", ("1", "Dee Em", "Democratic", 5), ("2", "Arr Ee", "Republican", 5)),
    ]
    with pytest.raises(ValueError, match="names two candidates"):
        tn.tennessee_rows(rows)


def test_a_precinct_listed_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="appears twice"):
        tn.tennessee_rows([*ROWS, ROWS[2]])


def test_a_tally_that_is_not_a_whole_number_is_refused() -> None:
    rows = [*ROWS, _row("Gamma", "0001", HOUSE, "0", ("1", "Arr Ee", "Republican", "12"))]
    with pytest.raises(ValueError, match="not a whole number"):
        tn.tennessee_rows(rows)


def test_another_election_type_or_sheet_is_refused() -> None:
    other = _row("Gamma", "0001", HOUSE, "0", ("1", "Arr Ee", "Republican", 5))
    other[KEYS.index("ELECTTYPE")] = "Special General"
    with pytest.raises(ValueError, match="not the state general"):
        tn.tennessee_rows([*ROWS, other])
    with pytest.raises(ValueError, match="not a Results by Precinct sheet"):
        tn.tennessee_rows([["COUNTY", "OFFICENAME"], ["Alpha", HOUSE]])


def _dated(rows: list[list], *dates: object) -> list[list]:
    """``rows`` with the data rows' ``ELECTDATE`` cells replaced, one after another."""
    out = [list(row) for row in rows]
    for row, date in zip(out[1:], dates, strict=False):
        row[KEYS.index("ELECTDATE")] = date
    return out


def test_election_years_are_those_of_the_electdate_column() -> None:
    assert tn.election_years(ROWS, source="book.xlsx") == {2026}
    # Every row counts, whatever its office; blank cells are passed over; a date cell is read too.
    assert tn.election_years(_dated(ROWS, "2024-11-05", None, "  ")) == {2024, 2026}
    assert tn.election_years(
        _dated(ROWS[:3], datetime.date(2024, 11, 5), datetime.datetime(2024, 11, 5))
    ) == {2024}
    without = [[cell for cell, name in zip(row, HEADER, strict=True) if name != "ELECTDATE"] for row in ROWS]
    assert tn.election_years(without) == set()
    assert tn.election_years(ROWS[:1]) == set()


def test_a_sheet_that_is_not_the_workbook_or_has_no_dates_in_electdate_is_refused() -> None:
    with pytest.raises(ValueError, match="book.xlsx: ELECTDATE 'November 3' is not a date"):
        tn.election_years(_dated(ROWS, "November 3"), source="book.xlsx")
    with pytest.raises(ValueError, match="ELECTDATE 20261103 is not a date"):
        tn.election_years(_dated(ROWS, 20261103))
    with pytest.raises(ValueError, match="notes.xlsx: not a Results by Precinct sheet"):
        tn.election_years([["COUNTY", "ELECTDATE"], ["Alpha", "2026-11-03"]], source="notes.xlsx")
    with pytest.raises(ValueError, match="not a Results by Precinct sheet"):
        tn.election_years([])


def test_printed_facts_are_the_election_year_and_no_status_word(tmp_path: Path) -> None:
    paths = []
    for name, rows in (("2026.xlsx", ROWS), ("2024.xlsx", _dated(ROWS, *["2024-11-05"] * 7))):
        book = Workbook()
        for row in rows:
            book.active.append(row)
        paths.append(tmp_path / name)
        book.save(paths[-1])
    assert se.printed_facts("TN", paths[:1]) == {"election_years": {2026}}  # no "label": none is printed
    assert se.printed_facts("TN", paths[1:]) == {"election_years": {2024}}
    assert se.printed_facts("TN", paths) == {"election_years": {2024, 2026}}

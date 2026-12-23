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


@pytest.fixture(autouse=True)
def two_counties(monkeypatch: pytest.MonkeyPatch) -> None:
    """The synthetic state has two counties, Alpha and Beta."""
    monkeypatch.setattr(tn, "COUNTIES", 2)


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


def _rows_2024() -> list[list]:
    """The sheet as printed for 2024: no ``CANDGROUP`` column, one row per precinct and office."""
    county, number, precinct, group, office, date, kind = range(len(KEYS))
    out: list[list] = [
        ["COUNTY", "PRCTSEQ", "PRECINCT", "BALSEQID", "JURISID", "SECJURISID", *HEADER[office:]]
    ]
    for row in ROWS[1:]:
        if row[group] == "2":
            continue
        places = [*row[len(KEYS) : -4], *[None] * 4]  # two candidates: a row that is full is refused
        out.append(
            [row[county], row[number], row[precinct], "0007", "0", "0", row[office], "2024-11-05", row[kind]]
            + places
        )
    return out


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
    book.create_sheet("More")
    book.save(path)
    with pytest.raises(ValueError, match="20261103ResultsbyPrecinct.xlsx: 2 sheets, not one"):
        se.extract("TN", [path])


def test_a_ballot_position_that_changes_candidate_is_refused() -> None:
    rows = [
        *ROWS,
        _row("Gamma", "0001", HOUSE, "0", ("1", "Dee Em", "Democratic", 5), ("2", "Arr Ee", "Republican", 5)),
    ]
    with pytest.raises(ValueError, match="names two candidates"):
        tn.tennessee_rows(rows)


def test_the_2024_sheet_without_the_candidate_group_is_read() -> None:
    sheet = _rows_2024()
    assert "CANDGROUP" not in sheet[0] and len(sheet) == 6
    # Another office is passed over, the presidential contest by its exact title.
    president = list(sheet[1])
    president[sheet[0].index("OFFICENAME")] = "President and Vice President of the United States"
    races = _by_race(tn.tennessee_rows([*sheet, president], source="book.xlsx"))
    house, senate = races[("us_house", 4)], races[("us_senate", None)]
    assert len(races) == 2
    assert (house["dem_votes"], house["rep_votes"], house["other_votes"]) == (180, 190, 0)
    assert (senate["dem_votes"], senate["rep_votes"], senate["other_votes"]) == (155, 200, 0)


def test_what_the_2024_sheet_cannot_tell_apart_is_refused() -> None:
    sheet = _rows_2024()
    # A second row for a precinct and office: a repeated row, or candidates after the last place.
    second = [*sheet[4][:-12], "3", "Ind Ee", "Independent", 7, *[None] * 8]
    for extra in (sheet[4], second):
        with pytest.raises(ValueError, match="Senate: a precinct appears twice, and without CANDGROUP"):
            tn.tennessee_rows([*sheet, extra], source="book.xlsx")
    # Every place taken: the contest may go on where the row ends.
    full = [[*row[:-4], "3", "Ind Ee", "Independent", 7] if SENATE in row else row for row in sheet]
    with pytest.raises(ValueError, match="all 3 candidate places are taken, and without CANDGROUP"):
        tn.tennessee_rows(full, source="book.xlsx")
    # The column under another name is not the 2024 sheet.
    renamed = [["CANDGRP" if cell == "CANDGROUP" else cell for cell in ROWS[0]], *ROWS[1:]]
    with pytest.raises(ValueError, match="no CANDGROUP column and is not the 2024 one either .*'CANDGRP'"):
        tn.tennessee_rows(renamed, source="book.xlsx")


def test_columns_are_found_by_their_heading() -> None:
    assert tn.tennessee_rows([row[::-1] for row in ROWS]) == tn.tennessee_rows(ROWS)
    assert tn.tennessee_rows([row[::-1] for row in _rows_2024()]) == tn.tennessee_rows(_rows_2024())
    twice = [["RNAME1" if cell == "RNAME3" else cell for cell in ROWS[0]], *ROWS[1:]]
    with pytest.raises(ValueError, match="missing \\['RNAME3'\\]"):
        tn.tennessee_rows(twice)
    with pytest.raises(ValueError, match="a column heading appears twice"):
        tn.tennessee_rows([[*row, row[0]] for row in ROWS])
    # A candidate place that has lost one of its headings is not passed over.
    for lost in ("PVTALLY3", "COL3HDG"):
        with pytest.raises(ValueError, match=f"missing \\['{lost}'\\]"):
            tn.tennessee_rows([[None if cell == lost else cell for cell in ROWS[0]], *ROWS[1:]])
    with pytest.raises(ValueError, match="a cell under no column heading"):
        tn.tennessee_rows([ROWS[0], *([*row, 5] for row in ROWS[1:])])


@pytest.mark.parametrize(
    "title",
    [
        "United States Senator",
        "United States Senate - Unexpired Term",
        "United States House of Representatives District 4 - Unexpired Term",
        "United States House of Representatives",
        "U.S. House District 4",
        "House of Representatives District 4",
        "Representative in Congress",
        "President of the United States",
    ],
)
def test_a_federal_title_in_other_words_is_refused(title: str) -> None:
    row = _row("Alpha", "0001", title, "0", ("1", "Arr Ee", "Republican", 5))
    with pytest.raises(ValueError, match="not a federal office title the workbook is known to use"):
        tn.tennessee_rows([*ROWS, row])


def test_the_offices_of_the_state_are_passed_over() -> None:
    state = [
        _row("Alpha", "0001", title, "0", ("1", "Arr Ee", "Republican", 5))
        for title in (
            "Tennessee Senate District 5",
            "Tennessee House of Representatives District 4",
            "Governor",
        )
    ]
    assert tn.tennessee_rows([*ROWS, *state]) == tn.tennessee_rows(ROWS)
    with pytest.raises(ValueError, match="a row without an office"):
        tn.tennessee_rows([*ROWS, _row("Alpha", "0001", "", "0", ("1", "Arr Ee", "Republican", 5))])


def test_a_row_or_a_candidate_that_is_missing_is_refused() -> None:
    # The second candidate group of one precinct.
    with pytest.raises(ValueError, match="us_senate: a precinct does not list every candidate"):
        tn.tennessee_rows(ROWS[:-1])
    # A candidate missing in every row leaves a gap in the ballot positions.
    with pytest.raises(ValueError, match="us_senate: the ballot positions are not 1 to 4"):
        tn.tennessee_rows([["5" if cell == "4" else cell for cell in row] for row in ROWS])
    # A candidate in one precinct only.
    short = [*ROWS[:3], _row("Beta", "0001", HOUSE, "0", ("1", "Arr Ee", "Republican", 90)), *ROWS[4:]]
    with pytest.raises(ValueError, match="us_house 4: a precinct does not list every candidate"):
        tn.tennessee_rows(short)
    # A precinct's House row, its Senate rows, and a county.
    with pytest.raises(ValueError, match="1 precincts have no us_house row"):
        tn.tennessee_rows([*ROWS[:3], *ROWS[4:]])
    with pytest.raises(ValueError, match="1 precincts have no us_senate row"):
        tn.tennessee_rows(ROWS[:-2])
    with pytest.raises(ValueError, match="1 counties, not 2"):
        tn.tennessee_rows([row for row in ROWS if row[0] != "Beta"])


def test_a_candidate_group_missing_in_every_precinct_is_refused() -> None:
    """The ballot positions still run from 1 without a gap; only the group number tells."""
    group = HEADER.index("CANDGROUP")
    with pytest.raises(ValueError, match="us_senate: the CANDGROUP numbers are \\['1'\\]"):
        tn.tennessee_rows([row for row in ROWS if row[group] != "2"], source="book.xlsx")
    skipped = [[*row[:group], "3" if row[group] == "2" else row[group], *row[group + 1 :]] for row in ROWS]
    with pytest.raises(ValueError, match="us_senate: the CANDGROUP numbers are \\['1', '3'\\]"):
        tn.tennessee_rows(skipped)
    mixed = [[*row[:group], "1" if row[4] == HOUSE else row[group], *row[group + 1 :]] for row in ROWS]
    with pytest.raises(ValueError, match="us_house 4: the CANDGROUP numbers are \\['1'\\]"):
        tn.tennessee_rows(mixed)


def test_a_sheet_without_a_senate_contest_is_read() -> None:
    rows = [row for row in ROWS if SENATE not in row]
    (house,) = tn.tennessee_rows(rows)
    assert (house["office"], house["rep_votes"]) == ("us_house", 190)


def test_a_precinct_listed_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="appears twice for the same candidate group"):
        tn.tennessee_rows([*ROWS, ROWS[2]])
    # A precinct is its county and number: another spelling of its name does not hide it.
    respelled = list(ROWS[2])
    respelled[KEYS.index("PRECINCT")] = "Precinct 1 North"
    with pytest.raises(ValueError, match="appears twice for the same candidate group"):
        tn.tennessee_rows([*ROWS, respelled])
    # Nor does another candidate group.
    regrouped = list(ROWS[2])
    regrouped[KEYS.index("CANDGROUP")] = "1"
    with pytest.raises(ValueError, match="ballot position 1 is listed twice in a precinct"):
        tn.tennessee_rows([*ROWS, regrouped])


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

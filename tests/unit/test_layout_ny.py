"""New York results workbook: one sheet per contest, fusion lines added per candidate (synthetic)."""

from pathlib import Path

import pytest
from openpyxl import Workbook

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ny

DATE = "November 3, 2026"
SENATE_TITLE = f"United States Senator - General Election - {DATE}"
COUNTIES = ("Alpha County", "Beta County")
# label, votes in each county, printed "Total Votes by Candidate" (on a candidate's first line only)
DISTRICT_7 = [
    ("Dee Em (DEM)", 100, 50, 180),
    ("Arr Ee (REP)", 110, 60, 175),
    ("Arr Ee (CON)", 3, 2, None),
    ("Dee Em (WOR)", 20, 10, None),
    ("Min Orr (LBT)", 4, 3, 7),
    ("Blank", 5, 5, None),
    ("Void", 1, 0, None),
    ("Scattering", 2, 1, None),
]
DISTRICT_12 = [
    ("Sol Oh (DEM)", 40, 60, 100),
    ("Blank", 9, 1, None),
    ("Void", 0, 0, None),
    ("Scattering", 0, 0, 0),
]
SENATE_HEAD = (
    "County",
    "Sen Dee (DEM)",
    "Sen Arr (REP)",
    "Sen Arr (CON)",
    "Sen Dee (WOR)",
    "Blank",
    "Void",
    "Scattering",
    "Total Votes by County",
)
SENATE = [
    (SENATE_TITLE, *[None] * 8),
    SENATE_HEAD,
    ("Alpha County", 300, 370, 30, 40, 6, 1, 2, 749),
    ("Beta County", 200, 150, 20, 10, 4, 0, 1, 385),
    ("Total Votes by Party", 500, 520, 50, 50, 10, 1, 3, 1134),
    ("Total Votes by Candidate", 550, 570, None, None, None, None, None, None),
]

# The wording and layout of the 2024 workbook.
DATE_2024 = "November 5, 2024"
SENATE_TITLE_2024 = f"US Senate - General Election - {DATE_2024}"
DISTRICT_5_2024 = [
    ("Dee Em (DEM)", 70, 30, 100),
    ("Arr Ee (REP)", 40, 15, 62),
    ("Arr Ee (CON, CS)", 5, 2, None),
    ("Blank", 9, 1, None),
    ("Void", 0, None, None),
    ("Scattering", 3, 0, None),
]
SENATE_2024 = [
    (SENATE_TITLE_2024, *[None] * 9),
    (
        "County",
        "Sen Dee \n(DEM)",
        "Sen Arr \n(REP)",
        "Sen Arr\n(CON)",
        "Sen Dee\n(WOR)",
        *SENATE_HEAD[5:],
        None,
    ),
    ("Alpha County ", *SENATE[2][1:], None),
    ("Beta County ", *SENATE[3][1:], None),
    (*SENATE[4], None),
    # Blank and Void are printed again in this row in 2024.
    ("Total Votes by Candidate", 550, 570, None, None, 10, 1, None, None, None),
]


def _house_title(district: int, election: str = "General Election") -> str:
    return f"Representative in Congress - District {district} - {election} - {DATE}"


def _house_title_2024(ordinal: str) -> str:
    return f"Representative in Congress {ordinal} Congressional District - General Election - {DATE_2024}"


def _district(lines: list[tuple], *, district: int = 7, title: str | None = None) -> list[tuple]:
    """A district sheet: a row per party line, a column per county, then the two total columns."""
    head = ("Candidate Name (Party)", *COUNTIES, "Total Votes by Party", "Total Votes by Candidate")
    body = [(label, a, b, a + (b or 0), by_candidate) for label, a, b, by_candidate in lines]
    by_county = ("Total Votes by County", *(sum(row[i] or 0 for row in body) for i in (1, 2, 3)), None)
    return [(title or _house_title(district), None, None, None, None), head, *body, by_county]


def _row(sheet: list[tuple], contest: tuple[str, int | None]) -> dict:
    """What the registered parser makes of one sheet's rows."""
    reader = ny._lines_by_county_rows if sheet[1][0] == "County" else ny._lines_by_candidate_rows
    lines, total = reader(sheet, where="book.xlsx / sheet")
    frame = ny.candidates(lines, total, where="book.xlsx / sheet")
    return se.from_candidates(
        frame[["party", "votes"]], state_po="NY", office=contest[0], district_num=contest[1]
    )


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def _swap(rows: list[tuple], old: tuple, new: tuple) -> list[tuple]:
    assert rows.count(old) == 1
    return [new if row == old else row for row in rows]


def _book(path: Path, sheets: dict[str, list[tuple]]) -> Path:
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets.items():
        sheet = book.create_sheet(name)
        for row in rows:
            sheet.append(row)
    book.save(path)
    return path


@pytest.mark.parametrize(
    ("title", "contest"),
    [
        (_house_title(7), ("us_house", 7)),
        (_house_title(26), ("us_house", 26)),
        ("Representative in Congress  -  District 3 - General Election", ("us_house", 3)),
        (SENATE_TITLE, ("us_senate", None)),
        ("U.S. Senator - General Election - " + DATE, ("us_senate", None)),
        (SENATE_TITLE_2024, ("us_senate", None)),
        (_house_title_2024("1st"), ("us_house", 1)),
        (_house_title_2024("2nd").replace("- Nov", "-  Nov"), ("us_house", 2)),
        (_house_title_2024("3rd"), ("us_house", 3)),
        (_house_title_2024("5th"), ("us_house", 5)),
        (_house_title_2024("11th"), ("us_house", 11)),
        (_house_title_2024("12th"), ("us_house", 12)),
        (_house_title_2024("13th"), ("us_house", 13)),
        (_house_title_2024("21st"), ("us_house", 21)),
        (_house_title_2024("22nd").replace("Election -", "Election  -"), ("us_house", 22)),
        (_house_title(7, "Special Election"), None),
        (_house_title(7) + " - To Fill Vacancy", None),
        (SENATE_TITLE + " (Unexpired Term)", None),
        ("State Senator - District 7 - General Election - " + DATE, None),
        ("State Senator 7th Senate District - General Election - " + DATE_2024, None),
        ("Member of Assembly 7th Assembly District - General Election - " + DATE_2024, None),
        ("Presidential - General Election - " + DATE_2024, None),
        ("Governor and Lieutenant Governor - General Election - " + DATE, None),
        ("Revision History", None),
        ("", None),
    ],
)
def test_a_contest_is_found_by_its_title(title: str, contest: tuple | None) -> None:
    assert ny.contest_of(title) == contest


@pytest.mark.parametrize(
    "title",
    [
        _house_title_2024("1th"),
        _house_title_2024("11st"),
        _house_title_2024("01st"),
        _house_title_2024("First"),
        _house_title_2024("1"),
        _house_title_2024("1st").replace("Congressional ", ""),
        _house_title_2024("1st") + " (continued)",
        _house_title(7, "Primary Election"),
        _house_title(7).replace("District 7", "7th Congressional District"),
        _house_title(7).replace("Representative in Congress", "US Representative"),
        _house_title(7).replace("Representative in Congress", "House of Representatives"),
        "CD 7 - General Election - " + DATE,
        "U.S. Senate - General Election - " + DATE,
        "United States Senate - General Election - " + DATE,
        "US Senate",
    ],
)
def test_a_federal_title_in_another_wording_is_refused(title: str, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unrecognised federal contest title"):
        ny.contest_of(title)
    book = _book(
        tmp_path / "book.xlsx",
        {"CD 12": _district(DISTRICT_12, district=12), "CD 7": _district(DISTRICT_7, title=title)},
    )
    for read in (se.extract, se.printed_facts):
        with pytest.raises(ValueError, match="unrecognised federal contest title"):
            read("NY", [book])


def test_a_district_sheet_adds_fusion_lines_per_candidate() -> None:
    lines, total = ny._lines_by_candidate_rows(_district(DISTRICT_7), where="book.xlsx / 7")
    assert total == 376
    assert lines["Dee Em (DEM)"] == 150 and lines["Arr Ee (REP)"] == 170  # the larger single line
    frame = ny.candidates(lines, total, where="book.xlsx / 7")
    assert frame.to_dict("records") == [
        {"candidate": "Dee Em", "party": "DEMOCRAT", "votes": 180},
        {"candidate": "Arr Ee", "party": "REPUBLICAN", "votes": 175},
        {"candidate": "Min Orr", "party": "OTHER", "votes": 7},
        {"candidate": "Scattering", "party": "OTHER", "votes": 3},
    ]
    row = _row(_district(DISTRICT_7), ("us_house", 7))
    assert _votes(row) == (180, 175, 10)  # blank and void ballots are votes for no one
    assert row["winner_party"] == "DEMOCRAT"  # the candidate with most votes over all their lines


def test_a_statewide_sheet_is_read_with_a_row_per_county() -> None:
    lines, total = ny._lines_by_county_rows(SENATE, where="book.xlsx / senate")
    assert total == 1134
    assert lines == {
        "Sen Dee (DEM)": 500,
        "Sen Arr (REP)": 520,
        "Sen Arr (CON)": 50,
        "Sen Dee (WOR)": 50,
        "Blank": 10,
        "Void": 1,
        "Scattering": 3,
    }
    row = _row(SENATE, ("us_senate", None))
    assert _votes(row) == (550, 570, 3)
    assert row["winner_party"] == "REPUBLICAN"


def test_a_candidate_on_minor_lines_only_counts_as_other() -> None:
    lines = [("Dee Em (DEM)", 10, 10, 20), ("Ind Ee (WOR)", 30, 10, 45), ("Ind Ee (GRE)", 5, 0, None)]
    row = _row(_district(lines), ("us_house", 7))
    assert _votes(row) == (20, 0, 45)
    assert row["winner_party"] == "OTHER"


def test_the_workbook_is_read_through_the_registered_parser(tmp_path: Path) -> None:
    sheets = {
        "Summary": [("General Election results",), ("Contest", "Sheet")],
        "Sheet 4": [
            ("State Senator - District 7 - General Election - " + DATE, None),
            ("Candidate Name (Party)", "Total Votes by Party"),
            ("Somebody Else (DEM)", 5),
        ],
        "Sheet 5": _district(DISTRICT_12, district=12),
        "Sheet 6": _district(DISTRICT_7),
        # A special election for the same seat is not the general-election contest.
        "Sheet 7": _district(DISTRICT_12, title=_house_title(7, "Special Election")),
        "Sheet 8": SENATE,
    }
    out = se.extract("NY", [_book(tmp_path / "2026 GE Accessible Results.xlsx", sheets)])
    assert list(out["office"]) == ["us_house", "us_house", "us_senate"]
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [7, 12, -1]
    assert list(out["dem_votes"]) == [180, 100, 550]
    assert list(out["rep_votes"]) == [175, 0, 570]
    assert list(out["other_votes"]) == [10, 0, 3]
    assert list(out["winner_party"]) == ["DEMOCRAT", "DEMOCRAT", "REPUBLICAN"]
    assert set(out["state_po"]) == {"NY"}


def test_the_2024_layout_is_read(tmp_path: Path) -> None:
    sheets = {
        "President": [("Presidential - General Election - " + DATE_2024,), ("County", "Pres Dee (DEM)")],
        "US Senate": SENATE_2024,
        "1st CD": _district(DISTRICT_12, title=_house_title_2024("1st")),
        "5th CD": [*_district(DISTRICT_5_2024, title=_house_title_2024("5th")), (None,) * 5],
        "7th SD": [("State Senator 7th Senate District - General Election - " + DATE_2024,)],
    }
    book = _book(tmp_path / "2024-ge-results.xlsx", sheets)
    out = se.extract("NY", [book])
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [1, 5, -1]
    assert list(out["dem_votes"]) == [100, 100, 550]
    assert list(out["rep_votes"]) == [0, 62, 570]  # 55 on the REP line, 7 on the line for two parties
    assert list(out["other_votes"]) == [0, 3, 3]
    assert list(out["winner_party"]) == ["DEMOCRAT", "DEMOCRAT", "REPUBLICAN"]
    assert se.printed_facts("NY", [book]) == {"election_years": {2024}}  # no status word is printed


def test_a_line_for_two_parties_belongs_to_its_candidate() -> None:
    title = _house_title_2024("5th")
    lines, total = ny._lines_by_candidate_rows(_district(DISTRICT_5_2024, title=title), where="b / 5th CD")
    assert lines["Arr Ee (CON, CS)"] == 7
    frame = ny.candidates(lines, total, where="b / 5th CD")
    assert frame["candidate"].tolist() == ["Dee Em", "Arr Ee", "Scattering"]
    # The printed candidate total still decides: without the line the sheet does not add up.
    alone = [row for row in DISTRICT_5_2024 if row[0] != "Arr Ee (CON, CS)"]
    with pytest.raises(ValueError, match="Arr Ee's lines add up to 55, printed candidate total 62"):
        ny._lines_by_candidate_rows(_district(alone, title=title), where="b / 5th CD")
    both = [("Dee Em (DEM, REP)", 1, 1, 2)]
    with pytest.raises(ValueError, match="Dee Em is on both major-party lines"):
        _row(_district(both, title=title), ("us_house", 5))
    for label in ("Arr Ee (CON,CS)", "Arr Ee (CON/CS)", "Arr Ee (CON, CS, WOR)", "Arr Ee (CON) (, CS)"):
        with pytest.raises(ValueError, match="is not 'Name \\(PARTY\\)'"):
            _row(_district([("Dee Em (DEM)", 9, 9, 18), (label, 1, 1, None)], title=title), ("us_house", 5))


def test_only_an_empty_column_may_have_no_heading() -> None:
    for i, cell in ((2, 5), (4, 0), (1, "Percent")):
        sheet = list(SENATE_2024)
        sheet[i] = (*sheet[i][:-1], cell)
        with pytest.raises(ValueError, match="unexpected (header|candidate)|no heading over column 10|total"):
            ny._lines_by_county_rows(sheet, where="book.xlsx / US Senate")
    sheet = [row[:3] + (None,) + row[3:] for row in _district(DISTRICT_7)]
    with pytest.raises(ValueError, match="book.xlsx / 7: unexpected header, no heading over column 4"):
        ny._lines_by_candidate_rows(sheet, where="book.xlsx / 7")
    wide = _district(DISTRICT_7)
    wide[3] = (*wide[3], 12)
    with pytest.raises(ValueError, match="no heading over column 6"):
        ny._lines_by_candidate_rows(wide, where="book.xlsx / 7")


def test_columns_are_found_by_heading() -> None:
    sheet = [(row[0], row[4], row[2], row[3], row[1]) for row in _district(DISTRICT_7)]
    assert ny._lines_by_candidate_rows(sheet, where="x") == ny._lines_by_candidate_rows(
        _district(DISTRICT_7), where="x"
    )
    senate = [(row[0], row[8], *row[1:8]) for row in SENATE]
    assert _votes(_row([SENATE[0], *senate[1:]], ("us_senate", None))) == (550, 570, 3)


def test_a_row_with_votes_but_no_label_is_refused() -> None:
    sheet = [*_district(DISTRICT_7), (None, 1, 0, 1, None)]
    with pytest.raises(ValueError, match="book.xlsx / 7: a row without a label holds \\[1, 0, 1\\]"):
        ny._lines_by_candidate_rows(sheet, where="book.xlsx / 7")
    with pytest.raises(ValueError, match="a row without a label holds"):
        ny._lines_by_county_rows([*SENATE[:3], (" ", *SENATE[3][1:]), *SENATE[4:]], where="x / senate")


def test_a_sheet_without_a_title_or_without_rows_is_refused(tmp_path: Path) -> None:
    good = _district(DISTRICT_12, district=12)
    untitled = [(None,) * 5, *_district(DISTRICT_7)[1:]]
    with pytest.raises(ValueError, match="book.xlsx / CD 7: no contest title in cell A1"):
        se.extract("NY", [_book(tmp_path / "book.xlsx", {"CD 12": good, "CD 7": untitled})])
    for name, headed in (("CD 7", _district(DISTRICT_7)[1:]), ("Senate", SENATE[1:])):  # title row taken away
        with pytest.raises(ValueError, match=f"cut.xlsx / {name}: no contest title over the column headings"):
            se.extract("NY", [_book(tmp_path / "cut.xlsx", {"CD 12": good, name: headed})])
    bare = {"CD 12": good, "CD 7": [(_house_title(7),)]}
    with pytest.raises(ValueError, match="bare.xlsx / CD 7: unexpected header, the sheet is empty"):
        se.extract("NY", [_book(tmp_path / "bare.xlsx", bare)])
    # A sheet with nothing in it holds no contest.
    assert len(se.extract("NY", [_book(tmp_path / "empty.xlsx", {"CD 12": good, "Sheet1": []})])) == 1


def test_a_workbook_without_a_federal_sheet_or_with_a_seat_twice_is_refused(tmp_path: Path) -> None:
    other = {"Sheet 1": _district(DISTRICT_12, title="State Senator - District 7 - General Election")}
    with pytest.raises(ValueError, match="no U.S. House or Senate general-election sheet found"):
        se.extract("NY", [_book(tmp_path / "state.xlsx", other)])
    twice = {"Sheet 1": _district(DISTRICT_7), "Sheet 2": _district(DISTRICT_7)}
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("NY", [_book(tmp_path / "twice.xlsx", twice)])


def test_a_broken_sheet_fails_the_whole_workbook(tmp_path: Path) -> None:
    broken = _swap(_district(DISTRICT_12, district=12), ("Blank", 9, 1, 10, None), ("Blank", 9, 1, 11, None))
    sheets = {"Sheet 1": _district(DISTRICT_7), "Sheet 2": broken}
    with pytest.raises(ValueError, match="book.xlsx / Sheet 2: 'Blank' counties do not add up"):
        se.extract("NY", [_book(tmp_path / "book.xlsx", sheets)])


@pytest.mark.parametrize("cell", ["12", 1.5, -1, True])
def test_a_vote_count_that_is_not_a_whole_number_is_refused(cell: object) -> None:
    sheet = _swap(_district(DISTRICT_7), ("Void", 1, 0, 1, None), ("Void", cell, 0, 1, None))
    with pytest.raises(ValueError, match="Void: vote count .* is not a whole number"):
        ny._lines_by_candidate_rows(sheet, where="book.xlsx / 7")


def test_an_empty_cell_is_zero_and_a_whole_float_is_a_count() -> None:
    sheet = _swap(_district(DISTRICT_7), ("Void", 1, 0, 1, None), ("Void", 1.0, None, 1.0, None))
    assert _votes(_row(sheet, ("us_house", 7))) == (180, 175, 10)


def test_a_district_sheet_with_another_header_is_refused() -> None:
    sheet = _district(DISTRICT_7)
    for head in (("Candidate", *sheet[1][1:]), ("Candidate Name (Party)", *COUNTIES, "Total")):
        with pytest.raises(ValueError, match="book.xlsx / 7: unexpected header"):
            ny._lines_by_candidate_rows([sheet[0], head, *sheet[2:]], where="book.xlsx / 7")


def test_a_district_row_must_add_up_across_counties() -> None:
    sheet = _swap(
        _district(DISTRICT_7), ("Dee Em (DEM)", 100, 50, 150, 180), ("Dee Em (DEM)", 100, 50, 160, 180)
    )
    with pytest.raises(ValueError, match="'Dee Em \\(DEM\\)' counties do not add up to its total \\(160\\)"):
        ny._lines_by_candidate_rows(sheet, where="book.xlsx / 7")
    sheet = _district(DISTRICT_7)
    sheet[-1] = ("Total Votes by County", 245, 131, 377, None)
    with pytest.raises(ValueError, match="'Total Votes by County' counties do not add up"):
        ny._lines_by_candidate_rows(sheet, where="book.xlsx / 7")


def test_a_repeated_row_or_a_row_after_the_county_totals_is_refused() -> None:
    sheet = _district(DISTRICT_7)
    with pytest.raises(ValueError, match="unexpected row 'Dee Em \\(DEM\\)'"):
        ny._lines_by_candidate_rows([*sheet[:3], sheet[2], *sheet[3:]], where="book.xlsx / 7")
    with pytest.raises(ValueError, match="unexpected row 'Late Row \\(GRE\\)'"):
        ny._lines_by_candidate_rows([*sheet, ("Late Row (GRE)", 1, 1, 2, None)], where="book.xlsx / 7")


def test_a_district_sheet_without_its_county_totals_is_refused() -> None:
    with pytest.raises(ValueError, match="no 'Total Votes by County' row"):
        ny._lines_by_candidate_rows(_district(DISTRICT_7)[:-1], where="book.xlsx / 7")


def test_lines_must_add_up_to_the_printed_candidate_total() -> None:
    sheet = _swap(
        _district(DISTRICT_7), ("Dee Em (DEM)", 100, 50, 150, 180), ("Dee Em (DEM)", 100, 50, 150, 181)
    )
    with pytest.raises(ValueError, match="Dee Em's lines add up to 180, printed candidate total 181"):
        ny._lines_by_candidate_rows(sheet, where="book.xlsx / 7")
    senate = _swap(
        SENATE, SENATE[5], ("Total Votes by Candidate", 550, 560, None, None, None, None, None, None)
    )
    with pytest.raises(ValueError, match="Sen Arr's lines add up to 570, printed candidate total 560"):
        ny._lines_by_county_rows(senate, where="book.xlsx / senate")


def test_rows_must_add_up_to_the_printed_contest_total() -> None:
    sheet = _district(DISTRICT_7)
    sheet[-1] = ("Total Votes by County", 245, 132, 377, None)
    with pytest.raises(ValueError, match="book.xlsx / sheet: 'Beta County' adds up to 131, printed 132"):
        _row(sheet, ("us_house", 7))
    # The contest total is right, but one vote stands under the wrong county.
    sheet[-1] = ("Total Votes by County", 244, 132, 376, None)
    with pytest.raises(ValueError, match="'Alpha County' adds up to 245, printed 244"):
        _row(sheet, ("us_house", 7))
    with pytest.raises(ValueError, match="rows add up to 3, printed total 4"):
        ny.candidates({"Dee Em (DEM)": 2, "Blank": 1}, 4, where="book.xlsx / sheet")


def test_a_row_that_is_not_a_party_line_is_refused() -> None:
    for label in ("Dee Em", "Dee Em (Democratic)", "Dee Em (D)", "Total"):
        with pytest.raises(ValueError, match="is not 'Name \\(PARTY\\)', .*Blank, Void or Scattering"):
            _row(_district([(label, 10, 10, None), ("Arr Ee (REP)", 5, 5, 10)]), ("us_house", 7))


def test_a_sheet_without_candidate_rows_is_refused() -> None:
    with pytest.raises(ValueError, match="no candidate rows"):
        _row(_district([("Blank", 5, 5, None), ("Scattering", 1, 0, None)]), ("us_house", 7))


def test_a_candidate_on_both_major_party_lines_is_refused() -> None:
    lines = [("Dee Em (DEM)", 10, 10, 30), ("Dee Em (REP)", 5, 5, None), ("Scattering", 0, 0, None)]
    with pytest.raises(ValueError, match="Dee Em is on both major-party lines; review by hand"):
        _row(_district(lines), ("us_house", 7))


def test_a_statewide_sheet_with_another_header_is_refused() -> None:
    for head in (("Counties", *SENATE_HEAD[1:]), (*SENATE_HEAD[:-1], "Total")):
        with pytest.raises(ValueError, match="book.xlsx / senate: unexpected header"):
            ny._lines_by_county_rows([SENATE[0], head, *SENATE[2:]], where="book.xlsx / senate")


def test_a_statewide_county_row_must_add_up() -> None:
    senate = _swap(SENATE, SENATE[3], ("Beta County", 200, 150, 20, 10, 4, 0, 1, 386))
    with pytest.raises(ValueError, match="'Beta County' does not add up to its county total"):
        ny._lines_by_county_rows(senate, where="book.xlsx / senate")


def test_statewide_counties_must_add_up_to_the_party_totals_row() -> None:
    senate = _swap(SENATE, SENATE[4], ("Total Votes by Party", 501, 520, 50, 50, 10, 1, 3, 1135))
    with pytest.raises(ValueError, match="counties do not add up to the 'Total Votes by Party' row"):
        ny._lines_by_county_rows(senate, where="book.xlsx / senate")
    with pytest.raises(ValueError, match="no 'Total Votes by Party' row"):
        ny._lines_by_county_rows([*SENATE[:4], SENATE[5]], where="book.xlsx / senate")


def test_a_statewide_county_row_after_the_totals_is_refused() -> None:
    with pytest.raises(ValueError, match="county row 'Gamma County' after the totals"):
        ny._lines_by_county_rows(
            [*SENATE, ("Gamma County", 1, 0, 0, 0, 0, 0, 0, 1)], where="book.xlsx / senate"
        )


def test_a_repeated_statewide_column_is_refused() -> None:
    head = ("County", "Sen Dee (DEM)", "Sen Arr (REP)", "Sen Arr (REP)", *SENATE_HEAD[4:])
    with pytest.raises(ValueError, match="repeated column heading"):
        ny._lines_by_county_rows([SENATE[0], head, *SENATE[2:5]], where="book.xlsx / senate")


def test_a_district_sheet_without_the_candidate_total_column_is_refused() -> None:
    # Without the column nothing ties a line with a variant spelling to its candidate:
    # the two lines below would be read as two candidates, 170 and 5 votes.
    lines = [
        ("Dee Em (DEM)", 100, 50, None),
        ("Arr Ee (REP)", 110, 60, None),
        ("Arr E. Ee (CON)", 3, 2, None),
    ]
    sheet = [row[:-1] for row in _district(lines)]
    assert sheet[1][-1] == "Total Votes by Party"
    with pytest.raises(ValueError, match="book.xlsx / 7: no 'Total Votes by Candidate' column"):
        ny._lines_by_candidate_rows(sheet, where="book.xlsx / 7")
    whole = [row[:-1] for row in _district(DISTRICT_7)]
    with pytest.raises(ValueError, match="no 'Total Votes by Candidate' column"):
        ny._lines_by_candidate_rows(whole, where="book.xlsx / 7")


def test_a_statewide_sheet_without_the_candidate_total_row_is_refused() -> None:
    with pytest.raises(ValueError, match="book.xlsx / senate: no 'Total Votes by Candidate' row"):
        ny._lines_by_county_rows(SENATE[:5], where="book.xlsx / senate")


def test_a_candidate_without_a_printed_candidate_total_is_refused() -> None:
    # A second line under another spelling: the printed total no longer matches the first
    # spelling's lines, and the second spelling has no printed total of its own.
    variant = _swap(
        _district(DISTRICT_7), ("Arr Ee (CON)", 3, 2, 5, None), ("Arr E. Ee (CON)", 3, 2, 5, None)
    )
    with pytest.raises(ValueError, match="book.xlsx / 7: no printed candidate total for Arr E. Ee"):
        ny._lines_by_candidate_rows(variant, where="book.xlsx / 7")
    blank = _swap(_district(DISTRICT_7), ("Min Orr (LBT)", 4, 3, 7, 7), ("Min Orr (LBT)", 4, 3, 7, None))
    with pytest.raises(ValueError, match="no printed candidate total for Min Orr"):
        ny._lines_by_candidate_rows(blank, where="book.xlsx / 7")
    short = [row if row[0] != "Min Orr (LBT)" else row[:-1] for row in _district(DISTRICT_7)]
    with pytest.raises(ValueError, match="no printed candidate total for Min Orr"):
        ny._lines_by_candidate_rows(short, where="book.xlsx / 7")
    senate = _swap(
        SENATE, SENATE[5], ("Total Votes by Candidate", 550, None, None, None, None, None, None, None)
    )
    with pytest.raises(ValueError, match="book.xlsx / senate: no printed candidate total for Sen Arr"):
        ny._lines_by_county_rows(senate, where="book.xlsx / senate")
    head = ("County", "Sen Dee (DEM)", "Sen Arr (REP)", "Sen A. Arr (CON)", *SENATE_HEAD[4:])
    with pytest.raises(ValueError, match="no printed candidate total for Sen A. Arr"):
        ny._lines_by_county_rows([SENATE[0], head, *SENATE[2:]], where="book.xlsx / senate")


def test_every_printed_candidate_total_is_compared() -> None:
    # A total printed beside each line of a candidate, one of them wrong.
    sheet = _swap(
        _district(DISTRICT_7), ("Dee Em (WOR)", 20, 10, 30, None), ("Dee Em (WOR)", 20, 10, 30, 181)
    )
    with pytest.raises(ValueError, match="Dee Em's lines add up to 180, printed candidate total 181"):
        ny._lines_by_candidate_rows(sheet, where="book.xlsx / 7")
    senate = _swap(SENATE_2024, SENATE_2024[5], (*SENATE_2024[5][:5], 11, *SENATE_2024[5][6:]))
    with pytest.raises(ValueError, match="Blank's lines add up to 10, printed candidate total 11"):
        ny._lines_by_county_rows(senate, where="book.xlsx / US Senate")
    beside = [*_district(DISTRICT_7)[:-1], ("Total Votes by County", 245, 131, 376, 376)]
    with pytest.raises(ValueError, match="unexpected candidate total 376 beside 'Total Votes by County'"):
        ny._lines_by_candidate_rows(beside, where="book.xlsx / 7")


def test_an_empty_total_is_not_read_as_zero() -> None:
    # As in a workbook saved without the results of its formulas.
    sheet = _district(DISTRICT_12, district=12)
    empty = [sheet[0], sheet[1], *[(row[0], None, None, None, None) for row in sheet[2:]]]
    empty[2] = ("Sol Oh (DEM)", None, None, None, 0)
    with pytest.raises(ValueError, match="book.xlsx / 12 Sol Oh \\(DEM\\): no printed total"):
        ny._lines_by_candidate_rows(empty, where="book.xlsx / 12")
    senate = _swap(SENATE, SENATE[2], (*SENATE[2][:-1], None))
    with pytest.raises(ValueError, match="book.xlsx / senate Alpha County: no printed total"):
        ny._lines_by_county_rows(senate, where="book.xlsx / senate")


def test_a_repeated_statewide_row_is_refused() -> None:
    for i in (2, 4):
        with pytest.raises(ValueError, match=f"repeated row '{SENATE[i][0]}'"):
            ny._lines_by_county_rows([*SENATE[: i + 1], SENATE[i], *SENATE[i + 1 :]], where="x / senate")


def test_the_printed_election_year_is_read_from_the_sheet_titles(tmp_path: Path) -> None:
    sheets = {
        "Revision History": [("Revision History",), ("Date", None, "Changed on January 5, 2027")],
        "Sheet 5": _district(DISTRICT_12, district=12),
        "Sheet 8": SENATE,
    }
    book = _book(tmp_path / "2026 GE Accessible Results.xlsx", sheets)
    assert se.printed_facts("NY", [book]) == {"election_years": {2026}}  # no status word is printed
    earlier = _house_title(7).replace(DATE, "November 5, 2024")
    old = _book(tmp_path / "renamed 2026.xlsx", {"CD 7": _district(DISTRICT_7, title=earlier)})
    assert se.printed_facts("NY", [old]) == {"election_years": {2024}}
    # A state contest of another year in the same workbook is reported, not passed over.
    state = "State Senator - District 7 - General Election - November 5, 2024"
    mixed = _book(
        tmp_path / "mixed.xlsx",
        {"CD 7": _district(DISTRICT_7), "SD 7": _district(DISTRICT_12, title=state)},
    )
    assert se.printed_facts("NY", [mixed]) == {"election_years": {2024, 2026}}
    assert se.printed_facts("NY", [book, old]) == {"election_years": {2024, 2026}}


def test_printed_facts_without_a_date_are_empty_and_another_workbook_is_refused(tmp_path: Path) -> None:
    undated = "Representative in Congress - District 7 - General Election"
    book = _book(tmp_path / "undated.xlsx", {"CD 7": _district(DISTRICT_7, title=undated)})
    assert se.printed_facts("NY", [book]) == {}
    other = _book(
        tmp_path / "state.xlsx", {"SD 7": [("State Senator - District 7 - General Election - " + DATE,)]}
    )
    with pytest.raises(ValueError, match="NY: no U.S. House or Senate general-election sheet found"):
        se.printed_facts("NY", [other])

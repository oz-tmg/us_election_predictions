"""Wisconsin County by County Report workbook: contests by title, county rows checked (synthetic)."""

from pathlib import Path

import pytest
from openpyxl import Workbook

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import wi_county

BANNER = "WEC Canvass Reporting System\nCounty by County Report"
ELECTION = "2026 General Election"
SENATE = "UNITED STATES SENATOR"
HOUSE_1 = "REPRESENTATIVE IN CONGRESS DISTRICT 1"
HOUSE_8 = "REPRESENTATIVE IN CONGRESS DISTRICT 8 (Term Jan. 3, 2027 - Jan. 3, 2029)"
HOUSE_8_UNEXPIRED = "REPRESENTATIVE IN CONGRESS DISTRICT 8:  Term ending Jan. 3, 2027"
STATE = "STATE SENATOR DISTRICT 2"

Candidates = list[tuple[str | None, str | None]]
Counties = dict[str, list[int | None]]


def _sheet(title: str, candidates: Candidates, counties: Counties, *, title_row: int = 3) -> list[list]:
    """One contest sheet: (party code, name) per column, votes per county in the same order."""
    rows: list[list] = [[None, BANNER], [None, ELECTION]]
    rows += [[None]] * (title_row - 3) + [[title], [None]]
    rows.append(["County", None, "Total Votes Cast", *(party for party, _ in candidates)])
    rows.append([None, None, None, *(name for _, name in candidates)])
    for county, votes in counties.items():
        rows.append([f"{county} ", None, sum(v or 0 for v in votes), *votes])
    totals = [sum(votes[k] or 0 for votes in counties.values()) for k in range(len(candidates))]
    rows.append(
        [
            "Office Totals:",
            None,
            sum(totals),
            *(None if c == (None, None) else t for c, t in zip(candidates, totals, strict=True)),
        ]
    )
    rows.append([None])
    return rows


def _two_way(dem: list[int], rep: list[int], scattering: list[int]) -> tuple[Candidates, Counties]:
    candidates: Candidates = [("DEM", "Dee Em"), ("REP", "Arr Ee"), ("", "SCATTERING")]
    counties = {f"COUNTY{k}": [d, r, s] for k, (d, r, s) in enumerate(zip(dem, rep, scattering, strict=True))}
    return candidates, counties


def _book(*contests: tuple[str, list[list]]) -> list[tuple[str, list[list]]]:
    document_map = [["County by County Report"], *([None, title] for title, _ in contests), [None]]
    sheets = [(f"Sheet{n}", rows) for n, (_, rows) in enumerate(contests, start=2)]
    return [("Document map", document_map), *sheets]


def _contest(title: str, dem: list[int], rep: list[int], scattering: list[int]) -> tuple[str, list[list]]:
    return title, _sheet(title, *_two_way(dem, rep, scattering))


SENATE_SHEET = _sheet(
    SENATE,
    [
        ("DEM", "Sen Dee"),
        ("REP", "Sen Arr"),
        ("IND", "Ind Ee"),
        (None, None),
        ("NP", "Wright Inn (write-in)"),
        ("", "Second Inn (write-in)"),
        ("", "SCATTERING"),
    ],
    {"ALPHA": [500, 450, 30, None, 2, 1, 4], "BETA": [300, 420, 10, None, 0, 0, 1]},
    title_row=4,
)
BOOK = _book(
    (SENATE, SENATE_SHEET),
    (HOUSE_8_UNEXPIRED, _sheet(HOUSE_8_UNEXPIRED, *_two_way([70, 20], [60, 25], [1, 0]))),
    _contest(HOUSE_8, [71, 21], [66, 27], [2, 0]),
    _contest(HOUSE_1, [120, 60], [100, 90], [3, 1]),
    _contest(STATE, [10, 11], [12, 13], [0, 0]),
)


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _save(sheets: list[tuple[str, list[list]]], path: Path) -> Path:
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets:
        sheet = book.create_sheet(name)
        for row in rows:
            sheet.append(row)
    book.save(path)
    return path


def test_federal_contests_are_read_from_the_office_totals_row() -> None:
    races = _by_race(wi_county.wisconsin_county_sheets(BOOK, source="book.xlsx"))
    assert set(races) == {("us_senate", None), ("us_house", 1), ("us_house", 8)}
    senate, first = races[("us_senate", None)], races[("us_house", 1)]
    assert (senate["dem_votes"], senate["rep_votes"], senate["other_votes"]) == (800, 870, 48)
    assert senate["winner_party"] == "REPUBLICAN"
    assert (first["dem_votes"], first["rep_votes"], first["other_votes"]) == (180, 190, 4)
    assert wi_county.county_report_election(BOOK) == ELECTION


def test_an_unexpired_term_sheet_is_skipped_and_the_full_term_is_the_seat() -> None:
    eighth = _by_race(wi_county.wisconsin_county_sheets(BOOK))[("us_house", 8)]
    assert (eighth["dem_votes"], eighth["rep_votes"], eighth["other_votes"]) == (92, 93, 2)
    assert eighth["winner_party"] == "REPUBLICAN"


def test_the_workbook_on_disk_is_detected_and_read(tmp_path: Path) -> None:
    path = _save(BOOK, tmp_path / "County by County Report.xlsx")
    assert wi_county.is_county_report_file(path)
    races = _by_race(wi_county.wisconsin_county_report(path))
    assert races[("us_house", 1)]["rep_votes"] == 190
    assert len(races) == 3


def test_a_ward_by_ward_workbook_is_not_this_layout(tmp_path: Path) -> None:
    ward = [
        ["WEC Canvass Reporting System"],
        [None],
        ["Ward by Ward Report"],
        [None],
        [ELECTION],
        [None],
        [HOUSE_1],
        [None],
        ["", None, None, "Total Votes Cast", "DEM", "REP"],
        [None, None, None, None, "Dee Em", "Arr Ee"],
        ["U.S. Congressional District: 1", "ALPHA ", "Town of ALPHA Ward 1", 30, 10, 20],
        ["Office Totals:", None, None, 30, 10, 20],
    ]
    sheets = [("Document map", [["Ward by Ward Report by Congressional District"], [None, HOUSE_1]])]
    sheets.append(("Sheet2", ward))
    assert not wi_county.is_county_report(sheets)
    assert not wi_county.is_county_report_file(_save(sheets, tmp_path / "WardbyWard_byCD.xlsx"))


def test_county_rows_that_do_not_add_up_to_office_totals_are_refused() -> None:
    title, rows = _contest(HOUSE_1, [120, 60], [100, 90], [3, 1])
    rows[-2][2:5] = [375, 181, 190]  # the row still adds up across, but not down
    with pytest.raises(ValueError, match="county rows add up to"):
        wi_county.wisconsin_county_sheets(_book((title, rows)), source="book.xlsx")


def test_total_votes_cast_must_be_the_sum_of_the_candidate_columns() -> None:
    title, rows = _contest(HOUSE_1, [120, 60], [100, 90], [3, 1])
    rows[6][2] += 5
    with pytest.raises(ValueError, match="COUNTY0 Total Votes Cast 228 is not the sum"):
        wi_county.wisconsin_county_sheets(_book((title, rows)))


def test_two_regular_contests_for_one_seat_are_refused() -> None:
    again = "REPRESENTATIVE IN CONGRESS DISTRICT 1 (Term Jan. 3, 2027 - Jan. 3, 2029)"
    book = _book(_contest(HOUSE_1, [5], [4], [0]), _contest(again, [5], [4], [0]))
    with pytest.raises(ValueError, match="second regular contest"):
        wi_county.wisconsin_county_sheets(book)


@pytest.mark.parametrize("copies", [0, 2])
def test_a_sheet_needs_exactly_one_office_totals_row(copies: int) -> None:
    title, rows = _contest(HOUSE_1, [120, 60], [100, 90], [3, 1])
    totals = rows.pop(-2)
    rows[-1:-1] = [totals] * copies
    with pytest.raises(ValueError, match="expected one 'Office Totals:' row"):
        wi_county.wisconsin_county_sheets(_book((title, rows)))


def test_a_named_candidate_without_a_party_code_is_refused() -> None:
    candidates: Candidates = [("DEM", "Dee Em"), ("", "Noah Code"), ("", "SCATTERING")]
    rows = _sheet(HOUSE_1, candidates, {"ALPHA": [9, 8, 0]})
    with pytest.raises(ValueError, match="no party code over candidate column 5"):
        wi_county.wisconsin_county_sheets(_book((HOUSE_1, rows)))


def test_an_unrecognised_federal_title_is_refused_rather_than_skipped() -> None:
    title = "REPRESENTATIVE IN CONGRESS DISTRICT 1 RECOUNT"
    with pytest.raises(ValueError, match="unrecognised federal contest title"):
        wi_county.wisconsin_county_sheets(_book(_contest(title, [5], [4], [0])))


def test_a_document_map_that_lists_other_contests_is_refused() -> None:
    book = _book(_contest(HOUSE_1, [5], [4], [0]), _contest(STATE, [5], [4], [0]))
    book[0][1].insert(1, [None, "REPRESENTATIVE IN CONGRESS DISTRICT 2"])
    with pytest.raises(ValueError, match="document map and the contest sheets"):
        wi_county.wisconsin_county_sheets(book)


def test_a_workbook_without_a_federal_contest_is_refused() -> None:
    with pytest.raises(ValueError, match="no U.S. Senate or regular U.S. House contest"):
        wi_county.wisconsin_county_sheets(_book(_contest(STATE, [5], [4], [0])))


# --- through the registered Wisconsin parser ---------------------------------------------


def _ward_sheet(title: str, dem: int, rep: int, *, election: str = ELECTION) -> list[list]:
    """One contest sheet of the Ward by Ward Report, the layout ``state_parsers.wisconsin`` reads."""
    return [
        ["WEC Canvass Reporting System"],
        [None],
        ["Ward by Ward Report"],
        [None],
        [election],
        [None],
        [title],
        [None],
        ["", None, None, "Total Votes Cast", "DEM", "REP"],
        [None, None, None, None, "Dee Em", "Arr Ee"],
        ["U.S. Congressional District: 1", "ALPHA ", "Town of ALPHA Ward 1", dem + rep, dem, rep],
        ["Office Totals:", None, None, dem + rep, dem, rep],
    ]


def _ward_book(*contests: tuple[str, list[list]]) -> list[tuple[str, list[list]]]:
    document_map = [["Ward by Ward Report by Congressional District"], *([None, t] for t, _ in contests)]
    return [("Document map", document_map), *((f"Sheet{n}", rows) for n, (_, rows) in enumerate(contests, 2))]


def test_the_registered_parser_hands_a_county_report_to_this_reader(tmp_path: Path) -> None:
    out = se.extract("WI", [_save(BOOK, tmp_path / "County by County Report.xlsx")])
    assert list(out["office"]) == ["us_house", "us_house", "us_senate"]
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [1, 8, -1]
    assert list(out["dem_votes"]) == [180, 92, 800]
    assert list(out["rep_votes"]) == [190, 93, 870]
    assert list(out["other_votes"]) == [4, 2, 48]
    assert list(out["winner_party"]) == ["REPUBLICAN", "REPUBLICAN", "REPUBLICAN"]
    assert set(out["state_po"]) == {"WI"}


def test_the_registered_parser_still_reads_a_ward_by_ward_workbook(tmp_path: Path) -> None:
    ward = _ward_book((HOUSE_1, _ward_sheet(HOUSE_1, 10, 20)), (SENATE, _ward_sheet(SENATE, 31, 30)))
    out = se.extract("WI", [_save(ward, tmp_path / "WardbyWard_byCD.xlsx")])
    assert list(out["office"]) == ["us_house", "us_senate"]
    assert list(out["dem_votes"]) == [10, 31] and list(out["rep_votes"]) == [20, 30]


def test_the_two_workbooks_of_one_canvass_together_are_refused(tmp_path: Path) -> None:
    ward = _save(_ward_book((HOUSE_1, _ward_sheet(HOUSE_1, 10, 20))), tmp_path / "WardbyWard_byCD.xlsx")
    county = _save(BOOK, tmp_path / "County by County Report.xlsx")
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("WI", [county, ward])


def test_a_broken_county_report_fails_through_the_registered_parser(tmp_path: Path) -> None:
    title, rows = _contest(HOUSE_1, [120, 60], [100, 90], [3, 1])
    rows[6][2] += 5
    path = _save(_book((title, rows)), tmp_path / "County by County Report.xlsx")
    with pytest.raises(
        ValueError, match="County by County Report.xlsx / Sheet2 / .*: COUNTY0 Total Votes Cast"
    ):
        se.extract("WI", [path])


@pytest.mark.parametrize("value", [True, False, -1, 1.5, float("inf"), float("nan"), "12", None])
def test_a_cell_that_is_not_a_whole_count_is_refused(value: object) -> None:
    with pytest.raises(ValueError, match="book.xlsx row 7: .* is not a vote count"):
        wi_county._count(value, where="book.xlsx row 7")


def test_whole_numbers_are_counts() -> None:
    assert [wi_county._count(v, where="x") for v in (0, 12, 12.0)] == [0, 12, 12]


# --- what the workbooks print about themselves --------------------------------------------


def _relabel(sheets: list[tuple[str, list[list]]], election: str) -> list[tuple[str, list[list]]]:
    return [
        (name, [[election if v == ELECTION else v for v in row] for row in rows]) for name, rows in sheets
    ]


def test_the_election_year_is_read_from_a_county_report(tmp_path: Path) -> None:
    new = _save(BOOK, tmp_path / "new.xlsx")
    assert se.printed_facts("WI", [new]) == {"election_years": {2026}}  # no status word is printed
    # Terms in contest titles ("Term ending Jan. 3, 2027") are not the election.
    old = _save(_relabel(BOOK, "2024 General Election"), tmp_path / "County 2026 renamed.xlsx")
    assert se.printed_facts("WI", [old]) == {"election_years": {2024}}
    assert se.printed_facts("WI", [new, old]) == {"election_years": {2024, 2026}}
    mixed = [*BOOK[:-1], (BOOK[-1][0], _relabel(BOOK[-1:], "2024 General Election")[0][1])]
    assert se.printed_facts("WI", [_save(mixed, tmp_path / "mixed.xlsx")]) == {"election_years": {2024, 2026}}


def test_the_election_year_is_read_from_a_ward_by_ward_workbook(tmp_path: Path) -> None:
    ward = _ward_book((HOUSE_1, _ward_sheet(HOUSE_1, 10, 20)), (SENATE, _ward_sheet(SENATE, 31, 30)))
    assert se.printed_facts("WI", [_save(ward, tmp_path / "ward.xlsx")]) == {"election_years": {2026}}
    old = _ward_book((HOUSE_1, _ward_sheet(HOUSE_1, 10, 20, election="2024 General Election")))
    assert se.printed_facts("WI", [_save(old, tmp_path / "WardbyWard_2026.xlsx")]) == {
        "election_years": {2024}
    }


def test_a_workbook_that_prints_no_election_year_gives_no_facts(tmp_path: Path) -> None:
    unnamed = _save(_relabel(BOOK, "General Election"), tmp_path / "unnamed.xlsx")
    assert se.printed_facts("WI", [unnamed]) == {}
    plain = _save([("Sheet1", [["Results 2026"], [None, "2026 General Election"]])], tmp_path / "plain.xlsx")
    assert se.printed_facts("WI", [plain]) == {}
    bare = _ward_book((HOUSE_1, _ward_sheet(HOUSE_1, 10, 20)))
    bare[1][1][2] = ["Another Report"]  # without the banner, cell A5 is not known to be the election
    assert se.printed_facts("WI", [_save(bare, tmp_path / "bare.xlsx")]) == {}

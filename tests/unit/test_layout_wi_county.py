"""Wisconsin's two canvass workbooks, by county and by ward: columns by heading, rows checked (synthetic)."""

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

ALL_COUNTIES = wi_county._WI_COUNTIES


@pytest.fixture(autouse=True)
def _a_state_of_one_county(monkeypatch: pytest.MonkeyPatch) -> None:
    """The invented workbooks hold one to three counties; one test puts the real number back."""
    monkeypatch.setattr(wi_county, "_WI_COUNTIES", 1)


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
    assert wi_county.canvass_election(BOOK) == ELECTION


def test_an_unexpired_term_sheet_is_skipped_and_the_full_term_is_the_seat() -> None:
    eighth = _by_race(wi_county.wisconsin_county_sheets(BOOK))[("us_house", 8)]
    assert (eighth["dem_votes"], eighth["rep_votes"], eighth["other_votes"]) == (92, 93, 2)
    assert eighth["winner_party"] == "REPUBLICAN"


def test_the_workbook_on_disk_is_detected_and_read(tmp_path: Path) -> None:
    path = _save(BOOK, tmp_path / "County by County Report.xlsx")
    races = _by_race(wi_county.wisconsin_workbook(path))
    assert races[("us_house", 1)]["rep_votes"] == 190
    assert len(races) == 3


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


@pytest.mark.parametrize(
    "title",
    [
        "REPRESENTATIVE IN CONGRESS DISTRICT 1 RECOUNT",
        "REPRESENTATIVE IN CONGRESS DISTRICT 1: Term ending",
        "REPRESENTATIVE TO CONGRESS DISTRICT 1",
        "Representative in Congress District 1",
        "UNITED STATES SENATOR (Term Jan. 3, 2027 - Jan. 3, 2033)",
        "UNITED STATES SENATOR: Term ending Jan. 3, 2029",
        "United States Senator",
        "U.S. SENATE",
        "US HOUSE DISTRICT 1",
    ],
)
def test_an_unrecognised_federal_title_is_refused_rather_than_skipped(title: str) -> None:
    with pytest.raises(ValueError, match="unrecognised federal contest title"):
        wi_county.wisconsin_county_sheets(_book(_contest(title, [5], [4], [0])))


def test_contests_for_president_and_state_offices_are_not_read() -> None:
    others = ["PRESIDENT OF THE UNITED STATES", STATE, "REPRESENTATIVE TO THE ASSEMBLY DISTRICT 1"]
    book = _book(*(_contest(title, [5], [4], [0]) for title in [*others, HOUSE_1]))
    assert list(_by_race(wi_county.wisconsin_county_sheets(book))) == [("us_house", 1)]


def test_the_candidates_follow_the_total_votes_cast_heading() -> None:
    title, rows = _contest(HOUSE_1, [120, 60], [100, 90], [3, 1])
    head = [row if len(row) < 3 else [row[0], *row[2:]] for row in rows]  # no blank second column
    wide = [row if len(row) < 3 else [row[0], None, *row[1:]] for row in rows]  # two of them
    for moved in (head, wide):
        race = wi_county.wisconsin_county_sheets(_book((title, moved)))[0]
        assert (race["dem_votes"], race["rep_votes"], race["other_votes"]) == (180, 190, 4)


@pytest.mark.parametrize("heading", ["Total Votes", None])
def test_a_sheet_without_the_total_votes_cast_heading_is_refused(heading: str | None) -> None:
    title, rows = _contest(HOUSE_1, [120, 60], [100, 90], [3, 1])
    rows[4][2] = heading
    with pytest.raises(ValueError, match="expected one 'Total Votes Cast' heading, found 0"):
        wi_county.wisconsin_county_sheets(_book((title, rows)))


def test_a_party_name_where_a_code_belongs_is_refused() -> None:
    # Counted as it stands it would turn the party's votes into other votes.
    candidates: Candidates = [("Democrat", "Dee Em"), ("REP", "Arr Ee"), ("", "SCATTERING")]
    rows = _sheet(HOUSE_1, candidates, {"ALPHA": [9, 8, 0]})
    with pytest.raises(ValueError, match="'Democrat' over candidate column 4 is not a party code"):
        wi_county.wisconsin_county_sheets(_book((HOUSE_1, rows)))


def test_votes_in_a_column_without_a_candidate_are_refused() -> None:
    title, rows = _contest(HOUSE_1, [120, 60], [100, 90], [3, 1])
    rows[6].append(7)
    with pytest.raises(ValueError, match="row 7: a value in a column with no candidate name"):
        wi_county.wisconsin_county_sheets(_book((title, rows)))


def test_the_banner_and_election_alone_are_a_closing_sheet() -> None:
    title, rows = _contest(HOUSE_1, [5], [4], [0])
    book = [*_book((title, rows)), ("Sheet3", rows[:2])]
    assert len(wi_county.wisconsin_county_sheets(book)) == 1


def test_a_document_map_that_lists_other_contests_is_refused() -> None:
    book = _book(_contest(HOUSE_1, [5], [4], [0]), _contest(STATE, [5], [4], [0]))
    book[0][1].insert(1, [None, "REPRESENTATIVE IN CONGRESS DISTRICT 2"])
    with pytest.raises(ValueError, match="document map and the contest sheets"):
        wi_county.wisconsin_county_sheets(book)


@pytest.mark.parametrize("by_ward", [False, True], ids=["county", "ward"])
def test_a_workbook_of_a_part_of_the_state_is_refused(by_ward: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    # A report cut down to some counties adds up like the whole one and says nothing about it.
    monkeypatch.setattr(wi_county, "_WI_COUNTIES", ALL_COUNTIES)
    assert ALL_COUNTIES == 72

    def book(split: int, last: int, senate: int) -> list[tuple[str, list[list]]]:
        """District 1 up to county ``split``, district 8 from there to ``last``, and the Senate."""
        contests = []
        for title, k, numbers in (
            (HOUSE_1, 1, range(split)),
            (HOUSE_8, 8, range(split - 1, last)),  # one county is in both districts
            (SENATE, 1, range(senate)),
        ):
            if by_ward:
                wards: Wards = {f"COUNTY{n}": {"Ward 1": [4, 5, 0, 0]} for n in numbers}
                contests.append((title, _ward_sheet(title, {k: wards}, by_district=False)))
            else:
                candidates, _ = _two_way([5], [4], [0])
                contests.append(
                    (title, _sheet(title, candidates, {f"COUNTY{n}": [5, 4, 0] for n in numbers}))
                )
        return _ward_book(*contests) if by_ward else _book(*contests)

    read = wi_county.wisconsin_ward_sheets if by_ward else wi_county.wisconsin_county_sheets
    assert len(read(book(40, 72, 72))) == 3
    with pytest.raises(ValueError, match="us_house sheets name 71 of the state's 72 counties"):
        read(book(40, 71, 72))
    with pytest.raises(ValueError, match="us_senate sheets name 1 of the state's 72 counties"):
        read(book(40, 72, 1))


def test_a_workbook_without_a_federal_contest_is_refused() -> None:
    with pytest.raises(ValueError, match="no U.S. Senate or regular U.S. House contest"):
        wi_county.wisconsin_county_sheets(_book(_contest(STATE, [5], [4], [0])))


# --- the Ward by Ward Report --------------------------------------------------------------

Wards = dict[str, dict[str, list[int]]]  # votes by county and ward, in the order of the candidates
NAMED: Candidates = [("REP", "Arr Ee"), ("DEM", "Dee Em"), (None, None), ("NP", "Wright Inn (write-in)")]
CANDIDATES: Candidates = [*NAMED, ("", "SCATTERING")]
WARDS: Wards = {
    "ALPHA": {"Town of A Ward 1": [30, 20, 1, 2], "Town of B Wards 1-2": [40, 55, 0, 1]},
    "BETA": {"City of C Ward 1": [7, 3, 0, 0]},
}


def _ward_sheet(
    title: str,
    districts: dict[int, Wards],
    *,
    by_district: bool,
    title_row: int = 7,
    election: str = ELECTION,
) -> list[list]:
    """One contest sheet: two label columns as in 2026, or three (``by_district``) as in 2024."""
    width = 3 if by_district else 2
    spread = [k for k, c in enumerate(CANDIDATES) if c != (None, None)]

    def line(labels: list[str | None], votes: list[int]) -> list:
        cells: list[int | None] = [None] * len(CANDIDATES)
        for k, v in zip(spread, votes, strict=True):
            cells[k] = v
        return [*labels[-width:], sum(votes), *cells]

    def added(wards: list[list[int]]) -> list[int]:
        return [sum(column) for column in zip(*wards, strict=True)]

    rows: list[list] = [["WEC Canvass Reporting System"], [None], ["Ward by Ward Report"], [None], [election]]
    rows += [[None]] * (title_row - 6) + [[title], [None]]
    rows.append(["", *[None] * (width - 1), "Total Votes Cast", *(party for party, _ in CANDIDATES)])
    rows.append([*[None] * (width + 1), *(name for _, name in CANDIDATES)])
    everything = []
    for district, counties in districts.items():
        opening: str | None = f"U.S. Congressional District: {district}"
        in_district = []
        for county, wards in counties.items():
            first: str | None = f"{county} "
            for ward, votes in wards.items():
                rows.append(line([opening, first, ward], votes))
                opening = first = None
            closing = f"{county} County Subtotals:" if by_district else "County Totals:"
            rows.append(line([None, None, closing], added(list(wards.values()))))
            in_district += list(wards.values())
        if by_district:
            closing = f"U.S. Congressional District {district} Totals:"
            rows.append(line([None, closing, None], added(in_district)))
        everything += in_district
    rows.append(line(["Office Totals:", None, None][:width], added(everything)))
    return rows


def _ward_book(*contests: tuple[str, list[list]], by_district: bool = False) -> list[tuple[str, list[list]]]:
    name = "Ward by Ward Report" + (" by Congressional District" if by_district else "")
    document_map = [[name], *([None, title] for title, _ in contests)]
    return [("Document map", document_map), *((f"Sheet{n}", rows) for n, (_, rows) in enumerate(contests, 2))]


def _ward_house(by_district: bool = False, *, election: str = ELECTION) -> list[list]:
    return _ward_sheet(HOUSE_1, {1: WARDS}, by_district=by_district, election=election)


both_ward_layouts = pytest.mark.parametrize("by_district", [False, True], ids=["2026", "2024"])


@both_ward_layouts
def test_every_candidate_of_a_ward_report_is_read(by_district: bool, tmp_path: Path) -> None:
    # The first candidate stands in the fourth column in one layout and in the fifth in the
    # other, and the title of the first contest is one row lower than the rest.
    # Only the layout with districts prints a county twice, once in each of its districts.
    districts = {1: WARDS, 2: WARDS} if by_district else {1: WARDS}
    senate = _ward_sheet(SENATE, districts, by_district=by_district, title_row=8)
    book = _ward_book(
        (SENATE, senate),
        (HOUSE_8_UNEXPIRED, _ward_sheet(HOUSE_8_UNEXPIRED, {8: WARDS}, by_district=by_district)),
        (HOUSE_8, _ward_sheet(HOUSE_8, {8: WARDS}, by_district=by_district)),
        (HOUSE_1, _ward_house(by_district)),
        by_district=by_district,
    )
    book.append(("Sheet6", senate[:5]))  # the banner and the election, as on the last sheet of 2026
    out = se.extract("WI", [_save(book, tmp_path / "ward.xlsx")])
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [1, 8, -1]
    assert list(out["rep_votes"]) == [77, 77, 77 * len(districts)]
    assert list(out["dem_votes"]) == [78, 78, 78 * len(districts)]
    assert list(out["other_votes"]) == [4, 4, 4 * len(districts)]
    assert set(out["winner_party"]) == {"DEMOCRAT"}


def _refused(rows: list[list], match: str, *, by_district: bool = False, title: str = HOUSE_1) -> None:
    with pytest.raises(ValueError, match=match):
        wi_county.wisconsin_ward_sheets(_ward_book((title, rows), by_district=by_district), source="book")


@both_ward_layouts
@pytest.mark.parametrize("row", [10, -1], ids=["ward", "office"])
def test_candidates_that_do_not_add_up_to_total_votes_cast_are_refused(by_district: bool, row: int) -> None:
    rows = _ward_house(by_district)
    rows[row][3 if by_district else 2] += 1
    _refused(rows, "Total Votes Cast .* is not the sum of its columns", by_district=by_district)


@both_ward_layouts
def test_ward_rows_that_do_not_add_up_to_a_printed_total_are_refused(by_district: bool) -> None:
    first = 3 if by_district else 2
    for row, name in [(12, "County (Subt|T)otals:"), (-1, "Office Totals:")]:
        rows = _ward_house(by_district)
        rows[row][first] += 5  # the row still adds up across
        rows[row][first + 1] += 5
        _refused(rows, f"ward rows add up to .*{name}' prints", by_district=by_district)
    if by_district:
        rows = _ward_house(True)
        rows[-2][3:5] = [value + 5 for value in rows[-2][3:5]]
        _refused(rows, "ward rows add up to .*District 1 Totals:' prints", by_district=True)


@both_ward_layouts
def test_a_missing_ward_row_is_refused(by_district: bool) -> None:
    rows = _ward_house(by_district)
    del rows[11]
    _refused(rows, "ward rows add up to", by_district=by_district)


def test_a_label_column_more_or_less_is_never_read_as_a_candidate() -> None:
    narrow = [row if len(row) < 3 else row[1:] for row in _ward_house()]
    _refused(narrow, "must follow two or three label columns")
    wide = [row if len(row) < 3 else [None, *row] for row in _ward_house(True)]
    _refused(wide, "must follow two or three label columns", by_district=True)


def test_ward_rows_outside_a_county_or_a_closed_block_are_refused() -> None:
    rows = _ward_house()
    del rows[12]  # ALPHA's totals row
    _refused(rows, "'BETA' does not open a county")
    rows = _ward_house()
    rows[10][0] = None
    _refused(rows, "row 11: not a ward row of a county")
    rows = _ward_house()
    del rows[-2]  # BETA's totals row
    _refused(rows, "'Office Totals:' does not follow a finished block")
    rows = _ward_house(True)
    rows[12][2] = "BETA County Subtotals:"
    _refused(rows, "'BETA County Subtotals:' closes no block", by_district=True)


def test_wards_of_another_district_are_refused() -> None:
    rows = _ward_sheet(HOUSE_1, {2: WARDS}, by_district=True)
    _refused(rows, "wards of district 2 in the contest of district 1", by_district=True)


def test_a_ward_report_sheet_that_names_another_election_is_refused(tmp_path: Path) -> None:
    other = _ward_sheet(HOUSE_8, {8: WARDS}, by_district=False, election="2024 General Election")
    book = _ward_book((HOUSE_1, _ward_house()), (HOUSE_8, other))
    with pytest.raises(ValueError, match="must all name one '<year> General Election'"):
        wi_county.wisconsin_ward_sheets(book)
    unnamed = _ward_sheet(HOUSE_8, {8: WARDS}, by_district=False)
    unnamed[2] = ["Another Report"]  # the printed-facts reader would not see this sheet's election
    path = _save(_ward_book((HOUSE_1, _ward_house()), (HOUSE_8, unnamed)), tmp_path / "ward.xlsx")
    assert se.printed_facts("WI", [path]) == {"election_years": {2026}}
    with pytest.raises(ValueError, match="Sheet3: neither a contest sheet nor the document map"):
        se.extract("WI", [path])


@pytest.mark.parametrize(
    "election", ["2026 Partisan Primary", "2026 General Election Recount", "", "General"]
)
def test_only_a_general_election_is_read(election: str) -> None:
    _refused(_ward_house(election=election), "must all name one '<year> General Election'")
    with pytest.raises(ValueError, match="must all name one '<year> General Election'"):
        wi_county.wisconsin_county_sheets(_relabel(BOOK, election))


def test_a_contest_sheet_without_a_title_is_refused() -> None:
    rows = _ward_house()
    rows[6] = [None]
    _refused(rows, "expected one contest title in column A above the header row")


# --- through the registered Wisconsin parser ---------------------------------------------


def test_the_registered_parser_hands_a_county_report_to_this_reader(tmp_path: Path) -> None:
    out = se.extract("WI", [_save(BOOK, tmp_path / "County by County Report.xlsx")])
    assert list(out["office"]) == ["us_house", "us_house", "us_senate"]
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [1, 8, -1]
    assert list(out["dem_votes"]) == [180, 92, 800]
    assert list(out["rep_votes"]) == [190, 93, 870]
    assert list(out["other_votes"]) == [4, 2, 48]
    assert list(out["winner_party"]) == ["REPUBLICAN", "REPUBLICAN", "REPUBLICAN"]
    assert set(out["state_po"]) == {"WI"}


def test_the_two_workbooks_of_one_canvass_together_are_refused(tmp_path: Path) -> None:
    ward = _save(_ward_book((HOUSE_1, _ward_house())), tmp_path / "WardbyWard_byCD.xlsx")
    county = _save(BOOK, tmp_path / "County by County Report.xlsx")
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("WI", [county, ward])


def test_a_workbook_with_neither_banner_is_refused(tmp_path: Path) -> None:
    path = _save([("Sheet1", [["Results"], [None, ELECTION]])], tmp_path / "plain.xlsx")
    with pytest.raises(ValueError, match="plain.xlsx: neither a County by County Report nor a Ward"):
        se.extract("WI", [path])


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
    ward = _ward_book((HOUSE_1, _ward_house()))
    assert se.printed_facts("WI", [_save(ward, tmp_path / "ward.xlsx")]) == {"election_years": {2026}}
    old = _ward_book((HOUSE_1, _ward_house(True, election="2024 General Election")), by_district=True)
    assert se.printed_facts("WI", [_save(old, tmp_path / "WardbyWard_2026.xlsx")]) == {
        "election_years": {2024}
    }


def test_a_workbook_that_prints_no_election_year_gives_no_facts(tmp_path: Path) -> None:
    unnamed = _save(_relabel(BOOK, "General Election"), tmp_path / "unnamed.xlsx")
    assert se.printed_facts("WI", [unnamed]) == {}
    plain = _save([("Sheet1", [["Results 2026"], [None, "2026 General Election"]])], tmp_path / "plain.xlsx")
    assert se.printed_facts("WI", [plain]) == {}
    bare = _ward_book((HOUSE_1, _ward_house()))
    bare[1][1][2] = ["Another Report"]  # without the banner, cell A5 is not known to be the election
    assert se.printed_facts("WI", [_save(bare, tmp_path / "bare.xlsx")]) == {}

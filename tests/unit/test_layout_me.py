"""Maine tabulation workbooks: last row read, every sum above it required, first choices
without a majority of the ballots refused (synthetic)."""

import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import me

ELECTION = "11/3/2026 General Election"
SENATE = f"{ELECTION}\nUnited States Senator"
HOUSE_1 = f"{ELECTION}\nRepresentative to Congress District 1"
GOVERNOR = f"{ELECTION}\nGovernor"
CANDIDATES = [("Em, Dee", "Democratic"), ("Ee, Arr", "Republican"), ("Enn, Eye", "Independent")]
# county code -> municipality -> first choices per candidate, then Others, then BLANK
TOWNS = {
    "AAA": {"Alphaville": [300, 200, 20, 1, 9], "Aston/Ay Twp": [50, 80, 5, 0, 2]},
    "BBB": {"Betaburg": [400, 150, 10, 2, 8]},
}
UOCAVA = [30, 5, 1, 0, 0]


def _with_ballots(counts: list[int]) -> list[object]:
    return [*counts, sum(counts)]


def _sheet(
    towns: dict[str, dict[str, list[int]]] | None = None,
    *,
    candidates: list[tuple[str, str]] | None = None,
    others: bool = True,
    district: int | None = None,
    headings_on_row_4: bool = False,
    uocava: list[int] | None = None,
) -> list[list[object]]:
    """A contest sheet as the state lays it out; ``towns`` rows carry Others and BLANK last."""
    towns = TOWNS if towns is None else towns
    candidates = CANDIDATES if candidates is None else candidates
    uocava = UOCAVA if uocava is None else uocava
    width = len(uocava)

    def figures(counts: list[int]) -> list[int]:
        """The sheet's columns; a first choice the sheet has no column for was a blank there."""
        kept = [*counts[: len(candidates)], *([counts[-2]] if others else [])]
        return [*kept, sum(counts) - sum(kept)]

    lead: list[object] = ["DIST"] if district else []
    labels = [*lead, "COUNTY" if headings_on_row_4 else "CTY", "Municipality"]
    tail = [*(["Others"] if others else []), "BLANK", "TBC"]
    blank_labels: list[object] = [None] * len(labels)
    rows: list[list[object]] = [
        [*(blank_labels if headings_on_row_4 else labels), *(name for name, _ in candidates), *tail],
        [*blank_labels, *("Sometown" for _ in candidates), *([None] * len(tail))],
        [*blank_labels, *(party for _, party in candidates), *([None] * len(tail))],
    ]
    if headings_on_row_4:
        rows.append([*labels, *([None] * (len(candidates) + len(tail)))])
    in_district: list[object] = [district] if district else []
    no_district: list[object] = [None] if district else []
    total = [0] * width
    for code, places in towns.items():
        county = [0] * width
        for place, counts in places.items():
            rows.append([*in_district, code, place, *_with_ballots(figures(counts))])
            county = [a + b for a, b in zip(county, counts, strict=True)]
        rows.append([*no_district, None, f"{code} Total", *_with_ballots(figures(county))])
        rows.append([None] * len(rows[0]))
        total = [a + b for a, b in zip(total, county, strict=True)]
    rows.append([*in_district, None, "STATE UOCAVA", *_with_ballots(figures(uocava))])
    rows.append([None] * len(rows[0]))
    total = [a + b for a, b in zip(total, uocava, strict=True)]
    final = f"DISTRICT {district} Total" if district else "Statewide Total"
    rows.append([*no_district, None, final, *_with_ballots(figures(total))])
    return rows


def _row(rows: list[list[object]], label: str) -> list[object]:
    (found,) = [row for row in rows if label in row]
    return found


def test_last_row_is_read_with_others_as_votes_and_blanks_left_out() -> None:
    (race,) = me.maine_rows([(SENATE, _sheet()), (GOVERNOR, [["not", "read"]])], source="synthetic")

    assert (race["state_po"], race["office"], race["district_num"]) == ("ME", "us_senate", None)
    assert (race["dem_votes"], race["rep_votes"], race["other_votes"]) == (780, 435, 36 + 3)
    assert (race["winner_party"], race["election_round"], race["outcome_resolved"]) == (
        "DEMOCRAT",
        "general",
        True,
    )


def test_senate_headings_on_row_4_and_a_district_workbook_without_others() -> None:
    towns = {"AAA": TOWNS["AAA"]}
    senate = _sheet(headings_on_row_4=True)
    house = _sheet(towns, candidates=CANDIDATES[:2], others=False, district=1, uocava=[9, 1, 0, 0, 0])
    _row(senate, "BBB Total")[1] = "BBB TOTALS"
    _row(senate, "Aston/Ay Twp")[0] = None  # a municipality row may leave its county code out
    races = {r["office"]: r for r in me.maine_rows([(SENATE, senate), (HOUSE_1, house)])}

    assert (races["us_senate"]["dem_votes"], races["us_senate"]["rep_votes"]) == (780, 435)
    house_race = races["us_house"]
    assert (house_race["district_num"], house_race["dem_votes"], house_race["rep_votes"]) == (1, 359, 281)
    assert house_race["other_votes"] == 0


def test_row_2_is_not_used_but_must_not_be_the_party_row() -> None:
    rows = _sheet()
    rows[1] = [None, 12345, "anything", 6.5, None, "at all", None, None]
    assert len(me.maine_rows([(SENATE, rows)])) == 1
    # Parties on row 2 and something else on row 3 would count every candidate as other.
    rows = _sheet()
    rows[1], rows[2] = rows[2], rows[1]
    with pytest.raises(ValueError, match="row 2 holds a party word"):
        me.maine_rows([(SENATE, rows)])


@pytest.mark.parametrize(
    ("header", "message"),
    [
        ("", "page header is not an election line"),
        ("United States Senator", "page header is not an election line"),
        (f"{SENATE}\nRecount", "page header is not an election line"),
        ("6/9/2026 Primary Election\nUnited States Senator", "not General Election"),
        (f"{ELECTION}\nUnited States Senator (Unexpired Term)", "unrecognised federal contest"),
        (f"{ELECTION}\nRepresentative to Congress District 3", "unrecognised federal contest"),
        (f"{ELECTION}\nU. S. Senator", "unrecognised federal contest"),
        (f"{ELECTION}\nSenator (Unexpired Term)", "unrecognised federal contest"),
        (f"{ELECTION}\nRep. to Cong. Dist. 2", "unrecognised federal contest"),
        (f"{ELECTION}\nCD 2", "unrecognised federal contest"),
    ],
)
def test_page_header_must_name_a_general_election_and_a_known_contest(header: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        me.maine_rows([(header, _sheet())])


def test_other_offices_are_passed_over_and_at_least_one_federal_contest_is_needed() -> None:
    with pytest.raises(ValueError, match="no U.S. Senate or House tabulation"):
        me.maine_rows(
            [
                (GOVERNOR, _sheet()),
                (f"{ELECTION}\nState Senator District 3", _sheet()),
                (f"{ELECTION}\nQuestion 1: Do you want us to change the law?", _sheet()),
            ]
        )


def test_a_federal_contest_under_other_wording_is_not_passed_over_beside_a_known_one() -> None:
    for contest in ("U.S Senator", "Senator", "Congressional District 2"):
        with pytest.raises(ValueError, match="unrecognised federal contest"):
            me.maine_rows([(SENATE, _sheet()), (f"{ELECTION}\n{contest}", _sheet())])
    assert len(me.maine_rows([(SENATE, _sheet()), (f"{ELECTION}\nSTATE SENATOR DISTRICT 3", _sheet())])) == 1


def test_a_contest_twice_and_two_elections_together_are_refused() -> None:
    with pytest.raises(ValueError, match="supplied twice"):
        me.maine_rows([(SENATE, _sheet()), (SENATE, _sheet())])
    with pytest.raises(ValueError, match="more than one election"):
        me.maine_rows([(SENATE, _sheet()), ("11/5/2024 General Election\nGovernor", _sheet())])


def test_first_choices_short_of_half_the_ballots_are_refused() -> None:
    # 500 of 1000 ballots: exactly half is not more than half.
    tied = {"AAA": {"Alphaville": [500, 400, 60, 0, 40]}}
    with pytest.raises(ValueError, match="leader has 500 of 1000 ballots cast.*ranked-choice tabulation"):
        me.maine_rows([(SENATE, _sheet(tied, uocava=[0] * 5))])
    # 490 is more than half of the 960 votes but not of the 1000 ballots, blank ones included.
    plurality = {"AAA": {"Alphaville": [490, 460, 10, 0, 40]}}
    with pytest.raises(ValueError, match="leader has 490 of 1000 ballots cast"):
        me.maine_rows([(SENATE, _sheet(plurality, uocava=[0] * 5))])
    decided = {"AAA": {"Alphaville": [501, 449, 10, 0, 40]}}
    (race,) = me.maine_rows([(SENATE, _sheet(decided, uocava=[0] * 5))])
    assert (race["dem_votes"], race["winner_party"]) == (501, "DEMOCRAT")


def test_every_row_must_add_up_to_its_ballots_cast() -> None:
    rows = _sheet()
    _row(rows, "Betaburg")[-1] += 1
    with pytest.raises(
        ValueError, match=r"\(Betaburg\): candidates, Others and BLANK add up to 570, TBC is 571"
    ):
        me.tabulation(rows, district=None)


def test_municipalities_must_add_up_to_their_county_total() -> None:
    rows = _sheet()
    town = _row(rows, "Alphaville")
    town[2], town[3] = town[2] + 1, town[3] - 1  # the row still adds up to its own TBC
    with pytest.raises(ValueError, match=r"\(AAA Total\): its municipalities add up to"):
        me.tabulation(rows, district=None)


def test_county_totals_and_uocava_must_add_up_to_the_last_row() -> None:
    rows = _sheet()
    final = _row(rows, "Statewide Total")
    final[2], final[-1] = final[2] + 1, final[-1] + 1
    with pytest.raises(ValueError, match="county totals and STATE UOCAVA add up to"):
        me.tabulation(rows, district=None)


def test_a_county_block_must_hold_one_county_and_each_county_once() -> None:
    rows = _sheet()
    _row(rows, "Aston/Ay Twp")[0] = "BBB"
    with pytest.raises(ValueError, match="not one county's municipalities"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    _row(rows, "BBB Total")[1] = "AAA Total"
    with pytest.raises(ValueError, match="not one county's municipalities"):
        me.tabulation(rows, district=None)
    rows = _sheet({"AAA": {"Alphaville": [300, 200, 20, 1, 9]}})
    rows.insert(4, list(_row(rows, "Alphaville")))
    _row(rows, "AAA Total")[2:] = [600, 400, 40, 2, 18, 1060]
    _row(rows, "Statewide Total")[2:] = [630, 405, 41, 2, 18, 1096]
    with pytest.raises(ValueError, match="'Alphaville' is printed twice"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    _row(rows, "Betaburg")[0] = "bb"
    with pytest.raises(ValueError, match="county code 'bb' is not three capital letters"):
        me.tabulation(rows, district=None)


def test_rows_out_of_place_are_refused() -> None:
    rows = _sheet()
    rows[rows.index(_row(rows, "BBB Total"))] = [None] * 8  # Betaburg is left without a county total
    with pytest.raises(ValueError, match="STATE UOCAVA is repeated or inside a county's rows"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    rows.append(["BBB", "Lateville", 1, 0, 0, 0, 0, 1])
    with pytest.raises(ValueError, match="a row follows the final total"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    rows.insert(len(rows) - 1, ["CCC", "Lateville", 1, 0, 0, 0, 0, 1])
    with pytest.raises(ValueError, match="a municipality follows STATE UOCAVA"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    _row(rows, "Statewide Total")[1] = "Grand Total"
    with pytest.raises(ValueError, match="unrecognised total row"):
        me.tabulation(rows, district=None)
    with pytest.raises(ValueError, match="no Statewide Total or DISTRICT Total row"):
        me.tabulation(_sheet()[:-1], district=None)
    rows = _sheet()
    _row(rows, "Alphaville").append("note")
    with pytest.raises(ValueError, match="something to the right of TBC"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    _row(rows, "Alphaville")[1] = None
    with pytest.raises(ValueError, match="figures without a municipality"):
        me.tabulation(rows, district=None)


def test_last_row_and_dist_column_must_belong_to_the_page_header_contest() -> None:
    house = _sheet(district=1)
    _row(house, "DISTRICT 1 Total")[2] = "DISTRICT 2 Total"
    with pytest.raises(ValueError, match="final total is not the one of the page header's contest"):
        me.tabulation(house, district=1)
    house = _sheet(district=1)
    with pytest.raises(ValueError, match="final total is not the one of the page header's contest"):
        me.tabulation(_sheet(), district=1)
    _row(house, "Betaburg")[0] = 2
    with pytest.raises(ValueError, match=r"\(Betaburg\): DIST is 2, the page header says district 1"):
        me.tabulation(house, district=1)
    house = _sheet(district=1)
    _row(house, "STATE UOCAVA")[0] = 2
    with pytest.raises(ValueError, match=r"\(STATE UOCAVA\): DIST is 2, the page header says district 1"):
        me.tabulation(house, district=1)


def test_counts_must_be_whole_numbers() -> None:
    for bad in ("300", None, 300.0, -1, True):
        rows = _sheet()
        _row(rows, "Alphaville")[2] = bad
        with pytest.raises(ValueError, match="is not a whole number"):
            me.tabulation(rows, district=None)


def test_headings_must_be_the_known_ones() -> None:
    rows = _sheet()
    rows[0][-1] = "Total"
    with pytest.raises(ValueError, match="row 1 does not end with BLANK and TBC"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    rows[0][1] = "Town"
    with pytest.raises(ValueError, match="no single Municipality heading"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    rows[0][0] = "Precinct"
    with pytest.raises(ValueError, match="columns before Municipality are"):
        me.tabulation(rows, district=None)
    rows = _sheet(headings_on_row_4=True)
    rows[0][0] = "CTY"
    with pytest.raises(ValueError, match="rows 1 and 4 do not split"):
        me.tabulation(rows, district=None)
    with pytest.raises(ValueError, match="no candidate column"):
        me.tabulation(_sheet(candidates=[]), district=None)
    with pytest.raises(ValueError, match="fewer than four rows"):
        me.tabulation(_sheet()[:3], district=None)


def test_every_candidate_needs_a_name_and_a_party() -> None:
    rows = _sheet()
    rows[2][3] = None
    with pytest.raises(ValueError, match="row 3 does not give every candidate a party"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    rows[2][5] = "Write-in"
    with pytest.raises(ValueError, match="row 3 has text outside the candidate columns"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    rows[0][3] = rows[0][2]
    with pytest.raises(ValueError, match="a candidate column has no name, or two share one"):
        me.tabulation(rows, district=None)
    rows = _sheet()
    rows[2][2] = "Democratic Party of Maine"
    with pytest.raises(ValueError, match="looks like a major party but is not read as one"):
        me.tabulation(rows, district=None)


def test_a_municipality_must_show_the_same_ballots_cast_in_both_workbooks() -> None:
    house_towns = {"AAA": {"Alphaville": [300, 200, 20, 1, 10], "Aston/Ay Twp": TOWNS["AAA"]["Aston/Ay Twp"]}}
    house = _sheet(house_towns, district=1)
    with pytest.raises(
        ValueError, match=r"Alphaville \(AAA\) has 531 ballots cast here and 530 in the Senate"
    ):
        me.maine_rows([(HOUSE_1, house), (SENATE, _sheet())])


def _save(path: Path, title: str, header: str, rows: list[list[object]]) -> Path:
    book = Workbook()
    sheet = book.active
    sheet.title = title
    sheet.oddHeader.center.text = header
    for row in rows:
        sheet.append(row)
    book.save(path)
    return path


def test_registered_parser_and_printed_facts_read_the_workbooks(tmp_path: Path) -> None:
    towns = {"AAA": TOWNS["AAA"]}
    paths = [
        _save(tmp_path / "senate.xlsx", "US Senate", SENATE, _sheet(headings_on_row_4=True)),
        _save(tmp_path / "district1.xlsx", "Sheet1", HOUSE_1, _sheet(towns, district=1)),
        _save(tmp_path / "governor.xlsx", "Governor", GOVERNOR, _sheet()),
    ]

    frame = se.extract("ME", paths)
    assert frame[["office", "district_num", "dem_votes", "rep_votes", "other_votes"]].to_dict("records") == [
        {"office": "us_house", "district_num": 1, "dem_votes": 380, "rep_votes": 285, "other_votes": 27},
        {"office": "us_senate", "district_num": None, "dem_votes": 780, "rep_votes": 435, "other_votes": 39},
    ]
    assert frame["outcome_resolved"].all() and set(frame["election_round"]) == {"general"}
    assert se.printed_facts("ME", paths) == {"election_years": {2026}}

    with pytest.raises(ValueError, match="no U.S. Senate or House tabulation"):
        se.extract("ME", paths[2:])
    bare = _save(tmp_path / "bare.xlsx", "Sheet1", "", _sheet())
    with pytest.raises(ValueError, match="bare.xlsx: the page header is not an election line"):
        se.extract("ME", [bare])
    with pytest.raises(ValueError, match="bare.xlsx: the page header is not an election line"):
        se.printed_facts("ME", [bare])
    earlier = _save(tmp_path / "earlier.xlsx", "Sheet1", "11/5/2024 General Election\nGovernor", _sheet())
    assert se.printed_facts("ME", [paths[0], earlier]) == {"election_years": {2024, 2026}}


def test_a_file_that_is_not_a_workbook_or_unpacks_too_large_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    good = _save(tmp_path / "senate.xlsx", "US Senate", SENATE, _sheet())
    cut = tmp_path / "cut.xlsx"
    cut.write_bytes(good.read_bytes()[: good.stat().st_size // 2])
    empty = tmp_path / "empty.xlsx"
    empty.write_bytes(b"")
    document = tmp_path / "tabulation.pdf"
    document.write_bytes(b"%PDF-1.7 not a workbook")
    renamed = tmp_path / "senate.pdf"
    renamed.write_bytes(good.read_bytes())
    archive = tmp_path / "archive.xlsx"
    with zipfile.ZipFile(archive, "w") as held:
        held.writestr("notes.txt", "not a workbook")
    damaged = tmp_path / "damaged.xlsx"
    with zipfile.ZipFile(good) as whole, zipfile.ZipFile(damaged, "w") as held:
        for name in whole.namelist():
            held.writestr(name, b"<worksheet><row" if name.startswith("xl/worksheets/") else whole.read(name))
    for path in (cut, empty, document, renamed, archive, damaged):
        with pytest.raises(ValueError, match=f"{path.name}: not a readable .xlsx workbook"):
            se.extract("ME", [path])
        with pytest.raises(ValueError, match=f"{path.name}: not a readable .xlsx workbook"):
            se.printed_facts("ME", [path])

    monkeypatch.setattr(me, "MAX_BYTES", 1000)
    with pytest.raises(ValueError, match=r"senate.xlsx: unpacks to \d+ bytes, more than 1000"):
        se.extract("ME", [good])

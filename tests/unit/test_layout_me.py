"""Maine tabulation workbooks: last row read, every sum above it required, first choices
without a majority of the ballots refused unless the contest's ranked-choice report gives
the winner (synthetic)."""

import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook

from election_prediction.data import results_2026
from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import me
from election_prediction.data.state_layouts.me_rcv import RankedChoiceSummary, Round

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


CHECK_COUNTIES = me._check_counties


@pytest.fixture(autouse=True)
def _contests_of_one_county(monkeypatch: pytest.MonkeyPatch) -> None:
    """The invented workbooks hold one or two counties; one test puts the real check back."""
    monkeypatch.setattr(me, "_check_counties", lambda counties, district, where: None)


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


@pytest.mark.parametrize(("district", "counties"), [(None, 16), (1, 6), (2, 11)])
def test_a_workbook_of_a_part_of_the_contest_is_refused(
    district: int | None, counties: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Without a county, or without the ballots from abroad, the last row can still add up.
    monkeypatch.setattr(me, "_check_counties", CHECK_COUNTIES)
    header = f"{ELECTION}\nRepresentative to Congress District {district}" if district else SENATE
    codes = sorted(me._COUNTIES[district])
    assert len(codes) == counties

    def sheet(codes: list[str]) -> list[list[object]]:
        towns = {code: {f"Town {n}": [9, 5, 0, 0, 1]} for n, code in enumerate(codes)}
        return _sheet(towns, district=district, uocava=[0, 0, 0, 0, 0])

    assert len(me.maine_rows([(header, sheet(codes))])) == 1
    with pytest.raises(ValueError, match=f"holds {counties - 1} of the contest's {counties} counties"):
        me.maine_rows([(header, sheet(codes[:-1]))])
    # As many counties as there should be, but not the contest's own.
    with pytest.raises(ValueError, match=r"missing \['\w+'\], not the contest's \['ZZZ'\]"):
        me.maine_rows([(header, sheet([*codes[:-1], "ZZZ"]))])
    with pytest.raises(ValueError, match=r"missing \[\], not the contest's \['ZZZ'\]"):
        me.maine_rows([(header, sheet([*codes, "ZZZ"]))])
    rows = sheet(codes)
    rows.remove(_row(rows, "STATE UOCAVA"))
    with pytest.raises(ValueError, match="no STATE UOCAVA row"):
        me.maine_rows([(header, rows)])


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


# The wording of the 2024 workbooks.
ELECTION_2024 = "11/5/24 General Election"
SENATE_2024 = f"{ELECTION_2024}\nU.S. Senator"
HOUSE_1_2024 = f"{ELECTION_2024}\nRep to Congress - District 1"


def _reworded(rows: list[list[object]], wording: dict[str, str]) -> list[list[object]]:
    """A sheet with cells that are exactly a key replaced; every key has to be in the sheet."""
    assert set(wording) <= {c for row in rows for c in row if isinstance(c, str)}
    return [[wording.get(c, c) if isinstance(c, str) else c for c in row] for row in rows]


def _house_2024(towns: dict[str, dict[str, list[int]]]) -> list[list[object]]:
    """A District 1 sheet as 2024 prints it: no DIST column, towns in capitals, other totals."""
    rows = [row[1:] for row in _sheet(towns, others=False, district=1)]
    names = {name: name.upper() for places in towns.values() for name in places}
    totals = {f"{code} Total": f"{code} Total:" for code in towns}
    return _reworded(
        rows, {"Municipality": "MUNICIPALITY", "DISTRICT 1 Total": "CD1 TOTALS", **names, **totals}
    )


def test_the_wording_of_the_2024_workbooks_is_read_with_the_same_checks() -> None:
    senate = _reworded(_sheet(), {"Municipality": "MUNICIPALITY", "Statewide Total": "STATEWIDE TOTALS"})
    house = _house_2024({"AAA": TOWNS["AAA"]})
    races = {
        r["office"]: r for r in me.maine_rows([(SENATE_2024, senate), (HOUSE_1_2024, house)], source="2024")
    }
    assert (races["us_senate"]["dem_votes"], races["us_senate"]["rep_votes"]) == (780, 435)
    assert (races["us_house"]["district_num"], races["us_house"]["dem_votes"]) == (1, 380)
    assert me.page_header(HOUSE_1_2024) == ("11/5/2024", 2024, "Rep to Congress - District 1")

    for label, column, message in (
        ("ALPHAVILLE", 2, r"\(ALPHAVILLE\): candidates, Others and BLANK add up to"),
        ("AAA Total:", 2, r"\(AAA Total:\): candidates, Others and BLANK add up to"),
        ("CD1 TOTALS", 2, r"\(CD1 TOTALS\): candidates, Others and BLANK add up to"),
    ):
        house = _house_2024({"AAA": TOWNS["AAA"]})
        _row(house, label)[column] += 1
        with pytest.raises(ValueError, match=message):
            me.maine_rows([(HOUSE_1_2024, house)])
        _row(house, label)[-1] += 1  # the row adds up again; the rows above it do not lead to it
        with pytest.raises(ValueError, match="add up to"):
            me.maine_rows([(HOUSE_1_2024, house)])


@pytest.mark.parametrize(
    "header",
    [
        "11/5/024 General Election\nU.S. Senator",
        "11/5/4 General Election\nU.S. Senator",
        "November 5, 24 General Election\nU.S. Senator",
    ],
)
def test_only_a_numeric_date_may_have_a_year_of_two_digits(header: str) -> None:
    with pytest.raises(ValueError, match="page header is not an election line"):
        me.maine_rows([(header, _sheet())])


def test_wording_near_the_2024_wording_is_still_refused() -> None:
    for contest in ("Rep to Congress -- District 1", "Rep to Congress - District 3", "Rep to Congress - CD1"):
        with pytest.raises(ValueError, match="unrecognised federal contest"):
            me.maine_rows([(f"{ELECTION_2024}\n{contest}", _house_2024(TOWNS))])
    for old, new in (
        ("CD1 TOTALS", "CD1 TOTALS:"),
        ("CD1 TOTALS", "CD 1 TOTALS"),
        ("AAA Total:", "AAA Total -"),
    ):
        with pytest.raises(ValueError, match="unrecognised total row"):
            me.tabulation(_reworded(_house_2024(TOWNS), {old: new}), district=1)
    with pytest.raises(ValueError, match="final total is not the one of the page header's contest"):
        me.tabulation(_reworded(_house_2024(TOWNS), {"CD1 TOTALS": "CD2 TOTALS"}), district=1)
    with pytest.raises(ValueError, match="no single Municipality heading"):
        me.tabulation(_reworded(_house_2024(TOWNS), {"MUNICIPALITY": "municipality"}), district=1)


def test_a_year_of_two_and_of_four_digits_is_the_same_election_day() -> None:
    assert len(me.maine_rows([(SENATE_2024, _sheet()), ("11/5/2024 General Election\nGovernor", [[]])])) == 1
    with pytest.raises(ValueError, match="more than one election"):
        me.maine_rows([(SENATE_2024, _sheet()), (GOVERNOR, [[]])])


def test_municipalities_are_compared_between_workbooks_whatever_the_capitals() -> None:
    changed = {"AAA": {**TOWNS["AAA"], "Alphaville": [300, 200, 20, 1, 10]}}
    with pytest.raises(
        ValueError, match=r"ALPHAVILLE \(AAA\) has 531 ballots cast here and 530 in the Senate"
    ):
        me.maine_rows([(HOUSE_1_2024, _house_2024(changed)), (SENATE_2024, _sheet())])
    # A name spelled differently is not compared, as long as another one is.
    respelled = {"AAA": {"St. Alphaville": [300, 0, 0, 0, 0], "Aston/Ay Twp": TOWNS["AAA"]["Aston/Ay Twp"]}}
    assert len(me.maine_rows([(HOUSE_1_2024, _house_2024(respelled)), (SENATE_2024, _sheet())])) == 2
    strangers = {"AAA": {"St. Alphaville": [300, 0, 0, 0, 0]}}
    with pytest.raises(ValueError, match="none of its municipalities is named in the Senate workbook"):
        me.maine_rows([(HOUSE_1_2024, _house_2024(strangers)), (SENATE_2024, _sheet())])
    twice = _sheet({"AAA": {"Alphaville": [300, 200, 20, 1, 9], "ALPHAVILLE": [300, 200, 20, 1, 9]}})
    with pytest.raises(ValueError, match="'ALPHAVILLE' is printed twice"):
        me.tabulation(twice, district=None)


HOUSE_2 = f"{ELECTION}\nRepresentative to Congress District 2"
#: District 2 on first choices: 12,450 and 12,700, 1,000 others and 850 blank of 27,000 ballots.
#: The Republican leads without half of the ballots; the last round elects the Democrat.
TOWNS_2 = {"CCC": {"Gammaton": [12_430, 12_698, 0, 1_000, 850]}}
UOCAVA_2 = [20, 2, 0, 0, 0]
LAST_ROUND = {"EM, DEE": 13_010, "Ee, Arr": 12_890}


def _house_2(candidates: list[tuple[str, str]] | None = None) -> tuple[str, list[list[object]]]:
    candidates = candidates or CANDIDATES[:2]
    return HOUSE_2, _sheet(TOWNS_2, candidates=candidates, district=2, uocava=UOCAVA_2)


def _report(*rounds: dict[str, int], **changes: object) -> RankedChoiceSummary:
    counted = [Round(votes, 27_000 - sum(votes.values()), sum(votes.values())) for votes in rounds]
    report = RankedChoiceSummary(
        election_date="11/3/2026",
        election_year=2026,
        contest="Rep. to Congress - District 2",
        rounds=tuple(counted) or (Round(LAST_ROUND, 1_100, 25_900),),
        ballots=27_000,
        threshold=12_951,
        elected="EM, DEE",
    )
    return report._replace(**changes)


def test_a_contest_without_a_majority_takes_its_winner_from_the_ranked_choice_report() -> None:
    (race,) = me.maine_rows([_house_2()], reports=[_report()])
    # The votes are the workbook's first choices, Others counted; only the winner is the report's.
    assert (race["dem_votes"], race["rep_votes"], race["other_votes"]) == (12_450, 12_700, 1_000)
    assert race["winner_party"] == "DEMOCRAT"
    assert (race["election_round"], race["outcome_resolved"]) == ("rcv_first_choice", True)

    snapshot = se.to_snapshot(
        se.validate_extracted(me.pd.DataFrame([race])),
        source_url="https://example.gov/district2.xlsx",
        retrieved_on="2026-12-23",
        certified=False,
    )
    checked = results_2026.validate_snapshot(snapshot)
    assert list(checked["election_round"]) == ["rcv_first_choice"]
    assert list(checked["winner_party"]) == ["DEMOCRAT"]


def test_the_workbook_and_the_ranked_choice_report_are_each_refused_alone() -> None:
    with pytest.raises(
        ValueError, match="leader has 12700 of 27000 ballots.*Summary Report has to be supplied"
    ):
        me.maine_rows([_house_2()])
    alone = "report of Rep. to Congress - District 2 is supplied without the contest's first-choice workbook"
    with pytest.raises(ValueError, match=alone):
        me.maine_rows([], reports=[_report()])
    with pytest.raises(ValueError, match=alone):
        me.maine_rows([(SENATE, _sheet())], reports=[_report()])


def test_the_report_must_be_of_the_workbooks_contest_election_and_candidates() -> None:
    with pytest.raises(ValueError, match="more than one election"):
        me.maine_rows([_house_2()], reports=[_report(election_date="11/5/2024", election_year=2024)])
    with pytest.raises(ValueError, match="ranked-choice report is supplied twice"):
        me.maine_rows([_house_2()], reports=[_report(), _report()])
    with pytest.raises(ValueError, match="not of a U.S. Senate or House contest"):
        me.maine_rows([_house_2()], reports=[_report(contest="Governor")])
    with pytest.raises(ValueError, match="unrecognised federal contest"):
        me.maine_rows([_house_2()], reports=[_report(contest="Rep. to Congress")])
    for votes in (
        {"EM, DEE": 13_010},
        {**LAST_ROUND, "Someone Else": 100},
        {"EM, DEE": 13_010, "Ee, Arr": 12_790, "EE, ARR": 100},
    ):
        with pytest.raises(ValueError, match="report's candidates are not the workbook's"):
            me.maine_rows([_house_2()], reports=[_report(votes)])


def test_the_report_must_be_of_the_same_count_as_the_workbook() -> None:
    for ballots in (26_999, 27_001):
        with pytest.raises(ValueError, match=f"counts {ballots} ballots, the workbook 27000"):
            me.maine_rows([_house_2()], reports=[_report(ballots=ballots)])
    # The first round may hold more votes than first choices for anyone, and not one fewer.
    assert len(me.maine_rows([_house_2()], reports=[_report({**LAST_ROUND, "Ee, Arr": 12_700})])) == 1
    with pytest.raises(ValueError, match="Ee, Arr has 12699 votes.*first round and 12700 first choices"):
        me.maine_rows([_house_2()], reports=[_report({**LAST_ROUND, "Ee, Arr": 12_699})])


def test_a_candidate_eliminated_before_the_last_round_is_matched_in_the_first() -> None:
    towns = {"CCC": {"Gammaton": [12_430, 12_698, 900, 100, 850]}}
    house = (HOUSE_2, _sheet(towns, district=2, uocava=UOCAVA_2))
    first = {"EM, DEE": 12_460, "Ee, Arr": 12_710, "Enn, Eye": 910}
    (race,) = me.maine_rows([house], reports=[_report(first, LAST_ROUND)])
    assert (race["dem_votes"], race["rep_votes"], race["other_votes"]) == (12_450, 12_700, 1_000)
    assert race["winner_party"] == "DEMOCRAT"


def test_a_majority_of_first_choices_cannot_lose_in_the_report() -> None:
    towns = {"CCC": {"Gammaton": [12_450, 13_600, 0, 100, 850]}}
    house = (HOUSE_2, _sheet(towns, candidates=CANDIDATES[:2], district=2, uocava=[0] * 5))
    lost = _report({"Em, Dee": 13_620, "Ee, Arr": 13_605}, elected="Em, Dee")
    with pytest.raises(ValueError, match="Ee, Arr has more than half of the ballots cast.*elects Em, Dee"):
        me.maine_rows([house], reports=[lost])
    won = _report({"Em, Dee": 12_500, "Ee, Arr": 13_700}, elected="Ee, Arr")
    (race,) = me.maine_rows([house], reports=[won])
    assert (race["winner_party"], race["election_round"]) == ("REPUBLICAN", "rcv_first_choice")


def test_a_winner_who_is_neither_democrat_nor_republican_is_refused() -> None:
    candidates = [("Em, Dee", "Independent"), ("Ee, Arr", "Republican")]
    with pytest.raises(
        ValueError, match="Independent, neither a Democrat nor a Republican.*operator's decision"
    ):
        me.maine_rows([_house_2(candidates)], reports=[_report()])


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


def test_the_registered_parser_reads_a_report_beside_its_workbook(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    statewide = {**TOWNS, "CCC": {"Gammaton": [6_000, 20_000, 0, 100, 878]}}
    senate = _save(tmp_path / "senate.xlsx", "US Senate", SENATE, _sheet(statewide))
    house = _save(tmp_path / "district2.xlsx", "Sheet1", *_house_2())
    pdf = tmp_path / "report"
    pdf.write_bytes(b"%PDF-1.7 read by the stand-in below")
    monkeypatch.setattr(me, "read_summary", lambda path: {"report": _report()}[path.name])

    frame = se.extract("ME", [pdf, house, senate])
    assert list(frame["office"]) == ["us_house", "us_senate"]
    assert list(frame["election_round"]) == ["rcv_first_choice", "general"]
    assert list(frame["winner_party"]) == ["DEMOCRAT", "REPUBLICAN"]
    assert se.printed_facts("ME", [pdf]) == se.printed_facts("ME", [house, pdf]) == {"election_years": {2026}}


# A workbook by voting place: the sheets County, Town and Final. Each row is the county, the
# municipality, the voting place, the votes of three candidates and the blank ballots.
PLACES = [
    ("CCC", "Gammaton", "1 (1-1)", 200, 150, 1, 9),
    ("CCC", "Gammaton", "CENTRAL ABSENTEE", 100, 90, 0, 21),
    ("CCC", "Twinley Twp", "TWINLEY TWP", 5, 8, 0, 1),  # votes in two towns: the same place twice
    ("CCC", "Twinley Twp", "TWINLEY TWP", 2, 3, 0, 0),
    ("DDD", "Deltaville", "1 (1-1)", 150, 240, 2, 20),
]
ABROAD = (20, 5, 0, 1)
RUNNING = [*CANDIDATES[:2], ("Enn, Eye (Declared Write-In)", "Independent")]
#: The tabulation of the same 1,028 ballots, round 1 counting 995 of them.
FIRST = {"Ee, Arr": 500, "Em, Dee": 480, "Write-in": 15}
LAST = {"Ee, Arr": 504, "Em, Dee": 486}

Sheets = dict[str, list[list[object]]]


def _by_place(places: list[tuple[object, ...]] | None = None) -> Sheets:
    """The three sheets as the state lays them out, every one with its own order of the rows."""
    places = PLACES if places is None else places

    def with_total(counts: tuple[object, ...]) -> list[object]:
        return [*counts, sum(counts)]  # type: ignore[arg-type]

    def added(rows: list[tuple[object, ...]]) -> tuple[object, ...]:
        return tuple(sum(column) for column in zip(*(row[3:] for row in rows), strict=True))  # type: ignore[arg-type]

    total = with_total(added([*places, ("", "", "", *ABROAD)]))
    shares = [votes / total[-1] for votes in total[:-1]]  # type: ignore[operator]
    names, parties = [name for name, _ in RUNNING], [party for _, party in RUNNING]
    contest = "Representative To Congress"

    def listing(rows: list[tuple[object, ...]], uocava_at: int) -> list[list[object]]:
        listed: list[list[object]] = [[contest, 2, *row[:3], *with_total(row[3:]), None] for row in rows]
        uocava = [f"{contest} District 2", 2, None, "STATE UOCAVA", None, *with_total(ABROAD), None]
        listed.insert(uocava_at, uocava)
        listed[0][-1] = "+/- from the record sheet 1-1"
        return [
            [*[None] * 5, *names, "BLANK", None, None],
            [*[None] * 5, *["Sometown"] * 3, None, None, None],
            [*[None] * 5, *parties, None, None, None],
            [*[None] * 5, *(f"VOTES{n}" for n in range(1, 5)), None, None],
            *listed,
            [*[None] * 5, *total, None],
            [*[None] * 5, *shares, None, None],
        ]

    final: list[list[object]] = [
        ["DIST", "CTY", "Municipality", None, *names, "BLANK", "TBC"],
        [*[None] * 4, *["Sometown"] * 3, None, None],
        [*[None] * 4, *parties, None, None],
    ]
    for code in dict.fromkeys(row[0] for row in places):
        county = [row for row in places if row[0] == code]
        final += [[2, *row[:3], *with_total(row[3:])] for row in county]
        final += [[None, None, f"{code} Total", None, *with_total(added(county))], [None] * 9]
    final += [[2, None, "STATE UOCAVA", None, *with_total(ABROAD)], [None] * 9]
    final += [[None, None, "Total", None, *total], [None, None, "%", None, *shares, None]]
    return {
        "County": listing(places, len(places)),
        "Town": listing(sorted(places, key=lambda row: str(row[1])), 2),
        "Final": final,
    }


def _save_by_place(path: Path, sheets: Sheets, headers: dict[str, str] | None = None) -> Path:
    book = Workbook()
    book.remove(book.active)
    for title, rows in sheets.items():
        sheet = book.create_sheet(title)
        sheet.oddHeader.center.text = (headers or {"Final": HOUSE_2}).get(title)
        for row in rows:
            sheet.append(row)
    book.save(path)
    return path


def _tabulated(**changes: object) -> RankedChoiceSummary:
    return RankedChoiceSummary(
        election_date="11/3/2026",
        election_year=2026,
        contest="Rep. to Congress District 2",
        rounds=(Round(FIRST, 33, 995), Round(LAST, 38, 990)),
        ballots=1028,
        threshold=498,
        elected="Ee, Arr",
    )._replace(**changes)


@pytest.fixture
def report_csv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "report.csv"
    path.write_text("read by the stand-in below")
    monkeypatch.setattr(me, "read_csv_summary", lambda path: {"report.csv": _tabulated()}[path.name])
    return path


def test_a_workbook_by_voting_place_is_read_with_its_ranked_choice_csv(
    tmp_path: Path, report_csv: Path
) -> None:
    house = _save_by_place(tmp_path / "district2.xlsx", _by_place())
    (race,) = se.extract("ME", [house, report_csv]).to_dict("records")
    assert (race["office"], race["district_num"]) == ("us_house", 2)
    # First choices of the workbook; the write-in candidate is another vote, blanks are none.
    assert (race["dem_votes"], race["rep_votes"], race["other_votes"]) == (477, 496, 3)
    assert (race["winner_party"], race["election_round"]) == ("REPUBLICAN", "rcv_first_choice")
    assert race["outcome_resolved"]
    assert se.printed_facts("ME", [house, report_csv]) == {"election_years": {2026}}

    tally = me.tabulation(_by_place()["Final"], district=2)
    assert tally.ballots == 1028
    assert tally.municipal_ballots == {
        ("CCC", "Gammaton"): 571,
        ("CCC", "Twinley Twp"): 19,
        ("DDD", "Deltaville"): 412,
    }
    with pytest.raises(ValueError, match="leader has 496 of 1028 ballots.*Summary Report has to be supplied"):
        se.extract("ME", [house])
    with pytest.raises(ValueError, match="report.csv: the ranked-choice report of .* without the contest's"):
        se.extract("ME", [report_csv])


def _found(rows: list[list[object]], *cells: object) -> list[object]:
    """The first row that holds all of ``cells``."""
    return next(row for row in rows if all(cell in row for cell in cells))


def test_the_three_sheets_must_hold_the_same_rows_to_the_vote(tmp_path: Path, report_csv: Path) -> None:
    def refused(sheets: Sheets, message: str, headers: dict[str, str] | None = None) -> None:
        path = _save_by_place(tmp_path / "changed.xlsx", sheets, headers)
        with pytest.raises(ValueError, match=message):
            se.extract("ME", [path, report_csv])

    for title in ("County", "Town"):
        sheets = _by_place()
        row = _found(sheets[title], "Deltaville")
        row[5], row[6] = 151, 239  # one vote moved, the row still adding up
        refused(sheets, f"{title}: 1 of its rows are not in Final, 1 of Final's not here")
        sheets = _by_place()
        sheets[title].remove(_found(sheets[title], "Deltaville"))
        refused(sheets, f"{title}: 0 of its rows are not in Final, 1 of Final's not here")
        sheets = _by_place()
        _found(sheets[title], "STATE UOCAVA")[2] = "CCC"
        refused(sheets, f"{title}: 1 of its rows are not in Final")
        sheets = _by_place()
        sheets[title][-2][5] = 478
        refused(sheets, f"{title}: 0 of its rows .* or the totals differ")
        sheets = _by_place()
        _found(sheets[title], "Deltaville")[1] = 1
        refused(sheets, f"{title} row [0-9]+: 'Representative To Congress' is not the contest")
        sheets = _by_place()
        _found(sheets[title], "Deltaville")[10] = 7
        refused(sheets, f"{title} row [0-9]+: figures to the right of the ballots cast")
        for row_number, column, other in ((0, 5, "Another, Name"), (2, 5, "Republican"), (3, 6, "VOTES3")):
            sheets = _by_place()
            sheets[title][row_number][column] = other
            refused(sheets, f"{title}: the candidates and parties are not laid out as those of Final")
        both = {"Final": HOUSE_2, title: HOUSE_2}
        refused(_by_place(), f"{title}: the candidates and parties are not laid out as those of Final", both)

    # Figures changed in Final alone, and everywhere alike: the first against the others, the second
    # against the county total above which the row stands.
    sheets = _by_place()
    row = _found(sheets["Final"], "Deltaville")
    row[4], row[5] = 151, 239
    refused(sheets, "County: 1 of its rows are not in Final")
    for title in ("County", "Town"):
        row = _found(sheets[title], "Deltaville")
        row[5], row[6] = 151, 239
    refused(sheets, r"\(DDD Total\): its municipalities add up to")


def test_a_workbook_by_voting_place_needs_its_three_sheets(tmp_path: Path) -> None:
    whole = _by_place()
    # Final alone adds up in itself, but the sheets it is compared with are gone.
    for titles in (("Final",), ("County", "Final"), ("Town", "Final"), ("Town", "County", "Final")):
        path = _save_by_place(tmp_path / "parts.xlsx", {title: whole[title] for title in titles})
        with pytest.raises(ValueError, match=f"County, Town, Final, .*; this one has {', '.join(titles)}$"):
            se.extract("ME", [path])
    path = _save_by_place(tmp_path / "renamed.xlsx", {"Sheet1": whole["Final"]}, {"Sheet1": HOUSE_2})
    with pytest.raises(ValueError, match="renamed.xlsx: a sheet by voting place is read only from"):
        se.extract("ME", [path])
    plain = _sheet(TOWNS_2, candidates=CANDIDATES[:2], district=2, uocava=UOCAVA_2)
    path = _save_by_place(tmp_path / "plain.xlsx", {**whole, "Final": plain})
    with pytest.raises(ValueError, match="plain.xlsx: the sheet Final has no column of voting places"):
        se.extract("ME", [path])
    path = _save_by_place(tmp_path / "empty.xlsx", {**whole, "County": [[]]})
    with pytest.raises(ValueError, match="empty.xlsx County: the candidates and parties are not laid out"):
        se.extract("ME", [path])


@pytest.mark.parametrize(
    ("label", "column", "value", "message"),
    [
        ("Deltaville", 3, None, r"\(Deltaville\): no voting place in the column without a heading, but None"),
        ("Deltaville", 3, 40, r"\(Deltaville\): no voting place in the column without a heading, but 40"),
        ("DDD Total", 3, "1 (1-1)", r"\(DDD Total\): a total names the voting place"),
        ("STATE UOCAVA", 3, "1 (1-1)", r"\(STATE UOCAVA\): a total names the voting place"),
        ("Total", 3, "1 (1-1)", r"\(Total\): a total names the voting place"),
        ("Total", 2, "DISTRICT 2 Total", r"\(DISTRICT 2 Total\): unrecognised total row"),
        ("Total", 4, 478, r"\(Total\): candidates, Others and BLANK add up to 1029, TBC is 1028"),
        ("%", 4, 0.5, r"\(%\): 0.5 is not the share of 477 in 1028 ballots"),
        ("%", 4, None, r"\(%\): None is not the share of 477 in 1028 ballots"),
        ("%", 8, 1.0, r"\(%\): something stands outside the shares"),
        ("%", 2, "Share", r"\(Share\): a row follows the final total"),
        ("%", 1, "DDD", r"\(%\): a row follows the final total"),
    ],
)
def test_the_rows_of_a_sheet_by_voting_place(label: str, column: int, value: object, message: str) -> None:
    rows = _by_place()["Final"]
    assert me.tabulation(rows, district=2).ballots == 1028
    _found(rows, label)[column] = value
    with pytest.raises(ValueError, match=message):
        me.tabulation(rows, district=2)


def test_what_a_sheet_by_voting_place_prints_twice() -> None:
    # The same township twice is real; the same row to the vote is a row copied by mistake.
    twice = _by_place([*PLACES, PLACES[-1]])["Final"]
    with pytest.raises(ValueError, match="'Deltaville' is printed twice"):
        me.tabulation(twice, district=2)
    for repeated in ("%", "Total"):
        rows = _by_place()["Final"]
        rows.append(list(_found(rows, repeated)))
        with pytest.raises(ValueError, match="a row follows the final total"):
            me.tabulation(rows, district=2)
    # Only this layout may end with Total.
    rows = _sheet(district=2)
    _row(rows, "DISTRICT 2 Total")[2] = "Total"
    with pytest.raises(ValueError, match="unrecognised total row"):
        me.tabulation(rows, district=2)


def test_declared_write_in_votes_are_compared_with_the_reports_write_in_row() -> None:
    house = (HOUSE_2, _by_place()["Final"])
    for first, message in (
        ({**FIRST, "Write-in": 2}, r"Enn, Eye \(Declared Write-In\) has 2 votes.*first round and 3 first"),
        ({"Ee, Arr": 500, "Em, Dee": 495}, "report's candidates are not the workbook's"),
        ({"Ee, Arr": 500, "Em, Dee": 480, "Enn, Eye": 15}, "report's candidates are not the workbook's"),
    ):
        with pytest.raises(ValueError, match=message):
            me.maine_rows([house], reports=[_tabulated(rounds=(Round(first, 33, 995),))])
    with pytest.raises(ValueError, match="Independent, neither a Democrat nor a Republican"):
        me.maine_rows([house], reports=[_tabulated(elected="Write-in")])


def test_a_tabulated_contests_ballots_may_differ_a_little_from_the_senate_workbooks() -> None:
    house = (HOUSE_2, _by_place()["Final"])

    def senate(gammaton: int, deltaville: int) -> tuple[str, list[list[object]]]:
        towns = {
            "CCC": {"Gammaton": [gammaton, 0, 0, 0, 0], "Twinley Twp/Elsewhere": [30, 0, 0, 0, 0]},
            "DDD": {"Deltaville": [deltaville, 0, 0, 0, 0]},
        }
        return SENATE, _sheet(towns, uocava=[27, 0, 0, 0, 0])

    assert len(me.maine_rows([house, senate(571, 412)], reports=[_tabulated()])) == 2
    assert len(me.maine_rows([house, senate(563, 410)], reports=[_tabulated()])) == 2
    with pytest.raises(ValueError, match=r"Gammaton \(CCC\) has 571 ballots cast here and 560 in the Senate"):
        me.maine_rows([house, senate(560, 412)], reports=[_tabulated()])
    with pytest.raises(ValueError, match="differ from the Senate workbook by 14 ballots cast together"):
        me.maine_rows([house, senate(563, 418)], reports=[_tabulated()])


def test_a_file_that_is_not_a_workbook_or_unpacks_too_large_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    good = _save(tmp_path / "senate.xlsx", "US Senate", SENATE, _sheet())
    cut = tmp_path / "cut.xlsx"
    cut.write_bytes(good.read_bytes()[: good.stat().st_size // 2])
    empty = tmp_path / "empty.xlsx"
    empty.write_bytes(b"")
    document = tmp_path / "tabulation.pdf"
    document.write_bytes(b"%PDF-1.7 not a readable report either")
    for read in (se.extract, se.printed_facts):
        with pytest.raises(ValueError, match="tabulation.pdf: not a readable PDF"):
            read("ME", [document])
    renamed = tmp_path / "senate.pdf"
    renamed.write_bytes(good.read_bytes())
    archive = tmp_path / "archive.xlsx"
    with zipfile.ZipFile(archive, "w") as held:
        held.writestr("notes.txt", "not a workbook")
    damaged = tmp_path / "damaged.xlsx"
    with zipfile.ZipFile(good) as whole, zipfile.ZipFile(damaged, "w") as held:
        for name in whole.namelist():
            held.writestr(name, b"<worksheet><row" if name.startswith("xl/worksheets/") else whole.read(name))
    for path in (cut, empty, renamed, archive, damaged):
        with pytest.raises(ValueError, match=f"{path.name}: not a readable .xlsx workbook"):
            se.extract("ME", [path])
        with pytest.raises(ValueError, match=f"{path.name}: not a readable .xlsx workbook"):
            se.printed_facts("ME", [path])

    monkeypatch.setattr(me, "MAX_BYTES", 1000)
    with pytest.raises(ValueError, match=r"senate.xlsx: unpacks to \d+ bytes, more than 1000"):
        se.extract("ME", [good])

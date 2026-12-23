"""Arizona All Results workbook: summary rows read, county rows required to add up (synthetic)."""

from pathlib import Path

import pytest
from openpyxl import Workbook

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import az

SUMMARY = ["Office Name", "Contest ID", "Ballot Name", "Choice ID", "Party", "Total"]
COUNTY = ["Precinct", *SUMMARY]
HOUSE = "U.S. Representative in Congress - District No. 4"
# ballot name, choice id, party, votes in Alpha County, votes in Beta County
CHOICES = [
    ("Ballots Cast", "", None, 300, 0),
    ("Arr Ee", "1", "Republican", 100, 90),
    ("Dee Em", "2", "Democratic", 120, 60),
    ("Ell Bee", "3", "Libertarian", 10, 5),
    ("Wright Inn", "WrightInn-4-Republican", "Republican", 3, 1),
    ("Unassigned Write-in", "UnassignedWrite-in-5-", None, 0, 7),
    ("Unofficial Write-in", "UnofficialWrite-in-6-", None, 4, 0),
    ("Over Votes", "", None, 1, 2),
    ("Under Votes", "", None, 62, 8),
]


def _sheets(choices: list[tuple], office: str = HOUSE, contest_id: str = "AZ-4") -> tuple[list, list]:
    summary = [SUMMARY] + [[office, contest_id, n, c, p, a + b] for n, c, p, a, b in choices]
    counties = [COUNTY]
    for county, pick in (("Alpha County", 3), ("Beta County", 4)):
        counties += [[county, office, contest_id, row[0], row[1], row[2], row[pick]] for row in choices]
    return summary, counties


def _other_office() -> tuple[list, list]:
    rows = [
        ("Ballots Cast", "", None, 9, 0),
        ("Sen Arr", "7", "Republican", 5, 1),
        ("Over Votes", "", None, 0, 0),
    ]
    summary, counties = _sheets(rows, office="State Senator - District No.  1", contest_id="AZ-11")
    return summary[1:], counties[1:]


def test_named_candidates_are_counted_and_write_in_tally_lines_are_not() -> None:
    summary, counties = _sheets(CHOICES)
    extra_summary, extra_counties = _other_office()
    (race,) = az.arizona_rows(summary + extra_summary, counties + extra_counties, source="synthetic")

    assert (race["office"], race["district_num"], race["state_po"]) == ("us_house", 4, "AZ")
    assert (race["dem_votes"], race["rep_votes"], race["other_votes"]) == (180, 194, 15)
    assert race["winner_party"] == "REPUBLICAN"


def test_county_that_reports_no_ballots_cast_is_accepted() -> None:
    summary, counties = _sheets(CHOICES)
    assert [row[-1] for row in counties if row[0] == "Beta County" and row[3] == "Ballots Cast"] == [0]
    assert len(az.arizona_rows(summary, counties)) == 1


def test_counties_must_add_up_to_the_summary() -> None:
    summary, counties = _sheets(CHOICES)
    summary[2][-1] += 1
    with pytest.raises(ValueError, match="counties add up to 190 for 'Arr Ee', summary says 191"):
        az.arizona_rows(summary, counties)


def test_county_votes_must_equal_its_ballots_cast() -> None:
    summary, counties = _sheets([("Ballots Cast", "", None, 301, 0), *CHOICES[1:]])
    with pytest.raises(ValueError, match="Alpha County: votes, over votes and under votes add up to 300"):
        az.arizona_rows(summary, counties)


def test_a_seat_under_two_contest_ids_is_refused() -> None:
    summary, counties = _sheets(CHOICES)
    again, _ = _sheets(CHOICES, contest_id="AZ-99")
    with pytest.raises(ValueError, match="two contest ids"):
        az.arizona_rows(summary + again[1:], counties)


def test_unknown_federal_office_name_is_refused_rather_than_skipped() -> None:
    summary, counties = _sheets(
        CHOICES, office="U.S. Representative in Congress - District 4 (Unexpired Term)"
    )
    with pytest.raises(ValueError, match="unrecognised federal office name"):
        az.arizona_rows(summary, counties)


def test_candidate_without_a_party_and_non_integer_totals_are_refused() -> None:
    summary, counties = _sheets([*CHOICES[:3], ("Noah Party", "9", None, 0, 1), *CHOICES[3:]])
    with pytest.raises(ValueError, match="a candidate has no party"):
        az.arizona_rows(summary, counties)
    summary, counties = _sheets(CHOICES)
    summary[2][-1] = "190"
    with pytest.raises(ValueError, match="not a whole number"):
        az.arizona_rows(summary, counties)


def test_wrong_header_and_missing_contests_are_refused() -> None:
    summary, counties = _sheets(CHOICES)
    with pytest.raises(ValueError, match="header is not"):
        az.arizona_rows([SUMMARY[:-1] + ["Votes"], *summary[1:]], counties)
    extra_summary, extra_counties = _other_office()
    with pytest.raises(ValueError, match="no U.S. House or Senate contests"):
        az.arizona_rows([SUMMARY, *extra_summary], [COUNTY, *extra_counties])


def test_registered_parser_reads_the_workbook(tmp_path: Path) -> None:
    summary, counties = _sheets(CHOICES)
    book = Workbook()
    first = book.active
    first.title = az.SUMMARY_SHEET
    for row in summary:
        first.append(row)
    second = book.create_sheet(az.COUNTY_SHEET)
    for row in counties:
        second.append(row)
    path = tmp_path / "All_Results_synthetic.xlsx"
    book.save(path)

    frame = se.extract("AZ", [path])
    assert frame[["dem_votes", "rep_votes", "other_votes"]].to_dict("records") == [
        {"dem_votes": 180, "rep_votes": 194, "other_votes": 15}
    ]

    del book[az.COUNTY_SHEET]
    book.save(path)
    with pytest.raises(ValueError, match="not an All Results workbook"):
        se.extract("AZ", [path])

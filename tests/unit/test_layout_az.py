"""Arizona: the 2026 All Results workbook and the text of the 2024 State canvass (synthetic)."""

from pathlib import Path
from types import SimpleNamespace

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


# --- 2024: the signed State canvass, a scan with a text layer (synthetic page text)

HEAD = "2024 General Election - Nov 05, 2024"
SENATE_PAGE = [
    "STA TE OF ARIZONA OFFICIAL CANVASS Report Datemme:11/22/2024 7:04:17 PM",
    HEAD,
    "U.S. Senator",
    "(REP) Arr Ee 10 20 30 40 50 60 70 80 90 100 110 120 130 140 1 ,150 2,200",
    "(DEM) Dee Em • 20 20 30 40 50 60 70 80 90 100 110 120 130 140 1,150 2,210",
    # Two of the fifteen counties gave this candidate one vote: the text layer lost both figures.
    '(LBT) Wright "Wright" Inn (Write-In) 0 0 0 0 0 0 0 5 0 0 0 0 0 7',
    "• Winner",
    "Page 5",
]


def _house(district: int, *lines: str) -> list[str]:
    return [
        f"U.S. Representative in Congress - District No. {district}",
        *(lines or ("(REP) Arr Ee 1,000 1,000", "(DEM) Dee Em• 2,000 2,000")),
    ]


SECOND = _house(
    2,
    "(REP) Arr Ee • 9,792 24,602 34,394",
    "(DEM) Dee Em 22,012 868 22,880",
    "(DEM) Wright Inn (Write-In) 4 5",
    '(NON) Longe "Longie" Name Jr. 0 2 2 (Write-In)',
)


def _pages(senate: list[str] = SENATE_PAGE, second: list[str] = SECOND, head: str = HEAD) -> list[str]:
    house = [head, *_house(1), *second, *(line for d in range(3, 10) for line in _house(d)), "• Winner"]
    other = [HEAD, "State Senator - District No. 1", "(REP) Sen Arr • 737 94,210 94,947", "(DEM) Not Read"]
    return ["\n".join(senate), " \n".join([*house, "Page 6 "]), "\n".join(other)]


def test_canvass_totals_are_read_and_lost_ones_are_counted() -> None:
    rows = az.canvass_2024_rows(_pages())
    assert len(rows) == 10
    senate, first, second = rows[:3]
    assert (senate["office"], senate["district_num"]) == ("us_senate", None)
    assert (senate["dem_votes"], senate["rep_votes"], senate["other_votes"]) == (2210, 2200, 7)
    assert (first["dem_votes"], first["rep_votes"], first["winner_party"]) == (2000, 1000, "DEMOCRAT")
    # A write-in candidate counts for the party the canvass prints before the name.
    assert (second["dem_votes"], second["rep_votes"], second["other_votes"]) == (22885, 34394, 2)
    assert second["winner_party"] == "REPUBLICAN"


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("(DEM) Wright Inn (Write-In) 4 6", "add up to 4, the total is 6 and 1 figures are missing"),
        ("(DEM) Wright Inn (Write-In) 2 4 5", "add up to 6, the total is 5 and 0 figures are missing"),
        ("(DEM) Wright Inn (Write-In) 4 1 4 9", "missing"),
        ("(DEM) Wright Inn (Write-In) 4,5 5", "are not vote figures"),
        ("(DEIVI) Wright Inn (Write-In) 4 5", "unknown party code 'DEIVI'"),
        ("(DEM) Wright 1nn (Write-In) 4 5", "are not vote figures|not a candidate's line"),
        ("(DEM) Wright Inn (Write-In)", "not a candidate's line"),
        ("U.S. Representat ive in Congress - District No. 3", "not a candidate's line"),
        ("(DEM) Wright Inn • 4 5", "winner mark"),
    ],
)
def test_a_canvass_line_that_cannot_be_proved_is_refused(line: str, message: str) -> None:
    second = [line if "Wright" in old else old for old in SECOND]
    with pytest.raises(ValueError, match=message):
        az.canvass_2024_rows(_pages(second=second))


def test_canvass_needs_every_contest_once_and_the_winner_mark() -> None:
    with pytest.raises(ValueError, match="expected the Senate and House districts 1 to 9"):
        az.canvass_2024_rows(_pages(second=[]))
    with pytest.raises(ValueError, match="expected the Senate and House districts 1 to 9"):
        az.canvass_2024_rows(["", ""])  # a scan without a text layer, as in 2026
    with pytest.raises(ValueError, match="a second contest"):
        az.canvass_2024_rows(_pages(second=[*SECOND, *_house(1)]))
    with pytest.raises(ValueError, match="winner mark"):
        az.canvass_2024_rows(_pages(second=[line.replace(" •", "") for line in SECOND]))
    with pytest.raises(ValueError, match="not headed"):
        az.canvass_2024_rows(_pages(head="2026 General Election - November 3, 2026"))


def test_canvass_senate_contest_needs_fifteen_counties() -> None:
    short = [*SENATE_PAGE[:3], "(REP) Arr Ee 10 20 30", "(DEM) Dee Em • 20 20 40", "• Winner"]
    with pytest.raises(ValueError, match="2 county figures on the fullest line"):
        az.canvass_2024_rows(_pages(senate=short))


def test_registered_2024_reader_takes_the_text_of_each_page(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = [SimpleNamespace(extract_text=lambda text=text: text) for text in _pages()]
    monkeypatch.setattr("pypdf.PdfReader", lambda path: SimpleNamespace(pages=pages))
    frame = se.extract_historical("AZ", [Path("canvass.pdf")])
    assert frame["district_num"].dropna().tolist() == list(range(1, 10))
    assert (frame["office"] == "us_senate").sum() == 1

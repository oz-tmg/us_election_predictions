"""Checks for Nevada's official abstract of 2026 and its results pages of 2024 and 2026.

The sheets are built here from the public county figures: totals and percentages are computed from
them, and the text has the order and the broken words of the real document. District 2 of 2024 has
made-up figures: its real ones and the certified total together could show how somebody voted.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import nv

HEADINGS_2024 = (
    "PERCENT\nTOTAL\nVOTES\nCARSON\nCITY\nCHURCHILL CLARK DOUGLAS ELKO ESMERALDA EUREKA HUMBOLDT LANDER "
    "LINCOLN LYON MINERAL NYE PERSHING STOREY WASHOE\nWHITE\nPINE\n"
)
HEADINGS_2026 = (
    "CHOICE PERCE\nNT\nTOTAL\nVOTES\nCARSO\nN CITY\nCHURC\nHILL\nCLARK DOUGL\nAS\nELKO ESMER\nALDA\nEUREK\n"
    "A\nHUMBO\nLDT\nLANDE\nR\nLINCOL\nN\nLYON MINERA\nL\nNYE PERSHI\nNG\nSTORE\nY\nWASHO\nE\nWHITE\nPINE\n"
)
HIDDEN = "Data\nHidden *"
#: Seat -> candidate -> figures of the seat's own counties, in the order of the page.
Page = dict[str, dict[str, str]]
PAGE_2026: Page = {
    "1": {
        "BUCK, CARRIE ANN": "81873",
        'KHAN, AFZAL "BOBBY"': "2864",
        'ST JOHN, STEVEN "CHAP"': "3555",
        "TITUS, DINA": "127098",
    },
    "2": {
        "BENITEZ-THOMPSON,\nTERESA F.": "10281 2654 8940 1794 87 1514 450 * 7288 425 745 109057 779",
        "CHAPMAN, LYNN": "1199 769 1319 474 92 443 181 * 1663 124 159 8082 225",
        "FLIPPO, DAVID": "8148 5927 14028 4744 583 3517 1347 * 13494 1117 1296 68792 2038",
    },
    "3": {"KAMERATH, JON": "5617", "LEE, SUSIE": "146863", "O'DONNELL, MARTY": "95845"},
    "4": {
        "BEST, RUSSELL": "0 1820 12 43 2 33 223",
        "HORSFORD, STEVEN A.": "1 129786 72 272 29 566 4254",
        "JOHNSON, WILLIAM": "0 1730 4 27 0 31 177",
        "WHIPPLE, CODY K.": "0 71775 294 1584 144 970 9250",
    },
}
PAGE_2024: Page = {
    "Senate": {
        "BROWN, SAM": "15389 9179 441057 22125 15850 345 825 5500 1924 1959 21892 1326 17220 1618 1964 "
        "115713 3160",
        "CUNNINGHAM,\nCHRIS": "504 257 13654 389 515 18 28 160 61 29 652 59 437 32 64 3943 79",
        "HANSEN,\nJANINE": "618 256 13837 374 677 9 23 190 78 40 608 56 587 53 50 3743 117",
        "ROSEN,\nJACKY S.": "13454 3278 514662 11675 4439 72 107 1838 538 353 9182 737 7645 519 919 "
        "130841 846",
        "NONE OF\nTHESE\nCANDIDATES": "834 436 31627 692 764 14 37 280 110 73 953 109 954 69 61 7235 132",
    },
    "1": {
        "GOOSSEN,\nDAVID": "2596",
        "HAVLICEK,\nDAVID": "2711",
        "HOGE,\nWILLIAM": "2736",
        'QUINCE, RON\n"RON Q."': "3321",
        "ROBERTSON,\nMARK": "143650",
        "TITUS, DINA": "167885",
    },
    "2": {
        "AMODEI,\nMARK E.": "1600 900 2200 1500 80 500 200 0 2100 100 200 12000 300",
        "CHAPMAN,\nLYNN": "200 50 100 120 3 20 10 0 100 9 10 1200 20",
        "KIDD, GREG": "1000 300 900 300 10 100 50 0 800 40 70 10000 60",
        'TACHIQUIN,\nJAVI\n"TRUJILLO"': "100 30 60 90 2 20 10 0 90 5 8 1000 10",
    },
    "3": {"JOHNSON,\nDREW": "181084", "LEE, SUSIE": "191304"},
    "4": {
        "BEST,\nRUSSELL": "0 4328 9 28 0 60 494",
        'FERREIRA,\nTIM "TJ"': "0 3938 8 25 3 38 288",
        "HORSFORD,\nSTEVEN": "0 165576 68 346 37 766 8133",
        "LEE, JOHN": "0 126638 317 2008 179 1360 17559",
    },
}
#: The official abstract of 2026, with the party behind each name.
ABSTRACT: Page = {
    "1": {
        "Buck, Carrie Ann (REP)": "90024",
        'Khan, Afzal "Bobby" (NPP)': "3283",
        'St John, Steven "Chap" (NPP)': "4146",
        "Titus, Dina (DEM)": "142035",
    },
    "2": {
        "Benitez-Thompson, Teresa F. (DEM)": "12710 2754 10543 4223 92 1559 456 * 7936 426 829 121454 791",
        "Chapman, Lynn (IAP)": "1648 791 1688 1202 96 450 184 * 1831 126 175 9338 228",
        "Flippo, David (REP)": "10619 6076 16565 9646 606 3590 1353 * 14324 1137 1407 75954 2059",
    },
    "3": {"Kamerath, Jon (IAP)": "6390", "Lee, Susie (DEM)": "162520", "O'Donnell, Marty (REP)": "103629"},
    "4": {
        "Best, Russell (IAP)": "0 2100 13 44 3 37 373",
        "Horsford, Steven A (DEM).": "1 145507 75 277 34 610 6892",
        "Johnson, William (NPP)": "0 1992 4 27 0 32 253",
        "Whipple, Cody K. (REP)": "0 78507 300 1604 151 1016 13823",
    },
}
TITLE_2026 = (
    "2026 General Election\nElection Summary\nNovember 3, 2026 · Unofficial results\n"
    "Prepared Nov 4, 2026 1:55 PM Pacific · Release 0\n"
)
TITLE_2024 = "2024 Official Statewide General Election Results\nNovember 5, 2024\n"
MENU = (
    "Home | Forms | Announcements | FAQ | Contact Us\n"
    "ONLINE SERVICESINVESTOR INFORMATIONLICENSINGBUSINESSESELECTIONSSOS INFORMATION\n"
    "Search nvsos.gov... Go\n"
)
GOVERNOR = "GOVERNOR WORDS 100.00\n% 9 9" + " 0" * 16 + "\n"


def _row(name: str, figures: str, own: list[str], cast: int, unseen: int) -> str:
    shown = dict(zip(own, figures.split(), strict=True))
    total = _total(figures) + unseen
    cells = [HIDDEN if shown.get(c) == "*" else shown.get(c, "N/A") for c in nv.COUNTIES]
    cells = [f"{int(cell):,}" if cell.isdigit() else cell for cell in cells]
    return f"{name} {100 * total / cast:.2f}% {total:,} {' '.join(cells)}\n"


def _total(figures: str) -> int:
    return sum(int(f) for f in figures.split() if f != "*")


def _table(seat: str, people: dict[str, str], headings: str, unseen: Sequence[int] = ()) -> str:
    """The rows of a contest; ``unseen`` holds the votes of each candidate that are in no county."""
    own = [c for c in nv.COUNTIES if not seat.isdigit() or c in nv.HOUSE_COUNTIES[int(seat)]]
    more = unseen or [0] * len(people)
    cast = sum(more) + sum(_total(figures) for figures in people.values())
    rows = zip(people.items(), more, strict=True)
    return headings + "".join(_row(name, figures, own, cast, extra) for (name, figures), extra in rows)


def _frame(text: str, year: int, number: int, of: int) -> str:
    """A sheet as the text layer gives it: the browser's header and footer come last."""
    address = f"https://www.nvsos.gov/SOSelectionPages/results/{year}StateWideGeneral/ElectionSummary.aspx"
    return f"{text}{year} General Election Results {address}\n{number} of {of} 2026-12-23, 3:32 p.m."


def _sheets(page: Page | None = None) -> list[str]:
    """The 2026 page: District 2 is cut after its headings, which the next sheet repeats."""
    first = TITLE_2026 + "Federal Races\n"
    for seat, people in (page or PAGE_2026).items():
        first += f"Representative In Congress, District {seat}\n"
        if any("*" in figures for figures in people.values()):
            first += "Totals and percentages exclude hidden county votes.\n"
        first += _table(seat, people, HEADINGS_2026)
    head, rest = first.split("BENITEZ", 1)
    rest = HEADINGS_2026 + "BENITEZ" + rest + "State Races\nGovernor\n" + HEADINGS_2026 + GOVERNOR
    return [_frame(head + MENU, 2026, 1, 2), _frame(rest + "GOVERNOR\n", 2026, 2, 2)]


def _sheets_2024(page: Page | None = None, unseen: Sequence[int] = (0, 2, 0, 3)) -> list[str]:
    """The 2024 page: District 2 is cut between two candidates and has ``unseen`` votes."""
    text = f"{TITLE_2024}Federal Races\nPresident and Vice President of the United States\n"
    text += HEADINGS_2024 + GOVERNOR.replace("GOVERNOR WORDS", "DEE,\nAL AND\nWALZ,\nTIM")
    for seat, people in (page or PAGE_2024).items():
        house = f"U.S. Representative in Congress, District {seat}\n"
        text += house if seat.isdigit() else "United States Senator\n"
        text += _table(seat, people, HEADINGS_2024, unseen if seat == "2" else ())
    head, rest = text.split("KIDD, GREG", 1)
    rest = HEADINGS_2024 + "KIDD, GREG" + rest + "State Races\nState Senate, District 1\n" + HEADINGS_2024
    return [
        _frame(head + "Search nvsos.gov... Go\n", 2024, 1, 2),
        _frame(rest + GOVERNOR + "offices of U.S. Senators, U.S. Representatives, Governor\n", 2024, 2, 2),
    ]


def _abstract(page: Page | None = None) -> list[str]:
    """The abstract: cover, a scan, three numbered sheets and a scan; District 4 has its own sheet."""
    headings = f" Percent Total Votes {' '.join(nv.COUNTIES).title()} \n"
    tables = []
    for seat, people in (page or ABSTRACT).items():
        hidden = any("*" in figures for figures in people.values())
        notice = "Totals and percentages exclude hidden county votes. \n" if hidden else ""
        table = _table(seat, people, headings).replace(HIDDEN, "Data Hidden *")
        tables.append(f"Representative In Congress, District {seat} \n{notice}{table}")
    cover = (
        " \n \nState of Nevada \n2026 Official General Election Returns \nThis is the official abstract of "
        "the votes cast at \nthe November 3, 2026, General Election, as canvassed by the Justices of the "
        "Supreme Court on \nTuesday, November 24, 2026, Carson City, Nevada. \n \nCompiled by \nA PERSON "
        "\nSecretary of State \n"
    )
    turnout = (
        "1 \n \n2026 Official Statewide General Election Results \nNovember 3, 2026 \nVoter Turnout \n"
        " Registered \nVoters \nTurnout \nPercent \nCarson City 40,014 25,236 63.07% \n"
    )
    governor = "None of These Candidates  100.00% 9 9" + " 0" * 16 + " \n"
    rest = f"Statewide Races \nGovernor \n{headings}{governor}"
    *first, last = tables
    return [cover, "", turnout, f"2 \n \nFederal Races \n{''.join(first)}", f"3 \n \n{last}{rest}", ""]


def _with(sheets: list[str], old: str, new: str) -> list[str]:
    """The sheets with the first ``old`` replaced."""
    text = "\f".join(sheets)
    assert old in text
    return text.replace(old, new, 1).split("\f")


def _changed(seat: str, name: str, figures: str) -> list[str]:
    page = copy.deepcopy(PAGE_2026)
    assert name in page[seat]
    page[seat][name] = figures
    return _sheets(page)


def _stub(monkeypatch: pytest.MonkeyPatch, sheets: list[str]) -> None:
    pages = [SimpleNamespace(extract_text=lambda sheet=sheet: sheet) for sheet in sheets]
    monkeypatch.setattr("pypdf.PdfReader", lambda path: SimpleNamespace(pages=pages))


hides_lincoln = pytest.mark.filterwarnings("ignore:.*the page hides:UserWarning")


def test_the_2024_page_gives_the_certified_returns(monkeypatch: pytest.MonkeyPatch) -> None:
    """``other_votes`` holds NONE OF THESE CANDIDATES (44,380), as in the certified Senate return.

    District 2 is made up here, see above; the real page gives its certified return too.
    """
    _stub(monkeypatch, _sheets_2024())
    out = se.extract("NV", [Path("2024.pdf")])
    assert out[["district_num", "dem_votes", "rep_votes", "other_votes"]].fillna(0).to_numpy().tolist() == [
        [1, 167885, 143650, 11364],
        [2, 0, 21680, 16902],
        [3, 191304, 181084, 0],
        [4, 174926, 148061, 9219],
        [0, 701105, 677046, 86577],
    ]
    assert list(out["winner_party"]) == ["DEMOCRAT", "REPUBLICAN", "DEMOCRAT", "DEMOCRAT", "DEMOCRAT"]
    assert se.printed_facts("NV", [Path("2024.pdf")]) == {"election_years": {2024}, "label": "official"}


def test_the_2026_page_is_read_and_the_hidden_county_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub(monkeypatch, _sheets())
    with pytest.warns(UserWarning, match=r"us_house 2: the page hides \['LINCOLN'\]"):
        out = se.extract("NV", [Path("2026.pdf")])
    assert out[["office", "district_num", "dem_votes", "rep_votes", "other_votes"]].to_numpy().tolist() == [
        ["us_house", 1, 127098, 81873, 6419],
        ["us_house", 2, 144014, 125031, 14730],
        ["us_house", 3, 146863, 95845, 5617],
        ["us_house", 4, 134980, 84017, 4102],
    ]
    assert set(out["winner_party"]) == {"DEMOCRAT"}
    assert se.printed_facts("NV", [Path("2026.pdf")]) == {"election_years": {2026}, "label": "unofficial"}


def test_the_official_abstract_is_read_with_its_own_parties(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub(monkeypatch, _abstract())
    with pytest.warns(UserWarning, match=r"us_house 2: the page hides \['LINCOLN'\]"):
        out = se.extract("NV", [Path("abstract.pdf")])
    assert out[["office", "district_num", "dem_votes", "rep_votes", "other_votes"]].to_numpy().tolist() == [
        ["us_house", 1, 142035, 90024, 7429],
        ["us_house", 2, 163773, 143336, 17757],
        ["us_house", 3, 162520, 103629, 6390],
        ["us_house", 4, 153396, 95401, 4878],
    ]
    assert set(out["winner_party"]) == {"DEMOCRAT"}
    assert se.printed_facts("NV", [Path("abstract.pdf")]) == {"election_years": {2026}, "label": "official"}


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("% 163,773", "% 163,774", r"BENITEZ-THOMPSON, TERESA F\. add up to 163773, not to 163774"),
        ("37.59% 90,024 N/A N/A 90,024", "37.59% 90,124 N/A N/A 90,124", r"not 37\.59%"),
        ("Data Hidden *", "0", "hidden for some candidates only"),
        ("Totals and percentages exclude hidden county votes. \n", "", "page says so: False"),
        ("Dina (DEM)", "Dina (REP)", r"table of parties of 2026 differ: .*'TITUS, DINA', 'REPUBLICAN'"),
        ("Dina (DEM)", "Dina", "no known party behind the name 'Titus, Dina'"),
        ("Dina (DEM)", "Dina (DME)", "no known party behind"),
        ("Dina (DEM)", "Dina (DEM", "no known party behind"),
        ("Titus,", "Tutis,", r"differ: .*'TITUS, DINA'.*'TUTIS, DINA'"),
        ("Congress, District 3", "Congress, District 5", "not the four House districts"),
        ("Congress, District 3", "Congress, District 2", "appears twice"),
        ("2 \n \nFederal", "Federal", "the sheet with the number 2, found \\['Federal Races'"),
        ("3 \n \nRep", "4 \n \nRep", "the sheet with the number 3, found \\['4'"),
        ("Statewide Races \n", "", "then one part 'Statewide Races'"),
        ("\nGovernor \n", "\nUnited States Senator \n", "outside 'Federal Races'"),
        ("Tuesday, November 24, 2026", "Monday, November 2, 2026", "canvassed on Nov 02, 2026, before the"),
        ("as canvassed by", "to be canvassed by", "unknown words on the cover"),
        ("2026 Official General", "2026 Unofficial General", "unknown words on the cover"),
        ("Secretary of State \n", "Secretary of State \nDRAFT \n", "unknown words on the cover"),
        ("Voter Turnout \n", "Unofficial \nVoter Turnout \n", "the title lines are not those of the cover"),
        ("the November 3, 2026,", "the November 5, 2024,", "the title lines are not those of the cover"),
        ("Nevada \n2026 Official", "Nevada \n2024 Official", "are not of one year"),
        (
            "2026 Official Statewide",
            "2026 Unofficial Statewide",
            "the title lines are not those of the cover",
        ),
    ],
)
@hides_lincoln
def test_a_damaged_abstract_is_refused(old: str, new: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        nv.nevada_rows(_with(_abstract(), old, new))


@hides_lincoln
def test_a_lost_sheet_or_candidate_of_the_abstract_is_refused() -> None:
    whole = _abstract()
    for lost in (1, len(whole) - 1):
        with pytest.raises(ValueError, match="the signed sheets .* are not both there"):
            nv.nevada_rows(whole[:lost] + whole[lost + 1 :])
    with pytest.raises(ValueError, match="the sheet with the number 2, found"):
        nv.nevada_rows(whole[:3] + whole[4:])
    page = copy.deepcopy(ABSTRACT)
    del page["4"]["Johnson, William (NPP)"]
    with pytest.raises(ValueError, match="differ: .*'JOHNSON, WILLIAM'"):
        nv.nevada_rows(_abstract(page))


@hides_lincoln
def test_an_abstract_needs_no_table_of_parties_but_all_four_districts() -> None:
    later = "\f".join(_abstract()).replace("November 3, 2026", "November 7, 2028")
    later = later.replace("November 24, 2026", "November 28, 2028").replace("2026 Official", "2028 Official")
    rows = nv.nevada_rows(later.split("\f"))
    assert [row["dem_votes"] for row in rows] == [142035, 163773, 162520, 153396]
    with pytest.raises(ValueError, match=r"not the four House districts, see \['3', '5'\]"):
        nv.nevada_rows(later.replace("District 3", "District 5").split("\f"))


def test_one_readable_pdf_is_needed(tmp_path: Path) -> None:
    path = tmp_path / "NV.pdf"
    path.write_text("not a PDF")
    with pytest.raises(ValueError, match="not a readable PDF"):
        se.extract("NV", [path])
    with pytest.raises(ValueError, match="got 2 files"):
        se.extract("NV", [path, path])


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("% 144,014", "% 144,015", "BENITEZ-THOMPSON, TERESA F. add up to 144014, not to 144015"),
        ("109,057", "109,067", "add up to 144024, not to 144014"),
        ("38.01% 81,873 N/A N/A 81,873", "38.01% 81,973 N/A N/A 81,973", r"not 38\.01%"),
        ("LYNN 5.19%", "LYNN 5.18%", r"not 5\.18%"),
        ("LYNN 5.19% 14,730", "LYNN 5.19% 14730", "cannot read"),
        ("KHAN,", "KAHN,", r"do not both name \['KAHN, AFZAL .*', 'KHAN, AFZAL"),
        ("FLIPPO, DAVID", "CHAPMAN, LYNN", "a candidate appears twice"),
        ("N/A N/A 5,617 N/A", "N/A 5,617 N/A N/A", r"KAMERATH, JON has figures in counties \['CHURCHILL'\]"),
        ("N/A N/A 5,617 N/A", "N/A N/A 5,617", "cannot read"),
        ("N/A N/A 5,617 N/A", "N/A N/A 5,617 Not reported", "cannot read"),
        ("N/A N/A 5,617 N/A", "N/A N/A 5,617 N/A N/A", "cannot read"),
        ("District 3\nCHOICE", "District 3\nSome words\nCHOICE", "cannot read"),
        ("LINCOL\nN\nLYON", "LYON", "cannot read"),
        ("LYON MINERA\nL\n", "MINERA\nL\nLYON ", "cannot read"),
        ("Congress, District 3", "Congress, District 5", "expected those of the 2026 table"),
        ("Congress, District 3", "Congress, District 2", "appears twice"),
        ("Representative In Congress, District 3", "United States Senator", "expected those of the 2026"),
        ("Representative In Congress, District 3", "Senator for Nevada", "unrecognised federal contest"),
        ("\nGovernor\n", "\nUnited States Senator\n", "outside 'Federal Races'"),
        ("Federal Races\n", "", "expected one part 'Federal Races'"),
        ("State Races\n", "", "expected one part 'Federal Races'"),
        ("Unofficial results", "Results", "unknown title lines"),
        ("November 3, 2026", "June 9, 2026", "not a November general election day"),
        ("Prepared Nov 4, 2026", "Prepared Oct 30, 2026", "canvassed on Oct 30, 2026, before the election"),
        ("Prepared Nov 4, 2026 ", "Prepared ", "unknown title lines"),
        ("November 3, 2026", "November 5, 2024", "not of one year"),
        ("results/2026State", "results/2024State", "not of one year"),
        ("nvsos.gov/SOS", "example.org/SOS", "sheet 1 is not sheet 1 of 2"),
        ("1 of 2 ", "1 of 3 ", "sheet 1 is not sheet 1 of 2"),
    ],
)
@hides_lincoln
def test_a_damaged_page_is_refused(old: str, new: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        nv.nevada_rows(_with(_sheets(), old, new))


@hides_lincoln
def test_a_lost_sheet_candidate_or_contest_is_refused() -> None:
    with pytest.raises(ValueError, match="sheet 1 is not sheet 1 of 1"):
        nv.nevada_rows(_sheets()[:1])
    with pytest.raises(ValueError, match="sheet 1 is not sheet 1 of 2"):
        nv.nevada_rows(_sheets()[::-1])
    page = copy.deepcopy(PAGE_2026)
    del page["4"]["JOHNSON, WILLIAM"]
    with pytest.raises(ValueError, match=r"us_house 4: .* do not both name \['JOHNSON, WILLIAM'\]"):
        nv.nevada_rows(_sheets(page))
    page = copy.deepcopy(PAGE_2026)
    del page["4"]
    with pytest.raises(ValueError, match="expected those of the 2026 table"):
        nv.nevada_rows(_sheets(page))


@hides_lincoln
def test_a_county_is_hidden_only_where_the_page_says_so_and_the_part_is_small() -> None:
    with pytest.raises(ValueError, match="page says so: False"):
        nv.nevada_rows(_with(_sheets(), "Totals and percentages exclude hidden county votes.\n", ""))
    with pytest.raises(ValueError, match=r"hidden counties \[\], page says so: True"):
        nv.nevada_rows([sheet.replace(HIDDEN, "0") for sheet in _sheets()])
    with pytest.raises(ValueError, match="hidden for some candidates only"):
        nv.nevada_rows(_with(_sheets(), HIDDEN, "0"))
    page = copy.deepcopy(PAGE_2026)
    page["2"] = {name: " ".join(["*", *f.split()[1:]]) for name, f in page["2"].items()}
    with pytest.raises(ValueError, match=r"hidden counties \['CARSON CITY', 'LINCOLN'\]"):
        nv.nevada_rows(_sheets(page))


@hides_lincoln
def test_a_county_of_a_district_must_show_votes_unless_the_part_is_small() -> None:
    page = copy.deepcopy(PAGE_2026)
    page["4"] = {name: " ".join(["0", *f.split()[1:]]) for name, f in page["4"].items()}
    assert len(nv.nevada_rows(_sheets(page))) == 4
    page["4"] = {name: " ".join([*f.split()[:-1], "0"]) for name, f in page["4"].items()}
    with pytest.raises(ValueError, match=r"us_house 4: no votes in \['NYE'\]"):
        nv.nevada_rows(_sheets(page))


def test_a_few_votes_of_2024_may_be_in_no_county_whoever_they_are_for() -> None:
    for unseen in [(0, 0, 0, 0), (9, 0, 0, 0), (0, 4, 0, 5), (2, 2, 2, 3)]:
        rows = nv.nevada_rows(_sheets_2024(unseen=unseen))
        assert rows[2]["rep_votes"] + rows[2]["other_votes"] == 38577 + sum(unseen)
    for unseen, message in [
        ((4, 0, 6, 0), "the totals have more than 9 votes that no county shows"),
        ((0, 0, 10, 0), "the counties of KIDD, GREG add up to 13630, not to 13640"),
    ]:
        with pytest.raises(ValueError, match=message):
            nv.nevada_rows(_sheets_2024(unseen=unseen))


@hides_lincoln
def test_one_candidate_must_have_the_most_votes() -> None:
    with pytest.raises(ValueError, match="us_house 1: no single candidate has the most votes"):
        nv.nevada_rows(_changed("1", "BUCK, CARRIE ANN", "127098"))
    page = copy.deepcopy(PAGE_2024)
    none = "NONE OF\nTHESE\nCANDIDATES"
    page["Senate"][none] = page["Senate"][none].replace("31627", "931627")
    with pytest.raises(ValueError, match=r"most votes: \['NONE OF THESE CANDIDATES'\]"):
        nv.nevada_rows(_sheets_2024(page))


def test_a_year_without_a_table_of_parties_is_refused() -> None:
    sheets = [sheet.replace("2026S", "2028S") for sheet in _sheets()]
    sheets = _with(_with(sheets, "2026 General", "2028 General"), "November 3, 2026", "November 7, 2028")
    sheets = _with(sheets, "Nov 4, 2026", "Nov 8, 2028")
    with pytest.raises(ValueError, match="no table of them for 2028"):
        nv.nevada_rows(sheets)


def _party_table() -> pd.DataFrame:
    return pd.read_csv(nv.REFERENCE / "NV_2026_house_candidates.csv", dtype=str, keep_default_na=False)


def test_every_party_of_2026_rests_on_a_county_document() -> None:
    """Clark County's list of the contests, or for District 2 Washoe County's official results."""
    table = _party_table()
    for row in table.itertuples():
        codes = re.findall(r"; ([A-Z]{3}) (?:on Clark|in Washoe) County's", row.source)
        assert codes == [{"DEMOCRAT": "DEM", "REPUBLICAN": "REP"}.get(row.party, codes[0])], row.candidate
        assert (row.party == "OTHER") == (codes[0] in {"IAP", "NPP"}), row.candidate


def test_the_two_major_parties_of_2026_also_rest_on_fec_records() -> None:
    table = _party_table()
    major = table[table["party"].ne("OTHER")]
    code = major["party"].map({"DEMOCRAT": "DEM", "REPUBLICAN": "REP"})
    for source, party, district in zip(major["source"], code, major["district"], strict=True):
        assert source.startswith("FEC candidate H")
        assert f"), {party}, District {district}, election 2026" in source


@pytest.mark.parametrize(
    ("row", "column", "value", "message"),
    [
        (0, "party", "REP", "every candidate needs one of"),
        (0, "source", " ", "and a source"),
        (0, "party", "OTHER", "district 1 needs one Democrat and one Republican"),
        (1, "party", "DEMOCRAT", "district 1 needs one Democrat and one Republican"),
        (1, "district", "5", "not one of the 4"),
        (1, "candidate", "TITUS, DINA", "a candidate appears twice"),
    ],
)
def test_a_party_table_with_a_gap_is_refused(
    tmp_path: Path, row: int, column: str, value: str, message: str
) -> None:
    table = _party_table()
    table.loc[row, column] = value
    path = tmp_path / "NV_2026_house_candidates.csv"
    table.to_csv(path, index=False)
    with pytest.raises(ValueError, match=message):
        nv.house_parties(path)
    table.drop(columns="source").to_csv(path, index=False)
    with pytest.raises(ValueError, match="unexpected columns"):
        nv.house_parties(path)

"""Iowa Clarity ``summary.zip`` read through the registered parser, one row per choice (synthetic)."""

import csv
import io
import zipfile
from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ia

HEADER = ["line number", "contest name", "choice name", "party name", "total votes", "percent of votes"]
HEADER += [
    "registered voters",
    "ballots cast",
    "num Area total",
    "num Area rptg",
    "over votes",
    "under votes",
]
SENATE = "United States Senator (Vote For 1)"
HOUSE_1 = "United States Representative District 1 (Vote For 1)"
HOUSE_2 = "United States Representative District 2 (Vote For 1)"
CHOICES = [
    (SENATE, "Sen Arr", "REP", "5000"),
    (SENATE, "Sen Dee", "DEM", "5400"),
    (SENATE, "Sen Ell", "LIB", "300"),
    (SENATE, "Write-in", "", "20"),
    (HOUSE_1, "Arr Ee", "REP", "2100"),
    (HOUSE_1, "Dee Em", "DEM", "1900"),
    (HOUSE_1, "Pet Ishun", "", "150"),  # nominated by petition: no party label
    (HOUSE_1, "Write-in", "", "7"),
    (HOUSE_2, "Arr Two", "REP", "800"),
    (HOUSE_2, "Dee Two", "DEM", "700"),
    (HOUSE_2, "Pet Two", "", "900"),
    (HOUSE_2, "Write-in", "", "4"),
    ("Governor and Lt. Governor (Vote For 1)", "Gov Arr and Lt Arr", "REP", "60"),
    ("Governor and Lt. Governor (Vote For 1)", "Gov Dee and Lt Dee", "DEM", "50"),
    ("State Representative District 1 (Vote For 1)", "Dee Em", "DEM", "33"),
    ("State Senator District 2 (Vote For 1)", "Arr Ee", "REP", "22"),
]


def _zip(path: Path, choices: list[tuple[str, str, str, str]], *, encoding: str = "utf-8") -> Path:
    text = io.StringIO()
    writer = csv.writer(text, quoting=csv.QUOTE_ALL)
    writer.writerow(HEADER)
    for number, (contest, choice, party, votes) in enumerate(choices, start=1):
        writer.writerow([number, contest, choice, party, votes, "0.00", "9000", "8000", "4", "4", "0", "0"])
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("summary.csv", text.getvalue().encode(encoding))
    return path


def _races(out) -> list[tuple]:
    return [
        (
            r.office,
            None if r.office == "us_senate" else int(r.district_num),
            r.dem_votes,
            r.rep_votes,
            r.other_votes,
        )
        for r in out.itertuples()
    ]


def test_federal_contests_are_read_with_unlabelled_choices_as_other(tmp_path: Path) -> None:
    out = se.extract("IA", [_zip(tmp_path / "summary.zip", CHOICES)])
    assert _races(out) == [
        ("us_house", 1, 1900, 2100, 157),  # petition candidate and write-in line
        ("us_house", 2, 700, 800, 904),
        ("us_senate", None, 5400, 5000, 320),  # a minor party and the write-in line
    ]
    # District 2 is led by a candidate without a party label: the winner is neither major party.
    assert list(out["winner_party"]) == ["REPUBLICAN", "OTHER", "DEMOCRAT"]
    assert set(out["state_po"]) == {"IA"}


def test_heading_variants_and_two_digit_districts(tmp_path: Path) -> None:
    choices = [
        ("United States Representative, District 3 (Vote For 1)", "Dee Em", "DEM", "1,234"),
        ("United States Representative, District 3 (Vote For 1)", "Arr Ee", "REP", "1,034"),
        ("UNITED STATES REPRESENTATIVE DISTRICT 12", "Arr Two", "REP", "40"),
        ("United States Senator", "Sen Dee", "DEM", "9"),
    ]
    out = se.extract("IA", [_zip(tmp_path / "summary.zip", choices)])
    assert _races(out) == [
        ("us_house", 3, 1234, 1034, 0),
        ("us_house", 12, 0, 40, 0),
        ("us_senate", None, 9, 0, 0),
    ]


def test_a_repeated_line_is_collapsed_not_summed(tmp_path: Path) -> None:
    choices = [*CHOICES[:8], *CHOICES[4:8], CHOICES[0]]
    out = se.extract("IA", [_zip(tmp_path / "summary.zip", choices)])
    assert _races(out) == [("us_house", 1, 1900, 2100, 157), ("us_senate", None, 5400, 5000, 320)]
    # The same file handed over twice is not counted twice either.
    path = tmp_path / "summary.zip"
    assert _races(ia.iowa([path, path]).assign(state_po="IA").pipe(se.validate_extracted)) == _races(out)


def test_unexpired_term_and_special_contests_are_skipped(tmp_path: Path) -> None:
    choices = [
        *CHOICES[:4],
        ("United States Senator - Unexpired Term (Vote For 1)", "Sen Dee", "DEM", "77"),
        ("United States Representative District 1 Special Election (Vote For 1)", "Arr Ee", "REP", "66"),
    ]
    out = se.extract("IA", [_zip(tmp_path / "summary.zip", choices)])
    assert _races(out) == [("us_senate", None, 5400, 5000, 320)]


def test_a_seat_under_two_contest_names_is_refused(tmp_path: Path) -> None:
    choices = [
        *CHOICES[:8],
        ("United States Representative District 1 To Fill Vacancy", "Arr Ee", "REP", "66"),
    ]
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("IA", [_zip(tmp_path / "summary.zip", choices)])


def test_a_file_without_a_federal_contest_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="extracted frame missing"):
        se.extract("IA", [_zip(tmp_path / "summary.zip", CHOICES[12:])])


def test_a_vote_count_that_is_not_a_number_is_refused(tmp_path: Path) -> None:
    choices = [(SENATE, "Sen Arr", "REP", "5OOO"), *CHOICES[1:4]]
    with pytest.raises(ValueError):
        se.extract("IA", [_zip(tmp_path / "summary.zip", choices)])


def test_a_blank_vote_count_is_refused(tmp_path: Path) -> None:
    # Read as 0 votes, the blank cell would hand the contest to another candidate.
    choices = [CHOICES[0], (SENATE, "Sen Dee", "DEM", ""), *CHOICES[2:4]]
    with pytest.raises(ValueError, match="IA: 'United States Senator .*' has a blank 'total votes' cell"):
        se.extract("IA", [_zip(tmp_path / "summary.zip", choices)])
    spaces = [CHOICES[0], (SENATE, "Sen Dee", "DEM", "  "), *CHOICES[2:4]]
    with pytest.raises(ValueError):
        se.extract("IA", [_zip(tmp_path / "spaces.zip", spaces)])


def test_a_choice_printed_twice_with_different_totals_is_refused(tmp_path: Path) -> None:
    # Summed, the two lines would give the candidate 5,400 + 5,450 votes.
    choices = [*CHOICES[:4], (SENATE, "Sen Dee", "DEM", "5450")]
    with pytest.raises(ValueError, match="prints the same choice twice with different totals"):
        se.extract("IA", [_zip(tmp_path / "summary.zip", choices)])
    # Two candidates of one party, or one name under two parties, are different choices.
    apart = [*CHOICES[:4], (SENATE, "Sen Dee", "LIB", "5450"), (SENATE, "Sen Other", "DEM", "1")]
    out = se.extract("IA", [_zip(tmp_path / "apart.zip", apart)])
    assert _races(out) == [("us_senate", None, 5401, 5000, 5770)]


def test_the_two_guards_apply_only_to_contests_that_are_read(tmp_path: Path) -> None:
    other = "State Senator District 2 (Vote For 1)"
    choices = [
        *CHOICES[:4],
        (other, "Arr Ee", "REP", ""),
        (other, "Dee Em", "DEM", "5"),
        (other, "Dee Em", "DEM", "6"),
    ]
    out = se.extract("IA", [_zip(tmp_path / "summary.zip", choices)])
    assert _races(out) == [("us_senate", None, 5400, 5000, 320)]


def test_an_archive_without_summary_csv_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "detail.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("detail.xml", "<ElectionResult/>")
    with pytest.raises(KeyError, match="summary.csv"):
        se.extract("IA", [path])


def test_a_windows_1252_export_is_read(tmp_path: Path) -> None:
    choices = [(SENATE, "Sen O’Arr", "REP", "12"), (SENATE, "Sen Dée", "DEM", "30")]
    out = se.extract("IA", [_zip(tmp_path / "summary.zip", choices, encoding="cp1252")])
    assert _races(out) == [("us_senate", None, 30, 12, 0)]
    with_bom = se.extract("IA", [_zip(tmp_path / "bom.zip", choices, encoding="utf-8-sig")])
    assert _races(with_bom) == [("us_senate", None, 30, 12, 0)]

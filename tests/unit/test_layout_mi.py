"""Synthetic checks for Michigan's statewide by-county text file."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import mi

Rows = list[list[str]]
SENATE = "UNITED STATES SENATOR 6 YEAR TERM (1) POSITION"
#: How many counties each district lies in, 1 to 13.
HOUSE_COUNTIES = [36, 20, 3, 6, 10, 4, 7, 5, 7, 2, 1, 2, 1]
ORDINALS = ("1ST", "2ND", "3RD", *(f"{n}TH" for n in range(4, 14)))
DATE, OFFICE, DISTRICT, STATUS, COUNTY, COUNTY_NAME, TITLE, ORDER, PARTY, NUMBER, LAST = range(11)
VOTES, WRITE_IN = 14, 15


def _house(number: int) -> str:
    return f"{ORDINALS[number - 1]} DISTRICT REPRESENTATIVE IN CONGRESS 2 YEAR TERM (1) POSITION"


def _contest(
    office: str,
    district: str,
    title: str,
    counties: range,
    people: list[tuple[str, str, str, int, str]],
    *,
    status: str = "0",
) -> Rows:
    return [
        ["2026-11-03", office, district, status, str(county), f"COUNTY {county}", title]
        + [order, party, f"{office}{district}{n}", name, "Al", "", "", str(votes), flag, "", ""]
        for county in counties
        for n, (order, party, name, votes, flag) in enumerate(people)
    ]


def _rows() -> Rows:
    """Every county votes for the Senate and Governor; every district starts at county 1."""
    two = [("1", "DEMOCRATIC", "Dee", 30, ""), ("2", "REPUBLICAN", "Arr", 20, "")]
    other = [("5", "GREEN", "Gee", 3, ""), ("8", "NO PARTY AFFILIATION", " WRITE", 1, "Y")]
    everywhere = range(1, 84)
    rows = _contest("3", "0", "GOVERNOR AND LIEUTENANT GOVERNOR 4 YEAR TERM (1) POSITION", everywhere, two)
    rows += _contest("7", "0", SENATE, everywhere, two + other)
    for n in range(1, 14):
        rows += _contest("8", f"{n:02d}", _house(n), range(1, HOUSE_COUNTIES[n - 1] + 1), two)
    yes_no = [("99", "", "Yes", 9, ""), ("99", "", "No", 8, "")]
    return rows + _contest("112750", "0", "PROPOSAL 2026-1", everywhere, yes_no, status="112750")


def _text(rows: Rows, *, votes: int | None = None, count: int | None = None, status: str = "OFFICIAL") -> str:
    total = sum(int(r[VOTES]) for r in rows if r[VOTES].isdigit()) if votes is None else votes
    lines = [f"TOTAL VOTER TURNOUT: {total:,}", "\t".join(mi._HEADINGS), *("\t".join(r) for r in rows)]
    lines.append(f"RECORDS: {len(rows) if count is None else count}\tRESULTS: {status}")
    return "\r\n".join(lines) + "\r\n"


def _changed(which: Callable[[list[str]], bool], column: int, value: str, *, first: bool = False) -> Rows:
    rows = _rows()
    hits = [r for r in rows if which(r)]
    assert hits
    for r in hits[:1] if first else hits:
        r[column] = value
    return rows


def _senate(r: list[str]) -> bool:
    return r[OFFICE] == "7"


def _district(number: int) -> Callable[[list[str]], bool]:
    return lambda r: r[OFFICE] == "8" and r[DISTRICT] == f"{number:02d}"


def test_every_federal_contest_is_read(tmp_path: Path) -> None:
    path = tmp_path / "2026STATE_GENERAL_MI_CENR_BY_COUNTY.txt"
    path.write_bytes(_text(_rows()).encode())
    out = se.extract("MI", [path])
    assert len(out) == 14
    senate = out[out["office"] == "us_senate"].iloc[0]
    assert (senate["dem_votes"], senate["rep_votes"], senate["other_votes"]) == (83 * 30, 83 * 20, 83 * 4)
    house = out[out["office"] == "us_house"]
    assert list(house["district_num"]) == list(range(1, 14))
    assert list(house["dem_votes"]) == [30 * n for n in HOUSE_COUNTIES]
    assert list(house["rep_votes"]) == [20 * n for n in HOUSE_COUNTIES]
    assert set(out["winner_party"]) == {"DEMOCRAT"}
    assert se.printed_facts("MI", [path]) == {"election_years": {2026}, "label": "official"}


def test_the_printed_status_and_year_are_reported(tmp_path: Path) -> None:
    early = tmp_path / "early.txt"
    early.write_text(_text(_rows(), status="UNOFFICIAL"))
    assert se.printed_facts("MI", [early])["label"] == "unofficial"
    old = tmp_path / "old.txt"
    old.write_text(_text(_changed(lambda r: True, DATE, "2024-11-05")))
    assert se.printed_facts("MI", [old])["election_years"] == {2024}
    with pytest.raises(ValueError, match="different status"):
        se.printed_facts("MI", [early, old])


def test_the_presidential_contest_is_passed_over() -> None:
    title = "ELECTORS OF PRESIDENT AND VICE-PRESIDENT OF THE UNITED STATES 4 YEAR TERM (1) POSITION"
    rows = _changed(lambda r: r[OFFICE] == "3", TITLE, title)
    assert mi.michigan_rows(_text(rows)) == mi.michigan_rows(_text(_rows()))


def test_a_year_without_a_senate_contest_is_read() -> None:
    rows = [r for r in _rows() if not _senate(r)]
    assert [r["office"] for r in mi.michigan_rows(_text(rows))] == ["us_house"] * 13


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (_text(_rows()[:-1], count=len(_rows())), "the last line says"),
        (_text(_rows(), votes=1), "line 1 says 1"),
        (_text(_rows()).replace("CandidateVotes", "Votes"), "line 2 is not headed"),
        (_text(_rows()).rsplit("RECORDS", 1)[0], "not a complete statewide file"),
        (_text(_rows()).split("\r\n", 1)[1], "not a complete statewide file"),
        (_text(_rows(), status="CERTIFIED"), r"last line 'RECORDS: \d+\\tRESULTS: CERTIFIED'"),
        (_text(_rows()).replace("\tDee\t", "\tDee\t\t", 1), "19 columns"),
        ("", "not a complete statewide file"),
    ],
    ids=["row lost", "votes", "heading", "no end", "no start", "status", "column", "empty"],
)
def test_a_file_that_disagrees_with_its_first_or_last_line_is_refused(text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        mi.michigan_rows(text)


@pytest.mark.parametrize("value", ["", "-1", "1,000", "3.0", "n/a"])
def test_votes_must_be_whole_numbers(value: str) -> None:
    with pytest.raises(ValueError, match="not a whole number"):
        mi.michigan_rows(_text(_changed(_senate, VOTES, value, first=True)))


def test_one_general_election_only() -> None:
    with pytest.raises(ValueError, match="several elections"):
        mi.michigan_rows(_text(_changed(_senate, DATE, "2024-11-05")))
    with pytest.raises(ValueError, match="not a November general election day"):
        mi.michigan_rows(_text(_changed(lambda r: True, DATE, "2026-08-04")))


@pytest.mark.parametrize(
    ("column", "value"),
    [
        (TITLE, "UNITED STATES SENATOR PARTIAL TERM ENDING 1/3/2029 (1) POSITION"),
        (TITLE, "U.S. SENATOR"),
        (OFFICE, "9"),
        (DISTRICT, "01"),
        (STATUS, "4"),
    ],
)
def test_a_senate_contest_in_other_words_is_refused(column: int, value: str) -> None:
    with pytest.raises(ValueError, match="unrecognised federal contest"):
        mi.michigan_rows(_text(_changed(_senate, column, value)))


@pytest.mark.parametrize(
    ("column", "value"),
    [(TITLE, _house(6)), (TITLE, "REPRESENTATIVE IN CONGRESS"), (OFFICE, "10"), (DISTRICT, "06")],
)
def test_a_house_contest_whose_codes_and_title_disagree_is_refused(column: int, value: str) -> None:
    with pytest.raises(ValueError, match="unrecognised federal contest"):
        mi.michigan_rows(_text(_changed(_district(5), column, value)))


def test_a_missing_district_or_county_is_refused() -> None:
    with pytest.raises(ValueError, match="expected 1 to 13"):
        mi.michigan_rows(_text([r for r in _rows() if not _district(13)(r)]))
    with pytest.raises(ValueError, match="82 counties, expected 83"):
        mi.michigan_rows(_text([r for r in _rows() if r[COUNTY] != "83"]))
    with pytest.raises(ValueError, match="us_senate: 82 counties"):
        mi.michigan_rows(_text([r for r in _rows() if not (_senate(r) and r[COUNTY] == "83")]))
    with pytest.raises(ValueError, match="has two names"):
        mi.michigan_rows(_text(_changed(_senate, COUNTY_NAME, "OTHER", first=True)))


@pytest.mark.parametrize("number", range(1, 14))
def test_a_house_contest_that_lost_a_county_is_refused(number: int) -> None:
    """The totals of the file are made without the county here: only the district's own count shows it."""
    last = HOUSE_COUNTIES[number - 1]
    rows = [r for r in _rows() if not (_district(number)(r) and r[COUNTY] == str(last))]
    message = f"us_house {number}: {last - 1} counties, expected {last}" if last > 1 else "expected 1 to 13"
    with pytest.raises(ValueError, match=message):
        mi.michigan_rows(_text(rows))


def test_a_county_without_votes_in_a_federal_contest_is_refused() -> None:
    def part(r: list[str]) -> bool:
        return _district(5)(r) and r[COUNTY] in ("3", "10")

    with pytest.raises(ValueError, match="us_house 5: no votes in county 3, 10"):
        mi.michigan_rows(_text(_changed(part, VOTES, "0")))
    with pytest.raises(ValueError, match="us_senate: no votes in county 83"):
        mi.michigan_rows(_text(_changed(lambda r: _senate(r) and r[COUNTY] == "83", VOTES, "0")))


def test_a_candidate_must_have_one_row_in_every_county_of_the_contest() -> None:
    rows = _rows()
    rows.remove(next(r for r in rows if _district(4)(r) and r[LAST] == "Dee"))
    with pytest.raises(ValueError, match="us_house 4: Dee has 5 rows"):
        mi.michigan_rows(_text(rows))
    rows = _rows()
    rows.append(list(next(r for r in rows if _senate(r) and r[LAST] == "Arr")))
    with pytest.raises(ValueError, match="us_senate: Arr has 84 rows"):
        mi.michigan_rows(_text(rows))


def test_a_candidate_must_keep_one_name_and_party() -> None:
    with pytest.raises(ValueError, match="is both"):
        mi.michigan_rows(_text(_changed(_senate, PARTY, "GREEN", first=True)))
    with pytest.raises(ValueError, match="one candidate under two numbers"):
        mi.michigan_rows(_text(_changed(lambda r: _senate(r) and r[LAST] == "Gee", LAST, "Dee")))


def test_the_two_parties_are_checked_against_the_party_order() -> None:
    def dem(r: list[str]) -> bool:
        return _district(7)(r) and r[PARTY] == "DEMOCRATIC"

    with pytest.raises(ValueError, match="'REPUBLICAN' has place 1"):
        mi.michigan_rows(_text(_changed(dem, PARTY, "REPUBLICAN")))
    with pytest.raises(ValueError, match="'DEMOCRATIC' has place 6"):
        mi.michigan_rows(_text(_changed(dem, ORDER, "6")))
    rows = [r for r in _rows() if not dem(r)]
    with pytest.raises(ValueError, match="expected one Democratic and one Republican"):
        mi.michigan_rows(_text(rows))


@pytest.mark.parametrize("word", ["DEM", "Democrat", "REPUBLICAN PARTY"])
def test_a_second_word_for_one_of_the_two_parties_is_refused(word: str) -> None:
    """Its votes would be added to those of the party's own candidate."""
    with pytest.raises(ValueError, match="expected one Democratic and one Republican"):
        mi.michigan_rows(_text(_changed(lambda r: r[PARTY] == "GREEN", PARTY, word)))

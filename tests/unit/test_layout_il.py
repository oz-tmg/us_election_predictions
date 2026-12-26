"""Illinois Official Canvass text in layout mode: the document's own arithmetic is the check (synthetic)."""

from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import il

SENATE = [
    "UNITED STATES SENATOR",
    "PLURALITY 1,500(DEM)",
    "(Won)  Sen Dee      DEM     5,500    55.00%",  # layout mode pads the columns with spaces
    "Sen Arr REP 4,000 % 40.00",
    "Min Orr Jr AMC 450 % 4.50",
    "Wright Inn 50 % 0.50 W-I",
    "Tye Nee 0 %< .01 W-I",
    "DEM REP AMC",
    "COUNTY PLURALITY Dee Arr Orr Jr Inn Nee",
    "ALPHA 900(DEM) 3,000 2,100 250 30 0",
    "BETA 1,300 1,400 100 10 0100(REP)",
]
SENATE_CONTINUED = [
    "UNITED STATES SENATOR",
    "PLURALITY 1,500(DEM)",
    "DEM REP AMC",
    "COUNTY PLURALITY Dee Arr Orr Jr Inn Nee",
    "GAMMA 700(DEM) 1,200 500 100 10 0",
]
HOUSE_3 = [
    "REPRESENTATIVE IN CONGRESS",
    "THIRD CONGRESSIONAL DISTRICT",
    "PLURALITY 100(REP)",
    "(Won) Arr Ee REP 300 60.00%",
    "Dee Em DEM 200 % 40.00",
    "REP DEM",
    "COUNTY PLURALITY Ee Em",
    "ALPHA 100(REP) 300 200",
]
HOUSE_12 = [  # one name on the ballot and a write-in: the plurality is the lead over the write-in
    "REPRESENTATIVE IN CONGRESS",
    "TWELFTH CONGRESSIONAL DISTRICT",
    "PLURALITY 240(DEM)",
    "(Won) Sol Oh DEM 245 98.00%",
    "Wright Inn 5 % 2.00 W-I",
    "COUNTY PLURALITY Oh Inn",
    "ALPHA 240(DEM) 245 5",
]
FRONT_MATTER = [
    "OFFICIAL CANVASS",
    "General Election",
    "Table of Contents",
    "United States Senator ........ 1",
    "Representative in Congress ........ 27",
    "",
]
CANVASS = [*FRONT_MATTER, *SENATE, *SENATE_CONTINUED, *HOUSE_3, *HOUSE_12]


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def _swap(lines: list[str], old: str, new: str) -> list[str]:
    assert old in lines
    return [new if line == old else line for line in lines]


def test_each_contest_is_read_once_with_minor_parties_and_write_ins_as_other() -> None:
    races = _by_race(il.illinois_lines(CANVASS, source="canvass.pdf"))
    assert set(races) == {("us_senate", None), ("us_house", 3), ("us_house", 12)}
    senate, third, twelfth = races[("us_senate", None)], races[("us_house", 3)], races[("us_house", 12)]
    assert _votes(senate) == (5500, 4000, 500)  # AMC 450 + write-ins 50 + 0
    assert senate["winner_party"] == "DEMOCRAT"
    assert _votes(third) == (200, 300, 0)
    assert third["winner_party"] == "REPUBLICAN"
    assert _votes(twelfth) == (245, 0, 5)
    assert twelfth["winner_party"] == "DEMOCRAT"
    assert {r["state_po"] for r in races.values()} == {"IL"}


def test_the_rows_pass_the_extraction_schema() -> None:
    out = se.validate_extracted(pd.DataFrame(il.illinois_lines(CANVASS)))
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [3, 12, -1]
    assert "IL" in se.PARSERS


@pytest.mark.parametrize(("ordinal", "number"), [("FIRST", 1), ("SEVENTEENTH", 17), ("TWENTIETH", 20)])
def test_the_district_number_comes_from_the_spelled_out_ordinal(ordinal: str, number: int) -> None:
    lines = _swap(HOUSE_3, "THIRD CONGRESSIONAL DISTRICT", f"{ordinal} CONGRESSIONAL DISTRICT")
    assert [r["district_num"] for r in il.illinois_lines(lines)] == [number]


def test_an_office_line_without_a_plurality_line_is_not_a_contest() -> None:
    lines = ["UNITED STATES SENATOR", "see the county tables", *HOUSE_3]
    assert set(_by_race(il.illinois_lines(lines))) == {("us_house", 3)}


def test_an_unknown_district_ordinal_is_refused() -> None:
    lines = _swap(HOUSE_3, "THIRD CONGRESSIONAL DISTRICT", "THIRTIETH CONGRESSIONAL DISTRICT")
    with pytest.raises(ValueError, match="unknown district heading"):
        il.illinois_lines(lines)


def test_an_unexpired_term_under_the_same_office_is_refused() -> None:
    for marker in ("(UNEXPIRED TERM)", "TO FILL THE VACANCY"):
        with pytest.raises(ValueError, match="second contest for the office needs review"):
            il.illinois_lines([*SENATE, "UNITED STATES SENATOR", marker, "PLURALITY 5(DEM)"])


def test_a_candidate_line_that_cannot_be_read_is_refused() -> None:
    lines = _swap(SENATE, "Sen Arr REP 4,000 % 40.00", "Sen Arr REP 4,000")
    with pytest.raises(ValueError, match="us_senate: unreadable candidate line"):
        il.illinois_lines(lines, source="canvass.pdf")


def test_candidates_without_a_county_table_are_refused() -> None:
    with pytest.raises(ValueError, match="no county table after the candidates"):
        il.illinois_lines(HOUSE_3[:5])


def test_a_printed_percentage_that_is_not_the_share_of_the_lines_added_up_is_refused() -> None:
    lines = _swap(SENATE, "Sen Arr REP 4,000 % 40.00", "Sen Arr REP 4,000 % 41.00")
    with pytest.raises(ValueError, match="printed percentage does not match"):
        il.illinois_lines(lines)
    # A dropped digit in a vote count moves every share.
    lines = _swap(SENATE, "Min Orr Jr AMC 450 % 4.50", "Min Orr Jr AMC 45 % 4.50")
    with pytest.raises(ValueError, match="printed percentage does not match"):
        il.illinois_lines(lines)


def test_a_below_one_hundredth_marker_is_checked_too() -> None:
    def contest(write_in: str) -> list[str]:
        return [
            "UNITED STATES SENATOR",
            "PLURALITY 200,000(DEM)",
            "(Won) Sen Dee DEM 600,000 59.99%",
            "Sen Arr REP 400,000 % 39.99",
            write_in,
            "DEM REP",
            "COUNTY PLURALITY Dee Arr Nee",
        ]

    (row,) = il.illinois_lines(contest("Tye Nee 150 % 0.01 W-I"))
    assert _votes(row) == (600000, 400000, 150)
    with pytest.raises(ValueError, match="printed percentage does not match"):
        il.illinois_lines(contest("Tye Nee 150 %< .01 W-I"))  # 150 votes is more than 0.01%


def test_the_won_mark_must_sit_on_the_single_top_candidate() -> None:
    not_top = [
        "REPRESENTATIVE IN CONGRESS",
        "THIRD CONGRESSIONAL DISTRICT",
        "PLURALITY 100(REP)",
        "(Won) Dee Em DEM 200 40.00%",
        "Arr Ee REP 300 % 60.00",
        "DEM REP",
        "COUNTY PLURALITY Em Ee",
    ]
    two_marks = _swap(SENATE, "Sen Arr REP 4,000 % 40.00", "(Won) Sen Arr REP 4,000 40.00%")
    for lines in (not_top, two_marks):
        with pytest.raises(ValueError, match="'\\(Won\\)' line is not the single top candidate"):
            il.illinois_lines(lines)


def test_the_printed_plurality_must_be_the_winners_lead() -> None:
    for wrong in ("PLURALITY 1,400(DEM)", "PLURALITY 1,500(REP)"):
        with pytest.raises(ValueError, match="printed plurality .* is not the winner's lead 1500"):
            il.illinois_lines(_swap(SENATE, "PLURALITY 1,500(DEM)", wrong))


def test_a_contest_printed_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="us_house 3: the contest is printed twice"):
        il.illinois_lines([*HOUSE_3, *HOUSE_3], source="canvass.pdf")


def test_a_continuation_page_needs_its_first_page() -> None:
    with pytest.raises(ValueError, match="continuation page without a matching first page"):
        il.illinois_lines([*HOUSE_3, *SENATE_CONTINUED])
    other_plurality = _swap(SENATE_CONTINUED, "PLURALITY 1,500(DEM)", "PLURALITY 1,600(DEM)")
    with pytest.raises(ValueError, match="continuation page without a matching first page"):
        il.illinois_lines([*SENATE, *other_plurality])


def test_a_canvass_without_a_federal_contest_is_refused() -> None:
    with pytest.raises(ValueError, match="no U.S. Senate or congressional contest found"):
        il.illinois_lines(FRONT_MATTER, source="canvass.pdf")


def test_a_congressional_heading_without_a_readable_district_line_is_refused() -> None:
    # Skipped, the district would be left out without a word.
    lines = _swap(HOUSE_3, "THIRD CONGRESSIONAL DISTRICT", "3RD CONGRESSIONAL DISTRICT")
    with pytest.raises(
        ValueError,
        match="canvass.pdf: 'REPRESENTATIVE IN CONGRESS' is followed by '3RD CONGRESSIONAL DISTRICT'",
    ):
        il.illinois_lines([*SENATE, *lines, *HOUSE_12], source="canvass.pdf")
    with pytest.raises(
        ValueError, match="'REPRESENTATIVE IN CONGRESS' is followed by 'PLURALITY 100\\(REP\\)'"
    ):
        il.illinois_lines([line for line in HOUSE_3 if line != "THIRD CONGRESSIONAL DISTRICT"])
    with pytest.raises(ValueError, match="'REPRESENTATIVE IN CONGRESS' is followed by the end of the text"):
        il.illinois_lines([*SENATE, "REPRESENTATIVE IN CONGRESS"])


COVER = ["OFFICIAL CANVASS", "General Election", "November 3, 2026", "", "Board Members:"]


def test_printed_lines_are_the_cover_year_and_status_word() -> None:
    assert il.printed_lines([*COVER, *CANVASS]) == ({2026}, {"official"})
    padded = ["   OFFICIAL   CANVASS ", "", " General Election", "", "  November 5, 2024"]
    assert il.printed_lines([*padded, *SENATE]) == ({2024}, {"official"})
    # A year is read only from the cover block, not from a date elsewhere in the text.
    elsewhere = [
        *CANVASS,
        "General Election of November 3, 2026",
        "November 3, 2026",
        "day of December, 2026.",
    ]
    assert il.printed_lines(elsewhere) == (set(), {"official"})
    assert il.printed_lines(["OFFICIAL CANVASS", "General Primary Election", "March 17, 2026"]) == (
        set(),
        {"official"},
    )
    unofficial = _swap(COVER, "OFFICIAL CANVASS", "UNOFFICIAL CANVASS")
    assert il.printed_lines([*unofficial, *SENATE]) == ({2026}, {"unofficial"})
    assert il.printed_lines(SENATE) == (set(), set())  # the contests without the cover
    with pytest.raises(ValueError, match="notes.pdf: not an Illinois canvass"):
        il.printed_lines(["Some other document", "General Election", "November 3, 2026"], source="notes.pdf")


def test_printed_facts_are_read_through_the_registered_reader(monkeypatch: pytest.MonkeyPatch) -> None:
    layers = {
        "2026.pdf": [*COVER, *CANVASS],
        "2024.pdf": [*_swap(COVER, "November 3, 2026", "November 5, 2024"), *SENATE],
        "bare.pdf": SENATE,
        "draft.pdf": [*_swap(COVER, "OFFICIAL CANVASS", "UNOFFICIAL CANVASS"), *SENATE],
    }
    monkeypatch.setattr(il, "_layout_lines", lambda path: layers[path.name])
    this, earlier, bare, draft = (Path(name) for name in layers)
    assert se.printed_facts("IL", [this]) == {"election_years": {2026}, "label": "official"}
    assert se.printed_facts("IL", [earlier]) == {"election_years": {2024}, "label": "official"}
    assert se.printed_facts("IL", [bare]) == {}
    assert se.printed_facts("IL", [this, draft]) == {"election_years": {2026}}  # two status words

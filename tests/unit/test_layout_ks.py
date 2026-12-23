"""Kansas Official Vote Totals text layer: race headings, candidate lines, share check (synthetic)."""

from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ks

FOOTER = ["Kansas Secretary of State", "2026 General Election", "Official Vote Totals Page 1 of 2"]
SENATE = ["United States Senate", "D-Dee Em 4,500 45.00%", "R-Arr Ee 5,000 50.00%", "L-Ell Bee 500 5.00%"]
HOUSE_1 = ["United States House of Representatives 1", "R-Arr Two 1,200 60.00%", "D-Dee Two 800 40.00%"]
HOUSE_2 = [
    "United States House of Representatives 2",
    "D-Dee Three 600 54.55%",
    "R-Arr Three 400 36.36%",
    "UK-Yoo Kay 100 9.09%",
]
# State races are not read, so nothing in them is checked (these shares do not match).
GOVERNOR = ["Governor / Lt. Governor", "D-Gov Dee / Lt Dee 10 50.00%", "R-Gov Arr / Lt Arr 30 50.00%"]
LINES = ["Race Candidate Votes Percent", *SENATE, *HOUSE_1, *HOUSE_2, *GOVERNOR, *FOOTER]


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def test_federal_races_are_read_with_party_prefixes_bucketed() -> None:
    races = _by_race(ks.kansas_lines(LINES, source="totals.pdf"))
    assert set(races) == {("us_senate", None), ("us_house", 1), ("us_house", 2)}  # not the governor
    senate, first, second = races[("us_senate", None)], races[("us_house", 1)], races[("us_house", 2)]
    assert _votes(senate) == (4500, 5000, 500)
    assert senate["winner_party"] == "REPUBLICAN"
    assert _votes(first) == (800, 1200, 0)
    assert first["winner_party"] == "REPUBLICAN"
    assert _votes(second) == (600, 400, 100)  # a two-letter prefix that is neither D nor R
    assert second["winner_party"] == "DEMOCRAT"
    assert all(r["state_po"] == "KS" for r in races.values())


def test_a_race_continues_across_the_page_furniture() -> None:
    page_break = [*FOOTER, "Race Candidate Votes Percent", "Race", "Candidate", "Votes", "Percent", "", "  "]
    lines = [
        *SENATE[:2],
        *page_break,
        *SENATE[2:],
        "Page 2 of 2",
        *HOUSE_1[:2],
        "  D-Dee   Two  800  40.00% ",
    ]
    races = _by_race(ks.kansas_lines(lines))
    assert _votes(races[("us_senate", None)]) == (4500, 5000, 500)
    assert _votes(races[("us_house", 1)]) == (800, 1200, 0)


def test_a_candidate_who_is_not_the_largest_party_bucket_can_still_win() -> None:
    lines = ["United States Senate", "D-Dee Em 450 45.00%", "R-Arr Ee 300 30.00%", "R-Arr Too 250 25.00%"]
    (row,) = ks.kansas_lines(lines)
    assert _votes(row) == (450, 550, 0)
    assert row["winner_party"] == "DEMOCRAT"  # the top single candidate, not the party total


def test_only_the_exact_federal_headings_open_a_federal_race() -> None:
    lines = [
        "United States Senate Unexpired Term",
        "D-Dee Em 70 70.00%",
        "R-Arr Ee 30 30.00%",
        "Kansas House of Representatives 1",
        "R-Arr Two 9 100.00%",
        "Kansas Senate 2",
        "D-Dee Two 8 100.00%",
        *HOUSE_2,
    ]
    races = _by_race(ks.kansas_lines(lines))
    assert set(races) == {("us_house", 2)}
    assert _votes(races[("us_house", 2)]) == (600, 400, 100)


def test_a_race_heading_printed_twice_is_refused() -> None:
    with pytest.raises(
        ValueError, match="totals.pdf: 'United States House of Representatives 1' appears twice"
    ):
        ks.kansas_lines([*LINES, *HOUSE_1], source="totals.pdf")
    with pytest.raises(ValueError, match="'United States Senate' appears twice"):
        ks.kansas_lines([*SENATE, *HOUSE_1, *SENATE])


def test_a_printed_share_that_does_not_match_the_votes_is_refused() -> None:
    lines = [ln.replace("1,200 60.00%", "1,300 60.00%") for ln in LINES]
    with pytest.raises(ValueError, match=r"totals.pdf us_house 1: printed 60.0% does not match 1300 of 2100"):
        ks.kansas_lines(lines, source="totals.pdf")


@pytest.mark.parametrize(
    "bad",
    [
        "R-Arr Ee 5,OOO 50.00%",  # letters in the vote count
        "R-Arr Ee 5,000 50%",  # share without two decimals
        "R-Arr Ee 5,000",  # share missing
        "Arr Ee 5,000 50.00%",  # no party prefix
        "REPUBLICAN-Arr Ee 5,000 50.00%",  # prefix longer than the file uses
        "R-Arr Ee",  # the name alone, its figures wrapped onto the next line
        "5,000 50.00%",  # figures alone
    ],
)
def test_a_candidate_line_that_cannot_be_read_is_refused(bad: str) -> None:
    # It is not taken for the next race heading, which would end the race without it.
    lines = [bad if ln == "R-Arr Ee 5,000 50.00%" else ln for ln in LINES]
    assert lines != LINES
    with pytest.raises(ValueError, match="totals.pdf: unreadable candidate line in a federal race: ") as e:
        ks.kansas_lines(lines, source="totals.pdf")
    assert repr(bad) in str(e.value)


def test_a_lost_candidate_with_a_tiny_share_is_refused_too() -> None:
    # Without this line the others' printed shares still match: the share check cannot see it.
    senate = ["United States Senate", "D-Dee Em 60,000 60.00%", "R-Arr Ee 39,999 40.00%"]
    (row,) = ks.kansas_lines(senate)
    assert _votes(row) == (60000, 39999, 0)
    with pytest.raises(ValueError, match="unreadable candidate line in a federal race: 'Ell Bee 1 0.00%'"):
        ks.kansas_lines([*senate, "Ell Bee 1 0.00%", *HOUSE_1])


def test_a_lowercase_i_prefix_is_an_independent() -> None:
    lines = ["United States Senate", "D-Dee Em 450 45.00%", "R-Arr Ee 300 30.00%", "i-Ind Ee 250 25.00%"]
    (row,) = ks.kansas_lines(lines)
    assert _votes(row) == (450, 300, 250)
    with pytest.raises(
        ValueError, match="unreadable candidate line in a federal race: 'd-Dee Em 450 45.00%'"
    ):
        ks.kansas_lines(["United States Senate", "d-Dee Em 450 45.00%", "R-Arr Ee 550 55.00%"])


def test_lines_outside_a_federal_race_are_not_checked() -> None:
    # Retention questions and pages printed one cell per line follow the state races.
    other = ["Court of Appeals Judge 4", 'Jay Ess - "YES" 70 70.00%', 'Jay Ess - "NO" 30 30.00%']
    cells = ["Kansas House of Representatives 2", "R-Arr Two", "9", "100.00%"]
    races = _by_race(ks.kansas_lines([*SENATE, *GOVERNOR, *other, *cells, *HOUSE_1]))
    assert set(races) == {("us_senate", None), ("us_house", 1)}


def test_a_federal_heading_without_candidates_is_refused() -> None:
    with pytest.raises(ValueError, match="totals.pdf us_house 2: no candidate lines"):
        ks.kansas_lines([*SENATE, "United States House of Representatives 2", *GOVERNOR], source="totals.pdf")
    with pytest.raises(ValueError, match="us_senate: no candidate lines"):
        ks.kansas_lines(["United States Senate", "D-Dee Em 0 0.00%", "R-Arr Ee 0 0.00%"])


def test_a_file_without_a_federal_race_is_refused() -> None:
    with pytest.raises(ValueError, match="totals.pdf: no U.S. House or Senate race found"):
        ks.kansas_lines([*GOVERNOR, *FOOTER], source="totals.pdf")
    with pytest.raises(ValueError, match="no U.S. House or Senate race found"):
        ks.kansas_lines([])


def _layers(monkeypatch: pytest.MonkeyPatch, layers: dict[str, list[str]]) -> list[Path]:
    monkeypatch.setattr(ks, "_text_layer", lambda path: layers[path.name])
    return [Path(name) for name in layers]


def test_printed_facts_are_the_header_year_and_status_word(monkeypatch: pytest.MonkeyPatch) -> None:
    (path,) = _layers(monkeypatch, {"totals.pdf": LINES})
    assert se.printed_facts("KS", [path]) == {"election_years": {2026}, "label": "official"}
    earlier = [ln.replace("2026 General", "2024 General") for ln in LINES]
    later_pages = [*HOUSE_1, "Kansas Secretary of State", "Official Vote Totals", "Page 2 of 2"]
    paths = _layers(monkeypatch, {"a.pdf": [*earlier, *later_pages], "b.pdf": LINES})
    assert se.printed_facts("KS", paths[:1]) == {"election_years": {2024}, "label": "official"}
    assert se.printed_facts("KS", paths) == {"election_years": {2024, 2026}, "label": "official"}


def test_printed_facts_leave_out_what_the_report_does_not_print(monkeypatch: pytest.MonkeyPatch) -> None:
    unofficial = [ln.replace("Official Vote", "Unofficial Vote") for ln in LINES]
    layers = {
        "no-year.pdf": [ln for ln in LINES if ln != "2026 General Election"],
        "neither.pdf": [*SENATE, "Kansas Secretary of State"],
        "unofficial.pdf": unofficial,
        "other.pdf": ["Some other document", "2026 General Election", "Official Vote Totals"],
    }
    no_year, neither, unofficial_path, other = _layers(monkeypatch, layers)
    assert se.printed_facts("KS", [no_year]) == {"label": "official"}
    assert se.printed_facts("KS", [neither]) == {}
    assert se.printed_facts("KS", [unofficial_path]) == {"election_years": {2026}, "label": "unofficial"}
    assert "label" not in se.printed_facts("KS", [unofficial_path, no_year])  # two status words
    with pytest.raises(ValueError, match="other.pdf: not a Kansas Secretary of State vote totals report"):
        se.printed_facts("KS", [other])

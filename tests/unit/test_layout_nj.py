"""New Jersey "Official List" text layer: county rows, candidate totals, district totals (synthetic).

The name-and-address lines of the real lists are stood in for by placeholder text; no test
holds an address.
"""

from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import nj

FOOTER = ["Official List", "For GENERAL ELECTION 11/03/2026 Election, * denotes incumbent", "12/01/2026"]
COLUMNS = "TallySloganCountyPartyName Address"
HOUSE_TITLE = "Candidates for House of Representatives"
SENATE_TITLE = "Candidates for US Senate"
FIRST = "First Congressional District: ATLANTIC (part) - CAPE MAY Counties"
SECOND = [  # the list of counties wraps onto a second line
    "Second Congressional District: BERGEN (part) - ESSEX (part) - HUDSON (part) - PASSAIC (part) -",
    "SUSSEX Counties",
]
SLOGAN = "A LONG SLOGAN THAT WRAPS"


def _heading(name: str, party: str, *, wrapped: bool = False) -> list[str]:
    private = [f"{name} placeholder for the first address line", f"placeholder for the town of {name}"]
    if wrapped:
        private.append(f"placeholder for a wrapped line of {name}")
    return [*private, party]


def _block(
    name: str, party: str, slogan: str, tallies: dict[str, int], *, wrapped: bool = False
) -> list[str]:
    rows = [f"{county} {slogan} {votes:,}" for county, votes in tallies.items()]
    return [*_heading(name, party, wrapped=wrapped), *rows, f"Total {sum(tallies.values()):,}"]


IND_EE = _heading("IND EE", SLOGAN)
HOUSE = [
    "Page 1 of 3",
    HOUSE_TITLE,
    COLUMNS,
    FIRST,
    *_block("DEE EM", "Democratic", "DEMOCRATIC", {"ATLANTIC": 100, "CAPE MAY": 50}),
    *_block("ARR EE", "Republican", "REPUBLICAN", {"ATLANTIC": 90, "CAPE MAY": 80}),
    *_block("MIN ORR", "Green Party", "GREEN PARTY", {"ATLANTIC": 7, "CAPE MAY": 3}),
    "330Total",
    *FOOTER,
    "Page 2 of 3",
    HOUSE_TITLE,
    COLUMNS,
    *SECOND,
    *_block("DEE TWO", "Democratic", "DEMOCRATIC", {"BERGEN": 1000, "ESSEX": 2000}, wrapped=True),
    *_block("ARR TWO", "Republican", "REPUBLICAN", {"BERGEN": 500, "ESSEX": 400}),
    *IND_EE,
    f"BERGEN {SLOGAN}",  # a long slogan wraps and takes the tally with it
    "ONTO A SECOND LINE 40",
    *FOOTER,
    "Page 3 of 3",
    HOUSE_TITLE,
    COLUMNS,
    *SECOND,
    *IND_EE,  # the block runs onto the next page, which prints its heading again
    f"ESSEX {SLOGAN}",
    "ONTO A SECOND LINE",
    "60",
    "Total 100",
    "4,000Total",
    *FOOTER,
    "Candidate Totals for Party",
    f"{SLOGAN} 1",
    "Democratic 2",
    "Green Party 1",
    "Republican 2",
    "Total Candidates 6",
    HOUSE_TITLE,
    *FOOTER,
]
SENATE = [
    "Page 1 of 2",
    SENATE_TITLE,
    COLUMNS,
    *_block("SEN DEE", "Democratic", "DEMOCRATIC", {"ATLANTIC": 600, "BERGEN": 400}),
    *FOOTER,
    "Page 2 of 2",
    SENATE_TITLE,
    COLUMNS,
    *_block("SEN ARR", "Republican", "REPUBLICAN", {"ATLANTIC": 300, "BERGEN": 500}),
    *_block("LIB BEE", "Libertarian Party", "LIBERTARIAN PARTY", {"ATLANTIC": 20, "BERGEN": 30}),
    *FOOTER,
    "Candidate Totals for Party",
    "Democratic 1",
    "Libertarian Party 1",
    "Republican 1",
    "Total Candidates 3",
    SENATE_TITLE,
    *FOOTER,
]


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def _swap(lines: list[str], old: str, new: str) -> list[str]:
    assert lines.count(old) == 1
    return [new if line == old else line for line in lines]


def _without(lines: list[str], *dropped: str) -> list[str]:
    assert all(lines.count(line) == 1 for line in dropped)
    return [line for line in lines if line not in dropped]


def test_house_districts_add_up_from_county_rows_across_a_page_break() -> None:
    races = _by_race(nj.new_jersey_lines(HOUSE, source="house.pdf"))
    assert set(races) == {("us_house", 1), ("us_house", 2)}
    first, second = races[("us_house", 1)], races[("us_house", 2)]
    assert _votes(first) == (150, 170, 10)
    assert first["winner_party"] == "REPUBLICAN"
    assert _votes(second) == (3000, 900, 100)  # the slogan-only candidate counts as other
    assert second["winner_party"] == "DEMOCRAT"
    assert {r["state_po"] for r in races.values()} == {"NJ"}


def test_the_senate_list_is_one_statewide_contest() -> None:
    (senate,) = nj.new_jersey_lines(SENATE, source="senate.pdf")
    assert (senate["office"], senate["district_num"]) == ("us_senate", None)
    assert _votes(senate) == (1000, 800, 50)
    assert senate["winner_party"] == "DEMOCRAT"


def test_contests_keep_each_candidates_party_votes_and_heading() -> None:
    office, contests = nj._contests(HOUSE, source="house.pdf")
    assert office == "us_house" and list(contests) == [1, 2]
    assert [contest["total"] for contest in contests.values()] == [330, 4000]
    assert [(c["party"], c["votes"]) for c in contests[2]["candidates"]] == [
        ("Democratic", 3000),
        ("Republican", 900),
        (SLOGAN, 100),
    ]
    # The heading is the name-and-address lines and, last, the party line.
    assert contests[2]["candidates"][0]["heading"] == _heading("DEE TWO", "Democratic", wrapped=True)
    office, contests = nj._contests(SENATE, source="senate.pdf")
    assert office == "us_senate" and list(contests) == [None]
    assert contests[None]["total"] is None and len(contests[None]["candidates"]) == 3


def test_a_repeated_heading_before_the_district_total_is_allowed() -> None:
    # The page breaks after the last candidate's total: the next page prints that
    # candidate's heading again and then only the district total.
    repeated = [*FOOTER, "Page 2 of 3", HOUSE_TITLE, COLUMNS, FIRST, *_heading("MIN ORR", "Green Party")]
    at = HOUSE.index("330Total")
    races = _by_race(nj.new_jersey_lines([*HOUSE[:at], *repeated, *HOUSE[at:]]))
    assert _votes(races[("us_house", 1)]) == (150, 170, 10)


def test_without_addresses_replaces_every_name_and_address_line_and_parses_the_same() -> None:
    for lines in (HOUSE, SENATE):
        kept = nj.without_addresses(lines, source="list.pdf")
        assert len(kept) == len(lines)
        assert not any("placeholder" in line for line in kept)
        assert sum("placeholder" in line for line in lines) == kept.count(nj.REMOVED)
        # Party lines, county rows, totals and page furniture are untouched.
        assert [k for k, line in zip(kept, lines, strict=True) if "placeholder" not in line] == [
            line for line in lines if "placeholder" not in line
        ]
        assert nj.new_jersey_lines(kept) == nj.new_jersey_lines(lines)
        assert nj.without_addresses(kept) == kept  # nothing left to remove
    assert nj.REMOVED == "(candidate name and address line removed)"
    assert nj.without_addresses(HOUSE).count(nj.REMOVED) == 2 * 6 + 1 + 2  # one wrap, one repeated heading


def test_the_address_free_text_is_read_through_the_registered_parser(tmp_path: Path) -> None:
    paths = []
    for name, lines in (("house.no-addresses.txt", HOUSE), ("senate.no-addresses.txt", SENATE)):
        text = ["# Text layer of a results list, name-and-address lines replaced by a marker."]
        text += nj.without_addresses(lines, source=name)
        paths.append(tmp_path / name)
        paths[-1].write_text("\n".join(text) + "\n", encoding="utf-8")
        assert "placeholder" not in paths[-1].read_text(encoding="utf-8")
    out = se.extract("NJ", paths)
    assert list(out["office"]) == ["us_house", "us_house", "us_senate"]
    assert list(out["district_num"].astype("Int64").fillna(-1)) == [1, 2, -1]
    assert list(out["dem_votes"]) == [150, 3000, 1000]
    assert list(out["rep_votes"]) == [170, 900, 800]
    assert list(out["other_votes"]) == [10, 100, 50]
    assert list(out["winner_party"]) == ["REPUBLICAN", "DEMOCRAT", "DEMOCRAT"]


def test_county_rows_that_do_not_add_up_to_the_candidate_total_are_refused() -> None:
    with pytest.raises(
        ValueError, match="us_house 1: county rows add up to 150, printed candidate total 160"
    ):
        nj.new_jersey_lines(_swap(HOUSE, "Total 150", "Total 160"), source="house.pdf")
    with pytest.raises(ValueError, match="county rows add up to 140, printed candidate total 150"):
        nj.new_jersey_lines(_swap(HOUSE, "ATLANTIC DEMOCRATIC 100", "ATLANTIC DEMOCRATIC 90"))


def test_a_candidate_without_county_rows_is_refused() -> None:
    lines = _without(SENATE, "ATLANTIC LIBERTARIAN PARTY 20", "BERGEN LIBERTARIAN PARTY 30")
    with pytest.raises(ValueError, match="us_senate: county rows add up to 0, printed candidate total 50"):
        nj.new_jersey_lines(lines, source="senate.pdf")


def test_text_among_the_county_rows_is_refused() -> None:
    lines = _swap(HOUSE, "CAPE MAY REPUBLICAN 80", "something else")
    with pytest.raises(ValueError, match="us_house 1: unexpected text among the county rows"):
        nj.new_jersey_lines(lines, source="house.pdf")


def test_candidates_that_do_not_add_up_to_the_district_total_are_refused() -> None:
    with pytest.raises(ValueError, match="us_house 1: candidates add up to 330, printed total 340"):
        nj.new_jersey_lines(_swap(HOUSE, "330Total", "340Total"), source="house.pdf")


def test_a_district_without_its_printed_total_is_refused() -> None:
    with pytest.raises(ValueError, match="us_house 1: candidates add up to 330, printed total None"):
        nj.new_jersey_lines(_without(HOUSE, "330Total"), source="house.pdf")


def test_text_between_the_last_candidate_and_the_district_total_is_refused() -> None:
    at = HOUSE.index("330Total")
    with pytest.raises(ValueError, match="text between the last candidate and the district total"):
        nj.new_jersey_lines([*HOUSE[:at], "something else", *HOUSE[at:]])


def test_a_district_that_appears_again_after_its_total_is_refused() -> None:
    again = [FIRST, *_block("DEE EM", "Democratic", "DEMOCRATIC", {"ATLANTIC": 1, "CAPE MAY": 1}), "2Total"]
    at = HOUSE.index("Candidate Totals for Party")
    with pytest.raises(ValueError, match="district 1 appears again after its total"):
        nj.new_jersey_lines([*HOUSE[:at], *again, *HOUSE[at:]], source="house.pdf")


def test_an_unknown_district_ordinal_is_refused() -> None:
    lines = _swap(HOUSE, FIRST, "Sixteenth Congressional District: ATLANTIC (part) - CAPE MAY Counties")
    with pytest.raises(ValueError, match="unknown district 'Sixteenth Congressional District"):
        nj.new_jersey_lines(lines)


def test_the_number_of_candidates_must_match_the_printed_count() -> None:
    with pytest.raises(ValueError, match="house.pdf: read 6 candidates, the list says 7"):
        nj.new_jersey_lines(_swap(HOUSE, "Total Candidates 6", "Total Candidates 7"), source="house.pdf")
    with pytest.raises(ValueError, match="read 6 candidates, the list says None"):
        nj.new_jersey_lines(_without(HOUSE, "Total Candidates 6"))
    # The Senate list prints no contest total, so the count is what catches a lost block.
    lost = _block("LIB BEE", "Libertarian Party", "LIBERTARIAN PARTY", {"ATLANTIC": 20, "BERGEN": 30})
    with pytest.raises(ValueError, match="read 2 candidates, the list says 3"):
        nj.new_jersey_lines(_without(SENATE, *lost))


def test_a_list_without_candidates_is_refused() -> None:
    empty = ["Page 1 of 1", SENATE_TITLE, COLUMNS, *FOOTER, "Total Candidates 0"]
    with pytest.raises(ValueError, match="us_senate: no candidates"):
        nj.new_jersey_lines(empty, source="senate.pdf")


def test_house_and_senate_lists_in_one_file_are_refused() -> None:
    with pytest.raises(ValueError, match="both House and Senate lists in one file"):
        nj.new_jersey_lines([*HOUSE, *SENATE])


def test_text_that_is_not_a_results_list_is_refused() -> None:
    with pytest.raises(ValueError, match="notes.txt: not a New Jersey 'Candidates for ...' results list"):
        nj.new_jersey_lines(["Some other document", "Total 5"], source="notes.txt")


def test_a_line_between_the_party_line_and_the_county_rows_is_caught_by_the_party_table() -> None:
    # The party is the line directly above the first county row. With one more line there,
    # every tally would be counted under that line instead of the party.
    at = SENATE.index("Democratic") + 1
    lines = [*SENATE[:at], "placeholder for one more line", *SENATE[at:]]
    with pytest.raises(
        ValueError, match="candidates per party differ from 'Candidate Totals for Party'"
    ) as e:
        nj.new_jersey_lines(lines, source="senate.pdf")
    assert "{'Democratic': (0, 1)}; 1 under a line the table does not list" in str(e.value)
    assert "placeholder" not in str(e.value)  # the unlisted line may be an address line: not quoted


def test_the_party_table_must_match_the_candidates_read_per_party() -> None:
    lines = _swap(_swap(HOUSE, "Democratic 2", "Democratic 3"), "Republican 2", "Republican 1")
    with pytest.raises(ValueError, match=r"\{'Democratic': \(2, 3\), 'Republican': \(2, 1\)\}; 0 under"):
        nj.new_jersey_lines(lines, source="house.pdf")
    # A party the table lists and no candidate carries.
    at = HOUSE.index("Total Candidates 6")
    with pytest.raises(ValueError, match=r"\{'Libertarian Party': \(0, 1\)\}"):
        nj.new_jersey_lines([*HOUSE[:at], "Libertarian Party 1", *HOUSE[at:]])


def test_a_list_without_the_party_table_is_refused() -> None:
    lines = _without(
        SENATE, "Candidate Totals for Party", "Democratic 1", "Libertarian Party 1", "Republican 1"
    )
    with pytest.raises(ValueError, match="3 under a line the table does not list"):
        nj.new_jersey_lines(lines, source="senate.pdf")


def test_an_unreadable_or_repeated_party_table_is_refused() -> None:
    with pytest.raises(ValueError, match="unreadable line in 'Candidate Totals for Party'"):
        nj.new_jersey_lines(_swap(HOUSE, "Green Party 1", "Green Party"))
    with pytest.raises(ValueError, match="unreadable line in 'Candidate Totals for Party'"):
        nj.new_jersey_lines(_swap(HOUSE, "Green Party 1", "Democratic 2"))  # a party listed twice
    at = HOUSE.index("Total Candidates 6") + 1
    again = ["Candidate Totals for Party", "Democratic 2"]
    with pytest.raises(ValueError, match="house.pdf: 'Candidate Totals for Party' appears twice"):
        nj.new_jersey_lines([*HOUSE[:at], *again, *HOUSE[at:]], source="house.pdf")


def test_a_second_list_under_another_heading_is_refused() -> None:
    # Its candidates would otherwise be added to the regular contest.
    second = [
        "Candidates for US Senate - Unexpired Term",
        COLUMNS,
        *_block("SEN TOO", "Democratic", "DEMOCRATIC", {"ATLANTIC": 5, "BERGEN": 5}),
    ]
    at = SENATE.index("Candidate Totals for Party")
    with pytest.raises(
        ValueError, match="senate.pdf: unknown list heading 'Candidates for US Senate - Unexpired Term'"
    ):
        nj.new_jersey_lines([*SENATE[:at], *second, *SENATE[at:]], source="senate.pdf")
    with pytest.raises(ValueError, match="unknown list heading 'Candidates for General Assembly'"):
        nj.new_jersey_lines(["Page 1 of 1", "Candidates for General Assembly", COLUMNS])


def test_a_second_major_party_candidate_in_one_contest_is_refused() -> None:
    # A second list printed without a "Candidates for" heading of its own, with the party
    # table and the candidate count raised to match: only the one-nominee rule catches it.
    second = _block("SEN TOO", "Democratic", "DEMOCRATIC", {"ATLANTIC": 5, "BERGEN": 5})
    at = SENATE.index("Candidate Totals for Party")
    lines = [*SENATE[:at], "US Senate - Unexpired Term", *second, *SENATE[at:]]
    lines = _swap(_swap(lines, "Democratic 1", "Democratic 2"), "Total Candidates 3", "Total Candidates 4")
    with pytest.raises(ValueError, match="more than one candidate on a major-party line"):
        nj.new_jersey_lines(lines, source="senate.pdf")


def test_a_district_heading_cut_off_at_the_end_of_the_file_is_refused() -> None:
    lines = [*HOUSE[: HOUSE.index(SECOND[0]) + 1]]  # the heading wraps and the file ends there
    with pytest.raises(ValueError, match="house.pdf: the Second district heading is cut off"):
        nj.new_jersey_lines(lines, source="house.pdf")


def _write(tmp_path: Path, name: str, lines: list[str]) -> Path:
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_printed_facts_are_the_election_year_and_the_status_word(tmp_path: Path) -> None:
    house, senate = _write(tmp_path, "house.txt", HOUSE), _write(tmp_path, "senate.txt", SENATE)
    assert se.printed_facts("NJ", [house]) == {"election_years": {2026}, "label": "official"}
    assert se.printed_facts("NJ", [house, senate]) == {"election_years": {2026}, "label": "official"}
    # The footer as some pages glue it: the print date is never taken for the election date.
    glued = [line for line in SENATE if line not in FOOTER]
    glued += ["For GENERAL ELECTION 11/05/2024 Election, * denotes incumbent", "12/05/2026 Official List"]
    earlier = _write(tmp_path, "earlier.txt", glued)
    assert se.printed_facts("NJ", [earlier]) == {"election_years": {2024}, "label": "official"}
    assert se.printed_facts("NJ", [house, earlier])["election_years"] == {2024, 2026}


def test_printed_facts_leave_out_what_a_list_does_not_print(tmp_path: Path) -> None:
    no_election_line = _write(tmp_path, "a.txt", [line for line in SENATE if line != FOOTER[1]])
    assert se.printed_facts("NJ", [no_election_line]) == {"label": "official"}
    neither = _write(tmp_path, "b.txt", [line for line in SENATE if line not in FOOTER])
    assert se.printed_facts("NJ", [neither]) == {}
    unofficial = _write(
        tmp_path, "c.txt", ["Unofficial List" if line == FOOTER[0] else line for line in SENATE]
    )
    assert se.printed_facts("NJ", [unofficial])["label"] == "unofficial"
    assert "label" not in se.printed_facts("NJ", [unofficial, no_election_line])  # two status words
    other = _write(tmp_path, "notes.txt", ["Some other document", "Official List"])
    with pytest.raises(ValueError, match="notes.txt: not a New Jersey 'Candidates for ...' results list"):
        se.printed_facts("NJ", [other])

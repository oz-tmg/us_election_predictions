"""Connecticut statewide data files: ballot lines added per candidate, shares as the check (synthetic)."""

import copy
import json
from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ct

SENATE, HOUSE_1, HOUSE_5 = "20", "31", "35"
LOOKUP = {
    "election": {"NM": "State Election"},
    "officeList": [
        {"10": {"ID": "10", "NM": "Presidential Electors for", "OT": "SW", "D": "0"}},
        {SENATE: {"ID": SENATE, "NM": "United States Senator", "OT": "SW", "D": "0"}},
        {HOUSE_1: {"ID": HOUSE_1, "NM": "Representative in Congress 1", "OT": "C", "D": "1"}},
        {HOUSE_5: {"ID": HOUSE_5, "NM": "Representative  in Congress 5", "OT": "C", "D": "5"}},
        {"40": {"ID": "40", "NM": "State Senator 1", "OT": "S", "D": "1"}},
        {"41": {"ID": "41", "NM": "Representative in Congress 1 To Fill Vacancy", "OT": "C", "D": "1"}},
    ],
    "partyIds": {
        "1": {"CD": "D", "NM": "Democratic Party"},
        "3": {"CD": "IND", "NM": "Independent Party"},
        "6": {"CD": "R", "NM": "Republican Party"},
        "7": {"CD": "G", "NM": "Green Party"},
        "12": {"CD": "WF", "NM": "Working Families Party"},
        "26": {"CD": "WI", "NM": "Write In"},
    },
    "candidateIds": {
        "100": {"NM": "Sen Dee", "P": "1"},
        "101": {"NM": "Sen Arr", "P": "6"},
        "102": {"NM": "Sen  Dee", "P": "12"},  # the same person on a second line, with its own id
        "103": {"NM": "Min Orr", "P": "7"},
        "104": {"NM": "Wright Inn", "P": "26"},
        "110": {"NM": "Dee Em", "P": "1"},
        "111": {"NM": "Arr Ee", "P": "6"},
        "112": {"NM": "Dee Em", "P": "12"},
        "150": {"NM": "Arr Fyve", "P": "6"},
        "151": {"NM": "Arr Fyve", "P": "3"},
        "152": {"NM": "Dee Fyve", "P": "1"},
        "153": {"NM": "Ind Ee", "P": "12"},
        "154": {"NM": "Ind Ee", "P": "7"},
        "155": {"NM": "Wright Inn", "P": "26"},
        "190": {"NM": "Some One", "P": "1"},
    },
}
VOTES = {
    "10": [{"190": {"V": "9", "TO": "100.00%"}}],
    SENATE: [
        {"100": {"V": "5000", "TO": "50.00%"}},
        {"101": {"V": "4000", "TO": "40.00%"}},
        {"102": {"V": "500", "TO": "5.00%"}},
        {"103": {"V": "490", "TO": "4.90%"}},
        {"104": {"V": "10", "TO": "0.10%"}},
    ],
    HOUSE_1: [
        {"110": {"V": "450", "TO": "45.00%"}},
        {"111": {"V": "480", "TO": "48.00%"}},  # the largest single line
        {"112": {"V": "70", "TO": "7.00%"}},
    ],
    HOUSE_5: [
        {"150": {"V": "1,500", "TO": "50.00%"}},
        {"151": {"V": "150", "TO": "5.00%"}},
        {"152": {"V": "1,020", "TO": "34.00%"}},
        {"153": {"V": "200", "TO": "6.67%"}},
        {"154": {"V": "100", "TO": "3.33%"}},
        {"155": {"V": "30", "TO": "1.00%"}},
    ],
    "40": [{"190": {"V": "5", "TO": "100.00%"}}],
    "41": [{"110": {"V": "3", "TO": "100.00%"}}],
}


def _by_race(rows: list[dict]) -> dict:
    return {(r["office"], r["district_num"]): r for r in rows}


def _votes(row: dict) -> tuple[int, int, int]:
    return row["dem_votes"], row["rep_votes"], row["other_votes"]


def _files(folder: Path, lookup: dict = LOOKUP, votes: dict = VOTES) -> list[Path]:
    paths = [folder / "Lookupdata.json", folder / "stateVotes_Electiondata.json"]
    paths[0].write_bytes(b"\xef\xbb\xbf" + json.dumps(lookup).encode())  # the site serves a byte-order mark
    paths[1].write_text(json.dumps(votes), encoding="utf-8")
    return paths


def test_ballot_lines_are_added_per_candidate_for_each_federal_office() -> None:
    races = _by_race(ct.connecticut_rows(LOOKUP, VOTES, source="files"))
    # Not the electors, the state senator or the vacancy election.
    assert set(races) == {("us_senate", None), ("us_house", 1), ("us_house", 5)}
    senate, first, fifth = races[("us_senate", None)], races[("us_house", 1)], races[("us_house", 5)]
    assert _votes(senate) == (5500, 4000, 500)  # Green 490 + write-in 10
    assert senate["winner_party"] == "DEMOCRAT"
    assert _votes(first) == (520, 480, 0)
    assert first["winner_party"] == "DEMOCRAT"  # the cross-endorsed candidate leads only with both lines
    assert _votes(fifth) == (1020, 1650, 330)  # a candidate on two minor lines 300 + write-in 30
    assert fifth["winner_party"] == "REPUBLICAN"
    assert {r["state_po"] for r in races.values()} == {"CT"}


def test_the_two_files_are_read_through_the_registered_parser_in_any_order(tmp_path: Path) -> None:
    paths = _files(tmp_path)
    for order in (paths, paths[::-1]):
        out = se.extract("CT", order)
        assert list(out["office"]) == ["us_house", "us_house", "us_senate"]
        assert list(out["district_num"].astype("Int64").fillna(-1)) == [1, 5, -1]
        assert list(out["dem_votes"]) == [520, 1020, 5500]
        assert list(out["rep_votes"]) == [480, 1650, 4000]
        assert list(out["other_votes"]) == [0, 330, 500]
        assert list(out["winner_party"]) == ["DEMOCRAT", "REPUBLICAN", "DEMOCRAT"]


def test_candidate_addresses_in_the_lookup_file_are_never_read() -> None:
    class Recording(dict):
        read: set = set()

        def __getitem__(self, key: str) -> object:
            Recording.read.add(key)
            return super().__getitem__(key)

        def get(self, key: str, default: object = None) -> object:
            Recording.read.add(key)
            return super().get(key, default)

    lookup = copy.deepcopy(LOOKUP)
    lookup["candidateIds"] = {
        cid: Recording({**who, "AD": "(placeholder for the address field)"})
        for cid, who in lookup["candidateIds"].items()
    }
    assert len(ct.connecticut_rows(lookup, VOTES)) == 3
    assert Recording.read == {"NM", "P"}


def test_both_files_are_needed(tmp_path: Path) -> None:
    lookup, votes = _files(tmp_path)
    for alone in (lookup, votes):
        with pytest.raises(ValueError, match="needs both Lookupdata.json and stateVotes_Electiondata.json"):
            se.extract("CT", [alone])


def test_a_file_that_is_neither_is_refused(tmp_path: Path) -> None:
    for name, content in (
        ("towns.json", {"townIds": {"1": "Alpha"}}),
        ("list.json", [1, 2]),
        ("empty.json", {}),
    ):
        other = tmp_path / name
        other.write_text(json.dumps(content))
        with pytest.raises(
            ValueError, match=f"{name} is neither the lookup file nor the statewide votes file"
        ):
            se.extract("CT", [*_files(tmp_path), other])


def test_a_federal_office_without_votes_rows_is_refused() -> None:
    for votes in ({k: v for k, v in VOTES.items() if k != HOUSE_5}, {**VOTES, HOUSE_5: []}):
        with pytest.raises(ValueError, match="files Representative in Congress 5: no votes rows"):
            ct.connecticut_rows(LOOKUP, votes, source="files")


def test_a_candidate_id_missing_from_the_lookup_file_is_refused() -> None:
    votes = {**VOTES, HOUSE_1: [*VOTES[HOUSE_1][:2], {"999": {"V": "70", "TO": "7.00%"}}]}
    with pytest.raises(
        ValueError, match="Representative in Congress 1: candidate id 999 is not in the lookup"
    ):
        ct.connecticut_rows(LOOKUP, votes)


@pytest.mark.parametrize(
    "line",
    [
        {"V": "480", "TO": "47.00%"},  # not this line's share
        {"V": "490", "TO": "48.00%"},  # a changed count moves every share
        {"V": "480", "TO": "48.00"},
        {"V": "480"},
    ],
)
def test_a_printed_share_that_is_not_the_lines_share_is_refused(line: dict) -> None:
    votes = {**VOTES, HOUSE_1: [VOTES[HOUSE_1][0], {"111": line}, VOTES[HOUSE_1][2]]}
    with pytest.raises(ValueError, match="printed share .* does not match the lines added up"):
        ct.connecticut_rows(LOOKUP, votes)


def test_a_candidate_on_both_major_party_lines_is_refused() -> None:
    lookup = copy.deepcopy(LOOKUP)
    lookup["candidateIds"]["112"]["P"] = "6"
    with pytest.raises(
        ValueError, match="Representative in Congress 1: a candidate is on both major-party lines"
    ):
        ct.connecticut_rows(lookup, VOTES)


def test_a_lookup_file_without_a_federal_office_is_refused() -> None:
    lookup = {**LOOKUP, "officeList": [LOOKUP["officeList"][0], *LOOKUP["officeList"][4:]]}
    with pytest.raises(ValueError, match="files: no U.S. House or Senate office in the lookup file"):
        ct.connecticut_rows(lookup, VOTES, source="files")


def test_an_office_listed_twice_is_refused_by_the_extraction_schema(tmp_path: Path) -> None:
    lookup = copy.deepcopy(LOOKUP)
    lookup["officeList"].append({"36": {"ID": "36", "NM": "Representative in Congress 5"}})
    votes = {**VOTES, "36": VOTES[HOUSE_5]}
    assert len(ct.connecticut_rows(lookup, votes)) == 4
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("CT", _files(tmp_path, lookup, votes))


def test_a_party_id_missing_from_the_party_list_is_refused() -> None:
    # Counted as other votes, the unlisted party's candidate would lose the major-party line.
    lookup = copy.deepcopy(LOOKUP)
    del lookup["partyIds"]["6"]
    with pytest.raises(
        ValueError, match="files United States Senator: party id 6 of candidate id 101 is not in partyIds"
    ):
        ct.connecticut_rows(lookup, VOTES, source="files")
    lookup = copy.deepcopy(LOOKUP)
    del lookup["candidateIds"]["111"]["P"]
    with pytest.raises(ValueError, match="Representative in Congress 1: party id None of candidate id 111"):
        ct.connecticut_rows(lookup, VOTES)


@pytest.mark.parametrize("party", [{"CD": "", "NM": "Republican Party"}, {"CD": "  "}, {"CD": None}, {}])
def test_a_blank_party_code_is_refused(party: dict) -> None:
    lookup = copy.deepcopy(LOOKUP)
    lookup["partyIds"]["6"] = party
    with pytest.raises(ValueError, match="United States Senator: party id 6 has no party code"):
        ct.connecticut_rows(lookup, VOTES)


@pytest.mark.parametrize(("party_id", "code"), [("1", "DEM"), ("6", "REP"), ("6", "Republican"), ("1", "d")])
def test_a_major_party_spelled_another_way_is_refused(party_id: str, code: str) -> None:
    lookup = copy.deepcopy(LOOKUP)
    lookup["partyIds"][party_id]["CD"] = code
    with pytest.raises(ValueError, match=f"major party spelled '{code}', expected D or R"):
        ct.connecticut_rows(lookup, VOTES)


def test_a_federal_office_with_neither_major_party_line_is_refused() -> None:
    lookup = copy.deepcopy(LOOKUP)
    lookup["candidateIds"]["110"]["P"] = "7"
    lookup["candidateIds"]["111"]["P"] = "3"
    with pytest.raises(
        ValueError, match="files Representative in Congress 1: neither a D nor an R line among the candidates"
    ):
        ct.connecticut_rows(lookup, VOTES, source="files")
    # One major-party line is enough: an office can be contested by one major party only.
    lookup["candidateIds"]["111"]["P"] = "6"
    first = _by_race(ct.connecticut_rows(lookup, VOTES))[("us_house", 1)]
    assert _votes(first) == (0, 480, 520)


@pytest.mark.parametrize(
    ("election", "facts"),
    [
        (
            {"NM": "11/03/2026 -- November 2026 State Election", "DT": "11/03/2026"},
            {"election_years": {2026}},
        ),
        ({"NM": "State Election", "DT": "11/05/2024"}, {"election_years": {2024}}),
        ({"NM": "11/5/2024 -- Presidential Election 2024"}, {"election_years": {2024}}),
        # Two dates that disagree are both reported; neither is picked.
        ({"NM": "11/05/2024 -- State Election", "DT": "11/03/2026"}, {"election_years": {2024, 2026}}),
        ({"NM": "November 2026 State Election"}, {}),  # a year outside a date is not read
        ({"NM": "State Election", "DT": ""}, {}),
        (None, {}),
    ],
)
def test_the_printed_election_year_is_read_from_the_lookup_file(
    tmp_path: Path, election: dict | None, facts: dict
) -> None:
    lookup = {k: v for k, v in LOOKUP.items() if k != "election"}
    if election is not None:
        lookup["election"] = election
    paths = _files(tmp_path, lookup)
    assert se.printed_facts("CT", paths) == facts
    assert se.printed_facts("CT", paths[::-1]) == facts
    assert "label" not in se.printed_facts("CT", paths)  # the files print no status word


def test_printed_facts_without_the_lookup_file_are_empty_and_another_file_is_refused(tmp_path: Path) -> None:
    lookup, votes = _files(tmp_path, {**LOOKUP, "election": {"DT": "11/03/2026"}})
    assert se.printed_facts("CT", [votes]) == {}
    assert se.printed_facts("CT", [lookup]) == {"election_years": {2026}}
    other = tmp_path / "towns.json"
    other.write_text(json.dumps({"townIds": {"1": "Alpha"}}))
    with pytest.raises(
        ValueError, match="towns.json is neither the lookup file nor the statewide votes file"
    ):
        se.printed_facts("CT", [lookup, other])

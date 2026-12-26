"""Cross-endorsement lines the history source files under the party's name.

All votes and names here are invented.
"""

from __future__ import annotations

import pandas as pd
import pytest

from election_prediction.data import medsl, vote_corrections
from election_prediction.features.race_table import build_race_table


def _line(candidate, party, votes, *, year="2022", state="CT", district="1", writein="FALSE", total="1000"):
    return {
        "year": year,
        "state_po": state,
        "state": {"CT": "CONNECTICUT", "NY": "NEW YORK"}[state],
        "office": "US HOUSE",
        "district": district,
        "stage": "GEN",
        "special": "FALSE",
        "runoff": "FALSE",
        "candidate": candidate,
        "party": party,
        "writein": writein,
        "mode": "TOTAL",
        "candidatevotes": str(votes),
        "totalvotes": total,
        "source_id": "synthetic",
        "snapshot_date": "2026-01-01",
    }


def _contest(*extra):
    return pd.DataFrame(
        [_line("ANN ABLE", "DEMOCRAT", 500), _line("BOB BAKER", "REPUBLICAN", 400), *extra],
    )


def _corrections(tmp_path, **overrides):
    entry = {
        "year": 2022,
        "state_po": "CT",
        "office": "us_house",
        "district": 1,
        "source_candidate": "WORKING FAMILIES",
        "source_party": "",
        "source_votes": 100,
        "treatment": medsl.SECOND_LINE,
        "candidate": "ANN ABLE",
        "party": "WORKING FAMILIES",
        "votes": 100,
        "evidence_url": "https://example.gov/statement.pdf",
        "evidence_page": "page 1",
        "evidence_sha256": "0" * 64,
        "second_evidence_url": "",
        "second_evidence_page": "",
        "added_on": "2026-01-01",
    } | overrides
    path = tmp_path / "corrections.csv"
    path.write_text("# a comment line\n" + pd.DataFrame([entry]).to_csv(index=False))
    return medsl.load_party_line_corrections(path)


def _standardize(bronze, corrections):
    return medsl.standardize_silver_with_stats(bronze, "us_house", corrections=corrections)


def test_a_party_named_line_is_credited_to_the_candidate_it_belongs_to(tmp_path):
    bronze = _contest(_line("WORKING FAMILIES", None, 100))
    silver, stats = _standardize(bronze, _corrections(tmp_path))

    able = silver[silver["candidate"] == "ANN ABLE"].iloc[0]
    assert (able["candidatevotes"], able["party"], able["fusion_flag"]) == (600, "DEMOCRAT", True)
    assert "WORKING FAMILIES" not in set(silver["candidate"])
    assert stats["party_lines_corrected"] == 1
    assert stats["fusion_candidates_merged"] == 1

    race = build_race_table(silver).iloc[0]
    assert (race["dem_votes"], race["rep_votes"], race["other_votes"], race["total_votes"]) == (
        600,
        400,
        0,
        1000,
    )


def test_two_party_named_lines_in_one_contest_go_to_different_candidates(tmp_path):
    bronze = _contest(_line("WORKING FAMILIES", None, 60), _line("INDEPENDENT", None, 40))
    corrections = pd.concat(
        [
            _corrections(tmp_path, source_votes=60, votes=60),
            _corrections(
                tmp_path,
                source_candidate="INDEPENDENT",
                source_votes=40,
                candidate="BOB BAKER",
                party="INDEPENDENT",
                votes=40,
            ),
        ],
        ignore_index=True,
    )
    silver, _ = _standardize(bronze, corrections)
    assert silver.set_index("candidate")["candidatevotes"].to_dict() == {"ANN ABLE": 560, "BOB BAKER": 440}


@pytest.mark.parametrize(
    ("name", "party"),
    [
        ("WORKING FAMILIES", None),
        ("Working Families Party", None),
        ("CONSERVATIVE", "COMMON SENSE"),
        ("INDEPENDENT", "INDEPENDENT"),
        ("PARENTS FIRST", None),  # known only because another row uses it as its party
        ("ZEBRA", None),  # never used as a party label: a single word with no party beside it
    ],
)
def test_an_unreviewed_party_named_row_stops_the_build(name, party):
    bronze = _contest(
        _line(name, party, 100),
        _line("CAL COLE", "PARENTS FIRST", 5, state="NY", district="7"),
    )
    with pytest.raises(medsl.PartyLineError, match="named after a party") as err:
        medsl.standardize_silver(bronze, "us_house")
    assert "2022_us_house_ct_01_gen" in str(err.value)
    assert "party_line_corrections.csv" in str(err.value)


def test_people_tallies_and_write_ins_are_not_flagged():
    bronze = _contest(
        _line("SCATTERING", None, 3),
        _line("BLANK VOTE/SCATTERING", None, 3),
        _line("OTHER", None, 3),
        _line("DEE DODD", None, 3),  # a person the source gives no party
        _line("EVE EADS", "EVE EADS", 3),  # an independent filed under her own name
        _line("INDEPENDENT", None, 3, writein="TRUE"),
    )
    silver, stats = medsl.standardize_silver_with_stats(bronze, "us_house")
    assert len(silver) == 8
    assert stats["party_lines_corrected"] == 0


def test_a_reviewed_row_that_stands_alone_is_left_as_filed(tmp_path):
    bronze = _contest(_line("PRO-LIFE", "INDEPENDENT", 100), _line("CAL COLE", "PRO-LIFE", 5, state="NY"))
    with pytest.raises(medsl.PartyLineError, match="PRO-LIFE"):
        medsl.standardize_silver(bronze, "us_house")
    keep = _corrections(
        tmp_path,
        treatment=medsl.OWN_LINE,
        source_candidate="PRO-LIFE",
        source_party="INDEPENDENT",
        candidate="PRO-LIFE",
        party="INDEPENDENT",
    )
    silver, stats = _standardize(bronze, keep)
    assert silver.set_index("candidate").loc["PRO-LIFE", "candidatevotes"] == 100
    assert (stats["party_lines_corrected"], stats["party_named_rows_kept"]) == (0, 1)


@pytest.mark.parametrize(
    "overrides",
    [
        {"district": 2},
        {"year": 2024},
        {"state_po": "NY"},
        {"source_candidate": "INDEPENDENCE"},
        {"source_party": "GREEN"},
        {"source_votes": 101},
    ],
)
def test_a_correction_that_matches_no_source_row_is_an_error(tmp_path, overrides):
    bronze = _contest(_line("WORKING FAMILIES", None, 100))
    with pytest.raises(medsl.PartyLineError, match="matches 0 source rows"):
        _standardize(bronze, _corrections(tmp_path, **overrides))


def test_a_correction_that_matches_two_source_rows_is_an_error(tmp_path):
    line = _line("WORKING FAMILIES", None, 100)
    bronze = _contest(line, line | {"special": "TRUE"})
    with pytest.raises(medsl.PartyLineError, match="matches 2 source rows"):
        _standardize(bronze, _corrections(tmp_path))


def test_two_entries_for_one_source_row_are_an_error(tmp_path):
    first = _corrections(tmp_path)
    second = _corrections(tmp_path, source_candidate="Working Families Party", candidate="BOB BAKER")
    with pytest.raises(medsl.PartyLineError, match="another entry already describes"):
        _standardize(
            _contest(_line("WORKING FAMILIES", None, 100)), pd.concat([first, second], ignore_index=True)
        )


def test_a_correction_must_name_a_candidate_of_that_contest(tmp_path):
    bronze = _contest(_line("WORKING FAMILIES", None, 100), _line("CAL COLE", "DEMOCRAT", 5, district="2"))
    with pytest.raises(medsl.PartyLineError, match="'CAL COLE' is not a candidate"):
        _standardize(bronze, _corrections(tmp_path, candidate="CAL COLE"))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"evidence_url": ""}, "must be filled in"),
        ({"evidence_page": ""}, "must be filled in"),
        ({"evidence_url": "statement.pdf"}, "https address"),
        ({"treatment": "guess"}, "unknown treatment"),
        ({"district": ""}, "district"),
        ({"office": "us_senate"}, "district"),
    ],
)
def test_a_malformed_corrections_file_is_refused(tmp_path, overrides, message):
    with pytest.raises(medsl.PartyLineError, match=message):
        _corrections(tmp_path, **overrides)


def test_the_tracked_file_applies_to_the_published_file_and_to_nothing_else():
    tracked = medsl.load_party_line_corrections()
    bronze = _contest()
    assert medsl._corrections_for(bronze, "us_house").empty

    bronze["source_file"] = medsl.MEDSL_SOURCES["us_house"].filename
    entries = medsl._corrections_for(bronze, "us_house")
    assert len(entries) == int((tracked["office"] == "us_house").sum()) > 0
    # Every tracked entry has to be found, so a source without those rows is refused. The single
    # figures come first and have a test of their own.
    no_figures = vote_corrections.load_vote_corrections().iloc[:0]
    with pytest.raises(medsl.PartyLineError, match="matches 0 source rows"):
        medsl.standardize_silver_with_stats(bronze, "us_house", figure_corrections=no_figures)

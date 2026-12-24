"""Candidates whose party is wrong or missing in the history source.

All votes and names here are invented, except in the tests of the tracked table.
"""

from __future__ import annotations

import pandas as pd
import pytest

from election_prediction.data import medsl, party_labels
from election_prediction.data.party_labels import PartyLabelError
from election_prediction.features.race_table import build_race_table


def _line(candidate, party, votes, *, simplified=None, writein="FALSE", total="1000"):
    return {
        "year": "2022",
        "state_po": "IL",
        "office": "US SENATE",
        "stage": "GEN",
        "special": "FALSE",
        "candidate": candidate,
        "party_detailed": party,
        "party_simplified": simplified,
        "writein": writein,
        "mode": "TOTAL",
        "candidatevotes": str(votes),
        "totalvotes": total,
        "source_id": "synthetic",
        "snapshot_date": "2026-01-01",
    }


ENTRY = {
    "year": 2022,
    "state_po": "IL",
    "office": "us_senate",
    "district": "",
    "special": "false",
    "candidate": "ANN ABLE",
    "source_party": "DEMOCRATIC",
    "source_votes": 600,
    "treatment": "corrected",
    "party": "DEMOCRAT",
    "official_party": "Democrat",
    "official_votes": 600,
    "evidence_url": "https://example.gov/results.pdf",
    "evidence_page": "page 1",
    "evidence_sha256": "0" * 64,
    "second_evidence_url": "",
    "second_evidence_page": "",
    "second_evidence_sha256": "",
    "note": "",
    "added_on": "2026-01-01",
}


def _table(tmp_path, *entries):
    path = tmp_path / "labels.csv"
    path.write_text("# a comment line\n" + pd.DataFrame([ENTRY | e for e in entries]).to_csv(index=False))
    return party_labels.load_party_label_corrections(path)


def _silver(rows, corrections):
    return medsl.standardize_silver_with_stats(pd.DataFrame(rows), "us_senate", label_corrections=corrections)


NO_ENTRY = pd.DataFrame(columns=party_labels.COLUMNS)
# "DEMOCRATIC" is counted for others by the source, as in Illinois and Maryland in 2022.
RACE = [
    _line("ANN ABLE", "DEMOCRATIC", 600, simplified="OTHER"),
    _line("BOB BAKER", "REPUBLICAN", 400, simplified="REPUBLICAN"),
]


def test_a_corrected_candidate_counts_for_the_party(tmp_path):
    silver, stats = _silver(RACE, _table(tmp_path, {}))
    race = build_race_table(silver).iloc[0]
    assert race["two_party_dem_share"] == pytest.approx(0.6)
    assert (race["winner_party"], race["other_votes"]) == ("DEMOCRAT", 0)
    assert stats["party_labels_corrected"] == 1


@pytest.mark.parametrize(
    ("party", "votes"),
    [("DEMOCRATIC", 600), ("RE", 20), ("REPUBLICAN (NOT IDENTIFIED ON BALLOT)", 20), (None, 100)],
)
def test_a_label_nobody_looked_up_stops_the_build(party, votes):
    rows = [_line("ANN ABLE", party, votes, simplified="OTHER"), RACE[1]]
    with pytest.raises(PartyLabelError, match="ANN ABLE"):
        _silver(rows, NO_ENTRY)


@pytest.mark.parametrize(
    "row",
    [
        _line("CARL COLE", None, 40, simplified="OTHER"),
        _line("CARL COLE", "INDEPENDENT", 300, simplified="OTHER"),
        _line("CARL COLE", "NATIONAL DEMOCRATIC PARTY OF ALABAMA", 40, simplified="OTHER"),
        _line("CARL COLE", "REPUBLICAN", 2, simplified="OTHER", writein="TRUE"),
        _line("WRITEIN", None, 300, simplified="OTHER", writein="TRUE"),
        _line("BLANK", None, 300, simplified="OTHER"),
    ],
)
def test_independents_small_rows_and_unnamed_rows_need_no_entry(row):
    silver, _ = _silver([_line("ANN ABLE", "DEMOCRAT", 600), RACE[1], row], NO_ENTRY)
    assert len(silver) == 3


def test_a_reviewed_independent_stays_as_filed(tmp_path):
    rows = [_line("ANN ABLE", None, 600, simplified="OTHER"), RACE[1]]
    entry = {"source_party": "", "treatment": "as_filed", "party": "", "official_party": "By Petition"}
    silver, stats = _silver(rows, _table(tmp_path, entry))
    assert silver.set_index("candidate").loc["ANN ABLE", "party_simplified"] == "OTHER"
    assert stats["party_labels_corrected"] == 0


def test_a_judgement_counts_for_the_party_it_names(tmp_path):
    rows = [_line("ANN ABLE", None, 600, simplified="OTHER"), RACE[1]]
    entry = {"source_party": "", "treatment": "judgement", "official_party": "Write-in", "note": "a reason"}
    silver, stats = _silver(rows, _table(tmp_path, entry))
    assert build_race_table(silver).iloc[0]["two_party_dem_share"] == pytest.approx(0.6)
    assert stats["party_labels_corrected"] == 1


@pytest.mark.parametrize("change", [{"source_votes": 601, "official_votes": 601}, {"source_party": ""}])
def test_an_entry_that_no_longer_fits_the_source_stops_the_build(tmp_path, change):
    with pytest.raises(PartyLabelError, match="do not fit the source"):
        _silver(RACE, _table(tmp_path, change))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"evidence_sha256": ""}, "must be filled in"),
        ({"party": "GREEN"}, "large party"),
        ({"treatment": "as_filed"}, "large party"),
        ({"treatment": "guessed"}, "unknown treatment"),
        ({"treatment": "judgement"}, "gives the reason"),
        ({"treatment": "judgement", "party": "", "note": "a reason"}, "large party"),
        ({"official_votes": 599}, "a note must say why"),
        ({"evidence_url": "a file"}, "https"),
    ],
)
def test_an_incomplete_entry_is_refused(tmp_path, change, message):
    with pytest.raises(PartyLabelError, match=message):
        _table(tmp_path, change)


def test_the_same_candidate_cannot_be_listed_twice(tmp_path):
    with pytest.raises(PartyLabelError, match="twice"):
        _table(tmp_path, {}, {"source_votes": 5, "official_votes": 5})


def test_the_tracked_table_holds_the_known_races():
    table = party_labels.load_party_label_corrections()
    corrected = table[table["treatment"] == party_labels.CORRECTED]
    races = set(zip(corrected["year"], corrected["state_po"], corrected["office"], strict=True))
    assert races == {
        (1998, "IN", "us_house"),
        (2000, "GA", "us_senate"),
        (2002, "VA", "us_house"),
        (2008, "MS", "us_senate"),
        (2010, "AK", "us_senate"),
        (2020, "WY", "us_senate"),
        (2022, "AK", "us_senate"),
        (2022, "IL", "us_senate"),
        (2022, "MD", "us_senate"),
    }
    # Only Alaska's ranked choice table differs from the count the Clerk prints.
    differs = table[table["source_votes"] != table["official_votes"]]
    assert set(zip(differs["year"], differs["state_po"], strict=True)) == {(2022, "AK")}


def test_the_only_judgement_is_texas_22_in_2006():
    """The books print her as a write-in here and as a Republican in the special election of that day."""
    table = party_labels.load_party_label_corrections()
    row = table[table["treatment"] == "judgement"].squeeze()
    assert (row["year"], row["state_po"], row["district"]) == (2006, "TX", 22)
    assert (row["candidate"], row["party"]) == ("SHELLEY SEKULA GIBBS", "REPUBLICAN")


def test_every_document_of_the_tracked_table_has_its_checksum():
    table = party_labels.load_party_label_corrections()
    second = table[table["second_evidence_url"].ne("")]
    checksums = pd.concat([table["evidence_sha256"], second["second_evidence_sha256"]])
    assert checksums.str.fullmatch("[0-9a-f]{64}").all()


def test_the_tracked_table_applies_to_the_published_file_only():
    table = party_labels.load_party_label_corrections()
    bronze = pd.DataFrame(RACE)
    assert medsl._corrections_for(bronze, "us_senate", table).empty
    bronze["source_file"] = medsl.MEDSL_SOURCES["us_senate"].filename
    assert set(medsl._corrections_for(bronze, "us_senate", table)["office"]) == {"us_senate"}

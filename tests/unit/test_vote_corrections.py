"""Single figures of the history that an official document proves wrong.

All votes and names here are invented, except in the tests of the tracked table.
"""

from __future__ import annotations

import pandas as pd
import pytest

from election_prediction.data import medsl, party_labels, quarantine, vote_corrections
from election_prediction.data.vote_corrections import VoteCorrectionError
from election_prediction.features.incumbency import build_incumbency, open_seats_to_check
from election_prediction.features.race_table import build_race_table


def _line(candidate, party, votes, *, writein="FALSE", total="1700", district="2", state="ME", year="2022"):
    return {
        "year": year,
        "state_po": state,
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


# Two rounds mixed in one contest: the first two rows are of the last round, CARL COLE of the
# first, and the row of exhausted ballots holds the number of all ballots.
RACE = [
    _line("ANN ABLE", "DEMOCRAT", 440),
    _line("BOB BAKER", "REPUBLICAN", 360),
    _line("CARL COLE", "INDEPENDENT", 100),
    _line("EXHAUSTED BALLOT", None, 800),
]
ENTRY = {
    "year": 2022,
    "state_po": "ME",
    "office": "us_house",
    "district": 2,
    "special": "false",
    "candidate": "CARL COLE",
    "field": "votes",
    "source_value": 100,
    "value": 0,
    "evidence_url": "https://example.gov/results.pdf",
    "evidence_page": "page 1",
    "evidence_sha256": "0" * 64,
    "second_evidence_url": "",
    "second_evidence_page": "",
    "second_evidence_sha256": "",
    "note": "why",
    "added_on": "2026-01-01",
}
LAST_ROUND = [
    {},
    {"candidate": "EXHAUSTED BALLOT", "source_value": 800, "value": 20},
    {"candidate": "", "field": "total_votes", "source_value": 1700, "value": 820},
]


def _table(tmp_path, *entries):
    path = tmp_path / "votes.csv"
    path.write_text("# a comment line\n" + pd.DataFrame([ENTRY | e for e in entries]).to_csv(index=False))
    return vote_corrections.load_vote_corrections(path)


def _silver(rows, corrections):
    return medsl.standardize_silver_with_stats(pd.DataFrame(rows), "us_house", figure_corrections=corrections)


def test_the_corrected_contest_holds_one_round_only(tmp_path):
    silver, stats = _silver(RACE, _table(tmp_path, *LAST_ROUND))
    race = build_race_table(silver).iloc[0]
    assert (race["total_votes"], race["other_votes"], race["no_vote_ballots"]) == (800, 0, 20)
    assert race["winner_share"] == pytest.approx(0.55)
    assert race["two_party_dem_share"] == pytest.approx(0.55)
    assert race["n_candidates"] == 2
    assert stats["vote_figures_corrected"] == 3
    # The printed total is corrected in every row, so the contest passes the check of totals.
    assert set(silver["totalvotes"]) == {820}
    assert quarantine.find_reconciliation_failures(silver).empty


def test_the_mark_of_a_write_in_can_be_corrected(tmp_path):
    rows = [RACE[0], _line("BOB BAKER", "REPUBLICAN", 360, writein="TRUE")]
    entry = {"candidate": "BOB BAKER", "field": "write_in", "source_value": "true", "value": "false"}
    before, _ = _silver(rows, _table(tmp_path, entry).iloc[:0])
    after, _ = _silver(rows, _table(tmp_path, entry))
    assert build_race_table(before).iloc[0]["uncontested_flag"]
    assert not build_race_table(after).iloc[0]["uncontested_flag"]


@pytest.mark.parametrize(
    "entry",
    [
        {"source_value": 101},
        {"candidate": "DEE DUNN"},
        {"district": 1},
        {"special": "true"},
        {"year": 2020},
        {"candidate": "", "field": "total_votes", "source_value": 1600, "value": 820},
    ],
)
def test_an_entry_that_does_not_fit_the_source_stops_the_build(tmp_path, entry):
    with pytest.raises(VoteCorrectionError, match="do not fit the source"):
        _silver(RACE, _table(tmp_path, entry))


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"evidence_sha256": ""}, "must be filled in"),
        ({"note": ""}, "must be filled in"),
        ({"field": "party"}, "unknown field"),
        ({"candidate": ""}, "a total belongs to no candidate"),
        ({"field": "total_votes"}, "a total belongs to no candidate"),
        ({"value": 100}, "two different, valid values"),
        ({"value": "1,000"}, "two different, valid values"),
        ({"field": "write_in"}, "two different, valid values"),
        ({"special": "no"}, "true or false"),
        ({"district": ""}, "a district belongs"),
        ({"evidence_url": "http://example.gov"}, "https address"),
    ],
)
def test_an_incomplete_entry_is_refused(tmp_path, entry, message):
    with pytest.raises(VoteCorrectionError, match=message):
        _table(tmp_path, entry)


def test_a_figure_can_be_corrected_only_once(tmp_path):
    with pytest.raises(VoteCorrectionError, match="twice"):
        _table(tmp_path, {}, {"value": 1})


def test_a_hand_made_frame_is_not_measured_against_the_tracked_table():
    """The entries describe the published file; a fixture has no such rows."""
    silver, stats = _silver(RACE, None)
    assert stats["vote_figures_corrected"] == 0
    assert silver.set_index("candidate").loc["CARL COLE", "candidatevotes"] == 100


@pytest.fixture
def tracked():
    return vote_corrections.load_vote_corrections()


def test_maine_2_in_2022_holds_the_second_round(tracked):
    """Maine's report of November 16, 2022: 311,278 votes in round 2 and 322,778 ballots in all."""
    rows = [
        _line("BRUCE POLIQUIN", "REPUBLICAN", 146142, total="656104"),
        _line("JARED F GOLDEN", "DEMOCRAT", 165136, total="656104"),
        _line("TIFFANY BOND", "INDEPENDENT", 21655, total="656104"),
        _line("EXHAUSTED BALLOT", None, 322778, total="656104"),
        _line("WRITEIN", None, 393, total="656104", writein="TRUE"),
    ]
    silver, _ = _silver(rows, tracked[tracked["state_po"].eq("ME")])
    race = build_race_table(silver).iloc[0]
    assert (race["total_votes"], race["dem_votes"], race["rep_votes"]) == (311278, 165136, 146142)
    assert (race["no_vote_ballots"], race["other_votes"]) == (11500, 0)
    assert quarantine.find_reconciliation_failures(silver).empty


def _wyoming_senate(tracked):
    """The contests of 1978 and 1984 as the source has them, with the tracked corrections."""
    rows = [
        _line("RAYMOND B. WHITAKER", "DEMOCRAT", 82908, state="WY", year="1978", total="133364"),
        _line("ALAN KOOI SIMPSON", "REPUBLICAN", 50456, state="WY", year="1978", total="133364"),
        _line("AL SIMPSON", "REPUBLICAN", 146373, state="WY", year="1984", total="186898"),
        _line("VICTOR A. RYAN", "DEMOCRAT", 40525, state="WY", year="1984", total="186898"),
    ]
    rows = [row | {"office": "US SENATE", "district": "statewide"} for row in rows]
    silver, stats = medsl.standardize_silver_with_stats(
        pd.DataFrame(rows), "us_senate", figure_corrections=tracked[tracked["state_po"].eq("WY")]
    )
    return silver, stats


def test_wyoming_in_1978_was_won_by_the_republican(tracked):
    """Congressional Directory 1979, printed page 383: Democrat 50,456, Republican 82,908."""
    silver, stats = _wyoming_senate(tracked)
    assert stats["vote_figures_corrected"] == 2
    race = build_race_table(silver).set_index("cycle").loc[1978]
    assert (race["winner"], race["winner_party"]) == ("ALAN KOOI SIMPSON", "REPUBLICAN")
    assert (race["dem_votes"], race["rep_votes"], race["total_votes"]) == (50456, 82908, 133364)
    assert race["two_party_dem_share"] == pytest.approx(50456 / 133364)
    assert quarantine.find_reconciliation_failures(silver).empty


def test_the_senator_elected_in_1978_is_the_sitting_member_in_1984(tracked):
    """The names alone do not say it: he is ALAN KOOI in 1978 and AL in 1984."""
    silver, _ = _wyoming_senate(tracked)
    seats = build_incumbency(silver, "us_senate")
    seat = seats.set_index("cycle").loc[1984]
    assert (seat["incumbent_running"], seat["open_seat"], seat["incumbent_won"]) == (True, False, True)
    assert (seat["incumbent_party"], seat["incumbent_match"]) == ("REPUBLICAN", "looked_up")
    assert open_seats_to_check(silver, seats).empty


def test_california_36_in_1992_loses_the_votes_of_district_37(tracked):
    """FEC, Federal Elections 92, PDF page 60: 259,757 votes; the 97,159 belong to Walter Tucker."""
    case = {"state": "CA", "year": "1992", "district": "36", "total": "351397"}
    rows = [
        _line("JANE HARMAN", "DEMOCRAT", 125751, **case),
        _line("JOAN MILKE FLORES", "REPUBLICAN", 109684, **case),
        _line("MARC F DENNY", "LIBERTARIAN", 5504, **case),
        _line("OWEN STALEY", "PEACE AND FREEDOM", 13297, **case),
        _line("RICHARD H GREENE", "GREEN", 2, **case),
        _line("WRITEIN", None, 97159, writein="TRUE", **case),
    ]
    silver, _ = _silver(rows, tracked[tracked["state_po"].eq("CA")])
    votes = silver.set_index("candidate")["candidatevotes"]
    assert votes[["OWEN STALEY", "RICHARD H GREENE", "WRITEIN"]].tolist() == [5519, 13297, 2]
    assert int(votes.sum()) == 259757 and set(silver["totalvotes"]) == {259757}
    race = build_race_table(silver).iloc[0]
    assert (race["runner_up"], race["total_votes"]) == ("JOAN MILKE FLORES", 259757)


def test_the_republican_of_virginia_9_in_2002_was_on_the_ballot(tracked):
    """FEC, Federal Elections 2002, PDF page 127: "Katzen, Jay K. R 52,076"."""
    case = {"state": "VA", "year": "2002", "district": "9", "total": "152183"}
    rows = [
        _line("RICK BOUCHER", "DEMOCRAT", 100075, **case),
        _line("J KATZEN", None, 52076, writein="TRUE", **case),
        _line("WRITEIN", None, 32, writein="TRUE", **case),
    ]
    labels = party_labels.load_party_label_corrections()
    silver, _ = medsl.standardize_silver_with_stats(
        pd.DataFrame(rows),
        "us_house",
        figure_corrections=tracked[tracked["state_po"].eq("VA") & tracked["year"].eq(2002)],
        label_corrections=labels[labels["state_po"].eq("VA")],
    )
    assert not silver["uncontested_flag"].any()
    assert build_race_table(silver).iloc[0]["two_party_dem_share"] == pytest.approx(100075 / 152151)
    assert silver.set_index("candidate")["writein"].to_dict() == {
        "RICK BOUCHER": False,
        "J KATZEN": False,
        "WRITEIN": True,
    }


def test_virginia_in_2024_has_the_votes_of_the_governors_certificate(tracked):
    """Harris 2,335,395, Trump 2,075,085; the Clerk's book adds up to 4,505,941 with the write-ins."""
    votes = {
        "HARRIS, KAMALA D.": ("DEMOCRAT", 2333778),
        "TRUMP, DONALD J.": ("REPUBLICAN", 2074097),
        "STEIN, JILL": ("GREEN", 34880),
        "OLIVER, CHASE": ("LIBERTARIAN", 19802),
        "WEST, CORNEL": ("INDEPENDENT", 8975),
        "DE LA CRUZ, CLAUDIA": ("INDEPENDENT", 8408),
        "WRITE-IN": (None, 23348),
    }
    rows = [
        _line(
            name, party, count, state="VA", year="2024", total="4503288", writein=str(party is None).upper()
        )
        | {"office": "US PRESIDENT", "district": ""}
        for name, (party, count) in votes.items()
    ]
    silver, stats = medsl.standardize_silver_with_stats(
        pd.DataFrame(rows),
        "president",
        figure_corrections=tracked[tracked["state_po"].eq("VA") & tracked["year"].eq(2024)],
    )
    assert stats["vote_figures_corrected"] == 8
    race = build_race_table(silver).iloc[0]
    assert (race["dem_votes"], race["rep_votes"], race["total_votes"]) == (2335395, 2075085, 4505941)
    assert quarantine.find_reconciliation_failures(silver).empty


def test_the_contests_whose_printed_candidates_the_source_calls_write_ins(tracked):
    """Four contests read as unopposed because of this mark alone."""
    marks = tracked[tracked["field"].eq("write_in")]
    assert set(marks["value"]) == {"false"}
    contests = marks.groupby(["year", "state_po", "office"])["candidate"].apply(list).to_dict()
    assert contests == {
        (1998, "PA", "us_house"): ["CHARLES F DOUGHERTY"],
        (2002, "VA", "us_house"): ["J KATZEN"],
        (2006, "AZ", "us_house"): ["JASON M BLAIR"],
        (2020, "DC", "president"): [
            "BIDEN, JOSEPH R. JR",
            "HAWKINS, HOWIE",
            "JORGENSEN, JO",
            "LA RIVA, GLORIA ESTELLA",
            "TRUMP, DONALD J.",
        ],
    }

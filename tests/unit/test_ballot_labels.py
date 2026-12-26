"""Ballots without a valid vote are kept apart from votes.

All votes and names here are invented.
"""

from __future__ import annotations

import pandas as pd
import pytest

from election_prediction.data import ballot_labels, medsl, quarantine
from election_prediction.features.race_table import build_race_table
from election_prediction.models.baseline import house


def _line(candidate, party, votes, *, year="2020", state="NY", district="1", total="1000", writein="FALSE"):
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


def _silver(*rows):
    return medsl.standardize_silver(pd.DataFrame(rows), "us_house")


def _race(*rows):
    return build_race_table(_silver(*rows)).iloc[0]


def test_blank_and_void_ballots_leave_the_total_and_the_shares():
    silver = _silver(
        _line("ANN ABLE", "DEMOCRAT", 500),
        _line("BLANK", None, 190),
        _line("BOB BAKER", "REPUBLICAN", 300),
        _line("VOID", None, 10),
    )
    race = build_race_table(silver).iloc[0]

    assert (race["total_votes"], race["other_votes"], race["no_vote_ballots"]) == (800, 0, 200)
    assert race["winner_share"] == pytest.approx(500 / 800)
    assert race["margin_share"] == pytest.approx(200 / 800)
    assert race["n_candidates"] == 2
    shares = silver.set_index("candidate")["vote_share"]
    assert shares["ANN ABLE"] == pytest.approx(500 / 800)
    assert shares[["BLANK", "VOID"]].isna().all()
    # The counts themselves stay in the silver table, marked.
    kinds = silver.set_index("candidate")["ballot_kind"]
    assert kinds.to_dict() == {
        "ANN ABLE": "vote",
        "BOB BAKER": "vote",
        "BLANK": "no_vote",
        "VOID": "no_vote",
    }


def test_blank_ballots_are_not_the_runner_up():
    race = _race(
        _line("ANN ABLE", "DEMOCRAT", 600),
        _line("BLANK VOTE", None, 300),
        _line("CARL COLE", "CONSERVATIVE", 100),
    )
    assert (race["runner_up"], race["runner_up_votes"], race["margin_votes"]) == ("CARL COLE", 100, 500)


def test_a_candidate_whose_only_rival_is_a_blank_row_is_unopposed():
    race = _race(_line("ANN ABLE", "DEMOCRAT", 700), _line("BLANKS", None, 300))
    assert race["uncontested_flag"]
    assert pd.isna(race["runner_up"])
    assert race["winner_share"] == 1.0


@pytest.mark.parametrize("label", ["OTHER", "ALL OTHERS", "SCATTERING", *sorted(ballot_labels.MIXED_LABELS)])
def test_a_row_that_names_nobody_makes_no_race_contested(label):
    """Its votes stay in the total, but it is no opponent."""
    alone = _race(_line("ANN ABLE", "DEMOCRAT", 700), _line(label, None, 300))
    assert alone["uncontested_flag"]
    assert (alone["total_votes"], alone["runner_up"]) == (1000, label)
    # A write-in with a name is on no printed ballot, so nothing changes.
    write_in = _line("BOB BAKER", "INDEPENDENT", 200, writein="TRUE")
    assert _race(_line("ANN ABLE", "DEMOCRAT", 500), _line(label, None, 300), write_in)["uncontested_flag"]
    # A named opponent makes the race contested, whatever else is in the file.
    rival = _line("BLANKENSHIP, SUE", "REPUBLICAN", 200)
    assert not _race(_line("ANN ABLE", "DEMOCRAT", 500), _line(label, None, 300), rival)["uncontested_flag"]


@pytest.mark.parametrize("label", sorted(ballot_labels.NO_VOTE_LABELS))
def test_every_listed_label_is_kept_apart(label):
    race = _race(
        _line("ANN ABLE", "DEMOCRAT", 600), _line("BOB BAKER", "REPUBLICAN", 300), _line(label, None, 100)
    )
    assert (race["total_votes"], race["no_vote_ballots"]) == (900, 100)


@pytest.mark.parametrize("label", sorted(ballot_labels.MIXED_LABELS))
def test_a_row_that_mixes_blanks_and_write_ins_stays_and_is_flagged(label):
    race = _race(
        _line("ANN ABLE", "DEMOCRAT", 600), _line("BOB BAKER", "REPUBLICAN", 300), _line(label, None, 100)
    )
    assert (race["total_votes"], race["no_vote_ballots"], race["doubtful_votes"]) == (1000, 0, 100)


@pytest.mark.parametrize(
    ("state", "year", "label"),
    [("NY", "1990", "WRITEIN"), ("NY", "1994", "WRITEIN"), ("MA", "1986", "OTHER"), ("MA", "1990", "OTHER")],
)
def test_the_doubtful_state_years_stay_and_are_flagged(state, year, label):
    def race(y):
        return _race(
            _line("ANN ABLE", "DEMOCRAT", 600, state=state, year=y),
            _line("BOB BAKER", "REPUBLICAN", 300, state=state, year=y),
            _line(label, None, 100, state=state, year=y),
        )

    assert (race(year)["total_votes"], race(year)["doubtful_votes"]) == (1000, 100)
    # The same label in another year is an ordinary count of votes for unnamed people.
    assert (race("1998")["total_votes"], race("1998")["doubtful_votes"]) == (1000, 0)


def test_votes_for_unnamed_people_are_still_votes():
    race = _race(
        _line("ANN ABLE", "DEMOCRAT", 600),
        _line("BOB BAKER", "REPUBLICAN", 300),
        _line("SCATTERING", None, 60),
        _line("WRITEIN", None, 40, writein="TRUE"),
    )
    assert (race["total_votes"], race["other_votes"], race["doubtful_votes"]) == (1000, 100, 0)


@pytest.mark.parametrize(
    "label", ["BLANK BALLOTS", "TOTAL BALLOTS CAST", "OVER/UNDER VOTES", "VOIDED", "REGISTERED VOTERS"]
)
def test_an_unlisted_label_that_reads_like_a_ballot_count_stops_the_build(label):
    with pytest.raises(ballot_labels.BallotLabelError, match="1 row"):
        _silver(_line("ANN ABLE", "DEMOCRAT", 900), _line(label, None, 100))


@pytest.mark.parametrize(
    "name", ["JOHN BLANK", "DENNIS L NULL", "MARSHA BLACKBURN", "OTHERS, ANN", "NONE OF THE ABOVE"]
)
def test_people_and_other_choices_do_not_stop_the_build(name):
    race = _race(_line("ANN ABLE", "DEMOCRAT", 900), _line(name, "INDEPENDENT", 100))
    assert (race["runner_up"], race["total_votes"]) == (name, 1000)


def test_the_national_house_average_weighs_valid_votes_only():
    """The second district casts as many ballots as the first, but half of them are blank."""
    races = build_race_table(
        _silver(
            _line("ANN ABLE", "DEMOCRAT", 600),
            _line("BOB BAKER", "REPUBLICAN", 400),
            _line("CARL COLE", "DEMOCRAT", 100, district="2"),
            _line("DEE DUNN", "REPUBLICAN", 400, district="2"),
            _line("BLANK", None, 500, district="2"),
        )
    )
    national = house._national_by_cycle(races)
    assert float(national.iloc[0]) == pytest.approx((0.6 * 1000 + 0.2 * 500) / 1500)


def test_the_race_table_reads_an_older_silver_file_without_the_new_column():
    silver = _silver(_line("ANN ABLE", "DEMOCRAT", 700), _line("BLANK", None, 300))
    race = build_race_table(silver.drop(columns="ballot_kind")).iloc[0]
    assert (race["total_votes"], race["no_vote_ballots"]) == (700, 300)


def test_the_quarantine_knows_the_same_labels():
    """Totals that leave out such rows still reconcile, whichever spelling the state uses."""
    silver = _silver(
        _line("ANN ABLE", "DEMOCRAT", 600, total="900"),
        _line("BOB BAKER", "REPUBLICAN", 300, total="900"),
        _line("VOID VOTE", None, 60, total="900"),
        _line("BLANK VOTE", None, 40, total="900"),
    )
    assert quarantine.find_reconciliation_failures(silver).empty

"""Only a person wins a contest, and the last round decides who holds the seat.

All votes and names here are invented.
"""

from __future__ import annotations

import pandas as pd
import pytest

from election_prediction.features import race_universe
from election_prediction.features.incumbency import build_incumbency
from election_prediction.features.race_table import build_race_table


def _returns(rows, *, office="us_house", state="ME", district=2):
    """(cycle, candidate, party, votes[, stage, runoff]) as silver rows."""
    out = []
    for row in rows:
        cycle, candidate, party, votes, stage, runoff = (*row, "gen", False)[:6]
        contest = f"{stage.replace(' ', '_')}{'_runoff' if runoff else ''}"
        out.append(
            {
                "race_id": f"{cycle}_{office}_{state.lower()}_{district:02d}_{contest}",
                "cycle": cycle,
                "office": office,
                "state_po": state,
                "state_fips": "23",
                "district_num": district,
                "geography_id": f"state:{state}|district:{district}",
                "geog_level": "cong_district",
                "candidate": candidate,
                "party_simplified": party,
                "candidatevotes": votes,
                "stage": stage,
                "special": False,
                "runoff": runoff,
                "uncontested_flag": False,
                "certified_flag": True,
                "source_id": "synthetic",
                "snapshot_date": "2026-01-01",
            }
        )
    return pd.DataFrame(out).astype({"candidatevotes": "Int64"})


RANKED = [
    (2022, "EXHAUSTED BALLOT", "OTHER", 300),
    (2022, "ANN ABLE", "DEMOCRAT", 160),
    (2022, "BOB BAKER", "REPUBLICAN", 140),
    (2024, "ANN ABLE", "DEMOCRAT", 190),
    (2024, "CARL COLE", "REPUBLICAN", 180),
    (2024, "EXHAUSTED BALLOTS", "OTHER", 5),
]


def test_exhausted_ballots_do_not_win():
    race = build_race_table(_returns(RANKED)).set_index("cycle").loc[2022]
    assert (race["winner"], race["winner_party"], race["runner_up"]) == ("ANN ABLE", "DEMOCRAT", "BOB BAKER")
    assert race["margin_votes"] == 20


def test_the_member_is_found_two_years_after_the_exhausted_ballots_led():
    seat = build_incumbency(_returns(RANKED), "us_house").set_index("cycle").loc[2024]
    assert (seat["incumbent_name"], seat["incumbent_party"]) == ("ANN ABLE", "DEMOCRAT")
    assert seat["incumbent_running"] and seat["incumbent_won"] and not seat["open_seat"]


def test_the_list_of_seats_names_a_person_too():
    winners = race_universe._regular_winners(_returns(RANKED), "us_house").set_index("cycle")
    assert winners.loc[2022, "candidate"] == "ANN ABLE"


@pytest.mark.parametrize("label", ["WRITEIN", "OTHER", "NONE OF THESE CANDIDATES", "BLANK VOTE/SCATTERING"])
def test_the_build_stops_when_unnamed_votes_lead(label):
    rows = [(2022, label, "OTHER", 300), (2022, "ANN ABLE", "DEMOCRAT", 160)]
    with pytest.raises(ValueError, match="2022_us_house_me_02_gen"):
        build_race_table(_returns(rows))
    with pytest.raises(ValueError, match="2022_us_house_me_02_gen"):
        build_incumbency(_returns(rows), "us_house")


def test_a_contest_without_a_named_candidate_stops_the_build():
    rows = [(2022, "BLANK", "OTHER", 300), (2022, "WRITEIN", "OTHER", 160)]
    with pytest.raises(ValueError, match="do not say who won"):
        build_race_table(_returns(rows))


def test_an_unopposed_winner_without_a_reported_count_stays_the_winner():
    race = build_race_table(_returns([(2024, "ANN ABLE", "DEMOCRAT", pd.NA)])).iloc[0]
    assert race["winner"] == "ANN ABLE"
    assert pd.isna(race["total_votes"])


def test_a_race_after_a_runoff_has_one_sitting_member():
    """The first round and the runoff of 2002 are two contests for one seat."""
    rows = [
        (2002, "BOB BAKER", "REPUBLICAN", 400),
        (2002, "ANN ABLE", "DEMOCRAT", 350),
        (2002, "ANN ABLE", "DEMOCRAT", 260, "gen", True),
        (2002, "BOB BAKER", "REPUBLICAN", 240, "gen", True),
        (2004, "ANN ABLE", "DEMOCRAT", 300),
        (2004, "CARL COLE", "REPUBLICAN", 200),
    ]
    seats = build_incumbency(_returns(rows), "us_house")
    after = seats[seats["cycle"] == 2004]
    assert len(after) == 1
    assert after.iloc[0]["incumbent_name"] == "ANN ABLE"
    assert after.iloc[0]["prior_race_id"].endswith("_runoff")


def test_a_january_runoff_decides_the_seat_of_the_november_before():
    rows = [
        (2020, "BOB BAKER", "REPUBLICAN", 500),
        (2020, "ANN ABLE", "DEMOCRAT", 490),
        (2021, "ANN ABLE", "DEMOCRAT", 460, "runoff"),
        (2021, "BOB BAKER", "REPUBLICAN", 440, "runoff"),
        (2026, "ANN ABLE", "DEMOCRAT", 500),
        (2026, "DEE DUNN", "REPUBLICAN", 450),
    ]
    seat = build_incumbency(_returns(rows, office="us_senate"), "us_senate").set_index("cycle").loc[2026]
    assert (seat["incumbent_name"], seat["incumbent_running"]) == ("ANN ABLE", True)

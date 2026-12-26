"""The tables of past results are not in git. Where they are kept, they hold the corrections named in git."""

from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data.vote_corrections import load_vote_corrections

DATA = Path(__file__).resolve().parents[2] / "data"
PLACE = ["cycle", "office", "state_po", "district_num", "special", "candidate"]


@pytest.fixture(scope="module")
def table():
    def read(name: str) -> pd.DataFrame:
        path = DATA / f"{name}.parquet"
        if not path.is_file():
            pytest.skip("the tables of past results are not in this folder")
        return pd.read_parquet(path)

    return read


def test_no_figure_is_older_than_its_correction(table):
    """Fails where new commits arrived without the tables that belong to them."""
    lines = load_vote_corrections().query("field == 'votes'")
    lines = lines.rename(columns={"year": "cycle", "district": "district_num"})
    rows = table("silver/election_returns")
    for frame in (lines, rows):
        frame["district_num"] = frame["district_num"].astype("Float64").fillna(0)
    both = lines.merge(rows, on=PLACE, how="left", validate="one_to_many")
    assert both["candidatevotes"].tolist() == both["value"].astype("Int64").tolist()


def test_the_tables_belong_together(table):
    """Fails where only some of the tables were replaced."""
    races, rows = table("gold/race_results").set_index("race_id"), table("silver/election_returns")
    known = races["dem_votes"].dropna()
    votes = rows[rows["party_simplified"].eq("DEMOCRAT")].groupby("race_id")["candidatevotes"].sum()
    assert known.tolist() == votes.reindex(known.index).fillna(0).tolist()
    senate = table("gold/senate_panel").set_index("race_id")["two_party_dem_share"]
    assert senate.tolist() == races["two_party_dem_share"].reindex(senate.index).tolist()
    before = table("gold/incumbency_us_senate").dropna(subset=["prior_race_id"])
    winners = races["winner_party"].reindex(before["prior_race_id"])
    assert before["last_win_party"].tolist() == winners.tolist()

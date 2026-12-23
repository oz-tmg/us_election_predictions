"""How a ranked-choice seat becomes an actual result: first-choice share, final-round winner.

A ranked-choice contest is captured as ``rcv_first_choice``: its votes are first-choice
votes with candidates of one party added together, and ``winner_party`` is the winner of
the tabulation's final round. A row of last-round votes (``rcv_final``) is never scored,
because a party eliminated before the last round would read as a share of zero. Every
input here is synthetic.
"""

from __future__ import annotations

import pandas as pd
import pytest

from election_prediction.data import results_2026 as r26

FIPS = {"AK": "02", "VA": "51"}
URL = "https://elections.example.gov/summary.pdf"


def _seat(dem: int, rep: int, other: int, winner: str | None, round_: str | None, **more: object) -> dict:
    row: dict[str, object] = {
        "state_po": "AK",
        "district_num": 0,
        "office": "us_house",
        "dem_votes": dem,
        "rep_votes": rep,
        "other_votes": other,
        "certified_on": "2026-12-24",
    }
    if winner is not None:
        row["winner_party"] = winner
    if round_ is not None:
        row["election_round"] = round_
    return {**row, **more}


def _capture(dem: int, rep: int, other: int, winner: str, round_: str, *, certified: bool) -> pd.DataFrame:
    row = _seat(dem, rep, other, winner, round_, certified=certified, source_url=URL)
    del row["certified_on"]
    return pd.DataFrame([{**row, "retrieved_on": "2026-12-21", "outcome_resolved": True}])


def test_a_ranked_choice_seat_is_scored_on_its_first_choice_share() -> None:
    # The Democrat was eliminated before the last round; the first-choice votes still count.
    ledger = pd.DataFrame([_seat(80, 420, 500, "REPUBLICAN", "rcv_first_choice")])
    actual = r26.to_actual(ledger, state_fips=FIPS)
    assert actual["geography_id"].iloc[0] == "state:02|district:cong_00"
    assert actual["actual_dem_share"].iloc[0] == pytest.approx(80 / 500)
    assert not actual["actual_dem_win"].iloc[0]
    assert actual["certified_on"].iloc[0] == "2026-12-24"


@pytest.mark.parametrize(
    ("dem", "rep", "winner", "dem_wins"),
    [
        (480, 500, "DEMOCRAT", True),  # fewer first choices than the other party, elected in the last round
        (500, 480, "REPUBLICAN", False),  # more first choices than the other party, not elected
        (480, 500, "REPUBLICAN", False),
        (500, 480, "DEMOCRAT", True),
    ],
)
def test_the_winner_of_a_ranked_choice_seat_is_its_final_round_winner(
    dem: int, rep: int, winner: str, dem_wins: bool
) -> None:
    ledger = pd.DataFrame([_seat(dem, rep, 20, winner, "rcv_first_choice")])
    actual = r26.to_actual(ledger, state_fips=FIPS)
    assert actual["actual_dem_share"].iloc[0] == pytest.approx(dem / (dem + rep))
    assert bool(actual["actual_dem_win"].iloc[0]) is dem_wins


@pytest.mark.parametrize("winner", [None, "", float("nan")])
def test_a_certified_ranked_choice_row_without_a_winner_is_refused(winner: object) -> None:
    # 500 Democratic first choices against 480 would read as a Democratic win; the final
    # round may have gone the other way, so the winner is never read off the votes.
    row = _seat(500, 480, 20, None, "rcv_first_choice")
    if winner is not None:
        row["winner_party"] = winner
    with pytest.raises(r26.SnapshotRejected, match="rcv_first_choice row needs winner_party from the final"):
        r26.to_actual(pd.DataFrame([row]), state_fips=FIPS)
    # Not certified (a seat held unresolved by a recount, say): nothing is scored, nothing refused.
    row["certified_on"] = None
    actual = r26.to_actual(pd.DataFrame([row]), state_fips=FIPS)
    assert pd.isna(actual["certified_on"].iloc[0])


def test_a_certified_last_round_row_is_refused() -> None:
    ledger = pd.DataFrame([_seat(0, 498, 490, "REPUBLICAN", "rcv_final")])
    message = "AK us_house: a certified rcv_final row holds the last round of a ranked-choice count"
    with pytest.raises(r26.SnapshotRejected, match=message):
        r26.to_actual(ledger, state_fips=FIPS)
    # Whatever the row's numbers are: a last round in which both parties still hold votes is
    # not a first-choice count either.
    both = pd.DataFrame([_seat(520, 468, 0, "DEMOCRAT", "rcv_final")])
    with pytest.raises(r26.SnapshotRejected, match="capture the contest again as rcv_first_choice"):
        r26.to_actual(both, state_fips=FIPS)


def test_a_last_round_row_that_is_not_certified_has_no_share() -> None:
    last_round = _seat(0, 498, 490, "REPUBLICAN", " RCV_Final ", certified_on=None)
    general = {**_seat(600, 400, 0, None, "general"), "state_po": "VA", "district_num": 1}
    actual = r26.to_actual(pd.DataFrame([last_round, general]), state_fips=FIPS)
    alaska, virginia = actual.iloc[0], actual.iloc[1]
    # Never a share of zero: zero would say no Democrat was on the ballot.
    assert pd.isna(alaska["actual_dem_share"])
    assert pd.isna(alaska["certified_on"])
    assert not alaska["actual_dem_win"]  # the winner recorded with the row still stands
    # The seat beside it is scored as before.
    assert virginia["actual_dem_share"] == pytest.approx(0.6)
    assert virginia["actual_dem_win"]
    assert virginia["certified_on"] == "2026-12-24"


def test_a_ledger_without_round_labels_is_read_as_before() -> None:
    ledger = pd.DataFrame([_seat(40, 60, 0, None, None)])
    actual = r26.to_actual(ledger, state_fips=FIPS)
    assert actual["actual_dem_share"].iloc[0] == pytest.approx(0.4)
    assert not actual["actual_dem_win"].iloc[0]
    blank = pd.DataFrame([_seat(40, 60, 0, None, None, election_round=float("nan"))])
    assert r26.to_actual(blank, state_fips=FIPS)["actual_dem_share"].iloc[0] == pytest.approx(0.4)


def test_the_ledger_takes_both_ranked_choice_labels_and_no_other() -> None:
    for label in ("rcv_first_choice", "rcv_final"):
        checked = r26.validate_snapshot(_capture(80, 420, 500, "REPUBLICAN", label, certified=False))
        assert checked["election_round"].iloc[0] == label
    assert {"rcv_first_choice", "rcv_final"} <= r26.ELECTION_ROUNDS
    with pytest.raises(r26.SnapshotRejected, match="unsupported election_round"):
        r26.validate_snapshot(_capture(80, 420, 500, "REPUBLICAN", "rcv_round_1", certified=False))


@pytest.mark.parametrize(
    ("winner", "round_", "message"),
    [
        ("REPUBLICAN", "rcv_final", "AK us_house: a certified rcv_final row"),
        ("", "rcv_first_choice", "rcv_first_choice row needs winner_party"),
    ],
)
def test_a_row_that_could_never_be_scored_is_not_stored(
    winner: str, round_: str, message: str, tmp_path
) -> None:
    # A snapshot is never rewritten, so one stored row of this kind would block every
    # scorecard of every state from its date on.
    row = _capture(0, 498, 490, winner, round_, certified=True)
    with pytest.raises(r26.SnapshotRejected, match=message):
        r26.write_snapshot(row, observed_on="2026-12-24", directory=tmp_path)
    assert not list(tmp_path.iterdir())
    # Uncertified, or certified with the outcome still open, it is stored and not scored.
    for day, open_row in (
        ("2026-12-24", row.assign(certified=False)),
        ("2026-12-25", row.assign(outcome_resolved=False)),
    ):
        r26.write_snapshot(open_row, observed_on=day, directory=tmp_path)
        ledger = r26.certification_ledger(r26.read_snapshots(tmp_path))
        assert r26.to_actual(ledger, state_fips=FIPS)["certified_on"].isna().all()


def test_a_stored_last_round_row_is_replaced_by_a_first_choice_capture(tmp_path) -> None:
    # Day one holds the row as an earlier reader wrote it: last-round votes, not certified.
    # Day two holds the first-choice row, and the state has been attested by then.
    r26.write_snapshot(
        _capture(0, 498, 490, "REPUBLICAN", "rcv_final", certified=False),
        observed_on="2026-12-22",
        directory=tmp_path,
    )
    r26.write_snapshot(
        _capture(80, 420, 500, "REPUBLICAN", "rcv_first_choice", certified=True),
        observed_on="2026-12-24",
        directory=tmp_path,
    )
    snapshots = r26.read_snapshots(tmp_path)

    # A replay as of day one still works, and shows no share for the last-round row.
    before = r26.to_actual(r26.certification_ledger(snapshots, as_of="2026-12-23"), state_fips=FIPS)
    assert len(before) == 1
    assert pd.isna(before["actual_dem_share"].iloc[0]) and pd.isna(before["certified_on"].iloc[0])

    after = r26.to_actual(r26.certification_ledger(snapshots), state_fips=FIPS)
    assert len(after) == 1
    assert after["certified_on"].iloc[0] == "2026-12-24"
    assert after["actual_dem_share"].iloc[0] == pytest.approx(0.16)
    assert not after["actual_dem_win"].iloc[0]

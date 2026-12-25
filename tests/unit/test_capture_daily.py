"""The one-command daily capture, with a fake fetcher (no network, no production ledger)."""

from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import state_fetchers

SPEC = importlib.util.spec_from_file_location("capture_daily", Path("scripts/capture_daily.py"))
assert SPEC and SPEC.loader
capture_daily = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(capture_daily)

TODAY = datetime.now(UTC).date().isoformat()
TOMORROW = (datetime.fromisoformat(TODAY) + timedelta(days=1)).date().isoformat()


def _fake_ma(labelled: str = "unknown"):
    def fetch(dest: Path) -> state_fetchers.FetchedRelease:
        path = dest / "MA_2026GE_SEN_1_by_town.csv"
        path.write_text(
            'City/Town,,,"Ann A","Bob B","All Others",Blanks,"Total Votes Cast"\n'
            ",,,Democratic,Republican\n"
            'Abington,,,"60,000","40,000",10,500,"100,510"\n'
            'TOTALS,,,"60,000","40,000",10,500,"100,510"\n'
        )
        return state_fetchers.FetchedRelease(
            "MA", path, "https://electionstats.state.ma.us/x", datetime.now(UTC).isoformat(), labelled
        )

    return fetch


def _broken(dest: Path) -> state_fetchers.FetchedRelease:
    raise RuntimeError("HTTP 403")


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    monkeypatch.setitem(state_fetchers.FETCHERS, "MA", _fake_ma())
    monkeypatch.setitem(state_fetchers.FETCHERS, "ZZ", _broken)
    monkeypatch.setitem(state_fetchers.FETCHERS, "YY", _broken)
    catalog = pd.DataFrame(
        {
            "state_po": ["MA", "ZZ", "YY"],
            "extraction_status": ["parser_tested_2024", "parser_cross_checked_2026", "manual_review_pending"],
        }
    )
    monkeypatch.setattr(capture_daily.results_sources, "load_catalog", lambda: catalog)
    universe = tmp_path / "seats.csv"
    pd.DataFrame(
        {"state_po": ["MA"], "office": ["us_senate"], "geography_id": ["state:25"], "district_num": [None]}
    ).to_csv(universe, index=False)
    return {
        "ledger_dir": tmp_path / "ledger",
        "evidence_dir": tmp_path / "evidence",
        "report_dir": tmp_path / "reports",
        "universe": universe,
    }


def test_capture_writes_one_snapshot_and_a_report(env: dict) -> None:
    report = capture_daily.run(states=["MA"], certified={}, dry_run=False, **env)
    assert report["seats"] == 1 and report["certified_seats"] == 0 and not report["failures"]
    snap = pd.read_csv(env["ledger_dir"] / f"snapshot={TODAY}.csv")
    assert snap.loc[0, "dem_votes"] == 60_000 and snap.loc[0, "certified"] in (False, "False")
    saved = json.loads((env["report_dir"] / f"capture_{TODAY}.json").read_text())
    assert saved["states"]["MA"]["releases"][0]["sha256"]


def test_the_day_slot_is_checked_before_fetching(env: dict) -> None:
    capture_daily.run(states=["MA"], certified={}, dry_run=False, **env)
    with pytest.raises(SystemExit, match="slot is taken"):
        capture_daily.run(states=["MA"], certified={}, dry_run=False, **env)


def test_dry_run_leaves_the_ledger_and_reports_alone(env: dict) -> None:
    report = capture_daily.run(states=["MA"], certified={}, dry_run=True, **env)
    assert report["dry_run"] and not env["ledger_dir"].exists() and not env["report_dir"].exists()


def test_one_failing_state_does_not_lose_the_others(env: dict) -> None:
    report = capture_daily.run(states=["MA", "ZZ"], certified={}, dry_run=False, **env)
    assert set(report["states"]) == {"MA"} and "403" in report["failures"]["ZZ"]


def test_certified_needs_an_operator_flag_and_a_non_unofficial_release(
    env: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    report = capture_daily.run(
        states=["MA"], certified={"MA": "https://sec.example/cert.pdf"}, dry_run=True, **env
    )
    assert report["certified_seats"] == 1
    monkeypatch.setitem(state_fetchers.FETCHERS, "MA", _fake_ma(labelled="unofficial"))
    with pytest.raises(SystemExit, match="nothing captured"):
        capture_daily.run(
            states=["MA"], certified={"MA": "https://sec.example/cert.pdf"}, dry_run=True, **env
        )


ACCEPTED_HEAD = "state_po,office,district_num,dem_votes,rep_votes,other_votes,reason\n"


@pytest.mark.parametrize("label", ["unofficial", "official", "unknown"])
@pytest.mark.parametrize("change", ["none", "one vote", "another contest"])
def test_an_accepted_label_holds_only_for_the_accepted_votes(
    env: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, label: str, change: str
) -> None:
    capture_daily.run(states=["MA"], certified={}, dry_run=False, **env)
    row = pd.read_csv(env["ledger_dir"] / f"snapshot={TODAY}.csv").iloc[0]
    votes = f"{row.dem_votes - (change == 'one vote')},{row.rep_votes},{row.other_votes}"
    accepted = tmp_path / "accepted.csv"
    accepted.write_text(
        ACCEPTED_HEAD
        + f"MA,us_senate,,{votes},flag withdrawn after the canvass\n"
        + ("MA,us_house,3,1,2,3,not in the release\n" if change == "another contest" else "")
    )
    monkeypatch.setitem(state_fetchers.FETCHERS, "MA", _fake_ma(labelled=label))
    arguments = {
        "states": ["MA"],
        "certified": {"MA": "https://sec.example/cert.pdf"},
        "dry_run": True,
        "accepted_labels": accepted,
        **env,
    }
    if change == "none":
        report = capture_daily.run(**arguments)
        assert report["certified_seats"] == 1 and report["states"]["MA"]["labelled"] == label
    else:
        with pytest.raises(SystemExit, match="differ from the votes accepted"):
            capture_daily.run(**arguments)


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ("ID,us_house,1,5,6,7,x\nID,us_house,1,5,6,8,x\n", "listed twice"),
        ("ID,us_house,1,5,,7,x\n", "whole number"),
        ("id,us_house,1,5,6,7,x\n", "unknown state"),
        ("ID,us_house,1,5,6,7,\n", "with a reason"),
    ],
)
def test_a_faulty_list_of_accepted_labels_is_refused(tmp_path: Path, rows: str, message: str) -> None:
    path = tmp_path / "accepted.csv"
    path.write_text(ACCEPTED_HEAD + rows)
    with pytest.raises(SystemExit, match=message):
        capture_daily.load_accepted_labels(path)


def test_every_accepted_label_belongs_to_a_certified_state() -> None:
    accepted = capture_daily.load_accepted_labels(capture_daily.ACCEPTED_LABELS)
    certified = capture_daily.load_attestations(capture_daily.ATTESTATIONS)
    assert set(accepted.state_po) <= set(certified.state_po)
    for state, rows in accepted.groupby("state_po"):
        listed = {
            (r.office, None if pd.isna(r.district_num) else int(r.district_num)) for r in rows.itertuples()
        }
        assert listed == capture_daily.expected_races(capture_daily.UNIVERSE, state)


def test_incomplete_coverage_is_refused(env: dict) -> None:
    pd.DataFrame(
        {
            "state_po": ["MA", "MA"],
            "office": ["us_senate", "us_house"],
            "geography_id": ["state:25", "state:25|district:cong_01"],
            "district_num": [None, 1],
        }
    ).to_csv(env["universe"], index=False)
    with pytest.raises(SystemExit, match="coverage mismatch"):
        capture_daily.run(states=["MA"], certified={}, dry_run=True, **env)


def test_parse_certified_requires_https_evidence() -> None:
    assert capture_daily.parse_certified(["nc=https://ncsbe.gov/c"]) == {"NC": "https://ncsbe.gov/c"}
    with pytest.raises(SystemExit):
        capture_daily.parse_certified(["NC"])


def test_a_later_release_replaces_the_same_race_and_keeps_its_own_source(
    env: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    def two_releases(dest: Path) -> list[state_fetchers.FetchedRelease]:
        out = []
        for i, (dem, tag) in enumerate(((60_000, "general"), (61_000, "recount"))):
            path = dest / f"MA_2026GE_SEN_{tag}_{i}.csv"
            path.write_text(
                'City/Town,,,"Ann A","Bob B","All Others",Blanks,"Total Votes Cast"\n'
                ",,,Democratic,Republican\n"
                f'Abington,,,"{dem}","40,000",10,500,"{dem + 40_510}"\n'
                f'TOTALS,,,"{dem}","40,000",10,500,"{dem + 40_510}"\n'
            )
            out.append(
                state_fetchers.FetchedRelease(
                    "MA",
                    path,
                    f"https://electionstats.state.ma.us/{tag}",
                    datetime.now(UTC).isoformat(),
                    "unknown",
                )
            )
        return out

    monkeypatch.setitem(state_fetchers.FETCHERS, "MA", two_releases)
    report = capture_daily.run(states=["MA"], certified={}, dry_run=False, **env)
    snap = pd.read_csv(env["ledger_dir"] / f"snapshot={TODAY}.csv")
    assert len(snap) == 1 and snap.loc[0, "dem_votes"] == 61_000
    assert snap.loc[0, "source_url"].endswith("/recount")
    assert len(report["states"]["MA"]["releases"]) == 2


def test_a_parser_without_a_recorded_check_is_not_captured(env: dict) -> None:
    report = capture_daily.run(states=["MA", "YY"], certified={}, dry_run=False, **env)
    assert set(report["states"]) == {"MA"} and "no recorded test" in report["failures"]["YY"]
    assert report["states"]["MA"]["parser_status"] == "parser_tested_2024"


def test_an_attested_certification_carries_into_later_captures(env: dict, tmp_path: Path) -> None:
    book = tmp_path / "certifications.csv"
    first = capture_daily.run(
        states=["MA"],
        certified={"MA": "https://example.gov/canvass"},
        dry_run=False,
        observed_on=TODAY,
        attestations=book,
        **env,
    )
    assert first["certified_seats"] == 1 and not first["states"]["MA"]["certification_carried_forward"]
    assert pd.read_csv(book).to_dict("records") == [
        {
            "state_po": "MA",
            "certification_evidence": "https://example.gov/canvass",
            "first_captured_on": TODAY,
        }
    ]
    # The next day's plain run must not record the seat as uncertified (a revocation).
    later = capture_daily.run(
        states=["MA"], certified={}, dry_run=False, observed_on=TOMORROW, attestations=book, **env
    )
    assert later["certified_seats"] == 1 and later["states"]["MA"]["certification_carried_forward"]
    snap = pd.read_csv(env["ledger_dir"] / f"snapshot={TOMORROW}.csv")
    assert str(snap.loc[0, "certified"]) == "True"
    assert len(pd.read_csv(book)) == 1


def test_a_dry_run_or_failed_state_records_no_attestation(env: dict, tmp_path: Path) -> None:
    book = tmp_path / "certifications.csv"
    capture_daily.run(
        states=["MA"], certified={"MA": "https://example.gov/canvass"}, dry_run=True, attestations=book, **env
    )
    assert not book.exists()
    capture_daily.run(
        states=["MA", "ZZ"],
        certified={"ZZ": "https://example.gov/zz"},
        dry_run=False,
        attestations=book,
        **env,
    )
    assert not book.exists()


def test_reviewed_attestation_waits_for_a_successful_capture_date(env: dict, tmp_path: Path) -> None:
    book = tmp_path / "certifications.csv"
    book.write_text(
        "state_po,certification_evidence,first_captured_on\n"
        "MA,https://example.gov/canvass,\n"
        "ZZ,https://example.gov/zz,\n"
    )
    before = book.read_bytes()
    capture_daily.run(states=["MA"], certified={}, dry_run=True, attestations=book, **env)
    assert book.read_bytes() == before
    report = capture_daily.run(
        states=["MA", "ZZ"],
        certified={},
        dry_run=False,
        observed_on=TODAY,
        attestations=book,
        **env,
    )
    assert report["certified_seats"] == 1 and "ZZ" in report["failures"]
    rows = capture_daily.load_attestations(book).set_index("state_po")
    assert rows.loc["MA", "first_captured_on"] == TODAY
    assert rows.loc["ZZ", "first_captured_on"] == ""
    capture_daily.run(
        states=["MA"],
        certified={},
        dry_run=False,
        observed_on=TOMORROW,
        attestations=book,
        **env,
    )
    rows = capture_daily.load_attestations(book).set_index("state_po")
    assert rows.loc["MA", "first_captured_on"] == TODAY
    assert rows.loc["ZZ", "first_captured_on"] == ""


def test_the_committed_attestations_cover_every_state_a_capture_index_certified() -> None:
    book = capture_daily.load_attestations(capture_daily.ATTESTATIONS)
    indexed = {
        state
        for path in Path("reports/captures").glob("capture_*.json")
        for state, info in json.loads(path.read_text())["states"].items()
        if info["certified"]
    }
    assert indexed and indexed <= set(book.state_po)


def test_a_seat_under_recount_stays_unresolved_when_its_state_is_certified(env: dict, tmp_path: Path) -> None:
    pending = tmp_path / "unresolved.csv"
    pending.write_text(
        "state_po,office,district_num,reason,evidence_url\n"
        "MA,us_senate,,recount requested,https://example.gov/recount\n"
    )
    report = capture_daily.run(
        states=["MA"],
        certified={"MA": "https://example.gov/canvass"},
        dry_run=False,
        unresolved=pending,
        **env,
    )
    assert report["states"]["MA"]["unresolved_seats"][0]["reason"] == "recount requested"
    snap = pd.read_csv(env["ledger_dir"] / f"snapshot={TODAY}.csv")
    assert str(snap.loc[0, "certified"]) == "True" and str(snap.loc[0, "outcome_resolved"]) == "False"
    assert pd.isna(snap.loc[0, "winner_party"])


def test_an_unresolved_seat_missing_from_the_release_fails_that_state(env: dict, tmp_path: Path) -> None:
    pending = tmp_path / "unresolved.csv"
    pending.write_text(
        "state_po,office,district_num,reason,evidence_url\n"
        "MA,us_house,9,recount requested,https://example.gov/recount\n"
    )
    with pytest.raises(SystemExit, match="not in the release"):
        capture_daily.run(states=["MA"], certified={}, dry_run=False, unresolved=pending, **env)


def _inbox_with_ma(tmp_path: Path, *, sidecar: bool = True) -> Path:
    inbox = tmp_path / "inbox"
    release = _fake_ma()(tmp_path)
    folder = inbox / "MA"
    folder.mkdir(parents=True)
    target = folder / release.path.name
    target.write_bytes(release.path.read_bytes())
    if sidecar:
        (folder / (target.name + ".source.json")).write_text(
            json.dumps(
                {
                    "source_url": "https://example.gov/downloads",
                    "retrieved_at": "2026-11-25T06:56:49+00:00",
                    "labelled": "unknown",
                }
            )
        )
    return inbox


def test_a_hand_downloaded_release_is_used_instead_of_fetching(
    env: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(state_fetchers.FETCHERS, "MA", _broken)
    inbox = _inbox_with_ma(tmp_path)
    first = capture_daily.run(states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=inbox, **env)
    assert first["states"]["MA"]["manual_download"] and not first["failures"]
    assert first["states"]["MA"]["releases"][0]["source_url"] == "https://example.gov/downloads"
    snap = pd.read_csv(env["ledger_dir"] / f"snapshot={TODAY}.csv")
    assert snap.loc[0, "retrieved_on"] == "2026-11-25"
    # The file stays in the inbox; the next day reuses the evidence already preserved.
    later = capture_daily.run(
        states=[], certified={}, dry_run=False, observed_on=TOMORROW, inbox=inbox, **env
    )
    assert later["states"]["MA"]["releases"][0]["sha256"] == first["states"]["MA"]["releases"][0]["sha256"]


def test_a_hand_downloaded_release_needs_its_source_record(env: dict, tmp_path: Path) -> None:
    inbox = _inbox_with_ma(tmp_path, sidecar=False)
    with pytest.raises(SystemExit, match="no .source.json"):
        capture_daily.run(states=[], certified={}, dry_run=False, inbox=inbox, **env)


def test_an_unopposed_seat_is_added_with_its_winner_and_no_votes(env: dict, tmp_path: Path) -> None:
    seats = pd.read_csv(env["universe"])
    extra = {"state_po": "MA", "office": "us_house", "geography_id": "state:25|d:9", "district_num": 9}
    pd.concat([seats, pd.DataFrame([extra])]).to_csv(env["universe"], index=False)
    listed = tmp_path / "unopposed.csv"
    listed.write_text(
        "state_po,office,district_num,winner_party,evidence_url\n"
        "MA,us_house,9,DEMOCRAT,https://example.gov/candidates\n"
    )
    report = capture_daily.run(states=["MA"], certified={}, dry_run=False, unopposed=listed, **env)
    assert report["seats"] == 2 and report["states"]["MA"]["unopposed_seats"][0]["district_num"] == 9
    snap = pd.read_csv(env["ledger_dir"] / f"snapshot={TODAY}.csv")
    row = snap[snap.office == "us_house"].iloc[0]
    assert (row.dem_votes, row.rep_votes, row.winner_party) == (0, 0, "DEMOCRAT")
    assert row.source_url == snap[snap.office == "us_senate"].iloc[0].source_url


def test_a_seat_listed_unopposed_that_has_results_fails_its_state(env: dict, tmp_path: Path) -> None:
    listed = tmp_path / "unopposed.csv"
    listed.write_text(
        "state_po,office,district_num,winner_party,evidence_url\n"
        "MA,us_senate,,DEMOCRAT,https://example.gov/candidates\n"
    )
    with pytest.raises(SystemExit, match="listed unopposed but has results"):
        capture_daily.run(states=["MA"], certified={}, dry_run=False, unopposed=listed, **env)

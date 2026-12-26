"""What a release prints about itself: the capture refuses another election's file, or a
file whose printed status differs from its record; the rehearsal requires the 2024 year.

Stand-in parsers and printed-facts readers on synthetic files (no network, no real names).
"""

from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType

import pandas as pd
import pytest

from election_prediction.data import results_sources, state_fetchers
from election_prediction.data import state_extraction as se


def _script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, Path("scripts") / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


capture_daily = _script("capture_daily")
rehearsal = _script("test_state_extraction")

TODAY = datetime.now(UTC).date().isoformat()
STATE = "AK"  # a state whose parser takes a support file beside its results file
EVIDENCE = "https://example.gov/canvass-certificate.pdf"


def _page(
    office: str = "us_senate",
    district: int | None = None,
    *,
    year: int | None = 2026,
    status: str | None = None,
    dem: int = 6000,
    rep: int = 4000,
) -> dict:
    """A synthetic results file: one contest, and what the file prints about itself."""
    page: dict = {"office": office, "district_num": district, "votes": {"D": dem, "R": rep}}
    if year is not None:
        page["election_date"] = f"{year}-11-03"
    if status is not None:
        page["status"] = status
    return page


def _put(inbox: Path, name: str, content: dict, **sidecar: object) -> Path:
    """A hand-downloaded file with its source record; extra sidecar fields are passed through."""
    folder = inbox / STATE
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(json.dumps(content))
    record = {
        "source_url": f"https://example.gov/files/{name}",
        "retrieved_at": "2026-11-25T06:56:49+00:00",
        "labelled": "unknown",
        **sidecar,
    }
    path.with_name(name + ".source.json").write_text(json.dumps(record))
    return path


def _row(page: dict) -> dict:
    votes = pd.DataFrame({"party": list(page["votes"]), "votes": list(page["votes"].values())})
    return se.from_candidates(votes, state_po=STATE, office=page["office"], district_num=page["district_num"])


def _parser(calls: list[list[str]]):
    """A stand-in parser: the first path is the results file, any others are support files."""

    def parse(paths: list[Path]) -> pd.DataFrame:
        calls.append([path.name for path in paths])
        return pd.DataFrame([_row(json.loads(paths[0].read_text()))])

    return parse


def _reader(calls: list[list[str]]):
    """A stand-in reader of the year and status word the results file prints."""

    def read(paths: list[Path]) -> dict[str, object]:
        calls.append([path.name for path in paths])
        page = json.loads(paths[0].read_text())
        if "votes" not in page:
            raise ValueError(f"{STATE}: {paths[0].name} is not a results page")
        facts: dict[str, object] = {}
        if "election_date" in page:
            facts["election_years"] = {int(page["election_date"][:4])}
        if "status" in page:
            facts["label"] = "unofficial" if page["status"].startswith("Unofficial") else "official"
        return facts

    return read


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    parsed: list[list[str]] = []
    read: list[list[str]] = []
    monkeypatch.setitem(se.PARSERS, STATE, _parser(parsed))
    monkeypatch.setitem(se.PRINTED_FACTS, STATE, _reader(read))
    monkeypatch.delitem(state_fetchers.FETCHERS, STATE, raising=False)
    catalog = pd.DataFrame({"state_po": [STATE], "extraction_status": ["parser_tested_2024"]})
    monkeypatch.setattr(capture_daily.results_sources, "load_catalog", lambda: catalog)
    universe = tmp_path / "seats.csv"
    pd.DataFrame(
        {
            "state_po": [STATE, STATE],
            "office": ["us_senate", "us_house"],
            "geography_id": ["state:02", "state:02|district:cong_00"],
            "district_num": [None, 0],
        }
    ).to_csv(universe, index=False)
    return {
        "parsed": parsed,
        "read": read,
        "inbox": tmp_path / "inbox",
        "run": {
            "ledger_dir": tmp_path / "ledger",
            "evidence_dir": tmp_path / "evidence",
            "report_dir": tmp_path / "reports",
            "universe": universe,
        },
    }


def _run(env: dict, *, certified: bool = False, states: tuple[str, ...] = ()) -> dict:
    return capture_daily.run(
        states=list(states),
        certified={STATE: EVIDENCE} if certified else {},
        dry_run=False,
        observed_on=TODAY,
        inbox=env["inbox"],
        **env["run"],
    )


def _both(env: dict, *, house: dict | None = None, senate: dict | None = None, **sidecar: object) -> None:
    _put(env["inbox"], "house.json", _page("us_house", 0, dem=450, rep=500) | (house or {}), **sidecar)
    _put(env["inbox"], "senate.json", _page() | (senate or {}), **sidecar)


def _refused(env: dict, message: str, *, certified: bool = False) -> None:
    with pytest.raises(SystemExit, match="nothing captured") as failure:
        _run(env, certified=certified)
    assert message in str(failure.value)
    assert not env["run"]["ledger_dir"].exists() and not env["run"]["report_dir"].exists()


def test_the_capture_is_for_the_2026_election() -> None:
    assert capture_daily.ELECTION_YEAR == 2026


def test_a_file_that_prints_the_election_year_is_captured(env: dict) -> None:
    _both(env)
    report = _run(env)
    assert not report["failures"] and report["seats"] == 2
    # The reader is asked about exactly the files each extraction reads, before it reads them.
    assert env["read"] == env["parsed"] == [["house.json"], ["senate.json"]]
    snap = pd.read_csv(env["run"]["ledger_dir"] / f"snapshot={TODAY}.csv").set_index("office")
    assert (snap.loc["us_house", "dem_votes"], snap.loc["us_house", "rep_votes"]) == (450, 500)
    assert (snap.loc["us_senate", "dem_votes"], snap.loc["us_senate", "rep_votes"]) == (6000, 4000)


def test_a_file_that_prints_another_election_year_is_refused(env: dict) -> None:
    # A complete 2024 release passes the coverage check: only the printed year tells it apart.
    _both(env, house={"election_date": "2024-11-05"}, senate={"election_date": "2024-11-05"})
    _refused(env, "AK: house.json prints election year 2024; the capture takes only a file that prints 2026")
    assert env["parsed"] == []


def test_one_file_of_another_year_fails_the_whole_state(env: dict) -> None:
    _both(env, senate={"election_date": "2024-11-05"})
    _refused(env, "AK: senate.json prints election year 2024")
    assert env["parsed"] == [["house.json"]]


def test_a_file_that_prints_two_election_years_is_refused(env: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(se.PRINTED_FACTS, STATE, lambda paths: {"election_years": {2026, 2024}})
    _both(env)
    _refused(env, "AK: house.json prints election year 2024, 2026; the capture takes only")


def test_a_printed_status_that_differs_from_the_record_is_refused(env: dict) -> None:
    _both(env, house={"status": "Unofficial Results"}, senate={"status": "Unofficial Results"})
    for name in ("house.json", "senate.json"):
        sidecar = env["inbox"] / STATE / f"{name}.source.json"
        sidecar.write_text(json.dumps(json.loads(sidecar.read_text()) | {"labelled": "official"}))
    _refused(env, "AK: house.json prints unofficial results, but its record says official")
    # The record alone says official, so only the printed status stops an attestation.
    _refused(env, "AK: house.json prints unofficial results, but its record says official", certified=True)
    assert env["parsed"] == []


@pytest.mark.parametrize(
    ("printed", "recorded"),
    [("Official Results", "unofficial"), ("Official Results", "unknown"), ("Unofficial Results", "unknown")],
)
def test_any_difference_between_printed_and_recorded_status_is_refused(
    env: dict, printed: str, recorded: str
) -> None:
    _both(env, house={"status": printed}, senate={"status": printed}, labelled=recorded)
    word = printed.split()[0].lower()
    _refused(env, f"AK: house.json prints {word} results, but its record says {recorded}")


@pytest.mark.parametrize(
    ("printed", "recorded"), [("Official Results", "official"), ("Unofficial", "unofficial")]
)
def test_a_printed_status_that_agrees_with_the_record_is_captured(
    env: dict, printed: str, recorded: str
) -> None:
    _both(env, house={"status": printed}, senate={"status": printed}, labelled=recorded)
    report = _run(env)
    assert not report["failures"] and report["states"][STATE]["labelled"] == recorded


def test_an_attestation_is_accepted_when_file_and_record_both_say_official(env: dict) -> None:
    _both(
        env, house={"status": "Official Results"}, senate={"status": "Official Results"}, labelled="official"
    )
    report = _run(env, certified=True)
    assert not report["failures"] and report["states"][STATE]["certification_evidence"] == EVIDENCE


def test_an_attestation_is_refused_when_file_and_record_both_say_unofficial(env: dict) -> None:
    _both(env, house={"status": "Unofficial"}, senate={"status": "Unofficial"}, labelled="unofficial")
    _refused(env, "AK: release labels itself unofficial; refusing --certified", certified=True)
    assert env["read"] == []


def test_a_file_without_a_printed_year_is_refused_when_the_state_has_a_reader(env: dict) -> None:
    _both(env, house={"election_date": "2026-11-03"}, labelled="official")
    senate = env["inbox"] / STATE / "senate.json"
    senate.write_text(json.dumps(_page(year=None)))
    _refused(env, "AK: senate.json prints no election year where this layout normally does")
    assert env["read"] == [["house.json"], ["senate.json"]]


def test_a_file_without_a_printed_status_is_not_checked_for_its_label(env: dict) -> None:
    _both(env, labelled="unknown")
    report = _run(env)
    assert not report["failures"] and report["seats"] == 2


def test_a_state_without_a_reader_is_not_checked(env: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(se.PRINTED_FACTS, STATE)
    stale = {"election_date": "2024-11-05", "status": "Unofficial Results"}
    _both(env, house=stale, senate=stale, labelled="official")
    report = _run(env, certified=True)
    assert not report["failures"] and report["seats"] == 2 and env["read"] == []


def test_a_reader_that_does_not_know_the_file_fails_the_state(env: dict) -> None:
    _both(env)
    (env["inbox"] / STATE / "house.json").write_text(json.dumps({"rows": []}))
    _refused(env, "ValueError: AK: house.json is not a results page")
    assert env["parsed"] == []


def test_the_reader_gets_the_support_files_the_parser_gets(env: dict) -> None:
    _both(env)
    _put(env["inbox"], "rounds.json", {"rounds": []}, role="support")
    report = _run(env)
    assert not report["failures"]
    assert env["read"] == env["parsed"] == [["house.json", "rounds.json"], ["senate.json", "rounds.json"]]


def _fetcher(labelled: str, **page: object):
    def fetch(dest: Path) -> list[state_fetchers.FetchedRelease]:
        out = []
        for name, content in (("house.json", _page("us_house", 0)), ("senate.json", _page())):
            path = dest / name
            path.write_text(json.dumps(content | page))
            url, now = f"https://example.gov/files/{name}", datetime.now(UTC).isoformat()
            out.append(state_fetchers.FetchedRelease(STATE, path, url, now, labelled))
        return out

    return fetch


def test_a_fetched_release_is_checked_against_the_label_its_fetcher_read(
    env: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fetched(labelled: str, **page: object) -> dict:
        monkeypatch.setitem(state_fetchers.FETCHERS, STATE, _fetcher(labelled, **page))
        return _run(env, states=(STATE,))

    with pytest.raises(
        SystemExit, match="house.json prints unofficial results, but its record says official"
    ):
        fetched("official", status="Unofficial Results")
    with pytest.raises(SystemExit, match="house.json prints election year 2024"):
        fetched("unknown", election_date="2024-11-05")
    report = fetched("unofficial", status="Unofficial Results")
    assert not report["failures"] and not report["states"][STATE]["manual_download"]


# ---------------------------------------------------------------- the 2024 rehearsal


def test_the_rehearsal_requires_the_2024_year_where_a_reader_prints_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(se.PRINTED_FACTS, STATE, _reader([]))
    old = tmp_path / "old.json"
    old.write_text(json.dumps(_page(year=2024)))
    new = tmp_path / "new.json"
    new.write_text(json.dumps(_page(year=2026)))
    undated = tmp_path / "undated.json"
    undated.write_text(json.dumps(_page(year=None, status="Official Results")))
    other = tmp_path / "other.json"
    other.write_text(json.dumps({"rows": []}))
    assert rehearsal.REHEARSAL_YEAR == 2024
    check = rehearsal.printed_year_check
    assert check(STATE, [old]) == {"files": ["old.json"], "passed": True, "election_years": [2024]}
    assert check(STATE, [new]) == {"files": ["new.json"], "passed": False, "election_years": [2026]}
    assert check(STATE, [undated]) is None
    assert check(STATE, [other]) == {
        "files": ["other.json"],
        "passed": False,
        "error": "AK: other.json is not a results page",
    }
    monkeypatch.delitem(se.PRINTED_FACTS, STATE)
    assert check(STATE, [new]) is None


def test_a_partial_rerun_keeps_the_other_states_in_the_summary(tmp_path: Path) -> None:
    first, second, third = list(rehearsal.STATES)[:3]
    path = tmp_path / "summary.json"
    merged = rehearsal.merged_summary(path, "2026-12-21", {third: {"n": 1}, first: {"n": 1}})
    assert merged == {"as_of": "2026-12-21", "states": {first: {"n": 1}, third: {"n": 1}}}
    assert list(merged["states"]) == [first, third]
    path.write_text(json.dumps(merged))
    merged = rehearsal.merged_summary(path, "2026-12-21", {second: {"n": 2}, third: {"n": 2}})
    assert merged["states"] == {first: {"n": 1}, second: {"n": 2}, third: {"n": 2}}
    assert list(merged["states"]) == [first, second, third]
    with pytest.raises(SystemExit, match="not a rehearsal summary for 2026-12-22"):
        rehearsal.merged_summary(path, "2026-12-22", {first: {"n": 3}})


@pytest.fixture
def rehearsal_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty working directory with what ``main`` reads: two configured states, their
    2024 files, the certified 2024 returns and a 50-state catalog. Nothing is the repository's."""
    states = {
        s: {"access": "automated_ok", "files": ["page_*.json"], "source": f"https://example.gov/{s}/2024"}
        for s in (STATE, "SD")
    }
    monkeypatch.setattr(rehearsal, "STATES", states)
    for state in states:

        def parse(paths: list[Path], state: str = state) -> pd.DataFrame:
            return pd.DataFrame([_row(json.loads(paths[0].read_text())) | {"state_po": state}])

        monkeypatch.setitem(se.PARSERS, state, parse)
        monkeypatch.setitem(se.PRINTED_FACTS, state, _reader([]))
        folder = tmp_path / "in" / state
        folder.mkdir(parents=True)
        (folder / "page_senate.json").write_text(json.dumps(_page(year=2024)))
    (tmp_path / "data/gold").mkdir(parents=True)
    pd.DataFrame(
        {
            "state_po": list(states),
            "cycle": 2024,
            "office": "us_senate",
            "race_id": [f"2024_{s}_sen_gen" for s in states],
            "district_num": [None, None],
            "dem_votes": 6000.0,
            "rep_votes": 4000.0,
            "uncontested_flag": False,
        }
    ).to_parquet(tmp_path / "data/gold/race_results.parquet")
    every = sorted(set(results_sources.STATES) - {"DC", "PR"})
    catalog = pd.DataFrame(
        {
            "state_po": every,
            "primary_url": "https://example.gov/results",
            "fallback_url": "https://example.gov/archive",
            "extraction_status": "manual_review_pending",
            "certification_evidence": "state canvass",
        }
    )
    (tmp_path / "data/reference").mkdir(parents=True)
    catalog.to_csv(tmp_path / results_sources.CATALOG, index=False)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _rehearse(*states: str) -> tuple[dict, pd.Series]:
    args = ["--input-dir", "in", "--as-of", "2026-12-21"]
    assert rehearsal.main(args + (["--states", *states] if states else [])) == 0
    summary = json.loads(Path("reports/extraction_rehearsal_2026-12-21/summary.json").read_text())
    status = pd.read_csv(results_sources.CATALOG, dtype=str).set_index("state_po")["extraction_status"]
    return summary, status


def test_a_partial_rehearsal_rerun_updates_only_its_states(rehearsal_dir: Path) -> None:
    summary, status = _rehearse()
    assert list(summary["states"]) == [STATE, "SD"]
    assert all(entry["reconciliation"]["passed"] for entry in summary["states"].values())
    assert status[STATE] == status["SD"] == "parser_tested_2024"
    before = summary["states"][STATE]
    # The second state's file now prints another election's year: rerun that state only.
    (rehearsal_dir / "in/SD/page_senate.json").write_text(json.dumps(_page(year=2026)))
    summary, status = _rehearse("SD")
    assert list(summary["states"]) == [STATE, "SD"] and summary["states"][STATE] == before
    failed = summary["states"]["SD"]
    assert failed["reconciliation"]["status_counts"] == {"exact": 1}
    assert not failed["reconciliation"]["passed"]
    assert failed["printed_election_year"] == [
        {"files": ["page_senate.json"], "passed": False, "election_years": [2026]}
    ]
    readme = Path("reports/extraction_rehearsal_2026-12-21/README.md").read_text()
    assert f"| {STATE} | automated_ok | passed" in readme
    assert "| SD | automated_ok | FAILED" in readme and "does not print 2024" in readme


def test_a_failed_year_check_does_not_mark_the_parser_tested(rehearsal_dir: Path) -> None:
    (rehearsal_dir / "in/SD/page_senate.json").write_text(json.dumps(_page(year=2026)))
    summary, status = _rehearse()
    assert summary["states"][STATE]["printed_election_year"][0]["passed"]
    assert status[STATE] == "parser_tested_2024" and status["SD"] == "manual_review_pending"


def test_a_rehearsal_does_not_raise_the_status_of_a_cross_checked_state() -> None:
    """Their 2024 file has another layout than the 2026 one, so passing on it proves less."""
    catalog = results_sources.load_catalog()
    checked = catalog.loc[catalog.extraction_status.eq("parser_cross_checked_2026"), "state_po"]
    rehearsed = [state for state in checked if state in rehearsal.STATES]
    assert {"AZ", "NV"} <= set(rehearsed)
    assert [s for s in rehearsed if rehearsal.STATES[s].get("tests_2026_source", True)] == []

"""Inbox sidecar ``role`` and ``supports``: a support file goes to the parser with each results
file, or with the one it names, only in a state whose parser takes one (no network)."""

from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data import state_fetchers

SPEC = importlib.util.spec_from_file_location("capture_daily", Path("scripts/capture_daily.py"))
assert SPEC and SPEC.loader
capture_daily = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(capture_daily)

TODAY = datetime.now(UTC).date().isoformat()
STATE = "CT"  # any state whose release is a votes file plus a separate name lookup
PLAIN = "NJ"  # any state whose parser reads every file it is given as results
NAMES = {"c1": "D", "c2": "R", "c3": "G"}
HOUSE = {"office": "us_house", "district_num": 1, "votes": {"c1": 450, "c2": 500, "c3": 50}}
SENATE = {"office": "us_senate", "district_num": None, "votes": {"c1": 6000, "c2": 4000}}


def _put(inbox: Path, name: str, content: dict, *, state: str = STATE, **sidecar: object) -> Path:
    """A hand-downloaded file with its source record; extra sidecar fields are passed through."""
    folder = inbox / state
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


def _parser(calls: list[list[str]]):
    """A stand-in parser that needs exactly one votes file and the name lookup beside it."""

    def parse(paths: list[Path]) -> pd.DataFrame:
        calls.append([path.name for path in paths])
        votes = [path for path in paths if path.name.startswith("votes_")]
        lookup = [path for path in paths if path.name == "names.json"]
        if len(votes) != 1 or len(lookup) != 1 or len(paths) != 2:
            raise ValueError("needs one votes file and the name lookup")
        parties, contest = json.loads(lookup[0].read_text()), json.loads(votes[0].read_text())
        rows = pd.DataFrame(
            {"party": [parties[c] for c in contest["votes"]], "votes": contest["votes"].values()}
        )
        return pd.DataFrame(
            [
                se.from_candidates(
                    rows, state_po=STATE, office=contest["office"], district_num=contest["district_num"]
                )
            ]
        )

    return parse


def _plain_parser(calls: list[list[str]]):
    """A stand-in parser that reads every path as a results file, one contest in each."""

    def parse(paths: list[Path]) -> pd.DataFrame:
        calls.append([path.name for path in paths])
        rows = []
        for path in paths:
            contest = json.loads(path.read_text())
            votes = pd.DataFrame({"party": list(contest["votes"]), "votes": contest["votes"].values()})
            rows.append(
                se.from_candidates(
                    votes, state_po=PLAIN, office=contest["office"], district_num=contest["district_num"]
                )
            )
        return pd.DataFrame(rows)

    return parse


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    calls: list[list[str]] = []
    monkeypatch.setitem(se.PARSERS, STATE, _parser(calls))
    monkeypatch.setitem(se.PARSERS, PLAIN, _plain_parser(calls))
    for state in (STATE, PLAIN):
        monkeypatch.delitem(se.PRINTED_FACTS, state, raising=False)
        monkeypatch.delitem(state_fetchers.FETCHERS, state, raising=False)
    catalog = pd.DataFrame({"state_po": [STATE, PLAIN], "extraction_status": "parser_tested_2024"})
    monkeypatch.setattr(capture_daily.results_sources, "load_catalog", lambda: catalog)
    universe = tmp_path / "seats.csv"
    pd.DataFrame(
        {
            "state_po": [STATE, STATE, PLAIN, PLAIN],
            "office": ["us_senate", "us_house", "us_senate", "us_house"],
            "geography_id": [
                "state:09",
                "state:09|district:cong_01",
                "state:34",
                "state:34|district:cong_01",
            ],
            "district_num": [None, 1, None, 1],
        }
    ).to_csv(universe, index=False)
    return {
        "calls": calls,
        "inbox": tmp_path / "inbox",
        "run": {
            "ledger_dir": tmp_path / "ledger",
            "evidence_dir": tmp_path / "evidence",
            "report_dir": tmp_path / "reports",
            "universe": universe,
        },
    }


def test_a_file_without_a_role_is_a_results_file(tmp_path: Path) -> None:
    _put(tmp_path, "votes_senate.json", SENATE)
    (release,) = capture_daily.inbox_releases(tmp_path, STATE)
    assert release.role == "results"
    assert (release.state_po, release.path.name, release.labelled) == (STATE, "votes_senate.json", "unknown")
    assert release.source_url == "https://example.gov/files/votes_senate.json"


def test_an_explicit_role_is_passed_on_in_the_release(tmp_path: Path) -> None:
    _put(tmp_path, "names.json", NAMES, role="support")
    _put(tmp_path, "votes_senate.json", SENATE, role="results")
    releases = capture_daily.inbox_releases(tmp_path, STATE)
    assert [(r.path.name, r.role) for r in releases] == [
        ("names.json", "support"),
        ("votes_senate.json", "results"),
    ]


@pytest.mark.parametrize("role", ["lookup", "Support", "results ", "", None, 1, ["support"], {"support": 1}])
def test_any_other_role_is_rejected(tmp_path: Path, role: object) -> None:
    _put(tmp_path, "votes_senate.json", SENATE)
    _put(tmp_path, "names.json", NAMES, role=role)
    with pytest.raises(ValueError, match="CT: names.json.source.json role must be results or support"):
        capture_daily.inbox_releases(tmp_path, STATE)


@pytest.mark.parametrize("labelled", ["certified", "", None, ["official"], {"official": 1}])
def test_any_other_label_is_rejected(tmp_path: Path, labelled: object) -> None:
    _put(tmp_path, "votes_senate.json", SENATE, labelled=labelled)
    with pytest.raises(ValueError, match="CT: votes_senate.json.source.json labelled must be official, un"):
        capture_daily.inbox_releases(tmp_path, STATE)


def test_the_states_whose_parser_takes_a_support_file_are_declared() -> None:
    # Alaska's and Maine's ranked-choice reports, Connecticut's name lookup and Rhode Island's
    # election record arrive through the inbox; the Arkansas, Idaho and North Dakota fetchers
    # each return a release with role support.
    assert capture_daily.SUPPORT_FILE_STATES == {"AK", "AR", "CT", "ID", "ME", "ND", "RI"}
    assert capture_daily.SUPPORT_FILE_STATES <= set(se.PARSERS)
    assert {"AR", "ID", "ND"} <= set(state_fetchers.FETCHERS)


def _release(state: str, name: str, role: str) -> state_fetchers.FetchedRelease:
    url = f"https://example.gov/files/{name}"
    return state_fetchers.FetchedRelease(state, Path(name), url, "2026-11-25T06:56:49+00:00", "unknown", role)


@pytest.mark.parametrize("state", sorted(capture_daily.SUPPORT_FILE_STATES))
def test_a_declared_state_may_have_support_files(state: str) -> None:
    capture_daily.check_roles(
        state, [_release(state, "votes.json", "results"), _release(state, "names.json", "support")]
    )


@pytest.mark.parametrize("state", ["NJ", "MA", "SD", "MO"])
def test_a_support_file_is_refused_where_the_parser_takes_none(state: str) -> None:
    releases = [_release(state, "house.pdf", "results"), _release(state, "senate.pdf", "support")]
    with pytest.raises(
        ValueError, match=f"{state}: senate.pdf has role support, but the {state} parser takes"
    ):
        capture_daily.check_roles(state, releases)
    capture_daily.check_roles(state, [_release(state, "house.pdf", "results")])


def test_a_state_needs_a_results_file() -> None:
    with pytest.raises(ValueError, match=r"CT: only support files \(names.json\); no results file to read"):
        capture_daily.check_roles(STATE, [_release(STATE, "names.json", "support")])
    with pytest.raises(ValueError, match="CT: no file; no results file to read"):
        capture_daily.check_roles(STATE, [])


def test_a_results_file_marked_support_is_not_parsed_under_another_files_source(env: dict) -> None:
    # Without the declared set the second file is read as results with the first: two
    # seats captured, both citing the first file's URL.
    _put(env["inbox"], "votes_house.json", HOUSE, state=PLAIN)
    _put(env["inbox"], "votes_senate.json", SENATE, state=PLAIN, role="support")
    with pytest.raises(SystemExit, match="nothing captured.*NJ: votes_senate.json has role support, but"):
        capture_daily.run(
            states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=env["inbox"], **env["run"]
        )
    assert env["calls"] == [] and not env["run"]["ledger_dir"].exists()


def test_a_fetched_support_file_is_refused_where_the_parser_takes_none(
    env: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fetch(dest: Path) -> list[state_fetchers.FetchedRelease]:
        out = []
        for name, content, role in (("house.json", HOUSE, "results"), ("senate.json", SENATE, "support")):
            (dest / name).write_text(json.dumps(content))
            now = datetime.now(UTC).isoformat()
            out.append(
                state_fetchers.FetchedRelease(
                    PLAIN, dest / name, f"https://example.gov/files/{name}", now, "unknown", role
                )
            )
        return out

    monkeypatch.setitem(state_fetchers.FETCHERS, PLAIN, fetch)
    with pytest.raises(SystemExit, match="nothing captured.*NJ: senate.json has role support, but"):
        capture_daily.run(states=[PLAIN], certified={}, dry_run=False, observed_on=TODAY, **env["run"])
    assert env["calls"] == []


def test_every_file_of_a_plain_state_is_captured_under_its_own_source(env: dict) -> None:
    _put(env["inbox"], "votes_house.json", HOUSE, state=PLAIN)
    _put(env["inbox"], "votes_senate.json", SENATE, state=PLAIN)
    report = capture_daily.run(
        states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=env["inbox"], **env["run"]
    )
    assert not report["failures"] and report["states"][PLAIN]["seats"] == 2
    assert env["calls"] == [["votes_house.json"], ["votes_senate.json"]]
    snap = pd.read_csv(env["run"]["ledger_dir"] / f"snapshot={TODAY}.csv").set_index("office")
    assert snap.loc["us_house", "source_url"] == "https://example.gov/files/votes_house.json"
    assert snap.loc["us_senate", "source_url"] == "https://example.gov/files/votes_senate.json"


def test_a_support_file_goes_to_the_parser_with_each_results_file(env: dict) -> None:
    _put(env["inbox"], "names.json", NAMES, role="support")
    _put(env["inbox"], "votes_house.json", HOUSE)
    _put(env["inbox"], "votes_senate.json", SENATE)
    report = capture_daily.run(
        states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=env["inbox"], **env["run"]
    )
    # One extraction per results file, each with the lookup beside it; never the lookup alone.
    assert env["calls"] == [["votes_house.json", "names.json"], ["votes_senate.json", "names.json"]]
    assert not report["failures"] and report["seats"] == 2
    state = report["states"][STATE]
    assert state["manual_download"] and state["seats"] == 2
    # The support file is preserved as evidence with the others ...
    assert [r["source_url"].rsplit("/", 1)[1] for r in state["releases"]] == [
        "names.json",
        "votes_house.json",
        "votes_senate.json",
    ]
    assert all(r["sha256"] for r in state["releases"])
    for name in ("names.json", "votes_house.json", "votes_senate.json"):
        assert len(list(env["run"]["evidence_dir"].rglob(name))) == 1
    # ... but every captured row names the results file it came from.
    snap = pd.read_csv(env["run"]["ledger_dir"] / f"snapshot={TODAY}.csv").set_index("office")
    assert snap.loc["us_house", "source_url"] == "https://example.gov/files/votes_house.json"
    assert snap.loc["us_senate", "source_url"] == "https://example.gov/files/votes_senate.json"
    assert (snap.loc["us_house", "dem_votes"], snap.loc["us_house", "rep_votes"]) == (450, 500)
    assert (snap.loc["us_senate", "dem_votes"], snap.loc["us_senate", "rep_votes"]) == (6000, 4000)
    assert int(snap.loc["us_house", "other_votes"]) == 50


def test_a_support_file_that_names_one_results_file_goes_with_it_alone(
    env: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = env["calls"]

    def parse(paths: list[Path]) -> pd.DataFrame:
        """The House file needs the lookup beside it; the Senate file has to come without it."""
        calls.append([path.name for path in paths])
        contest = json.loads(paths[0].read_text())
        if (contest["office"] == "us_house") != (len(paths) == 2):
            raise ValueError("a file has the other's support file, or lacks its own")
        votes = pd.DataFrame(
            {"party": [NAMES[c] for c in contest["votes"]], "votes": contest["votes"].values()}
        )
        office, district = contest["office"], contest["district_num"]
        return pd.DataFrame([se.from_candidates(votes, state_po=STATE, office=office, district_num=district)])

    monkeypatch.setitem(se.PARSERS, STATE, parse)
    seen: list[list[str]] = []

    def facts(paths: list[Path]) -> dict[str, object]:
        seen.append([path.name for path in paths])
        return {"election_years": {2026}}

    monkeypatch.setitem(se.PRINTED_FACTS, STATE, facts)
    _put(env["inbox"], "votes_house.json", HOUSE)
    _put(env["inbox"], "votes_senate.json", SENATE)
    report_file = _put(env["inbox"], "report.json", NAMES, role="support", supports="votes_house.json")

    def run(day: str) -> dict:
        return capture_daily.run(
            states=[], certified={}, dry_run=False, observed_on=day, inbox=env["inbox"], **env["run"]
        )

    report = run(TODAY)
    assert not report["failures"] and report["seats"] == 2
    assert calls == seen == [["votes_house.json", "report.json"], ["votes_senate.json"]]
    # It is evidence like the others, and the row names the results file.
    assert len(report["states"][STATE]["releases"]) == 3
    snap = pd.read_csv(env["run"]["ledger_dir"] / f"snapshot={TODAY}.csv").set_index("office")
    assert snap.loc["us_house", "source_url"] == "https://example.gov/files/votes_house.json"

    # Without the key it goes with every results file, and this parser refuses the Senate one.
    sidecar = report_file.with_name("report.json.source.json")
    record = json.loads(sidecar.read_text())
    del record["supports"]
    sidecar.write_text(json.dumps(record))
    with pytest.raises(SystemExit, match="nothing captured.*a file has the other's support file"):
        run("2099-01-01")


@pytest.mark.parametrize(
    ("sidecars", "message"),
    [
        (
            {"names.json": {"role": "support", "supports": "votes_hose.json"}},
            "supports 'votes_hose.json', which",
        ),
        (
            {"names.json": {"role": "support", "supports": "names.json"}},
            "supports 'names.json', which is not",
        ),
        ({"names.json": {"role": "support", "supports": ""}}, "supports '', which is not one of"),
        ({"names.json": {"role": "support", "supports": None}}, "supports None, which is not one of"),
        ({"names.json": {"role": "support", "supports": ["votes_house.json"]}}, r"supports \['votes_house"),
        (
            {"names.json": {"role": "support"}, "votes_senate.json": {"supports": "votes_house.json"}},
            "votes_senate.json.source.json has supports, but its role is not support",
        ),
    ],
)
def test_supports_must_name_a_results_file_of_the_state(env: dict, sidecars: dict, message: str) -> None:
    contents = {"names.json": NAMES, "votes_house.json": HOUSE, "votes_senate.json": SENATE}
    for name, content in contents.items():
        _put(env["inbox"], name, content, **sidecars.get(name, {}))
    with pytest.raises(SystemExit, match=f"nothing captured.*ValueError: CT: .*{message}"):
        capture_daily.run(
            states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=env["inbox"], **env["run"]
        )
    assert env["calls"] == []


def test_without_the_support_role_each_file_is_parsed_on_its_own(env: dict) -> None:
    _put(env["inbox"], "names.json", NAMES)  # role left out: taken for a results file
    _put(env["inbox"], "votes_senate.json", SENATE)
    with pytest.raises(SystemExit, match="nothing captured.*needs one votes file and the name lookup"):
        capture_daily.run(
            states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=env["inbox"], **env["run"]
        )
    assert env["calls"] == [["names.json"]]
    assert not env["run"]["ledger_dir"].exists()


def test_a_support_file_alone_captures_nothing(env: dict) -> None:
    _put(env["inbox"], "names.json", NAMES, role="support")
    with pytest.raises(
        SystemExit, match=r"nothing captured.*ValueError: CT: only support files \(names.json\); no results"
    ):
        capture_daily.run(
            states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=env["inbox"], **env["run"]
        )
    assert env["calls"] == []


@pytest.mark.parametrize("leftover", [".DS_Store", "votes_senate.json.source.json"])
def test_an_inbox_folder_with_no_file_to_read_says_so(env: dict, leftover: str) -> None:
    # The state has no fetcher to fall back on (the fixture removes any).
    folder = env["inbox"] / STATE
    folder.mkdir(parents=True)
    (folder / leftover).write_text("{}")
    with pytest.raises(
        SystemExit, match="nothing captured.*ValueError: CT: the inbox folder holds no file to read and"
    ):
        capture_daily.run(
            states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=env["inbox"], **env["run"]
        )
    assert env["calls"] == []


def test_an_inbox_folder_with_no_file_to_read_does_not_lose_the_other_states(env: dict) -> None:
    (env["inbox"] / STATE).mkdir(parents=True)
    (env["inbox"] / STATE / ".DS_Store").write_text("")
    _put(env["inbox"], "votes_house.json", HOUSE, state=PLAIN)
    _put(env["inbox"], "votes_senate.json", SENATE, state=PLAIN)
    report = capture_daily.run(
        states=[], certified={}, dry_run=False, observed_on=TODAY, inbox=env["inbox"], **env["run"]
    )
    assert set(report["states"]) == {PLAIN}
    assert report["failures"] == {
        STATE: "ValueError: CT: the inbox folder holds no file to read and the state has no fetcher"
    }

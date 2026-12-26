#!/usr/bin/env python
"""One command for the day's results capture: fetch, preserve, extract, capture once.

    python scripts/capture_daily.py --dry-run          # everything except the ledger write
    python scripts/capture_daily.py                     # today's UTC observation
    python scripts/capture_daily.py --certified NC=https://www.ncsbe.gov/...certification

For every state with a registered fetcher (``data/state_fetchers.py`` and
``data/state_layouts/``: an honest download and a parser that is either proven against
2024 certified results or, where the 2026 layout is new, cross-checked against the
state's own summary; the report names which) this downloads the official release,
preserves it with its retrieval time and checksum (``results_sources.preserve_source``),
extracts every U.S. House and Senate race, checks the state's races against the frozen
universe, and compiles ONE snapshot for the UTC day. The ledger takes one observation per
UTC day, so all states go into the same capture; the run refuses before fetching if the
day's slot is already taken. Where a state's layout has a reader for what the file prints
about itself, a file that prints another election year, or a status other than the one
recorded for it, is refused before it is read.

Certification is never inferred. A state is marked certified only when the operator
passes ``--certified STATE=<URL of the certification evidence>``, and never when the
release labels itself unofficial, unless the operator accepted the label and every contest
still has the votes listed in ``data/reference/accepted_labels_2026.csv``. An accepted
attestation is written to ``data/reference/certifications_2026.csv`` and applied to every
later capture, because the ledger reads a certified seat that later appears uncertified as
a revocation. To revoke, remove the state's row from that file and say why in the commit. A seat listed
in ``data/reference/unresolved_seats_2026.csv`` (a pending recount or court case) is captured as
unresolved, so certifying its state does not make that seat scoreable.
An operator may record a reviewed attestation before the next free daily slot, leaving
``first_captured_on`` blank; only a successful capture fills that date.

The run writes ``reports/captures/capture_<date>.json``,
the committed index of what the git-ignored ledger now holds. A state that fails (blocked,
changed layout, incomplete) is reported and left out; the others are still captured.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, "src")

from election_prediction import build_results_2026  # noqa: E402
from election_prediction.data import (  # noqa: E402
    results_2026,
    results_sources,
    state_fetchers,
    state_layouts,  # noqa: E402,F401  (registers the changed-layout states)
    state_parsers,  # noqa: E402,F401  (registers parsers)
)
from election_prediction.data import state_extraction as se  # noqa: E402
from election_prediction.data.manifest import sha256_file  # noqa: E402

UNIVERSE = Path("reports/refresh_2026-10-29/projection_seats.csv")
#: The election the frozen universe describes: a release that prints another year is refused.
ELECTION_YEAR = 2026
REPORT_DIR = Path("reports/captures")
ATTESTATIONS = Path("data/reference/certifications_2026.csv")
ATTESTATION_COLUMNS = ["state_po", "certification_evidence", "first_captured_on"]
UNRESOLVED = Path("data/reference/unresolved_seats_2026.csv")
#: States whose release still calls itself unofficial after a certification that the operator
#: accepts, with the party totals of every contest on that day. Other totals are refused.
ACCEPTED_LABELS = Path("data/reference/accepted_labels_2026.csv")
VOTE_COLUMNS = ["dem_votes", "rep_votes", "other_votes"]
ACCEPTED_LABEL_COLUMNS = ["state_po", "office", "district_num", *VOTE_COLUMNS, "reason"]
UNOPPOSED = Path("data/reference/unopposed_seats_2026.csv")
UNOPPOSED_COLUMNS = ["state_po", "office", "district_num", "winner_party", "evidence_url"]
INBOX = Path("data/raw/manual_inbox")
#: States whose parser reads a file that carries no results of its own beside each results
#: file: Alaska's ranked-choice round report, the Arkansas and North Dakota contest and
#: party lookups, Connecticut's name lookup, the Idaho and Rhode Island election records
#: (and Rhode Island's federal contests by city and town, if filed), Maine's ranked-choice
#: summary report. Every other parser reads each path it is given as results, so a
#: ``support`` role there is refused.
SUPPORT_FILE_STATES = frozenset({"AK", "AR", "CT", "ID", "ME", "ND", "RI"})


def load_unopposed(path: Path | None) -> pd.DataFrame:
    """Seats won without a contest on the ballot, so no results file lists them."""
    if path is None or not path.is_file():
        return pd.DataFrame(columns=UNOPPOSED_COLUMNS)
    frame = pd.read_csv(path, dtype=str).fillna("")
    if list(frame.columns) != UNOPPOSED_COLUMNS:
        raise SystemExit(f"{path}: expected columns {UNOPPOSED_COLUMNS}")
    if not frame.office.isin({"us_house", "us_senate"}).all():
        raise SystemExit(f"{path}: office must be us_house or us_senate")
    if not frame.winner_party.isin({"DEMOCRAT", "REPUBLICAN", "OTHER"}).all():
        raise SystemExit(f"{path}: winner_party must be DEMOCRAT, REPUBLICAN or OTHER")
    if not frame.evidence_url.str.startswith("https://").all():
        raise SystemExit(f"{path}: each row needs an https evidence URL")
    return frame


def add_unopposed(extracted: pd.DataFrame, listed: pd.DataFrame, state: str) -> tuple[pd.DataFrame, list]:
    """Add a zero-vote row, with its winner, for each listed seat the release omits.

    A listed seat that the release does report is an error: the list is then wrong.
    """
    listed = listed[listed.state_po == state]
    if listed.empty:
        return extracted, []
    rows, added = [], []
    for row in listed.itertuples():
        district = None if row.office == "us_senate" else int(row.district_num)
        present = extracted.office.eq(row.office) & (
            extracted.district_num.isna() if district is None else extracted.district_num.eq(district)
        )
        if present.any():
            raise ValueError(f"{state}: {row.office} {row.district_num} is listed unopposed but has results")
        rows.append(
            {
                "state_po": state,
                "district_num": district,
                "office": row.office,
                "dem_votes": 0,
                "rep_votes": 0,
                "other_votes": 0,
                "winner_party": row.winner_party,
            }
        )
        added.append({"office": row.office, "district_num": district, "winner_party": row.winner_party})
    out = pd.concat([extracted, pd.DataFrame(rows)], ignore_index=True)
    out["district_num"] = out["district_num"].astype("Int64")
    return out, added


def inbox_releases(inbox: Path | None, state: str) -> list[state_fetchers.FetchedRelease]:
    """Releases an operator downloaded by hand for a state whose site refuses the client.

    ``<inbox>/<STATE>/<file>`` must sit beside ``<file>.source.json`` holding ``source_url``
    (https), ``retrieved_at`` (with a time zone) and ``labelled`` (official, unofficial or
    unknown): the operator's record of where and when the file was downloaded. An optional
    ``role`` of ``support`` marks a file that carries no results of its own and is passed
    alongside every results file of the state (a name lookup, a ranked-choice round report);
    only a state in ``SUPPORT_FILE_STATES`` may have one (``check_roles``). A support file
    that belongs to one results file names it under ``supports`` (``supported_files``).
    """
    folder = inbox / state if inbox else None
    if folder is None or not folder.is_dir():
        return []
    out = []
    for path in sorted(p for p in folder.iterdir() if p.is_file() and not p.name.endswith(".source.json")):
        if path.name.startswith("."):
            continue
        sidecar = path.with_name(path.name + ".source.json")
        if not sidecar.is_file():
            raise ValueError(f"{state}: {path.name} has no .source.json beside it")
        meta = json.loads(sidecar.read_text())
        if not str(meta.get("source_url", "")).startswith("https://"):
            raise ValueError(f"{state}: {sidecar.name} needs an https source_url")
        labelled = meta.get("labelled")
        if not isinstance(labelled, str) or labelled not in {"official", "unofficial", "unknown"}:
            raise ValueError(f"{state}: {sidecar.name} labelled must be official, unofficial or unknown")
        role = meta.get("role", "results")
        if not isinstance(role, str) or role not in {"results", "support"}:
            raise ValueError(f"{state}: {sidecar.name} role must be results or support")
        out.append(
            state_fetchers.FetchedRelease(
                state, path, meta["source_url"], meta["retrieved_at"], meta["labelled"], role
            )
        )
    return out


def check_roles(state: str, releases: list[state_fetchers.FetchedRelease]) -> None:
    """Refuse a support file where the parser takes none, and a state left without results.

    ``support`` only groups files: it relies on the state's parser telling the support
    file apart from the results file beside it, which the parsers of
    ``SUPPORT_FILE_STATES`` do. Any other parser would read a file so marked as results,
    under the source of the file it was passed with.
    """
    support = [r.path.name for r in releases if r.role == "support"]
    if support and state not in SUPPORT_FILE_STATES:
        raise ValueError(
            f"{state}: {', '.join(support)} has role support, but the {state} parser takes no support "
            f"file (only {', '.join(sorted(SUPPORT_FILE_STATES))} do)"
        )
    if len(support) == len(releases):
        held = f"only support files ({', '.join(support)})" if support else "no file"
        raise ValueError(f"{state}: {held}; no results file to read")


def supported_files(state: str, releases: list[state_fetchers.FetchedRelease]) -> dict[str, str]:
    """The support files of an inbox folder that belong to one results file: its name by theirs.

    Where a state's results come as one file per contest, a support file may be about one of
    them only (Maine's ranked-choice report). The optional sidecar key ``supports`` then holds
    the name of that results file, and the parser gets the support file with it alone. A
    support file without the key goes with every results file.
    """
    results = {r.path.name for r in releases if r.role != "support"}
    named = {}
    for release in releases:
        sidecar = release.path.with_name(release.path.name + ".source.json")
        meta = json.loads(sidecar.read_text())
        if "supports" not in meta:
            continue
        only = meta["supports"]
        if release.role != "support":
            raise ValueError(f"{state}: {sidecar.name} has supports, but its role is not support")
        if not isinstance(only, str) or only not in results:
            raise ValueError(
                f"{state}: {sidecar.name} supports {only!r}, which is not one of the state's results files "
                f"({', '.join(sorted(results))})"
            )
        named[release.path.name] = only
    return named


def check_printed_facts(state: str, release: state_fetchers.FetchedRelease, paths: list[Path]) -> None:
    """Refuse a results file that prints another election year or another status than recorded.

    ``paths`` are the files the parser gets: the results file first, then the support files
    that go with it. This relies on the state's printed-facts reader
    (``state_extraction.register_printed_facts``); a state without one is not checked. A
    state with one has a layout that prints its election date, so a file in which the
    reader finds no year is refused too: otherwise one file of another year could ride in
    beside a good one. A file that prints no status word is not checked for its label. The
    recorded label is the inbox sidecar's ``labelled`` or, for a fetched release, the label
    its fetcher read.
    """
    facts = se.printed_facts(state, paths)
    years = facts.get("election_years")
    if years is None and state in se.PRINTED_FACTS:
        raise ValueError(
            f"{state}: {release.path.name} prints no election year where this layout normally does; "
            f"the capture takes only a file that prints {ELECTION_YEAR}"
        )
    if years is not None and years != {ELECTION_YEAR}:
        printed = ", ".join(str(y) for y in sorted(years))
        raise ValueError(
            f"{state}: {release.path.name} prints election year {printed}; the capture takes only a "
            f"file that prints {ELECTION_YEAR} and no other year"
        )
    label = facts.get("label")
    if label is not None and label != release.labelled:
        raise ValueError(
            f"{state}: {release.path.name} prints {label} results, but its record says {release.labelled}"
        )


def preserve_once(release: state_fetchers.FetchedRelease, evidence_dir: Path | None) -> Path:
    """Preserve a release, or return its existing manifest.

    A hand-downloaded file stays in the inbox and is read again on later days. Its bytes
    and retrieval time are unchanged, so it is already preserved: reuse that evidence.
    """
    directory = evidence_dir or results_sources.SOURCE_DIR
    stamp = (
        datetime.fromisoformat(release.retrieved_at.replace("Z", "+00:00"))
        .astimezone(UTC)
        .strftime("%Y%m%dT%H%M%S%fZ")
    )
    existing = (
        directory
        / f"state={release.state_po}"
        / f"retrieved={stamp}"
        / f"sha256={sha256_file(release.path)}"
        / f"{release.path.name}.source.json"
    )
    if existing.is_file():
        return existing
    return results_sources.preserve_source(
        release.path,
        state=release.state_po,
        url=release.source_url,
        retrieved_at=release.retrieved_at,
        directory=directory,
    )


def inbox_states(inbox: Path | None) -> list[str]:
    if inbox is None or not inbox.is_dir():
        return []
    return sorted(p.name for p in inbox.iterdir() if p.is_dir() and len(p.name) == 2 and any(p.iterdir()))


UNRESOLVED_COLUMNS = ["state_po", "office", "district_num", "reason", "evidence_url"]


def load_unresolved(path: Path | None) -> pd.DataFrame:
    """Seats whose outcome is not final (a pending recount or court case), one row per seat.

    A state can certify while one of its contests is still recounted or contested. Such a seat
    stays unscoreable: it is captured with ``outcome_resolved=False`` and no winner until
    its row is removed from this file.
    """
    if path is None or not path.is_file():
        return pd.DataFrame(columns=UNRESOLVED_COLUMNS)
    frame = pd.read_csv(path, dtype=str).fillna("")
    if list(frame.columns) != UNRESOLVED_COLUMNS:
        raise SystemExit(f"{path}: expected columns {UNRESOLVED_COLUMNS}")
    if not frame.office.isin({"us_house", "us_senate"}).all() or (frame.reason == "").any():
        raise SystemExit(f"{path}: each row needs office us_house or us_senate and a reason")
    if not frame.evidence_url.str.startswith("https://").all():
        raise SystemExit(f"{path}: each row needs an https evidence URL")
    return frame


def mark_unresolved(extracted: pd.DataFrame, pending: pd.DataFrame, state: str) -> tuple[pd.DataFrame, list]:
    """Apply the unresolved-seat list to one state's extracted races."""
    pending = pending[pending.state_po == state]
    if pending.empty:
        return extracted, []
    out = extracted.copy()
    if "outcome_resolved" not in out:
        out["outcome_resolved"] = True
    out["outcome_resolved"] = out["outcome_resolved"].fillna(True).astype(bool)
    marked = []
    for row in pending.itertuples():
        district = None if row.office == "us_senate" else int(row.district_num)
        hit = out.office.eq(row.office) & (
            out.district_num.isna() if district is None else out.district_num.eq(district)
        )
        if hit.sum() != 1:
            raise ValueError(f"{state}: unresolved seat {row.office} {row.district_num} not in the release")
        out.loc[hit, "outcome_resolved"] = False
        out.loc[hit, "winner_party"] = None
        marked.append({"office": row.office, "district_num": district, "reason": row.reason})
    return out, marked


def load_accepted_labels(path: Path | None) -> pd.DataFrame:
    """Contests of states certified although their release calls itself unofficial."""
    if path is None or not path.is_file():
        return pd.DataFrame(columns=ACCEPTED_LABEL_COLUMNS)
    frame = pd.read_csv(path)
    if list(frame.columns) != ACCEPTED_LABEL_COLUMNS or frame.reason.isna().any():
        raise SystemExit(f"{path}: expected columns {ACCEPTED_LABEL_COLUMNS}, each row with a reason")
    whole = frame[VOTE_COLUMNS].apply(pd.to_numeric, errors="coerce")
    if whole.isna().any(axis=None) or (whole % 1 != 0).any(axis=None):
        raise SystemExit(f"{path}: every vote must be a whole number")
    if not frame.state_po.isin(se.PARSERS).all() or not frame.office.isin({"us_house", "us_senate"}).all():
        raise SystemExit(f"{path}: unknown state or office")
    if frame.duplicated(["state_po", "office", "district_num"]).any():
        raise SystemExit(f"{path}: a contest is listed twice")
    return frame


def check_accepted_label(extracted: pd.DataFrame, accepted: pd.DataFrame, state: str) -> None:
    """Refuse a listed state if a party total of any contest differs from the accepted votes.

    This holds whatever the release calls itself today: a feed that turned its label off can
    turn it on again.
    """

    def votes(frame: pd.DataFrame) -> dict[tuple[str, int], tuple[int, ...]]:
        rows = frame.assign(district_num=pd.to_numeric(frame.district_num).fillna(0))
        rows = rows[["office", "district_num", *VOTE_COLUMNS]]
        return {(r[0], int(r[1])): tuple(int(v) for v in r[2:]) for r in rows.itertuples(index=False)}

    now, then = votes(extracted), votes(accepted[accepted.state_po == state])
    if now != then:
        changed = sorted(k for k in now.keys() | then.keys() if now.get(k) != then.get(k))
        raise ValueError(
            f"{state}: {changed} differ from the votes accepted with the state's certification; "
            "refusing --certified"
        )


def load_attestations(path: Path) -> pd.DataFrame:
    """Certifications the operator has already attested, one row per state."""
    if not path.is_file():
        return pd.DataFrame(columns=ATTESTATION_COLUMNS)
    frame = pd.read_csv(path, dtype=str).fillna("")
    if list(frame.columns) != ATTESTATION_COLUMNS or frame.state_po.duplicated().any():
        raise SystemExit(f"{path}: expected columns {ATTESTATION_COLUMNS}, one row per state")
    if not frame.certification_evidence.str.startswith("https://").all():
        raise SystemExit(f"{path}: every attestation needs an https evidence URL")
    return frame


def record_attestations(path: Path, new: dict[str, str], observed_on: str) -> None:
    """Record successful captures, keeping every previously observed date unchanged."""
    known = load_attestations(path)
    first_capture = known.first_captured_on.eq("") & known.state_po.isin(new)
    known.loc[first_capture, "first_captured_on"] = observed_on
    rows = [
        {"state_po": state, "certification_evidence": url, "first_captured_on": observed_on}
        for state, url in sorted(new.items())
        if state not in set(known.state_po)
    ]
    if rows or first_capture.any():
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.concat([known, pd.DataFrame(rows)], ignore_index=True).to_csv(path, index=False)


def expected_races(universe: Path, state: str) -> set[tuple[str, int | None]]:
    seats = pd.read_csv(universe)
    seats = seats[seats["state_po"] == state].drop_duplicates(["office", "geography_id"])
    return {
        (o, None if o == "us_senate" else int(d))
        for o, d in zip(seats["office"], seats["district_num"], strict=True)
    }


def check_coverage(extracted: pd.DataFrame, expected: set[tuple[str, int | None]], state: str) -> None:
    got = {
        (o, None if o == "us_senate" else int(d))
        for o, d in zip(extracted["office"], extracted["district_num"], strict=True)
    }
    if not expected:
        raise ValueError(f"{state}: no races in the frozen universe")
    missing, extra = expected - got, got - expected
    if missing or extra:
        raise ValueError(
            f"{state}: coverage mismatch, missing {sorted(missing, key=str)}, extra {sorted(extra, key=str)}"
        )


def parse_certified(values: list[str]) -> dict[str, str]:
    out = {}
    for value in values:
        state, sep, url = value.partition("=")
        if not sep or not url.startswith("https://") or len(state) != 2:
            raise SystemExit(f"--certified expects STATE=https://evidence-url, got {value!r}")
        out[state.upper()] = url
    return out


def run(
    *,
    states: list[str],
    certified: dict[str, str],
    dry_run: bool,
    ledger_dir: Path | None,
    evidence_dir: Path | None,
    report_dir: Path,
    universe: Path,
    observed_on: str | None = None,
    attestations: Path | None = None,
    unresolved: Path | None = None,
    accepted_labels: Path | None = None,
    unopposed: Path | None = None,
    inbox: Path | None = None,
) -> dict:
    observed_on = observed_on or datetime.now(UTC).date().isoformat()
    ledger = ledger_dir or results_2026.SNAPSHOT_DIR
    # Earlier attestations carry forward; a new --certified for the same state does not
    # replace the evidence already on record.
    carried = (
        dict(zip(*(load_attestations(attestations)[c] for c in ATTESTATION_COLUMNS[:2]), strict=True))
        if attestations
        else {}
    )
    certified = {**certified, **carried}
    pending = load_unresolved(unresolved)
    accepted = load_accepted_labels(accepted_labels)
    walkovers = load_unopposed(unopposed)
    slot = ledger / f"snapshot={observed_on}.csv"
    if slot.exists() and not dry_run:
        raise SystemExit(f"{slot} exists: today's UTC slot is taken (one observation per UTC day)")
    trust = results_sources.load_catalog().set_index("state_po")["extraction_status"]
    manual = set(inbox_states(inbox)) & set(se.PARSERS)
    states = sorted(set(states) | manual)
    unknown = sorted(set(states) - set(state_fetchers.FETCHERS) - manual)
    if unknown:
        raise SystemExit(f"no fetcher for {unknown}; capture those states manually (runbook)")

    work = Path(tempfile.mkdtemp(prefix="capture-"))
    if dry_run:
        ledger = work / "ledger"
        evidence_dir = work / "evidence"
    frames, evidence, report_states, failures = [], [], {}, {}
    for state in states:
        try:
            if trust.get(state, "manual_review_pending") == "manual_review_pending":
                raise ValueError(f"{state}: parser has no recorded test or cross-check")
            # A hand-downloaded release in the inbox is used instead of fetching.
            releases = inbox_releases(inbox, state) if state in manual else []
            from_inbox = bool(releases)
            if not from_inbox:
                if state not in state_fetchers.FETCHERS:
                    raise ValueError(
                        f"{state}: the inbox folder holds no file to read and the state has no fetcher"
                    )
                fetched = state_fetchers.FETCHERS[state](work)
                releases = fetched if isinstance(fetched, list) else [fetched]
            check_roles(state, releases)
            supports = supported_files(state, releases) if from_inbox else {}
            labels = {r.labelled for r in releases}
            label_accepted = bool(accepted.state_po.eq(state).any())
            if state in certified and "unofficial" in labels and not label_accepted:
                raise ValueError(f"{state}: release labels itself unofficial; refusing --certified")
            # Each release is preserved and extracted on its own, so every row names the
            # file it came from; a later release (e.g. a recount) replaces the same race.
            parts: list[pd.DataFrame] = []
            records = []
            support: list[tuple[str, Path]] = []
            preserved = []
            for release in releases:
                manifest = preserve_once(release, evidence_dir)
                record = json.loads(manifest.read_text())
                records.append((manifest, record))
                if release.role == "support":
                    support.append((release.path.name, Path(record["raw_path"])))
                else:
                    preserved.append((release, record))
            for release, record in preserved:
                name = release.path.name
                beside = [path for its_name, path in support if supports.get(its_name, name) == name]
                paths = [Path(record["raw_path"]), *beside]
                check_printed_facts(state, release, paths)
                part = se.extract(state, paths)
                part = part.assign(_url=record["source_url"], _retrieved_on=record["retrieved_on"])
                keys = ["office", "district_num"]
                parts = [
                    p.merge(part[keys], on=keys, how="left", indicator=True)
                    .query("_merge == 'left_only'")
                    .drop(columns="_merge")
                    for p in parts
                ]
                parts.append(part)
            extracted = pd.concat(parts, ignore_index=True)
            extracted, walked = add_unopposed(extracted, walkovers, state)
            if walked:
                # An unopposed seat has no release of its own: cite the state's first one.
                first = extracted["_url"].dropna().iloc[0], extracted["_retrieved_on"].dropna().iloc[0]
                extracted["_url"] = extracted["_url"].fillna(first[0])
                extracted["_retrieved_on"] = extracted["_retrieved_on"].fillna(first[1])
            check_coverage(extracted, expected_races(universe, state), state)
            if state in certified and label_accepted:
                check_accepted_label(extracted, accepted, state)
            extracted, marked = mark_unresolved(extracted, pending, state)
            for (url, day), group in extracted.groupby(["_url", "_retrieved_on"]):
                frames.append(
                    se.to_snapshot(
                        group.drop(columns=["_url", "_retrieved_on"]),
                        source_url=url,
                        retrieved_on=day,
                        certified=state in certified,
                    )
                )
            evidence.extend(m for m, _ in records)
            report_states[state] = {
                "seats": int(len(extracted)),
                "parser_status": trust[state],
                "certified": state in certified,
                "certification_evidence": certified.get(state),
                "certification_carried_forward": state in carried,
                "unresolved_seats": marked,
                "unopposed_seats": walked,
                "manual_download": from_inbox,
                "labelled": "unofficial"
                if "unofficial" in labels
                else (labels.pop() if len(labels) == 1 else "mixed"),
                "releases": [
                    {
                        "source_url": r["source_url"],
                        "retrieved_at": r["retrieved_at"],
                        "sha256": r["checksum_sha256"],
                    }
                    for _, r in records
                ],
            }
        except Exception as exc:  # noqa: BLE001 - one state's failure must not lose the others
            failures[state] = f"{type(exc).__name__}: {exc}"
    if not frames:
        raise SystemExit(f"nothing captured; failures: {failures}")

    compiled = work / f"compiled_{observed_on}.csv"
    pd.concat(frames, ignore_index=True).to_csv(compiled, index=False)
    args = argparse.Namespace(
        snapshot=compiled, observed_on=observed_on, directory=ledger, source_evidence=evidence
    )
    build_results_2026.capture(args)
    report = {
        "observed_on": observed_on,
        "dry_run": dry_run,
        "seats": int(sum(s["seats"] for s in report_states.values())),
        "certified_seats": int(sum(s["seats"] for s in report_states.values() if s["certified"])),
        "states": report_states,
        "failures": failures,
        "snapshot_sha256": sha256_file(ledger / f"snapshot={observed_on}.csv"),
        "universe": str(universe),
    }
    if not dry_run:
        if attestations:
            captured = {s: certified[s] for s, info in report_states.items() if info["certified"]}
            record_attestations(attestations, captured, observed_on)
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir / f"capture_{observed_on}.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--states", nargs="+", default=sorted(state_fetchers.FETCHERS))
    ap.add_argument("--certified", action="append", default=[], metavar="STATE=URL")
    ap.add_argument("--dry-run", action="store_true", help="fetch and validate; write nothing to the ledger")
    ap.add_argument("--universe", type=Path, default=UNIVERSE)
    args = ap.parse_args(argv)
    report = run(
        states=[s.upper() for s in args.states],
        certified=parse_certified(args.certified),
        dry_run=args.dry_run,
        ledger_dir=None,
        evidence_dir=None,
        report_dir=REPORT_DIR,
        universe=args.universe,
        attestations=ATTESTATIONS,
        unresolved=UNRESOLVED,
        accepted_labels=ACCEPTED_LABELS,
        unopposed=UNOPPOSED,
        inbox=INBOX,
    )
    print(json.dumps({k: v for k, v in report.items() if k != "states"}, indent=2))
    for state, info in report["states"].items():
        print(f"  {state}: {info['seats']} seats, certified={info['certified']}, labelled {info['labelled']}")
    return 1 if report["failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

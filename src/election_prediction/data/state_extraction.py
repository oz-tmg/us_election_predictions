"""Per-state extraction of official aggregate releases, tested against certified history.

Election night needs, for every state, a parser that turns that state's own official
release into the capture schema (``results_2026.SNAPSHOT_COLUMNS``). A parser is only
trusted after it has reproduced a past certified result: ``reconcile`` compares what a
parser extracts from the state's **2024** official release with the certified 2024
returns already in ``race_results`` (MEDSL), race by race and party by party.

A parser never decides certification: ``to_snapshot`` takes the ``certified`` flag from
the operator, who reads it off the source (results_2026: "the officially-certified flag
as the source reported it"). Aggregate files only; nothing here may read a voter file.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import pandas as pd

from .results_2026 import SNAPSHOT_COLUMNS

EXTRACTED_COLUMNS = [
    "state_po",
    "district_num",
    "office",
    "dem_votes",
    "rep_votes",
    "other_votes",
    "winner_party",
]
OFFICES = {"us_house", "us_senate"}
#: Optional round fields, required by the ledger for Louisiana House
#: (``results_2026.validate_snapshot``); carried through when a parser sets them.
ROUND_COLUMNS = ["election_round", "outcome_resolved"]

Parser = Callable[[Sequence[Path]], pd.DataFrame]
PARSERS: dict[str, Parser] = {}


#: Parsers for a state's *previous* release format, where the state changed format between
#: cycles. They exist only to prove the historical path against certified returns; the
#: daily capture never uses them. A state in this registry cannot claim
#: ``parser_tested_2024`` for its current-format parser: that one is checked against the
#: state's own published summary instead (``cross_check``), a weaker test recorded as
#: ``parser_cross_checked_2026``.
HISTORICAL_PARSERS: dict[str, Parser] = {}


def register_historical(state: str) -> Callable[[Parser], Parser]:
    def wrap(fn: Parser) -> Parser:
        if state in HISTORICAL_PARSERS:
            raise ValueError(f"historical parser for {state} already registered")
        HISTORICAL_PARSERS[state] = fn
        return fn

    return wrap


def register(state: str) -> Callable[[Parser], Parser]:
    def wrap(fn: Parser) -> Parser:
        if state in PARSERS:
            raise ValueError(f"parser for {state} already registered")
        PARSERS[state] = fn
        return fn

    return wrap


#: Optional readers of what a release prints about itself, for layouts whose file states it:
#: ``{"election_years": {2026}, "label": "official"}`` (either key may be absent). The
#: capture refuses a file whose printed election year is not the cycle being captured or
#: whose printed status word differs from the label recorded beside it. A reader raises
#: ``ValueError`` only when the file is not in its layout; it returns no key it cannot read.
PrintedFacts = Callable[[Sequence[Path]], dict[str, object]]
PRINTED_FACTS: dict[str, PrintedFacts] = {}


def register_printed_facts(state: str) -> Callable[[PrintedFacts], PrintedFacts]:
    def wrap(fn: PrintedFacts) -> PrintedFacts:
        if state in PRINTED_FACTS:
            raise ValueError(f"printed-facts reader for {state} already registered")
        PRINTED_FACTS[state] = fn
        return fn

    return wrap


def printed_facts(state: str, paths: Sequence[Path]) -> dict[str, object]:
    """What ``state``'s release files print about themselves; ``{}`` without a reader."""
    if state not in PRINTED_FACTS:
        return {}
    facts = PRINTED_FACTS[state](paths)
    if unknown := set(facts) - {"election_years", "label"}:
        raise ValueError(f"{state}: printed-facts reader returned unknown keys {sorted(unknown)}")
    if "label" in facts and facts["label"] not in {"official", "unofficial"}:
        raise ValueError(f"{state}: printed label must be official or unofficial")
    years = facts.get("election_years")
    well_formed = isinstance(years, set) and years and all(isinstance(y, int) for y in years)
    if years is not None and not well_formed:
        raise ValueError(f"{state}: election_years must be a non-empty set of years")
    return facts


def party_bucket(label: object) -> str:
    """Map a party label as states print it to DEMOCRAT / REPUBLICAN / OTHER."""
    text = str(label or "").strip().upper().replace(".", "")
    if text in {"D", "DEM", "DEMOCRAT", "DEMOCRATIC", "DEMOCRATIC PARTY", "DEMOCRATIC-FARMER-LABOR", "DFL"}:
        return "DEMOCRAT"
    if text in {"R", "REP", "REPUBLICAN", "REPUBLICAN PARTY", "GOP"}:
        return "REPUBLICAN"
    return "OTHER"


def from_candidates(
    rows: pd.DataFrame, *, state_po: str, office: str, district_num: int | None
) -> dict[str, object]:
    """Collapse one contest's candidate rows (``party``, ``votes``) into one race row.

    Parties are bucketed after summing, so a candidate listed on two lines is summed, and
    ``winner_party`` comes from the top single candidate, not a party total.
    """
    if office not in OFFICES:
        raise ValueError(f"office must be one of {sorted(OFFICES)}")
    r = rows.assign(bucket=rows["party"].map(party_bucket), votes=pd.to_numeric(rows["votes"]))
    by_bucket = r.groupby("bucket")["votes"].sum()
    top = r.loc[r["votes"].idxmax(), "bucket"] if len(r) else None
    return {
        "state_po": state_po,
        "district_num": district_num,
        "office": office,
        "dem_votes": int(by_bucket.get("DEMOCRAT", 0)),
        "rep_votes": int(by_bucket.get("REPUBLICAN", 0)),
        "other_votes": int(by_bucket.get("OTHER", 0)),
        "winner_party": top,
    }


def validate_extracted(frame: pd.DataFrame) -> pd.DataFrame:
    missing = set(EXTRACTED_COLUMNS) - set(frame.columns)
    if missing:
        raise ValueError(f"extracted frame missing {sorted(missing)}")
    out = frame[EXTRACTED_COLUMNS + [c for c in ROUND_COLUMNS if c in frame]].copy()
    if not out["office"].isin(OFFICES).all():
        raise ValueError("unknown office in extraction")
    for c in ("dem_votes", "rep_votes", "other_votes"):
        out[c] = pd.to_numeric(out[c]).astype(int)
        if (out[c] < 0).any():
            raise ValueError(f"negative {c}")
    out["district_num"] = out["district_num"].astype("Int64").where(out["office"] == "us_house")
    keys = ["office", "district_num"]
    if out.duplicated(keys).any():
        raise ValueError(f"duplicate races: {out[out.duplicated(keys, keep=False)][keys].to_dict('records')}")
    return out.sort_values(keys).reset_index(drop=True)


def extract(state: str, paths: Sequence[Path]) -> pd.DataFrame:
    if state not in PARSERS:
        raise KeyError(f"no parser registered for {state}")
    frame = PARSERS[state](paths)
    frame["state_po"] = state
    return validate_extracted(frame)


def extract_historical(state: str, paths: Sequence[Path]) -> pd.DataFrame:
    if state not in HISTORICAL_PARSERS:
        raise KeyError(f"no historical parser registered for {state}")
    frame = HISTORICAL_PARSERS[state](paths)
    frame["state_po"] = state
    return validate_extracted(frame)


def cross_check(extracted: pd.DataFrame, summary: pd.DataFrame, *, state: str) -> pd.DataFrame:
    """Compare a current-format extraction with the state's own separately published
    summary of the same count (``office``, ``district_num``, ``dem_votes``, ``rep_votes``),
    race by race, under the same tolerance as ``reconcile``. This shows the parser reads
    the file the way the state does; it cannot show agreement with a certified result."""
    reference = summary.assign(state_po=state, cycle=0, race_id="x_gen", uncontested_flag=False)
    return reconcile(extracted, reference, state=state, cycle=0)


def to_snapshot(
    extracted: pd.DataFrame, *, source_url: str, retrieved_on: str, certified: bool
) -> pd.DataFrame:
    """The capture-schema rows ``build_results_2026 capture`` accepts."""
    out = extracted.assign(certified=bool(certified), source_url=source_url, retrieved_on=retrieved_on)
    return out[[*SNAPSHOT_COLUMNS, "winner_party", *(c for c in ROUND_COLUMNS if c in out)]]


def _tolerance(certified_votes: float) -> float:
    """The quarantine's reconciliation rule: within max(10 votes, 0.1%)."""
    return max(10.0, abs(certified_votes) * 0.001)


def reconcile(extracted: pd.DataFrame, race_results: pd.DataFrame, *, state: str, cycle: int) -> pd.DataFrame:
    """Race-by-race comparison with certified returns for one state and cycle (general only)."""
    cert = race_results[
        (race_results["state_po"] == state)
        & (race_results["cycle"] == cycle)
        & race_results["office"].isin(OFFICES)
        & race_results["race_id"].str.endswith("_gen")
    ].copy()
    cert["district_num"] = cert["district_num"].astype("Int64").where(cert["office"] == "us_house")
    cert = cert[["office", "district_num", "dem_votes", "rep_votes", "uncontested_flag"]].fillna(
        {"dem_votes": 0, "rep_votes": 0}
    )
    ext = extracted[["office", "district_num", "dem_votes", "rep_votes", "other_votes"]].copy()
    ext["district_num"] = ext["district_num"].astype("Int64")
    m = ext.merge(
        cert, on=["office", "district_num"], how="outer", suffixes=("_ext", "_cert"), indicator=True
    )
    out = []
    for r in m.to_dict(orient="records"):
        row = {
            "state_po": state,
            "office": r["office"],
            "district_num": r["district_num"],
            "dem_ext": r["dem_votes_ext"],
            "dem_cert": r["dem_votes_cert"],
            "rep_ext": r["rep_votes_ext"],
            "rep_cert": r["rep_votes_cert"],
            "share_diff": None,
        }
        if r["_merge"] == "left_only":
            row["status"] = "extra_in_extract"
        elif r["_merge"] == "right_only":
            # An unopposed race certified with no votes cast (Florida keeps unopposed
            # candidates off the ballot) has nothing for a results file to reproduce.
            no_votes = not (float(r["dem_votes_cert"]) or float(r["rep_votes_cert"]))
            unopposed = bool(r["uncontested_flag"]) and no_votes
            row["status"] = "unopposed_no_votes" if unopposed else "missing_in_extract"
        else:
            d_ext, d_cert, r_ext, r_cert = (
                float(r[k]) for k in ("dem_votes_ext", "dem_votes_cert", "rep_votes_ext", "rep_votes_cert")
            )
            exact = d_ext == d_cert and r_ext == r_cert
            close = abs(d_ext - d_cert) <= _tolerance(d_cert) and abs(r_ext - r_cert) <= _tolerance(r_cert)
            row["status"] = "exact" if exact else ("within_tolerance" if close else "mismatch")
            if d_ext + r_ext and d_cert + r_cert:
                row["share_diff"] = d_ext / (d_ext + r_ext) - d_cert / (d_cert + r_cert)
        out.append(row)
    return pd.DataFrame(out).sort_values(["office", "district_num"]).reset_index(drop=True)


def summarize(reconciliation: pd.DataFrame) -> dict[str, object]:
    counts = reconciliation["status"].value_counts().to_dict()
    matched = counts.get("exact", 0) + counts.get("within_tolerance", 0)
    passed = set(counts) <= {"exact", "within_tolerance", "unopposed_no_votes"} and matched > 0
    diffs = reconciliation.get("share_diff", pd.Series(dtype=float)).dropna().abs()
    return {
        "passed": bool(passed),
        "races": int(len(reconciliation)),
        "status_counts": {k: int(v) for k, v in counts.items()},
        "max_abs_share_diff": float(diffs.max()) if len(diffs) else None,
    }

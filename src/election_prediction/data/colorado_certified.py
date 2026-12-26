"""Reviewed transcription of Colorado's image-only certified federal abstract.

The published PDF has no text layer. Its certificate and complete federal tables
were visually reviewed; the candidate CSV records every printed row, including
write-ins absent from Clarity. Both source and transcription hashes must match.
A revised or unreadable abstract requires review, never an XML fallback.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .manifest import sha256_file
from .state_extraction import from_candidates, party_bucket

PDF_URL = "https://www.sos.state.co.us/pubs/elections/Results/2026/2026GeneralStateAbstractofResultsCast.pdf"
REVIEW_MANIFEST = Path("data/reference/CO_2026_certified_candidates.source.json")
COLUMNS = ["office", "district_num", "candidate", "party", "votes", "pdf_page", "write_in", "winner"]


def reviewed_manifest(path: Path | None = None) -> tuple[dict, Path]:
    manifest_path = path or REVIEW_MANIFEST
    meta = json.loads(manifest_path.read_text())
    if meta.get("election_date") != "2026-11-03" or meta.get("pdf_url") != PDF_URL:
        raise ValueError("CO: reviewed manifest does not describe the 2026 general abstract")
    name = meta["candidate_file"]
    if Path(name).name != name:
        raise ValueError("CO: reviewed candidate file must be beside its manifest")
    return meta, manifest_path.parent / name


def extract(path: Path, *, manifest_path: Path | None = None) -> pd.DataFrame:
    meta, candidate_path = reviewed_manifest(manifest_path)
    if sha256_file(path) != meta["pdf_sha256"]:
        raise ValueError("CO certified abstract changed; preserve and review the new PDF")
    if sha256_file(candidate_path) != meta["candidate_sha256"]:
        raise ValueError("CO reviewed candidate transcription checksum mismatch")
    data = pd.read_csv(candidate_path, dtype=str, keep_default_na=False)
    if list(data.columns) != COLUMNS or len(data) != meta["candidate_rows"]:
        raise ValueError("CO reviewed candidate transcription has unexpected rows or columns")
    if not data.votes.str.fullmatch(r"\d+").all():
        raise ValueError("CO reviewed votes must be nonnegative whole numbers")
    if not data.write_in.isin({"0", "1"}).all() or not data.winner.isin({"0", "1"}).all():
        raise ValueError("CO reviewed write-in/winner flags must be explicit")
    if data.duplicated(["office", "district_num", "candidate"]).any():
        raise ValueError("CO reviewed candidate transcription contains duplicate candidates")
    data["votes"] = data.votes.astype("int64")
    expected = {("us_senate", ""), *(("us_house", str(d)) for d in range(1, 9))}
    if set(zip(data.office, data.district_num, strict=True)) != expected:
        raise ValueError("CO reviewed abstract must contain Senate and all eight House districts")
    rows = []
    for (office, district), group in data.groupby(["office", "district_num"], sort=False):
        winners = group.loc[group.winner.eq("1")]
        if len(winners) != 1:
            raise ValueError("CO reviewed contest needs one explicitly marked certificate winner")
        winner = winners.iloc[0]
        if winner.votes <= group.loc[~group.winner.eq("1"), "votes"].max():
            raise ValueError("CO reviewed winner conflicts with the candidate counts")
        row = from_candidates(
            group[["party", "votes"]],
            state_po="CO",
            office=office,
            district_num=None if district == "" else int(district),
        )
        if row["winner_party"] != party_bucket(winner.party):
            raise ValueError("CO reviewed candidate identity conflicts with the winner party")
        rows.append({**row, "election_round": "general", "outcome_resolved": True})
    return pd.DataFrame(rows)

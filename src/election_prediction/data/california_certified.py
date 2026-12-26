"""California's reviewed 2026 certified House workbook, with county checks.

The December 11 Statement of Vote revises counts in the older media JSON.
All 104 candidate totals were checked against the separate certified PDF.
Changed workbook bytes require a new source review; no media fallback is used.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from .manifest import sha256_file
from .state_extraction import from_candidates

WORKBOOK_URL = "https://elections.cdn.sos.ca.gov/statewide-elections/2026-general/sov/43-us-rep.xlsx"
REVIEW_MANIFEST = Path("data/reference/CA_2026_certified_house.source.json")
SHEET = "Representative in Congress"
DISTRICT = re.compile(r"(\d+)(?:st|nd|rd|th) Congressional District")
PARTIES = {"DEM", "REP", "NPP", "AI", "GRN", "LIB", "PF", "P&F"}


def reviewed_manifest(path: Path | None = None) -> dict:
    meta = json.loads((path or REVIEW_MANIFEST).read_text())
    if meta.get("election_date") != "2026-11-03" or meta.get("source_url") != WORKBOOK_URL:
        raise ValueError("CA: reviewed manifest does not describe the 2026 certified House workbook")
    return meta


def _votes(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)) or pd.isna(value):
        raise ValueError("CA: certified candidate count is missing or invalid")
    number = float(value)
    if not number.is_integer() or number < 0:
        raise ValueError("CA: certified votes must be nonnegative whole numbers")
    return int(number)


def workbook_races(table: pd.DataFrame) -> pd.DataFrame:
    """Check every county sum against its printed district candidate total."""
    rows, seen = [], set()
    cells = list(table.itertuples(index=False, name=None))
    for i, line in enumerate(cells):
        match = DISTRICT.fullmatch(str(line[0]))
        if not match:
            continue
        district = int(match[1])
        if district in seen or district not in range(1, 53) or i + 4 >= len(cells):
            raise ValueError("CA: duplicate, incomplete or unexpected certified district")
        seen.add(district)
        names, parties = cells[i + 2], cells[i + 3]
        columns = [c for c in range(1, len(names)) if pd.notna(names[c])]
        if len(columns) != 2 or any(parties[c] not in PARTIES for c in columns):
            raise ValueError("CA: unexpected certified top-two candidate/party columns")
        identities = [" ".join(str(names[c]).split()) for c in columns]
        if len(set(identities)) != 2 or not all(identities):
            raise ValueError("CA: missing or duplicate certified candidate identity")
        sums = {c: 0 for c in columns}
        counties, j = set(), i + 4
        while j < len(cells) and cells[j][0] != "District Totals":
            county = cells[j][0]
            if not isinstance(county, str) or not county or county in counties:
                raise ValueError("CA: missing or repeated county before district total")
            counties.add(county)
            for c in columns:
                sums[c] += _votes(cells[j][c])
            j += 1
        if not counties or j == len(cells):
            raise ValueError("CA: certified district total is missing")
        totals = [_votes(cells[j][c]) for c in columns]
        if any(sums[c] != total for c, total in zip(columns, totals, strict=True)):
            raise ValueError("CA: certified county votes do not match district candidate totals")
        if totals[0] == totals[1]:
            raise ValueError("CA: tied certified candidates require outcome review")
        result = from_candidates(
            pd.DataFrame({"party": [parties[c] for c in columns], "votes": totals}),
            state_po="CA",
            office="us_house",
            district_num=district,
        )
        rows.append({**result, "election_round": "general", "outcome_resolved": True})
    if seen != set(range(1, 53)):
        raise ValueError("CA: certified workbook must contain all 52 House districts")
    return pd.DataFrame(rows).sort_values("district_num").reset_index(drop=True)


def extract(path: Path, *, manifest_path: Path | None = None) -> pd.DataFrame:
    meta = reviewed_manifest(manifest_path)
    if sha256_file(path) != meta["checksum_sha256"]:
        raise ValueError("CA certified workbook changed; preserve and review the new release")
    sheets = pd.read_excel(path, sheet_name=None, header=None, dtype=object, engine="openpyxl")
    if set(sheets) != {SHEET}:
        raise ValueError("CA: unexpected certified workbook sheets")
    return workbook_races(sheets[SHEET])

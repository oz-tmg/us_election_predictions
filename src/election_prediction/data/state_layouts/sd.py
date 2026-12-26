"""South Dakota: the signed 2026 State Canvass, and the "Statewide Races" results page.

The source of the 2026 results is the State Canvass and Certificate that the Board of
Canvassers signed on November 10, a scanned PDF without a text layer. Its two federal tables
were read from the page images into two reference files, and the reader accepts exactly the
reviewed bytes.

``resultsSW.aspx?type=SWR&map=CTY`` saved as HTML (layout in ``bpro_results``) is the format
of 2024 and of the first 2026 captures. The site keeps the heading ``Unofficial Results``
after the state canvass, so a capture from the page cannot be marked certified.

South Dakota has one at-large House seat, headed ``United States Representative`` with no
district; both sources also list the state offices, which are skipped. A federal contest
with a printed total of 0 is refused.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..manifest import sha256_file
from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts
from .bpro_results import page_contests, pages_printed_facts, require_votes

_OFFICES = {"united states senator": ("us_senate", None), "united states representative": ("us_house", 0)}
_SPECIAL = re.compile(r"SPECIAL|UNEXPIRED|VACANCY", re.IGNORECASE)

PDF_URL = (
    "https://sdsos.gov/elections-voting/upcoming-elections/general-information/"
    "2026%20Election%20Assets/General/2026GeneralElectionStateCanvassandCertificate.pdf"
)
REVIEW_MANIFEST = Path("data/reference/SD_2026_certified_candidates.source.json")
_CANDIDATE_COLUMNS = "office district_num candidate party votes pdf_page winner".split()
_COUNTY_COLUMNS = "office district_num candidate county votes pdf_page".split()
_CONTEST = ["office", "district_num"]
_COUNTIES = 66


def reviewed_manifest(path: Path | None = None) -> dict:
    meta = json.loads((path or REVIEW_MANIFEST).read_text())
    if meta.get("election_date") != "2026-11-03" or meta.get("pdf_url") != PDF_URL:
        raise ValueError("SD: reviewed manifest does not describe the 2026 general election canvass")
    return meta


def _transcription(meta: dict, kind: str, columns: list[str], directory: Path) -> pd.DataFrame:
    """One of the two reviewed files, refused unless it is the file the review recorded."""
    name = meta[f"{kind}_file"]
    path = directory / name
    if Path(name).name != name or sha256_file(path) != meta[f"{kind}_sha256"]:
        raise ValueError(f"SD: the reviewed {kind} transcription is not the recorded file")
    data = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(data.columns) != columns or len(data) != meta[f"{kind}_rows"]:
        raise ValueError(f"SD: the reviewed {kind} transcription has unexpected rows or columns")
    if not data["votes"].str.fullmatch(r"\d+").all():
        raise ValueError(f"SD: every reviewed {kind} figure must be a whole number")
    return data.assign(votes=data["votes"].astype("int64"))


def _check_counties(candidates: pd.DataFrame, counties: pd.DataFrame) -> None:
    """Each candidate has the same 66 counties, which add up to the printed total."""
    key = [*_CONTEST, "candidate"]
    if counties.duplicated([*key, "county"]).any():
        raise ValueError("SD: a county is repeated in the reviewed transcription")
    listed = counties.groupby(key)["county"].agg(frozenset)
    if counties["county"].nunique() != _COUNTIES or any(len(names) != _COUNTIES for names in listed):
        raise ValueError(f"SD: every candidate must have a figure for the same {_COUNTIES} counties")
    found = counties.groupby(key)["votes"].sum().to_dict()
    printed = candidates.set_index(key)["votes"].to_dict()
    if found != printed:
        differ = sorted(k for k in {**found, **printed} if found.get(k) != printed.get(k))
        raise ValueError(f"SD: county rows do not add up to the printed total for {differ}")


def certified_races(path: Path, *, manifest_path: Path | None = None) -> pd.DataFrame:
    """The reviewed canvass. A changed PDF must be reviewed again before it can be read."""
    meta = reviewed_manifest(manifest_path)
    if sha256_file(path) != meta["pdf_sha256"]:
        raise ValueError("SD certified canvass changed; preserve and review the new PDF")
    directory = (manifest_path or REVIEW_MANIFEST).parent
    data = _transcription(meta, "candidate", _CANDIDATE_COLUMNS, directory)
    counties = _transcription(meta, "county", _COUNTY_COLUMNS, directory)
    if not data["winner"].isin({"0", "1"}).all():
        raise ValueError("SD: reviewed winner flags must be 0 or 1")
    if set(zip(data["office"], data["district_num"], strict=True)) != {("us_senate", ""), ("us_house", "0")}:
        raise ValueError("SD: the canvass must hold the Senate and the at-large House contest")
    _check_counties(data, counties)
    rows = []
    for (office, district), group in data.groupby(_CONTEST, sort=False):
        winner = group[group["winner"].eq("1")]
        if len(winner) != 1 or winner["votes"].iloc[0] <= group.drop(winner.index)["votes"].max():
            raise ValueError(f"SD: {office}: the recorded winner conflicts with the counts")
        row = from_candidates(
            group[["party", "votes"]],
            state_po="SD",
            office=str(office),
            district_num=int(district) if district else None,
        )
        if row["winner_party"] != party_bucket(winner["party"].iloc[0]):
            raise ValueError(f"SD: {office}: the recorded winner has another party")
        rows.append(row)
    return pd.DataFrame(rows)


def _canvass(paths: Sequence[Path]) -> Path | None:
    """The canvass PDF when that is what was given; it is never read together with a page."""
    if not any(path.suffix.lower() == ".pdf" for path in paths):
        return None
    if len(paths) != 1:
        raise ValueError("SD: expected the certified canvass PDF alone; the results page is superseded")
    return paths[0]


@register("SD")
def south_dakota(paths: Sequence[Path]) -> pd.DataFrame:
    """The signed State Canvass PDF, alone, or the saved "Statewide Races" results page."""
    if canvass := _canvass(paths):
        return certified_races(canvass)
    rows = []
    for path in paths:
        for contest in page_contests(path.read_text(encoding="utf-8", errors="replace"), source=path.name):
            key = contest.name.strip().lower()
            if _SPECIAL.search(key) or key not in _OFFICES:
                continue
            office, district = _OFFICES[key]
            require_votes(contest, source=path.name)
            frame = pd.DataFrame(contest.candidates, columns=["name", "party", "votes"])[["party", "votes"]]
            rows.append(from_candidates(frame, state_po="SD", office=office, district_num=district))
    if not rows:
        raise ValueError("SD: no U.S. House or Senate contest on the page")
    return pd.DataFrame(rows)


@register_printed_facts("SD")
def south_dakota_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The page header's election year and status word (``bpro_results``); for the canvass PDF,
    what the review read on exactly these bytes."""
    canvass = _canvass(paths)
    if canvass is None:
        return pages_printed_facts(paths)
    meta = reviewed_manifest()
    if sha256_file(canvass) != meta["pdf_sha256"]:
        raise ValueError("SD certified canvass changed; preserve and review the new PDF")
    return {"election_years": {int(meta["election_date"][:4])}, "label": meta["labelled"]}

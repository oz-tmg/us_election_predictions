"""Alabama: the certified 2026 canvass, the 2026 election-night export, 2024 precinct workbooks.

The source of the 2026 results is the State Canvassing Board's certified canvass of
November 23, a scanned PDF without a text layer. Its federal tables were read from the page
images into two reference files, and the reader accepts exactly the reviewed bytes.

The election-night "Export Data" workbook was last updated on November 4 and differs from
the canvass in every federal contest. It is read only to compare the two (``export_races``).
The 2024 certified release is one wide precinct ``.xls`` per county in a ZIP. Neither of these
prints a contest total, so both are summed.
"""

from __future__ import annotations

import io
import json
import re
import zipfile
from collections.abc import Iterable, Sequence
from pathlib import Path

import pandas as pd

from .. import state_fetchers
from ..manifest import sha256_file
from ..state_extraction import from_candidates, party_bucket, register, register_historical
from ..state_fetchers import FetchedRelease

_SENATE = re.compile(r"^UNITED STATES SENATOR$")
_HOUSE = re.compile(r"^UNITED STATES REPRESENTATIVE, (\d{1,2})(?:ST|ND|RD|TH) CONGRESSIONAL DISTRICT$")
_FEDERAL = re.compile(r"^UNITED STATES (SENAT|REPRESENTATIVE)")
_SPECIAL = re.compile(r"SPECIAL|UNEXPIRED|VACANCY")
_NOT_VOTES = {"OVER VOTES", "UNDER VOTES"}


def _contest(title: str) -> tuple[str, int | None] | None:
    """The race a contest title names, ``None`` for other offices and special contests."""
    text = " ".join(str(title).upper().split())
    if not _FEDERAL.match(text):
        return None
    if _SPECIAL.search(text):
        return None
    if _SENATE.match(text):
        return "us_senate", None
    if m := _HOUSE.match(text):
        return "us_house", int(m.group(1))
    raise ValueError(f"AL: unrecognized federal contest title {title!r}")


def _races(candidates: pd.DataFrame, *, source: str) -> pd.DataFrame:
    """Race rows from long rows (``office``, ``district``, ``candidate``, ``party``, ``votes``)."""
    if candidates.empty:
        raise ValueError(f"{source}: no U.S. House or Senate contest found")
    rows = []
    for (office, district), group in candidates.groupby(["office", "district"], dropna=False):
        by_candidate = group.groupby(["candidate", "party"], as_index=False)["votes"].sum()
        rows.append(
            from_candidates(
                by_candidate,
                state_po="AL",
                office=str(office),
                district_num=None if office == "us_senate" else int(district),
            )
        )
    return pd.DataFrame(rows)


def _int(value: object, *, where: str) -> int:
    text = str(value).replace(",", "").strip()
    if text in {"", "nan", "None"}:
        return 0
    number = float(text)
    if number != int(number) or number < 0:
        raise ValueError(f"{where}: vote count {value!r} is not a non-negative whole number")
    return int(number)


# --------------------------------------------------------------------------- 2024 format


def precinct_sheet_candidates(sheet: pd.DataFrame, *, source: str) -> list[dict[str, object]]:
    """Federal candidate rows of one county's ``Precinct Results`` sheet (read header-less).

    Columns are ``Contest Title``, ``Party``, ``Candidate`` and then one column per
    precinct plus ``ABSENTEE`` and ``PROVISIONAL``; there is no total column, so a
    candidate's county vote is the sum across all of them. ``Over Votes`` and ``Under
    Votes`` rows (blank party) are not votes.
    """
    header = [str(v).strip() for v in sheet.iloc[0].tolist()]
    if header[:3] != ["Contest Title", "Party", "Candidate"] or len(header) < 4:
        raise ValueError(f"{source}: expected Contest Title/Party/Candidate then precinct columns")
    if any(name.upper().startswith("TOTAL") for name in header[3:]):
        raise ValueError(f"{source}: a total column would count every vote twice")
    out: list[dict[str, object]] = []
    for i, row in enumerate(sheet.iloc[1:].itertuples(index=False), start=2):
        contest = _contest(row[0])
        if contest is None:
            continue
        party, name = str(row[1]).strip(), str(row[2]).strip()
        party = "" if party == "nan" else party
        if name.upper() in _NOT_VOTES:
            continue
        if not party:
            raise ValueError(f"{source} row {i}: candidate {name!r} has no party code")
        votes = sum(_int(v, where=f"{source} row {i}") for v in row[3:])
        out.append(
            {"office": contest[0], "district": contest[1], "candidate": name, "party": party, "votes": votes}
        )
    return out


def _county_workbooks(paths: Sequence[Path]) -> Iterable[tuple[str, bytes]]:
    for path in paths:
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as zf:
                names = [n for n in zf.namelist() if n.lower().endswith(".xls")]
                if not names:
                    raise ValueError(f"{path.name}: no county .xls workbook inside")
                for name in sorted(names):
                    yield name, zf.read(name)
        elif path.suffix.lower() == ".xls":
            yield path.name, path.read_bytes()
        else:
            raise ValueError(f"{path.name}: expected the precinct-results ZIP or a county .xls")


@register_historical("AL")
def alabama_2024(paths: Sequence[Path]) -> pd.DataFrame:
    """2024 certified "General Precinct Level Results" ZIP: one BIFF ``.xls`` per county.

    Reading BIFF needs ``xlrd`` (not a project dependency: this format is only read to
    prove the historical path).
    """
    try:
        import xlrd  # noqa: F401
    except ImportError as exc:  # pragma: no cover - environment
        raise ImportError("AL 2024 county workbooks are BIFF .xls: install xlrd>=2.0.1") from exc
    records: list[dict[str, object]] = []
    counties = 0
    for name, raw in _county_workbooks(paths):
        sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None, header=None, dtype=str, engine="xlrd")
        if list(sheets) != ["Precinct Results"]:
            raise ValueError(f"{name}: expected one sheet 'Precinct Results', found {list(sheets)}")
        found = precinct_sheet_candidates(sheets["Precinct Results"], source=name)
        if not found:
            raise ValueError(f"{name}: no federal contest in county workbook")
        records.extend(found)
        counties += 1
    if counties != 67:
        raise ValueError(f"AL: expected 67 county workbooks, read {counties}")
    return _races(pd.DataFrame(records), source="AL 2024 precinct results")


# --------------------------------------------------------------------------- 2026 format

_EXPORT_COLUMNS = [
    "Election Title",
    "County Code",
    "Contest Code",
    "Contest Title",
    "Candidate Number",
    "Candidate Name",
    "Votes",
    "Party Code",
]


def export_candidates(table: pd.DataFrame, *, source: str) -> pd.DataFrame:
    """Federal candidate rows of the export's ``AllResults`` sheet (county x candidate)."""
    missing = [c for c in _EXPORT_COLUMNS if c not in table.columns]
    if missing:
        raise ValueError(f"{source}: AllResults sheet missing columns {missing}")
    titles = {str(t).strip().upper() for t in table["Election Title"].unique()}
    if len(titles) != 1 or "GENERAL ELECTION" not in next(iter(titles)) or "SPECIAL" in next(iter(titles)):
        raise ValueError(f"{source}: expected one general election, found {sorted(titles)}")
    keys = ["County Code", "Contest Code", "Candidate Number"]
    if table.duplicated(keys).any():
        raise ValueError(f"{source}: repeated county/contest/candidate rows")
    records = []
    for i, row in enumerate(table.to_dict(orient="records"), start=2):
        contest = _contest(row["Contest Title"])
        if contest is None:
            continue
        name = str(row["Candidate Name"]).strip()
        if name.upper() in _NOT_VOTES:
            continue
        party = str(row["Party Code"]).strip()
        if not party or party == "nan":
            raise ValueError(f"{source} row {i}: candidate {name!r} has no party code")
        records.append(
            {
                "office": contest[0],
                "district": contest[1],
                "candidate": f"{row['Candidate Number']}|{name}",
                "party": party,
                "votes": _int(row["Votes"], where=f"{source} row {i}"),
                "contest_code": str(row["Contest Code"]).strip(),
            }
        )
    out = pd.DataFrame(records)
    if len(out) and (out.groupby(["office", "district"], dropna=False)["contest_code"].nunique() != 1).any():
        raise ValueError(f"{source}: one race title under several contest codes")
    return out


def export_races(path: Path) -> pd.DataFrame:
    """Race rows of the election-night reporting "Export Data" workbook (``sosEnrExport.xlsx``).

    Sheet ``AllResults`` has one row per county, contest and candidate; a race total is
    the sum over the counties. Write-ins (party ``NON``) count as other votes. The workbook
    is superseded by the certified canvass: this is for comparison, not for the ledger.
    """
    sheets = pd.read_excel(path, sheet_name=None, dtype=str, engine="openpyxl")
    if "AllResults" not in sheets:
        raise ValueError(f"{path.name}: no AllResults sheet (found {list(sheets)})")
    return _races(export_candidates(sheets["AllResults"], source=path.name), source="AL export")


# --------------------------------------------------------------- 2026 certified canvass

PDF_URL = (
    "https://www.sos.alabama.gov/sites/default/files/election-2026/"
    "2026StateCertificationofGeneralElectionResults-Canvassing.pdf"
)
REVIEW_MANIFEST = Path("data/reference/AL_2026_certified_candidates.source.json")
_CANDIDATE_COLUMNS = "office district_num candidate party votes pdf_page write_in winner".split()
_COUNTY_COLUMNS = "office district_num candidate county votes pdf_page".split()
_COUNTIES = 67


def reviewed_manifest(path: Path | None = None) -> dict:
    meta = json.loads((path or REVIEW_MANIFEST).read_text())
    if meta.get("election_date") != "2026-11-03" or meta.get("pdf_url") != PDF_URL:
        raise ValueError("AL: reviewed manifest does not describe the 2026 general election canvass")
    return meta


def _transcription(meta: dict, kind: str, columns: list[str], directory: Path) -> pd.DataFrame:
    """One of the two reviewed files, refused unless it is the file the review recorded."""
    name = meta[f"{kind}_file"]
    path = directory / name
    if Path(name).name != name or sha256_file(path) != meta[f"{kind}_sha256"]:
        raise ValueError(f"AL: the reviewed {kind} transcription is not the recorded file")
    data = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(data.columns) != columns or len(data) != meta[f"{kind}_rows"]:
        raise ValueError(f"AL: the reviewed {kind} transcription has unexpected rows or columns")
    return data


def _check_counties(candidates: pd.DataFrame, counties: pd.DataFrame) -> None:
    """The county rows must add up to every printed candidate total, and cover the state."""
    contest = ["office", "district_num"]
    if counties.duplicated([*contest, "candidate", "county"]).any():
        raise ValueError("AL: a county is repeated in the reviewed transcription")
    rows = counties.assign(votes=[_int(v, where="AL canvass county") for v in counties["votes"]])
    found = rows.groupby([*contest, "candidate"])["votes"].sum().to_dict()
    printed = candidates.set_index([*contest, "candidate"])["votes"].to_dict()
    if found != printed:
        differ = sorted(k for k in {**found, **printed} if found.get(k) != printed.get(k))
        raise ValueError(f"AL: county rows do not add up to the printed total for {differ}")
    size = candidates.groupby(contest).size()
    listed = rows.groupby([*contest, "county"]).size()
    if any(count != size[key[:2]] for key, count in listed.items()):
        raise ValueError("AL: a county does not list every candidate of its contest")
    senate = set(rows.loc[rows["office"].eq("us_senate"), "county"])
    house = set(rows.loc[rows["office"].eq("us_house"), "county"])
    if len(senate) != _COUNTIES or senate != house:
        raise ValueError(f"AL: the Senate rows cover {len(senate)} counties, the House rows {len(house)}")


def certified_races(path: Path, *, manifest_path: Path | None = None) -> pd.DataFrame:
    """The reviewed canvass. A changed PDF must be reviewed again before it can be read."""
    meta = reviewed_manifest(manifest_path)
    if sha256_file(path) != meta["pdf_sha256"]:
        raise ValueError("AL certified canvass changed; preserve and review the new PDF")
    directory = (manifest_path or REVIEW_MANIFEST).parent
    data = _transcription(meta, "candidate", _CANDIDATE_COLUMNS, directory)
    counties = _transcription(meta, "county", _COUNTY_COLUMNS, directory)
    if not data["votes"].str.fullmatch(r"\d+").all():
        raise ValueError("AL: every reviewed candidate total must be a whole number")
    if not data[["write_in", "winner"]].isin({"0", "1"}).all(axis=None):
        raise ValueError("AL: reviewed write-in and winner flags must be 0 or 1")
    data["votes"] = data["votes"].astype("int64")
    contests = {("us_senate", ""), *(("us_house", str(d)) for d in range(1, 8))}
    if set(zip(data["office"], data["district_num"], strict=True)) != contests:
        raise ValueError("AL: the canvass must hold the Senate and all seven House contests")
    _check_counties(data, counties)
    rows = []
    for (office, district), group in data.groupby(["office", "district_num"], sort=False):
        winner = group[group["winner"].eq("1")]
        if len(winner) != 1 or winner["votes"].iloc[0] <= group.drop(winner.index)["votes"].max():
            raise ValueError(f"AL: {office} {district}: the certificate winner conflicts with the counts")
        row = from_candidates(
            group[["party", "votes"]],
            state_po="AL",
            office=str(office),
            district_num=int(district) if district else None,
        )
        if row["winner_party"] != party_bucket(winner["party"].iloc[0]):
            raise ValueError(f"AL: {office} {district}: the certificate winner has another party")
        rows.append({**row, "election_round": "general", "outcome_resolved": True})
    return pd.DataFrame(rows)


@register("AL")
def alabama(paths: Sequence[Path]) -> pd.DataFrame:
    """The certified canvass PDF, alone. The election-night export is refused."""
    if len(paths) != 1 or paths[0].suffix.lower() != ".pdf":
        raise ValueError("AL: expected the certified canvass PDF alone; the 2026 export is superseded")
    return certified_races(paths[0])


# --------------------------------------------------------------------------- fetcher


@state_fetchers.register("AL")
def fetch_alabama(dest: Path) -> FetchedRelease:
    """The certified canvass at its published address; the old export is never a fallback."""
    meta = reviewed_manifest()
    body = state_fetchers._get(state_fetchers._opener(), PDF_URL)
    retrieved = state_fetchers._now()
    if not body.startswith(b"%PDF-"):
        raise RuntimeError("AL certified canvass did not return a PDF; the export is not a fallback")
    path = dest / "AL_2026GE_certified_canvass.pdf"
    path.write_bytes(body)
    # What the review found on exactly these bytes; other bytes have not been read.
    label = meta["labelled"] if sha256_file(path) == meta["pdf_sha256"] else "unknown"
    return FetchedRelease("AL", path, PDF_URL, retrieved, label)


_PAGE_CONTEST = re.compile(
    r'<td class="enrContestHeader">([^<]*)</td>(.*?)(?=<td class="enrContestHeader">|\Z)', re.S
)
_PAGE_CANDIDATE = re.compile(
    r'enrCandNameCol"[^>]*>([^<]*?)\(([A-Z]{2,4})\)\s*</td>.*?'
    r'enrCandVoteNumCol">\s*<div class="numberValue">\s*([\d,]+)\s*</div>',
    re.S,
)


def page_totals(page: str) -> pd.DataFrame:
    """Contest totals as printed on the statewide results page (``office``, ``district_num``,
    ``dem_votes``, ``rep_votes``): the state's own sums, used to cross-check the export."""
    rows = []
    for title, block in _PAGE_CONTEST.findall(page):
        contest = _contest(title)
        if contest is None:
            continue
        found = _PAGE_CANDIDATE.findall(block)
        if not found:
            raise ValueError(f"AL page: no candidate rows under {title.strip()!r}")
        votes = {"DEM": 0, "REP": 0}
        for _name, party, count in found:
            if party in votes:
                votes[party] += int(count.replace(",", ""))
        rows.append(
            {
                "office": contest[0],
                "district_num": contest[1],
                "dem_votes": votes["DEM"],
                "rep_votes": votes["REP"],
            }
        )
    if not rows:
        raise ValueError("AL page: no federal contest found")
    return pd.DataFrame(rows)

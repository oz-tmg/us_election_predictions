"""Read the economic files registered for the 2028 plan (docs/economics-2028-plan.md).

Nothing here downloads. Every file is fetched once, stored unchanged under ``data/raw`` and
filed with a manifest by :func:`file_snapshot`. The readers return only values that were known
on August 15 of the election year, and they stop when a needed value is missing or unclear.

* Philadelphia Fed files: one column per quarter. The third-quarter column shows what was
  known in the middle of August.
* Consumer prices: the file of BLS holds today's values. Three of the months used were corrected
  after August 15 of the election year; they are replaced by the value printed at the time. The
  proof of every price is in ``data/reference/cpi_known_on_august_15.csv``.
* State releases for June: June and June of the year before, from the same release. Two
  readings of each page must agree, and two sums inside the release must fit.
"""

from __future__ import annotations

import json
import math
import re
from datetime import date
from pathlib import Path

import pandas as pd

from .manifest import SourceManifest, sha256_file
from .privacy import PrivacyTier

# The information date of the whole plan. No value published later is used.
INFORMATION_MONTH_DAY = (8, 15)
LAST_CYCLE = 2024  # 2026 is never read, built or tested here.

_PHIL = "https://www.philadelphiafed.org/surveys-and-data/real-time-data-research"
SOURCES: dict[str, dict[str, str]] = {
    "phil_fed_rtdsm_income": {
        "owner": "U.S. Bureau of Economic Analysis; Federal Reserve Bank of Philadelphia",
        "url": f"{_PHIL}/ndpi and {_PHIL}/pcon",
        "terms": "Site content is for information, education and research; no endorsement by the bank.",
        "cite": "BEA; Philadelphia Fed Real-Time Data Set; Croushore and Stark (2001).",
        "geography": "national",
        "format": "xlsx",
    },
    "phil_fed_rtdsm_unemployment": {
        "owner": "U.S. Bureau of Labor Statistics; Federal Reserve Bank of Philadelphia",
        "url": f"{_PHIL}/ruc",
        "terms": "Site content is for information, education and research; no endorsement by the bank.",
        "cite": "BLS; Philadelphia Fed Real-Time Data Set; Croushore and Stark (2001).",
        "geography": "national",
        "format": "xlsx",
    },
    "bls_cpi_u_unadjusted": {
        "owner": "U.S. Bureau of Labor Statistics",
        "url": "https://api.bls.gov/publicAPI/v1/timeseries/data/",
        "terms": "Federal work in the public domain; cite BLS and the date of access.",
        "cite": "BLS, CPI-U, series CUUR0000SA0 and CUUR0000AA0.",
        "geography": "national",
        "format": "json",
    },
    "bls_cpi_detailed_report": {
        "owner": "U.S. Bureau of Labor Statistics; kept by FRASER",
        "url": "https://fraser.stlouisfed.org/files/docs/publications/cpidr/",
        "terms": "Federal work in the public domain; cite BLS and FRASER.",
        "cite": "BLS, CPI Detailed Report, month and year (FRASER).",
        "geography": "national",
        "format": "pdf",
    },
    "bls_cpi_news_release": {
        "owner": "U.S. Bureau of Labor Statistics; kept by FRASER",
        "url": "https://fraser.stlouisfed.org/files/docs/publications/bls/newsreleases/cpi/",
        "terms": "Federal work in the public domain; cite BLS and FRASER.",
        "cite": "BLS, Consumer Price Index news release, day of publication (FRASER).",
        "geography": "national",
        "format": "pdf",
    },
    "economic_report_of_the_president": {
        "owner": "Council of Economic Advisers; kept by FRASER",
        "url": "https://fraser.stlouisfed.org/files/docs/publications/ERP/",
        "terms": "Federal work in the public domain; cite the report, the year and FRASER.",
        "cite": "Economic Report of the President, year, table (FRASER).",
        "geography": "national",
        "format": "pdf",
    },
    "economic_indicators": {
        "owner": "Council of Economic Advisers for the Joint Economic Committee; kept by FRASER",
        "url": "https://fraser.stlouisfed.org/files/docs/publications/ei/",
        "terms": "Federal work in the public domain; cite the issue and FRASER.",
        "cite": "Economic Indicators, month and year (FRASER).",
        "geography": "national",
        "format": "pdf",
    },
    "bls_state_employment_june_releases": {
        "owner": "U.S. Bureau of Labor Statistics; kept by FRASER",
        "url": "https://fraser.stlouisfed.org/title/state-employment-unemployment-9619",
        "terms": "Marked 'No Copyright - United States' by FRASER; cite BLS and FRASER.",
        "cite": "BLS, State Employment and Unemployment, June releases (FRASER title 9619).",
        "geography": "state",
        "format": "pdf",
    },
    "house_clerk_election_statistics": {
        "owner": "Clerk of the U.S. House of Representatives",
        "url": "https://history.house.gov/Institution/Election-Statistics/Election-Statistics/",
        "terms": "Official federal publication; cite the Clerk, the year and the page.",
        "cite": "Clerk of the House, Statistics of the Presidential and Congressional Election.",
        "geography": "national",
        "format": "pdf",
    },
}

CPI_NEW_BASE = "CUUR0000SA0"  # 1982-84 = 100
CPI_OLD_BASE = "CUUR0000AA0"  # 1967 = 100

# BLS corrected these months after the information date. The values stand in its report of that month.
CPI_AS_FIRST_PRINTED = {
    (CPI_OLD_BASE, 1974, 6): 147.1,  # April to October 1974 were recalculated in December 1974
    (CPI_NEW_BASE, 2000, 6): 172.3,  # January to August 2000 were corrected on September 28, 2000
    (CPI_NEW_BASE, 2016, 6): 241.038,  # May to August 2016 were corrected on October 18, 2016
}

# Published on this day; each is checked against the first page of the file.
STATE_RELEASE_DATES = {
    1994: "1994-08-02",
    1996: "1996-07-31",
    1998: "1998-07-17",
    2000: "2000-07-21",
    2002: "2002-07-23",
    2004: "2004-07-20",
    2006: "2006-07-21",
    2008: "2008-07-18",
    2010: "2010-07-20",
    2012: "2012-07-20",
    2014: "2014-07-18",
    2016: "2016-07-22",
    2018: "2018-07-20",
    2020: "2020-07-17",
    2022: "2022-07-22",
    2024: "2024-07-19",
}

STATES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
    "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL",
    "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD",
    "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA",
    "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}  # fmt: skip


# Largest accepted difference in yearly job growth between the two payroll tables of a release.
JOBS_GAP_LIMIT = 1.5
# Rows that differ more in print. Each was read again by hand and is kept as it was published.
JOBS_GAP_AS_PRINTED = {(1994, "SD")}  # 313.8 to 328.7; the industries fit the total in every month


class EconomicInputError(ValueError):
    """A needed value is missing, unclear or too new. Nothing is guessed."""


def check_cycle(cycle: int) -> None:
    if cycle > LAST_CYCLE:
        raise EconomicInputError(f"{cycle} is after {LAST_CYCLE}: the plan does not use it")
    if cycle % 2:
        raise EconomicInputError(f"{cycle} is not a regular election year")


def information_date(cycle: int) -> date:
    return date(cycle, *INFORMATION_MONTH_DAY)


# ----------------------------------------------------------------------- receipts
def file_snapshot(
    path: Path,
    *,
    source_id: str,
    url: str,
    acquired_at: str,
    cycle: str,
    root: Path,
    how: str = "http_download",
    note: str = "",
) -> SourceManifest:
    """Write the receipt of one stored file. The file itself is not touched."""
    if source_id not in SOURCES:
        raise EconomicInputError(f"unregistered source {source_id}")
    source = SOURCES[source_id]
    manifest = SourceManifest.for_snapshot(
        raw_path=path,
        source_id=f"{source_id}_{sha256_file(path)[:12]}",
        dataset_name=path.name,
        source_owner=source["owner"],
        source_url=url,
        privacy_tier=PrivacyTier.PUBLIC_AGGREGATE,
        license_or_terms=source["terms"],
        permitted_use="Nonpartisan aggregate research with attribution.",
        prohibited_use="Do not replace the values known at the time by corrected ones.",
        office_coverage=["president", "us_senate", "us_house"],
        geography_coverage=[source["geography"]],
        election_cycle=cycle,
        owner="project owner (data steward)",
        acquisition_method=how,
        file_format=source["format"],
        update_cadence="static",
        required_attribution=source["cite"],
        known_caveats=note,
    )
    manifest.raw_path = str(path.relative_to(root))
    manifest.acquired_at = acquired_at
    manifest.snapshot_date = acquired_at[:10]
    manifest.validation_status = "passed"
    manifest.write(root / "data/manifests")
    return manifest


# -------------------------------------------------------------- Philadelphia Fed
def read_vintage_column(path: Path, *, cycle: int) -> tuple[str, dict[str, float]]:
    """The mid-August column of one Philadelphia Fed file: its name and its values."""
    check_cycle(cycle)
    import openpyxl

    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = [list(row) for row in book.worksheets[0].iter_rows(values_only=True)]
    finally:
        book.close()
    return vintage_column(rows, cycle=cycle)


def vintage_column(rows: list[list], *, cycle: int) -> tuple[str, dict[str, float]]:
    """Pick the column ``..YYQ3`` and keep its finite values, by period ``1986:Q2`` or ``1986:06``."""
    ending = f"{cycle % 100:02d}Q3"
    found = [i for i, name in enumerate(rows[0]) if str(name).upper().endswith(ending)]
    if len(found) != 1:
        raise EconomicInputError(f"{len(found)} columns end with {ending}, expected one")
    values = {}
    for row in rows[1:]:
        try:
            number = float(row[found[0]])
        except (TypeError, ValueError, IndexError):
            continue  # "#N/A" and empty cells stay missing
        if math.isfinite(number):
            values[str(row[0])] = number
    late = [p for p in values if _period_start(p) > information_date(cycle)]
    if late:
        raise EconomicInputError(f"column {ending} holds a period after the information date: {late[0]}")
    return str(rows[0][found[0]]), values


def _period_start(period: str) -> date:
    year, part = period.split(":")
    month = 3 * int(part[1]) - 2 if part.upper().startswith("Q") else int(part)
    return date(int(year), month, 1)


def need(values: dict, key: object, what: str) -> float:
    if key not in values:
        raise EconomicInputError(f"{what}: no value for {key}")
    return float(values[key])


# ---------------------------------------------------------------- consumer prices
def read_cpi(paths: list[Path]) -> dict[tuple[str, int, int], float]:
    """Monthly index values by (series, year, month). Corrected months get the value printed first."""
    out: dict[tuple[str, int, int], float] = {}
    for path in paths:
        document = json.loads(path.read_text())
        if document.get("status") != "REQUEST_SUCCEEDED":
            raise EconomicInputError(f"{path.name}: the publisher did not answer with data")
        for series in document["Results"]["series"]:
            for item in series["data"]:
                month = int(item["period"][1:])
                if not item["period"].startswith("M") or month > 12:
                    continue  # M13 is a yearly average
                if int(item["year"]) > LAST_CYCLE or item["value"] == "-":
                    continue
                key = (series["seriesID"], int(item["year"]), month)
                value = float(item["value"])
                if out.setdefault(key, value) != value:
                    raise EconomicInputError(f"two values for {key}")
    out.update({k: v for k, v in CPI_AS_FIRST_PRINTED.items() if k in out})
    return out


def cpi_label(cycle: int) -> str:
    """What is known about the three prices of one election (data/reference/cpi_known_on_august_15.csv)."""
    check_cycle(cycle)
    replaced = {1974: "June 1974", 2000: "June 2000", 2016: "June 2016"}
    if cycle in replaced:
        text = f"{replaced[cycle]} as printed at the time, the others from the BLS file of today"
        return text + ("; equal in a print of February 1974" if cycle == 1974 else "")
    text = "BLS file of today; "
    if cycle == 1970:
        return text + "equal in a print of February 1971"
    if cycle == 1972:
        return text + "equal in prints of February 1971 and July 1972"
    if cycle < 2000:
        return text + "BLS states no correction between December 1974 and September 2000"
    return text + "equal in the prints of the time"


# ------------------------------------------------------------------ state releases
_NAMES = "|".join(sorted((n.replace(" ", r"\s+") for n in STATES), key=len, reverse=True))
_ROW = re.compile(rf"^\W*({_NAMES})(?![A-Za-z-])(?!\s+[A-Za-z])(.*)$")
_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
_HEADING = re.compile(r"^\W*Table\s+\d+\.", re.I)


def _numbers(text: str) -> list[float]:
    """The numbers of one row. Footnote marks before the first value are dropped."""
    text = re.sub(r"\(\s*\d*\s*\)", " ", text)  # (1), 2()
    text = re.sub(r"(\d\.)\s(\d)(?=\s|$|\|)", r"\1\2", text)  # "106. 1" in one old file
    text = re.sub(r"(?:\.\s?){3,}|_+", " ", text)  # dotted lines
    tokens = [t.group() for t in _NUMBER.finditer(text)]
    while tokens and re.fullmatch(r"\d", tokens[0]):
        tokens.pop(0)
    return [float(t.replace(",", "")) for t in tokens]


def _heading_kind(text: str) -> str | None:
    text = " ".join(text.split()).lower()
    if "by state" not in text:
        return None
    season = "nsa" if "not seasonally adjusted" in text else "sa"
    if "seasonally adjusted" not in text:
        return None
    if "civilian labor force" in text:
        return f"labor_{season}"
    if "nonfarm payrolls" in text:
        return f"jobs_{season}"
    return None


def state_rows(pages: list[str]) -> dict[str, dict[str, list[float]]]:
    """First row of each state in each of the four state tables of one release.

    The first row of a state in a payroll table is the total; later rows are industries.
    """
    lines = [line for page in pages for line in page.split("\n")]
    tables: dict[str, dict[str, list[float]]] = {}
    kind: str | None = None
    for i, raw in enumerate(lines):
        line = " ".join(raw.split())
        if _HEADING.match(line):
            nearby = " ".join([line, *(" ".join(x.split()) for x in lines[i + 1 : i + 3])])
            if len(re.findall(r"Table\s+\d+\.", nearby)) > 1:
                nearby = line  # a list of contents, one heading per line
            kind = _heading_kind(nearby)
            continue
        if kind is None:
            continue
        # "District of" stands alone on its line in two old files.
        if re.fullmatch(r"\W*District of\W*", line) and i + 1 < len(lines):
            line = "District of " + " ".join(lines[i + 1].split())
        match = _ROW.match(line)
        if not match:
            continue
        state = STATES[" ".join(match.group(1).split())]
        values = _numbers(match.group(2))
        if len(values) < 8:
            continue
        tables.setdefault(kind, {}).setdefault(state, values)
    return tables


def _decode(text: str) -> str:
    """One old file names each letter by its number: /G74/G85/G78/G69 is JUNE."""
    text = re.sub(r"/G(\d{2,3})(?:\._)?", lambda m: chr(int(m.group(1))), text)
    return text


def _pdf_pages(path: Path) -> tuple[list[str], list[str]]:
    from pypdf import PdfReader

    reader = PdfReader(path)
    plain = [_decode(page.extract_text() or "") for page in reader.pages]
    layout = [_decode(page.extract_text(extraction_mode="layout") or "") for page in reader.pages]
    return plain, layout


def read_state_release(path: Path, *, cycle: int) -> pd.DataFrame:
    """Rates and jobs of June and of June a year before, for 50 states and DC."""
    check_cycle(cycle)
    plain, layout = _pdf_pages(path)
    return parse_state_release(plain, layout, cycle=cycle)


def parse_state_release(plain: list[str], layout: list[str], *, cycle: int) -> pd.DataFrame:
    """Two readings of the same pages: as running text, and by position on the page."""
    check_cycle(cycle)
    published = date.fromisoformat(STATE_RELEASE_DATES[cycle])
    if published > information_date(cycle):
        raise EconomicInputError(f"{cycle}: published after the information date")
    front = " ".join(" ".join(plain[:3]).split())
    if not re.search(rf"JUNE\s+{cycle}", front, re.I):
        raise EconomicInputError(f"{cycle}: the first pages do not name June {cycle}")
    printed = f"{published:%B} {published.day}, {published.year}"
    if printed not in front:
        raise EconomicInputError(f"{cycle}: the first pages do not show the date {printed}")
    first, second = state_rows(plain), state_rows(layout)
    rows = []
    for state in sorted(STATES.values()):
        picked = []
        for tables in (first, second):
            try:
                labor, jobs = tables["labor_sa"][state], tables["jobs_sa"][state]
                raw_jobs = tables["jobs_nsa"][state]
            except KeyError as exc:
                raise EconomicInputError(f"{cycle} {state}: no row in a table ({exc})") from None
            if len(labor) != 12:
                raise EconomicInputError(f"{cycle} {state}: {len(labor)} labor force values, expected 12")
            for k in range(4):  # the printed rate must follow from the two printed counts
                rate = 100 * labor[4 + k] / labor[k]
                if abs(rate - labor[8 + k]) > 0.11:
                    raise EconomicInputError(f"{cycle} {state}: rate {labor[8 + k]} does not fit {rate:.2f}")
            picked.append((labor[8], labor[11], jobs[0], jobs[3], raw_jobs[2], raw_jobs[3]))
        if picked[0] != picked[1]:
            raise EconomicInputError(f"{cycle} {state}: the two readings differ: {picked}")
        rate_before, rate_now, jobs_before, jobs_now, raw_before, raw_now = picked[0]
        # The table without seasonal adjustment is a second statement of the same growth.
        gap = 100 * abs(math.log(jobs_now / jobs_before) - math.log(raw_now / raw_before))
        if gap > JOBS_GAP_LIMIT and (cycle, state) not in JOBS_GAP_AS_PRINTED:
            raise EconomicInputError(
                f"{cycle} {state}: job growth differs by {gap:.1f} points between tables"
            )
        rows.append(
            {
                "cycle": cycle,
                "state_po": state,
                "unemployment_june_before": rate_before,
                "unemployment_june": rate_now,
                "jobs_june_before": jobs_before,
                "jobs_june": jobs_now,
                "jobs_growth_gap_points": round(gap, 3),
                "data_vintage": published.isoformat(),
                "known_by_date": information_date(cycle).isoformat(),
            }
        )
    return pd.DataFrame(rows)

#!/usr/bin/env python
"""New York State Board of Elections results with the county breakdown, as tidy tables.

    python scripts/ny_county_results.py fetch --out <dir>     # two requests, 20 s apart
    python scripts/ny_county_results.py parse <dir> --out <dir>

``fetch`` uses the results site's own search form (https://nyenr.elections.ny.gov/) with
"County Breakdown = Yes": once for Governor, once for every congressional district. It
identifies itself as the research client, keeps the site's session cookie, waits 20
seconds between requests (the site refuses bursts) and stops at the first refusal.

``parse`` reads the saved pages. The site prints one table per contest and county, with a
vote row for each party line a candidate appears on (New York has fusion voting), then
Blank, Void and Write-in rows and a Total Votes row. Every table must add up to its
printed total, and every county table must add up to the contest's All Counties table,
or the page is refused.

These are the State Board's UNOFFICIAL election-night results. The page says so, shows
how many election districts have reported, and may carry a notice that results are
incomplete: ``status.json`` records all three. Never present these counts as certified.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, "src")

from election_prediction.data import state_fetchers as sf  # noqa: E402

BASE = "https://nyenr.elections.ny.gov/"
PAUSE_SECONDS = 20
JOBS = (  # contest id, district id (-1 = all districts), file stem
    ("1", "0", "NY_2026GE_governor_by_county"),
    ("4", "-1", "NY_2026GE_congress_all_by_county"),
)
HEAD = re.compile(r"^(?P<contest>.+?) > (?P<county>.+?) \(Active Registered Voters: (?P<reg>[\d,]+)\)$")
EDS = re.compile(r"Election Districts Reporting: ([\d,]+) of ([\d,]+)")
NOT_A_CANDIDATE = {"Blank": "blank", "Void": "void", "Write-in": "write_in"}
MAJOR = {"DEM": "DEMOCRAT", "REP": "REPUBLICAN"}


def hidden_fields(page: str) -> dict[str, str]:
    out = {}
    for tag in re.findall(r"<input[^>]*>", page):
        name, kind, value = (re.search(rf'{k}="([^"]*)"', tag) for k in ("name", "type", "value"))
        if name and kind and kind.group(1) == "hidden":
            out[name.group(1)] = html.unescape(value.group(1)) if value else ""
    return out


def fetch(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    opener = sf._opener()
    started = datetime.now(UTC).isoformat()
    home = sf._get(opener, BASE).decode("utf-8", "replace")
    (out / "NY_2026GE_home.html").write_text(home)
    log = []
    for contest, district, stem in JOBS:
        time.sleep(PAUSE_SECONDS)
        form = hidden_fields(home) | {
            "ctl00$HomePage$ddContest": contest,
            "ctl00$HomePage$ddDistrict": district,
            "ctl00$HomePage$ddCountyBreakDown": "Y",
            "ctl00$HomePage$hidContest": contest,
            "ctl00$HomePage$hidDistrict": district,
            "ctl00$HomePage$btnGo": "Search",
        }
        retrieved = datetime.now(UTC).isoformat()
        body = sf._get(
            opener,
            BASE,
            urllib.parse.urlencode(form).encode(),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        (out / f"{stem}.html").write_bytes(body)
        log.append({"file": f"{stem}.html", "retrieved_at": retrieved, "bytes": len(body)})
    record = {"site": BASE, "client": sf.USER_AGENT, "home_retrieved_at": started, "requests": log}
    (out / "fetch_log.json").write_text(json.dumps(record, indent=2) + "\n")


def _int(text: str) -> int:
    return int(text.replace(",", ""))


def _clean(cell: object) -> str:
    return " ".join(cell.get_text(" ", strip=True).replace("\xa0", " ").split())  # type: ignore[attr-defined]


def parse_page(page: str, source: str) -> pd.DataFrame:
    """One row per contest, county, candidate and party line, plus blank/void/write-in rows."""
    from bs4 import BeautifulSoup

    rows: list[dict] = []
    for table in BeautifulSoup(page, "lxml").find_all("table", class_="datatable"):
        head = table.find("td", class_=re.compile("^resultsHeader(CountyBreakdown)?$"))
        if head is None or "Active Registered Voters" not in _clean(head):
            continue  # layout tables and the "last updated" banner share the class
        match = HEAD.match(_clean(head))
        if not match:
            raise ValueError(f"{source}: unreadable section header {_clean(head)!r}")
        right = table.find("td", class_=re.compile("^resultsHeader(CountyBreakdown)?Right$"))
        reporting = EDS.search(_clean(right)) if right else None
        if not reporting:
            raise ValueError(f"{source}: {match['contest']} > {match['county']}: no districts-reporting line")
        base = {
            "contest": match["contest"],
            "county": match["county"].strip(),
            "active_registered_voters": _int(match["reg"]),
            "eds_reporting": _int(reporting[1]),
            "eds_total": _int(reporting[2]),
        }
        candidate, total, body = None, None, []
        for tr in table.find_all("tr"):
            if tr.find_parent("table") is not table:
                continue
            cells = tr.find_all("td", recursive=False)
            if not cells or cells[0].find("table"):
                continue
            texts = [_clean(c) for c in cells]
            if texts[0].startswith("Total Votes"):
                total = _int(next(t for t in reversed(texts) if re.fullmatch(r"[\d,]+", t)))
                continue
            if cells[0].has_attr("rowspan"):
                candidate, texts = texts[0], texts[1:]
            if candidate is None or len(texts) < 4 or not re.fullmatch(r"[\d,]+", texts[3]):
                continue
            body.append(
                {
                    **base,
                    "candidate": candidate,
                    "row_type": NOT_A_CANDIDATE.get(candidate, "candidate"),
                    "party_line": texts[0],
                    "votes": _int(texts[3]),
                }
            )
        where = f"{source}: {base['contest']} > {base['county']}"
        if total is None:
            raise ValueError(f"{where}: no Total Votes row")
        if sum(r["votes"] for r in body) != total:
            raise ValueError(f"{where}: rows do not add up to Total Votes")
        rows += [{**r, "total_votes": total} for r in body]
    if not rows:
        raise ValueError(f"{source}: no result tables")
    frame = pd.DataFrame(rows)
    keys = ["contest", "candidate", "party_line"]
    statewide = frame[frame.county == "All Counties"].groupby(keys, dropna=False)["votes"].sum()
    counties = frame[frame.county != "All Counties"].groupby(keys, dropna=False)["votes"].sum()
    gap = statewide.subtract(counties, fill_value=0)
    if (gap != 0).any():
        raise ValueError(f"{source}: county rows differ from All Counties: {gap[gap != 0].to_dict()}")
    return frame


def by_candidate(long: pd.DataFrame) -> pd.DataFrame:
    """Fusion lines summed per candidate. A candidate's party is the major line they hold."""
    people = long[long.row_type == "candidate"]
    lines = people.groupby(["contest", "county", "candidate"])["party_line"].agg(lambda s: sorted(set(s)))
    major = lines.map(lambda ls: next((MAJOR[x] for x in ls if x in MAJOR), "OTHER")).rename("party")
    votes = people.groupby(["contest", "county", "candidate"])["votes"].sum()
    meta = long.groupby(["contest", "county"])[["eds_reporting", "eds_total", "total_votes"]].first()
    out = pd.concat([votes, major, lines.map("+".join).rename("party_lines")], axis=1).reset_index()
    return out.merge(meta.reset_index(), on=["contest", "county"])


def page_status(page: str) -> dict:
    text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", page)))
    text = " ".join(text.split())
    updated = re.search(r"\d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d{2}:\d{2} [AP]M", text)
    notice = re.search(r"Please be advised that these results[^.]*\.[^.]*\.", text)
    return {
        "labelled": "unofficial" if "Unofficial Election Night Results" in text else "unknown",
        "site_last_updated": updated.group(0) if updated else None,
        "notice": notice.group(0) if notice else None,
    }


def parse(source: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    frames, status = [], {}
    for path in sorted(source.glob("NY_2026GE_*_by_county.html")):
        page = path.read_text(encoding="utf-8", errors="replace")
        frames.append(parse_page(page, path.name).assign(source_file=path.name))
        status[path.name] = page_status(page)
    long = pd.concat(frames, ignore_index=True)
    long.to_csv(out / "ny_2026_unofficial_county_by_party_line.csv", index=False)
    by_candidate(long).to_csv(out / "ny_2026_unofficial_county_by_candidate.csv", index=False)
    reporting = long[long.county == "All Counties"].groupby("contest")[["eds_reporting", "eds_total"]].first()
    status["districts_reporting"] = reporting.reset_index().to_dict(orient="records")
    (out / "status.json").write_text(json.dumps(status, indent=2) + "\n")
    print(f"{long.contest.nunique()} contests, {len(long)} rows -> {out}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch").add_argument("--out", type=Path, required=True)
    p = sub.add_parser("parse")
    p.add_argument("source", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.command == "fetch":
        fetch(args.out)
    else:
        parse(args.source, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

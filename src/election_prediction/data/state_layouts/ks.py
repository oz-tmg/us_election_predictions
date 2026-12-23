"""Kansas: Secretary of State "Official Vote Totals" PDF for a general election.

The text layer lists each race as a heading line (``United States Senate``, ``United
States House of Representatives N``) followed by one line per candidate:
``<party>-<name> <votes> <percent>%``, the party being a short prefix (``D``, ``R``,
``L``, ..., and a lowercase ``i`` for an independent). The PDF prints no contest total and
no write-in line, so the only check the file allows is internal: every printed percentage
must equal the candidate's share of the listed votes. A race that fails it was mis-read and
the file is refused. That check cannot see a lost candidate with a very small share, so
inside a federal race a line that starts or ends like a candidate line without being one
is refused too, instead of being taken for the next race heading.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

_HOUSE = re.compile(r"^United States House of Representatives (\d{1,2})$")
_SENATE = "United States Senate"
_CANDIDATE = re.compile(
    r"^(?P<party>[A-Z]{1,3}|i)-(?P<name>.+?) (?P<votes>\d[\d,]*) (?P<pct>\d{1,3}\.\d{2})%$"
)
# A party prefix at the start, or figures and a percent sign at the end.
_CANDIDATE_LIKE = re.compile(r"^(?:[A-Z]{1,3}|i)-|\d ?%$")
_ELECTION = re.compile(r"^(\d{4}) General Election$")
_STATUS = re.compile(r"^(Official|Unofficial) Vote Totals(?: Page \d+ of \d+)?$")
_FURNITURE = re.compile(
    r"^(Race|Candidate|Votes|Percent|Race Candidate Votes Percent|Kansas Secretary of State"
    r"|\d{4} General Election|Official Vote Totals( Page \d+ of \d+)?|Page \d+ of \d+)$"
)


class _Candidate(TypedDict):
    party: str
    votes: int
    pct: float


def kansas_lines(lines: Sequence[str], *, source: str = "") -> list[dict[str, object]]:
    """The "Official Vote Totals" text layer, one row per U.S. House / Senate race."""
    contests: dict[tuple[str, int | None], list[_Candidate]] = {}
    current: list[_Candidate] | None = None
    for raw in lines:
        line = " ".join(raw.split())
        if not line or _FURNITURE.match(line):
            continue
        if candidate := _CANDIDATE.match(line):
            if current is not None:
                current.append(
                    {
                        "party": candidate["party"],
                        "votes": int(candidate["votes"].replace(",", "")),
                        "pct": float(candidate["pct"]),
                    }
                )
            continue
        if current is not None and _CANDIDATE_LIKE.search(line):
            raise ValueError(f"{source}: unreadable candidate line in a federal race: {line!r}")
        # Any other line is a race heading; only the federal ones are kept.
        house = _HOUSE.match(line)
        key = ("us_house", int(house.group(1))) if house else ("us_senate", None) if line == _SENATE else None
        if key is None:
            current = None
            continue
        if key in contests:
            raise ValueError(f"{source}: {line!r} appears twice")
        current = contests[key] = []
    rows = []
    for (office, district), candidates in contests.items():
        where = f"{source} {office} {district or ''}".strip()
        total = sum(c["votes"] for c in candidates)
        if not candidates or total == 0:
            raise ValueError(f"{where}: no candidate lines")
        for c in candidates:
            if abs(100 * c["votes"] / total - c["pct"]) > 0.0051:
                raise ValueError(f"{where}: printed {c['pct']}% does not match {c['votes']} of {total} votes")
        frame = pd.DataFrame(candidates)[["party", "votes"]]
        rows.append(from_candidates(frame, state_po="KS", office=office, district_num=district))
    if not rows:
        raise ValueError(f"{source}: no U.S. House or Senate race found")
    return rows


def _text_layer(path: Path) -> list[str]:
    from pypdf import PdfReader

    return [ln for page in PdfReader(path).pages for ln in (page.extract_text() or "").splitlines()]


@register("KS")
def kansas(paths: Sequence[Path]) -> pd.DataFrame:
    """``<year>-General-Election-Official-Vote-Totals.pdf`` (text layer)."""
    rows: list[dict[str, object]] = []
    for path in paths:
        rows.extend(kansas_lines(_text_layer(path), source=path.name))
    return pd.DataFrame(rows)


def _printed(lines: Sequence[str], *, source: str = "") -> tuple[set[int], set[str]]:
    """The years of the ``<year> General Election`` lines and the status words of ``... Vote Totals``.

    Both are page-header lines of their own. A text layer without the ``Kansas Secretary of
    State`` header line is not this report.
    """
    body = [" ".join(raw.split()) for raw in lines]
    if "Kansas Secretary of State" not in body:
        raise ValueError(f"{source}: not a Kansas Secretary of State vote totals report")
    years = {int(m.group(1)) for line in body if (m := _ELECTION.match(line))}
    return years, {m.group(1).lower() for line in body if (m := _STATUS.match(line))}


@register_printed_facts("KS")
def kansas_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """What the page headers print: the general election's year and ``Official`` (or ``Unofficial``)."""
    years: set[int] = set()
    labels: set[str] = set()
    for path in paths:
        file_years, file_labels = _printed(_text_layer(path), source=path.name)
        years |= file_years
        labels |= file_labels
    facts: dict[str, object] = {}
    if years:
        facts["election_years"] = years
    if len(labels) == 1:
        facts["label"] = labels.pop()
    return facts

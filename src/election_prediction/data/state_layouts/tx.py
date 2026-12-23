"""Texas: the Secretary of State's "Official Canvass Report" tabulation.

After the canvass the Governor signs a Statement of Canvass; the PDF the Secretary of
State posts is that statement (scanned pages) followed by the tabulation it certifies,
headed ``Texas Secretary of State / Official Canvass Report``. The tabulation pages are
rotated, and the plain text order interleaves the columns, so the rows are rebuilt from
the position of each text run: one visual row per candidate (``NAME PARTY VOTES PCT %``),
an office row above them and a ``Total N`` row below.

Only ``U. S. SENATOR`` and ``U. S. REPRESENTATIVE DISTRICT N`` are kept. Each contest's
candidates must add up to its printed ``Total`` row, or the file is refused.

An office row ends with the voter registration count and the turnout percentage, so it has
the shape of a candidate row. The two are told apart by the party code, which must be one
the report uses (``_PARTIES``); a row with figures that is neither a candidate row nor the
open contest's own heading means the open contest never got its ``Total`` row, and the
file is refused instead of running one contest into the next.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

_HOUSE = re.compile(r"^U\. ?S\. REPRESENTATIVE,? DISTRICT (\d{1,2})\b")
_SENATE = re.compile(r"^U\. ?S\. SENATOR\b")
_SPECIAL = re.compile(r"UNEXPIRED|SPECIAL", re.IGNORECASE)
_CANDIDATE = re.compile(
    r"^(?P<name>.+?) (?P<party>[A-Z]{2,4}) (?P<votes>\d[\d,]*) (?P<pct>\d{1,3}\.\d{2}) %$"
)
#: The party codes of the 2026 report's candidate rows (``WRI`` is a write-in).
_PARTIES = frozenset({"DEM", "GRE", "IND", "LIB", "REP", "WRI"})
_FIGURES = re.compile(r" \d[\d,]* \d{1,3}\.\d{2} %$")
_TOTAL = re.compile(r"^Total (\d[\d,]*)$")
# The page footer is printed either way round: date and time first, or the page number first.
_FURNITURE = re.compile(
    r"^(Texas Secretary of State|Official Canvass Report|\d{4} [A-Z0-9 ]*GENERAL ELECTION"
    r"|[A-Z][a-z]+ \d{2}, \d{4}"
    r"|(?:(?:OFFICE NAME|CANVASS|VOTES|PERCENT|VOTER|REGISTRATION|COUNT|TURNOUT) ?)+"
    r"|\d{2}/\d{2}/\d{4} .*|.*\bPage \d+ of \d+|Page \d+ of \d+ \d{2}/\d{2}/\d{4} .*)$"
)
_ELECTION = re.compile(r"^(?:(\d{4}) [A-Z0-9 ]*GENERAL ELECTION|[A-Z][a-z]+ \d{2}, (\d{4}))$")
_STATUS = re.compile(r"^(Official|Unofficial) Canvass Report$")


class _Candidate(TypedDict):
    party: str
    votes: int


def visual_rows(path: Path) -> list[str]:
    """Every visual row of the rotated tabulation pages, cells joined left to right."""
    from pypdf import PdfReader

    rows: list[str] = []
    for page in PdfReader(path).pages:
        runs: list[tuple[float, float, str]] = []

        def visit(text, cm, tm, _font, _size, runs=runs):  # noqa: ANN001 - pypdf visitor signature
            # Rotated text only: the scanned statement pages carry an upright OCR layer.
            if text and text.strip() and abs(tm[0]) < 0.01 and abs(tm[1]) > 0.5:
                x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
                y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
                runs.append((x, y, " ".join(text.split())))

        page.extract_text(visitor_text=visit)
        by_row: dict[int, list[tuple[float, str]]] = defaultdict(list)
        for x, y, text in runs:
            by_row[round(x)].append((y, text))
        rows.extend(" ".join(t for _y, t in sorted(by_row[key])) for key in sorted(by_row))
    return rows


def texas_rows(rows: Sequence[str], *, source: str = "") -> list[dict[str, object]]:
    """Canvass report rows, one race row per U.S. House / Senate contest.

    A row that is neither furniture, a candidate nor a ``Total`` opens a contest when none
    is open. Inside an open contest a row without figures is a wrapped name or the rest of
    a wrapped heading and is skipped, which the ``Total`` check makes safe; so is the
    contest's own heading printed again. Any other row with figures, and any federal
    heading, is refused there: it is the next contest arriving before this one's ``Total``
    row, or a candidate row whose party code is not one the report uses.
    """
    out: list[dict[str, object]] = []
    seen: set[tuple[str, int | None]] = set()
    office: tuple[str, int | None] | None = None  # the open contest, when federal
    is_open, heading = False, ""
    candidates: list[_Candidate] = []
    for raw in rows:
        row = " ".join(raw.split())
        if not row or _FURNITURE.match(row):
            continue
        if total := _TOTAL.match(row):
            if not is_open:
                raise ValueError(f"{source}: 'Total' row outside a contest: {row!r}")
            if office is not None:
                where = f"{source} {office[0]} {office[1] or ''}".strip()
                printed = int(total.group(1).replace(",", ""))
                if not candidates or sum(c["votes"] for c in candidates) != printed:
                    raise ValueError(f"{where}: candidates do not add up to the printed Total ({printed})")
                if office in seen:
                    raise ValueError(f"{where}: contest appears twice")
                seen.add(office)
                frame = pd.DataFrame(candidates)[["party", "votes"]]
                out.append(from_candidates(frame, state_po="TX", office=office[0], district_num=office[1]))
            office, is_open, candidates = None, False, []
            continue
        if is_open:
            candidate = _CANDIDATE.match(row)
            if candidate is not None and candidate["party"] in _PARTIES:
                if office is not None:
                    candidates.append(
                        {"party": candidate["party"], "votes": int(candidate["votes"].replace(",", ""))}
                    )
            elif row != heading and (_FIGURES.search(row) or _HOUSE.match(row) or _SENATE.match(row)):
                raise ValueError(
                    f"{source}: {heading!r} has no Total row before {row!r} "
                    f"(a contest heading, or a candidate row without a party code the report uses)"
                )
            continue
        is_open, heading = True, row
        if _SPECIAL.search(row):
            office = None
        elif house := _HOUSE.match(row):
            office = ("us_house", int(house.group(1)))
        elif _SENATE.match(row):
            office = ("us_senate", None)
        else:
            office = None
    if is_open and office is not None:
        raise ValueError(f"{source}: {office} has no Total row")
    if not out:
        raise ValueError(f"{source}: no U.S. House or Senate contest found")
    return out


@register("TX")
def texas(paths: Sequence[Path]) -> pd.DataFrame:
    """The Statement of Canvass PDF (or the canvass report on its own)."""
    rows: list[dict[str, object]] = []
    for path in paths:
        rows.extend(texas_rows(visual_rows(path), source=path.name))
    return pd.DataFrame(rows)


def printed_rows(rows: Sequence[str], *, source: str = "") -> tuple[set[int], set[str]]:
    """The election years and status words in the tabulation's page headers.

    Every page is headed ``Texas Secretary of State``, ``Official Canvass Report``,
    ``<year> NOVEMBER GENERAL ELECTION`` and the election date (``November 03, 2026``). The
    date and time in the page footer say when the report was printed and are not read.
    """
    body = [" ".join(raw.split()) for raw in rows]
    if "Texas Secretary of State" not in body:
        raise ValueError(f"{source}: not a Texas Secretary of State canvass report")
    years = {int(m.group(1) or m.group(2)) for row in body if (m := _ELECTION.match(row))}
    return years, {m.group(1).lower() for row in body if (m := _STATUS.match(row))}


@register_printed_facts("TX")
def texas_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """What the tabulation pages print about themselves: the election year and ``Official``."""
    years: set[int] = set()
    labels: set[str] = set()
    for path in paths:
        file_years, file_labels = printed_rows(visual_rows(path), source=path.name)
        years |= file_years
        labels |= file_labels
    facts: dict[str, object] = {}
    if years:
        facts["election_years"] = years
    if len(labels) == 1:
        facts["label"] = labels.pop()
    return facts

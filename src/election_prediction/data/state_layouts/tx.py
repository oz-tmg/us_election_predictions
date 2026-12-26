"""Texas: the Secretary of State's "Official Canvass Report" tabulation.

The tabulation is headed ``Texas Secretary of State / Official Canvass Report`` and comes
in two prints. For 2026 the Secretary of State posts the Governor's Statement of Canvass:
the signed statement (scanned pages) followed by the tabulation it certifies, on rotated
pages. For 2024 the results site offers the tabulation alone, on upright pages. The plain
text order interleaves the columns in both, so the rows are rebuilt from the position of
each text run: one visual row per candidate (``NAME PARTY VOTES PCT %``), an office row
above them and a total row below. The 2024 print words the total ``Total Votes N`` where
2026 has ``Total N``, and drops trailing zeros from the percentages (``0.6 %``, ``100 %``).

Only ``U. S. SENATOR`` and ``U. S. REPRESENTATIVE DISTRICT N`` are kept. A title that names
a federal seat in any other words is refused, not passed over; only the same titles with
the report's ending ``- UNEXPIRED TERM`` are another contest and are left out.

What the report prints about itself has to agree with what was read, or the file is
refused: each contest's candidates must add up to its total row and stand in the printed
percentages, the pages must run from the first to the last of ``Page N of M``, and the
contests must be as many as the last page counts (``Total Races N`` in 2026, ``Total
Offices = N`` in 2024).

An office row ends with the voter registration count and the turnout percentage, so it has
the shape of a candidate row. The two are told apart by the party code, which must be one
the report uses (``_PARTIES``); a row with figures that is neither a candidate row nor the
open contest's own heading means the open contest never got its ``Total`` row, and the
file is refused instead of running one contest into the next. On upright pages every cell
is a run of its own, so there the figures are also checked against the column headings they
stand under.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

_HOUSE = re.compile(r"^U\. ?S\. REPRESENTATIVE,? DISTRICT (\d{1,2})$")
_SENATE = re.compile(r"^U\. ?S\. SENATOR$")
_UNEXPIRED = " - UNEXPIRED TERM"
_SPECIAL = re.compile(r"UNEXPIRED|SPECIAL", re.IGNORECASE)
#: Any wording of a federal seat, in capitals or not; ``STATE SENATOR`` and ``STATE
#: REPRESENTATIVE`` are not one, and no other title of the two reports is caught.
_FEDERAL = re.compile(
    r"\bU\. ?S\b|\bUS\b|\bUNITED STATES\b|\bCONGRESS|\bHOUSE\b|\bREP\b"
    r"|(?<!\bSTATE )\b(?:SENAT|REPRESENTATIVE)",
    re.IGNORECASE,
)
# 2026 prints two decimals everywhere; 2024 drops trailing zeros and then the point.
_PCT = r"\d{1,3}(?:\.\d{1,2})?"
_CANDIDATE = re.compile(rf"^(?P<name>.+?) (?P<party>[A-Z]{{2,4}}) (?P<votes>\d[\d,]*) (?P<pct>{_PCT}) %$")
#: The party codes of the candidate rows of both reports (``WRI`` is a write-in).
_PARTIES = frozenset({"DEM", "GRE", "IND", "LIB", "REP", "WRI"})
_FIGURES = re.compile(rf" \d[\d,]* {_PCT} %$")
_TOTAL = re.compile(r"^Total (?:Votes )?(\d[\d,]*)$")
_CONTESTS = re.compile(r"^Total (?:Races|Offices =) (\d+)$")
_PAGE = re.compile(r"\bPage (\d+) of (\d+)\b")
# The page footer is printed either way round: date and time first, or the page number first.
_FURNITURE = re.compile(
    r"^(Texas Secretary of State|Official Canvass Report|\d{4} [A-Z0-9 ]*GENERAL ELECTION"
    r"|[A-Z][a-z]+ \d{2}, \d{4}"
    r"|(?:(?:OFFICE NAME|CANVASS|VOTES|PERCENT|VOTER|REGISTRATION|COUNT|TURNOUT) ?)+"
    r"|\d{2}/\d{2}/\d{4} .*|.*\bPage \d+ of \d+|Page \d+ of \d+ \d{2}/\d{2}/\d{4} .*)$"
)
_ELECTION = re.compile(r"^(?:(\d{4}) [A-Z0-9 ]*GENERAL ELECTION|[A-Z][a-z]+ \d{2}, (\d{4}))$")
_TITLE = "Texas Secretary of State"
_STATUS = re.compile(r"^(Official|Unofficial) Canvass Report$")


class _Candidate(TypedDict):
    party: str
    votes: int
    percent: float


_Cells = list[tuple[float, str]]  # one visual row: (distance from the left edge, text)


def _is_candidate(row: str) -> bool:
    match = _CANDIDATE.match(row)
    return match is not None and match["party"] in _PARTIES


def _check_columns(rows: Sequence[_Cells], *, source: str = "") -> None:
    """Every figure on an upright page must stand under the heading its row is read by.

    A column starts at the leftmost word of its heading. A candidate's figures stand under
    ``CANVASS VOTES`` and ``CANVASS PERCENT``, an office's under ``VOTER REGISTRATION COUNT``
    and ``TURNOUT``.
    """
    at: dict[str, list[float]] = defaultdict(list)
    for left, text in (cell for cells in rows for cell in cells):
        at[text].append(left)
    words = ("OFFICE NAME", "VOTES", "PERCENT", "REGISTRATION", "TURNOUT")
    if any(len(at[word]) != 1 for word in words) or len(at["CANVASS"]) != 2:
        raise ValueError(f"{source}: the column headings of a page are not those of the canvass report")
    first, second = sorted(at["CANVASS"])
    starts = [at["OFFICE NAME"][0], min(first, at["VOTES"][0]), min(second, at["PERCENT"][0])]
    starts += [at["REGISTRATION"][0], at["TURNOUT"][0]]
    if starts != sorted(set(starts)):
        raise ValueError(f"{source}: the columns of a page are not in the canvass report's order")
    for cells in rows:
        row = " ".join(text for _left, text in cells)
        if _FURNITURE.match(row) or _TOTAL.match(row):
            continue
        under = [sum(left >= start for start in starts) for left, _text in cells if left >= starts[1]]
        if under != ([2, 3] if _is_candidate(row) else [4, 5] if _FIGURES.search(row) else []):
            raise ValueError(f"{source}: the figures of {row!r} are not under the headings expected for it")


def visual_rows(path: Path) -> list[str]:
    """Every visual row of the tabulation pages, cells joined left to right.

    A page with rotated text is read by that text alone. An upright page is read when it
    carries the report's two title rows; without them it is one of the scanned statement
    pages, whose upright text is a machine reading of the scan, and is passed over.
    """
    from pypdf import PdfReader

    rows: list[str] = []
    for page in PdfReader(path).pages:
        rotated: dict[int, _Cells] = defaultdict(list)
        upright: dict[int, _Cells] = defaultdict(list)

        def visit(text, cm, tm, _font, _size, rotated=rotated, upright=upright):  # noqa: ANN001 - pypdf visitor
            if not text or not text.strip():
                return
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            cell = " ".join(text.split())
            if abs(tm[0]) < 0.01 and abs(tm[1]) > 0.5:
                rotated[round(x)].append((y, cell))
            elif abs(tm[1]) < 0.01 and abs(tm[0]) > 0.5:
                upright[-round(y)].append((x, cell))

        page.extract_text(visitor_text=visit)
        cells = [sorted((rotated or upright)[key]) for key in sorted(rotated or upright)]
        printed = [" ".join(text for _left, text in row) for row in cells]
        if not rotated:
            if _TITLE not in printed or not any(_STATUS.match(row) for row in printed):
                continue
            _check_columns(cells, source=path.name)
        rows.extend(printed)
    return rows


def check_complete(rows: Sequence[str], *, source: str = "") -> None:
    """The pages and the contests of a whole report must be as many as it prints."""
    body = [" ".join(raw.split()) for raw in rows]
    pages = [(int(m.group(1)), int(m.group(2))) for row in body if (m := _PAGE.search(row))]
    if not pages or sorted(pages) != [(n, pages[0][1]) for n in range(1, pages[0][1] + 1)]:
        raise ValueError(f"{source}: the page footers do not run from the first page to the last, once each")
    printed = [int(m.group(1)) for row in body if (m := _CONTESTS.match(row))]
    read = sum(_TOTAL.match(row) is not None for row in body)
    if printed != [read]:
        raise ValueError(f"{source}: {read} contests were read, and the report counts {printed or 'none'}")


def texas_rows(rows: Sequence[str], *, source: str = "") -> list[dict[str, object]]:
    """Canvass report rows, one race row per U.S. House / Senate contest.

    A row that is neither furniture, a candidate nor a ``Total`` opens a contest when none is
    open; a candidate or ``Total`` row there has lost its contest's heading and is refused,
    and so is a heading with figures and no title. Inside an open contest a row without
    figures is a wrapped name or the rest of a wrapped heading and is skipped, which the
    ``Total`` check makes safe; so is the contest's own heading printed again. Any other row
    with figures, and any federal heading, is refused there: it is the next contest arriving
    before this one's ``Total`` row, or a candidate row whose party code is not one the
    report uses. A federal heading that goes on in a second row to name another term is
    refused too: read by its first row alone it would pass for the regular contest.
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
                if any(
                    abs(100 * c["votes"] - c["percent"] * printed) > 0.00501 * printed for c in candidates
                ):
                    raise ValueError(f"{where}: a candidate's votes are not the printed percentage")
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
                        {
                            "party": candidate["party"],
                            "votes": int(candidate["votes"].replace(",", "")),
                            "percent": float(candidate["pct"]),
                        }
                    )
            elif row != heading and (_FIGURES.search(row) or _FEDERAL.search(row) or _CONTESTS.match(row)):
                raise ValueError(
                    f"{source}: {heading!r} has no Total row before {row!r} "
                    f"(a contest heading, or a candidate row without a party code the report uses)"
                )
            elif row != heading and office is not None and _SPECIAL.search(row):
                raise ValueError(f"{source}: the title {heading!r} goes on in a second row, {row!r}")
            continue
        if _CONTESTS.match(row):
            continue
        if _is_candidate(row):
            raise ValueError(f"{source}: candidate row outside a contest: {row!r}")
        is_open, heading = True, row
        title = _FIGURES.sub("", f" {row}").strip()
        if not title:
            raise ValueError(f"{source}: a contest heading has figures but no title: {row!r}")
        term = title.removesuffix(_UNEXPIRED)
        house, senate = _HOUSE.match(term), _SENATE.match(term)
        if _FEDERAL.search(title) and not house and not senate:
            raise ValueError(f"{source}: {title!r} is not a federal contest title the report is known to use")
        if term != title:
            office = None
        elif house:
            office = ("us_house", int(house.group(1)))
        else:
            office = ("us_senate", None) if senate else None
    if is_open and office is not None:
        raise ValueError(f"{source}: {office} has no Total row")
    if not out:
        raise ValueError(f"{source}: no U.S. House or Senate contest found")
    return out


@register("TX")
def texas(paths: Sequence[Path]) -> pd.DataFrame:
    """The Statement of Canvass PDF, or the canvass report on its own."""
    rows: list[dict[str, object]] = []
    for path in paths:
        printed = visual_rows(path)
        rows.extend(texas_rows(printed, source=path.name))
        check_complete(printed, source=path.name)
    return pd.DataFrame(rows)


def printed_rows(rows: Sequence[str], *, source: str = "") -> tuple[set[int], set[str]]:
    """The election years and status words in the tabulation's page headers.

    Every page is headed ``Texas Secretary of State``, ``Official Canvass Report``,
    the election's name (``2026 NOVEMBER GENERAL ELECTION``, ``2024 NOVEMBER 5TH GENERAL
    ELECTION``) and its date (``November 03, 2026``). The date and time in the page footer say
    when the report was printed and are not read.
    """
    body = [" ".join(raw.split()) for raw in rows]
    if _TITLE not in body:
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

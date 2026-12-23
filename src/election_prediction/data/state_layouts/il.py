"""Illinois: State Board of Elections "Official Canvass" PDF (``<year>GEOfficialVote.pdf``).

Each contest opens with its office (``UNITED STATES SENATOR``, or ``REPRESENTATIVE IN
CONGRESS`` and ``<ORDINAL> CONGRESSIONAL DISTRICT``), a ``PLURALITY n(PTY)`` line and one
line per candidate: ``(Won) Name PTY votes pct%`` for the winner, ``Name PTY votes % pct``
for the others and ``Name votes % pct W-I`` for write-ins. A county table follows, and a
contest that runs over several pages repeats its office and plurality lines without the
candidates.

The PDF's plain text layer breaks words and numbers across lines, so the pages are read
in pypdf's layout mode, which keeps each printed line whole. The county tables glue the
plurality column onto a vote column and are not read. The checks are the document's own
arithmetic: the plurality is the winner's lead over the runner-up, and every printed
percentage is that line's share of the candidates added up.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts

_ORDINALS = (
    "FIRST SECOND THIRD FOURTH FIFTH SIXTH SEVENTH EIGHTH NINTH TENTH ELEVENTH TWELFTH THIRTEENTH "
    "FOURTEENTH FIFTEENTH SIXTEENTH SEVENTEENTH EIGHTEENTH NINETEENTH TWENTIETH"
).split()
_DISTRICT = re.compile(r"^([A-Z]+) CONGRESSIONAL DISTRICT$")
_PLURALITY = re.compile(r"^PLURALITY (\d[\d,]*)\(([A-Z-]{1,4})\)$")
_WON = re.compile(
    r"^\(Won\) (?P<name>.+?) (?P<party>[A-Z]{2,4}) (?P<votes>\d[\d,]*) (?P<pct>\d{1,3}\.\d\d) ?%$"
)
_LOST = re.compile(r"^(?P<name>.+?) (?P<party>[A-Z]{2,4}) (?P<votes>\d[\d,]*) % (?P<pct>\d{1,3}\.\d\d)$")
_WRITE_IN = re.compile(
    r"^(?P<name>.+?) (?P<votes>\d[\d,]*) %(?:(?P<tiny>< \.01)| (?P<pct>\d{1,3}\.\d\d)) W-I$"
)
# The county table opens with a row of party codes (absent when only write-ins follow) and its header.
_TABLE = re.compile(r"^(COUNTY PLURALITY\b|[A-Z]{2,4}( [A-Z]{2,4})*$)")
_STATUS = re.compile(r"^(OFFICIAL|UNOFFICIAL) CANVASS$")
_COVER_DATE = re.compile(r"^[A-Z][a-z]+ \d{1,2}, (\d{4})$")


def _number(text: str) -> int:
    return int(text.replace(",", ""))


def _candidate(line: str) -> dict[str, object] | None:
    if match := _WON.match(line):
        return {"party": match["party"], "votes": _number(match["votes"]), "pct": match["pct"], "won": True}
    if match := _WRITE_IN.match(line):
        return {"party": "W-I", "votes": _number(match["votes"]), "pct": match["pct"], "won": False}
    if match := _LOST.match(line):
        return {"party": match["party"], "votes": _number(match["votes"]), "pct": match["pct"], "won": False}
    return None


def _check(candidates: list[dict], plurality: tuple[int, str], *, where: str) -> None:
    ranked = sorted(candidates, key=lambda c: -int(c["votes"]))
    total = sum(int(c["votes"]) for c in candidates)
    lead = int(ranked[0]["votes"]) - (int(ranked[1]["votes"]) if len(ranked) > 1 else 0)
    if [c["won"] for c in candidates].count(True) != 1 or not ranked[0]["won"]:
        raise ValueError(f"{where}: the '(Won)' line is not the single top candidate")
    if plurality != (lead, ranked[0]["party"]):
        raise ValueError(f"{where}: printed plurality {plurality} is not the winner's lead {lead}")
    for c in candidates:
        share = 100 * int(c["votes"]) / total if total else 0.0
        if (c["pct"] is None and share >= 0.01) or (
            c["pct"] is not None and abs(share - float(c["pct"])) > 0.0051
        ):
            raise ValueError(f"{where}: a printed percentage does not match the candidates added up")


def illinois_lines(lines: Sequence[str], *, source: str = "") -> list[dict[str, object]]:
    """The canvass text (layout mode, all pages in order), one race row per federal contest."""
    body = [text for text in (" ".join(ln.split()) for ln in lines) if text]
    contests: dict[tuple[str, int | None], dict] = {}
    i = 0
    while i < len(body):
        line = body[i]
        i += 1
        if line == "UNITED STATES SENATOR":
            key: tuple[str, int | None] = ("us_senate", None)
        elif line == "REPRESENTATIVE IN CONGRESS":
            d = _DISTRICT.match(body[i]) if i < len(body) else None
            if d is None:
                # Skipping it would leave the district out without a word.
                following = repr(body[i]) if i < len(body) else "the end of the text"
                raise ValueError(f"{source}: 'REPRESENTATIVE IN CONGRESS' is followed by {following}")
            if d.group(1) not in _ORDINALS:
                raise ValueError(f"{source}: unknown district heading {body[i]!r}")
            key, i = ("us_house", _ORDINALS.index(d.group(1)) + 1), i + 1
        else:
            continue
        where = f"{source} {key[0]} {key[1] or ''}".strip()
        plurality = _PLURALITY.match(body[i]) if i < len(body) else None
        if plurality is None:
            # A table of contents entry, or a contest this parser must not guess at
            # (for example an unexpired term printed under the same office name).
            if i < len(body) and re.search(r"UNEXPIRED|VACANCY", body[i]):
                raise ValueError(f"{where}: a second contest for the office needs review")
            continue
        i += 1
        candidates = []
        while i < len(body) and not _TABLE.match(body[i]):
            candidate = _candidate(body[i])
            if candidate is None:
                raise ValueError(f"{where}: unreadable candidate line")
            candidates.append(candidate)
            i += 1
        if i >= len(body):
            raise ValueError(f"{where}: no county table after the candidates")
        printed = (_number(plurality.group(1)), plurality.group(2))
        known = contests.get(key)
        if not candidates:  # a continuation page
            if known is None or known["plurality"] != printed:
                raise ValueError(f"{where}: continuation page without a matching first page")
            continue
        if known is not None:
            raise ValueError(f"{where}: the contest is printed twice")
        _check(candidates, printed, where=where)
        contests[key] = {"plurality": printed, "candidates": candidates}
    if not contests:
        raise ValueError(f"{source}: no U.S. Senate or congressional contest found")
    return [
        from_candidates(
            pd.DataFrame(contest["candidates"])[["party", "votes"]],
            state_po="IL",
            office=office,
            district_num=district,
        )
        for (office, district), contest in contests.items()
    ]


def _layout_lines(path: Path) -> list[str]:
    from pypdf import PdfReader

    return [
        ln
        for page in PdfReader(path).pages
        for ln in page.extract_text(extraction_mode="layout").splitlines()
    ]


@register("IL")
def illinois(paths: Sequence[Path]) -> pd.DataFrame:
    """The Official Canvass PDF."""
    rows: list[dict[str, object]] = []
    for path in paths:
        rows.extend(illinois_lines(_layout_lines(path), source=path.name))
    return pd.DataFrame(rows)


def printed_lines(lines: Sequence[str], *, source: str = "") -> tuple[set[int], set[str]]:
    """The election years and status words the canvass prints on its cover.

    The cover reads ``OFFICIAL CANVASS``, ``General Election`` and the election date
    (``November 3, 2026``) on three lines in a row; a year is read only from that block.
    Text with neither that title nor a federal office line is not this canvass.
    """
    body = [text for text in (" ".join(ln.split()) for ln in lines) if text]
    labels = {m.group(1).lower() for line in body if (m := _STATUS.match(line))}
    if not labels and not {"UNITED STATES SENATOR", "REPRESENTATIVE IN CONGRESS"} & set(body):
        raise ValueError(f"{source}: not an Illinois canvass")
    years = {
        int(date.group(1))
        for title, election, day in zip(body, body[1:], body[2:], strict=False)
        if _STATUS.match(title) and election == "General Election" and (date := _COVER_DATE.match(day))
    }
    return years, labels


@register_printed_facts("IL")
def illinois_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """What the cover prints: the general election's year and ``OFFICIAL``."""
    years: set[int] = set()
    labels: set[str] = set()
    for path in paths:
        file_years, file_labels = printed_lines(_layout_lines(path), source=path.name)
        years |= file_years
        labels |= file_labels
    facts: dict[str, object] = {}
    if years:
        facts["election_years"] = years
    if len(labels) == 1:
        facts["label"] = labels.pop()
    return facts

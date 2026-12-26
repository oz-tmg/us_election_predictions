"""Parse North Carolina's certified statewide contest abstract (public aggregate PDF)."""

from __future__ import annotations

import re
from collections.abc import Sequence

import pandas as pd

from .state_extraction import from_candidates

_FEDERAL = re.compile(r"^US (SENATE|HOUSE OF REPRESENTATIVES DISTRICT (\d{1,2}))\s+")
_VOTES = re.compile(
    r"^(.*?)\s+(?:(DEM|REP|LIB|GRE|CON|UNA)\s+)?"
    r"([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s*$"
)


def parse_lines(lines: Sequence[str]) -> pd.DataFrame:
    """Total, election-day, early, mail and provisional columns; no county duplicates.

    The first choice names the contest, which subsequent choices inherit across page
    breaks. A new non-federal contest ends that inheritance. Blank-party write-ins are
    choices too. Every printed total must equal its four vote-method columns.
    """
    choices = []
    current: tuple[str, int | None] | None = None
    for line in lines:
        match = _VOTES.match(line.strip())
        if match is None:
            continue
        prefix, party = match[1].strip(), match[2] or ""
        if head := _FEDERAL.match(prefix):
            current = ("us_senate", None) if head[1] == "SENATE" else ("us_house", int(head[2]))
            candidate = prefix[head.end() :].strip()
        else:
            # In layout extraction, separate columns have at least two spaces.
            # A contest in the left column is not a continuation candidate.
            if re.search(r"\s{2,}", prefix):
                current = None
            candidate = prefix
        if current is None:
            continue
        values = [int(match[i].replace(",", "")) for i in range(3, 8)]
        if values[0] != sum(values[1:]):
            raise ValueError(f"NC canvass: {candidate}: total differs from vote-method sum")
        if not candidate:
            raise ValueError("NC canvass: missing candidate")
        choices.append(
            {
                "office": current[0],
                "district_num": current[1],
                "candidate": candidate,
                "party": party,
                "votes": values[0],
            }
        )
    if not choices:
        raise ValueError("NC canvass: no federal contests")
    data = pd.DataFrame(choices)
    if data.duplicated(["office", "district_num", "candidate"]).any():
        raise ValueError("NC canvass: repeated candidate; expected statewide contest totals")
    rows = []
    for (office, district), group in data.groupby(["office", "district_num"], dropna=False):
        rows.append(
            from_candidates(
                group,
                state_po="NC",
                office=office,
                district_num=None if pd.isna(district) else int(district),
            )
        )
    return pd.DataFrame(rows)

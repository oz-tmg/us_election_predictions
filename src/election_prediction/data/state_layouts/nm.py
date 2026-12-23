"""New Mexico: Secretary of State results site, the "Federal" statewide results page.

``resultsSW.aspx?type=FED&map=CTY&eid=<election>`` saved as HTML (layout in
``bpro_results``). Contests are headed ``United States Senator`` and ``United States
Representative DISTRICT N``. A federal contest with a printed total of 0 is refused.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts
from .bpro_results import page_contests, pages_printed_facts, require_votes

_HOUSE = re.compile(r"^United States Representative,? DISTRICT (\d{1,2})$", re.IGNORECASE)
_SENATE = re.compile(r"^United States Senator$", re.IGNORECASE)


@register("NM")
def new_mexico(paths: Sequence[Path]) -> pd.DataFrame:
    """The saved "Federal" results page."""
    rows = []
    for path in paths:
        for contest in page_contests(path.read_text(encoding="utf-8", errors="replace"), source=path.name):
            if house := _HOUSE.match(contest.name):
                office, district = "us_house", int(house.group(1))
            elif _SENATE.match(contest.name):
                office, district = "us_senate", None
            else:
                continue
            require_votes(contest, source=path.name)
            frame = pd.DataFrame(contest.candidates, columns=["name", "party", "votes"])[["party", "votes"]]
            rows.append(from_candidates(frame, state_po="NM", office=office, district_num=district))
    if not rows:
        raise ValueError("NM: no U.S. House or Senate contest on the page")
    return pd.DataFrame(rows)


@register_printed_facts("NM")
def new_mexico_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """The election year and status word in the page header (``bpro_results``)."""
    return pages_printed_facts(paths)

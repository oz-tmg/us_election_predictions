"""South Dakota: Secretary of State results site, the "Statewide Races" results page.

``resultsSW.aspx?type=SWR&map=CTY`` saved as HTML (layout in ``bpro_results``). South
Dakota has one at-large House seat, headed ``United States Representative`` with no
district; the page also lists the state offices, which are skipped. A federal contest
with a printed total of 0 is refused.

The site keeps the heading ``Unofficial Results`` after the state canvass, so a capture
from this page cannot be marked certified on the strength of the page itself; the signed
State Canvass is a scanned PDF without a text layer.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import from_candidates, register, register_printed_facts
from .bpro_results import page_contests, pages_printed_facts, require_votes

_OFFICES = {"united states senator": ("us_senate", None), "united states representative": ("us_house", 0)}
_SPECIAL = re.compile(r"SPECIAL|UNEXPIRED|VACANCY", re.IGNORECASE)


@register("SD")
def south_dakota(paths: Sequence[Path]) -> pd.DataFrame:
    """The saved "Statewide Races" results page."""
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
    """The election year and status word in the page header (``bpro_results``)."""
    return pages_printed_facts(paths)

"""Iowa: Secretary of State results site (Clarity), the election's ``summary.zip``.

``summary.csv`` has one row per contest choice. Federal contests are named ``United States
Senator (Vote For 1)`` and ``United States Representative District N (Vote For 1)``. A
candidate nominated by petition has no party label and is counted with the write-in line
as other votes.

``summary.csv`` prints neither the election date nor a status word (the site's settings
file holds them, not the archive), so this state has no printed-facts reader.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ..state_extraction import register
from ..state_parsers import clarity_summary


@register("IA")
def iowa(paths: Sequence[Path]) -> pd.DataFrame:
    """Iowa SOS Clarity ``summary.zip``."""
    return clarity_summary(
        paths,
        state="IA",
        senate=r"^United States Senator\b",
        house=r"^United States Representative,? District (\d+)\b",
    )

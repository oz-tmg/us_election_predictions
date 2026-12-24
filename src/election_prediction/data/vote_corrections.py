"""Single figures of the history that the source gets wrong, corrected from official documents.

``data/reference/vote_corrections.csv`` holds one line for each changed figure: the votes of
one row, the printed total of a contest, or the mark of a write-in. Each line names the
official document with page and checksum. Nothing is worked out here. An entry that no longer
fits the source stops the build, because then the source has changed.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

VOTE_CORRECTIONS = Path(__file__).resolve().parents[3] / "data/reference/vote_corrections.csv"
#: What an entry can change, and the silver column that holds it.
FIELDS = {"votes": "candidatevotes", "total_votes": "totalvotes", "write_in": "writein"}
COLUMNS = [
    "year",
    "state_po",
    "office",
    "district",
    "special",
    "candidate",
    "field",
    "source_value",
    "value",
    "evidence_url",
    "evidence_page",
    "evidence_sha256",
    "second_evidence_url",
    "second_evidence_page",
    "second_evidence_sha256",
    "note",
    "added_on",
]
_OPTIONAL = {"district", "candidate", "second_evidence_url", "second_evidence_page", "second_evidence_sha256"}
_TRUTH = {"true": True, "false": False}


class VoteCorrectionError(ValueError):
    """An entry of the table is incomplete, or does not fit the source."""


def load_vote_corrections(path: str | Path = VOTE_CORRECTIONS) -> pd.DataFrame:
    """Read and check the table."""
    df = pd.read_csv(path, dtype=str, comment="#", keep_default_na=False)
    if missing := [c for c in COLUMNS if c not in df.columns]:
        raise VoteCorrectionError(f"{Path(path).name} lacks the columns {missing}")
    df = df[COLUMNS].apply(lambda s: s.str.strip())
    for n, row in enumerate(df.to_dict("records"), start=1):
        where = f"{Path(path).name}, entry {n}"
        if blank := [c for c in COLUMNS if c not in _OPTIONAL and not row[c]]:
            raise VoteCorrectionError(f"{where}: {blank} must be filled in")
        if row["field"] not in FIELDS:
            raise VoteCorrectionError(f"{where}: unknown field {row['field']!r}")
        if (row["field"] == "total_votes") == bool(row["candidate"]):
            raise VoteCorrectionError(f"{where}: a total belongs to no candidate, any other field to one")
        values = {row["source_value"], row["value"]}
        fits = values <= set(_TRUTH) if row["field"] == "write_in" else all(v.isdigit() for v in values)
        if not fits or len(values) == 1:
            raise VoteCorrectionError(f"{where}: source_value and value must be two different, valid values")
        if row["special"] not in _TRUTH:
            raise VoteCorrectionError(f"{where}: special must be true or false")
        if (row["office"] == "us_house") != bool(row["district"]):
            raise VoteCorrectionError(f"{where}: a district belongs to a us_house row and to no other office")
        if not row["evidence_url"].startswith("https://"):
            raise VoteCorrectionError(f"{where}: evidence_url must be the https address of the document")
    for col in ("year", "district"):
        df[col] = pd.to_numeric(df[col]).astype("Int64")
    df["special"] = df["special"].map(_TRUTH).astype(bool)
    if df.duplicated(["year", "state_po", "office", "district", "special", "candidate", "field"]).any():
        raise VoteCorrectionError(f"{Path(path).name} corrects the same figure twice")
    return df


def apply_vote_corrections(
    rows: pd.DataFrame, corrections: pd.DataFrame
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Set the corrected figures; ``rows`` are silver rows before any other correction."""
    out = rows.copy()
    problems = []
    for c in corrections.itertuples(index=False):
        column = FIELDS[c.field]
        contest = (
            rows["cycle"].eq(c.year)
            & rows["office"].eq(c.office)
            & rows["state_po"].eq(c.state_po)
            & rows["special"].eq(c.special)
        )
        if not pd.isna(c.district):
            contest &= rows["district_num"].eq(c.district)
        old, new = (
            (_TRUTH[c.source_value], _TRUTH[c.value])
            if c.field == "write_in"
            else (int(c.source_value), int(c.value))
        )
        same = rows[column].eq(old).fillna(False).astype(bool)
        if c.field == "total_votes":
            # The source repeats the total in every row of the contest.
            hit = contest
            fits = contest.any() and same[contest].all() and rows.loc[contest, "race_id"].nunique() == 1
        else:
            hit = contest & rows["candidate"].eq(c.candidate) & same
            fits = hit.sum() == 1
        if not fits:
            seat = c.office if pd.isna(c.district) else f"{c.office} {c.district}"
            problems.append(
                f"{c.year} {c.state_po} {seat}, {c.candidate or 'total'}: {c.field} {c.source_value} "
                f"fits {int((hit & same).sum())} source rows"
            )
            continue
        out.loc[hit, column] = new
    if problems:
        raise VoteCorrectionError(
            f"{VOTE_CORRECTIONS.name} has entries that do not fit the source, each must match exactly one "
            "row, or one contest for a total:\n  " + "\n  ".join(problems)
        )
    return out, {"vote_figures_corrected": len(corrections)}

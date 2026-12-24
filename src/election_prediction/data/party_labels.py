"""Party labels of the history that the source gets wrong or leaves out.

The MIT files give some main candidates no party, or a label that is not counted for the party
it names ("DEMOCRATIC"). Their votes then end up as votes for others, and a clear win reads as a
total defeat. ``data/reference/party_label_corrections.csv`` lists each such candidate with the
official document that names the party. Nothing is guessed: a candidate of this kind who is not
in the table stops the build, and so does an entry that no longer fits the source. Where the
document names no party for this contest and a person decided from another one, the entry says so
("judgement") and must give the reason.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..features.candidate_crosswalk import MAJOR_PARTIES, is_person, normalize_party
from . import ballot_labels

PARTY_LABEL_CORRECTIONS = Path(__file__).resolve().parents[3] / "data/reference/party_label_corrections.csv"
CORRECTED = "corrected"
AS_FILED = "as_filed"
#: The documents name no party for this very contest. A person decided which party the votes count for.
JUDGEMENT = "judgement"
#: The treatments that give the candidate a party.
SETS_PARTY = {CORRECTED, JUDGEMENT}
COLUMNS = [
    "year",
    "state_po",
    "office",
    "district",
    "special",
    "candidate",
    "source_party",
    "source_votes",
    "treatment",
    "party",
    "official_party",
    "official_votes",
    "evidence_url",
    "evidence_page",
    "evidence_sha256",
    "second_evidence_url",
    "second_evidence_page",
    "second_evidence_sha256",
    "note",
    "added_on",
]
_OPTIONAL = {
    "district",
    "source_party",
    "party",
    "second_evidence_url",
    "second_evidence_page",
    "second_evidence_sha256",
    "note",
}

#: A candidate without any party must be looked up from this share of the valid votes on. It
#: decides who is looked up, never what the answer is.
REVIEW_SHARE = 0.10

_NO_LABEL = {"", "NA", "NAN", "NONE"}


class PartyLabelError(ValueError):
    """A party label is wrong or missing and nobody has looked it up, or an entry does not fit."""


def _label(party: object) -> str:
    text = " ".join(str(party).upper().split())
    return "" if text in _NO_LABEL else text


def load_party_label_corrections(path: str | Path = PARTY_LABEL_CORRECTIONS) -> pd.DataFrame:
    """Read and check the table of reviewed candidates."""
    df = pd.read_csv(path, dtype=str, comment="#", keep_default_na=False)
    if missing := [c for c in COLUMNS if c not in df.columns]:
        raise PartyLabelError(f"{Path(path).name} lacks the columns {missing}")
    df = df[COLUMNS].apply(lambda s: s.str.strip())
    for n, row in enumerate(df.to_dict("records"), start=1):
        where = f"{Path(path).name}, entry {n}"
        if blank := [c for c in COLUMNS if c not in _OPTIONAL and not row[c]]:
            raise PartyLabelError(f"{where}: {blank} must be filled in")
        if row["treatment"] not in {*SETS_PARTY, AS_FILED}:
            raise PartyLabelError(f"{where}: unknown treatment {row['treatment']!r}")
        if (row["treatment"] in SETS_PARTY) != (row["party"] in MAJOR_PARTIES):
            raise PartyLabelError(
                f"{where}: a corrected row and a judgement name a large party, any other row names none"
            )
        if row["treatment"] == JUDGEMENT and not row["note"]:
            raise PartyLabelError(f"{where}: a judgement needs a note that gives the reason")
        if row["special"] not in {"true", "false"}:
            raise PartyLabelError(f"{where}: special must be true or false")
        if (row["office"] == "us_house") != bool(row["district"]):
            raise PartyLabelError(f"{where}: a district belongs to a us_house row and to no other office")
        if not row["evidence_url"].startswith("https://"):
            raise PartyLabelError(f"{where}: evidence_url must be the https address of the document")
        if row["official_votes"] != row["source_votes"] and not row["note"]:
            raise PartyLabelError(f"{where}: the votes differ from the source, so a note must say why")
    for col in ("year", "district", "source_votes", "official_votes"):
        df[col] = pd.to_numeric(df[col]).astype("Int64")
    df["special"] = df["special"].eq("true")
    if df.duplicated(["year", "state_po", "office", "district", "special", "candidate"]).any():
        raise PartyLabelError(f"{Path(path).name} lists the same candidate twice")
    return df


def _needs_review(rows: pd.DataFrame) -> pd.Series:
    """Named candidates counted for no large party whose label does not explain it."""
    label = rows["party"].map(_label)
    names_large_party = label.map(normalize_party).isin(MAJOR_PARTIES) | label.map(
        # A cut-off label, such as "RE" for Republican.
        lambda t: bool(t) and any(p.startswith(t) for p in MAJOR_PARTIES)
    )
    votes = rows["candidatevotes"].where(~ballot_labels.is_no_vote(rows["candidate"]))
    share = votes.astype("Float64") / votes.groupby(rows["race_id"]).transform("sum").replace(0, pd.NA)
    without_party = label.eq("") & (share >= REVIEW_SHARE).fillna(False).astype(bool)
    return (
        ~rows["party_simplified"].isin(MAJOR_PARTIES)
        & rows["candidate"].map(is_person).astype(bool)
        & ((names_large_party & ~rows["writein"].astype(bool)) | without_party)
    )


def apply_party_label_corrections(
    rows: pd.DataFrame, corrections: pd.DataFrame
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Set the party of the corrected candidates; refuse any candidate nobody looked up."""
    out = rows.copy()
    label = out["party"].map(_label)
    reviewed = pd.Series(False, index=out.index)
    problems = []
    for c in corrections.itertuples(index=False):
        hit = (
            out["cycle"].eq(c.year)
            & out["state_po"].eq(c.state_po)
            & out["special"].eq(c.special)
            & out["candidate"].eq(c.candidate)
            & label.eq(_label(c.source_party))
            & out["candidatevotes"].eq(c.source_votes).fillna(False).astype(bool)
        )
        if not pd.isna(c.district):
            hit &= out["district_num"].eq(c.district)
        if hit.sum() != 1:
            problems.append(f"{c.year} {c.state_po} {c.candidate!r} matches {int(hit.sum())} source rows")
            continue
        if c.treatment in SETS_PARTY:
            out.loc[hit, ["party", "party_simplified"]] = c.party
        reviewed |= hit
    if problems:
        raise PartyLabelError(
            f"{PARTY_LABEL_CORRECTIONS.name} has entries that do not fit the source, "
            "each must match exactly one row:\n  " + "\n  ".join(problems)
        )

    unknown = out[_needs_review(out) & ~reviewed]
    if len(unknown):
        listed = "\n  ".join(
            f"{r.race_id}: {r.candidate!r}, party {_label(r.party) or 'blank'}, {r.candidatevotes} votes"
            for r in unknown.itertuples()
        )
        raise PartyLabelError(
            f"{len(unknown)} candidate(s) have a party label that is missing or not counted:\n  {listed}\n"
            "Look each one up in the official results and add it to "
            f"data/reference/{PARTY_LABEL_CORRECTIONS.name}."
        )
    return out, {"party_labels_corrected": int(corrections["treatment"].isin(SETS_PARTY).sum())}

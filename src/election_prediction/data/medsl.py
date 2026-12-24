"""MEDSL federal returns ingestion (P0-005).

Ingests the MIT Election Data & Science Lab canonical federal return datasets —
president, U.S. House, U.S. Senate — through raw -> bronze -> silver, standardizing
to one conformed election-returns schema (docs/ingestion-playbook.md, MEDSL section).

Acquisition notes (verified against the live endpoints, 2026-07-31):

* The Dataverse *datafile* access API needs a numeric file id or a **file** PID.
  The dataset DOI is not a datafile PID, so it cannot be used here.
* All three series now run **1976-2024** (they previously ended 2020/2022).
* Senate and House are Dataverse-*ingested* tabular files, so the default download
  is a re-serialized ``.tab``. We request ``format=original`` and record the
  original separator per source rather than assuming CSV.
* The president and House datasets sit behind a Dataverse **guestbook**, which the
  access API refuses to satisfy. Those are handled as a documented, checksum-verified
  manual acquisition (see ``acquire.ManualAcquisitionRequired``) rather than by
  silently substituting synthetic data.

Some rows file a cross-endorsement line under the name of the party instead of the
candidate. ``data/reference/party_line_corrections.csv`` says from official documents whose
votes those are; see ``_apply_party_line_corrections``. Single figures that an official
document proves wrong are corrected first, see ``vote_corrections``.

Source (Tier 0, public aggregate; attribution required):
  President 1976-2024  doi:10.7910/DVN/42MVDX
  Senate    1976-2024  doi:10.7910/DVN/PEJ5QU
  House     1976-2024  doi:10.7910/DVN/IG0UN2
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from ..features.candidate_crosswalk import is_person
from ..geography import reference as ref
from . import acquire, ballot_labels, party_labels, vote_corrections
from .privacy import PrivacyTier

DATAVERSE_ACCESS = "https://dataverse.harvard.edu/api/access/datafile"
DATAVERSE_PAGE = "https://dataverse.harvard.edu/dataset.xhtml?persistentId="

# MEDSL writes -1 in a vote column to mean "the jurisdiction reported no count",
# not "zero votes". See ``_votes`` / ``_mask_unreported_races``.
MEDSL_UNREPORTED = -1
DATAVERSE_TOKEN_ENV = "DATAVERSE_API_TOKEN"

# Canonical silver schema every office maps into.
SILVER_COLUMNS = [
    "race_id",
    "cycle",
    "office",
    "state_po",
    "state_fips",
    "district_num",
    "geography_id",
    "geog_level",
    "candidate",
    "party",
    "party_simplified",
    "candidatevotes",
    "totalvotes",
    "vote_share",
    "writein",
    "ballot_kind",
    "fusion_flag",
    "uncontested_flag",
    "certified_flag",
    "stage",
    "special",
    "runoff",
    "source_id",
    "snapshot_date",
]

OFFICE_CANON = {
    "US PRESIDENT": "president",
    "PRESIDENT": "president",
    "US HOUSE": "us_house",
    "US SENATE": "us_senate",
}

# Stages that represent a general election. MEDSL mixes case and includes primaries
# ('pre'/'pri') in some series; modelling like-for-like requires general only
# (CLAUDE.md §6 "equivalent election type").
GENERAL_STAGES = {"gen", "gen runoff", "runoff", "general"}

# Source rows whose candidate is the name of a party, each reviewed against an official
# document. ``second_line`` rows are credited to the candidate they belong to; ``own_line``
# rows stand as the source files them.
PARTY_LINE_CORRECTIONS = Path(__file__).resolve().parents[3] / "data/reference/party_line_corrections.csv"
SECOND_LINE = "second_line"
OWN_LINE = "own_line"
PARTY_LINE_COLUMNS = [
    "year",
    "state_po",
    "office",
    "district",
    "source_candidate",
    "source_party",
    "source_votes",
    "treatment",
    "candidate",
    "party",
    "votes",
    "evidence_url",
    "evidence_page",
    "evidence_sha256",
    "second_evidence_url",
    "second_evidence_page",
    "added_on",
]

# Party names that always count as such, whatever labels the file at hand carries. The
# labels in the file's own party column are added to these.
KNOWN_PARTY_NAMES = {
    "COMMON SENSE",
    "CONSERVATIVE",
    "DEMOCRAT",
    "DEMOCRATIC",
    "GREEN",
    "INDEPENDENCE",
    "INDEPENDENT",
    "LIBERAL",
    "LIBERTARIAN",
    "MODERATE",
    "REPUBLICAN",
    "WORKING FAMILIES",
}

# One-word entries of the candidate column that are neither a person nor a party: ballots for
# nobody, write-ins and other counts reported without names.
TALLY_NAMES = ballot_labels.NO_VOTE_LABELS | {
    "MISCELLANEOUS",
    "OTHER",
    "OTHERS",
    "SCATTER",
    "SCATTERING",
    "WRITE IN",
    "WRITEIN",
}
_NO_VALUE = {"", "NA", "NAN", "NONE"}


@dataclass(frozen=True)
class MedslSource:
    office: str  # canonical office name
    source_id: str
    dataset_name: str
    doi: str  # dataset DOI (for citation + the human landing page)
    datafile_id: int  # Dataverse numeric datafile id (for the access API)
    filename: str  # the file as published in its original format
    sep: str  # separator of the *original* file
    election_cycle: str
    geog_level: str  # "state" (pres/sen) | "cong_district" (house)
    guestbook: bool = False  # True -> access API is gated, manual download required
    expected_md5: str | None = None
    expected_size: int | None = None
    raw_columns: tuple[str, ...] = field(default=())

    @property
    def url(self) -> str:
        """Programmatic download URL (original format)."""
        return f"{DATAVERSE_ACCESS}/{self.datafile_id}?format=original"

    @property
    def landing_page(self) -> str:
        """Human-facing dataset page — where a guestbook can be accepted."""
        return DATAVERSE_PAGE + self.doi


MEDSL_SOURCES: dict[str, MedslSource] = {
    "president": MedslSource(
        office="president",
        source_id="medsl_president_1976_2024",
        dataset_name="MEDSL U.S. President 1976-2024",
        doi="doi:10.7910/DVN/42MVDX",
        datafile_id=13887042,
        filename="1976-2024-president.csv",
        sep=",",
        election_cycle="1976-2024",
        geog_level="state",
        guestbook=True,
        expected_md5="405af83db7625cb35d8c19a5ebe029ff",
        expected_size=514108,
        raw_columns=(
            "year",
            "state",
            "state_po",
            "state_fips",
            "office",
            "candidate",
            "party_detailed",
            "party_simplified",
            "writein",
            "candidatevotes",
            "totalvotes",
        ),
    ),
    "us_senate": MedslSource(
        office="us_senate",
        source_id="medsl_senate_1976_2024",
        dataset_name="MEDSL U.S. Senate 1976-2024",
        doi="doi:10.7910/DVN/PEJ5QU",
        datafile_id=13887039,
        filename="1976-2024-senate-state.csv",
        sep=",",
        election_cycle="1976-2024",
        geog_level="state",
        guestbook=False,
        expected_size=530501,
        raw_columns=(
            "year",
            "state",
            "state_po",
            "state_fips",
            "state_cen",
            "state_ic",
            "office",
            "district",
            "stage",
            "special",
            "candidate",
            "party_detailed",
            "writein",
            "mode",
            "candidatevotes",
            "totalvotes",
            "unofficial",
            "version",
            "party_simplified",
        ),
    ),
    "us_house": MedslSource(
        office="us_house",
        source_id="medsl_house_1976_2024",
        dataset_name="MEDSL U.S. House 1976-2024",
        doi="doi:10.7910/DVN/IG0UN2",
        datafile_id=13592823,
        filename="1976-2024-house.tab",
        # Published under a ``.tab`` name, but ``expected_size`` below was recorded
        # from the *original* comma-separated file, which is what the manual
        # download yields. ``_detect_sep`` still accepts the ingested tab copy.
        sep=",",
        election_cycle="1976-2024",
        geog_level="cong_district",
        guestbook=True,
        expected_size=4156562,
        raw_columns=(
            "year",
            "state",
            "state_po",
            "state_fips",
            "office",
            "district",
            "stage",
            "special",
            "candidate",
            "party",
            "writein",
            "mode",
            "candidatevotes",
            "totalvotes",
            "unofficial",
            "runoff",
        ),
    ),
}


# ---------------------------------------------------------------- acquisition
def manual_drop_dir(office: str, raw_dir: str | Path) -> Path:
    """Stable location where an operator places a guestbook-gated source file."""
    return Path(raw_dir) / f"source=medsl/dataset={office}/manual"


def find_manual_snapshot(office: str, raw_dir: str | Path) -> Path | None:
    """Return a verified, manually-placed snapshot for ``office`` if one exists.

    The file must match the published size/checksum; an unverifiable file raises
    rather than being used, so a corrupted manual download cannot reach silver.
    """
    src = MEDSL_SOURCES[office]
    candidate = manual_drop_dir(office, raw_dir) / src.filename
    if not candidate.exists():
        return None
    acquire.verify_file(
        candidate, expected_md5=src.expected_md5, expected_size=src.expected_size, url=src.landing_page
    )
    return candidate


def download_medsl(office: str, raw_dir: str | Path, *, timeout: int = 180) -> Path:
    """Acquire the MEDSL file for ``office`` into a raw snapshot dir; return the path.

    Resolution order:
      1. a previously verified manual download (guestbook-gated sources);
      2. the Dataverse access API (ungated sources).

    Raises ``acquire.ManualAcquisitionRequired`` for gated sources that have not been
    downloaded yet, ``acquire.NetworkUnavailable`` when offline, and
    ``acquire.InvalidResponse`` if the endpoint answers with something that is not
    the dataset.
    """
    src = MEDSL_SOURCES[office]

    if (manual := find_manual_snapshot(office, raw_dir)) is not None:
        return manual

    out_dir = Path(raw_dir) / f"source=medsl/dataset={office}/snapshot={pd.Timestamp.today():%Y-%m-%d}"
    expect = "tsv" if src.sep == "\t" else "csv"
    headers = {}
    if token := os.environ.get(DATAVERSE_TOKEN_ENV, "").strip():
        # An account token satisfies the guestbook on some Dataverse installations.
        headers["X-Dataverse-key"] = token

    if src.guestbook and not headers:
        raise _guestbook_error(src, raw_dir)

    try:
        return acquire.fetch(
            src.url,
            out_dir / src.filename,
            expect=expect,
            timeout=timeout,
            expected_md5=src.expected_md5,
            expected_size=src.expected_size,
            headers=headers,
        )
    except acquire.InvalidResponse as e:
        if "guestbook" in str(e).lower():
            raise _guestbook_error(src, raw_dir) from e
        raise


def _guestbook_error(src: MedslSource, raw_dir: str | Path) -> acquire.ManualAcquisitionRequired:
    drop = manual_drop_dir(src.office, raw_dir)
    drop.mkdir(parents=True, exist_ok=True)
    return acquire.ManualAcquisitionRequired(
        f"{src.dataset_name} is behind a Harvard Dataverse guestbook, so it cannot be "
        f"downloaded programmatically. A valid ${DATAVERSE_TOKEN_ENV} does NOT satisfy "
        "this guestbook (verified 2026-08-03) — the response must be given in a browser, "
        "once.",
        url=src.landing_page,
        filename=src.filename,
        drop_dir=drop,
        expected_md5=src.expected_md5,
        expected_size=src.expected_size,
    )


# ----------------------------------------------------------------- transforms
def _canon_party(row: pd.Series) -> tuple[str, str]:
    """Return (party, party_simplified) standardized to the D/R/OTHER family."""
    detailed = str(row.get("party_detailed") or row.get("party") or "").strip().upper()
    simple = str(row.get("party_simplified") or "").strip().upper()
    if not simple or simple in {"NAN", "NONE"}:
        if "DEMOCRAT" in detailed:
            simple = "DEMOCRAT"
        elif "REPUBLICAN" in detailed:
            simple = "REPUBLICAN"
        else:
            simple = "OTHER"
    return (detailed or "OTHER", simple)


def _detect_sep(csv_path: str | Path, declared: str) -> str:
    """Return the delimiter that actually parses ``csv_path``'s header.

    Dataverse serves two representations of the same tabular file — the original
    (comma-separated, for the MEDSL series) and an *ingested* copy (tab-separated,
    published under a ``.tab`` name). Which one an operator gets depends on the
    download button they click, and the guestbook-gated sources are downloaded by
    hand (see ``ManualAcquisitionRequired``), so the extension is not a reliable
    signal. Pick the delimiter that yields the most header fields, preferring the
    declared one on a tie.
    """
    with open(csv_path, encoding="utf-8", errors="replace") as fh:
        header = fh.readline()
    candidates = [declared, *(c for c in (",", "\t") if c != declared)]
    best = max(candidates, key=lambda c: header.count(c))
    return best if header.count(best) > header.count(declared) else declared


def parse_bronze(csv_path: str | Path, office: str, *, source_id: str, snapshot_date: str) -> pd.DataFrame:
    """Parse a raw MEDSL file to a bronze frame with ingestion metadata columns.

    The source definition supplies the expected separator, but the real delimiter is
    confirmed against the file's header first: reading a comma-separated file with
    ``sep='\\t'`` (or the reverse) silently produces a single-column frame.
    """
    declared = MEDSL_SOURCES[office].sep if office in MEDSL_SOURCES else ","
    sep = _detect_sep(csv_path, declared)
    df = pd.read_csv(csv_path, dtype=str, sep=sep, low_memory=False)
    if df.shape[1] == 1:
        raise ValueError(
            f"{Path(csv_path).name} parsed to a single column with sep={sep!r} "
            f"(declared {declared!r}). The source's file format has probably changed."
        )
    df.columns = [c.strip().lower() for c in df.columns]
    df["source_id"] = source_id
    df["source_file"] = str(Path(csv_path).name)
    df["snapshot_date"] = snapshot_date
    df["ingested_at"] = pd.Timestamp.now(tz="UTC").isoformat()
    return df


def filter_general_election(bronze: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Keep general-election rows only; return (frame, counts of what was dropped).

    Real MEDSL files mix case ('gen' vs 'GEN') and include primary rows in some
    series. Comparing a primary to a general would violate the like-for-like rule
    in CLAUDE.md §6, so primaries are dropped here and reported.
    """
    if "stage" not in bronze.columns:
        return bronze, {"dropped_non_general": 0}
    stage = bronze["stage"].fillna("gen").astype(str).str.strip().str.lower()
    keep = stage.isin(GENERAL_STAGES)
    return bronze[keep].copy(), {"dropped_non_general": int((~keep).sum())}


def collapse_vote_modes(
    bronze: pd.DataFrame, *, extra_key: list[str] | None = None
) -> tuple[pd.DataFrame, dict]:
    """Reduce per-voting-mode rows to one row per candidate line.

    Some MEDSL rows are broken out by ``mode`` (election day / absentee / total).
    Mixing a 'total' row with mode breakdowns double-counts votes. Where a race has
    any non-total modes we sum them; where it already reports totals we keep those.

    ``extra_key`` widens the grouping for finer-grained sources. Precinct files need
    the precinct/county columns added, or every precinct in a state would collapse
    into one row. The mode conventions there are genuinely inconsistent — Delaware and
    Indiana 2024 publish a ``TOTAL`` row *alongside* breakdowns, while North Carolina
    publishes breakdowns only — so the prefer-total rule matters per state.
    """
    if "mode" not in bronze.columns:
        return bronze, {"mode_rows_collapsed": 0}

    key = [
        c
        for c in (
            "year",
            "state_po",
            "office",
            "district",
            "stage",
            "special",
            # A runoff is a distinct contest, for the same reason `special` is in this key.
            # Omitting it merged Louisiana 2002's October primary and December runoff before
            # `_race_id` could separate them, so splitting the race afterwards assigned
            # Fletcher's and Alexander's primary votes to the runoff -- 270,692 against a
            # reported 172,462 -- and turned one quarantined race into two.
            "runoff",
            "candidate",
            "party_detailed",
            "party",
            "writein",
            *(extra_key or ()),
        )
        if c in bronze.columns
    ]
    if not key:
        return bronze, {"mode_rows_collapsed": 0}

    df = bronze.copy()
    n_before = len(df)
    df["_mode"] = df["mode"].fillna("total").astype(str).str.strip().str.lower()
    df["_key"] = df[key].fillna("").astype(str).agg("|".join, axis=1)
    df["candidatevotes"] = pd.to_numeric(df["candidatevotes"], errors="coerce").fillna(0)

    # Where a candidate line publishes a 'total' row, keep it and drop the breakdown
    # rows; otherwise the breakdowns *are* the total and get summed below.
    is_total = df["_mode"].eq("total")
    has_total = is_total.groupby(df["_key"]).transform("any")
    df = df[is_total | ~has_total].copy()

    if df["_key"].duplicated().any():
        df["candidatevotes"] = df.groupby("_key")["candidatevotes"].transform("sum")
        df = df.drop_duplicates("_key")

    df = df.drop(columns=["_mode", "_key"]).reset_index(drop=True)
    return df, {"mode_rows_collapsed": int(n_before - len(df))}


def _collapse_fusion(out: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Sum a candidate's votes across party lines (fusion voting).

    New York and a few other states let one candidate appear on several party lines
    (e.g. Democratic *and* Working Families). MEDSL reports one row per line, so a
    naive winner/two-party calculation would split a candidate's own vote. We sum
    the lines and keep the major-party label where one exists.
    docs/methodology.md lists fusion voting as requiring explicit handling.
    """
    key = ["race_id", "candidate"]
    dup_mask = out.duplicated(key, keep=False) & out["candidate"].ne("")
    n_fusion_rows = int(dup_mask.sum())
    if not n_fusion_rows:
        out["fusion_flag"] = False
        return out, 0

    def pick_party(group: pd.DataFrame) -> pd.Series:
        major = group[group["party_simplified"].isin({"DEMOCRAT", "REPUBLICAN"})]
        source = major if len(major) else group
        return source.sort_values("candidatevotes", ascending=False).iloc[0]

    parts = []
    for _, group in out[dup_mask].groupby(key, sort=False):
        row = pick_party(group).copy()
        row["candidatevotes"] = group["candidatevotes"].sum()
        row["fusion_flag"] = True
        parts.append(row)

    merged = pd.DataFrame(parts)
    kept = out[~dup_mask].copy()
    kept["fusion_flag"] = False
    combined = pd.concat([kept, merged], ignore_index=True)
    # Row-wise assembly of the merged lines can widen dtypes to object; restore them
    # so the downstream share/uncontested maths stays numeric. The counts stay
    # *nullable* — races the jurisdiction never counted carry NA, not 0 (see ``_votes``).
    combined["candidatevotes"] = pd.to_numeric(combined["candidatevotes"]).astype("Int64")
    combined["totalvotes"] = pd.to_numeric(combined["totalvotes"]).astype("Int64")
    for flag in ("writein", "special", "certified_flag", "fusion_flag"):
        combined[flag] = combined[flag].astype(bool)
    return combined, len(merged)


class PartyLineError(ValueError):
    """A candidate row is named after a party and nothing says whose votes it holds."""


def _plain(name: object) -> str:
    """A party or candidate name without case, punctuation or a closing "Party"."""
    text = " ".join(re.sub(r"[^A-Z0-9]+", " ", str(name).upper()).split())
    text = text.removesuffix(" PARTY")
    return "" if text in _NO_VALUE else text


def load_party_line_corrections(path: str | Path = PARTY_LINE_CORRECTIONS) -> pd.DataFrame:
    """Read and check the reviewed party-named source rows."""
    df = pd.read_csv(path, dtype=str, comment="#", keep_default_na=False)
    if missing := [c for c in PARTY_LINE_COLUMNS if c not in df.columns]:
        raise PartyLineError(f"{Path(path).name} lacks the columns {missing}")
    df = df[PARTY_LINE_COLUMNS].apply(lambda s: s.str.strip())
    optional = {"district", "source_party", "second_evidence_url", "second_evidence_page"}
    for i, row in df.iterrows():
        where = f"{Path(path).name}, entry {int(str(i)) + 1}"
        if blank := [c for c in PARTY_LINE_COLUMNS if c not in optional and not row[c]]:
            raise PartyLineError(f"{where}: {blank} must be filled in")
        if row["treatment"] not in {SECOND_LINE, OWN_LINE}:
            raise PartyLineError(f"{where}: unknown treatment {row['treatment']!r}")
        if row["office"] not in MEDSL_SOURCES or (row["office"] == "us_house") != bool(row["district"]):
            raise PartyLineError(f"{where}: a district belongs to a us_house row and to no other office")
        if not row["evidence_url"].startswith("https://"):
            raise PartyLineError(f"{where}: evidence_url must be the https address of the document")
    for col in ("year", "source_votes", "votes"):
        df[col] = pd.to_numeric(df[col]).astype("Int64")
    df["district"] = pd.to_numeric(df["district"]).astype("Int64")
    key = ["year", "state_po", "office", "district", "source_candidate", "source_votes"]
    if df.duplicated(key).any():
        raise PartyLineError(f"{Path(path).name} lists the same source row twice")
    return df


def _apply_party_line_corrections(out: pd.DataFrame, corrections: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Credit reviewed party-named rows to their candidate; refuse any that are not reviewed.

    MEDSL normally repeats the candidate's name on every ballot line, which is what
    ``_collapse_fusion`` merges on. Some rows carry the party's name in the candidate column
    instead ("WORKING FAMILIES"), so the votes match nobody and end up as other votes. The
    data does not say whose line it is (a contest can hold two such rows), so nothing is
    guessed: each row needs an entry backed by an official document.

    Every entry must match exactly one source row, and its candidate must be on the ballot in
    that contest. An entry that no longer matches means the source changed, and is an error.
    """
    out = out.copy()
    names, parties = out["candidate"].map(_plain), out["party"].map(_plain)
    reviewed = pd.Series(False, index=out.index)
    problems = []
    n_corrected = 0
    for c in corrections.itertuples(index=False):
        contest = f"{c.year} {c.state_po} {c.office}" + ("" if pd.isna(c.district) else f" {c.district}")
        label = f"{contest}, {c.source_candidate!r} with {c.source_votes:,} votes"
        race = (out["cycle"] == c.year) & (out["state_po"] == c.state_po)
        if not pd.isna(c.district):
            race &= out["district_num"] == c.district
        hit = (
            race
            & names.eq(_plain(c.source_candidate))
            & parties.eq(_plain(c.source_party))
            & out["candidatevotes"].eq(c.source_votes).fillna(False).astype(bool)
        )
        if hit.sum() != 1:
            problems.append(f"{label}: matches {int(hit.sum())} source rows, expected exactly one")
            continue
        if (hit & reviewed).any():
            problems.append(f"{label}: another entry already describes this source row")
            continue
        if c.treatment == SECOND_LINE:
            same_race = out["race_id"] == out.loc[hit, "race_id"].iloc[0]
            if not (same_race & ~hit & out["candidate"].eq(c.candidate)).any():
                problems.append(f"{label}: {c.candidate!r} is not a candidate in that contest")
                continue
            party, simplified = _canon_party(pd.Series({"party": c.party}))
            columns = ["candidate", "party", "party_simplified", "candidatevotes"]
            out.loc[hit, columns] = [c.candidate, party, simplified, c.votes]
            n_corrected += 1
        reviewed |= hit
    if problems:
        raise PartyLineError(
            f"{PARTY_LINE_CORRECTIONS.name} has entries that do not fit the source:\n  "
            + "\n  ".join(problems)
        )

    # Independents are sometimes filed under a "party" that is their own name, so a label
    # counts as a party only where some other candidate carries it.
    labels = (set(parties[parties.ne(names)]) | KNOWN_PARTY_NAMES) - {""}
    # A party name this file never uses as a label still shows up as a single word with no
    # party beside it (New York's "MODERATE" in 2022).
    lone_word = parties.eq("") & names.ne("") & ~names.str.contains(" ")
    flagged = (names.isin(labels) | lone_word) & ~names.isin(TALLY_NAMES)
    unknown = out[flagged & ~out["writein"] & ~reviewed]
    if len(unknown):
        rows = [
            f"{r.race_id}: {r.candidate!r}, party {_plain(r.party) or 'blank'}, {r.candidatevotes} votes"
            for r in unknown.itertuples()
        ]
        raise PartyLineError(
            f"{len(rows)} candidate row(s) are named after a party, so their votes would count as other "
            "votes even if they are a second ballot line of a major-party candidate:\n  "
            + "\n  ".join(rows)
            + "\nLook each one up in the official results and add it to "
            + f"data/reference/{PARTY_LINE_CORRECTIONS.name}."
        )
    return out, {
        "party_lines_corrected": n_corrected,
        "party_named_rows_kept": int(reviewed.sum()) - n_corrected,
    }


def _corrections_for(
    bronze: pd.DataFrame, office: str, corrections: pd.DataFrame | None = None
) -> pd.DataFrame:
    """The entries for ``office`` when ``bronze`` is the published file, else none.

    ``corrections`` defaults to the tracked party lines.

    The entries describe rows of the published file, and all of them must match it. A
    synthetic fixture or a hand-made frame has no such rows; only the check applies to it.
    """
    if corrections is None:
        corrections = load_party_line_corrections()
    files = set(bronze["source_file"]) if "source_file" in bronze.columns else set()
    if files != {MEDSL_SOURCES[office].filename}:
        return corrections.iloc[:0]
    return corrections[corrections["office"] == office]


def standardize_silver(bronze: pd.DataFrame, office: str) -> pd.DataFrame:
    """Map a bronze MEDSL frame to the conformed silver election-returns schema."""
    df, _ = standardize_silver_with_stats(bronze, office)
    return df


def standardize_silver_with_stats(
    bronze: pd.DataFrame,
    office: str,
    *,
    corrections: pd.DataFrame | None = None,
    label_corrections: pd.DataFrame | None = None,
    figure_corrections: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, dict]:
    """As ``standardize_silver``, also returning what the transform dropped/merged.

    The stats feed the data-quality report so that filtering decisions (primaries
    removed, fusion lines merged) are visible rather than silent. ``corrections`` defaults
    to the tracked party-line corrections for this office (see ``_corrections_for``),
    ``label_corrections`` to the tracked party labels (see ``party_labels``), and
    ``figure_corrections`` to the tracked single figures (see ``vote_corrections``).
    """
    from ..geography.canonical import geography_id

    src = MEDSL_SOURCES[office]
    b, stats = filter_general_election(bronze)
    b, mode_stats = collapse_vote_modes(b)
    stats.update(mode_stats)
    b = b.reset_index(drop=True)

    out = pd.DataFrame(index=b.index)
    out["cycle"] = pd.to_numeric(b["year"], errors="coerce").astype("Int64")
    out["office"] = office

    state = b["state_po"].fillna(b["state"]) if "state" in b.columns else b["state_po"]
    refs = state.map(ref.normalize_state)
    out["state_po"] = refs.map(lambda s: s.postal)
    out["state_fips"] = refs.map(lambda s: s.fips)

    def col(name: str, default: str) -> pd.Series:
        if name in b.columns:
            return b[name]
        return pd.Series([default] * len(b), index=b.index)

    def truthy(name: str) -> pd.Series:
        return col(name, "FALSE").astype(str).str.strip().str.upper().isin({"TRUE", "1", "YES", "T"})

    if office == "us_house":
        district = pd.to_numeric(b["district"], errors="coerce").fillna(0).astype(int)
        out["district_num"] = district
        out["geog_level"] = "cong_district"
        out["geography_id"] = [
            geography_id("cong_district", state_fips=sf, district_num=d)
            for sf, d in zip(out["state_fips"], district, strict=True)
        ]
    else:
        out["district_num"] = pd.NA
        out["geog_level"] = "state"
        out["geography_id"] = [geography_id("state", state_fips=sf) for sf in out["state_fips"]]

    parties = b.apply(_canon_party, axis=1, result_type="expand")
    out["candidate"] = b["candidate"].fillna("").astype(str).str.strip().str.upper()
    out["party"] = parties[0]
    out["party_simplified"] = parties[1]
    out["candidatevotes"] = _votes(b["candidatevotes"])
    out["totalvotes"] = _votes(b["totalvotes"])
    out["writein"] = truthy("writein")
    out["stage"] = col("stage", "gen").fillna("gen").astype(str).str.strip().str.lower()
    out["special"] = truthy("special")
    # A runoff is a separate election with its own electorate and its own reported total.
    # `_race_id` has always *said* runoffs are distinct races; until 2026-10-07 it did not
    # make them so, which collapsed Louisiana's 2002 open primary and its December runoff
    # into one race and summed 184,657 + 172,462 against a total of 184,657.
    out["runoff"] = truthy("runoff")
    # MEDSL historical returns are certified unless an 'unofficial' flag says otherwise.
    out["certified_flag"] = ~truthy("unofficial")

    out["source_id"] = src.source_id
    out["snapshot_date"] = b["snapshot_date"] if "snapshot_date" in b.columns else pd.NaT

    out["race_id"] = _race_id(out)
    if figure_corrections is None:
        figure_corrections = _corrections_for(bronze, office, vote_corrections.load_vote_corrections())
    out, figure_stats = vote_corrections.apply_vote_corrections(out, figure_corrections)
    stats.update(figure_stats)
    ballot_labels.refuse_unknown_labels(out)
    out["ballot_kind"] = ballot_labels.ballot_kind(out)
    if corrections is None:
        corrections = _corrections_for(bronze, office)
    out, party_line_stats = _apply_party_line_corrections(out, corrections)
    stats.update(party_line_stats)
    out, n_fusion = _collapse_fusion(out)
    stats["fusion_candidates_merged"] = n_fusion

    if label_corrections is None:
        label_corrections = _corrections_for(bronze, office, party_labels.load_party_label_corrections())
    out, label_stats = party_labels.apply_party_label_corrections(out, label_corrections)
    stats.update(label_stats)

    out, n_unreported = _mask_unreported_races(out)
    stats["unreported_vote_races"] = n_unreported

    out["vote_share"] = _vote_share(out)
    out["uncontested_flag"] = _uncontested(out)

    out = (
        out[SILVER_COLUMNS]
        .sort_values(["cycle", "state_po", "race_id", "candidatevotes"], ascending=[True, True, True, False])
        .reset_index(drop=True)
    )
    stats["rows"] = len(out)
    return out, stats


def _truthy_value(value: object) -> bool:
    """MEDSL's booleans arrive as TRUE/FALSE strings as often as as bools."""
    if isinstance(value, str):
        return value.strip().upper() in {"TRUE", "T", "YES", "Y", "1"}
    return bool(value) and not pd.isna(value)


def _race_id(df: pd.DataFrame) -> pd.Series:
    """Stable race key. Specials and runoffs are distinct races from the regular one.

    **The runoff half of that sentence was aspirational until 2026-10-07.** Louisiana's 2002
    5th district ran an all-party primary in October and a runoff in December, and both land
    under ``stage = GEN``. Collapsed into one race, its candidate votes summed 357,119
    against a reported total of 184,657 and it was quarantined as "multi_round contest
    suspected". Split on the ``runoff`` flag the file already carries, each round reconciles
    **exactly**: seven candidates to 184,657 and two to 172,462. No new data was needed —
    only using a column that had been read and discarded.

    This matters beyond one 2002 race. ``evaluation/score_preregistration`` registered the
    rule that "Georgia and Louisiana can run to a December runoff", so a 2026 runoff would
    have hit the same collapse while scoring the sealed forecast.
    """

    def mk(r):
        base = f"{r['cycle']}_{r['office']}_{r['state_po']}".lower()
        if r["office"] == "us_house":
            district = r["district_num"]
            base += f"_{int(district):02d}" if pd.notna(district) else "_na"
        stage = str(r.get("stage") or "gen").strip().lower().replace(" ", "_")
        base += f"_{stage}"
        # `_truthy_value`, not `bool`: a caller handing over the raw string "FALSE" would
        # otherwise get `_special` appended, because `bool("FALSE")` is True. Production
        # coerces these upstream, but a key-building function should not depend on that.
        if _truthy_value(r.get("special")):
            base += "_special"
        if _truthy_value(r.get("runoff")):
            base += "_runoff"
        return base

    return df.apply(mk, axis=1)


def _votes(series: pd.Series) -> pd.Series:
    """Parse a MEDSL vote column, mapping the ``-1`` sentinel to NA.

    MEDSL writes ``-1`` where a jurisdiction reports no count at all — most often an
    unopposed candidate in a state (FL, OK) that elects without placing the race on
    the ballot. That is *not reported*, not zero, and coercing it to 0 would both
    corrupt reconciliation and imply the winner received no votes.
    """
    v = pd.to_numeric(series, errors="coerce")
    return v.mask(v <= MEDSL_UNREPORTED).astype("Int64")


def _mask_unreported_races(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Blank the candidate counts of races whose reported total is unavailable.

    MEDSL is inconsistent about the sentinel: 2020 FL-25 carries ``-1`` in both vote
    columns, while 2024 FL-20 and OK-3 carry a placeholder ``1`` against a ``-1``
    total. Keying off the race total treats both encodings the same way — the seat
    and its winner are real and retained, the vote counts are simply unknown.
    """
    out = df.copy()
    unreported = out.groupby("race_id")["totalvotes"].transform(lambda s: s.isna().all())
    out.loc[unreported, "candidatevotes"] = pd.NA
    return out, int(out.loc[unreported, "race_id"].nunique())


def _vote_share(df: pd.DataFrame) -> pd.Series:
    """Share of the race's valid votes; NA for blank ballots and where no count was reported."""
    votes = df["candidatevotes"].astype("Float64").where(df["ballot_kind"] != ballot_labels.NO_VOTE)
    tot = votes.groupby(df["race_id"]).transform("sum", min_count=1)
    return votes / tot.where(tot > 0)


def _uncontested(df: pd.DataFrame) -> pd.Series:
    """Uncontested if fewer than 2 non-write-in candidates poll >0 votes.

    Write-ins are excluded from the contender count so a safe seat with a handful of
    write-in votes is still recorded as uncontested (CLAUDE.md §6 — uncontested races
    are handled explicitly, never as 100-0 truth). Only a named person is a contender
    (``is_person``): ballots without a valid vote are none, and neither is a row that names
    nobody, such as "OTHER" or "BLANK VOTE/SCATTERING". The official books were read for all
    106 House races of 1978 to 2024 that such a row alone had made contested; none had a
    second name on the ballot. A race with no reported count is uncontested by the same
    test: its lone candidate never clears the >0 threshold.
    """
    contender = (
        (df["candidatevotes"] > 0).fillna(False)
        & (~df["writein"])
        & df["candidate"].map(is_person).astype(bool)
        & (df["ballot_kind"] != ballot_labels.NO_VOTE)
    )
    n_contenders = df[contender].groupby("race_id")["candidate"].nunique()
    return df["race_id"].map(n_contenders).fillna(0) < 2


PRIVACY_TIER = PrivacyTier.PUBLIC_AGGREGATE
LICENSE = "MEDSL data are released for research use; cite MIT Election Data and Science Lab."
ATTRIBUTION = "MIT Election Data and Science Lab (MEDSL), Harvard Dataverse."

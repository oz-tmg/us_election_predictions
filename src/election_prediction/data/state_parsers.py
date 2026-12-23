"""State parsers for official aggregate releases, registered into ``state_extraction``.

Each parser reads only the files an operator downloaded from the state's own results
site and returns one row per contest in ``state_extraction.EXTRACTED_COLUMNS``. A parser
is trusted only after ``state_extraction.reconcile`` reproduced the 2024 certified result
from that state's 2024 release (``scripts/test_state_extraction.py``).

Files that carry one contest each are named by the operator with the contest token
``SEN`` or ``CD<n>`` (e.g. ``MA_2026GE_CD4_<id>_by_town.csv``); a parser refuses a file
whose name does not say which contest it holds rather than guessing from its content.
"""

from __future__ import annotations

import io
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from .state_extraction import from_candidates, register

_CONTEST = re.compile(r"(?:^|_)(SEN|CD(\d{1,2}))(?:_|\.|$)", re.IGNORECASE)


def contest_from_name(path: Path) -> tuple[str, int | None]:
    match = _CONTEST.search(path.stem)
    if not match:
        raise ValueError(f"{path.name}: name must carry the contest token SEN or CD<n>")
    if match.group(1).upper() == "SEN":
        return "us_senate", None
    return "us_house", int(match.group(2))


#: A title that names a federal office. A reader passes over other offices, so a federal
#: contest whose title changed would otherwise vanish without a message.
_FEDERAL_TITLE = re.compile(
    r"^(?:U\. ?S\.|US|UNITED STATES) |\bCONGRESS|\bUNITED STATES (?:SENAT|REPRESENTATIVE|HOUSE)"
)
#: Not scored here: the presidential contest, and special elections for part of a term.
_NOT_SCORED = re.compile(r"PRESIDENT|SPECIAL|UNEXPIRED|VACANCY")


def _pass_over(state: str, title: object) -> None:
    """Pass over a contest the reader does not take; refuse an unknown U.S. House or Senate title."""
    text = " ".join(str(title).upper().split())
    if _FEDERAL_TITLE.search(text) and not _NOT_SCORED.search(text):
        raise ValueError(f"{state}: unrecognized federal contest title {title!r}")


def _count(value: object, *, where: str) -> int:
    """A printed count. A blank or unreadable cell is refused, never read as no votes."""
    text = str(value).replace(",", "").strip()
    if isinstance(value, bool) or not re.fullmatch(r"\d+(?:\.0+)?", text):
        raise ValueError(f"{where}: vote count {value!r} is not a whole number")
    return int(float(text))


def _counts(column: pd.Series, *, where: str) -> pd.Series:
    text = column.astype(str).str.replace(",", "").str.strip()
    bad = ~text.str.fullmatch(r"\d+(?:\.0+)?")
    if bad.any():
        raise ValueError(f"{where}: vote count {column[bad].iloc[0]!r} is not a whole number")
    return text.str.replace(r"\.0+$", "", regex=True).astype("int64")


def _check_equal(where: str, what: str, found: object, printed: object) -> None:
    if isinstance(found, dict) and isinstance(printed, dict):  # name only what differs
        differ = [k for k in {**found, **printed} if found.get(k) != printed.get(k)]
        found, printed = ({k: side.get(k) for k in differ} for side in (found, printed))
    if found != printed:
        raise ValueError(f"{where}: {what} give {found}, the file prints {printed}")


def _check_percentages(
    where: str, votes: Sequence[int], printed: Sequence[object], *, tolerance: float
) -> None:
    """Each printed percentage must be the candidate's share of the votes that were read: when
    a candidate is missing, the others' percentages no longer fit."""
    total = sum(votes)
    for vote, text in zip(votes, printed, strict=True):
        share = 100 * vote / total if total else 0.0
        if not abs(share - float(str(text))) <= tolerance:
            raise ValueError(f"{where}: {vote} of {total} votes is {share:.4f} percent, printed {text}")


def _check_every_area(where: str, group: pd.DataFrame, area: list[str], who: list[str]) -> None:
    """Every candidate must be listed in every county, precinct or locality of the contest."""
    listed = group.drop_duplicates([*area, *who]).groupby(area).size()
    expected = len(group.drop_duplicates(who))
    if (listed != expected).any():
        short = listed.index[listed != expected][0]
        raise ValueError(f"{where}: {short} lists {listed[short]} of the {expected} candidates")
    _check_no_total_row(where, group.pivot_table(index=area, columns=who, values="votes", aggfunc="sum"))


def _check_no_total_row(where: str, votes: pd.DataFrame) -> None:
    """``votes`` has a row per place and a column per candidate. A place with exactly as many
    votes for every candidate as all other places together is a total row, and adding it up
    would count every vote twice."""
    total = votes.sum()
    if len(votes) > 1 and total.sum() > 0 and (doubled := (votes * 2 == total).all(axis=1)).any():
        raise ValueError(f"{where}: {votes.index[doubled][0]} holds the total of all other places")


@register("MA")
def massachusetts(paths: Sequence[Path]) -> pd.DataFrame:
    """electionstats.state.ma.us contest downloads (``precincts_include:0``, by town).

    Row 1 names candidates, then ``All Others`` (write-ins), ``Blanks`` and ``Total Votes
    Cast``; row 2 gives each candidate's party; the ``TOTALS`` row is the contest total.
    Write-ins count as other votes; blanks are not votes for anyone and are dropped.

    Every town row and the ``TOTALS`` row must add up to ``Total Votes Cast``, and the towns
    to ``TOTALS``, so a lost or added column or town is refused. The file does not name its
    contest: that rests on the file name.
    """
    rows = []
    for path in paths:
        office, district = contest_from_name(path)
        raw = pd.read_csv(path, header=None, dtype=str, keep_default_na=False)
        cells = [[str(c).strip() for c in row] for row in raw.itertuples(index=False)]
        header = cells[0]
        if header[:3] != ["City/Town", "", ""] or header[-3:] != ["All Others", "Blanks", "Total Votes Cast"]:
            raise ValueError(f"{path.name}: unexpected columns {header}")
        names, parties = header[3:-3], ["" if p == "nan" else p for p in cells[1][3:-3]]
        if not names or not all(names) or not all(parties):
            raise ValueError(f"{path.name}: a candidate column has no name or no party")
        if [row[0].upper() for row in cells].count("TOTALS") != 1 or cells[-1][0].upper() != "TOTALS":
            raise ValueError(f"{path.name}: expected one TOTALS row, the last")
        counts = [[_count(c, where=f"{path.name} {row[0]}") for c in row[3:]] for row in cells[2:]]
        for row, votes in zip(cells[2:], counts, strict=True):
            _check_equal(f"{path.name} {row[0]}", "candidates and blanks", sum(votes[:-1]), votes[-1])
        towns, total = counts[:-1], counts[-1]
        _check_equal(path.name, "towns", [sum(column) for column in zip(*towns, strict=True)], total)
        frame = pd.DataFrame({"party": [*parties, "Write-in"], "votes": total[:-2]})
        rows.append(from_candidates(frame, state_po="MA", office=office, district_num=district))
    return pd.DataFrame(rows)


@register("WI")
def wisconsin(paths: Sequence[Path]) -> pd.DataFrame:
    """WEC canvass workbooks: the "Ward by Ward Report" (``WardbyWard_byCD_<date>.xlsx`` in
    2024) or the "County by County Report", told apart by the banner on their sheets. Both
    are read by ``state_layouts.wi_county``, which finds the contests by title and the
    candidates from the ``Total Votes Cast`` heading, because neither the sheet numbers nor
    the columns are the same from one election to the next.
    """
    from .state_layouts import wi_county

    return pd.DataFrame([race for path in paths for race in wi_county.wisconsin_workbook(path)])


_MT_CONTEST = re.compile(
    r"^UNITED STATES (SENATOR|REPRESENTATIVE (\d)(?:ST|ND|RD|TH) CONGRESSIONAL(?: DISTRICT)?)$"
)


def _montana_sheet(values: list[tuple], *, source: str) -> dict[str, object] | None:
    title = str(values[6][0] or "").strip().upper() if len(values) > 6 else ""
    m = _MT_CONTEST.match(title)
    if not m:
        for row in values[:12]:  # a title that moved must not hide a federal contest
            _pass_over("MT", row[0] if row else "")
        return None
    where = f"{source} / {title}"
    header, body = values[6], values[7:]
    names = [str(c or "").strip() for c in header]
    if names[1] != "County" or len(names) < 3 or not all("\n" in name for name in names[2:]):
        raise ValueError(f"{where}: expected County, then one NAME and party per column; found {names}")
    if not body or str(body[-1][1] or "").strip().upper() != "TOTALS":
        raise ValueError(f"{where}: expected one TOTALS row, the last")
    areas = [str(row[1] or "").strip() for row in body]
    if not all(areas) or len({a.upper() for a in areas}) != len(areas):
        raise ValueError(f"{where}: a county is repeated or has no name")
    counts = [[_count(c, where=f"{where} {row[1]}") for c in row[2:]] for row in body]
    counties, total = counts[:-1], counts[-1]
    _check_equal(where, "counties", [sum(column) for column in zip(*counties, strict=True)], total)
    office, district = ("us_senate", None) if m.group(2) is None else ("us_house", int(m.group(2)))
    frame = pd.DataFrame({"party": [name.split("\n")[-1] for name in names[2:]], "votes": total})
    return from_candidates(frame, state_po="MT", office=office, district_num=district)


@register("MT")
def montana(paths: Sequence[Path]) -> pd.DataFrame:
    """electionresults.mt.gov ``ResultsExport`` statewide workbook: one contest per sheet.

    Row 7 holds the contest title (column A, read here because sheet names truncate) and
    one ``NAME\\nParty`` header per candidate from column C; the ``TOTALS`` row (column B)
    is the contest total and must equal the county rows above it. No figure covers all
    candidates together, so a candidate absent from the whole sheet cannot be noticed. The
    export is labelled unofficial even after the canvass, so a snapshot built from it must
    not be marked certified on the strength of this file.
    """
    import openpyxl

    rows: list[dict[str, object]] = []
    for path in paths:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            sheets = [list(ws.iter_rows(values_only=True)) for ws in wb.worksheets]
        finally:
            wb.close()
        rows.extend(race for v in sheets if (race := _montana_sheet(v, source=path.name)) is not None)
    return pd.DataFrame(rows)


_MO_HEAD = re.compile(r"^U\.S\. (Senator|Representative - District (\d{1,2})) \(")
_MO_CANDIDATE = re.compile(r"^(?P<name>.+) (?P<party>\S+) (?P<votes>[\d,]+) [\d.]+%$")
_MO_TOTAL = re.compile(r"^Total Votes ([\d,]+)$")


@register("MO")
def missouri(paths: Sequence[Path]) -> pd.DataFrame:
    """Missouri SOS certified canvass PDF (``<year>GeneralElection.pdf``), text layer.

    A contest starts at ``U.S. Senator (`` or ``U.S. Representative - District N (`` and
    ends at ``Total Votes N``; each candidate line ends ``<Party> <votes> <pct>%``, with a
    long name possibly wrapped onto the previous line. Candidate votes must sum exactly to
    the printed total, so a mis-read line fails loudly instead of skewing a share.

    The "Results by County" PDF (``ActualResults-<date>.pdf``), which the state posts
    months earlier, has none of those contest lines and is read by
    ``state_layouts.mo_county.missouri_county_pages`` instead.
    """
    from pypdf import PdfReader

    rows = []
    for path in paths:
        pages = [
            [ln.strip() for ln in (page.extract_text() or "").splitlines() if ln.strip()]
            for page in PdfReader(path).pages
        ]
        lines = [ln for page in pages for ln in page]
        if any(_MO_HEAD.match(ln) for ln in lines):
            rows.extend(missouri_lines(lines, source=path.name))
        else:
            from .state_layouts.mo_county import missouri_county_pages

            rows.extend(missouri_county_pages(pages, source=path.name))
    return pd.DataFrame(rows)


def missouri_lines(lines: Sequence[str], *, source: str = "") -> list[dict[str, object]]:
    """The Missouri canvass text layer, one race row per U.S. House / Senate contest."""
    rows = []
    i = 0
    while i < len(lines):
        head = _MO_HEAD.match(lines[i])
        if not head:
            i += 1
            continue
        office, district = ("us_senate", None) if head.group(2) is None else ("us_house", int(head.group(2)))
        candidates: list[dict[str, object]] = []
        votes: list[int] = []
        carry = ""
        i += 1
        while i < len(lines) and not _MO_TOTAL.match(lines[i]):
            line = f"{carry} {lines[i]}".strip()
            if m := _MO_CANDIDATE.match(line):
                votes.append(int(m["votes"].replace(",", "")))
                candidates.append({"party": m["party"], "votes": votes[-1]})
                carry = ""
            else:
                carry = line
            i += 1
        total = _MO_TOTAL.match(lines[i]) if i < len(lines) else None
        if total is None:
            raise ValueError(f"{source}: contest '{head.group(0)}' has no Total Votes line")
        printed = int(total.group(1).replace(",", ""))
        if sum(votes) != printed:
            raise ValueError(f"{source}: '{head.group(0)}' candidates do not sum to {printed}")
        rows.append(
            from_candidates(pd.DataFrame(candidates), state_po="MO", office=office, district_num=district)
        )
    return rows


_NC_CONTEST = re.compile(r"^US (SENATE|HOUSE OF REPRESENTATIVES DISTRICT (\d{1,2}))$")


_NC_COUNTS = re.compile(r"\s([\d,]+)(?:\s+[\d,]+){4}\s*$")


def _check_nc_abstract(lines: Sequence[str], races: pd.DataFrame) -> None:
    """Every vote line of a federal contest must have been read. A contest title starts at
    the left margin and its further candidates are indented, so the lines are added up here
    without looking at the names, on which ``nc_certified_abstract`` depends."""
    printed: dict[tuple[str, int], int] = {}
    current: tuple[str, int] | None = None
    for line in lines:
        votes = _NC_COUNTS.search(line)
        if votes is None:
            continue
        if not line[0].isspace():
            title = re.split(r"\s{2,}", line.strip())[0].upper()
            m = _NC_CONTEST.match(title)
            current = None if m is None else ("us_senate" if m[2] is None else "us_house", int(m[2] or 0))
            if m is None:
                _pass_over("NC", title)
        if current is not None:
            printed[current] = printed.get(current, 0) + int(votes[1].replace(",", ""))
    read = {
        (r["office"], int(r["district_num"]) if r["office"] == "us_house" else 0): int(
            r["dem_votes"] + r["rep_votes"] + r["other_votes"]
        )
        for r in races.to_dict(orient="records")
    }
    _check_equal("NC canvass", "the candidates read", read, printed)


@register("NC")
def north_carolina(paths: Sequence[Path]) -> pd.DataFrame:
    """NCSBE precinct ZIP before canvass, certified contest-abstract PDF afterwards.

    Contests ``US SENATE`` and ``US HOUSE OF REPRESENTATIVES DISTRICT NN``. Every row is
    summed, including county-level absentee/one-stop/provisional batches (``Real Precinct
    = N``): they are votes, not duplicates. ``Choice Party`` gives the party; write-ins
    carry none and count as other.
    """
    import zipfile

    pdfs = [path for path in paths if path.suffix.lower() == ".pdf"]
    if pdfs:
        if len(pdfs) != 1 or len(paths) != 1:
            raise ValueError("NC: use one certified contest abstract, not mixed releases")
        from pypdf import PdfReader

        from .nc_certified_abstract import parse_lines

        lines = [
            line
            for page in PdfReader(pdfs[0]).pages
            for line in (page.extract_text(extraction_mode="layout") or "").splitlines()
        ]
        races = parse_lines(lines)
        _check_nc_abstract(lines, races)
        return races

    frames = []
    for path in paths:
        with zipfile.ZipFile(path) as zf:
            members = [n for n in zf.namelist() if n.lower().endswith(".txt")]
            if len(members) != 1:
                raise ValueError(f"{path.name}: expected one .txt member, found {members}")
            with zf.open(members[0]) as handle:
                raw = pd.read_csv(handle, sep="\t", dtype=str, keep_default_na=False)
        frames.append(raw)
    data = pd.concat(frames, ignore_index=True)
    data["Contest Name"] = data["Contest Name"].str.strip().str.upper()
    rows = []
    for contest, group in data.groupby("Contest Name"):
        m = _NC_CONTEST.match(contest)
        if not m:
            _pass_over("NC", contest)
            continue
        office, district = ("us_senate", None) if m.group(2) is None else ("us_house", int(m.group(2)))
        by_choice = (
            group.assign(votes=pd.to_numeric(group["Total Votes"]))
            .groupby(["Choice", "Choice Party"], as_index=False)["votes"]
            .sum()
            .rename(columns={"Choice Party": "party"})
        )
        rows.append(from_candidates(by_choice, state_po="NC", office=office, district_num=district))
    return pd.DataFrame(rows)


def _decode(raw: bytes) -> str:
    """UTF-8 when it is, else Windows-1252 (curly quotes in names in some state exports)."""
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def clarity_summary(
    paths: Sequence[Path],
    *,
    state: str,
    senate: str,
    house: str,
    exclude: str = r"UNEXPIRED|SPECIAL",
    percentages: bool = False,
) -> pd.DataFrame:
    """Clarity/Scytl ENR ``summary.zip`` (``summary.csv``: one row per contest choice).

    ``senate`` and ``house`` are regexes on ``contest name``; ``house`` must capture the
    district number. Contests matching ``exclude`` (unexpired-term specials) are skipped,
    because the scored universe keys each seat to its regular race. Duplicate lines that
    Clarity sometimes repeats for the same contest choice are collapsed, not summed. In a
    contest that is read, the same choice (name and party) printed with two different
    totals is refused, and so is a ``total votes`` cell that is blank or not a number.

    The file numbers its lines, so a missing line leaves a gap and is refused (not when it
    was the last one). With ``percentages``, each choice must also have the share of its
    contest that ``percent of votes`` prints to two decimals: this shows a missing
    candidate, but not a change of a few votes.
    """
    import zipfile

    senate_re, house_re, exclude_re = (re.compile(p, re.IGNORECASE) for p in (senate, house, exclude))
    frames = []
    for path in paths:
        with zipfile.ZipFile(path) as zf:
            raw = zf.read("summary.csv")
        frame = pd.read_csv(io.StringIO(_decode(raw)), dtype=str, keep_default_na=False)
        numbers = set(_counts(frame["line number"], where=f"{state}: {path.name} line number"))
        if numbers != set(range(1, len(numbers) + 1)):
            raise ValueError(f"{state}: {path.name} has a gap in its line numbers")
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    data = data.drop_duplicates(["contest name", "choice name", "party name", "total votes"])
    rows = []
    for contest, group in data.groupby("contest name"):
        if exclude_re.search(contest):
            continue
        if senate_re.search(contest):
            office, district = "us_senate", None
        elif m := house_re.search(contest):
            office, district = "us_house", int(m.group(1))
        else:
            _pass_over(state, contest)
            continue
        if group.duplicated(["choice name", "party name"]).any():
            raise ValueError(f"{state}: {contest!r} prints the same choice twice with different totals")
        votes = pd.to_numeric(group["total votes"].str.replace(",", ""))
        if votes.isna().any():
            raise ValueError(f"{state}: {contest!r} has a blank 'total votes' cell")
        if percentages:
            printed = group["percent of votes"].tolist()
            _check_percentages(f"{state}: {contest!r}", votes.tolist(), printed, tolerance=0.0051)
        frame = pd.DataFrame({"party": group["party name"], "votes": votes})
        rows.append(from_candidates(frame, state_po=state, office=office, district_num=district))
    return pd.DataFrame(rows)


@register("WV")
def west_virginia(paths: Sequence[Path]) -> pd.DataFrame:
    """West Virginia SOS Clarity ``summary.zip``."""
    return clarity_summary(
        paths,
        state="WV",
        senate=r"^U\.S\. SENATOR",
        house=r"^U\.S\. HOUSE OF REPRESENTATIVES, (\d+)(?:st|nd|rd|th) Congressional District",
        percentages=True,
    )


_UT_HOUSE = re.compile(r"^U\.S\. House(?: District)? (\d{1,2})\s*$", re.IGNORECASE)
_UT_SENATE = re.compile(r"^U\.S\. Senate\b", re.IGNORECASE)


_UT_COUNTY_WRITE_IN = {"Write-in", "Write-in: Invalid"}


def _ut_votes(items: Sequence[dict], *, where: str) -> dict[str, int]:
    votes: dict[str, int] = {}
    for item in items:
        for option in item["ballotOptions"]:
            who = str(option.get("name") or "").strip()
            votes[who] = votes.get(who, 0) + _count(option.get("voteCount"), where=f"{where} {who}")
    return votes


@register("UT")
def utah(paths: Sequence[Path]) -> pd.DataFrame:
    """electionresults.utah.gov JSON export: statewide totals in ``results.ballotItems``.

    Contest names changed between cycles ("U.S. House 1 " in 2024, "U.S. House District 1"
    in 2026); the pattern accepts both. ``politicalParty`` gives the party.

    The county blocks in ``localResults`` must add up to the statewide votes of every
    candidate and list nobody else. The one exception is a county's own write-in line,
    which repeats votes the statewide block gives under the write-in candidate's name. No
    figure covers all candidates together, so a candidate absent from the statewide block
    and from every county cannot be noticed.
    """
    import json

    rows = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for item in data["results"]["ballotItems"]:
            name = str(item.get("name") or "")
            if m := _UT_HOUSE.match(name):
                office, district = "us_house", int(m.group(1))
            elif _UT_SENATE.match(name) and "UNEXPIRED" not in name.upper():
                office, district = "us_senate", None
            else:
                _pass_over("UT", name)
                continue
            where = f"{path.name} / {name.strip()}"
            state_votes = _ut_votes([item], where=where)
            local = [i for c in data["localResults"] for i in c["ballotItems"] if i.get("name") == name]
            county_votes = {
                who: votes
                for who, votes in _ut_votes(local, where=where).items()
                if who in state_votes or who not in _UT_COUNTY_WRITE_IN
            }
            _check_equal(where, "county results", county_votes, state_votes)
            frame = pd.DataFrame(
                {
                    "party": [o.get("politicalParty") or "" for o in item["ballotOptions"]],
                    "votes": [int(o["voteCount"]) for o in item["ballotOptions"]],
                }
            )
            rows.append(from_candidates(frame, state_po="UT", office=office, district_num=district))
    return pd.DataFrame(rows)


def _vt_sum(rows: list[dict]) -> dict[tuple[str, str], int]:
    votes: dict[tuple[str, str], int] = {}
    for town in rows:
        for r in [*town.get("rc", []), *town.get("wc", [])]:
            key = (str(r.get("cn")), str(r.get("pn") or "Write-in").split("/")[0])
            votes[key] = votes.get(key, 0) + int(r.get("vc") or 0)
    return votes


@register("VT")
def vermont(paths: Sequence[Path]) -> pd.DataFrame:
    """static.electionresults.vermont.gov federal file (``...-f-<timestamp>.json``).

    ``d[pid=0].o`` lists offices; each office's ``cs`` rows are towns with candidate votes
    in ``rc`` and write-ins in ``wc``; statewide totals are sums over towns. Blank and
    spoiled ballots (``bv``, ``sv``) are not votes, and in every row the votes must equal the
    ballots cast (``sc``) less these two. The ``tid`` 0 row is the state total: it must be
    there and equal the towns. A fusion label such as
    ``REP/LBRT`` is read as its first party, the line the candidate is nominated on first.
    """
    import json

    rows = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        block = next(b for b in data["d"] if b.get("pid") == 0)
        for office_row in block["o"]:
            name = str(office_row.get("on") or "").upper()
            if name == "REPRESENTATIVE TO CONGRESS":
                office, district = "us_house", 0
            elif name.startswith("US SENATOR") and "UNEXPIRED" not in name:
                office, district = "us_senate", None
            else:
                _pass_over("VT", name)
                continue
            # A town split across representative districts appears once per district;
            # the row with tid 0 is the statewide total and must not be added again.
            towns = [t for t in office_row["cs"] if int(t.get("tid") or 0) > 0]
            totals = [t for t in office_row["cs"] if int(t.get("tid") or 0) == 0]
            votes = _vt_sum(towns)
            if len(totals) != 1 or _vt_sum(totals) != votes:
                raise ValueError(f"{path.name} / {name}: town rows do not sum to the one state total row")
            for row in office_row["cs"]:
                cast, spoiled, blank = (_count(row.get(k), where=f"{name} {k}") for k in ("sc", "sv", "bv"))
                where = f"{path.name} / {name} / {row.get('tn')}"
                _check_equal(
                    where, "votes, spoiled and blank", sum(_vt_sum([row]).values()) + spoiled + blank, cast
                )
            frame = pd.DataFrame([{"party": p, "votes": v} for (_, p), v in votes.items()])
            rows.append(from_candidates(frame, state_po="VT", office=office, district_num=district))
    return pd.DataFrame(rows)


_WY_PARTY = re.compile(r"\(([A-Za-z]+)\)\s*$")


_WY_NOT_CANDIDATES = ["Write-Ins", "Overvotes", "Undervotes"]


def _wy_cell(value: object) -> str:
    return str(value or "").strip()


def _wyoming_ballots(values: list[tuple], *, source: str) -> dict[str, int]:
    rows = [r for r in values if any(c is not None for c in r)]
    if len(rows) < 3 or str(rows[1][1] or "").strip() != "Total Ballots Cast":
        raise ValueError(f"{source}: no 'Total Ballots Cast' column")
    return {str(r[0]).strip(): _count(r[1], where=f"{source} ballots cast {r[0]}") for r in rows[2:]}


@register("WY")
def wyoming(paths: Sequence[Path]) -> pd.DataFrame:
    """Wyoming SOS results zip: ``... General Results Summaries ....xlsx``, sheet
    ``Statewide Candidates``. Contest blocks sit side by side: a title row names each
    block at its first column, the next row lists candidates as ``Name (P)`` then
    ``Write-Ins``, ``Overvotes``, ``Undervotes``; the ``Total`` row holds statewide sums.
    Over- and undervotes are not votes for anyone and are dropped. Block positions move
    between cycles, so blocks are found by title, never by column letter.

    The county rows must add up to the ``Total`` row, and in every row a contest's votes,
    overvotes and undervotes must add up to the ballots on ``Statewide Total Ballots Cast``.
    """
    import zipfile

    import openpyxl

    rows = []
    for path in paths:
        with zipfile.ZipFile(path) as zf:
            members = [n for n in zf.namelist() if "Summaries" in n and n.endswith(".xlsx")]
            if len(members) != 1:
                raise ValueError(f"{path.name}: expected one 'Summaries' workbook, found {members}")
            wb = openpyxl.load_workbook(io.BytesIO(zf.read(members[0])), read_only=True, data_only=True)
        values = list(wb["Statewide Candidates"].iter_rows(values_only=True))
        cast = _wyoming_ballots(
            list(wb["Statewide Total Ballots Cast"].iter_rows(values_only=True)), source=path.name
        )
        wb.close()
        heads = [i for i, r in enumerate(values) if "United States Representative" in map(_wy_cell, r)]
        if len(heads) != 1:
            raise ValueError(f"{path.name}: expected one title row with 'United States Representative'")
        head = heads[0]
        titles = {j: str(c).strip() for j, c in enumerate(values[head]) if c}
        names = [str(c or "").strip() for c in values[head + 1]]
        table = [r for r in values[head + 2 :] if any(c is not None for c in r)]
        areas = [str(r[0] or "").strip() for r in table]
        if areas != list(cast) or areas[-1] != "Total":
            raise ValueError(f"{path.name}: counties and Total row differ from the ballots cast sheet")
        starts = sorted(titles)
        for k, start in enumerate(starts):
            title = titles[start]
            if title == "United States Senator":
                office, district = "us_senate", None
            elif title == "United States Representative":
                office, district = "us_house", 0
            else:
                _pass_over("WY", title)
                continue
            where = f"{path.name} / {title}"
            end = starts[k + 1] if k + 1 < len(starts) else len(names)
            labels = names[start:end]
            parties = [_WY_PARTY.search(label) for label in labels[:-3]]
            if labels[-3:] != _WY_NOT_CANDIDATES or not parties or not all(parties):
                raise ValueError(f"{where}: unexpected columns {labels}")
            counts = [[_count(c, where=f"{where} {r[0]}") for c in r[start:end]] for r in table]
            counties, total = counts[:-1], counts[-1]
            _check_equal(where, "counties", [sum(column) for column in zip(*counties, strict=True)], total)
            for area, votes in zip(areas, counts, strict=True):
                _check_equal(f"{where} {area}", "votes, over and under votes", sum(votes), cast[area])
            frame = pd.DataFrame(
                {"party": [*(m.group(1) for m in parties if m), "Write-in"], "votes": total[:-2]}
            )
            rows.append(from_candidates(frame, state_po="WY", office=office, district_num=district))
    return pd.DataFrame(rows)


@register("SC")
def south_carolina(paths: Sequence[Path]) -> pd.DataFrame:
    """SC State Election Commission on Clarity: the general election's summary.zip, plus
    any recount published as a separate Clarity election (file name contains
    ``recount``). A race found in a recount file replaces the same race from the general
    file; the recount is the later official count of the same contest."""
    kwargs: dict[str, Any] = {
        "state": "SC",
        "senate": r"^U\.S\.\s+Senate",
        "house": r"^U\.S\.\s+House of Representatives,\s+District\s+(\d+)",
        "percentages": True,
    }
    general = [p for p in paths if "recount" not in p.name.lower()]
    recounts = [p for p in paths if "recount" in p.name.lower()]
    if not recounts:
        return clarity_summary(general, **kwargs)
    if not general:
        return clarity_summary(recounts, **kwargs)
    base = clarity_summary(general, **kwargs)
    override = clarity_summary(recounts, **kwargs)
    keys = ["office", "district_num"]
    kept = base.merge(override[keys], on=keys, how="left", indicator=True)
    kept = kept[kept["_merge"] == "left_only"].drop(columns="_merge")
    return pd.concat([kept, override], ignore_index=True)


_MN_HOUSE = re.compile(r"^U\.S\. Representative District (\d{1,2})$")


#: Fields by position (the file has no header): 4 office name, 6 candidate code, 10 party
#: abbreviation, 13 votes, 14 percentage of the contest, 15 votes in the contest.
_MN_FIELDS = 16


@register("MN")
def minnesota(paths: Sequence[Path]) -> pd.DataFrame:
    """Minnesota SOS media text files (``ushouse.txt``, ``ussenate.txt``): semicolon-
    delimited, no header, one row per candidate statewide. DFL is the Democratic party.
    Each row must have its 16 fields and the first must be ``MN``; a contest's votes must
    add up to the contest total printed on each of its rows and give the printed
    percentages, so a lost field or candidate is refused. County files
    (``USHouseCty.txt``) are not read."""
    rows = []
    for path in paths:
        if path.name.lower().endswith("cty.txt"):
            continue
        data = pd.read_csv(path, sep=";", header=None, dtype=str, keep_default_na=False, encoding="latin-1")
        if data.shape[1] != _MN_FIELDS or data.isna().any(axis=None) or set(data[0]) != {"MN"}:
            raise ValueError(f"{path.name}: expected {_MN_FIELDS} fields a line, the first MN")
        for contest, group in data.groupby(4):
            name = str(contest).strip()
            if m := _MN_HOUSE.match(name):
                office, district = "us_house", int(m.group(1))
            elif name == "U.S. Senator":
                office, district = "us_senate", None
            else:
                _pass_over("MN", name)
                continue
            where = f"{path.name} / {name}"
            votes = _counts(group[13], where=where)
            if group[6].duplicated().any():
                raise ValueError(f"{where}: a candidate is listed twice")
            _check_equal(where, "candidates", {int(votes.sum())}, set(_counts(group[15], where=where)))
            _check_percentages(where, votes.tolist(), group[14].tolist(), tolerance=0.0051)
            frame = pd.DataFrame({"party": group[10], "votes": votes})
            rows.append(from_candidates(frame, state_po="MN", office=office, district_num=district))
    return pd.DataFrame(rows)


_LA_HOUSE = re.compile(r"^U\. ?S\. Representative -- (\d{1,2})(?:st|nd|rd|th) Congressional District$")
_LA_PARTY = re.compile(r"\(([A-Z]+)\)\s*$")


@register("LA")
def louisiana(paths: Sequence[Path]) -> pd.DataFrame:
    """Louisiana SOS voter portal ``ByParish_<raceId>.csv`` files, one race each: an
    ``Office`` column, a ``Parish`` column, then one column per candidate ``Name (PARTY)``.

    House races on November 3 are first rounds of Louisiana's majority system: a race is
    resolved only if its top candidate has more than half the votes; otherwise it goes to
    the December runoff and ``outcome_resolved`` is False (unscoreable until then). Runoff
    files replace the first-round row for the same seat when both are passed (later files
    win). The Senate race cannot have a runoff and is an ordinary general.

    The file prints no total, so the reader checks what it can see: the two label columns,
    the ``Name (PARTY)`` form of every other heading, that no parish is repeated or has a
    blank count, and that the Senate race covers all 64. The fetcher compares the candidates
    with the state's race list. A parish missing from a House race cannot be noticed, nor a
    candidate missing from a file placed by hand.
    """
    rows = []
    for path in paths:
        data = pd.read_csv(path, dtype=str, keep_default_na=False)
        named = [_LA_PARTY.search(column) for column in data.columns[2:]]
        if list(data.columns[:2]) != ["Office", "Parish"] or not named or not all(named):
            raise ValueError(f"{path.name}: expected Office, Parish, then Name (PARTY) columns")
        parish = data["Parish"].str.strip()
        if data.empty or parish.eq("").any() or parish.duplicated().any():
            raise ValueError(f"{path.name}: a parish is repeated or has no name")
        offices = data["Office"].str.strip().unique()
        if len(offices) != 1:
            raise ValueError(f"{path.name}: expected one race, found {list(offices)}")
        office_name = offices[0]
        counts = pd.DataFrame({c: _counts(data[c], where=f"{path.name} {c}") for c in data.columns[2:]})
        _check_no_total_row(path.name, counts.set_index(parish))
        frame = pd.DataFrame({"party": [m.group(1) for m in named if m], "votes": counts.sum().tolist()})
        if m := _LA_HOUSE.match(office_name):
            row = from_candidates(frame, state_po="LA", office="us_house", district_num=int(m.group(1)))
            total = int(frame["votes"].sum())
            # A runoff file (named ``..._2026RO_...`` by the fetcher) decides the seat
            # between the top two; anything else is a first round under the majority rule.
            runoff = "RO_BYPARISH" in path.name.upper()
            row["election_round"] = "runoff" if runoff else "first_round"
            row["outcome_resolved"] = bool(total and frame["votes"].max() * 2 > total)
            if runoff and len(frame) != 2:
                raise ValueError(f"{path.name}: a runoff has two candidates, found {len(frame)}")
            if not row["outcome_resolved"]:
                row["winner_party"] = None  # a first-round leader (or a tie) is not a winner
        elif office_name.replace(" ", "") == "U.S.Senator":
            if len(data) != 64:
                raise ValueError(f"{path.name}: the Senate race covers {len(data)} of 64 parishes")
            row = from_candidates(frame, state_po="LA", office="us_senate", district_num=None)
            row["election_round"] = "general"
            row["outcome_resolved"] = True
        else:
            _pass_over("LA", office_name)
            continue
        rows.append(row)
    out = pd.DataFrame(rows)
    # First-round and runoff files for the same seat: keep the runoff.
    order = out["election_round"].map({"first_round": 0, "general": 0, "runoff": 1})
    out = out.assign(_o=order).sort_values("_o").drop_duplicates(["office", "district_num"], keep="last")
    return out.drop(columns="_o").reset_index(drop=True)


_GA_HOUSE = re.compile(r"^US House of Representatives - District (\d{1,2})$")


@register("GA")
def georgia(paths: Sequence[Path]) -> pd.DataFrame:
    """Georgia SOS results ``Total Votes`` workbook: one row per contest choice (Office
    Name, Ballot Name, Party, Total) and one ``Total Votes`` row per contest, which must be
    there and equal the sum of the choices."""
    import openpyxl

    rows = []
    for path in paths:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        values = list(wb["Total Votes"].iter_rows(values_only=True))
        wb.close()
        head = [str(c or "").strip() for c in values[0]]
        data = pd.DataFrame(values[1:], columns=head)[["Office Name", "Ballot Name", "Party", "Total"]]
        data = data.dropna(subset=["Office Name"])
        for contest, group in data.groupby("Office Name"):
            name = str(contest).strip()
            if m := _GA_HOUSE.match(name):
                office, district = "us_house", int(m.group(1))
            elif name == "US Senate":
                office, district = "us_senate", None
            else:
                _pass_over("GA", name)
                continue
            is_total = group["Ballot Name"].astype(str).str.strip().eq("Total Votes")
            choices = group[~is_total]
            where = f"{path.name} / {name}"
            frame = pd.DataFrame(
                {"party": choices["Party"].fillna(""), "votes": _counts(choices["Total"], where=where)}
            )
            printed = _counts(group[is_total]["Total"], where=where).tolist()
            if printed != [int(frame["votes"].sum())]:
                raise ValueError(f"{where}: choices do not sum to Total Votes")
            rows.append(from_candidates(frame, state_po="GA", office=office, district_num=district))
    return pd.DataFrame(rows)


_VA_HOUSE = re.compile(r"^Member, House of Representatives \((\d{1,2})(?:st|nd|rd|th) District\)$")


@register("VA")
def virginia(paths: Sequence[Path]) -> pd.DataFrame:
    """Virginia ELECT ``Election Results`` CSV (precinct level, Windows-1252): summed per
    office over all precincts, provisional and absentee pseudo-precincts included. Write-in
    rows (``WRITE IN VOTES``) carry their count in ``WriteInVote``, not ``TOTAL_VOTES``.

    The file prints no total. Every candidate must be listed in every precinct of the
    contest, and the column that holds a row's votes must not be blank. A candidate, or a
    precinct, missing from the whole contest cannot be noticed."""
    rows = []
    for path in paths:
        data = pd.read_csv(io.StringIO(_decode(path.read_bytes())), dtype=str, keep_default_na=False)
        is_write_in = data["CandidateName"].str.strip().str.upper().eq("WRITE IN VOTES")
        data = data.assign(
            votes=data["TOTAL_VOTES"].where(~is_write_in, data["WriteInVote"]),
            party=data["Party"].where(~is_write_in, "Write-in"),
        )
        for contest, group in data.groupby("OfficeTitle"):
            name = str(contest).strip()
            if m := _VA_HOUSE.match(name):
                office, district = "us_house", int(m.group(1))
            elif name == "Member, United States Senate":
                office, district = "us_senate", None
            else:
                _pass_over("VA", name)
                if name.startswith("Member, House of Representatives") and not _NOT_SCORED.search(
                    name.upper()
                ):
                    raise ValueError(f"VA: unrecognized federal contest title {name!r}")
                continue
            where = f"{path.name} / {name}"
            group = group.assign(votes=_counts(group["votes"], where=where))
            _check_every_area(where, group, ["LocalityCode", "PrecinctId"], ["CandidateName", "party"])
            frame = group.groupby(["CandidateName", "party"], as_index=False)["votes"].sum()
            rows.append(from_candidates(frame, state_po="VA", office=office, district_num=district))
    return pd.DataFrame(rows)


def clarity_detail(
    paths: Sequence[Path], *, state: str, senate: str, house: str, exclude: str = r"UNEXPIRED|SPECIAL"
) -> pd.DataFrame:
    """Clarity/Scytl ENR ``detailxml.zip`` (``detail.xml``): each ``Contest`` lists its
    ``Choice`` elements with ``party`` and statewide ``totalVotes``. Same contest
    selection rules as ``clarity_summary``."""
    import xml.etree.ElementTree as ET
    import zipfile

    senate_re, house_re, exclude_re = (re.compile(p, re.IGNORECASE) for p in (senate, house, exclude))
    rows = []
    for path in paths:
        with zipfile.ZipFile(path) as zf:
            root = ET.fromstring(zf.read("detail.xml"))
        for contest in root.iter("Contest"):
            name = contest.get("text", "")
            if exclude_re.search(name):
                continue
            if senate_re.search(name):
                office, district = "us_senate", None
            elif m := house_re.search(name):
                office, district = "us_house", int(m.group(1))
            else:
                continue
            choices = contest.findall("Choice")
            frame = pd.DataFrame(
                {
                    "party": [c.get("party") or "" for c in choices],
                    "votes": [int(c.get("totalVotes") or 0) for c in choices],
                }
            )
            rows.append(from_candidates(frame, state_po=state, office=office, district_num=district))
    return pd.DataFrame(rows)


@register("CO")
def colorado(paths: Sequence[Path]) -> pd.DataFrame:
    """Reviewed certified PDF, or legacy Clarity XML for historical reconciliation."""
    if any(path.suffix.lower() == ".pdf" for path in paths):
        from . import colorado_certified

        if len(paths) != 1:
            raise ValueError("CO: the certified PDF cannot be mixed with another results release")
        return colorado_certified.extract(paths[0])
    import xml.etree.ElementTree as ET
    import zipfile

    for path in paths:
        with zipfile.ZipFile(path) as zf:
            held = ET.fromstring(zf.read("detail.xml")).findtext("ElectionDate", "").strip()
        if held.endswith("/2026"):
            raise ValueError("CO: the 2026 Clarity export is superseded by the certified abstract")
    return clarity_detail(
        paths,
        state="CO",
        senate=r"^United States Senator",
        house=r"^Representative to the \d+th United States Congress - District (\d{1,2})$",
    )


_PA_DISTRICT = re.compile(r"^(\d{1,2})(?:st|nd|rd|th) Congressional District$")


_PA_OFFICES = {"Representative in Congress", "United States Senator"}
_PA_METHODS = ["Election Day Votes", "Mail Votes", "Provisional Votes"]


@register("PA")
def pennsylvania(paths: Sequence[Path]) -> pd.DataFrame:
    """Pennsylvania DOS Report Center CSV (county rows; ``Votes`` with thousands commas):
    summed per office and district. Offices ``Representative in Congress`` (district from
    ``District Name``) and ``United States Senator``.

    The file prints no contest total. Each row's votes must equal its election day, mail and
    provisional votes, every candidate must be listed in every county of the contest, and
    each office must cover all 67 counties. A candidate missing from a whole contest cannot
    be noticed, nor a county missing from one of the districts it is divided among."""
    rows = []
    for path in paths:
        data = pd.read_csv(io.StringIO(_decode(path.read_bytes())), dtype=str, keep_default_na=False)
        federal = data["Office Name"].str.strip().isin(_PA_OFFICES)
        for title in data.loc[~federal, "Office Name"].unique():
            _pass_over("PA", title)
        data = data[federal]
        data = data.assign(votes=_counts(data["Votes"], where=path.name))
        methods = sum(_counts(data[c], where=f"{path.name} {c}") for c in _PA_METHODS)
        if (unequal := data[data["votes"] != methods]).size:
            raise ValueError(f"{path.name}: votes differ from the vote methods: {unequal.iloc[0].to_dict()}")
        if (data.groupby("Office Name")["County Name"].nunique() != 67).any():
            raise ValueError(f"{path.name}: an office does not cover all 67 counties")
        for (office_name, district_name), group in data.groupby(["Office Name", "District Name"]):
            if office_name.strip() == "Representative in Congress":
                m = _PA_DISTRICT.match(district_name.strip())
                if not m:
                    raise ValueError(f"{path.name}: unrecognised district {district_name!r}")
                office, district = "us_house", int(m.group(1))
            else:
                office, district = "us_senate", None
            _check_every_area(
                f"{path.name} / {office_name} {district_name}",
                group,
                ["County Name"],
                ["Candidate Name", "Party Name"],
            )
            frame = (
                group.groupby(["Candidate Name", "Party Name"], as_index=False)["votes"]
                .sum()
                .rename(columns={"Party Name": "party"})
            )
            rows.append(from_candidates(frame, state_po="PA", office=office, district_num=district))
    return pd.DataFrame(rows)


_AR_HOUSE = re.compile(r"^U\.S\. Congress District (\d{1,2})$")


def _ar_votes(node: dict, *, where: str) -> dict[str, int]:
    """``choiceID`` -> votes of a contest or of one of its counties, write-ins included."""
    listed = [*node["choices"], *(node.get("writeInChoices") or node.get("writeinChoices") or [])]
    votes = {str(c["choiceID"]): _count(c.get("totalVotes"), where=where) for c in listed}
    if len(votes) != len(listed):
        raise ValueError(f"AR: {where}: a choice is listed twice")
    return votes


@register("AR")
def arkansas(paths: Sequence[Path]) -> pd.DataFrame:
    """Arkansas SOS tally-enr JSON: three files from the same version, joined by ID —
    ``*contestlist*`` (contest names), ``*electioninfo*`` (party names by partyID) and
    ``*federal_results*`` (statewide votes per choice, with partyID). Write-in choices
    count as other.

    The choices must be those of the contest list, add up to the contest's ``totalVotes``
    and equal the sum of the county results."""
    import json

    by_kind = {}
    for path in paths:
        for kind in ("contestlist", "electioninfo", "federal_results"):
            if kind in path.name:
                by_kind[kind] = json.loads(path.read_text(encoding="utf-8-sig"))
    missing = {"contestlist", "electioninfo", "federal_results"} - set(by_kind)
    if missing:
        raise ValueError(f"Arkansas needs contestlist, electioninfo and federal_results; missing {missing}")
    listed = by_kind["contestlist"]["response"]["contests"]
    parties = {k: v["partyName"] for k, v in by_kind["electioninfo"]["response"]["parties"].items()}
    rows = []
    for contest_id, contest in by_kind["federal_results"]["response"]["contests"].items():
        if contest_id not in listed:
            raise ValueError(f"AR: contest {contest_id} is not in the contest list")
        name = str(listed[contest_id]["contestName"]).strip()
        if m := _AR_HOUSE.match(name):
            office, district = "us_house", int(m.group(1))
        elif name == "U.S. Senate":
            office, district = "us_senate", None
        else:
            _pass_over("AR", name)
            continue
        votes = _ar_votes(contest, where=name)
        counties: dict[str, int] = dict.fromkeys(votes, 0)
        for county in contest["locations"].values():
            for choice, count in _ar_votes(county, where=name).items():
                counties[choice] = counties.get(choice, 0) + count
        _check_equal(name, "listed choices", set(votes), set(listed[contest_id]["choices"]))
        _check_equal(name, "choices", sum(votes.values()), contest["totalVotes"])
        _check_equal(name, "counties", counties, votes)
        party = {c["choiceID"]: parties.get(c.get("partyID"), "") for c in contest["choices"]}
        for choice in party:
            # An independent's party code is in no party list; a major party's always is.
            prefix = str(listed[contest_id]["choices"][choice].get("name")).split(" ")[0]
            if not party[choice] and prefix in {"DEM", "REP"}:
                raise ValueError(f"AR: {name}: unknown party code for a {prefix} candidate")
        frame = pd.DataFrame(
            {"party": [party.get(choice, "Write-in") for choice in votes], "votes": list(votes.values())}
        )
        rows.append(from_candidates(frame, state_po="AR", office=office, district_num=district))
    return pd.DataFrame(rows)


_DE_METHODS = ["machinevotessum", "absenteevotessum", "earlyvotessum"]


@register("DE")
def delaware(paths: Sequence[Path]) -> pd.DataFrame:
    """Delaware Department of Elections open-data CSV (statewide totals per candidate).
    The export repeats some rows verbatim, so exact duplicates are dropped before summing.
    The House office was ``U.S. Representative In Congress`` in 2024 and ``Representative
    In Congress`` in 2026 (at-large). A candidate's votes must equal the election day,
    absentee and early votes, and be the printed percentage of the contest, which no longer
    holds when a candidate is missing."""
    rows = []
    for path in paths:
        data = pd.read_csv(io.StringIO(_decode(path.read_bytes())), dtype=str, keep_default_na=False)
        data = data.drop_duplicates()
        if data["electiondate"].nunique() != 1:
            raise ValueError(f"{path.name}: expected one election, found {sorted(set(data['electiondate']))}")
        data = data.assign(votes=_counts(data["totalvotessum"], where=path.name))
        if (data["votes"] != sum(_counts(data[c], where=f"{path.name} {c}") for c in _DE_METHODS)).any():
            raise ValueError(f"{path.name}: a candidate's votes differ from the sum of the vote methods")
        for contest, group in data.groupby("office"):
            name = str(contest).strip()
            if name in {"Representative In Congress", "U.S. Representative In Congress"}:
                office, district = "us_house", 0
            elif name == "U.S. Senator":
                office, district = "us_senate", None
            else:
                _pass_over("DE", name)
                continue
            _check_percentages(
                f"{path.name} / {name}",
                group["votes"].tolist(),
                group["totalvotespercentage"].tolist(),
                tolerance=0.0001,
            )
            frame = group.groupby(["candidatename", "partyname"], as_index=False)["votes"].sum()
            frame = frame.rename(columns={"partyname": "party"})
            frame["party"] = frame["party"].str.replace(r"\s+Party$", "", regex=True)
            rows.append(from_candidates(frame, state_po="DE", office=office, district_num=district))
    return pd.DataFrame(rows)


_ORDINAL_WORDS = (
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth"
)
_ORDINALS = {w: i for i, w in enumerate(_ORDINAL_WORDS.split(), 1)}
_IN_HOUSE = re.compile(r"^United States Representative, (\w+) District$")


@register("IN")
def indiana(paths: Sequence[Path]) -> pd.DataFrame:
    """Indiana Election Division ``AllOfficeResults.csv``: summed over every row of each
    office, whether reported at ``Precinct`` or ``Locality`` level (counties use one or the
    other; they do not overlap). District numbers are written as ordinal words.

    The file prints no total. Every candidate must be listed in every reporting place of the
    contest, and the candidate with the most votes must be the one its ``Winner`` column
    names. A losing candidate missing from the whole contest cannot be noticed."""
    rows = []
    for path in paths:
        data = pd.read_csv(io.StringIO(_decode(path.read_bytes())), dtype=str, keep_default_na=False)
        data = data.assign(votes=_counts(data["TotalVotes"], where=path.name))
        for contest, group in data.groupby("Office"):
            name = str(contest).strip()
            if (m := _IN_HOUSE.match(name)) and m.group(1).lower() in _ORDINALS:
                office, district = "us_house", _ORDINALS[m.group(1).lower()]
            elif name.startswith("United States Senator"):  # 2024: "... From Indiana, Class 1"
                office, district = "us_senate", None
            else:
                _pass_over("IN", name)
                continue
            where = f"{path.name} / {name}"
            who = ["NameonBallot", "PoliticalParty"]
            place = ["ReportingCountyName", "DataEntryJurisdictionName", "DataEntryLevelName"]
            if group.duplicated([*place, *who]).any():
                raise ValueError(f"{where}: a candidate is listed twice in one place")
            level = group.groupby("ReportingCountyName")["DataEntryLevelName"].agg(set)
            if any(found not in ({"Precinct"}, {"Locality"}) for found in level):
                raise ValueError(f"{where}: a county mixes precinct, locality or other rows")
            _check_every_area(where, group, place, who)
            frame = group.groupby(who, as_index=False)["votes"].sum()
            leader = frame.loc[frame["votes"].idxmax(), "NameonBallot"]
            printed = set(group.loc[group["Winner"].str.strip().str.lower() == "yes", "NameonBallot"])
            if printed and printed != {leader}:
                raise ValueError(f"{where}: most votes for {leader!r}, printed winner {sorted(printed)}")
            frame = frame.rename(columns={"PoliticalParty": "party"})
            rows.append(from_candidates(frame, state_po="IN", office=office, district_num=district))
    return pd.DataFrame(rows)


_HI_HOUSE = re.compile(r"^U\.S\. Representative, Dist (I{1,3})$")
_HI_PARTY = re.compile(r"^\(([A-Z]+)\)")


_HI_STATEWIDE = {"President and Vice President", "Governor and Lieutenant Governor", "U.S. Senator"}


def _hi_ballots(group: pd.DataFrame, *, where: str) -> int:
    """Ballots cast in a contest: its votes and the blank, over and invalid votes beside them."""
    other = [f"{way} {kind} Votes" for way in ("Mail", "In-Person") for kind in ("Blank", "Over", "Invalid")]
    printed = group[other].drop_duplicates()
    if len(printed) != 1:
        raise ValueError(f"{where}: blank or over votes differ between the contest's rows")
    not_votes = sum(_count(v, where=where) for v in printed.iloc[0])
    return int(group["Total Votes"].sum()) + not_votes


@register("HI")
def hawaii(paths: Sequence[Path]) -> pd.DataFrame:
    """Hawaii Office of Elections ``summary.txt``: tab-delimited ASCII in 2026,
    comma-delimited UTF-16 in 2024, same columns after a ``#Contest ID`` header line.
    Party is the candidate-name prefix (``(D) CASE, Ed``); districts are Roman numerals.

    Every contest prints its blank and over votes. Votes, blank, over and invalid votes make
    up the ballots cast, which must be the same in every statewide contest and, for the two
    House districts together, equal to it: a missing candidate breaks that sum."""
    rows = []
    for path in paths:
        raw = path.read_bytes()
        text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else _decode(raw)
        lines = text.splitlines()
        start = next(i for i, ln in enumerate(lines) if ln.startswith("#Contest ID"))
        sep = "\t" if "\t" in lines[start] else ","
        data = pd.read_csv(
            io.StringIO("\n".join([lines[start].lstrip("#"), *lines[start + 1 :]])),
            sep=sep,
            dtype=str,
            keep_default_na=False,
            index_col=False,  # 2024 rows carry a trailing delimiter the header lacks
        )
        for column in ("Mail Votes", "In-Person Votes", "Total Votes"):
            data[column] = _counts(data[column], where=f"{path.name} {column}")
        if (data["Mail Votes"] + data["In-Person Votes"] != data["Total Votes"]).any():
            raise ValueError(f"{path.name}: a candidate's total differs from mail and in-person votes")
        statewide: set[int] = set()
        in_districts = 0
        for contest, group in data.groupby("Contest Title"):
            name = str(contest).strip()
            if name in _HI_STATEWIDE:
                statewide.add(_hi_ballots(group, where=f"{path.name} / {name}"))
            if m := _HI_HOUSE.match(name):
                office, district = "us_house", len(m.group(1))
                in_districts += _hi_ballots(group, where=f"{path.name} / {name}")
            elif name == "U.S. Senator":
                office, district = "us_senate", None
            else:
                _pass_over("HI", name)
                continue
            party = group["Candidate Name"].str.extract(_HI_PARTY)[0].fillna("")
            frame = pd.DataFrame({"party": party, "votes": group["Total Votes"]})
            rows.append(from_candidates(frame, state_po="HI", office=office, district_num=district))
        _check_equal(path.name, "ballots cast in the two House districts", {in_districts}, statewide)
    return pd.DataFrame(rows)


_FL_COLUMNS = {"ElectionDate", "PartyCode", "RaceCode", "CountyCode", "Juris1num", "CanNameLast", "CanVotes"}
_FL_DISTRICT = re.compile(r"District (\d{1,2})$")


@register("FL")
def florida(paths: Sequence[Path]) -> pd.DataFrame:
    """Florida Division of Elections results extract (tab-delimited, one file).

    One row per county, contest and candidate; the contest name column is ``RaceName``
    (``OfficeDesc`` in the 2024 file) and the layout is otherwise unchanged. Race codes
    ``USS`` and ``USR`` are the federal contests; the House district is ``Juris1num``, which
    must agree with the district in the contest name where one is printed (2026). Votes are summed over
    counties per candidate. An unopposed candidate is not on the Florida ballot, so that
    district has no rows here and is not extracted: its winner is recorded separately.

    The file prints no total. Every candidate must be listed in every county of the
    contest, a contest must have two candidates or more, and the Senate contest must cover
    all 67 counties. With three candidates or more, one missing from the whole contest
    cannot be noticed, nor can a county missing from a House district.
    """
    if len(paths) != 1:
        raise ValueError("FL: expected the single statewide results extract")
    data = pd.read_csv(
        io.StringIO(_decode(paths[0].read_bytes())), sep="\t", dtype=str, keep_default_na=False
    )
    name = "RaceName" if "RaceName" in data else "OfficeDesc"
    if missing := (_FL_COLUMNS | {name}) - set(data.columns):
        raise ValueError(f"FL: extract is missing {sorted(missing)}")
    if data["ElectionDate"].nunique() != 1:
        raise ValueError("FL: extract holds more than one election")
    is_federal = data["RaceCode"].isin({"USS", "USR"})
    for title in data.loc[~is_federal, name].unique():
        _pass_over("FL", title)
    federal = data[is_federal].copy()
    federal["votes"] = _counts(federal["CanVotes"], where=paths[0].name)
    who = ["PartyCode", "CanNameLast", "CanNameFirst", "CanNameMiddle"]
    rows = []
    for (code, contest, juris), group in federal.groupby(["RaceCode", name, "Juris1num"]):
        if code == "USS":
            if "senator" not in contest.lower() or juris.strip():
                raise ValueError(f"FL: unexpected Senate contest {contest!r}")
            office, district = "us_senate", None
        else:
            if "representative" not in contest.lower():
                raise ValueError(f"FL: unexpected House contest {contest!r}")
            printed = _FL_DISTRICT.search(contest.strip())
            if printed and int(printed[1]) != int(juris):
                raise ValueError(f"FL: district in {contest!r} disagrees with Juris1num {juris!r}")
            office, district = "us_house", int(juris)
        if group.duplicated(["CountyCode", *who]).any():
            raise ValueError(f"FL: {contest}: a candidate is listed twice in one county")
        _check_every_area(f"FL: {contest}", group, ["CountyCode"], who)
        if len(group.drop_duplicates(who)) < 2 or (code == "USS" and group["CountyCode"].nunique() != 67):
            raise ValueError(f"FL: {contest}: a candidate or a county is missing")
        candidates = group.groupby(who, as_index=False)["votes"].sum().rename(columns={"PartyCode": "party"})
        rows.append(from_candidates(candidates, state_po="FL", office=office, district_num=district))
    if not rows:
        raise ValueError("FL: no federal contests in the extract")
    return pd.DataFrame(rows)

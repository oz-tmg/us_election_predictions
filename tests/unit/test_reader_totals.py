"""One small damaged file per state for the readers' total checks (synthetic files).

Each test first reads a complete file, then removes a candidate, a column or a county, or
changes a contest title, and expects the reader to refuse the file.
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from collections.abc import Callable
from copy import deepcopy
from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data import state_parsers as sp


def _votes(state: str, paths: list[Path]) -> tuple[int, int, int]:
    out = se.extract(state, paths)
    assert len(out) == 1
    row = out.iloc[0]
    return int(row["dem_votes"]), int(row["rep_votes"]), int(row["other_votes"])


def _text(rows: list[list[object]], sep: str = ",") -> str:
    out = io.StringIO()
    csv.writer(out, delimiter=sep, lineterminator="\n").writerows(rows)
    return out.getvalue()


def _table(path: Path, rows: list[list[object]], sep: str = ",") -> Path:
    path.write_text(_text(rows, sep))
    return path


def _without_row(rows: list[list[object]], word: object) -> list[list[object]]:
    kept = [row for row in rows if word not in row]
    assert len(kept) < len(rows)
    return kept


def _without_column(rows: list[list[object]], j: int) -> list[list[object]]:
    return [row[:j] + row[j + 1 :] for row in rows]


def _with(rows: list[list[object]], old: object, new: object) -> list[list[object]]:
    """The rows with every cell ``old`` replaced; the cell must be there."""
    assert any(old in row for row in rows)
    return [[new if cell == old else cell for cell in row] for row in rows]


def test_ma_columns_and_towns_must_add_up(tmp_path: Path) -> None:
    path = tmp_path / "MA_2026GE_CD4_1_by_town.csv"
    rows: list[list[object]] = [
        ["City/Town", "", "", "A", "B", "C", "All Others", "Blanks", "Total Votes Cast"],
        ["", "", "", "Democratic", "Republican", "Libertarian", "", "", ""],
        ["Abington", "", "", 10, 7, 2, 1, 3, 23],
        ["Acushnet", "", "", "1,000", 900, 5, 0, 4, "1,909"],
        ["TOTALS", "", "", "1,010", 907, 7, 1, 7, "1,932"],
    ]
    assert _votes("MA", [_table(path, rows)]) == (1010, 907, 8)
    for column in (3, 4, 5, 6, 7):
        with pytest.raises(ValueError, match="candidates and blanks|unexpected columns"):
            se.extract("MA", [_table(path, _without_column(rows, column))])
    with pytest.raises(ValueError, match="towns give"):
        se.extract("MA", [_table(path, _without_row(rows, "Abington"))])
    with pytest.raises(ValueError, match="not a whole number"):
        se.extract("MA", [_table(path, _with(rows, 907, ""))])


def test_mt_counties_must_equal_totals() -> None:
    title = "UNITED STATES REPRESENTATIVE 1ST CONGRESSIONAL DISTRICT"
    blank: tuple = (None, None, None, None)
    sheet = [blank] * 6 + [
        (title, "County", "A\nDemocrat", "B\nRepublican"),
        (None, "Flathead", 100, 200),
        (None, "Lake", 30, 40),
        (None, "TOTALS", 130, 240),
    ]
    row = sp._montana_sheet(sheet, source="x")
    assert row is not None and (row["dem_votes"], row["rep_votes"]) == (130, 240)
    with pytest.raises(ValueError, match="counties give"):
        sp._montana_sheet([r for r in sheet if r[1] != "Lake"], source="x")
    with pytest.raises(ValueError, match="one TOTALS row"):
        sp._montana_sheet(sheet[:-1], source="x")
    renamed = [*sheet[:6], ("UNITED STATES HOUSE, DISTRICT 1", *sheet[6][1:]), *sheet[7:]]
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        sp._montana_sheet(renamed, source="x")


def _clarity(path: Path, rows: list[list[object]]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("summary.csv", _text(rows))
    return path


@pytest.mark.parametrize(
    ("state", "title"),
    [
        ("WV", "U.S. HOUSE OF REPRESENTATIVES, 1st Congressional District"),
        ("SC", "U.S. House of Representatives, District 1"),
    ],
)
def test_clarity_line_numbers_and_percentages(tmp_path: Path, state: str, title: str) -> None:
    path = tmp_path / "summary.zip"
    rows: list[list[object]] = [
        ["line number", "contest name", "choice name", "party name", "total votes", "percent of votes"],
        [1, title, "A", "DEM", 500, "50.00"],
        [2, title, "B", "REP", 400, "40.00"],
        [3, title, "C", "LIB", 100, "10.00"],
        [4, "Governor", "D", "DEM", 9, "100.00"],
    ]
    assert _votes(state, [_clarity(path, rows)]) == (500, 400, 100)
    with pytest.raises(ValueError, match="gap in its line numbers"):
        se.extract(state, [_clarity(path, _without_row(rows, "C"))])
    lost_and_renumbered = [*rows[:3], [3, *rows[4][1:]]]
    with pytest.raises(ValueError, match="percent, printed"):
        se.extract(state, [_clarity(path, lost_and_renumbered)])
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract(state, [_clarity(path, _with(rows, "Governor", "U.S. Representative, 9"))])


def test_ut_counties_must_equal_the_state_block(tmp_path: Path) -> None:
    def item(*votes: int) -> dict:
        who = [("A", "Democratic"), ("B", "Republican"), ("C", "")]
        return {
            "name": "U.S. House District 1",
            "ballotOptions": [
                {"name": n, "politicalParty": p, "voteCount": v} for (n, p), v in zip(who, votes, strict=True)
            ],
        }

    whole = {
        "results": {"ballotItems": [item(30, 50, 3)]},
        "localResults": [{"ballotItems": [item(10, 20, 1)]}, {"ballotItems": [item(20, 30, 2)]}],
    }
    path = tmp_path / "ut.json"

    def read(data: dict) -> tuple[int, int, int]:
        path.write_text(json.dumps(data))
        return _votes("UT", [path])

    assert read(whole) == (30, 50, 3)
    lost_candidate, lost_county, renamed = deepcopy(whole), deepcopy(whole), deepcopy(whole)
    del lost_candidate["results"]["ballotItems"][0]["ballotOptions"][2]
    del lost_county["localResults"][1]
    renamed["results"]["ballotItems"][0]["name"] = "United States House 1"
    for damaged in (lost_candidate, lost_county):
        with pytest.raises(ValueError, match="county results give"):
            read(damaged)
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        read(renamed)


def test_vt_votes_must_equal_ballots_cast(tmp_path: Path) -> None:
    def row(tid: int, d: int, r: int, w: int) -> dict:
        return {
            "tid": tid,
            "tn": f"T{tid}",
            "rc": [{"cn": "A", "pn": "DEM", "vc": d}, {"cn": "B", "pn": "REP/LBRT", "vc": r}],
            "wc": [{"cn": "W", "pn": "", "vc": w}],
            "sc": d + r + w + 3,
            "sv": 1,
            "bv": 2,
        }

    path = tmp_path / "vt.json"

    def read(towns: list[dict], name: str = "REPRESENTATIVE TO CONGRESS") -> tuple[int, int, int]:
        path.write_text(json.dumps({"d": [{"pid": 0, "o": [{"on": name, "cs": towns}]}]}))
        return _votes("VT", [path])

    whole = [row(1, 10, 5, 1), row(2, 20, 6, 0)]
    whole.append({**row(0, 30, 11, 1), "sc": 42 + 6, "sv": 2, "bv": 4})
    assert read(whole) == (30, 11, 1)
    everywhere = deepcopy(whole)
    for town in everywhere:
        del town["rc"][1]  # one candidate lost from the towns and from the state row alike
    with pytest.raises(ValueError, match="votes, spoiled and blank"):
        read(everywhere)
    with pytest.raises(ValueError, match="do not sum to the one state total row"):
        read(whole[1:])
    with pytest.raises(ValueError, match="do not sum to the one state total row"):
        read(whole[:-1])
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        read(whole, "UNITED STATES REPRESENTATIVE")


def test_wy_rows_must_equal_ballots_cast(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    path = tmp_path / "wy.zip"
    names = ["A (D)", "B (R)", "C (L)", "Write-Ins", "Overvotes", "Undervotes"]
    whole: list[list[object]] = [
        [None, "United States Representative", None, None, None, None, None, "Governor"],
        [None, *names, "D (R)"],
        ["Albany", 10, 20, 3, 1, 0, 2, 9],
        ["Big Horn", 1, 30, 0, 0, 1, 0, 9],
        ["Total", 11, 50, 3, 1, 1, 2, 18],
    ]

    def read(rows: list[list[object]]) -> tuple[int, int, int]:
        book = openpyxl.Workbook()
        book.active.title = "Statewide Candidates"
        for row in rows:
            book.active.append(row)
        cast = book.create_sheet("Statewide Total Ballots Cast")
        for row in (["Title"], [None, "Total Ballots Cast"], ["Albany", 36], ["Big Horn", 32], ["Total", 68]):
            cast.append(row)
        raw = io.BytesIO()
        book.save(raw)
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("2026 General Results Summaries.xlsx", raw.getvalue())
        return _votes("WY", [path])

    assert read(whole) == (11, 50, 4)
    with pytest.raises(ValueError, match="votes, over and under votes"):
        read(_without_column(whole, 3))  # one candidate's column
    with pytest.raises(ValueError, match="unexpected columns"):
        read(_without_column(whole, 5))  # the overvotes column
    with pytest.raises(ValueError, match="differ from the ballots cast sheet"):
        read(_without_row(whole, "Big Horn"))
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        read(_with(whole, "Governor", "United States Senate"))
    with pytest.raises(ValueError, match="expected one title row"):
        read(_with(whole, "United States Representative", "U.S. Representative"))


def test_mn_contest_total_and_percentages(tmp_path: Path) -> None:
    path = tmp_path / "ushouse.txt"

    def line(code: str, name: str, party: str, votes: int, share: str) -> list[object]:
        office = "U.S. Representative District 1"
        return ["MN", "", "", "0104", office, "01", code, name, "", "", party, 9, 9, votes, share, 1000]

    rows = [
        line("01", "A", "DFL", 500, "50.00"),
        line("02", "B", "R", 400, "40.00"),
        line("03", "C", "WI", 100, "10.00"),
    ]
    assert _votes("MN", [_table(path, rows, ";")]) == (500, 400, 100)
    with pytest.raises(ValueError, match="candidates give"):
        se.extract("MN", [_table(path, _without_row(rows, "C"), ";")])
    with pytest.raises(ValueError, match="percent, printed"):
        se.extract("MN", [_table(path, _with(_with(rows, 500, 510), 400, 390), ";")])
    with pytest.raises(ValueError, match="expected 16 fields"):
        se.extract("MN", [_table(path, _without_column(rows, 9), ";")])
    renamed = _with(rows, "U.S. Representative District 1", "U.S. House District 1")
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract("MN", [_table(path, renamed, ";")])


def test_la_headings_and_parishes(tmp_path: Path) -> None:
    house = "U. S. Representative -- 1st Congressional District"

    def table(office: str, parishes: int) -> list[list[object]]:
        head: list[object] = ["Office", "Parish", "A (DEM)", "B (REP)", "C (NOPTY)"]
        return [head, *[[office, f"P{i}", 10, 20, 1] for i in range(parishes)]]

    def total(rows: list[list[object]]) -> list[object]:
        return [rows[1][0], "Total", *(sum(int(str(r[j])) for r in rows[1:]) for j in (2, 3, 4))]

    path = tmp_path / "LA_2026GE_ByParish_1.csv"
    rows = table(house, 3)
    assert _votes("LA", [_table(path, rows)]) == (30, 60, 3)
    for damaged in (_with(rows, "Parish", "County"), _with(rows, "C (NOPTY)", "C"), _without_column(rows, 0)):
        with pytest.raises(ValueError, match="expected Office, Parish"):
            se.extract("LA", [_table(path, damaged)])
    for parishes in (3, 1):  # a district may lie in one parish
        rows = table(house, parishes)
        with pytest.raises(ValueError, match="holds the total of all other places"):
            se.extract("LA", [_table(path, [*rows, total(rows)])])
    rows = table(house, 3)
    with pytest.raises(ValueError, match="a parish is repeated"):
        se.extract("LA", [_table(path, _with(rows, "P2", "P1"))])
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract("LA", [_table(path, _with(rows, house, "U. S. Representative, District 1"))])
    assert _votes("LA", [_table(path, table("U. S. Senator", 64))]) == (640, 1280, 64)
    with pytest.raises(ValueError, match="covers 63 of 64 parishes"):
        se.extract("LA", [_table(path, table("U. S. Senator", 63))])


def test_ga_total_row_is_required(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    path = tmp_path / "ga.xlsx"
    rows: list[list[object]] = [
        ["Office Name", "Ballot Name", "Party", "Total"],
        ["US Senate", "A", "Dem", 100],
        ["US Senate", "B", "Rep", 90],
        ["US Senate", "C", "Lib", 5],
        ["US Senate", "Total Votes", None, 195],
    ]

    def read(table: list[list[object]]) -> tuple[int, int, int]:
        book = openpyxl.Workbook()
        book.active.title = "Total Votes"
        for row in table:
            book.active.append(row)
        book.save(path)
        return _votes("GA", [path])

    assert read(rows) == (100, 90, 5)
    for lost in ("C", "Total Votes"):
        with pytest.raises(ValueError, match="do not sum to Total Votes"):
            read(_without_row(rows, lost))
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        read(_with(rows, "US Senate", "US Senator"))


def test_va_every_candidate_in_every_precinct(tmp_path: Path) -> None:
    path = tmp_path / "va.csv"
    office = "Member, House of Representatives (1st District)"
    head: list[object] = "OfficeTitle LocalityCode PrecinctId CandidateName Party".split()
    rows: list[list[object]] = [[*head, "TOTAL_VOTES", "WriteInVote"]]
    for precinct, dem in (("p1", 10), ("p2", 15)):
        rows += [
            [office, "001", precinct, "A", "Democratic", dem, 0],
            [office, "001", precinct, "B", "Republican", 20, 0],
            [office, "001", precinct, "WRITE IN VOTES", "", 0, 1],
        ]
    assert _votes("VA", [_table(path, rows)]) == (25, 40, 2)
    total: list[list[object]] = [
        [office, "TOTAL", "TOTAL", "A", "Democratic", 25, 0],
        [office, "TOTAL", "TOTAL", "B", "Republican", 40, 0],
        [office, "TOTAL", "TOTAL", "WRITE IN VOTES", "", 0, 2],
    ]
    with pytest.raises(ValueError, match="holds the total of all other places"):
        se.extract("VA", [_table(path, rows + total)])
    with pytest.raises(ValueError, match="lists 2 of the 3 candidates"):
        se.extract("VA", [_table(path, rows[:-2] + rows[-1:])])
    with pytest.raises(ValueError, match="not a whole number"):
        se.extract("VA", [_table(path, _with(rows, 20, ""))])
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract("VA", [_table(path, _with(rows, office, "Member, House of Representatives (District 1)"))])


def test_pa_methods_and_counties(tmp_path: Path) -> None:
    path = tmp_path / "pa.csv"
    head: list[object] = ["Office Name", "District Name", "County Name", "Candidate Name", "Party Name"]
    rows: list[list[object]] = [[*head, "Votes", "Election Day Votes", "Mail Votes", "Provisional Votes"]]
    for i in range(67):
        rows += [
            ["Representative in Congress", "1st Congressional District", f"C{i}", name, party, *votes]
            for name, party, *votes in (
                ("A", "Democratic", "1,006", "1,000", 5, 1),
                ("B", "Republican", 900, 890, 9, 1),
            )
        ]
    assert _votes("PA", [_table(path, rows)]) == (67402, 60300, 0)
    with pytest.raises(ValueError, match="lists 1 of the 2 candidates"):
        se.extract("PA", [_table(path, rows[:-1])])
    with pytest.raises(ValueError, match="does not cover all 67 counties"):
        se.extract("PA", [_table(path, _without_row(rows, "C5"))])
    with pytest.raises(ValueError, match="differ from the vote methods"):
        se.extract("PA", [_table(path, _with(rows, 890, 889))])
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract("PA", [_table(path, _with(rows, "Representative in Congress", "United States House"))])


def test_ar_choices_counties_and_contest_total(tmp_path: Path) -> None:
    def votes(a: int, b: int, w: int) -> dict:
        return {
            "choices": [
                {"choiceID": "1", "partyID": "d", "totalVotes": a},
                {"choiceID": "2", "partyID": "r", "totalVotes": b},
            ],
            "writeInChoices": [{"choiceID": "3", "totalVotes": w}],
        }

    contest = {**votes(30, 50, 2), "totalVotes": 82}
    contest["locations"] = {"01": votes(10, 20, 1), "02": votes(20, 30, 1)}
    names = {"1": {"name": "DEM A"}, "2": {"name": "REP B"}, "3": {"name": "Write-in C"}}
    parties = {"d": {"partyName": "Democratic"}, "r": {"partyName": "Republican"}}

    def read(contest: dict, title: str = "U.S. Senate", parties: dict = parties) -> tuple[int, int, int]:
        content = {
            "contestlist": {"contests": {"9": {"contestName": title, "choices": names}}},
            "electioninfo": {"parties": parties},
            "federal_results": {"contests": {"9": contest}},
        }
        for kind, body in content.items():
            (tmp_path / f"AR_{kind}.json").write_text(json.dumps({"response": body}))
        return _votes("AR", sorted(tmp_path.glob("AR_*.json")))

    assert read(contest) == (30, 50, 2)
    lost_candidate, lost_county, lost_everywhere = (deepcopy(contest) for _ in range(3))
    del lost_candidate["choices"][1]
    del lost_county["locations"]["02"]
    for block in (lost_everywhere, *lost_everywhere["locations"].values()):
        del block["writeInChoices"]
    with pytest.raises(ValueError, match="counties give"):
        read(lost_county)
    for damaged in (lost_candidate, lost_everywhere):
        with pytest.raises(ValueError, match="listed choices give"):
            read(damaged)
    with pytest.raises(ValueError, match="choices give 82"):
        read({**contest, "totalVotes": 90})
    with pytest.raises(ValueError, match="unknown party code for a REP candidate"):
        read(contest, parties={"d": parties["d"]})
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        read(contest, title="U.S. Senator")


def test_de_methods_and_percentages(tmp_path: Path) -> None:
    path = tmp_path / "de.csv"
    head: list[object] = ["office", "candidatename", "partyname", "electiondate", *sp._DE_METHODS]
    office = "Representative In Congress"
    rows: list[list[object]] = [
        [*head, "totalvotessum", "totalvotespercentage"],
        [office, "A", "Democratic Party", "2026-11-03", 400, 50, 50, 500, "50.0000"],
        [office, "B", "Republican Party", "2026-11-03", 300, 50, 50, 400, "40.0000"],
        [office, "C", "Libertarian Party", "2026-11-03", 80, 10, 10, 100, "10.0000"],
    ]
    assert _votes("DE", [_table(path, rows)]) == (500, 400, 100)
    with pytest.raises(ValueError, match="percent, printed"):
        se.extract("DE", [_table(path, _without_row(rows, "C"))])
    with pytest.raises(ValueError, match="differ from the sum of the vote methods"):
        se.extract("DE", [_table(path, _with(rows, 500, 501))])
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract("DE", [_table(path, _with(rows, office, "U.S. House"))])


def test_in_every_candidate_in_every_place(tmp_path: Path) -> None:
    path = tmp_path / "in.csv"
    office = "United States Representative, First District"
    head: list[object] = ["ReportingCountyName", "DataEntryJurisdictionName", "DataEntryLevelName", "Office"]
    rows: list[list[object]] = [[*head, "NameonBallot", "PoliticalParty", "Winner", "TotalVotes"]]
    for place, rep in (("P1", 11), ("P2", 12)):
        rows += [
            ["Lake", place, "Precinct", office, "A", "Democratic", "Yes", 20],
            ["Lake", place, "Precinct", office, "B", "Republican", "No", rep],
        ]
    assert _votes("IN", [_table(path, rows)]) == (40, 23, 0)
    total: list[list[object]] = [
        ["Lake", "TOTAL", "Precinct", office, "A", "Democratic", "Yes", 40],
        ["Lake", "TOTAL", "Precinct", office, "B", "Republican", "No", 23],
    ]
    with pytest.raises(ValueError, match="holds the total of all other places"):
        se.extract("IN", [_table(path, rows + total)])
    with pytest.raises(ValueError, match="a county mixes"):
        se.extract("IN", [_table(path, rows + _with(total, "Precinct", "County"))])
    with pytest.raises(ValueError, match="lists 1 of the 2 candidates"):
        se.extract("IN", [_table(path, rows[:-1])])
    with pytest.raises(ValueError, match="printed winner"):
        se.extract("IN", [_table(path, _with(rows, 20, 2))])
    with pytest.raises(ValueError, match="listed twice in one place"):
        se.extract("IN", [_table(path, [*rows, [*rows[1][:-1], 5]])])
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract("IN", [_table(path, _with(rows, office, "US Representative, First District"))])


def _hawaii_rows() -> list[list[object]]:
    other: list[object] = [
        f"{way} {k} Votes" for k in ("Blank", "Over", "Invalid") for way in ("Mail", "In-Person")
    ]
    rows: list[list[object]] = [
        [
            "#Contest ID",
            "Contest Title",
            *other,
            "Candidate Name",
            "Mail Votes",
            "In-Person Votes",
            "Total Votes",
        ]
    ]
    contests: dict[str, tuple[int, list[tuple[str, int]]]] = {
        "U.S. Representative, Dist I": (4, [("(D) A", 60), ("(R) B", 30), ("(L) C", 6)]),
        "U.S. Representative, Dist II": (0, [("(D) D", 70), ("(R) E", 30)]),
        "Governor and Lieutenant Governor": (10, [("(D) F", 100), ("(R) G", 90)]),
    }
    for number, (title, (blank, choices)) in enumerate(contests.items(), 1):
        rows += [[number, title, blank, 0, 0, 0, 0, 0, name, votes - 5, 5, votes] for name, votes in choices]
    return rows


def test_hi_votes_must_make_up_the_ballots_cast(tmp_path: Path) -> None:
    path = tmp_path / "summary.txt"
    rows = _hawaii_rows()
    first, second = se.extract("HI", [_table(path, rows, "\t")]).to_dict(orient="records")
    assert (first["dem_votes"], first["rep_votes"], first["other_votes"]) == (60, 30, 6)
    assert (second["dem_votes"], second["rep_votes"], second["other_votes"]) == (70, 30, 0)
    for lost in ("(L) C", "(R) E"):
        with pytest.raises(ValueError, match="ballots cast in the two House districts"):
            se.extract("HI", [_table(path, _without_row(rows, lost), "\t")])
    with pytest.raises(ValueError, match="differs from mail and in-person votes"):
        se.extract("HI", [_table(path, _with(rows, 96 - 36, 61), "\t")])
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract(
            "HI", [_table(path, _with(rows, "U.S. Representative, Dist II", "U.S. House, Dist II"), "\t")]
        )


def test_fl_every_candidate_in_every_county(tmp_path: Path) -> None:
    path = tmp_path / "fl.txt"
    head: list[object] = "ElectionDate PartyCode RaceCode RaceName CountyCode Juris1num".split()
    title = "United States Representative District 3"
    rows: list[list[object]] = [[*head, "CanNameLast", "CanNameFirst", "CanNameMiddle", "CanVotes"]]

    def county(code: str, dem: int, rep: int, npa: int) -> list[list[object]]:
        return [
            ["11/03/2026", party, "USR", title, code, "003", last, "X", "", votes]
            for party, last, votes in (("DEM", "A", dem), ("REP", "B", rep), ("NPA", "C", npa))
        ]

    rows += county("ALA", 10, 20, 1) + county("BAK", 15, 20, 1)
    assert _votes("FL", [_table(path, rows, "\t")]) == (25, 40, 2)
    with pytest.raises(ValueError, match="holds the total of all other places"):
        se.extract("FL", [_table(path, rows + county("TOT", 25, 40, 2), "\t")])
    with pytest.raises(ValueError, match="lists 2 of the 3 candidates"):
        se.extract("FL", [_table(path, rows[:-1], "\t")])
    only_one = _without_row(_without_row(rows, "B"), "C")
    with pytest.raises(ValueError, match="a candidate or a county is missing"):
        se.extract("FL", [_table(path, only_one, "\t")])
    senate = _with(_with(_with(rows, "USR", "USS"), "003", " "), title, "United States Senator")
    with pytest.raises(ValueError, match="a candidate or a county is missing"):
        se.extract("FL", [_table(path, senate, "\t")])  # 2 of 67 counties
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        se.extract("FL", [_table(path, _with(rows, "USR", "CON"), "\t")])


def test_nc_every_vote_line_must_have_been_read() -> None:
    """The abstract's own reader depends on the spacing of names; this check does not."""
    import pandas as pd

    lines = [
        "US HOUSE OF REPRESENTATIVES DISTRICT 01   A Name  DEM   100  50  20  25  5",
        "                                          B Name  REP    90  40  20  25  5",
        "                                          C  Name LIB     3   3   0   0  0",
        "NC GOVERNOR                               D Name  DEM   999 999   0   0  0",
    ]
    races = pd.DataFrame(
        [{"office": "us_house", "district_num": 1, "dem_votes": 100, "rep_votes": 90, "other_votes": 3}]
    )
    sp._check_nc_abstract(lines, races)
    with pytest.raises(ValueError, match="the candidates read give"):
        sp._check_nc_abstract(lines, races.assign(other_votes=0))
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        sp._check_nc_abstract([lines[0].replace("DISTRICT 01", "DIST. 1    ")], races)


def test_presidential_and_special_contests_are_passed_over() -> None:
    passed: Callable[[str, object], None] = sp._pass_over
    for title in (
        "President of the United States",
        "U.S. Senate (Unexpired Term)",
        "Governor",
        "US PRESIDENT",
    ):
        passed("XX", title)
    for title in (
        "U.S. Representative, 9",
        "UNITED STATES SENATE",
        "Representative in Congress",
        "US Senator",
    ):
        with pytest.raises(ValueError, match="unrecognized federal contest"):
            passed("XX", title)

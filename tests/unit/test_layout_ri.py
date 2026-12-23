"""Rhode Island: the Summary Results Report in its 2024 and 2026 wording, and the results
application's files (small synthetic files, no network, no real names)."""

import copy
import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ri

# --------------------------------------------------------------------------- the report PDF

Votes = tuple[int, int, int]  # on election day, early in person, by mail
Candidates = dict[str, Votes]
WAYS = ("Election", "Early Voting", "Mail Ballots")
ORDER_2024, ORDER_2026 = (0, 2, 1), (0, 1, 2)

SENATE, HOUSE_1, HOUSE_2 = (
    "Senator in Congress",
    "Representative in Congress District 1",
    "Representative in Congress District 2",
)
BALLOTS: dict[str, tuple[str, Candidates]] = {
    "2024": (
        "November 5, 2024",
        {"DEM Dee Em": (0, 0, 0), "REP Arr Ee": (0, 0, 0), "Ind Eye N. Dee": (0, 0, 0)},
    ),
    "2026": (
        "November 3, 2026",
        {"Dee Em (DEM)": (0, 0, 0), "Arr Ee (REP)": (0, 0, 0), "Eye N. Dee (Ind)": (0, 0, 0)},
    ),
}


def line(label: str, votes: Votes, order: Sequence[int], total: int | None = None) -> str:
    """A printed line. The percentage is not read, so every line of these reports prints 1.00%."""
    shown = [sum(votes) if total is None else total, *(votes[i] for i in order)]
    first, *ways = (f"{count:,}" for count in shown)
    return f"{label:<40}{first:>12}      1.00%" + "".join(f"{way:>14}" for way in ways)


def added(*rows: Votes) -> Votes:
    first, early, mail = (sum(column) for column in zip(*rows, strict=True))
    return first, early, mail


def contest(
    name: str,
    candidates: Candidates,
    write_ins: Votes = (1, 0, 0),
    over: Votes = (0, 0, 0),
    under: Votes = (0, 0, 0),
    order: Sequence[int] = ORDER_2026,
) -> list[str]:
    cast = added(*candidates.values(), write_ins)
    return [
        name,
        "Vote For 1",
        "",
        " " * 45 + "TOTAL        VOTE %      " + "   ".join(WAYS[i] for i in order),
        " " * 70 + "Day",
        *(line(label, votes, order) for label, votes in candidates.items()),
        line("Write-In Totals", write_ins, order),
        line("Total Votes Cast", cast, order),
        line("  Overvotes", over, order),
        line("  Undervotes", under, order),
        line("  Contest Totals", added(cast, over, under), order),
        "  Precincts Reporting       3 of 4",
    ]


def federal(wording: str = "2026", order: Sequence[int] = ORDER_2026) -> list[list[str]]:
    dem, rep, ind = BALLOTS[wording][1]
    return [
        contest(
            SENATE,
            {dem: (1000, 500, 300), rep: (900, 200, 100), ind: (10, 5, 5)},
            (4, 2, 1),
            (3, 0, 0),
            (83, 93, 94),
            order,
        ),
        contest(
            HOUSE_1,
            {dem: (600, 300, 200), rep: (300, 90, 40), ind: (9, 0, 1)},
            (2, 1, 0),
            (1, 0, 0),
            (88, 9, 59),
            order,
        ),
        contest(
            HOUSE_2, {rep: (550, 150, 60), dem: (400, 200, 90)}, (5, 0, 0), (0, 1, 0), (45, 49, 50), order
        ),
    ]


def assembly(order: Sequence[int] = ORDER_2026) -> list[list[str]]:
    seats = [("Senator", n) for n in range(1, 39)] + [("Representative", n) for n in range(1, 76)]
    # The last of the 113 breaks the arithmetic: contests for state offices are not read.
    blocks = [contest(f"{office} in General Assembly District {n}", {"X": (1, 1, 1)}) for office, n in seats]
    return [*blocks[:-1], [text.replace("Overvotes", "Overvotes, not added up") for text in blocks[-1]]]


STATISTICS = [
    " STATISTICS",
    " " * 45 + "TOTAL        Election     Early Voting   Mail Ballots",
    " " * 58 + "Day",
    "Election Day Precincts Reporting        3 of 4             3              0              0",
    "Registered Voters - Total                                          9,000",
    "Voter Turnout - Total                                              50.00%",
]
QUESTIONS = [
    contest("7. TOWN REPRESENTATION ON THE SCHOOL COMMITTEE", {"Approve": (5, 0, 0), "Reject": (4, 0, 0)}),
    ["Town Council", *contest("TOWN OF SOMEWHERE", {"Wye": (5, 0, 0)})],
]


def report(
    contests: Sequence[Sequence[str]],
    *,
    day: str = "November 3, 2026",
    place: str = "",
    status: str = "OFFICIAL",
    pages: int = 3,
) -> list[list[str]]:
    """The contests over ``pages`` pages after the page of statistics, cut without regard to where
    a contest ends."""
    text = [ln for block in contests for ln in block]
    size = -(-len(text) // pages)
    bodies = [STATISTICS, *(text[i : i + size] for i in range(0, len(text), size))]
    return [
        [
            f"Summary Results Report          {status} RESULTS",
            f"General Election {day[-4:]}          {place}".rstrip(),
            f"{day}                    State of Rhode Island",
            "",
            *body,
            "",
            f"Election Summary - 12/01/{day[-4:]} 09:30AM          Page {n} of {len(bodies)}",
        ]
        for n, body in enumerate(bodies, start=1)
    ]


def whole(contests: Sequence[Sequence[str]] | None = None, **heading: Any) -> list[list[str]]:
    """A statewide report: the federal contests given (or the usual three) and all the others."""
    return report([*(federal() if contests is None else contests), *assembly(), *QUESTIONS], **heading)


def swapped(index: int, old: str, new: str, *, block: int = 0) -> list[list[str]]:
    """The three federal contests with one line of one of them changed."""
    contests = federal()
    assert contests[block][index].count(old) == 1
    contests[block][index] = contests[block][index].replace(old, new)
    return contests


def votes_of(frame: Any) -> list[tuple[int, int, int, str]]:
    columns = ["dem_votes", "rep_votes", "other_votes", "winner_party"]
    ordered = frame.sort_values(["office", "district_num"])
    return [tuple(row) for row in ordered[columns].itertuples(index=False)]


FIGURES = [
    (1100, 430, 13, "DEMOCRAT"),  # District 1: independent 10 + write-ins 3
    (690, 760, 5, "REPUBLICAN"),
    (1800, 1200, 27, "DEMOCRAT"),  # Senate: independent 20 + write-ins 7
]


@pytest.mark.parametrize(("wording", "order"), [("2024", ORDER_2024), ("2026", ORDER_2026)])
def test_both_wordings_of_the_report_give_the_same_votes(wording: str, order: Sequence[int]) -> None:
    pages = whole(federal(wording, order), day=BALLOTS[wording][0])
    races = ri.report_races(pages, source="report.pdf")
    assert votes_of(races) == FIGURES
    assert set(races["state_po"]) == {"RI"}


@pytest.mark.parametrize("pages", [1, 40, 173])
def test_a_contest_may_run_on_to_the_next_page(pages: int) -> None:
    assert votes_of(ri.report_races(whole(pages=pages))) == FIGURES


def test_a_city_or_towns_own_report_is_refused() -> None:
    with pytest.raises(ValueError, match="page 1: the heading names 'Somewhere'; this is the report of one"):
        ri.report_races(whole(place="Somewhere"), source="x")
    # Without its name in the heading the state districts still give it away, both House contests or not.
    one_city = [*federal(), *assembly()[:9], *QUESTIONS]
    with pytest.raises(ValueError, match="x: lists 9 of the 113 General Assembly districts"):
        ri.report_races(report(one_city), source="x")


@pytest.mark.parametrize(
    "name",
    [
        "Senator in Congress (unexpired term)",
        "Representative in Congress District 1 - Special",
        "Representative in Congress District 3",
        "Representative in Congress",
        "United States Senator",
        "U.S. House District 1",
        "SENATOR",
    ],
)
def test_any_other_wording_of_a_federal_contest_is_refused(name: str) -> None:
    extra = contest(name, {"Dee Em (DEM)": (5, 0, 0)})
    with pytest.raises(ValueError, match="unrecognised federal contest"):
        ri.report_races(whole([*federal(), extra]))


def test_a_term_printed_on_a_line_of_its_own_is_part_of_the_name() -> None:
    first, *others = federal()
    with pytest.raises(ValueError, match="'Senator in Congress For an unexpired term'"):
        ri.report_races(whole([[first[0], "For an unexpired term", *first[1:]], *others]))


def test_the_contests_must_be_those_of_a_whole_state() -> None:
    senate, first, second = federal()
    with pytest.raises(ValueError, match="are not those of a 2026 election"):
        ri.report_races(whole([senate, first]))
    with pytest.raises(ValueError, match="are not those of a 2026 election"):
        ri.report_races(whole([first, second]))
    with pytest.raises(ValueError, match="'Senator in Congress' is listed twice"):
        ri.report_races(whole([senate, senate, first, second]))
    twice = [*federal(), *assembly(), assembly()[0]]
    with pytest.raises(ValueError, match="or one of them twice"):
        ri.report_races(report(twice))
    # Neither Senate seat is up in 2028.
    day = "November 7, 2028"
    assert votes_of(ri.report_races(whole([first, second], day=day))) == FIGURES[:2]
    with pytest.raises(ValueError, match="are not those of a 2028 election"):
        ri.report_races(whole(day=day))


# Lines of a contest: 0 name, 1 Vote For, 3 and 4 headings, 5 to 7 candidates, 8 write-ins,
# 9 votes cast, 10 overvotes, 11 undervotes, 12 contest totals.
@pytest.mark.parametrize(
    ("index", "old", "new", "message"),
    [
        (5, "1,800", "1,801", "the ways of voting do not add up to the total for 'Dee Em \\(DEM\\)'"),
        (5, "1,000", "1,OOO", "cannot read the line"),
        (5, "1.00%", "", "cannot read the line"),
        (1, "For 1", "For 2", "'Vote For 2', expected 'Vote For 1'"),
        (3, "Mail Ballots", "Provisional", "the columns are not TOTAL, VOTE % and the three ways"),
        (4, "Day", "Night", "the columns are not TOTAL, VOTE % and the three ways"),
        (8, "Write-In Totals", "Scattering", "expected candidates, each once, and then Write-In Totals"),
        (6, "Arr Ee (REP)", "Dee Em (DEM)", "expected candidates, each once"),
        (6, "(REP)", "(XYZ)", "without a known party code in the same place"),
        (6, "Arr Ee (REP)", "REP Arr Ee", "without a known party code in the same place"),
        (6, "(REP)", "", "without a known party code in the same place"),
    ],
)
def test_a_line_that_is_not_as_expected_is_refused(index: int, old: str, new: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ri.report_races(whole(swapped(index, old, new)))


@pytest.mark.parametrize(
    ("index", "votes", "message"),
    [
        (6, (899, 200, 100), "candidates and write-ins do not add up to Total Votes Cast"),
        (6, (899, 201, 100), "candidates and write-ins do not add up to Total Votes Cast"),
        (11, (84, 93, 94), "votes cast, overvotes and undervotes do not add up to Contest Totals"),
    ],
)
def test_the_contest_must_add_up_column_by_column(index: int, votes: Votes, message: str) -> None:
    contests = federal()
    label = " ".join(contests[0][index].split()[:3]) if index == 6 else "Undervotes"
    contests[0][index] = line(label, votes, ORDER_2026)
    with pytest.raises(ValueError, match=message):
        ri.report_races(whole(contests))


def test_the_house_districts_must_add_up_to_the_senate() -> None:
    senate, first, _ = federal()
    short = contest(HOUSE_2, {"Dee Em (DEM)": (400, 200, 90)}, under=(599, 199, 110))
    with pytest.raises(ValueError, match="House districts' Contest Totals do not add up to the Senate's"):
        ri.report_races(whole([senate, first, short]))


def test_a_contest_without_votes_is_refused() -> None:
    _, *house = federal()
    empty = contest(SENATE, {"Dee Em (DEM)": (0, 0, 0)}, (0, 0, 0), under=(2000, 800, 500))
    with pytest.raises(ValueError, match="'Senator in Congress': no votes"):
        ri.report_races(whole([empty, *house]))


def _edited(change: Callable[[list[list[str]]], object]) -> list[list[str]]:
    pages = whole()
    change(pages)
    return pages


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda p: p.pop(), "page 1: the last line does not say Page 1 of 3"),
        (lambda p: p.pop(1), "page 1: the last line does not say Page 1 of 3"),
        (lambda p: p.insert(2, p.pop(1)), "page 2: the last line does not say Page 2 of 4"),
        (lambda p: p[2].pop(), "page 3: the last line does not say Page 3 of 4"),
        (
            lambda p: p[2].append(p[2].pop().replace("09:30AM", "10:15AM")),
            "pages of more than one report",
        ),
        (lambda p: p.__setitem__(1, whole(status="UNOFFICIAL")[1]), "pages of more than one report"),
        (lambda p: p[1].pop(0), "page 2: not headed as Rhode Island's Summary Results Report"),
        (lambda p: p[1].clear(), "page 2: not headed as Rhode Island's Summary Results Report"),
        (lambda p: p[3].pop(-3), "the last contest has no 'Precincts Reporting' line"),
        (
            lambda p: p[1].pop(next(i for i, text in enumerate(p[1]) if "Precincts" in text)),
            "'Vote For 1' does not follow the name of a contest",
        ),
    ],
)
def test_the_pages_must_be_one_complete_report(
    change: Callable[[list[list[str]]], object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        ri.report_races(_edited(change))


def test_a_file_without_pages_is_refused() -> None:
    with pytest.raises(ValueError, match="no pages"):
        ri.report_races([])


@pytest.mark.parametrize(
    ("day", "message"),
    [
        ("September 8, 2026", "2026-09-08 is not a November general election day"),
        ("November 10, 2026", "2026-11-10 is not a November general election day"),
        ("November 2, 2027", "2027-11-02 is not a November general election day"),
        ("November 31, 2026", "'November 31, 2026' is not a date"),
    ],
)
def test_the_report_must_be_of_a_november_general_election(day: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ri.report_races(whole(day=day))


def test_the_year_must_be_the_same_in_both_heading_lines() -> None:
    pages = [[text.replace("General Election 2026", "General Election 2024") for text in p] for p in whole()]
    with pytest.raises(ValueError, match="headed General Election 2024 and November 3, 2026"):
        ri.report_races(pages)


def _pdf(path: Path, pages: Sequence[Sequence[str]]) -> Path:
    """A minimal PDF in a fixed-width font. The words of a line are drawn one by one where they
    stand, the last column first, as the state's file does."""
    kids = " ".join(f"{4 + 2 * n} 0 R" for n in range(len(pages)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>",
    ]
    for n, lines in enumerate(pages):
        height = 12 * len(lines) + 40
        runs = []
        for k, text in enumerate(lines):
            cells, start = [], 0
            for cell in text.split("  "):
                if cell.strip():
                    lead = len(cell) - len(cell.lstrip())
                    cells.append((start + lead, cell.strip()))
                start += len(cell) + 2
            for x, cell in reversed(cells):
                shown = cell.replace("(", r"\(").replace(")", r"\)")
                runs.append(f"BT /F1 10 Tf 1 0 0 1 {20 + 6 * x} {height - 20 - 12 * k} Tm ({shown}) Tj ET")
        stream = "\n".join(runs).encode()
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 800 {height}] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * n} 0 R >>".encode()
        )
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
    body, offsets = b"%PDF-1.4\n", []
    for number, content in enumerate(objects, start=1):
        offsets.append(len(body))
        body += b"%d 0 obj\n%s\nendobj\n" % (number, content)
    xref = b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    xref += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    trailer = b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, len(body))
    path.write_bytes(body + xref + trailer)
    return path


def test_the_registered_readers_take_the_pdf(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Two state districts instead of 113 keep the drawn pages few.
    monkeypatch.setattr(ri, "_ASSEMBLY_SEATS", [("Senator", 1), ("Senator", 2)])
    state = assembly()[:2]
    earlier = report([*federal("2024", ORDER_2024), *state], day="November 5, 2024")
    first = _pdf(tmp_path / "earlier.pdf", earlier)
    assert votes_of(se.extract("RI", [first])) == FIGURES
    assert se.printed_facts("RI", [first]) == {"election_years": {2024}, "label": "official"}
    second = _pdf(tmp_path / "later.pdf", report([*federal(), *state], status="UNOFFICIAL"))
    assert votes_of(se.extract("RI", [second])) == FIGURES
    assert se.printed_facts("RI", [second]) == {"election_years": {2026}, "label": "unofficial"}
    city = _pdf(tmp_path / "city.pdf", report([*federal(), *state], place="Somewhere"))
    for read in (se.extract, se.printed_facts):
        with pytest.raises(ValueError, match="the report of one city or town"):
            read("RI", [city])
        with pytest.raises(ValueError, match="expected the one Summary Results Report PDF"):
            read("RI", [first, second])


@pytest.mark.parametrize("content", [b"", b"County,Votes\n", b"%PDF-1.7\n1 0 obj\n"])
def test_a_file_that_is_not_a_readable_pdf_is_refused(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "report.pdf"
    path.write_bytes(content)
    for read in (se.extract, se.printed_facts):
        with pytest.raises(ValueError, match="report.pdf: not a readable PDF"):
            read("RI", [path])


# --------------------------------------------------------------------------- the results application

AS_OF = "2026-11-25T15:00:00Z"
PARTIES = {"DEM": "DEMOCRAT", "REP": "REPUBLICAN", "Ind": "Independent"}
GROUPS = ("Election Day", "Early Voting", "Mail Ballots")


def english(text: str) -> list[dict[str, str]]:
    return [{"languageId": "es", "text": "otro"}, {"languageId": "en", "text": text}]


def option(name: str, votes: Votes) -> dict[str, Any]:
    """A candidate ``Name (CODE)``, or the write-in line, whose party record is empty."""
    code = name[name.index("(") + 1 : -1] if "(" in name else None
    return {
        "id": f"option {name}",
        "name": english(name),
        "voteCount": sum(votes),
        "party": {"abbreviation": code, "name": english(PARTIES[code]) if code else None, "color": "#999999"},
        "groupResults": [
            {"groupName": english(group), "voteCount": n} for group, n in zip(GROUPS, votes, strict=True)
        ],
        "isWriteIn": code is None,
    }


def item(name: str, candidates: Candidates, *, units: int = 2, group: str = "g-other") -> dict[str, Any]:
    return {
        "id": f"item {name}",
        "name": english(name),
        "voteFor": english("Vote for 1"),
        "reportingStatus": {"reportingUnits": units, "totalUnits": units, "asOf": AS_OF},
        "voteTotal": sum(added(*candidates.values())),
        "contestGroupId": group,
        "contestType": "Candidate",
        "summaryResults": {"ballotOptions": [option(*pair) for pair in candidates.items()]},
    }


TOWNS: dict[str, dict[str, Candidates]] = {
    SENATE: {
        "Here": {
            "Dee Em (DEM)": (600, 400, 200),
            "Arr Ee (REP)": (500, 100, 50),
            "Eye (Ind)": (10, 5, 5),
            "Write-in": (3, 1, 0),
        },
        "Federal": {
            "Dee Em (DEM)": (400, 100, 100),
            "Arr Ee (REP)": (400, 100, 50),
            "Eye (Ind)": (0, 0, 0),
            "Write-in": (1, 1, 1),
        },
    },
    HOUSE_1: {
        "Here": {
            "Dee Em (DEM)": (500, 200, 100),
            "Arr Ee (REP)": (300, 50, 30),
            "Eye (Ind)": (9, 0, 1),
            "Write-in": (2, 1, 0),
        },
        "Federal": {
            "Dee Em (DEM)": (100, 100, 100),
            "Arr Ee (REP)": (0, 40, 10),
            "Eye (Ind)": (0, 0, 0),
            "Write-in": (0, 0, 0),
        },
    },
    HOUSE_2: {
        "Here": {"Arr Ee (REP)": (550, 100, 60), "Dee Em (DEM)": (400, 200, 40), "Write-in": (4, 0, 0)},
        "There": {"Arr Ee (REP)": (0, 50, 0), "Dee Em (DEM)": (0, 0, 50), "Write-in": (1, 0, 0)},
    },
}


def statewide(name: str) -> Candidates:
    towns = TOWNS[name].values()
    return {who: added(*(town[who] for town in towns)) for who in next(iter(towns))}


def detail(name: str) -> dict[str, Any]:
    """One contest by city and town."""
    rows = [
        {
            "locality": {"name": english(town)},
            "voteTotal": sum(added(*votes.values())),
            "ballotOptions": [option(*pair) for pair in votes.items()],
        }
        for town, votes in TOWNS[name].items()
    ]
    return {**item(name, statewide(name)), "breakdownResults": rows, "breakdownResultCount": len(rows)}


def contest_list() -> dict[str, Any]:
    seats = [("Senator", n) for n in range(1, 39)] + [("Representative", n) for n in range(1, 76)]
    data = [
        *(item(name, statewide(name), group="g-federal") for name in TOWNS),
        *(item(f"{office} in General Assembly District {n}", {"Write-in": (1, 0, 0)}) for office, n in seats),
        {
            **item("Somewhere: 7. TOWN REPRESENTATION", {"Write-in": (1, 0, 0)}),
            "contestType": "BallotMeasure",
        },
    ]
    return {"data": data, "limit": 0, "offset": 0, "totalRecordCount": len(data)}


def election_record(**changes: Any) -> dict[str, Any]:
    return {
        "name": english("Statewide General Election"),
        "electionDate": "2026-11-03",
        "isPrimary": False,
        "isProduction": True,
        "isOfficialResults": True,
        "asOf": AS_OF,
        "contestGroups": [
            {"id": "g-federal", "groupHeading": english("Federal")},
            {"id": "g-other", "groupHeading": english("Other Contests")},
        ],
        **changes,
    }


APPLICATION = [
    (1100, 430, 13, "DEMOCRAT"),
    (690, 760, 5, "REPUBLICAN"),
    (1800, 1200, 27, "DEMOCRAT"),
]


def _files(folder: Path, *payloads: object) -> list[Path]:
    paths = [folder / f"{n}.json" for n in range(len(payloads))]
    for path, payload in zip(paths, payloads, strict=True):
        path.write_text(json.dumps(payload))
    return paths


def test_the_contest_list_is_read_with_its_election_record(tmp_path: Path) -> None:
    paths = _files(tmp_path, contest_list(), election_record())
    out = se.extract("RI", paths)
    assert votes_of(out) == APPLICATION
    assert set(out["state_po"]) == {"RI"}
    assert se.printed_facts("RI", paths) == {"election_years": {2026}, "label": "official"}


def test_the_files_by_city_and_town_may_be_given_too(tmp_path: Path) -> None:
    details = [detail(name) for name in TOWNS]
    paths = _files(tmp_path, contest_list(), election_record(isOfficialResults=False), *details)
    assert votes_of(se.extract("RI", paths)) == APPLICATION
    assert se.printed_facts("RI", paths) == {"election_years": {2026}, "label": "unofficial"}


@pytest.mark.parametrize("status", [None, "", 1])
def test_a_record_without_a_status_is_refused_not_left_unlabelled(status: object, tmp_path: Path) -> None:
    # Without a label the capture would have nothing to hold the recorded status against.
    paths = _files(tmp_path, contest_list(), election_record(isOfficialResults=status))
    with pytest.raises(ValueError, match="does not say whether the results are official"):
        se.printed_facts("RI", paths)


def test_the_application_files_must_be_one_list_and_one_record(tmp_path: Path) -> None:
    contests, record, other = _files(tmp_path, contest_list(), election_record(), {"parties": []})
    with pytest.raises(ValueError, match="got 1 contest lists and no election record"):
        se.extract("RI", [contests])
    with pytest.raises(ValueError, match="got 0 contest lists and one election record"):
        se.extract("RI", [record])
    with pytest.raises(ValueError, match="got 2 contest lists and one election record"):
        se.extract("RI", [contests, contests, record])
    # The contest list says nothing about the election: without its record there are no facts.
    assert se.printed_facts("RI", [contests]) == {}
    pdf = _pdf(tmp_path / "report.pdf", report(federal()))
    for read in (se.extract, se.printed_facts):
        with pytest.raises(ValueError, match="2 election records, expected one"):
            read("RI", [contests, record, record])
        with pytest.raises(ValueError, match="2.json: not a file of the results application"):
            read("RI", [contests, record, other])
        with pytest.raises(
            ValueError, match="or the results application's JSON files alone; got report.pdf, "
        ):
            read("RI", [pdf, contests, record])
        with pytest.raises(ValueError, match="got no file"):
            read("RI", [])


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"name": english("Senate District 4 Special")}, "is not the Statewide General Election"),
        ({"isPrimary": True}, "is not the Statewide General Election"),
        ({"isProduction": False}, "not marked as production results"),
        ({"electionDate": "2026-09-08"}, "2026-09-08 is not a November general election day"),
        ({"electionDate": "2028-11-07"}, "are not those of a 2028 election"),
        ({"asOf": "2026-11-25T18:00:00Z"}, "published at another time than the election record"),
        ({"asOf": None}, "published at another time than the election record"),
        ({"contestGroups": []}, "'Senator in Congress' and the election record's Federal group disagree"),
        (
            {"contestGroups": [{"id": "g-other", "groupHeading": english("Federal")}]},
            "'Senator in Congress' and the election record's Federal group disagree",
        ),
    ],
)
def test_the_election_record_must_be_the_general_elections(changes: dict[str, Any], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ri.application_races(contest_list(), election_record(**changes))


def test_every_contest_of_the_federal_group_must_be_known() -> None:
    contests = contest_list()
    contests["data"][-1]["contestGroupId"] = "g-federal"
    with pytest.raises(ValueError, match="TOWN REPRESENTATION' and the election record's Federal group"):
        ri.application_races(contests, election_record())


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.update(totalRecordCount=453), "holds 117 of 453 contests"),
        (lambda d: d["data"].pop(0), "are not those of a 2026 election"),
        (lambda d: d["data"].append(copy.deepcopy(d["data"][0])), "'Senator in Congress' is listed twice"),
        (lambda d: d["data"].pop(3), "lists 112 of the 113 General Assembly districts"),
        (
            lambda d: d["data"][0].update(name=english("Senator in Congress - Unexpired")),
            "unrecognised federal contest 'Senator in Congress - Unexpired'",
        ),
        (lambda d: d["data"][0].update(voteFor=english("Vote for 2")), "not a contest for one seat"),
        (lambda d: d["data"][0].update(contestType="BallotMeasure"), "has no candidate results"),
        (lambda d: d["data"][0]["reportingStatus"].update(reportingUnits=1), "1 of 2 units reporting"),
        (lambda d: d["data"][0].update(voteTotal=3028), "do not add up to the contest's 3028 votes"),
        (lambda d: d["data"][0].update(voteTotal=None), "do not add up to the contest's None votes"),
        (lambda d: d["data"][0].update(summaryResults=None), "no candidates"),
    ],
)
def test_the_contest_list_must_be_complete(change: Callable[[dict[str, Any]], object], message: str) -> None:
    contests = contest_list()
    change(contests)
    with pytest.raises(ValueError, match=message):
        ri.application_races(contests, election_record())


@pytest.mark.parametrize(
    ("index", "changes", "message"),
    [
        (0, {"voteCount": 1801}, "the ways of voting do not add up to the total for 'Dee Em \\(DEM\\)'"),
        (0, {"voteCount": "1800"}, "a vote count of 'Dee Em \\(DEM\\)' is not a whole number"),
        (0, {"voteCount": True}, "a vote count of 'Dee Em \\(DEM\\)' is not a whole number"),
        (0, {"groupResults": []}, "does not have the three ways of voting"),
        (0, {"name": english("Dee Em")}, "'Dee Em' is recorded under party 'DEM'"),
        (0, {"name": english("Dee Em (REP)")}, "'Dee Em \\(REP\\)' is recorded under party 'DEM'"),
        (0, {"party": None}, "'Dee Em \\(DEM\\)' is recorded under party 'NONE'"),
        (
            0,
            {"party": {"abbreviation": "DEM", "name": english("REPUBLICAN")}},
            "party 'DEM' of 'Dee Em \\(DEM\\)' has another party's name",
        ),
        (
            2,
            {"name": english("Eye (XYZ)"), "party": {"abbreviation": "XYZ", "name": english("Other")}},
            "'Eye \\(XYZ\\)' is recorded under party 'XYZ'",
        ),
        (1, {"name": english("Dee Em (DEM)"), "party": option("Dee Em (DEM)", (0, 0, 0))["party"]}, "twice"),
        (0, {"isWriteIn": True}, "'Dee Em \\(DEM\\)' is not the write-in line it is marked as"),
        (3, {"isWriteIn": False}, "'Write-in' is recorded under party 'NONE'"),
    ],
)
def test_a_candidate_that_is_not_as_expected_is_refused(
    index: int, changes: dict[str, Any], message: str
) -> None:
    contests = contest_list()
    contests["data"][0]["summaryResults"]["ballotOptions"][index].update(changes)
    with pytest.raises(ValueError, match=message):
        ri.application_races(contests, election_record())


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.update(id="item Governor"), "is given twice or is not for a federal contest"),
        (
            lambda d: d.update(name=english("Representative in Congress District 1")),
            "the file by city and town calls the contest 'Representative in Congress District 1'",
        ),
        (lambda d: d["breakdownResults"].pop(), "1 rows by city and town, expected 2"),
        (lambda d: d.update(breakdownResultCount=3), "2 rows by city and town, expected 2"),
        (
            lambda d: d["breakdownResults"].__setitem__(1, d["breakdownResults"][0]),
            "a city or town is listed twice",
        ),
        (
            lambda d: d["breakdownResults"][1].update(
                d["breakdownResults"][0], locality={"name": english("There")}
            ),
            "the cities and towns do not add up to the statewide votes",
        ),
        (
            lambda d: d["breakdownResults"][1].update(voteTotal=1),
            "by city and town: the candidates do not add up to the contest's 1 votes",
        ),
        (
            lambda d: d["breakdownResults"][1]["ballotOptions"][0].update(id="another option"),
            "a city or town lists other candidates than the state",
        ),
        (
            lambda d: d["summaryResults"]["ballotOptions"][0].update(id="another option"),
            "the file by city and town has other statewide votes",
        ),
    ],
)
def test_the_cities_and_towns_must_add_up(change: Callable[[dict[str, Any]], object], message: str) -> None:
    towns = detail(SENATE)
    change(towns)
    with pytest.raises(ValueError, match=message):
        ri.application_races(contest_list(), election_record(), [towns])


def test_a_contest_may_be_without_votes_in_a_town_but_not_in_the_state() -> None:
    nobody: Candidates = dict.fromkeys(statewide(HOUSE_2), (0, 0, 0))
    towns = detail(HOUSE_2)
    towns["breakdownResults"].append(
        {**towns["breakdownResults"][0], "locality": {"name": english("Nowhere")}, "voteTotal": 0}
    )
    towns["breakdownResults"][-1]["ballotOptions"] = [option(*pair) for pair in nobody.items()]
    towns["breakdownResultCount"] = 3
    contests = contest_list()
    contests["data"][2]["reportingStatus"].update(reportingUnits=3, totalUnits=3)
    assert votes_of(ri.application_races(contests, election_record(), [towns])) == APPLICATION
    contests["data"][2] = item(HOUSE_2, nobody, group="g-federal")
    with pytest.raises(ValueError, match="'Representative in Congress District 2': no votes"):
        ri.application_races(contests, election_record())


def test_a_file_by_city_and_town_given_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="is given twice or is not for a federal contest"):
        ri.application_races(contest_list(), election_record(), [detail(SENATE), detail(SENATE)])

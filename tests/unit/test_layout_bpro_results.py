"""Results page shared by New Mexico and South Dakota: contests, printed totals, guards (synthetic)."""

from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import bpro_results as bpro


def _candidate(name: str, party: str | None, votes: str, *, winner: bool = False) -> str:
    icon = '<img alt="" class="winner-icon" src="/Images/winner-icon2.png"/>' if winner else ""
    label = "" if party is None else f'<h2 class="{party}">{party}</h2>'
    return (
        f'<div class="section group{" winner" if winner else ""}">'
        f'<div class="col display-results-box-d"><h1>{icon}{name} </h1>{label}</div>'
        '<div class="col display-results-box-e"><div class="wrapper-mobile">'
        '<div class="bar-graph-wrap"><div id="bar1"></div></div></div></div>'
        f'<div class="col display-results-box-f"><h1>{votes}</h1></div>'
        "</div>\n"
    )


def _heading(name: str) -> str:
    return (
        '<div class="display-results-box-wrapper">'
        f'<div class="display-results-box-a"><h1>{name}</h1></div>'
        '<div class="wrapper-mobile"><div class="section group">'
        '<div class="col display-results-box-b"><label>Follow This Contest</label></div>'
        '<div class="col display-results-box-c"><div class="precinct-fully">Precincts Fully: 4 / 4</div>'
        "</div></div></div></div>\n"
    )


def _total(votes: str) -> str:
    return (
        '<div class="section group">'
        '<div class="col display-results-box-totalvotes"><h2>total votes</h2></div>'
        f'<div class="col display-results-box-total"><h2>{votes}</h2></div>'
        "</div>\n"
    )


def _contest(name: str, total: str, *candidates: str) -> str:
    return "<div>" + _heading(name) + "".join(candidates) + _total(total) + "</div>\n"


def _page(status: str, *blocks: str) -> str:
    return (
        "<html><body><form>"
        "<div><h1>Preparing Export...</h1></div>"
        '<div class="col top-header-box1"><h1>Secretary of State</h1></div>'
        f'<a class="col header-box1" href="#"><h1>{status}</h1></a>'
        '<div class="header-box-content-top"><h1>Statewide Voter Turnout</h1></div>'
        '<div class="outside-wrapper"><div class="wrapper-inside wrapper-border">\n'
        + "".join(blocks)
        + "</div></div></form></body></html>"
    )


SENATE = _contest(
    "United States Senator",
    "10,000",
    _candidate("Sen  Dee", "Democrat", "5,200", winner=True),
    _candidate("Sen Arr", "Republican", "4,300"),
    _candidate("Sen Ell", "Libertarian", "450"),
    _candidate("Wright Inn", None, "50"),
)
HOUSE_1 = _contest(
    "United States Representative DISTRICT 1",
    "5,000",
    _candidate("Dee Em", "Democrat", "2,400"),
    _candidate("Arr Ee", "Republican", "2,600", winner=True),
)
HOUSE_2 = _contest(
    "United States Representative DISTRICT 2",
    "3,600",
    _candidate("Dee Two", "Democrat", "1,800", winner=True),
    _candidate("Arr Two", "Republican", "1,700"),
    _candidate("Gee Enn", "Green", "60"),
    _candidate("Ell Pee", "Liberal Party USA", "40"),
)
PRESIDENT = _contest(
    "President and Vice President of the United States",
    "300",
    _candidate("Pres Dee / Vice Dee", "Democrat", "100"),
    _candidate("Pres Arr / Vice Arr", "Republican", "200", winner=True),
)
RETENTION = _contest(
    "JUDICIAL RETENTION: Shall JAY ESS be retained as Justice of the Supreme Court?",
    "900",
    _candidate("YES", "", "600"),
    _candidate("NO", "", "300"),
)
FEDERAL_PAGE = _page("Official Results", PRESIDENT, HOUSE_1, HOUSE_2)
STATEWIDE_PAGE = _page("Official Results", SENATE, RETENTION)


def _write(tmp_path: Path, name: str, html: str) -> Path:
    path = tmp_path / name
    path.write_text(html, encoding="utf-8")
    return path


def _races(out) -> list[tuple]:
    return [
        (
            r.office,
            None if r.office == "us_senate" else int(r.district_num),
            r.dem_votes,
            r.rep_votes,
            r.other_votes,
        )
        for r in out.itertuples()
    ]


# --- the shared page reader -------------------------------------------------------------


def test_the_page_header_gives_the_status_label() -> None:
    assert bpro.page_label(FEDERAL_PAGE) == "official"
    assert bpro.page_label(_page("Unofficial Results", SENATE)) == "unofficial"
    for heading in ("Results", "Certified Results", "official results"):
        with pytest.raises(ValueError, match="does not say Official Results or Unofficial Results"):
            bpro.page_label(_page(heading, SENATE))


def test_contests_are_read_in_page_order_with_names_parties_and_votes() -> None:
    contests = bpro.page_contests(_page("Official Results", SENATE, HOUSE_1), source="page.html")
    assert [c.name for c in contests] == ["United States Senator", "United States Representative DISTRICT 1"]
    assert contests[0].candidates == (
        ("Sen Dee", "Democrat", 5200),  # the winner icon and the spacing are not part of the name
        ("Sen Arr", "Republican", 4300),
        ("Sen Ell", "Libertarian", 450),
        ("Wright Inn", "", 50),  # no party line
    )
    assert contests[1] == bpro.Contest(
        "United States Representative DISTRICT 1",
        (("Dee Em", "Democrat", 2400), ("Arr Ee", "Republican", 2600)),
    )


def test_candidates_must_add_up_to_the_printed_total() -> None:
    off = _contest(
        "United States Senator",
        "9,999",
        _candidate("Sen Dee", "Democrat", "5,200"),
        _candidate("Sen Arr", "Republican", "4,800"),
    )
    with pytest.raises(ValueError, match="page.html United States Senator: candidates do not add up"):
        bpro.page_contests(_page("Official Results", off), source="page.html")


@pytest.mark.parametrize("votes", ["5,2OO", "5200.5", "-5", ""])
def test_a_vote_count_that_is_not_a_whole_number_is_refused(votes: str) -> None:
    block = _contest("United States Senator", "5,200", _candidate("Sen Dee", "Democrat", votes))
    with pytest.raises(ValueError, match="is not a whole number"):
        bpro.page_contests(_page("Official Results", block), source="page.html")
    block = _contest("United States Senator", votes, _candidate("Sen Dee", "Democrat", "5,200"))
    with pytest.raises(ValueError, match="is not a whole number"):
        bpro.page_contests(_page("Official Results", block), source="page.html")


def test_a_contest_without_its_total_votes_line_is_refused() -> None:
    open_contest = (
        "<div>" + _heading("United States Senator") + _candidate("Sen Dee", "Democrat", "10") + "</div>"
    )
    with pytest.raises(ValueError, match="'United States Senator' has no 'total votes' line"):
        bpro.page_contests(_page("Official Results", open_contest, HOUSE_1), source="page.html")
    cut_off = _page("Official Results", HOUSE_1, open_contest)  # the page ends inside a contest
    with pytest.raises(ValueError, match="'United States Senator' has no 'total votes' line"):
        bpro.page_contests(cut_off, source="page.html")


def test_a_heading_without_a_name_is_refused() -> None:
    for heading in (
        '<div class="display-results-box-a"><h1> </h1></div>',
        '<div class="display-results-box-a"></div>',
    ):
        with pytest.raises(ValueError, match="contest heading without a name"):
            bpro.page_contests(_page("Official Results", heading + _total("0")), source="page.html")


def test_a_candidate_block_needs_a_contest_a_name_and_a_vote_count() -> None:
    message = "candidate block without a contest, a name or a vote count"
    with pytest.raises(ValueError, match=message):  # before any contest heading
        bpro.page_contests(
            _page("Official Results", _candidate("Arr Ee", "Republican", "10"), HOUSE_1), source="p"
        )
    no_votes = '<div class="section group"><div class="col display-results-box-d"><h1>Arr Ee</h1></div></div>'
    no_name = _candidate("Arr Ee", "Republican", "10").replace("<h1>Arr Ee </h1>", "")
    no_row = '<div class="col display-results-box-d"><h1>Arr Ee</h1></div>'
    for block in (no_votes, no_name, no_row):
        with pytest.raises(ValueError, match=message):
            bpro.page_contests(
                _page("Official Results", _contest("United States Senator", "10", block)), source="p"
            )


def test_a_total_votes_line_needs_a_contest_with_candidates() -> None:
    message = "'total votes' line without a contest and candidates"
    with pytest.raises(ValueError, match=message):
        bpro.page_contests(
            _page("Official Results", _contest("United States Senator", "0")), source="page.html"
        )
    with pytest.raises(ValueError, match=message):
        bpro.page_contests(_page("Official Results", HOUSE_1, _total("5,000")), source="page.html")


def test_a_page_without_any_contest_is_refused() -> None:
    with pytest.raises(ValueError, match="page.html: no contest found on the results page"):
        bpro.page_contests(_page("Official Results"), source="page.html")


# --- New Mexico -------------------------------------------------------------------------


def test_new_mexico_reads_senate_and_house_districts(tmp_path: Path) -> None:
    federal = _write(tmp_path, "federal.html", FEDERAL_PAGE)
    statewide = _write(tmp_path, "statewide.html", STATEWIDE_PAGE)
    out = se.extract("NM", [federal, statewide])
    # The presidential contest and the retention question are not House or Senate contests.
    assert _races(out) == [
        ("us_house", 1, 2400, 2600, 0),
        ("us_house", 2, 1800, 1700, 100),  # two minor parties
        ("us_senate", None, 5200, 4300, 500),  # a minor party and a line without a party
    ]
    assert list(out["winner_party"]) == ["REPUBLICAN", "DEMOCRAT", "DEMOCRAT"]
    assert set(out["state_po"]) == {"NM"}


def test_new_mexico_heading_spelling_variants(tmp_path: Path) -> None:
    page = _page(
        "Official Results",
        _contest("united states senator", "30", _candidate("Sen Arr", "Republican", "30")),
        _contest("United States Representative, District 3", "70", _candidate("Dee Em", "Democrat", "70")),
        # Not the regular seat: a district heading with anything after the number is left out.
        _contest(
            "United States Representative DISTRICT 3 - Unexpired Term",
            "9",
            _candidate("Dee Em", "Democrat", "9"),
        ),
        _contest("State Representative DISTRICT 1", "8", _candidate("Arr Ee", "Republican", "8")),
    )
    out = se.extract("NM", [_write(tmp_path, "federal.html", page)])
    assert _races(out) == [("us_house", 3, 70, 0, 0), ("us_senate", None, 0, 30, 0)]


def test_new_mexico_refuses_a_seat_listed_twice(tmp_path: Path) -> None:
    page = _write(tmp_path, "federal.html", _page("Official Results", HOUSE_1, HOUSE_2, HOUSE_1))
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("NM", [page])


def test_new_mexico_refuses_a_page_without_a_federal_contest(tmp_path: Path) -> None:
    page = _write(tmp_path, "statewide.html", _page("Official Results", PRESIDENT, RETENTION))
    with pytest.raises(ValueError, match="NM: no U.S. House or Senate contest on the page"):
        se.extract("NM", [page])


def test_new_mexico_passes_on_the_page_guards(tmp_path: Path) -> None:
    page = _write(tmp_path, "federal.html", FEDERAL_PAGE.replace("2,600", "2,601"))
    with pytest.raises(
        ValueError, match="federal.html United States Representative DISTRICT 1: candidates do not"
    ):
        se.extract("NM", [page])


# --- South Dakota -----------------------------------------------------------------------

SD_SENATE = _contest(
    "United States Senator",
    "3,000",
    _candidate("Sen Arr", "Republican", "1,650", winner=True),
    _candidate("Sen Dee", "Democratic", "1,200"),
    _candidate("Sen Eye", "Independent", "150"),
)
SD_HOUSE = _contest(
    "United States Representative",
    "2,900",
    _candidate("Arr Ee", "Republican", "1,300"),
    _candidate("Dee Em", "Democratic", "1,450", winner=True),
    _candidate("Ell Bee", "Libertarian", "150"),
)
SD_GOVERNOR = _contest(
    "Governor and Lieutenant Governor",
    "500",
    _candidate("Gov Arr and Lt Arr", "Republican", "300", winner=True),
    _candidate("Gov Dee and Lt Dee", "Democratic", "200"),
)
SD_COMMISSIONER = _contest("Public Utilities Commissioner", "40", _candidate("Pee You", "Republican", "40"))


def test_south_dakota_at_large_seat_is_district_zero(tmp_path: Path) -> None:
    # The site keeps this heading after the state canvass; the label is passed on as printed.
    html = _page("Unofficial Results", SD_SENATE, SD_HOUSE, SD_GOVERNOR, SD_COMMISSIONER)
    assert bpro.page_label(html) == "unofficial"
    out = se.extract("SD", [_write(tmp_path, "statewide.html", html)])
    assert _races(out) == [("us_house", 0, 1450, 1300, 150), ("us_senate", None, 1200, 1650, 150)]
    assert list(out["winner_party"]) == ["DEMOCRAT", "REPUBLICAN"]
    assert set(out["state_po"]) == {"SD"}


def test_south_dakota_skips_special_elections_and_other_offices(tmp_path: Path) -> None:
    page = _page(
        "Unofficial Results",
        _contest("United States Senator - Special Election", "7", _candidate("Sen Dee", "Democratic", "7")),
        _contest("United States Senator (Unexpired Term)", "6", _candidate("Sen Dee", "Democratic", "6")),
        _contest("United States Representative Vacancy", "5", _candidate("Dee Em", "Democratic", "5")),
        _contest(
            " UNITED STATES SENATOR ",
            "3,000",
            _candidate("Sen Arr", "Republican", "1,800"),
            _candidate("Sen Dee", "Democratic", "1,200"),
        ),
        SD_GOVERNOR,
    )
    out = se.extract("SD", [_write(tmp_path, "statewide.html", page)])
    assert _races(out) == [("us_senate", None, 1200, 1800, 0)]


def test_south_dakota_refuses_a_seat_listed_twice(tmp_path: Path) -> None:
    page = _write(tmp_path, "statewide.html", _page("Unofficial Results", SD_HOUSE, SD_SENATE, SD_HOUSE))
    with pytest.raises(ValueError, match="duplicate races"):
        se.extract("SD", [page])


def test_south_dakota_refuses_a_page_without_a_federal_contest(tmp_path: Path) -> None:
    page = _write(tmp_path, "statewide.html", _page("Unofficial Results", SD_GOVERNOR, SD_COMMISSIONER))
    with pytest.raises(ValueError, match="SD: no U.S. House or Senate contest on the page"):
        se.extract("SD", [page])


def test_south_dakota_passes_on_the_page_guards(tmp_path: Path) -> None:
    html = _page("Unofficial Results", SD_SENATE, SD_HOUSE).replace("<h1>1,450</h1>", "<h1>1,45O</h1>")
    with pytest.raises(ValueError, match="statewide.html United States Representative: vote count '1,45O'"):
        se.extract("SD", [_write(tmp_path, "statewide.html", html)])


# --- a page saved before its results load -------------------------------------------------

EMPTY_HOUSE = _contest(
    "United States Representative DISTRICT 1",
    "0",
    _candidate("Dee Em", "Democrat", "0"),
    _candidate("Arr Ee", "Republican", "0"),
)
EMPTY_AT_LARGE = EMPTY_HOUSE.replace(" DISTRICT 1", "")
EMPTY_RETENTION = _contest("JUDICIAL RETENTION: Shall JAY ESS be retained?", "0", _candidate("YES", "", "0"))


def test_a_contest_with_a_printed_total_of_zero_still_adds_up() -> None:
    # The page reader alone cannot tell such a page from a contest nobody voted in.
    contests = bpro.page_contests(_page("Official Results", EMPTY_HOUSE), source="page.html")
    assert contests[0].candidates == (("Dee Em", "Democrat", 0), ("Arr Ee", "Republican", 0))
    with pytest.raises(
        ValueError, match="page.html United States Representative DISTRICT 1: the printed total votes is 0"
    ):
        bpro.require_votes(contests[0], source="page.html")
    bpro.require_votes(bpro.page_contests(FEDERAL_PAGE, source="page.html")[1], source="page.html")


def test_new_mexico_refuses_a_federal_contest_without_votes(tmp_path: Path) -> None:
    page = _write(tmp_path, "federal.html", _page("Official Results", PRESIDENT, EMPTY_HOUSE, HOUSE_2))
    with pytest.raises(
        ValueError, match="federal.html United States Representative DISTRICT 1: the printed total votes is 0"
    ):
        se.extract("NM", [page])
    # A contest that is not read may print 0.
    other = _write(tmp_path, "other.html", _page("Official Results", EMPTY_RETENTION, HOUSE_1))
    assert _races(se.extract("NM", [other])) == [("us_house", 1, 2400, 2600, 0)]


def test_south_dakota_refuses_a_federal_contest_without_votes(tmp_path: Path) -> None:
    page = _write(tmp_path, "statewide.html", _page("Unofficial Results", SD_SENATE, EMPTY_AT_LARGE))
    with pytest.raises(
        ValueError, match="statewide.html United States Representative: the printed total votes is 0"
    ):
        se.extract("SD", [page])
    other = _write(tmp_path, "other.html", _page("Unofficial Results", SD_HOUSE, EMPTY_RETENTION))
    assert _races(se.extract("SD", [other])) == [("us_house", 0, 1450, 1300, 150)]


# --- what the page prints about itself ----------------------------------------------------


def _dated_page(status: str | None, heading: str | None, field: str | None, *blocks: str) -> str:
    """A page with the site's header link (status ``h1``, election ``h2``) and hidden date field."""
    h1 = "" if status is None else f"<h1>{status}</h1>"
    h2 = "" if heading is None else f"<h2>{heading}</h2>"
    header = (
        f'<a class="col header-box1 header-box1-alt" href="Default.aspx?eid=1" id="lnkDateHeader">{h1}{h2}'
        '<div class="last-updated"><span>Results last updated:</span><span>5/30/2027 10:44 AM</span></div>'
        "</a>"
    )
    hidden = '<input id="hidElectionType" name="ctl00$hidElectionType" type="hidden" value="General"/>'
    if field is not None:
        hidden += f'<input id="hidElectionDate" name="ctl00$hidElectionDate" type="hidden" value="{field}"/>'
    return (
        f"<html><body><form>{hidden}{header}"
        '<div class="outside-wrapper"><div class="wrapper-inside wrapper-border">\n'
        + "".join(blocks)
        + "</div></div></form></body></html>"
    )


@pytest.mark.parametrize(
    ("status", "heading", "field", "facts"),
    [
        (
            "Official Results",
            "GENERAL 2026<br/>November 3, 2026",
            "11/3/2026",
            {"election_years": {2026}, "label": "official"},
        ),
        (
            "Unofficial Results",
            "General Election November 5, 2024",
            "11/5/2024",
            {"election_years": {2024}, "label": "unofficial"},
        ),
        (
            "Official Results",
            "General Election",
            "11/3/2026",
            {"election_years": {2026}, "label": "official"},
        ),
        (
            "Official Results",
            "2026 General November 3, 2026",
            None,
            {"election_years": {2026}, "label": "official"},
        ),
        # The heading and the hidden field name two elections: both years are reported.
        (
            "Official Results",
            "2024 General November 5, 2024",
            "11/3/2026",
            {"election_years": {2024, 2026}, "label": "official"},
        ),
        # A year outside a full date, and the "last updated" date, are not the election date.
        ("Official Results", "GENERAL 2026", "", {"label": "official"}),
        ("Results", "General Election November 3, 2026", "2026-11-03", {"election_years": {2026}}),
        (None, None, None, {}),
    ],
)
def test_the_page_header_gives_the_election_year_and_the_status(
    status: str | None, heading: str | None, field: str | None, facts: dict
) -> None:
    assert bpro.page_printed_facts(_dated_page(status, heading, field, HOUSE_1)) == facts


def test_a_page_without_the_header_link_prints_only_its_status() -> None:
    assert bpro.page_printed_facts(FEDERAL_PAGE) == {"label": "official"}
    both = _page("Official Results", HOUSE_1).replace(
        "<h1>Secretary of State</h1>", "<h1>Unofficial Results</h1>"
    )
    assert bpro.page_printed_facts(both) == {}  # two status words: neither is passed on


@pytest.mark.parametrize("state", ["NM", "SD"])
def test_printed_facts_are_registered_for_both_states(tmp_path: Path, state: str) -> None:
    new = _dated_page("Unofficial Results", "General Election November 3, 2026", "11/3/2026", SD_HOUSE)
    old = _dated_page("Unofficial Results", "General Election November 5, 2024", "11/5/2024", SD_HOUSE)
    official = _dated_page("Official Results", "General Election November 3, 2026", "11/3/2026", SD_SENATE)
    paths = [
        _write(tmp_path, f"{n}.html", html) for n, html in (("new", new), ("old", old), ("off", official))
    ]
    assert se.printed_facts(state, paths[:1]) == {"election_years": {2026}, "label": "unofficial"}
    assert se.printed_facts(state, paths[1:2]) == {"election_years": {2024}, "label": "unofficial"}
    assert se.printed_facts(state, paths[:2]) == {"election_years": {2024, 2026}, "label": "unofficial"}
    with pytest.raises(ValueError, match="new.html, off.html: pages state both Official and Unofficial"):
        se.printed_facts(state, [paths[0], paths[2]])
    assert se.printed_facts(state, [_write(tmp_path, "plain.html", "<html><body></body></html>")]) == {}

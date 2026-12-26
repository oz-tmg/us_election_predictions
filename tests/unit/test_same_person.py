"""Which spellings count as one person, and who is the sitting member because of it.

The names in the first two lists stand in the returns of 1976 to 2024; the votes are invented.
"""

from __future__ import annotations

import pandas as pd
import pytest

from election_prediction.features import same_person
from election_prediction.features.incumbency import build_incumbency, check_decisions, open_seats_to_check

SAME = [
    ("SAM GIBBONS", "SAM M GIBBONS"),
    ("SAM M GIBBONS", "SAM GIBBONS"),
    ("PAUL N MCCLOSKEY JR", 'PAUL N \\"PETE\\" MCCLOSKEY JR'),
    ('E \\"KIKA\\" DE LA GARZA', "E DE LA GARZA"),
    ("WALTER D. HUDDLESTON", "WALTER (DEE) HUDDLESTON"),
    ("ROBIN L BEARD JR", "ROBIN BEARD"),
    ("RANDY WEBER", "RANDY K WEBER SR"),
    ("ANGUS S. KING, JR.", "ANGUS KING"),
    ("LISA MURKOWSKI", "MURKOWSKI, LISA"),
    ("MARIO DIAZ-BALART", "MARIO DIAZ BALART"),
    ("BETO O'ROURKE", "BETO O’ROURKE"),
]
NOT_SAME = [
    ("CARL D PERKINS", "CARL C PERKINS", same_person.INITIALS_DIFFER),  # father and son
    ("GERALD B SOLOMON", "GERALD B H SOLOMON", same_person.INITIALS_DIFFER),
    ("HAROLD E FORD", "HAROLD E FORD JR", same_person.SUFFIX_IS_NEW),  # father and son
    ('W J \\"BILLY\\" TAUZIN', 'W J \\"BILLY\\" TAUZIN III', same_person.SUFFIX_IS_NEW),
    ("NICK J RAHALL JR", "NICK J RAHALL II", same_person.SUFFIXES_DIFFER),
    ("BOB DOLD", "ROBERT DOLD", same_person.OTHER_NAME),
    ("MICHAEL BILIRAKIS", "GUS MICHAEL BILIRAKIS", same_person.OTHER_NAME),  # father and son
    ('WILLIAM \\"BILL\\" CLAY', "WILLIAM LACY CLAY", same_person.OTHER_NAME),  # father and son
    ("SONNY BONO", "MARY BONO", same_person.OTHER_NAME),
    ("JOHN SMITH", "SMITH", same_person.OTHER_NAME),
]


@pytest.mark.parametrize(("earlier", "later"), SAME)
def test_spellings_of_one_person(earlier, later):
    assert same_person.compare(earlier, later) == same_person.SAME


@pytest.mark.parametrize(("earlier", "later", "reason"), NOT_SAME)
def test_what_speaks_against_it(earlier, later, reason):
    assert same_person.compare(earlier, later) == reason


def test_a_new_suffix_needs_an_earlier_candidate_with_it():
    """John Duncan Jr. ran as such for years, lost the suffix in 1998 and got it back in 2000."""
    seen = [same_person.name_parts("JOHN J DUNCAN JR")]
    assert same_person.compare("JOHN J DUNCAN", "JOHN J DUNCAN JR", seen_before=seen) == same_person.SAME
    other = [same_person.name_parts("JOHN J DUNCAN III"), same_person.name_parts("JOHN K DUNCAN JR")]
    assert (
        same_person.compare("JOHN J DUNCAN", "JOHN J DUNCAN JR", seen_before=other)
        == same_person.SUFFIX_IS_NEW
    )


# ---------------------------------------------------------------- the sitting member
def _returns(rows, *, state="TN", district=9, contest="gen"):
    """(cycle, candidate, party, votes) as silver rows of one House district."""
    return pd.DataFrame(
        [
            {
                "race_id": f"{cycle}_us_house_{state.lower()}_{district:02d}_{contest}",
                "cycle": cycle,
                "office": "us_house",
                "state_po": state,
                "district_num": district,
                "geography_id": f"state:{state}|district:{district}",
                "candidate": candidate,
                "party_simplified": party,
                "candidatevotes": votes,
                "stage": "gen",
                "special": False,
                "runoff": False,
            }
            for cycle, candidate, party, votes in rows
        ]
    ).astype({"candidatevotes": "Int64"})


def _seats(rows, **where):
    returns = _returns(rows, **where)
    return build_incumbency(returns, "us_house").set_index("cycle"), returns


def test_a_member_with_another_spelling_is_running_and_can_win_or_lose():
    seats, _ = _seats(
        [
            (2014, "ANN ABLE", "DEMOCRAT", 60),
            (2014, "BOB BAKER", "REPUBLICAN", 40),
            (2016, 'ANN Q \\"ANNIE\\" ABLE', "DEMOCRAT", 55),
            (2016, "BOB BAKER", "REPUBLICAN", 45),
            (2018, "ANN ABLE", "DEMOCRAT", 45),
            (2018, "BOB BAKER", "REPUBLICAN", 55),
            (2020, "BOB BAKER", "REPUBLICAN", 55),
        ]
    )
    assert seats["incumbent_running"].tolist() == [False, True, True, True]
    assert seats["open_seat"].tolist() == [False, False, False, False]
    assert seats["incumbent_won"].tolist() == [False, True, False, True]
    assert seats["incumbent_match"].tolist() == [None, "by_rule", "by_rule", "exact"]


def test_a_son_is_not_the_sitting_member():
    seats, returns = _seats(
        [
            (1994, "HAROLD E FORD", "DEMOCRAT", 60),
            (1996, "HAROLD E FORD JR", "DEMOCRAT", 60),
            (1998, "HAROLD E FORD", "DEMOCRAT", 60),
            (2000, "HAROLD E FORD JR", "DEMOCRAT", 60),
        ],
        district=8,  # the real contest, Tennessee 9 in 1996, stands in the table of decisions
    )
    assert seats["incumbent_running"].tolist() == [False, False, True, True]
    left = open_seats_to_check(returns, seats.reset_index())
    assert left[["cycle", "candidate", "reason"]].values.tolist() == [
        [1996, "HAROLD E FORD JR", same_person.SUFFIX_IS_NEW]
    ]


def test_a_known_exception_stays_an_open_seat():
    """Duncan D. Hunter followed his father Duncan Hunter in California 52."""
    rows = [
        (2006, "DUNCAN HUNTER", "REPUBLICAN", 60),
        (2008, "DUNCAN D HUNTER", "REPUBLICAN", 60),
        (2010, "DUNCAN HUNTER", "REPUBLICAN", 60),
    ]
    seats, returns = _seats(rows, state="CA", district=52)
    assert seats["open_seat"].tolist() == [False, True, False]
    assert seats.loc[2010, "incumbent_match"] == "by_rule"
    left = open_seats_to_check(returns, seats.reset_index())
    assert left["reason"].tolist() == [same_person.KNOWN_OTHER]


@pytest.mark.parametrize(
    ("state", "district", "year", "name"),
    [("CA", 41, 1980, "BOB WILSON"), ("NY", 19, 1994, "HAMILTON FISH JR")],
)
def test_a_known_namesake_is_not_the_sitting_member(state, district, year, name):
    """The member, a Republican, did not run again; a Democrat of the same name did."""
    rows = [
        (year - 2, name, "REPUBLICAN", 60),
        (year, name, "DEMOCRAT", 40),
        (year, "CARL COLE", "REPUBLICAN", 60),
    ]
    seats, returns = _seats(rows, state=state, district=district)
    assert seats.loc[year, "open_seat"] and not seats.loc[year, "incumbent_running"]
    left = open_seats_to_check(returns, seats.reset_index())
    assert left["reason"].tolist() == [same_person.KNOWN_OTHER]
    # Under any other name, or in another contest, the names decide as before.
    other, _ = _seats(rows, state=state, district=district + 1)
    assert other.loc[year, "incumbent_match"] == "exact"


@pytest.mark.parametrize("state", ["MN", "WI"])
def test_a_member_who_died_before_the_election_is_not_running(state):
    """Paul Wellstone (Minnesota) died on October 25, 2002, and his name still got votes."""
    rows = [
        (1996, "PAUL WELLSTONE", "DEMOCRAT", 60),
        (2002, "NORM COLEMAN", "REPUBLICAN", 51),
        (2002, "WALTER F. MONDALE", "DEMOCRAT", 48),
        (2002, "PAUL WELLSTONE", "DEMOCRAT", 1),
        (2008, "NORM COLEMAN", "REPUBLICAN", 49),
        (2008, "AL FRANKEN", "DEMOCRAT", 50),
    ]
    returns = _returns(rows).assign(
        race_id=[f"{cycle}_us_senate_{state.lower()}_gen" for cycle, *_ in rows],
        office="us_senate",
        state_po=state,
        district_num=pd.NA,
        geography_id=f"state:{state}",
    )
    seats = build_incumbency(returns, "us_senate").set_index("cycle")
    in_2002 = seats.loc[2002, ["incumbent_running", "open_seat", "incumbent_won"]].tolist()
    left = open_seats_to_check(returns, seats.reset_index())
    if state == "MN":
        assert in_2002 == [False, True, False]
        assert seats.loc[2002, "incumbent_party"] == "DEMOCRAT"  # the seat was held by a Democrat
        assert left[["cycle", "candidate", "reason"]].values.tolist() == [
            [2002, "PAUL WELLSTONE", same_person.KNOWN_NOT_RUNNING]
        ]
    else:  # in any other contest the names decide as before
        assert in_2002 == [True, False, False]
        assert left.empty
    assert seats.loc[2008, "incumbent_running"] and not seats.loc[2008, "incumbent_won"]


@pytest.mark.parametrize(
    ("state", "district", "year", "before", "now"),
    [
        ("GA", 6, 1980, ("NEWTON LEROY GINGRICH", "REPUBLICAN"), ("NEWT GINGRICH", "REPUBLICAN")),
        # The source keeps a backslash before a quote; only letters count.
        ("TX", 10, 1980, ("JAMES J PICKLE", "DEMOCRAT"), ('JJ \\"JAKE\\" PICKLE', "DEMOCRAT")),
        # The surname is misspelled in the returns. Such a seat was not even in the list to check.
        ("KS", 4, 2004, ("TODD TIAHRT", "REPUBLICAN"), ("TODD KINARD", "REPUBLICAN")),
        # Another first name and another party.
        ("NJ", 2, 2020, ("JEFF VAN DREW", "DEMOCRAT"), ("JEFFERSON VAN DREW", "REPUBLICAN")),
    ],
)
def test_a_member_who_was_looked_up_is_running(state, district, year, before, now):
    rows = [(year - 2, *before, 60), (year, *now, 55), (year, "CARL COLE", "OTHER", 45)]
    seats, returns = _seats(rows, state=state, district=district)
    seat = seats.loc[year]
    assert (seat["incumbent_running"], seat["incumbent_won"], seat["open_seat"]) == (True, True, False)
    assert (seat["incumbent_match"], seat["incumbent_party"]) == ("looked_up", now[1])
    assert open_seats_to_check(returns, seats.reset_index()).empty
    # In a contest that nobody looked up, the seat stays open and stands in the list.
    seats, returns = _seats(rows, state=state, district=district + 40)
    assert seats.loc[year, "open_seat"]
    left = open_seats_to_check(returns, seats.reset_index())
    listed = [] if now[0] == "TODD KINARD" else [same_person.OTHER_NAME]
    assert left["reason"].tolist() == listed


def test_most_decisions_rest_on_the_candidate_number():
    """One number on both sides for the same person, never for two persons."""
    table = same_person.load_decisions()
    one_person = table["verdict"] != "other"
    one_number = table["fec_id_last_winner"] == table["fec_id_candidate"]
    no_number = table["fec_id_candidate"] == ""
    assert (one_number == one_person).all()
    # Dan Quayle in 1978: the files begin in 1980 and he then ran for the Senate.
    assert table.loc[no_number, "race_id"].tolist() == ["1978_us_house_in_04_gen"]
    letter = table["race_id"].str.contains("us_senate").map({True: "S", False: "H"})
    assert (table["fec_id_candidate"].str[0] == letter)[~no_number].all()
    # The files hold mailing addresses. The table names records, never their content.
    assert not table["basis"].str.contains(r"\d+ [A-Z][a-z]+ (?:St|Ave|Road|Street)").any()


def test_the_tracked_decisions_hold_the_known_other_persons():
    table = same_person.load_decisions()
    other = set(table.loc[table["verdict"] == "other", "race_id"])
    assert {"1980_us_house_ca_41_gen", "1994_us_house_ny_19_gen", "2008_us_house_ca_52_gen"} <= other
    gone = table[table["verdict"] == "not_running"]
    assert gone["race_id"].tolist() == ["2002_us_senate_mn_gen"]
    # Two official books say that he died before the election.
    assert (gone[["evidence", "second_evidence"]] != "").all(axis=None)


def test_a_decision_that_does_not_fit_the_returns_stops_the_build(monkeypatch):
    table = same_person.load_decisions().query("race_id == '1980_us_house_ca_41_gen'")
    monkeypatch.setattr(same_person, "load_decisions", lambda: table)
    fits = [(1978, "BOB WILSON", "REPUBLICAN", 60), (1980, "BOB WILSON", "DEMOCRAT", 40)]
    seats, returns = _seats(fits, state="CA", district=41)
    assert check_decisions(returns, seats.reset_index()) == 1
    seats, returns = _seats([fits[0], (1980, "ROBERT WILSON", "DEMOCRAT", 40)], state="CA", district=41)
    with pytest.raises(same_person.DecisionError, match="1980_us_house_ca_41_gen"):
        check_decisions(returns, seats.reset_index())


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"basis": ""}, "must be filled in"),
        ({"verdict": "perhaps"}, "unknown verdict"),
        ({"evidence_sha256": "abc"}, "sha256"),
        ({"second_evidence_sha256": ""}, "sha256"),
    ],
)
def test_an_incomplete_decision_is_refused(tmp_path, change, message):
    first = same_person.load_decisions().query("race_id == '1994_us_house_ny_19_gen'")
    path = tmp_path / "decisions.csv"
    first.assign(**change).to_csv(path, index=False)
    with pytest.raises(same_person.DecisionError, match=message):
        same_person.load_decisions(path)
    pd.concat([first, first]).to_csv(path, index=False)
    with pytest.raises(same_person.DecisionError, match="twice"):
        same_person.load_decisions(path)


def test_the_party_must_be_that_of_the_last_winner():
    seats, returns = _seats([(2014, "ANN ABLE", "DEMOCRAT", 60), (2016, "ANN Q ABLE", "REPUBLICAN", 60)])
    assert seats.loc[2016, "open_seat"]
    left = open_seats_to_check(returns, seats.reset_index())
    assert left["reason"].tolist() == ["another party"]


def test_an_exact_match_does_not_need_the_party():
    """A member who changed parties was found before and is still found."""
    seats, _ = _seats([(2014, "ANN ABLE", "DEMOCRAT", 60), (2016, "ANN ABLE", "REPUBLICAN", 60)])
    assert seats.loc[2016, "incumbent_running"] and seats.loc[2016, "incumbent_match"] == "exact"


@pytest.mark.parametrize(
    ("won_as", "lines", "counts_as"),
    [
        ("DEMOCRAT", ["REPUBLICAN"], "REPUBLICAN"),  # New Jersey 2 in 2020, Jeff Van Drew
        ("OTHER", ["REPUBLICAN"], "REPUBLICAN"),  # Virginia 5 in 2002, Virgil Goode
        ("DEMOCRAT", ["REPUBLICAN", "OTHER"], "REPUBLICAN"),
        ("DEMOCRAT", ["OTHER"], "DEMOCRAT"),  # Connecticut in 2006, Joseph Lieberman
        ("REPUBLICAN", ["REPUBLICAN", "DEMOCRAT"], "REPUBLICAN"),  # both lines
        ("OTHER", ["OTHER"], "OTHER"),
    ],
)
def test_a_member_counts_for_the_large_party_of_this_ballot(won_as, lines, counts_as):
    rows = [(2014, "ANN ABLE", won_as, 60), (2014, "BOB BAKER", "REPUBLICAN", 40)]
    rows += [(2016, "ANN ABLE", party, 30) for party in lines] + [(2016, "CARL COLE", "OTHER", 10)]
    seats, _ = _seats(rows)
    assert seats.loc[2016, "incumbent_running"]
    assert (seats.loc[2016, "last_win_party"], seats.loc[2016, "incumbent_party"]) == (won_as, counts_as)


def test_an_open_seat_keeps_the_party_of_the_last_win():
    seats, _ = _seats([(2014, "ANN ABLE", "DEMOCRAT", 60), (2016, "BOB BAKER", "REPUBLICAN", 60)])
    assert seats.loc[2016, "open_seat"] and seats.loc[2016, "incumbent_party"] == "DEMOCRAT"


def test_two_candidates_who_fit_leave_the_seat_open():
    seats, returns = _seats(
        [
            (2014, "ANN ABLE", "DEMOCRAT", 60),
            (2016, "ANN Q ABLE", "DEMOCRAT", 50),
            (2016, "ANN R ABLE", "DEMOCRAT", 10),
        ]
    )
    assert seats.loc[2016, "open_seat"]
    left = open_seats_to_check(returns, seats.reset_index())
    assert left["reason"].tolist() == ["more than one candidate fits"] * 2


def test_the_list_to_check_names_every_candidate_with_the_surname():
    seats, returns = _seats(
        [
            (2014, "ROBERT ABLE", "DEMOCRAT", 60),
            (2016, "BOB ABLE", "DEMOCRAT", 50),
            (2016, "CARL COLE", "REPUBLICAN", 40),
        ]
    )
    left = open_seats_to_check(returns, seats.reset_index())
    assert left[
        ["incumbent_name", "candidate", "candidate_party", "candidatevotes", "reason"]
    ].values.tolist() == [["ROBERT ABLE", "BOB ABLE", "DEMOCRAT", 50, same_person.OTHER_NAME]]
    none = open_seats_to_check(returns, seats.reset_index().query("cycle == 2014"))
    assert none.empty and "reason" in none.columns

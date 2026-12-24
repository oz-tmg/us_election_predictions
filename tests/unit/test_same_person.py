"""Which spellings count as one person, and who is the sitting member because of it.

The names in the first two lists stand in the returns of 1976 to 2024; the votes are invented.
"""

from __future__ import annotations

import pandas as pd
import pytest

from election_prediction.features import same_person
from election_prediction.features.incumbency import build_incumbency, open_seats_to_check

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
        ]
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


def test_the_party_must_be_that_of_the_last_winner():
    seats, returns = _seats([(2014, "ANN ABLE", "DEMOCRAT", 60), (2016, "ANN Q ABLE", "REPUBLICAN", 60)])
    assert seats.loc[2016, "open_seat"]
    left = open_seats_to_check(returns, seats.reset_index())
    assert left["reason"].tolist() == ["another party"]


def test_an_exact_match_does_not_need_the_party():
    """A member who changed parties was found before and is still found."""
    seats, _ = _seats([(2014, "ANN ABLE", "DEMOCRAT", 60), (2016, "ANN ABLE", "REPUBLICAN", 60)])
    assert seats.loc[2016, "incumbent_running"] and seats.loc[2016, "incumbent_match"] == "exact"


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

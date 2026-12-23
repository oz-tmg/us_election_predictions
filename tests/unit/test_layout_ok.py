"""Oklahoma county results export: county rows summed, every internal check enforced (synthetic)."""

import csv
import io
import zipfile
from pathlib import Path

import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import ok

DAY = "11/3/2026"
SENATE = "FOR UNITED STATES SENATOR"
HOUSE = "FOR UNITED STATES REPRESENTATIVE DISTRICT {:02d}"
COUNTIES = [f"COUNTY {n:02d}" for n in range(1, ok.COUNTIES + 1)]
SPLIT = COUNTIES[0]  # two precincts in district 1 and one in district 2; every other county has two
# candidate number, name, party, (absentee, early, election day) votes in every county
SENATE_CANDIDATES = [
    ("1", "ARR EE", "REP", (1, 2, 7)),
    ("2", "DEE EM", "DEM", (2, 1, 5)),
    ("3", "ELL BEE", "LIB", (0, 0, 1)),
    ("4", "INDY PENDANT", "IND", (0, 1, 1)),
]
HOUSE_CANDIDATES = [("1", "ARR EE", "REP", (1, 1, 3)), ("2", "DEE EM", "DEM", (0, 2, 4))]


def _precincts(county: str) -> int:
    return 3 if county == SPLIT else 2


def _district(county: str) -> int:
    return COUNTIES.index(county) % ok.DISTRICTS + 1


def _line(
    county: str,
    number: str,
    race: str,
    precincts: int,
    candidate: tuple[str, str, str, tuple[int, int, int]],
    *,
    day: str = DAY,
    owner: str = "",
) -> list[str]:
    cand_number, name, party, parts = candidate
    line = [day, county, f"{county} COUNTY", number, race, "", str(precincts), str(precincts)]
    line += [cand_number, name, party, *(str(v) for v in parts), str(sum(parts))]
    # The file writes one comma too many when the last column is empty.
    return [*line, owner] if owner else [*line, "", ""]


def _export(*, districts: tuple[int, ...] = (1, 2, 3, 4, 5), senate: bool = True) -> list[list[str]]:
    rows = [list(ok.HEADER)]
    for county in COUNTIES:
        for choice in (
            ("1", "FOR THE PROPOSAL - YES", "", (1, 1, 1)),
            ("2", "AGAINST THE PROPOSAL - NO", "", (0, 1, 2)),
        ):
            rows.append(_line(county, "30001", "STATE QUESTION NO. 1", _precincts(county), choice))
        rows.append(
            _line(
                county, "10400", "FOR COUNTY ASSESSOR", _precincts(county), HOUSE_CANDIDATES[0], owner=county
            )
        )
        if senate:
            rows += [_line(county, "10010", SENATE, _precincts(county), c) for c in SENATE_CANDIDATES]
        seats = {_district(county): 2}
        if county == SPLIT:
            seats[2] = 1
        for district, precincts in seats.items():
            if district in districts:
                race = HOUSE.format(district)
                rows += [_line(county, f"1001{district}", race, precincts, c) for c in HOUSE_CANDIDATES]
    return rows


def _where(rows: list[list[str]], race: str, county: str = SPLIT, candidate: str = "1") -> list[str]:
    (row,) = [r for r in rows[1:] if (r[4], r[1], r[8]) == (race, county, candidate)]
    return row


def _archive(path: Path, members: dict[str, list[list[str]]]) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, rows in members.items():
            text = io.StringIO(newline="")
            csv.writer(text, lineterminator="\r\n").writerows(rows)
            archive.writestr(name, text.getvalue())
    return path


def test_county_rows_are_summed_for_each_federal_race() -> None:
    races = {(r["office"], r["district_num"]): r for r in ok.oklahoma_rows(_export(), source="synthetic")}

    assert sorted(races, key=str) == [("us_house", n) for n in range(1, 6)] + [("us_senate", None)]
    senate = races[("us_senate", None)]
    assert (senate["dem_votes"], senate["rep_votes"], senate["other_votes"]) == (8 * 77, 10 * 77, 3 * 77)
    assert (senate["winner_party"], senate["state_po"]) == ("REPUBLICAN", "OK")
    # Districts 1 and 2 have sixteen counties each; the split county is in both.
    second = races[("us_house", 2)]
    assert (second["dem_votes"], second["rep_votes"], second["other_votes"]) == (6 * 17, 5 * 17, 0)
    assert races[("us_house", 5)]["dem_votes"] == 6 * 15
    assert second["winner_party"] == "DEMOCRAT"


def test_a_seat_with_no_rows_is_left_out() -> None:
    races = ok.oklahoma_rows(_export(districts=(1, 2, 4, 5), senate=False))
    assert sorted(r["district_num"] for r in races) == [1, 2, 4, 5]


@pytest.mark.parametrize(
    "wording",
    [
        "FOR UNITED STATES SENATOR (UNEXPIRED TERM)",
        "FOR UNITED STATES REPRESENTATIVE DISTRICT 02 (UNEXPIRED TERM)",
        "FOR UNITED STATES REPRESENTATIVE DISTRICT 06",
        "FOR U.S. SENATOR",
        "For United States Senator",
        "FOR U.S. SEN.",
        "FOR US REP DISTRICT 2",
        "FOR UNITED STATES REP DISTRICT 02",
        "FOR UNITED STATES CONG. DISTRICT 2",
        "FOR UNITED-STATES SENATOR",
        "FOR UNITED STATES DELEGATE",
        "FOR SENATOR (UNITED STATES)",
        "FOR FEDERAL SENATOR",
        "FOR SENATOR",
        "FOR REPRESENTATIVE DISTRICT 02",
        "FOR UNITED STATES REPRESENTATIVE DISTRICT \u0660\u0662",
    ],
)
def test_any_other_wording_of_a_federal_race_is_refused(wording: str) -> None:
    rows = _export()
    for row in rows[1:]:
        if row[4] == SENATE:
            row[4] = wording
    with pytest.raises(ValueError, match="unrecognised federal race"):
        ok.oklahoma_rows(rows)


@pytest.mark.parametrize(
    "wording",
    [
        "FOR STATE SENATOR DISTRICT 17 (UNEXPIRED TERM)",
        "FOR STATE REPRESENTATIVE DISTRICT 3",
        "FOR PRESIDENT AND VICE PRESIDENT OF THE UNITED STATES",
        "PROPOSITION U.S. HIGHWAY 1 SALES TAX",
    ],
)
def test_state_and_other_races_are_passed_over(wording: str) -> None:
    rows = _export()
    for row in rows[1:]:
        if row[4] == "FOR COUNTY ASSESSOR":
            row[4] = wording
    assert len(ok.oklahoma_rows(rows)) == 6


def test_a_party_race_is_refused() -> None:
    rows = _export()
    _where(rows, SENATE)[5] = "REP"
    with pytest.raises(ValueError, match="race is for party 'REP', not a general election race"):
        ok.oklahoma_rows(rows)


def test_parts_must_add_up_to_the_row_total() -> None:
    rows = _export()
    _where(rows, SENATE)[14] = "11"
    with pytest.raises(
        ValueError, match="absentee, early and election day votes add up to 10, total says 11"
    ):
        ok.oklahoma_rows(rows)


def test_precincts_still_out_are_refused() -> None:
    rows = _export()
    for row in rows[1:]:
        if (row[4], row[1]) == (HOUSE.format(1), SPLIT):
            row[7] = "1"
    with pytest.raises(ValueError, match="1 of 2 precincts reporting"):
        ok.oklahoma_rows(rows)


def test_counts_that_are_not_whole_numbers_are_refused() -> None:
    # The last two are ten and two in other scripts' digits: the file prints plain digits only.
    odd = ((11, "1,000"), (14, "10.0"), (12, "-2"), (6, ""), (8, "A"), (14, "\u0661\u0660"), (12, "\uff12"))
    for column, text in odd:
        rows = _export()
        _where(rows, SENATE)[column] = text
        with pytest.raises(ValueError, match=f"{ok.HEADER[column]} {text!r} is not a whole number"):
            ok.oklahoma_rows(rows)


def test_candidate_without_a_party_or_a_name_is_refused() -> None:
    rows = _export()
    _where(rows, HOUSE.format(3), COUNTIES[2])[10] = ""
    with pytest.raises(ValueError, match="candidate 'ARR EE' has no party"):
        ok.oklahoma_rows(rows)
    rows = _export()
    _where(rows, HOUSE.format(3), COUNTIES[2])[9] = " "
    with pytest.raises(ValueError, match="candidate 1 has no name"):
        ok.oklahoma_rows(rows)


def test_candidates_must_be_the_same_in_every_county() -> None:
    rows = _export()
    _where(rows, SENATE, COUNTIES[5], "3")[10] = "IND"
    with pytest.raises(ValueError, match=r"us_senate: candidates differ between counties \(COUNTY 06\)"):
        ok.oklahoma_rows(rows)
    rows = _export()
    rows.remove(_where(rows, SENATE, COUNTIES[5], "4"))
    with pytest.raises(ValueError, match="candidates differ between counties"):
        ok.oklahoma_rows(rows)


def test_a_candidate_row_printed_twice_is_refused() -> None:
    rows = _export()
    rows.append(list(_where(rows, HOUSE.format(4), COUNTIES[3])))
    with pytest.raises(ValueError, match="candidate number 1 appears twice"):
        ok.oklahoma_rows(rows)


def test_a_race_under_two_numbers_or_a_shared_number_is_refused() -> None:
    rows = _export()
    for row in rows[1:]:
        if (row[4], row[1]) == (SENATE, COUNTIES[9]):
            row[3] = "10099"
    with pytest.raises(ValueError, match="appears under two race numbers"):
        ok.oklahoma_rows(rows)
    rows = _export()
    for row in rows[1:]:
        if row[4] == "STATE QUESTION NO. 1":
            row[3] = "10010"
    with pytest.raises(ValueError, match="shares its race number with another race"):
        ok.oklahoma_rows(rows)


def test_senate_must_cover_every_county_and_precinct() -> None:
    rows = [r for r in _export() if (r[4], r[1]) != (SENATE, COUNTIES[40])]
    with pytest.raises(ValueError, match="us_senate: rows for 76 of 77 counties"):
        ok.oklahoma_rows(rows)
    rows = _export()
    for row in rows[1:]:
        if (row[4], row[1]) == (SENATE, COUNTIES[40]):
            row[6] = row[7] = "1"
    with pytest.raises(ValueError, match="us_senate: 1 precincts in COUNTY 41, other races there have 2"):
        ok.oklahoma_rows(rows)


def test_a_file_without_all_counties_is_refused() -> None:
    rows = [r for r in _export() if r[1] != COUNTIES[76]]
    with pytest.raises(ValueError, match="rows for 76 counties, Oklahoma has 77"):
        ok.oklahoma_rows(rows)


def test_house_races_must_cover_the_precincts_of_every_county() -> None:
    rows = [r for r in _export() if (r[4], r[1]) != (HOUSE.format(2), SPLIT)]
    with pytest.raises(ValueError, match="U.S. House races cover 2 of 3 precincts in COUNTY 01"):
        ok.oklahoma_rows(rows)
    # Without all five districts the file cannot show which county is missing, only an excess.
    rows = _export(districts=(1, 2, 3, 4))
    for row in rows[1:]:
        if (row[4], row[1]) == (HOUSE.format(2), SPLIT):
            row[6] = row[7] = "2"
    with pytest.raises(ValueError, match="U.S. House races cover 4 of 3 precincts in COUNTY 01"):
        ok.oklahoma_rows(rows)


def test_header_field_count_and_empty_files_are_refused() -> None:
    rows = _export()
    with pytest.raises(ValueError, match="header is not the county results export's 16 columns"):
        ok.oklahoma_rows([rows[0][:-1], *rows[1:]])
    with pytest.raises(ValueError, match="row 3: 15 fields, expected 16"):
        ok.oklahoma_rows([rows[0], rows[1], rows[2][:15], *rows[3:]])
    with pytest.raises(ValueError, match="row 2: 17 fields, expected 16"):
        ok.oklahoma_rows([rows[0], [*rows[1][:16], "X"], *rows[2:]])
    with pytest.raises(ValueError, match="no rows"):
        ok.oklahoma_rows([rows[0]])


def test_a_file_without_a_federal_race_is_refused() -> None:
    with pytest.raises(ValueError, match="no U.S. House or Senate race found"):
        ok.oklahoma_rows(_export(districts=(), senate=False))


def test_a_race_without_votes_is_refused() -> None:
    rows = _export()
    for row in rows[1:]:
        if row[4] == HOUSE.format(5):
            row[11:15] = ["0", "0", "0", "0"]
    with pytest.raises(ValueError, match="us_house 5: no votes"):
        ok.oklahoma_rows(rows)


def test_election_date_must_be_one_november_general_election_day() -> None:
    for day, message in (
        ("6/16/2026", "is not a November general election day"),
        ("11/4/2025", "is not a November general election day"),
        ("11/10/2026", "is not a November general election day"),
        ("2026-11-03", "is not month/day/year"),
        ("13/3/2026", "is not month/day/year"),
    ):
        rows = _export()
        for row in rows[1:]:
            row[0] = day
        with pytest.raises(ValueError, match=message):
            ok.oklahoma_rows(rows)
    rows = _export()
    rows[-1][0] = "11/5/2024"
    with pytest.raises(ValueError, match="more than one election date"):
        ok.oklahoma_rows(rows)


def test_registered_parser_reads_the_zip_as_served_and_the_csv_inside(tmp_path: Path) -> None:
    served = _archive(tmp_path / "served.zip", {"20261103_CountyResults.csv": _export()})
    frame = se.extract("OK", [served])
    assert frame["district_num"].tolist()[:5] == [1, 2, 3, 4, 5]
    assert frame.loc[frame["office"] == "us_senate", ["dem_votes", "rep_votes", "other_votes"]].to_dict(
        "records"
    ) == [{"dem_votes": 616, "rep_votes": 770, "other_votes": 231}]

    with zipfile.ZipFile(served) as archive:
        loose = tmp_path / "Renamed_20261103_CountyResults.csv"
        loose.write_bytes(b"\xef\xbb\xbf" + archive.read("20261103_CountyResults.csv"))
    assert se.extract("OK", [loose]).equals(frame)
    assert not list(tmp_path.glob("**/20261103_CountyResults.csv"))  # nothing was extracted to disk

    assert se.printed_facts("OK", [served]) == {"election_years": {2026}}
    assert se.printed_facts("OK", [loose]) == {"election_years": {2026}}


def test_unsafe_or_unexpected_archives_are_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rows = _export()
    for name in ("results.csv", "folder/20261103_CountyResults.csv", "../20261103_CountyResults.csv"):
        with pytest.raises(ValueError, match=r"is not <yyyymmdd>_CountyResults\.csv"):
            se.extract("OK", [_archive(tmp_path / "odd.zip", {name: rows})])
    two = _archive(tmp_path / "two.zip", {"20261103_CountyResults.csv": rows, "20261103_Readme.csv": rows})
    with pytest.raises(ValueError, match="expected one file inside, found 2"):
        se.extract("OK", [two])
    not_a_zip = tmp_path / "broken.zip"
    not_a_zip.write_bytes(b"not an archive")
    with pytest.raises(ValueError, match="not a readable ZIP archive"):
        se.extract("OK", [not_a_zip])
    with pytest.raises(ValueError, match="expected the county results ZIP or the CSV inside it"):
        se.extract("OK", [tmp_path / "20261103_CountyResults.xlsx"])
    served = _archive(tmp_path / "served.zip", {"20261103_CountyResults.csv": rows})
    with pytest.raises(ValueError, match="expected one county results file, got 2"):
        se.extract("OK", [served, served])

    monkeypatch.setattr(ok, "MAX_BYTES", 1000)
    with pytest.raises(ValueError, match="is larger than 1000 bytes"):
        se.extract("OK", [served])
    loose = tmp_path / "20261103_CountyResults.csv"
    with zipfile.ZipFile(served) as archive:
        loose.write_bytes(archive.read(loose.name))
    with pytest.raises(ValueError, match="larger than 1000 bytes"):
        se.extract("OK", [loose])


def test_file_name_date_must_match_the_rows_and_text_must_be_utf8(tmp_path: Path) -> None:
    other_year = _archive(tmp_path / "served.zip", {"20241105_CountyResults.csv": _export()})
    with pytest.raises(ValueError, match="rows are dated 2026-11-03, the file name says 20241105"):
        se.extract("OK", [other_year])
    latin = tmp_path / "20261103_CountyResults.csv"
    latin.write_bytes(",".join(ok.HEADER).encode() + b"\r\n" + "11/3/2026,\xd1".encode("latin-1"))
    with pytest.raises(ValueError, match="not UTF-8 text"):
        se.extract("OK", [latin])
    with pytest.raises(ValueError, match="not UTF-8 text"):
        se.printed_facts("OK", [latin])


def test_printed_facts_need_the_layout_and_return_no_label(tmp_path: Path) -> None:
    rows = _export()
    wrong = _archive(tmp_path / "wrong.zip", {"20261103_CountyResults.csv": [["a", "b"], *rows[1:]]})
    with pytest.raises(ValueError, match="header is not the county results export"):
        se.printed_facts("OK", [wrong])
    for row in rows[1:]:
        row[0] = "unknown"
    undated = _archive(tmp_path / "undated.zip", {"20261103_CountyResults.csv": rows})
    assert se.printed_facts("OK", [undated]) == {}

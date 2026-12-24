"""Reading the economic files of the 2028 plan. All numbers here are invented."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import economics_2028 as read

REFERENCE = Path(__file__).resolve().parents[2] / "data/reference"


def test_vintage_column_is_the_third_quarter_of_the_election_year():
    rows = [
        ["DATE", "NDPI86Q2", "NDPI86Q3", "NDPI86Q4"],
        ["1986:Q1", 9.0, 10.0, 11.0],
        ["1986:Q2", "#N/A", 12.0, 13.0],
        ["1986:Q3", "#N/A", "#N/A", 14.0],
    ]
    name, values = read.vintage_column(rows, cycle=1986)
    assert name == "NDPI86Q3"
    assert values == {"1986:Q1": 10.0, "1986:Q2": 12.0}


def test_vintage_column_refuses_a_period_after_the_information_date():
    rows = [["DATE", "RUC86Q3"], ["1986:06", 7.0], ["1986:09", 7.1]]
    with pytest.raises(read.EconomicInputError, match="after the information date"):
        read.vintage_column(rows, cycle=1986)


def test_vintage_column_must_be_there_once():
    with pytest.raises(read.EconomicInputError, match="0 columns"):
        read.vintage_column([["DATE", "X86Q2"], ["1986:Q1", 1.0]], cycle=1986)


@pytest.mark.parametrize("cycle", [2026, 2028, 2025])
def test_no_election_after_2024(cycle):
    with pytest.raises(read.EconomicInputError):
        read.check_cycle(cycle)


def test_missing_value_is_an_error_not_a_guess():
    with pytest.raises(read.EconomicInputError, match="no value for 1970:Q2"):
        read.need({"1970:Q1": 1.0}, "1970:Q2", "income")


def _cpi_file(path, rows, status="REQUEST_SUCCEEDED"):
    data = [{"year": y, "period": m, "value": v} for y, m, v in rows]
    path.write_text(
        json.dumps({"status": status, "Results": {"series": [{"seriesID": read.CPI_NEW_BASE, "data": data}]}})
    )
    return path


def test_prices_use_the_value_first_printed_for_june_2000(tmp_path):
    path = _cpi_file(
        tmp_path / "a.json",
        [("2000", "M06", "999.9"), ("1999", "M06", "166.2"), ("1999", "M13", "1.0"), ("2025", "M06", "1.0")],
    )
    prices = read.read_cpi([path])
    assert prices[read.CPI_NEW_BASE, 2000, 6] == 172.3
    assert prices[read.CPI_NEW_BASE, 1999, 6] == 166.2
    assert len(prices) == 2  # no yearly average, nothing after 2024


def test_the_three_corrected_prices_are_those_of_the_list():
    table = pd.read_csv(REFERENCE / "cpi_known_on_august_15.csv")
    changed = table[table["value_in_bls_file"].ne(table["value_used"])]
    listed = {
        (series, *map(int, month.split("-"))): value
        for series, month, value in zip(
            changed["series"], changed["month"], changed["value_used"], strict=True
        )
    }
    assert listed == read.CPI_AS_FIRST_PRINTED
    # Each of them enters one election only, so one value for each month is enough.
    assert table[table["month"].isin(changed["month"])].groupby("month")["cycle"].nunique().eq(1).all()


def test_the_label_of_the_prices_says_what_was_compared():
    table = pd.read_csv(REFERENCE / "cpi_known_on_august_15.csv")
    for cycle, rows in table.groupby("cycle"):
        label = read.cpi_label(int(cycle))
        assert "not compared" not in label and rows["evidence"].ne("open").all()
        assert ("as printed at the time" in label) == rows["value_in_bls_file"].ne(rows["value_used"]).any()
        assert "release of July" not in label


def test_prices_stop_when_two_files_disagree(tmp_path):
    one = _cpi_file(tmp_path / "a.json", [("1999", "M06", "166.2")])
    two = _cpi_file(tmp_path / "b.json", [("1999", "M06", "166.3")])
    with pytest.raises(read.EconomicInputError, match="two values"):
        read.read_cpi([one, two])
    with pytest.raises(read.EconomicInputError, match="did not answer"):
        read.read_cpi([_cpi_file(tmp_path / "c.json", [], status="REQUEST_NOT_PROCESSED")])


def _row(name, values):
    return f"{name}..... " + " ".join(f"{v:,.1f}" for v in [*values, 1.0, 1.0, 1.0, 1.0])


def _release(*, spoil=None, day="July 18, 2008", growth=1.02):
    """Pages of an invented June release with the table headings of the real one."""
    front = f"Regional and State Employment and Unemployment: June 2008\nFriday, {day}\n"
    labor, jobs, raw = [], [], []
    for i, name in enumerate(read.STATES):
        force = [1000.0 + i, 1001.0 + i, 1002.0 + i, 1003.0 + i]
        out = [50.0, 51.0, 52.0, 60.0]
        rates = [round(100 * u / f, 1) for u, f in zip(out, force, strict=True)]
        if spoil == name:
            rates[3] += 1.0
        labor.append(f"{name}........| " + " | ".join(f"{v:,.1f}" for v in [*force, *out, *rates]))
        first = 2000.0 + i
        jobs.append(_row(name + "(1)", [first, first + 5, first + 6, first * growth]))
        raw.append(_row(name, [first - 5, first + 1, first, first * growth]))
    payroll = "Employees on nonfarm payrolls by state and selected industry sector,"
    headings = {
        "Table 3.  Civilian labor force and unemployment by state,\nseasonally adjusted": labor,
        f"Table 5.  {payroll}\nseasonally adjusted": jobs,
        f"Table 6.  {payroll}\nnot seasonally adjusted": raw,
    }
    return [front, *["\n".join([heading, *rows]) for heading, rows in headings.items()]]


def test_state_release_gives_june_and_june_before():
    pages = _release()
    table = read.parse_state_release(pages, pages, cycle=2008)
    assert len(table) == 51
    row = table.set_index("state_po").loc["AL"]
    assert row["unemployment_june_before"] == 5.0
    assert row["unemployment_june"] == 6.0
    assert (row["jobs_june_before"], row["jobs_june"]) == (2000.0, 2040.0)
    assert row["data_vintage"] == "2008-07-18"
    assert row["known_by_date"] == "2008-08-15"


def test_state_release_stops_when_a_rate_does_not_fit_its_counts():
    pages = _release(spoil="Ohio")
    with pytest.raises(read.EconomicInputError, match="OH: rate"):
        read.parse_state_release(pages, pages, cycle=2008)


def test_state_release_stops_when_the_two_readings_differ():
    other = _release(growth=1.021)
    with pytest.raises(read.EconomicInputError, match="two readings differ"):
        read.parse_state_release(_release(), other, cycle=2008)


def test_state_release_stops_when_the_two_payroll_tables_differ():
    pages = _release()
    pages[3] = _release(growth=1.05)[3]
    with pytest.raises(read.EconomicInputError, match="job growth differs"):
        read.parse_state_release(pages, pages, cycle=2008)


def test_state_release_stops_on_the_wrong_file():
    pages = _release(day="August 19, 2008")
    with pytest.raises(read.EconomicInputError, match="do not show the date"):
        read.parse_state_release(pages, pages, cycle=2008)
    with pytest.raises(read.EconomicInputError, match="do not name June 2010"):
        read.parse_state_release(pages, pages, cycle=2010)


def test_state_release_stops_when_a_state_is_missing():
    pages = _release()
    pages[1] = "\n".join(line for line in pages[1].split("\n") if not line.startswith("Utah"))
    with pytest.raises(read.EconomicInputError, match="UT: no row"):
        read.parse_state_release(pages, pages, cycle=2008)


def test_every_release_was_known_on_august_15():
    for cycle, day in read.STATE_RELEASE_DATES.items():
        assert date(cycle, 7, 1) < date.fromisoformat(day) < read.information_date(cycle)
    assert sorted(read.STATE_RELEASE_DATES) == list(range(1994, 2026, 2))


def test_virginia_is_not_west_virginia():
    pages = _release()
    tables = read.state_rows(pages)
    assert tables["jobs_sa"]["WV"] != tables["jobs_sa"]["VA"]
    assert set(tables["labor_sa"]) == set(read.STATES.values())


def test_letters_written_as_numbers_are_read():
    assert read._decode("/G74/G85/G78/G69/G32/G50/G48/G48/G50") == "JUNE 2002"
    assert read._decode("/G46._/G77") == ".M"


def test_receipt_names_the_file_but_not_the_machine(tmp_path):
    path = tmp_path / "data/raw/source=bls_cpi_u_unadjusted/a.json"
    path.parent.mkdir(parents=True)
    path.write_text("{}")
    receipt = read.file_snapshot(
        path,
        source_id="bls_cpi_u_unadjusted",
        url="https://example.org",
        acquired_at="2026-12-24T00:00:00+00:00",
        cycle="1969-1978",
        root=tmp_path,
    )
    assert receipt.raw_path == "data/raw/source=bls_cpi_u_unadjusted/a.json"
    stored = list((tmp_path / "data/manifests").glob("*.json"))
    assert len(stored) == 1
    assert str(tmp_path) not in stored[0].read_text()
    with pytest.raises(read.EconomicInputError, match="unregistered"):
        read.file_snapshot(path, source_id="x", url="", acquired_at="", cycle="", root=tmp_path)

"""Alabama: the certified 2026 canvass, the election-night export and 2024 precinct sheets."""

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import pytest

from election_prediction.data import state_extraction as se
from election_prediction.data import state_fetchers as sf
from election_prediction.data.state_layouts import al

HOUSE6 = "UNITED STATES REPRESENTATIVE, 6TH CONGRESSIONAL DISTRICT"


def _sheet(rows: list[list[object]]) -> pd.DataFrame:
    head = ["Contest Title", "Party", "Candidate", "1 TOWN HALL", "ABSENTEE", "PROVISIONAL"]
    return pd.DataFrame([head, *rows]).astype(str)


def test_precinct_sheet_sums_precinct_columns_and_drops_over_under_votes():
    sheet = _sheet(
        [
            ["BALLOTS CAST - TOTAL", "", "Ballots Cast - Total", 500, 40, 2],
            ["PRESIDENT AND VICE PRESIDENT OF THE UNITED STATES", "DEM", "A", 1, 1, 1],
            [HOUSE6 + "   ", "DEM", "Dee", 100, 20, 1],
            [HOUSE6, "REP", "Arr", 200, 10, 0],
            [HOUSE6, "NON", "Write-In", 3, 0, 0],
            [HOUSE6, "", "Over Votes", 9, 9, 9],
            [HOUSE6, "nan", "Under Votes", 7, 7, 7],
        ]
    )
    got = al.precinct_sheet_candidates(sheet, source="x.xls")
    assert [(r["district"], r["party"], r["votes"]) for r in got] == [
        (6, "DEM", 121),
        (6, "REP", 210),
        (6, "NON", 3),
    ]
    race = al._races(pd.DataFrame(got), source="x").iloc[0]
    assert (race["dem_votes"], race["rep_votes"], race["other_votes"]) == (121, 210, 3)


def test_precinct_sheet_refuses_unknown_layout_and_partyless_candidate():
    with pytest.raises(ValueError, match="Contest Title/Party/Candidate"):
        al.precinct_sheet_candidates(pd.DataFrame([["Contest", "Party", "Candidate", "P1"]]), source="x")
    with pytest.raises(ValueError, match="no party code"):
        al.precinct_sheet_candidates(_sheet([[HOUSE6, "", "Somebody", 1, 0, 0]]), source="x")
    with pytest.raises(ValueError, match="not a non-negative whole number"):
        al.precinct_sheet_candidates(_sheet([[HOUSE6, "DEM", "Dee", "1.5", 0, 0]]), source="x")


def test_precinct_sheet_refuses_a_total_column():
    sheet = _sheet([[HOUSE6, "DEM", "Dee", 100, 20, 1]])
    with pytest.raises(ValueError, match="count every vote twice"):
        al.precinct_sheet_candidates(sheet.replace("PROVISIONAL", "TOTAL VOTES"), source="x")


def _export(rows: list[tuple[str, str, str, str, int, str]]) -> pd.DataFrame:
    cols = ["County Code", "Contest Code", "Contest Title", "Candidate Number", "Votes", "Party Code"]
    frame = pd.DataFrame([dict(zip(cols, r, strict=True)) for r in rows]).astype(str)
    return frame.assign(**{"Election Title": "2026 GENERAL ELECTION", "Candidate Name": "n"})


def test_export_sums_counties_and_skips_special_contests(tmp_path):
    senate = "UNITED STATES SENATOR" + " " * 30
    table = _export(
        [
            ("01", "100", senate, "001", 10, "DEM"),
            ("01", "100", senate, "002", 20, "REP"),
            ("01", "100", senate, "003", 1, "NON"),
            ("02", "100", senate, "001", 5, "DEM"),
            ("02", "100", senate, "002", 7, "REP"),
            ("02", "100", senate, "004", 2, "IND"),
            ("01", "200", "UNITED STATES REPRESENTATIVE, 2ND CONGRESSIONAL DISTRICT", "001", 4, "DEM"),
            ("01", "300", "UNITED STATES SENATOR (SPECIAL ELECTION, UNEXPIRED TERM)", "001", 99, "DEM"),
            ("01", "400", "GOVERNOR", "001", 50, "REP"),
        ]
    )
    path = tmp_path / "export.xlsx"
    with pd.ExcelWriter(path) as writer:
        table.to_excel(writer, sheet_name="AllResults", index=False)
        pd.DataFrame({"County Code": ["01"]}).to_excel(writer, sheet_name="Statistics", index=False)
    out = al.export_races(path)
    with pytest.raises(ValueError, match="the 2026 export is superseded"):
        se.extract("AL", [path])
    senate_row = out[out["office"] == "us_senate"].iloc[0]
    assert (senate_row["dem_votes"], senate_row["rep_votes"], senate_row["other_votes"]) == (15, 27, 3)
    assert senate_row["winner_party"] == "REPUBLICAN"
    assert out[out["office"] == "us_house"]["district_num"].tolist() == [2]


def test_export_fails_loudly_on_unexpected_structure():
    good = ("01", "100", "UNITED STATES SENATOR", "001", 10, "DEM")
    with pytest.raises(ValueError, match="repeated county/contest/candidate"):
        al.export_candidates(_export([good, good]), source="x")
    with pytest.raises(ValueError, match="unrecognized federal contest"):
        al.export_candidates(
            _export([("01", "1", "UNITED STATES REPRESENTATIVE AT LARGE", "1", 1, "DEM")]), source="x"
        )
    with pytest.raises(ValueError, match="missing columns"):
        al.export_candidates(_export([good]).drop(columns="Party Code"), source="x")
    with pytest.raises(ValueError, match="expected one general election"):
        al.export_candidates(
            _export([good]).assign(**{"Election Title": "2026 PRIMARY ELECTION"}), source="x"
        )
    with pytest.raises(ValueError, match="several contest codes"):
        al.export_candidates(
            _export([good, ("02", "101", "UNITED STATES SENATOR", "001", 10, "DEM")]), source="x"
        )


PAGE = """
<h2>Unofficial Election Night Results</h2>
<td class="enrContestHeader">GOVERNOR   </td>
<td class="enrCandidateListItemCol enrCandNameCol" style="text-align: left;">A B   (DEM)</td>
<td class="enrCandidateListItemCol enrCandVoteNumCol"><div class="numberValue">9</div></td>
<td class="enrContestHeader">UNITED STATES REPRESENTATIVE, 1ST CONGRESSIONAL DISTRICT   </td>
<td class="enrCandidateListItemCol enrCandNameCol" style="text-align: left;">Dee Em        (DEM)</td>
<td class="x enrCandVotePerCol"><div class="numberValue"><span>40.0%</span></div></td>
<td class="enrCandidateListItemCol enrCandVoteNumCol"><div class="numberValue">1,234</div></td>
<td class="enrAltCandidateListItemCol enrCandNameCol" style="text-align: left;">Arr Ee   (REP)</td>
<td class="enrAltCandidateListItemCol enrCandVoteNumCol"><div class="numberValue">2,000</div></td>
<td class="enrCandidateListItemCol enrCandNameCol" style="text-align: left;">Write-In   (NON)</td>
<td class="enrCandidateListItemCol enrCandVoteNumCol"><div class="numberValue">7</div></td>
"""


def test_results_page_totals():
    totals = al.page_totals(PAGE)
    assert totals.to_dict("records") == [
        {"office": "us_house", "district_num": 1, "dem_votes": 1234, "rep_votes": 2000}
    ]


# ------------------------------------------------------------- certified canvass

Reviewed = tuple[Path, Path]


@pytest.fixture
def reviewed(tmp_path: Path) -> Reviewed:
    """Synthetic PDF bytes bound to the reviewed transcription of the public canvass."""
    meta = json.loads(al.REVIEW_MANIFEST.read_text())
    for kind in ("candidate", "county"):
        name = meta[f"{kind}_file"]
        (tmp_path / name).write_bytes((al.REVIEW_MANIFEST.parent / name).read_bytes())
    pdf = tmp_path / "synthetic.pdf"
    pdf.write_bytes(b"%PDF-synthetic aggregate fixture, not a real election release\n")
    meta["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
    manifest = tmp_path / "review.json"
    manifest.write_text(json.dumps(meta))
    return pdf, manifest


def _rewrite(manifest: Path, kind: str, change: Callable[[pd.DataFrame], pd.DataFrame]) -> None:
    """Change a transcription and record its new checksum, as a careless correction would."""
    meta = json.loads(manifest.read_text())
    path = manifest.parent / meta[f"{kind}_file"]
    data = change(pd.read_csv(path, dtype=str, keep_default_na=False))
    data.to_csv(path, index=False)
    meta |= {f"{kind}_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), f"{kind}_rows": len(data)}
    manifest.write_text(json.dumps(meta))


def test_every_certified_total_as_read_on_the_page_images(reviewed: Reviewed) -> None:
    pdf, manifest = reviewed
    rows = al.certified_races(pdf, manifest_path=manifest)
    got = {
        None if pd.isna(r["district_num"]) else int(r["district_num"]): (
            r["dem_votes"],
            r["rep_votes"],
            r["other_votes"],
            r["winner_party"],
        )
        for r in rows.to_dict(orient="records")
    }
    assert got == {
        None: (759018, 918207, 2042, "REPUBLICAN"),
        1: (95812, 137578, 191, "REPUBLICAN"),
        2: (124822, 107209, 339, "DEMOCRAT"),
        3: (80124, 141964, 306, "REPUBLICAN"),
        4: (53740, 160203, 271, "REPUBLICAN"),
        5: (125311, 142386, 294, "REPUBLICAN"),
        6: (111203, 150107, 258, "REPUBLICAN"),
        7: (173034, 75872, 170, "DEMOCRAT"),
    }
    assert rows["outcome_resolved"].all() and set(rows["election_round"]) == {"general"}


def test_changed_canvass_or_transcription_is_refused(reviewed: Reviewed) -> None:
    pdf, manifest = reviewed
    county = manifest.parent / json.loads(manifest.read_text())["county_file"]
    original = county.read_text()
    county.write_text(original.replace("100606", "100607", 1))
    with pytest.raises(ValueError, match="reviewed county transcription is not the recorded file"):
        al.certified_races(pdf, manifest_path=manifest)
    county.write_text(original)
    pdf.write_bytes(pdf.read_bytes() + b"revised")
    with pytest.raises(ValueError, match="canvass changed"):
        al.certified_races(pdf, manifest_path=manifest)


@pytest.mark.parametrize(
    ("kind", "change", "message"),
    [
        ("county", lambda d: d.replace({"votes": {"100606": "100607"}}), "do not add up"),
        ("county", lambda d: d[~(d["county"].eq("Mobile") & d["district_num"].eq("1"))], "do not add up"),
        ("county", lambda d: d[~d["county"].eq("Bullock") | ~d["votes"].eq("")], "every candidate"),
        ("county", lambda d: pd.concat([d, d.tail(1)]), "a county is repeated"),
        ("candidate", lambda d: d.replace({"votes": {"173034": "173043"}}), "do not add up"),
        ("candidate", lambda d: d[~d["district_num"].eq("7")], "all seven House contests"),
        ("candidate", lambda d: d.assign(winner=d["party"].eq("D").astype(int)), "winner conflicts"),
        ("candidate", lambda d: d.replace({"votes": {"191": ""}}), "must be a whole number"),
    ],
)
def test_a_misread_figure_is_refused_even_with_a_new_checksum(
    reviewed: Reviewed, kind: str, change: Callable[[pd.DataFrame], pd.DataFrame], message: str
) -> None:
    pdf, manifest = reviewed
    _rewrite(manifest, kind, change)
    with pytest.raises(ValueError, match=message):
        al.certified_races(pdf, manifest_path=manifest)


@pytest.mark.parametrize("response", [None, b"<html>page not found</html>", b"PK export workbook"])
def test_fetch_never_falls_back_to_the_export(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, response: bytes | None
) -> None:
    requests = []

    def get(opener, url):
        requests.append(url)
        if response is None:
            raise OSError("unreadable certified source")
        return response

    monkeypatch.setattr(sf, "_get", get)
    with pytest.raises((OSError, RuntimeError)):
        al.fetch_alabama(tmp_path)
    assert requests == [al.PDF_URL] and not list(tmp_path.iterdir())


@pytest.mark.parametrize(("revised", "label"), [(b"", "official"), (b" revised", "unknown")])
def test_label_belongs_to_the_reviewed_bytes_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, revised: bytes, label: str
) -> None:
    body = b"%PDF- synthetic"
    meta = {**al.reviewed_manifest(), "pdf_sha256": hashlib.sha256(body).hexdigest()}
    monkeypatch.setattr(al, "reviewed_manifest", lambda: meta)
    monkeypatch.setattr(sf, "_get", lambda opener, url: body + revised)
    assert al.fetch_alabama(tmp_path).labelled == label


def test_the_canvass_is_read_alone(reviewed: Reviewed) -> None:
    pdf, _ = reviewed
    with pytest.raises(ValueError, match="canvass PDF alone"):
        se.extract("AL", [pdf, pdf])
    with pytest.raises(ValueError, match="canvass changed"):
        se.extract("AL", [pdf])  # not the bytes that were reviewed

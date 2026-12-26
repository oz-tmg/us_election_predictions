"""Maine's ranked-choice Summary Report (synthetic). The PDF: one round read as data, every
figure on the page checked, anything that would mean another round refused. The csv: every
round read, each figure required to follow from the others."""

import csv
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from election_prediction.data import state_extraction as se
from election_prediction.data.state_layouts import me_rcv

# Each printed line as its cells: 520 + 480 = 1,000 continuing, 50 exhausted, 1,050 in all.
REPORT = [
    ("Report Name", "Summary Report"),
    ("Election Name", "General Election"),
    ("Election Date", "11/5/2024"),
    ("Office Title", "Rep. to Congress - District 2"),
    ("Candidate Names", "Votes", "Percentage", "Transfer"),
    ("Em, Dee Q.", "520", "52.00%", "0"),
    ("Ee, Arr", "480", "48.00%", "0"),
    ("Ballots Exhausted", "50", "", "0"),
    ("Continuing Ballots", "1,000", "", "0"),
    ("TOTAL", "1,050", "", "0"),
    ("Winning threshold", "501"),
    ("Generated: 11/15/2024 18:57",),
    ("Ballots Exhausted = Undervotes (skipped races) + Overvotes (invalid votes)",),
    ("Total = Ballot Exhausted + Continuing Ballots",),
    ("Winning Threshold = [Continuing ballots/(Vote for [number] +1)] + 1",),
    ('"*" symbol signifies elimination due to Tie Resolution.',),
]
COVER = [("MAINE STATE LEGISLATURE",), ("LAW AND LEGISLATIVE DIGITAL LIBRARY",)]

Line = tuple[str, ...]


def _with(changes: dict[str, Line | None]) -> list[Line]:
    """The report with the lines that begin with a key replaced, or left out for ``None``."""
    changes, out = dict(changes), []
    for line in REPORT:
        new = changes.pop(line[0], line)
        if new is not None:
            out.append(new)
    assert not changes
    return out


def _lines(cells: list[Line]) -> list[str]:
    return ["     ".join(line) for line in cells]


def _read(cells: list[Line]) -> me_rcv.RankedChoiceSummary:
    return me_rcv.summary_report(_lines(cells), source="synthetic")


def test_the_round_and_the_elected_candidate_are_returned_as_printed() -> None:
    report = _read(REPORT)
    assert (report.election_date, report.election_year) == ("11/5/2024", 2024)
    assert report.contest == "Rep. to Congress - District 2"
    assert report.rounds == (me_rcv.Round({"Em, Dee Q.": 520, "Ee, Arr": 480}, 50, 1000),)
    assert report.final_round is report.rounds[-1]
    assert (report.ballots, report.threshold, report.elected) == (1050, 501, "Em, Dee Q.")


def test_the_report_is_not_a_results_reader() -> None:
    assert se.PARSERS["ME"].__module__.endswith(".me")
    assert not [name for name, fn in se.PARSERS.items() if fn.__module__ == me_rcv.__name__]
    assert not [name for name, fn in se.PRINTED_FACTS.items() if fn.__module__ == me_rcv.__name__]


def test_a_letter_for_a_digit_is_taken_only_in_a_percentage_the_votes_confirm() -> None:
    changes = {
        "Em, Dee Q.": ("Em, Dee Q.", "525", "52.S0%", "0"),
        "Ee, Arr": ("Ee, Arr", "475", "47.S0%", "0"),
    }
    assert _read(_with(changes)).final_round.votes == {"Em, Dee Q.": 525, "Ee, Arr": 475}
    with pytest.raises(ValueError, match=r"percentage S2.00% of Em, Dee Q. does not match the votes"):
        _read(
            _with(
                {
                    "Em, Dee Q.": ("Em, Dee Q.", "580", "S2.00%", "0"),
                    "Ee, Arr": ("Ee, Arr", "420", "42.00%", "0"),
                }
            )
        )
    with pytest.raises(ValueError, match="percentage 'S2.O0'% of Em, Dee Q. is not readable"):
        _read(_with({"Em, Dee Q.": ("Em, Dee Q.", "520", "S2.O0%", "0")}))
    with pytest.raises(ValueError, match="unreadable candidate row"):
        _read(_with({"Em, Dee Q.": ("Em, Dee Q.", "S20", "52.00%", "0")}))


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"Report Name": ("Report Name", "Cast Vote Record")}, "not a ranked-choice Summary Report"),
        ({"Report Name": None}, "not a ranked-choice Summary Report"),
        ({"Office Title": None}, "not a ranked-choice Summary Report"),
        (
            {"Election Name": ("Election Name", "Primary Election")},
            "'Primary Election', not General Election",
        ),
        ({"Election Date": ("Election Date", "11/5/24")}, "'11/5/24' is not month/day/year"),
        ({"Election Date": ("Election Date", "31/5/2024")}, "'31/5/2024' is not month/day/year"),
        (
            {"Election Date": ("Election Date", "11/6/2024")},
            "11/6/2024 is not a November general election day",
        ),
    ],
)
def test_the_heading_must_be_a_general_elections_summary_report(
    changes: dict[str, Line | None], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        _read(_with(changes))
    with pytest.raises(ValueError, match="not a ranked-choice Summary Report"):
        me_rcv.summary_report([], source="synthetic")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        (
            {"Em, Dee Q.": ("Em, Dee Q.", "521", "52.00%", "0")},
            "candidates add up to 1001, Continuing Ballots is 1000",
        ),
        (
            {"Ballots Exhausted": ("Ballots Exhausted", "51", "0")},
            "exhausted and continuing ballots add up to 1051, TOTAL is 1050",
        ),
        ({"Winning threshold": ("Winning threshold", "500")}, "threshold 500 is not half of 1000"),
        ({"Ee, Arr": ("Ee, Arr", "480", "48.02%", "0")}, "percentage 48.02% of Ee, Arr does not match"),
        ({"Ee, Arr": ("Em, Dee Q.", "480", "48.00%", "0")}, "Em, Dee Q. is listed twice"),
        ({"Ee, Arr": None}, "fewer than two candidates"),
        ({"TOTAL": None}, "stands where the TOTAL row is expected"),
        ({"Winning threshold": None}, "stands where the Winning threshold row is expected"),
        (
            {
                "Em, Dee Q.": ("Em, Dee Q.", "500", "50.00%", "0"),
                "Ee, Arr": ("Ee, Arr", "500", "50.00%", "0"),
            },
            "no candidate reaches the winning threshold of 501",
        ),
    ],
)
def test_every_figure_of_the_page_must_fit_the_others(changes: dict[str, Line | None], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _read(_with(changes))


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        (
            {"Candidate Names": ("Candidate Names", *("Votes", "Percentage", "Transfer") * 2)},
            "only a report of one round has been seen",
        ),
        ({"Ee, Arr": ("Ee, Arr", "480", "48.00%", "-480")}, "unreadable candidate row"),
        ({"Ee, Arr": ("Ee, Arr", "480", "48.00%", "0", "0", "0.00%", "0")}, "unreadable candidate row"),
        ({"Ee, Arr": ("Ee, Arr *", "480", "48.00%", "0")}, "unreadable candidate row"),
        ({"Em, Dee Q.": ("Em, Dee Q.", "520", "52.00%", "20")}, "votes were transferred"),
        ({"Ballots Exhausted": ("Ballots Exhausted", "50", "3")}, "votes were transferred"),
        ({"Generated: 11/15/2024 18:57": ("Round 2",)}, "more figures follow the table"),
        ({"Generated: 11/15/2024 18:57": ("Em, Dee Q.", "1,020")}, "more figures follow the table"),
    ],
)
def test_a_sign_of_another_round_is_refused(changes: dict[str, Line | None], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _read(_with(changes))


def test_only_the_librarys_cover_page_may_stand_beside_the_report() -> None:
    report, cover = _lines(REPORT), _lines(COVER)
    assert me_rcv.report_pages([cover, report]) == me_rcv.report_pages([report])
    for pages, count in (([report, report], 2), ([report, []], 2), ([report, ["Page 2"]], 2), ([cover], 0)):
        with pytest.raises(ValueError, match=f"synthetic: {count} pages besides the law library's cover"):
            me_rcv.report_pages(pages, source="synthetic")


def _pdf(path: Path, pages: list[list[Line]]) -> Path:
    """A small PDF with a text layer: each line's cells at fixed columns, one line under another."""
    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Courier"),
        }
    )
    for cells in pages:
        page = writer.add_blank_page(width=792, height=612)
        text = ["BT /F1 9 Tf"]
        for k, line in enumerate(cells):
            for x, cell in zip((36, 230, 330, 430), line, strict=False):
                escaped = cell.replace("(", r"\(").replace(")", r"\)")
                text.append(f"1 0 0 1 {x} {560 - 20 * k} Tm ({escaped}) Tj")
        stream = DecodedStreamObject()
        stream.set_data("\n".join([*text, "ET"]).encode("latin-1"))
        page[NameObject("/Contents")] = stream
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
    writer.write(path)
    return path


def test_a_pdf_is_read_through_its_text_layer(tmp_path: Path) -> None:
    path = _pdf(tmp_path / "report.pdf", [COVER, REPORT])
    assert me_rcv.is_pdf(path)
    assert me_rcv.read_summary(path) == _read(REPORT)

    broken = tmp_path / "broken.pdf"
    broken.write_bytes(path.read_bytes()[:200])
    with pytest.raises(ValueError, match="broken.pdf: not a readable PDF"):
        me_rcv.read_summary(broken)
    other = tmp_path / "other.txt"
    other.write_bytes(b"not a PDF")
    assert not me_rcv.is_pdf(other)
    with pytest.raises(FileNotFoundError):
        me_rcv.is_pdf(tmp_path / "absent.pdf")


# The summary csv: 1,028 ballots, a majority of the active ones in round 1, and one elimination.
CSV = """\
Contest Information
Generated By,RCTab 2.1.0
CSV Format Version,1
Type of Election,Single-Winner
Contest,Rep. to Congress
Jurisdiction,District 2
Office,
Date,11/3/2026
Winner(s),"Ee, Arr"
Final Threshold,498

Contest Summary
Number to be Elected,1
Number of Candidates,3
Total Number of Ballots,1028
Number of Undervotes (No Rankings),18

Rounds,Round 1 Votes,% of vote,transfer,Round 2 Votes,% of vote,transfer,Round 3 Votes,% of vote,transfer
Eliminated,,,,Write-in,,,,,
Elected,"Ee, Arr",,,,,,,,
"Ee, Arr",500,50.25%,0,500,50.25%,4,504,50.90%,0
"Em, Dee",480,48.24%,0,480,48.24%,6,486,49.09%,0
Write-in,15,1.50%,0,15,1.50%,-15,0,0.00%,0
Active Ballots,995,,,995,,,990,,
Current Round Threshold,498,,,498,,,498,,
Inactive Ballots by Overvotes,5,,0,5,,1,6,,0
Inactive Ballots by Skipped Rankings,10,,0,10,,0,10,,0
Inactive Ballots by Exhausted Choices,0,,0,0,,4,4,,0
Inactive Ballots by Repeated Rankings,0,,0,0,,0,0,,0
Inactive Ballots Total,15,,0,15,,5,20,,0
"""


def _csv(path: Path, *changes: tuple[str, str], text: str = CSV) -> Path:
    """The csv with each text, which has to be in it once, replaced by another."""
    for old, new in changes:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    path.write_text(text)
    return path


def test_every_round_of_the_csv_is_returned(tmp_path: Path) -> None:
    report = me_rcv.read_csv_summary(_csv(tmp_path / "report.csv"))
    assert (report.election_date, report.election_year) == ("11/3/2026", 2026)
    assert report.contest == "Rep. to Congress District 2"
    first = me_rcv.Round({"Ee, Arr": 500, "Em, Dee": 480, "Write-in": 15}, 33, 995)
    assert report.rounds == (first, first, me_rcv.Round({"Ee, Arr": 504, "Em, Dee": 486}, 38, 990))
    assert (report.ballots, report.threshold, report.elected) == (1028, 498, "Ee, Arr")
    # The state's file has every row filled up to one width, and other line ends.
    path = tmp_path / "padded.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        csv.writer(handle).writerows([*row, *[""] * (10 - len(row))] for row in csv.reader(CSV.splitlines()))
    assert me_rcv.read_csv_summary(path) == report


def test_a_candidate_may_reach_the_threshold_only_after_an_elimination(tmp_path: Path) -> None:
    # 490, 480 and 25: nobody has 498 of 995 before the third candidate is eliminated.
    changes = (
        ('Elected,"Ee, Arr",,,,,,,,', 'Elected,,,,,,,"Ee, Arr",,'),
        (
            '"Ee, Arr",500,50.25%,0,500,50.25%,4,504,50.90%,0',
            '"Ee, Arr",490,49.24%,0,490,49.24%,15,505,51.01%,0',
        ),
        (
            '"Em, Dee",480,48.24%,0,480,48.24%,6,486,49.09%,0',
            '"Em, Dee",480,48.24%,0,480,48.24%,5,485,48.98%,0',
        ),
        ("Write-in,15,1.50%,0,15,1.50%,-15", "Write-in,25,2.51%,0,25,2.51%,-25"),
        ("Threshold,498,,,498,,,498", "Threshold,498,,,498,,,496"),
        ("Final Threshold,498", "Final Threshold,496"),
    )
    report = me_rcv.read_csv_summary(_csv(tmp_path / "report.csv", *changes))
    assert (report.elected, report.threshold) == ("Ee, Arr", 496)
    assert report.final_round.votes == {"Ee, Arr": 505, "Em, Dee": 485}
    with pytest.raises(ValueError, match="round 1: elected is 'Ee, Arr', the threshold is reached by"):
        me_rcv.read_csv_summary(_csv(tmp_path / "early.csv", *changes[1:]))


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("Contest Information", "Contest", "not the summary csv of a ranked-choice tabulation"),
        ("CSV Format Version,1", "CSV Format Version,2", "CSV Format Version is '2'"),
        ("Single-Winner", "Multi-Winner Allow Only One Winner Per Round", "Type of Election is 'Multi"),
        ("RCTab 2.1.0", "Another Program", "generated by 'Another Program', not by RCTab"),
        ("Elected,1\n", "Elected,2\n", "Number to be Elected is '2'"),
        ("Jurisdiction,District 2", "Jurisdiction,", "Jurisdiction is ''"),
        ("Office,\n", "Office,Representative\n", "Office is 'Representative'"),
        ("Office,\n", "", "not the summary csv of a ranked-choice tabulation"),
        ("RCTab 2.1.0", "RCTab 2.1.0,x", "not the summary csv of a ranked-choice tabulation"),
        ("11/3/2026", "2026-11-03", "'2026-11-03' is not month/day/year"),
        ("11/3/2026", "6/9/2026", "6/9/2026 is not a November general election day"),
        ("Round 2 Votes", "Round 3 Votes ", "columns are not votes, % of vote and transfer"),
        ("Round 3 Votes,% of vote,transfer", "Round 3 Votes,transfer,% of vote", "columns are not votes"),
        ("Active Ballots,995,,,995,,,990,,", "Active Ballots,995,,,995,,,990,,,7", "columns are not votes"),
        ("Inactive Ballots by Repeated Rankings,0,,0,0,,0,0,,0\n", "", "rows are not eliminated, elected"),
        ("Inactive Ballots Total,15,,0,15,,5,20,,0\n", "", "rows are not eliminated, elected"),
        ("Eliminated,,,,Write-in,,,,,\n", "", "rows are not eliminated, elected"),
        ("Current Round Threshold", "Threshold", "rows are not eliminated, elected"),
        ("Write-in,15", ",15", "one without a name or listed twice"),
        ('"Em, Dee",480', '"Ee, Arr",480', "one without a name or listed twice"),
        ("Candidates,3", "Candidates,4", "3 candidates are listed, Number of Candidates is 4"),
        ("Ballots,1028", "Ballots,1029", "round 1: active and inactive ballots and undervotes do not add"),
        ("Rankings),18", "Rankings),17", "round 1: active and inactive ballots and undervotes do not add"),
        ("Rankings),18", 'Rankings),"1,8"', "Number of Undervotes is '1,8', not a whole number"),
        ('Winner(s),"Ee, Arr"', 'Winner(s),"Em, Dee"', "winner 'Em, Dee' and threshold 498 at the top"),
        ("Final Threshold,498", "Final Threshold,496", "winner 'Ee, Arr' and threshold 496 at the top"),
    ],
)
def test_the_csvs_top_rows_and_labels_are_all_required(
    old: str, new: str, message: str, tmp_path: Path
) -> None:
    with pytest.raises(ValueError, match=message):
        me_rcv.read_csv_summary(_csv(tmp_path / "report.csv", (old, new)))


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"Ee, Arr",500', '"Ee, Arr",501', "round 1: the candidates do not add up to 995 active"),
        (
            "Active Ballots,995,,,995,,,990",
            "Active Ballots,995,,,995,,,991",
            "round 3: the candidates do not",
        ),
        ("Overvotes,5,,0,5,,1,6", "Overvotes,5,,0,5,,1,7", "round 3: the kinds of inactive ballots do not"),
        ("50.90%", "50.91%", "round 3: '50.91%' is not the share of Ee, Arr"),
        ("49.09%", "", "round 3: '' is not the share of Em, Dee"),
        (
            "50.25%,4,504",
            "50.25%,5,504",
            "round 2: the transfers are not those of the elimination of Write-in",
        ),
        ("Choices,0,,0,0,,4,4", "Choices,0,,0,0,,3,4", "round 2: the transfers are not those"),
        ("Exhausted Choices,0,,0", "Exhausted Choices,0,,-1", "round 1: the transfers are not those"),
        ("Threshold,498,,,498,,,498", "Threshold,498,,,498,,,496", "round 3: the threshold is 496, not 498"),
        ("Threshold,498,,,498", "Threshold,499,,,498", "round 1: the threshold is 499, not 498"),
        (
            "Eliminated,,,,Write-in",
            'Eliminated,,,,"Em, Dee"',
            "'Em, Dee' is eliminated without having the few",
        ),
        ("Eliminated,,,,Write-in", "Eliminated,,,,Nobody", "'Nobody' is eliminated without having the few"),
        ("Eliminated,,,,Write-in", "Eliminated,,,,", "round 2: the transfers are not those .* of nobody"),
        ("Eliminated,,,,Write-in,,,,,", 'Eliminated,,,,Write-in,,,"Em, Dee",,', "round 3: the transfers"),
        (
            'Elected,"Ee, Arr",,,,,,,,',
            "Elected,,,,,,,,,",
            "round 1: elected is '', the threshold is reached by",
        ),
        ('Elected,"Ee, Arr",,,,,,,,', 'Elected,"Em, Dee",,,,,,,,', "round 1: elected is 'Em, Dee'"),
        ('Elected,"Ee, Arr",,,,', 'Elected,"Ee, Arr",,,"Ee, Arr",', "round 2: elected is 'Ee, Arr'"),
        ('Elected,"Ee, Arr",,,,,,,,', 'Elected,"Ee, Arr",x,,,,,,,', "Elected fills more than one column"),
        ("Active Ballots,995,,,", "Active Ballots,995,,3,", "Active Ballots has a share or a transfer"),
        ("Overvotes,5,,0", "Overvotes,5,1.00%,0", "Overvotes has a share or a transfer"),
        ('"Ee, Arr",500', '"Ee, Arr",500.0', "Ee, Arr is '500.0', not a whole number"),
        ("48.24%,0,480", "48.24%,,480", "transfer of Em, Dee is '', not a whole number"),
    ],
)
def test_every_figure_of_every_round_must_fit_the_others(
    old: str, new: str, message: str, tmp_path: Path
) -> None:
    with pytest.raises(ValueError, match=message):
        me_rcv.read_csv_summary(_csv(tmp_path / "report.csv", (old, new)))


def test_a_round_must_continue_the_one_before_and_the_last_may_not_eliminate(tmp_path: Path) -> None:
    # Two votes moved between the candidates of round 3, the shares with them.
    moved = (("4,504,50.90%", "4,502,50.70%"), ("6,486,49.09%", "6,488,49.29%"))
    with pytest.raises(ValueError, match="round 3: the figures are not those of the round before"):
        me_rcv.read_csv_summary(_csv(tmp_path / "moved.csv", *moved))
    cut = "\n".join(line if k < 17 else _cut(line) for k, line in enumerate(CSV.split("\n")))
    with pytest.raises(ValueError, match="eliminated in the last round, so a round is missing"):
        me_rcv.read_csv_summary(_csv(tmp_path / "cut.csv", text=cut))


def _cut(line: str) -> str:
    """A row of the rounds without its last three cells."""
    return line.rsplit(",", 3)[0] if line else line


def test_a_file_that_is_not_the_csv_is_refused_by_name(tmp_path: Path) -> None:
    for name, content in (
        ("empty.csv", b""),
        ("votes.csv", b"Candidate,Votes\nEm,5\n"),
        ("quotes.csv", b'Contest Information,"\n'),
        ("latin.csv", "Contest Information,\u00e9\n".encode("latin-1")),
    ):
        (tmp_path / name).write_bytes(content)
        with pytest.raises(ValueError, match=f"{name}: not "):
            me_rcv.read_csv_summary(tmp_path / name)
    with pytest.raises(FileNotFoundError):
        me_rcv.read_csv_summary(tmp_path / "absent.csv")

"""Oregon: Secretary of State "General Election Abstract of Votes" PDF.

Every page is headed ``<Month> <D>, <YYYY>, General Election Abstract of Votes`` and carries
``** Elected`` and a key of party codes (``Key | (D) Democratic | ... | (R) Republican``).
Under the page's office heading (``US Senator``, ``US Representative``, ``Governor``, ...)
come one or more tables; a congressional table is announced by its own ``<N>th District``
line. A table has one column per candidate and a last column ``Misc.`` (miscellaneous
votes such as write-ins), one row per county and a totals row (``TOTALS``, or ``Total`` in
the 2024 abstract). A header cell holds the candidate's name over two or three lines,
``**`` in front of the elected candidate and the party code in parentheses at its end.

The text layer gives the lines of those header cells one after another, in an order that
is not the same in the 2024 and 2026 files (cell by cell in one; a line of surnames, then
a line of first names and codes, in the other, with a three-line cell ahead of its
neighbours), so the party of a column is not read from the order of the text. The reader
takes every piece of text with its position on the page instead. Each figure in a county
row is followed by a blank piece of text that sits at the right edge of its column; those
edges are the same on every row, and a header word belongs to the column whose two edges
it starts between.

Only ``US Senator`` and ``US Representative`` tables are read, and everything in them has
to be accounted for: the rows are the 36 counties and nothing else, every row has one
figure per column, the county rows add up to the totals row column by column, every
candidate cell ends with exactly one party code and the page's key defines it, the last
column is ``Misc.``, and exactly one candidate carries ``**`` and holds the largest total.
The ``US Senator`` table lists all 36 counties. A page that carries a federal table prints
nothing else but its title, the key, the office heading and the district lines, and a
header that mentions a term, a vacancy or a special election is refused, so a second
contest for an office cannot pass as the regular one or be left out without a word.
The votes are the totals row: the candidates under their party codes and ``Misc.`` as
other. The page text states the election date and no status word.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from ..state_extraction import from_candidates, party_bucket, register, register_printed_facts

#: One piece of text as the text layer shows it: x and y in points from the page's lower
#: left corner (where the piece starts) and the text itself, which may be blank.
Fragment = tuple[float, float, str]

_COUNTIES = frozenset(
    (
        "Baker|Benton|Clackamas|Clatsop|Columbia|Coos|Crook|Curry|Deschutes|Douglas|Gilliam|Grant"
        "|Harney|Hood River|Jackson|Jefferson|Josephine|Klamath|Lake|Lane|Lincoln|Linn|Malheur"
        "|Marion|Morrow|Multnomah|Polk|Sherman|Tillamook|Umatilla|Union|Wallowa|Wasco|Washington"
        "|Wheeler|Yamhill"
    ).split("|")
)
_TITLE = re.compile(r"^([A-Z][a-z]+ \d{1,2}, (\d{4})), General Election Abstract of Votes$")
_ELECTED = "** Elected"
_KEY_ITEM = re.compile(r"^\(([A-Z]{1,4})\) ([A-Z][A-Za-z ]*)$")
_SENATE, _HOUSE = "US Senator", "US Representative"
#: Headings that share a word with the two federal offices and are not read.
_NOT_READ = frozenset({"US President", "US Vice President", "State Senator", "State Representative"})
_FEDERAL_WORDING = re.compile(
    r"^(US\b|U\.S\.|United States\b)|\bCongress|Senator|Representative", re.IGNORECASE
)
#: Words that make a contest something other than the regular one for its office.
_TERM_WORDING = re.compile(
    r"unexpired|vacanc|special|remainder|\b(?:term|years?|election|position|seat)\b", re.IGNORECASE
)
_DISTRICT = re.compile(r"^(\d{1,2})(?:st|nd|rd|th) District$")
_FIGURE = re.compile(r"^\d{1,3}(,\d{3})*$")
_TOTALS = frozenset({"TOTALS", "TOTAL", "Totals", "Total"})
_CODE = re.compile(r"^\(([A-Z]{1,4})\)$")
_MISC = "Misc."
_RAISED = re.compile(r"^(st|nd|rd|th)$")  # the 2024 abstract prints "3rd" with a raised "rd"
_SAME_LINE = 1.0  # points: pieces of one printed line share a baseline
_RAISED_BY = 8.0  # points: how far above its line a raised ordinal ending may sit
_SAME_EDGE = 1.0  # points: a column's right edge is the same on every row
_INSIDE = 1.0  # points: a header word starts at least this far inside its column
_HEADER_LINES = 4


@dataclass
class _Word:
    x: float  # where the piece of text the word starts in begins
    text: str
    edge: float | None = None  # where the blank piece right after the word begins


@dataclass
class _Table:
    office: str
    district: int | None
    where: str
    header: list[list[_Word]] = field(default_factory=list)
    counties: list[tuple[str, list[_Word]]] = field(default_factory=list)
    name_edges: list[float | None] = field(default_factory=list)  # where each county's name ends


def _lines(fragments: Sequence[Fragment]) -> list[list[_Word]]:
    """The page's printed lines from the top down, each as its words from left to right.

    Pieces that follow one another without a space are one word (the text layer splits
    ``70,648`` into ``70,64`` and ``8``); a blank piece ends a word and leaves its position
    as the word's ``edge``. A raised ordinal ending is put back on the line it belongs to.
    """
    rows: list[tuple[float, list[tuple[float, str]]]] = []
    for x, y, text in sorted((f for f in fragments if f[2]), key=lambda f: -f[1]):
        if rows and abs(rows[-1][0] - y) <= _SAME_LINE:
            rows[-1][1].append((x, text))
        else:
            rows.append((y, [(x, text)]))
    for i in range(len(rows) - 2, -1, -1):
        printed = [text for _, text in rows[i][1] if text.strip()]
        if printed and all(_RAISED.match(text) for text in printed):
            if rows[i][0] - rows[i + 1][0] <= _RAISED_BY:
                rows[i + 1][1].extend(rows.pop(i)[1])
    lines = []
    for _, row in rows:
        words: list[_Word] = []
        joined = False  # the piece before ended without a space
        for x, text in sorted(row, key=lambda piece: piece[0]):
            if not text.strip():
                if joined:
                    words[-1].edge = x
                joined = False
                continue
            for i, part in enumerate(text.split()):
                if i == 0 and joined and not text[0].isspace():
                    words[-1].text += part
                else:
                    words.append(_Word(x, part))
            joined = not text[-1].isspace()
        if words:
            lines.append(words)
    return lines


def _key(texts: Sequence[str]) -> tuple[dict[str, set[str]], set[int]]:
    """The party codes the page's key defines, each with its name(s), and which lines the key takes up."""
    codes: dict[str, set[str]] = {}
    taken: set[int] = set()
    for i, text in enumerate(texts):
        continued = i - 1 in taken and all(_KEY_ITEM.match(item.strip()) for item in text.split("|"))
        if not (text.startswith("Key |") or continued):
            continue
        taken.add(i)
        for item in text.split("|"):
            if m := _KEY_ITEM.match(item.strip()):
                codes.setdefault(m.group(1), set()).add(m.group(2).strip())
    return codes, taken


def _number(text: str) -> int:
    return int(text.replace(",", ""))


def _row(words: Sequence[_Word]) -> tuple[str, list[_Word] | None]:
    """A row's label and its figures; no figures when anything after the label is not one."""
    first = next((i for i, word in enumerate(words) if _FIGURE.match(word.text)), len(words))
    figures = list(words[first:])
    label = " ".join(word.text for word in words[:first])
    return label, figures if figures and all(_FIGURE.match(word.text) for word in figures) else None


def _columns(table: _Table, columns: int) -> list[list[str]]:
    """The header's words for each figure column, placed by where they start between the column edges.

    The first edge is where the longest county name ends: the only header word left of it
    is ``County``. The others are the right edges of the figure columns, read from the
    first county row and required of every other one.
    """
    where = table.where
    name_ends = [edge for edge in table.name_edges if edge is not None]
    if len(name_ends) != len(table.name_edges):
        raise ValueError(f"{where}: where a county name ends cannot be read")
    edges = [max(name_ends)]
    for word in table.counties[0][1]:
        if word.edge is None:
            raise ValueError(f"{where}: the right edge of a column cannot be read from the first row")
        edges.append(word.edge)
    for county, figures in table.counties:
        if len(figures) != columns:
            raise ValueError(f"{where}: {county} has {len(figures)} figures, the totals row {columns}")
        for word, edge in zip(figures, edges[1:], strict=True):
            if word.edge is None or abs(word.edge - edge) > _SAME_EDGE:
                raise ValueError(f"{where}: {county} does not line up with the columns of the first row")
    if any(right - left <= 2 * _INSIDE for left, right in zip(edges, edges[1:], strict=False)):
        raise ValueError(f"{where}: the column edges do not run from left to right")
    cells: list[list[str]] = [[] for _ in edges]
    for line in table.header:
        for word in line:
            k = bisect_right(edges, word.x)
            inside = k < len(edges) and edges[k] - word.x > _INSIDE
            if not inside or (k > 0 and word.x - edges[k - 1] <= _INSIDE):
                raise ValueError(f"{where}: header word {word.text!r} does not sit inside a column")
            cells[k].append(word.text)
    if cells[0] != ["County"]:
        raise ValueError(f"{where}: the first column is headed {' '.join(cells[0])!r}, not 'County'")
    return cells[1:]


def _contest(table: _Table, totals: Sequence[_Word], key: dict[str, set[str]]) -> dict[str, object]:
    """One finished table as a race row, after every check the table allows."""
    where = table.where
    printed = [_number(word.text) for word in totals]
    if len(printed) < 2:
        raise ValueError(f"{where}: the totals row needs a candidate column and '{_MISC}'")
    cells = _columns(table, len(printed))
    seen: set[str] = set()
    added = [0] * len(printed)
    for county, figures in table.counties:
        if county in seen:
            raise ValueError(f"{where}: {county} is listed twice")
        seen.add(county)
        for k, word in enumerate(figures):
            added[k] += _number(word.text)
    if added != printed:
        raise ValueError(f"{where}: the county rows add to {added}, the totals row prints {printed}")
    if table.office == "us_senate" and seen != _COUNTIES:
        raise ValueError(f"{where}: the statewide table leaves out {', '.join(sorted(_COUNTIES - seen))}")
    if cells[-1] != [_MISC]:
        raise ValueError(f"{where}: the last column is headed {' '.join(cells[-1])!r}, not '{_MISC}'")
    parties: list[str] = []
    for k, cell in enumerate(cells[:-1], start=1):
        if _TERM_WORDING.search(" ".join(cell)):
            raise ValueError(
                f"{where}: column {k} is headed {' '.join(cell)!r}; "
                "a contest for a term, a vacancy or a special election needs review"
            )
        codes = [m.group(1) for text in cell if (m := _CODE.match(text))]
        if len(codes) != 1 or not _CODE.match(cell[-1]):
            raise ValueError(
                f"{where}: column {k} is headed {' '.join(cell)!r}; "
                "a candidate cell ends with exactly one party code"
            )
        if codes[0] not in key:
            raise ValueError(f"{where}: party code ({codes[0]}) is not in the page's key")
        if {party_bucket(name) for name in key[codes[0]]} != {party_bucket(codes[0])}:
            names = " and ".join(sorted(key[codes[0]]))
            raise ValueError(f"{where}: the page's key gives ({codes[0]}) as {names}")
        parties.append(codes[0])
    marked = [(k, text) for k, cell in enumerate(cells) for text in cell if "*" in text]
    if len(marked) != 1 or not marked[0][1].startswith("**") or "*" in marked[0][1][2:]:
        raise ValueError(f"{where}: exactly one candidate must carry '**' (elected)")
    elected = marked[0][0]
    if any(votes >= printed[elected] for k, votes in enumerate(printed) if k != elected):
        raise ValueError(f"{where}: the candidate marked '**' does not hold the largest total")
    candidates = pd.DataFrame({"party": [*parties, _MISC], "votes": printed})
    return from_candidates(candidates, state_po="OR", office=table.office, district_num=table.district)


def oregon_pages(pages: Sequence[Sequence[Fragment]], *, source: str = "") -> list[dict[str, object]]:
    """The abstract's pages (each as its positioned pieces of text), one race row per federal table."""
    contests: dict[tuple[str, int | None], dict[str, object]] = {}
    dates: set[str] = set()
    for number, fragments in enumerate(pages, start=1):
        lines = _lines(fragments)
        texts = [" ".join(word.text for word in line) for line in lines]
        titles = [m.group(1) for text in texts if (m := _TITLE.match(text))]
        key, key_lines = _key(texts)
        under_house = False
        top = True  # nothing of the page's body has been met yet
        federal = False
        beside: list[str] = []  # lines outside the federal tables that nothing accounts for
        table: _Table | None = None
        for i, (line, text) in enumerate(zip(lines, texts, strict=True)):
            if i in key_lines or text == _ELECTED or _TITLE.match(text):
                continue
            first, top = top, False
            if table is None:
                district = _DISTRICT.match(text) if under_house else None
                if text == _SENATE:
                    table, under_house = _Table("us_senate", None, f"{source} page {number} {text}"), False
                elif district:
                    where = f"{source} page {number} {_HOUSE} {text}"
                    table = _Table("us_house", int(district.group(1)), where)
                elif text == _HOUSE:
                    under_house = True
                elif _FEDERAL_WORDING.search(text) and text not in _NOT_READ:
                    raise ValueError(f"{source} page {number}: unknown federal office wording {text!r}")
                elif under_house:
                    # Reading on would leave out whatever district this line announces.
                    raise ValueError(f"{source} page {number}: {text!r} under '{_HOUSE}' is not a district")
                elif first and _DISTRICT.match(text):
                    # Every page opens with its office heading; without one this may be a congressional table.
                    raise ValueError(f"{source} page {number}: {text!r} has no office heading above it")
                else:
                    beside.append(text)
                if table is None:
                    continue
                federal = True
                if len(titles) != 1:
                    raise ValueError(f"{table.where}: the page is not headed by one abstract title")
                if (table.office, table.district) in contests:
                    raise ValueError(f"{table.where}: the contest is printed twice")
                dates.add(titles[0])
                continue
            label, figures = _row(line)
            if figures is not None and label in _COUNTIES:
                table.counties.append((label, figures))
                table.name_edges.append(line[-len(figures) - 1].edge)
            elif figures is not None and label in _TOTALS and table.counties:
                contests[(table.office, table.district)] = _contest(table, figures, key)
                table = None
            elif table.counties or any(_FIGURE.match(word.text) for word in line):
                raise ValueError(
                    f"{table.where}: {text!r} is neither one of the 36 counties with its figures "
                    "nor the totals row"
                )
            elif len(table.header) == _HEADER_LINES:
                raise ValueError(f"{table.where}: no county row under the header")
            else:
                table.header.append(line)
        if table is not None:
            raise ValueError(f"{table.where}: the page ends before the table's totals row")
        if federal and beside:
            # A second table for the office (an unexpired term, say) would otherwise be passed over.
            raise ValueError(
                f"{source} page {number}: {beside[0]!r} is printed on a page of federal tables "
                "and is not accounted for"
            )
    if not contests:
        raise ValueError(f"{source}: no '{_SENATE}' or '{_HOUSE}' table found")
    if len(dates) != 1:
        raise ValueError(f"{source}: the federal tables are under more than one election date")
    districts = sorted(district for office, district in contests if district is not None)
    if districts != list(range(1, len(districts) + 1)):
        raise ValueError(f"{source}: congressional districts {districts} are not 1 to {len(districts)}")
    return list(contests.values())


def _fragments(page: Any) -> list[Fragment]:
    found: list[Fragment] = []

    def visit(text: str, cm: Sequence[float], tm: Sequence[float], *_: object) -> None:
        # The text matrix places the piece in text space; the current matrix puts that on the page.
        x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
        y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
        found.append((float(x), float(y), text))

    page.extract_text(visitor_text=visit)
    return found


def _page_fragments(path: Path) -> list[list[Fragment]]:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        return [_fragments(page) for page in PdfReader(path).pages]
    except PyPdfError as error:
        raise ValueError(f"{path.name}: not a readable PDF ({error})") from error


@register("OR")
def oregon(paths: Sequence[Path]) -> pd.DataFrame:
    """The "General Election Abstract of Votes" PDF."""
    rows: list[dict[str, object]] = []
    for path in paths:
        rows.extend(oregon_pages(_page_fragments(path), source=path.name))
    return pd.DataFrame(rows)


def printed_years(pages: Sequence[Sequence[Fragment]], *, source: str = "") -> set[int]:
    """The election years of the page titles (``November 3, 2026, General Election Abstract of Votes``).

    Text in which no page carries that title is not this abstract.
    """
    years = {
        int(m.group(2))
        for fragments in pages
        for line in _lines(fragments)
        if (m := _TITLE.match(" ".join(word.text for word in line)))
    }
    if not years:
        raise ValueError(f"{source}: not an Oregon General Election Abstract of Votes")
    return years


@register_printed_facts("OR")
def oregon_printed_facts(paths: Sequence[Path]) -> dict[str, object]:
    """What the page titles print: the general election's year. The pages print no status word."""
    years: set[int] = set()
    for path in paths:
        years |= printed_years(_page_fragments(path), source=path.name)
    return {"election_years": years}

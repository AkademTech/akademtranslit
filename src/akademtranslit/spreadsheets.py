"""Workbooks, XLSX and ODS, converted (0.12.0).

:mod:`akademtranslit.documents` loads it for a workbook, and for the workbook
of a chart in a DOCX or PPTX.

**The same text gives the same result everywhere.** The text of a cell is not
only read, it is looked up: by ``COUNTIF``, by a filter, by a list of allowed
values, by the name of a table's column in a formula. So a text is converted
on its own, whatever is around it: ``source="auto"`` reads it by its own
letters, and what it gives in one place it gives in all.

**First the map, then the rest.** :class:`_Workbook` reads every part and
converts the texts in cells, names of columns, items of pivot tables, lists of
values. Then come the places that look for a text of a cell: the texts in
formulas, the values of filters and of conditional formats. Such a text
changes only if it is, whole, a text of the map (case aside, as Excel compares
them; ``<>`` and the other signs of a criterion before it are read apart). A
part of one (``"Тош*"``, ``LEFT(A1;3)="Тош"``) stays, and is named in the
``formula-text`` warning.

**What a formula gives is a text of the map too** (0.18.0): ``IF(A1>5;"Кўп";"Кам")``
gives a cell one of two texts, and it may be that no cell has the other now.
:func:`_given` finds these texts by their places in the formula. Those that are
put together, ``"Жами: "&A1``, are converted as well, but are not of the map: no
cell has one of them whole. The texts in quotes of the formats of numbers,
``0" сўм"``, are converted by :func:`~akademtranslit.parts._format_code`. All of
these are counted as the words of formulas are, and are not paragraphs;
``document_texts`` and ``replace_in_document`` leave them out.

**Names that must differ.** The columns of a table and the fields and items of
a pivot table may not have one name twice, and ``Тошкент`` and ``Toshkent``
give one. Such a text stays as it is in all of the workbook, with the warning
``kept-text``; so does one that would be longer than Excel takes.
"""

from __future__ import annotations

import re

from .markup import _NAME_RE, attributes, unescape
from .parts import (
    _BREAK,
    _KEEPS,
    _ODF,
    _OOXML,
    _TEXT,
    _Block,
    _described,
    _end_block,
    _end_text,
    _hide,
    _in_paragraph,
    _number_format,
    _odf_gap,
    _odf_object,
    _odf_paragraph,
    _show,
    _text_block,
    _write,
)
from .parts import _rewritten as _applied

#: The most characters Excel takes in a cell; in a text of a formula, a header
#: or footer, a list of values, the name of a column; in the title of a message.
CELL, NAME, TITLE = 32767, 255, 32

# How many texts a warning names, and how much of each.
_NAMED, _SHOWN = 10, 100

# After this many rounds of names that clash, all names that change are kept.
_ROUNDS = 10

# _x000D_: how SpreadsheetML writes a character that XML has not, and an
# underscore before what would be read so.
_ESCAPE_RE = re.compile("_x([0-9A-Fa-f]{4})_")

# The signs before the text of a criterion: "<>Тошкент".
_CRITERION_RE = re.compile("<>|<=|>=|=|<|>")

# Where a formula has a text, a name in quotes, a reference in brackets, a
# function that begins or ends, or an array of constants.
_FORMULA_RE = re.compile("[\"'\\[(),;{}]")
_FUNCTION = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._")

# The same, and the signs that compare two values or join two texts.
_PLACES_RE = re.compile("[\"'\\[(),;{}=<>&]")

# What a formula begins with: "of:=" in ODS; in XLSX nothing, or "=" of some programs.
_BEGINNING_RE = re.compile("(?:[A-Za-z]+:)?=")

# What the files write before the name of a function that is newer than they are.
_NEWER_RE = re.compile("(?:_XLFN\\.|_XLWS\\.|COM\\.MICROSOFT\\.)+")

# The functions that put a text together of their arguments; those that give
# any of their arguments, "" for a group in parentheses.
_JOINS = frozenset(("CONCATENATE", "CONCAT", "TEXTJOIN"))
_PASSES = _JOINS | {"", "IFERROR", "IFNA"}

# In the format of TEXT: what is in brackets, a word, and the words that are
# codes of a date or a number. Excel in Russian has the Cyrillic ones.
_BRACKETS_RE = re.compile("\\[[^\\[\\]]*\\]")
_WORD_RE = re.compile("[^\\W\\d_]+")
_CODES = "dmyhs", "dmyhsдмгчс"
_CODES_RE, _MORE_CODES_RE = (
    re.compile(f"([{codes}])\\1*|(?:([{codes}])\\2+)+|general|основной|am|pm|e") for codes in _CODES
)

# The codes of a header or footer: a part of it, a font, a size, a color; a
# field, whose text is not here; two & for one.
_CODE_RE = re.compile("&(?:\"[^\"]*\"|[Kk](?:[0-9A-Fa-f]{6}|[0-9]{2}[+-][0-9]{3})|[0-9]{1,3}|[^\"])")
_HEADER_PARTS = frozenset("LCRlcr")
_HEADER_FIELDS = frozenset("PNDTZFAGpndtzfag&")

# A name in the formula of a field of a pivot table, with no quotes.
_BARE_RE = re.compile("[^\\W\\d]\\w*")


def unescape_excel(raw: str) -> tuple:
    """:func:`~akademtranslit.markup.unescape`, and the ``_xHHHH_`` of
    SpreadsheetML. Half of a surrogate pair is read as U+FFFD."""
    text, places = unescape(raw)
    if "_x" not in text:
        return text, places
    if places is None:
        places = range(len(raw) + 1)
    out, where = [], []
    at = 0
    for match in _ESCAPE_RE.finditer(text):
        code = int(match.group(1), 16)
        out += (text[at:match.start()], "\N{REPLACEMENT CHARACTER}" if 0xD800 <= code < 0xE000 else chr(code))
        where += places[at:match.start() + 1]
        at = match.end()
    out.append(text[at:])
    where += places[at:]
    return "".join(out), where


class _Sheet:
    """What is known in one part of a workbook while it is read."""

    __slots__ = ("book", "part", "cell", "columns", "group", "listed", "after", "calculation")

    def __init__(self, book, part: str):
        self.book = book
        self.part = part  # its name
        self.cell = None  # the type of the cell
        self.columns = None  # of the table: name in lower case -> name
        self.group = None  # the items of the field, which must differ
        self.listed = False  # in a validation by a list
        self.after = None  # where x:calcPr may be written if there is none, and its prefix
        self.calculation = None  # if there is one: what to write in it, as _Part.tags has it


class _Workbook:
    """The texts of a workbook. It stands in the place of the ``_Conversion``
    of its parts: ``changes`` gives for one text the same always. Texts are
    counted once in the report, however many cells have them."""

    def __init__(self, conversion, main: str, counted: bool = True):
        self.conversion = conversion
        self.main = main  # the name of the main part
        self.script = conversion.script
        self.deleted = conversion.deleted
        self.mends = conversion.mends
        self.equated: set = set()  # the texts of formulas of Office Math that are counted
        self.collects = conversion.collects and counted
        self.counted = counted
        self.known: dict = {}  # text -> what changes in it
        self.tallied: set = set()  # those of them that are in the counts of the report
        self.kept: set = set()  # the texts that stay, see the head of the module
        self.stays: dict = {}  # name of a part -> texts of ``kept`` to name
        self.begin()

    def begin(self) -> None:
        """Forget what was read; what was converted stays."""
        self.cells: dict = {}  # the texts of the map, in order
        self.groups: list = []  # (part, texts that must differ)
        self.fields: list = []  # the names of the fields of all pivot tables
        self.groups.append((None, self.fields))
        self.tables: dict = {}  # name of a table -> its columns
        self.given: dict = {}  # the texts that formulas give, and those of formats -> whether it is one of the map
        self.later: list = []  # what looks for a text of the map
        self.names: list = []  # the names of sheets, and of ranges
        self.sheets: list = []  # (name, r:id) or, of ODS, (name, None)
        self.formulas = 0
        self.notes: dict = {}  # (code, part) -> texts

    # The map.

    def one(self, whole: str, counted: bool = False) -> list:
        """What changes in ``whole``, a text on its own."""
        found = self.known.get(whole)
        if found is None or (counted and whole not in self.tallied):
            found = self.conversion.changes(whole, [len(whole)], counted)
            self.known[whole] = found
            if counted:
                self.tallied.add(whole)
            if whole in self.kept:
                self.forget(whole)
            elif found:
                result = _applied(whole, found)
                if len(result) > max(CELL, len(whole)) or (
                    _ESCAPE_RE.search(result) is not None and _ESCAPE_RE.search(whole) is None
                ):
                    self.keep(self.main, [whole])
        return self.known[whole]

    def forget(self, whole: str) -> None:
        """``whole`` stays as it is."""
        if whole in self.tallied:
            self.conversion.uncount(whole, self.known[whole])
        self.known[whole] = []

    def keep(self, part: str, texts: list) -> None:
        """Those of ``texts``, of the part of that name, that change stay."""
        for text in texts:
            if self.one(text):
                self.forget(text)
                self.kept.add(text)
                _name(self.stays.setdefault(part, []), text)

    def changes(self, whole: str, ends: list, counted: bool = True, *more) -> list:
        """As ``_Conversion.changes``."""
        found = self.one(whole, self.counted)
        return self.conversion.changes(whole, ends, False, *more) if found and len(ends) > 1 else found

    def equation(self, whole: str, ends: list, counted: bool, place: int) -> list:
        """As ``_Conversion.equation``: of a formula in a shape. Those of the
        cells are read by :func:`_formula`."""
        counted = self.counted and (whole, place) not in self.equated
        if counted:
            self.equated.add((whole, place))
        return self.conversion.equation(whole, ends, counted, place)

    def format_text(self, whole: str, counted: bool = True) -> list:
        """As ``_Conversion.format_text``. It is counted in :meth:`settle`,
        since a cell may have the same text."""
        if not self.conversion.results:
            return []
        if counted:
            self.give(whole, False)
        return self.one(whole)

    def give(self, text: str, whole: bool) -> None:
        """``text`` is what a formula gives, or a part of it if not ``whole``."""
        self.given[text] = whole or self.given.get(text, False)

    def result(self, whole: str) -> str:
        found = self.one(whole)
        return _applied(whole, found) if found else whole

    def fits(self, text: str) -> bool:
        """Whether Excel takes in a formula what ``text`` becomes."""
        return len(self.result(text)) <= max(NAME, len(text))

    def text(self, whole: str) -> None:
        """``whole`` is a text of the map."""
        if whole:
            self.cells[whole] = None

    def note(self, code: str, part, text: str) -> None:
        _name(self.notes.setdefault((code, part), []), text)

    # After the reading.

    def clash(self) -> bool:
        """Keep the texts that would give one name where two must be. True if
        there are any: then the parts are read again."""
        before = len(self.kept)
        for turn in range(_ROUNDS + 1):
            size = len(self.kept)
            for part, texts in self.groups:
                results: dict = {}
                for text in dict.fromkeys(texts):
                    results.setdefault(self.result(text).lower(), {}).setdefault(text.lower(), []).append(text)
                where = self.main if part is None else part.part
                for same in results.values():
                    if len(same) > 1 or turn == _ROUNDS:
                        self.keep(where, [text for found in same.values() for text in found])
                if part is None or part.columns is not None:
                    self.keep(where, [text for text in texts if len(self.result(text)) > max(NAME, len(text))])
            if len(self.kept) == size:
                break
        return len(self.kept) > before

    def settle(self) -> None:
        """Convert what looks for a text of the map, and what formulas give."""
        paragraphs = self.conversion.paragraphs
        for text, whole in self.given.items():
            if self.fits(text):
                self.one(text, self.counted)
                if whole:
                    self.text(text)
        self.conversion.paragraphs = paragraphs
        self.lookup: dict = {}
        for text in self.cells:
            low, result = text.lower(), self.result(text).lower()
            self.lookup[low] = result if self.lookup.get(low, result) == result else None
        self.taken = {name.lower() for name in self.names}
        self.moved = any(self.one(name) for name in self.names)
        self.titles = {text.lower() for text in self.fields}
        for reader, part, items in self.later:
            whole = "".join(text for text, _ in items)
            for start, end, new in reader(self, part, whole):
                _write(part, items, start, end, new)

    def matched(self, text: str) -> list:
        """What changes in ``text``, which a formula looks for, or ``None`` if
        it is no text of the map."""
        for start in (0, _criterion(text)):
            wanted = text[start:]
            if start < len(text) and (
                wanted in self.cells or self.lookup.get(wanted.lower()) == self.result(wanted).lower()
            ):
                return [(start + a, start + b, new) for a, b, new in self.one(wanted)]
        return None

    def looked_for(self, part, text: str, most: int = CELL) -> list:
        """``matched``, with the warning for a text that is not of the map."""
        found = self.matched(text)
        if found is None:
            if self.one(text):
                self.note("formula-text", part.sheet, text)
            return []
        if found and len(_applied(text, found)) > max(most, len(text)):
            self.note("kept-text", part.sheet, text)
            return []
        return found

    def warnings(self, sheets: dict) -> list:
        """The warnings of the workbook; ``sheets`` has the name of the sheet
        for the name of a part."""
        out = []
        for name, _ in self.sheets:
            if self.one(name):
                out.append({"code": "sheet-name", "part": self.main, "sheet": name})
        notes = [("kept-text", part, texts) for part, texts in self.stays.items()]
        notes += [(code, sheet.part, texts) for (code, sheet), texts in self.notes.items()]
        for code, part, texts in notes:
            warning = {"code": code, "part": part}
            if part in sheets:
                warning["sheet"] = sheets[part]
            out.append({**warning, "texts": texts})
        return out


def _name(texts: list, text: str) -> None:
    """Name ``text`` in a warning."""
    text = text[:_SHOWN]
    if text and len(texts) < _NAMED and text not in texts:
        texts.append(text)


def _criterion(text: str) -> int:
    match = _CRITERION_RE.match(text)
    return match.end() if match is not None else len(text)


# --- formulas -----------------------------------------------------------------------------
#
# reader(book, part, text) gives what changes in the text of a formula, or of
# another place that looks for a text of a cell, as (start, end, new).


def _closed(text: str, start: int, quote: str) -> int:
    """Where the text in quotes that begins at ``start``, after its quote,
    ends: two quotes are one of it. -1 if it does not end."""
    while True:
        end = text.find(quote, start)
        if end < 0 or text[end + 1:end + 2] != quote:
            return end
        start = end + 2


def _inside(text: str, start: int, end: int, quote: str) -> tuple:
    """``(text, places)`` of ``text[start:end]``, with two quotes read as one."""
    if quote not in text[start:end]:
        return text[start:end], range(start, end + 1)
    out, places = [], []
    at = start
    while at < end:
        out.append(text[at])
        places.append(at)
        at += 2 if text[at] == quote else 1
    places.append(end)
    return "".join(out), places


def _placed(found: list, places, quote: str = "") -> list:
    return [(places[a], places[b], new.replace(quote, quote * 2) if quote else new) for a, b, new in found]


def _word_before(text: str, at: int) -> str:
    start = at
    while start > 0 and text[start - 1] in _FUNCTION:
        start -= 1
    return text[start:at]


def _function(text: str, at: int) -> str:
    """The name of the function whose arguments begin at ``at``, in capitals:
    ``""`` for a group in parentheses, and ``"?"`` for a name in other letters."""
    while at > 0 and text[at - 1] in " \t\r\n":
        at -= 1
    name = _word_before(text, at)
    if at > len(name) and text[at - len(name) - 1].isalnum():
        return "?"
    name = name.upper()
    newer = _NEWER_RE.match(name)
    return name[newer.end():] if newer is not None else name


class _Place:
    """A place in a formula: an argument of a function, a group in
    parentheses, or the formula itself."""

    __slots__ = ("name", "number", "outer", "last", "compared", "joined", "gives")

    def __init__(self, name: str, number: int, outer, last: list):
        self.name = name  # of the function
        self.number = number  # of the argument, from 0
        self.outer = outer  # the place that the function is in
        self.last = last  # [the number of the last argument], one list for all of them
        self.compared = False  # its value is that of a comparison
        self.joined = False  # it is put together of texts
        self.gives = False  # its value is what the formula gives, or a part of it

    def settle(self) -> None:
        """Once all of the formula is read, and the place that this one is in is settled."""
        outer = self.outer
        self.gives = not self.compared and (
            outer is None or outer.gives and _gives(self.name, self.number, self.last[0])
        )
        self.joined = self.joined or self.name in _JOINS or (outer is not None and outer.joined)


def _gives(name: str, number: int, last: int) -> bool:
    """Whether what the function ``name`` gives may be its argument of that
    number, or has it as a part; ``last`` is the number of the last one."""
    if name in _PASSES:
        return True
    if name in ("IF", "CHOOSE", "HYPERLINK"):
        return number > 0
    if name == "IFS":
        return number % 2 == 1
    return name == "SWITCH" and number > 1 and (number % 2 == 0 or number == last)


def _given(text: str, open_document: bool) -> list:
    """The texts that the formula of a cell gives (0.18.0), as ``(start, end,
    whole)``, where they are between their quotes; not ``whole``: a part of a
    text that is put together.

    The formula itself may be a text; the arguments of the functions of
    :func:`_gives` are what it gives when the function is. A text that is
    compared is not (``A1="Кам"``), nor one in an array of constants, nor one in
    any other function."""
    place = _Place("", 0, None, [0])
    places, found = [place], []
    array = False
    match = _BEGINNING_RE.match(text)
    at = match.end() if match is not None else 0
    while True:
        match = _PLACES_RE.search(text, at)
        if match is None:
            break
        at, mark = match.end(), match.group()
        if mark == "(":
            place = _Place(_function(text, at - 1), 0, place, [0])
            places.append(place)
        elif mark == ")":
            place = place.outer or place
        elif mark in ",;":
            if place.outer is not None and not array:
                place.last[0] += 1
                place = _Place(place.name, place.last[0], place.outer, place.last)
                places.append(place)
        elif mark in "{}":
            array = mark == "{"
        elif mark == "&":
            place.joined = True
        elif mark in "=<>":
            place.compared = True
        elif mark == "[":
            at = _reference(text, at) if open_document else _names(text, at)[1]
        else:
            end = _closed(text, at, mark)
            if end < 0:
                break
            if mark == '"' and at < end and not array:
                found.append((at, end, place))
            at = end + 1
    for place in places:  # each is after the one that it is in
        place.settle()
    return [(at, end, not place.joined) for at, end, place in found if place.gives]


def _only_codes(text: str) -> bool:
    """Whether the format of ``TEXT`` has no word for a reader: ``dd.mm.yyyy``."""
    codes = _CODES_RE if "0" in text or "#" in text else _MORE_CODES_RE
    return all(codes.fullmatch(word.lower()) for word in _WORD_RE.findall(_BRACKETS_RE.sub("", text)))


def _formula(book, part, text: str, open_document: bool = False, given=frozenset()) -> list:
    """The texts in a formula, and in XLSX the columns in ``Table[Column]``.
    ``given``: where those begin that the formula gives."""
    out = []
    calls: list = []  # the functions that are open: [name, place of the argument]
    array = False
    at = 0
    while True:
        match = _FORMULA_RE.search(text, at)
        if match is None:
            return out
        at, mark = match.end(), match.group()
        if mark == "(":
            calls.append([_function(text, at - 1), 0])
            if calls[-1][0] == "INDIRECT" and book.moved:
                # It reads the name of a sheet or a range, and these stay.
                book.note("formula-text", part.sheet, "INDIRECT")
        elif mark == ")":
            if calls:
                calls.pop()
        elif mark in "{}":
            array = mark == "{"
        elif mark in ",;":
            if calls and not array:
                calls[-1][1] += 1
        elif mark == "[":
            if open_document:
                at = _reference(text, at)
            else:
                at = _columns(book, part, text, at, out)
        else:
            end = _closed(text, at, mark)
            if end < 0:
                return out
            if mark == '"':
                inside, places = _inside(text, at, end, mark)
                if calls and calls[-1] == ["TEXT", 1]:  # the format of a number
                    if not _only_codes(inside) and book.one(inside):
                        book.note("formula-text", part.sheet, inside)
                elif any(name == "INDIRECT" for name, _ in calls[-3:]) and inside.lower() in book.taken:
                    if book.one(inside):
                        book.note("formula-text", part.sheet, inside)
                elif at in given:
                    if book.fits(inside):
                        out += _placed(book.one(inside), places, mark)
                    else:
                        book.note("kept-text", part.sheet, inside)
                else:
                    out += _placed(book.looked_for(part, inside, NAME), places, mark)
            at = end + 1


def _reference(text: str, at: int) -> int:
    """Where the reference of OpenFormula ``[.A1]`` that begins at ``at`` ends."""
    while True:
        end = text.find("]", at)
        quote = text.find("'", at, end) if end >= 0 else -1
        if quote < 0:
            return end + 1 if end >= 0 else len(text)
        at = _closed(text, quote + 1, "'") + 1
        if at < 1:
            return len(text)


def _bracket(text: str, at: int) -> int:
    """Where the name in brackets that begins at ``at`` ends: ``'`` is before
    a character that is one of the name."""
    size = len(text)
    while at < size and text[at] != "]":
        at += 2 if text[at] == "'" else 1
    return min(at, size)


def _names(text: str, at: int) -> tuple:
    """``(found, end)``: where the names are in the brackets that begin at
    ``at``, and where the brackets end."""
    found = []
    if text[at:at + 1] in ("[", " "):
        while at < len(text) and text[at] != "]":
            if text[at] == "[":
                end = _bracket(text, at + 1)
                found.append((at + 1, end))
                at = end
            at += 1
    else:
        found.append((at, _bracket(text, at)))
        at = found[0][1]
    return found, at + 1


def _columns(book, part, text: str, at: int, out: list) -> int:
    """The columns in the brackets of a table, which begin at ``at``:
    ``Table1[Column]``, ``Table1[[#Headers],[One]:[Two]]``. Where they end."""
    start = at - 1
    while start > 0 and (text[start - 1].isalnum() or text[start - 1] in "_.\\"):
        start -= 1
    columns = book.tables.get(text[start:at - 1].lower())
    found, ending = _names(text, at)
    for a, b in found if columns else ():
        a += text[a:a + 1] == "@"
        name, places = [], []
        k = a
        while k < b:
            places.append(k)
            k += text[k] == "'" and k + 1 < b
            name.append(text[k])
            k += 1
        column = "".join(name)
        if column.lower() in columns:
            out += _placed(book.one(column), places + [b])
    return ending


def _open_formula(book, part, text: str) -> list:
    return _formula(book, part, text, True)


def _value(book, part, text: str) -> list:
    """A text that is looked for as it is: a filter, a rule of a format."""
    return book.looked_for(part, text)


def _field_formula(book, part, text: str) -> list:
    """The names of fields in the formula of a field of a pivot table."""
    out = []
    at = 0
    while at < len(text):
        if text[at] == "'":
            end = _closed(text, at + 1, "'")
            if end < 0:
                break
            name, places = _inside(text, at + 1, end, "'")
            if name.lower() in book.titles:
                out += _placed(book.one(name), places, "'")
            at = end + 1
            continue
        match = _BARE_RE.match(text, at)
        if match is None:
            at += 1
            continue
        at = match.end()
        if match.group().lower() in book.titles and text[at:at + 1] != "(" and book.one(match.group()):
            out.append((match.start(), at, "'" + book.result(match.group()).replace("'", "''") + "'"))
    return out


# --- what an element does: XLSX -----------------------------------------------------------------


def _later(part, reader, items: list) -> None:
    part.sheet.book.later.append((reader, part, items))


def _values(part, start: int, end: int, **wanted) -> None:
    """Convert the attributes ``wanted``, name -> the most characters it takes."""
    for name, a, b in attributes(part.text, start, end):
        most = wanted.get(name.rpartition(":")[2])
        if most is not None and a < b:
            _limited(part, part.item(a, b), most)


def _limited(part, item: tuple, most: int) -> None:
    text = item[0]
    if most < CELL and len(part.sheet.book.result(text)) > max(most, len(text)):
        part.sheet.book.note("kept-text", part.sheet, text)
    else:
        part.convert([item])


def _mapped(part, start: int, end: int, *wanted) -> list:
    """Convert the attributes ``wanted``, texts of the map; the texts."""
    out = []
    for name, a, b in attributes(part.text, start, end):
        if name in wanted and a < b:
            item = part.item(a, b)
            part.sheet.book.text(item[0])
            out.append(item[0])
            part.convert([item])
    return out


def _string(part, name, start, end):
    """A text of a cell, in x:t elements or runs of them."""
    part.blocks.append(_Block(part.mode))
    part.mode = None
    return _end_string


def _end_string(part):
    part.sheet.book.text("".join(text for text, _ in part.blocks[-1].main))
    _end_block(part)


def _comment(part, name, start, end):
    part.blocks.append(_Block(part.mode))
    part.mode = None
    return _end_block


def _string_text(part, name, start, end):
    if not part.blocks or part.hidden:
        return None
    part.mode = _TEXT
    part.strips = _KEEPS if part.text.find("preserve", start, end) >= 0 else end
    return _end_text


def _phonetic(part, name, start, end):
    """How to say the text: not a text of the cell."""
    part.hidden += 1
    return _show


def _cell(part, name, start, end):
    part.sheet.cell = part.attribute("t", start, end)


def _cell_value(part, name, start, end):
    """x:v is a text in a cell with ``t="str"``, the result of a formula, and
    elsewhere a number, or the place of a text."""
    if part.sheet.cell != "str" or part.parents[-1:] != ["x:c"]:
        return None
    _text_block(part, name, start, end)
    return _end_string


def _formula_text(part, name, start, end):
    part.sheet.book.formulas += name == "x:f"
    _text_block(part, name, start, end)
    return _end_formula


def _taken(part) -> tuple:
    """``(text, items)`` of the block that ends, which is not converted yet."""
    block = part.blocks.pop()
    part.mode = block.mode
    return "".join(text for text, _ in block.main), block.main


def _end_formula(part):
    text, items = _taken(part)
    if '"' in text or "[" in text or "INDIRECT" in text.upper():
        _later(part, _formula, items)


def _cell_formula(part, name, start, end):
    """The formula of a cell, or of the cells of a column."""
    _formula_text(part, name, start, end)
    return _end_cell_formula


def _end_cell_formula(part):
    text, items = _taken(part)
    if '"' in text or "[" in text or "INDIRECT" in text.upper():
        _giving(part, text, items)


def _giving(part, text: str, items: list, open_document: bool = False) -> None:
    """Put by ``text``, the formula of a cell, and note what it gives."""
    book = part.sheet.book
    given = set()
    if '"' in text and book.conversion.results:
        for at, end, whole in _given(text, open_document):
            book.give(_inside(text, at, end, '"')[0], whole)
            given.add(at)
    _later(part, lambda book, part, text: _formula(book, part, text, open_document, given), items)


def _validation(part, name, start, end):
    part.sheet.listed = part.attribute("type", start, end) == "list"
    _values(part, start, end, promptTitle=TITLE, errorTitle=TITLE, prompt=NAME, error=NAME)
    return _end_validation


def _end_validation(part):
    part.sheet.listed = False


def _validation_text(part, name, start, end):
    _text_block(part, name, start, end)
    return _end_list if part.sheet.listed else _end_formula


def _end_list(part):
    text, items = _taken(part)
    end = _closed(text, 1, '"') if text[:1] == '"' else -1
    if end != len(text) - 1 or end < 1:
        if '"' in text or "[" in text or "INDIRECT" in text.upper():
            _later(part, _formula, items)
        return
    inside, places = _inside(text, 1, end, '"')
    found = []
    at = 0
    for piece in inside.split(","):
        found += _listed(part, piece, at)
        at += len(piece) + 1
    _write_list(part, items, inside, _placed(found, places, '"'), found)


def _listed(part, piece: str, at: int) -> list:
    """What changes in one value of a list, which begins at ``at``."""
    value = piece.strip(" ")
    if not value:
        return []
    at += piece.index(value)
    book = part.sheet.book
    book.text(value)
    if book.collects:
        part.collect(part.at, value)
    return [(at + a, at + b, new) for a, b, new in book.one(value, book.counted)]


def _write_list(part, items: list, inside: str, found: list, changes: list) -> None:
    if changes and len(_applied(inside, changes)) > max(NAME, len(inside)):
        part.sheet.book.note("kept-text", part.sheet, inside)
        return
    for start, end, new in found:
        _write(part, items, start, end, new)


def _quoted_list(part, name, start, end):
    """x12ac:list: values with a comma between them, in quotes where one has a comma."""
    _text_block(part, name, start, end)
    return _end_quoted_list


def _end_quoted_list(part):
    text, items = _taken(part)
    found = []
    at = 0
    while at < len(text):
        if text[at] == '"':
            end = _closed(text, at + 1, '"')
            end = len(text) if end < 0 else end
            value, places = _inside(text, at + 1, end, '"')
            found += _placed(_listed(part, value, 0), places, '"')
            at = text.find(",", end)
        else:
            end = text.find(",", at)
            found += _listed(part, text[at:len(text) if end < 0 else end], at)
            at = end
        if at < 0:
            break
        at += 1
    _write_list(part, items, text, found, found)


def _looked_for(*wanted):
    """An element whose attributes ``wanted`` have a text that is looked for."""
    def opener(part, name, start, end):
        for attribute, a, b in attributes(part.text, start, end):
            if attribute in wanted and a < b:
                _later(part, _value, [part.item(a, b)])

    return opener


def _header(part, name, start, end):
    _text_block(part, name, start, end)
    return _end_header


def _end_header(part):
    """A header or footer: its left, center and right parts are texts of
    their own; a code of a font is inside a text, and a field ends a word."""
    text, items = _taken(part)
    book = part.sheet.book
    if len(items) != 1:
        items = []
    texts: list = [[]]
    for value, (at, places, form, strips, _) in items:
        def piece(a, b):
            if a < b:
                node = (at + a, None) if places is None else (at, places[a:b + 1])
                texts[-1].append((value[a:b], (*node, form, strips, b - a)))

        last = 0
        for match in _CODE_RE.finditer(value):
            piece(last, match.start())
            last = match.end()
            code = match.group()[1]
            if code in _HEADER_PARTS:
                texts.append([])
            elif code in _HEADER_FIELDS:
                texts[-1].append((" ", None))
        piece(last, len(value))
    wholes = ["".join(text for text, _ in pieces) for pieces in texts]
    if sum(len(book.result(whole)) - len(whole) for whole in wholes) + len(text) > max(NAME, len(text)):
        book.note("kept-text", part.sheet, text)
        return
    for pieces in texts:
        part.convert(pieces)


def _link(part, name, start, end):
    _values(part, start, end, display=CELL, tooltip=NAME)


def _workbook_sheet(part, name, start, end):
    title = part.attribute("name", start, end)
    if title:
        part.sheet.book.sheets.append((title, part.attribute("r:id", start, end)))
        part.sheet.book.names.append(title)


def _defined_name(part, name, start, end):
    title = part.attribute("name", start, end)
    if title and not title.startswith("_xlnm."):
        part.sheet.book.names.append(title)
    return _formula_text(part, name, start, end)


def _before_calculation(part, name, start, end):
    """An element of the workbook that x:calcPr comes after."""
    prefix = _NAME_RE.match(part.text, start + 1).group().rpartition(":")[0]

    def ending(part):
        part.sheet.after = part.at, prefix + ":" if prefix else ""

    return ending


def _calculation(part, name, start, end):
    """x:calcPr. One that asks already, as openpyxl writes it, stays as it is."""
    if part.sheet.calculation is None:
        part.sheet.calculation = []
    for attribute, a, b in attributes(part.text, start, end):
        if attribute == "fullCalcOnLoad":
            if part.text[a:b] not in ("1", "true"):
                part.sheet.calculation.append((a, b, "1"))
            return
    at = _NAME_RE.match(part.text, start + 1).end()
    part.sheet.calculation.append((at, at, ' fullCalcOnLoad="1"'))


def recalculate(part) -> None:
    """Ask Excel to calculate the formulas when it opens the workbook."""
    sheet = part.sheet
    if sheet.calculation is not None:
        part.tags += sheet.calculation
    elif sheet.after is not None:
        at, prefix = sheet.after
        part.tags.append((at, at, f'<{prefix}calcPr fullCalcOnLoad="1"/>'))


def _table(part, name, start, end):
    columns: dict = {}
    for attribute, a, b in attributes(part.text, start, end):
        if attribute in ("name", "displayName"):
            part.sheet.book.tables[unescape(part.text[a:b])[0].lower()] = columns
    part.sheet.columns = columns
    part.sheet.group = []
    part.sheet.book.groups.append((part.sheet, part.sheet.group))


def _column(part, name, start, end):
    for title in _mapped(part, start, end, "name"):
        if part.sheet.columns is not None:
            part.sheet.columns[title.lower()] = title
            part.sheet.group.append(title)
    _mapped(part, start, end, "totalsRowLabel")


def _table_described(part, name, start, end):
    _values(part, start, end, altText=CELL, altTextSummary=CELL)


def _field(part, name, start, end):
    """x:cacheField: a column of the source. In a cube (``[Measures].[...]``)
    the names are of the server."""
    if (part.attribute("name", start, end) or "").startswith("["):
        return
    part.sheet.book.fields += _mapped(part, start, end, "name")
    _mapped(part, start, end, "caption")
    for attribute, a, b in attributes(part.text, start, end):
        if attribute == "formula" and a < b:
            _later(part, _field_formula, [part.item(a, b)])


def _items(part, name, start, end):
    part.sheet.group = []
    part.sheet.book.groups.append((part.sheet, part.sheet.group))
    return _end_items


def _end_items(part):
    part.sheet.group = None


def _item(part, name, start, end):
    found = _mapped(part, start, end, "v")
    if part.sheet.group is not None and part.sheet.columns is None:
        part.sheet.group += found


def _pivot_table(part, name, start, end):
    _values(part, start, end, **dict.fromkeys(
        ("dataCaption", "grandTotalCaption", "errorCaption", "missingCaption", "rowHeaderCaption", "colHeaderCaption"),
        NAME,
    ))


def _pivot_field(part, name, start, end):
    part.sheet.book.fields += _mapped(part, start, end, "name")
    _mapped(part, start, end, "subtotalCaption")


def _pivot_item(part, name, start, end):
    _mapped(part, start, end, "n")


def _slicer(part, name, start, end):
    _values(part, start, end, sourceName=CELL, caption=CELL)


def _thread(part, name, start, end):
    """A comment of a thread. One that mentions someone stays: it says where
    in its text the name is."""
    close = part.text.find("threadedComment>", end)
    if part.text.find("mentions", end, close) >= 0:
        part.sheet.book.note("kept-text", part.sheet, "")
        part.hidden += 1
        return _show
    return None


def _thread_text(part, name, start, end):
    return None if part.hidden else _text_block(part, name, start, end)


def _drawn_field(part, name, start, end):
    """a:fld: the text of a cell in a shape (TxLink), or a field that is kept."""
    return None if part.attribute("type", start, end) == "TxLink" else _hide(part, name, start, end)


_XLSX = {
    **_OOXML,
    "a:fld": _drawn_field,
    "xdr:cNvPr": _described,
    "x:si": _string,
    "x:is": _string,
    "x:text": _comment,
    "x:t": _string_text,
    "x:rPh": _phonetic,
    "x:c": _cell,
    "x:v": _cell_value,
    "x:f": _cell_formula,
    "x:formula": _formula_text,
    "x:calculatedColumnFormula": _cell_formula,
    "x:totalsRowFormula": _cell_formula,
    "x:numFmt": _number_format,
    "x:dataValidation": _validation,
    "x14:dataValidation": _validation,
    "x:formula1": _validation_text,
    "x:formula2": _formula_text,
    "xm:f": _validation_text,
    "x12ac:list": _quoted_list,
    "x:cfRule": _looked_for("text"),
    "x14:cfRule": _looked_for("text"),
    "x:filter": _looked_for("val", "stringValue1", "stringValue2"),
    "x:customFilter": _looked_for("val"),
    **dict.fromkeys(["x:" + when + where for when in ("odd", "even", "first") for where in ("Header", "Footer")], _header),
    "x:hyperlink": _link,
    "x:sheet": _workbook_sheet,
    "x:definedName": _defined_name,
    "x:sheets": _before_calculation,
    "x:functionGroups": _before_calculation,
    "x:externalReferences": _before_calculation,
    "x:definedNames": _before_calculation,
    "x:calcPr": _calculation,
    "x:table": _table,
    "x:tableColumn": _column,
    "x14:table": _table_described,
    "x:cacheField": _field,
    "x:sharedItems": _items,
    "x:groupItems": _items,
    "x:s": _item,
    "x:pivotTableDefinition": _pivot_table,
    "x:pivotField": _pivot_field,
    "x:dataField": _pivot_field,
    "x:item": _pivot_item,
    "x14:slicerCacheDefinition": _slicer,
    "x14:slicer": _slicer,
    "x15:timelineCacheDefinition": _slicer,
    "x15:timeline": _slicer,
    "tc:threadedComment": _thread,
    "tc:text": _thread_text,
}


# --- what an element does: ODS -------------------------------------------------------------------

_CELLS = ("table:table-cell", "table:covered-table-cell")

# The most spaces read of text:s.
_SPACES = 1000


def _ods_cell(part, name, start, end):
    """A cell: its paragraphs are one text, with a line break between two, and
    ``office:string-value``, where there is one, is the same text. In a cell
    with a number or a date they are how it looks, and stay."""
    sheet = part.sheet
    kind = None
    for attribute, a, b in attributes(part.text, start, end):
        attribute = part.names.name(attribute, True)
        if attribute in ("office:value-type", "table:value-type"):
            kind = part.text[a:b]
        elif attribute == "table:formula" and a < b:
            sheet.book.formulas += 1
            _open_later(part, a, b, True)
        elif attribute == "office:string-value" and a < b:
            item = part.item(a, b)
            sheet.book.text(item[0])
            part.convert([item])
    before = sheet.cell
    sheet.cell = kind
    part.blocks.append(_Block(part.mode))
    part.mode = None

    def ending(part):
        sheet.cell = before
        _end_string(part)

    return ending


def _open_later(part, a: int, b: int, of_cell: bool = False) -> None:
    item = part.item(a, b)
    if '"' in item[0] or "INDIRECT" in item[0].upper():
        if of_cell:
            _giving(part, item[0], [item], True)
        else:
            _later(part, _open_formula, [item])


def _ods_format(part, name, start, end):
    """number:text: a text in the format of a number or a date (0.18.0)."""
    _text_block(part, name, start, end)
    return _end_ods_format


def _end_ods_format(part):
    text, items = _taken(part)
    for start, end, new in part.conversion.format_text(text):
        _write(part, items, start, end, new)


def _ods_paragraph(part, name, start, end):
    if part.parents[-1:] not in ([_CELLS[0]], [_CELLS[1]]):
        return _odf_paragraph(part, name, start, end)
    if part.hidden or part.sheet.cell not in (None, "string"):
        return None
    block = part.blocks[-1]
    if block.main:
        block.main.append(("\n", _two_paragraphs(part, start, end) if part.conversion.mends else None))
    part.mode, part.strips = _TEXT, _KEEPS
    return _end_text


_END_RE = re.compile("</([^ \t\r\n>]+)[ \t\r\n]*>[ \t\r\n]*")


def _two_paragraphs(part, start: int, end: int):
    """The line break between two paragraphs of a cell, of which the second
    begins with the tag ``text[start:end]``: the end tag of the first and that
    tag (0.18.0). Without them the two are one, in the style of the first.
    ``None`` if there is something else between them."""
    text = part.text
    at = text.rfind("<", 0, part.at)
    match = _END_RE.fullmatch(text, at, start) if at >= 0 else None
    if match is None or _NAME_RE.match(text, start + 1).group() != match.group(1) or text[end - 2] == "/":
        return None
    return at, [0, end - at], _BREAK, _KEEPS, 1


def _ods_space(part, name, start, end):
    if part.mode is not None:
        count = part.attribute("text:c", start, end) or ""
        part.gap(" " * (min(int(count), _SPACES) if count.isascii() and count.isdigit() and len(count) < 9 else 1))


def _ods_condition(*wanted):
    """An element with a condition, whose texts are looked for."""
    def opener(part, name, start, end):
        for attribute, a, b in attributes(part.text, start, end):
            if part.names.name(attribute, True) in wanted and a < b:
                _open_later(part, a, b)

    return opener


def _ods_validation(part, name, start, end):
    """The values that a cell may have: texts of the map."""
    for attribute, a, b in attributes(part.text, start, end):
        if part.names.name(attribute, True) == "table:condition" and a < b:
            item = part.item(a, b)
            if "cell-content-is-in-list" in item[0]:
                at = 0
                while True:
                    at = item[0].find('"', at) + 1
                    close = _closed(item[0], at, '"') if at else -1
                    if close < 0:
                        break
                    value, places = _inside(item[0], at, close, '"')
                    for change in _placed(_listed(part, value, 0), places, '"'):
                        _write(part, [item], *change)
                    at = close + 1
            else:
                _open_later(part, a, b)


def _ods_named(part, name, start, end):
    title = part.attribute("table:name", start, end)
    if title:
        part.sheet.book.names.append(title)
    return _ods_condition("table:expression")(part, name, start, end)


def _ods_table(part, name, start, end):
    title = part.attribute("table:name", start, end)
    # A chart has a table of its own; and a table may be in a table.
    if title and part.sheet.part == "content.xml" and part.parents[-1:] == ["office:spreadsheet"]:
        part.sheet.book.sheets.append((title, None))
        part.sheet.book.names.append(title)


def _ods_values(*wanted):
    """An element whose attributes ``wanted`` are texts of the map."""
    def opener(part, name, start, end):
        for attribute, a, b in attributes(part.text, start, end):
            if part.names.name(attribute, True) in wanted and a < b:
                item = part.item(a, b)
                part.sheet.book.text(item[0])
                part.convert([item])

    return opener


def _ods_filter(part, name, start, end):
    for attribute, a, b in attributes(part.text, start, end):
        if part.names.name(attribute, True) == "table:value" and a < b:
            _later(part, _value, [part.item(a, b)])


_ODS = {
    **_ODF,
    "table:table-cell": _ods_cell,
    "table:covered-table-cell": _ods_cell,
    "text:p": _ods_paragraph,
    "text:h": _ods_paragraph,
    "text:s": _ods_space,
    "text:tab": _odf_gap("\t"),
    "text:sheet-name": _odf_object,
    "text:title": _odf_object,
    "table:table": _ods_table,
    "table:named-range": _ods_named,
    "table:named-expression": _ods_named,
    "table:content-validation": _ods_validation,
    "table:help-message": _ods_values("table:title"),
    "table:error-message": _ods_values("table:title"),
    "table:filter-condition": _ods_filter,
    "table:filter-set-item": _ods_filter,
    "number:text": _ods_format,
    "style:map": _ods_condition("style:condition"),
    "calcext:condition": _ods_condition("calcext:value"),
    "table:data-pilot-field": _ods_values("table:source-field-name", "table:selected-page", "tableooo:display-name"),
    "table:data-pilot-member": _ods_values("table:name", "table:display-name", "tableooo:display-name"),
    "table:data-pilot-group": _ods_values("table:name"),
    "table:data-pilot-group-member": _ods_values("table:name"),
}


def workbook_tables(kind: str) -> tuple:
    """``(openers, inside, unescape)`` for the parts of a workbook."""
    return (_XLSX, None, unescape_excel) if kind == "xlsx" else (_ODS, _in_paragraph, unescape)


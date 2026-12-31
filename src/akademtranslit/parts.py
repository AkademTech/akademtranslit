"""The XML parts of a document: what holds text, and how it is converted (0.11.0).

:mod:`akademtranslit.documents` and :mod:`akademtranslit.spreadsheets` use
it; the heads of both say what is converted. :class:`_Conversion` has the
arguments and the counts of one document, :class:`_Part` reads one XML part,
and the tables at the end, ``_OOXML`` and ``_ODF``, say what each element is.
What is done with a text is in the class of the conversion alone
(:class:`_Rewriting`): :mod:`akademtranslit.words` has two more, which replace
words and which only read (0.14.0).
"""

from __future__ import annotations

import re
import unicodedata

from . import _convert_text, _steps
from .archive import DocumentError
from .detailed import AMBIGUOUS, CODE_OR_ABBREVIATION, NAME_WITH_TS, to_cyrillic_notes
from .markup import CDATA, EMPTY, END, MarkupError, Namespaces, attributes, escape, tokens, unescape
from .mend import _MARKS, _applied, _composed as _put_together
from .mend import _changes as _mendings
from .rules import (
    CYRILLIC_WORD,
    LATIN_1995_WORD,
    LATIN_2026_WORD,
    O_FORM_WORD,
    map_word,
    word_class,
)
from .scripts import fold_homoglyphs
from .tables import CYRILLIC, HOMOGLYPHS, LATIN_1995, LATIN_2026, SCRIPTS

_LETTER_RE = re.compile(r"[^\W\d_]")
# The reasons of a record that has more than the word, and what it has after it.
_WITH_SIGNS = frozenset((CODE_OR_ABBREVIATION, NAME_WITH_TS))
_SIGNS_AFTER_RE = re.compile(r"[\W\d_]*\Z")

# --- names ------------------------------------------------------------------------------

_TRANSITIONAL = "http://schemas.openxmlformats.org/"
_STRICT = "http://purl.oclc.org/ooxml/"
_MICROSOFT = "http://schemas.microsoft.com/office/"
_OASIS = "urn:oasis:names:tc:opendocument:xmlns:"

# The namespaces whose elements matter, each with the prefix the tables below use.
_KNOWN = {
    _TRANSITIONAL + "wordprocessingml/2006/main": "w",
    _STRICT + "wordprocessingml/main": "w",
    _TRANSITIONAL + "drawingml/2006/main": "a",
    _STRICT + "drawingml/main": "a",
    _TRANSITIONAL + "presentationml/2006/main": "p",
    _STRICT + "presentationml/main": "p",
    _TRANSITIONAL + "drawingml/2006/wordprocessingDrawing": "wp",
    _STRICT + "drawingml/wordprocessingDrawing": "wp",
    _TRANSITIONAL + "drawingml/2006/picture": "pic",
    _STRICT + "drawingml/picture": "pic",
    _TRANSITIONAL + "drawingml/2006/chart": "c",
    _STRICT + "drawingml/chart": "c",
    _TRANSITIONAL + "drawingml/2006/chartDrawing": "cdr",
    _STRICT + "drawingml/chartDrawing": "cdr",
    _TRANSITIONAL + "officeDocument/2006/math": "m",
    _STRICT + "officeDocument/math": "m",
    _MICROSOFT + "drawing/2014/chartex": "cx",
    _MICROSOFT + "word/2010/wordprocessingShape": "wps",
    _MICROSOFT + "word/2010/wordprocessingGroup": "wpg",
    _MICROSOFT + "word/2012/wordml": "w15",
    _TRANSITIONAL + "spreadsheetml/2006/main": "x",
    _STRICT + "spreadsheetml/main": "x",
    _TRANSITIONAL + "drawingml/2006/spreadsheetDrawing": "xdr",
    _STRICT + "drawingml/spreadsheetDrawing": "xdr",
    _MICROSOFT + "spreadsheetml/2009/9/main": "x14",
    _MICROSOFT + "spreadsheetml/2010/11/main": "x15",
    _MICROSOFT + "spreadsheetml/2011/1/ac": "x12ac",
    _MICROSOFT + "spreadsheetml/2018/threadedcomments": "tc",
    _MICROSOFT + "excel/2006/main": "xm",
    _TRANSITIONAL + "officeDocument/2006/relationships": "r",
    _STRICT + "officeDocument/relationships": "r",
    _TRANSITIONAL + "package/2006/relationships": "rel",
    _TRANSITIONAL + "package/2006/metadata/core-properties": "cp",
    _TRANSITIONAL + "package/2006/content-types": "ct",
    _TRANSITIONAL + "markup-compatibility/2006": "mc",
    "http://purl.org/dc/elements/1.1/": "dc",
    "http://www.w3.org/1998/Math/MathML": "math",
    _OASIS + "text:1.0": "text",
    _OASIS + "office:1.0": "office",
    _OASIS + "drawing:1.0": "draw",
    _OASIS + "dr3d:1.0": "dr3d",
    _OASIS + "table:1.0": "table",
    _OASIS + "presentation:1.0": "presentation",
    _OASIS + "svg-compatible:1.0": "svg",
    _OASIS + "xsl-fo-compatible:1.0": "fo",
    _OASIS + "style:1.0": "style",
    _OASIS + "form:1.0": "form",
    _OASIS + "meta:1.0": "meta",
    _OASIS + "datastyle:1.0": "number",
    _OASIS + "manifest:1.0": "manifest",
    "urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0": "calcext",
    "http://openoffice.org/2009/table": "tableooo",
    "http://www.idpf.org/2007/opf": "opf",
    "http://www.daisy.org/z3986/2005/ncx/": "ncx",
    _OASIS + "container": "ocf",
    "http://www.w3.org/2001/04/xmlenc#": "enc",
}

# The fields of Word whose result is not text of the author: a date, the
# number of a page, the name of a person or of a file, a merged value.
_KEPT_FIELDS = frozenset(
    "DATE TIME CREATEDATE SAVEDATE PRINTDATE EDITTIME PAGE NUMPAGES SECTIONPAGES PAGEREF AUTHOR LASTSAVEDBY "
    "USERNAME USERINITIALS USERADDRESS FILENAME TEMPLATE MERGEFIELD".split()
)

# --- the words of a formula -------------------------------------------------------------
#
# The text of a formula of Word or PowerPoint (m:oMath) is mostly the names of
# variables, units and functions; a word in it (тезлик, агар) is converted (0.18.0).

# Where in a formula a text is: in an index or an exponent, in the name of a function.
_INDEX, _NAME = 1, 2

# The names of functions, in lower case. What is written with no space after one is
# its argument: sinx, tgxdx.
_FUNCTIONS = (
    "sin cos tan tg ctg cot ctn sec csc cosec sinh cosh tanh coth sech csch cth "
    "arcsin arccos arctan arctg arcctg arccot arcsec arccsc arcctn asin acos atan actg arsh arch arth arcth arsinh arcosh "
    "artanh lim limsup liminf sup inf max min argmax argmin log exp mod div gcd lcm det dim ker deg rank diag grad rot curl "
    "sgn sign abs arg erf erfc cov var corr proj span const"
)
_FUNCTION_RE = re.compile("(?:%s)(?:d?[xyzt])*" % _FUNCTIONS.replace(" ", "|"))
_CYRILLIC_LETTER_RE = re.compile("[\u0400-\u0481\u048a-\u052f]")
# A letter of the Latin alphabets, in lower case; sh and ch are one, as ш and ч are.
_LATIN_LETTER_RE = re.compile("[sc]h|[a-zß-öø-ɏ]")
_LATIN_VOWEL_RE = re.compile("[aeiouö]")
# Variables that are multiplied, with a letter among them that is also a vowel: V = abh, F = mga.
_PRODUCT_RE = re.compile("[b-df-hj-np-tv-z]{2}[aeiou]|[aeiou][b-df-hj-np-tv-z]h")
# The points of a figure: ∠AOB, and АВС, which a Cyrillic keyboard has too.
_POINTS_RE = re.compile("[A-FK-T]{3,4}|[%s]{3,4}" % "".join(letter for _, letter in HOMOGLYPHS if letter.isupper()))
# The small letters that a Latin one looks like: ас may be a·c, typed with a Cyrillic keyboard.
_ALIKE = frozenset(letter for _, letter in HOMOGLYPHS if letter.islower())
# Two letters with nothing between them, no index as in б₁в.
_CYRILLIC_PAIR_RE = re.compile("[\u0400-\u0481\u048a-\u052f]{2}")
_SPACE_RE = re.compile("[ \t\r\n\u00a0\u2000-\u200a\u202f\u205f\u3000]")


def _is_formula_word(text: str, place: int, target: str, apart: bool = False) -> bool:
    """Whether ``text``, letters that stand together in a formula, is a word to
    convert: it has three letters or more, or four in an index, and is no name
    of a function, of variables or of points. Two Cyrillic letters are enough
    when they are small and one of them has no look-alike in Latin (``ва``,
    ``см``, ``мин``), in an index too. ``va`` is a word, and no product, only
    when it is ``apart``: a space is on both sides of it."""
    word = _composed(text)
    lower = word.lower()
    letters, latin = _CYRILLIC_LETTER_RE.findall(lower), len(_LATIN_LETTER_RE.findall(lower))
    cyrillic = len(letters)
    if not latin and word == lower and _CYRILLIC_PAIR_RE.search(word) and not _ALIKE.issuperset(letters):
        return True
    if word == "va":
        return apart and not place
    if cyrillic + latin < (4 if place & _INDEX else 3) or _POINTS_RE.fullmatch(word):
        return False
    if cyrillic:  # with Latin letters too, some may be variables: Vтез
        return not latin or target != CYRILLIC
    return not (
        place & _NAME
        or _FUNCTION_RE.fullmatch(lower)
        or _LATIN_VOWEL_RE.search(lower) is None  # mgh
        or word[1:] != lower[1:] and word != word.upper()  # UIt
        or _PRODUCT_RE.fullmatch(lower)
    )


# --- one paragraph ----------------------------------------------------------------------

# A word longer than this is not cut between its runs: all of it goes to the
# first, so that the time stays linear. No Uzbek word is so long.
_LONGEST = 64

# How source="auto" may read a word that shows its orthography, by its class
# (rules.word_class); the others are latin_1995 or latin_2026 by the text.
_READINGS = {
    CYRILLIC_WORD: (CYRILLIC,),
    LATIN_2026_WORD: (LATIN_2026,),
    LATIN_1995_WORD: (LATIN_1995,),
    O_FORM_WORD: (LATIN_2026,),
}


# NFC takes quadratic time to put a long run of combining marks in order, so a
# text with more than _MOST_MARKS marks (category M) in a row, which no
# language has, is left as it is. The expression finds where to look: a mark is
# no letter, digit or space.
_MOST_MARKS = 100
_MARKS_RE = re.compile(r"[^\w\s]{%d,}" % (_MOST_MARKS + 1))


def _too_many_marks(text: str) -> bool:
    if len(text) > _MOST_MARKS:
        for run in _MARKS_RE.finditer(text):
            count = 0
            for ch in run.group():
                count = count + 1 if unicodedata.category(ch)[0] == "M" else 0
                if count > _MOST_MARKS:
                    return True
    return False


def _composed(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _remembered(function):
    """``function`` with what it gave for each of its arguments kept: the
    words of a document come again. It goes when the document is done."""
    given: dict = {}

    def call(*arguments):
        if arguments not in given:
            given[arguments] = function(*arguments)
        return given[arguments]

    return call


def _has_words(whole: str) -> bool:
    """True if a text has a word, and is read: see ``_MOST_MARKS``."""
    return _LETTER_RE.search(whole) is not None and (whole.isascii() or not _too_many_marks(whole))


class _Rewriting:
    """What a :class:`_Part` asks about each text of one document, and the
    counts of the report: :meth:`changes` gives what is written in it. Here
    nothing changes."""

    #: The script that a language tag of Uzbek gets; ``None``: the tags stay.
    script = None
    #: Whether a text that is marked as deleted is read.
    deleted = True
    #: Whether the texts are kept, in ``_Part.texts``.
    collects = False
    #: Whether a text is mended first (0.18.0): then :meth:`changes` is given
    #: what ``_Part.mending`` says too.
    mends = False
    #: Whether the texts that the formulas of a workbook give, and those in the
    #: formats of numbers, are read too (0.18.0).
    results = False

    def __init__(self):
        self.paragraphs = self.words = self.changed = 0

    def changes(self, whole: str, ends: list, counted: bool = True) -> list:
        """What changes in ``whole``, as ``(start, end, new)`` in order, none
        over two of the pieces that end at ``ends``. ``counted``: whether its
        words go into the counts of the report."""
        return []

    def equation(self, whole: str, ends: list, counted: bool, place: int) -> list:
        """:meth:`changes` of a text of a formula (``m:oMath``; 0.18.0), at
        ``place`` in it: 0, or :data:`_INDEX` and :data:`_NAME`."""
        return []

    def format_text(self, whole: str, counted: bool = True) -> list:
        """:meth:`changes` of ``whole``, a text in the format of a number
        (``0" сўм"``; 0.18.0). It is no paragraph, and is counted once."""
        return []

    def uncount(self, whole: str, found: list) -> None:
        """``whole`` was counted, and stays as it is: ``found``, all that was
        to change in it, does not."""
        self.changed -= sum(_LETTER_RE.search(whole[start:end]) is not None for start, end, _ in found)

    def put(self, out: list, ends: list, piece: int, start: int, text: str, result: str) -> int:
        """Add to ``out`` what writes ``result`` for ``text``, the word at
        ``start``: a change for each piece, from the one numbered ``piece`` on,
        that has a part of it. The number of the first of them."""
        end = start + len(text)
        while ends[piece] <= start:
            piece += 1
        if end <= ends[piece]:
            out.append((start, end, result))
            return piece
        last = piece
        while ends[last] < end:
            last += 1
        places = [place - start for place in ends[piece:last]]
        done = cut = 0
        for place, stop in zip(places + [len(text)], self._cuts(text, result, places) + [len(result)]):
            if text[done:place] != result[cut:stop]:
                out.append((start + done, start + place, result[cut:stop]))
            done, cut = place, stop
        return piece

    def _cuts(self, text: str, result: str, places: list) -> list:
        """Where in ``result`` each part of ``text``, a word cut at
        ``places``, ends.

        A cut is where the letters before it, as they are or converted, begin
        the result, or those after it, converted, end it. Where neither is
        so, the place is inside a letter (``s`` | ``h``), and the next place
        that has a cut is taken: the letter goes whole to the first part."""
        if len(text) > _LONGEST:
            return [len(result)] * len(places)
        text, result, read = self.reading(text, result)
        found: dict = {}
        out = []
        last = 0
        for place in places:
            stop = len(result)
            for cut in range(place, len(text)):
                if cut not in found:
                    found[cut] = None
                    for head in (text[:cut], read(text[:cut])):
                        if result.startswith(head):
                            found[cut] = len(head)
                            break
                    else:
                        tail = read(text[cut:])
                        if result.endswith(tail):
                            found[cut] = len(result) - len(tail)
                if found[cut] is not None:
                    stop = found[cut]
                    break
            last = max(last, stop)
            out.append(last)
        return out

    def reading(self, text: str, result: str) -> tuple:
        """``(text, result, read)``: a word and its result as :meth:`_cuts`
        compares them, and the function that converts a part of the word."""
        return text, result, str


def _by_character(whole: str, edits: list) -> list:
    """``edits``, changes that :mod:`akademtranslit.mend` makes in ``whole``,
    as changes of one character each: a letter or a mark that stays is where it
    was, in the format that it had. A letter that comes of more (``ﬁ``, ``o ‘``
    -> ``ö``) is where the first of them was."""
    out = []
    for start, end, new, kind in edits:
        found = []
        done = 0
        for at in range(start, end):
            ch = whole[at]
            letter = new[done:done + 1]
            if letter and (ch == letter or (ch in _MARKS and letter in _MARKS)):
                done += 1
            else:
                letter = ""
            if ch != letter:
                found.append((at, at + 1, letter, kind))
        if done < len(new):
            found = [(at, at + 1, new if at == start else "", kind) for at in range(start, end)]
        out += found
    return out


class _Conversion(_Rewriting):
    """The arguments of one :func:`convert_document`, read, and its counts."""

    results = True

    def __init__(self, arguments: tuple, mends: bool = False):
        super().__init__()
        self.mends = mends
        self.formats: set = set()  # the texts of formats that are counted
        self.mended = 0
        self.tallies: dict = {}  # a text that was mended -> (words that changed, places mended), as counted
        self.arguments = arguments
        self.source, self.target, _, table, self.fold, *_ = arguments
        self.transforms = {script: _remembered(_steps(script, self.target, table)) for script in SCRIPTS}
        self.notes = _remembered(to_cyrillic_notes)
        self.script = "Cyrl" if self.target == CYRILLIC else "Latn"
        self.ambiguous: dict = {}

    def changes(self, whole: str, ends: list, counted: bool = True, shown: str = None, fixed: list = ()) -> list:
        """What converting ``whole`` changes in it: see :class:`_Rewriting`.
        With ``mends`` it is mended first; ``shown`` and ``fixed`` are what
        ``_Part.mending`` says."""
        edits = self.edits(whole if shown is None else shown, ends, fixed) if self.mends else []
        if not edits:
            return self.converted(whole, ends, counted)
        steps = _by_character(whole, edits)
        mended = _applied(whole, steps)
        if _too_many_marks(mended):
            return []
        places = []  # the ends of the pieces in the text that is mended
        shift = n = 0
        for end in ends:
            while n < len(steps) and steps[n][0] < end:
                shift += 1 - len(steps[n][2])
                n += 1
            places.append(end - shift)
        changed = self.changed
        found = self.converted(mended, places, counted)
        if counted:
            self.mended += len(edits)
            self.tallies[whole] = self.changed - changed, len(edits)
        return [change[:3] for change in _put_together(steps, [(*change, None) for change in found])]

    def edits(self, shown: str, ends: list, fixed: list) -> list:
        """What mending changes in a text, but nothing of the pieces ``fixed``:
        the text stays as it is around a picture that is in a word."""
        out = _mendings(shown, settings=self.arguments[2])
        if out and fixed:
            kept = []
            n = 0
            for edit in out:
                while n < len(fixed) and ends[fixed[n]] <= edit[0]:
                    n += 1
                if n == len(fixed) or (ends[fixed[n] - 1] if fixed[n] else 0) >= edit[1]:
                    kept.append(edit)
            return kept
        return out

    def uncount(self, whole: str, found: list) -> None:
        if whole in self.tallies:
            changed, mended = self.tallies[whole]
            self.changed -= changed
            self.mended -= mended
        else:
            super().uncount(whole, found)

    def equation(self, whole: str, ends: list, counted: bool, place: int) -> list:
        """What changes in ``whole``, a text of a formula: only its words, see
        :func:`_is_formula_word`. It is not mended, no hyphen is written in a
        date, which would be a minus, and it is not counted as a paragraph."""
        return self.converted(whole, ends, counted, place)

    def format_text(self, whole: str, counted: bool = True) -> list:
        paragraphs = self.paragraphs
        found = self.changes(whole, [len(whole)], counted and whole not in self.formats)
        if counted:
            self.formats.add(whole)
        self.paragraphs = paragraphs
        return found

    def converted(self, whole: str, ends: list, counted: bool, place: int = None) -> list:
        """:meth:`changes` of a text as it is, with nothing to mend.
        ``place``: where in a formula it is, or ``None``."""
        if whole.isascii():
            if _LETTER_RE.search(whole) is None:
                return []
        elif _too_many_marks(whole) or (_LETTER_RE.search(whole) is None and _composed(whole) == whole):
            return []
        source, target, settings, table, fold, skip_russian, skip_english, dates = self.arguments
        records: list = []
        _convert_text(
            whole, source, target, settings, table, True, fold, skip_russian, records, dates and place is None, skip_english,
            self.transforms, self.notes,
        )
        out = []
        words = piece = 0
        for start, end, text, result, confidence, reasons, _ in records:
            shown = text
            if confidence == AMBIGUOUS and not _WITH_SIGNS.isdisjoint(reasons):
                # SH-200 is one record, but a word and its signs in the document:
                # these are left as they are, each in its own run (0.18.0).
                signs = _SIGNS_AFTER_RE.search(text).group()
                if signs and len(signs) < len(text) and result.endswith(signs):
                    text, result = text[:-len(signs)], result[:-len(signs)]
            if place is not None:
                apart = start > 0 and None not in (_SPACE_RE.match(whole, start - 1), _SPACE_RE.match(whole, end))
                if not _is_formula_word(text, place, target, apart):
                    continue
            if counted and _LETTER_RE.search(text) is not None:
                words += 1
                self.changed += result != text
                if confidence == AMBIGUOUS:
                    self.ambiguous[shown] = self.ambiguous.get(shown, 0) + 1
            if result == text:
                continue
            if len(result) == len(text) and _LETTER_RE.search(text) is None:
                # The signs before the word of a date: only the one that changes is
                # written, since another may be a reference (&hearts; 1991-yil).
                out += ((start + k, start + k + 1, ch) for k, ch in enumerate(result) if ch != text[k])
                continue
            piece = self.put(out, ends, piece, start, text, result)
        self.words += words
        self.paragraphs += words > 0 and place is None
        return out

    def reading(self, text: str, result: str) -> tuple:
        """``(text, result, read)``: the word and its result in lower case
        when that keeps their lengths, and the function that converts a part
        of the word as the word was read."""
        if self.fold and _composed(text) == text:
            text = fold_homoglyphs(text)
        lower, lower_result = text.lower(), result.lower()
        if len(lower) == len(text) and len(lower_result) == len(result):
            text, result = lower, lower_result
        if self.source == "auto":
            scripts = _READINGS.get(word_class(_composed(text)), (LATIN_1995, LATIN_2026))
        else:
            scripts = (self.source,)

        def reader(script: str):
            transform = self.transforms[script]
            return lambda part: map_word(_composed(part), transform)

        for script in scripts:
            if reader(script)(text) == result:
                return text, result, reader(script)
        return text, result, reader(scripts[0])


# --- one part ---------------------------------------------------------------------------

# What the text between two tags is: text of the paragraph, text of it that is
# marked as deleted, or the instruction of a field. None: nothing to convert.
_TEXT, _DELETED, _INSTRUCTION = "text", "deleted", "instruction"

# How a text is written back: as it is in a CDATA section, with the escapes of
# a text, or with those of the value of an attribute. (pages.py and texts.py have more.)
_AS_IS, _IN_TEXT, _IN_VALUE = range(3)
# A line break that may be taken away with the hyphen before it (0.18.0): it is one
# character of the text, and the whole element in the file.
_BREAK = 7

# What a program does with a space at the edge of a text: keeps it; or drops it, and
# a new one is written as a no-break space (Word). A greater number: drops it, and
# the start tag that ends there gets xml:space="preserve" (Excel, where a formula
# may look for the text).
_KEEPS, _STRIPS = range(2)


class _Block:
    """The texts of a paragraph, or of anything else converted on its own, as
    ``(text, node)``: ``node`` says where the text is (see ``_Part.change``),
    or is ``None`` for what stands for a tab, a break or an object."""

    __slots__ = ("main", "deleted", "removed", "mode", "place", "run", "last")

    def __init__(self, mode, place: int = None):
        self.main: list = []
        self.deleted: list = []
        self.removed = 0  # how many w:del and w:moveFrom are open
        self.mode = mode  # what was read before it
        self.place = place  # of a text of a formula: where in it; None: no formula
        self.run = self.last = ""  # there, the m:rPr of the run now read, and of the last one with a text


class _Part:
    """One XML part: :meth:`read` goes over it once, and leaves in
    ``changes`` and ``tags`` what is to be written in place of what, as
    ``(start, end, new)``: texts, and the script of language tags; and in
    ``texts``, if the conversion collects them, the texts that are counted, as
    ``(where it begins, text)``."""

    def __init__(self, text: str, openers: dict, inside=None, conversion=None, prompts: bool = False):
        self.text = text
        self.openers = openers
        self.inside = inside
        self.conversion = conversion
        self.prompts = prompts
        self.names = Namespaces(_KNOWN)
        self.parents: list = []
        self.blocks: list = []
        self.saved: list = []
        self.mode = None
        self.strips = _KEEPS
        self.preserved = 0  # the last start tag that got xml:space, where it ends
        self.fields: list = []
        self.shapes: list = []
        self.hidden = 0  # in a field that is kept, or in a prompt
        self.numbers = 0  # in the numbers of a chart
        self.versions: list = []  # the mc:AlternateContent that are open, see _version
        self.bound = False
        self.unescape = unescape  # how a text is read: with more escapes in Excel
        self.at = 0  # where the element that ends now ends
        self.sheet = None  # of a workbook, see spreadsheets.py
        self.declared = False  # whether a <!DOCTYPE is passed over
        self.strict = False  # whether the attributes of every tag are read
        self.changes: list = []
        self.breaks: set = set()  # where the line breaks that are taken away begin
        self.tags: list = []
        self.texts: list = []
        self.found: dict = {}

    def read(self) -> None:
        text, names, parents = self.text, self.names, self.parents
        opened: list = []
        endings: list = []
        root = False
        for kind, start, end, name in tokens(text, self.declared):
            if kind <= CDATA:
                if self.mode is not None:
                    self.add(kind, start, end)
                continue
            if kind == END:
                if not opened or opened.pop() != name:
                    raise MarkupError("an end tag that does not match")
                parents.pop()
                ending, before = endings.pop()
                if ending is not None:
                    self.at = end
                    ending(self)
                if before is not None:
                    names.restore(before)
                continue
            if not opened:
                if root:
                    raise MarkupError("more than one root element")
                root = True
            if self.strict and text.find("=", start, end) >= 0:
                found = [attribute for attribute, _, _ in attributes(text, start, end)]
                if len(found) > 1 and len(set(found)) < len(found):
                    raise MarkupError("an attribute twice")
            before = names.declare(text, start, end) if text.find("xmlns", start, end) >= 0 else None
            known = names.name(name)
            opener = self.openers.get(known)
            if opener is None and self.mode is not None and self.inside is not None:
                opener = self.inside(known)
            ending = None if opener is None else opener(self, known, start, end)
            if kind == EMPTY:
                if ending is not None:
                    self.at = end
                    ending(self)
                if before is not None:
                    names.restore(before)
            else:
                opened.append(name)
                parents.append(known)
                endings.append((ending, before))
        if opened or not root:
            raise MarkupError("an element with no end" if opened else "no element")

    def add(self, kind: int, start: int, end: int) -> None:
        """The text ``text[start:end]``, for the block that is open."""
        raw = self.text[start:end]
        if self.mode == _INSTRUCTION:
            if self.fields:  # a mark inside the instruction may have ended it
                self.fields[-1][0].append(raw)
            return
        text, places = (raw, None) if kind == CDATA else self.unescape(raw)
        item = text, (start, places, _AS_IS if kind == CDATA else _IN_TEXT, self.strips, len(text))
        block = self.blocks[-1]
        if self.mode == _DELETED:
            block.deleted.append(item)
        else:
            self.convert(block.deleted, True, block.place)
            block.main.append(item)

    def gap(self, text: str, node: tuple = None) -> None:
        """An element that stands for ``text`` between two texts. ``node``: of
        a line break that may be taken away."""
        if self.blocks:
            block = self.blocks[-1]
            if block.removed:
                block.deleted.append((text, node))
            else:
                self.convert(block.deleted, True, block.place)
                block.main.append((text, node))

    def value(self, start: int, end: int) -> None:
        """The value of an attribute, a text on its own."""
        if start < end:
            self.convert([self.item(start, end)])

    def item(self, start: int, end: int) -> tuple:
        """The value ``text[start:end]`` of an attribute, as a block has a text."""
        text, places = self.unescape(self.text[start:end])
        return text, (start, places, _IN_VALUE, _KEEPS, len(text))

    def convert(self, items: list, deleted: bool = False, place: int = None) -> None:
        """Convert the texts of ``items`` together, and empty it. ``deleted``:
        they are marked as deleted. ``place``: where in a formula they are."""
        if not items:
            return
        if deleted and not self.conversion.deleted:
            items.clear()
            return
        ends = []
        size = 0
        for text, _ in items:
            size += len(text)
            ends.append(size)
        whole = "".join(text for text, _ in items)
        piece = 0
        counted = not self.versions or self.is_first(whole)
        if counted and self.conversion.collects and place is None:
            self.collect(next((node[0] for _, node in items if node is not None), 0), whole)
        if place is not None:
            found = self.conversion.equation(whole, ends, counted, place)
        else:
            more = self.mending(items, whole) if self.conversion.mends else ()
            found = self.conversion.changes(whole, ends, counted, *more)
        for start, end, new in found:
            while ends[piece] <= start:
                piece += 1
            text, node = items[piece]
            if node is not None:
                base = ends[piece] - len(text)
                self.change(node, start - base, end - base, new, whole[start:end])
        items.clear()

    def mending(self, items: list, whole: str) -> tuple:
        """What is to be known to mend ``whole``, the joined texts of
        ``items`` (0.18.0): the text as its reader sees it, with a line end
        where a line ends and as long as ``whole``; and the numbers of the
        items that have to stay, since what they stand for is not a text."""
        return self.shown(items, whole), [n for n, (_, node) in enumerate(items) if node is None]

    def shown(self, items: list, whole: str) -> str:
        return whole

    def collect(self, at: int, whole: str) -> None:
        """Keep ``whole``, a text that begins at ``at``, if it has a word."""
        if _has_words(whole):
            self.texts.append((at, whole))

    def is_first(self, whole: str) -> bool:
        """False if ``whole``, a text in an ``mc:AlternateContent``, is the
        text of an earlier version of the same content once more."""
        first = True
        for version, seen in self.versions[:_VERSIONS]:
            most, last, times = seen.get(whole, (0, version, 0))
            times = times + 1 if last == version else 1
            seen[whole] = max(most, times), version, times
            first = first and times > most
        return first

    def change(self, node: tuple, start: int, end: int, new: str, old: str) -> None:
        """``new`` for ``old``, the characters ``start`` to ``end`` of a text."""
        at, places, form, strips, size = node
        if form == _BREAK:
            self.line_break(at, at + places[1], new)
            return
        if strips > _STRIPS:
            lost = (start == 0 and new[:1] == " " != old[:1]) or (end == size and new[-1:] == " " != old[-1:])
            if lost and self.preserved != strips:
                self.preserved = strips
                self.changes.append(self.preserving(strips))
        elif strips:
            # Word drops a space at the edge of this text; see the module.
            if start == 0 and new[:1] == " " and old[0] != " ":
                new = "\N{NO-BREAK SPACE}" + new[1:]
            if end == size and new[-1:] == " " and old[-1] != " ":
                new = new[:-1] + "\N{NO-BREAK SPACE}"
        if places is not None:
            start, end = places[start], places[end]
        self.changes.append((at + start, at + end, self.written(new, form)))

    def line_break(self, start: int, end: int, new: str) -> None:
        """``new`` for the line break that is ``text[start:end]``. With no
        ``new`` it is taken away; else it stays, since no character can stand
        in its place."""
        if not new:
            self.changes.append((start, end, ""))
            self.breaks.add(start)

    def preserving(self, end: int) -> tuple:
        """The change that gives the start tag before ``end`` an
        ``xml:space="preserve"``: in place of the value it has, if any."""
        for name, a, b in attributes(self.text, self.text.rfind("<", 0, end), end):
            if name == "xml:space":
                return a, b, "preserve"
        return end - 1, end - 1, ' xml:space="preserve"'

    def written(self, new: str, form: int) -> str:
        """``new`` with the escapes that its place needs."""
        return new if form == _AS_IS else escape(new, form == _IN_VALUE)

    def tag(self, start: int, end: int) -> None:
        """The language tag ``text[start:end]``: the script of an Uzbek one."""
        script = self.conversion.script
        match = _LANGUAGE_RE.fullmatch(self.text, start, end) if script is not None else None
        if match is not None and match.group(1).lower() != script.lower():
            self.tags.append((match.start(1), match.end(1), script))

    def attribute(self, wanted: str, start: int, end: int):
        """The value of the attribute ``wanted``, a name with the known
        prefix, of the start tag ``text[start:end]``, or ``None``."""
        for name, a, b in attributes(self.text, start, end):
            if self.names.name(name, True) == wanted:
                return unescape(self.text[a:b])[0]
        return None

    def result(self) -> str:
        """The part with its changes. Two over one another would write a broken
        file: they are refused."""
        out = []
        at = gone = 0
        for start, end, new in sorted(self.changes + self.tags):
            if start < gone:
                continue  # the language of a line break that is taken away
            if start in self.breaks:
                gone = end
            if not at <= start <= end:
                raise DocumentError("damaged", f"two changes over one another at {start}")
            out += (self.text[at:start], new)
            at = end
        out.append(self.text[at:])
        return "".join(out)


# --- what an element does ------------------------------------------------------------------
#
# opener(part, name, start, end), for the start tag text[start:end] of the
# element name; it returns what is called with the part when the element ends,
# or None.

_LANGUAGE_RE = re.compile("uz-(Cyrl|Latn)(?:-UZ)?", re.IGNORECASE)


def _paragraph(part, name, start, end):
    """A paragraph whose text is in elements of its own (w:t, a:t)."""
    part.blocks.append(_Block(part.mode))
    part.mode = None
    return _end_block


def _text_block(part, name, start, end):
    """An element whose own text is converted on its own."""
    part.blocks.append(_Block(part.mode))
    part.mode, part.strips = _TEXT, _KEEPS
    return _end_block


def _end_block(part):
    block = part.blocks.pop()
    part.mode = block.mode
    part.convert(block.deleted, True, block.place)
    part.convert(block.main, False, block.place)


def _run_text(part, name, start, end):
    if not part.blocks:
        return None
    if part.hidden:
        part.gap(" ")
        return None
    part.mode = _DELETED if name == "w:delText" or part.blocks[-1].removed else _TEXT
    part.strips = _KEEPS if name == "a:t" or part.text.find("preserve", start, end) >= 0 else _STRIPS
    return _end_text


def _end_text(part):
    part.mode = None


def _gap(text: str):
    def opener(part, name, start, end):
        part.gap(text)

    return opener


def _break(part, name, start, end):
    """A line break: it goes, all of its element, when a word that it divides
    is mended (0.18.0). The end of a page or of a column stays."""
    if not part.conversion.mends or part.attribute("w:type", start, end) in ("page", "column"):
        part.gap("\n")
        return None
    places = [0, end - start]
    part.gap("\n", (start, places, _BREAK, _KEEPS, 1))

    def ending(part):
        places[1] = part.at - start

    return ending


def _formula(part, name, start, end):
    """A formula: an object in its paragraph, and a text of its own."""
    part.gap(" ")
    part.blocks.append(_Block(part.mode, 0))
    part.mode = None
    return _end_block


def _argument(part, name, start, end):
    """A part of a formula with a text of its own: a base, an index, a
    numerator. What is in an index is in it however deep; the limit of a
    function (``lim`` over ``x → 0``) is not its name."""
    if not part.blocks or part.blocks[-1].place is None:
        return None
    place = part.blocks[-1].place
    if name in ("m:sub", "m:sup"):
        place = _INDEX
    elif name == "m:fName":
        place |= _NAME
    elif name != "m:e":
        place &= _INDEX
    part.gap("\N{OBJECT REPLACEMENT CHARACTER}")
    part.blocks.append(_Block(None, place))
    return _end_block


def _formula_run(part, name, start, end):
    if part.blocks:
        part.blocks[-1].run = ""


def _formula_style(part, name, start, end):
    """The properties of a run of a formula: whether it is a variable or a text."""

    def ending(part):
        if part.blocks:
            part.blocks[-1].run = part.text[start:part.at]

    return ending


def _formula_text(part, name, start, end):
    if not part.blocks or part.blocks[-1].place is None:
        return None
    block = part.blocks[-1]
    if part.hidden:
        part.gap(" ")
        return None
    if block.run != block.last and (block.main or block.deleted):
        part.gap("\N{OBJECT REPLACEMENT CHARACTER}")  # a variable beside a word is not a letter of it
    block.last = block.run
    part.mode = _DELETED if block.removed else _TEXT
    part.strips = _KEEPS
    return _end_text


def _run_tab(part, name, start, end):
    """w:tab is a tab in a run, and the place of a tab stop in w:tabs."""
    if part.parents and part.parents[-1] == "w:r":
        part.gap("\t")


def _removed(part, name, start, end):
    if not part.blocks:
        return None
    block = part.blocks[-1]
    block.removed += 1

    def ending(part):
        block.removed -= 1

    return ending


def _hide(part, name, start, end):
    """An element whose text is kept: a field of a slide."""
    part.gap(" ")
    part.hidden += 1
    return _show


def _show(part):
    part.hidden -= 1


_FIELD_NAME_RE = re.compile("[^ \t\r\n\\\\]+")


def _is_kept(instruction: str) -> bool:
    """True if a field with this instruction, whose first word is the name of
    the field, keeps its result."""
    name = _FIELD_NAME_RE.search(instruction)
    return name is not None and name.group().upper() in _KEPT_FIELDS


def _simple_field(part, name, start, end):
    if _is_kept(part.attribute("w:instr", start, end) or ""):
        return _hide(part, name, start, end)
    return None


def _field_mark(part, name, start, end):
    """w:fldChar: a field is its instruction, then its result, and may be in
    another's. ``fields`` has ``[texts of the instruction, whether it is still
    read, whether the text is hidden]`` for each that is open."""
    kind = part.attribute("w:fldCharType", start, end)
    if kind == "begin":
        part.fields.append([[], True, True])
        part.hidden += 1
    elif kind == "separate" and part.fields and part.fields[-1][1]:
        field = part.fields[-1]
        field[1] = False
        field[2] = _is_kept("".join(field[0]))
        part.hidden -= not field[2]
    elif kind == "end" and part.fields:
        part.hidden -= part.fields.pop()[2]


def _instruction(part, name, start, end):
    if part.fields and part.fields[-1][1]:
        part.mode = _INSTRUCTION
        return _end_text
    return None


def _shape(part, name, start, end):
    part.shapes.append(0)
    return _end_shape


def _end_shape(part):
    part.hidden -= part.shapes.pop()


def _placeholder(part, name, start, end):
    """p:ph: the shape is a placeholder. In a layout or a master, its text is a prompt."""
    if part.prompts and part.shapes and not part.shapes[-1]:
        part.shapes[-1] = 1
        part.hidden += 1


# mc:AlternateContent has the same content in two versions or more: mc:Choice
# for the programs that know its elements, mc:Fallback for the others. A text
# box is written so. All of them are converted, and a text that an earlier one
# has is counted once. part.versions has, for each that is open, the number of
# the version now read and, for each text, how often it came in the version
# that has it most, the last version it came in and how often there. In one
# another they are told apart to this depth, so that the time stays linear.
_VERSIONS = 8


def _versions(part, name, start, end):
    part.versions.append([0, {}])
    return _end_versions


def _end_versions(part):
    part.versions.pop()


def _version(part, name, start, end):
    if part.versions:
        part.versions[-1][0] += 1


def _numbers(part, name, start, end):
    part.numbers += 1
    return _end_numbers


def _end_numbers(part):
    part.numbers -= 1


def _chart_text(part, name, start, end):
    return None if part.numbers else _text_block(part, name, start, end)


def _rewritten(whole: str, found: list) -> str:
    """``whole`` with the changes ``found`` made."""
    out = []
    at = 0
    for start, end, new in found:
        out += (whole[at:start], new)
        at = end
    out.append(whole[at:])
    return "".join(out)


def _write(part, items: list, start: int, end: int, new: str) -> None:
    """``new`` for the characters ``start`` to ``end`` of the joined texts of
    ``items``: in the first text that has any of them."""
    at = 0
    for text, node in items:
        a, b = max(start - at, 0), min(end - at, len(text))
        if a < b and node is not None:
            part.change(node, a, b, new, text[a:b])
            new = ""
        at += len(text)


# In the format of a number: a character after one of these three is not a code
# (after _ it is only a width, after * it fills the cell); then the codes in
# brackets, and a text in quotes.
_FORMAT_RE = re.compile('[\\\\_*].|\\[[^\\[\\]]*\\]|"([^"]*)"', re.DOTALL)
# The most characters Excel takes in one.
_LONGEST_FORMAT = 255


def _format_code(part, items: list) -> None:
    """Convert the texts in quotes of the format of a number (0.18.0):
    ``#,##0" сўм"``. No other letter is one of a text for sure: ``д`` may be
    the code of a day."""
    code = "".join(text for text, _ in items)
    places = [match.span(1) for match in _FORMAT_RE.finditer(code)]
    for counted in (False, True):
        found = [
            (start + a, start + b, new)
            for start, end in places if start < end
            for a, b, new in part.conversion.format_text(code[start:end], counted)
        ]
        if found and len(_rewritten(code, found)) > max(_LONGEST_FORMAT, len(code)):
            return
    for start, end, new in found:
        _write(part, items, start, end, new)


def _number_format(part, name, start, end):
    for attribute, a, b in attributes(part.text, start, end):
        if attribute == "formatCode" and a < b:
            _format_code(part, [part.item(a, b)])


def _format_element(part, name, start, end):
    """The format of the numbers of a chart, as an element."""
    _text_block(part, name, start, end)
    return _end_format_element


def _end_format_element(part):
    block = part.blocks.pop()
    part.mode = block.mode
    _format_code(part, block.main)


def _described(part, name, start, end):
    """The alternative text of a picture or a shape."""
    for attribute, a, b in attributes(part.text, start, end):
        if attribute in ("descr", "title"):
            part.value(a, b)


def _caption(part, name, start, end):
    """The title and the description of a table of Word."""
    for attribute, a, b in attributes(part.text, start, end):
        if part.names.name(attribute, True) == "w:val":
            part.value(a, b)


def _language(part, name, start, end):
    if part.text.find("uz-", start, end) >= 0:
        for attribute, a, b in attributes(part.text, start, end):
            if part.names.name(attribute, True) in ("w:val", "w:eastAsia", "w:bidi", "lang", "altLang"):
                part.tag(a, b)


def _binding(part, name, start, end):
    part.bound = True


_OBJECT = _gap(" ")

# WordprocessingML, PresentationML, DrawingML, charts and the core properties.
_OOXML = {
    "w:p": _paragraph,
    "a:p": _paragraph,
    "w:t": _run_text,
    "a:t": _run_text,
    "w:delText": _run_text,
    "w:tab": _run_tab,
    "w:ptab": _gap("\t"),
    "w:br": _break,
    "w:cr": _break,
    "a:br": _break,
    "w:noBreakHyphen": _gap("-"),
    "w:sym": _OBJECT,
    "w:drawing": _OBJECT,
    "w:pict": _OBJECT,
    "w:object": _OBJECT,
    "m:oMath": _formula,
    **dict.fromkeys(("m:e", "m:num", "m:den", "m:sub", "m:sup", "m:deg", "m:lim", "m:fName"), _argument),
    "m:r": _formula_run,
    "m:rPr": _formula_style,
    "m:t": _formula_text,
    "w:footnoteReference": _OBJECT,
    "w:endnoteReference": _OBJECT,
    "w:commentReference": _OBJECT,
    "w:footnoteRef": _OBJECT,
    "w:endnoteRef": _OBJECT,
    "w:annotationRef": _OBJECT,
    "w:del": _removed,
    "w:moveFrom": _removed,
    "w:fldSimple": _simple_field,
    "w:fldChar": _field_mark,
    "w:instrText": _instruction,
    "a:fld": _hide,
    "p:sp": _shape,
    "p:pic": _shape,
    "p:graphicFrame": _shape,
    "p:cxnSp": _shape,
    "p:ph": _placeholder,
    "p:text": _text_block,
    "c:v": _chart_text,
    "cx:v": _chart_text,
    "cx:pt": _chart_text,
    "c:numCache": _numbers,
    "c:numLit": _numbers,
    "cx:numDim": _numbers,
    "c:formatCode": _format_element,
    **dict.fromkeys(("c:numFmt", "cx:numFmt", "cx:lvl"), _number_format),
    "wp:docPr": _described,
    "pic:cNvPr": _described,
    "p:cNvPr": _described,
    "wps:cNvPr": _described,
    "wpg:cNvPr": _described,
    "cdr:cNvPr": _described,
    "w:tblCaption": _caption,
    "w:tblDescription": _caption,
    "w:lang": _language,
    "w:themeFontLang": _language,
    "a:rPr": _language,
    "a:defRPr": _language,
    "a:endParaRPr": _language,
    "w:dataBinding": _binding,
    "w15:dataBinding": _binding,
    "mc:AlternateContent": _versions,
    "mc:Choice": _version,
    "mc:Fallback": _version,
    "dc:title": _text_block,
    "dc:subject": _text_block,
    "dc:description": _text_block,
    "cp:keywords": _text_block,
    "cp:value": _text_block,
}


def _odf_gap(text: str):
    def opener(part, name, start, end):
        if part.mode is not None:
            part.gap(text)

    return opener


def _odf_break(part, name, start, end):
    return None if part.mode is None else _break(part, name, start, end)


def _odf_object(part, name, start, end):
    """An element in a paragraph whose own text is not text of it: a frame, a
    note, a date. What is in it is read as if it were outside."""
    if part.mode is None:
        return None
    part.gap(" ")
    part.saved.append(part.mode)
    part.mode = None
    return _end_object


def _end_object(part):
    part.mode = part.saved.pop()


def _odf_paragraph(part, name, start, end):
    return None if part.hidden else _text_block(part, name, start, end)


# The placeholders of a master whose text is shown on the slides: no prompts.
_SHOWN_CLASSES = frozenset(("header", "footer", "date-time", "page-number"))


def _is_prompt(part, start, end) -> bool:
    """True if a frame of a master holds a prompt: it has a class (``title``,
    ``outline``, ``notes``...) but not one of :data:`_SHOWN_CLASSES`, or is
    marked as a placeholder and has none. LibreOffice does not mark the
    placeholders of an ODP it makes from a PPTX: they have the class alone."""
    kind = part.attribute("presentation:class", start, end)
    if kind is not None:
        return kind not in _SHOWN_CLASSES
    return part.attribute("presentation:placeholder", start, end) == "true"


def _odf_frame(part, name, start, end):
    """draw:frame and draw:custom-shape: an object, and in the masters of a
    presentation, where it is a placeholder, a prompt ("Click to edit"), as
    p:ph in PPTX (0.12.0)."""
    ending = _odf_object(part, name, start, end)
    if not part.prompts or not _is_prompt(part, start, end):
        return ending
    part.hidden += 1

    def shown(part):
        part.hidden -= 1
        if ending is not None:
            ending(part)

    return shown


def _in_paragraph(name: str):
    """In a paragraph of ODF, the elements of the text namespace that are not
    in the table, and those of a namespace not known, hold text of it; any
    other is an object."""
    return None if name.startswith(("text:", "?:")) else _odf_object


def _odf_language(part, name, start, end):
    if part.conversion.script is None:
        return
    language = None
    found = []
    for attribute, a, b in attributes(part.text, start, end):
        attribute = part.names.name(attribute, True)
        if attribute == "fo:language":
            language = part.text[a:b]
        elif attribute == "fo:script" and part.text[a:b] in ("Cyrl", "Latn"):
            found.append((a, b, part.conversion.script))
        elif attribute == "style:rfc-language-tag":
            part.tag(a, b)
    if language == "uz":
        part.tags += [item for item in found if part.text[item[0]:item[1]] != item[2]]


# OpenDocument: content.xml, styles.xml and meta.xml.
_ODF = {
    "text:p": _odf_paragraph,
    "text:h": _odf_paragraph,
    "draw:frame": _odf_frame,
    "draw:custom-shape": _odf_frame,
    "svg:title": _text_block,
    "svg:desc": _text_block,
    "table:title": _text_block,
    "table:desc": _text_block,
    "text:tab": _odf_gap("\t"),
    "text:line-break": _odf_break,
    "text:s": _odf_gap(" "),
    "style:text-properties": _odf_language,
    "dc:title": _text_block,
    "dc:subject": _text_block,
    "dc:description": _text_block,
    "meta:keyword": _text_block,
    **dict.fromkeys(
        ["text:" + name for name in (
            "note page-number page-count date time creation-date creation-time modification-date modification-time "
            "print-date print-time editing-duration author-name author-initials initial-creator creator printed-by "
            "file-name template-name sender-firstname sender-lastname sender-initials sender-email sender-company "
            "sender-position sender-title sender-street sender-city sender-postal-code sender-country "
            "sender-state-or-province sender-phone-private sender-phone-work sender-fax database-display "
            "database-name bibliography-mark script"
        ).split()],
        _odf_object,
    ),
}


def _content_type(part, name, start, end):
    key = part.attribute("PartName" if name == "ct:Override" else "Extension", start, end)
    kind = part.attribute("ContentType", start, end)
    if key and kind:
        part.found[name, key.lower()] = kind.lower()


_CONTENT_TYPES = {"ct:Override": _content_type, "ct:Default": _content_type}


def _file_entry(part, name, start, end):
    path = part.attribute("manifest:full-path", start, end)
    part.found[path] = part.attribute("manifest:media-type", start, end)


def _encryption(part, name, start, end):
    raise DocumentError("encrypted", "an ODF document with a password")


def _relation(part, name, start, end):
    if part.attribute("TargetMode", start, end) != "External":
        part.found[part.attribute("Id", start, end)] = part.attribute("Target", start, end) or ""


_RELATIONS = {"rel:Relationship": _relation}

_MANIFEST = {"manifest:file-entry": _file_entry, "manifest:encryption-data": _encryption}

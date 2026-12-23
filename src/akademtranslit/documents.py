"""DOCX, PPTX, ODT and ODP documents converted (0.11.0).

    >>> from akademtranslit.documents import convert_document
    >>> result = convert_document(data, target="latin_2026")    # doctest: +SKIP
    >>> result.report["changed"], result.report["warnings"]     # doctest: +SKIP
    (1204, [{'code': 'embedded-file', 'part': 'word/embeddings/Sheet1.xlsx'}])

A document is a ZIP file of XML parts. :func:`convert_document` changes the
text in them and the language tags of Uzbek, and nothing else: the tags, the
attributes, the spaces and the order of a part stay byte for byte, a part
with no change keeps its compressed bytes, and the entries keep their order.
It works in memory: no file is read or written, nothing is sent.

**A paragraph is converted whole.** A word processor cuts a word into runs
wherever its format or its history changes (``Ўзбек`` in bold, ``истон``
not), so the texts of a paragraph are joined, converted as
:func:`~akademtranslit.convert` converts them, and each word is given back to
the runs it came from. The results of the runs join to ``convert`` of the
joined text. A word over two runs is cut where its letters are; a letter that
comes of two (``s`` + ``h`` -> ``ш``) goes whole to the first. A tab, a line
break, a picture and the mark of a note end a word.

One character may differ from ``convert``. Word drops a space at the edge of a
text that has no ``xml:space="preserve"``, so where a date gets its space
there (``1991-`` | ``yil`` -> ``1991`` | ``йил``), it is a no-break space.

Which elements hold text is told by their namespace, not by their prefix, and
which parts by their content type, not by their file name. Of the formats,
the tables below are the documentation: ``_OOXML`` and ``_ODF`` for the
elements, ``_TEXT_TYPES`` for the parts.

Not imported by the package: ``import akademtranslit`` does not load it.
"""

from __future__ import annotations

import re
import unicodedata

from . import _arguments, _convert_text, _steps
from .archive import MAX_ENTRIES, DocumentError, read_archive, unpack, write_archive
from .detailed import AMBIGUOUS, to_cyrillic_notes
from .markup import CDATA, EMPTY, END, MarkupError, Namespaces, attributes, escape, tokens, unescape
from .rules import (
    CYRILLIC_WORD,
    LATIN_1995_WORD,
    LATIN_2026_WORD,
    O_FORM_WORD,
    map_word,
    word_class,
)
from .scripts import fold_homoglyphs
from .tables import CYRILLIC, LATIN_1995, LATIN_2026, SCRIPTS

__all__ = [
    "DocumentError",
    "DocumentResult",
    "FORMATS",
    "MAX_ENTRIES",
    "MAX_UNPACKED",
    "WARNINGS",
    "convert_document",
    "document_format",
]

#: The formats, as :func:`document_format` and ``report["format"]`` name them.
FORMATS = ("docx", "pptx", "odt", "odp")

#: The most bytes a document may have unpacked, unless ``max_unpacked`` says otherwise.
MAX_UNPACKED = 512 * 1024 * 1024

#: The codes of ``report["warnings"]``:
#:
#: ``macro``
#:     macros (``vbaProject.bin``, ``Basic/``): not read, and a text they
#:     look for may have changed;
#: ``signature``
#:     a digital signature, which is no longer valid once a part changes;
#: ``embedded-file``
#:     a file in the document (the workbook of a chart, a chart of ODF): not
#:     converted;
#: ``not-utf-8``
#:     a part in another encoding: left as it is;
#: ``data-binding``
#:     a content control bound to ``customXml``, which is not converted: Word
#:     may write the old text over the new.
WARNINGS = ("macro", "signature", "embedded-file", "not-utf-8", "data-binding")

_LETTER_RE = re.compile(r"[^\W\d_]")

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
    _OASIS + "manifest:1.0": "manifest",
}

_WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml."
_SLIDES = "application/vnd.openxmlformats-officedocument.presentationml."
_DRAWING = "application/vnd.openxmlformats-officedocument.drawingml."

# The content type of the main part, in lower case -> the format.
_MAIN_TYPES = {
    _WORD + "document.main+xml": "docx",
    _WORD + "template.main+xml": "docx",
    "application/vnd.ms-word.document.macroenabled.main+xml": "docx",
    "application/vnd.ms-word.template.macroenabledtemplate.main+xml": "docx",
    _SLIDES + "presentation.main+xml": "pptx",
    _SLIDES + "template.main+xml": "pptx",
    _SLIDES + "slideshow.main+xml": "pptx",
    "application/vnd.ms-powerpoint.presentation.macroenabled.main+xml": "pptx",
    "application/vnd.ms-powerpoint.template.macroenabled.main+xml": "pptx",
    "application/vnd.ms-powerpoint.slideshow.macroenabled.main+xml": "pptx",
}

# The content types of the other parts that are read. styles, settings and
# numbering have language tags and no text.
_TEXT_TYPES = frozenset(
    [_WORD + kind for kind in (
        "header+xml", "footer+xml", "footnotes+xml", "endnotes+xml", "comments+xml", "document.glossary+xml",
        "styles+xml", "settings+xml", "numbering+xml",
    )]
    + [_SLIDES + kind for kind in ("slide+xml", "notesslide+xml", "comments+xml")]
    + [_DRAWING + kind for kind in ("chart+xml", "chartshapes+xml", "diagramdata+xml")]
    + [
        "application/vnd.ms-powerpoint.comments+xml",
        "application/vnd.ms-office.chartex+xml",
        "application/vnd.ms-office.drawingml.diagramdrawing+xml",
        "application/vnd.openxmlformats-package.core-properties+xml",
    ]
)

# The same, for the layouts and the masters: the text of a placeholder there
# is a prompt ("Click to add a title"), which the slides do not show.
_PROMPT_TYPES = frozenset(
    _SLIDES + kind for kind in ("slidelayout+xml", "slidemaster+xml", "notesmaster+xml", "handoutmaster+xml")
)

_ODF_TYPES = {
    "application/vnd.oasis.opendocument.text": "odt",
    "application/vnd.oasis.opendocument.text-template": "odt",
    "application/vnd.oasis.opendocument.presentation": "odp",
    "application/vnd.oasis.opendocument.presentation-template": "odp",
}
_ODF_PARTS = ("content.xml", "styles.xml", "meta.xml")

# The fields of Word whose result is not text of the author: a date, the
# number of a page, the name of a person or of a file, a merged value.
_KEPT_FIELDS = frozenset(
    "DATE TIME CREATEDATE SAVEDATE PRINTDATE EDITTIME PAGE NUMPAGES SECTIONPAGES PAGEREF AUTHOR LASTSAVEDBY "
    "USERNAME USERINITIALS USERADDRESS FILENAME TEMPLATE MERGEFIELD".split()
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


class _Conversion:
    """The arguments of one :func:`convert_document`, read, and its counts."""

    def __init__(self, arguments: tuple):
        self.arguments = arguments
        self.source, self.target, _, table, self.fold, *_ = arguments
        self.transforms = {script: _remembered(_steps(script, self.target, table)) for script in SCRIPTS}
        self.notes = _remembered(to_cyrillic_notes)
        self.script = "Cyrl" if self.target == CYRILLIC else "Latn"
        self.paragraphs = self.words = self.changed = 0
        self.ambiguous: dict = {}

    def changes(self, whole: str, ends: list, counted: bool = True) -> list:
        """What converting ``whole`` changes in it, as ``(start, end, new)``
        in order, none over two of the pieces that end at ``ends``.
        ``counted``: whether its words go into the counts of the report."""
        if whole.isascii():
            if _LETTER_RE.search(whole) is None:
                return []
        elif _too_many_marks(whole) or (_LETTER_RE.search(whole) is None and _composed(whole) == whole):
            return []
        source, target, settings, table, fold, skip_russian, skip_english, dates = self.arguments
        records: list = []
        _convert_text(
            whole, source, target, settings, table, True, fold, skip_russian, records, dates, skip_english,
            self.transforms, self.notes,
        )
        out = []
        words = piece = 0
        for start, end, text, result, confidence, _, _ in records:
            if counted and _LETTER_RE.search(text) is not None:
                words += 1
                self.changed += result != text
                if confidence == AMBIGUOUS:
                    self.ambiguous[text] = self.ambiguous.get(text, 0) + 1
            if result == text:
                continue
            while ends[piece] <= start:
                piece += 1
            if end <= ends[piece]:
                out.append((start, end, result))
                continue
            last = piece
            while ends[last] < end:
                last += 1
            places = [place - start for place in ends[piece:last]]
            done = cut = 0
            for place, stop in zip(places + [len(text)], self._cuts(text, result, places) + [len(result)]):
                if text[done:place] != result[cut:stop]:
                    out.append((start + done, start + place, result[cut:stop]))
                done, cut = place, stop
        self.words += words
        self.paragraphs += words > 0
        return out

    def _cuts(self, text: str, result: str, places: list) -> list:
        """Where in ``result`` each part of ``text``, a word cut at
        ``places``, ends.

        A cut is where the letters before it, as they are or converted, begin
        the result, or those after it, converted, end it. Where neither is
        so, the place is inside a letter (``s`` | ``h``), and the next place
        that has a cut is taken: the letter goes whole to the first part."""
        if _LETTER_RE.search(text) is None and len(text) == len(result):
            return places
        if len(text) > _LONGEST:
            return [len(result)] * len(places)
        text, result, read = self._reading(text, result)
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

    def _reading(self, text: str, result: str) -> tuple:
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
# a text, or with those of the value of an attribute.
_AS_IS, _IN_TEXT, _IN_VALUE = range(3)


class _Block:
    """The texts of a paragraph, or of anything else converted on its own, as
    ``(text, node)``: ``node`` says where the text is (see ``_Part.change``),
    or is ``None`` for what stands for a tab, a break or an object."""

    __slots__ = ("main", "deleted", "removed", "mode")

    def __init__(self, mode):
        self.main: list = []
        self.deleted: list = []
        self.removed = 0  # how many w:del and w:moveFrom are open
        self.mode = mode  # what was read before it


class _Part:
    """One XML part: :meth:`read` goes over it once, and leaves in
    ``changes`` and ``tags`` what is to be written in place of what, as
    ``(start, end, new)``: texts, and the script of language tags."""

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
        self.strips = False
        self.fields: list = []
        self.shapes: list = []
        self.hidden = 0  # in a field that is kept, or in a prompt
        self.numbers = 0  # in the numbers of a chart
        self.versions: list = []  # the mc:AlternateContent that are open, see _version
        self.bound = False
        self.changes: list = []
        self.tags: list = []
        self.found: dict = {}

    def read(self) -> None:
        text, names, parents = self.text, self.names, self.parents
        opened: list = []
        endings: list = []
        root = False
        for kind, start, end, name in tokens(text):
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
                    ending(self)
                if before is not None:
                    names.restore(before)
                continue
            if not opened:
                if root:
                    raise MarkupError("more than one root element")
                root = True
            before = names.declare(text, start, end) if text.find("xmlns", start, end) >= 0 else None
            known = names.name(name)
            opener = self.openers.get(known)
            if opener is None and self.mode is not None and self.inside is not None:
                opener = self.inside(known)
            ending = None if opener is None else opener(self, known, start, end)
            if kind == EMPTY:
                if ending is not None:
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
        text, places = (raw, None) if kind == CDATA else unescape(raw)
        item = text, (start, places, _AS_IS if kind == CDATA else _IN_TEXT, self.strips, len(text))
        block = self.blocks[-1]
        if self.mode == _DELETED:
            block.deleted.append(item)
        else:
            self.convert(block.deleted)
            block.main.append(item)

    def gap(self, text: str) -> None:
        """An element that stands for ``text`` between two texts."""
        if self.blocks:
            block = self.blocks[-1]
            if block.removed:
                block.deleted.append((text, None))
            else:
                self.convert(block.deleted)
                block.main.append((text, None))

    def value(self, start: int, end: int) -> None:
        """The value of an attribute, a text on its own."""
        if start < end:
            text, places = unescape(self.text[start:end])
            self.convert([(text, (start, places, _IN_VALUE, False, len(text)))])

    def convert(self, items: list) -> None:
        """Convert the texts of ``items`` together, and empty it."""
        if not items:
            return
        ends = []
        size = 0
        for text, _ in items:
            size += len(text)
            ends.append(size)
        whole = "".join(text for text, _ in items)
        piece = 0
        for start, end, new in self.conversion.changes(whole, ends, not self.versions or self.is_first(whole)):
            while ends[piece] <= start:
                piece += 1
            text, node = items[piece]
            if node is not None:
                base = ends[piece] - len(text)
                self.change(node, start - base, end - base, new, whole[start:end])
        items.clear()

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
        if strips:
            # Word drops a space at the edge of this text; see the module.
            if start == 0 and new[:1] == " " and old[0] != " ":
                new = "\N{NO-BREAK SPACE}" + new[1:]
            if end == size and new[-1:] == " " and old[-1] != " ":
                new = new[:-1] + "\N{NO-BREAK SPACE}"
        if places is not None:
            start, end = places[start], places[end]
        self.changes.append((at + start, at + end, new if form == _AS_IS else escape(new, form == _IN_VALUE)))

    def tag(self, start: int, end: int) -> None:
        """The language tag ``text[start:end]``: the script of an Uzbek one."""
        match = _LANGUAGE_RE.fullmatch(self.text, start, end)
        if match is not None and match.group(1) != self.conversion.script:
            self.tags.append((match.start(1), match.end(1), self.conversion.script))

    def attribute(self, wanted: str, start: int, end: int):
        """The value of the attribute ``wanted``, a name with the known
        prefix, of the start tag ``text[start:end]``, or ``None``."""
        for name, a, b in attributes(self.text, start, end):
            if self.names.name(name, True) == wanted:
                return unescape(self.text[a:b])[0]
        return None

    def result(self) -> str:
        """The part with its changes."""
        out = []
        at = 0
        for start, end, new in sorted(self.changes + self.tags):
            out += (self.text[at:start], new)
            at = end
        out.append(self.text[at:])
        return "".join(out)


# --- what an element does ------------------------------------------------------------------
#
# opener(part, name, start, end), for the start tag text[start:end] of the
# element name; it returns what is called with the part when the element ends,
# or None.

_LANGUAGE_RE = re.compile("uz-(Cyrl|Latn)(?:-UZ)?")


def _paragraph(part, name, start, end):
    """A paragraph whose text is in elements of its own (w:t, a:t)."""
    part.blocks.append(_Block(part.mode))
    part.mode = None
    return _end_block


def _text_block(part, name, start, end):
    """An element whose own text is converted on its own."""
    part.blocks.append(_Block(part.mode))
    part.mode, part.strips = _TEXT, False
    return _end_block


def _end_block(part):
    block = part.blocks.pop()
    part.mode = block.mode
    part.convert(block.deleted)
    part.convert(block.main)


def _run_text(part, name, start, end):
    if not part.blocks:
        return None
    if part.hidden:
        part.gap(" ")
        return None
    part.mode = _DELETED if name == "w:delText" or part.blocks[-1].removed else _TEXT
    part.strips = name != "a:t" and part.text.find("preserve", start, end) < 0
    return _end_text


def _end_text(part):
    part.mode = None


def _gap(text: str):
    def opener(part, name, start, end):
        part.gap(text)

    return opener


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
    "w:br": _gap("\n"),
    "w:cr": _gap("\n"),
    "a:br": _gap("\n"),
    "w:noBreakHyphen": _gap("-"),
    "w:sym": _OBJECT,
    "w:drawing": _OBJECT,
    "w:pict": _OBJECT,
    "w:object": _OBJECT,
    "m:oMath": _OBJECT,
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


def _odf_frame(part, name, start, end):
    """draw:frame: an object, and in the masters of a presentation, where it
    is a placeholder, a prompt ("Click to edit"), as p:ph in PPTX (0.12.0)."""
    ending = _odf_object(part, name, start, end)
    if not part.prompts or part.attribute("presentation:placeholder", start, end) != "true":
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
    "svg:title": _text_block,
    "svg:desc": _text_block,
    "table:title": _text_block,
    "table:desc": _text_block,
    "text:tab": _odf_gap("\t"),
    "text:line-break": _odf_gap("\n"),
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


_MANIFEST = {"manifest:file-entry": _file_entry, "manifest:encryption-data": _encryption}

# --- the document -------------------------------------------------------------------------


def _decoded(data: bytes):
    """The text of a part, or ``None`` if it is not UTF-8. A byte order mark
    stays, as its first character."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    start = 1 if text[:1] == "\N{ZERO WIDTH NO-BREAK SPACE}" else 0
    if text.startswith("<?xml", start):
        end = text.find("?>", start)
        at = text.find("encoding", start, end) if end >= 0 else -1  # with no end it is damaged
        value = text[at + 8:end].lstrip(" \t\r\n=") if at >= 0 else ""
        if value and value[1:].partition(value[0])[0].lower() not in ("utf-8", "us-ascii"):
            return None
    elif "\0" in text[start:start + 4]:
        return None  # UTF-16 or UTF-32 with no byte order mark
    return text


def _read(part: _Part, name: str) -> _Part:
    try:
        part.read()
    except MarkupError as error:
        raise DocumentError("damaged", f"{name}: {error}") from None
    return part


def _found(entry, openers: dict) -> dict:
    """What the openers find in a part that says what the others are."""
    text = _decoded(unpack(entry))
    if text is None:
        raise DocumentError("damaged", f"{entry.name}: not UTF-8")
    return _read(_Part(text, openers), entry.name).found


class _Kind:
    """The format of an archive, the parts to read (name -> whether it has
    prompts) and the types of its parts by name."""

    def __init__(self, entries: list):
        names = {entry.name: entry for entry in entries}
        self.types: dict = {}
        if "mimetype" in names:
            self.format = _ODF_TYPES.get(_name_of_type(unpack(names["mimetype"])))
            if self.format is None:
                raise DocumentError("unsupported-format", "not a DOCX, PPTX, ODT or ODP file")
            if "META-INF/manifest.xml" in names:
                self.types = _found(names["META-INF/manifest.xml"], _MANIFEST)
            if "content.xml" not in names:
                raise DocumentError("damaged", "no content.xml")
            self.parts = {
                name: self.format == "odp" and name == "styles.xml" for name in _ODF_PARTS if name in names
            }
            return
        if "[Content_Types].xml" not in names:
            raise DocumentError("unsupported-format", "not a DOCX, PPTX, ODT or ODP file")
        found = _found(names["[Content_Types].xml"], _CONTENT_TYPES)
        for name in names:
            low = name.lower()
            self.types[name] = found.get(("ct:Override", "/" + low)) or found.get(
                ("ct:Default", low.rpartition(".")[2]), ""
            )
        formats = [_MAIN_TYPES[kind] for kind in self.types.values() if kind in _MAIN_TYPES]
        if not formats:
            if any(kind in _MAIN_TYPES for kind in found.values()):
                raise DocumentError("damaged", "no main part")
            raise DocumentError("unsupported-format", "not a DOCX, PPTX, ODT or ODP file")
        self.format = formats[0]
        self.parts = {
            name: kind in _PROMPT_TYPES
            for name, kind in self.types.items()
            if kind in _MAIN_TYPES or kind in _TEXT_TYPES or kind in _PROMPT_TYPES
        }

    def warning(self, name: str):
        """The code of :data:`WARNINGS` that the name of a part gives, or ``None``."""
        low = name.lower()
        if low.endswith((".rels", "/")):
            return None
        if self.format in ("odt", "odp"):
            if low.startswith(("basic/", "scripts/")):
                return None if low.endswith(("/script-lb.xml", "/script-lc.xml")) else "macro"
            if low in ("meta-inf/documentsignatures.xml", "meta-inf/macrosignatures.xml"):
                return "signature"
            if self.types.get(name) == "application/vnd.sun.star.oleobject":
                return "embedded-file"
            if name.endswith("/content.xml"):
                formula = "application/vnd.oasis.opendocument.formula"
                return None if self.types.get(name[:-len("content.xml")]) == formula else "embedded-file"
            return None
        if low.endswith("vbaproject.bin"):
            return "macro"
        if low.startswith("_xmlsignatures/") and low.endswith(".xml"):
            return "signature"
        return "embedded-file" if "/embeddings/" in low else None


def _name_of_type(data: bytes) -> str:
    return data.decode("latin-1").strip(" \t\r\n")


class DocumentResult:
    """What :func:`convert_document` gives: ``data``, the bytes of the
    converted document, and ``report``, a dict."""

    __slots__ = ("data", "report")

    def __init__(self, data: bytes, report: dict):
        self.data = data
        self.report = report

    def __repr__(self) -> str:
        return f"DocumentResult(data=<{len(self.data)} bytes>, report={self.report!r})"


def _document(data) -> bytes:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError(f"data must be bytes, not {type(data).__name__}")
    return bytes(data)


def _limit(max_unpacked) -> int:
    if isinstance(max_unpacked, bool) or not isinstance(max_unpacked, int):
        raise TypeError(f"max_unpacked must be an int, not {max_unpacked!r}")
    if max_unpacked < 1:
        raise ValueError(f"max_unpacked must be 1 or more, not {max_unpacked!r}")
    return max_unpacked


def document_format(data):
    """``"docx"``, ``"pptx"``, ``"odt"`` or ``"odp"``, or ``None`` for bytes
    that :func:`convert_document` does not read as one of them: another file,
    a broken one, one with a password. The parts with the text are not read,
    so a document with a format here may still be ``damaged`` there.

    A document with macros (``.docm``, ``.pptm``), a template and a slide show
    have the format of the document they are."""
    try:
        return _Kind(read_archive(_document(data), MAX_UNPACKED)).format
    except DocumentError:
        return None


def convert_document(
    data: bytes,
    source: str = "auto",
    target: str = LATIN_2026,
    *,
    protect=True,
    lexicon=True,
    fold=False,
    skip_russian=False,
    skip_english=True,
    dates=True,
    max_unpacked: int = MAX_UNPACKED,
) -> DocumentResult:
    """Convert ``data``, the bytes of a DOCX, PPTX, ODT or ODP document.

    The arguments but the last are those of :func:`~akademtranslit.convert`,
    and hold for each paragraph on its own: ``source="auto"`` reads each word
    as its paragraph shows. One default differs: ``skip_english`` is ``True``,
    since the abstract, the references and the names of a document are often
    in English. ``max_unpacked`` is the most bytes the document may have
    unpacked.

    **Converted:** paragraphs, in the text, tables, text boxes, headers and
    footers, footnotes, endnotes and comments, in slides and their notes, in
    diagrams and charts; what is marked as deleted, on its own; the title,
    the subject, the description and the keywords of the document; the
    alternative text of pictures, the title and the description of tables.
    The script of a language tag of Uzbek (``uz-Cyrl-UZ``, ``uz-Latn-UZ``)
    becomes the target's, when any text changed.

    **Not converted:** the instructions of fields, with the addresses of
    links; the results of the fields of a date, a page number, an author or a
    file name; formulas; the names of authors, styles, bookmarks and files;
    ``customXml``; the files in the document; the prompts of placeholders in
    the layouts and masters of a presentation; the text of list numbers and
    of WordArt.

    A text box of Word is in the file twice, for the programs that know it and
    for the others: both are converted, and counted once (0.12.0).

    Returns a :class:`DocumentResult`. ``data`` is the document converted,
    or the bytes that were given when no text changed. ``report`` has:

    ``format``
        one of :data:`FORMATS`;
    ``parts``
        the names of the parts that changed, in the order of the file;
    ``paragraphs``
        how many texts with a word in them were converted, each on its own: a
        paragraph, a title, the alternative text of a picture;
    ``words``, ``changed``
        the words in them (a protected span is one), and those that changed;
    ``ambiguous``
        each word that :func:`~akademtranslit.convert_detailed` calls
        ambiguous -> how many times;
    ``warnings``
        ``{"code": ..., "part": ...}`` for each, the codes of :data:`WARNINGS`.

    :raises DocumentError: the document cannot be converted; ``code`` says why.
    :raises ValueError: an argument is wrong, as for ``convert``.
    :raises TypeError: ``data`` is not bytes, or an argument has a wrong type.
    """
    conversion = _Conversion(
        _arguments(source, target, protect, lexicon, fold, skip_russian, skip_english, dates)
    )
    limit = _limit(max_unpacked)
    data = _document(data)
    entries = read_archive(data, limit)
    kind = _Kind(entries)
    openers, inside = (_ODF, _in_paragraph) if kind.format in ("odt", "odp") else (_OOXML, None)

    warnings = []
    parts = []
    for entry in entries:
        name = entry.name
        code = kind.warning(name)
        if code is not None:
            warnings.append({"code": code, "part": name})
        if name not in kind.parts:
            unpack(entry, keep=False)  # its checksum
            continue
        text = _decoded(unpack(entry))
        if text is None:
            warnings.append({"code": "not-utf-8", "part": name})
            continue
        part = _read(_Part(text, openers, inside, conversion, kind.parts[name]), name)
        if part.bound:
            warnings.append({"code": "data-binding", "part": name})
        parts.append((name, part))

    changed = {}
    if any(part.changes for _, part in parts):
        for name, part in parts:
            if part.changes or part.tags:
                changed[name] = part.result().encode("utf-8")
    report = {
        "format": kind.format,
        "parts": list(changed),
        "paragraphs": conversion.paragraphs,
        "words": conversion.words,
        "changed": conversion.changed,
        "ambiguous": conversion.ambiguous,
        "warnings": warnings,
    }
    return DocumentResult(write_archive(entries, changed) if changed else data, report)

"""DOCX, PPTX, ODT and ODP documents (0.11.0), XLSX and ODS workbooks, EPUB books,
HTML pages, subtitles (SRT, WebVTT) and files of translations (PO, JSON; 0.12.0)
converted.

    >>> from akademtranslit.documents import convert_document
    >>> result = convert_document(data, target="latin_2026")    # doctest: +SKIP
    >>> result.report["changed"], result.report["warnings"]     # doctest: +SKIP
    (1204, [{'code': 'embedded-file', 'part': 'word/embeddings/oleObject1.bin'}])

:func:`document_texts` gives the paragraphs of a document, and
:func:`replace_in_document` writes one word for another in it, both as
:func:`convert_document` reads it (0.14.0).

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

**In a workbook a text is looked up**, by a formula, a filter, a list: each is
converted once, and gives the same everywhere. See :mod:`akademtranslit.spreadsheets`.

**A page of HTML, or of an EPUB,** is read as a browser reads it. See
:mod:`akademtranslit.pages`. Subtitles, PO and JSON:
:mod:`akademtranslit.texts`.

Which elements hold text is told by their namespace, not by their prefix, and
which parts by their content type, not by their file name. Of the formats,
the tables are the documentation: ``_OOXML`` and ``_ODF`` in ``parts.py``,
``_XLSX`` and ``_ODS`` in ``spreadsheets.py`` for the elements, ``_TEXT_TYPES``
and ``_SHEET_TYPES`` below for the parts.

Not imported by the package: ``import akademtranslit`` does not load it.
"""

from __future__ import annotations

from . import _arguments
from .archive import MAX_ENTRIES, DocumentError, read_archive, unpack, write_archive
from .markup import MarkupError
from .parts import _CONTENT_TYPES, _MANIFEST, _ODF, _OOXML, _RELATIONS, _Conversion, _in_paragraph, _Part, _Rewriting
from .tables import LATIN_2026

__all__ = [
    "DocumentError",
    "DocumentResult",
    "FORMATS",
    "MAX_ENTRIES",
    "MAX_UNPACKED",
    "TEXT_FORMATS",
    "WARNINGS",
    "convert_document",
    "document_format",
    "document_texts",
    "replace_in_document",
]

#: The formats, as :func:`document_format` and ``report["format"]`` name them.
FORMATS = ("docx", "pptx", "odt", "odp", "xlsx", "ods", "epub", "html", "srt", "vtt", "po", "json")

#: Those of them that are text files: read as one only when ``format`` says so,
#: since what is in a text file does not say what it is.
TEXT_FORMATS = ("html", "srt", "vtt", "po", "json")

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
#:     a file in the document (a chart of ODT or ODP, a workbook that is not a
#:     chart's or cannot be converted): not converted;
#: ``not-utf-8``
#:     a part in another encoding: left as it is;
#: ``data-binding``
#:     a content control bound to ``customXml``, which is not converted: Word
#:     may write the old text over the new;
#: ``formula-text``
#:     a formula, a filter or a rule of a format looks for a text that is not,
#:     whole, the text of a cell (``"Тош*"``), or ``INDIRECT`` for a name: it
#:     stays, and may no longer find what it did; or a word is in the format of
#:     ``TEXT`` (0.18.0), which stays too;
#: ``sheet-name``
#:     the name of a sheet, which conversion would change: it stays;
#: ``kept-text``
#:     a text of a workbook that stays everywhere in it: with the new one, two
#:     columns of a table or two items of a pivot table would have one name, or
#:     it would be longer than Excel takes.
#:
#: The last three have ``"sheet"`` too, the name of the sheet, where it is
#: known, and the first and the last ``"texts"``, at most ten of the texts.
WARNINGS = (
    "macro", "signature", "embedded-file", "not-utf-8", "data-binding", "formula-text", "sheet-name", "kept-text",
)

# --- content types ----------------------------------------------------------------------

_WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml."
_SLIDES = "application/vnd.openxmlformats-officedocument.presentationml."
_DRAWING = "application/vnd.openxmlformats-officedocument.drawingml."
_SHEETS = "application/vnd.openxmlformats-officedocument.spreadsheetml."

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
    _SHEETS + "sheet.main+xml": "xlsx",
    _SHEETS + "template.main+xml": "xlsx",
    "application/vnd.ms-excel.sheet.macroenabled.main+xml": "xlsx",
    "application/vnd.ms-excel.template.macroenabled.main+xml": "xlsx",
    "application/vnd.ms-excel.addin.macroenabled.main+xml": "xlsx",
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

# The same, for a workbook, besides its charts.
_SHEET_TYPES = frozenset(
    [_SHEETS + kind for kind in (
        "worksheet+xml", "chartsheet+xml", "dialogsheet+xml", "sharedstrings+xml", "comments+xml", "table+xml",
        "styles+xml", "pivottable+xml", "pivotcachedefinition+xml", "pivotcacherecords+xml",
    )]
    + ["application/vnd.ms-excel." + kind for kind in (
        "threadedcomments+xml", "slicercache+xml", "slicer+xml", "timelinecache+xml", "timeline+xml",
    )]
)
_SHAPES = "application/vnd.openxmlformats-officedocument.drawing+xml"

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
    "application/vnd.oasis.opendocument.spreadsheet": "ods",
    "application/vnd.oasis.opendocument.spreadsheet-template": "ods",
}
_ODF_PARTS = ("content.xml", "styles.xml", "meta.xml")

_EPUB_TYPE = "application/epub+zip"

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


def _written(part: _Part, name: str) -> bytes:
    """The bytes of a part with its changes. XML is read once more before it
    is written, the attributes of every tag too: a fault of this module is an
    error, never a broken file."""
    text = part.result()
    if type(part) is _Part:  # not a page, which may be no XML from the start
        again = _Part(text, {})
        again.declared = part.declared
        again.strict = True
        _read(again, name)
    return text.encode("utf-8")


def _found(entry, openers: dict, declared: bool = False) -> dict:
    """What the openers find in a part that says what the others are."""
    text = _decoded(unpack(entry))
    if text is None:
        raise DocumentError("damaged", f"{entry.name}: not UTF-8")
    part = _Part(text, openers)
    part.declared = declared
    return _read(part, entry.name).found


class _Kind:
    """The format of an archive, the parts to read (name -> whether it has
    prompts) and the types of its parts by name."""

    def __init__(self, entries: list):
        names = {entry.name: entry for entry in entries}
        self.types: dict = {}
        if "mimetype" in names:
            kind = _name_of_type(unpack(names["mimetype"]))
            if kind == _EPUB_TYPE:
                self.read_book(names)
                return
            self.format = _ODF_TYPES.get(kind)
            if self.format is None:
                raise DocumentError("unsupported-format", "not a DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB file")
            if "META-INF/manifest.xml" in names:
                self.types = _found(names["META-INF/manifest.xml"], _MANIFEST)
            if "content.xml" not in names:
                raise DocumentError("damaged", "no content.xml")
            self.main = "content.xml"
            self.parts = {
                name: self.format == "odp" and name == "styles.xml" for name in _ODF_PARTS if name in names
            }
            if self.format == "ods":
                chart = "application/vnd.oasis.opendocument.chart"
                self.parts.update(
                    (name, False) for name in names
                    if name.endswith("/content.xml") and self.types.get(name[:-len("content.xml")]) == chart
                )
            return
        if "[Content_Types].xml" not in names:
            raise DocumentError("unsupported-format", "not a DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB file")
        found = _found(names["[Content_Types].xml"], _CONTENT_TYPES)
        for name in names:
            low = name.lower()
            self.types[name] = found.get(("ct:Override", "/" + low)) or found.get(
                ("ct:Default", low.rpartition(".")[2]), ""
            )
        mains = [name for name, kind in self.types.items() if kind in _MAIN_TYPES]
        if not mains:
            if any(kind in _MAIN_TYPES for kind in found.values()):
                raise DocumentError("damaged", "no main part")
            raise DocumentError("unsupported-format", "not a DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB file")
        self.main = mains[0]
        self.format = _MAIN_TYPES[self.types[self.main]]
        self.parts = {
            name: kind in _PROMPT_TYPES
            for name, kind in self.types.items()
            if kind in _MAIN_TYPES or kind in _TEXT_TYPES or kind in _PROMPT_TYPES
            or (self.format == "xlsx" and (kind in _SHEET_TYPES or kind == _SHAPES))
        }

    def read_book(self, names: dict) -> None:
        """An EPUB: the container names the package documents, and they the
        pages and the contents."""
        from .pages import CONTAINER, ENCRYPTION, NCX_TYPE, PACKAGE, PAGE_TYPES, unquoted

        self.format = "epub"
        if "META-INF/encryption.xml" in names:
            _found(names["META-INF/encryption.xml"], ENCRYPTION, True)
        if "META-INF/container.xml" not in names:
            raise DocumentError("damaged", "no META-INF/container.xml")
        books = _found(names["META-INF/container.xml"], CONTAINER, True)
        if not any(name in names for name in books):
            raise DocumentError("damaged", "no package document")
        self.parts = {}
        for book, kind in books.items():
            if book in names:
                self.types[book] = kind
                self.parts[book] = False
                for path, kind in _found(names[book], PACKAGE, True).items():
                    name = _resolved(book, unquoted(path))
                    if name in names and (kind in PAGE_TYPES or kind == NCX_TYPE):
                        self.types[name] = kind
                        self.parts[name] = False
        self.main = next(iter(self.parts))

    def is_sheet(self, name: str) -> bool:
        """True if the part has the escapes of SpreadsheetML in its texts."""
        return self.types.get(name) in _SHEET_TYPES or name == self.main

    def workbooks(self, names: dict) -> set:
        """The names of the workbooks of the charts of a DOCX or PPTX."""
        charts = (_DRAWING + "chart+xml", "application/vnd.ms-office.chartex+xml")
        return {
            target
            for name, kind in self.types.items() if kind in charts and self.format in ("docx", "pptx")
            for target in _relations(names, name).values() if target.lower().endswith((".xlsx", ".xlsm"))
        }

    def warning(self, name: str):
        """The code of :data:`WARNINGS` that the name of a part gives, or ``None``."""
        low = name.lower()
        if low.endswith((".rels", "/")):
            return None
        if self.format == "epub":
            return "signature" if low == "meta-inf/signatures.xml" else None
        if self.format in ("odt", "odp", "ods"):
            if low.startswith(("basic/", "scripts/")):
                return None if low.endswith(("/script-lb.xml", "/script-lc.xml")) else "macro"
            if low in ("meta-inf/documentsignatures.xml", "meta-inf/macrosignatures.xml"):
                return "signature"
            if self.types.get(name) == "application/vnd.sun.star.oleobject":
                return "embedded-file"
            if name.endswith("/content.xml") and name not in self.parts:
                formula = "application/vnd.oasis.opendocument.formula"
                return None if self.types.get(name[:-len("content.xml")]) == formula else "embedded-file"
            return None
        if low.endswith("vbaproject.bin") or self.types.get(name) == "application/vnd.ms-excel.macrosheet+xml":
            return "macro"
        if low.startswith("_xmlsignatures/") and low.endswith(".xml"):
            return "signature"
        return "embedded-file" if "/embeddings/" in low else None


def _relations(names: dict, name: str) -> dict:
    """The parts that the part ``name`` has relations to, id -> name;
    ``names`` has the entries. None if the list of them cannot be read."""
    folder, slash, file = name.rpartition("/")
    entry = names.get(f"{folder}{slash}_rels/{file}.rels")
    if entry is None:
        return {}
    try:
        found = _found(entry, _RELATIONS)
    except DocumentError:
        return {}
    return {key: _resolved(name, target) for key, target in found.items()}


def _resolved(name: str, target: str) -> str:
    """The name of the part that the part ``name`` calls ``target``."""
    path = [] if target.startswith("/") else name.split("/")[:-1]
    for step in target.split("/"):
        if step == "..":
            del path[-1:]
        elif step not in ("", "."):
            path.append(step)
    return "/".join(path)


def _name_of_type(data: bytes) -> str:
    return data.decode("latin-1").strip(" \t\r\n")


class DocumentResult:
    """What :func:`convert_document` and :func:`replace_in_document` give:
    ``data``, the bytes of the new document, and ``report``, a dict."""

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
    """``"docx"``, ``"pptx"``, ``"odt"``, ``"odp"``, ``"xlsx"``, ``"ods"`` or
    ``"epub"``, or ``None`` for bytes that :func:`convert_document` does not read
    as one of them: another file, a broken one, one with a password, and a text
    file, which is never guessed. The parts with the text are not read,
    so a document with a format here may still be ``damaged`` there.

    A document with macros (``.docm``, ``.pptm``, ``.xlsm``), a template and a slide show
    have the format of the document they are."""
    try:
        return _Kind(read_archive(_document(data), MAX_UNPACKED)).format
    except DocumentError:
        return None


def _converted(entries: list, limit: int, conversion: _Rewriting, inner: bool = False) -> tuple:
    """``(kind, changed, warnings)``: what :func:`convert_document` writes for
    each part that changes, in the order of the file. ``inner``: the file is
    the workbook of a chart, whose texts are counted in the chart."""
    kind = _Kind(entries)
    if inner and kind.format != "xlsx":
        raise DocumentError("unsupported-format", "not a workbook")
    names = {entry.name: entry for entry in entries}
    book = None
    openers, inside, unescape = (_ODF, _in_paragraph, None) if kind.format in ("odt", "odp") else (_OOXML, None, None)
    if kind.format in ("xlsx", "ods"):
        from .spreadsheets import _Sheet, _Workbook, recalculate, workbook_tables

        book = _Workbook(conversion, kind.main, not inner)
        openers, inside, unescape = workbook_tables(kind.format)
    elif kind.format == "epub":
        from .pages import EPUB as openers
        from .pages import PAGE_TYPES, _Page

    def read(name: str, text: str) -> _Part:
        if kind.format == "epub" and kind.types[name] in PAGE_TYPES:
            page = _Page(text, conversion, True)
            page.read()
            return page
        part = _Part(text, openers, inside, conversion if book is None else book, kind.parts[name])
        part.declared = kind.format == "epub"
        if book is not None:
            part.sheet = _Sheet(book, name)
            if kind.is_sheet(name):
                part.unescape = unescape
        return _read(part, name)

    warnings = []
    parts = {}
    files = {}
    workbooks = () if inner else kind.workbooks(names)
    room = limit - sum(entry.size for entry in entries)
    for entry in entries:
        name = entry.name
        if name in workbooks:
            try:
                size, files[name], found = _workbook_of(unpack(entry), room, conversion)
            except DocumentError:
                pass  # its checksum too: it is unpacked again below
            else:
                room -= size
                warnings += [{**warning, "part": f"{name}/{warning['part']}"} for warning in found]
                continue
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
        parts[name] = read(name, text)
        if parts[name].bound:
            warnings.append({"code": "data-binding", "part": name})

    if book is not None:
        if book.clash():
            book.begin()
            for name, part in parts.items():
                parts[name] = read(name, part.text)
        book.settle()
        if kind.format == "xlsx" and book.formulas and kind.main in parts:
            recalculate(parts[kind.main])
        warnings += book.warnings(_sheets(kind, book, names) if book.notes or book.stays else {})
    if conversion.collects and not inner:
        texts = [text for part in parts.values() for text in _in_order(part)]
        # A text of a workbook is one, however many cells have it.
        conversion.texts = texts if book is None else list(dict.fromkeys(texts))
    changed = {}
    if any(part.changes for part in parts.values()) or any(files.values()):
        for name in names:
            if name in parts and (parts[name].changes or parts[name].tags):
                changed[name] = _written(parts[name], name)
            elif files.get(name):
                changed[name] = files[name]
    return kind, changed, warnings


def _in_order(part: _Part) -> list:
    """The texts of a part, in the order in which they begin: a paragraph
    ends after the text box that is in it."""
    return [text for _, text in sorted(part.texts, key=lambda found: found[0])]


def _converted_text(format: str, data: bytes, limit: int, conversion: _Rewriting) -> bytes:
    """The bytes of a text file converted: those given when no text changes."""
    if len(data) > limit:
        raise DocumentError("too-large", f"{len(data)} bytes; at most {limit}")
    text = _decoded(data)
    if text is None:
        raise DocumentError("not-utf-8", "the file is not UTF-8")
    if format == "html":
        from .pages import html_page

        part = html_page(text, conversion)
    else:
        from .texts import text_file

        part = text_file(format, text, conversion)
    if conversion.collects:
        conversion.texts = _in_order(part)
    return part.result().encode("utf-8") if part.changes else data


def _run(data, conversion: _Rewriting, max_unpacked, format) -> tuple:
    """``(result, format, names of the parts that changed, warnings)``: what
    every function that reads a document does."""
    limit = _limit(max_unpacked)
    if format is not None and format not in FORMATS:
        raise ValueError(f"unknown format: {format!r}; the formats are {', '.join(FORMATS)}")
    data = _document(data)
    if format in TEXT_FORMATS:
        return _converted_text(format, data, limit, conversion), format, [], []
    entries = read_archive(data, limit)
    kind, changed, warnings = _converted(entries, limit, conversion)
    if format not in (None, kind.format):
        raise DocumentError("unsupported-format", f"the file is {kind.format}, not {format}")
    return write_archive(entries, changed) if changed else data, kind.format, list(changed), warnings


def _workbook_of(data: bytes, room: int, conversion: _Rewriting) -> tuple:
    """``(its size unpacked, the new bytes or b"", warnings)`` of the workbook of a chart."""
    entries = read_archive(data, room)
    _, changed, warnings = _converted(entries, room, conversion, True)
    return sum(entry.size for entry in entries), write_archive(entries, changed) if changed else b"", warnings


def _sheets(kind: _Kind, book, names: dict) -> dict:
    """The name of the sheet for its part, and for a part that it has: a
    table, a comment, a drawing."""
    if kind.format == "ods":
        return {}
    parts = _relations(names, kind.main)
    out = {}
    for title, key in book.sheets:
        part = parts.get(key)
        if part is not None:
            out[part] = title
            for other in _relations(names, part).values():
                out.setdefault(other, title)
    return out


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
    mend=False,
    max_unpacked: int = MAX_UNPACKED,
    format=None,
) -> DocumentResult:
    """Convert ``data``, the bytes of a DOCX, PPTX, XLSX, ODT, ODP, ODS or EPUB
    document, or of a text file: HTML, SRT, WebVTT, PO or JSON.

    The arguments but the last three are those of :func:`~akademtranslit.convert`,
    and hold for each paragraph on its own: ``source="auto"`` reads each word
    as its paragraph shows. One default differs: ``skip_english`` is ``True``,
    since the abstract, the references and the names of a document are often
    in English; since 0.18.0 it keeps single English words too.
    ``max_unpacked`` is the most bytes the document may have unpacked.
    ``format`` (0.12.0), one of :data:`FORMATS`, is needed for a text
    file only (:data:`TEXT_FORMATS`), which is never guessed: without it an HTML
    page is ``not-a-document``. A document that is not of the ``format`` given is
    an ``unsupported-format``.

    **Converted:** paragraphs, in the text, tables, text boxes, headers and
    footers, footnotes, endnotes and comments, in slides and their notes, in
    diagrams and charts; what is marked as deleted, on its own; the title,
    the subject, the description and the keywords of the document; the
    alternative text of pictures, the title and the description of tables;
    the words of the formulas of Word and PowerPoint (0.18.0, see below).
    The script of a language tag of Uzbek (``uz-Cyrl-UZ``, ``uz-Latn-UZ``)
    becomes the target's, when any text changed.

    **Not converted:** the instructions of fields, with the addresses of
    links; the results of the fields of a date, a page number, an author or a
    file name; the formulas of ODF and HTML; the names of authors, styles, bookmarks and files;
    ``customXml``; the files in the document; the prompts of placeholders in
    the layouts and masters of a presentation; the text of list numbers and
    of WordArt.

    A text box of Word is in the file twice, for the programs that know it and
    for the others: both are converted, and counted once (0.12.0).

    **In a formula of Word or PowerPoint** (``m:oMath``; 0.18.0) a word of three
    letters or more is converted, or four in an index or an exponent:
    ``v = йўл / вақт`` is ``v = yöl / vaqt``. Two small Cyrillic letters are
    enough, in an index too, when one of them looks like no Latin letter:
    ``ва``, ``см``, ``vўрт``. ``va`` is a word only with a space on both sides,
    since ``F=va`` is a product. What else a formula has stays: a shorter text,
    which is a variable or a unit (``х``, ``ас``, ``sm``); the names of functions
    (``sin``, ``lim``, ``max``, ``tg``), with an argument (``sinx``) or without;
    Latin letters that make no word (``mgh``, ``UIt``, ``abh``) and the points of
    a figure (``∠AOB``, ``АВС``). Only letters change, never the structure; a
    formula is not mended.

    **In an XLSX or ODS** (0.12.0) each text of a cell is converted on its own,
    and one text gives one result in the whole workbook. With the cells change
    comments, the texts of shapes and charts, headers and footers, messages,
    the names of the columns of tables and the fields and items of pivot tables;
    and what looks for a text of a cell, if it is one, whole: a text in a
    formula, ``Table[Column]``, the values of filters, lists and rules of
    formats. A text that a formula gives is converted too (0.18.0), and is
    looked for as that of a cell: ``IF(A1>5,"Кўп","Кам")``, also in ``IFS``,
    ``SWITCH``, ``CHOOSE``, ``IFERROR``, ``IFNA``, ``HYPERLINK``, or put together:
    ``"Жами: "&A1``. In the format of a number the text in quotes is:
    ``0" сўм"``. The names of sheets, ranges and functions, links to other files,
    numbers and dates stay. When the workbook has formulas,
    Excel is asked to calculate them again (``fullCalcOnLoad``). The workbook
    of a chart in a DOCX or PPTX is converted with it.

    **In an HTML page** (0.12.0), which has to be UTF-8, the text and the values
    of ``title``, ``alt``, ``aria-label``, ``placeholder`` and of the ``meta``
    description are converted, and not ``script``, ``style``, ``code``, ``pre``,
    ``kbd`` or any other value. A ``<`` of the text that a Latin letter comes
    after now is written ``&lt;``, so that ``а<б`` begins no tag (0.18.0). **In an
    EPUB** (0.12.0) the pages, the contents, the title and the description of the
    book, and its language, a tag of Uzbek.

    **In subtitles** (``srt``, ``vtt``; 0.12.0) the text of each cue is converted
    whole, its lines as one sentence. **In a PO file** (0.12.0) every ``msgstr``,
    and ``Language`` in the header. **In JSON** (0.12.0) every string that is a
    value, and no key. The rest of the file stays byte for byte.

    **With** ``mend=True`` (0.18.0), for a document whose text was copied from a
    PDF, each of these texts is mended first, as :func:`~akademtranslit.mend`
    mends it with no other argument, and then converted: a mark apart from its
    letter (``O ‘zbekiston``), a glyph for two letters, a character that does
    not show, and a word divided at the end of a line. The hyphen of such a
    word goes together with the line break after it (``w:br``, ``<br>``, two
    paragraphs in a cell of ODS); every other line of the paragraph stays, and
    so does the end of a page or a column. Each letter and mark keeps the format
    that it had, over how many runs the word may be. What ``protect`` names as
    a term is not mended. A word divided between two paragraphs is not put
    together.

    Returns a :class:`DocumentResult`. ``data`` is the document converted,
    or the bytes that were given when no text changed. ``report`` has:

    ``format``
        one of :data:`FORMATS`;
    ``parts``
        the names of the parts that changed, in the order of the file; none for
        a text file;
    ``paragraphs``
        how many texts with a word in them were converted, each on its own: a
        paragraph, a title, the alternative text of a picture; in a workbook,
        each text once, however many cells have it;
    ``words``, ``changed``
        the words in them (a protected span is one), and those that changed;
        the words of formulas, those that the formulas of a workbook give, and
        those in formats of numbers are among both (0.18.0), though none of
        them is a paragraph;
    ``mended``
        with ``mend=True`` only: how many places were mended, as many as
        :func:`~akademtranslit.mend_detailed` has records. Then ``words`` are
        those of the text that is mended, and ``changed`` those of them that
        conversion changed;
    ``ambiguous``
        each word that :func:`~akademtranslit.convert_detailed` calls
        ambiguous -> how many times;
    ``warnings``
        ``{"code": ..., "part": ...}`` for each, the codes of :data:`WARNINGS`,
        and in a workbook ``"sheet"`` and ``"texts"``, as it says.

    :raises DocumentError: the document cannot be converted; ``code`` says why.
    :raises ValueError: an argument is wrong, as for ``convert``.
    :raises TypeError: ``data`` is not bytes, or an argument has a wrong type.
    """
    arguments = _arguments(source, target, protect, lexicon, fold, skip_russian, skip_english, dates)
    if mend is not True and mend is not False:
        raise TypeError(f"mend must be True or False, not {mend!r}")
    conversion = _Conversion(arguments, mend)
    result, format, parts, warnings = _run(data, conversion, max_unpacked, format)
    report = {
        "format": format,
        "parts": parts,
        "paragraphs": conversion.paragraphs,
        "words": conversion.words,
        "changed": conversion.changed,
        **({"mended": conversion.mended} if mend else {}),
        "ambiguous": conversion.ambiguous,
        "warnings": warnings,
    }
    return DocumentResult(result, report)


def document_texts(data: bytes, *, format=None, max_unpacked: int = MAX_UNPACKED) -> list:
    """The paragraphs of a document, as :func:`convert_document` reads them, for
    a check of its spelling or a search (0.14.0).

    ``data``, ``format`` and ``max_unpacked`` are those of
    :func:`convert_document`, and so are the errors. Returns a list of ``str``:
    each text with a word in it, which is what ``report["paragraphs"]``
    counts. A paragraph is whole, however many runs it is cut into. A tab and a
    line break in it are a tab and a line end, a picture or the mark of a note
    is a space, and a character that is known only by its name is U+FFFC. The
    spaces and line ends of a page of HTML are as the file has them.

    A text is in the list where ``convert_document`` counts it: a text box,
    which Word writes twice, once; a text of a workbook once, however many cells
    have it; the workbook of a chart not at all, since its texts are in the
    chart. The title of the document and the alternative texts of its pictures
    are texts too.

    **Not in the list:** what is marked as deleted, the instructions of fields,
    formulas, and all else that ``convert_document`` does not convert; a part
    that is not UTF-8.

    The parts of the document come in the order of the file, and the texts of a
    part in the order in which they begin.

    >>> document_texts(b"<h1>Bosh sahifa</h1><p>Yangi <b>xaf</b>ta</p>", format="html")
    ['Bosh sahifa', 'Yangi xafta']
    """
    from .words import _Reading

    reading = _Reading()
    _run(data, reading, max_unpacked, format)
    return reading.texts


def replace_in_document(data: bytes, words: dict, *, format=None, max_unpacked: int = MAX_UNPACKED) -> DocumentResult:
    """Write one word for another in a document (0.14.0): the corrections that
    someone has chosen for the words of :func:`document_texts`.

    ``words`` is a ``dict``, word -> what to write for it, in any orthography.
    A word is replaced where it stands whole and in this spelling, capitals
    included: ``xafta`` is not replaced in ``Xafta`` nor in ``xaftalik``, and is
    in ``xafta-xafta``, twice, since each part of a word with a hyphen is a word,
    as for :func:`~akademtranslit.suggest_spelling`. So a key with a space or a
    hyphen in it is never found. Protected spans (a link, an e-mail address: see
    :func:`~akademtranslit.segments`) stay, and so does all that
    :func:`document_texts` does not give. Each word is looked at once:
    ``{"a": "b", "b": "a"}`` changes the two places.

    Two things of a spelling do not count (0.15.0): which character an
    apostrophe is, and whether a letter is one character or two (``Ў``, or ``У``
    and U+0306). ``oʻquvchi`` is found where the file has ``o'quvchi`` or
    ``o‘quvchi``. A key in the very spelling of the file goes first; where two
    other keys would do and are to be written differently, the word stays.

    The rest of the file is byte for byte the same, its language tags too;
    when nothing is replaced, so is the file. A word cut into several runs is
    given back to them as in ``convert_document``. In a workbook what looks
    for a text of a cell changes with it, and a text that has to stay is named
    in a warning, as there; and when it has formulas, Excel is asked to
    calculate them again (``fullCalcOnLoad``), the one other thing that changes.

    Returns a :class:`DocumentResult`. Its ``report`` has ``format``,
    ``parts``, ``paragraphs``, ``words`` and ``warnings`` as that of
    ``convert_document``, and:

    ``changed``
        how many words were replaced;
    ``replaced``
        each of them, as the document has it -> how many times: ``o'quvchi`` and
        ``o‘quvchi`` are two. A word of ``words`` that is here in none of its
        spellings was not found, or had to stay.

    The words are counted once where :func:`document_texts` gives their text
    once: a word in a text box, or in a text that three cells have, is one.

    >>> page = b"<p>Yangi <b>xaf</b>ta, xaftalik reja</p>"
    >>> result = replace_in_document(page, {"xafta": "hafta"}, format="html")
    >>> result.data, result.report["replaced"]
    (b'<p>Yangi <b>haf</b>ta, xaftalik reja</p>', {'xafta': 1})

    :raises DocumentError: as :func:`convert_document`.
    :raises ValueError: a word, or what is to be written for it, is empty; what
        is to be written has a line end or a control character; or as
        ``convert_document``.
    :raises TypeError: ``words`` is not a ``dict`` of ``str``; or as
        ``convert_document``.
    """
    from .words import _Replacement, replacements

    replacement = _Replacement(replacements(words))
    result, format, parts, warnings = _run(data, replacement, max_unpacked, format)
    report = {
        "format": format,
        "parts": parts,
        "paragraphs": replacement.paragraphs,
        "words": replacement.words,
        "changed": replacement.changed,
        "replaced": replacement.replaced,
        "warnings": warnings,
    }
    return DocumentResult(result, report)

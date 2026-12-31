"""HTML pages, and the parts of an EPUB, converted (0.12.0).

:mod:`akademtranslit.documents` loads it for an HTML file (``format="html"``)
and for an EPUB.

**A page is read as a browser reads it, not as XML.** An element that does not
end, a value with no quotes, an old or an unknown element, ``&nbsp`` with no
``;`` are no errors. :class:`_Page` finds the tags and leaves them as they are;
where a browser would find no end (of a tag, a comment, a script), the rest of
the file stays as it is.

**A paragraph is converted whole**, as in a DOCX: the elements in a sentence
(``<b>``, ``<a>``, ``<span>``, any that is not known) do not end a word, and
each word is given back to the texts it came from. An element of ``_BLOCKS``
ends the paragraph; ``<br>``, a picture or a button in it ends a word.

**Converted:** the text, the values of ``title``, ``alt``, ``aria-label`` and
``placeholder``, and of ``content`` in ``<meta name="description">``; the
script of the language tags of Uzbek (``lang``, ``xml:lang``). **Not:**
``script``, ``style``, ``code``, ``pre``, ``kbd``, ``samp``, ``var``, ``math``,
a ``textarea`` whose class says that it is code, comments, and any other value.

In an EPUB, besides its pages: the labels of the contents (``ncx``), the title
and the description of the book, its language.
"""

from __future__ import annotations

import re

from .archive import DocumentError
from .markup import CDATA, TEXT, attributes, escape
from .parts import (
    _AS_IS,
    _BREAK,
    _DELETED,
    _IN_TEXT,
    _IN_VALUE,
    _KEEPS,
    _TEXT,
    _Block,
    _end_text,
    _Part,
    _text_block,
)

# --- references --------------------------------------------------------------------------

_LATIN_1 = (
    "nbsp iexcl cent pound curren yen brvbar sect uml copy ordf laquo not shy reg macr deg plusmn sup2 sup3 acute "
    "micro para middot cedil sup1 ordm raquo frac14 frac12 frac34 iquest Agrave Aacute Acirc Atilde Auml Aring AElig "
    "Ccedil Egrave Eacute Ecirc Euml Igrave Iacute Icirc Iuml ETH Ntilde Ograve Oacute Ocirc Otilde Ouml times Oslash "
    "Ugrave Uacute Ucirc Uuml Yacute THORN szlig agrave aacute acirc atilde auml aring aelig ccedil egrave eacute "
    "ecirc euml igrave iacute icirc iuml eth ntilde ograve oacute ocirc otilde ouml divide oslash ugrave uacute ucirc "
    "uuml yacute thorn yuml"
).split()
_CYRILLIC = (
    "Acy Bcy Vcy Gcy Dcy IEcy ZHcy Zcy Icy Jcy Kcy Lcy Mcy Ncy Ocy Pcy Rcy Scy Tcy Ucy Fcy KHcy TScy CHcy SHcy SHCHcy "
    "HARDcy Ycy SOFTcy Ecy YUcy YAcy"
).split()

# The names that a browser reads with no ";" after them too.
_WITH_NO_END = {
    **{name: chr(0xA0 + n) for n, name in enumerate(_LATIN_1)},
    "amp": "&", "lt": "<", "gt": ">", "quot": '"', "AMP": "&", "LT": "<", "GT": ">", "QUOT": '"',
    "COPY": "\xa9", "REG": "\xae",
}

# The names that matter to a word: letters, apostrophes, quotes, dashes and
# spaces. Any other (HTML has 2,125) stays as it is, and ends a word.
_REFERENCES = {
    **_WITH_NO_END,
    **{name: chr(0x410 + n) for n, name in enumerate(_CYRILLIC)},
    **{name.lower(): chr(0x430 + n) for n, name in enumerate(_CYRILLIC)},
    **{name: chr(int(code, 16)) for name, code in (pair.split(":") for pair in (
        "apos:27 grave:60 IOcy:401 iocy:451 Ubrcy:40E ubrcy:45E Gbreve:11E gbreve:11F Scedil:15E scedil:15F Idot:130 "
        "imath:131 inodot:131 OElig:152 oelig:153 Scaron:160 scaron:161 Zcaron:17D zcaron:17E ensp:2002 emsp:2003 "
        "thinsp:2009 zwnj:200C zwj:200D lrm:200E rlm:200F hyphen:2010 dash:2010 ndash:2013 mdash:2014 lsquo:2018 "
        "OpenCurlyQuote:2018 rsquo:2019 rsquor:2019 CloseCurlyQuote:2019 sbquo:201A lsquor:201A ldquo:201C rdquo:201D "
        "bdquo:201E bull:2022 hellip:2026 prime:2032 Prime:2033 lsaquo:2039 rsaquo:203A numero:2116"
    ).split())},
}

# What a browser reads for &#128; to &#159;: the characters of Windows-1252.
_WINDOWS = dict(zip(range(0x80, 0xA0), (
    "\u20ac\x81\u201a\u0192\u201e\u2026\u2020\u2021\u02c6\u2030\u0160\u2039\u0152\x8d\u017d\x8f"
    "\x90\u2018\u2019\u201c\u201d\u2022\u2013\u2014\u02dc\u2122\u0161\u203a\u0153\x9d\u017e\u0178"
)))

# What a reference that is not known is read as: no letter, and never changed.
_OBJECT_MARK = "\N{OBJECT REPLACEMENT CHARACTER}"

_REFERENCE_RE = re.compile("&(?:#([0-9]+|[xX][0-9A-Fa-f]+)|([A-Za-z][A-Za-z0-9]*))(;?)")
_LONGEST_NAME = 6  # of those with no ";"


def _numbered(digits: str) -> str:
    base = 10
    if digits[0] in "xX":
        base, digits = 16, digits[1:]
    digits = digits.lstrip("0")
    code = int(digits, base) if 0 < len(digits) < 8 else 0
    if code == 0 or 0xD800 <= code < 0xE000 or code > 0x10FFFF:
        return "\N{REPLACEMENT CHARACTER}"
    return _WINDOWS.get(code) or chr(code)


def unescape_html(raw: str, value: bool = False) -> tuple:
    """:func:`~akademtranslit.markup.unescape` for a text of HTML, or for the
    ``value`` of an attribute, where ``&copy=`` is no reference. Never an error."""
    if "&" not in raw:
        return raw, None
    out: list = []
    places: list = []
    at = 0
    for match in _REFERENCE_RE.finditer(raw):
        number, name, close = match.groups()
        start, end = match.span()
        if number:
            ch = _numbered(number)
        elif close:
            ch = _REFERENCES.get(name, _OBJECT_MARK)
        elif value:
            ch = _WITH_NO_END.get(name)
            if raw[end:end + 1] == "=":
                ch = None
        else:
            ch = None
            for size in range(min(len(name), _LONGEST_NAME), 1, -1):
                ch = _WITH_NO_END.get(name[:size])
                if ch is not None:
                    end = start + 1 + size
                    break
        if ch is None:
            continue
        out += (raw[at:start], ch)
        places += range(at, start + 1)
        at = end
    if not at:
        return raw, None
    out.append(raw[at:])
    places += range(at, len(raw) + 1)
    return "".join(out), places


# --- tags -----------------------------------------------------------------------------------

_SPACES = "\t\n\f\r "
_NAME_RE = re.compile("[A-Za-z][^\t\n\f\r />]*")
_BETWEEN_RE = re.compile("[\t\n\f\r /]*")
_ATTRIBUTE_RE = re.compile("[^\t\n\f\r />][^\t\n\f\r />=]*")
_EQUALS_RE = re.compile("[\t\n\f\r ]*=[\t\n\f\r ]*")
_BARE_RE = re.compile("[^\t\n\f\r >]*")
_LETTERS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")


def _attributes(text: str, at: int) -> tuple:
    """``(attributes, end, whether it ends with "/>")`` of the tag whose name
    ends at ``at``: each attribute with a value as ``(name in lower case,
    start, end)``, and -1 where the tag does not end."""
    found = []
    while True:
        at = _BETWEEN_RE.match(text, at).end()
        if at >= len(text):
            return found, -1, False
        if text[at] == ">":
            return found, at + 1, text[at - 1] == "/"
        name = _ATTRIBUTE_RE.match(text, at)
        equals = _EQUALS_RE.match(text, name.end())
        if equals is None:
            at = name.end()
            continue
        at = equals.end()
        quote = text[at:at + 1]
        if quote and quote in "\"'":
            end = text.find(quote, at + 1)
            if end < 0:
                return found, -1, False
            found.append((name.group().lower(), at + 1, end))
            at = end + 1
        else:
            end = _BARE_RE.match(text, at).end()
            found.append((name.group().lower(), at, end))
            at = end
            if text[at:at + 1] == ">":  # a "/" before it is of the value
                return found, at + 1, False


# The elements that a paragraph ends at.
_BLOCKS = frozenset(
    "address article aside blockquote body caption center col colgroup dd details dialog dir div dl dt fieldset "
    "figcaption figure footer form frameset h1 h2 h3 h4 h5 h6 head header hgroup hr html legend li main menu meta nav "
    "noscript ol optgroup option p search section select summary table tbody td template tfoot th thead tr ul".split()
)
# In svg.
_SVG_BLOCKS = frozenset(("text", "desc"))
# Those in a paragraph that stand for something, and are no part of a word.
_OBJECTS = frozenset("audio button canvas embed iframe img input meter object progress rp rt svg video".split())
# Those whose text is not text of the language. They hide all that is in them.
_KEPT = frozenset("code kbd math pre samp var".split())
# Those with no tags in them: up to their own end tag.
_RAW = frozenset("iframe noembed noframes plaintext script style xmp".split())
# Those with no end tag.
_VOID = frozenset(
    "area base basefont bgsound br col embed frame hr img input keygen link meta param source track wbr".split()
)
_VALUES = frozenset(("title", "alt", "aria-label", "placeholder"))

_SCRIPT_RE = re.compile("<!---?>|<!--|-->|</?script(?=[\t\n\f\r />])", re.IGNORECASE | re.ASCII)
_CLOSINGS = {
    name: re.compile(f"</{name}(?=[\t\n\f\r />])", re.IGNORECASE | re.ASCII)
    for name in (*_RAW, "title", "textarea")
}
# A textarea with one of these words in its class has code.
_CODE_RE = re.compile("(?:^|[\t\n\f\r _-])(?:code|codemirror|language|lang)(?=[\t\n\f\r _-]|$)", re.IGNORECASE | re.ASCII)
_CHARSET_RE = re.compile("charset[\t\n\f\r ]*=[\t\n\f\r ]*[\"']?([^\t\n\f\r ;\"']+)", re.IGNORECASE | re.ASCII)

# What makes a "<" before it more than a sign: to a browser a letter of ASCII, "/",
# "!" and "?"; any other Latin letter to a reader that is less strict.
_BEGINS_TAG_RE = re.compile("[A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f/!?]")

# How the value of an attribute with no quotes is written.
_IN_BARE_VALUE = 3
_BARE_ESCAPES = {" ": "&#32;", "`": "&#96;", "=": "&#61;"}


def _script_end(text: str, at: int) -> int:
    """Where the end tag of the script that begins at ``at`` is, or -1. In a
    comment in it, ``<script>`` and ``</script>`` are a pair of the script."""
    state = 0  # 1: in a comment; 2: in a script in it
    for match in _SCRIPT_RE.finditer(text, at):
        mark = match.group().lower()
        if mark == "<!--":
            state = state or 1
        elif mark == "-->":
            state = 0
        elif mark == "<script":
            state = 2 if state else 0
        elif mark == "</script":
            if state < 2:
                return match.start()
            state = 1
    return -1


class _Page(_Part):
    """A page, HTML or (``xml``) XHTML; :meth:`read` raises nothing."""

    def __init__(self, text: str, conversion, xml: bool = False):
        super().__init__(text, {}, None, conversion)
        self.xml = xml
        self.unescape = unescape_html
        self.blocks.append(_Block(None))
        self.opened: list = []  # the elements that matter until they end
        self.counts: dict = {}  # how many of each are in it
        self.foreign = 0  # in svg or math
        self.charset = None  # as the page names it
        self.after_less: list = []  # where the changes right after a "<" of the text begin

    def read(self) -> None:
        text = self.text
        find = text.find
        begin = at = 0
        while True:
            start = find("<", at)
            if start < 0:
                self.words(begin, len(text))
                break
            mark = text[start + 1:start + 2]
            if mark in _LETTERS:
                self.words(begin, start)
                at = self.start_tag(start)
            elif mark == "/" and text[start + 2:start + 3] in _LETTERS:
                self.words(begin, start)
                at = self.end_tag(start)
            elif mark and mark in "/!?":
                self.words(begin, start)
                at = self.passed(start)
            else:
                at = start + 1  # a "<" of the text
                continue
            if at < 0:
                break
            begin = at
        self.flush()

    def words(self, start: int, end: int, kind: int = TEXT) -> None:
        """The text ``text[start:end]`` of the paragraph."""
        if start == 0 and self.conversion.mends and self.text.startswith("\N{ZERO WIDTH NO-BREAK SPACE}"):
            start = 1  # the byte order mark of the file is not a character of its text
        if start < end and not self.hidden:
            self.mode = _DELETED if self.blocks[-1].removed else _TEXT
            self.strips = _KEEPS
            self.add(kind, start, end)

    def flush(self) -> None:
        """The paragraph ends."""
        self.convert(self.blocks[-1].deleted, True)
        self.convert(self.blocks[-1].main)

    def between(self, text: str, node: tuple = None) -> None:
        if not self.hidden:
            self.gap(text, node)

    def shown(self, items: list, whole: str) -> str:
        """The line ends of the file around a ``<br>`` are spaces that nobody
        sees; the line ends there, once."""
        out = [text for text, _ in items]
        for n, (text, node) in enumerate(items):
            if text == "\n" and (node is None or node[2] == _BREAK):
                if n and items[n - 1][1] is not None and items[n - 1][1][2] != _BREAK:
                    kept = out[n - 1].rstrip(_SPACES)
                    out[n - 1] = kept + " " * (len(out[n - 1]) - len(kept))
                if n + 1 < len(items) and items[n + 1][1] is not None and items[n + 1][1][2] != _BREAK:
                    kept = out[n + 1].lstrip(_SPACES)
                    out[n + 1] = " " * (len(out[n + 1]) - len(kept)) + kept
        return "".join(out)

    def change(self, node: tuple, start: int, end: int, new: str, old: str) -> None:
        """As in any part; and a change that is right after a ``<`` of the text
        is kept in ``after_less``, for :meth:`result`."""
        at, places, form, *_ = node
        if form == _IN_TEXT:
            at += start if places is None else places[start]
            if at and self.text[at - 1] == "<":
                self.after_less.append(at)
        super().change(node, start, end, new, old)

    def result(self) -> str:
        """The page with its changes. A ``<`` of the text (``а<б``, with no
        Latin letter after it) would begin a tag before what is written now:
        it is ``&lt;`` then (0.18.0)."""
        if self.after_less:
            changes = {start: (end, new) for start, end, new in self.changes if end > start}
            for start in self.after_less:
                at, new = start, ""
                while not new and at in changes:  # what is taken away has nothing in its place
                    at, new = changes[at]
                if _BEGINS_TAG_RE.match(new or self.text[at:at + 1]):
                    self.changes.append((start - 1, start, "&lt;"))
            self.after_less = []
        return super().result()

    def passed(self, start: int) -> int:
        """Where a comment, a declaration or an instruction ends, or -1."""
        text, find = self.text, self.text.find
        if text.startswith("<!--", start):
            for short in ("<!-->", "<!--->"):
                if text.startswith(short, start):
                    return start + len(short)
            end = find("-->", start + 4)
            return end + 3 if end >= 0 else -1
        if text.startswith("<![CDATA[", start) and (self.xml or self.foreign):
            end = find("]]>", start + 9)
            if end < 0:
                return -1
            if self.xml:
                self.words(start + 9, end, CDATA)
            return end + 3
        if text.startswith("<?", start) and (self.xml or text.startswith(("<?php", "<?="), start)):
            end = find("?>", start)
            return end + 2 if end >= 0 else -1
        end = find(">", start)
        if self.xml and end >= 0 and find("[", start, end) >= 0:  # the declarations in a <!DOCTYPE
            end = find("]", start)
            end = find(">", end) if end >= 0 else -1
        return end + 1 if end >= 0 else -1

    def name(self, start: int) -> tuple:
        """The name of the element of a tag, and where it ends."""
        match = _NAME_RE.match(self.text, start)
        name = match.group().lower()
        return name.rpartition(":")[2] if self.xml else name, match.end()

    def start_tag(self, start: int) -> int:
        name, at = self.name(start + 1)
        found, end, empty = _attributes(self.text, at)
        if end < 0:
            return -1
        empty = name in _VOID or (empty and (self.xml or self.foreign > 0))
        for attribute, a, b in found:
            if attribute in ("lang", "xml:lang"):
                self.tag(a, b)
        if not self.hidden:
            self.values(name, found)
        if name in _RAW:
            self.between(" ")
            if empty:
                return end
            return _script_end(self.text, end) if name == "script" else self.closing(name, end)
        if name in ("title", "textarea"):
            self.flush()
            if empty:
                return end
            close = self.closing(name, end)
            if close >= 0 and not (name == "textarea" and any(
                attribute == "class" and _CODE_RE.search(self.text[a:b]) for attribute, a, b in found
            )):
                self.words(end, close)
            self.flush()
            return close
        if name in _BLOCKS or (self.foreign and name in _SVG_BLOCKS):
            self.flush()
        elif name == "br":
            self.between("\n", (start, [0, end - start], _BREAK, _KEEPS, 1) if empty and self.conversion.mends else None)
        elif name in _OBJECTS or name in _KEPT:
            self.between(" ")
        elif name != "del":
            return end
        if not empty:
            self.opened.append(name)
            self.counts[name] = self.counts.get(name, 0) + 1
            self.hidden += name in _KEPT
            self.foreign += name in ("svg", "math")
            self.blocks[-1].removed += name == "del"
        return end

    def end_tag(self, start: int) -> int:
        name, at = self.name(start + 2)
        _, end, _ = _attributes(self.text, at)
        if end < 0:
            return -1
        while self.counts.get(name):  # with those in it that did not end
            last = self.opened.pop()
            self.counts[last] -= 1
            self.hidden -= last in _KEPT
            self.foreign -= last in ("svg", "math")
            self.blocks[-1].removed -= last == "del"
            if last == name:
                break
        if name in _BLOCKS or name in _SVG_BLOCKS:
            self.flush()
        elif name == "br":
            self.between("\n")
        elif name in _OBJECTS or name in _KEPT:
            self.between(" ")
        return end

    def closing(self, name: str, at: int) -> int:
        """Where the end tag of ``name`` is, or -1."""
        match = _CLOSINGS[name].search(self.text, at) if name != "plaintext" else None
        return match.start() if match is not None else -1

    def values(self, name: str, found: list) -> None:
        """The values of a tag that hold text."""
        if name == "meta":
            given = {attribute: (a, b) for attribute, a, b in reversed(found)}
            kind = self.text[slice(*given.get("name", (0, 0)))].strip(_SPACES).lower()
            if kind == "description" and "content" in given:
                self.value(*given["content"])
            if self.charset is None and "charset" in given:
                self.charset = self.text[slice(*given["charset"])]
            elif self.charset is None and "http-equiv" in given and "content" in given:
                named = _CHARSET_RE.search(self.text, *given["content"])
                self.charset = named and named.group(1)
        for attribute, a, b in found:
            if attribute in _VALUES and not (attribute == "title" and name in ("link", "style")):
                self.value(a, b)

    def item(self, start: int, end: int) -> tuple:
        text, places = unescape_html(self.text[start:end], True)
        form = _IN_VALUE if self.text[start - 1] in "\"'" else _IN_BARE_VALUE
        return text, (start, places, form, _KEEPS, len(text))

    def written(self, new: str, form: int) -> str:
        if form == _AS_IS:
            return new
        new = escape(new, form >= _IN_VALUE).replace("&apos;", "&#39;")
        if form == _IN_BARE_VALUE:
            for ch, reference in _BARE_ESCAPES.items():
                new = new.replace(ch, reference)
        return new


def html_page(text: str, conversion) -> _Page:
    """The page of an HTML file, read. One that begins with ``<?xml`` is XHTML."""
    page = _Page(text, conversion, text.lstrip("\N{ZERO WIDTH NO-BREAK SPACE}").startswith("<?xml"))
    page.read()
    charset = (page.charset or "utf-8").strip(_SPACES).lower()
    if charset not in ("utf-8", "utf8"):
        raise DocumentError("not-utf-8", f"the page names another encoding: {charset[:40]}")
    return page


# --- the other parts of an EPUB --------------------------------------------------------------

#: The types of the pages of an EPUB, as its package names them.
PAGE_TYPES = frozenset(("application/xhtml+xml", "text/html", "text/x-oeb1-document"))
NCX_TYPE = "application/x-dtbncx+xml"
PACKAGE_TYPE = "application/oebps-package+xml"

# A font may be encrypted so that it cannot be taken out of the book: no DRM.
_FONTS = ("http://www.idpf.org/2008/embedding", "http://ns.adobe.com/pdf/enc#RC")


def _in_language(opener=None):
    """``opener``, and the tag in ``xml:lang``."""
    def tagged(part, name, start, end):
        if part.text.find("xml:lang", start, end) >= 0:
            for attribute, a, b in attributes(part.text, start, end):
                if attribute == "xml:lang":
                    part.tag(a, b)
        return None if opener is None else opener(part, name, start, end)

    return tagged


def _label(part, name, start, end):
    """The text of a label of the contents, or of the title, not of an author."""
    return None if part.parents[-1:] == ["ncx:docAuthor"] else _text_block(part, name, start, end)


def _book_language(part, name, start, end):
    """dc:language: the tag is its text."""
    part.blocks.append(_Block(part.mode))
    part.mode = _TEXT
    return _end_language


def _end_language(part):
    block = part.blocks.pop()
    _end_text(part)
    part.mode = block.mode
    for text, (at, places, *_) in block.main:
        if places is None:
            at += len(text) - len(text.lstrip(_SPACES))
            part.tag(at, at + len(text.strip(_SPACES)))


#: The package document and the ncx.
EPUB = {
    **dict.fromkeys(
        ("opf:package", "opf:metadata", "opf:meta", "opf:collection", "dc:creator", "dc:contributor", "dc:publisher",
         "dc:subject", "dc:rights", "ncx:ncx", "ncx:docTitle", "ncx:docAuthor", "ncx:navInfo", "ncx:navLabel"),
        _in_language(),
    ),
    "dc:title": _in_language(_text_block),
    "dc:description": _in_language(_text_block),
    "dc:language": _book_language,
    "ncx:text": _in_language(_label),
}


def _root_file(part, name, start, end):
    path = part.attribute("full-path", start, end)
    if path and part.attribute("media-type", start, end) in (PACKAGE_TYPE, None):
        part.found[path] = PACKAGE_TYPE


#: META-INF/container.xml: the package documents.
CONTAINER = {"ocf:rootfile": _root_file}


def _item(part, name, start, end):
    path = part.attribute("href", start, end)
    if path:
        part.found[path] = (part.attribute("media-type", start, end) or "").lower()


#: The list of the files of a book, in its package document.
PACKAGE = {"opf:item": _item}


def _encrypted(part, name, start, end):
    fonts = []

    def ending(part):
        if not fonts:
            raise DocumentError("encrypted", "an EPUB with DRM")

    part.found["fonts"] = fonts
    return ending


def _method(part, name, start, end):
    if part.parents[-1:] == ["enc:EncryptedData"] and part.attribute("Algorithm", start, end) in _FONTS:
        part.found["fonts"].append(True)


#: META-INF/encryption.xml: an error if anything but a font is encrypted.
ENCRYPTION = {"enc:EncryptedData": _encrypted, "enc:EncryptionMethod": _method}

_PERCENT_RE = re.compile("(?:%[0-9A-Fa-f]{2})+")


def unquoted(path: str) -> str:
    """The path of a file in a book, with its ``%20`` read, and no ``#place``."""
    def read(match):
        try:
            return bytes.fromhex(match.group().replace("%", "")).decode("utf-8")
        except UnicodeDecodeError:
            return match.group()

    return _PERCENT_RE.sub(read, path.partition("#")[0])

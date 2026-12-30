"""Subtitles (SRT, WebVTT) and files of translations (PO, JSON) converted (0.12.0).

:mod:`akademtranslit.documents` loads it for a file whose ``format`` is
``"srt"``, ``"vtt"``, ``"po"`` or ``"json"``. All but the words that change,
and the tag of the language, stays byte for byte.

**Subtitles.** The lines of a cue are one text: a sentence over two lines is
read as one, and each line keeps its words, so the number of lines is the
same. ``<i>``, ``<font …>``, ``<v …>`` and ``{\\an8}`` stay and do not end a
word. The numbers, the times with the place after them, and in WebVTT the
header, the names of cues, ``NOTE``, ``STYLE`` and ``REGION`` are not read.

**PO.** Every ``msgstr`` is a text, with its lines joined and its escapes read;
``msgid``, ``msgctxt`` and comments, the entries in them too (``#~``), stay. Of
the header, the ``msgstr`` of the empty ``msgid``, only ``Language`` changes.

**JSON.** Every string that is a value is a text, and no key is. The order, the
spaces and the escapes stay, and a word written with ``\\u0448`` is written so
again. What a key that begins with ``@`` has stays: it is about a message (ARB)
or about the data (JSON-LD). A value that is a tag of Uzbek and nothing else
(``uz_Cyrl``) is a tag, not a text.

``%s``, ``{name}`` and ICU are kept by ``protect``, as in any text. In JSON also
``$t(key)``, ``$NAME$`` and ``@:key``, which name another message.
"""

from __future__ import annotations

import re

from .archive import DocumentError
from .markup import escape
from .pages import unescape_html
from .parts import _AS_IS, _BREAK, _IN_TEXT, _KEEPS, _Part

# What an escape that is no character, or the name of a message, is read as.
_OBJECT_MARK = "\N{OBJECT REPLACEMENT CHARACTER}"
_BOM = "\N{ZERO WIDTH NO-BREAK SPACE}"

# How a text is written back, besides those of parts.py.
_IN_PO, _IN_JSON, _IN_ASCII_JSON = 4, 5, 6

# The tag of Uzbek in the ways that files of translations have it: uz, uz-Cyrl,
# uz_Latn_UZ, uz@cyrillic, uz_UZ.UTF-8@latin.
_LOCALE_RE = re.compile("[uU][zZ](?:[-_](Cyrl|Latn|cyrl|latn))?(?:[-_][uU][zZ])?(?:[.][A-Za-z0-9-]+)?(?:@(cyrillic|latin|Cyrl|Latn))?")


class _File(_Part):
    """A text file. :meth:`read` raises ``DocumentError`` when it is not one of its format."""

    def __init__(self, text: str, conversion):
        super().__init__(text, {}, None, conversion)

    def damaged(self, at: int, what: str) -> DocumentError:
        return DocumentError("damaged", f"line {self.text.count(chr(10), 0, at) + 1}: {what}")

    def locale(self, start: int, end: int, plain: bool = False) -> bool:
        """Whether ``text[start:end]`` is a tag of Uzbek; if so, its script
        becomes the target's. ``plain``: also of a tag that names none."""
        match = _LOCALE_RE.fullmatch(self.text, start, end)
        if match is None:
            return False
        script = self.conversion.script
        if script is None:
            return True
        name = {"Cyrl": "cyrillic", "Latn": "latin"}[script]
        if match.group(1):
            if match.group(1).lower() != script.lower():
                self.tags.append((*match.span(1), script))
        elif match.group(2):
            new = script if match.group(2) in ("Cyrl", "Latn") else name
            if match.group(2) != new:
                self.tags.append((*match.span(2), new))
        elif plain and script == "Cyrl":  # uz is in Latin when nothing else is said
            self.tags.append((end, end, "@" + name))
        return True


def _read_escapes(raw: str, escapes, character) -> tuple:
    """``(text, places)``, as ``unescape`` of ``markup.py`` gives them:
    ``character`` tells what a match of ``escapes`` stands for."""
    if "\\" not in raw:
        return raw, None
    out: list = []
    places: list = []
    at = 0
    for match in escapes.finditer(raw):
        start = match.start()
        ch = character(match)
        out += (raw[at:start], ch)
        places.extend(range(at, start))
        places.extend([start] * len(ch))
        at = match.end()
    out.append(raw[at:])
    places.extend(range(at, len(raw) + 1))
    return "".join(out), places


# --- subtitles ------------------------------------------------------------------------------

_LINE_RE = re.compile("([^\r\n]*)(\r\n|\n|\r|$)")
_TIME_RE = re.compile("[ \t]*(?:[0-9]+:)?[0-9]{1,2}:[0-9]{1,2}(?:[,.:][0-9]{1,3})?[ \t]*-->")
# What is in the text of a cue and is no text. The first group ends a word.
_SRT_RE = re.compile(r"(\r\n|[\r\n]|\\N|<[bB][rR][ \t]*/?>)|</?[A-Za-z][^<>\r\n]*>|\{\\[^{}\r\n]*\}")
_VTT_RE = re.compile("(\r\n|[\r\n])|<[^>]*(?:>|$)")
_VTT_LANGUAGE_RE = re.compile("<lang[^ \t\r\n>]*[ \t\r\n]+([A-Za-z-]+)")
_VTT_HEADER_RE = re.compile("Language:[ \t]*([A-Za-z-]+)[ \t]*")


class _Subtitles(_File):
    def __init__(self, text: str, conversion, vtt: bool):
        super().__init__(text, conversion)
        self.vtt = vtt

    def read(self) -> None:
        text, vtt = self.text, self.vtt
        at = text.startswith(_BOM)
        if vtt and re.compile("WEBVTT(?![^ \t\r\n])").match(text, at) is None:
            raise self.damaged(0, "no WEBVTT")
        header = vtt
        timed = inside = False  # whether there was a time, and whether its text goes on
        begin = stop = -1  # of the lines of a text
        while at < len(text):
            line = _LINE_RE.match(text, at)
            start, end = line.span(1)
            at = line.end()
            blank = not text[start:end].strip(" \t")
            time = _TIME_RE.match(text, start, end) is not None
            ends = vtt and text.find("-->", start, end) >= 0
            if begin >= 0 and (blank or time or ends):
                self.cue(begin, stop)
                begin = -1
            if time or ends:
                timed = inside = time
                header = False
            elif blank:
                # In SRT a blank line in a text is shown as one: the text goes on.
                inside = inside and not vtt
                header = False
            elif inside:
                begin = start if begin < 0 else begin
                stop = end
            elif header:
                named = _VTT_HEADER_RE.fullmatch(text, start, end)
                if named is not None:
                    self.locale(*named.span(1))
        if begin >= 0:
            self.cue(begin, stop)
        if not vtt and not timed and text.strip(_BOM + " \t\r\n"):
            raise self.damaged(0, "no time of a subtitle")

    def cue(self, begin: int, stop: int) -> None:
        """The lines ``text[begin:stop]``, a text."""
        raw = self.text[begin:stop]
        items: list = []
        at = 0
        for mark in (_VTT_RE if self.vtt else _SRT_RE).finditer(raw):
            self.words(items, begin + at, begin + mark.start())
            at = mark.end()
            if mark.group(1):
                items.append((" ", (begin + mark.start(), [0, mark.end() - mark.start()], _BREAK, _KEEPS, 1)))
            elif self.vtt:
                language = _VTT_LANGUAGE_RE.match(mark.group())
                if language is not None:
                    self.locale(begin + mark.start() + language.start(1), begin + mark.start() + language.end(1))
        self.words(items, begin + at, stop)
        self.convert(items)

    def line_break(self, start: int, end: int, new: str) -> None:
        """A space that becomes the hyphen of a date (22 | сентябрь -> 22- |
        sentabr) is written before the break, which stays."""
        if new:
            self.changes.append((start, start, new))
        else:
            super().line_break(start, end, new)

    def shown(self, items: list, whole: str) -> str:
        """A line that ends is read as a space, and mended as what it is."""
        return "".join("\n" if node[2] == _BREAK else text for text, node in items)

    def words(self, items: list, start: int, end: int) -> None:
        if start < end:
            text, places = unescape_html(self.text[start:end])
            items.append((text, (start, places, _IN_TEXT if self.vtt else _AS_IS, _KEEPS, len(text))))


# --- PO --------------------------------------------------------------------------------------

_PO_RE = re.compile("[ \t\r\n\f\v]+|#[^\r\n]*|([a-z_]+)(?:[ \t]*\\[[ \t]*[0-9]+[ \t]*\\])?|(\")")
_PO_KEYWORDS = ("domain", "msgctxt", "msgid", "msgid_plural", "msgstr")
_PO_STOP_RE = re.compile("[\"\\\\\r\n]")
_PO_ESCAPE_RE = re.compile(r"\\(?:([0-7]{1,3}|x[0-9A-Fa-f]+)|(.))", re.DOTALL)
_PO_CHARACTERS = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v"}
_PO_WRITTEN = {**{ch: "\\" + name for name, ch in _PO_CHARACTERS.items()}, '"': '\\"', "\\": "\\\\"}
_PO_LANGUAGE_RE = re.compile("(?:^|\\\\n)Language:[ \t]*([^ \t\\\\]+)")
_PO_CHARSET_RE = re.compile("charset=([^ \t\\\\;]+)")


def _po_character(match) -> str:
    """What an escape stands for. By number it is a byte: no character here."""
    if match.group(1):
        return _OBJECT_MARK
    return _PO_CHARACTERS.get(match.group(2), match.group(2))


class _Translations(_File):
    def read(self) -> None:
        text = self.text
        at = text.startswith(_BOM)
        keyword = None
        strings: list = []
        context = False  # whether the entry has a msgctxt
        header = False  # whether it is the header
        while at < len(text):
            token = _PO_RE.match(text, at)
            if token is None:
                raise self.damaged(at, "not of a PO file")
            if token.group(1):
                if token.group(1) not in _PO_KEYWORDS:
                    raise self.damaged(at, "an unknown keyword")
                header = self.ended(keyword, strings, context, header)
                context = token.group(1) == "msgctxt" or (context and keyword == "msgctxt")
                keyword, strings = token.group(1), []
            elif token.group(2):
                if keyword is None:
                    raise self.damaged(at, "a string with no keyword")
                end = self.string_end(at)
                strings.append((at + 1, end))
                at = end + 1
                continue
            at = token.end()
        self.ended(keyword, strings, context, header)

    def string_end(self, start: int) -> int:
        """Where the string that begins at ``start`` has its last quote."""
        text = self.text
        at = start + 1
        while True:
            stop = _PO_STOP_RE.search(text, at)
            if stop is None or stop.group() in "\r\n":
                raise self.damaged(start, "a string with no end")
            if stop.group() == '"':
                return stop.start()
            at = stop.start() + 2

    def ended(self, keyword, strings: list, context: bool, header: bool) -> bool:
        """The strings of ``keyword`` are all read. Whether the entry is the header."""
        if keyword == "msgid":
            return not context and all(start == end for start, end in strings)
        if keyword != "msgstr":
            return header and keyword is not None
        if header:
            for start, end in strings:
                self.header(start, end)
            return True
        items = []
        for start, end in strings:
            text, places = _read_escapes(self.text[start:end], _PO_ESCAPE_RE, _po_character)
            if text:
                items.append((text, (start, places, _IN_PO, _KEEPS, len(text))))
        self.convert(items)
        return False

    def header(self, start: int, end: int) -> None:
        raw = self.text[start:end]
        charset = _PO_CHARSET_RE.search(raw)
        # CHARSET is what a template has.
        if charset is not None and charset.group(1).lower() not in ("utf-8", "utf8", "charset"):
            raise DocumentError("not-utf-8", f"the header names another encoding: {charset.group(1)[:40]}")
        language = _PO_LANGUAGE_RE.search(raw)
        if language is not None:
            self.locale(start + language.start(1), start + language.end(1), True)

    def written(self, new: str, form: int) -> str:
        return "".join(_PO_WRITTEN.get(ch, ch) for ch in new)


# --- JSON ------------------------------------------------------------------------------------

_JSON_SPACE_RE = re.compile("[ \t\r\n]*")
_JSON_WORD_RE = re.compile("-?(?:0|[1-9][0-9]*)(?:\\.[0-9]+)?(?:[eE][-+]?[0-9]+)?|true|false|null")
_JSON_STOP_RE = re.compile("[\"\\\\\x00-\x1f]")
_JSON_ESCAPED_RE = re.compile("\\\\(?:[\"\\\\/bfnrt]|u[0-9A-Fa-f]{4})")
_JSON_ESCAPE_RE = re.compile("\\\\(?:u([dD][89abAB][0-9A-Fa-f]{2})\\\\u([dD][c-fC-F][0-9A-Fa-f]{2})|u([0-9A-Fa-f]{4})|(.))")
_JSON_CHARACTERS = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f"}
_JSON_WRITTEN = {**{ch: "\\" + name for name, ch in _JSON_CHARACTERS.items()}, '"': '\\"', "\\": "\\\\"}
# An escape of a letter that ASCII does not have, and one in capital letters.
_JSON_LETTER_RE = re.compile("\\\\u(?!00[0-7])[0-9A-Fa-f]{4}")
_JSON_CAPITAL_RE = re.compile("\\\\u[0-9a-f]{0,3}[A-F]")
# The names of other messages: $t(key) of i18next, $NAME$ of the extensions of
# browsers, @:key and @.lower:key of Vue.
_JSON_NAMES_RE = re.compile(
    "\\$t\\([^()]*\\)|\\$[A-Za-z0-9_@]+\\$|@(?:\\.[a-z]+)?:(?:[A-Za-z0-9_.-]+|\\{[^{}]*\\}|\\([^()]*\\))"
)
# What may come next: a value; one or the end of the list; a name; one or the
# end of the object; the colon; a comma or an end.
_VALUE, _ITEM, _NAME, _MEMBER, _COLON, _AFTER = range(6)


def _json_character(match) -> str:
    high, low, unit, name = match.groups()
    if high:
        return chr(0x10000 + ((int(high, 16) & 0x3FF) << 10) + (int(low, 16) & 0x3FF))
    if unit:
        code = int(unit, 16)
        return chr(code) if not 0xD800 <= code < 0xE000 else _OBJECT_MARK
    return _JSON_CHARACTERS.get(name, name)


class _Messages(_File):
    def read(self) -> None:
        text = self.text
        at = text.startswith(_BOM)
        # A file with no letter but those of ASCII, and escapes of others, is
        # written so again.
        self.ascii = text.isascii() and _JSON_LETTER_RE.search(text) is not None
        self.capital = _JSON_CAPITAL_RE.search(text) is not None
        opened: list = []
        state = _VALUE
        about = False  # whether the value is of a name with "@"
        kept = None  # how many are open around the object of such a name
        while True:
            at = _JSON_SPACE_RE.match(text, at).end()
            ch = text[at:at + 1]
            if not ch:
                break
            if ch == '"' and state < _COLON:
                end = self.string_end(at)
                if state in (_NAME, _MEMBER):
                    about = text.startswith("@", at + 1)
                    locale = text.startswith("@@locale\"", at + 1)
                    state = _COLON
                else:
                    if about and locale:
                        self.locale(at + 1, end)
                    elif not about and kept is None:
                        self.string(at + 1, end)
                    state = _AFTER
                    about = False
                at = end + 1
                continue
            if ch in "{[" and state in (_VALUE, _ITEM):
                if about and kept is None:
                    kept = len(opened)
                about = False
                opened.append(ch)
                state = _MEMBER if ch == "{" else _ITEM
            elif ch in "}]" and opened and opened[-1] == "{["[ch == "]"] and state in (_AFTER, _MEMBER if ch == "}" else _ITEM):
                opened.pop()
                if kept == len(opened):
                    kept = None
                state = _AFTER
            elif ch == "," and state == _AFTER and opened:
                state = _NAME if opened[-1] == "{" else _VALUE
            elif ch == ":" and state == _COLON:
                state = _VALUE
            else:
                word = _JSON_WORD_RE.match(text, at) if state in (_VALUE, _ITEM) else None
                if word is None:
                    raise self.damaged(at, "not JSON")
                at = word.end()
                state = _AFTER
                about = False
                continue
            at += 1
        if opened or state != _AFTER:
            raise self.damaged(len(text), "JSON that is cut")

    def string_end(self, start: int) -> int:
        """Where the string that begins at ``start`` has its last quote."""
        text = self.text
        at = start + 1
        while True:
            stop = _JSON_STOP_RE.search(text, at)
            if stop is not None and stop.group() == '"':
                return stop.start()
            escaped = stop and _JSON_ESCAPED_RE.match(text, stop.start())
            if not escaped:
                raise self.damaged(start, "a string that is not of JSON")
            at = escaped.end()

    def string(self, start: int, end: int) -> None:
        """The value ``text[start:end]``, a text."""
        if start == end or self.locale(start, end):
            return
        raw = self.text[start:end]
        form = _IN_ASCII_JSON if self.ascii or _JSON_LETTER_RE.search(raw) is not None else _IN_JSON
        text, places = _read_escapes(raw, _JSON_ESCAPE_RE, _json_character)
        items: list = []

        def piece(a: int, b: int) -> None:
            if a < b:
                at, of = (start + a, None) if places is None else (start, places[a:b + 1])
                items.append((text[a:b], (at, of, form, _KEEPS, b - a)))

        at = 0
        for name in _JSON_NAMES_RE.finditer(text):
            piece(at, name.start())
            items.append((_OBJECT_MARK, None))
            at = name.end()
        piece(at, len(text))
        self.convert(items)

    def written(self, new: str, form: int) -> str:
        new = "".join(_JSON_WRITTEN.get(ch, ch) for ch in new)
        if form == _IN_JSON or new.isascii():
            return new
        units = new.encode("utf-16-be")
        pattern = "\\u%04X" if self.capital else "\\u%04x"
        codes = (units[k] << 8 | units[k + 1] for k in range(0, len(units), 2))
        return "".join(chr(code) if code < 0x80 else pattern % code for code in codes)


def text_file(format: str, text: str, conversion) -> _File:
    """The file ``text`` of ``format``, read."""
    if format == "po":
        part = _Translations(text, conversion)
    elif format == "json":
        part = _Messages(text, conversion)
    else:
        part = _Subtitles(text, conversion, format == "vtt")
    part.read()
    return part

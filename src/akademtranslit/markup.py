"""XML read by position, for the parts of a document (0.11.0).

:mod:`akademtranslit.documents` changes the text of a part and nothing else,
so it does not build a tree and write it again: :func:`tokens` says where each
tag and each text is, and the new text is put in its place.

No regular expression here can go back over the text: each search looks for
one character or one fixed string from where the last one ended, so the time
is linear in the length of the part, whatever is in it. A ``<!DOCTYPE`` and
any other declaration is refused (in an EPUB, where old files have one, the
``<!DOCTYPE`` is passed over), so no entity is ever read or expanded but the
five of XML and the references to a character.
"""

from __future__ import annotations

import re

#: The kinds of :func:`tokens`.
TEXT, CDATA, START, EMPTY, END = range(5)

_SPACE = " \t\r\n"
_NAME_RE = re.compile("[^ \t\r\n/<>=\"']+")

# The references that XML has without a DTD.
_ENTITIES = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'"}


class MarkupError(ValueError):
    """Text that is not well-formed XML, or has a declaration."""


def tokens(text: str, declared: bool = False):
    """The tags and the texts of ``text``, in order, as ``(kind, start, end,
    name)``. For ``TEXT`` and ``CDATA``, ``text[start:end]`` is the text (of
    a CDATA section, without its marks) and ``name`` is ``None``; for a tag,
    ``START``, ``EMPTY`` (``<a/>``) or ``END``, it is the tag, with ``<`` and
    ``>``, and ``name`` its name as written. Comments, processing
    instructions and the XML declaration are left out, and with ``declared``
    a ``<!DOCTYPE``, which is an error without."""
    size = len(text)
    find = text.find
    # The next " and ', looked for again only once they are passed.
    double = single = -1
    at = 0
    while at < size:
        start = find("<", at)
        if start < 0:
            start = size
        if start > at:
            yield TEXT, at, start, None
            if start == size:
                return
        mark = text[start + 1:start + 2]
        if mark == "/":
            end = find(">", start)
            if end < 0:
                raise MarkupError("a tag with no end")
            yield END, start, end + 1, text[start + 2:end].rstrip(_SPACE)
        elif mark == "!":
            if text.startswith("<!--", start):
                end = find("-->", start + 4) + 2
                if end < 2:
                    raise MarkupError("a comment with no end")
            elif text.startswith("<![CDATA[", start):
                end = find("]]>", start + 9) + 2
                if end < 2:
                    raise MarkupError("a CDATA section with no end")
                if end - 2 > start + 9:
                    yield CDATA, start + 9, end - 2, None
            elif declared and text.startswith("<!DOCTYPE", start):
                end = find(">", start)
                if find("[", start, end) >= 0:
                    end = find("]", start)
                    end = find(">", end) if end >= 0 else -1
                if end < 0:
                    raise MarkupError("a declaration with no end")
            else:
                raise MarkupError("a declaration (<!DOCTYPE)")
        elif mark == "?":
            end = find("?>", start + 2) + 1
            if end < 1:
                raise MarkupError("a processing instruction with no end")
        else:
            # The end of a start tag is the first ">" that is not in quotes.
            end = find(">", start)
            inside = start
            while end >= 0:
                if double < inside:
                    double = find('"', inside)
                    if double < 0:
                        double = size
                if single < inside:
                    single = find("'", inside)
                    if single < 0:
                        single = size
                quote = min(double, single)
                if quote > end:
                    break
                inside = find(text[quote], quote + 1) + 1
                if inside < 1:
                    end = -1
                elif end < inside:
                    end = find(">", inside)
            name = _NAME_RE.match(text, start + 1)
            if end < 0 or name is None or find("<", start + 1, end) >= 0:
                raise MarkupError("a tag that is not well-formed")
            yield EMPTY if text[end - 1] == "/" else START, start, end + 1, name.group()
        at = end + 1


def attributes(text: str, start: int, end: int) -> list:
    """The attributes of the start tag ``text[start:end]``, in order, as
    ``(name, start, end)``: the name as written, and where the value is,
    without its quotes. All of the tag is read, so a fault anywhere in it is
    found whichever attribute is wanted."""
    out = []
    at = _NAME_RE.match(text, start + 1).end()
    end -= 1
    while True:
        while text[at] in _SPACE:
            at += 1
        if text[at] in "/>":
            return out
        equals = text.find("=", at, end)
        if equals < 0:
            raise MarkupError("an attribute with no value")
        name = text[at:equals].rstrip(_SPACE)
        at = equals + 1
        while text[at] in _SPACE:
            at += 1
        if text[at] not in "\"'":
            raise MarkupError("an attribute with no quotes")
        close = text.find(text[at], at + 1, end)
        if close < 0:
            raise MarkupError("an attribute with no end")
        out.append((name, at + 1, close))
        at = close + 1


class Namespaces:
    """The namespaces in force, for the names of elements and attributes.

    ``known`` gives a short prefix for each namespace that matters, and
    :meth:`name` a name with it, whatever prefix the document has: ``w:p``
    for the ``p`` of WordprocessingML in ``<ns0:p>`` too. A name of another
    namespace has the prefix ``?``."""

    def __init__(self, known: dict):
        self._known = known
        self._bound = {"xml": "xml"}

    def declare(self, text: str, start: int, end: int) -> list:
        """Read the declarations of the start tag ``text[start:end]``; what
        :meth:`restore` takes when its element ends."""
        before = []
        for name, a, b in attributes(text, start, end):
            if name == "xmlns" or name.startswith("xmlns:"):
                prefix = name[6:]
                before.append((prefix, self._bound.get(prefix)))
                self._bound[prefix] = self._known.get(unescape(text[a:b])[0], "?")
        return before

    def restore(self, before: list) -> None:
        for prefix, bound in reversed(before):
            self._bound[prefix] = bound

    def name(self, name: str, attribute: bool = False) -> str:
        """``name``, of an element or an ``attribute``, with the known
        prefix. An attribute with no prefix is in no namespace, and stays."""
        prefix, colon, local = name.partition(":")
        if not colon:
            if attribute:
                return name
            prefix, local = "", name
        bound = self._bound.get(prefix) or "?"
        return name if bound == prefix else f"{bound}:{local}"


def unescape(raw: str) -> tuple:
    """``(text, places)``: ``raw`` with its references read. ``places`` is
    ``None`` when it has none, and otherwise where each character of
    ``text``, and its end, is in ``raw``."""
    if "&" not in raw:
        return raw, None
    out = []
    places: list = []
    at = 0
    while True:
        amp = raw.find("&", at)
        stop = len(raw) if amp < 0 else amp
        out.append(raw[at:stop])
        places.extend(range(at, stop))
        if amp < 0:
            places.append(stop)
            return "".join(out), places
        end = raw.find(";", amp)
        if end < 0:
            raise MarkupError("a reference with no end")
        out.append(_character(raw[amp + 1:end]))
        places.append(amp)
        at = end + 1


def _character(name: str) -> str:
    """What the reference ``&name;`` stands for."""
    if name in _ENTITIES:
        return _ENTITIES[name]
    digits, base = (name[2:], 16) if name[:2] == "#x" else (name[1:], 10)
    allowed = "0123456789abcdefABCDEF" if base == 16 else "0123456789"
    if name[:1] == "#" and digits and not digits.strip(allowed):
        digits = digits.lstrip("0")
        code = int(digits, base) if 0 < len(digits) < 8 else 0
        if code in (9, 10, 13) or 0x20 <= code < 0xD800 or 0xE000 <= code < 0xFFFE or 0x10000 <= code < 0x110000:
            return chr(code)
    raise MarkupError("a reference that XML does not have")


_TEXT_ESCAPES = {"&": "&amp;", "<": "&lt;", ">": "&gt;"}
_VALUE_ESCAPES = {
    **_TEXT_ESCAPES, '"': "&quot;", "'": "&apos;", "\t": "&#9;", "\n": "&#10;", "\r": "&#13;"
}


def escape(text: str, value: bool = False) -> str:
    """``text`` as XML has it in a text, or in the ``value`` of an attribute."""
    escapes = _VALUE_ESCAPES if value else _TEXT_ESCAPES
    return "".join(escapes.get(ch, ch) for ch in text)

"""The texts of a document read, and words in them replaced (0.14.0).

:mod:`akademtranslit.documents` uses it for ``document_texts`` and
``replace_in_document``. A document is read as it is for ``convert_document``;
these two classes stand in the place of the ``_Conversion`` of its parts, and
do something else with each text.

What both leave out, besides what ``convert_document`` does: what is marked as
deleted, which is history, not text of the document, and the language tags,
since the language of the text stays the same.
"""

from __future__ import annotations

import unicodedata

from .apostrophes import _INVISIBLE_RE
from .detailed import nfc_bounds
from .parts import _LETTER_RE, _composed, _has_words, _Rewriting
from .protect import _settings, _spans
from .rules import _words
from .tables import APOSTROPHE_VARIANTS

# Every apostrophe mark as one of them: what a mark means is told by the letter
# before it, so two words that differ only in their marks are one.
_ONE_MARK = dict.fromkeys(map(ord, APOSTROPHE_VARIANTS), "'")


def _alike(word: str) -> str:
    """``word`` as all its spellings are that differ in which character an
    apostrophe is, or in a letter written as two characters."""
    return _composed(word).translate(_ONE_MARK)


class _Reading(_Rewriting):
    """In the place of a ``_Conversion``: nothing changes, the texts are kept."""

    deleted = False
    collects = True

    def __init__(self):
        super().__init__()
        self.texts: list = []


class _Replacement(_Rewriting):
    """In the place of a ``_Conversion``: ``table``, what
    :func:`replacements` gives. A word is cut as
    :func:`~akademtranslit.suggest_spelling` cuts it, so that what it finds is
    what is replaced."""

    deleted = False

    def __init__(self, table: tuple):
        super().__init__()
        self.exact, self.alike = table
        self.settings = _settings(True)
        self.replaced: dict = {}  # word -> how many times, those that are counted

    def changes(self, whole: str, ends: list, counted: bool = True) -> list:
        if not _has_words(whole):
            return []
        out: list = []
        words = piece = 0
        for a, b, kind in _spans(whole, self.settings):
            if kind is not None:
                words += _LETTER_RE.search(whole, a, b) is not None
                continue
            for start, end in _word_places(whole, a, b):
                words += 1
                word = whole[start:end]
                new = self.exact.get(word) or self.alike.get(_alike(word))
                if new is None or new == word or not _is_whole(whole, start, end):
                    continue
                if counted:
                    self.changed += 1
                    self.replaced[word] = self.replaced.get(word, 0) + 1
                piece = self.put(out, ends, piece, start, word, new)
        if counted:
            self.words += words
            self.paragraphs += words > 0
        return out

    def reading(self, text: str, result: str) -> tuple:
        """The word and what is written for it with one apostrophe mark, which
        keeps their lengths, and the function that composes a part."""
        return text.translate(_ONE_MARK), result.translate(_ONE_MARK), _composed

    def uncount(self, whole: str, found: list) -> None:
        super().uncount(whole, found)
        for start, end, _ in found:
            word = whole[start:end]
            self.replaced[word] -= 1
            if not self.replaced[word]:
                del self.replaced[word]


def _word_places(text: str, a: int, b: int):
    """``(start, end)`` of each word of ``text[a:b]``, which is read composed
    (NFC), as ``convert_document`` reads it: ``у`` and U+0306 are ``ў``."""
    piece = text[a:b]
    composed = piece if piece.isascii() else _composed(piece)
    if composed == piece:
        for match in _words(text, a, b, closing=True):
            yield match.start(), match.end()
        return
    bounds = nfc_bounds(piece, composed)
    for match in _words(composed, closing=True):
        # A place that is not there is inside a character of the text.
        if match.start() in bounds and match.end() in bounds:
            yield a + bounds[match.start()], a + bounds[match.end()]


def _is_whole(text: str, start: int, end: int) -> bool:
    """False if the word ``text[start:end]`` is a part of a longer one: beside
    a digit, ``_`` or a combining mark, or with a soft hyphen or another
    character that is not seen between it and more letters."""
    for at, step in ((start - 1, -1), (end, 1)):
        while 0 <= at < len(text) and _INVISIBLE_RE.match(text, at):
            at += step
        if 0 <= at < len(text) and (text[at].isalnum() or text[at] == "_" or unicodedata.category(text[at])[0] == "M"):
            return False
    return True


def replacements(words) -> tuple:
    """The ``words`` argument of ``replace_in_document``, read: ``(exact,
    alike)``, two tables, word -> what is written for it. ``exact`` has the words
    as they were given. ``alike`` has them as :func:`_alike` writes them, for a
    word of the document in another of its spellings (0.15.0), but not those that
    are to stay as they are; ``None`` where two of the words are one there and
    are to be written differently: neither is taken."""
    if not isinstance(words, dict):
        raise TypeError(f"words must be a dict, not {type(words).__name__}")
    for word, new in words.items():
        for value, name in ((word, "a word"), (new, "what is written for a word")):
            if not isinstance(value, str):
                raise TypeError(f"{name} must be a str, not {type(value).__name__}")
            if not value.strip():
                raise ValueError(f"{name} must not be empty: {word!r}: {new!r}")
        if any(unicodedata.category(ch) in ("Cc", "Cs") or ch in "\u2028\u2029\ufffe\uffff" for ch in new):
            raise ValueError(f"what is written for a word must have no line end and no control character: {new!r}")
    alike: dict = {}
    for word, new in words.items():
        if word != new:
            key = _alike(word)
            alike[key] = new if alike.get(key, new) == new else None
    return dict(words), alike

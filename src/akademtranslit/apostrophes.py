"""One output form for the apostrophe marks in Latin Uzbek text.

Input arrives with any of eight characters for ``ʻ`` and ``ʼ`` (see
:data:`~akademtranslit.tables.APOSTROPHE_VARIANTS`). Conversion already emits
the canonical two; :func:`normalize_apostrophes` does the same to Latin text
without converting it, in either of the two forms in use for display. On
request it also removes invisible characters and stress marks, which split
words and hide in copied text.
"""

from __future__ import annotations

import re

from .rules import _sub_words
from .tables import (
    APOSTROPHE_VARIANTS,
    CYRILLIC_FIRST,
    CYRILLIC_LAST,
    DEFAULT_IGNORABLE,
    TURNED_COMMA,
    TUTUQ,
)

STYLES = ("unicode", "ascii")

_ASCII_APOSTROPHE = "'"
_MARKS = frozenset(APOSTROPHE_VARIANTS)
_TURNED_COMMA_AFTER = frozenset("oOgG")

_CYRILLIC_LO = CYRILLIC_FIRST
_CYRILLIC_HI = CYRILLIC_LAST

_INVISIBLE_RE = re.compile(
    "["
    + "".join(
        re.escape(chr(first)) + ("-" + re.escape(chr(last)) if last != first else "")
        for first, last in DEFAULT_IGNORABLE
    )
    + "]"
)

# U+0301 COMBINING ACUTE ACCENT, the stress mark, after a letter.
_STRESS_RE = re.compile("(?<=[^\\W\\d_])" + chr(0x0301))


def _is_letter(ch: str) -> bool:
    # ʻ ʼ ʹ are letters to Unicode (category Lm); here they are marks.
    return ch.isalpha() and ch not in _MARKS


def _has_cyrillic(word: str) -> bool:
    return any(_CYRILLIC_LO <= ord(ch) <= _CYRILLIC_HI for ch in word)


def normalize_apostrophes(
    text: str, style: str = "unicode", *, strip_invisible: bool = False, strip_stress: bool = False
) -> str:
    """Rewrite the apostrophe marks in Latin words to one form.

    ``style="unicode"`` writes U+02BB (``ʻ``, turned comma) after ``o`` or
    ``g`` in either case -- the letters ``oʻ`` and ``gʻ`` -- and U+02BC (``ʼ``,
    the tutuq belgisi) everywhere else. ``style="ascii"`` writes U+0027 (``'``)
    for both. Any other style raises :class:`ValueError`.

    Only marks inside a Latin word change: a mark between two letters, a mark
    at the end of a word after ``o`` or ``g`` (``bogʻ``), and two marks
    between ``o`` or ``g`` and a letter, the turned comma and the tutuq
    belgisi (``mo''jiza`` -> ``moʻʼjiza``, 0.6.1). Any of the eight
    :data:`~akademtranslit.tables.APOSTROPHE_VARIANTS` is read as a mark.
    Everything else is left as it is: letters and their case, quotes around a
    word (``'salom'``, and ``ʼsalomʼ`` since 0.6.1), digits, punctuation, and
    every word that contains a Cyrillic letter. A mark after ``o`` or ``g``
    that closes a quote around the word is a quote too, as for
    :func:`~akademtranslit.convert` (0.8.0): ``‘ma’no’`` -> ``‘maʼno’``.

    >>> normalize_apostrophes("O'zbekiston, ma’no, bog`")
    'Oʻzbekiston, maʼno, bogʻ'
    >>> normalize_apostrophes("Oʻzbekiston, maʼno", style="ascii")
    "O'zbekiston, ma'no"
    >>> normalize_apostrophes("'salom'")
    "'salom'"
    >>> normalize_apostrophes("‘ma’no’")
    '‘maʼno’'

    Idempotent in both styles. Unlike :func:`~akademtranslit.convert`, it does
    not touch anything but the marks, so it is safe on text whose orthography
    is unknown.

    Two options, off by default, clean up text copied from elsewhere. They
    work on the whole text, Cyrillic words included, before the marks are
    rewritten:

    - ``strip_invisible=True`` removes the Default_Ignorable_Code_Point
      characters of Unicode 15.1 (:data:`~akademtranslit.tables.DEFAULT_IGNORABLE`):
      the soft hyphen, the zero-width space and joiners, the byte order mark,
      variation selectors and the like.
    - ``strip_stress=True`` removes U+0301 COMBINING ACUTE ACCENT after a
      letter, the stress mark of dictionaries and textbooks. It is not
      default-ignorable, so ``strip_invisible`` keeps it.

    ``strip_stress`` does not remove invisible characters; pass both to do
    both.

    >>> normalize_apostrophes("Tosh" + chr(0x00AD) + "kent", strip_invisible=True)
    'Toshkent'
    >>> normalize_apostrophes("То" + chr(0x0301) + "шкент", strip_stress=True)
    'Тошкент'
    """
    if style not in STYLES:
        raise ValueError(f"unknown style: {style!r}; expected one of {STYLES}")
    if strip_invisible:
        text = _INVISIBLE_RE.sub("", text)
    if strip_stress:
        text = _STRESS_RE.sub("", text)

    def _one(word: str) -> str:
        if _has_cyrillic(word):
            return word
        out = list(word)
        last = len(word) - 1
        for i, ch in enumerate(word):
            if ch not in _MARKS:
                continue
            prev = word[i - 1] if i else ""
            nxt = word[i + 1] if i < last else ""
            inside = _is_letter(prev) and _is_letter(nxt)
            final = i == last and prev in _TURNED_COMMA_AFTER
            # Two marks after o or g and before a letter: oʻ and the tutuq
            # belgisi, moʻʼjiza (0.6.1).
            first = prev in _TURNED_COMMA_AFTER and nxt in _MARKS and _is_letter(word[i + 2:i + 3])
            second = prev in _MARKS and word[i - 2:i - 1] in _TURNED_COMMA_AFTER and _is_letter(nxt)
            if not (inside or final or first or second):
                continue
            if style == "ascii":
                out[i] = _ASCII_APOSTROPHE
            else:
                out[i] = TURNED_COMMA if prev in _TURNED_COMMA_AFTER else TUTUQ
        return "".join(out)

    return _sub_words(text, _one, closing=True)

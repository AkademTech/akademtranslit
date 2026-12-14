"""Cross-script normalization -- one search key for all three orthographies.

Transliteration answers "how is this written in the other alphabet?".
Normalization answers a different question: "are these two strings the same
word?" -- across orthographies, apostrophe styles, casing and punctuation.

The two are not the same function and must not be confused.
:func:`~akademtranslit.to_latin` is reversible and display-grade;
:func:`normalize` is deliberately lossy and produces a key nobody should ever
show to a reader.

The key is what makes a search index work when the same author, journal or
institution is spelled three ways in three different records:

>>> normalize("Şoşimova") == normalize("Shoshimova") == normalize("Шошимова")
True

**Out of scope.** Romanization-variant folding (``kh`` <-> ``x``,
``zh`` <-> ``j``, ``ye`` <-> ``e``), translation, and fuzzy or edit-distance
matching are all deliberately excluded. Folding them here would collapse names
that are genuinely different -- ``Karimov`` and ``Xarimov`` are not the same
person. Handle those upstream, as scored candidates, not as an equality key.
"""

from __future__ import annotations

import re
import unicodedata

from .rules import _map_runs, cyrillic_word_to_latin_1995
from .tables import APOSTROPHE_VARIANTS, CYRILLIC_FIRST, CYRILLIC_LAST, TURNED_COMMA, TUTUQ

# Cyrillic bounds, U+0400-U+052F, as everywhere in the package. Anything in
# this range that the table below does not cover is dropped rather than passed
# through, so a stray Old Church Slavonic letter cannot leak into a key.
_CYRILLIC_LO = CYRILLIC_FIRST
_CYRILLIC_HI = CYRILLIC_LAST

# Residual Cyrillic fold, applied AFTER the real transliteration has run. Its
# job is the leftovers: a homoglyph sitting inside an otherwise Latin word, or a
# letter from a neighbouring Cyrillic orthography. Context-free by design --
# anything positional was already handled by the transliterator.
_CYRILLIC_FOLD = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh",
    "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    # Uzbek-specific letters, folded to their bare Latin base so that ў/oʻ/ö
    # and ғ/gʻ/ğ each collapse to one character.
    "ў": "o", "ғ": "g", "қ": "q", "ҳ": "h",
    # Homoglyphs from neighbouring Cyrillic orthographies, seen in metadata
    # harvested from mixed-script sources.
    "ј": "j", "і": "i", "ї": "i", "є": "e", "ѓ": "g", "ќ": "k",
}

# The reformed letters, folded to the same base the Cyrillic table produces.
# ``ş`` -> ``sh`` matches ``ш`` -> ``sh``; ``ö`` -> ``o`` matches ``ў`` -> ``o``
# and matches ``oʻ`` once the mark is stripped.
_LATIN_2026_FOLD = {
    "ş": "sh",
    "ç": "ch",
    "ğ": "g",
    "ö": "o",
    # The other input forms (LATIN_2026_INPUT_ALIASES).
    "\u014d": "o",  # o with macron
    "\u01d2": "o",  # o with caron
    "\u0219": "sh",  # s with comma below
}

_MARKS = frozenset(APOSTROPHE_VARIANTS) | {TURNED_COMMA, TUTUQ}

# U+00B4 ACUTE ACCENT, the one apostrophe variant that NFKC decomposes.
_ACUTE_ACCENT = "´"

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]")
_WHITESPACE_RE = re.compile(r"\s+")
_LATIN_RE = re.compile(r"[A-Za-z]")


def fold_cyrillic(text: str) -> str:
    """Fold Cyrillic characters to Latin; pass everything else through.

    Lowercase-oriented and lossy -- the building block for :func:`normalize`,
    which lowercases first. Characters in U+0400-U+052F absent from the fold
    table are dropped.
    """
    out: list[str] = []
    for ch in text:
        if ch in _CYRILLIC_FOLD:
            out.append(_CYRILLIC_FOLD[ch])
        elif _CYRILLIC_LO <= ord(ch) <= _CYRILLIC_HI:
            continue
        else:
            out.append(ch)
    return "".join(out)


def fold_latin_2026(text: str) -> str:
    """Fold the reformed letters to their ``latin_1995``-shaped bases."""
    return "".join(_LATIN_2026_FOLD.get(ch, ch) for ch in text)


def normalize(text: str) -> str:
    """Return the cross-script match key for ``text``.

    Lowercase Latin alphanumerics, single-space separated. The same word written
    in Cyrillic, ``latin_1995`` or ``latin_2026`` yields the same key, and so do
    all the apostrophe styles and any amount of punctuation.

    Cyrillic is put through the real transliterator first, rather than a flat
    character table. That is what makes the positional rules carry into the key:
    Чоршанбиев folds to ``chorshanbiyev`` -- matching the Latin spelling
    ``Chorshanbiyev`` -- where a context-free table would produce
    ``chorshanbiev`` and miss the match. Marks are stripped afterwards, so
    ``oʻ``, ``ö`` and ``ў`` all converge on ``o``.

    >>> normalize("Oʻzbekiston Respublikasi")
    'ozbekiston respublikasi'
    >>> normalize("Ўзбекистон Республикаси")
    'ozbekiston respublikasi'
    >>> normalize("Özbekiston  Respublikasi!")
    'ozbekiston respublikasi'

    Idempotent: ``normalize(normalize(x)) == normalize(x)``.
    """
    if not text or not text.strip():
        return ""

    # U+00B4 is one of the apostrophe variants, but NFKC would turn it into a
    # space and a combining accent (o´zbek -> "o zbek"). Make it a mark first.
    text = text.replace(_ACUTE_ACCENT, TUTUQ)
    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    if is_cyrillic(text):
        # The words as 0.6.0 read them, quote marks included: the key does not
        # change in a patch release (ʼЕрʼ is still er).
        text = _map_runs(text, cyrillic_word_to_latin_1995)
    text = "".join(ch for ch in text if ch not in _MARKS)
    text = fold_latin_2026(text)
    text = fold_cyrillic(text)
    text = _NON_ALNUM_RE.sub(" ", text)
    return _WHITESPACE_RE.sub(" ", text).strip()


def is_cyrillic(text: str) -> bool:
    """True if ``text`` contains any character in U+0400-U+052F.

    That is the Cyrillic block and Cyrillic Supplement, the range every function
    in the package counts as Cyrillic.

    First-hit detection is sufficient in practice: Uzbek Cyrillic strings are
    wholly Cyrillic, and a Latin string carrying one stray Cyrillic letter is a
    homoglyph contamination that should be treated as Cyrillic-adjacent anyway.
    """
    return any(_CYRILLIC_LO <= ord(ch) <= _CYRILLIC_HI for ch in text)

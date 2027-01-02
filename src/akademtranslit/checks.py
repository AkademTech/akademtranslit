"""Check a text against the orthography it is meant to be in.

:func:`validate` lists what in a text does not belong to one orthography:
characters that hide or that NFC writes differently, and words that show
another orthography, a look-alike letter or another form of a mark. Each
finding comes with the form it suggests; :func:`validate_counts` counts them
by code. :func:`migration_report` is for a ``latin_1995`` text on its way to
``latin_2026``: what conversion does to it, and the words to look at first.

>>> from akademtranslit import validate
>>> validate("Oʻzbekiston Respublikasi", "latin_2026")
[(0, 11, 'latin-1995-word', 'Özbekiston')]

None of them changes the text. Protected spans
(:mod:`akademtranslit.protect`) are not checked.
"""

from __future__ import annotations

import re
import unicodedata

from .apostrophes import _INVISIBLE_RE
from .detection import _is_latin_letter
from .lexicon import resolve as _lexicon
from .protect import _settings, _spans
from .rules import (
    CYRILLIC_WORD,
    LATIN_1995_WORD,
    LATIN_2026_WORD,
    O_FORM_WORD,
    _REACH,
    _words,
    canonicalize_marks,
    kept_and_suffix,
    word_class,
)
from .scripts import _fold_word
from .tables import (
    APOSTROPHE_VARIANTS,
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    RULES_VERSION,
    SCRIPTS,
    TURNED_COMMA,
    TUTUQ,
)
from .tags import _orthography

# The codes of validate, in the order of the documentation.
INVISIBLE = "invisible"
DECOMPOSED = "decomposed"
MIXED_SCRIPT = "mixed-script"
CYRILLIC_WORD_FOUND = "cyrillic-word"
LATIN_1995_WORD_FOUND = "latin-1995-word"
LATIN_2026_WORD_FOUND = "latin-2026-word"
LOOK_ALIKE = "look-alike"
LETTER_FORM = "letter-form"
DIGRAPH = "digraph"
WRONG_MARK = "wrong-mark"
MARK_FORM = "mark-form"

CODES = (
    INVISIBLE,
    DECOMPOSED,
    MIXED_SCRIPT,
    CYRILLIC_WORD_FOUND,
    LATIN_1995_WORD_FOUND,
    LATIN_2026_WORD_FOUND,
    LOOK_ALIKE,
    LETTER_FORM,
    DIGRAPH,
    WRONG_MARK,
    MARK_FORM,
)

# The codes migration_report adds: two, and that of what skip_english keeps
# (0.18.0), the reason of convert_detailed.
ROUND_TRIP = "round-trip"
SEPARATOR = "separator"
ENGLISH_SKIPPED = "english-skipped"

# A run of the characters strip_invisible removes.
_INVISIBLE_RUN_RE = re.compile(_INVISIBLE_RE.pattern + "+")

# Letters that look like ö or ğ, by code point, and the letter each stands
# for: o with breve, acute and tilde; g with macron and acute.
_LOOK_ALIKES = {
    chr(0x014F): "o",  # LATIN SMALL LETTER O WITH BREVE
    chr(0x00F3): "o",  # LATIN SMALL LETTER O WITH ACUTE
    chr(0x00F5): "o",  # LATIN SMALL LETTER O WITH TILDE
    chr(0x014E): "O",  # LATIN CAPITAL LETTER O WITH BREVE
    chr(0x00D3): "O",  # LATIN CAPITAL LETTER O WITH ACUTE
    chr(0x00D5): "O",  # LATIN CAPITAL LETTER O WITH TILDE
    chr(0x1E21): "g",  # LATIN SMALL LETTER G WITH MACRON
    chr(0x01F5): "g",  # LATIN SMALL LETTER G WITH ACUTE
    chr(0x1E20): "G",  # LATIN CAPITAL LETTER G WITH MACRON
    chr(0x01F4): "G",  # LATIN CAPITAL LETTER G WITH ACUTE
}
_IN_2026 = {"o": "ö", "O": "Ö", "g": "ğ", "G": "Ğ"}
_LOOK_ALIKE_FIXES = {
    LATIN_2026: str.maketrans({ch: _IN_2026[base] for ch, base in _LOOK_ALIKES.items()}),
    LATIN_1995: str.maketrans({ch: base + TURNED_COMMA for ch, base in _LOOK_ALIKES.items()}),
}

# The other input forms of ö and ş (LATIN_2026_INPUT_ALIASES): o with macron
# and with caron, s with comma below, in both cases.
_LETTER_FORMS = frozenset(chr(c) for c in (0x014D, 0x01D2, 0x0219, 0x014C, 0x01D1, 0x0218))

# The letters of latin_2026 that latin_1995 writes with two characters.
_NEW_LETTERS = frozenset("şçğöŞÇĞÖ")

# The Latin capitals that lower() and then upper() do not give back: the
# capital ß, and the letters of two with the first in capital (0.13.0). Words
# are converted in lower case, so _check_word puts a Latin letter without case
# (LATIN LETTER TWO WITH STROKE) in their place, and them back after.
_CASE_LOST = "\u01c5\u01c8\u01cb\u01f2\u1e9e"  # Dž, Lj, Nj, Dz in one letter; SHARP S
_CASE_LOST_RE = re.compile(f"[{_CASE_LOST}]")
_NO_CASE = "\u01bb"
_HELD_RE = re.compile(f"[{_CASE_LOST}{_NO_CASE}]")

_MARKS = frozenset(APOSTROPHE_VARIANTS)
_CANONICAL_MARKS = frozenset((TURNED_COMMA, TUTUQ))

# s, the tutuq belgisi and h: s and h that latin_1995 keeps apart from sh.
_S_TUTUQ_H = "s" + TUTUQ + "h"


def _convert(text: str, source: str, target: str, lexicon=False, keep_foreign=False, before="") -> str:
    """``convert(text, source, target, protect=False, lexicon=lexicon)``, of a
    word with ``before``, the end of what comes before it (0.12.0). A
    word with a letter that Uzbek Latin does not have (``c``, ``w``, ``ó``...;
    :func:`~akademtranslit.rules.foreign_word`) is kept as it is only with
    ``keep_foreign``, as
    :func:`~akademtranslit.convert` keeps it (0.5.0): :func:`validate`
    suggests what it suggested before, :func:`migration_report` counts what
    the conversion does."""
    # The package imports this module, so it is looked up when called.
    from . import _convert_text

    return _convert_text(text, source, target, _settings(False), _lexicon(lexicon), keep_foreign, before=before)


def validate(text: str, orthography: str, *, protect=True, lexicon=True, codes=None) -> list:
    """What in ``text`` does not belong to ``orthography``.

    ``orthography`` is one of :data:`~akademtranslit.tables.SCRIPTS` or a
    language tag for one of them; ``"auto"`` and anything else raise
    :class:`ValueError`. ``protect`` is as for
    :func:`~akademtranslit.convert`: protected spans are not checked.
    ``lexicon`` too: the suggestion for a Latin word in ``cyrillic`` text
    uses the table of stems by default, and the rules alone with
    ``lexicon=False``.

    Returns a list of ``(start, end, code, suggestion)``, in order of
    ``(start, end, code)``: ``text[start:end]`` is what was found, ``code``
    says what it is, and ``suggestion`` is how it would be written in
    ``orthography``, or ``None``. Empty text gives ``[]``.

    ``codes`` (0.7.0) picks the findings to return: ``None``, the default,
    returns them all; a list, tuple, set or frozenset of codes of
    :data:`CODES` returns those with one of these codes only, in the same
    order, and an empty one returns ``[]``. The findings are made first and
    picked after, so a word still gets at most one finding (see below): a
    word whose finding is left out gets none in its place. A code that is
    not in :data:`CODES` raises :class:`ValueError`; one ``str``
    (``codes="digraph"``, which is not read as its letters), another kind of
    collection, or a code that is not a ``str`` raises :class:`TypeError`.

    In any orthography:

    * ``"invisible"``: a run of the characters that
      :func:`~akademtranslit.normalize_apostrophes` removes with
      ``strip_invisible=True``; the suggestion is ``""``.
    * ``"decomposed"``: text that NFC writes differently. Mostly it is a
      character and the combining marks after it, which NFC writes as one
      character (``O`` and U+0308 COMBINING DIAERESIS are ``Ö``); the
      suggestion is the NFC form. Rarely it is a word in ``latin_1995`` or
      ``latin_2026`` text, the last of the word codes below.

    Each word gets at most one more finding, the first that applies. In
    ``cyrillic`` text:

    * ``"mixed-script"``: Cyrillic and Latin letters in one word; the
      suggestion is :func:`~akademtranslit.fold_homoglyphs` on the word, or
      ``None`` if that does not change it;
    * ``"latin-1995-word"``: a word with ``oʻ`` or ``gʻ``, and
      ``"latin-2026-word"``: a word with ``ş ç ğ ö`` or another form of
      them; the suggestion is the word in Cyrillic.

    Other Latin words (``Google``) are not findings. Of a word that
    :func:`~akademtranslit.convert` keeps the start of -- an abbreviation or
    a name of the lists, or a Roman numeral, before a suffix -- only the
    suffix is checked (0.12.0): ``PDFга`` and ``IIIда`` are no findings in
    ``cyrillic`` text, and are ``"cyrillic-word"`` in Latin text; ``SSH`` has
    no ``"digraph"``. In ``latin_1995`` and ``latin_2026`` text, after
    ``"mixed-script"``:

    * ``"cyrillic-word"``: a Cyrillic word, converted;
    * ``"latin-1995-word"`` (2026 text): ``oʻ``, ``gʻ`` or ``sʼh``;
    * ``"latin-2026-word"`` (1995 text): ``ş ç ğ ö`` themselves;
    * ``"look-alike"``: o with breve, acute or tilde, g with macron or acute,
      in place of ``ö`` and ``ğ`` (``oʻ`` and ``gʻ``);
    * ``"letter-form"``: o with macron or caron, or s with comma below, the
      other input forms of ``ö`` and ``ş``;
    * ``"digraph"`` (2026 text): ``sh`` or ``ch``;
    * ``"wrong-mark"``: ``ʻ`` where ``ʼ`` belongs, or the other way round;
    * ``"mark-form"``: another character for one of the two marks
      (``o'zbek``);
    * ``"decomposed"``: a word that only NFC writes differently, with a
      compatibility character such as U+212A KELVIN SIGN for ``K``.

    Their suggestion is the word in ``orthography``. The list is complete: a
    word that ``orthography`` writes differently gets one of these codes.
    Two of them call for a reader, not a fix: a ``"digraph"`` may be left
    from 1995, a real s and h (``Ishoq``, ``ashob``) or a foreign name
    (``Chrome``); and a ``"look-alike"`` letter may be a real one, in a
    foreign word. A foreign word has no code of its own: ``Facebook``,
    ``Straße`` and, since 0.13.0, ``STRAẞE`` are no findings (until then the
    capital ``ẞ``, and ``ǅ ǈ ǋ ǲ``, were ``"decomposed"``, which they are
    not).

    >>> validate("Toshkent shahri", "latin_2026")
    [(0, 8, 'digraph', 'Toşkent'), (9, 15, 'digraph', 'şahri')]
    >>> validate("Тошкент oʻrdak", "cyrillic")
    [(8, 14, 'latin-1995-word', 'ўрдак')]
    >>> validate(chr(0x212A) + "elvin", "latin_2026")  # KELVIN SIGN
    [(0, 6, 'decomposed', 'Kelvin')]
    >>> validate("Toshkent shahri", "latin_2026", codes=["digraph"])
    [(0, 8, 'digraph', 'Toşkent'), (9, 15, 'digraph', 'şahri')]
    >>> validate("Oʻzbekiston", "latin_2026", codes={"digraph"})
    []
    """
    return _validate(text, orthography, protect, lexicon, codes)


def validate_counts(text: str, orthography: str, *, protect=True, lexicon=True, codes=None) -> dict:
    """How many findings of each code :func:`validate` gives (0.7.0).

    The arguments, and the errors, are those of :func:`validate`. Returns a
    dict of code -> number of findings, with the codes that have at least
    one, in the order of :data:`CODES`. Empty text gives ``{}``.

    >>> validate_counts("Oʻzbekiston va Toshkent shahri", "latin_2026")
    {'latin-1995-word': 1, 'digraph': 2}
    >>> validate_counts("Oʻzbekiston va Toshkent shahri", "latin_2026", codes=["digraph"])
    {'digraph': 2}
    """
    counts = dict.fromkeys(CODES, 0)
    for finding in _validate(text, orthography, protect, lexicon, codes):
        counts[finding[2]] += 1
    return {code: number for code, number in counts.items() if number}


def _validate(text: str, orthography: str, protect, lexicon, codes) -> list:
    """:func:`validate`. Called by it and by :func:`validate_counts` alone,
    so that a warning points at the line that called them."""
    if orthography not in SCRIPTS:
        orthography = _orthography(
            orthography, f"unknown orthography: {orthography!r}; expected one of {SCRIPTS}", stacklevel=3
        )
    settings = _settings(protect)
    _lexicon(lexicon)  # a TypeError here, not at the first Latin word
    wanted = _codes(codes)
    if not text:
        return []
    found = []
    for a, b, kind in _spans(text, settings):
        if kind is not None:
            continue
        piece = text[a:b]
        for match in _INVISIBLE_RUN_RE.finditer(piece):
            found.append((a + match.start(), a + match.end(), INVISIBLE, ""))
        found.extend((a + i, a + j, DECOMPOSED, composed) for i, j, composed in _decomposed(piece))
        # A quote that closes a word after o or g, in Latin text (0.8.0).
        for match in _words(piece, closing=orthography != CYRILLIC):
            finding = _check_word(match.group(), orthography, lexicon, _before(text, a + match.start()))
            if finding is not None:
                found.append((a + match.start(), a + match.end()) + finding)
    found.sort(key=lambda finding: finding[:3])
    if wanted is not None:
        # After the findings are made: a word keeps at most one.
        found = [finding for finding in found if finding[2] in wanted]
    return found


def _codes(codes):
    """The codes of the ``codes`` argument, as a frozenset, or ``None`` for
    all of them."""
    if codes is None:
        return None
    if isinstance(codes, str):
        raise TypeError("codes takes a list, tuple, set or frozenset of codes, not one str")
    if not isinstance(codes, (list, tuple, set, frozenset)):
        raise TypeError(f"codes takes a list, tuple, set or frozenset of codes, not {type(codes).__name__}")
    for code in codes:
        if not isinstance(code, str):
            raise TypeError(f"a code must be a str, not {type(code).__name__}")
    # A set in sorted order, so that the same code is named on every run.
    for code in codes if isinstance(codes, (list, tuple)) else sorted(codes):
        if code not in CODES:
            raise ValueError(f"unknown code: {code!r}; expected one of {', '.join(CODES)}")
    return frozenset(codes)


def migration_report(text: str, *, protect=True, skip_english=False) -> dict:
    """What converting a ``latin_1995`` text to ``latin_2026`` does to it.

    ``protect`` and ``skip_english`` (0.18.0) are as for
    :func:`~akademtranslit.convert`. Returns a dict with these keys, in this
    order:

    ``words``
        the words outside the protected spans (a lone mark is not one);
    ``changed``
        those of them that ``latin_2026`` writes differently;
    ``protected``
        the protected spans;
    ``round_trip``
        whether the result, converted back to ``latin_1995``, is ``text``
        converted to ``latin_1995`` (its marks in their canonical form);
    ``rules_version``
        :data:`~akademtranslit.tables.RULES_VERSION`;
    ``check``
        what to look at, as :func:`validate` lists it: the findings of
        ``validate(text, "latin_1995")``, and for each word without one,
        ``"round-trip"`` if the word does not come back from ``latin_2026``
        as it was (the suggestion is what comes back), or else
        ``"separator"`` if it has ``sʼh``, which ``latin_2026`` writes as
        ``sh`` (the suggestion is the word in ``latin_2026``); with
        ``skip_english=True``, each English passage or word that stays as it
        is, as ``"english-skipped"`` with no suggestion, and no other finding
        in it;
    ``result``
        the text in ``latin_2026``.

    >>> report = migration_report("Isʼhoq va asʼhob")
    >>> report["result"], report["round_trip"]
    ('Ishoq va ashob', True)
    >>> report["check"]
    [(0, 6, 'separator', 'Ishoq'), (10, 16, 'separator', 'ashob')]

    A ``"separator"`` word converts correctly; it is listed because
    :func:`validate` on the result reports its ``sh`` as a ``"digraph"``.
    """
    settings = _settings(protect)
    from . import ENGLISH, _without_passages, convert, english_spans

    result = convert(text, LATIN_1995, LATIN_2026, protect=settings, skip_english=skip_english)
    back = convert(result, LATIN_2026, LATIN_1995, protect=settings, skip_english=skip_english)
    check = validate(text, LATIN_1995, protect=settings)
    spans = _spans(text, settings) if text else []
    if skip_english:
        spans = _without_passages(spans, english_spans(text), ENGLISH)
        kept = bytearray(len(text))
        for a, b, kind in spans:
            if kind == ENGLISH:
                kept[a:b] = b"\x01" * (b - a)
        check = [finding for finding in check if 0 in kept[finding[0]:finding[1]]]
    found = {(start, end) for start, end, _, _ in check}
    words = changed = protected = 0
    for a, b, kind in spans:
        if kind == ENGLISH:
            check.append((a, b, ENGLISH_SKIPPED, None))
            continue
        if kind is not None:
            protected += 1
            continue
        for match in _words(text[a:b], closing=True):
            word = match.group()
            if _only_marks(word):
                continue
            words += 1
            start, end = a + match.start(), a + match.end()
            before = _before(text, start)
            new = _convert(word, LATIN_1995, LATIN_2026, keep_foreign=True, before=before)
            old = _convert(word, LATIN_1995, LATIN_1995, keep_foreign=True, before=before)
            if new != old:
                changed += 1
            if (start, end) in found:
                continue
            again = _convert(new, LATIN_2026, LATIN_1995, keep_foreign=True, before=before)
            if again != old:
                check.append((start, end, ROUND_TRIP, again))
            elif _S_TUTUQ_H in canonicalize_marks(word.lower()):
                check.append((start, end, SEPARATOR, new))
    check.sort(key=lambda finding: finding[:3])
    return {
        "words": words,
        "changed": changed,
        "protected": protected,
        "round_trip": back == convert(text, LATIN_1995, LATIN_1995, protect=settings, skip_english=skip_english),
        "rules_version": RULES_VERSION,
        "check": check,
        "result": result,
    }


def _decomposed(piece: str):
    """``(start, end, NFC form)`` of each character with combining marks
    after it that NFC writes differently."""
    i = 0
    while i < len(piece):
        j = i + 1
        while j < len(piece) and unicodedata.category(piece[j]).startswith("M"):
            j += 1
        if j > i + 1:
            composed = unicodedata.normalize("NFC", piece[i:j])
            if composed != piece[i:j]:
                yield i, j, composed
        i = j


def _only_marks(word: str) -> bool:
    return all(ch in _MARKS for ch in word)


def _before(text: str, start: int) -> str:
    """The end of ``text[:start]``, as much of it as the rule for a part
    beside an abbreviation reads (:func:`~akademtranslit.rules.technical_abbreviation`)."""
    return text[max(start - _REACH, 0):start]


def _check_word(word: str, orthography: str, lexicon=False, before: str = ""):
    """``(code, suggestion)`` for one word, or ``None``. ``lexicon`` is the
    argument of :func:`validate`, for the suggestion in Cyrillic; ``before``
    is the end of what comes before the word."""
    if _only_marks(word):
        return None
    if _CASE_LOST_RE.search(word):
        held = iter(_HELD_RE.findall(word))
        finding = _check_word(_HELD_RE.sub(_NO_CASE, word), orthography, lexicon, before)
        if finding is None or finding[1] is None:
            return finding
        return finding[0], _HELD_RE.sub(lambda _: next(held), finding[1])
    kind = word_class(word)
    script = orthography
    if orthography == CYRILLIC:
        script = LATIN_2026 if kind in (LATIN_2026_WORD, O_FORM_WORD) else LATIN_1995
    kept = kept_and_suffix(word, script, word, len(word), before)
    if kept is not None:
        return _check_suffix(word, *kept, orthography, lexicon, before)
    if kind == CYRILLIC_WORD and any(_is_latin_letter(ch) for ch in word):
        folded = _fold_word(word, before)
        return MIXED_SCRIPT, (folded if folded != word else None)
    if orthography == CYRILLIC:
        if kind not in (LATIN_1995_WORD, LATIN_2026_WORD, O_FORM_WORD):
            return None
        code = LATIN_1995_WORD_FOUND if kind == LATIN_1995_WORD else LATIN_2026_WORD_FOUND
        return code, _convert(_convert(word, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC, lexicon)
    if kind == CYRILLIC_WORD:
        # before: 50 Гц is 50 Hz, a unit after a number (0.19.0).
        return CYRILLIC_WORD_FOUND, _convert(word, CYRILLIC, orthography, before=before)

    fixed = word.translate(_LOOK_ALIKE_FIXES[orthography])
    if orthography == LATIN_2026:
        suggestion = _convert(fixed, LATIN_1995, LATIN_2026)
    elif word_class(fixed) in (LATIN_2026_WORD, O_FORM_WORD):
        # Through latin_2026 and back, so that an sh beside ş or ö stays sh.
        suggestion = _convert(_convert(fixed, LATIN_1995, LATIN_2026), LATIN_2026, LATIN_1995)
    else:
        suggestion = _convert(fixed, LATIN_1995, LATIN_1995)
    # İ in lower case is two characters, i and a combining dot, so it comes out
    # of the conversion of a word as I and the dot: İ again in NFC (0.10.0).
    suggestion = unicodedata.normalize("NFC", suggestion)
    low = canonicalize_marks(word.lower())

    if orthography == LATIN_2026 and (kind == LATIN_1995_WORD or _S_TUTUQ_H in low):
        return LATIN_1995_WORD_FOUND, suggestion
    if orthography == LATIN_1995 and any(ch in _NEW_LETTERS for ch in word):
        return LATIN_2026_WORD_FOUND, suggestion
    if fixed != word:
        return LOOK_ALIKE, suggestion
    if any(ch in _LETTER_FORMS for ch in word):
        return LETTER_FORM, suggestion
    if orthography == LATIN_2026 and ("sh" in low or "ch" in low):
        return DIGRAPH, suggestion
    if suggestion != word:
        # Compared in NFC, which may change the length of the word.
        composed = unicodedata.normalize("NFC", word)
        changed = {ch for ch, new in zip(composed, suggestion) if ch != new}
        if changed & _CANONICAL_MARKS:
            return WRONG_MARK, suggestion
        if changed & _MARKS:
            return MARK_FORM, suggestion
        if composed != word:
            # Only NFC changes the word: a compatibility character such as
            # U+212A KELVIN SIGN.
            return DECOMPOSED, suggestion
        # Else its case: a Greek capital that has no way back (0.13.0).
    return None


def _check_suffix(word: str, kept: str, suffix: str, orthography: str, lexicon, before: str):
    """:func:`_check_word` of a word that conversion keeps, or keeps the
    start of (0.12.0): ``kept`` is that part, with its marks as conversion
    writes them, and only ``suffix`` is a word to check. So ``SSH`` is no
    ``digraph``, and ``PDFга`` is what conversion writes in Cyrillic text, and
    has a Cyrillic suffix in Latin text."""
    if orthography == LATIN_2026:
        kept = kept.replace(TURNED_COMMA, TUTUQ)
    part = word[:len(word) - len(suffix)]
    if suffix:
        finding = _check_word(suffix, orthography, lexicon)
        if finding is not None:
            code, suggestion = finding
            if code == MIXED_SCRIPT:
                folded = _fold_word(word, before)
                return code, (folded if folded != word else None)
            return code, (part if orthography == CYRILLIC else kept) + suggestion
    if part == kept or orthography == CYRILLIC:
        return None
    changed = {ch for ch, new in zip(part, kept) if ch != new}
    return (WRONG_MARK if changed & _CANONICAL_MARKS else MARK_FORM), kept + suffix

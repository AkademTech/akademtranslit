"""What conversion did to each word, and how sure it is (0.8.0).

:func:`~akademtranslit.convert_detailed` gives :func:`~akademtranslit.convert`
as a list of :class:`Word`: each word of the text, and each piece of text
between words, with what it became, why, and the other forms it may have.
This module has the record, the reasons and the rules that find them; the
words are the ones :func:`~akademtranslit.convert` converts.
"""

from __future__ import annotations

import re
import unicodedata

from .rules import (
    _AFTER_DEGREE_RE,
    _FOREIGN_LETTER_RE,
    _HYPHENS,
    _case_mask,
    _lexicon_parts,
    _unit_starts,
    _words,
    canonicalize_marks,
    latin_2026_word_to_1995,
    map_word,
    month_soft_sign,
)
from .tables import APOSTROPHE_VARIANTS, LATIN_2026, SH_CH_ABBREVIATIONS, TS_NAMES, TS_WORDS, TURNED_COMMA

# --- the reasons -------------------------------------------------------------------------

LEXICON = "lexicon"
PROPER_NAME = "proper-name"
PROTECTED = "protected"
RUSSIAN_SKIPPED = "russian-skipped"
ENGLISH_SKIPPED = "english-skipped"
HOMOGLYPH_FOLDED = "homoglyph-folded"
CLOSING_QUOTE = "closing-quote"
TS_SPLIT = "ts-split"
SIYA_TSIYA = "siya-tsiya"
YE_AFTER_CONSONANT = "ye-after-consonant"
FOREIGN_LETTER_C_W = "foreign-letter-c-w"
CODE_OR_ABBREVIATION = "code-or-abbreviation"
NAME_WITH_TS = "name-with-ts"
SOFT_SIGN_LOST = "soft-sign-lost"

#: The reasons a :class:`Word` may give, in the order it gives them:
#:
#: ``lexicon``
#:     a stem of the table of stems was used (Latin -> Cyrillic; certain);
#: ``proper-name``
#:     an official name of the table (0.8.0; certain);
#: ``protected``
#:     a protected span, as it is (certain);
#: ``russian-skipped``
#:     a word of a Russian passage that ``skip_russian=True`` keeps (certain);
#: ``english-skipped``
#:     a word of an English passage, or an English word of the list (0.18.0),
#:     that ``skip_english=True`` keeps (0.11.0; certain);
#: ``homoglyph-folded``
#:     ``fold=True`` wrote the word in one alphabet (certain);
#: ``closing-quote``
#:     the mark after ``o`` or ``g`` at its end was read as a closing quote
#:     (ambiguous; the other form reads it as ``oʻ`` or ``gʻ``);
#: ``ts-split``
#:     Latin -> Cyrillic: the rules wrote ``ц`` for ``ts``, which the table
#:     does not have there (ambiguous; the other form has ``тс``);
#: ``siya-tsiya``
#:     Latin -> Cyrillic: the rules wrote ``-сия`` for ``siya`` after a
#:     consonant, which the table does not have there (ambiguous; the other
#:     form has ``-ция``);
#: ``ye-after-consonant``
#:     Latin -> Cyrillic: the rules wrote ``е`` for ``ye`` after a consonant,
#:     which the table does not have there (ambiguous; the other forms have
#:     ``ъе`` and ``ье``);
#: ``foreign-letter-c-w``
#:     a word read as Latin has ``c`` (not of ``ch``) or ``w`` (ambiguous; no
#:     other form). Not of the units ``°C``, ``CO``, ``Wh``, ``kW`` and their
#:     like, nor of ``Wi-Fi``, which are the same in every text (0.18.0);
#: ``code-or-abbreviation``
#:     Latin: capitals with ``SH`` or ``CH``, a hyphen and a number, ``SH-200``:
#:     an abbreviation of Uzbek words, whose letters the rules convert, or the
#:     code of a model, which stays (0.18.0; ambiguous; the other form is the
#:     text as it is). The number is in the piece;
#: ``name-with-ts``
#:     Cyrillic -> Latin: a name that begins with ``Ц``, ``Цой``, or an initial,
#:     ``Ц.``, for which the rules write ``S``; the person's documents may have
#:     ``Ts`` (0.18.0; ambiguous; the other form has it). The dot of an initial
#:     is in the piece;
#: ``soft-sign-lost``
#:     Cyrillic -> Latin: a ``ь`` that Latin does not write (not the one
#:     before ``о``, which is ``y``); the conversion is right, but the ``ь``
#:     does not come back (certain).
REASONS = (
    LEXICON,
    PROPER_NAME,
    PROTECTED,
    RUSSIAN_SKIPPED,
    ENGLISH_SKIPPED,
    HOMOGLYPH_FOLDED,
    CLOSING_QUOTE,
    TS_SPLIT,
    SIYA_TSIYA,
    YE_AFTER_CONSONANT,
    FOREIGN_LETTER_C_W,
    CODE_OR_ABBREVIATION,
    NAME_WITH_TS,
    SOFT_SIGN_LOST,
)

#: The reasons that make a word ``ambiguous``.
AMBIGUOUS_REASONS = frozenset((
    CLOSING_QUOTE, TS_SPLIT, SIYA_TSIYA, YE_AFTER_CONSONANT, FOREIGN_LETTER_C_W, CODE_OR_ABBREVIATION, NAME_WITH_TS,
))

CERTAIN = "certain"
AMBIGUOUS = "ambiguous"

_ORDER = {reason: n for n, reason in enumerate(REASONS)}


def confidence(reasons) -> str:
    """``"ambiguous"`` if one of ``reasons`` is, ``"certain"`` otherwise."""
    return AMBIGUOUS if any(reason in AMBIGUOUS_REASONS for reason in reasons) else CERTAIN


def ordered(reasons) -> tuple:
    """``reasons``, each once, in the order of :data:`REASONS`."""
    return tuple(sorted(set(reasons), key=_ORDER.__getitem__))


# --- the record -------------------------------------------------------------------------------


class Word(tuple):
    """One piece of the text that :func:`~akademtranslit.convert_detailed`
    gives: a named tuple ``(start, end, source, result, confidence, reasons,
    alternatives)``.

    ``text[start:end]`` is ``source``, a word or the text between two words
    (or a protected span); ``result`` is what
    :func:`~akademtranslit.convert` writes for it. ``confidence`` is
    ``"certain"`` or ``"ambiguous"``; ``reasons`` a tuple of
    :data:`REASONS`; ``alternatives`` a tuple of the other forms ``result``
    may have, without ``result`` itself.

    It behaves as a :func:`collections.namedtuple` does (``_fields``,
    ``_asdict``, ``_replace``, ``_make``, indexing, unpacking, comparison
    with a tuple); the library imports neither :mod:`collections` nor
    :mod:`typing` (see PRIVACY.md).
    """

    __slots__ = ()

    _fields = ("start", "end", "source", "result", "confidence", "reasons", "alternatives")
    _field_defaults: dict = {}
    __match_args__ = _fields

    def __new__(cls, start, end, source, result, confidence, reasons, alternatives):
        return tuple.__new__(cls, (start, end, source, result, confidence, reasons, alternatives))

    @classmethod
    def _make(cls, iterable):
        """A :class:`Word` of the seven values of ``iterable``."""
        values = tuple(iterable)
        if len(values) != len(cls._fields):
            raise TypeError(f"Word takes {len(cls._fields)} values, not {len(values)}")
        return tuple.__new__(cls, values)

    def _replace(self, **changes):
        """A new :class:`Word` with the fields of ``changes`` replaced."""
        values = [changes.pop(name, value) for name, value in zip(self._fields, self)]
        if changes:
            raise ValueError(f"got unexpected field names: {sorted(changes)!r}")
        return self._make(values)

    def _asdict(self) -> dict:
        """The fields, by name, in their order."""
        return dict(zip(self._fields, self))

    def __getnewargs__(self):
        return tuple(self)

    def __repr__(self) -> str:
        return "Word(" + ", ".join(f"{name}={value!r}" for name, value in zip(self._fields, self)) + ")"

    start = property(lambda self: self[0], doc="Where the piece starts in the text.")
    end = property(lambda self: self[1], doc="Where it ends.")
    source = property(lambda self: self[2], doc="text[start:end].")
    result = property(lambda self: self[3], doc="What convert writes for it.")
    confidence = property(lambda self: self[4], doc='"certain" or "ambiguous".')
    reasons = property(lambda self: self[5], doc="A tuple of REASONS.")
    alternatives = property(lambda self: self[6], doc="The other forms result may have.")


# --- what the rules did to a word ------------------------------------------------------------

# A ь that Latin does not write: not before о, where it is y.
_SOFT_SIGN_LOST_RE = re.compile("ь(?!о)")

# The other forms of the letters of each reason, in their order.
_OTHER_LETTERS = {TS_SPLIT: ("тс",), SIYA_TSIYA: ("ц",), YE_AFTER_CONSONANT: ("ъе", "ье")}


def _consonant_before(word: str, i: int) -> bool:
    """True if the letter before ``word[i]``, a lowercase ``latin_1995``
    word, is a consonant: a letter ``a``-``z`` but ``a e i o u y``, or
    ``gʻ``; not ``oʻ``, the tutuq belgisi or the start of the word."""
    if i == 0:
        return False
    before = word[i - 1]
    if before == TURNED_COMMA:
        return word[i - 2:i - 1] == "g"
    return "a" <= before <= "z" and before not in "aeiouy"


def cyrillic_notes(word: str, lexicon) -> tuple:
    """``(used, notes, head, letters)`` for ``word``, a lowercase
    ``latin_1995`` word that the rules and ``lexicon`` (or none) write in
    Cyrillic: whether a stem of the table was used, and for each of
    ``ts-split``, ``siya-tsiya`` and ``ye-after-consonant`` the indices in
    ``letters`` of the letters the rules wrote that way, in the part the
    table does not write (see :func:`~akademtranslit.rules._lexicon_parts`)."""
    head, letters, starts, used = _lexicon_parts(word, lexicon)
    notes: dict = {}
    for k, cyrillic in enumerate(letters):
        i = starts[k]
        j = starts[k + 1] if k + 1 < len(starts) else len(word)
        latin = word[i:j]
        if latin == "ts" and cyrillic == "ц":
            notes.setdefault(TS_SPLIT, []).append(k)
        elif latin == "ye" and cyrillic == "е" and _consonant_before(word, i):
            notes.setdefault(YE_AFTER_CONSONANT, []).append(k)
        elif latin == "s" and cyrillic == "с" and word.startswith("siya", i) and _consonant_before(word, i):
            notes.setdefault(SIYA_TSIYA, []).append(k)
    return used, notes, head, letters


def _units(word: str) -> list:
    """The letter units of ``word``, as :func:`~akademtranslit.rules.map_word`
    converts them."""
    if word.lower() == word:
        return [word]
    starts = _unit_starts(_case_mask(word))
    return [word[a:b] for a, b in zip(starts, starts[1:] + [len(word)])]


def _same(word: str) -> str:
    return word


def to_cyrillic_notes(word: str, script: str, lexicon) -> tuple:
    """The reasons and the other forms of ``word``, read in ``script`` (one
    of the Latin orthographies), that :func:`~akademtranslit.convert` writes
    in Cyrillic by the rules and ``lexicon`` (a ``Lexicon`` or ``None``):
    ``(reasons, alternatives)``, a set and a list. Each other form changes
    the letters of one reason, in every unit of the word, and keeps the case
    and the ``ь`` of a month name."""
    before = latin_2026_word_to_1995 if script == LATIN_2026 else _same
    reasons = set()
    for unit in _units(word):
        used, notes, _, _ = cyrillic_notes(before(canonicalize_marks(unit.lower())), lexicon)
        if used:
            reasons.add(LEXICON)
        reasons.update(notes)
    alternatives = []
    for reason in (TS_SPLIT, SIYA_TSIYA, YE_AFTER_CONSONANT):
        if reason not in reasons:
            continue
        for other in _OTHER_LETTERS[reason]:

            def transform(unit: str, reason=reason, other=other) -> str:
                _, notes, head, letters = cyrillic_notes(before(unit), lexicon)
                letters = list(letters)
                for k in notes.get(reason, ()):
                    letters[k] = other
                return head + "".join(letters)

            alternatives.append(month_soft_sign(word, map_word(word, transform)))
    return reasons, alternatives


def soft_sign_lost(word: str) -> bool:
    """True if ``word``, read as Cyrillic, has a ``ь`` that Latin does not
    write."""
    return _SOFT_SIGN_LOST_RE.search(word.lower()) is not None


def foreign_letter(word: str, text: str = "", start: int = 0) -> bool:
    """True if ``word`` has ``c`` (not of ``ch``) or ``w``, in either case,
    and is not a unit of measure or ``Wi-Fi`` (0.18.0), which are written so in
    every text. ``word`` starts at ``text[start]``: the ``C`` of ``°C`` and the
    ``Wi`` of ``Wi-Fi`` are read with what is beside them."""
    if _FOREIGN_LETTER_RE.search(word) is None or word in _UNITS:
        return False
    if word == "C":
        return _AFTER_DEGREE_RE.search(text[max(start - 2, 0):start]) is None
    return _WI_FI_RE.match(text, start) is None


# The units with a c or a w: the C of °C is read with the sign before it, and
# that of ºC, whose sign is a letter to Unicode, is a word with it.
_UNITS = frozenset(("ºC", "CO", "Wh", "kW", "kWh", "MW", "MWh", "GW", "GWh", "TWh"))
_WI_FI_RE = re.compile("Wi[" + _HYPHENS + "]?Fi")

# SH-200: one to four capitals, a hyphen and a number, or the hyphen and the
# start of a protected span with it (CHM-7A); no third part.
_LETTERS_AND_NUMBER_RE = re.compile(
    "(?<!\\w)(?<![\\w" + re.escape("".join(APOSTROPHE_VARIANTS)) + "][" + _HYPHENS + "])"
    "([A-Z]{1,4})[" + _HYPHENS + "](?:([0-9]+)(?![0-9]|[" + _HYPHENS + "][A-Z0-9])|\\Z)"
)


def code_or_abbreviation(piece: str, start: int, before: str, after: str):
    """Where the number of ``SH-200`` ends, when the word that starts at
    ``piece[start]`` is letters that may be an abbreviation or the code of a
    model; the end of the word when the number is in a span of its own after
    the piece; ``None`` otherwise. ``before`` and ``after`` are the characters
    beside the piece."""
    m = _LETTERS_AND_NUMBER_RE.match(piece, start)
    if m is None or (start == 1 and piece[0] in _HYPHENS and before.isalnum()):  # B12-SH-2
        return None
    letters = m.group(1)
    if not ("SH" in letters or "CH" in letters) or letters in SH_CH_ABBREVIATIONS:
        return None
    if m.group(2):
        return m.end()
    return m.end(1) if "0" <= after <= "9" else None


_VOWELS = frozenset("аеёиоуўыэюя")


def name_with_ts(word: str, after: str) -> bool:
    """True if ``word``, read as Cyrillic, is a name with ``Ц`` first, or the
    initial of one, with ``after``, the next character, a dot. Not a common
    word (:data:`~akademtranslit.tables.TS_WORDS`) nor an abbreviation with no
    vowel in it."""
    if word[:1] != "Ц":
        return False
    if len(word) == 1:
        return after == "."
    lower = word.lower()
    if _VOWELS.isdisjoint(lower):
        return False
    return not lower.startswith(TS_WORDS) or lower.startswith(TS_NAMES)


# --- the records ---------------------------------------------------------------------------


def record(text: str, start: int, end: int, result: str, reasons, alternatives) -> Word:
    """The :class:`Word` of ``text[start:end]``: its reasons in order, its
    confidence, and its other forms each once, without ``result``."""
    others: list = []
    for other in alternatives:
        if other != result and other not in others:
            others.append(other)
    return Word(start, end, text[start:end], result, confidence(reasons), ordered(reasons), tuple(others))


def kept(text: str, start: int, end: int, skipped=None) -> list:
    """The records of ``text[start:end]``, which conversion keeps as it is:
    a protected span, one record; a Russian or an English passage, a record
    for each word, with the reason ``skipped`` (``russian-skipped`` or
    ``english-skipped``), and for the text between words."""
    if skipped is None:
        return [record(text, start, end, text[start:end], (PROTECTED,), ())]
    out = []
    last = start
    for match in _words(text, start, end):
        if match.start() > last:
            out.append(record(text, last, match.start(), text[last:match.start()], (), ()))
        out.append(record(text, match.start(), match.end(), match.group(), (skipped,), ()))
        last = match.end()
    if last < end:
        out.append(record(text, last, end, text[last:end], (), ()))
    return out


def nfc_bounds(original: str, piece: str):
    """Where ``piece`` -- ``original`` composed (NFC) and perhaps folded,
    which keeps its length -- can be cut so that each part is the NFC of a
    part of ``original``: ``{offset in piece: offset in original}``. ``None``
    when NFC does not change ``original``: every offset is its own.

    ``original`` is cut before each character that has no combining class
    and does not compose with what is before it; each part is composed on
    its own. Should the parts not give ``piece``'s length, the only cut
    points are the two ends."""
    composed = unicodedata.normalize("NFC", original)
    if composed == original:
        return None
    parts: list = []
    for ch in original:
        if parts and (
            unicodedata.combining(ch)
            or unicodedata.normalize("NFC", parts[-1] + ch)
            != unicodedata.normalize("NFC", parts[-1]) + unicodedata.normalize("NFC", ch)
        ):
            parts[-1] += ch
        else:
            parts.append(ch)
    bounds = {0: 0}
    at = cut = 0
    for part in parts:
        at += len(unicodedata.normalize("NFC", part))
        cut += len(part)
        bounds[at] = cut
    if "".join(unicodedata.normalize("NFC", part) for part in parts) != composed or len(piece) != len(composed):
        return {0: 0, len(piece): len(original)}
    return bounds


def joined(local: list, bounds, text: str, offset: int) -> list:
    """The records of a piece of ``text`` that starts at ``offset``, from
    ``local``, ``[start, end, result, reasons, alternatives]`` in the piece
    as conversion read it: with ``bounds`` (:func:`nfc_bounds`), the records
    between two cut points are joined into one, whose other forms are each
    of theirs with the results of the others around it."""
    if bounds is None:
        return [record(text, offset + a, offset + b, result, reasons, others) for a, b, result, reasons, others in local]
    out = []
    group: list = []
    for item in local:
        group.append(item)
        if item[1] not in bounds:
            continue
        results = [one[2] for one in group]
        reasons = set().union(*(one[3] for one in group))
        others = []
        for i, one in enumerate(group):
            before, after = "".join(results[:i]), "".join(results[i + 1:])
            others += [before + other + after for other in one[4]]
        start, end = offset + bounds[group[0][0]], offset + bounds[item[1]]
        out.append(record(text, start, end, "".join(results), reasons, others))
        group = []
    return out

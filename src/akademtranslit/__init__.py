"""AkademTranslit -- Uzbek transliteration across three orthographies.

Uzbek is written three ways at once. Cyrillic still carries the archives, the
older scholarly record and much of the press. The 1995 Latin alphabet carries
official documents and the web. The 2026 reform replaces that alphabet's four
multi-character letters (``sh``, ``ch``, ``gʻ``, ``oʻ``) with single ones
(``ş``, ``ç``, ``ğ``, ``ö``). All three will coexist for years.

This library converts between them and, separately, produces a normalization
key that makes one word searchable across all three.

    >>> from akademtranslit import to_latin, to_cyrillic, convert, normalize
    >>> to_latin("Тошкент давлат университети")
    'Toşkent davlat universiteti'
    >>> to_latin("Тошкент давлат университети", variant="latin_1995")
    'Toshkent davlat universiteti'
    >>> to_cyrillic("Oʻzbekiston Respublikasi")
    'Ўзбекистон Республикаси'
    >>> convert("Gʻafurov", source="latin_1995", target="latin_2026")
    'Ğafurov'
    >>> normalize("Şoşimova") == normalize("Shoshimova") == normalize("Шошимова")
    True
"""

from __future__ import annotations

import unicodedata

from .apostrophes import normalize_apostrophes
from .checks import migration_report, validate, validate_counts
from .collation import sort_key
from .detection import cyrillic_language, script_class
from .english import english_spans
from .forms import is_form, stems
from .hyphenation import hyphenate, syllables
from .lexicon import known_names as _known_names
from .lexicon import resolve as _lexicon
from .mend import Mended, mend, mend_detailed
from .normalize import ascii_letters, fold_cyrillic, is_cyrillic, normalize
from .protect import Protect, _settings, _spans, segments
from . import detailed as _detailed
from .detailed import REASONS, Word
from .russian import russian_spans
from .rules import (
    CYRILLIC_WORD,
    LATIN_1995_WORD,
    LATIN_2026_WORD,
    O_FORM_WORD,
    PLAIN_WORD,
    SH_CH_WORD,
    STEM_ENDINGS,
    UNIT_BEGINNINGS,
    E_PREFIX_TO_CYRILLIC,
    E_PREFIX_TO_LATIN,
    _REACH,
    _closing_quotes,
    _names_a_letter,
    cyrillic_closing_mark,
    _roman_series_member,
    _words,
    apply_case,
    canonicalize_marks,
    capitals_with_ts,
    convert_cyrillic_word,
    cyrillic_word_to_latin_1995,
    dates,
    e_prefix,
    foreign_in_latin_1995,
    foreign_word,
    is_roman_numeral,
    kept_in_cyrillic,
    latin_1995_word_to_2026,
    latin_1995_word_to_cyrillic,
    latin_2026_canonical_word,
    latin_2026_word_to_1995,
    lexicon_word_to_cyrillic,
    map_word,
    map_words,
    map_words_by,
    month_soft_sign,
    name_degree,
    name_numeral,
    name_soft_sign,
    name_word_to_cyrillic,
    name_words,
    numeral_abbreviation,
    roman_numeral_suffix,
    technical_abbreviation,
    unit_of_measurement,
    uzbek_abbreviation,
    without_suffix_mark,
    word_class,
)
from .scripts import _folded, fold_homoglyphs, homoglyph_spans, script_spans
from .spelling import (
    Budget,
    Change,
    Mistakes,
    Suggestion,
    WordList,
    apply_spelling,
    cyrillic_spelling,
    suggest_marks,
    suggest_near,
    suggest_spelling,
    suggest_x_h,
)
from .tables import (
    APOSTROPHE_VARIANTS,
    ASCII_CAPITALS,
    ASCII_SCHEME,
    CYRILLIC,
    CYRILLIC_ALPHABET,
    LATIN_1995,
    LATIN_1995_ALPHABET,
    LATIN_2026,
    LATIN_2026_ALPHABET,
    REFORM_PAIRS,
    RULES_VERSION,
    SCRIPTS,
    TURNED_COMMA,
    TUTUQ,
)
from .tags import _orthography, script_for_tag, tag_for_script

__version__ = "0.19.0"

__all__ = [
    "Budget",
    "CYRILLIC",
    "CYRILLIC_ALPHABET",
    "Change",
    "LATIN_1995",
    "LATIN_1995_ALPHABET",
    "LATIN_2026",
    "LATIN_2026_ALPHABET",
    "Mended",
    "Mistakes",
    "Protect",
    "REASONS",
    "REFORM_PAIRS",
    "RULES_VERSION",
    "SCRIPTS",
    "Suggestion",
    "TURNED_COMMA",
    "TUTUQ",
    "Word",
    "WordList",
    "__version__",
    "apply_spelling",
    "convert",
    "convert_detailed",
    "convert_name",
    "cyrillic_language",
    "cyrillic_spelling",
    "detect_script",
    "english_spans",
    "fold_cyrillic",
    "fold_homoglyphs",
    "homoglyph_spans",
    "hyphenate",
    "is_cyrillic",
    "is_form",
    "mend",
    "mend_detailed",
    "migration_report",
    "normalize",
    "normalize_apostrophes",
    "russian_spans",
    "script_class",
    "script_for_tag",
    "script_spans",
    "segments",
    "sort_key",
    "stems",
    "suggest_marks",
    "suggest_near",
    "suggest_spelling",
    "suggest_x_h",
    "syllables",
    "tag_for_script",
    "to_ascii",
    "to_cyrillic",
    "to_latin",
    "validate",
    "validate_counts",
]

# Letters that exist only in latin_2026. One of them anywhere in the text is
# conclusive: no other Uzbek orthography uses them. The escapes are the other
# input forms of two of them (LATIN_2026_INPUT_ALIASES): of ö, o with macron
# and o with caron, U+014D, U+01D2, U+014C and U+01D1; of ş, s with comma
# below, U+0219 and U+0218.
_REFORM_LETTERS = frozenset("şçğöŞÇĞÖ" "\u014d\u01d2\u014c\u01d1" "\u0219\u0218")

# Every conversion is expressed as a chain of word-level steps. latin_1995 is
# the pivot -- it is the only orthography that shares a boundary with both of
# the others, so no pair needs a table of its own. The other input forms of ö
# and ş (LATIN_2026_INPUT_ALIASES) are read as those letters whenever the
# source or the target is latin_2026; a pair not listed (cyrillic or
# latin_1995 to itself) has no steps. Cyrillic is read with
# convert_cyrillic_word; normalize keeps cyrillic_word_to_latin_1995.
_PIPELINES: dict[tuple[str, str], tuple] = {
    (CYRILLIC, LATIN_1995): (convert_cyrillic_word,),
    (CYRILLIC, LATIN_2026): (
        convert_cyrillic_word,
        latin_1995_word_to_2026,
        latin_2026_canonical_word,  # ō U+014D, ǒ U+01D2 in a Latin word of Cyrillic text
    ),
    (LATIN_1995, CYRILLIC): (latin_1995_word_to_cyrillic,),
    (LATIN_1995, LATIN_2026): (latin_2026_canonical_word, latin_1995_word_to_2026),
    (LATIN_2026, LATIN_1995): (latin_2026_word_to_1995,),
    (LATIN_2026, LATIN_2026): (latin_2026_canonical_word,),
    (LATIN_2026, CYRILLIC): (latin_2026_word_to_1995, latin_1995_word_to_cyrillic),
}


def detect_script(text: str) -> str:
    """Return which of the three orthographies ``text`` is written in.

    A single Cyrillic letter is enough to call it Cyrillic, and a single
    reformed letter is enough to call it ``latin_2026``. Text with neither --
    including text with no letters at all -- is reported as ``latin_1995``,
    which is the safe default: ``latin_1995`` is a superset of plain ASCII
    Uzbek, so treating unmarked Latin as ``latin_1995`` never mis-reads it.

    >>> detect_script("Самарқанд")
    'cyrillic'
    >>> detect_script("Toʻqqiz")
    'latin_1995'
    >>> detect_script("Töqqiz")
    'latin_2026'

    **The one ambiguous case.** A ``latin_2026`` string that happens to contain
    none of the four reformed letters is indistinguishable from ``latin_1995``.
    That is harmless for almost every word, because the two orthographies write
    such words identically -- but not for a word containing a real s+h sequence:
    ``Ishoq`` is the name Исҳоқ in ``latin_2026`` and the non-word Ишоқ in
    ``latin_1995``. Pass ``source`` explicitly to :func:`convert` when the
    orthography is known from context (a document's encoding, a database
    column) rather than relying on detection.

    The text is read in NFC, as :func:`convert` reads it: ``O`` followed by
    U+0308 COMBINING DIAERESIS is ``Ö``.
    """
    text = unicodedata.normalize("NFC", text)
    if is_cyrillic(text):
        return CYRILLIC
    if any(ch in _REFORM_LETTERS for ch in text):
        return LATIN_2026
    return LATIN_1995


def _auto_sources(pieces: list, target: str) -> dict:
    """How ``source="auto"`` reads the words of ``pieces``, the text outside
    the protected spans: each word, as it stands, to its source orthography.

    A word that shows its orthography is read in it (see
    :func:`~akademtranslit.rules.word_class`): a Cyrillic letter, a 2026
    letter, ``oʻ`` or ``gʻ``; o with macron and o with caron are read as 2026.
    The others, with only ``sh`` or ``ch`` or with nothing, are read in the
    Latin orthography of the text: ``latin_2026`` if the words with a 2026
    letter outnumber those with ``oʻ``, ``gʻ``, ``sh`` or ``ch``, or match the
    ones with ``sh`` or ``ch`` when there is no ``oʻ`` or ``gʻ``; otherwise
    ``latin_1995``. Words with o with macron or o with caron are not counted.
    When the target is Cyrillic and the text is mostly Cyrillic -- at least
    one Cyrillic word, and no fewer than Latin ones -- they stay as they are.
    """
    classes = {}
    counts = dict.fromkeys(
        (CYRILLIC_WORD, LATIN_2026_WORD, LATIN_1995_WORD, O_FORM_WORD, SH_CH_WORD, PLAIN_WORD), 0
    )
    for piece in pieces:
        for match in _words(piece, closing=True):
            word = match.group()
            kind = classes.get(word)
            if kind is None:
                kind = classes[word] = word_class(word)
            counts[kind] += 1
    cyrillic = counts.pop(CYRILLIC_WORD)
    mostly_cyrillic = cyrillic >= 1 and cyrillic >= sum(counts.values())
    new, old = counts[LATIN_2026_WORD], counts[LATIN_1995_WORD]
    either = old + counts[SH_CH_WORD]
    if new > 0 and (new > either or (new == either and old == 0)):
        latin = LATIN_2026
    else:
        latin = LATIN_1995
    other = CYRILLIC if target == CYRILLIC and mostly_cyrillic else latin
    by_class = {
        CYRILLIC_WORD: CYRILLIC,
        LATIN_2026_WORD: LATIN_2026,
        LATIN_1995_WORD: LATIN_1995,
        O_FORM_WORD: LATIN_2026,
        SH_CH_WORD: other,
        PLAIN_WORD: other,
    }
    return {word: by_class[kind] for word, kind in classes.items()}


def _steps(source: str, target: str, lexicon=None, word_to_cyrillic=latin_1995_word_to_cyrillic):
    """The function that converts one lowercase word from ``source`` to
    ``target``: the steps of ``_PIPELINES``, in order. With ``lexicon``, a
    :class:`~akademtranslit.lexicon.Lexicon`, a ``latin_1995`` word is
    written in Cyrillic with it; otherwise by ``word_to_cyrillic``."""
    if lexicon is not None:

        def word_to_cyrillic(word: str) -> str:
            return lexicon_word_to_cyrillic(word, lexicon)

    steps = tuple(
        word_to_cyrillic if step is latin_1995_word_to_cyrillic else step
        for step in _PIPELINES.get((source, target), ())
    )

    def _word(word: str) -> str:
        for step in steps:
            word = step(word)
        return word

    return _word


# What separates one letter from the words that make it a Roman numeral or
# a letter: the word before it (Pyotr I) counts after one space or U+00A0,
# the word after it (V asr, V-asr, V harfi) after one of those, a hyphen or
# U+2011 NON-BREAKING HYPHEN.
_ONE_SPACE = frozenset((" ", "\N{NO-BREAK SPACE}"))
_BEFORE_FOLLOWING = _ONE_SPACE | {"-", "\N{NON-BREAKING HYPHEN}"}

# What links two numerals in a series (V–VI, V – VI, I, II va III, I yoki II,
# I VA II): one hyphen or dash, with no space around it or with one space or
# U+00A0 on each side; a comma and one space or U+00A0; or the word va or
# yoki, in any case, with one space or U+00A0 on each side.
_SERIES_DASHES = "-\N{HYPHEN}\N{NON-BREAKING HYPHEN}\N{FIGURE DASH}\N{EN DASH}\N{EM DASH}"
_SERIES_LINKS = frozenset(_SERIES_DASHES) | {
    ", ", ",\N{NO-BREAK SPACE}",
} | {a + d + b for d in _SERIES_DASHES for a in _ONE_SPACE for b in _ONE_SPACE}
_SERIES_WORDS = frozenset(("va", "yoki"))


def _roman_numerals(piece: str, matches: list) -> set:
    """The indices in ``matches``, the words of ``piece`` in order, of the
    words that conversion to Cyrillic keeps as Roman numerals.

    A word on its own is one when
    :func:`~akademtranslit.rules.is_roman_numeral` says so, given the
    character after it and, for one letter, the words beside it (see
    ``_BEFORE_FOLLOWING``). Members linked into a series (``_SERIES_LINKS``,
    ``_SERIES_WORDS``; ``_roman_series_member``) go together: when one of
    two or more is a numeral on its own, all are (V–VI, V – VI asrlar,
    I va II jahon, I VA II JAHON) -- unless the word after the series
    begins with harf or tovush, when every member of one letter is a
    letter, even one that is a numeral on its own, and only those of two
    letters or more are kept (Ushbu V va X harflari -> Ушбу В ва Х
    ҳарфлари; V, X va XV harflari -> В, Х ва XV ҳарфлари; and so, a known
    limit, Nikolay I, V harfi -> Николай И, В ҳарфи). A list numbered with
    a spaced dash is a known limit too: I – kirish, II – asosiy qism ->
    И – кириш, II – асосий қисм; with no numeral after the dash, one letter
    cannot be told from a numeral (X – nomaʼlum, V – tezlik -> Х – номаълум,
    В – тезлик). Each word is looked at a fixed number of times, so this is
    linear in the length of the piece.

    The last of a series may have a suffix (I–IIIda, I va IIda; 0.19.0).

    ``DXX`` and ``MXX`` are abbreviations (0.16.0), ``MIX`` and ``DIV`` are
    words (0.19.0). They are numerals only before a word such as yil
    (:func:`~akademtranslit.rules.numeral_abbreviation`) or in a series with a
    numeral that is none (DXX yil, DXIX–DXX; DXX va MXX xodimlari -> ДХХ ва
    МХХ ходимлари).
    """
    count = len(matches)

    def between(i: int, j: int) -> str:
        return piece[matches[i].end():matches[j].start()]

    def after(i: int) -> str:
        end = matches[i].end()
        return piece[end:end + 1]

    def following(i: int) -> str:
        return matches[i + 1].group() if i + 1 < count and between(i, i + 1) in _BEFORE_FOLLOWING else ""

    def alone(i: int) -> bool:
        word = matches[i].group()
        if len(word) != 1:
            return is_roman_numeral(word, after(i)) and not numeral_abbreviation(word, following(i))
        before = matches[i - 1].group() if i > 0 and between(i - 1, i) in _ONE_SPACE else ""
        return is_roman_numeral(word, after(i), before, following(i))

    def member(i: int) -> bool:
        return _roman_series_member(matches[i].group(), after(i))

    def linked(i: int, allowed):
        """The index of the word that the member at ``i`` links to and that
        ``allowed`` takes, or None."""
        if i + 1 < count and between(i, i + 1) in _SERIES_LINKS and allowed(i + 1):
            return i + 1
        if (
            i + 2 < count
            and matches[i + 1].group().lower() in _SERIES_WORDS
            and between(i, i + 1) in _ONE_SPACE
            and between(i + 1, i + 2) in _ONE_SPACE
            and allowed(i + 2)
        ):
            return i + 2
        return None

    def suffixed(i: int) -> bool:
        return roman_numeral_suffix(matches[i].group()) is not None

    kept = set()
    i = 0
    while i < count:
        series = [i]
        if member(i):
            link = linked(i, member)
            while link is not None:
                series.append(link)
                link = linked(link, member)
            # I–IIIda: the word with the suffix is a numeral, and is read on
            # its own; it makes the members before it numerals (0.19.0).
            if linked(series[-1], suffixed) is not None:
                kept.update(series)
                i = series[-1] + 1
                continue
        if len(series) == 1:
            if alone(i):
                kept.add(i)
        elif _names_a_letter(following(series[-1])):
            kept.update(
                k for k in series if len(matches[k].group()) > 1 and not numeral_abbreviation(matches[k].group())
            )
        elif any(alone(k) for k in series):
            kept.update(series)
        i = series[-1] + 1
    return kept


def _name_suffix(name: str, rest: str, capitals: bool, script: str) -> bool:
    """True if ``rest``, what follows ``name``, the last word of a name, in a
    word read in ``script``, is Uzbek suffixes
    (:data:`~akademtranslit.rules.STEM_ENDINGS`): in lowercase, or in capitals
    after a name in capitals (0.8.0). ``-ga`` and ``-gacha`` are ``-ka`` and
    ``-kacha`` after a ``k`` (``Nyu-Yorkka``, ``Nyu-Yorklikka``; 0.15.0)."""
    if not (rest.islower() or (capitals and rest.isupper())):
        return False
    lower = canonicalize_marks(rest.lower())
    if script == LATIN_2026:
        lower = latin_2026_word_to_1995(lower)
    lower = (name[-1:].lower() + lower).replace("kka", "kga")
    return STEM_ENDINGS.fullmatch(lower, 1) is not None


_ANY_MARK = "".join(APOSTROPHE_VARIANTS)


def _proper_names(piece: str, matches: list, table, source_of) -> dict:
    """The words of ``piece`` (``matches``, in order) that are a name of
    ``table`` (:meth:`~akademtranslit.lexicon.Lexicon.name_forms`, 0.8.0):
    index -> ``(cyrillic, rest)``, the Cyrillic of the word of the name and
    what follows it in the word, Uzbek suffixes, for the last word only.

    A name is found whole, its words read as Latin, as the table writes them
    -- first letters capital -- or all in capitals, with the separators
    between them; the last word may have Uzbek suffixes after it
    (``Botsvanada``). When its first word is read as ``latin_2026``, the
    name is found as ``latin_2026`` writes it (0.9.0): ``Polşa``, not
    ``Polsha``, whose ``sh`` is then s and h. The names of more words are
    tried first, and the words of one name are not looked at again.

    A name that the table has in lowercase is found in any case, and one may
    lose its final ``ь`` before a suffix (``Marselga`` -> ``Марселга``;
    :meth:`~akademtranslit.lexicon.Lexicon.name_before_suffix`; 0.15.0).

    Cyrillic writes no mark between a name and its suffix, as after an
    abbreviation (``Botsvanaʼga`` -> ``Ботсванага``; 0.19.0)."""
    found: dict = {}
    count = len(matches)
    i = 0
    while i < count:
        word = matches[i].group()
        script = LATIN_2026 if source_of(word) == LATIN_2026 else LATIN_1995
        for words, separators, cyrillic, capitals in table.name_forms(word[:1], script):
            size = len(words)
            if i + size > count or not word.startswith(words[0]):
                continue
            group = [matches[k].group() for k in range(i, i + size)]
            if group[:-1] != list(words[:-1]) or not group[-1].startswith(words[-1]):
                continue
            if any(
                piece[matches[k].end():matches[k + 1].start()] != separators[k - i]
                for k in range(i, i + size - 1)
            ):
                continue
            if any(source_of(one) == CYRILLIC for one in group):
                continue
            rest = group[-1][len(words[-1]):]
            suffix = rest.lstrip(_ANY_MARK)
            if rest and not _name_suffix(words[-1], suffix, capitals, source_of(group[-1])):
                continue
            rest = suffix
            for k in range(size - 1):
                found[i + k] = (apply_case(group[k], cyrillic[k]), "")
            last = table.name_before_suffix(cyrillic) if rest else cyrillic[-1]
            found[i + size - 1] = (apply_case(words[-1], last), rest)
            i += size
            break
        else:
            i += 1
    return found


#: The kinds of a span of :func:`russian_spans` that ``skip_russian=True``
#: keeps as it is (0.8.0), and of one of :func:`english_spans` that
#: ``skip_english=True`` keeps (0.11.0).
RUSSIAN = "russian"
ENGLISH = "english"

# The reason that convert_detailed gives for the words of such a span.
_SKIPPED = {RUSSIAN: _detailed.RUSSIAN_SKIPPED, ENGLISH: _detailed.ENGLISH_SKIPPED}


def _without_passages(spans: list, passages: list, passage_kind: str) -> list:
    """``spans``, the pieces of :func:`~akademtranslit.protect._spans`, with
    each of ``passages`` (``(start, end)`` pairs, in order, none over
    another) cut out of the unprotected ones as a piece of the kind
    ``passage_kind``, :data:`RUSSIAN` (0.8.0) or :data:`ENGLISH` (0.11.0).
    Linear in the number of both."""
    if not passages:
        return spans
    out = []
    first = 0
    for a, b, kind in spans:
        if kind is not None:
            out.append((a, b, kind))
            continue
        while first < len(passages) and passages[first][1] <= a:
            first += 1
        n = first
        while n < len(passages) and passages[n][0] < b:
            start, end = max(passages[n][0], a), min(passages[n][1], b)
            if a < start:
                out.append((a, start, None))
            out.append((start, end, passage_kind))
            a = end
            n += 1
        if a < b:
            out.append((a, b, None))
    return out


def _unprotected(piece: str, fold: bool, before: str = "") -> str:
    """A piece of text between the protected spans as :func:`convert` reads
    it: in NFC, and with ``fold`` through :func:`fold_homoglyphs`.
    ``before`` is the end of what comes before it."""
    piece = unicodedata.normalize("NFC", piece)
    return _folded(piece, before) if fold else piece


def _fold(fold) -> bool:
    """The ``fold`` argument of :func:`convert`, :func:`to_latin` and
    :func:`to_cyrillic` (0.8.0): ``True`` or ``False``."""
    if fold is True or fold is False:
        return fold
    raise TypeError(f"fold must be True or False, not {fold!r}")


def _dates(write_dates) -> bool:
    """The ``dates`` argument of :func:`convert`, :func:`convert_detailed`,
    :func:`to_latin` and :func:`to_cyrillic` (0.9.0): ``True`` or ``False``."""
    if write_dates is True or write_dates is False:
        return write_dates
    raise TypeError(f"dates must be True or False, not {write_dates!r}")


def convert(
    text: str,
    source: str = "auto",
    target: str = LATIN_2026,
    *,
    protect=True,
    lexicon=True,
    fold=False,
    skip_russian=False,
    skip_english=False,
    dates=True,
) -> str:
    """Convert ``text`` from one orthography to another.

    ``source`` may be ``"auto"`` (the default) to read each word in the
    orthography it shows (see below). Both ``source`` and ``target`` otherwise
    take one of the values in :data:`~akademtranslit.tables.SCRIPTS`, or a
    language tag for one of them
    (``uz-Cyrl``, ``uz-Latn-1995``, ``uz-Latn-2026``; see
    :mod:`akademtranslit.tags`).

    Digits, punctuation and whitespace pass through untouched, so mixed content
    survives intact:

    >>> convert("Ilmiy jurnal, 2026-yil, 12-son", target="latin_2026")
    'Ilmiy jurnal, 2026-yil, 12-son'

    The one exception is a date that changes script. Cyrillic writes no
    hyphen after the number of a year or of a day of the month, Latin writes
    one (see :func:`~akademtranslit.rules.dates`):

    >>> convert("1991-yilning 1-sentabri", target="cyrillic")
    '1991 йилнинг 1 сентябри'
    >>> convert("1956 йил 22 сентябрь", target="latin_2026")
    '1956-yil 22-sentabr'

    Within one script the separator is the author's and stays as it is:

    >>> convert("2026 yil", source="latin_1995", target="latin_2026")
    '2026 yil'

    ``dates=False`` (0.9.0) keeps the separator as the source has it in the
    other script too, for a letter-for-letter conversion of an official
    text; the default, ``True``, writes it as above:

    >>> convert("2017 йил 25 декабрдаги", target="latin_1995", dates=False)
    '2017 yil 25 dekabrdagi'

    URLs, e-mail addresses, DOIs, placeholders, markup, file paths and tokens
    such as ``pH`` and ``SpO2`` come out byte for byte (see
    :mod:`akademtranslit.protect`); with ``source="auto"`` only the rest of the
    text decides the orthography. ``protect`` is ``True`` (the default),
    ``False`` to convert everything, or a :class:`~akademtranslit.Protect`
    that names the kinds to keep:

    >>> convert("Manba: https://shahar.uz, doi:10.1234/shahar.2026", target="cyrillic")
    'Манба: https://shahar.uz, doi:10.1234/shahar.2026'
    >>> convert("https://shahar.uz", target="cyrillic", protect=False)
    'ҳттпс://шаҳар.уз'

    Latin has no letter for ``ц`` after a consonant, ``ъ``, ``ь``, or ``э``
    inside a word, so the rules cannot tell which words have them. To
    Cyrillic, ``lexicon=True`` (the default) also uses a table of the stems
    that lex.uz writes with them, in both scripts the same way (see
    :mod:`akademtranslit.lexicon`); ``lexicon=False`` gives the rules alone.
    No other target uses it:

    >>> convert("Avtomobil va obyektlar rekonstruksiyasi", target="cyrillic")
    'Автомобиль ва объектлар реконструкцияси'
    >>> convert("Avtomobil va obyektlar rekonstruksiyasi", target="cyrillic", lexicon=False)
    'Автомобил ва обектлар реконструксияси'

    With ``source="auto"``, a word with a Cyrillic letter is read as
    Cyrillic, one with ``ş ç ğ ö`` as ``latin_2026`` and one with ``oʻ`` or
    ``gʻ`` as ``latin_1995``. The other words are read as ``latin_2026`` when
    the words with ``ş ç ğ ö`` outnumber those with ``oʻ``, ``gʻ``, ``sh`` or
    ``ch``, or, with no ``oʻ`` or ``gʻ`` in the text, equal them; as
    ``latin_1995`` otherwise. So a Latin word in Cyrillic text is converted
    when it shows its orthography, and one foreign ``ö`` does not make a 1995
    text 2026:

    >>> to_cyrillic("Тошкент ŞAHAR")
    'Тошкент ШАҲАР'
    >>> to_latin("Gödel teoremasi Toshkentda oʻqitiladi", variant="latin_1995")
    'Goʻdel teoremasi Toshkentda oʻqitiladi'

    In mostly Cyrillic text converted to Cyrillic, a Latin word that does not
    show its orthography (``Google``) stays as it is. :func:`detect_script`
    still reads the text as a whole.

    A word with a Latin letter that Uzbek does not have (``w``, ``c`` outside
    ``ch``, ``ó``, ``ă``...) is foreign and comes out as it is (0.5.0); so
    does, read from ``latin_1995`` and not ``"auto"``, a word with a letter
    that the 1995 alphabet does not have: ``ö ğ ş ç``, o with macron or
    caron, s with comma below (0.9.0):

    >>> convert("Köln va Toshkent", source="latin_1995", target="cyrillic")
    'Köln ва Тошкент'

    In every direction, a technical abbreviation of a closed list
    (:data:`akademtranslit.tables.TECHNICAL_ABBREVIATIONS`: ``PDF``, ``HTML``,
    ``USB``...), in capitals, stays as it is, and the suffix after it is
    converted (0.12.0); so do up to four capitals that ``/`` or a hyphen
    joins to one, and a few names
    (:data:`akademtranslit.tables.TECHNICAL_NAMES`). Other abbreviations, and
    Uzbek ones, are converted (``SMS``, ``MCHJ``):

    >>> to_cyrillic("PDFga, USB-kabel, MCHJga SMS")
    'PDFга, USB-кабель, МЧЖга СМС'
    >>> to_cyrillic("TCP/IP, Googleda, Wi-Fi"), to_latin("SSHга")
    ('TCP/IP, Googleда, Wi-Fi', 'SSHga')

    So do ``email``, ``e-mail``, ``online``, ``offline`` and ``ID IP QR HR AI
    EU USA GPT SEO LED`` (0.19.0), and the suffix is converted after two
    capitals or more with a letter that Uzbek does not have, and after the
    names of :data:`akademtranslit.tables.MIXED_CASE_NAMES`. Letters that are
    no suffix of the library leave the word whole (``CVss``). A unit of
    measurement of a closed list (:data:`akademtranslit.tables.UNITS`) is
    written by it, both ways; ``Hz``, ``Vt``, ``Om`` and ``Pa`` only after a
    number, or alone after a comma or a bracket:

    >>> to_cyrillic("IDsi, emailga, 50 Hz, 5 kVt"), to_latin("50 Гц, 5 кВт")
    ('IDси, emailга, 50 Гц, 5 кВт', '50 Hz, 5 kVt')
    >>> to_cyrillic("CRMga, iPhoneni, SEOsi"), to_cyrillic("Quvvati, kVt")
    ('CRMга, iPhoneни, SEOси', 'Қуввати, кВт')

    Converting to the orthography the text is already in is not a no-op: it
    canonicalises the apostrophe marks, so ``o'zbek``, ``o’zbek`` and ``oʻzbek``
    all come out as ``oʻzbek``. That makes the function idempotent and makes its
    output safe to use as a stored form.

    The text outside the protected spans is composed (Unicode NFC) before it
    is converted, so what is converted comes out in NFC, while the protected
    spans still come out byte for byte. A letter typed as a base letter and a
    combining mark is converted as that letter:

    >>> to_cyrillic("O" + chr(0x0308) + "zbekiston")  # O, U+0308 COMBINING DIAERESIS
    'Ўзбекистон'

    A word typed with letters of both alphabets has a Cyrillic letter, so it
    is read as Cyrillic. ``fold=True`` (0.8.0) runs
    :func:`~akademtranslit.fold_homoglyphs` on the text outside the
    protected spans first, after NFC, so such a word is read in the alphabet
    most of its letters are in; the protected spans are not touched. The
    default, ``False``, converts as before:

    >>> convert("Ig" + chr(0x0415), target="latin_1995")  # U+0415 is Cyrillic
    'IgYe'
    >>> convert("Ig" + chr(0x0415), target="latin_1995", fold=True)
    'IgE'

    Russian passages in Cyrillic are converted as Uzbek. With
    ``skip_russian=True`` (0.8.0) the passages that
    :func:`~akademtranslit.russian_spans` finds come out as they are, as the
    protected spans do: byte for byte, and with ``source="auto"`` they do
    not count when the rest is read. It does so when ``source`` is
    ``cyrillic`` or ``"auto"``; from Latin it changes nothing. A heuristic,
    not language identification (see :func:`russian_spans`):

    >>> text = "Йиғилиш бўлди. Мы ещё не закончили работу."
    >>> convert(text, target="latin_2026", skip_russian=True)
    'Yiğiliş böldi. Мы ещё не закончили работу.'

    English passages are converted as Uzbek too. With ``skip_english=True``
    (0.11.0) the passages that :func:`~akademtranslit.english_spans` finds
    come out as they are in the same way, whatever the source and the
    target; and since 0.18.0 the single English words of a list, whose Uzbek
    suffix is converted. A heuristic as well: another name in an Uzbek
    sentence, outside quotes, is missed (see :func:`english_spans`):

    >>> text = "Annotatsiya. The article describes the role of the family."
    >>> convert(text, target="cyrillic", skip_english=True)
    'Аннотация. The article describes the role of the family.'
    >>> convert("Chromega oʻtdim", skip_english=True), convert("Chromega oʻtdim")
    ('Chromega ötdim', 'Çromega ötdim')
    """
    source, target, settings, table, fold, skip_russian, skip_english, write_dates = _arguments(
        source, target, protect, lexicon, fold, skip_russian, skip_english, dates
    )
    return _convert_text(
        text, source, target, settings, table, True, fold, skip_russian, write_dates=write_dates,
        skip_english=skip_english,
    )


def _arguments(source, target, protect, lexicon, fold, skip_russian, skip_english, write_dates) -> tuple:
    """The arguments of :func:`convert` and :func:`convert_detailed`, read:
    ``(source, target, settings, table, fold, skip_russian, skip_english,
    dates)``. Called by them alone, so that a warning points at the line that
    called them."""
    if source not in SCRIPTS and source != "auto":
        source = _orthography(
            source,
            f"unknown source script: {source!r}; expected one of {SCRIPTS} or 'auto'",
            stacklevel=3,
        )
    if target not in SCRIPTS:
        target = _orthography(
            target, f"unknown target script: {target!r}; expected one of {SCRIPTS}", stacklevel=3
        )
    return (
        source, target, _settings(protect), _lexicon(lexicon), _fold(fold), _skip_russian(skip_russian),
        _skip_english(skip_english), _dates(write_dates),
    )


def convert_detailed(
    text: str,
    source: str = "auto",
    target: str = LATIN_2026,
    *,
    protect=True,
    lexicon=True,
    fold=False,
    skip_russian=False,
    skip_english=False,
    dates=True,
) -> list:
    """:func:`convert`, a piece at a time, with how sure each piece is (0.8.0).

    The arguments are those of :func:`convert`. Returns a list of
    :class:`~akademtranslit.detailed.Word`, named tuples ``(start, end,
    source, result, confidence, reasons, alternatives)``, in order: each
    word, each protected span, and the text between them, so that the
    sources join to ``text`` and the results to ``convert(text, ...)`` with
    the same arguments. Empty text gives ``[]``.

    ``reasons`` are of :data:`~akademtranslit.detailed.REASONS`, in that
    order; ``confidence`` is ``"ambiguous"`` when one of them is
    (``closing-quote``, ``ts-split``, ``siya-tsiya``,
    ``ye-after-consonant``, ``foreign-letter-c-w``, and since 0.18.0
    ``code-or-abbreviation`` and ``name-with-ts``) and ``"certain"``
    otherwise; ``alternatives`` are the other forms ``result`` may have.
    The text between words is ``certain``, with no reasons. A word that the
    letters cannot tell is ambiguous even when it is right: the record says
    what the rules guessed, not that they guessed wrong.

    >>> words = convert_detailed("Obyekt va Botsvana", "latin_1995", "cyrillic")
    >>> [(w.source, w.result, w.confidence, w.reasons) for w in words]  # doctest: +NORMALIZE_WHITESPACE
    [('Obyekt', 'Объект', 'certain', ('lexicon',)), (' ', ' ', 'certain', ()),
     ('va', 'ва', 'certain', ()), (' ', ' ', 'certain', ()),
     ('Botsvana', 'Ботсвана', 'certain', ('proper-name',))]
    >>> "".join(w.result for w in words)
    'Объект ва Ботсвана'
    >>> [(w.result, w.reasons, w.alternatives) for w in convert_detailed("Obyektiv", "latin_1995", "cyrillic")]
    [('Объектив', ('lexicon',), ())]
    >>> convert_detailed("Operatsiya", "latin_1995", "cyrillic", lexicon=False)[0].alternatives
    ('Оператсия',)
    >>> word = convert_detailed("'bog'", "latin_1995", "cyrillic")[1]
    >>> word.source, word.result, word.reasons, word.alternatives
    ("bog'", "бог'", ('closing-quote',), ('боғ',))
    >>> [(w.source, w.result, w.reasons, w.alternatives) for w in convert_detailed("Цой, SH-200") if w.reasons]
    [('Цой', 'Soy', ('name-with-ts',), ('Tsoy',)), ('SH-200', 'Ş-200', ('code-or-abbreviation',), ('SH-200',))]
    """
    source, target, settings, table, fold, skip_russian, skip_english, write_dates = _arguments(
        source, target, protect, lexicon, fold, skip_russian, skip_english, dates
    )
    records: list = []
    _convert_text(
        text, source, target, settings, table, True, fold, skip_russian, records, write_dates, skip_english
    )
    return records


def _skip_russian(skip_russian) -> bool:
    """The ``skip_russian`` argument of :func:`convert` and :func:`to_latin`
    (0.8.0): ``True`` or ``False``."""
    if skip_russian is True or skip_russian is False:
        return skip_russian
    raise TypeError(f"skip_russian must be True or False, not {skip_russian!r}")


def _skip_english(skip_english) -> bool:
    """The ``skip_english`` argument of :func:`convert`,
    :func:`convert_detailed`, :func:`to_latin` and :func:`to_cyrillic`
    (0.11.0): ``True`` or ``False``."""
    if skip_english is True or skip_english is False:
        return skip_english
    raise TypeError(f"skip_english must be True or False, not {skip_english!r}")


def _convert_text(
    text: str,
    source: str,
    target: str,
    settings,
    table,
    keep_foreign: bool,
    fold: bool = False,
    skip_russian: bool = False,
    records=None,
    write_dates: bool = True,
    skip_english: bool = False,
    transforms=None,
    to_cyrillic_notes=_detailed.to_cyrillic_notes,
    before: str = "",
) -> str:
    """:func:`convert` with its arguments read: ``source`` is ``"auto"`` or
    one of :data:`SCRIPTS`, ``target`` one of them, ``settings`` a
    :class:`Protect` and ``table`` a :class:`~akademtranslit.lexicon.Lexicon`
    or ``None``. ``keep_foreign`` keeps a word with a letter that Uzbek Latin
    does not have (:func:`~akademtranslit.rules.foreign_word`: ``c``, ``w``,
    ``ó``...), read as Latin, as it is (0.5.0), and, when ``source`` is
    ``latin_1995``, a word with a letter the 1995 alphabet has not
    (:func:`~akademtranslit.rules.foreign_in_latin_1995`: ``ö ğ ş ç``, o with
    macron, o with caron, s with comma below; 0.9.0); :func:`validate` passes
    ``False``, and so suggests what it suggested before. ``fold`` runs
    :func:`fold_homoglyphs` on the text between the protected spans, and
    ``skip_russian`` keeps the passages of :func:`russian_spans` as they are
    when ``source`` is Cyrillic or ``"auto"`` (both 0.8.0); ``skip_english``
    keeps those of :func:`english_spans` from any source (0.11.0), after the
    Russian ones: what is in both is Russian. ``records``, a
    list or ``None``, gets the :class:`Word` records of
    :func:`convert_detailed`, whose results join to the output (0.8.0).
    ``write_dates``, the ``dates`` argument of :func:`convert`, runs
    :func:`~akademtranslit.rules.dates` on each converted piece (0.9.0:
    ``False`` does not). ``transforms``, orthography -> :func:`_steps` of it,
    and ``to_cyrillic_notes`` are given by :mod:`akademtranslit.documents`,
    which converts many short texts and keeps what they give for a word
    (0.11.0). ``before`` is the end of what comes before ``text``, which
    :mod:`akademtranslit.checks` gives for one word
    (:func:`~akademtranslit.rules.technical_abbreviation`; 0.12.0)."""
    if not text:
        return text

    # Protected spans are cut out first and put back unchanged; only the text
    # between them is converted, and only it decides the orthography. It is
    # composed (NFC) first, so a letter typed as a base and a combining mark
    # (O and U+0308) is read as the one letter (Ö); with fold, a word of both
    # alphabets is then written in one (0.8.0). Russian passages are cut out
    # like protected spans with skip_russian (0.8.0), and English ones with
    # skip_english (0.11.0).
    spans = _spans(text, settings)
    if skip_russian and source in (CYRILLIC, "auto"):
        spans = _without_passages(spans, russian_spans(text), RUSSIAN)
    if skip_english:
        spans = _without_passages(spans, english_spans(text), ENGLISH)
    pieces = [
        (text[a:b], kind)
        if kind is not None
        else (_unprotected(text[a:b], fold, text[max(a - _REACH, 0):a] if a else before), None)
        for a, b, kind in spans
    ]
    if source == "auto":
        sources = _auto_sources([piece for piece, kind in pieces if kind is None], target)
        source_of = sources.__getitem__
    else:

        def source_of(word: str) -> str:
            return source

    if transforms is None:
        transforms = {script: _steps(script, target, table) for script in SCRIPTS}
    to_cyrillic = target == CYRILLIC
    # The official names of the table, before its stems and the rules (0.8.0).
    names = to_cyrillic and table is not None and bool(table.names)
    # A quote that closes a word after o or g, from Latin and auto (0.8.0);
    # to Cyrillic, a closing ʻ or ʼ is written by the mark that opens the
    # word (0.9.0).
    closing = source != CYRILLIC
    closing_marks = closing and to_cyrillic
    # Read from latin_1995 (not auto), a word with a letter the 1995 alphabet has
    # not -- ö ğ ş ç and their other forms -- is foreign too (0.9.0).
    not_1995 = source == LATIN_1995

    def _foreign(word: str, script: str) -> bool:
        """True if ``word``, read in ``script``, comes out as it is: it is
        read as Latin and is foreign (keep_foreign)."""
        if not keep_foreign or script == CYRILLIC:
            return False
        return foreign_word(word) or (not_1995 and foreign_in_latin_1995(word))

    def _word(match, numeral: bool, before: str) -> tuple:
        """``(output, ruled)``: the word converted, and whether the rules
        and the table wrote it (map_word), not one of the rules for whole
        words. ``before`` is the end of what comes before the piece."""
        word = match.group()
        script = source_of(word)
        technical = technical_abbreviation(word, script, match.string, match.end(), before)
        if technical is not None:
            # PDF, and PDFga: the abbreviation stays, the suffix is converted
            # (0.12.0), unless it has a letter Uzbek does not have. The 2026
            # alphabet has no ʻ: the mark of PNG'ga is ʼ there. Cyrillic has no
            # mark after iPhone and CRM (0.19.0).
            kept, suffix = technical
            if target == LATIN_2026:
                kept = kept.replace(TURNED_COMMA, TUTUQ)
            elif suffix and to_cyrillic and script != CYRILLIC:
                kept = kept_in_cyrillic(kept)
            if suffix and not _foreign(suffix, script):
                suffix = map_word(suffix, transforms[script])
            return kept + suffix, False
        # 50 Hz and 50 Гц, and kVt anywhere: a unit of the table (0.19.0). Most
        # words do not begin as a unit does.
        if word[:2] in UNIT_BEGINNINGS[script]:
            unit = unit_of_measurement(word, script, target, match.string, match.start(), before)
            if unit is not None:
                return unit[0] + (map_word(unit[1], transforms[script]) if unit[1] else ""), False
        # YTT, and YTTlar: the table has the abbreviation, the suffix is
        # converted (0.16.0). DXX may be a numeral: DXX yil.
        listed = None if numeral else uzbek_abbreviation(word, script, target)
        if listed is not None and not _foreign(word, script):
            abbreviation, suffix = listed
            return abbreviation + (map_word(suffix, transforms[script]) if suffix else ""), False
        if (script == CYRILLIC) != to_cyrillic:
            # The e of е-илова, e-ilova, read in the other script (0.4.0).
            lone_e = (E_PREFIX_TO_LATIN if script == CYRILLIC else E_PREFIX_TO_CYRILLIC).get(word)
            if lone_e is not None and e_prefix(match.string, match.end()):
                return lone_e, False
        if to_cyrillic and script != CYRILLIC:
            # The rules that need the whole word as it stands, and the text
            # around it: a Roman numeral (numeral, from _roman_numerals,
            # which sees the words beside it) stays as it is; so does one of
            # two letters or more, I, V and X only, before a suffix, which is
            # converted (0.5.0).
            if numeral:
                return word, False
            suffixed = roman_numeral_suffix(word)
            if suffixed is not None:
                return suffixed[0] + map_word(suffixed[1], transforms[script]), False
            if _foreign(word, script):
                return word, False
            # Any other abbreviation (0.16.0): AQSh'ga has no mark in
            # Cyrillic, and the TS of RTS is ТС.
            word = without_suffix_mark(word, script)
            converted = capitals_with_ts(word, map_word(word, transforms[script]), script, table)
            return month_soft_sign(word, converted), True
        if _foreign(word, script):
            # A word with c, w or another letter Uzbek does not have, read
            # as Latin, is not Uzbek (0.5.0); nor, read from latin_1995, one
            # with a letter the 1995 alphabet has not (0.9.0).
            return word, False
        return map_word(word, transforms[script]), True

    def _piece(piece: str, before: str, segments=None) -> str:
        # map_word canonicalises the marks even when there are no steps, which
        # is what makes a same-script conversion a normalising pass rather
        # than a no-op. Then dates: the separator after the number of a year
        # or a day of the month, as the target writes it, before a word read
        # in the other script; crossed holds where those words start in out.
        # segments, a list or None, gets each word for convert_detailed.
        # mark, if not None, is the closing quote of the word before as
        # Cyrillic writes it: the first character of the text after it.
        out = []
        crossed = set()
        size = last = 0
        mark = None
        closes = _closing_quotes(piece)
        matches = list(_words(piece, closing=closing))
        numerals = _roman_numerals(piece, matches) if to_cyrillic else set()
        named = _proper_names(piece, matches, table, source_of) if names else {}
        for index, match in enumerate(matches):
            between = piece[last:match.start()]
            if mark is not None:
                between, mark = mark + between[1:], None
            ruled = False
            if index in named:
                cyrillic, rest = named[index]
                word = cyrillic + (map_word(rest, transforms[source_of(match.group())]) if rest else "")
            else:
                word, ruled = _word(match, index in numerals, before)
            if (source_of(match.group()) == CYRILLIC) != to_cyrillic:
                crossed.add(size + len(between))
            out += (between, word)
            size += len(between) + len(word)
            last = match.end()
            if segments is not None:
                segments.append((match, word, index in named, ruled))
            if closing_marks and last < len(piece) and closes(match.start(), last + 1):
                # The character before the word is the opening mark of a quote of one
                # word; a closing ʻ or ʼ of several words pairs only with the same ʻ or
                # ʼ (rules.QUOTE_PAIRS), which stays, as it does here (0.9.0).
                mark = cyrillic_closing_mark(piece[match.start() - 1], piece[last])
        tail = piece[last:]
        if mark is not None:
            tail = mark + tail[1:]
        out.append(tail)
        return dates("".join(out), target, crossed) if write_dates else "".join(out)

    # What comes before each piece, for a part beside a protected abbreviation: MP3/AB.
    befores = [before] + [piece[-_REACH:] for piece, _ in pieces]
    if records is None:
        return "".join(
            piece if kind is not None else _piece(piece, before) for (piece, kind), before in zip(pieces, befores)
        )

    # convert_detailed (0.8.0): the same conversion, a record for each word
    # and for the text between words, cut from the converted text.

    def _other_reading(word: str, script: str) -> str:
        """``word`` converted as one word read in ``script``, as _word's
        rules and table convert it: the reading of a closing quote as oʻ."""
        if _foreign(word, script):
            return word
        converted = map_word(word, transforms[script])
        return month_soft_sign(word, converted) if to_cyrillic and script != CYRILLIC else converted

    def _notes(match, named_: bool, ruled: bool, composed: str) -> tuple:
        """The reasons and the other forms of one word (see REASONS)."""
        word = match.group()
        script = source_of(word)
        reasons, alternatives = set(), []
        if fold and composed[match.start():match.end()] != word:
            reasons.add(_detailed.HOMOGLYPH_FOLDED)
        if named_:
            reasons.add(_detailed.PROPER_NAME)
        elif script != CYRILLIC:
            if _detailed.foreign_letter(word, match.string, match.start()):
                reasons.add(_detailed.FOREIGN_LETTER_C_W)
            if to_cyrillic and ruled:
                word = without_suffix_mark(word, script)
                more, alternatives = to_cyrillic_notes(word, script, table)
                reasons |= more
                if _detailed.TS_SPLIT in more:
                    # The other form of РТС, which capitals_with_ts wrote, is РЦ (0.16.0).
                    alternatives = [_other_reading(word, script), *alternatives]
        elif not to_cyrillic and _detailed.soft_sign_lost(word):
            reasons.add(_detailed.SOFT_SIGN_LOST)
        return reasons, alternatives

    def _piece_records(a: int, b: int, piece: str, converted: str, segments: list) -> list:
        """The records of the piece ``text[a:b]``, read as ``piece`` (NFC,
        folded) and converted to ``converted``, with ``segments`` from
        _piece: ``[start, end, result, reasons, alternatives]`` in ``piece``,
        then joined where NFC changed the text so that each starts and ends
        where ``text`` can be cut."""
        composed = unicodedata.normalize("NFC", text[a:b]) if fold else piece
        closes = _closing_quotes(piece)
        local = []
        last = size = 0
        for match, word, named_, ruled in segments:
            start, end = match.start(), match.end()
            if start > last:
                local.append([last, start, converted[size:size + start - last], set(), []])
                size += start - last
            reasons, alternatives = _notes(match, named_, ruled, composed)
            local.append([start, end, converted[size:size + len(word)], reasons, alternatives])
            size += len(word)
            last = end
            if closing and end < len(piece) and closes(start, end + 1):
                # The closing mark goes with the word: its other reading is oʻ or gʻ.
                # The other forms end in the mark as the result writes it (to
                # Cyrillic, by the mark that opens the word; 0.9.0).
                mark = piece[end]
                record = local[-1]
                record[1] += 1
                record[2] += converted[size]
                record[4] = [other + converted[size] for other in record[4]]
                record[4].insert(0, _other_reading(match.group() + mark, source_of(match.group())))
                record[3].add(_detailed.CLOSING_QUOTE)
                size += 1
                last = end + 1
            elif source_of(match.group()) != CYRILLIC:
                reach = None
                if word != match.group() and not named_:
                    reach = _detailed.code_or_abbreviation(piece, start, text[a - 1:a] if a else "", text[b:b + 1])
                if reach is not None:
                    # SH-200, one record: the letters may be the code of a model,
                    # which stays, or an abbreviation (0.18.0).
                    record = local[-1]
                    record[1] = reach
                    record[2] += converted[size:size + reach - end]
                    record[3].add(_detailed.CODE_OR_ABBREVIATION)
                    record[4].append(composed[start:reach])
                    size += reach - end
                    last = reach
            elif not to_cyrillic and _detailed.name_with_ts(match.group(), piece[end:end + 1]) and word[:1] == "S":
                # Цой, Tsoy in the documents of some; with the dot of an initial (0.18.0).
                record = local[-1]
                record[3].add(_detailed.NAME_WITH_TS)
                record[4].append(("TS" if len(word) > 1 and word.isupper() else "Ts") + word[1:])
                if end - start == 1:
                    record[1] += 1
                    record[2] += "."
                    record[4][-1] += "."
                    size += 1
                    last = end + 1
        if last < len(piece):
            local.append([last, len(piece), converted[size:], set(), []])
        return _detailed.joined(local, _detailed.nfc_bounds(text[a:b], piece), text, a)

    out = []
    for (a, b, kind), (piece, _), before in zip(spans, pieces, befores):
        if kind is None:
            segments: list = []
            converted = _piece(piece, before, segments)
            records += _piece_records(a, b, piece, converted, segments)
        else:
            converted = piece
            records += _detailed.kept(text, a, b, _SKIPPED.get(kind))
        out.append(converted)
    return "".join(out)


def to_latin(
    text: str, variant: str = LATIN_2026, *, protect=True, fold=False, skip_russian=False, skip_english=False,
    dates=True,
) -> str:
    """Convert ``text`` to Latin, in ``variant`` (default: the 2026 alphabet).

    Accepts Cyrillic or either Latin orthography as input, so it doubles as the
    1995 -> 2026 migration function. ``variant`` may also be a language tag
    for a Latin orthography (``uz-Latn-1995``, ``uz-Latn-2026``). ``protect``,
    ``fold`` and ``skip_russian`` (both 0.8.0), ``dates`` (0.9.0) and
    ``skip_english`` (0.11.0) are as for :func:`convert`.

    >>> to_latin("Мирзо Улуғбек")
    'Mirzo Uluğbek'
    >>> to_latin("Мирзо Улуғбек", variant="latin_1995")
    'Mirzo Ulugʻbek'
    >>> to_latin("Ulugʻbek", variant="latin_2026")
    'Uluğbek'
    """
    if variant not in (LATIN_1995, LATIN_2026):
        unknown = f"unknown Latin variant: {variant!r}; expected {LATIN_1995!r} or {LATIN_2026!r}"
        if variant in SCRIPTS:
            raise ValueError(unknown)
        script = _orthography(variant, unknown, stacklevel=2)
        if script not in (LATIN_1995, LATIN_2026):
            raise ValueError(
                f"{variant!r} names {script!r}, not a Latin orthography; "
                f"expected {LATIN_1995!r} or {LATIN_2026!r}, or a tag for one of them"
            )
        variant = script
    return convert(
        text, source="auto", target=variant, protect=protect, fold=fold, skip_russian=skip_russian,
        skip_english=skip_english, dates=dates,
    )


def to_cyrillic(text: str, *, protect=True, lexicon=True, fold=False, skip_english=False, dates=True) -> str:
    """Convert ``text`` to Cyrillic from either Latin orthography.

    ``lexicon`` is as for :func:`convert`: ``True`` (the default) uses the
    table of stems the letters cannot tell, ``False`` the rules alone.
    ``protect``, ``fold`` (0.8.0), ``dates`` (0.9.0) and ``skip_english``
    (0.11.0) are as for :func:`convert` too.

    >>> to_cyrillic("Abu Rayhon Beruniy")
    'Абу Райҳон Беруний'
    >>> to_cyrillic("Qaşqadaryo")
    'Қашқадарё'
    >>> to_cyrillic("kompyuterlar"), to_cyrillic("kompyuterlar", lexicon=False)
    ('компьютерлар', 'компютерлар')
    """
    return convert(
        text, source="auto", target=CYRILLIC, protect=protect, lexicon=lexicon, fold=fold, skip_english=skip_english,
        dates=dates,
    )


_NO_MARKS = str.maketrans("", "", "".join(APOSTROPHE_VARIANTS))
_ASCII_CAPITALS = {letter: forms for letter, *forms in ASCII_CAPITALS}


def convert_name(name: str, source: str = "auto", target: str = LATIN_2026) -> str:
    """Convert the name of a person, which is not read as a text is (0.12.0).

    ``source`` and ``target`` are those of :func:`convert`, and so are the
    letters and their case. The differences are these:

    * An ``E`` that begins a word is ``Е`` in Cyrillic when the word begins
      as a Russian name of a closed list
      (:data:`~akademtranslit.tables.RUSSIAN_E_NAMES`), and ``Э`` otherwise.
      Such a beginning is spelled as in Russian (``Eltsin`` -> ``Ельцин``).
    * The ``ь`` of a Russian name is written in Cyrillic (0.13.0) before
      ``-yev``, ``-yeva``, ``-yevich`` and ``-yevna`` after a consonant
      (``Vasilyeva`` -> ``Васильева``), before ``-yov`` and ``-yova`` after
      ``v`` and ``b`` (``Solovyov``), in ``-lsk-`` (``Belskiy``), and in the
      names of a closed list (``Igor``, ``Olga``, ``Tatyana``, ``Kuzmin``;
      :data:`~akademtranslit.tables.RUSSIAN_NAMES` and the two after it).
    * The names of :data:`~akademtranslit.tables.KNOWN_NAMES`, places and
      people, are written as that list has them, in any case and with Uzbek
      suffixes (``Albert`` -> ``Альберт``, ``Nyu-York`` -> ``Нью-Йорк``;
      0.15.0).
    * ``PhD``, ``DSc``, ``MD`` and ``MBA`` stay as they are (0.13.0).
    * A mark (``ʻ ʼ '`` and the other apostrophes) before a word is dropped,
      with the one that closes a quote around that word; one inside a word
      stays.
    * The table of stems and official names (``lexicon``) is not used, nor the
      list of technical abbreviations and names: ``RAM`` is a name here.
    * One letter is an initial, never a Roman numeral. Two letters or more
      of ``I``, ``V`` and ``X`` are a numeral as before (``Karimov II``),
      while ``LI`` and ``DI`` are names.
    * Nothing is protected, no passage is skipped, and dates are not looked for.

    >>> convert_name("Elena Egorova", target="cyrillic")
    'Елена Егорова'
    >>> convert_name("ʻAli Karimov I", target="cyrillic")
    'Али Каримов И'
    >>> convert_name("Tatyana Grigoryevna", target="cyrillic"), convert_name("Karimov I, PhD", target="cyrillic")
    ('Татьяна Григорьевна', 'Каримов И, PhD')
    >>> convert_name("Eshmatov Sh. Oʻ.", target="cyrillic"), convert_name("Эшматов Ш. Ў.")
    ('Эшматов Ш. Ў.', 'Eşmatov Ş. Ö.')

    It is a rule and does not guess: a ``ь`` that neither the rules nor the
    list know is not put back (``Ilyinskiy`` -> ``Илйинский``), a name with a
    letter Uzbek does not have stays as it is (``Victor``), and the initial
    ``E.`` is ``Э.``. It does not replace the spelling in a passport.
    """
    source, target = _arguments(source, target, False, False, False, False, False, False)[:2]
    text = unicodedata.normalize("NFC", name)
    sources = _auto_sources([text], target) if source == "auto" else {}
    transforms = {script: _steps(script, target, None, name_word_to_cyrillic) for script in SCRIPTS}
    to_cyrillic = target == CYRILLIC
    words = list(name_words(text, source != CYRILLIC))
    known: dict = {}
    if to_cyrillic:
        # Marsel, Nyu-York: the names that a table has whole (0.15.0).
        matches = [match for _, match in words if match is not None]
        known = _proper_names(text, matches, _known_names(), lambda word: sources.get(word, source))

    def _word(index: int, word: str) -> str:
        script = sources.get(word, source)
        if index in known:
            cyrillic, rest = known[index]
            return cyrillic + (map_word(rest, transforms[script]) if rest else "")
        if script == CYRILLIC:
            return map_word(word, transforms[script])
        kept = (name_degree(word) or name_numeral(word)) if to_cyrillic else None
        if kept is not None:
            return kept[0] + map_word(kept[1], transforms[script])
        if foreign_word(word) or (source == LATIN_1995 and foreign_in_latin_1995(word)):
            return word
        converted = map_word(word, transforms[script])
        return name_soft_sign(word, converted) if to_cyrillic else converted

    return "".join(
        between + (_word(index, match.group()) if match is not None else "")
        for index, (between, match) in enumerate(words)
    )


def _ascii_capitals(text: str) -> str:
    """Write capital ``Ş`` and ``Ç`` by the characters around them in ``text``
    (see :data:`~akademtranslit.tables.ASCII_CAPITALS`)."""
    if not any(letter in text for letter in _ASCII_CAPITALS):
        return text
    out = []
    for i, ch in enumerate(text):
        forms = _ASCII_CAPITALS.get(ch)
        if forms is None:
            out.append(ch)
            continue
        beside_a_capital = text[i - 1:i].isupper() or text[i + 1:i + 2].isupper()
        out.append(forms[0] if beside_a_capital else forms[1])
    return "".join(out)


def to_ascii(text: str) -> str:
    """Write ``text`` in ASCII, for names and logins.

    A project scheme, not a passport standard, and deterministic:

    1. :func:`to_latin` converts the text to ``latin_1995``, keeping protected
       spans as they are, so ``McDonald`` keeps its case.
    2. :data:`~akademtranslit.tables.ASCII_SCHEME` writes ``oʻ`` and ``gʻ`` as
       ``o`` and ``g``, and any ``ş ç ğ ö`` left in the text as ``sh ch g o``
       (``G O`` for ``Ğ Ö``). Capital ``Ş`` and ``Ç`` are ``SH`` and ``CH``
       when the character before or after is a capital, ``Sh`` and ``Ch``
       otherwise (:data:`~akademtranslit.tables.ASCII_CAPITALS`). The tutuq
       belgisi and the other apostrophe marks are removed.
    3. A letter that Uzbek does not have is the ASCII letter that
       :func:`normalize` writes for it, in its own case (0.12.0; before, one
       that is not a letter and an accent was removed): ``é`` -> ``e``, ``ł``
       -> ``l``, ``ө`` -> ``o``, ``Ү`` -> ``U``. A letter that is in no table
       there -- of another script, a historic Cyrillic one -- is ``?``, so
       that the loss is seen. What is not a letter and not ASCII is removed.

    Case is kept; spaces, digits and ASCII punctuation stay. U+2011
    NON-BREAKING HYPHEN, which a date converted to Latin may have, is ``-``,
    and U+00A0 NO-BREAK SPACE is a space (NFKD), so a date's words do not run
    together:

    >>> to_ascii("1956\N{NO-BREAK SPACE}йил 22\N{NO-BREAK SPACE}сентябрь")
    '1956-yil 22-sentabr'

    >>> to_ascii("Чўлпон")
    'Cholpon'
    >>> to_ascii("Gʻafur Gʻulom")
    'Gafur Gulom'
    >>> to_ascii("Isʼhoq José")
    'Ishoq Jose'
    >>> to_ascii("Тошкент ŞAHAR")
    'Toshkent SHAHAR'
    >>> to_ascii("Нөкис, Үргенч"), to_ascii("Łódź 日本")
    ('Nokis, Urgench', 'Lodz ??')

    The table of step 2 changes only in a major release.
    """
    text = to_latin(text, variant=LATIN_1995)
    if not text:
        return text
    for letter, ascii_form in ASCII_SCHEME:
        text = text.replace(letter, ascii_form)
    text = _ascii_capitals(text)
    # Before NFKD, which makes U+2011 U+2010 HYPHEN, not ASCII.
    text = text.replace("\N{NON-BREAKING HYPHEN}", "-")
    return ascii_letters(text.translate(_NO_MARKS))

"""Context-dependent transliteration rules and the word-level engine.

The tables in :mod:`akademtranslit.tables` cover characters whose reading never
changes. This module covers the ones that do, plus the machinery that applies
both: tokenisation, greedy longest-match rewriting, and case restoration.

Seven positional rules are implemented:

``е``
    Read ``ye`` at the start of a word and after a vowel or a soft/hard sign
    (Ер -> Yer, поезд -> poyezd), ``e`` otherwise (тезда -> tezda).

``e``
    The Latin -> Cyrillic side. ``ye`` is always ``е``. A bare ``e`` is ``э``
    at the start of a word (ekran -> экран) and after a vowel (poeziya ->
    поэзия, aeroport -> аэропорт), except before ``v`` (Aliev -> Алиев, so a
    surname romanized the Russian way keeps its Cyrillic form); ``е``
    everywhere else (tezda -> тезда).

``ц``
    Read ``ts`` after a vowel (милиция -> militsiya) and ``s`` otherwise --
    word-initially or after a consonant (цирк -> sirk, функция -> funksiya).
    A heuristic, not a bijection: ц occurs only in loanwords and their spelling
    is genuinely inconsistent. See "Known lossy mappings" in docs/limits.md.

``ts``
    The Latin -> Cyrillic side of the same letter. ``ts`` is ц in loanwords
    (operatsiya -> операция, leykotsit -> лейкоцит) but т + с where a stem
    ending in t meets an Uzbek suffix beginning with s (ketsa -> кетса,
    ketsaydi -> кетсайди, yigitsan -> йигитсан, hayotsiz -> ҳаётсиз, otsimon
    -> отсимон, rahatsizlantiradi -> раҳатсизлантиради, avtomatsoz ->
    автоматсоз), and т + ш where the s opens the ``sh`` digraph
    (adabiyotshunos -> адабиётшунос). Decided from the shape of the whole word
    and a short list of loanwords; :func:`_ts_splits` lists the checks in
    order.

``с`` before ``ҳ``
    Written ``sʼh`` in ``latin_1995`` so it is not misread as the ``sh``
    digraph (исҳоқ -> isʼhoq, not ishoq). In ``latin_2026`` the separator is
    unnecessary, because ``ş`` carries the digraph's sound.

``ъ``
    Dropped after a consonant before ``е ё ю я`` (объект -> obyekt, съёмка ->
    syomka) and after ``ў`` (мўъжиза -> moʻjiza); the tutuq belgisi ``ʼ``
    everywhere else (маъно -> maʼno, санъат -> sanʼat). Not reversible: the
    Latin side has nothing to restore it from.

``ь``
    Read ``y`` before ``о`` (бульон -> bulyon, павильон -> pavilyon) and
    dropped everywhere else (альбом -> albom). Not reversible: bulyon comes
    back as булён.

More rules look at the whole word, or at the text around it (0.3.2):

``ц`` at the end of a word
    Read ``s`` at the end of a word and where only Uzbek suffixes follow it
    (марганец -> marganes, шприц -> shpris, ненецлар -> neneslar, шприцни ->
    shprisni), whatever comes before it: :func:`convert_cyrillic_word`. Not
    reversible: marganes comes back as марганес.

Month names
    ``сентябр`` and ``октябр`` are read ``sentabr`` and ``oktabr``, with any
    suffix (сентябрда -> sentabrda): :func:`convert_cyrillic_word`. The other
    direction writes я again (sentabr, sentyabr -> сентябр), and a month name
    standing alone gets the ``ь`` the Latin side has nothing to restore it
    from (yanvar -> январь, iyun -> июнь); with a suffix it has none (yanvarda
    -> январда): :func:`month_soft_sign`.

Roman numerals
    A word that is a Roman numeral in capitals stays as it is when Latin is
    converted to Cyrillic (XIX asr -> XIX аср). One I, V or X is a numeral
    only in context -- before a word such as asr or jahon (V asr -> V аср,
    V-asr -> V-аср), after a name (Pyotr I -> Пётр I), or in a series with
    a numeral (V–VI asrlar -> V–VI асрлар), but never before harf or tovush
    -- and a letter otherwise (V harfi -> В ҳарфи, V va X -> В ва Х,
    I. Boʻriyev -> И. Бўриев); one L, C, D or M is always a letter
    (D guruhi -> Д гуруҳи): :func:`is_roman_numeral`.

Dates
    Cyrillic writes no hyphen after the number of a year or of a day of the
    month (1956 йил 22 сентябрь, the 1956 rules), Latin writes one
    (1956-yil 22-sentabr): :func:`dates` writes the separator as the target
    does, after the words are converted, when the word after the number
    comes from the other script. Within one script it stays as written.

Two more come from the official spelling dictionary (0.4.0):

``е-`` (electronic)
    A lone ``е`` before a hyphen and a letter is the ``e`` of ``e-ilova``,
    ``e-imzo``, in both directions (е-илова <-> e-ilova; not ye-ilova,
    э-илова): :func:`e_prefix`, which :func:`~akademtranslit.convert`
    applies, since it needs the text after the word.

``мавқе`` with the third-person possessive
    The spelling rules add it to ``parvo``, ``avzo``, ``obroʻ`` and ``mavqe``
    as ``-yi``. Cyrillic writes парвойи, авзойи, обрўйи with й, which the
    letters above read as y, but мавқеи without it: a word that begins with
    мавқеи is ``mavqeyi`` (мавқеини -> mavqeyini) in
    :func:`convert_cyrillic_word`, and one that begins with ``mavqeyi`` is
    мавқеи in :func:`latin_1995_word_to_cyrillic`. мавқе and мавқени (the
    accusative) have no possessive and stay mavqe, mavqeni.
"""

from __future__ import annotations

import re
import unicodedata

from .detection import _is_latin_letter
from .tables import (
    APOSTROPHE_VARIANTS,
    CYRILLIC,
    CYRILLIC_FIRST,
    CYRILLIC_LAST,
    CYRILLIC_TO_LATIN_1995,
    CYRILLIC_VOWELS,
    DEGREES,
    KEPT_ABBREVIATIONS,
    KEPT_WORDS,
    LATIN_1995,
    LATIN_1995_ALPHABET,
    LATIN_1995_TO_2026_STEPS,
    LATIN_1995_TO_CYRILLIC,
    LATIN_2026,
    LATIN_2026_ALPHABET,
    LATIN_2026_INPUT_ALIASES,
    LATIN_2026_TO_1995_STEPS,
    LATIN_VOWELS,
    MIXED_CASE_NAMES,
    RUSSIAN_BEGINNINGS,
    RUSSIAN_E_NAMES,
    RUSSIAN_E_SPELLINGS,
    RUSSIAN_NAMES,
    RUSSIAN_SOFT_NAMES,
    TECHNICAL_ABBREVIATIONS,
    TECHNICAL_NAMES,
    TS_LOANWORD_STEMS,
    TS_SHORT_WORDS,
    TURNED_COMMA,
    TUTUQ,
    UNITS,
    UNITS_BESIDE_A_NUMBER,
    UZBEK_ABBREVIATIONS,
)

# --- tokenisation ------------------------------------------------------------

_APOS_CLASS = "[" + re.escape("".join(APOSTROPHE_VARIANTS)) + "]"

# A run is a run of letters, optionally joined by apostrophe-like marks, and
# optionally ending in one -- but only after ``o`` or ``g``, so that a closing
# quote in 'salom' is not swallowed while the real letter in togʻ is kept.
# After ``o`` or ``g`` two marks join too, the turned comma and the tutuq
# belgisi: ``mo''jiza`` is ``moʻʼjiza`` (0.6.1). ʻ ʼ ʹ are letters to Unicode
# (category Lm), so a run may also begin with them, and end with them after
# any letter: the word is the run without the quote marks around it
# (_word_span, 0.6.1).
_WORD_RE = re.compile(
    r"[^\W\d_]+(?:(?:(?<=[oOgG])" + _APOS_CLASS + "{2}|" + _APOS_CLASS + r")[^\W\d_]+)*"
    r"(?:(?<=[oOgG])" + _APOS_CLASS + r")?",
    re.UNICODE,
)

# The runs of 0.6.0, one mark between letters, for normalize() (_map_runs).
_RUN_0_6_0_RE = re.compile(
    r"[^\W\d_]+(?:" + _APOS_CLASS + r"[^\W\d_]+)*(?:(?<=[oOgG])" + _APOS_CLASS + r")?",
    re.UNICODE,
)

_MARKS = frozenset(APOSTROPHE_VARIANTS)

# Matches any text: a match of it on the span of a word is a match object of
# the word (see _words).
_SPAN_RE = re.compile(".+", re.DOTALL)


def _word_span(run: str) -> tuple:
    """Where the word is in ``run``, a run of :data:`_WORD_RE`: ``(start, end)``.

    An Uzbek word does not begin with the tutuq belgisi or ``ʻ``, so the marks
    before its first letter are quotes, not part of it (``ʼЕрʼ`` is ``ʼ`` +
    ``Ер`` + ``ʼ``). A mark after its last letter is part of it (``jamʼ``,
    ``boʻ``), except that as many as ``k`` of them, where ``k`` marks open the
    run, close the quote when each is the same character as the one that
    opens it, outermost first: ``ʼjamʼʼ`` is ``ʼ`` + ``jamʼ`` + ``ʼ``, while
    ``ʼЕрʻ`` is ``ʼ`` + ``Ерʻ`` and ``Ерʼ`` is one word. A run of marks only
    has no letter to begin: it is a word, the mark on its own, as before.
    """
    start = 0
    size = len(run)
    while start < size and run[start] in _MARKS:
        start += 1
    if start == size:
        return 0, size
    end = size
    while size - end < start and end - 1 > start and run[end - 1] == run[size - end]:
        end -= 1
    return start, end


#: The marks that open and close a quote around a word (0.8.0): ``'``
#: U+0027, ``‘`` U+2018, ``’`` U+2019, ``ʻ`` U+02BB, ``ʼ`` U+02BC and the
#: grave accent U+0060 -- six of
#: :data:`~akademtranslit.tables.APOSTROPHE_VARIANTS`, not ``´`` U+00B4 or
#: ``ʹ`` U+02B9.
QUOTE_MARKS = frozenset("'\u2018\u2019\u02bb\u02bc`")

#: The quotes that close a quote each of :data:`QUOTE_MARKS` opens (0.9.0):
#: ``'`` by ``'`` or ``’``, ``‘`` by ``’`` or ``'``, ``’`` by ``’``, the
#: grave accent by itself or ``'``, ``ʻ`` by ``ʻ`` and ``ʼ`` by ``ʼ``.
QUOTE_PAIRS = {
    "'": "'\u2019",
    "\u2018": "\u2019'",
    "\u2019": "\u2019",
    "`": "`'",
    "\u02bb": "\u02bb",
    "\u02bc": "\u02bc",
}

# A quote mark, as a pattern; the categories of what may come before a quote
# that opens, besides a space: an opening bracket (Ps) and an opening
# quotation mark (Pi, 0.9.0: «'Sogʻ boʻling' dedi»).
_QUOTE_MARK_RE = re.compile("[" + re.escape("".join(sorted(QUOTE_MARKS))) + "]")
_OPENING_CATEGORIES = frozenset(("Ps", "Pi"))


def _closing_quote(text: str, start: int, end: int, pos: int = 0, endpos=None) -> bool:
    """True if the last character of the word ``text[start:end]`` is a quote
    that closes, not the mark of ``oʻ`` or ``gʻ`` (0.8.0; paired on its line
    since 0.9.0).

    It is one of :data:`QUOTE_MARKS`, after ``o``, ``O``, ``g`` or ``G``;
    after it comes the end of the line, a space, or punctuation (a character
    of a Unicode category ``P``) that is not one of the apostrophe marks
    (:data:`~akademtranslit.tables.APOSTROPHE_VARIANTS`); and it closes the
    quote that a quote mark opens before it on its line, as
    :func:`_closers` pairs them: ``'Yaxshi boʻling' dedi`` is ``'`` +
    ``Yaxshi boʻling`` + ``'``, while in ``'Sogʻ boʻl' dedi`` the ``'``
    after ``l`` closes the quote, and ``Sogʻ`` keeps its ``gʻ``.

    The text is ``text[pos:endpos]``: its edges are the start and the end of
    a line, as ``\\n`` is. ``'ma'no'`` is ``'`` + ``ma'no`` + ``'``; ``bog'``
    (no quote before it), ``'bog''`` (a mark after it) and ``'yo'q'`` (the
    mark is not after ``o`` or ``g``) are as before. To ask about many words
    of one text, :func:`_closing_quotes` pairs its quotes once.
    """
    return _closing_quotes(text, pos, endpos)(start, end)


def _closing_quotes(text: str, pos: int = 0, endpos=None):
    """:func:`_closing_quote` for the words of ``text[pos:endpos]``: a
    function of ``(start, end)``. The quotes of the text are paired the first
    time a word may end in one, and once (0.9.0)."""
    if endpos is None:
        endpos = len(text)
    found = None

    def closes(start: int, end: int) -> bool:
        nonlocal found
        if end - start < 2 or text[end - 1] not in QUOTE_MARKS or text[end - 2] not in "oOgG":
            return False
        if found is None:
            found = _closers(text, pos, endpos)
        return end - 1 in found

    return closes


def _is_letter(ch: str) -> bool:
    """A letter that is not one of the apostrophe marks (``ʻ``, ``ʼ`` and
    ``ʹ`` are letters to Unicode)."""
    return ch.isalpha() and ch not in _MARKS


def _can_close(text: str, mark: int, end: int) -> bool:
    """True if what follows the quote mark at ``mark`` lets it close a quote
    (0.8.0): ``end``, the end of its line, a space, or punctuation that is
    not one of the apostrophe marks."""
    if mark + 1 >= end:
        return True
    after = text[mark + 1]
    return after not in _MARKS and (after.isspace() or unicodedata.category(after).startswith("P"))


def _closers(text: str, pos: int, endpos: int) -> set:
    """The offsets of the quotes that close a quote in ``text[pos:endpos]``
    after ``o`` or ``g`` (0.9.0), each line on its own: a line ends at
    ``\\n`` and at the edges of the text. Linear in its length.

    A quote mark of :data:`QUOTE_MARKS` that a letter follows, and no letter
    comes before, is at the start of a word; it opens a quote when the start
    of the line, a space, an opening bracket (``Ps``) or an opening quotation
    mark (``Pi``) comes before it. The quote is looked for up to the next
    mark at the start of a word, or the end of the line (:func:`_closer`)."""
    found = set()
    marks = [match.start() for match in _QUOTE_MARK_RE.finditer(text, pos, endpos)]
    count = len(marks)
    i = 0
    while i < count:
        start = max(pos, text.rfind("\n", pos, marks[i]) + 1)
        end = text.find("\n", marks[i], endpos)
        if end < 0:
            end = endpos
        j = i
        while j < count and marks[j] < end:
            j += 1
        line = marks[i:j]
        starts = [
            k for k in line
            if k + 1 < end and _is_letter(text[k + 1]) and (k == start or not _is_letter(text[k - 1]))
        ]
        for n, opening in enumerate(starts):
            if opening > start:
                before = text[opening - 1]
                if not (before.isspace() or unicodedata.category(before) in _OPENING_CATEGORIES):
                    continue  # no quote opens here, but the quote before ends at it
            stop = starts[n + 1] if n + 1 < len(starts) else end
            closer = _closer(text, opening, stop, end, line)
            if closer is not None:
                found.add(closer)
        i = j
    return found


def _closer(text: str, opening: int, stop: int, end: int, marks: list):
    """The offset of the quote after ``o`` or ``g`` that closes the quote
    opened at ``opening``, looked for in ``text[opening:stop]`` on a line
    that ends at ``end``, or ``None``; ``marks`` are the offsets of the
    quote marks of the line (0.9.0).

    A mark at least one character after the opening one, after no space,
    and that may close (:func:`_can_close`) is

    * after ``o``, ``O``, ``g`` or ``G``, a letter's mark or a closing quote
      -- except that the same ``ʻ`` or ``ʼ`` as opens the quote, at the end
      of its first word, is the quote that closes it, as 0.6.1 reads it
      (:func:`_word_span`: ``ʻbogʻ`` is ``ʻ`` + ``bog`` + ``ʻ``), and the
      search ends;
    * after anything else, a closing quote when it pairs with the opening
      one (:data:`QUOTE_PAIRS`): it closes the quote, and the marks after
      ``o`` or ``g`` before it are letters'.

    With no such closing quote, the last of those after ``o`` or ``g`` that
    pairs with the opening mark closes it, and the others are letters'; with
    none that pairs, the one at the end of the first word closes it,
    whichever mark it is (0.8.0: ``'bogʻ dedi``); otherwise none does.
    """
    k = opening + 1
    while k < stop and (_is_letter(text[k]) or (text[k] in _MARKS and k + 1 < stop and _is_letter(text[k + 1]))):
        k += 1
    first_end = k
    pairs = QUOTE_PAIRS[text[opening]]
    either = []
    index = _first_above(marks, opening + 1)
    while index < len(marks) and marks[index] < stop:
        mark = marks[index]
        index += 1
        if text[mark - 1].isspace() or not _can_close(text, mark, end):
            continue
        if text[mark - 1] in "oOgG":
            if mark == first_end and text[mark] == text[opening] and text[mark] in _LETTER_MARKS:
                return mark
            either.append(mark)
        elif text[mark] in pairs:
            return None
    paired = [mark for mark in either if text[mark] in pairs]
    if paired:
        return paired[-1]
    if either and either[0] == first_end:
        return either[0]
    return None


def _first_above(numbers: list, value: int) -> int:
    """The index of the first of ``numbers``, in order, greater than ``value``."""
    low, high = 0, len(numbers)
    while low < high:
        middle = (low + high) // 2
        if numbers[middle] <= value:
            low = middle + 1
        else:
            high = middle
    return low


#: How Cyrillic writes a quote that closes a word (0.9.0), when it is ``ʻ``
#: U+02BB or ``ʼ`` U+02BC, which are no letter's marks in Cyrillic: by the
#: mark that opens the word. After ``ʻ`` or ``ʼ`` it stays as it is (the
#: same mark around a word is a quote since 0.6.1).
CYRILLIC_CLOSING_MARKS = {
    "'": "'",
    "`": "`",
    "\u2018": "\u2019",
    "\u2019": "\u2019",
}
_LETTER_MARKS = frozenset("\u02bb\u02bc")


def cyrillic_closing_mark(opening: str, closing: str) -> str:
    """The quote ``closing``, which :func:`_closing_quote` read as closing a
    word that ``opening`` opens, as Cyrillic writes it (0.9.0): ``'bogʻ``
    -> ``'бог'``, ``‘maʼnoʻ`` -> ``‘маъно’``. A ``closing`` other than
    ``ʻ`` and ``ʼ`` stays as it is, and so does one after ``ʻ`` or ``ʼ``
    (:data:`CYRILLIC_CLOSING_MARKS`)."""
    if closing not in _LETTER_MARKS:
        return closing
    return CYRILLIC_CLOSING_MARKS.get(opening, closing)


def _words(text: str, pos: int = 0, endpos=None, closing: bool = False):
    """The words of ``text[pos:endpos]``, in order, as match objects whose
    ``group()``, ``start()``, ``end()`` and ``string`` are those of the word:
    each run of :data:`_WORD_RE` without the quote marks around it (see
    :func:`_word_span`). With ``closing``, a quote that closes the word
    after ``o`` or ``g`` is not part of it either (:func:`_closing_quote`,
    0.8.0): ``'ma'no'`` is ``ma'no``."""
    stop = len(text) if endpos is None else endpos
    closes = _closing_quotes(text, pos, stop) if closing else None
    for run in _WORD_RE.finditer(text, pos, stop):
        start, end = _word_span(run.group())
        start += run.start()
        end += run.start()
        if closing and closes(start, end):
            end -= 1
        if start == run.start() and end == run.end():
            yield run
        else:
            yield _SPAN_RE.match(text, start, end)


def _sub_words(text: str, func, quotes: bool = True, closing: bool = False) -> str:
    """``text`` with each word (see :func:`_words`) replaced by ``func(word)``;
    the quote marks around it are kept, or dropped with ``quotes=False``.
    ``closing`` is as for :func:`_words`."""
    closes = _closing_quotes(text) if closing else None

    def one(run) -> str:
        whole = run.group()
        start, end = _word_span(whole)
        if closing and closes(run.start() + start, run.start() + end):
            end -= 1
        word = func(whole[start:end])
        return whole[:start] + word + whole[end:] if quotes else word

    return _WORD_RE.sub(one, text)


# Marks that belong to a letter (oʻ, gʻ) versus the standalone tutuq belgisi.
# Input may spell either with any of the variants; this resolves which is which
# by looking at the preceding letter.
_TURNED_COMMA_AFTER = frozenset("og")


def canonicalize_marks(word_lower: str) -> str:
    """Rewrite every apostrophe variant to its canonical character.

    After ``o`` or ``g`` the mark is part of a letter and becomes
    :data:`~akademtranslit.tables.TURNED_COMMA`; anywhere else it is the tutuq
    belgisi and becomes :data:`~akademtranslit.tables.TUTUQ`.

    This is why ``o'zbek``, ``o’zbek`` and ``oʻzbek`` all read identically while
    ``ma'no`` still resolves to the tutuq belgisi in ``maʼno``. A second mark
    after ``o`` or ``g`` follows the turned comma, so it is the tutuq belgisi:
    ``mo''jiza`` is ``moʻʼjiza``.
    """
    out: list[str] = []
    for i, ch in enumerate(word_lower):
        if ch in APOSTROPHE_VARIANTS:
            prev = out[-1] if out else ""
            out.append(TURNED_COMMA if prev in _TURNED_COMMA_AFTER else TUTUQ)
        else:
            out.append(ch)
    return "".join(out)


# --- case --------------------------------------------------------------------

# The case of one character, as _case_mask writes it.
_UPPER = "U"
_LOWER = "L"
_NO_CASE = "-"


def _case_mask(word: str) -> str:
    """The case of each character of ``word``: ``U``, ``L`` or ``-`` (none).

    ``ʻ``, ``ʼ`` and digits have no case. One exception to a letter's own
    case: an ``h`` after a capital ``S`` or ``C`` is a capital if the word has
    another capital besides that ``S`` or ``C``. ``Sh`` and ``Ch`` are one
    letter in ``latin_1995``, so ``MChJ`` and ``AQSh`` are all caps, while
    ``Shahar`` -- and ``Sh``, which is s + h in ``latin_2026`` -- has an
    initial capital.
    """
    mask = []
    capitals = 0
    for ch in word:
        if ch.lower() == ch.upper():
            mask.append(_NO_CASE)
        elif ch.isupper():
            mask.append(_UPPER)
            capitals += 1
        else:
            mask.append(_LOWER)
    if capitals > 1:
        for i in range(1, len(word)):
            if word[i] == "h" and word[i - 1] in "SC":
                mask[i] = _UPPER
    return "".join(mask)


def _unit_starts(mask: str) -> list:
    """Where the letter units of a word start: at 0, at each capital that
    follows a lowercase letter (``Tosh|DU``), and at each lowercase letter that
    follows two or more capitals in a row (``AQSh|da``, ``Tosh|DU|ga``; not
    ``Shahar``). Characters without case between the two do not count, and
    stay with the letter before them (``Oʻz|MU``)."""
    starts = [0]
    previous = _NO_CASE
    capitals = 0  # capitals in a row up to here
    for i, case in enumerate(mask):
        if case == _NO_CASE:
            continue
        if case == _UPPER and previous == _LOWER:
            starts.append(i)
        elif case == _LOWER and capitals >= 2:
            starts.append(i)
        capitals = capitals + 1 if case == _UPPER else 0
        previous = case
    return starts


def _irregular(source: str) -> bool:
    """True if ``source``'s own case is not all lowercase, all caps or an
    initial capital: ``MChJ``, ``ShAHAR``, ``McDonald``."""
    cased = [ch.isupper() for ch in source if ch.lower() != ch.upper()]
    return any(cased[1:]) and not all(cased)


def _copy_case(source: str, result: str) -> str:
    """``result`` with the case of ``source``, position by position. A
    character without case takes the case of the letter before it, and is
    lowercase at the start."""
    out = []
    upper = False
    for ch, new in zip(source, result):
        if ch.lower() != ch.upper():
            upper = ch.isupper()
        out.append(new.upper() if upper else new.lower())
    return "".join(out)


def apply_case(source: str, result: str) -> str:
    """Restore ``source``'s casing onto ``result``.

    ``source`` is a word, or one letter unit of a word (see :func:`map_words`).
    So that a name in a sentence and the same name in a heading both come out
    right:

    * irregular case -- not all lowercase, not all caps and not an initial
      capital -- is copied letter by letter when ``result`` is as long as
      ``source``: ``MChJ`` and ``McDonald`` stay as they are in
      ``latin_1995``. A character without case takes the case of the letter
      before it;
    * otherwise, all caps in, all caps out -- ``ШОШИМОВА`` -> ``ŞOŞIMOVA``,
      never ``Şoşimova``;
    * initial capital in, initial capital out: the first character of
      ``result`` that has case is made a capital;
    * anything else lowercase.

    Length changes freely between input and output (``ш`` is one character,
    ``sh`` is two), so only output as long as the input takes the case
    position by position; any other output has it decided from the source and
    re-applied.

    Only letters that have case take part. ``ʻ`` and ``ʼ`` are letters to
    Unicode (category Lm) but have no case, so ``OʻZBEKISTON`` is all caps and
    gives ``ЎЗБЕКИСТОН``, not ``Ўзбекистон``. An ``h`` after a capital ``S``
    or ``C`` is a capital when ``source`` has another capital: ``Sh`` and
    ``Ch`` are one letter, so ``MChJ`` is all caps and gives ``MÇJ``, while
    ``Shahar``, and the unit ``Sh`` of ``TerSh``, have an initial capital.
    """
    return _apply_case(source, result, _case_mask(source))


def _apply_case(source: str, result: str, mask: str) -> str:
    cased = mask.replace(_NO_CASE, "")
    if not cased or not result:
        return result
    if len(result) == len(source) and _irregular(source):
        return _copy_case(source, result)
    if len(cased) > 1 and _LOWER not in cased:
        return result.upper()
    if cased[0] == _UPPER:
        # The first character with case, which need not be result[0] (0.6.1).
        for i, ch in enumerate(result):
            if ch.lower() != ch.upper():
                return result[:i] + ch.upper() + result[i + 1:]
    return result


def map_words(text: str, transform) -> str:
    """Apply ``transform`` to each word of ``text``, preserving everything else.

    ``transform`` receives the lowercased, mark-canonicalised word and returns
    its converted form; casing is restored afterwards with :func:`apply_case`.
    Case is kept per letter unit: a word is split where a lowercase letter is
    followed by a capital, and where two or more capitals are followed by a
    lowercase letter, and each unit is converted and cased on its own --
    ``ToshDU`` is ``Tosh`` + ``DU``, ``OʻzMU`` is ``Oʻz`` + ``MU`` and
    ``AQShda`` is ``AQSh`` + ``da``, so they give ``ToşDU``, ``ÖzMU`` and
    ``AQŞda``. Digits, punctuation and whitespace pass through
    untouched, and so do the quote marks around a word (0.6.1): ``ʼ`` and
    ``ʻ`` before its first letter, and as many of the same after its last
    (see :func:`_word_span`). It sees words only: URLs, DOIs and the other
    protected spans are cut out by :func:`~akademtranslit.convert` before it
    gets here (see :mod:`akademtranslit.protect`).
    """

    return _sub_words(text, lambda word: map_word(word, transform))


def map_words_by(text: str, transform_for) -> str:
    """:func:`map_words` with a transform chosen for each word.

    ``transform_for`` receives each word of ``text`` as it stands and returns
    the transform for it; :func:`~akademtranslit.convert` uses it to read each
    word in its own orthography when the source is ``"auto"``.
    """
    return _sub_words(text, lambda word: map_word(word, transform_for(word)))


def _map_runs(text: str, transform) -> str:
    """:func:`map_words` as 0.6.0 had it: each run of 0.6.0 is a word, the
    marks around it included. :func:`~akademtranslit.normalize` uses it,
    since its output does not change in a patch release."""
    return _RUN_0_6_0_RE.sub(lambda run: map_word(run.group(), transform), text)


def map_word(source: str, transform) -> str:
    """Apply ``transform`` to one word, as :func:`map_words` does to each."""
    lower = source.lower()
    if lower == source:
        return transform(canonicalize_marks(lower))
    mask = _case_mask(source)
    starts = _unit_starts(mask)
    if len(starts) == 1:
        return _apply_case(source, transform(canonicalize_marks(lower)), mask)
    # Each unit is cased by its own letters: the h of Ter|Sh has no other
    # capital beside it in Sh.
    ends = starts[1:] + [len(source)]
    return "".join(
        apply_case(source[a:b], transform(canonicalize_marks(source[a:b].lower())))
        for a, b in zip(starts, ends)
    )


# --- the orthography a word shows ---------------------------------------------

# The classes of word_class.
CYRILLIC_WORD = "C"
LATIN_2026_WORD = "N"
LATIN_1995_WORD = "O"
O_FORM_WORD = "D"
SH_CH_WORD = "W"
PLAIN_WORD = "-"

# Letters that only latin_2026 has: ş ç ğ ö, and s with comma below (U+0219),
# an input form of ş.
_LATIN_2026_LETTERS = frozenset("şçğö" "\u0219")

# The input forms of ö: o with macron (U+014D) and o with caron (U+01D2).
_O_FORMS = frozenset("\u014d\u01d2")

_OI = "o" + TURNED_COMMA
_GI = "g" + TURNED_COMMA


def word_class(word: str) -> str:
    """Which orthography one word shows, as one of six classes.

    The word is lowercased and its marks canonicalised; the first class that
    applies is the answer:

    ``"C"``
        a Cyrillic letter (U+0400-U+052F);
    ``"N"``
        one of ``ş ç ğ ö``, or s with comma below: ``latin_2026``;
    ``"O"``
        ``oʻ`` or ``gʻ``: ``latin_1995``;
    ``"D"``
        o with macron or o with caron, input forms of ``ö``: ``latin_2026``,
        but foreign names have them too, so they say little about a text;
    ``"W"``
        ``sh`` or ``ch``, which both Latin orthographies write, as one letter
        in ``latin_1995`` and as two in ``latin_2026``;
    ``"-"``
        none of these: the word is written the same in both.
    """
    word = canonicalize_marks(word.lower())
    if any(CYRILLIC_FIRST <= ord(ch) <= CYRILLIC_LAST for ch in word):
        return CYRILLIC_WORD
    if any(ch in _LATIN_2026_LETTERS for ch in word):
        return LATIN_2026_WORD
    if _OI in word or _GI in word:
        return LATIN_1995_WORD
    if any(ch in _O_FORMS for ch in word):
        return O_FORM_WORD
    if "sh" in word or "ch" in word:
        return SH_CH_WORD
    return PLAIN_WORD


# --- Cyrillic -> latin_1995 --------------------------------------------------

# For the ъ rule: the consonants it may follow, and the letters that begin with
# a y sound in Latin.
_CYRILLIC_CONSONANTS = frozenset("бвгджзйклмнпрстфхцчшщқғҳ")
_CYRILLIC_IOTATED = frozenset("еёюя")

# The month names whose я latin_1995 writes as a, and where the я is:
# сентябр -> sentabr, октябр -> oktabr, as the Katta lugʻat writes them.
_CYRILLIC_MONTHS_WITH_A = (("сентябр", 4), ("октябр", 3))

# мавқе with the third-person possessive, which Cyrillic writes without й and
# latin_1995 with y (мавқеи -> mavqeyi), and where the и is.
_CYRILLIC_MAVQE_YI = ("мавқеи", 5)

# What may follow a ц that is still read as at the end of a word: nothing, or
# Uzbek suffixes only -- the plural with a possessive, then a case ending, each
# if it is there. Each begins with a consonant. The Katta lugʻat writes
# ненецлар as neneslar.
_FINAL_TS_SUFFIXES_RE = re.compile(
    "(?:лар(?:и|им|инг|имиз|ингиз)?)?(?:нинг|ни|га|да|дан|даги|гача)?"
)


def cyrillic_word_to_latin_1995(word: str) -> str:
    """Convert one lowercase Cyrillic word to ``latin_1995``, by the
    positional rules of the module docstring, as 0.3.1 had them.

    :func:`~akademtranslit.normalize` reads Cyrillic with it, and so does code
    that builds its own search key from it: its output does not change in a
    patch release. :func:`~akademtranslit.convert` uses
    :func:`convert_cyrillic_word`, which reads some words as wholes.
    """
    return _cyrillic_word_to_latin_1995(word, False)


def convert_cyrillic_word(word: str) -> str:
    """Convert one lowercase Cyrillic word to ``latin_1995``, as
    :func:`~akademtranslit.convert` does: as :func:`cyrillic_word_to_latin_1995`,
    except that

    * the month names ``сентябр`` and ``октябр``, with any suffix, are
      ``sentabr`` and ``oktabr`` (сентябрь -> sentabr, октябрнинг ->
      oktabrning);
    * a ``ц`` at the end of the word, or followed by Uzbek suffixes only
      (``лар`` with a possessive, then a case ending), is ``s`` (марганец ->
      marganes, ненецлар -> neneslar, шприцни -> shprisni; not
      боцман, плацдарм, лицей: botsman, platsdarm, litsey);
    * the ``и`` of a word that begins with ``мавқеи`` is ``yi``, the
      third-person possessive (мавқеи -> mavqeyi, мавқеидан -> mavqeyidan;
      0.4.0).
    """
    return _cyrillic_word_to_latin_1995(word, True)


def _cyrillic_word_to_latin_1995(word: str, whole: bool) -> str:
    """The two above: ``whole`` adds the rules for whole words."""
    return "".join(_cyrillic_letters(word, whole))


def cyrillic_letters_to_latin_1995(word: str) -> list:
    """What :func:`convert_cyrillic_word` writes for each character of
    ``word``, one string for each, empty for a letter that ``latin_1995``
    does not write (0.13.0): объект is ``["o", "b", "", "ye", "k", "t"]``."""
    return _cyrillic_letters(word, True)


def _cyrillic_letters(word: str, whole: bool) -> list:
    a = yi = -1
    if whole:
        for stem, at in _CYRILLIC_MONTHS_WITH_A:
            if word.startswith(stem):
                a = at
        stem, at = _CYRILLIC_MAVQE_YI
        if word.startswith(stem):
            yi = at
    out: list[str] = []
    for i, ch in enumerate(word):
        prev = word[i - 1] if i else ""
        nxt = word[i + 1] if i + 1 < len(word) else ""

        if i == a:
            # The я of сентябр, октябр: sentabr, oktabr.
            out.append("a")
        elif i == yi:
            # The possessive of мавқе: mavqeyi.
            out.append("yi")
        elif ch == "е":
            initial_or_after_vowel = i == 0 or prev in CYRILLIC_VOWELS or prev in "ъь"
            out.append("ye" if initial_or_after_vowel else "e")
        elif ch == "ц":
            if whole and nxt == "ц":
                # A double ц is written as one (0.15.0): пицца -> pitsa, Ницца
                # -> Nitsa. The t of its ts is the first ц, the s the last.
                ts = prev in CYRILLIC_VOWELS and not _FINAL_TS_SUFFIXES_RE.fullmatch(word, i + 2)
                out.append("t" if i and ts else "")
                continue
            if whole and _FINAL_TS_SUFFIXES_RE.fullmatch(word, i + 1):
                # At the end of the word, before Uzbek suffixes only: s
                # (марганец -> marganes, ненецлар -> neneslar).
                out.append("s")
                continue
            # ts only after a vowel: милиция -> militsiya, революция ->
            # revolyutsiya. Word-initially and after a consonant it reduces to
            # s: цирк -> sirk, функция -> funksiya, концерт -> konsert.
            after_vowel = i > 0 and prev in CYRILLIC_VOWELS
            out.append("ts" if after_vowel else "s")
        elif ch == "с" and nxt == "ҳ":
            # Emit the separator now; the ҳ that follows supplies the h.
            out.append("s" + TUTUQ)
        elif ch == "ъ" and (
            prev == "ў" or (prev in _CYRILLIC_CONSONANTS and nxt in _CYRILLIC_IOTATED)
        ):
            # The 1995 spelling writes no mark here: объект -> obyekt,
            # мўъжиза -> moʻjiza. Elsewhere ъ is the tutuq belgisi.
            out.append("")
        elif ch == "ь" and nxt == "о":
            # ь before о is y: бульон -> bulyon. Elsewhere it is dropped.
            out.append("y")
        else:
            out.append(CYRILLIC_TO_LATIN_1995.get(ch, ch))
    return out


# --- latin_1995 -> Cyrillic --------------------------------------------------

# Suffixes that begin with s and attach to a stem ending in t. A ``ts`` whose s
# opens one of these is т + с: ketsa, ketsin, hayotsiz, mehnatsevar.
_TS_SUFFIXES = (
    "sa", "sak", "sam", "sang", "sangiz", "salar",  # conditional
    "sin", "sinlar",                                # third-person imperative
    "siz", "sizlik",                                # privative
    "sevar",                                        # -loving
)

# What may follow those, any number of times. No bare vowel or lone consonant
# belongs here: that is what keeps meditsina (sin + a) and natsizm (siz + m) ц.
_TS_FOLLOWERS = (
    "lik", "ligi", "lar", "roq",                    # derivation, plural
    "ga", "ka", "da", "dan", "ni", "ning",          # case
    "man", "san", "miz", "siz", "dir",              # person
    "mi", "chi",                                    # particles
    "gina", "kina", "yu", "u", "ku", "yoq", "mikan",  # particles that close a verb form
)

# The suffixes of a noun, each in its place and each if it is there: -roq,
# -lik, -gina, the plural, a possessive, -niki, a case; and then a person or a
# particle. -ka comes after -lik only: glyantsirovka is no form of -sirov.
_TS_NOUN = (
    "(?:roq(?:qa)?)?(?:lik(?:ka(?:cha)?)?|lig(?=i))?(?:gina|kina)?(?:lar)?(?:i|im|ing|imiz|ingiz)?"
    "(?:niki)?(?:ning|ni|ga|da|dan|dagi|gacha|cha|chalik|dek|day)?"
)
_TS_PERSON = "(?:man|san|miz|siz(?:lar)?|dir(?:lar)?|mi|chi|gina|kina)?"

# siz (-less), simon (-like) and, since 0.16.0, soz (-maker: avtomatsoz,
# vertolyotsozlik) and sifat (-natured: itsifat) make words that take the
# suffixes of a noun (harakatsizliklari, otsimonlar) -- and verbs with lan and
# lash, with a causative, a passive, a negative and an ending, each if it is
# there (rahatsizlantiradi, zararsizlantirilmagan, qadrsizlanishi): 0.4.1.
# Each suffix in its place, so natsizm, mozaitsizm (m) and pretsizion (ion)
# stay ц.
_TS_ADJECTIVE = (
    "(?:siz|simon|soz|sifat(?:li)?)"
    "(?:(?:lan|lash)(?:tir)?(?:il)?(?:ma)?"
    "(?:ish|uv(?:chi)?|gan|gach|ib|adi(?:gan)?|a(?:man|san|miz|siz)|di(?:m|ng|k|ngiz)?"
    "|moq|mas(?:dan)?|may|sa|sin|ar|ayotgan|yapti)?)?" + _TS_NOUN + _TS_PERSON
)

# sira makes a verb of a noun (yotsiramoq, qimmatsiradi): a voice, a negative,
# a joined verb (-ver, -ol), the ending of a form, the suffixes of a noun, the
# past, a person and a particle, each if it is there; its noun of action is
# sirov (yotsirov, yotsirovchi): 0.16.0.
_TS_VERB = (
    "sira(?:t(?:tir)?|sh(?:tir)?|n(?:tir)?|l(?:tir)?)?(?:il|ish)?(?:ma)?(?:a?y(?:ver|ol)(?:ma)?)?"
    "(?:moq(?:da|chi|qa)?|mogʻ(?=i)|i?b|a?y(?:otgan|otib|otir|ap|lik|in|ajak|digan)?|a(?:digan|jak)?"
    "|gan|gach|gin|gun|gudek|gulik|gali|gay|gʻ?usi|sa|sin|i?sh|a?r|mas|i?ng(?:iz)?|uv(?:chi(?:si)?)?)?" + _TS_NOUN +
    "(?:y?di|ti|a?kan)?(?:m|ng|k|ngiz|man|san|miz|siz|dir)?(?:lar)?(?:mi|chi|gina|ki|mikan|midi|yoq|oq)?"
    "|sirov(?:chi(?:si)?)?" + _TS_NOUN + _TS_PERSON
)

# The conditional with its persons and its past (aytsaydim, ketsamdi,
# aytsalaringiz), the person -san of a noun (yigitsan, doʻstsanlar), and the
# imperative with its past (ketsindi), then particles, any number of them
# (ketsinki, hayotsanki, ketsayam): 0.16.0; the persons -nglar and -ngizlar,
# and ekan after the past (ketsaydinglar, ketsanglarki, ketsaydikan): 0.17.0.
# Not in _TS_SUFFIXES: a case or -lik, which may follow those, does not follow
# these. A run of particles can be read in one way only, so a match takes
# linear time.
_TS_PARTICLES = "da|ki|kim|mi|chi|ku|yu|u|mikan|mikin|gina|oq|yoq"
_TS_FORMS = (
    "(?:sa(?:ydi(?:m|k|ng|ngiz|nglar|ngizlar|lar|kan)?|(?:m|k|ng|ngiz|nglar|ngizlar|lar|laringiz)(?:di)?)?|san(?:lar)?)"
    "(?:y?am|" + _TS_PARTICLES + ")*"
    "|sin(?:lar)?(?:di|ikin)?(?:am|" + _TS_PARTICLES + ")*"
)

# The second word of a compound: tijoratsaroy, oziqovqatsanoat (0.17.0).
_TS_COMPOUND = "(?:saroy|(?:sut)?sanoat)" + _TS_NOUN + _TS_PERSON

_TS_SUFFIX_RE = re.compile(
    "(?:" + "|".join(_TS_SUFFIXES) + ")(?:" + "|".join(_TS_FOLLOWERS) + ")*"
    "|" + _TS_FORMS + "|" + _TS_ADJECTIVE + "|" + _TS_VERB + "|" + _TS_COMPOUND
)

# Names of substances in -tsin that read as a verb and its -sin: indometatsin
# (0.17.0).
_TS_BEFORE_IN = ("indometa", "amina", "karbeto", "melano", "pentazo", "tetrade")

# No word that _ts_splits compares the whole of what stands before a ts with is longer.
_TS_LONGEST = max(map(len, TS_LOANWORD_STEMS))

_VOWELS_AND_Y = LATIN_VOWELS | {"y"}

# The vowels after which a bare e is э: poeziya -> поэзия.
_VOWELS_BEFORE_E = frozenset("aeiou")


def _ts_splits(word: str, i: int) -> bool:
    """True if the ``ts`` at ``word[i]`` is т + с rather than the letter ц.

    Checked in order; the first that applies decides:

    0. The s opens ``sh`` or ``sʼh``: т + ш (adabiyotshunos -> адабиётшунос).
    1. Word-initial: ц (tsement, tsinga).
    2. ``i`` and then a vowel or ``y`` follow: ц (operatsiya, ratsion,
       patsiyent).
    3. A known loan the suffix check would misread: ц. Each is matched where
       the ts is, so inflected forms hold too (azitromitsinni, tablitsada).

       a. ``-mitsin`` and ``-rubitsin``, plus ``glitsin``, ``oksitotsin`` and
          ``rifampitsin`` (azitromitsin, doksorubitsin). Exact names and
          endings only: a general ``-itsin`` rule would also take bitsin and
          the other verbs in ``-t`` + ``-sin``, which are т + с.
       b. ``-floksatsin``, ``-leytsin`` and ``amikatsin`` (levofloksatsin,
          izoleytsin).
       c. ``aktsiz`` (excise). Only this stem: a general "k before ts" rule
          would also take kontaktsiz and effektsiz, which are т + с.
       d. A stem from :data:`~akademtranslit.tables.TS_LOANWORD_STEMS`, the
          ``-ица`` nouns (tablitsa, teplitsalar).
       e. ``patsan``, which would be pat + -san, and ``-meditsina`` and
          ``vaktsina``, whose possessive would be -sin and the particle -am
          (meditsinam, my medicine; 0.16.0), and a few substances in -tsin
          (``indometatsin``; 0.17.0). patsiz and ketsinam are т + с.

    4. The s opens an Uzbek suffix and everything after it is suffixes: т + с
       (ketsa, ketsinmi, hayotsizlik; since 0.16.0 ketsaydi, ketsinki and
       yigitsan too), or one of two words of a compound (tijoratsaroy,
       oziqovqatsanoat; 0.17.0). Starting with the right letters is not enough --
       meditsina and natsizm stay ц. After ``siz`` and ``simon`` the suffixes
       of a noun and of a verb made with ``lan`` or ``lash`` follow, each in
       its place (otsimonlar, harakatsizliklari, rahatsizlantiradi; 0.4.1),
       and so after ``soz`` and ``sifat`` (avtomatsozlik, itsifat); after
       ``sira``, those of a verb (yotsiradi, qimmatsiraganlik; 0.16.0).
    5. Otherwise ц, the table's reading (leykotsit, protsent, litsey).

    No part of ``word`` is copied that grows with its length, so that a word of
    many ts takes a time that grows with its length and not with its square
    (0.17.1).
    """
    if word.startswith(("sh", "s" + TUTUQ + "h"), i + 1):
        return True
    if i == 0:
        return False
    if word[i + 2:i + 3] == "i" and word[i + 3:i + 4] in _VOWELS_AND_Y:
        return False
    # What stands before the ts, where it is short enough to be one of the words below.
    before = word[:i] if i < _TS_LONGEST else ""
    if word.startswith("in", i + 2) and (
        word.endswith(("mi", "rubi"), 0, i) or before in ("gli", "oksito", "rifampi")
    ):
        return False
    if word.startswith("in", i + 2) and (
        word.endswith(("floksa", "ley"), 0, i) or before == "amika"
    ):
        return False
    if before == "ak":
        return False
    if before and before + "ts" in TS_LOANWORD_STEMS:
        return False
    if before == "pa" and word.startswith("an", i + 2):
        return False
    if word.startswith("ina", i + 2) and word.endswith(("medi", "vak"), 0, i):
        return False
    if word.startswith("in", i + 2) and word.endswith(_TS_BEFORE_IN, 0, i):
        return False
    return _TS_SUFFIX_RE.fullmatch(word, i + 1) is not None


# The month names whose a Cyrillic writes as я, and where the a is: sentabr
# -> сентябр, oktabr -> октябр. sentyabr and oktyabr have it already.
_LATIN_MONTHS_WITH_YA = (("sentabr", 4), ("oktabr", 3))

#: Uzbek suffixes as they follow a stem in ``latin_1995``, in their order: a
#: derivation, the plural, a possessive, a case, a particle -- each if it is
#: there (``obyekt`` + ``lari`` + ``ning``, ``aksiya`` + ``dor`` + ``ligi``).
#: The exceptions table (:mod:`akademtranslit.lexicon`) uses it twice:
#: ``tools/build_lexicon.py`` finds the stem of a word form with it, and a
#: stem marked to take suffixes only is found in a word only when the rest of
#: the word matches it (``sex`` in ``sexlar``, not in ``sexrli``). Not a
#: grammar of Uzbek: the suffixes of the nouns that the table holds.
#: ``chilik`` is ``chi`` and ``lik``: as one of the group too, a run of n of
#: them was read in 2**n ways before the match failed (0.12.0).
_STEM_DERIVED = "(?:lik|ligi|li|siz|chi|dor|lash(?:tir(?:il)?)?(?:ish|uv|gan)?)*"
_STEM_NOUN = (
    "(?:lar)?"
    "(?:%s)?"  # a possessive
    "(?:ning|ni|ga|da|dan|gacha|dagi|niki|dek|day)?"
    "(?:mi|dir|gina)?"
)
_STEM_OWN = "i|si|im|ing|imiz|ingiz|miz|ngiz"
STEM_SUFFIXES = re.compile(_STEM_DERIVED + _STEM_NOUN % _STEM_OWN)

# A verb made of the stem with -la-, -lan-, -lash- or -lat-, and its forms: dietalab,
# visalagan, plazmalanish, leykositlanmaydi (0.17.1).
_STEM_VERB = (
    "la(?:(?:n|sh|t)(?:tir)?(?:il)?)?(?:ma)?"
    "(?:i?b|i?sh|u?v(?:chi)?|gan|gach|guncha|gin|moq(?:da|chi)?|mas(?:dan)?"
    "|a?y(?:di(?:gan)?|otgan|otir|apti|ap|man|san|miz|siz)?|a(?:di(?:gan)?|man|san|miz|siz)|a?r"
    "|di(?:m|ng|k|ngiz)?|sa(?:m|ng|k|ngiz)?|sin|ng(?:iz)?)?"
)

#: :data:`STEM_SUFFIXES`, and what else may close a word after a stem: the forms
#: of a verb made with ``-la-`` (``dietalab``), *my* and *your* after a vowel
#: (``visam``, ``visangni``) and one particle (``dietaku``, ``leykositmikan``;
#: 0.17.1). For what the table finds: a stem that takes suffixes only, a root of
#: a family and a name must not go away before them. Not ``-oq``: ``sentroq`` is
#: not центр.
STEM_ENDINGS = re.compile(
    _STEM_DERIVED + "(?:" + _STEM_VERB + ")?" + _STEM_NOUN % (_STEM_OWN + "|(?<=[aeiou])(?:m|ng)")
    + "(?:ku|ki|yu|chi|mikan|mikin)?"
)

# mavqe with the third-person possessive, -yi, which Cyrillic writes и
# (mavqeyi -> мавқеи), and where the yi is.
_LATIN_MAVQE_YI = ("mavqeyi", 5)


def latin_1995_word_to_cyrillic(word: str) -> str:
    """Convert one lowercase ``latin_1995`` word to Cyrillic.

    The month names ``sentabr`` and ``oktabr``, with any suffix, are
    ``сентябр`` and ``октябр``. The ``ь`` of a month name standing alone is
    added to the whole word by :func:`month_soft_sign`. The ``yi`` of a word
    that begins with ``mavqeyi``, the possessive of ``mavqe``, is ``и``
    (mavqeyini -> мавқеини; 0.4.0).
    """
    return "".join(_latin_1995_letters_to_cyrillic(word))


def lexicon_word_to_cyrillic(word: str, lexicon) -> str:
    """Convert one lowercase ``latin_1995`` word to Cyrillic with
    ``lexicon``, a :class:`~akademtranslit.lexicon.Lexicon`: the longest stem
    of the table that the word begins with, and that ends where a letter
    ends, is written as the table has it, and the rest of the word as
    :func:`latin_1995_word_to_cyrillic` writes it in the whole word (0.4.0).

    The stem has two forms in the table, for the word alone and before a
    suffix: avtomobil -> автомобиль, avtomobillar -> автомобиллар. A word that
    begins with no stem of the table is written as
    :func:`latin_1995_word_to_cyrillic` writes it.

    A compound (0.5.0): when the word begins with one of the table's
    prefixes, ending where a letter ends, no stem of the table longer than
    the prefix begins the word, and the rest -- four letters or more, the
    marks ``ʻ`` and ``ʼ`` not counted -- begins with a stem of the table
    (one that takes suffixes only, as always, before suffixes only), the
    word is the prefix and then the rest as the table writes it on its own:
    fotoobyektiv -> фото + объектив, kinopremyera -> кино + премьера. The
    prefix is written as the table has it alone if it is a stem of the table
    (ultra -> ультра), as the rules write it on its own otherwise. The
    longest such prefix is taken. ``telefon``, ``geolog`` (a rest of three
    letters) and ``avtomobil`` (a longer stem of the table) are written as
    before.

    A family of terms (0.17.0): in what the stem or the compound leaves, or in
    the whole word if there is none, the roots that
    :meth:`~akademtranslit.lexicon.Lexicon.find_families` finds are written as
    the table has them, those that begin and end where a letter does:
    gidrosefaliya -> гидроцефалия, reinfeksiya -> реинфекция.
    """
    head, letters, _, _ = _lexicon_parts(word, lexicon)
    return head + "".join(letters)


def _lexicon_parts(word: str, lexicon) -> tuple:
    """How :func:`lexicon_word_to_cyrillic` writes ``word``, a lowercase
    ``latin_1995`` word, with ``lexicon`` (or with none, as
    :func:`latin_1995_word_to_cyrillic` does): ``(head, letters, starts,
    used)``. ``head`` is what the table writes, the stem or a compound's
    prefix and stem, or ``""``; ``letters`` the Cyrillic of each letter the
    rules write after it, ``starts`` the index in ``word`` where each of
    those letters begins, and ``used`` whether the table was used.
    ``head + "".join(letters)`` is the word in Cyrillic (0.8.0, for
    :func:`~akademtranslit.convert_detailed`). The root of a family (0.17.0)
    is one item of ``letters``, with one start."""
    starts: list[int] = []
    out = _latin_1995_letters_to_cyrillic(word, starts)
    if lexicon is None:
        return "", out, starts, False
    head, letters, starts, used = _stem_parts(word, out, starts, lexicon)
    at = starts[0] if starts else len(word)
    index = None
    done = 0
    items: list[str] = []
    begins: list[int] = []
    for begin, end, cyrillic in lexicon.find_families(word, at):
        if index is None:
            index = {start: k for k, start in enumerate(starts)}
            index[len(word)] = len(starts)
        if begin not in index or end not in index:
            continue
        items += letters[done:index[begin]] + [cyrillic]
        begins += starts[done:index[begin]] + [begin]
        done = index[end]
    if not done:
        return head, letters, starts, used
    return head, items + letters[done:], begins + starts[done:], True


def _stem_parts(word: str, out: list, starts: list, lexicon) -> tuple:
    """:func:`_lexicon_parts` without the families: ``out`` and ``starts``
    are what the rules write for ``word`` and where each letter begins."""
    found = lexicon.find(word, starts)
    if lexicon.prefixes:
        compound = _compound_parts(word, starts, found, lexicon)
        if compound is not None:
            return compound
    if found is None:
        return "", out, starts, False
    letters, stem = found
    return stem, out[letters:], starts[letters:], True


#: The letters that the rest of a compound must have after its prefix (0.5.0).
COMPOUND_REST_LETTERS = 4


def _compound_to_cyrillic(word: str, starts: list, found, lexicon):
    """``word`` as a prefix of ``lexicon`` and a rest that begins with one of
    its stems, in Cyrillic, or ``None`` (see :func:`lexicon_word_to_cyrillic`).
    ``starts`` and ``found`` are what the word gave without the prefix."""
    parts = _compound_parts(word, starts, found, lexicon)
    return None if parts is None else parts[0] + "".join(parts[1])


def _compound_parts(word: str, starts: list, found, lexicon):
    """:func:`_compound_to_cyrillic` as :func:`_lexicon_parts` gives it:
    ``(head, letters, starts, True)``, the prefix and the stem, then the
    rest's letters by the rules and where each begins in ``word``; or
    ``None``."""
    longest = 0 if found is None else (starts[found[0]] if found[0] < len(starts) else len(word))
    for prefix in lexicon.prefixes_of(word):
        end = len(prefix)
        if longest > end:
            return None  # a longer stem of the table begins the word, and every prefix is shorter still
        if end >= len(word) or end not in starts:
            continue
        rest = word[end:]
        if sum(ch not in _MARKS_NOT_LETTERS for ch in rest) < COMPOUND_REST_LETTERS:
            continue
        rest_starts: list[int] = []
        rest_out = _latin_1995_letters_to_cyrillic(rest, rest_starts)
        rest_found = lexicon.find(rest, rest_starts)
        if rest_found is None:
            continue
        entry = lexicon.get(prefix)
        head = entry[0] if entry is not None else latin_1995_word_to_cyrillic(prefix)
        letters, stem = rest_found
        return head + stem, rest_out[letters:], [end + start for start in rest_starts[letters:]], True
    return None


# The two marks, which the letters of a compound's rest do not count.
_MARKS_NOT_LETTERS = frozenset((TURNED_COMMA, TUTUQ))


def _latin_1995_letters_to_cyrillic(word: str, starts=None) -> list:
    """The Cyrillic of each letter of ``word``, a lowercase ``latin_1995``
    word, in order: ``sh`` is one letter, and so is ``ts`` when it is ц.
    ``starts``, a list or ``None``, gets the index in ``word`` where each
    letter begins."""
    out: list[str] = []
    i = 0
    length = len(word)
    ya = -1
    for stem, at in _LATIN_MONTHS_WITH_YA:
        if word.startswith(stem):
            ya = at
    stem, at = _LATIN_MAVQE_YI
    yi = at if word.startswith(stem) else -1
    while i < length:
        # Each pass appends one item to out: the letter that begins at i.
        if starts is not None:
            starts.append(i)
        if i == ya:
            # The a of sentabr, oktabr: сентябр, октябр.
            out.append("я")
            i += 1
            continue
        if i == yi:
            # The possessive of mavqe: мавқеи.
            out.append("и")
            i += 2
            continue
        # The e/ye rule outranks the table: ``ye`` is always е. A bare ``e`` is
        # э word-initially and after a vowel, except before v (Aliev ->
        # Алиев), and е everywhere else.
        if word.startswith("ye", i):
            out.append("е")
            i += 2
            continue
        if word[i] == "e":
            after_a_vowel = (
                i > 0 and word[i - 1] in _VOWELS_BEFORE_E and not word.startswith("v", i + 1)
            )
            out.append("э" if i == 0 or after_a_vowel else "е")
            i += 1
            continue
        # ts is ц (the table's row) unless the word splits it. Then only the t
        # is taken here, and the table reads what follows as s or sh.
        if word.startswith("ts", i) and _ts_splits(word, i):
            out.append("т")
            i += 1
            continue

        for source, target in LATIN_1995_TO_CYRILLIC:
            if word.startswith(source, i):
                out.append(target)
                i += len(source)
                break
        else:
            # Not Uzbek-Latin (a digit, a borrowed w/c, a stray glyph) -- keep it.
            out.append(word[i])
            i += 1
    return out


# --- latin_1995 <-> latin_2026 -----------------------------------------------


def latin_1995_word_to_2026(word: str) -> str:
    """Convert one lowercase ``latin_1995`` word to ``latin_2026``."""
    for source, target in LATIN_1995_TO_2026_STEPS:
        word = word.replace(source, target)
    return word


def latin_2026_canonical_word(word: str) -> str:
    """Write the other input forms of ``ö`` and ``ş`` in one lowercase word as
    those letters.

    Applies :data:`~akademtranslit.tables.LATIN_2026_INPUT_ALIASES`: o with
    macron and o with caron are ``ö``, s with comma below is ``ş``. Run
    whenever the source or the target is ``latin_2026``, so these glyphs
    never reach 2026 output.
    """
    for source, target in LATIN_2026_INPUT_ALIASES:
        word = word.replace(source, target)
    return word


def latin_2026_word_to_1995(word: str) -> str:
    """Convert one lowercase ``latin_2026`` word to ``latin_1995``."""
    word = latin_2026_canonical_word(word)
    for source, target in LATIN_2026_TO_1995_STEPS:
        word = word.replace(source, target)
    return word


# --- whole words -----------------------------------------------------------------
#
# Rules that need the word as it was written, before map_word lowercases it and
# splits it into letter units. convert applies them.

# A Roman numeral, 1 to 3999, in capitals.
_ROMAN_NUMERAL_RE = re.compile(r"M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})")

# The letters that can be a numeral on their own. L, C, D and M alone are
# letters wherever they stand (D guruhi, C toifa, M harfi).
_ROMAN_ONE_LETTER = frozenset("IVX")

# The words that make one letter before them a numeral (V asr, I jahon
# urushi, X sinf, I kvartal, I Xalqaro konferensiya): the word after the
# letter begins with one of these, in latin_1995 or, written by the table,
# in latin_2026 (bölim, çorak, bosqiç, çaqiriq, örin).
_ROMAN_COUNTED = (
    "asr", "ming", "bob", "qism", "jild", "tom", "sinf", "kurs", "boʻlim", "guruh", "chorak",
    "bosqich", "daraja", "toifa", "qurultoy", "syezd", "sessiya", "chaqiriq", "jahon",
)
_ROMAN_COUNTED += (
    "kvartal", "semestr", "smena", "kitob", "kategoriya", "oʻrin", "yarim", "yarmi", "xalqaro",
    "respublika", "konferensiya", "kongress", "anjuman", "simpozium",
)
# Medical texts (0.4.1): I tip, I trimestr, V davr, II faza, V juft.
_ROMAN_COUNTED += ("tip", "trimestr", "davr", "faza", "juft")
_ROMAN_COUNTED = tuple(dict.fromkeys(_ROMAN_COUNTED + tuple(map(latin_1995_word_to_2026, _ROMAN_COUNTED))))

# The words that make one letter before them a letter, whatever else would
# make it a numeral (V harfi, Lotin V harfi, I tovushi): the word after it
# begins with one of these, in latin_1995 or in latin_2026 (tovuş).
_ROMAN_LETTER_WORDS = ("harf", "tovush")
_ROMAN_LETTER_WORDS = tuple(dict.fromkeys(
    _ROMAN_LETTER_WORDS + tuple(map(latin_1995_word_to_2026, _ROMAN_LETTER_WORDS))
))


def _names_a_letter(following: str) -> bool:
    """True if ``following``, the word after one letter, begins in any case
    with ``harf`` or ``tovush`` (``tovuş``): the letter is a letter (V harfi,
    Lotin V harfi, V va X harflari)."""
    return latin_2026_canonical_word(canonicalize_marks(following.lower())).startswith(_ROMAN_LETTER_WORDS)


def _roman_series_member(word: str, after: str = "") -> bool:
    """True if ``word``, followed by the character ``after``, can be a member
    of a series of numerals (V–VI, I, II va III): a well-formed numeral of two
    letters or more, or one ``I``, ``V`` or ``X`` with no full stop after it
    (``V.`` is an initial)."""
    if not word or _ROMAN_NUMERAL_RE.fullmatch(word) is None:
        return False
    return len(word) > 1 or (word in _ROMAN_ONE_LETTER and after != ".")


def is_roman_numeral(word: str, after: str = "", previous: str = "", following: str = "") -> bool:
    """True if ``word`` is a Roman numeral on its own, which conversion from
    Latin to Cyrillic keeps as it is (XIX asr -> XIX аср, Pyotr I -> Пётр I).

    ``word`` is a word as it stands in the text and ``after`` the character
    that follows it, or ``""``. ``previous`` is the word before it as it
    stands, when one space or U+00A0 NO-BREAK SPACE is all that separates
    them, or ``""``; ``following`` the word after it, when one space,
    U+00A0, ``-`` or U+2011 NON-BREAKING HYPHEN is (``V-asr``), or ``""``.

    The word must be only the capitals ``I V X L C D M`` and a well-formed
    numeral (``XIX``, ``IV``, ``MMXXVI``; not ``IIII`` or ``Xix``). Two
    letters or more are a numeral wherever they stand. One ``L``, ``C``,
    ``D`` or ``M`` is always a letter (``D guruhida`` -> ``Д гуруҳида``,
    ``M harfi`` -> ``М ҳарфи``). One ``I``, ``V`` or ``X`` is a letter
    (``V`` -> ``В``), and a numeral only

    * (a) before a word that begins, in any case, with ``asr ming bob qism
      jild tom sinf kurs boʻlim guruh chorak bosqich daraja toifa qurultoy
      syezd sessiya chaqiriq jahon kvartal semestr smena kitob kategoriya
      oʻrin yarim yarmi xalqaro respublika konferensiya kongress anjuman
      simpozium tip trimestr davr faza juft``, or with their ``latin_2026``
      forms (``bölim``, ``çorak``, ``bosqiç``, ``çaqiriq``, ``örin``):
      ``V asr`` -> ``V аср``, ``V-asr`` -> ``V-аср``, ``I jahon urushi`` ->
      ``I жаҳон уруши``, ``I Xalqaro konferensiya`` -> ``I Халқаро
      конференция``, ``I tipdagi`` -> ``I типдаги`` (the last five since
      0.4.1); or
    * (b) after a word of two letters or more that begins with a capital,
      and not before a full stop: ``Pyotr I`` -> ``Пётр I``, ``Nikolay I``
      -> ``Николай I``.

    Before a word that begins, in any case, with ``harf`` or ``tovush``
    (``tovuş``) it is a letter even so: ``V harfi`` -> ``В ҳарфи``,
    ``Lotin V harfi`` -> ``Лотин В ҳарфи``.

    One letter followed by a full stop is an initial: ``I. Boʻriyev`` ->
    ``И. Бўриев``. Known limits: ``Pyotr I.`` at the end of a sentence is
    read as an initial, and any capitalised word before one letter counts,
    the first of a sentence too (``Variant V`` -> ``Вариант V``). ``MIX`` and
    ``DIV`` are numerals here, and words in a text (0.19.0;
    :func:`numeral_abbreviation`).

    :func:`~akademtranslit.convert` also reads numerals in a series
    together: ``V–VI asrlar`` -> ``V–VI асрлар``, ``I, II va III boblar``
    -> ``I, II ва III боблар``, while ``V va X`` -> ``В ва Х``. Members are
    linked by one hyphen or dash (``-`` U+2010 U+2011 U+2012 U+2013
    U+2014), with no space around it or with one space or U+00A0 on each
    side (``V – VI asrlar`` -> ``V – VI асрлар``), by a comma and one space
    or U+00A0, or by ``va`` or ``yoki``, in any case, with one space or
    U+00A0 on each side (``I VA II JAHON`` -> ``I ВА II ЖАҲОН``); a member is
    a numeral of two letters or more, or one ``I``, ``V`` or ``X`` with no
    full stop after it, so a dash before another word links nothing
    (``X – nomaʼlum`` -> ``Х – номаълум``). A numeral before a suffix
    (:func:`roman_numeral_suffix`) may be the last member (``I–IIIda`` ->
    ``I–IIIда``; 0.19.0). When one member of a series of
    two or more is a numeral on its own, every member is; when the word
    after the series begins with ``harf`` or ``tovush``, every member of one
    letter is a letter, even one that is a numeral on its own, and those of
    two letters or more stay numerals (``Ushbu V va X harflari`` -> ``Ушбу
    В ва Х ҳарфлари``, ``V, X va XV harflari`` -> ``В, Х ва XV ҳарфлари``).
    Known limits: a ruler's numeral linked to a letter by a comma is read
    as a letter, ``Nikolay I, V harfi`` -> ``Николай И, В ҳарфи``. So is a
    list numbered with a spaced dash: ``I – kirish, II – asosiy qism`` ->
    ``И – кириш, II – асосий қисм``; with no numeral after the dash, one
    letter cannot be told from a numeral (``X – nomaʼlum, V – tezlik`` ->
    ``Х – номаълум, В – тезлик``).
    """
    if not word or _ROMAN_NUMERAL_RE.fullmatch(word) is None:
        return False
    if len(word) > 1:
        return True
    if word not in _ROMAN_ONE_LETTER:
        return False
    if _names_a_letter(following):
        return False
    following = latin_2026_canonical_word(canonicalize_marks(following.lower()))
    if following.startswith(_ROMAN_COUNTED):
        return True
    letters = sum(ch not in APOSTROPHE_VARIANTS for ch in previous)
    return after != "." and previous[:1].isupper() and letters >= 2


# A letter that Uzbek Latin does not have among a-z: w, and c that is not the c of ch.
_FOREIGN_LETTER_RE = re.compile("[wW]|[cC](?![hH])")


def _both_cases(letters) -> set:
    return {ch for letter in letters for ch in (letter, letter.upper())}


#: The Latin letters of Uzbek (0.5.0), in both cases: a-z (c and w as
#: :func:`foreign_word` reads them), the letters of the 2026 alphabet
#: (``ğ ö ş ç``) and their other input forms that the library accepts
#: (:data:`~akademtranslit.tables.LATIN_2026_INPUT_ALIASES`: o with macron,
#: o with caron, s with comma below). The marks ``ʻ`` and ``ʼ`` and their
#: other forms are not Latin letters.
UZBEK_LATIN_LETTERS = frozenset(
    _both_cases("abcdefghijklmnopqrstuvwxyz")
    | _both_cases(LATIN_2026_ALPHABET)
    | _both_cases(alias for alias, _ in LATIN_2026_INPUT_ALIASES)
)


def foreign_word(word: str) -> bool:
    """True if ``word`` has a Latin letter that neither Latin orthography of
    Uzbek has: a ``w``, a ``c`` that is not before ``h`` (``ch`` is one
    letter, and ``Chilonzor`` is Uzbek), in either case, or any other Latin
    letter -- one whose Unicode name begins with ``LATIN`` -- that is not in
    :data:`UZBEK_LATIN_LETTERS`: ``á ó ú ń ı é ü ß ñ``... Such a word, read
    as Latin, comes out of :func:`~akademtranslit.convert` as it is,
    whatever the target (0.5.0): ``Facebook``, ``Microsoft``, ``Chicago``,
    ``show``, ``WHOning``, ``Nókis``, ``qońır``. The parts of a word that a
    hyphen joins are words of their own: ``web-sayt`` -> ``web-сайт``,
    ``COVID-19ga`` -> ``COVID-19га``. :func:`~akademtranslit.suggest_spelling`
    does not check such a word.
    """
    if _FOREIGN_LETTER_RE.search(word) is not None:
        return True
    if word.isascii():
        return False
    return any(ch not in UZBEK_LATIN_LETTERS and _is_latin_letter(ch) for ch in word)


#: The letters of :data:`UZBEK_LATIN_LETTERS` that the 1995 Latin alphabet
#: has not (0.9.0): the 2026 letters ``ö ğ ş ç`` and their other input forms
#: (:data:`~akademtranslit.tables.LATIN_2026_INPUT_ALIASES`: o with macron,
#: o with caron, s with comma below), in both cases.
NOT_LATIN_1995_LETTERS = frozenset(
    _both_cases(set(LATIN_2026_ALPHABET) - set(LATIN_1995_ALPHABET))
    | _both_cases(alias for alias, _ in LATIN_2026_INPUT_ALIASES)
)


def foreign_in_latin_1995(word: str) -> bool:
    """True if ``word`` has a letter that the 1995 Latin alphabet has not
    (:data:`NOT_LATIN_1995_LETTERS`: ``ö ğ ş ç``, o with macron, o with caron,
    s with comma below, in either case).

    Read from ``latin_1995`` -- ``source="latin_1995"``, not ``"auto"`` --
    such a word is foreign, as a :func:`foreign_word` is, and comes out of
    :func:`~akademtranslit.convert` as it is, whatever the target (0.9.0):
    ``Iași``, ``Botoșani``, ``Şiret``, ``Tōkyō``, ``Köln``, as ``Călărași``
    with ``ă`` did before. ``"auto"`` reads such a word as ``latin_2026``
    (:func:`word_class`), and ``validate`` and the other functions that
    classify words do not use it.
    """
    return any(ch in NOT_LATIN_1995_LETTERS for ch in word)


# A run of I, V and X that may be a Roman numeral, and the lowercase letters after it.
_ROMAN_SUFFIX_RE = re.compile("([IVX]{2,})([a-z]+)")


def roman_numeral_suffix(word: str):
    """``(numeral, suffix)`` when ``word`` is a Roman numeral of two letters
    or more, of the letters ``I``, ``V`` and ``X`` only, followed directly
    by a suffix, lowercase letters that :data:`STEM_SUFFIXES` matches whole;
    ``None`` otherwise (0.5.0).

    Conversion to Cyrillic keeps the numeral and converts the suffix:
    ``IIIda`` -> ``IIIда``, ``IVga`` -> ``IVга``, ``XXIda`` -> ``XXIда``.
    Such numerals run up to 39 (``XXXIX``): stages, centuries, chapters.
    ``L``, ``C``, ``D`` and ``M`` before a suffix are more often an Uzbek
    abbreviation than a numeral, and are words as before: ``DXXga`` ->
    ``ДХХга``, ``MIXda`` -> ``МИХда``, ``LIda`` -> ``ЛИда``. ``XIXasrda``
    (``asrda`` is no suffix) and ``IIa`` are words as before, and so is a
    numeral of one letter: ``Ida`` -> ``Ида``, a name.
    """
    m = _ROMAN_SUFFIX_RE.fullmatch(word)
    if m is None or not is_roman_numeral(m.group(1)) or STEM_SUFFIXES.fullmatch(m.group(2)) is None:
        return None
    return m.group(1), m.group(2)


# --- the names of people ----------------------------------------------------------
#
# What akademtranslit.convert_name does as convert does not (0.12.0).


def name_words(text: str, closing: bool):
    """The words of a name: ``(between, match)`` for each, where ``between``
    is the text since the word before, and at the end ``(rest, None)``.

    They are the words of :func:`_words`, without the marks right before a
    word: no Uzbek name begins with one (``ʻAli`` is ``Ali``). Marks after a
    letter or a digit are inside a word and stay. When the marks are the
    quotes that open around one word, those that close it go too: ``'Ali'``.
    """
    last = 0
    for match in _words(text, closing=closing):
        start, end = match.start(), match.end()
        if all(ch in _MARKS for ch in match.group()):
            continue
        first = start
        while first > last and text[first - 1] in _MARKS:
            first -= 1
        if first and text[first - 1] not in _MARKS and text[first - 1].isalnum():
            first = start
        yield text[last:first], match
        last = end
        for mark in reversed(text[first:start]):
            if last == len(text) or text[last] not in QUOTE_PAIRS.get(mark, mark):
                break
            last += 1
    yield text[last:], None


# The case endings that a name may have, with the plural or without: not every
# suffix, since Maryam is not Marya + m.
_NAME_ENDING = "(?:lar)?(?:ning|ni|[gk]a|dan?)?"
_NAME_ENDING_RE = re.compile(_NAME_ENDING)

# The end of a surname or patronymic before which Russian writes ь: -yev, -yeva,
# -yevich, -yevna after a consonant, -yov, -yova after v and b. The ь goes
# before the group. No consonant of Uzbek only (q, gʻ, h) is there, nor y.
_SOFT_ENDING_RE = re.compile(
    rf"(?:(?:[bdfgjklmnprstvxz]|[sc]h)(?=yev)|[bv](?=yov))(ye(?:v(?:a|ich|na)?){_NAME_ENDING}|yova?{_NAME_ENDING})\Z"
)
_LATIN_VOWELS_RE = re.compile("[aeiou]")

# The ь of -lsk-, -lshansk-, -lshevsk-, in Cyrillic.
_SOFT_L = (("лск", "льск"), ("лшанск", "льшанск"), ("лшевск", "льшевск"))


def name_word_to_cyrillic(word: str) -> str:
    """:func:`latin_1995_word_to_cyrillic` for a word of a name, with what
    Russian names have and their Latin spelling does not show:

    * one that begins as a name of
      :data:`~akademtranslit.tables.RUSSIAN_E_NAMES` has ``е``, not ``э``,
      there and after another ``е`` (``Eliseev`` -> ``Елисеев``). With ``y``
      before it (``Yeliseev``) it is the same name;
    * the ``ь`` (0.13.0) of a closed list
      (:data:`~akademtranslit.tables.RUSSIAN_NAMES`,
      :data:`~akademtranslit.tables.RUSSIAN_BEGINNINGS`), before ``-yev`` and
      its feminine and patronymics after a consonant (``Grigoryevna`` ->
      ``Григорьевна``; not ``Hojiyev``), before ``-yov`` after ``v`` and ``b``
      (``Solovyov`` -> ``Соловьёв``; not ``Kovalyov``), and in ``-lsk-``,
      ``-lshansk-`` and ``-lshevsk-``.

    The ``ь`` that ends a name is added to the whole word by
    :func:`name_soft_sign`.
    """
    for name, spelling in RUSSIAN_NAMES:
        if word.startswith(name) and _NAME_ENDING_RE.fullmatch(word, len(name)):
            return spelling + latin_1995_word_to_cyrillic(word[len(name):])
    cyrillic = latin_1995_word_to_cyrillic(word)
    spellings = RUSSIAN_BEGINNINGS
    if word.startswith(RUSSIAN_E_NAMES, 1 if word.startswith("ye") else 0):
        cyrillic = ("е" + cyrillic[1:]).replace("еэ", "ее")
        spellings = RUSSIAN_E_SPELLINGS
    for by_letters, spelling in spellings:
        if cyrillic.startswith(by_letters):
            cyrillic = spelling + cyrillic[len(by_letters):]
            break
    ending = _SOFT_ENDING_RE.search(word)
    # A vowel before it: Lyev is Лев.
    if ending is not None and _LATIN_VOWELS_RE.search(word, 0, ending.start(1)):
        at = len(cyrillic) - len(latin_1995_word_to_cyrillic(ending.group(1)))
        cyrillic = cyrillic[:at] + "ь" + cyrillic[at:]
    for by_letters, spelling in _SOFT_L:
        cyrillic = cyrillic.replace(by_letters, spelling)
    return cyrillic


def name_soft_sign(word: str, cyrillic: str) -> str:
    """:func:`month_soft_sign` for a word of a name: the names of
    :data:`~akademtranslit.tables.RUSSIAN_SOFT_NAMES` get their ``ь`` too,
    alone (``IGOR`` -> ``ИГОРЬ``) and not before a suffix (``Igorga`` ->
    ``Игорга``; 0.13.0)."""
    if cyrillic.lower() in RUSSIAN_SOFT_NAMES:
        return cyrillic + ("Ь" if cyrillic[-1].isupper() else "ь")
    return month_soft_sign(word, cyrillic)


def name_degree(word: str):
    """``(degree, suffix)`` when ``word`` is one of
    :data:`~akademtranslit.tables.DEGREES`, alone (the suffix is ``""``) or
    with a case ending (``PhDga``); ``None`` otherwise (0.13.0)."""
    for degree in DEGREES:
        if word.startswith(degree) and _NAME_ENDING_RE.fullmatch(word, len(degree)):
            return degree, word[len(degree):]
    return None


def name_numeral(word: str):
    """``(numeral, suffix)`` when ``word`` is a Roman numeral in a name, alone
    (``Karimov II``; the suffix is ``""``) or with an Uzbek suffix
    (:func:`roman_numeral_suffix`); ``None`` otherwise. It has two letters or
    more, ``I``, ``V`` and ``X`` only: one letter is an initial, and ``LI``,
    ``DI`` and ``MIX`` in capitals are names."""
    if len(word) > 1 and _ROMAN_ONE_LETTER.issuperset(word) and is_roman_numeral(word):
        return word, ""
    return roman_numeral_suffix(word)


# A word that begins with one of TECHNICAL_ABBREVIATIONS, the longest first
# (DOCX before DOC), the marks after it, and the rest of the word.
_TECHNICAL = frozenset(TECHNICAL_ABBREVIATIONS)


def _any_of(names) -> str:
    return "(?:" + "|".join(sorted(names, key=lambda name: (-len(name), name))) + ")"


_TECHNICAL_RE = re.compile(
    "(" + _any_of(name for name in _TECHNICAL if name.isalpha()) + ")(" + _APOS_CLASS + "*)(.*)", re.DOTALL
)
# MP3 and MP4: a digit ends the word, so the word is MP, and the digits follow it.
_TECHNICAL_BEFORE_DIGITS = frozenset(name.rstrip("0123456789") for name in _TECHNICAL if not name.isalpha())
_DIGITS_RE = re.compile("[0-9]+")
# In capitals with a suffix in capitals, these are Uzbek words too: ROMLAR, RAMI.
_TECHNICAL_OR_UZBEK = ("ROM", "RAM")
_SMALL_LETTERS_RE = re.compile("[a-z]+")

# Any two capitals or more, the marks after them and the rest of the word: an
# abbreviation with a c or a w, CRMga, is read by its letters (0.19.0).
_CAPITALS_RE = re.compile("([A-Z]{2,})(" + _APOS_CLASS + "*)([^A-Z].*)", re.DOTALL)

# The same for TECHNICAL_NAMES of one word, and MIXED_CASE_NAMES. Wi-Fi is two:
# Fi is one only after Wi and a hyphen.
_MIXED_CASE_NAMES = frozenset(MIXED_CASE_NAMES)
_NAME_RE = re.compile(
    "(" + _any_of({name for name in TECHNICAL_NAMES if name.isalpha()} | _MIXED_CASE_NAMES) + ")(" + _APOS_CLASS + "*)(.*)",
    re.DOTALL,
)
# The same names all in capitals, in a heading (0.19.0): GOOGLE, WI-FI.
_CAPITALS_NAME_RE = re.compile(
    "(" + _any_of(name.upper() for name in TECHNICAL_NAMES if name.isalpha()) + ")(" + _APOS_CLASS + "*)(.*)", re.DOTALL
)
_NAME_ENDS = {name.partition("-")[2]: name.partition("-")[0] for name in TECHNICAL_NAMES if "-" in name}
_NAME_ENDS.update({end.upper(): first.upper() for end, first in _NAME_ENDS.items()})
_NAME_END_RE = re.compile("(" + _any_of(_NAME_ENDS) + ")(" + _APOS_CLASS + "*)(.*)", re.DOTALL)

# A part in capitals beside an abbreviation (TCP/IP, PDF/A), of at most four
# letters; before a suffix in lowercase, of two or more: PDF-Ali has a name.
_PART_RE = re.compile("[A-Z]{1,4}")
_PART_WITH_SUFFIX_RE = re.compile("([A-Z]{2,4})(" + _APOS_CLASS + "*)(.+)", re.DOTALL)

# What joins the two, and the text before the part: a whole word that is one
# of the list. The reach is one character more than the longest of them and
# the joint, so that what comes before it is seen too.
_HYPHENS = "-\N{HYPHEN}\N{NON-BREAKING HYPHEN}"
_JOINTS = frozenset("/" + _HYPHENS)
# The sign of a degree before C or F, and a space after it: 20 °C, 20° C.
_AFTER_DEGREE_RE = re.compile("\N{DEGREE SIGN}[ \N{NO-BREAK SPACE}]?\\Z")
_NOT_IN_A_WORD = "(?:^|[^\\w" + re.escape("".join(APOSTROPHE_VARIANTS)) + "])"
_AFTER_TECHNICAL_RE = re.compile(_NOT_IN_A_WORD + _any_of(_TECHNICAL) + "[/" + _HYPHENS[1:] + "-]\\Z")
_AFTER_NAME_RE = {
    end: re.compile(_NOT_IN_A_WORD + first + "[" + _HYPHENS[1:] + "-]\\Z") for end, first in _NAME_ENDS.items()
}

# KEPT_ABBREVIATIONS and the words of KEPT_WORDS (0.19.0), the marks after one,
# and the rest of the word. e-mail is two words: mail is one only after e and a
# hyphen (a Cyrillic е too, which looks the same), and e only before them.
_KEPT_FORMS = [form for word in KEPT_WORDS if word.isalpha() for form in (word, word.capitalize(), word.upper())]
_MAIL = ("mail", "Mail", "MAIL")
_KEPT_RE = re.compile("(" + "|".join([*KEPT_ABBREVIATIONS, *_KEPT_FORMS]) + ")(" + _APOS_CLASS + "*)(.*)", re.DOTALL)
_MAIL_RE = re.compile("(" + "|".join(_MAIL) + ")(" + _APOS_CLASS + "*)(.*)", re.DOTALL)
_AFTER_E_RE = re.compile(_NOT_IN_A_WORD + "[eE\u0435\u0415][" + _HYPHENS[1:] + "-]\\Z")
_BEFORE_MAIL_RE = re.compile(
    "[" + _HYPHENS[1:] + "-](" + "|".join(_MAIL) + ")(" + _APOS_CLASS + "*)([^\\W\\d_]*)"
)
# In a heading a suffix in capitals follows these only, and begins with a
# consonant: IPLAR, AIDA and EULAR are other words, and so are QRIM and LEDI.
_KEPT_BEFORE_CAPITALS = frozenset(("ID", "QR", "HR", "USA", "GPT", "SEO", "LED"))
_VOWELS_IN_CAPITALS = frozenset("AEIOUАЕИОУЭЮЯЁ")
# AI-95 is petrol, which Cyrillic writes АИ-95.
_GRADE_RE = re.compile("[" + _HYPHENS[1:] + "-][0-9]{2,3}(?![0-9])")

# How the words begin that technical_abbreviation keeps and that have a small
# letter first: e-mail, online, iPhone. Most words of a text begin otherwise.
_SMALL_BEGINNINGS = frozenset(
    form[:2] for form in ("e", *_MAIL, *_KEPT_FORMS, *MIXED_CASE_NAMES) if form[0].islower()
)

# UNITS (0.19.0): orthography -> how it writes a unit -> the same in the other
# script; a unit, the marks after it and the rest of the word; and the two
# letters that a unit begins with, since most words begin otherwise.
_UNITS = {
    CYRILLIC: {cyrillic: latin for latin, cyrillic in UNITS},
    LATIN_1995: dict(UNITS),
    LATIN_2026: dict(UNITS),
}
_UNIT_RE = {
    script: re.compile("(" + _any_of(units) + ")(" + _APOS_CLASS + "*)(.*)", re.DOTALL)
    for script, units in _UNITS.items()
}
UNIT_BEGINNINGS = {script: frozenset(unit[:2] for unit in units) for script, units in _UNITS.items()}
# A number and what may stand between it and the unit: a space, a word for a
# large number (100 ming kVt), a unit that this one divides or multiplies
# (200 g/kVt).
_UNIT_SPACE = "[ \N{NO-BREAK SPACE}\N{THIN SPACE}\N{NARROW NO-BREAK SPACE}]"
_AFTER_NUMBER_RE = re.compile(
    "[0-9]" + _UNIT_SPACE + "?(?:(?:ming|mln|mlrd|trln|million|milliard|trillion"
    "|минг|млн|млрд|трлн|миллион|миллиард|триллион)\\.?" + _UNIT_SPACE + ")?"
    "(?:[^\\W\\d_]{1,5}[²³]?[/·⋅*])?\\Z"
)
# The units that need a number, in both scripts, and where one stands alone
# without it (0.19.0): after a comma or an opening bracket, before the end of the
# text or of the line, a mark that closes or a mark that separates; a full stop
# only at the end: Chastota, Hz and Частота (Гц), not Hz. Ali.
_BESIDE_A_NUMBER = frozenset(unit for pair in UNITS if pair[0] in UNITS_BESIDE_A_NUMBER for unit in pair)
_BEFORE_ALONE_RE = re.compile("(?:," + _UNIT_SPACE + "?|[(\\[])\\Z")
_AFTER_ALONE_RE = re.compile(_UNIT_SPACE + "?(?:\\Z|[\\r\\n\\t)\\],;:|]|\\.(?:\\Z|[\\r\\n]))")

# How much of the text before a word is read: for AFTER_NUMBER, a digit, the
# longest word for a large number, a unit and what joins them.
_REACH = 24


def _with_marks(kept: str, marks: str) -> str:
    """``kept`` and the marks after it, as :func:`canonicalize_marks` writes them."""
    return kept + canonicalize_marks(kept.lower() + marks)[len(kept):] if marks else kept


def _in_latin_1995(suffix: str, script: str) -> str:
    """``suffix``, in either alphabet and any case, in lowercase latin_1995."""
    lower = canonicalize_marks(suffix.lower())
    if any(CYRILLIC_FIRST <= ord(ch) <= CYRILLIC_LAST for ch in lower):
        return convert_cyrillic_word(lower)
    return latin_2026_word_to_1995(lower) if script == LATIN_2026 else lower


def _is_suffix(suffix: str, script: str) -> bool:
    """True if :data:`STEM_SUFFIXES` matches the whole of ``suffix``, in
    either alphabet; its case is not looked at."""
    return STEM_SUFFIXES.fullmatch(_in_latin_1995(suffix, script)) is not None


def _after_k_or_q(head: str, suffix: str) -> str:
    """``suffix``, in lowercase latin_1995, with ``ga`` for the ``ka`` that
    Uzbek writes after a ``k`` and the ``qa`` after a ``q``: ``TikTokka``."""
    if suffix[:2] in ("ka", "qa") and suffix[0] == head[-1:].lower():
        return "g" + suffix[1:]
    return suffix


def suffix_of_name(name: str, suffix: str) -> bool:
    """True if ``suffix``, in lowercase latin_1995, is an Uzbek suffix after
    ``name``: :data:`STEM_SUFFIXES` matches the whole of it (0.19.0)."""
    return STEM_SUFFIXES.fullmatch(_after_k_or_q(name, suffix)) is not None


def _is_ending(head: str, suffix: str, script: str) -> bool:
    """True if ``suffix``, in lowercase in either alphabet, may close a word
    after the abbreviation ``head`` (0.19.0): :data:`STEM_ENDINGS` matches the
    whole of it (``PDFlashtirildi``, ``CRMga``), or it is two suffixes of a noun,
    the first with ``-dagi`` (``PDFdagilar``)."""
    lower = _after_k_or_q(head, _in_latin_1995(suffix, script))
    if STEM_ENDINGS.fullmatch(lower) is not None:
        return True
    before, dagi, after = lower.partition("dagi")
    return bool(dagi) and all(STEM_SUFFIXES.fullmatch(part) is not None for part in (before + dagi, after))


def technical_abbreviation(word: str, script: str, text: str = "", end: int = 0, before: str = ""):
    """``(kept, suffix)`` when conversion keeps ``word``, read in ``script``,
    or the start of it, as it is: one of
    :data:`~akademtranslit.tables.TECHNICAL_ABBREVIATIONS` or
    :data:`~akademtranslit.tables.TECHNICAL_NAMES`, alone or with a suffix
    after it, or a part beside an abbreviation; ``None`` otherwise (0.12.0).
    ``word`` is the end of ``text[:end]``; what follows it is read for
    ``MP3`` and ``MP4``, and what comes before it, in ``text`` and before
    that in ``before``, for ``TCP/IP`` and ``Wi-Fi``.

    Every direction keeps the abbreviation and converts the suffix:
    ``PDFga`` -> ``PDFга`` and back, and ``SSHda`` stays in the 2026
    alphabet, where the rules would write ``SŞda``. The parts of a word that
    a hyphen joins are words of their own (``PDF-fayl`` -> ``PDF-файл``). The
    abbreviation is in capitals. The suffix, in either alphabet, is

    * an Uzbek ending in lowercase (``PDFlashtirish`` -> ``PDFлаштириш``). Any
      other letters ``a``-``z`` keep the word whole: ``APIs``, the English
      plural, and, since 0.19.0, ``HTTPd``; or
    * capitals that :data:`STEM_SUFFIXES` matches whole, in a heading in
      capitals (``PDFLARGA`` -> ``PDFЛАРГА``), but not after ``ROM`` and
      ``RAM``, which are then Uzbek words (``ROMLAR`` -> ``РОМЛАР``).

    Since 0.19.0 such an ending is converted after any other abbreviation that
    stays in Latin too, two capitals ``A``-``Z`` or more with a letter that
    Uzbek does not have (:func:`foreign_word`): ``CRMga`` -> ``CRMга``,
    ``WHOning`` -> ``WHOнинг``, but ``CVss``.

    A name is in the spelling of the list, and its suffix is one that
    :data:`STEM_SUFFIXES` matches whole, in lowercase: ``Googleda`` ->
    ``Googleда``, but ``Bingo`` -> ``Бинго``. Since 0.19.0 it may be all in
    capitals, and its suffix too: ``GOOGLEDA`` -> ``GOOGLEДА``, ``WI-FI``; and
    the names of :data:`~akademtranslit.tables.MIXED_CASE_NAMES` stay as well,
    in their own spelling only: ``iPhoneni`` -> ``iPhoneни``.

    After an abbreviation of the list and ``/`` or a hyphen, a part of one to
    four Latin capitals (``A``-``Z``) stays too: ``TCP/IP``, ``PDF/A``,
    ``USB-A``; so do two to four of them before a suffix as after a name
    (``TCP/IPda`` -> ``TCP/IPда``). The abbreviation is the whole of the part
    before, and only the next part counts: ``TCP/IP/IT`` -> ``TCP/IP/ИТ``. An
    Uzbek word of four letters or fewer, in capitals, is not told from such a
    part: ``PDF-FAYL`` stays, a known limit.

    The ``F`` of ``°F`` stays (0.18.0).

    A mark before the suffix stays, as :func:`canonicalize_marks` writes it:
    ``PDF'ga`` -> ``PDFʼга`` (``ʻ`` after a ``G``), as in Latin. After
    ``CRM`` and ``iPhone`` it is ``ʼ`` in Latin, and Cyrillic has none:
    :func:`kept_in_cyrillic`. Anything else after the abbreviation makes it
    another word, which the rules convert (``PDFGen``, ``RAMAZON``). ``ROM``
    alone in a heading is the abbreviation, not ``rom``: a known limit.

    :data:`~akademtranslit.tables.KEPT_ABBREVIATIONS` and
    :data:`~akademtranslit.tables.KEPT_WORDS` stay as well (0.19.0):
    :func:`_kept_word`.
    """
    small = not "A" <= word[:1] <= "Z"
    if small and word[:2] not in _SMALL_BEGINNINGS:
        return None
    found = _kept_word(word, script, text, end, before)
    if found is not None:
        return found
    if word[:3].isupper():
        if word in _TECHNICAL_BEFORE_DIGITS:
            digits = _DIGITS_RE.match(text, end)
            if digits is not None and word + digits.group() in _TECHNICAL:
                return word, ""
        m = _TECHNICAL_RE.fullmatch(word)
        if m is not None:
            kept, marks, suffix = m.groups()
            if suffix == "s":
                return word, ""
            if not suffix:
                return _with_marks(kept, marks), ""
            if suffix.islower():
                # HTTPd. An ending in 1995 spelling is one in 2026 text too,
                # where validate finds it: PDFlashtirish.
                if _SMALL_LETTERS_RE.fullmatch(suffix) is not None and not (
                    _is_ending(kept, suffix, script) or _is_ending(kept, suffix, LATIN_1995)
                ):
                    return _with_marks(kept, marks) + suffix, ""
                return _with_marks(kept, marks), suffix
            if suffix.isupper() and not kept.startswith(_TECHNICAL_OR_UZBEK) and _is_suffix(suffix, script):
                return _with_marks(kept, marks), suffix
        m = _CAPITALS_NAME_RE.fullmatch(word)
        if m is not None:
            return _name_and_suffix(m, script, capitals=True)
    else:
        m = _NAME_RE.fullmatch(word)
        if m is not None:
            return _name_and_suffix(m, script)
        if small:
            return None
    m = _CAPITALS_RE.fullmatch(word)
    if m is not None:
        kept, marks, suffix = m.groups()
        if suffix.islower() and foreign_word(kept) and _is_ending(kept, suffix, script):
            return kept + (TUTUQ if marks else ""), suffix
    # What needs the text before the word: Fi of Wi-Fi, IP of TCP/IP.
    start = max(end - len(word), 0)
    if (text[start - 1] if start else before[-1:]) not in _JOINTS:
        if word == "F" and _AFTER_DEGREE_RE.search((before + text[max(start - 2, 0):start])[-2:]) is not None:
            return word, ""  # 68 °F: a unit, as °C, whose C no rule converts (0.18.0)
        return None
    left = (before + text[max(start - _REACH, 0):start])[-_REACH:]
    m = _NAME_END_RE.fullmatch(word)
    if m is not None and _AFTER_NAME_RE[m.group(1)].search(left) is not None:
        return _name_and_suffix(m, script, capitals=m.group(1).isupper())
    whole = _PART_RE.fullmatch(word) is not None
    m = None if whole else _PART_WITH_SUFFIX_RE.fullmatch(word)
    if not (whole or m is not None) or _AFTER_TECHNICAL_RE.search(left) is None:
        return None
    return (word, "") if whole else _name_and_suffix(m, script)


def _kept_word(word: str, script: str, text: str, end: int, before: str):
    """:func:`technical_abbreviation` of the words of
    :data:`~akademtranslit.tables.KEPT_ABBREVIATIONS` and
    :data:`~akademtranslit.tables.KEPT_WORDS` (0.19.0), or ``None``.

    The suffix is one that :data:`STEM_SUFFIXES` matches whole, in lowercase
    (``IDsi``, ``emailga``) or, in a heading, in capitals (``IDNI``,
    ``EMAILGA``); a lone ``s`` stays (``IDs``). ``IP``, ``AI`` and ``EU`` take
    none in capitals, and no abbreviation takes one that begins with a vowel:
    ``IPLAR``, ``AIDA``, ``EULAR`` and ``QRIM`` are other words. ``IP`` alone
    in a heading is the abbreviation, not ``ip``: a known limit. ``AI``
    before a hyphen and a number of two or three digits is petrol, ``AI-95``,
    which the rules convert.
    """
    m = _KEPT_RE.fullmatch(word)
    if m is None:
        if word in ("e", "E"):
            m = _BEFORE_MAIL_RE.match(text, end)
            return None if m is None or _kept_and_rest(m, script) is None else (word, "")
        m = _MAIL_RE.fullmatch(word)
        if m is None:
            return None
        start = max(end - len(word), 0)
        if _AFTER_E_RE.search((before + text[max(start - _REACH, 0):start])[-_REACH:]) is None:
            return None
    elif word == "AI" and _GRADE_RE.match(text, end) is not None:
        return None
    return _kept_and_rest(m, script)


def _kept_and_rest(m, script: str):
    """``(kept, suffix)`` of a match of a word that stays, the marks after it
    and the rest, or ``None`` if the rest makes it another word."""
    kept, marks, suffix = m.groups()
    if suffix == "s" and not marks:
        return kept + suffix, ""
    if suffix:
        if suffix.isupper():
            if not kept.isupper():
                return None
            if kept in KEPT_ABBREVIATIONS and (kept not in _KEPT_BEFORE_CAPITALS or suffix[0] in _VOWELS_IN_CAPITALS):
                return None
        elif not suffix.islower():
            return None
        if not _is_suffix(suffix, script):
            return None
    return kept + (TUTUQ if marks else ""), suffix  # SEOʼni: its O is not the letter oʻ


def kept_in_cyrillic(kept: str) -> str:
    """``kept``, what :func:`technical_abbreviation` keeps before a suffix, as
    Cyrillic text has it (0.19.0): without the mark after a name of
    :data:`~akademtranslit.tables.MIXED_CASE_NAMES` and after an abbreviation
    that stays by its letters, ``iPhoneʼga`` -> ``iPhoneга``, ``CRMʼga`` ->
    ``CRMга``. After the abbreviations and names of the other lists the mark
    stays, as 0.12.0 wrote it: ``PDFʼга``."""
    if kept[-1:] not in _MARKS:
        return kept
    head = kept[:-1]
    if head in _MIXED_CASE_NAMES or (head not in _TECHNICAL and foreign_word(head)):
        return head
    return kept


def unit_of_measurement(word: str, source: str, target: str, text: str, start: int, before: str = ""):
    """``(converted, suffix)`` when ``word``, read in ``source``, is one of
    :data:`~akademtranslit.tables.UNITS`, alone or before a suffix in lowercase
    that :data:`STEM_SUFFIXES` matches whole: the unit as ``target`` writes it,
    and the suffix; ``None`` otherwise, and when both are in one script
    (0.19.0). ``word`` begins at ``text[start]``; ``before`` is the end of what
    comes before ``text``.

    ``50 Hz`` <-> ``50 Гц``, ``5 kVt·soat`` -> ``5 кВт·соат``, ``Quvvati, kVt``
    -> ``Қуввати, кВт``. A mark before the suffix is dropped in Cyrillic and
    stays in Latin.

    Those of :data:`~akademtranslit.tables.UNITS_BESIDE_A_NUMBER` need a number
    before them (:func:`after_number`), or stand alone after a comma or an
    opening bracket: ``Chastota, Hz`` and ``Chastota (Hz)``.
    """
    if word[:2] not in UNIT_BEGINNINGS[source] or (source == CYRILLIC) == (target == CYRILLIC):
        return None
    m = _UNIT_RE[source].fullmatch(word)
    if m is None:
        return None
    unit, marks, suffix = m.groups()
    if suffix:
        if not (suffix.islower() and _is_suffix(suffix, source)):
            return None
    elif marks:
        return None
    if unit in _BESIDE_A_NUMBER and not after_number(text, start, before):
        if suffix or _BEFORE_ALONE_RE.search((before + text[max(start - 2, 0):start])[-2:]) is None:
            return None
        if _AFTER_ALONE_RE.match(text, start + len(word)) is None:
            return None
    converted = _UNITS[source][unit]
    return (_with_marks(converted, marks) if target != CYRILLIC else converted), suffix


def after_number(text: str, start: int, before: str = "") -> bool:
    """True if what ends at ``text[:start]``, after ``before``, is a number
    that a unit of measurement may follow (:func:`unit_of_measurement`; 0.19.0):
    right before it, or with a space between them, or a word for a large number
    (``100 ming Vt``) or a unit before ``/`` or ``·`` (``200 g/Vt``)."""
    return _AFTER_NUMBER_RE.search((before + text[max(start - _REACH, 0):start])[-_REACH:]) is not None


def _name_and_suffix(m, script: str, capitals: bool = False):
    """``(kept, suffix)`` of a match of a name, the marks after it and the
    rest of the word, or ``None`` if the rest is no suffix in lowercase or,
    with ``capitals``, in capitals."""
    kept, marks, suffix = m.groups()
    if suffix:
        if not (suffix.islower() or (capitals and suffix.isupper())):
            return None
        if not suffix_of_name(kept, _in_latin_1995(suffix, script)):
            return None
    if kept in _MIXED_CASE_NAMES:
        return kept + (TUTUQ if marks else ""), suffix
    return _with_marks(kept, marks), suffix


# --- the abbreviations of Uzbek (0.16.0) --------------------------------------------


def _abbreviation_forms() -> dict:
    """Orthography -> an abbreviation of
    :data:`~akademtranslit.tables.UZBEK_ABBREVIATIONS` as it writes it -> the
    same in every orthography. The forms of the list come before the ones all
    in capitals: ``МЧЖ`` is ``MChJ``, not ``MCHJ``."""
    out: dict = {CYRILLIC: {}, LATIN_1995: {}, LATIN_2026: {}}
    for case in (str, str.upper):
        for latin, cyrillic in UZBEK_ABBREVIATIONS:
            forms = {
                CYRILLIC: case(cyrillic),
                LATIN_1995: case(latin),
                LATIN_2026: case(map_word(latin, latin_1995_word_to_2026)),
            }
            for script, form in forms.items():
                out[script].setdefault(form, forms)
    return out


_UZBEK = _abbreviation_forms()
_UZBEK_RE = {
    script: re.compile("(" + _any_of(forms) + ")(" + _APOS_CLASS + "*)(.*)", re.DOTALL)
    for script, forms in _UZBEK.items()
}

# The abbreviations that are Roman numerals by their letters (DXX, MXX), and
# how the words begin that make them numerals: the year 520, not the service.
# A bölim or a guruh of 520 is less likely than one of the service, so the
# words of _ROMAN_COUNTED are not all here.
_NUMERAL_ABBREVIATIONS = frozenset(
    form for script in (LATIN_1995, LATIN_2026) for form in _UZBEK[script] if _ROMAN_NUMERAL_RE.fullmatch(form)
)
# Two words in capitals that are 1009 and 504 by their letters (0.19.0): mix, a
# nail, and div, a giant.
_NUMERAL_ABBREVIATIONS |= {"MIX", "DIV"}
_ROMAN_YEARS = ("yil", "asr", "bob", "jild", "tom", "йил", "аср", "боб", "жилд", "том")


def numeral_abbreviation(word: str, following: str = "") -> bool:
    """True if ``word``, a Roman numeral by its letters, is an abbreviation of
    :data:`~akademtranslit.tables.UZBEK_ABBREVIATIONS` (``DXX``, ``MXX``) or
    the word ``MIX`` or ``DIV`` (0.19.0), and ``following``, the word after
    it, does not say that it is a number: that word does not begin, in any
    case, with ``yil``, ``asr``, ``bob``, ``jild`` or ``tom`` (``DXX yil``;
    0.16.0), in Cyrillic too (``DXX йил``; 0.19.0)."""
    return word in _NUMERAL_ABBREVIATIONS and not following.lower().startswith(_ROMAN_YEARS)


def uzbek_abbreviation(word: str, source: str, target: str):
    """``(converted, suffix)`` when ``word``, read in ``source``, is one of
    :data:`~akademtranslit.tables.UZBEK_ABBREVIATIONS`, alone or with a suffix
    after it: the abbreviation as ``target`` writes it, and the suffix, which
    the rules convert; ``None`` otherwise, and when the two orthographies are
    the same (0.16.0).

    ``YTT`` -> ``ЯТТ`` and back, ``MÇJ`` -> ``МЧЖ``, ``МЧЖ`` -> ``MChJ``. The
    abbreviation is in capitals, as the list writes it or all in capitals
    (``MCHJ``); ``ytt`` and ``Ytt`` are words. The suffix is

    * any lowercase letters (``YTTlar``, ``ДХХнинг``), but for an ``h`` after
      ``S`` or ``C``, which is a part of the letter before it; or
    * capitals that :data:`STEM_SUFFIXES` matches whole, in a heading in
      capitals (``YTTLAR``). The abbreviation is then all in capitals too:
      ``МЧЖЛАР`` -> ``MCHJLAR``.

    A mark before the suffix is dropped in Cyrillic, which has none there
    (``MChJʼning`` -> ``МЧЖнинг``), and stays in Latin.
    """
    if source == target or not word[:2].isupper():
        return None
    m = _UZBEK_RE[source].fullmatch(word)
    if m is None:
        return None
    found, marks, suffix = m.groups()
    converted = _UZBEK[source][found][target]
    if suffix.isupper():
        if not found.isupper() or not _is_suffix(suffix, source):
            return None
        converted = converted.upper()
    elif suffix:
        if not suffix.islower() or (suffix[0] == "h" and found[-1] in "SC"):
            return None
    elif marks:
        return None
    if marks and target != CYRILLIC:
        converted = _with_marks(converted, marks)
        if target == LATIN_2026:
            converted = converted.replace(TURNED_COMMA, TUTUQ)
    return converted, suffix


def without_suffix_mark(word: str, script: str) -> str:
    """``word``, read as Latin in ``script``, without the mark that joins an
    Uzbek suffix in lowercase to an abbreviation: ``AQSh'ga`` -> ``AQShga``,
    ``BMTʼning`` -> ``BMTning`` (0.16.0). Cyrillic writes no mark there, and as
    a letter it would be ``ъ``.

    The abbreviation ends in two capitals or more (``OʻzMU'ga``). The mark
    stays after ``O`` and ``G``, where it is a part of the letter; after a
    Roman numeral; and before anything that is not a suffix (``MAʼno``)."""
    if _MARKS.isdisjoint(word) or word.islower():
        return word
    at = len(word)
    while at and not word[at - 1].isupper():
        at -= 1
    if at and word[at - 1] in "SC" and word[at:at + 1] == "h":
        at += 1
    end = at
    while end < len(word) and word[end] in _MARKS:
        end += 1
    head, suffix = word[:at], word[end:]
    if not at or end == at or not suffix.islower() or head[-1] in "oOgG":
        return word
    if not _case_mask(head).replace(_NO_CASE, "").endswith(_UPPER * 2) or is_roman_numeral(head):
        return word
    # -ka after a K and -qa after a Q; -dagi before the suffixes of a noun.
    lower = canonicalize_marks(suffix)
    if lower[0] in "kq" and lower[0] == head[-1].lower():
        lower = "g" + lower[1:]
    before, dagi, after = lower.partition("dagi")
    if _is_suffix(lower, script) or (dagi and _is_suffix(before + dagi, script) and _is_suffix(after, script)):
        return head + suffix
    return word


#: The letters that a word in capitals may have for its ``TS`` to be ``ТС``
#: (:func:`capitals_with_ts`): ``oʻ gʻ sh ch`` are one each.
MAX_CAPITALS_WITH_TS = 5
_LETTERS_1995_RE = re.compile(f"[og]{TURNED_COMMA}|[sc]h|[^{TURNED_COMMA}{TUTUQ}]", re.DOTALL)


def capitals_with_ts(word: str, cyrillic: str, script: str, lexicon=None) -> str:
    """``cyrillic``, what the rules and ``lexicon`` write for the Latin
    ``word``, with ``ТС`` for ``Ц`` when the word is most likely an
    abbreviation (0.16.0): ``OITS`` -> ``ОИТС``, ``RTSga`` -> ``РТСга``.

    That is a word all in capitals, or its capitals before a suffix in
    lowercase, of at most :data:`MAX_CAPITALS_WITH_TS` letters. It is not when
    it is one of :data:`~akademtranslit.tables.TS_SHORT_WORDS` (``BLITS``) or a
    stem of ``lexicon``; nor when it begins with ``TS`` and has a vowel
    (``TSEX``, ``TSIRK``). So in a heading in capitals ``LITSEY`` and
    ``KONSTITUTSIYA`` are as before, being longer. Known limits: a longer
    abbreviation (``RTSLAR``), and a short name that is not in the lists."""
    if "TS" not in word or "Ц" not in cyrillic:
        return cyrillic
    mask = _case_mask(word)
    starts = _unit_starts(mask)
    end = starts[1] if len(starts) == 2 else len(word)
    if len(starts) > 2 or _LOWER in mask[:end]:
        return cyrillic
    lower = canonicalize_marks(word[:end].lower())
    if script == LATIN_2026:
        lower = latin_2026_word_to_1995(lower)
    if len(_LETTERS_1995_RE.findall(lower)) > MAX_CAPITALS_WITH_TS or lower in TS_SHORT_WORDS:
        return cyrillic
    if lexicon is not None and lexicon.get(lower) is not None:
        return cyrillic
    if lower.startswith("ts") and not LATIN_VOWELS.isdisjoint(lower):
        return cyrillic
    return cyrillic.replace("Ц", "ТС")


# A Roman numeral as roman_numeral_suffix reads it, and the letters after it.
_ROMAN_AND_LETTERS_RE = re.compile("([IVX]{2,})([^\\W\\d_]+)")


def kept_and_suffix(word: str, script: str, text: str = "", end: int = 0, before: str = ""):
    """:func:`technical_abbreviation` of ``word``, or the numeral and the
    Cyrillic suffix of a word such as ``IIIда``, which conversion to Cyrillic
    writes too (:func:`roman_numeral_suffix`); ``None`` otherwise (0.12.0).
    :func:`~akademtranslit.fold_homoglyphs` and
    :func:`~akademtranslit.validate` read the two parts of such a word on
    their own: that they are in two alphabets is no slip."""
    found = technical_abbreviation(word, script, text, end, before)
    if found is not None:
        return found
    m = _ROMAN_AND_LETTERS_RE.fullmatch(word)
    if m is None or not is_roman_numeral(m.group(1)):
        return None
    numeral, suffix = m.groups()
    if not (suffix.islower() and all(CYRILLIC_FIRST <= ord(ch) <= CYRILLIC_LAST for ch in suffix)):
        return None
    return (numeral, suffix) if _is_suffix(suffix, script) else None


# The month names that Cyrillic writes with ь when they stand alone (январь,
# сентябрь); with a suffix they have none (январда, сентябрда). mart, may and
# avgust have none.
_SOFT_SIGN_MONTHS = frozenset((
    "yanvar", "fevral", "aprel", "iyun", "iyul",
    "sentabr", "sentyabr", "oktabr", "oktyabr", "noyabr", "dekabr",
))


# The hyphens after which a lone е or e is the e of e-ilova: U+002D
# HYPHEN-MINUS, U+2010 HYPHEN and U+2011 NON-BREAKING HYPHEN.
_E_PREFIX_HYPHENS = frozenset("-\N{HYPHEN}\N{NON-BREAKING HYPHEN}")

#: The lone letter of ``е-илова`` in Cyrillic, in both cases, and how Latin
#: writes it: ``e``, not ``ye``. Written by code point: Cyrillic ``е``
#: (U+0435) and Latin ``e`` look alike.
E_PREFIX_TO_LATIN = {"е": "e", "Е": "E"}

#: The lone letter of ``e-ilova`` in Latin, in both cases, and how Cyrillic
#: writes it: ``е`` (U+0435), not ``э``.
E_PREFIX_TO_CYRILLIC = {"e": "е", "E": "Е"}


def e_prefix(text: str, end: int) -> bool:
    """True if a hyphen (``-``, U+2010 or U+2011) and a letter follow
    ``text[:end]``.

    :func:`~akademtranslit.convert` reads a word that is the one letter ``е``
    or ``e``, and that a hyphen and a letter follow, as the ``e`` of
    ``e-ilova``, ``e-imzo``, ``e-xat`` -- the ``е-`` that the official
    spelling dictionary writes ``e-`` -- when it converts it to the other
    script, by :data:`E_PREFIX_TO_LATIN` and :data:`E_PREFIX_TO_CYRILLIC`:
    ``е-илова`` -> ``e-ilova`` (not ``ye-ilova``), ``E-imzo`` -> ``Е-имзо``
    (not ``Э-имзо``). An ``e`` with no hyphen after it (``e``, ``eʼlon``)
    and ``ye-`` keep the letter rules.
    """
    return text[end:end + 1] in _E_PREFIX_HYPHENS and text[end + 1:end + 2].isalpha()


def month_soft_sign(word: str, cyrillic: str) -> str:
    """``cyrillic``, the Cyrillic of the Latin ``word``, with the ``ь`` of a
    month name that stands alone: yanvar -> январь, SENTABR -> СЕНТЯБРЬ.

    ``word`` is the word as it stands in the text. Only a whole word that is a
    month name gets the ``ь``: with a suffix it has none (yanvarda ->
    январда, SENTABRda -> СЕНТЯБРда), and ``mart``, ``may`` and ``avgust``
    have none. It takes the case of the letter before it.
    """
    if word.lower() not in _SOFT_SIGN_MONTHS:
        return cyrillic
    return cyrillic + ("Ь" if cyrillic[-1:].isupper() else "ь")


# --- dates -------------------------------------------------------------------------

# A number with no letter or digit before it, and the one hyphen (U+002D, or
# U+2011 NON-BREAKING HYPHEN) or the one space (U+0020, or U+00A0 NO-BREAK
# SPACE) after it. [^\W_] is a letter or a digit.
_NUMBER_HYPHEN_RE = re.compile(r"(?<![^\W_])([0-9]+)([-\N{NON-BREAKING HYPHEN}])")
_NUMBER_SPACE_RE = re.compile(r"(?<![^\W_])([0-9]+)([ \N{NO-BREAK SPACE}])")

# The days of a month as they are written: 1 to 31, without a leading zero.
_DAYS = frozenset(str(day) for day in range(1, 32))

# A month name, lowercase, with the possessive -i and a case ending, each if
# it is there. A closed list, not any letters: 3 marta (three times), 5-martaba,
# 2-maydon are not dates. The Latin side has both spellings of sentabr and
# oktabr, which latin_1995 <-> latin_2026 keeps, and gacha in both alphabets.
_CYRILLIC_MONTH_RE = re.compile(
    "(?:январ|феврал|март|апрел|май|июн|июл|август|сентябр|октябр|ноябр|декабр)ь?"
    "и?(?:нинг|ни|га|да|дан|даги|гача)?"
)
_LATIN_MONTH_RE = re.compile(
    "(?:yanvar|fevral|mart|aprel|may|iyun|iyul|avgust|sentabr|sentyabr|oktabr|oktyabr|noyabr|dekabr)"
    "i?(?:ning|ni|ga|da|dan|dagi|gacha|gaça)?"
)

# What makes a number before yil a count of years (0.19.0), in lowercase: 1000
# yillik, 2000 yil avval. The same in both Latin alphabets; yil avvalida is a date.
_YEARS_COUNTED_RE = re.compile(
    "yilli[kg]|yil[ \N{NO-BREAK SPACE}](?:avval|oldin|ilgari|muqaddam|burun)(?![^\\W_]|" + _APOS_CLASS + ")"
)
_YEARS_COUNTED_REACH = 16  # more than the longest of them and the character after it


def dates(text: str, target: str, crossed=None) -> str:
    """``text``, converted to ``target``, with the separator after the number
    of a year or of a day of the month as ``target`` writes it, where the word
    after the number comes from the other script.

    Cyrillic writes no hyphen there (the 1956 spelling rules, paragraph 47):
    ``1956 йил 22 сентябрь``. Latin writes one (Resolution No. 339 of 1995,
    rule 56): ``1991-yil 1-sentabr``. Other ordinals keep the hyphen in both:
    ``5-sinf``, ``39-son``, ``60-yillar``.

    ``crossed`` holds the offsets in ``text`` at which a word starts that was
    read in the other script: in ``latin_1995`` or ``latin_2026`` when
    ``target`` is Cyrillic, in Cyrillic when ``target`` is Latin. Only a
    number followed by such a word is written anew. Within one script --
    ``latin_1995`` <-> ``latin_2026``, or an orthography to itself -- the
    separator is the author's and stays: ``2026 yil`` stays ``2026 yil``,
    ``1991-йил`` stays ``1991-йил``. With ``crossed`` left out, every word
    counts as read in the other script.

    A number counts when no letter or digit comes before it and one hyphen or
    one space comes after it, and then:

    * to Cyrillic, ``-`` becomes a space and U+2011 NON-BREAKING HYPHEN
      becomes U+00A0 NO-BREAK SPACE, after a number of three or four digits
      (no leading zero) followed by a word that begins with ``йил``, or after
      a day, 1 to 31, followed by a month name;
    * to ``latin_1995`` and ``latin_2026``, a space becomes ``-`` and U+00A0
      becomes U+2011, after a year from 1000 to 2099 followed by a word that
      begins with ``yil`` -- a smaller number is a count, ``5 yil`` -- or
      after a day followed by a month name.

    A month name is one of the twelve, with ``ь``, the possessive ``-i`` and
    a case ending (``нинг ни га да дан даги гача``), each if it is there; the
    word is compared in lowercase.

    Some words say that a number of 1000 to 2099 is a count of years, and the
    space stays (0.19.0): ``-yillik`` and ``-yilligi`` (``1000 йиллик тарих``
    -> ``1000 yillik tarix``), and ``avval``, ``oldin``, ``ilgari``,
    ``muqaddam`` and ``burun`` after ``yil`` (``2000 йил аввал`` -> ``2000 yil
    avval``, 2000 years ago). Known limit: ``2000 йил давомида``, for 2000 years
    or in the year 2000, is read as the year: ``2000-yil davomida``.
    """
    if target == CYRILLIC:
        number, date = _NUMBER_HYPHEN_RE, _cyrillic_date
    else:
        number, date = _NUMBER_SPACE_RE, _latin_date
    if crossed is None:
        return number.sub(date, text)
    return number.sub(lambda match: date(match) if match.end() in crossed else match.group(), text)


def _word_after(match) -> str:
    """The word right after ``match``, lowercase, or ``""``. The run there,
    with any quote mark before the word: a quoted word is not a date's
    (``2026 ʼyilʼ`` stays as it is), as before 0.6.1."""
    word = _WORD_RE.match(match.string, match.end())
    return word.group().lower() if word else ""


def _cyrillic_date(match) -> str:
    number, word = match.group(1), _word_after(match)
    year = 3 <= len(number) <= 4 and number[0] != "0" and word.startswith("йил")
    day = number in _DAYS and _CYRILLIC_MONTH_RE.fullmatch(word) is not None
    if not (year or day):
        return match.group()
    return number + (" " if match.group(2) == "-" else "\N{NO-BREAK SPACE}")


def _latin_date(match) -> str:
    number, word = match.group(1), _word_after(match)
    year = len(number) == 4 and 1000 <= int(number) <= 2099 and word.startswith("yil")
    if year:
        start = match.end()
        year = _YEARS_COUNTED_RE.match(match.string[start:start + _YEARS_COUNTED_REACH].lower()) is None
    day = number in _DAYS and _LATIN_MONTH_RE.fullmatch(word) is not None
    if not (year or day):
        return match.group()
    return number + ("-" if match.group(2) == " " else "\N{NON-BREAKING HYPHEN}")

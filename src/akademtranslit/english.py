"""English passages in Uzbek text (0.11.0).

Uzbek Latin and English share their letters, and an English sentence, title
or address inside Uzbek text is converted as Uzbek by default: ``The study``
becomes ``Тҳе студй`` in Cyrillic, and ``She`` becomes ``Şe`` in the 2026
alphabet. :func:`english_spans` finds the passages that look English, so
that :func:`~akademtranslit.convert` can keep them as they are
(``skip_english=True``). It is a heuristic, not language identification: it
has no dictionary, only the small words of English and the signs that a word
is Uzbek, and it would rather miss an English passage than keep an Uzbek one.

>>> from akademtranslit import english_spans
>>> text = "Annotatsiya. The article describes the role of the family in society."
>>> [text[a:b] for a, b in english_spans(text)]
['The article describes the role of the family in society.']
"""

from __future__ import annotations

import re

from .rules import CYRILLIC_WORD, _words, word_class
from .russian import _LINE_ENDS, _SENTENCE_ENDS, _quotes, _trimmed, _with_quotes

#: The English function words that are no Uzbek word: none of them is a form
#: of the Uzbek texts of ``evaluation/``. A passage has one of them, or
#: ``of`` or ``and`` (:data:`LINKING_WORDS`), to be read as English.
STRONG_WORDS = frozenset(
    "the for with from that this which are was were by have has been their its between these those such than into "
    "about under other when where who will would can could should might must each both during through after before "
    "while because however therefore how what there they she our your had does".split()
)

#: The two most frequent English function words that Uzbek texts have too
#: (``анд``, ``оф``): weaker than :data:`STRONG_WORDS`.
LINKING_WORDS = frozenset(("of", "and"))

#: English function words that are Uzbek words too (``but`` an idol, ``may``
#: the month, ``it`` a dog, ``his`` a feeling, ``on``, ``do``, ``no``) or are
#: too short to tell. They only count beside the others.
HELPER_WORDS = frozenset(
    "over but may not in is to on it or he his do a an as at be if no so up most us me we you her my did all any some "
    "more one two new then them only also being".split()
)

#: Uzbek function words that are no English word, in both Latin
#: orthographies. A passage with one of them is not English.
UZBEK_WORDS = frozenset(
    "va bilan uchun u\u00e7un hamda yoki ushbu u\u015fbu bir bu mazkur kerak emas mumkin yil edi esa lekin ammo kabi "
    "keyin har uning ular shuningdek \u015funingdek barcha bar\u00e7a degan deb".split()
)

#: English words of the names of organisations, of addresses and of documents
#: (0.12.0): a closed list, for the passages with no function word
#: (``Limited Liability Company``, ``12 Garden Street``). None of them is an
#: Uzbek word: Uzbek has ``universitet``, ``shartnoma``, ``koʻcha``. A few are
#: in the texts of ``evaluation/`` all the same, in the English names there
#: (``limited``, ``trade``, ``road``); words that Uzbek has taken as they are
#: (``bank``, ``park``, ``order``, ``total``, ``form``) are not here.
NAME_WORDS = frozenset(
    "limited liability company corporation llc inc jsc enterprise association foundation organization "
    "organisation council commission committee ministry department division branch authority agency institute "
    "university college academy school faculty hospital society federation chamber headquarters joint venture "
    "partnership development trade business affairs internal national international government republic museum "
    "airport center centre union board state customs foreign training management engineering languages teachers "
    "supreme registered street road avenue lane square boulevard building floor apartment suite room district "
    "town village county province address postal united kingdom states north south east uzbekistan tashkent "
    "samarkand bukhara fergana karakalpakstan contract agreement certificate license licence invoice report "
    "statement application request approval approved annual number date name surname signature signed stamp page "
    "annex appendix rules decree resolution minutes attorney issued valid amount goods terms confidential notice "
    "rights reserved keywords director manager chief deputy head chairman president secretary accountant minister "
    "officer engineer private european asian fund telephone textile sales administration tourism children".split()
)

#: Those of them that name a street: with a number, an address.
STREET_WORDS = frozenset(("street", "road", "avenue", "lane", "square", "boulevard"))

#: The words a passage must have to be read as English.
MIN_WORDS = 3

#: The signs of English a passage must have: its function words, and the words
#: with an English spelling (:data:`_ENGLISH_SPELLING_RE`).
MIN_SIGNS = 3

#: One word in this many, at least, is a sign of English.
WORDS_PER_SIGN = 4

#: There are more than this many signs of English for each word that ends, or
#: begins, as an Uzbek word often does and an English one seldom
#: (``jurnali``, ``maktabda``; but ``coli``, ``agenda``).
SIGNS_PER_DOUBT = 5

# Spellings that Uzbek has not, in either Latin orthography: w; c but in ch;
# th, ph, ght, tion, ou; y after a consonant at the end (study, quality). In
# evaluation/lexuz-2026-12, fewer than one word in 10,000 has one of those
# after c.
_ENGLISH_SPELLING_RE = re.compile("w|c(?!h)|th|ph|ght|tion|ou|[b-df-hj-np-tv-xz]y$")

# The end of an Uzbek word, in lowercase and in both Latin orthographies,
# that hardly any English word has (cardigan, wadi).
_UZBEK_END_RE = re.compile(
    "[^\\W\\d_](?:lar(?:i|ni|ga|da|dan|ning)|dagi|[rs]ini|igi|sida|[iln]gan|[alnr]di|[ay]pti|iy|iya"
    "|li\u015fi|lishi|inchi|in\u00e7i|qa|lsin|lik|moq)$"
)

# Those of them that no known name has: the only ones read in a word that
# begins with a capital letter (not Michigan, Navoiy, Hindi).
_UZBEK_NAME_END_RE = re.compile(
    "[^\\W\\d_](?:lar(?:i|ni|ga|da|dan|ning)|dagi|igi|sida|[ln]gan|li\u015fi|lishi|inchi|in\u00e7i|lsin|moq)$"
)

# The marks of oʻ and gʻ, and the mark between two letters: ʻ, ‘ and ` after
# o and g; ' ’ and ʼ but before the end of an English word (don't, o'clock).
_UZBEK_MARK_RE = re.compile(
    "[og][\u02bb\u2018`]|[^\\W\\d_]['\u2019\u02bc](?!(?:s|t|d|m|ll|ve|re|clock)?$)"
)

# A q that no u follows, and the letters of the 2026 alphabet.
_UZBEK_LETTER_RE = re.compile("q(?!u|$)|[\u015f\u00e7\u011f\u00f6]")

# The ends of a noun with a possessive or a case after two letters, and the
# first letter x: signs of Uzbek that some English words have too.
_DOUBT_RE = re.compile("[^\\W\\d_]{2}(?:[b-df-hj-np-tv-xz]i|ga|da|dan)$|^x[^\\W\\d_]")

# In a name, a sign of Uzbek in a capitalized word too: Yangi, Samarqand.
_UZBEK_SIGNS = (_UZBEK_END_RE, _UZBEK_MARK_RE, _UZBEK_LETTER_RE, _DOUBT_RE)

# Abbreviations in capitals that are Uzbek function words in lowercase.
_NOT_WORDS = frozenset(("VA", "BU", "ESA", "DEB", "HAR"))

# The quotes a passage may be in, and brackets.
_QUOTE_PAIRS = {"\u00ab": "\u00bb", "\u201e": "\u201c", "\u201c": "\u201d", '"': '"', "(": ")", "[": "]"}

# Abbreviations before a dot that does not end the sentence: titles, and
# those of references and addresses.
_ABBREVIATIONS = frozenset(
    "al cf ch co corp dept dr ed eds eq etc fig figs inc jr ltd mr mrs ms no nos p pp prof ref refs sec sr st univ vol "
    "vols vs".split()
)
_LONGEST_ABBREVIATION = max(map(len, _ABBREVIATIONS))

# After the dot of these, too, the sentence goes on: Medicine. – 2019. – P. 5.
_GOES_ON = frozenset(",;:/-\u2010\u2011\u2012\u2013\u2014")

_LATIN_RE = re.compile("[A-Za-z]")
_DIGIT_RE = re.compile("[0-9]")

# The end of an ordinal, after its number: 3rd floor.
_ORDINALS = frozenset(("st", "nd", "rd", "th"))

# What _read finds.
ENGLISH, NAME, UZBEK, SHORT, OTHER = "english", "name", "uzbek", "short", "other"


def english_spans(text: str) -> list:
    """The passages of ``text`` that look English, as ``(start, end)``
    pairs, in order: ``text[start:end]`` is the passage, without the spaces
    around it. Empty text, or text with none, gives ``[]``.

    A passage is a sentence, or a part of one between two Cyrillic words, or
    the text inside a quote or brackets in one -- ``«…»``, ``„…“``, ``“…”``,
    ``"…"``, ``(…)``, ``[…]``, opened and closed on one line. A sentence is
    the text up to ``.``, ``!``, ``?`` or ``…`` before a character that is
    not a letter or a digit, or to the end of a line. It goes on after the
    dot of an initial or an abbreviation (``J. Smith``, ``Vol. 5``) and
    before a lowercase letter, a comma or a dash, so that a reference is one
    passage. A sentence is read without its quotes, and each quote on its
    own. Either is English when

    * it has at least :data:`MIN_WORDS` (3) words, and none with a sign of
      Uzbek: a word of :data:`UZBEK_WORDS`, an ending as ``-lari``,
      ``-dagi``, ``-ligi``, or, in a word in lowercase, ``oʻ``, ``gʻ``,
      ``ş``, ``ç``, ``ğ``, ``ö``, ``q`` without ``u``;
    * one of its words in :data:`WORDS_PER_SIGN` (4), at least, is a sign of
      English: a function word (:data:`STRONG_WORDS`, :data:`LINKING_WORDS`,
      :data:`HELPER_WORDS`), or a word with an English spelling: ``w``, ``c``
      but in ``ch``, ``th``, ``ph``, ``ght``, ``tion``, ``ou``, or ``y`` at
      the end after a consonant. There are more than
      :data:`SIGNS_PER_DOUBT` (5) of them for each word in lowercase that
      ends as ``jurnali`` or ``maktabda``, and half of the passage, at least,
      is from the first one to the last;
    * and these words are enough: two different ones of
      :data:`STRONG_WORDS`; or one of those, in at least :data:`MIN_SIGNS`
      (3) signs that have another function word or are more than two thirds
      of the words; or ``of`` or ``and`` and an English spelling, in signs
      that are more than half of the words (``University of Cambridge``).

    A capitalized word is a sign of Uzbek by its ending alone: names stay in
    English text. A passage all in capitals is read as in lowercase.

    A name with no function word is found by the words of :data:`NAME_WORDS`
    (0.12.0), a short closed list: ``Limited Liability Company``. The passage
    has one of them, none of its other words looks Uzbek, a capitalized one
    either (``Yangi``, ``Samarqand``), and more than half of its words are
    signs of English, those of the list included; or it is an address, with a
    word for a street and a number (``12 Garden Street``). A word in lowercase
    that is no sign is not the last one, and there is at most one in four. A
    name may have two words, both signs, when it is a sentence of its own
    (``Annual report``); in quotes or brackets it has three or more, and
    between Cyrillic words none is looked for.

    >>> text = "Maqola «The role of water in the region» deb nomlangan."
    >>> [text[a:b] for a, b in english_spans(text)]
    ['The role of water in the region']

    An English sentence is one passage, its quotes in it, but for a quote
    with a sign of Uzbek, which is left out. In a sentence that is not
    English, each English quote is a passage. A sentence of one or two words
    between two English ones is a passage too (``Results.``).

    A heuristic, not language identification: a title with no function word
    and none of the words of names (``Digital games for children``) is missed;
    name it in ``Protect(terms=...)`` to keep it. Of the 80 English passages
    of ``evaluation/english-2026-12``, it finds 68, and nothing in the
    Uzbek texts there.

    >>> [text[a:b] for text in ["Limited Liability Company", "12 Garden Street"] for a, b in english_spans(text)]
    ['Limited Liability Company', '12 Garden Street']
    >>> english_spans("Digital games")
    []
    """
    if _LATIN_RE.search(text) is None:
        return []
    spans = []
    start = 0
    for i, ch in enumerate(text):
        if ch in _LINE_ENDS:
            spans += _line(text, start, i)
            start = i + 1
    spans += _line(text, start, len(text))
    return spans


def _line(text: str, start: int, end: int) -> list:
    """The English passages of the line ``text[start:end]``: those of each
    part of it between two Cyrillic words."""
    if _LATIN_RE.search(text, start, end) is None:
        return []
    spans = []
    first = start
    for match in _words(text, start, end):
        if word_class(match.group()) == CYRILLIC_WORD:
            spans += _stretch(text, first, match.start(), False)
            first = match.end()
    return spans + _stretch(text, first, end, first == start)


def _stretch(text: str, start: int, end: int, whole: bool) -> list:
    """The English passages of ``text[start:end]``, a line (``whole``) or a
    part of one with no Cyrillic word."""
    if _LATIN_RE.search(text, start, end) is None:
        return []
    quotes = _quotes(text, start, end, _QUOTE_PAIRS)
    read = []
    for a, b, inner in _with_quotes(_sentences(text, start, end, dict(quotes)), quotes):
        outside, last = [], a
        for o, c in inner:
            outside.append((last, o + 1))
            last = c
        outside.append((last, b))
        read.append((a, b, inner, _read(text, outside, 2 if whole else 0)))
    kinds = _joined([kind for _, _, _, kind in read])
    spans = []
    for (a, b, inner, _), kind in zip(read, kinds):
        if kind in (ENGLISH, NAME):
            # The sentence, but for a quote with a sign of Uzbek.
            last = a
            for o, c in inner:
                if _read(text, [(o + 1, c)]) == UZBEK:
                    spans += _trimmed(text, last, o + 1)
                    last = c
            spans += _trimmed(text, last, b)
        else:
            for o, c in inner:
                if _read(text, [(o + 1, c)], MIN_WORDS) in (ENGLISH, NAME):
                    spans += _trimmed(text, o + 1, c)
    return spans


def _joined(kinds: list) -> list:
    """``kinds``, of the sentences of a line in order, with each run of
    ``SHORT`` ones between two ``ENGLISH`` ones made ``ENGLISH``; a
    ``NAME`` may be among them."""
    out = list(kinds)
    last = None
    for i, kind in enumerate(kinds):
        if kind == ENGLISH:
            if last is not None:
                out[last:i] = [ENGLISH] * (i - last)
            last = i
        elif kind not in (SHORT, NAME):
            last = None
    return out


def _sentences(text: str, start: int, end: int, closes: dict) -> list:
    """``(start, end)`` of each sentence of ``text[start:end]``, in order;
    ``closes`` has the quotes, opening -> closing, whose inside ends none."""
    out = []
    first = i = start
    while i < end:
        if i in closes:
            i = closes[i] + 1
            continue
        if text[i] in _SENTENCE_ENDS:
            mark = i
            while i < end and text[i] in _SENTENCE_ENDS:
                i += 1
            if i == end or not (text[i].isalnum() or _goes_on(text, first, mark, i, end)):
                out.append((first, i))
                first = i
            continue
        i += 1
    if first < end:
        out.append((first, end))
    return out


def _goes_on(text: str, first: int, mark: int, after: int, end: int) -> bool:
    """True if the sentence that starts at ``first`` goes on after the marks
    ``text[mark:after]``: one dot, after an initial or an abbreviation, or
    before a lowercase letter, a comma or a dash."""
    if text[mark:after] != ".":
        return False
    k = mark
    while k > first and mark - k <= _LONGEST_ABBREVIATION and text[k - 1].isalpha():
        k -= 1
    if mark - k == 1 or text[k:mark].lower() in _ABBREVIATIONS:
        return True
    while after < end and text[after].isspace():
        after += 1
    return after < end and (text[after] in _GOES_ON or text[after].islower())


def _uzbek(word: str, capitals: bool = False) -> bool:
    """True if ``word``, a Latin word, has a sign that it is Uzbek.
    ``capitals``: every word of the passage is in capitals, so that this one
    is read as in lowercase."""
    lower = word.lower()
    if lower in UZBEK_WORDS:
        return capitals or word not in _NOT_WORDS
    if not (capitals or word[0].islower()):
        return _UZBEK_NAME_END_RE.search(lower) is not None
    return any(sign.search(lower) is not None for sign in (_UZBEK_END_RE, _UZBEK_MARK_RE, _UZBEK_LETTER_RE))


def _read(text: str, parts: list, least: int = 0) -> str:
    """What the parts ``(start, end)`` of ``text``, read together, are:
    ``ENGLISH``, ``NAME`` (an English name of ``least`` words or more, when
    ``least`` is not 0), ``UZBEK`` (a sign of Uzbek), ``SHORT`` (fewer than
    :data:`MIN_WORDS` words) or ``OTHER`` (see :func:`english_spans`)."""
    found = [match for a, b in parts for match in _words(text, a, b)]
    words = [match.group() for match in found]
    # A word in capitals among others that are not is an abbreviation, not a
    # function word: WHO, IT, US.
    capitals = all(word.isupper() for word in words)
    if any(_uzbek(word, capitals) for word in words):
        return UZBEK
    kind = _sentence(words, capitals)
    if kind != ENGLISH and least and len(words) > 1:
        # 3rd: the letters after a number are the end of an ordinal.
        ordinals = {n for n, match in enumerate(found)
                    if match.group().lower() in _ORDINALS and _DIGIT_RE.match(text, max(match.start() - 1, 0))}
        number = any(_DIGIT_RE.search(text, a, b) is not None for a, b in parts)
        if _name(words, capitals, ordinals, number, least):
            return NAME
    return kind


def _name(words: list, capitals: bool, ordinals: set, number: bool, least: int) -> bool:
    """True if ``words``, a passage with no sign of Uzbek, are an English
    name of ``least`` words or more, or an address (see
    :func:`english_spans`). ``ordinals`` has the places of the words that end
    an ordinal; ``number``: the passage has a number."""
    count = signs = names = loose = 0
    street = last_is_loose = uzbek = False
    for n, word in enumerate(words):
        lower = word.lower()
        plain = capitals or len(word) == 1 or not word.isupper()
        last_is_loose = False
        if lower in NAME_WORDS:
            names += 1
            street = street or lower in STREET_WORDS
        elif n in ordinals or _ENGLISH_SPELLING_RE.search(lower) is not None:
            pass
        elif plain and (lower in STRONG_WORDS or lower in LINKING_WORDS or lower in HELPER_WORDS):
            pass
        elif len(word) == 1:
            continue  # an initial, or a letter of P.O.
        else:
            count += 1
            uzbek = uzbek or any(sign.search(lower) is not None for sign in _UZBEK_SIGNS)
            if not capitals and word[0].islower():
                loose += 1
                last_is_loose = True
            continue
        count += 1
        signs += 1
    if not names or last_is_loose or loose * 4 > count:
        return False
    if street and number and count > 1:
        return True
    return not uzbek and count >= least and (signs * 2 > count if count > 2 else signs == count == 2)


def _sentence(words: list, capitals: bool) -> str:
    """Whether ``words``, a passage with no sign of Uzbek, are English by
    their function words: ``ENGLISH``, ``SHORT`` or ``OTHER``."""
    if len(words) < MIN_WORDS:
        return SHORT
    strong = set()
    signs = linking = spelled = doubts = 0
    first = last = None
    for n, word in enumerate(words):
        lower = word.lower()
        plain = capitals or len(word) == 1 or not word.isupper()
        if plain and lower in STRONG_WORDS:
            strong.add(lower)
        elif plain and lower in LINKING_WORDS:
            linking += 1
        elif plain and lower in HELPER_WORDS:
            pass
        elif _ENGLISH_SPELLING_RE.search(lower) is not None:
            spelled += 1
        else:
            if (capitals or word[0].islower()) and _DOUBT_RE.search(lower) is not None:
                doubts += 1
            continue
        signs += 1
        first = n if first is None else first
        last = n
    if signs * WORDS_PER_SIGN < len(words) or signs <= doubts * SIGNS_PER_DOUBT:
        return OTHER
    # The signs are all in one part of it: a name in a sentence that is not.
    if (last - first + 1) * 2 < len(words):
        return OTHER
    if strong:
        # One function word may be of a name: Word for Mac.
        functions = signs - spelled
        enough = len(strong) > 1 or (signs >= MIN_SIGNS and (functions > 1 or signs * 3 > len(words) * 2))
    else:
        enough = linking and spelled and signs * 2 > len(words)
    return ENGLISH if enough else OTHER

"""Russian passages in Cyrillic text (0.8.0).

Uzbek Cyrillic and Russian share most of their letters, and a Russian
sentence or quote inside Uzbek text is converted as Uzbek by default.
:func:`russian_spans` finds the passages that look Russian, so that
:func:`~akademtranslit.convert` can keep them as they are
(``skip_russian=True``). It is a heuristic, not language identification:
it reads letters and a short list of words, and short or unusual passages
are missed or misread.

>>> from akademtranslit import russian_spans
>>> text = "Ҳисобот тайёр. Мы ещё не закончили работу."
>>> [text[a:b] for a, b in russian_spans(text)]
['Мы ещё не закончили работу.']
"""

from __future__ import annotations

from .detection import _RUSSIAN_LETTERS, _UZBEK_LETTERS
from .rules import CYRILLIC_WORD, _words, word_class

#: The Russian function words that :func:`russian_spans` counts, in
#: lowercase: prepositions, conjunctions, particles and pronouns that Uzbek
#: does not write as words of their own.
RUSSIAN_FUNCTION_WORDS = frozenset(
    "в во на и с со по для от из что как это не к о об при или но же бы ли "
    "его её их он она они мы вы я".split()
)

#: The Cyrillic words a passage must have to be read as Russian.
MIN_WORDS = 3

#: The distinct function words a passage without ``щ`` or ``ы`` must have.
MIN_FUNCTION_WORDS = 2

# What ends a sentence, and a line: the line ends of str.splitlines().
_SENTENCE_ENDS = frozenset(".!?\u2026")
_LINE_ENDS = frozenset("\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029")

# The quotes a passage may be in: « », „ “ and " ".
_QUOTE_PAIRS = {"\u00ab": "\u00bb", "\u201e": "\u201c", '"': '"'}


def russian_spans(text: str) -> list:
    """The passages of ``text`` that look Russian, as ``(start, end)``
    pairs, in order: ``text[start:end]`` is the passage, without the spaces
    around it. Empty text, or text with none, gives ``[]``.

    A passage is a sentence -- the text up to ``.``, ``!``, ``?`` or ``…``
    (and those after it) before a character that is not a letter or a
    digit, or to the end of a line; not the dot of ``shahar.uz`` or
    ``3.5`` -- or the text inside a quote in a sentence, ``«…»``, ``„…“``
    or ``"…"``, which opens and closes on one line; the first closing mark
    closes it. Ends of a sentence inside a quote do not end the sentence. A
    sentence is read without its quotes, and each quote on its own. Either
    is Russian when

    * it has at least :data:`MIN_WORDS` (3) words with a Cyrillic letter,
    * it has none of the Uzbek letters ``ў қ ғ ҳ`` (in either case),
    * and it has ``щ`` or ``ы`` (in either case), or at least
      :data:`MIN_FUNCTION_WORDS` (2) different words of
      :data:`RUSSIAN_FUNCTION_WORDS`, in any case.

    A Russian sentence is one passage, its quotes in it, but for a quote
    with an Uzbek letter, which is left out. In a sentence that is not
    Russian, each Russian quote is a passage.

    >>> text = 'У менга «Как дела у вас, что нового?» деб ёзди.'
    >>> [text[a:b] for a, b in russian_spans(text)]
    ['Как дела у вас, что нового?']

    A heuristic, not language identification: a Russian sentence of two
    words, or one without ``щ``, ``ы`` and two function words, is missed,
    and an Uzbek sentence of three or more words with none of ``ў қ ғ ҳ``
    and two of the words (``она``, ``от``, ``из``, ``он`` are Uzbek words
    too) is read as Russian.
    """
    spans = []
    start = 0
    for i, ch in enumerate(text):
        if ch in _LINE_ENDS:
            spans += _line(text, start, i)
            start = i + 1
    spans += _line(text, start, len(text))
    return spans


def _quotes(text: str, start: int, end: int, pairs: dict = _QUOTE_PAIRS) -> list:
    """``(open, close)``, the indices of the marks of each quote in
    ``text[start:end]``, in order; a quote inside another is part of it.
    ``pairs`` has the marks, opening -> closing. Linear in the length: a
    closing mark not found once is not looked for again (0.11.0)."""
    out = []
    missing = set()
    i = start
    while i < end:
        close = pairs.get(text[i])
        if close is not None and close not in missing:
            j = text.find(close, i + 1, end)
            if j != -1:
                out.append((i, j))
                i = j + 1
                continue
            missing.add(close)
        i += 1
    return out


def _with_quotes(sentences: list, quotes: list) -> list:
    """``(start, end, inner)`` for each of ``sentences``, ``(start, end)`` in
    order: ``inner`` has the ones of ``quotes``, in order, that are in it.
    Each quote is in one sentence, as nothing in a quote ends one."""
    out = []
    n = 0
    for a, b in sentences:
        inner = []
        while n < len(quotes) and quotes[n][1] < b:
            inner.append(quotes[n])
            n += 1
        out.append((a, b, inner))
    return out


def _line(text: str, start: int, end: int) -> list:
    """The Russian passages of the line ``text[start:end]``."""
    quotes = _quotes(text, start, end)
    closes = dict(quotes)
    sentences = []
    first = i = start
    while i < end:
        if i in closes:
            i = closes[i] + 1
            continue
        if text[i] in _SENTENCE_ENDS:
            while i < end and text[i] in _SENTENCE_ENDS:
                i += 1
            if i == end or not text[i].isalnum():
                sentences.append((first, i))
                first = i
            continue
        i += 1
    if first < end:
        sentences.append((first, end))
    spans = []
    for a, b, inner in _with_quotes(sentences, quotes):
        outside, last = [], a
        for o, c in inner:
            outside.append((last, o + 1))
            last = c
        outside.append((last, b))
        if _russian(text, outside):
            # The sentence, but for a quote with an Uzbek letter.
            last = a
            for o, c in inner:
                if any(ch in _UZBEK_LETTERS for ch in text[o + 1:c]):
                    spans += _trimmed(text, last, o + 1)
                    last = c
            spans += _trimmed(text, last, b)
        else:
            for o, c in inner:
                if _russian(text, [(o + 1, c)]):
                    spans += _trimmed(text, o + 1, c)
    return spans


def _russian(text: str, parts: list) -> bool:
    """True if the parts ``(start, end)`` of ``text``, read together, look
    Russian (see :func:`russian_spans`)."""
    words = []
    letters = False
    for a, b in parts:
        piece = text[a:b]
        if any(ch in _UZBEK_LETTERS for ch in piece):
            return False
        letters = letters or any(ch in _RUSSIAN_LETTERS for ch in piece)
        words += [m.group() for m in _words(text, a, b) if word_class(m.group()) == CYRILLIC_WORD]
    if len(words) < MIN_WORDS:
        return False
    return letters or len({word.lower() for word in words} & RUSSIAN_FUNCTION_WORDS) >= MIN_FUNCTION_WORDS


def _trimmed(text: str, start: int, end: int) -> list:
    """``[(start, end)]`` without the spaces at either end, or ``[]`` if
    ``text[start:end]`` has no letter."""
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return [(start, end)] if any(ch.isalpha() for ch in text[start:end]) else []

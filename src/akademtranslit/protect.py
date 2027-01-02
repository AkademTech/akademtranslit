"""Protected spans: the parts of a text that conversion leaves alone.

A URL, an e-mail address, a DOI, a placeholder in a message template, a piece
of markup, a file path, a name the caller gives and a mixed-case or
alphanumeric token such as ``pH`` or ``SpO2`` are not Uzbek words, and
converting them breaks them. :func:`~akademtranslit.convert`,
:func:`~akademtranslit.to_latin` and :func:`~akademtranslit.to_cyrillic` split
the text into such spans and the rest with :func:`segments`, convert the rest
and put the spans back byte for byte. :class:`Protect` says which kinds to
look for.

>>> from akademtranslit import segments
>>> segments("Batafsil: https://shahar.uz, pH 7,4")
[('Batafsil: ', None), ('https://shahar.uz', 'url'), (', ', None), ('pH', 'token'), (' 7,4', None)]

The kinds:

``url``
    Starts with ``http://``, ``https://``, ``ftp://`` or ``www.`` (in any
    case) and runs to the next whitespace. A bare domain (``gazeta.uz``,
    ``kun.uz/oz/...``) counts only with one of the endings ``uz com org net
    ru info edu gov io int`` (``int`` since 0.4.1: ``who.int``) and not
    right after a letter, a digit or ``@``.
    Trailing ``. , ; : ! ? ) » " '`` are left out, except a ``)`` that closes
    a ``(`` inside the URL.
``email``
    ``local@domain.tld``, the local part made of ``A-Z a-z 0-9 . _ % + -``,
    with ``mailto:`` in front if it is there.
``doi``
    ``10.``, four to nine digits, ``/`` and everything up to the next
    whitespace, with ``doi:`` in front if it is there (no space after the
    colon). Trailing punctuation as for a URL. A DOI inside a URL
    (``https://doi.org/...``) is part of the URL.
``markup``
    A tag -- ``<`` followed by a letter, ``/`` or ``!``, up to its ``>``, with
    quoted attribute values -- an HTML comment and an entity (``&amp;``,
    ``&#123;``, ``&#x1F;``). Text between tags is converted.
``placeholder``
    An ICU MessageFormat argument (``{name}``, ``{0}``, ``{n, number}``,
    ``{d, date, short}``), found by matching braces, not by a regular
    expression. In ``plural``, ``select`` and ``selectordinal`` the message
    texts inside the braces are converted; the argument name, the keywords,
    the selectors and ``#`` in a plural are protected. Arguments nest. A
    ``{`` that does not open a whole argument is an ordinary character. Also
    printf directives (``%s``, ``%d``, ``%1$s``, ``%(name)s``) not right after
    a letter or digit, so ``50%dan`` stays text, and ``{{ ... }}``.
``path``
    Starts with ``/``, ``./``, ``../``, ``~/``, a drive such as ``C:\\`` or
    the name of a server between backslashes, ``\\\\SERVER\\`` (0.12.0), at
    the start of the text or after whitespace, an opening bracket or a quote,
    and runs to the next whitespace (trailing punctuation as for a URL); or a
    file name with one of a fixed list of extensions (``hisobot.docx``).
    ``kirill/lotin`` is not a path.
``term``
    Each of :attr:`Protect.terms`, exactly, as a whole word or followed by an
    Uzbek suffix (see below). With ``case_insensitive=True`` (0.5.0) a term
    in another case counts too, but only as a whole word (0.5.1): with
    ``PAR``, ``par`` and ``PARda`` are terms, ``parda`` is a word and is
    converted. A term does not start after a letter or digit,
    nor after a letter or digit and an apostrophe mark (0.5.1): ``sh`` is
    not a term in ``boʻsh`` or ``taʼsh``. A mark after no letter, such as an
    opening quote (``‘AslMatn’``), does not stop one.
``token``
    A word of ASCII letters and digits, with apostrophes inside, that has no
    ``o`` or ``g`` followed by an apostrophe (that would make it Uzbek) and
    either has both a letter and a digit (``SpO2``, ``B12``, ``3D``) or has a
    lowercase letter followed by a capital (``pH``, ``iPhone``,
    ``McDonald``). A capital ``S`` or ``C`` with ``h`` counts as one capital,
    so ``MChJ`` and ``AQSh`` are converted. Two shapes are not tokens and are
    converted: digits followed by lowercase letters only (``10ta``,
    ``2026yil``, ``100mg``), and an Uzbek abbreviation -- a capital, one to
    four lowercase letters and two or more capitals, then any lowercase
    letters of a suffix (``ToshDU``, ``SamDU``, ``ToshPTI``, ``ToshDUga``; but
    ``ChatGPT``, ``PhD``, ``AkademID`` and ``ChatGPTda`` are tokens), or more
    lowercase letters before ``DU`` (``TermizDU``; 0.19.0). Nor is an
    abbreviation of :data:`~akademtranslit.tables.UZBEK_ABBREVIATIONS`, alone
    or before lowercase letters (``QYoSV``, ``SNiPga``; 0.16.0), nor a unit of
    :data:`~akademtranslit.tables.UNITS`, alone, with a suffix or with the
    number joined to it (``kVt``, ``50Hz``; 0.19.0). A word with a letter from
    another alphabet is never a token.

    A code is a token too (0.18.0): three parts or more, joined by hyphens,
    each of one to four capitals ``A``-``Z`` or of digits, two at least with
    letters and one with digits, and ``SH`` or ``CH`` in one of them:
    ``ID-CH-0045``, ``UZ-SH-2026-17``. Its ``CH`` is not the letter of a
    word. The words after a hyphen and the suffix are not in it
    (``UZ-SH-2026-17-son``, ``SCH-15-Xga``). A code with no ``SH`` or ``CH``
    is converted as it was (``UZ-AB-0045`` -> ``УЗ-АБ-0045``; in the 2026
    alphabet it is the same), and so are fewer parts (``PF-60``, ``SH-200``)
    and a code in Cyrillic letters.

**A suffix after a token or a term** (0.5.0). A word may end in a suffix
after a token or a term: a run of lowercase ``a``-``z`` that
:data:`~akademtranslit.rules.STEM_SUFFIXES` matches whole. The suffix is
not protected, and is converted with the text: ``SpO2da`` -> ``SpO2да``,
``ChatGPTda`` -> ``ChatGPTда``.

A token is split only where the split is plain: before all the lowercase
letters at its end, when what is left ends in a digit (``SpO2`` + ``dagi``,
``SpO2`` + ``i``) or in two capitals, a capital after a capital or a digit
(``ChatGPT`` + ``da``, ``iOS`` + ``da``, ``3D`` + ``da``), and is still a
token; and after a name of
:data:`~akademtranslit.tables.TECHNICAL_NAMES` (``GitHub`` + ``da``,
``WiFi`` + ``da``; 0.12.0) or of
:data:`~akademtranslit.tables.MIXED_CASE_NAMES` (``iPhone`` + ``ni``,
``PhD`` + ``ga``; 0.19.0). Any other token is whole, its suffix too, as
before 0.5.0: ``eLearning``, ``eKundalik``, ``eGovda``, ``mmHgga``. A term is
followed by its suffix up to the end of the word, and the word is not the
term's otherwise; a suffix of one letter
(``i``) follows a term only after a digit or a capital ``A``-``Z`` that
does not follow a lowercase ``a``-``z`` (``NIHSSi``; not ``WiFi``). With
``case_insensitive=True`` a suffix follows a term only where the term is
written as it is given (0.5.1). Naming a token as a term is how to have its
suffix converted: ``mmHgga`` with ``terms=("mmHg",)`` is ``mmHg`` and
``ga``, the term and its suffix winning over the token ``mmHgga`` that
starts with it. A suffix after an apostrophe
(``SpO2'da``) is not one: the word is a token as before, but after a name of
:data:`~akademtranslit.tables.MIXED_CASE_NAMES` the word is no token, and
conversion keeps the name and converts the suffix (``iPhone'da``; 0.19.0).
:func:`segments` shows the suffix as a piece of its own, with the kind ``None``.

The text is scanned as it is, without Unicode normalization. Where spans
overlap, the one that starts first wins; of two that start together, the
longer; of two that are also as long, the kind listed first above. Adjacent
pieces of one kind are joined.
"""

from __future__ import annotations

import re

from .rules import STEM_SUFFIXES, suffix_of_name
from .tables import APOSTROPHE_VARIANTS, MIXED_CASE_NAMES, TECHNICAL_NAMES, UNITS, UZBEK_ABBREVIATIONS

URL = "url"
EMAIL = "email"
DOI = "doi"
MARKUP = "markup"
PLACEHOLDER = "placeholder"
PATH = "path"
TERM = "term"
TOKEN = "token"

#: The kinds of span, in order of precedence.
KINDS = (URL, EMAIL, DOI, MARKUP, PLACEHOLDER, PATH, TERM, TOKEN)

_RANK = {kind: rank for rank, kind in enumerate(KINDS)}

# --- Protect -------------------------------------------------------------------

_FLAGS = ("urls", "emails", "dois", "placeholders", "markup", "paths", "tokens")


class Protect:
    """Which spans :func:`segments` and the conversion functions protect.

    Every kind is on by default; pass ``False`` to turn one off. ``terms`` is a
    sequence of strings to keep as they are, such as product or company
    names: each is matched exactly, case included, as a whole word or
    followed by an Uzbek suffix, which is converted (``AslMatnning`` ->
    ``AslMatnнинг``; see the module documentation). With
    ``case_insensitive=True`` (0.5.0) a term matches in any case, as
    :data:`re.IGNORECASE` matches: ``terms=("NIHSS",)`` keeps ``nihss`` and
    ``Nihss`` too, as they are written, but as whole words only; a suffix
    follows a term only in the case it is given in (0.5.1: ``NIHSSga`` ->
    ``NIHSSга``, ``Nihssga`` -> ``Ниҳссга``). :attr:`Protect.NONE` protects
    nothing. The arguments are keywords only.

    >>> Protect(tokens=False, terms=("AslMatn",))
    Protect(tokens=False, terms=('AslMatn',))
    >>> Protect(terms=("NIHSS",), case_insensitive=True)
    Protect(terms=('NIHSS',), case_insensitive=True)

    Immutable, comparable and hashable; ``case_insensitive`` takes part in
    all three, and in pickling.
    """

    __slots__ = _FLAGS + ("terms", "case_insensitive", "_terms_re")

    def __init__(
        self,
        *,
        urls=True,
        emails=True,
        dois=True,
        placeholders=True,
        markup=True,
        paths=True,
        tokens=True,
        terms=(),
        case_insensitive=False,
    ):
        if isinstance(terms, str):
            raise TypeError("terms takes a sequence of strings, not one str")
        terms = tuple(terms)
        for term in terms:
            if not isinstance(term, str):
                raise TypeError(f"a term must be a str, not {type(term).__name__}")
            if not term:
                raise ValueError("a term must not be empty")
        flags = (urls, emails, dois, placeholders, markup, paths, tokens)
        for name, value in zip(_FLAGS, flags):
            object.__setattr__(self, name, bool(value))
        object.__setattr__(self, "terms", terms)
        object.__setattr__(self, "case_insensitive", bool(case_insensitive))
        object.__setattr__(self, "_terms_re", _terms_pattern(terms, self.case_insensitive))

    def __setattr__(self, name, value):
        raise AttributeError(f"Protect is immutable; cannot set {name!r}")

    def __delattr__(self, name):
        raise AttributeError(f"Protect is immutable; cannot delete {name!r}")

    def _key(self) -> tuple:
        return tuple(getattr(self, name) for name in _FLAGS) + (self.terms, self.case_insensitive)

    def __eq__(self, other):
        if not isinstance(other, Protect):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self):
        return hash(self._key())

    def __repr__(self):
        parts = [f"{name}=False" for name in _FLAGS if not getattr(self, name)]
        if self.terms:
            parts.append(f"terms={self.terms!r}")
        if self.case_insensitive:
            parts.append("case_insensitive=True")
        return f"Protect({', '.join(parts)})"

    def __reduce__(self):
        # The default would restore the attributes with setattr, which is refused.
        return (_rebuild, self._key())


def _rebuild(urls, emails, dois, placeholders, markup, paths, tokens, terms, case_insensitive=False):
    # case_insensitive has a default: a Protect pickled before 0.5.0 has eight arguments.
    return Protect(
        urls=urls,
        emails=emails,
        dois=dois,
        placeholders=placeholders,
        markup=markup,
        paths=paths,
        tokens=tokens,
        terms=terms,
        case_insensitive=case_insensitive,
    )


def _settings(protect) -> Protect:
    """The :class:`Protect` for a ``protect`` argument: True, False or a Protect."""
    if protect is True:
        return _DEFAULT
    if protect is False:
        return Protect.NONE
    if isinstance(protect, Protect):
        return protect
    raise ValueError(f"protect must be True, False or a Protect, not {protect!r}")


# --- segments ------------------------------------------------------------------


def segments(text: str, protect=True) -> list:
    """Split ``text`` into protected spans and the text between them.

    Returns a list of ``(piece, kind)`` pairs. Joined, the pieces give
    ``text`` back exactly. ``kind`` is ``None`` for text that the conversion
    functions convert, and otherwise one of ``"url"``, ``"email"``, ``"doi"``,
    ``"markup"``, ``"placeholder"``, ``"path"``, ``"term"`` and ``"token"``
    (see the module documentation for what each covers). Neighbouring pieces
    always differ in kind, and empty text gives ``[]``.

    ``protect`` is ``True`` (every kind, the default), ``False`` (none) or a
    :class:`Protect`; anything else raises :class:`ValueError`.

    >>> pieces = segments("{n, plural, one {# shahar} other {# shahar}}")
    >>> pieces  # doctest: +NORMALIZE_WHITESPACE
    [('{n, plural, one {#', 'placeholder'), (' shahar', None),
     ('} other {#', 'placeholder'), (' shahar', None), ('}}', 'placeholder')]
    >>> segments("AslMatn va shahar", Protect(terms=("AslMatn",)))
    [('AslMatn', 'term'), (' va shahar', None)]
    >>> segments("AslMatn va shahar", protect=False)
    [('AslMatn va shahar', None)]
    """
    settings = _settings(protect)
    if not text:
        return []
    return [(text[start:stop], kind) for start, stop, kind in _spans(text, settings)]


def _spans(text: str, settings: Protect) -> list:
    """``(start, stop, kind)`` for each piece of ``text``, covering all of it."""
    finders = _finders(settings)
    if not finders:
        return [(0, len(text), None)]
    pieces: list = []
    _Scanner(text, finders).scan(0, len(text), pieces)
    merged: list = []
    for start, stop, kind in pieces:
        if start == stop:
            continue
        if merged and merged[-1][2] == kind:
            merged[-1] = (merged[-1][0], stop, kind)
        else:
            merged.append((start, stop, kind))
    return merged


class _Scanner:
    """One pass over one text: finds the spans and remembers the braces."""

    __slots__ = ("text", "finders", "_closing", "_arguments")

    def __init__(self, text: str, finders: list):
        self.text = text
        self.finders = finders
        self._closing = None
        self._arguments: dict = {}

    def scan(self, start: int, end: int, out: list) -> None:
        """Append the pieces of ``text[start:end]`` to ``out``.

        Each finder gives the first span it sees at or after a position. Its
        answer is kept until the scan passes its start, so every finder walks
        the text once.
        """
        found: list = [None] * len(self.finders)
        pos = start
        while pos < end:
            best = None
            for i, find in enumerate(self.finders):
                match = found[i]
                if match is _NOTHING:
                    continue
                if match is None or match[0] < pos:
                    match = find(self, pos, end) or _NOTHING
                    found[i] = match
                    if match is _NOTHING:
                        continue
                if best is None or _better(match, best):
                    best = match
            if best is None:
                break
            begin, stop, kind, inner = best
            if begin > pos:
                out.append((pos, begin, None))
            if inner is None:
                out.append((begin, stop, kind))
            else:
                for a, b, piece_kind in inner:
                    if piece_kind is None:
                        self.scan(a, b, out)
                    else:
                        out.append((a, b, piece_kind))
            pos = stop
        if pos < end:
            out.append((pos, end, None))

    def closing(self, i: int):
        """Index of the ``}`` that closes the ``{`` at ``i``, or ``None``."""
        if self._closing is None:
            closing: dict = {}
            stack: list = []
            for match in _BRACE_RE.finditer(self.text):
                if match.group() == "{":
                    stack.append(match.start())
                elif stack:
                    closing[stack.pop()] = match.start()
            self._closing = closing
        return self._closing.get(i)

    def argument(self, i: int, end: int, plural: bool, depth: int):
        """The ICU argument whose ``{`` is at ``i``: ``(stop, pieces)`` or ``None``.

        ``pieces`` is ``None`` when the whole argument is protected, and
        otherwise lists its protected syntax and its message texts.
        """
        key = (i, end, plural)
        if key not in self._arguments:
            if depth > _MAX_DEPTH:
                return None
            self._arguments[key] = self._argument(i, end, plural, depth)
        return self._arguments[key]

    def _argument(self, i: int, end: int, plural: bool, depth: int):
        text = self.text
        close = self.closing(i)
        if close is None or close >= end:
            return None
        m = _ICU_NAME_RE.match(text, i + 1, close)
        if m is None:
            return None
        j = m.end()
        if j == close:
            return close + 1, None
        if text[j] != ",":
            return None
        m = _ICU_TYPE_RE.match(text, j + 1, close)
        if m is None:
            return None
        arg_type = m.group(1).lower()
        j = m.end()
        if arg_type in _ICU_SIMPLE_TYPES:
            if j == close or text[j] == ",":
                return close + 1, None
            return None
        if arg_type not in _ICU_PLURAL_TYPES and arg_type != _ICU_SELECT:
            return None
        if j == close or text[j] != ",":
            return None
        j += 1
        if arg_type in _ICU_PLURAL_TYPES:
            plural = True
            m = _ICU_OFFSET_RE.match(text, j, close)
            if m is not None:
                j = m.end()
        pieces: list = []
        syntax = i
        while True:
            m = _ICU_SELECTOR_RE.match(text, j, close)
            if m is None or m.end() == close or text[m.end()] != "{":
                break
            j = m.end()
            pieces.append((syntax, j + 1, PLACEHOLDER))
            message = self._message(j + 1, close, plural, depth)
            if message is None:
                return None
            message_close, message_pieces = message
            pieces.extend(message_pieces)
            syntax = message_close
            j = message_close + 1
        if not pieces or _SPACE_RE.match(text, j, close).end() != close:
            return None
        pieces.append((syntax, close + 1, PLACEHOLDER))
        return close + 1, pieces

    def _message(self, i: int, end: int, plural: bool, depth: int):
        """The message text from ``i`` to its ``}``: ``(close, pieces)`` or ``None``."""
        text = self.text
        pieces: list = []
        start = k = i
        while True:
            m = _MESSAGE_SYNTAX_RE.search(text, k, end)
            if m is None:
                return None
            k = m.start()
            if text[k] == "}":
                pieces.append((start, k, None))
                return k, pieces
            if text[k] == "#":
                if plural:
                    pieces.append((start, k, None))
                    pieces.append((k, k + 1, PLACEHOLDER))
                    start = k + 1
                k += 1
                continue
            nested = self.argument(k, end, plural, depth + 1)
            if nested is None:
                return None
            stop, nested_pieces = nested
            pieces.append((start, k, None))
            pieces.extend(nested_pieces if nested_pieces is not None else [(k, stop, PLACEHOLDER)])
            start = k = stop


_NOTHING = (-1, -1, None, None)  # a finder that has nothing more to find


def _better(a: tuple, b: tuple) -> bool:
    """Whether span ``a`` wins over span ``b``: first, then longest, then by kind."""
    if a[0] != b[0]:
        return a[0] < b[0]
    if a[1] != b[1]:
        return a[1] > b[1]
    return _RANK[a[2]] < _RANK[b[2]]


# --- the finders -----------------------------------------------------------------
#
# Each takes the scanner, a start and an end, and returns the first span it
# finds in text[start:end] as (start, stop, kind, inner), or None. inner is None
# unless the span has pieces of its own (an ICU plural or select; a term and the
# suffix after it, 0.5.0).

# A letter or digit, not counting the three apostrophe marks that Unicode
# calls letters (U+02B9, U+02BB, U+02BC).
_LETTER_MARKS = "".join(mark for mark in APOSTROPHE_VARIANTS if mark.isalpha())
_L = "[^\\W_" + re.escape(_LETTER_MARKS) + "]"
_MARK = "[" + re.escape("".join(APOSTROPHE_VARIANTS)) + "]"

# Left out at the end of a URL, a DOI or a path.
_TRAILING = frozenset(".,;:!?)»\"'")


def _trim(text: str, start: int, stop: int) -> int:
    """``stop`` moved back past trailing punctuation, but not before ``start``.

    A ``)`` stays if the span has at least as many ``(`` as ``)``.
    """
    # The brackets are counted once, at the first trailing ")"; after that only
    # a ")" that is cut changes the count ("(" is never cut). Counting at every
    # step took time quadratic in a run of ")".
    closed = None
    while stop > start and text[stop - 1] in _TRAILING:
        if text[stop - 1] == ")":
            if closed is None:
                opened = text.count("(", start, stop)
                closed = text.count(")", start, stop)
            if opened >= closed:
                break
            closed -= 1
        stop -= 1
    return stop


def _trimmed(pattern):
    """A finder for ``pattern`` that trims each match; its group ``tail`` must
    not be trimmed away."""

    def find(scanner, pos, end):
        text = scanner.text
        while True:
            m = pattern.search(text, pos, end)
            if m is None:
                return None
            stop = _trim(text, m.start("tail"), m.end())
            if stop > m.start("tail"):
                return (m.start(), stop, pattern.kind, None)
            pos = m.start() + 1

    return find


class _Pattern:
    """A compiled pattern with the kind of span it finds."""

    __slots__ = ("regex", "kind")

    def __init__(self, source: str, kind: str, flags: int = 0):
        self.regex = re.compile(source, flags)
        self.kind = kind

    def search(self, text, pos, end):
        return self.regex.search(text, pos, end)


def _plain(pattern):
    """A finder for ``pattern``: its first match is the span."""

    def find(scanner, pos, end):
        m = pattern.search(scanner.text, pos, end)
        return None if m is None else (m.start(), m.end(), pattern.kind, None)

    return find


def _needs(literal: str, finder):
    """``finder``, skipped when ``literal``, which every match contains, is absent."""

    def find(scanner, pos, end):
        if scanner.text.find(literal, pos, end) == -1:
            return None
        return finder(scanner, pos, end)

    return find


_DOMAIN_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"

_SCHEME_URL = _Pattern(r"(?<!\w)(?:(?:https?|ftp)://|www\.)(?P<tail>\S+)", URL, re.IGNORECASE)

_TLDS = r"(?:uz|com|org|net|ru|info|edu|gov|io|int)"

# The end of a bare domain, a dot and an ending, and the characters a bare
# domain is made of up to there.
_DOMAIN_ENDING_RE = re.compile(r"\." + _TLDS + r"(?![\w-])", re.IGNORECASE)
_DOMAIN_CHAR_RE = re.compile(r"[A-Za-z0-9.-]", re.IGNORECASE)
# Where a bare domain may start, and the labels from there, the last one
# captured.
_LABEL_START_RE = re.compile(r"(?<![\w@])[A-Za-z0-9]", re.IGNORECASE)
_LABELS_RE = re.compile(
    _DOMAIN_LABEL + r"(?:\.(?P<last>" + _DOMAIN_LABEL + r"))*", re.IGNORECASE
)


class _BareDomain(_Pattern):
    """The bare domain, found in linear time.

    Searched with its regular expression alone, a long run of labels with no
    ending (``a.a.a...``) is read again from every label in it: quadratic.
    This search finds the same match, trying fewer starts:

    - A match is labels and dots up to a dot and an ending, so it starts in
      the run of those characters that holds the first ending at or after
      ``pos``; nothing before that run is tried.
    - If the match fails at a label, it fails at every later start before the
      last label that the labels from there reach: each sees the same endings
      or fewer. Those starts are skipped.
    """

    __slots__ = ()

    def search(self, text, pos, end):
        while True:
            ending = _DOMAIN_ENDING_RE.search(text, pos, end)
            if ending is None:
                return None
            dot = ending.start()
            first = dot
            while first > pos and _DOMAIN_CHAR_RE.match(text, first - 1):
                first -= 1
            pos = first
            while True:
                label = _LABEL_START_RE.search(text, pos, end)
                if label is None:
                    return None
                start = label.start()
                if start > dot:
                    pos = start
                    break
                m = self.regex.match(text, start, end)
                if m is not None:
                    return m
                last = _LABELS_RE.match(text, start, end).start("last")
                pos = last if last > start else start + 1


_BARE_DOMAIN = _BareDomain(
    r"(?<![\w@])(?P<tail>"
    + _DOMAIN_LABEL
    + r"(?:\."
    + _DOMAIN_LABEL
    + r")*\."
    + _TLDS
    + r"(?![\w-])(?:/\S*)?)",
    URL,
    re.IGNORECASE,
)

_EMAIL = _Pattern(
    r"(?:(?i:mailto):)?(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@"
    + _DOMAIN_LABEL
    + r"(?:\."
    + _DOMAIN_LABEL
    + r")*\.[A-Za-z]{2,63}(?![\w-])",
    EMAIL,
)

_DOI = _Pattern(r"(?:(?i:doi):)?(?<![\w.])10\.[0-9]{4,9}/(?P<tail>\S+)", DOI)

_TAG = _Pattern(
    r"<[A-Za-z/!](?:[^<>\"']|\"[^\"<]*\"|'[^'<]*')*>"  # quoted values may hold >
    r"|<[A-Za-z/!][^<>]*>"  # an unmatched quote: up to the first >
    r"|&(?:[A-Za-z][A-Za-z0-9]{1,31}|#[0-9]{1,7}|#[xX][0-9A-Fa-f]{1,6});",
    MARKUP,
)

# The width starts with 1-9: a 0 before it is a flag. ([0-9]+ matched the same
# directives, but after a run of zeros that is not one, such as %000...0!, the
# engine tried every split of the run between the flags and the width:
# quadratic.)
_PRINTF = _Pattern(
    r"(?<![\w%])%(?:[0-9]+\$)?(?:\([^()\s]+\))?[-+#0]*(?:[1-9][0-9]*|\*)?(?:\.(?:[0-9]+|\*))?"
    r"(?:hh|h|ll|l|L|q|j|z|t)?[diouxXeEfFgGcrsaAp]",
    PLACEHOLDER,
)

# The last start is a network path, \\SERVER\, with a name between (0.12.0).
_PATH = _Pattern(
    r"(?<![^\s(\[{\"'«“‘„])(?:\.{1,2}/|~/|/|[A-Za-z]:\\|\\\\[\w.?$-]+\\)(?P<tail>\S+)",
    PATH,
)

_FILE_NAME = _Pattern(
    r"(?<![\w.-])[\w.-]+\.(?:docx|doc|pdf|txt|xlsx|xls|pptx|csv|json|xml|html|md|py|js|zip|png"
    r"|jpg|jpeg|odt)(?!\w)",
    PATH,
    re.IGNORECASE,
)

# A run of letters and digits, joined by apostrophes, with a final apostrophe
# after o or g -- the shape of a word in rules._WORD_RE before 0.6.1, which
# also joins two marks after o or g (mo''jiza).
_CHUNK_RE = re.compile(
    "(?<!" + _L + ")"
    + _L + "+(?:" + _MARK + _L + "+)*(?:(?<=[oOgG])" + _MARK + ")?(?!" + _L + ")"
)
# What every token has: a digit, or a lowercase letter before a capital. And
# the characters of a word, through which _find_token looks for one.
_TOKEN_SIGN_RE = re.compile("[0-9]|[a-z][A-Z]")
_WORD_CHAR_RE = re.compile(_L + "|" + _MARK)
_ASCII_CHUNK_RE = re.compile("[A-Za-z0-9" + re.escape("".join(APOSTROPHE_VARIANTS)) + "]+")
_UZBEK_RE = re.compile("[oOgG]" + _MARK)
_DIGIT_RE = re.compile("[0-9]")
_LETTER_RE = re.compile("[A-Za-z]")
_LOWER_THEN_UPPER_RE = re.compile("[a-z][A-Z]")
_H_OF_SH_CH_RE = re.compile("(?<=[SC])h")
_NUMBER_WITH_SUFFIX_RE = re.compile("[0-9]+[a-z]+")
# ToshDU, SamDU, ToshPTI; a longer name before DU, davlat universiteti (0.19.0):
# TermizDU, QarshiDU.
_UZBEK_ABBREVIATION_RE = re.compile("[A-Z][a-z]{1,4}[A-Z]{2,}[a-z]*|[A-Z][a-z]{5,}DU[a-z]*")
# Those of the list with a small letter in them, QYoSV and SNiP (0.16.0).
_LISTED_ABBREVIATION_RE = re.compile(
    "(?:" + "|".join(latin for latin, _ in UZBEK_ABBREVIATIONS if not latin.isupper()) + ")(?:" + _MARK + "*[a-z]+)?"
)
# A unit of measurement, with the number joined to it and a suffix (0.19.0).
_UNIT_CHUNK_RE = re.compile(
    "[0-9]*(?:" + "|".join(sorted((latin for latin, _ in UNITS), key=len, reverse=True)) + ")(?:" + _MARK + "*([a-z]+))?"
)
# A name whose suffix an apostrophe joins, iPhone'ga (0.19.0).
_MARKED_NAME_RE = re.compile("(" + "|".join(MIXED_CASE_NAMES) + ")" + _MARK + "+([a-z]+)")

# A code (0.18.0): parts of capitals or of digits, joined by hyphens, and what
# joins it to a word before it or after it. The letters S and C before an H are
# what conversion would change in it; the rest of a code is found from there.
_HYPHENS = "-\N{HYPHEN}\N{NON-BREAKING HYPHEN}"
_SH_CH_RE = re.compile("[SC]H")
_CODE_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" + _HYPHENS)
_CODE_RE = re.compile(
    "(?<!\\w)(?<![\\w" + re.escape("".join(APOSTROPHE_VARIANTS)) + "][" + _HYPHENS + "])"
    "(?:[A-Z]+|[0-9]+)(?:[" + _HYPHENS + "](?:[A-Z]+|[0-9]+))+"
)
_CODE_PART_RE = re.compile("[A-Z]+|[0-9]+")
_CODE_LETTERS = 4  # the most letters a part has: more are a word, TOSHKENT-2026
_CYRILLIC_RUN_RE = re.compile("[\u0400-\u04ff]+")

_BRACE_RE = re.compile("[{}]")
_MESSAGE_SYNTAX_RE = re.compile("[{}#]")
_SPACE_RE = re.compile(r"\s*")
_ICU_NAME_RE = re.compile(r"\s*\w+\s*")
_ICU_TYPE_RE = re.compile(r"\s*([A-Za-z]+)\s*")
_ICU_OFFSET_RE = re.compile(r"\s*offset\s*:\s*-?[0-9]+")
_ICU_SELECTOR_RE = re.compile(r"\s*(?:=-?[0-9]+(?:\.[0-9]+)?|\w+)\s*")
_ICU_SIMPLE_TYPES = frozenset(("number", "date", "time", "spellout", "ordinal", "duration"))
_ICU_PLURAL_TYPES = frozenset(("plural", "selectordinal"))
_ICU_SELECT = "select"
_MAX_DEPTH = 32


def _find_icu(scanner, pos, end):
    text = scanner.text
    i = text.find("{", pos, end)
    while i != -1:
        argument = scanner.argument(i, end, False, 0)
        if argument is not None:
            stop, pieces = argument
            return (i, stop, PLACEHOLDER, pieces)
        i = text.find("{", i + 1, end)
    return None


def _find_double_braces(scanner, pos, end):
    text = scanner.text
    i = text.find("{{", pos, end)
    if i == -1:
        return None
    close = text.find("}}", i + 2, end)
    if close == -1:
        return None
    return (i, close + 2, PLACEHOLDER, None)


def _find_comment(scanner, pos, end):
    text = scanner.text
    i = text.find("<!--", pos, end)
    if i == -1:
        return None
    close = text.find("-->", i + 4, end)
    if close == -1:
        return None
    return (i, close + 3, MARKUP, None)


# --- a suffix after a token or a term (0.5.0) ---------------------------------------

_ASCII_LOWER = frozenset("abcdefghijklmnopqrstuvwxyz")
_ASCII_UPPER = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
_ASCII_DIGITS = frozenset("0123456789")
_L_RE = re.compile(_L)
_NAME_RE = re.compile("|".join([name for name in TECHNICAL_NAMES if name.isalpha()] + list(MIXED_CASE_NAMES)))


def _suffix_after(text: str, head_end: int, end: int) -> bool:
    """Whether ``text[head_end:end]``, after a term that ends at
    ``head_end``, is a suffix: lowercase ``a``-``z`` that
    :data:`~akademtranslit.rules.STEM_SUFFIXES` matches whole, of two letters
    or more, or of one after a digit or after a capital ``A``-``Z`` that does
    not follow a lowercase ``a``-``z`` (``NIHSSi``; not ``WiFi``)."""
    if end - head_end < 1 or STEM_SUFFIXES.fullmatch(text, head_end, end) is None:
        return False
    if end - head_end >= 2:
        return True
    last = text[head_end - 1] if head_end > 0 else ""
    if last in _ASCII_DIGITS:
        return True
    before = text[head_end - 2] if head_end > 1 else ""
    return last in _ASCII_UPPER and before not in _ASCII_LOWER


def _token_head(chunk: str) -> int:
    """How much of ``chunk``, a token, is protected: all of it, or what is
    left before the lowercase letters at its end, when they are a suffix
    (:data:`~akademtranslit.rules.STEM_SUFFIXES`, whole, of any length) and
    what is left ends in a digit or in a capital after a capital or a digit,
    and is still a token: ``SpO2dagi`` is ``SpO2`` and ``dagi``,
    ``ChatGPTda`` ``ChatGPT`` and ``da``, ``3Dda`` ``3D`` and ``da``.
    ``eLearning`` and ``eGovda`` are whole. A name of
    :data:`~akademtranslit.tables.TECHNICAL_NAMES` (0.12.0) or
    :data:`~akademtranslit.tables.MIXED_CASE_NAMES` (0.19.0) is protected
    without its suffix too: ``GitHubda`` is ``GitHub`` and ``da``, ``iPhoneni``
    ``iPhone`` and ``ni``."""
    n = len(chunk)
    name = _NAME_RE.match(chunk)
    if name is not None and suffix_of_name(name.group(), chunk[name.end():]):
        return name.end()
    cut = n
    while cut > 0 and chunk[cut - 1] in _ASCII_LOWER:
        cut -= 1
    if cut == 0 or cut == n:
        return n
    last = chunk[cut - 1]
    if last not in _ASCII_DIGITS:
        before = chunk[cut - 2] if cut > 1 else ""
        if last not in _ASCII_UPPER or not (before in _ASCII_UPPER or before in _ASCII_DIGITS):
            return n
    if STEM_SUFFIXES.fullmatch(chunk, cut) is None or not _is_token(chunk[:cut]):
        return n
    return cut


def _term_reach(text: str, term_end: int, end: int):
    """Where the word of a term that ends at ``term_end`` stops, or ``None``
    if the term is not one there: at ``term_end`` when no letter or digit
    follows it; at the end of the word when only a suffix
    (:func:`_suffix_after`) does."""
    if term_end >= end or _L_RE.match(text, term_end, end) is None:
        return term_end
    j = term_end
    while j < end and text[j] in _ASCII_LOWER:
        j += 1
    if j < end and _L_RE.match(text, j, end) is not None:
        return None
    return j if _suffix_after(text, term_end, j) else None


def _is_token(chunk: str) -> bool:
    if _ASCII_CHUNK_RE.fullmatch(chunk) is None or _UZBEK_RE.search(chunk):
        return False
    if _NUMBER_WITH_SUFFIX_RE.fullmatch(chunk):
        return False  # a number with a suffix or a unit: 10ta, 2026yil, 100mg
    if _DIGIT_RE.search(chunk) and _LETTER_RE.search(chunk):
        return True
    if _LISTED_ABBREVIATION_RE.fullmatch(chunk):
        return False
    # Sh and Ch after a capital are one capital letter: MChJ, AQSh.
    chunk = _H_OF_SH_CH_RE.sub("H", chunk)
    if _UZBEK_ABBREVIATION_RE.fullmatch(chunk):
        return False  # an Uzbek abbreviation: ToshDU, SamDU, ToshPTI, ToshDUga
    return _LOWER_THEN_UPPER_RE.search(chunk) is not None


def _is_converted(chunk: str) -> bool:
    """Whether the rules convert ``chunk``, which is a token by its letters
    (0.19.0): a unit of :data:`~akademtranslit.tables.UNITS`, with the number
    joined to it or not (``50Hz``, ``kVt``), alone or before a suffix; or a name
    of :data:`~akademtranslit.tables.MIXED_CASE_NAMES`, an apostrophe and a
    suffix (``iPhone'ga``), whose mark Cyrillic does not write."""
    m = _UNIT_CHUNK_RE.fullmatch(chunk)
    if m is not None:
        return not m.group(1) or STEM_SUFFIXES.fullmatch(m.group(1)) is not None
    m = _MARKED_NAME_RE.fullmatch(chunk)
    return m is not None and suffix_of_name(*m.groups())


def _find_token(scanner, pos, end):
    """The first token in ``text[pos:end]``.

    A chunk is tried only if the word it is in -- the run of letters, digits
    and apostrophes -- has a sign of a token (_TOKEN_SIGN_RE) at or after the
    chunk's start: most words have none and are skipped by the regular
    expression engine. For the first sign at or after ``pos`` that holds for
    every chunk from the start of its word up to the sign. (Before 0.3.1 a
    lookahead in _CHUNK_RE checked it, reading the rest of the word again
    from every start in it: quadratic in a word such as ``a'a'a'...``.)
    """
    text = scanner.text
    while True:
        sign = _TOKEN_SIGN_RE.search(text, pos, end)
        if sign is None:
            return None
        at = sign.start()
        first = at
        while first > pos and _WORD_CHAR_RE.match(text, first - 1):
            first -= 1
        pos = first
        while True:
            m = _CHUNK_RE.search(text, pos, end)
            if m is None:
                return None
            if m.start() > at:
                pos = m.start()
                break
            if _is_token(m.group()) and not _is_converted(m.group()):
                # A suffix after the token is not protected (0.5.0): SpO2da.
                return (m.start(), m.start() + _token_head(m.group()), TOKEN, None)
            pos = m.end()


def _find_code(scanner, pos, end):
    """The first code in ``text[pos:end]`` (0.18.0): ``ID-CH-0045``.

    Looked for from each ``SH`` and ``CH`` in capitals, which most texts have
    not: the run of capitals, digits and hyphens around it is read once, and
    the search goes on after it."""
    text = scanner.text
    at = pos
    while True:
        sign = _SH_CH_RE.search(text, at, end)
        if sign is None:
            return None
        first = sign.start()
        while first > at and text[first - 1] in _CODE_CHARS:
            first -= 1
        at = sign.end()
        while at < end and text[at] in _CODE_CHARS:
            at += 1
        while first < at and text[first] in _HYPHENS:
            first += 1  # a dash of a list: -ID-CH-0045
        m = _CODE_RE.match(text, first, at)
        if m is not None and _is_code(text, first, m.end(), end):
            return (first, m.end(), TOKEN, None)


def _is_code(text: str, start: int, stop: int, end: int) -> bool:
    """True if ``text[start:stop]``, parts of capitals or digits, is a code:
    three parts or more, two with letters, one with digits, none with more
    than four letters; and what follows is no part of it, but the end, a mark
    of punctuation, an Uzbek suffix in either alphabet (``SCH-15-Xga``) or a
    word in lowercase after a hyphen (``UZ-SH-2026-17-son``)."""
    parts = _CODE_PART_RE.findall(text, start, stop)
    letters = [part for part in parts if not part.isdigit()]
    if len(parts) < 3 or len(letters) < 2 or len(letters) == len(parts) or max(map(len, letters)) > _CODE_LETTERS:
        return False
    if stop >= end:
        return True
    after = text[stop]
    if after in _HYPHENS:
        return stop + 1 >= end or not (text[stop + 1].isalnum() or text[stop + 1] == "_") or text[stop + 1].islower()
    if after in APOSTROPHE_VARIANTS:
        return text[stop - 1] not in "OG"  # Oʻ and Gʻ are letters of Uzbek
    if after == "_":
        return False
    if _L_RE.match(text, stop, end) is None:
        return True
    m = _CYRILLIC_RUN_RE.match(text, stop, end)
    if m is not None:  # what conversion writes: SCH-15-Xга
        return m.group().islower() and _L_RE.match(text, m.end(), end) is None
    j = stop
    while j < end and text[j] in _ASCII_LOWER:
        j += 1
    return (j >= end or _L_RE.match(text, j, end) is None) and _suffix_after(text, stop, j)


# Where a term may start: not after a letter or digit, and not after a letter
# or digit and a mark (0.5.1). Before, only the first: a mark is not a letter,
# so in boʻsh, qoʻshing and taʼsh the term sh was found after the mark.
_TERM_START = "(?<!" + _L + ")(?<!" + _L + _MARK + ")"


class _Terms:
    """The terms of a :class:`Protect`, and how to find them.

    ``regex`` finds the longest term that starts where neither a letter or
    digit nor a letter or digit and a mark is just before it (the mark since
    0.5.1: ``sh`` in ``boʻsh`` is not a term; a mark after no letter, an
    opening quote as in ``‘AslMatn’``, does not stop one). Where what
    follows it is neither the end of the word nor a suffix
    (:func:`_term_reach`), the shorter terms that also match there are
    tried, the longest first, each with its own pattern in ``singles``.

    A term with a suffix is found as one span, the term and the suffix, with
    the two as its pieces: the suffix is not protected, and the span is as
    long as the word, so it wins over a token that is the whole word
    (``mmHgga`` with the term ``mmHg``: a term comes before a token)."""

    __slots__ = ("regex", "singles", "exact")

    def __init__(self, terms: tuple, flags: int = 0):
        longest_first = sorted(set(terms), key=lambda term: (-len(term), term))
        alternatives = "|".join(re.escape(term) for term in longest_first)
        self.regex = re.compile(_TERM_START + "(?:" + alternatives + ")", flags)
        self.singles = tuple(re.compile(re.escape(term), flags) for term in longest_first)
        # In any case (re.IGNORECASE), the terms as they are given: only these
        # take a suffix (0.5.1). None when the terms match in their own case.
        self.exact = frozenset(terms) if flags & re.IGNORECASE else None

    def _reach(self, text: str, start: int, stop: int, end: int):
        """:func:`_term_reach` of the term ``text[start:stop]``; a suffix
        only after a term in its own case (0.5.1). In any case a term is a
        whole word: ``par`` with the term ``PAR``, but not ``parda``, which
        is an Uzbek word."""
        reach = _term_reach(text, stop, end)
        if reach is not None and reach != stop and self.exact is not None and text[start:stop] not in self.exact:
            return None
        return reach

    def find(self, scanner, pos, end):
        text = scanner.text
        while True:
            m = self.regex.search(text, pos, end)
            if m is None:
                return None
            stop = m.end()
            reach = self._reach(text, m.start(), stop, end)
            if reach is None:
                for single in self.singles:
                    shorter = single.match(text, m.start(), end)
                    if shorter is not None and shorter.end() < m.end():
                        stop = shorter.end()
                        reach = self._reach(text, m.start(), stop, end)
                        if reach is not None:
                            break
            if reach == stop:
                return (m.start(), stop, TERM, None)
            if reach is not None:
                return (m.start(), reach, TERM, ((m.start(), stop, TERM), (stop, reach, None)))
            pos = m.start() + 1


def _terms_pattern(terms: tuple, case_insensitive: bool = False):
    if not terms:
        return None
    return _Terms(terms, re.IGNORECASE if case_insensitive else 0)


_URL_FINDERS = (_trimmed(_SCHEME_URL), _trimmed(_BARE_DOMAIN))
_EMAIL_FINDERS = (_needs("@", _plain(_EMAIL)),)
_DOI_FINDERS = (_needs("10.", _trimmed(_DOI)),)
_MARKUP_FINDERS = (_plain(_TAG), _find_comment)
_PLACEHOLDER_FINDERS = (_find_icu, _find_double_braces, _needs("%", _plain(_PRINTF)))
_PATH_FINDERS = (_trimmed(_PATH), _plain(_FILE_NAME))
_TOKEN_FINDERS = (_find_token, _find_code)


def _finders(settings: Protect) -> list:
    finders: list = []
    if settings.urls:
        finders.extend(_URL_FINDERS)
    if settings.emails:
        finders.extend(_EMAIL_FINDERS)
    if settings.dois:
        finders.extend(_DOI_FINDERS)
    if settings.markup:
        finders.extend(_MARKUP_FINDERS)
    if settings.placeholders:
        finders.extend(_PLACEHOLDER_FINDERS)
    if settings.paths:
        finders.extend(_PATH_FINDERS)
    if settings._terms_re is not None:
        finders.append(settings._terms_re.find)
    if settings.tokens:
        finders.extend(_TOKEN_FINDERS)
    return finders


Protect.NONE = Protect(
    urls=False,
    emails=False,
    dois=False,
    placeholders=False,
    markup=False,
    paths=False,
    tokens=False,
)

_DEFAULT = Protect()

#!/usr/bin/env python3
"""The Latin -> Cyrillic exceptions table, made from lex.uz word pairs, a
list of medical stems, a review of the table, lists of loanwords and of
misspelt ones, and scientific terms.

    python tools/build_lexicon.py --write    # write the table, in Python and in JavaScript
    python tools/build_lexicon.py --check    # exit 1 if the files differ from a fresh build
    python tools/build_lexicon.py --report   # what went into the table and what was left out

The data is ``evaluation/lexuz-2026-12/lexuz-core-2026-12-06.tsv.gz`` (see the
README there): Cyrillic and 1995 Latin word forms that lex.uz pairs, with how
often they occur and in how many documents; since 0.4.1,
``evaluation/medical-2026-12/stems.tsv``, medical stems with their Cyrillic
(step 7); since 0.5.0, ``evaluation/lexicon-review-2026-12/review.tsv``,
a review of the table (step 8); since 0.14.0,
``evaluation/loanwords-2026-12/stems.tsv``, loanwords with their Cyrillic
(step 10); since 0.15.0, ``evaluation/misspellings-2026-12/stems.tsv``,
misspelt loanwords with the Cyrillic of the word that is meant (step 10 too);
and, since 0.17.0, ``evaluation/terms-2026-12/``, a few scientific terms (step
10 too) and the families that all others belong to (step 11).
One list of entries is written twice, as ``src/akademtranslit/lexicon_data.py``
and ``js/src/lexicon.js``; :mod:`akademtranslit.lexicon` says how the library
uses it.

How the table is made:

1. Each pair is converted with the library in ``src/``, without a table: the
   Cyrillic to ``latin_1995`` and the Latin to Cyrillic. A pair is
   *consistent* when its Cyrillic gives its Latin. Only consistent pairs are
   used: the others have a Latin spelling that is not the library's
   (``budjet`` for бюджет). The data's own ``lib_same`` and ``to_cyrl_ok``
   columns, made with 0.3.2, are not read.
2. Each form gets a *stem*: the shortest word of the data (three letters or
   more) that it begins with, followed only by suffixes
   (:data:`akademtranslit.rules.STEM_SUFFIXES`): ``obyektlarining`` ->
   ``obyekt``, ``avtomobillar`` -> ``avtomobil``. A form with none is its
   own stem.
3. A stem is a candidate when one of its forms -- a word, not an
   abbreviation (``kind = abbr``), consistent, of letters only -- has a
   Latin that the rules write in Cyrillic otherwise.
4. Each consistent form of a candidate, an abbreviation too, says what the
   stem is in Cyrillic: its Cyrillic without what the rules write for the
   rest of the form (so ``mat`` stays мат, 235 times an abbreviation,
   against мать 5 times). A final ``ь`` is
   set aside, then decided apart, for the stem alone and before a suffix.
   The stem goes in when one Cyrillic stem has at least :data:`THRESHOLD`
   of the occurrences of its forms, the final ``ь`` the same, and a form
   that agrees is in at least :data:`MIN_DOCS` documents. So ``neft``
   (нефть 3014, нефт 476) is left out, and ``avtomobil`` is
   ``автомобиль``, ``автомобил-`` before a suffix, because lex.uz writes
   автомобиллар.
5. An entry that changes a consistent pair of another stem, which the rules
   write correctly, is left out (:func:`break_check`), and the check is
   repeated until no entry does. An entry left out is tried again as a stem
   that takes suffixes only, marked ``+`` in the table: ``sex`` (цех) would
   make ``sexrli`` цехрли, while ``sex+`` is found in ``sexlar`` and not in
   ``sexrli``. It stays out if it still changes such a pair.
6. An entry whose stem is a shorter stem followed by suffixes, with its
   Cyrillic ending the same way, gives way to the shorter stem (0.4.1):
   ``aksenti`` (акценти) is ``aksent`` + ``i``, so the table has ``aksent``
   (акцент), which ``aksent`` alone needs too. The shorter stem is the
   shortest head that only :data:`akademtranslit.rules.STEM_SUFFIXES`
   follow, as in step 2, but one that the data need not have as a word. It
   must pass step 4 on its own forms, leave every form that the table wrote
   right before as it was (:func:`shorten`), and pass step 5 without taking
   suffixes only; otherwise the entry stays. Entries that one shorter stem
   already in the table answers for go. A stem that takes suffixes only
   stays as it is.
7. The medical stems come after, each as given (0.4.1, :func:`add_medical`):
   a row makes an entry when its Latin is the 1995 spelling of its Cyrillic,
   the rules and the table from lex.uz write it otherwise, and it passes
   step 5 on the lex.uz pairs, taking suffixes only if it must. Where lex.uz
   has an entry for the same stem with other Cyrillic, lex.uz's stays.
8. The review comes last, over the table of steps 1-7 (0.5.0,
   :func:`apply_review`). A row ``drop`` takes its stem out of the table,
   whatever source gave it (``tasir`` таьсир, from misspelt lex.uz pairs);
   ``suffixes`` makes its stem take suffixes only (``senti`` центи began
   ``sentimental``); ``add`` makes an entry as step 7 does, from a row whose
   Latin is the 1995 spelling of its Cyrillic, which the rules and the table
   write otherwise, and which passes step 5 on the lex.uz pairs, taking
   suffixes only if it must. Where the table has an entry for the same stem
   with other Cyrillic, the review's takes its place.

9. The official foreign names come apart from the stems (0.8.0,
   :func:`read_names`): ``evaluation/places-2026-12/proper-names.tsv``,
   the names whose official Cyrillic no rule gives back: тс or с where the
   rules write ц (0.8.0: ``Botsvana`` Ботсвана, ``San-Tome va Prinsipi``
   Сан-Томе ва Принсипи); ь, э or й that the Latin does not show, and ц for
   a Latin s (0.9.0: ``Polsha`` Польша, ``Pitkern`` Питкэрн, ``Fransiya``
   Франция). A row is taken as it is, when its Latin is words of letters
   joined by one space or hyphen, read back from its ``latin_2026``
   spelling (0.9.0; 0.8.0 asked for the same spelling, which ``Polsha``,
   ``Polşa`` in ``latin_2026``, does not have), its Cyrillic has the same
   words and separators, and the rules and the table of steps 1-8 write the
   Latin otherwise. The files hold them as ``PROPER_NAMES``, the fourth
   argument of the ``Lexicon``; they take no part in the steps.

   The library puts :data:`akademtranslit.tables.KNOWN_NAMES`, places and
   people (0.15.0, ``evaluation/names-2026-12/``), after them; the files do
   not repeat those.

10. The loanwords come over the table of steps 1-8 (0.14.0,
    :func:`add_loanwords`): each row of
    ``evaluation/loanwords-2026-12/stems.tsv`` is an entry as it is given,
    its ``+`` and its Cyrillic before a suffix too, and takes the place of an
    entry for the same stem. None of the tests above is asked: these are the
    words that those tests keep out. ``budjet`` is not the 1995 spelling of
    бюджет (step 1); нефть has less than 90 % of the occurrences of ``neft``
    (step 4); lex.uz writes some of them in two ways (step 5); and
    ``polimeriya`` полимерия, which the table wrote so before, keeps
    ``meriya`` мэрия out of it. What the rows change for the worse in the
    lex.uz pairs, ``--report`` lists. A row with a hyphen makes no entry: the
    library reads each part of such a word on its own. The rows of
    ``evaluation/misspellings-2026-12/stems.tsv`` follow them in the same way
    (0.15.0): ``klient`` клиент, whose 1995 spelling is ``kliyent``; and those
    of ``evaluation/terms-2026-12/stems.tsv`` last (0.17.0).

11. The families of terms come apart from the stems, as the names do (0.17.0,
    :func:`read_families`): ``evaluation/terms-2026-12/families.tsv``, the
    roots that the library looks for inside a word, in what no stem of the
    table writes. The files hold them as ``FAMILIES``, the fifth argument of
    the ``Lexicon``, in the order of the file, which decides between two that
    begin at one place. They take no part in the steps, but the table with
    them must write each row's example as the row has it.

The files also hold the first parts of compound loanwords,
``evaluation/lexicon-review-2026-12/prefixes.tsv`` (0.5.0), as ``PREFIXES``:
:func:`akademtranslit.rules.lexicon_word_to_cyrillic` finds a stem of the
table after them (``fotoobyektiv`` -> фото + объектив). They are not entries
and take no part in the steps; :func:`table_of` takes them for
``tools/evaluate.py``, which measures the table as the library uses it.

``--report`` lists the stems left out at 4 and 5, those step 6 shortened or
kept, what steps 7, 8 and 10 made of each row, the prefixes and the size of
the files.
:func:`build` takes a predicate for the pairs it may see, so that
``tools/evaluate.py`` can build a table without the held-out stems.

Not part of the installed package. The library is imported from ``src/``.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "evaluation" / "lexuz-2026-12" / "lexuz-core-2026-12-06.tsv.gz"
MEDICAL = REPO / "evaluation" / "medical-2026-12" / "stems.tsv"
REVIEW = REPO / "evaluation" / "lexicon-review-2026-12" / "review.tsv"
PREFIXES = REPO / "evaluation" / "lexicon-review-2026-12" / "prefixes.tsv"
NAMES = REPO / "evaluation" / "places-2026-12" / "proper-names.tsv"
LOANWORDS = REPO / "evaluation" / "loanwords-2026-12" / "stems.tsv"
MISSPELLINGS = REPO / "evaluation" / "misspellings-2026-12" / "stems.tsv"
TERMS = REPO / "evaluation" / "terms-2026-12" / "stems.tsv"
FAMILIES = REPO / "evaluation" / "terms-2026-12" / "families.tsv"
SOURCE = "lexuz-core-2026-12-06+medical-2026-12+review-2026-12+loanwords-2026-12+misspellings-2026-12+terms-2026-12"
PYTHON_FILE = REPO / "src" / "akademtranslit" / "lexicon_data.py"
JS_FILE = REPO / "js" / "src" / "lexicon.js"

#: The share of a stem's occurrences that must agree on its Cyrillic.
THRESHOLD = 0.9
#: The documents that a form agreeing with the entry must be in.
MIN_DOCS = 3
#: The letters a stem must have (the marks ʻ and ʼ are not letters here).
MIN_LETTERS = 3

#: A Latin key that is one word of letters: a form that can seed a stem.
WORD_KEY = re.compile("[a-zʻʼ]+")

_MARKS = frozenset("ʻʼ")
SOFT_SIGN = "ь"

#: The library, once :func:`load_library` has imported it.
lib = None


def load_library(src: Path = REPO / "src") -> None:
    """Import ``akademtranslit`` from ``src`` as :data:`lib`."""
    global lib
    sys.path.insert(0, str(src))
    import akademtranslit

    lib = akademtranslit


# --- the data ---------------------------------------------------------------------


class Pair:
    """One row of the data, and what the library makes of it."""

    __slots__ = ("cyrl", "latn", "kind", "count", "docs", "row", "stem", "words", "consistent", "rules",
                 "rules_ok")

    def __init__(self, cyrl: str, latn: str, kind: str = "word", count: int = 1, docs: int = 1, row=None) -> None:
        self.cyrl, self.latn, self.kind, self.count, self.docs = cyrl, latn, kind, count, docs
        self.row = row or {}  # the data's row, all its columns
        self.stem = latn
        self.words = ()  # (word, its stem) for each word of latn: e-ilova, avtomobil-furgonlar
        self.consistent = self.rules = self.rules_ok = None

    def __repr__(self) -> str:
        return f"Pair({self.cyrl!r}, {self.latn!r}, {self.kind!r}, {self.count}, {self.docs})"


def read_pairs(path: Path = DATA) -> list:
    """The rows of the gzip TSV at ``path``, after its ``#`` lines and header."""
    pairs = []
    with gzip.open(path, "rt", encoding="utf-8", newline="\n") as f:
        header = None
        for line in f:
            if line.startswith("#"):
                continue
            fields = line.rstrip("\n").split("\t")
            if header is None:
                header = fields
                continue
            row = dict(zip(header, fields))
            pairs.append(Pair(row["cyrl"], row["latn"], row["kind"], int(row["count"]), int(row["docs"]), row))
    return pairs


def read_medical(path: Path = MEDICAL) -> list:
    """The rows of the medical stems at ``path`` (step 7) as pairs of kind
    ``medical``, after its ``#`` lines and header; ``row`` has the status."""
    pairs = []
    with open(path, encoding="utf-8", newline="\n") as f:
        header = None
        for line in f:
            if line.startswith("#"):
                continue
            fields = line.rstrip("\n").split("\t")
            if header is None:
                header = fields
                continue
            row = dict(zip(header, fields))
            pairs.append(Pair(row["cyrl"], row["latn"], "medical", 0, 0, row))
    return pairs


#: The actions of a row of the review (step 8).
DROP, SUFFIXES, ADD = "drop", "suffixes", "add"


def read_review(path: Path = REVIEW) -> list:
    """The rows of the review at ``path`` (step 8) as pairs of kind
    ``review``, after its ``#`` lines and header; ``row`` has the action and
    the note, and ``cyrl`` is empty unless the action is ``add``."""
    pairs = []
    with open(path, encoding="utf-8", newline="\n") as f:
        header = None
        for line in f:
            if line.startswith("#"):
                continue
            fields = line.rstrip("\n").split("\t")
            if header is None:
                header = fields
                continue
            row = dict(zip(header, fields))
            if row["action"] not in (DROP, SUFFIXES, ADD):
                raise ValueError(f"{path.name}: unknown action {row['action']!r} for {row['latn']!r}")
            pairs.append(Pair(row["cyrl"], row["latn"], "review", 0, 0, row))
    return pairs


def read_prefixes(path: Path = PREFIXES) -> list:
    """The prefixes at ``path``, after its ``#`` lines and header, in the
    order of the file, which must be sorted and without repeats."""
    prefixes = []
    with open(path, encoding="utf-8", newline="\n") as f:
        header = None
        for line in f:
            if line.startswith("#"):
                continue
            field = line.rstrip("\n")
            if header is None:
                header = field
                continue
            if not WORD_KEY.fullmatch(field):
                raise ValueError(f"{path.name}: not a lowercase latin_1995 word: {field!r}")
            prefixes.append(field)
    if prefixes != sorted(set(prefixes)):
        raise ValueError(f"{path.name}: the prefixes are not sorted, or one is repeated")
    return prefixes


#: The columns of the names (step 9), in their order.
NAME_COLUMNS = ("latin_1995", "cyrillic", "source")
_NAME_RE = re.compile(r"[^\W\d_]+(?:[ -][^\W\d_]+)*")


def read_names(path: Path = NAMES, table=None) -> list:
    """Step 9 (0.8.0): the names at ``path``, after its ``#`` lines and
    header, as ``(latin, cyrillic)`` pairs in the order of the file, sorted
    and without repeats. Each must be words of letters joined by one space
    or hyphen, and its ``latin_2026`` spelling must convert back to it
    (0.9.0: the table finds ``Polşa`` in ``latin_2026``; 0.8.0 asked for the
    same spelling in both); its Cyrillic must have the same words and
    separators (:class:`akademtranslit.lexicon.Lexicon` checks that); and
    the rules, with ``table`` (the table of steps 1-8) if it is given, must
    write the Latin otherwise -- or the name need not be in the table."""
    names = []
    with open(path, encoding="utf-8", newline="\n") as f:
        header = None
        for line in f:
            if line.startswith("#"):
                continue
            fields = tuple(line.rstrip("\n").split("\t"))
            if header is None:
                if fields != NAME_COLUMNS:
                    raise ValueError(f"{path.name}: the columns are {fields}, not {NAME_COLUMNS}")
                header = fields
                continue
            latin, cyrillic, _source = fields
            if not _NAME_RE.fullmatch(latin) or not _NAME_RE.fullmatch(cyrillic):
                raise ValueError(f"{path.name}: not words joined by one space or hyphen: {latin!r}, {cyrillic!r}")
            spelled_2026 = lib.convert(latin, "latin_1995", "latin_2026", protect=False, lexicon=False)
            if lib.convert(spelled_2026, "latin_2026", "latin_1995", protect=False, lexicon=False) != latin:
                raise ValueError(f"{path.name}: {latin!r} does not come back from latin_2026 {spelled_2026!r}")
            rules = lib.convert(latin, "latin_1995", "cyrillic", protect=False, lexicon=table or False)
            if rules == cyrillic:
                raise ValueError(f"{path.name}: the rules write {latin!r} as {cyrillic!r} already")
            names.append((latin, cyrillic))
    if names != sorted(set(names)):
        raise ValueError(f"{path.name}: the names are not sorted, or one is repeated")
    lib.lexicon.Lexicon("", "", (), names)  # the words and separators of each pair
    return names


#: The first columns of the loanwords (step 10); two more say how often lex.uz writes each so.
LOANWORD_COLUMNS = ("stem", "cyrl", "cyrl_suffix")
_LOANWORD_RE = re.compile(r"[a-zʻʼ]+(?:-[a-zʻʼ]+)*\+?")


def read_loanwords(path: Path = LOANWORDS) -> list:
    """Step 10 (0.14.0): the loanwords at ``path``, after its ``#`` lines and
    header, as entries ``(stem, alone, before, suffixes_only)`` in the order
    of the file. A row may leave out its last columns when they are empty. A
    stem that ends in ``ь`` in Cyrillic must say how it is before a suffix,
    without it, and no other may differ there. The misspelt loanwords
    (:data:`MISSPELLINGS`, 0.15.0) and the terms (:data:`TERMS`, 0.17.0) are
    such files too."""
    entries = []
    header = None
    with open(path, encoding="utf-8", newline="\n") as f:
        for line in f:
            if line.startswith("#"):
                continue
            fields = tuple(line.rstrip("\n").split("\t"))
            if header is None:
                if fields[:3] != LOANWORD_COLUMNS:
                    raise ValueError(f"{path.name}: the columns are {fields}, not {LOANWORD_COLUMNS} and the counts")
                header = fields
                continue
            stem, cyrl, before = (fields + ("", ""))[:3]
            if not _LOANWORD_RE.fullmatch(stem) or not cyrl:
                raise ValueError(f"{path.name}: not a lowercase latin_1995 stem with its Cyrillic: {line!r}")
            if before != (cyrl[:-1] if cyrl.endswith(SOFT_SIGN) else ""):
                raise ValueError(f"{path.name}: {stem!r} is {cyrl!r} alone and {before!r} before a suffix")
            entries.append((stem.rstrip(lib.lexicon.SUFFIXES_ONLY), cyrl, before or cyrl, stem.endswith("+")))
    if len({entry[0] for entry in entries}) != len(entries):
        raise ValueError(f"{path.name}: a stem is repeated")
    return entries


#: The columns of the families (step 11), in their order.
FAMILY_COLUMNS = ("letter", "before", "root", "after", "cyrillic", "example", "example_cyrl")


def read_families(path: Path = FAMILIES) -> list:
    """Step 11 (0.17.0): the rows of the families at ``path``, after its ``#``
    lines and header, as tuples of :data:`FAMILY_COLUMNS`, in the order of the
    file. :class:`akademtranslit.lexicon.Lexicon` checks the patterns."""
    rows = []
    header = None
    with open(path, encoding="utf-8", newline="\n") as f:
        for line in f:
            if line.startswith("#"):
                continue
            fields = tuple(line.rstrip("\n").split("\t"))
            if header is None:
                if fields != FAMILY_COLUMNS:
                    raise ValueError(f"{path.name}: the columns are {fields}, not {FAMILY_COLUMNS}")
                header = fields
                continue
            if (len(fields) != len(FAMILY_COLUMNS) or any(ch in line for ch in '"\\`')
                    or not all(field for name, field in zip(FAMILY_COLUMNS, fields) if name not in ("before", "after"))):
                raise ValueError(f"{path.name}: not a family: {line!r}")
            rows.append(fields)
    if len({row[1:4] for row in rows}) != len(rows):
        raise ValueError(f"{path.name}: a family is repeated")
    return rows


def families_of(rows: list) -> list:
    """What the table holds of :func:`read_families`: ``(before, root, after,
    cyrillic)``."""
    return [row[1:5] for row in rows]


def check_families(rows: list, table) -> None:
    """Raise ``ValueError`` unless ``table`` writes the example of each row."""
    wrong = [(example, wanted, found) for *_family, example, wanted in rows
             if (found := lib.convert(example, "latin_1995", "cyrillic", protect=False, lexicon=table)) != wanted]
    if wrong:
        raise ValueError("the table does not write the examples of the families: "
                         + "; ".join(f"{example} {found}, not {wanted}" for example, wanted, found in wrong))


def letters(text: str) -> int:
    return sum(ch not in _MARKS for ch in text)


def stem_of(latn: str, attested) -> str:
    """The stem of the Latin form ``latn`` (step 2): the shortest word of
    ``attested``, of :data:`MIN_LETTERS` letters or more, that ``latn``
    begins with and that only suffixes follow
    (:data:`akademtranslit.rules.STEM_SUFFIXES`); ``latn`` if none."""
    suffixes = lib.rules.STEM_SUFFIXES
    for cut in range(1, len(latn)):
        head = latn[:cut]
        if head in attested and letters(head) >= MIN_LETTERS and suffixes.fullmatch(latn, cut):
            return head
    return latn


def prepare(pairs: list) -> list:
    """Fill in each pair's stem and what the library, without a table, makes
    of it (step 1, 2)."""
    attested = {pair.latn for pair in pairs if pair.kind == "word"}
    for pair in pairs:
        pair.stem = stem_of(pair.latn, attested)
        words = [lib.rules.canonicalize_marks(word.lower()) for word in lib.rules._WORD_RE.findall(pair.latn)]
        pair.words = tuple((word, pair.stem if word == pair.latn else stem_of(word, attested)) for word in words)
        pair.consistent = lib.convert(pair.cyrl, source="cyrillic", target="latin_1995", lexicon=False) == pair.latn
        pair.rules = lib.convert(pair.latn, source="latin_1995", target="cyrillic", lexicon=False)
        pair.rules_ok = pair.rules == pair.cyrl
    return pairs


def holdout(stem: str, percent: int = 20) -> bool:
    """True for the ``percent`` per cent of stems held out of a table built
    for evaluation: by the SHA-256 of the stem, the same on every machine."""
    return int.from_bytes(hashlib.sha256(stem.encode("utf-8")).digest()[:4], "big") % 100 < percent


# --- step 4: what each stem is in Cyrillic ------------------------------------------------


def _letters(latn: str):
    """The Cyrillic of each letter of ``latn`` by the rules, and where each
    letter ends."""
    starts: list = []
    out = lib.rules._latin_1995_letters_to_cyrillic(latn, starts)
    return out, starts[1:] + [len(latn)]


def cyrillic_stem(pair: Pair, stem: str):
    """What ``pair`` says ``stem`` is in Cyrillic: its Cyrillic without what
    the rules write for the rest of its Latin. ``None`` if the stem does not
    end where a letter ends, or the Cyrillic does not end that way."""
    out, ends = _letters(pair.latn)
    if len(stem) not in ends:
        return None
    rest = "".join(out[ends.index(len(stem)) + 1:])
    if not pair.cyrl.endswith(rest):
        return None
    return pair.cyrl[:len(pair.cyrl) - len(rest)]


def _share(votes: Counter):
    """The winner of ``votes`` and its share, or ``(None, 0.0)``."""
    total = sum(votes.values())
    if not total:
        return None, 0.0
    winner, n = votes.most_common(1)[0]
    return winner, n / total


def decide(stem: str, forms: list, threshold: float = THRESHOLD, min_docs: int = MIN_DOCS):
    """``((stem, alone, before, False), None)`` for the entry of ``stem``, or
    ``(None, why)``. ``forms`` are the consistent forms of the stem,
    abbreviations among them."""
    if letters(stem) < MIN_LETTERS:
        return None, "short stem"
    stems = [(form, cyrillic_stem(form, stem)) for form in forms]
    bases: Counter = Counter()
    for form, cyrillic in stems:
        base = None if cyrillic is None else cyrillic[:-1] if cyrillic.endswith(SOFT_SIGN) else cyrillic
        bases[base] += form.count
    base, share = _share(bases)
    if base is None or share < threshold:
        return None, f"stem: {_votes(bases)}"
    # The final ь: alone (avtomobil -> автомобиль) and before a suffix
    # (avtomobillar -> автомобиллар), each as the forms of this base have it.
    alone_votes: Counter = Counter()
    before_votes: Counter = Counter()
    for form, cyrillic in stems:
        if cyrillic is not None and cyrillic.rstrip(SOFT_SIGN) == base:
            (alone_votes if form.latn == stem else before_votes)[cyrillic] += form.count
    alone, alone_share = _share(alone_votes)
    before, before_share = _share(before_votes)
    if alone is not None and alone_share < threshold:
        return None, f"alone: {_votes(alone_votes)}"
    if before is not None and before_share < threshold:
        return None, f"before a suffix: {_votes(before_votes)}"
    alone = alone or base
    # Only a final ь that lex.uz writes before a suffix stays there, and only
    # if the stem alone has it too: фильм parsed as fil + m would make fil
    # фил alone and филь before a suffix.
    before = before or base
    if before != alone and before != alone[:-1]:
        return None, f"a final ь before a suffix only: {alone}, {before}-"
    entry = (stem, alone, before, False)
    agree = [form for form, cyrillic in stems if cyrillic == (alone if form.latn == stem else before)]
    if max((form.docs for form in agree), default=0) < min_docs:
        return None, f"documents: {max((form.docs for form in agree), default=0)}"
    latin = lib.convert(alone, source="cyrillic", target="latin_1995", lexicon=False)
    if latin != stem:
        return None, f"not consistent: {alone} -> {latin}"
    if not any(not form.rules_ok for form in agree):
        return None, RULES_AGREE
    return entry, None


#: Why :func:`decide` leaves a stem out when the rules already write it as most
#: of its forms do: what they miss is a spelling of a few (декабр for dekabr).
RULES_AGREE = "the rules write it as most forms have it"


def _votes(votes: Counter) -> str:
    return ", ".join(f"{key or '—'} {n}" for key, n in votes.most_common(4))


# --- step 5: an entry may not break another stem's pair ------------------------------------


def table_of(entries: list, prefixes=(), names=(), families=()):
    """The :class:`akademtranslit.lexicon.Lexicon` of ``entries``, with
    ``prefixes``, ``names`` and ``families`` (none: the steps do not use
    them)."""
    return lib.lexicon.Lexicon("".join(entry_line(entry) for entry in entries), SOURCE, prefixes, names, families)


def entry_line(entry) -> str:
    """One line of the table: ``stem alone`` or ``stem alone before``, with
    ``+`` after a stem that takes suffixes only."""
    stem, alone, before, suffixes_only = entry
    stem += lib.lexicon.SUFFIXES_ONLY if suffixes_only else ""
    return f"{stem} {alone}\n" if before == alone else f"{stem} {alone} {before}\n"


def stem_used(word: str, table):
    """The stem of ``table`` that converting the lowercase ``latin_1995``
    ``word`` uses, or ``None``."""
    starts: list = []
    lib.rules._latin_1995_letters_to_cyrillic(word, starts)
    found = table.find(word, starts)
    if found is None:
        return None
    n = found[0]
    return word[:starts[n]] if n < len(starts) else word


def break_check(entries: list, pairs: list, check: bool = True):
    """``entries`` without the ones that change a consistent pair of another
    stem that the rules write correctly, and those left out, with a pair
    each changed. Repeated until none does: leaving out a longer stem can
    let a shorter one in.

    The stem is that of the word the entry is used for: in
    ``avtomobil-furgonlar`` (автомобил-фургонлар), ``avtomobil`` is a word of
    its own stem, which its votes answer for (step 4), while ``sex`` in
    ``sexrli`` is not (сехрли: ``sex`` is left out)."""
    left_out = {}
    if not check:
        return entries, left_out
    while True:
        table = table_of(entries)
        broken = {}
        for pair in pairs:
            if not (pair.consistent and pair.rules_ok):
                continue
            used = [(stem_used(word, table), own) for word, own in pair.words]
            if not any(stem for stem, _ in used):
                continue
            if lib.convert(pair.latn, source="latin_1995", target="cyrillic", lexicon=table) == pair.cyrl:
                continue
            for stem, own in used:
                if stem is not None and stem != own:
                    broken.setdefault(stem, pair)
        if not broken:
            return entries, left_out
        left_out.update(broken)
        entries = [entry for entry in entries if entry[0] not in broken]


# --- step 6: a shorter stem with suffixes ------------------------------------------------


def shorter_stem(entry):
    """The shorter stem of ``entry`` (step 6), or ``None``: the shortest head
    of its stem, of :data:`MIN_LETTERS` letters or more, that ends where a
    letter ends and that only suffixes follow, when the entry's Cyrillic
    alone ends as the rules write those suffixes (акценти: акцент + и)."""
    stem, alone, _, _ = entry
    _, ends = _letters(stem)
    for end in ends[:-1]:
        head = stem[:end]
        if (letters(head) >= MIN_LETTERS and lib.rules.STEM_SUFFIXES.fullmatch(stem, end)
                and cyrillic_stem(Pair(alone, stem), head) is not None):
            return head
    return None


def _begins_with(pair: Pair, head: str) -> bool:
    return any(word.startswith(head) for word, _ in pair.words)


def _right(pair: Pair, table) -> bool:
    return lib.convert(pair.latn, source="latin_1995", target="cyrillic", lexicon=table) == pair.cyrl


def shorten(entries: list, pairs: list, threshold: float = THRESHOLD):
    """Step 6 on ``entries``, the table after step 5, with ``pairs``, the
    pairs it was made from. Returns ``(entries, shortened, kept)``:
    ``shortened`` maps each shorter stem to its entry (``None`` when it was
    in the table already) and the stems it took the place of; ``kept`` maps
    each stem that stays to why.

    In the order of the shorter stems, each takes the place of its longer
    ones only if every pair that a word of begins with it, and that the
    table wrote right, is still right: so ``ats`` (атс, from ``atslar``) does
    not, as it would write ``atseton`` атсетон."""
    stems = {entry[0] for entry in entries}
    groups = defaultdict(list)
    for entry in entries:
        head = None if entry[3] else shorter_stem(entry)
        if head is not None:
            groups[head].append(entry)
    forms = [pair for pair in pairs if pair.consistent and WORD_KEY.fullmatch(pair.latn)]
    suffixes = lib.rules.STEM_SUFFIXES
    table = table_of(entries)
    shortened, kept = {}, {}
    for head in sorted(groups):
        longer = groups[head]
        new = None
        if head not in stems:
            mine = [form for form in forms if form.latn.startswith(head) and suffixes.fullmatch(form.latn, len(head))]
            new, why = decide(head, mine, threshold)
            if new is None:
                kept.update((entry[0], f"{head}: {why}") for entry in longer)
                continue
        trial = sorted([entry for entry in entries if entry not in longer] + ([new] if new else []))
        trial_table = table_of(trial)
        lost = [pair for pair in pairs if _begins_with(pair, head) and _right(pair, table)
                and not _right(pair, trial_table)]
        if lost:
            kept.update((entry[0], f"{head}: would write {lost[0].latn} otherwise ({lost[0].cyrl})")
                        for entry in longer)
            continue
        entries, table = trial, trial_table
        stems = {entry[0] for entry in entries}
        shortened[head] = (new, [entry[0] for entry in longer])
    return entries, shortened, kept


# --- step 7: the medical stems ----------------------------------------------------------------


def add_medical(entries: list, pairs: list, medical: list, check: bool = True):
    """Step 7 (0.4.1): ``entries``, the table made from ``pairs`` (lex.uz),
    with entries from ``medical``, the rows of :func:`read_medical`.

    A row makes an entry ``(latn, cyrl, cyrl, False)`` when (1) its Latin is
    the 1995 spelling of its Cyrillic, ``convert(cyrl, protect=False)``; (2)
    the rules and the lex.uz table write it otherwise; and (3) it passes
    step 5 as an entry from lex.uz does: one that changes a pair of lex.uz
    is tried again taking suffixes only, and left out if it still does.
    Where lex.uz has an entry for the same stem, lex.uz's stays.

    Returns ``(entries, report)``: ``report`` has the rows by what became of
    them -- ``not_1995``, ``right``, ``conflicts`` (with the lex.uz entry),
    ``short``, ``added`` (the stems), ``suffixes_only`` and ``broken`` (stem
    -> a pair of lex.uz it changed even taking suffixes only)."""
    report = {"not_1995": [], "right": [], "conflicts": [], "short": [], "added": [], "suffixes_only": [],
              "broken": {}}
    if not medical:
        return entries, report
    lexuz = {entry[0]: entry for entry in entries}
    table = table_of(entries)
    new = []
    for row in medical:
        if lib.convert(row.cyrl, source="cyrillic", target="latin_1995", protect=False, lexicon=False) != row.latn:
            report["not_1995"].append(row)
        elif _right(row, table):
            report["right"].append(row)
        elif row.latn in lexuz:
            report["conflicts"].append((row, lexuz[row.latn]))
        elif letters(row.latn) < MIN_LETTERS:
            report["short"].append(row)
        else:
            new.append((row.latn, row.cyrl, row.cyrl, False))
    mine = {entry[0] for entry in new}
    combined, broken = break_check(sorted(entries + new), pairs, check)
    retry = [entry[:3] + (True,) for entry in new if entry[0] in broken]
    if retry:
        combined, broken = break_check(sorted(combined + retry), pairs, check)
    report["broken"] = broken
    report["added"] = sorted(entry[0] for entry in combined if entry[0] in mine)
    report["suffixes_only"] = sorted(entry[0] for entry in combined if entry[0] in mine and entry[3])
    return combined, report


# --- step 8: the review -------------------------------------------------------------------


def apply_review(entries: list, pairs: list, review: list, check: bool = True):
    """Step 8 (0.5.0): ``entries``, the table of steps 1-7, with the rows of
    ``review`` (:func:`read_review`) applied over it.

    ``drop`` takes the stem out of the table, whatever source gave it;
    ``suffixes`` makes it take suffixes only. ``add`` makes an entry
    ``(latn, cyrl, cyrl, False)`` when (1) its Latin is the 1995 spelling of
    its Cyrillic, ``convert(cyrl, protect=False)``; (2) the rules and the
    table, after the rows ``drop`` and ``suffixes``, write it otherwise; and
    (3) it passes step 5 on the lex.uz pairs: one that changes such a pair is
    tried again taking suffixes only, and left out if it still does. Where
    the table has an entry for the same stem with other Cyrillic, the
    review's takes its place.

    Returns ``(entries, report)``: ``report`` has ``dropped`` and
    ``suffixes`` (the stems that were in the table), ``absent`` (rows
    ``drop`` or ``suffixes`` whose stem was not), and the rows ``add`` by
    what became of them -- ``not_1995``, ``right``, ``conflicts`` (with the
    entry they replace), ``short``, ``added`` (the stems),
    ``suffixes_only`` and ``broken`` (stem -> a pair of lex.uz it changed
    even taking suffixes only)."""
    report = {"dropped": [], "suffixes": [], "absent": [], "not_1995": [], "right": [], "conflicts": [],
              "short": [], "added": [], "suffixes_only": [], "broken": {}}
    if not review:
        return entries, report
    table = {entry[0]: entry for entry in entries}
    for row in review:
        action = row.row["action"]
        if action == ADD:
            continue
        if row.latn not in table:
            report["absent"].append(row)
        elif action == DROP:
            del table[row.latn]
            report["dropped"].append(row.latn)
        else:
            table[row.latn] = table[row.latn][:3] + (True,)
            report["suffixes"].append(row.latn)
    current = table_of(sorted(table.values()))
    new = []
    for row in review:
        if row.row["action"] != ADD:
            continue
        if lib.convert(row.cyrl, source="cyrillic", target="latin_1995", protect=False, lexicon=False) != row.latn:
            report["not_1995"].append(row)
        elif _right(row, current):
            report["right"].append(row)
        elif letters(row.latn) < MIN_LETTERS:
            report["short"].append(row)
        else:
            if row.latn in table:
                report["conflicts"].append((row, table.pop(row.latn)))
            new.append((row.latn, row.cyrl, row.cyrl, False))
    mine = {entry[0] for entry in new}
    combined, broken = break_check(sorted(list(table.values()) + new), pairs, check)
    retry = [entry[:3] + (True,) for entry in new if entry[0] in broken]
    if retry:
        combined, broken = break_check(sorted(combined + retry), pairs, check)
    report["broken"] = broken
    report["added"] = sorted(entry[0] for entry in combined if entry[0] in mine)
    report["suffixes_only"] = sorted(entry[0] for entry in combined if entry[0] in mine and entry[3])
    return combined, report


# --- step 10: the loanwords ----------------------------------------------------------------


def add_loanwords(entries: list, pairs: list, loanwords: list):
    """Step 10 (0.14.0): ``entries``, the table of steps 1-8, with
    ``loanwords``, the entries of :func:`read_loanwords`, over it: each as it
    is given, in the place of an entry for the same stem.

    Returns ``(entries, report)``: ``report`` has ``added`` (the stems),
    ``replaced`` (the entries that gave way to another), ``hyphen`` (the
    stems with a hyphen, which make no entry: each part of such a word is
    read on its own), ``guards`` (the stems that the rules and the table wrote
    so before) and ``lost``, the pairs of lex.uz that the table before the
    step wrote right and the table after it does not."""
    report = {"added": [], "replaced": [], "hyphen": [], "guards": [], "lost": []}
    if not loanwords:
        return entries, report
    before = table_of(entries)
    table = {entry[0]: entry for entry in entries}
    for entry in loanwords:
        stem = entry[0]
        if "-" in stem:
            report["hyphen"].append(stem)
            continue
        if table.get(stem, entry) != entry:
            report["replaced"].append(table[stem])
        if _right(Pair(entry[1], stem), before):
            report["guards"].append(stem)
        table[stem] = entry
        report["added"].append(stem)
    entries = sorted(table.values())
    after = table_of(entries)
    report["lost"] = [pair for pair in pairs if _right(pair, before) and not _right(pair, after)]
    return entries, report


# --- the table ----------------------------------------------------------------------------


def build(pairs: list, keep=None, threshold: float = THRESHOLD, check: bool = True, medical=(), review=(),
          loanwords=()) -> dict:
    """The table from ``pairs``, :func:`prepare` d, seeing only those that
    ``keep`` accepts (all, if it is ``None``).

    Returns a dict: ``entries``, a sorted list of ``(stem, alone, before,
    suffixes_only)``; ``uncertain``, stem -> why it was left out at step 4;
    ``rules``, the stems left out there because the rules already write
    most of their forms right; ``broken``, stem -> a pair it changed even
    taking suffixes only (step 5); ``suffixes_only``, the stems that take
    suffixes only; ``candidates``, the number of candidate stems;
    ``shortened``, a shorter stem -> its entry (``None`` if it was in the
    table already) and the stems it took the place of, and ``kept``, a stem
    that step 6 left as it was -> why; ``medical``, what step 7 made of
    ``medical``, the rows of :func:`read_medical` (none by default);
    ``review``, what step 8 made of ``review``, the rows of
    :func:`read_review` (none by default); ``reviewed``, the entries of steps
    1-8; and ``loanwords``, what step 10 made of ``loanwords``, the entries of
    :func:`read_loanwords` (none by default).
    """
    seen = [pair for pair in pairs if keep is None or keep(pair)]
    words = defaultdict(list)
    candidates = set()
    for pair in seen:
        if pair.consistent and WORD_KEY.fullmatch(pair.latn):
            # Every consistent form votes, an abbreviation too (мат 235 against
            # мать 5); only a word makes its stem a candidate.
            words[pair.stem].append(pair)
            if pair.kind == "word" and not pair.rules_ok:
                candidates.add(pair.stem)
    entries, uncertain, rules = [], {}, []
    for stem in sorted(candidates):
        entry, why = decide(stem, words[stem], threshold)
        if entry is not None:
            entries.append(entry)
        elif why == RULES_AGREE:
            rules.append(stem)
        else:
            uncertain[stem] = why
    decided = {entry[0]: entry for entry in entries}
    entries, broken = break_check(entries, seen, check)
    # A stem left out is tried again taking suffixes only (sex in sexlar, not
    # in sexrli), and stays out if it breaks a pair even so.
    retry = [decided[stem][:3] + (True,) for stem in sorted(broken)]
    if retry:
        entries, broken = break_check(sorted(entries + retry), seen, check)
    # Step 6: a shorter stem takes the place of its longer ones, and gives it
    # back if it changes a pair even so (step 5), rather than take suffixes
    # only.
    entries, shortened, kept = shorten(entries, seen, threshold)
    while True:
        entries, more = break_check(entries, seen, check)
        back = sorted(stem for stem in more if stem in shortened)
        broken.update((stem, pair) for stem, pair in more.items() if stem not in shortened)
        if not back:
            break
        for stem in back:
            new, longer = shortened.pop(stem)
            entries = sorted(entries + [entry for entry in decided.values() if entry[0] in longer])
            kept.update((old, f"{stem}: changes {more[stem].latn} ({more[stem].cyrl})") for old in longer)
    # Step 7: the medical stems, after the table from lex.uz.
    entries, from_medical = add_medical(entries, seen, list(medical), check)
    # Step 8: the review, over the table of the two sources.
    reviewed, from_review = apply_review(entries, seen, list(review), check)
    # Step 10: the loanwords, over all of that.
    entries, from_loanwords = add_loanwords(reviewed, seen, list(loanwords))
    return {"entries": entries, "uncertain": uncertain, "rules": rules, "broken": broken,
            "suffixes_only": sorted(entry[0] for entry in entries if entry[3]), "candidates": len(candidates),
            "shortened": shortened, "kept": kept, "medical": from_medical, "review": from_review,
            "reviewed": reviewed, "loanwords": from_loanwords}


# --- the files ----------------------------------------------------------------------------

_PYTHON_HEAD = '''\
"""The Latin -> Cyrillic exceptions table, made from lex.uz word pairs, a
list of medical stems, a review of the table, lists of loanwords and of
misspelt ones, and scientific terms.

Made by ``tools/build_lexicon.py`` from
``evaluation/lexuz-2026-12/{data}``,
``evaluation/medical-2026-12/{medical}``,
``evaluation/lexicon-review-2026-12/{review}``,
``evaluation/loanwords-2026-12/{loanwords}``,
``evaluation/misspellings-2026-12/{misspellings}`` and
``evaluation/terms-2026-12/{terms}``, with the prefixes of
``evaluation/lexicon-review-2026-12/{prefixes}``, the names of
``evaluation/places-2026-12/{names}`` and the families of
``evaluation/terms-2026-12/{families}``: do not edit, run
``python tools/build_lexicon.py --write``. ``js/src/lexicon.js`` has the same
entries. :mod:`akademtranslit.lexicon` reads it: one stem a line, its Cyrillic
alone and, if it differs, before a suffix; ``+`` after a stem that takes
suffixes only.
"""

SOURCE = "{source}"

#: The first parts of compound words, after which a stem of the table is found.
PREFIXES = (
{prefix_lines})

#: Official foreign names whose official Cyrillic no rule gives back, as
#: ``(latin_1995, cyrillic)``: тс or с for ц (0.8.0); ь, э, й, and ц for a
#: Latin s (0.9.0).
PROPER_NAMES = (
{name_lines})

#: The roots of scientific terms and their Cyrillic, found inside a word too
#: (0.17.0); ``~`` is Uzbek suffixes, or nothing, up to the end of the word.
FAMILIES = (
{family_lines})

ENTRIES = """\\
'''

_JS_HEAD = """\
// The Latin -> Cyrillic exceptions table, made from lex.uz word pairs, a list
// of medical stems, a review of the table, lists of loanwords and of misspelt
// ones, and scientific terms.
//
// Made by tools/build_lexicon.py from evaluation/lexuz-2026-12/{data},
// evaluation/medical-2026-12/{medical},
// evaluation/lexicon-review-2026-12/{review},
// evaluation/loanwords-2026-12/{loanwords},
// evaluation/misspellings-2026-12/{misspellings} and
// evaluation/terms-2026-12/{terms}, with the prefixes of
// evaluation/lexicon-review-2026-12/{prefixes}, the names of
// evaluation/places-2026-12/{names} and the families of
// evaluation/terms-2026-12/{families}:
// do not edit, run `python tools/build_lexicon.py --write`. The same entries
// as src/akademtranslit/lexicon_data.py: one stem a line, its Cyrillic alone
// and, if it differs, before a suffix; + after a stem that takes suffixes only.
// Then the source, the first parts of compound words, after which a stem of
// the table is found, and official foreign names with their Cyrillic (0.8.0);
// the names of KNOWN_NAMES of tables.js come after them (0.15.0). Last the
// roots of scientific terms and their Cyrillic, found inside a word too
// (0.17.0); ~ is Uzbek suffixes, or nothing, up to the end of the word.
//
// index.js does not import this module. Pass it to the functions that convert
// to Cyrillic: convert(text, source, "cyrillic", {{ lexicon }}),
// toCyrillic(text, {{ lexicon }}), validate(text, "cyrillic", {{ lexicon }}).

import {{ Lexicon }} from "./rules.js";
import {{ KNOWN_NAMES }} from "./tables.js";

/** The table made from lex.uz, the medical stems, the review, the loanwords and the terms ({count} stems). */
export const lexicon = new Lexicon(
  `\\
"""


def _prefix_lines(prefixes: list, indent: str, width: int = 80) -> str:
    """``prefixes`` as quoted strings, each followed by a comma, in lines of
    at most ``width`` characters after ``indent``."""
    lines, line = [], ""
    for prefix in prefixes:
        item = f'"{prefix}",'
        if line and len(line) + 1 + len(item) > width:
            lines.append(line)
            line = ""
        line = f"{line} {item}" if line else item
    if line:
        lines.append(line)
    return "".join(f"{indent}{line}\n" for line in lines)


def _name_lines(names: list, indent: str, open_: str, close: str) -> str:
    """``names``, (latin, cyrillic) pairs, one a line, as tuples or arrays; the
    families (0.17.0), four strings each, too."""
    return "".join(indent + open_ + ", ".join(f'"{text}"' for text in name) + close + ",\n" for name in names)


#: The names of the files that the heads of the two texts name.
_SOURCES = dict(data=DATA.name, medical=MEDICAL.name, review=REVIEW.name, loanwords=LOANWORDS.name,
                misspellings=MISSPELLINGS.name, terms=TERMS.name, prefixes=PREFIXES.name, names=NAMES.name,
                families=FAMILIES.name)


def python_text(entries: list, prefixes=(), names=(), families=()) -> str:
    body = "".join(entry_line(entry) for entry in entries)
    return (_PYTHON_HEAD.format(**_SOURCES, source=SOURCE,
                                prefix_lines=_prefix_lines(prefixes, "    "),
                                name_lines=_name_lines(names, "    ", "(", ")"),
                                family_lines=_name_lines(families, "    ", "(", ")"))
            + body + '"""\n')


def js_text(entries: list, prefixes=(), names=(), families=()) -> str:
    body = "".join(entry_line(entry) for entry in entries)
    return (_JS_HEAD.format(**_SOURCES, count=len(entries)) + body
            + f'`,\n  "{SOURCE}",\n  [\n{_prefix_lines(prefixes, "    ")}  ],\n'
            + f'  [\n{_name_lines(names, "    ", "[", "]")}    ...KNOWN_NAMES,\n  ],\n'
            + f'  [\n{_name_lines(families, "    ", "[", "]")}  ],\n);\n')


def report(result: dict, pairs: list, prefixes: list, names=(), families=()) -> None:
    entries = result["entries"]
    words = [p for p in pairs if p.kind == "word"]
    print(f"pairs {len(pairs)}, consistent {sum(p.consistent for p in pairs)}, "
          f"right by the rules {sum(p.rules_ok for p in pairs)}")
    seeds = [p for p in pairs if p.consistent and not p.rules_ok and p.kind == "word" and WORD_KEY.fullmatch(p.latn)]
    print(f"forms to fix (consistent words): {len(seeds)}, {sum(p.count for p in seeds)} occurrences; "
          f"word forms {len(words)}")
    soft = [e for e in entries if e[1].endswith(SOFT_SIGN)]
    dropped = [e for e in soft if e[2] != e[1]]
    print(f"candidate stems {result['candidates']}; entries {len(entries)} "
          f"(alone with a final ь: {len(soft)}, of them without it before a suffix: {len(dropped)}); "
          f"uncertain {len(result['uncertain'])}; the rules agree with most forms {len(result['rules'])}; "
          f"taking suffixes only {len(result['suffixes_only'])}; "
          f"left out by the break check {len(result['broken'])}")
    print(f"prefixes of compound words: {len(prefixes)} ({PREFIXES.relative_to(REPO)}), "
          f"of them stems of the table: {', '.join(p for p in prefixes if any(e[0] == p for e in entries)) or 'none'}")
    print(f"official names (step 9): {len(names)} ({NAMES.relative_to(REPO)}): "
          + "; ".join(f"{latin} {cyrillic}" for latin, cyrillic in names))
    print(f"families of terms (step 11): {len(families)} ({FAMILIES.relative_to(REPO)})")
    for path, text in ((PYTHON_FILE, python_text(entries, prefixes, names, families)),
                       (JS_FILE, js_text(entries, prefixes, names, families))):
        data = text.encode("utf-8")
        print(f"{path.relative_to(REPO)}: {len(data)} bytes, gzip {len(gzip.compress(data, mtime=0))} bytes")
    print("\nuncertain (step 4):")
    for stem, why in sorted(result["uncertain"].items(), key=lambda item: -_occurrences(item[0], pairs)):
        print(f"  {stem} [{_occurrences(stem, pairs)}]: {why}")
    print("\nthe rules write them as most of their forms have it (step 4):")
    print("  " + ", ".join(result["rules"]))
    print("\ntaking suffixes only (step 5):")
    print("  " + ", ".join(result["suffixes_only"]))
    print("\nleft out by the break check, even taking suffixes only (step 5):")
    for stem, pair in sorted(result["broken"].items()):
        print(f"  {stem} [{_occurrences(stem, pairs)}]: {pair.latn} -> {pair.cyrl}")
    print(f"\na shorter stem in place of longer ones (step 6): {len(result['shortened'])}")
    for head, (new, longer) in sorted(result["shortened"].items()):
        cyrillic = "in the table already" if new is None else " ".join(dict.fromkeys(new[1:3]))
        print(f"  {head} ({cyrillic}): {', '.join(longer)}")
    print(f"\nleft as they were by step 6: {len(result['kept'])}")
    for stem, why in sorted(result["kept"].items()):
        print(f"  {stem}: {why}")
    medical = result["medical"]
    print(f"\nthe medical stems (step 7): {MEDICAL.relative_to(REPO)}")
    print(f"  not the 1995 spelling of their Cyrillic: {len(medical['not_1995'])}")
    for row in medical["not_1995"]:
        back = lib.convert(row.cyrl, source="cyrillic", target="latin_1995", protect=False, lexicon=False)
        print(f"    {row.latn} {row.cyrl}: the 1995 spelling is {back}")
    print(f"  right already, by the rules or the lex.uz table: {len(medical['right'])}")
    print(f"  lex.uz has the stem with other Cyrillic, and its entry stays: {len(medical['conflicts'])}")
    for row, entry in medical["conflicts"]:
        print(f"    {row.latn} {row.cyrl}: lex.uz {' '.join(dict.fromkeys(entry[1:3]))}")
    print(f"  shorter than {MIN_LETTERS} letters: {len(medical['short'])}")
    for row in medical["short"]:
        print(f"    {row.latn} {row.cyrl}")
    print(f"  entries: {len(medical['added'])}, of them taking suffixes only: {len(medical['suffixes_only'])}")
    print("    " + ", ".join(stem + ("+" if stem in medical["suffixes_only"] else "") for stem in medical["added"]))
    print(f"  left out by the break check, even taking suffixes only: {len(medical['broken'])}")
    for stem, pair in sorted(medical["broken"].items()):
        print(f"    {stem}: {pair.latn} -> {pair.cyrl}")
    review = result["review"]
    print(f"\nthe review (step 8): {REVIEW.relative_to(REPO)}")
    print(f"  dropped: {len(review['dropped'])}: {', '.join(review['dropped'])}")
    print(f"  taking suffixes only: {len(review['suffixes'])}: {', '.join(review['suffixes'])}")
    print(f"  drop or suffixes, not in the table: {len(review['absent'])}")
    for row in review["absent"]:
        print(f"    {row.latn} ({row.row['action']})")
    print(f"  add, not the 1995 spelling of their Cyrillic: {len(review['not_1995'])}")
    for row in review["not_1995"]:
        back = lib.convert(row.cyrl, source="cyrillic", target="latin_1995", protect=False, lexicon=False)
        print(f"    {row.latn} {row.cyrl}: the 1995 spelling is {back}")
    print(f"  add, right already, by the rules or the table: {len(review['right'])}")
    for row in review["right"]:
        print(f"    {row.latn} {row.cyrl}")
    print(f"  add, in place of an entry with other Cyrillic: {len(review['conflicts'])}")
    for row, entry in review["conflicts"]:
        print(f"    {row.latn} {row.cyrl}: was {' '.join(dict.fromkeys(entry[1:3]))}")
    print(f"  add, shorter than {MIN_LETTERS} letters: {len(review['short'])}")
    print(f"  entries: {len(review['added'])}, of them taking suffixes only: {len(review['suffixes_only'])}")
    print("    " + ", ".join(stem + ("+" if stem in review["suffixes_only"] else "") for stem in review["added"]))
    print(f"  left out by the break check, even taking suffixes only: {len(review['broken'])}")
    for stem, pair in sorted(review["broken"].items()):
        print(f"    {stem}: {pair.latn} -> {pair.cyrl}")
    loanwords = result["loanwords"]
    print(f"\nthe loanwords (step 10): {LOANWORDS.relative_to(REPO)}, {MISSPELLINGS.relative_to(REPO)}, "
          f"{TERMS.relative_to(REPO)}")
    print(f"  entries: {len(loanwords['added'])}; in place of another entry: "
          + ("; ".join(" ".join(map(str, entry[:3])) for entry in loanwords["replaced"]) or "none"))
    print(f"  written so before, and kept so: {', '.join(loanwords['guards']) or 'none'}")
    print(f"  with a hyphen, no entry: {', '.join(loanwords['hyphen']) or 'none'}")
    print(f"  pairs of lex.uz that were right before the step and are not after it: {len(loanwords['lost'])}, "
          f"{sum(pair.count for pair in loanwords['lost'])} occurrences")
    for pair in sorted(loanwords["lost"], key=lambda pair: (-pair.count, pair.latn)):
        print(f"    {pair.latn} [{pair.count}{', an abbreviation' if pair.kind == 'abbr' else ''}]: {pair.cyrl}")


def _occurrences(stem: str, pairs: list) -> int:
    return sum(p.count for p in pairs if p.stem == stem)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write the two table files")
    mode.add_argument("--check", action="store_true", help="exit 1 if the files differ from a fresh build")
    mode.add_argument("--report", action="store_true", help="print what went in and what was left out")
    args = parser.parse_args(argv)
    load_library()
    pairs = prepare(read_pairs())
    result = build(pairs, medical=read_medical(), review=read_review(),
                   loanwords=read_loanwords() + read_loanwords(MISSPELLINGS) + read_loanwords(TERMS))
    prefixes = read_prefixes()
    # Step 9: the names, checked against the table of steps 1-8 (0.8.0): the
    # loanwords have some of them too, in lowercase (polsha, vyetnam).
    names = read_names(table=table_of(result["reviewed"], prefixes))
    # Step 11: the families, checked with the whole table (0.17.0).
    rows = read_families()
    families = families_of(rows)
    check_families(rows, table_of(result["entries"], prefixes, names, families))
    texts = {
        PYTHON_FILE: python_text(result["entries"], prefixes, names, families),
        JS_FILE: js_text(result["entries"], prefixes, names, families),
    }
    counts = f"{len(result['entries'])} stems, {len(prefixes)} prefixes, {len(names)} names and {len(families)} families"
    if args.write:
        for path, text in texts.items():
            path.write_bytes(text.encode("utf-8"))
        print(f"wrote {counts} to {', '.join(str(p.relative_to(REPO)) for p in texts)}")
        return 0
    if args.check:
        stale = [p for p, text in texts.items() if not p.is_file() or p.read_bytes() != text.encode("utf-8")]
        if stale:
            print("stale: " + ", ".join(str(p.relative_to(REPO)) for p in stale)
                  + "; run python tools/build_lexicon.py --write")
            return 1
        print(f"ok: {counts}, both files match")
        return 0
    report(result, pairs, prefixes, names, families)
    return 0


if __name__ == "__main__":
    sys.exit(main())

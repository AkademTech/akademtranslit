#!/usr/bin/env python3
"""Measure english_spans (0.11.0) on evaluation/english-2026-12/sentences.tsv
and on the Uzbek words of evaluation/.

    python tools/evaluate_english.py           # the counts and the rows that miss
    python tools/evaluate_english.py --rows    # every row with what was found

Each row of the file is a short text: ``en-...``, an English one (of an
abstract, a name, an address, a reference, a title, a sentence);
``en-quote``, an Uzbek sentence with an English quote or bracket; ``uz``, an
Uzbek text, most with English names or with Uzbek words that English has
too. An English passage is *found* when ``english_spans(text)`` has exactly
its span. A *false signal* is a span of an ``uz`` row, or a span of an
``en-quote`` row other than its quote.

There is no Uzbek running text in ``evaluation/``, so the tool makes
sentences of the words of ``evaluation/lexuz-2026-12``, drawn as often as
they occur there, with a fixed seed, in both Latin orthographies: *plain*;
*salted*, with one to three of the Uzbek words that are English function
words too (``of``, ``and``, ``but``, ``in``); and *named*, with one of
:data:`NAMES`, English names and titles, in the sentence. Each span in one is
a false signal. None of :data:`~akademtranslit.english.STRONG_WORDS` is a
word of that file, so the plain and the salted ones test ``of``, ``and`` and
the signs beside them, and the named ones the strong words. The cells of the
other files of ``evaluation/`` are read as texts of their own.

``holdout.tsv`` (0.12.0) is a closed set, which the rule was not chosen on:
50 English texts and 30 Uzbek ones, each a line of its own. An English text
counts when a passage is found in it, and *whole* when it is all found.

``words.tsv`` and ``words-uzbek.txt`` (0.18.0) are for the single English
words that ``english_spans`` finds too: Uzbek sentences with English words, as
``skip_english=True`` must write them, and Uzbek sentences that it must not
touch. In the sentences above such a word is no false signal when it is a word
of an English name: the ``Chrome`` of ``Google Chrome``.

Not part of the installed package; the library is imported from ``src/``.
"""

from __future__ import annotations

import argparse
import gzip
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import accumulate
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "evaluation" / "english-2026-12" / "sentences.tsv"
HOLDOUT = DATA.with_name("holdout.tsv")
SINGLE = DATA.with_name("words.tsv")
UZBEK = DATA.with_name("words-uzbek.txt")
WORDS = REPO / "evaluation" / "lexuz-2026-12" / "lexuz-core-2026-12-06.tsv.gz"
#: The other files with Uzbek words, and their columns in Latin letters.
OTHER = {
    "official/rasmiy-yozuvlar.tsv": ("word",),
    "places-2026-12/proper-names.tsv": ("latin_1995",),
    "places-2026-12/classifier-check.tsv": ("latin",),
    "medical-2026-12/stems.tsv": ("latn",),
}
COLUMNS = ("id", "kind", "text", "english")
ENGLISH_KINDS = ("en-abstract", "en-name", "en-address", "en-reference", "en-title", "en-sentence")
KINDS = ENGLISH_KINDS + ("en-quote", "uz")

SEED = 20261223
#: The sorts of sentences made, and how many of each in each orthography.
SORTS = ("plain", "salted", "named")
SENTENCES = 20_000

#: English names and titles that an Uzbek sentence may have in it.
NAMES = (
    "The Lancet", "The New York Times", "The Economist", "The Washington Post", "World Bank", "Windows", "Microsoft",
    "Microsoft Word for Mac", "Android for Work", "Forbes for Women", "Facebook", "WhatsApp", "Law and Order",
    "Coca-Cola and Pepsi", "Star Wars", "Harvard Business School", "Cambridge University Press", "New York",
    "Bank of America", "The World Bank", "Google Chrome", "Manchester United", "The Beatles", "Hotel For You",
    "Web of Science", "World Wide Web", "Doctors Without Borders", "Save the Children", "Tower of London",
)

#: Another, in an Uzbek text of :data:`HOLDOUT`.
OTHER_NAMES = ("Silk Road Business School",)

#: The library, once :func:`load_library` has imported it.
lib = None


def load_library(src: Path = REPO / "src") -> None:
    """Import ``akademtranslit`` from ``src`` as :data:`lib`."""
    global lib
    sys.path.insert(0, str(src))
    import akademtranslit

    lib = akademtranslit


def read_rows(path: Path = DATA) -> list:
    """The rows of ``path``, after its ``#`` lines and header, as dicts; the
    last column, empty for an Uzbek row, may be left out with its tab."""
    rows = []
    header = None
    for line in path.read_text(encoding="utf-8").split("\n"):
        if not line or line.startswith("#"):
            continue
        fields = tuple(line.split("\t"))
        if header is None:
            if fields != COLUMNS:
                raise ValueError(f"{path.name}: the columns are {fields}, not {COLUMNS}")
            header = fields
            continue
        if len(fields) == len(COLUMNS) - 1:
            fields += ("",)
        if len(fields) != len(COLUMNS):
            raise ValueError(f"{path.name}: {len(fields)} columns in {line!r}")
        row = dict(zip(header, fields))
        if row["kind"] not in KINDS or (row["kind"] == "uz") != (row["english"] == ""):
            raise ValueError(f"{path.name}: {row['id']}: kind {row['kind']!r} and english {row['english']!r}")
        if row["english"] not in row["text"]:
            raise ValueError(f"{path.name}: {row['id']}: the English passage is not in the text")
        rows.append(row)
    return rows


def measure(rows: list) -> dict:
    """For each row, what was found: ``{"rows": [(row, spans, found,
    false_signal)], "counts": {...}, "found": {...}, "false": {...}}``, the
    last three by kind; ``found`` has the kinds with an English passage and
    ``false`` has ``uz`` and ``en-quote``."""
    out = []
    counts = {kind: 0 for kind in KINDS}
    found_by_kind = {kind: 0 for kind in KINDS if kind != "uz"}
    false_by_kind = {"uz": 0, "en-quote": 0}
    for row in rows:
        text, kind = row["text"], row["kind"]
        spans = lib.english_spans(text)
        expected = None
        if row["english"]:
            start = text.index(row["english"])
            expected = (start, start + len(row["english"]))
        found = expected in spans
        false_signal = kind in false_by_kind and any(span != expected and not _in_a_name(text, *span) for span in spans)
        counts[kind] += 1
        if kind in found_by_kind:
            found_by_kind[kind] += found
        if kind in false_by_kind:
            false_by_kind[kind] += false_signal
        out.append((row, spans, found, false_signal))
    return {"rows": out, "counts": counts, "found": found_by_kind, "false": false_by_kind}


def measure_holdout(path: Path = HOLDOUT) -> dict:
    """The counts of ``path``, whose rows are an id, ``en`` or ``uz`` and a text:
    ``{"en", "found", "whole", "uz", "false"}``."""
    out = dict.fromkeys(("en", "found", "whole", "uz", "false"), 0)
    lines = [line for line in path.read_text(encoding="utf-8").split("\n") if line and not line.startswith("#")]
    for line in lines[1:]:
        _, kind, text = line.split("\t")
        out[kind] += 1
        if kind == "uz":
            out["false"] += bool(false_signals([text]))
            continue
        # The passages alone: a single word of the list is not the text found.
        spans = lib.english._passages(text)
        out["found"] += bool(spans)
        out["whole"] += spans == [(0, len(text))]
    return out


def measure_words() -> dict:
    """The counts of :data:`SINGLE` and :data:`UZBEK` (0.18.0): ``{"rows",
    "latin_2026", "cyrillic", "uzbek", "untouched"}``."""
    rows = [line.split("\t") for line in SINGLE.read_text(encoding="utf-8").split("\n")[1:] if line]
    uzbek = [line for line in UZBEK.read_text(encoding="utf-8").split("\n") if line]
    out = {"rows": len(rows), "latin_2026": 0, "cyrillic": 0, "uzbek": len(uzbek), "untouched": 0}
    for text, latin, cyrillic in rows:
        out["latin_2026"] += lib.convert(text, target="latin_2026", skip_english=True) == latin
        out["cyrillic"] += lib.convert(text, target="cyrillic", skip_english=True) == cyrillic
    for text in uzbek:
        out["untouched"] += all(lib.convert(text, target=t, skip_english=True) == lib.convert(text, target=t)
                                for t in ("latin_2026", "cyrillic"))
    return out


def read_words() -> tuple:
    """``(words, counts)`` of :data:`WORDS`: the Latin forms in the 1995
    orthography and how often each occurs."""
    words, counts = [], []
    for line in gzip.decompress(WORDS.read_bytes()).decode("utf-8").split("\n"):
        if line and not line.startswith(("#", "cyrl\t")):
            cells = line.split("\t")
            if cells[2] == "word":
                words.append(cells[1])
                counts.append(int(cells[3]))
    return words, counts


def other_cells() -> list:
    """The Uzbek cells in Latin letters of the files of :data:`OTHER`."""
    out = []
    for name, columns in OTHER.items():
        header = None
        for line in (REPO / "evaluation" / name).read_text(encoding="utf-8").split("\n"):
            if not line or line.startswith("#"):
                continue
            cells = line.split("\t")
            if header is None:
                header = [cells.index(column) for column in columns]
                continue
            out += [cells[n] for n in header]
    return out


def made_sentences(sort: str, number: int = SENTENCES, seed: int = SEED) -> list:
    """``number`` sentences of the sort ``sort`` of :data:`SORTS` in the 1995
    orthography, and as many in that of 2026, made of the words of
    :data:`WORDS` (see the head of this file)."""
    english = lib.english
    words, counts = read_words()
    salt = sorted((english.HELPER_WORDS | english.LINKING_WORDS) & set(words))
    totals = list(accumulate(counts))
    rng = random.Random(f"{seed} {sort}")
    made = []
    for _ in range(number):
        chosen = rng.choices(words, cum_weights=totals, k=rng.randint(3, 12))
        if sort == "salted":
            for _ in range(rng.randint(1, 3)):
                chosen.insert(rng.randint(0, len(chosen)), rng.choice(salt))
        name = None
        if sort == "named":
            name = rng.choice(NAMES)
            chosen.insert(rng.randint(0, len(chosen)), name)
        shape = rng.random()
        if shape < 0.1:
            chosen = [w if w == name else w.upper() for w in chosen]
        elif shape < 0.2:
            chosen = [w if w == name else w[:1].upper() + w[1:] for w in chosen]
        else:
            chosen[0] = chosen[0][:1].upper() + chosen[0][1:]
        made.append(" ".join(chosen) + rng.choice(("", ".", "?")))
    protect = lib.Protect(terms=NAMES) if sort == "named" else True
    return made + [lib.convert(text, "latin_1995", "latin_2026", protect=protect) for text in made]


def false_signals(texts: list) -> list:
    """The ones of ``texts``, Uzbek all, in which ``english_spans`` finds a
    passage or a word, other than a word of one of :data:`NAMES`: the
    ``Chrome`` of ``Google Chrome`` is English (0.18.0)."""
    return [text for text in texts if any(not _in_a_name(text, a, b) for a, b in lib.english_spans(text))]


def _in_a_name(text: str, start: int, end: int) -> bool:
    """True if ``text[start:end]`` is one word of one of :data:`NAMES` or
    :data:`OTHER_NAMES`, which stands there."""
    if " " in text[start:end]:
        return False
    for name in NAMES + OTHER_NAMES:
        at = text.find(name)
        if 0 <= at <= start and end <= at + len(name):
            return True
    return False


def _measure_sort(sort: str) -> tuple:
    """``(number of sentences, false signals, sentences with a word of a name
    found)`` of one sort, in a process of its own."""
    load_library()
    texts = made_sentences(sort)
    wrong = false_signals(texts)
    return len(texts), wrong, sum(1 for text in texts if lib.english_spans(text)) - len(wrong)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("--rows", action="store_true", help="print every row")
    args = parser.parse_args(argv)
    load_library()
    result = measure(read_rows())
    counts, found, false = result["counts"], result["found"], result["false"]
    english = sum(counts[kind] for kind in found)
    print(f"akademtranslit {lib.__version__}: {sum(counts.values())} rows, {DATA.relative_to(REPO)}")
    print(f"found: {sum(found.values())} of {english} English passages "
          f"({', '.join(f'{kind} {found[kind]} of {counts[kind]}' for kind in found)})")
    print(f"false signals: {false['uz']} of {counts['uz']} Uzbek texts, "
          f"{false['en-quote']} of {counts['en-quote']} Uzbek sentences around a quote")
    for row, spans, hit, false_signal in result["rows"]:
        missed = row["kind"] != "uz" and not hit
        if args.rows or missed or false_signal:
            mark = "MISSED " if missed else "FALSE  " if false_signal else ""
            print(f"  {mark}{row['id']} {row['kind']}: {row['text']} -> {[row['text'][a:b] for a, b in spans]}")
    closed = measure_holdout()
    print(f"{HOLDOUT.name}: found in {closed['found']} of {closed['en']} English texts, {closed['whole']} whole; "
          f"false signals in {closed['false']} of {closed['uz']} Uzbek texts")
    words = measure_words()
    print(f"{SINGLE.name}: {words['latin_2026']} of {words['rows']} right in latin_2026, {words['cyrillic']} in Cyrillic; "
          f"{UZBEK.name}: {words['untouched']} of {words['uzbek']} as without skip_english")
    cells = other_cells()
    made = {"cells of the other files": (len(cells), false_signals(cells), 0)}
    with ProcessPoolExecutor(len(SORTS)) as pool:
        made.update(zip((f"{sort} sentences" for sort in SORTS), pool.map(_measure_sort, SORTS)))
    for name, (number, wrong, named) in made.items():
        print(f"{name}: {len(wrong)} false signals in {number}" + (f"; a word of a name in {named}" if named else ""))
        for text in wrong[:20]:
            print(f"  FALSE  {text} -> {[text[a:b] for a, b in lib.english_spans(text)]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

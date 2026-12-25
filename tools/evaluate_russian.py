#!/usr/bin/env python3
"""Measure russian_spans (0.8.0) on evaluation/russian-2026-12/sentences.tsv.

    python tools/evaluate_russian.py           # the counts and the rows that miss
    python tools/evaluate_russian.py --rows    # every row with what was found

Each row is a short sentence: ``ru``, a Russian sentence; ``ru-quote``, an
Uzbek sentence with a Russian quote; ``uz``, an Uzbek sentence, many of them
with Russian loanwords. A Russian passage is *found* when
``russian_spans(text)`` has exactly its span (the sentence without the
spaces around it, or the inside of the quote). A *false signal* is a span
of an Uzbek row, or a span of a ``ru-quote`` row other than its quote.

The second file, ``one-word.tsv`` (0.16.0), has 200 Uzbek sentences with one
word in ``щ`` or ``ы`` each, for which the *other* words that a span takes are
counted, 35 more that were written after the rule, and 100 Russian sentences,
which are found when the whole sentence is the span. Not part of the installed
package; the library is imported from ``src/``.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "evaluation" / "russian-2026-12" / "sentences.tsv"
COLUMNS = ("id", "kind", "text", "russian")
KINDS = ("ru", "ru-quote", "uz")
ONE_WORD = REPO / "evaluation" / "russian-2026-12" / "one-word.tsv"
ONE_WORD_COLUMNS = ("id", "kind", "text", "word")
WORD_RE = re.compile("[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)*")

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
        if row["kind"] not in KINDS or (row["kind"] == "uz") != (row["russian"] == ""):
            raise ValueError(f"{path.name}: {row['id']}: kind {row['kind']!r} and russian {row['russian']!r}")
        if row["russian"] not in row["text"]:
            raise ValueError(f"{path.name}: {row['id']}: the Russian passage is not in the text")
        rows.append(row)
    return rows


def measure(rows: list) -> dict:
    """For each row, what was found: ``{"rows": [(row, spans, found,
    false_signal)], "counts": {...}}``. ``counts`` has, for each kind, the
    rows and, for ``ru`` and ``ru-quote``, those found; ``false`` counts the
    ``uz`` and ``ru-quote`` rows with a false signal."""
    out = []
    counts = {kind: 0 for kind in KINDS}
    found_by_kind = {"ru": 0, "ru-quote": 0}
    false_by_kind = {"uz": 0, "ru-quote": 0}
    for row in rows:
        text = row["text"]
        spans = lib.russian_spans(text)
        expected = None
        if row["russian"]:
            start = text.index(row["russian"])
            expected = (start, start + len(row["russian"]))
        found = expected in spans
        false_signal = any(span != expected for span in spans) if row["kind"] != "ru" else False
        counts[row["kind"]] += 1
        if row["kind"] in found_by_kind:
            found_by_kind[row["kind"]] += found
        if row["kind"] in false_by_kind:
            false_by_kind[row["kind"]] += false_signal
        out.append((row, spans, found, false_signal))
    return {"rows": out, "counts": counts, "found": found_by_kind, "false": false_by_kind}


def read_one_word(path: Path = ONE_WORD) -> list:
    """The rows of ``one-word.tsv``, as dicts; each is checked: the word of an
    Uzbek row is the only one in it with ``щ`` or ``ы``, and a Russian row,
    whose empty last column may be left out, has one too."""
    rows = []
    header = None
    for line in path.read_text(encoding="utf-8").split("\n"):
        if not line or line.startswith("#"):
            continue
        fields = tuple(line.split("\t"))
        if header is None:
            if fields != ONE_WORD_COLUMNS:
                raise ValueError(f"{path.name}: the columns are {fields}, not {ONE_WORD_COLUMNS}")
            header = fields
            continue
        row = dict(zip(header, fields + ("",)))
        marked = [word for word in WORD_RE.findall(row["text"]) if re.search("[щыЩЫ]", word)]
        if row["kind"] not in ("uz", "uz-later", "ru") or not marked or row["kind"] != "ru" and marked != [row["word"]]:
            raise ValueError(f"{path.name}: {line!r}")
        rows.append(row)
    return rows


def measure_one_word(rows: list) -> dict:
    """``uz`` and ``uz-later``: the rows, their words but the one, those that a
    span takes, and the ids of the sentences these are in; ``ru``: the rows and
    the ids of those that are not found whole."""
    counts = {kind: {"rows": 0, "words": 0, "taken": 0, "ids": []} for kind in ("uz", "uz-later")}
    russian = {"rows": 0, "missed": []}
    for row in rows:
        spans = lib.russian_spans(row["text"])
        if row["kind"] == "ru":
            russian["rows"] += 1
            if spans != [(0, len(row["text"]))]:
                russian["missed"].append(row["id"])
            continue
        uzbek = counts[row["kind"]]
        others = [m for m in WORD_RE.finditer(row["text"]) if m.group() != row["word"]]
        taken = sum(any(a <= m.start() and m.end() <= b for a, b in spans) for m in others)
        uzbek["rows"] += 1
        uzbek["words"] += len(others)
        uzbek["taken"] += taken
        if taken:
            uzbek["ids"].append(row["id"])
    return {**counts, "ru": russian}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rows", action="store_true", help="print every row")
    args = parser.parse_args(argv)
    load_library()
    result = measure(read_rows())
    counts, found, false = result["counts"], result["found"], result["false"]
    russian = counts["ru"] + counts["ru-quote"]
    print(f"akademtranslit {lib.__version__}: {sum(counts.values())} rows, {DATA.relative_to(REPO)}")
    print(f"found: {found['ru'] + found['ru-quote']} of {russian} Russian passages "
          f"({found['ru']} of {counts['ru']} sentences, {found['ru-quote']} of {counts['ru-quote']} quotes)")
    print(f"false signals: {false['uz']} of {counts['uz']} Uzbek sentences, "
          f"{false['ru-quote']} of {counts['ru-quote']} Uzbek sentences around a quote")
    for row, spans, hit, false_signal in result["rows"]:
        missed = row["kind"] != "uz" and not hit
        if args.rows or missed or false_signal:
            mark = "MISSED " if missed else "FALSE  " if false_signal else ""
            print(f"  {mark}{row['id']} {row['kind']}: {row['text']} -> {[row['text'][a:b] for a, b in spans]}")
    rows = read_one_word()
    one = measure_one_word(rows)
    texts = {row["id"]: row["text"] for row in rows}
    russian = one["ru"]
    print(ONE_WORD.relative_to(REPO))
    for kind in ("uz", "uz-later"):
        uzbek = one[kind]
        print(f"{kind}: {uzbek['taken']} of {uzbek['words']} Uzbek words taken for Russian, "
              f"in {len(uzbek['ids'])} of {uzbek['rows']} sentences with one Russian word")
    print(f"found whole: {russian['rows'] - len(russian['missed'])} of {russian['rows']} Russian sentences")
    for id_ in one["uz"]["ids"] + one["uz-later"]["ids"] + russian["missed"]:
        print(f"  {'MISSED' if id_ in russian['missed'] else 'FALSE '} {id_}: {texts[id_]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

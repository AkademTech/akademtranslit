#!/usr/bin/env python3
"""How many word forms of evaluation/lexuz-2026-12 lead to another word of it.

    .venv/bin/python tools/evaluate_forms.py                  # the counts
    .venv/bin/python tools/evaluate_forms.py --derived        # with derived=True
    .venv/bin/python tools/evaluate_forms.py --sample 300     # and links to read

The list for ``stems`` is the set itself: its words as they are and, for its
verbs, the ``-moq`` word. The set has few of those written out, so a verb is a
stem that is found with four endings that only a verb takes (``-di``,
``-gan``, ``-ish``, ``-adi`` ...). The set has no lemmas, so whether a link is
right is for a reader: ``--sample N`` prints N of them at random, the same
ones for the same ``--seed``. The set is read, nothing is written.
"""

from __future__ import annotations

import argparse
import gzip
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "evaluation" / "lexuz-2026-12" / "lexuz-core-2026-12-06.tsv.gz"

sys.path.insert(0, str(REPO / "src"))

from akademtranslit import stems  # noqa: E402

#: The endings of a verb: after a consonant, after a vowel, after either.
AFTER_CONSONANT = ("ib", "adi", "ish", "adigan")
AFTER_VOWEL = ("b", "ydi", "sh", "ydigan")
AFTER_ANY = ("di", "gan", "kan", "qan", "sin", "moqda", "sa", "masdan")
VERB_ENDINGS = 4


def counts() -> dict:
    """The words of the set, in ``latin_1995``, with their occurrences."""
    out: dict = {}
    for line in gzip.decompress(DATA.read_bytes()).decode("utf-8").split("\n"):
        cells = line.split("\t")
        if len(cells) > 3 and cells[2] == "word":
            out[cells[1]] = out.get(cells[1], 0) + int(cells[3])
    return out


def verbs(words) -> set:
    """The ``-moq`` words of the verbs whose forms ``words`` has."""
    found: dict = {}
    for word in words:
        for ending in AFTER_CONSONANT + AFTER_VOWEL + AFTER_ANY:
            stem = word[: -len(ending)]
            if not word.endswith(ending) or len(stem) < 2:
                continue
            vowel = stem[-1] in "aeiou"
            if ending in (AFTER_CONSONANT if vowel else AFTER_VOWEL):
                continue
            found.setdefault(stem, set()).add(ending)
    stems_ = {stem for stem, endings in found.items() if len(endings) >= VERB_ENDINGS}
    # Not the negation of one: turma- is turmoq.
    return {stem + "moq" for stem in stems_ if not (stem.endswith("ma") and stem[:-2] in stems_)}


def links(words: dict, listed: set, derived: bool) -> dict:
    """``{form: [stems]}`` for the words that lead to another word."""
    out = {}
    for word in words:
        found = [stem for stem in stems(word, listed, derived=derived) if stem != word]
        if found:
            out[word] = found
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--derived", action="store_true", help="read the suffixes that make a new word, too")
    parser.add_argument("--sample", type=int, default=0, metavar="N", help="print N links at random")
    parser.add_argument("--seed", type=int, default=20261224)
    args = parser.parse_args(argv)
    words = counts()
    listed = set(words) | verbs(words)
    start = time.perf_counter()
    found = links(words, listed, args.derived)
    took = time.perf_counter() - start
    occurrences = sum(words[word] for word in found)
    pairs = [(word, stem) for word in sorted(found) for stem in found[word]]
    print(f"{len(words):,} words, {len(listed) - len(words):,} verbs added to the list")
    print(f"lead to another word: {len(found):,} ({100 * len(found) / len(words):.1f} %), "
          f"{100 * occurrences / sum(words.values()):.1f} % of the occurrences; {len(pairs):,} links")
    print(f"{took:.1f} s, {100_000 * took / len(words):.1f} s for 100,000 words")
    for word, stem in random.Random(args.seed).sample(pairs, args.sample):
        print(f"{word}\t{stem}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

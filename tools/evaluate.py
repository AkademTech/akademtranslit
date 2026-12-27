#!/usr/bin/env python3
"""How well the library converts the lex.uz word pairs, in both directions.

    python tools/evaluate.py                    # the 0.3.2 columns of the data, and src/
    python tools/evaluate.py --baseline PATH    # the release in PATH, a wheel or a src/ directory, and src/

The data is ``evaluation/lexuz-2026-12/`` (see the README there): 105,832
Cyrillic and 1995 Latin word forms that lex.uz pairs. A form counts as right
when converting one side gives exactly the other: Cyrillic -> ``latin_1995``
and ``latin_1995`` -> Cyrillic, each word form once ("forms") and weighted by
how often it occurs ("occurrences"). Prints three Markdown tables:

1. The whole data: the baseline, ``src/`` without the table
   (``lexicon=False``) and ``src/``. The table was made from this data.
2. The held-out stems: the stems that :func:`build_lexicon.holdout` sets
   aside (20 % of them, by the SHA-256 of the stem, with all their forms),
   with a table built by ``tools/build_lexicon.py`` without them -- the
   accuracy on words the table has not seen -- and the forms that the rules
   alone write right and that table writes wrong. Both tables have the
   medical stems (``evaluation/medical-2026-12/``, 0.4.1), the review
   (``evaluation/lexicon-review-2026-12/``, 0.5.0) and the loanwords
   (``evaluation/loanwords-2026-12/``, 0.14.0; the misspelt ones of
   ``evaluation/misspellings-2026-12/``, 0.15.0, and the terms and their
   families of ``evaluation/terms-2026-12/``, 0.17.0), which are not held out,
   and the prefixes of compound words, as the library's table has them, and
   since 0.15.0 its names (``evaluation/places-2026-12/`` and
   ``evaluation/names-2026-12/``). The loanwords were chosen by looking at
   the errors on all of this data, so since 0.14.0 this table says less about
   words the table has not seen.
3. Latin -> Cyrillic by the kind of difference that the baseline makes
   (the data's ``diff`` column, made with 0.3.2): how many of those forms
   ``src/`` writes right.

After the first table it prints the occurrences that ``latin_1995`` ->
Cyrillic has wrong, of all rows and of the words without the abbreviations
(0.14.0), and how few a table could have wrong at best: a Latin form that
lex.uz writes in two ways in Cyrillic can be right for one of them only. Then
the abbreviations again, in capitals (0.16.0): the data is in lowercase, where
the library reads no abbreviation.

Without ``--baseline`` the baseline is what the data records of 0.3.2: its
``lib_same`` and ``to_cyrl_ok`` columns. ``lib_same`` compares with the marks
made canonical, so two forms (жоъме, ноъмалум) count as right there that
0.3.2 converts to joʼme, noʼmalum.

Not part of the installed package. The library is imported from ``src/``.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _generator():
    spec = importlib.util.spec_from_file_location("build_lexicon", REPO / "tools" / "build_lexicon.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bl = _generator()


def outputs(library) -> dict:
    """Both conversions of every row of the data, by ``library``."""
    pairs = bl.read_pairs()
    return {
        "version": library.__version__,
        "to_latin": [library.convert(p.cyrl, source="cyrillic", target="latin_1995") for p in pairs],
        "to_cyrillic": [library.convert(p.latn, source="latin_1995", target="cyrillic") for p in pairs],
        "capitals": capitals(library, pairs),
    }


def capitals(library, pairs) -> list:
    """The abbreviations of ``pairs`` in capitals, as a text has them (the data
    is in lowercase): [forms, occurrences] and [forms wrong, occurrences wrong]
    in each direction, the letters compared and not their case (0.16.0)."""
    chosen = [p for p in pairs if p.kind == "abbr"]
    out = [[len(chosen), sum(p.count for p in chosen)]]
    for source, target, side, other in (("cyrillic", "latin_1995", "cyrl", "latn"), ("latin_1995", "cyrillic", "latn", "cyrl")):
        missed = [p.count for p in chosen
                  if library.convert(getattr(p, side).upper(), source=source, target=target).upper() != getattr(p, other).upper()]
        out.append([len(missed), sum(missed)])
    return out


def show_capitals(rows: list) -> None:
    """A line for each of ``rows``, (label, :func:`capitals`) pairs."""
    print("\nThe abbreviations of the data in capitals, wrong:")
    for label, ((forms, occurrences), latin, cyrillic) in rows:
        print(f"- {label}, of {forms:,} forms and {occurrences:,} occurrences: Cyrillic -> latin_1995 "
              f"{latin[0]:,} forms, {latin[1]:,} occurrences; latin_1995 -> Cyrillic "
              f"{cyrillic[0]:,} forms, {cyrillic[1]:,} occurrences")


def baseline_outputs(path: str) -> dict:
    """:func:`outputs` of the release at ``path``, in a process of its own."""
    done = subprocess.run([sys.executable, "-B", __file__, "--outputs", path], capture_output=True, check=True)
    return json.loads(done.stdout.decode("utf-8"))


def score(pairs: list, right) -> tuple:
    """(forms right, forms, occurrences right, occurrences) of ``pairs``;
    ``right(i, pair)`` says whether the i-th pair is right."""
    forms = occurrences = forms_right = occurrences_right = 0
    for i, pair in pairs:
        forms += 1
        occurrences += pair.count
        if right(i, pair):
            forms_right += 1
            occurrences_right += pair.count
    return forms_right, forms, occurrences_right, occurrences


def cells(result: tuple) -> str:
    forms_right, forms, occurrences_right, occurrences = result
    if not forms:
        return "— | —"
    return (f"{forms_right:,} / {forms:,} ({forms_right / forms:.2%}) | "
            f"{occurrences_right / occurrences:.3%}")


def table(title: str, rows: list) -> None:
    print(f"\n**{title}**\n")
    print("| | Cyrillic -> latin_1995, forms | occurrences | latin_1995 -> Cyrillic, forms | occurrences |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for label, to_latin, to_cyrillic in rows:
        print(f"| {label} | {cells(to_latin)} | {cells(to_cyrillic)} |")


def wrong(indexed: list, rows: list) -> None:
    """The occurrences wrong in latin_1995 -> Cyrillic for each of ``rows``,
    (label, right) pairs, and at best: of all the pairs, and of the words."""
    print("\nOccurrences wrong, latin_1995 -> Cyrillic:")
    for title, chosen in (("all", indexed), ("words, without the abbreviations",
                                             [(i, p) for i, p in indexed if p.kind == "word"])):
        whole = sum(p.count for _, p in chosen)
        best = Counter()
        for _, p in chosen:
            best[p.latn] = max(best[p.latn], p.count)
        counts = [(label, whole - score(chosen, right)[2]) for label, right in rows]
        counts.append(("at best", whole - sum(best.values())))
        print(f"- {title}, of {whole:,}: "
              + "; ".join(f"{label} {n:,} ({1 - n / whole:.3%} right)" for label, n in counts))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--baseline", metavar="PATH", help="a release to compare with: a wheel or a src/ directory")
    parser.add_argument("--outputs", metavar="PATH", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.outputs:
        sys.path.insert(0, args.outputs)
        import akademtranslit

        sys.stdout.write(json.dumps(outputs(akademtranslit), ensure_ascii=False))
        return 0

    bl.load_library()
    lib = bl.lib
    pairs = bl.prepare(bl.read_pairs())
    indexed = list(enumerate(pairs))
    if args.baseline:
        base = baseline_outputs(args.baseline)
        base_label = f"{base['version']} ({Path(args.baseline).name})"

        def base_latin(i, p):
            return base["to_latin"][i] == p.latn

        def base_cyrillic(i, p):
            return base["to_cyrillic"][i] == p.cyrl
    else:
        base_label = "0.3.2 (the data's columns)"

        def base_latin(i, p):
            return p.row.get("lib_same") == "yes"

        def base_cyrillic(i, p):
            return p.row.get("to_cyrl_ok") == "yes"

    def now_latin(i, p):
        return p.consistent

    def rules_cyrillic(i, p):
        return p.rules_ok

    def with_table(lexicon):
        cache = {}

        def right(i, p):
            if i not in cache:
                cache[i] = lib.convert(p.latn, source="latin_1995", target="cyrillic", lexicon=lexicon) == p.cyrl
            return cache[i]

        return right

    medical = bl.read_medical()
    review = bl.read_review()
    loanwords = bl.read_loanwords() + bl.read_loanwords(bl.MISSPELLINGS) + bl.read_loanwords(bl.TERMS)
    # The families of terms, which are not held out either (0.17.0).
    families = bl.families_of(bl.read_families())
    prefixes = bl.read_prefixes()
    shipped = bl.build(pairs, medical=medical, review=review, loanwords=loanwords)
    # The names of places and people too, as the library has them (0.15.0).
    names = bl.read_names(table=bl.table_of(shipped["reviewed"], prefixes)) + list(lib.tables.KNOWN_NAMES)
    shipped_table = bl.table_of(shipped["entries"], prefixes, names, families)
    shipped_right = with_table(shipped_table)
    version = lib.__version__
    print(f"akademtranslit {version} (src/) on {bl.DATA.name}: {len(pairs):,} forms, "
          f"{sum(p.count for p in pairs):,} occurrences; the table: {len(shipped['entries']):,} stems")
    table("The whole data (the table was made from it)", [
        (base_label, score(indexed, base_latin), score(indexed, base_cyrillic)),
        (f"{version}, lexicon=False", score(indexed, now_latin), score(indexed, rules_cyrillic)),
        (f"{version}", score(indexed, now_latin), score(indexed, shipped_right)),
    ])
    wrong(indexed, [(base_label, base_cyrillic), (f"{version}, lexicon=False", rules_cyrillic), (version, shipped_right)])
    show_capitals(([(base_label, base["capitals"])] if args.baseline else []) + [(version, capitals(lib, pairs))])

    held = [(i, p) for i, p in indexed if bl.holdout(p.stem)]
    train = bl.build(pairs, keep=lambda p: not bl.holdout(p.stem), medical=medical, review=review, loanwords=loanwords)
    train_right = with_table(bl.table_of(train["entries"], prefixes, names, families))
    stems = {p.stem for p in pairs}
    held_stems = {p.stem for _, p in held}
    table(f"The held-out stems: {len(held_stems):,} of {len(stems):,}, "
          f"with a table of {len(train['entries']):,} stems made without them", [
        (base_label, score(held, base_latin), score(held, base_cyrillic)),
        (f"{version}, lexicon=False", score(held, now_latin), score(held, rules_cyrillic)),
        (f"{version}, the table made without them", score(held, now_latin), score(held, train_right)),
        (f"{version}, the table made with them", score(held, now_latin), score(held, shipped_right)),
    ])
    for label, right in (("the table made without them", train_right), ("the table made with them", shipped_right)):
        worse = [p for i, p in held if p.rules_ok and not right(i, p)]
        print(f"\nHeld out, right by the rules and wrong with {label}: {len(worse)} forms, "
              f"{sum(p.count for p in worse):,} occurrences"
              + (": " + ", ".join(f"{p.latn} -> {p.cyrl}" for p in worse[:12]) if worse else ""))

    kinds = Counter()
    fixed = Counter()
    for i, p in indexed:
        if p.row.get("to_cyrl_ok") != "no":
            continue
        for kind in set(p.row.get("diff", "").split()):
            kinds[kind] += p.count
            fixed[kind, "forms"] += 1
            if shipped_right(i, p):
                fixed[kind, "right"] += 1
                fixed[kind, "right occurrences"] += p.count
    print("\n**Latin -> Cyrillic by the difference 0.3.2 makes** (the data's `diff`, 0.3.2 -> lex.uz)\n")
    print(f"| difference | forms 0.3.2 has wrong | right in {version} | occurrences right |")
    print("| --- | ---: | ---: | ---: |")
    for kind, occurrences in kinds.most_common(14):
        n, right = fixed[kind, "forms"], fixed[kind, "right"]
        print(f"| `{kind}` | {n:,} | {right:,} ({right / n:.0%}) | "
              f"{fixed[kind, 'right occurrences'] / occurrences:.1%} of {occurrences:,} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())

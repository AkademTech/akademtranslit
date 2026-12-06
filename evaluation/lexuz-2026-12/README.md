# lex.uz word pairs, December 2026

`lexuz-core-2026-12-06.tsv.gz` holds 105,832 Uzbek word forms as lex.uz writes
them in Cyrillic and in the 1995 Latin alphabet, with how often each occurs.
`tools/build_lexicon.py` makes the Latin → Cyrillic exceptions table from it,
and `tools/evaluate.py` measures the library on it; the README of the
repository has the results.

## Source

[lex.uz](https://lex.uz), the National Database of Legislation of the Republic
of Uzbekistan, publishes many documents in both Cyrillic and Latin. AkademTech's
dictionary tool, Lug'at (0.1.0.dev7, `words export`, layer `core`), paired the
two versions of each document word by word and kept the clean core:

- words and numbers only: no sentences or other running text;
- no proper nouns, no forms found in one document only, no forms that mix
  scripts, and no Russian forms that Lug'at recognises (a few remain, such as
  агентства);
- one row per Cyrillic and Latin form pair, counted over all documents.

The file is gzip with `mtime` 0, so making it again gives the same bytes:

```
1af1a9deba6907a4fd2a95209f3dd1a9921f3b68c9b22d319c9e7c344760201d  lexuz-core-2026-12-06.tsv.gz
```

## Format

UTF-8 TSV: three comment lines starting with `#`, a header, then one row per pair.

| Column | Content |
| --- | --- |
| `cyrl`, `latn` | the pair, in lowercase; the marks are `ʻ` (U+02BB) and `ʼ` (U+02BC) |
| `kind` | `word`, or `abbr` for an abbreviation |
| `count`, `docs` | occurrences, and the number of documents they are in |
| `lib_same` | whether akademtranslit 0.3.2 converts `cyrl` to `latn` (marks made canonical) |
| `to_cyrl_ok` | whether akademtranslit 0.3.2 converts `latn` to `cyrl` |
| `to_cyrl`, `diff` | the Cyrillic 0.3.2 gives when it is not `cyrl`, and the letters that differ (`0.3.2>lex.uz`) |

The last four columns record 0.3.2. `tools/build_lexicon.py` does not read them:
it converts each pair again with the library in `src/`.

A Latin form can have more than one row: 468 do, such as `neft` (нефть 3,014,
нефт 476). And lex.uz's Latin is not always the library's: `budjet` for бюджет,
where the library writes `byudjet`, as the official spelling dictionary does.

## License

The same as the repository: MIT. The forms are words of the laws and other
legal acts that lex.uz publishes; no text of them is included.

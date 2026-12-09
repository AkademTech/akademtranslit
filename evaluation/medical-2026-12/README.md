# Medical stems, December 2026

`stems.tsv` lists 80 medical stems in the 1995 Latin alphabet with their
Cyrillic: the second source of the Latin → Cyrillic table, after lex.uz
(`evaluation/lexuz-2026-12/`). `tools/build_lexicon.py` reads it;
`tests/test_medical_stems.py` checks that the library writes each stem as the
list does.

## Source

AkademTech medical terms list, December 2026. The Cyrillic follows the
spelling of the loanword in Russian.

## Format

UTF-8 TSV: three comment lines starting with `#`, a header, then one row per
stem.

| Column | Content |
| --- | --- |
| `latn` | the stem in the 1995 Latin alphabet, in lowercase; the mark is `ʻ` (U+02BB) |
| `cyrl` | its Cyrillic, in lowercase |
| `status` | `confirmed`: reviewed by AkademTech in October 2026; `listed`: from the list, checked by the build only |

## How the table uses it

A row makes an entry of the table when

1. its Latin is the 1995 spelling of its Cyrillic: the library converts the
   Cyrillic to that Latin (with nothing protected). Three rows are not, and
   make no entry: `patsient` (the 1995 spelling is `patsiyent`),
   `nitrogliserin` (`nitroglitserin`, also a row) and `braxiosefal`
   (`braxiotsefal`);
2. the rules and the lex.uz table write it otherwise. Most rows they write
   right already, and those need no entry;
3. it changes no word of lex.uz that the rules write right, as an entry made
   from lex.uz must not. One that does is tried again taking suffixes only,
   and left out if it still does.

Where lex.uz has an entry for the same stem with other Cyrillic, lex.uz's
stays. The entry has the row's Cyrillic alone and before a suffix.
`python tools/build_lexicon.py --report` lists what each row became.

## License

The same as the repository: MIT.

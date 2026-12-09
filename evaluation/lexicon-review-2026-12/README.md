# A review of the table, December 2026

`review.tsv` is the third source of the Latin → Cyrillic table, after lex.uz
(`evaluation/lexuz-2026-12/`) and the medical stems
(`evaluation/medical-2026-12/`). `tools/build_lexicon.py` reads it last, as its
step 8, and applies it over the table that the other two made.

## Source

AkademTranslit review of the table, December 2026. The rows were found by
converting the headwords of a spelling dictionary and the lex.uz word pairs
with 0.4.1 and reading the differences.

## Format

UTF-8 TSV: comment lines starting with `#`, a header, then one row per stem.

| Column | Content |
| --- | --- |
| `latn` | the stem in the 1995 Latin alphabet, in lowercase |
| `action` | `drop`, `suffixes` or `add` |
| `cyrl` | for `add`, its Cyrillic, in lowercase; empty otherwise |
| `note` | why the row is there |

## How the table uses it

- **`drop`** (6 rows): the stem is not in the table, whatever the other
  sources give. `tasir` (таьсир) came from misspelt lex.uz pairs and wrote
  `tasir-tusur` as таьсир-тусур; `mamuriy`, `taminot`, `tamirlash`, `qatiy`
  and `suniy` came from lex.uz pairs written without the tutuq, whose
  Cyrillic has `ь` (маьмурий): the words are `maʼmuriy`, `taʼminot`,
  `taʼmirlash`, `qatʼiy`, `sunʼiy`.
- **`suffixes`** (2 rows): the stem is found only alone or before a suffix
  (`+` in the table): `senti` (центи) began `sentimental`, `pult` (пульт)
  began `pultopar`.
- **`add`** (33 rows): the stem goes into the table with this Cyrillic, when
  1. its Latin is the 1995 spelling of its Cyrillic: the library converts the
     Cyrillic to that Latin (with nothing protected);
  2. the rules and the table of the first seven steps write it otherwise;
  3. it changes no word of lex.uz that the rules write right, as an entry
     made from lex.uz must not. One that does is tried again taking suffixes
     only, and left out if it still does.

  Where lex.uz or the medical stems have an entry for the same stem with
  other Cyrillic, the review's takes its place. 29 of the rows are loanwords
  written in Cyrillic as the loanword is spelt in Russian: a consonant and
  `ye` in Latin is `ье` in Cyrillic (`atelye` → ателье, `premyer` →
  премьер). The Uzbek compounds with `ye` (`oqyelka`, `gulyetim`) keep `е`
  and are not in the list. Four rows (`sinklin`, `sinkret`, `sinkop`,
  `konkistador`) are written as the rules write them: they keep a shorter
  stem of the table (`sink` → цинк, `konki` → коньки) out of a longer word
  (`sinklinal`, `sinkretik`, `konkistadorlar`).

`python tools/build_lexicon.py --report` lists what each row became.

## License

The same as the repository: MIT.

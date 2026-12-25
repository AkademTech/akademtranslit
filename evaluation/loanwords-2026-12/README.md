# Loanwords, December 2026

`stems.tsv` lists 737 stems of loanwords in the 1995 Latin alphabet with their
Cyrillic. It is the fourth source of the Latin → Cyrillic table, after lex.uz
(`evaluation/lexuz-2026-12/`), the medical stems (`evaluation/medical-2026-12/`)
and the review (`evaluation/lexicon-review-2026-12/`), and it comes over all of
them: `tools/build_lexicon.py` reads it last, as its step 10.

## Source

AkademTranslit's choice, December 2026, in two parts:

- **239 stems from the errors of 0.13.0 on the lex.uz pairs**, each with how
  often lex.uz writes its words so (`same`) and otherwise (`other`). The other
  steps keep these words out: the Latin is not the 1995 spelling of the
  Cyrillic (`budjet` for бюджет, `kostum` for костюм), or lex.uz writes the
  final `ь` in less than 90 % of the cases (`neft`, `model`, `dvigatel`).
- **498 common loanwords that lex.uz rarely has** (`abzas` абзац, `sitata`
  цитата, `gersog` герцог, `korol` король), whose Cyrillic has a `ц`, `ь`, `ъ`
  or `э` that the Latin does not show. They have no counts.

The two parts follow each other in the file in this order.

## Format

UTF-8 TSV: comment lines starting with `#`, a header, then one row per stem.
Empty columns at the end of a row are left out.

| Column | Content |
| --- | --- |
| `stem` | the stem in the 1995 Latin alphabet, in lowercase; a `+` after it: the stem takes suffixes only |
| `cyrl` | its Cyrillic alone |
| `cyrl_suffix` | its Cyrillic before a suffix, where it is another |
| `same`, `other` | occurrences in `evaluation/lexuz-2026-12/` of the words of the stem, written so and otherwise |

**The final `ь`.** It is written in the word alone and goes before a suffix, as
lex.uz writes it: `model` → модель, `modelning` → моделнинг, `modellar` →
моделлар. A `ь` inside the stem always stays: `albomlar` → альбомлар.

## How the table uses it

Each row is an entry as it is given, in the place of any other for the same
stem. Three things to know:

- `polimeriya` and `mezomeriya` are written so by the rules already. They are
  here because `meriya` → мэрия would change them after `poli` and `mezo`, two
  of the first parts of compound words.
- `konslager` and `kronsirkul` were in the table without the final `ь` of
  концлагерь and кронциркуль, because lex.uz has them before suffixes only.
- The five rows with a hyphen (`lord-kansler`) make no entry: the library reads
  each part of such a word on its own, and `kansler`, `adyutant` and
  `feldmarshal` are rows too. `krep-diagonal` stays креп-диагонал, since lex.uz
  writes диагонал.

## What is not here, and why

| Stem | Why |
| --- | --- |
| `sent` цент | `Sent-` begins names: Сент-Люсия, Сент-Винсент, Сент-Луис |
| `alt` альт | `ALT` is mostly the abbreviation АЛТ (22 times on lex.uz, альт 9) |
| `bill` билль | `Bill` is a first name, Билл |
| `jek` жэк | `Jek` is a first name, Жек |
| `kokil` кокиль | `Kokil` is a first name, Кокил |
| `sanga` цанга | with the suffix `-li` it would change the name `Sangali`, Сангали |
| `mialgiya` миальгия | lex.uz writes полимиалгия, 12 times, and never with `ь` |

These words are written by the rules, as before.

## License

The same as the repository: MIT. The Cyrillic follows the spelling of the
loanword, with the counts of the words of the laws that lex.uz publishes; no
text of them is included.

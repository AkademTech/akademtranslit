# Misspelt loanwords, December 2026

`stems.tsv` lists 63 stems in the 1995 Latin alphabet with their Cyrillic. Of
them, 41 are loanwords as they are often misspelt, where the letters still say
which word is meant: `klient` for `kliyent` (клиент), `obekt` for `obyekt`
(объект), `resept` for `retsept` (рецепт), and since 0.16.0 `reestr` for
`reyestr` (реестр). In 19 more, of 0.16.0, the word is right and its `ts` is `т` +
`с`, not `ц`: `sportsmen` (спортсмен). It is the fifth source of the
Latin → Cyrillic table: `tools/build_lexicon.py` reads it in its step 10, after
`evaluation/loanwords-2026-12/`.

The rules read such a word by its letters, and an `e` after a vowel is `э` for
them: `klient` gave клиэнт, `dieta` диэта. That is right in other words
(`dielektrik` диэлектрик, `poliefir` полиэфир, `duet` дуэт), so there is no rule
here, only the words.

## Source

AkademTranslit's choice, December 2026, from general knowledge: mistakes that
are frequent in Latin text. No word list was copied.

## Format

UTF-8 TSV: a comment line starting with `#`, a header, then one row per stem, in
the order of the letters. The columns are those of
`evaluation/loanwords-2026-12/stems.tsv`:

| Column | Content |
| --- | --- |
| `stem` | the stem in lowercase; a `+` after it: the stem takes suffixes only |
| `cyrl` | the Cyrillic of the word that is meant |
| `cyrl_suffix` | its Cyrillic before a suffix, where it is another (here in no row) |

## How the table uses it

Only from Latin to Cyrillic: `obekt` → объект, `obektlar` → объектлар. From the
1995 to the 2026 Latin alphabet the word stays as it is written, `obekt`: the
library converts letters and does not correct spelling there. For corrections
there is `suggest_spelling`.

- `dieta` takes suffixes only: `dietantioat` and `dietanolamin` begin with it.
- `sezd` takes suffixes only, and `sezdi` is not misspelt: it is the past tense of
  `sezmoq` (to feel), as are `sezdim` and `sezdirmoq`. The row keeps them сезди.
  So съезди cannot be written from `sezdi`.
- `paparatsi` and `pitseriya` are not misspelt either. Since 0.15.0 the library
  writes a double `ц` as one (пицца → `pitsa`), and these two rows bring папарацци
  and пиццерия back. `pitsa` is in the loanwords, `Nitsa` in the names.
- 19 words of 0.16.0 are not misspelt: a `t` and an `s` of two parts meet in them,
  and the rules would read `ts` as `ц` (спорцмен for спортсмен). Two are Uzbek,
  `otsoqol` and `oʻtsochar`. The others are loanwords: `autsayder`, `bestseller`,
  `butsi`, `detsad`, `detskiy`, `internetsayt`, `jitsu`, `kibersportsmen`, `otsos`,
  `otstavka`, `postskriptum`, `postsovet`, `postsovetsk`, `sovetsk`, `sportsmen`,
  `studentskiy` and `yaxtsmen`. `butsi` takes suffixes only. There is no rule for
  `-tsk-`: `Donetsk` is Донецк, and `Trotskiy` Троцкий. `soatsoz` and `yotsiramoq`
  need no row: the rules read `-soz` and `-sira-` after a `t`.

## License

The same as the repository: MIT.

# Misspelt loanwords, December 2026

`stems.tsv` lists 190 stems in the 1995 Latin alphabet with their Cyrillic. Of
them, 168 are loanwords as they are often misspelt, where the letters still say
which word is meant: `klient` for `kliyent` (клиент), `obekt` for `obyekt`
(объект), `resept` for `retsept` (рецепт), since 0.16.0 `reestr` for
`reyestr` (реестр), since 0.17.1 75 with `s` for `z`, `deposit` for `depozit`
(депозит), and `motosikl` for `mototsikl` (мотоцикл), and since 0.18.0 51 terms in
`-oz` and `-oza`, `stenos` for `stenoz` (стеноз) and `glukosa` for `glyukoza`
(глюкоза). In 19 more, of 0.16.0, the word is right and its `ts` is `т` +
`с`, not `ц`: `sportsmen` (спортсмен). It is the fifth source of the
Latin → Cyrillic table: `tools/build_lexicon.py` reads it in its step 10, after
`evaluation/loanwords-2026-12/`.

`sz.tsv` is for the tests: 155 words, those with `s` for `z` and words that look
like them. `oz.tsv` (0.18.0) is the same for the terms in `-oz` and `-oza`, 97 words.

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

`sz.tsv` has `latn`, `cyrl` and `kind`: `misspelt` (`s` for `z`), `cell` (the name of
a cell, `leykosit` лейкоцит), `as-before` (a word with an `s` of its own, `vosita`
восита, `opposit` оппосит) or `other`. `oz.tsv` has the same columns.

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
- There is no rule for `s` and `z` either: `resurs`, `visol`, `tasir`, `hosil`, `vosita`,
  `nosir` and `musika` have an `s` of their own. With the 75 stems of 0.17.1 no word of
  `evaluation/lexuz-2026-12/`, and no name or place of `evaluation/`, is written
  otherwise than before. `analis`, `diagnos`,
  `gipnos`, `narkos`, `nevros`, `plasma`, `prognos`, `protes`, `sintes` and `visa` take
  suffixes only: `protest`, `plasmassa` and `diagnostika` begin with three of them.
- Nor is there a rule for `-os` and `-osa` (0.18.0): `asos`, `ixlos`, `kosmos`, `kosa` and
  `ribosoma` have an `s` of their own. The diseases in `-os` take suffixes only, since
  other terms begin with them: `trombosit` (тромбоцит), `psixosomatik`, `artroskopiya`,
  `nefrostoma`; and so do `basa`, `dosa` and `fasa`, for `fasad`. The sugars in `-osa`
  take anything: `glukosamin` is глюкозамин. `selluloza`, `tuberkuloz` and `tuberkulyos`
  have rows too, so that these spellings are written as the others: целлюлоза, туберкулёз.
  None of the 217,855 words of `evaluation/` is written otherwise than before.
- `visit` is визит, but the Cyrillic word висит is a word too, and
  `cyrillic_spelling` says nothing of it.

## License

The same as the repository: MIT.

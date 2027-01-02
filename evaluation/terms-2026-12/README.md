# Scientific terms, December 2026

What the Latin → Cyrillic table knows about scientific and medical terms since
0.17.0. Four files:

- `families.tsv`, 201 roots (`sito-` цито-, `-feksiya` -фекция, `miel-` миел-;
  `altmetr-` альтметр- since 0.19.0), which the library finds **inside a word too**;
- `stems.tsv`, 16 terms that no root writes (`niatsin` ниацин; `meyoz` мейоз and
  `sokol` цоколь since 0.17.1);
- `terms.tsv`, 462 terms with their Cyrillic, to measure the two with;
- `borders.tsv`, 154 words and terms where a word and its suffix meet as the
  letters of a root do (`sirkadan` сиркадан, `gentamisini` гентамицини), for the
  tests.

The 1995 Latin alphabet writes `ц` as `s` at the beginning of a word and after a
consonant, and does not write `ь` at all. The rules cannot tell `sitokin`
(цитокин) from `sitora` (ситора), so 0.16.0 needed a stem for every term, and
wrote ситокин, интрасеребрал and реинфексия for the ones it did not have.
Scientific terms are made of a small number of roots, so a root says it for
terms that are in no list.

## Source

AkademTranslit's choice, December 2026, from general knowledge: the roots of
Greek and Latin that these terms are made of. No word list was copied. Each root
was tried on the pairs of `evaluation/lexuz-2026-12/` and on the names and places
of `evaluation/names-2026-12/` and `evaluation/places-2026-12/`, and got its
conditions there.

## Format

UTF-8 TSV: a comment line starting with `#`, a header, then one row each.

`families.tsv`, in the order in which the roots are tried:

| Column | Content |
| --- | --- |
| `letter` | what the root is about: `ц`; `кц` and `пц` (`-ksiya`, `-psiya`); `е` (not `э`); `э`; `ь` |
| `before` | what must stand before the root, or must not; may be empty |
| `root` | the root in the 1995 Latin alphabet |
| `after` | what must stand after the root, or must not; may be empty |
| `cyrillic` | the root in Cyrillic |
| `example`, `example_cyrl` | a term with the root, and its Cyrillic |

`before`, `root` and `after` are three parts of one regular expression, as Python
and JavaScript both read it. `before` and `after` are lookarounds, and there are
no capturing groups. `~` in `after` is the suffixes of
`akademtranslit.rules.STEM_ENDINGS`, or nothing, up to the end of the word:
`-sid~` is цид in `bakteritsid` and `bakteritsidlar`. Since 0.17.1 a particle,
the forms of a verb in `-la-`, and `-m` and `-ng` after a vowel are suffixes too:
`bakteritsidku`, `bakteritsidlab`.

`stems.tsv` has the columns of `evaluation/loanwords-2026-12/stems.tsv`: `stem`,
`cyrl`, and `cyrl_suffix` where it is another before a suffix. `terms.tsv` has
`latn` and `cyrl`; `borders.tsv` these and `kind`: `word`, which no root may
touch, or `term`, which a root writes.

Three rows of `stems.tsv` take the place of a loanword that has a `ь` too many:
артралгия, цервикалгия and торакалгия were артральгия, цервикальгия and
торакальгия.

## How the table uses it

`tools/build_lexicon.py` reads `stems.tsv` in its step 10, last, and
`families.tsv` in its step 11. It writes no table in which a row's example comes
out otherwise.

- **A stem of the table comes first.** The roots are looked for in what a stem
  or a compound leaves, or in the whole word if there is none. `sirka`, `servis`
  and `seriya` are written as before.
- **The first root wins**, from left to right; of two that begin at one place,
  the one that comes first in the file.
- **Both spellings of a term are read**: `mikrosirkulyatsiya` and
  `mikrotsirkulyatsiya` are микроциркуляция, `pielonefrit` and `piyelonefrit`
  пиелонефрит.
- **Only from Latin to Cyrillic.** The Latin of a Cyrillic word is as before.

## Where a word and its suffix meet

A word and its suffix can have the letters of a root between them: `sirka` + `dan`
has `sirkad-` (`sirkadian` циркадиан), `jami` + `si` + `ni` has `-misin`
(`gentamisin` гентамицин), `tirkal` + `sin` + `mi` has `kalsi-` (`kalsitonin`
кальцитонин). A root must not be found there, and must not come or go because of a
suffix. Each root was cut in two at every letter, and each cut was tried with the
suffixes that `akademtranslit.forms` knows, of a noun and of a verb. Where the two
sides can be a word and a suffix, the condition is on what tells them apart, and
not on the words that were found:

- what follows, if that is enough: `kals-` is кальц- before `itonin`, `inoz`, `ium`,
  and not before `in` + `mi`;
- what stands before, if the rest is the same: `-misini` is -мицини after `genta-`,
  `strepto-`, `eritro-` and the fronts of other antibiotics, and nowhere else.

A new antibiotic whose front is not in the list is written with `ц` in every form
but the ones with `i` after it.

`-sit` is -цит in the names of cells, and there only (0.17.1). What tells `leykosit`
(лейкоцит) from `opposit`, `kosit` and `tosit` is the shape of the front: `o`, a letter
before it that is not `b`, `p` or `v`, and two letters more (`mono-sit`, `podo-sit`).
A shorter front, or one with those letters, is in a short list: `oo-`, `ovo-`, `mio-`,
`bio-`, `peri-`, `lipo-`, `adipo-`, `trombo-`, `amebo-`. So the name of a new cell is
written right too, and `deposit` and `vosita` are not cells. What follows may be
anything but `-et`, `-iv`, `-o-` and `-u-` (`mikrosituatsiya` is микроситуация), where only
`-oz` and `-ur-` are of a cell (`leykositoz`, `leykosituriya`). So a suffix changes
nothing: `leykositku`, `leykositlanish`, `leykositmas`.

Of all the words of lex.uz and all the chains of suffixes that were tried, five pairs
are left (12 in 0.17.0). The word before the suffix is hardly a word in any of them:

| Pair | Written | Why it stays |
| --- | --- | --- |
| `ab` or `abs` + `sizini` | абсцизини | `abssizin` is a term (абсцизин) |
| `insi` + `zor` | инцизор | `insizor` is a term (инцизор) |
| `setil` + `i` | сетили | `setil` alone is цетил, a term; `setili` can be `seti` + `li` too |
| `valva` + `lab`, `ladi` | валвалаб | `valva` is вальва, but `valvalamoq` (to burn) another word |

## What is left alone

| Words | Why |
| --- | --- |
| `sitora`, `sitogʻ`, `sirka`, `sirkor`, `serob`, `servis`, `serjant`, `sifat`, `seriya`, `sessiya`, `sensor` | `с`: the root has a condition, or there is none |
| `refleksiya`, `fleksiya`, `apopleksiya`, `gipoksiya`, `ataksiya`, `anafilaksiya` | `-ксия`, not `-кция` |
| `epilepsiya`, `biopsiya`, `sepsis`, `aseptik`, `antiseptik` | `-псия`, `септ-` |
| `opposit`, `apposit`, `reposit`, `kosit`, `tosit`, `rosit`, `bosit` | `-сит`: not a cell |
| `kesiklik`, `toʻsiqlik`, `toksiklik` | `-sik` + `-lik`, not `sikl-` |
| `sirkadan`, `jamisini`, `nemising`, `taglisida`, `tirkalsinmi`, `kesiklida` | a word and its suffix |
| `valvala`, `algol`, `sulton`, `kultepa`, `bepulsa`, `valga` | no `ь` |
| `endo-`, `-ekt-` in general | `э` after a consonant is only in the roots listed: `fonendoskop` is фонендоскоп |

## Measure

| | 0.16.0 | 0.17.0 | 0.17.1 |
| --- | ---: | ---: | ---: |
| `terms.tsv`, 462 terms | 390 | 462 | 462 |

The terms were known while the roots were chosen, so this is a check and not an
estimate for new terms. On 591 other terms, chosen beforehand and not looked at
until the roots were ready, it was 424 before and 544 after (92 %). With the roots
as they are now it is 550, in 0.17.0 and in 0.17.1.

On the lex.uz pairs, 124 word forms are right in 0.17.0 that were not in 0.16.0, and
55 now differ from lex.uz. In all 55 lex.uz writes a term otherwise, most of them
without its `ь`, `ц` or `э`: валгус beside вальгус, гидросефалия, ацеталдегид,
аппендектомия, абцесс. The library writes вальгус, гидроцефалия, ацетальдегид,
аппендэктомия, абсцесс.

## License

The same as the repository: MIT.

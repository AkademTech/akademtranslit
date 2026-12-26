# Scientific terms, December 2026

What the Latin → Cyrillic table knows about scientific and medical terms since
0.17.0. Three files:

- `families.tsv`, 186 roots (`sito-` цито-, `-feksiya` -фекция, `miel-` миел-),
  which the library finds **inside a word too**;
- `stems.tsv`, 10 terms that no root writes (`niatsin` ниацин);
- `terms.tsv`, 462 terms with their Cyrillic, to measure the two with.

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
`akademtranslit.rules.STEM_SUFFIXES`, or nothing, up to the end of the word:
`-sid~` is цид in `bakteritsid` and `bakteritsidlar`.

`stems.tsv` has the columns of `evaluation/loanwords-2026-12/stems.tsv`: `stem`,
`cyrl`, and `cyrl_suffix` where it is another before a suffix. `terms.tsv` has
`latn` and `cyrl`.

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

## What is left alone

| Words | Why |
| --- | --- |
| `sitora`, `sitogʻ`, `sirka`, `sirkor`, `serob`, `servis`, `serjant`, `sifat`, `seriya`, `sessiya`, `sensor` | `с`: the root has a condition, or there is none |
| `refleksiya`, `fleksiya`, `apopleksiya`, `gipoksiya`, `ataksiya`, `anafilaksiya` | `-ксия`, not `-кция` |
| `epilepsiya`, `biopsiya`, `sepsis`, `aseptik`, `antiseptik` | `-псия`, `септ-` |
| `kesiklik`, `toʻsiqlik`, `toksiklik` | `-sik` + `-lik`, not `sikl-` |
| `valvala`, `algol`, `sulton`, `kultepa` | no `ь` |
| `endo-`, `-ekt-` in general | `э` after a consonant is only in the roots listed: `fonendoskop` is фонендоскоп |

## Measure

| | 0.16.0 | 0.17.0 |
| --- | ---: | ---: |
| `terms.tsv`, 462 terms | 390 | 462 |

The terms were known while the roots were chosen, so this is a check and not an
estimate for new terms. On 591 other terms, chosen beforehand and not looked at
until the roots were ready, it was 424 before and 544 after (92 %).

On the lex.uz pairs, 114 word forms are newly right and 51 now differ from
lex.uz. In all 51 lex.uz writes a term without its `ь`, `ц` or `э`: валгус
beside вальгус, гидросефалия, ацеталдегид, аппендектомия. The library writes
вальгус, гидроцефалия, ацетальдегид, аппендэктомия.

## License

The same as the repository: MIT.

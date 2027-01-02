# Find the word a form belongs to

`stems` gives the words of a list that a word may be a form of, and `is_form`
asks it of two words (0.12.0). The library ships no list: give it yours, a
set, a dict or a `WordList`, in lowercase `latin_1995`, a verb as its `-moq`
word. The word itself may be in any of the three orthographies.

```python
>>> from akademtranslit import is_form, stems
>>> words = {"universitet", "vazirlik", "shahar", "oʻqimoq", "saylamoq", "metall", "aql"}
>>> stems("universitetlarimizdan", words), stems("Вазирлигининг", words), stems("şahrida", words)
(['universitet'], ['vazirlik'], ['shahar'])
>>> stems("oʻqiyman", words), stems("saylovchilar", words), stems("metallar", words)
(['oʻqimoq'], ['saylamoq'], ['metall'])
>>> is_form("vazirligining", "vazirlik"), is_form("gulxan", "gul"), is_form("boshqa", "bosh")
(True, False, False)

```

**A verb must be in the list as its `-moq` word.** The stem alone (`bor`,
`yoz`) is read as a noun, and the forms of the verb are not found:

```python
>>> stems("bordik", {"bormoq"}), stems("bordik", {"bor"})
(['bormoq'], [])
>>> is_form("yozmadim", "yozmoq"), is_form("yozmadim", "yoz")
(True, False)

```

If your list has verbs in another shape, add `moq` to their stems first.

- The result is a list, the longest stem first; the word itself, if the list
  has it, comes before them. There can be several: `ishlar` is a form of
  `ish` and of `ishlamoq`, and the letters do not say which is meant.
- By default only the suffixes that change a word are read: the plural, the
  possessives, the cases, the predicate (`talabaman`), the comparative, and
  the forms of a verb, with its voices (`yozilgan`), participles and nouns of
  action (`yozish`, `saylov`, `saylovchi`). `derived=True` also reads those
  that make a new word: `aqlli` and `aqlsiz` are then forms of `aql`,
  `kitobcha` of `kitob`, `onajon` of `ona`. They follow a misspelt word as
  easily (`xamkor`, for `hamkor`, is `xam` + `kor`): use them to link words,
  not to check them.
- Three misspellings are not read with `derived=True` since 0.16.0. `boshlik` and
  `boshligi` are not forms of `bosh` if your list has `boshliq` and does not have
  `boshlik` (with both, as `otaliq` and `otalik`, they are two words and
  `otalikni` is read). `metallli` is not a form of `metall`, `metalli` is: a third
  `l` is not written. `yozmoqli` is not a form of `yozmoq`, since a verb takes no
  `-li`; `tarmoqli` and `ilmoqli` are read, since those are nouns. `is_form` knows
  only the two words that you give it, so it cannot see `boshliq`.
- A second verb written in one word with the first is read since 0.13.0:
  `-ol-` (`topolmadim`, `oʻqiyolmadi`), `-aver-`, `-yver-` (`kelaveradi`,
  `oʻqiyverdi`), `edi` and `ekan` (`topgandi`, `topsaydim`, `borarmidi`,
  `borarkan`), and `topuvdi`, `topmovdi`. Only in the literary spelling:
  `topvordi`, `boʻvotti`, `topalmadim` and `oʻqiolmadi` are forms of nothing.
- `-ng` and `-ngiz` are read after a word in `-ni` since 0.19.0: `qoʻshningiz` is a form
  of `qoʻshni`. The same letters may be `-ning` or `-ing` after a shorter word, and that
  one comes first: with both `qoʻshni` and `qoʻsh` in the list, `qoʻshning` gives
  `qoʻsh`, and `qoʻshningiz` and `qoʻshningni` give `qoʻshni`.
- The plural of address, `-sizlar` and `-ngizlar`, is read since 0.14.0:
  `yozasizlar`, `yozdingizlar`, `yozgansizlar` are forms of `yozmoq`. After a
  noun it is not: `bolasizlar` are most often those without a child.
- The defective verb is read since 0.15.0, as forms of `emoq`: `edi`, `edim`,
  `edingiz`, `ekan`, `ekanman`, `ekanligi`, `emish`, `emas`, `emasman`,
  `emasligi`, `esa`, and since 0.16.0 `emasmisan`, `emasmisiz`. If your list
  has `emas` or `ekan` as a word of its own, that comes before `emoq`.
- The wish of a verb is read since 0.17.0: `borgim`, `koʻrgingiz`, `uxlagisi`
  (as in `uxlagisi keldi`, he felt sleepy). By § 37 of the rules of 1995 it is `-ki`
  after `k` (`ekkim` of `ekmoq`), `-qi` after `q` (`chiqqim` of `chiqmoq`), and `-gi`
  after anything else, `g` and `gʻ` too (`teggim` of `tegmoq`, `yigʻgisi` of
  `yigʻmoq`). Only a verb has it: `borgim` is a form of `bormoq` and not of `bor`,
  and `ekgim`, `chiqgim`, `tekkim` and `kitobgim` are forms of nothing. `yangisi` is
  then a form of `yangi`, and of `yanmoq` if your list has it.
- More of what closes a form is read since 0.17.0: `borsamikan`, `borganmikin`,
  `borgandirsan`, `yozganmishsan`, `borarmish`, `borgachgina`, `ketsaydikan`,
  `ertagayoq`, and after a few pronouns `kimdirga`, `nimadirni`, `bizningcha`,
  `menikidan`. Since 0.18.0 `-ki` after an imperative too: `aytingki`, `bilingizki`.
- An abbreviation that ends in `K` or `Q` takes `-ga` as well as `-ka` and `-qa`
  (0.15.0), since its letters are read by their names: `DNKga` and `DNKka` are
  forms of `dnk`, and `MJtKga` of `mjtk`. The `K` or `Q` has to be a capital and
  the `g` after it a small letter: `dnkga` and `DNKGA` are forms of nothing, as
  `bankga` is not a form of `bank` (`bankka`).
- An abbreviation of two letters is read since 0.16.0, if both are capitals and
  the suffix is in small letters: `PQda`, `PQga` and `PQqa` are forms of `pq`, and
  `XKning` of `xk`. `pqda` and `PQDA` are forms of nothing: any other word of two
  letters that begins with a consonant is no stem for a suffix (`ta` in `tayoq`).
- **A misspelt form is a form of nothing**, so that `stems` can be used to check
  words. `yozayapman` is one: after a consonant the present tense is `-yap-`
  (`yozyapman`). `boʻlsada` is another: the particle `-da` is written with a
  hyphen (`boʻlsa-da`).
- What changes in the stem is known: `k` and `q` (`vazirligi`, but `huquqi`),
  a vowel that goes (`shahri`), one that changes (`saylovchi`), `metallar`,
  `dohiysi`, `obroʻyi`. What only some words take is a closed list in
  `forms.py`: numerals (`beshov`, `ikkinchi`), words of time and place
  (`kuzgi`, `ichki`), the causatives of single verbs (`koʻrsatmoq`).
- A particle that the rules write with a hyphen is read with it only:
  `keldi-ku` is a form of `kelmoq`, `keldiku` is not.
- The imperative without a suffix is not read: `yoz` is also a word of its own
  (summer), as many bare stems are, and `yozma` is mostly an adjective.
  `yozing` and `yozsin` are forms of `yozmoq`.
- **The search key does not change.** `normalize` reads no suffixes:
  `normalize("kitoblar")` is not `normalize("kitob")`. To find the forms of a
  word, index the stems beside the key.

Measured on the 103,449 words of `evaluation/lexuz-2026-12/`: 64.3 % lead to
another word of the set (70.8 % with `derived=True`). The rest are mostly
stems themselves, abbreviations and names. In 300 of the links, chosen at
random and read by hand, 6 were wrong (2.0 %): a word that only begins and
ends as a form does, such as `arini` (`ari` + `ni`) read as `ar` + `i` + `ni`.
Short stems are wrong more often. `tools/evaluate_forms.py` counts and draws
the links again.

The other way round, 204 stems, most of which end as a suffix does (`qoʻshni`, `liga`,
`parda`, `badan`, `dollar`), were written in the plural, with each possessive and in each
case: all of the 14,688 forms give their stem back (99.6 % before 0.19.0). They are in
`tests/form_samples.py`.

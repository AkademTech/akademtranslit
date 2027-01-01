# Searching and sorting

- [Build a cross-script search key](#build-a-cross-script-search-key): `normalize`
- [Letters Uzbek does not have](#letters-uzbek-does-not-have)
- [What a version may change](#what-a-version-may-change)
- [Sort in alphabetical order](#sort-in-alphabetical-order): `sort_key`

## Build a cross-script search key

```python
>>> from akademtranslit import normalize
>>> index = {}
>>> for record in ["Şoşimova N.", "Shoshimova N.", "Шошимова Н."]:
...     index.setdefault(normalize(record), []).append(record)
>>> index
{'shoshimova n': ['Şoşimova N.', 'Shoshimova N.', 'Шошимова Н.']}

```

`normalize` is idempotent and folds orthography, case, punctuation and every
apostrophe style in use: all eight accepted marks (see
[The two modifier marks](orthographies.md#the-two-modifier-marks)) give the same
key, so `o'zbek`, `o’zbek`, `o´zbek` and `oʻzbek` all match. It reads letters, not
words: `ЯТТ` and `YTT` are one abbreviation to `convert` (0.16.0) and two keys here,
`yatt` and `ytt`.

## Letters Uzbek does not have

Since 0.10.0. Such a letter, in a foreign name or
in a word of another language, becomes the ASCII letter nearest to it. A Latin
letter loses its diacritics (`é` → `e`, `ń` → `n`, `ż` → `z`), and the letters that
are not a base letter and a mark are in a table (`ı` → `i`, `ø` → `o`, `æ` →
`ae`, `œ` → `oe`, `ß` → `ss`, `đ` and `ð` → `d`, `þ` → `th`, `ł` → `l`, `ə` →
`a`, and others, such as the African `ɓ` → `b`, `ɛ` → `e`, `ɔ` → `o`). So does
a Cyrillic letter of any living alphabet: one that is a letter and a mark is
that letter (Chuvash `ӑ` → `a`, Altai `ӧ` → `o`), and the others are in a
table (`ә` → `a`, `ө` → `o`, `ү` → `u`, `ң` → `n`, `җ` → `j`, `љ` → `lj`, Yakut
`ҕ` → `g`, Ossetian `ӕ` → `ae`, Abkhaz `ҵ` → `ts`). Before 0.10.0 such a
letter left a gap or split the word: `Kraków` gave `krak w`, `Нөкис` `nkis`.
A Karakalpak word now has one key in the Latin alphabet of 2016, in the one
of 1995, written with apostrophes, and in Cyrillic:

```python
>>> normalize("Nókis"), normalize("No'kis"), normalize("Нөкис")
('nokis', 'nokis', 'nokis')
>>> normalize("Tiykarǵı"), normalize("Tiykarg'i'"), normalize("Тийкарғы")
('tiykargi', 'tiykargi', 'tiykargi')
>>> normalize("José"), normalize("Łódź"), normalize("Zürich")
('jose', 'lodz', 'zurich')
>>> normalize("чӑваш"), normalize("Дзӕуджыхъӕу"), normalize("bɔgɔlanfini")
('chavash', 'dzaeudjixaeu', 'bogolanfini')
>>> normalize("Qurʾān"), normalize("ʿAlī"), normalize("Pʹyer")
('quran', 'ali', 'pyer')
>>> normalize("Qurʔān"), normalize("Saʕīd"), normalize("ob″yekt")
('quran', 'said', 'obyekt')

```

- The signs of romanization and of stress go as the apostrophes do, and do
  not split the word: hamza and ayn, written `ʾ ʿ`, `ʽ`, `ˀ ˁ` or `ʔ ʕ`, the
  letter `Ɂ ɂ` of the glottal stop, the primes `ʹ ʺ` and `′ ″ ‴`, and the
  stress lines `ˈ ˌ`. So `5′10″` is `510`, as `5'10` is. So does the palochka
  `ӏ` of Chechen, Avar and other languages of the Caucasus (`ГӀала` gives
  `gala`). This is the key only: the conversion reads `ʹ` as an apostrophe,
  and leaves the other signs as they are.
- Cyrillic is read by the Uzbek rules in any text, since the key does not
  know its language. So a Karakalpak word has another key in Cyrillic where
  those rules differ: `ў` is `o`, where Karakalpak writes `w` in Latin
  (`жазыў` gives `jazio`, `jazıw` gives `jaziw`), and `е` at the start of a
  word or after a vowel is `ye`, where it writes `e` (`еки` gives `yeki`,
  `eki` stays `eki`).
- The key is wider than the word: `José` and `Jose` have one key, and so do
  `Łódź` and `Lodz`. This is on purpose: the key is for matching. Compare the
  texts themselves where the difference counts.
- The letters of the 2026 alphabet are read as Uzbek in any word, as before:
  `ş` is `sh`, `ç` `ch`, `ğ` `g` and `ö` `o`, so `Işık` gives `ishik` and
  `Çelik` gives `chelik`.
- A mark typed after a letter that has no form with it (the stress of
  `то́шкент`) does not split the word: `toshkent`.
- A look-alike letter is read as the letter it is: a Cyrillic `ѕ` typed for a
  Latin `s` is the Macedonian letter, `dz`. Run `fold_homoglyphs` first on
  text that may have such letters.
- Historic Cyrillic letters (`ѣ`, `ѫ`) are dropped, and any other letter -- of
  another script, or a Latin one with no one ASCII letter near it, such as
  the clicks `ǀ ǁ` or `ɯ` -- is a space, as before. `fold_cyrillic` does not
  change.

```python
>>> normalize("José") == normalize("Jose"), normalize("Işık")
(True, 'ishik')
>>> normalize("жазыў"), normalize("еки")
('jazio', 'yeki')

```

Keys stored by an earlier version differ for text with such letters: compute
them again.

## What a version may change

The output of `normalize` does not change in a patch release (see
[Versioning](development.md#versioning)), so in 0.3.2 it reads Cyrillic as 0.3.1 did. The word-final `ц`
and the month names of 0.3.2 are conversion rules only:
`normalize("Марганец")` is still `marganets` and `normalize("Сентябрь")`
`sentyabr`, while `to_latin` now writes `Marganes` and `Sentabr`, whose keys
are `marganes` and `sentabr`.

```python
>>> from akademtranslit import to_latin
>>> normalize("Сентябрь"), normalize(to_latin("Сентябрь"))
('sentyabr', 'sentabr')

```

## Sort in alphabetical order

`sort_key(text, orthography)` sorts by the alphabet of the orthography you
name. It has to be named — there is no detection — because the same string
sorts differently in different orthographies.

```python
>>> from akademtranslit import sort_key
>>> sorted(["tabiat", "çaqmoq", "sabr", "şahar"], key=lambda w: sort_key(w, "latin_2026"))
['sabr', 'şahar', 'çaqmoq', 'tabiat']
>>> sorted(["me", "maʼno", "mazza"], key=lambda w: sort_key(w, "latin_2026"))
['mazza', 'maʼno', 'me']
>>> sorted(["choy", "shamol", "zarar", "oʻrik", "gʻoz"], key=lambda w: sort_key(w, "latin_1995"))
['zarar', 'oʻrik', 'gʻoz', 'shamol', 'choy']
>>> sorted(["ҳаво", "ғоз", "ялпиз", "қовун", "ўрик"], key=lambda w: sort_key(w, "cyrillic"))
['ялпиз', 'ўрик', 'қовун', 'ғоз', 'ҳаво']

```

In `latin_1995`, `oʻ`, `gʻ`, `sh` and `ch` are single letters after `z`, while
a separated `sʼh` is two: `Isʼhoq` sorts before `Ishonch`. The tutuq belgisi
sorts after every letter of the alphabet — after `z` in `latin_2026`, after
`ch` in `latin_1995` — where the laws on both alphabets list it: `maʼno` comes
after `mazza` and before `me` (before 0.6.0 it was not counted, and `maʼno`
sorted next to `mano`). Whitespace sorts before digits, digits before
letters, and letters outside the alphabet after the tutuq belgisi;
punctuation is not counted. When two keys tie on letters, the text itself
decides, so the order is total.

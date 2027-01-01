# Divide words at the end of a line

`syllables` divides a word, and `hyphenate` puts soft hyphens into the words
of a text: characters (U+00AD) that a browser, a PDF or a text processor shows
as a hyphen where a line ends, and nowhere else (0.13.0). Both read all three
orthographies.

```python
>>> from akademtranslit import hyphenate, syllables
>>> syllables("maktab"), syllables("sanʼat"), syllables("ўқитувчи"), syllables("şahar")
(['mak', 'tab'], ['sanʼ', 'at'], ['ў', 'қи', 'тув', 'чи'], ['şa', 'har'])
>>> syllables("kitoblar"), syllables("doʻstlik"), syllables("совуқроқ")
(['ki', 'tob', 'lar'], ['doʻst', 'lik'], ['со', 'вуқ', 'роқ'])
>>> syllables("taklif"), syllables("diagramma"), syllables("singil"), syllables("ilmdan")
(None, None, None, None)
>>> hyphenate("Kutubxonamizda yangi daftarlar bor.") == "Ku\u00adtub\u00adxo\u00adna\u00admiz\u00adda yangi daf\u00adtar\u00adlar bor."
True
>>> hyphenate("Кутубхонамизда янги дафтарлар бор.", "-")
'Ку-туб-хо-на-миз-да янги даф-тар-лар бор.'

```

**No answer is better than a wrong one.** The letters do not always tell where
a word is parted, and there `syllables` gives `None`:

| Between two vowels | Why | Examples |
| --- | --- | --- |
| `b p d t g k f v gʻ q x s z sh ch` before `r` or `l`, where no suffix begins | parted in some words and not in others | `tak-lif`, but `dia-gramma` |
| `ng` | one sound or two | `si-ngil`, but `men-ga` |
| three consonants or more | after the second or after the first | `ilm-dan`, but `silin-drik` |

A suffix that begins with `l` or `r` is parted from any consonant (0.15.0):
`-lar`, `-li`, `-lik` (`-liq`), `-lash`, `-lab`, `-lan`, `-la` in a verb, `-lim`
and `-roq`, as in `maktab-lar`, `hisob-lash`, `sing-lim` and `sovuq-roq`. The
rule knows them by the letters that follow, and by a short list the loanwords
where the same letters are no suffix: `respublika`, `reklama`, `deklaratsiya`.

It also gives `None` for a word of one vowel, and for what is not one word in
one of the orthographies: with a letter Uzbek does not have (`Washington`), of
two alphabets, with a digit or a hyphen.

`hyphenate` does not need the whole word: it marks the places that are certain
and leaves out the others.

- `ilmdan` is `ilm-dan` and `doʻstga` is `doʻst-ga`, since no syllable begins
  with `md` or `tg`; `kongress` has no mark, since one may begin with `gr`.
- One letter is never left alone at the end of a line or at its beginning:
  `oila` is `oi-la`, and `aka` has no mark.
- Protected spans stay as they are (`protect` is that of `convert`), and so do
  abbreviations (`AQSH`, `BMTga`), words with a digit, `@names`, `#tags`, words
  with a letter Uzbek does not have, and a word that has a soft hyphen already.
  The parts of a word with a hyphen are read as words.
- A place inside a Cyrillic letter is none: `милиция` is `ми-лиция`, where the
  1995 spelling has `mi-lit-si-ya`.

**Convert first, then hyphenate.** `convert` keeps soft hyphens, but it reads
what is on each side of one as a word, and the rules for a whole word do not
work then:

```python
>>> from akademtranslit import convert
>>> hyphenate(convert("konsert", target="cyrillic"), "-")
'кон-церт'
>>> convert(hyphenate("konsert"), target="cyrillic").replace("\u00ad", "-")
'кон-серт'

```

If a text has soft hyphens already, take them out before `convert`
(`text.replace("\u00ad", "")`) and before `normalize`, whose key is otherwise
that of another word. `validate` reports them as `invisible`.

**Known limitation.** A word with `sh` or `ch` that shows no orthography is
read as 1995, where they are one letter: `mushaf` alone gives `mu-shaf`, also if
it is the `mus-haf` of the 2026 alphabet. In a text with a word of 2026
`hyphenate` leaves such a word as it is.

Measured on the 103,449 words of `evaluation/lexuz-2026-12/`, abbreviations
among them: `syllables` divides 78.6 %, and `hyphenate` marks a place in 90.6 %
(63.1 % and 89.6 % before the suffixes of 0.15.0). On a spelling list of 87,775
words, which is not in the repository, they are 78.7 % and 95.0 %. In 400 of its
divided words, chosen at random and read by hand, no place was wrong, nor in 400
more with a place that is new in 0.15.0. In the 5,000 most frequent words of
`evaluation/lexuz-2026-12/` a word has 2.44 places instead of 2.30; all 692 that
changed were read, and no place was wrong.

**Patterns for TeX and LibreOffice.** [`hyphenation/`](../hyphenation/README.md)
has the same rules as Liang patterns, for each of the three orthographies: TeX
files and `.dic` files, made by `tools/make_hyphenation.py`. A small reader of
such patterns gives the places of `hyphenate` on all of those words, and others
only in abbreviations (`bmt-da`), which patterns cannot tell from words; in
Cyrillic 0.04 % of the places are missing. LuaTeX and LibreOffice divided 20,000
of the words, chosen at random, exactly as that reader does; that was with the
patterns of 0.13.0. They are in the repository and in the source distribution,
not in the installed package.

# Text copied from a PDF

A PDF keeps the places of glyphs, not words. What is copied from it comes with marks
that stand apart from their letters, words cut at the end of a line, and glyphs for two
letters. `convert` converts such a text as it is, so the damage goes into the result:

```python
>>> from akademtranslit import mend, mend_detailed, to_cyrillic
>>> text = "O ‘zbekiston bo ‘yicha ma ’lumot"
>>> to_cyrillic(text)
'О ‘збекистон бо ‘йича ма ’лумот'
>>> to_cyrillic(mend(text))
'Ўзбекистон бўйича маълумот'

```

`mend` (0.18.0) puts such a text together again. **Mend first, then convert.** It does not
convert, does not correct spelling, and does not change a text that is whole: that comes
back byte for byte. No letter is lost and none is made.

## What it mends

`mend_detailed` gives each change as a `Mended` record, `(start, end, old, new, kind)`:

```python
>>> for change in mend_detailed("Bu masa-\nlani bo ‘yicha o‘ rgandi."):
...     print(change)
Mended(start=7, end=9, old='-\n', new='', kind='hyphen')
Mended(start=15, end=18, old='o ‘', new='oʻ', kind='mark')
Mended(start=24, end=27, old='o‘ ', new='oʻ', kind='mark')

```

| `kind` | What was done | Example |
| --- | --- | --- |
| `character` | a glyph for two or three letters is written as letters; a character that does not show (U+200B, U+FEFF, U+00AD) is taken out | `oﬁs` → `ofis` |
| `mark` | a mark apart from its letter: before it, after it, or on both sides; in Cyrillic a `ъ` | `bo ‘yicha`, `o‘ rganish`, `so ‘ zning`, `ма ълумот` |
| `hyphen` | a word divided at the end of a line is joined; a hyphen that belongs to the word stays | `masa-⏎lani` → `masalani`, `kecha-⏎kunduz` → `kecha-kunduz` |
| `inner-hyphen` | the same within a line, only with `words` | `tad- qiqot` → `tadqiqot` |
| `line` | the lines of a paragraph are joined, only with `lines=True` | |

A mark that is mended is written as the library writes it: `ʻ` after `o` and `g`, `ʼ`
elsewhere, and `ö` or `ğ` in a text of the 2026 alphabet. The other marks of the text stay as
they are; `normalize_apostrophes` puts them in one form.

```python
>>> mend("So ‘ zning ma’nosi keng.")
'Soʻzning ma’nosi keng.'
>>> mend("2020-\nyilda ota-\nonalar ish-\nlarni boshladi, keldi-\nku.")
'2020-yilda ota-onalar ishlarni boshladi, keldi-ku.'
>>> mend("Кутубхо-\nнада ма ълумот бор.")
'Кутубхонада маълумот бор.'

```

### Pairs of words

`kecha-⏎kunduz` is a pair and keeps its hyphen; `ish-⏎lar` is one word. What is after the
hyphen tells most of them. A suffix (`-lar`, `-ning`, `-lashtirish`) or the second part of a
compound (`-xona`, `-shunos`) ends the word. Otherwise these are pairs, with any suffix:

- two words of one class: months, days, seasons, sides, numbers, colours, languages
  (`yanvar-⏎fevralda`, `shimoli-⏎sharqiy`, `oʻzbek-⏎ingliz`);
- a word that is whole by its own suffix and another: `moddiy-⏎texnika`,
  `fizik-⏎kimyoviy`, `muhandislik-⏎qurilish`, `oʻquvchi-⏎yoshlar`;
- two nouns of actions, `olish-⏎sotish`, but not `kelish-⏎tirish`;
- the same word twice, or two with one ending: `kundan-⏎kunga`, `kelgan-⏎ketgan`;
- 406 frequent pairs that no rule finds, `ota-⏎ona`, `mol-⏎mulk`.

```python
>>> mend("Moddiy-\ntexnika bazasi rasmiy-\nlashtirildi, yanvar-\nfevralda olish-\nsotish boʻldi.")
'Moddiy-texnika bazasi rasmiylashtirildi, yanvar-fevralda olish-sotish boʻldi.'

```

A pair that is in none of these is joined, `gaz-⏎suv`: for it give `words`.

## `lines`

A copied paragraph has a line end after each of its lines. `lines=True` joins them. An
empty line, the items of a list, a heading, a greeting and a signature keep their lines:

```python
>>> print(mend("Bugungi kunda taʼlim sohasida katta\noʻzgarishlar boʻlmoqda.\n\n1. Birinchi band\n2. Ikkinchi band", lines=True))
Bugungi kunda taʼlim sohasida katta oʻzgarishlar boʻlmoqda.
<BLANKLINE>
1. Birinchi band
2. Ikkinchi band

```

## `words`

A word divided within a line looks like two words with a hyphen: `tad- qiqot` is one, and
`Avgust- sentabr` is not. The letters do not tell, so without a list of words they
stay. `words` is your list: a `WordList`, a set, or a function that takes a word and is
true for one that it knows. The library ships none.

```python
>>> mend("Bu tad- qiqot yangi."), mend("Bu tad- qiqot yangi.", words={"tadqiqot"})
('Bu tad- qiqot yangi.', 'Bu tadqiqot yangi.')

```

It is asked about a word in lowercase with the marks `ʻ` and `ʼ`, as the text writes it and then
in the 1995 alphabet. It is also asked where a mark may be a quote.

At the end of a line `words` finds pairs too: two words that it knows, when it does not
know them as one, or the pair itself with its hyphen. A list also has `si`, `dan` or `gan`;
after a hyphen these are suffixes, whatever the list says. Two halves of fewer than four
letters, or of eight together, do not make a pair by the list, since `ol-⏎din` may be a
word that the list lacks: put such a pair in the list itself, `gaz-suv`.

```python
>>> mend("qarz-\nhavola, maqola-\nsi", words={"qarz", "havola", "maqola", "si"})
'qarz-havola, maqolasi'
>>> mend("gaz-\nsuv"), mend("gaz-\nsuv", words={"gaz-suv"})
('gazsuv', 'gaz-suv')

```

## What it leaves

**When in doubt, the text stays as it is.** A quote is not a mark, `gʻ` ends many words, and
links, e-mail addresses, code and English and Russian passages are not touched:

```python
>>> mend("Kino ‘zamonaviy’ uslubda, Togʻ yoʻli") == "Kino ‘zamonaviy’ uslubda, Togʻ yoʻli"
True

```

Damage that it knows and leaves:

- `gʻ` with a space inside a word, `mablagʻ lari`: `bogʻ` and `lari` may be two words.
- A word in capitals that a line end divides, `RESPUBLI-⏎KASI`, and a single letter,
  `A-⏎vitamin`: they may be abbreviations.
- A mark or a piece of a word that a line end stands in, `bo⏎‘yicha`.
- A hanging hyphen: `ilmiy-⏎va oʻquv jarayoni` stays, and `lines=True` only joins the lines.
- The lines after a `:` or a `;`, and those before a dash or a number: they are most often a
  list. Where a line is longer than 160 characters, the lines around it, up to an empty one,
  are taken for paragraphs, and stay.
- Cyrillic `ХХ-⏎аср`: write `ХХ аср` by hand.

And two readings that may be wrong. After a word in `-o` a quote that does not close looks like a
mark: `Avto ‘yangi narxda` gives `Avtoʻyangi narxda`, but not with `words`. And `sen-⏎chi` gives
`senchi`, though the particle is written with a hyphen, since `ish-⏎chi` looks the same.

`evaluation/mend-2026-12/` has the texts that it is measured with: 66 of 66 damaged ones are
mended, and 37 of 37 that only look damaged stay. Of 348 words at the end of a line, 221
pairs and 127 divided words, all are read right, and so are 17 of 17 with `words`.

## Documents

A document that was made from a PDF has the same damage. `convert_document(data, mend=True)`
mends each paragraph and then converts it. Pieces of a word in bold, italic or another
format keep it:

```python
>>> from akademtranslit.documents import convert_document
>>> page = "<p><b>O</b> ‘zbekiston bo ‘yicha masa-<br>lalar</p>".encode()
>>> result = convert_document(page, target="cyrillic", mend=True, format="html")
>>> result.data.decode()
'<p><b>Ў</b>збекистон бўйича масалалар</p>'
>>> result.report["mended"]
3

```

- It mends the kinds `character`, `mark` and `hyphen`: it has no `lines` and no `words`. A
  word that a line break inside a paragraph (`w:br`, `<br>`) divides is put together,
  and the break goes with the hyphen. Every other line break stays, and so does the end
  of a page or of a column.
- A word divided between two paragraphs is not put together.
- `report["mended"]` says how many places were mended. Without `mend=True` it is not in the
  report, and nothing is mended.
- Formulas are not mended.

## On the command line

```console
$ akademtranslit mend nusxa.txt > matn.txt
$ akademtranslit mend --lines --words lugat.txt nusxa.txt > matn.txt
$ akademtranslit document --mend maqola.docx maqola-2026.docx
```

`--words` is a file with a word in each line. `document --mend` writes the number of
places on standard error, as `mended: N`.

## In JavaScript

`mend` is a module of its own, `akademtranslit/mend`, which the main module does not
load: a page that does not mend does not carry its 13 KB (gzipped).

```js
import { mend, mendDetailed } from "./akademtranslit/js/src/mend.js";

mend("O ‘zbekiston bo ‘yicha ma ’lumot"); // "Oʻzbekiston boʻyicha maʼlumot"
mend("Bu tad- qiqot yangi."); // "Bu tad- qiqot yangi."
```

The options are `lines` and `words`: `mend(text, { lines: true, words: new Set(["tadqiqot"])
})`. `words` is a function, or anything with `has()`. `mendDetailed` gives `Mended` objects, whose
`start` and `end` count code points, as Python's do.

`convertDocument(bytes, "auto", "latin_2026", { mend: true })` loads the module with `import()` when
it is asked to mend. A service worker has no `import()`: there, bundle the modules into one file.

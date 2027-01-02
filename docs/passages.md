# Russian and English in an Uzbek text

Conversion reads every word as Uzbek. Two options keep what is not:
`skip_russian=True` and `skip_english=True`. In text both are off by default; in
[documents](documents.md) `skip_english` is on.

## Russian passages

Cyrillic text is converted as Uzbek, Russian sentences and quotes in it
included. `russian_spans(text)` (0.8.0) finds the passages that look
Russian, and `convert(..., skip_russian=True)` and `to_latin(...,
skip_russian=True)` keep them as they are -- byte for byte, as the protected
spans, and with `source="auto"` they do not count when the rest is read --
when the source is Cyrillic or `auto`; from Latin it changes nothing:

```python
>>> from akademtranslit import russian_spans, to_latin
>>> text = "Йиғилиш бўлди. Мы ещё не закончили работу."
>>> [text[a:b] for a, b in russian_spans(text)]
['Мы ещё не закончили работу.']
>>> to_latin(text), to_latin(text, skip_russian=True)
('Yiğiliş böldi. Mi yeşyo ne zakonçili rabotu.', 'Yiğiliş böldi. Мы ещё не закончили работу.')

```

A passage is a sentence, or the inside of a quote (`«…»`, `"…"`, `„…“`) in
a sentence; it is Russian when it has three Cyrillic words or more, none of
`ў қ ғ ҳ`, and two different Russian function words (`в`, `на`, `и`, `не`,
`что`, `это`, `он`, `мы` and 20 others), or `щ` or `ы`.

One Russian word or name does not make an Uzbek sentence Russian (0.16.0). A
sentence with `щ` or `ы` is Uzbek if it has more Uzbek words than Russian
function words: frequent words that Russian does not have (`билан`, `келди`,
`янги`), and words that end as no Russian word does (`-лар`, `-нинг`, `-илди`).
Then all of it is converted, the Russian word too:

```python
>>> russian_spans("Дадам борщ пиширди."), russian_spans("Он купил новый плащ.")
([], [(0, 20)])
>>> to_latin("Сырдарё вилояти маркази.", skip_russian=True)
'Sirdaryo viloyati markazi.'

```

It is a heuristic, not language identification. On `evaluation/russian-2026-12/`,
100 short sentences written for it, it finds 24 of 40 Russian passages (18 of 30
sentences, 6 of 10 quotes in Uzbek sentences) and marks none of 60 Uzbek
sentences. On 200 Uzbek sentences with one word in `щ` or `ы`, in the same
place, it takes 3 of the 549 other words for Russian; 0.15.0 took all of them.
The lists were made with these sentences at hand: of 35 written afterwards it
still reads 7 as Russian. No Uzbek input of the golden vectors has a passage.
It is off by default.

The JavaScript port has it since 0.9.0: `russianSpans(text)`, with the
offsets in code points as Python counts them, and the option `skipRussian`
of `convert`, `toLatin` and `convertDetailed`:

```js
import { convert, russianSpans } from "./akademtranslit/js/src/index.js";

russianSpans("Йиғилиш бўлди. Мы ещё не закончили работу."); // [[15, 42]]
convert("Йиғилиш бўлди. Мы ещё не закончили работу.", "auto", "latin_2026", {"skipRussian": true}); // "Yiğiliş böldi. Мы ещё не закончили работу."
```

## English passages

Uzbek Latin and English share their letters, so English in a text is
converted as Uzbek too. `english_spans(text)` (0.11.0) finds the passages that
look English, and `skip_english=True` of `convert`, `convert_detailed`,
`to_latin` and `to_cyrillic` keeps them as they are, from any source, as
`skip_russian` keeps Russian ones:

```python
>>> from akademtranslit import english_spans, to_cyrillic
>>> text = "Maqola nashr etildi. The article describes the history of the city."
>>> [text[a:b] for a, b in english_spans(text)]
['The article describes the history of the city.']
>>> to_cyrillic(text)
'Мақола нашр этилди. Тҳе article describes тҳе ҳисторй оф тҳе city.'
>>> to_cyrillic(text, skip_english=True)
'Мақола нашр этилди. The article describes the history of the city.'

```

A passage is a sentence, or the inside of a quote or of brackets in one. It
is English when it has three words or more, enough of the small words of
English (`the`, `of`, `with`, `were`, …) and of its spellings (`w`, `th`,
`tion`, …) among them, and no sign of Uzbek: a word such as `va` or `uchun`,
an ending such as `-lari`, a letter or a mark that English has not. A name
with no such small word is found by a closed list of 150 words of names,
addresses and documents (since 0.12.0), as the second column of a form has
them:

```python
>>> for text in ["LIMITED LIABILITY COMPANY", "Tashkent State University", "12 Garden Street"]:
...     print(to_cyrillic(text, skip_english=True))
LIMITED LIABILITY COMPANY
Tashkent State University
12 Garden Street

```

The rule is in the docstring of `english_spans`. It is a heuristic with no
dictionary, and it would rather miss an English passage than keep an Uzbek
one. On `evaluation/english-2026-12/`, 170 short texts written for it, it
finds 70 of 80 English passages (19 of 20 sentences of abstracts, 14 of 14
names, 9 of 10 quotes, 3 of 8 references; 68 of 80 in 0.12.0) and marks none
of the 90 Uzbek texts, nor any of 120,000 sentences made of the words of
lex.uz; its limits were chosen on these texts. On a set of 50 English texts and
30 Uzbek ones, closed until the rule of 0.12.0 was finished, it finds a passage
in 42 of the English texts, 39 of them whole (41 and 38 in 0.12.0), and in none
of the Uzbek ones.

### Single English words

Since 0.18.0. `skip_english=True` also keeps an English word
in an Uzbek sentence: `search` would be `searç` in the 2026 alphabet. The words
are those of a list, `english_words.py`: 581 English words with `sh` or `ch`, also
with a regular ending (`searches`, `searching`), 104 names with a capital
(`Chrome`), and 6 abbreviations in capitals. An Uzbek suffix after one is
converted. `english_spans` finds these words, and `convert_detailed` gives them
the reason `english-skipped`:

```python
>>> from akademtranslit import convert
>>> text = "Chromega searchda yozing, Englishcha matn."
>>> convert(text)
'Çromega searçda yozing, Englişça matn.'
>>> convert(text, skip_english=True)
'Chromega searchda yozing, Englishça matn.'
>>> to_cyrillic(text, skip_english=True)
'Chromeга searchда ёзинг, Englishча матн.'

```

A word that Uzbek has too is not in the list (`match`, `finish`, `chat`), nor is one
with neither `sh` nor `ch`: `file` gives `филе` in Cyrillic. `torch` is in it, but
`torchi`, a musician, is not read as `torch` and a suffix. Of the 105,832 words
of lex.uz it keeps five, all English: `fashion`, `rich`, `shopping`,
`sponsorship`, `road-shou`.

**None of this is the default in text.** `convert`, `to_latin`, `to_cyrillic`,
`convert_detailed` and `migration_report` keep neither passages nor single words
unless you pass `skip_english=True` (`--skip-english`, `skipEnglish: true`). Only
documents have it on; `skip_english=False` turns it off there (see [documents.md](documents.md)).

**A short English name may be missed.** In an Uzbek sentence, a name is
looked for in quotes and brackets only; elsewhere it is converted, but for the
words of the list, as is one with none of the words that the rule knows. Name it
in `Protect(terms=...)` to keep it:

```python
>>> from akademtranslit import Protect
>>> text = "Ishni Limited Liability Company bajardi."
>>> to_cyrillic(text, skip_english=True)
'Ишни Лимитед Лиабилитй Company бажарди.'
>>> to_cyrillic(text, protect=Protect(terms=["Limited Liability Company"]))
'Ишни Limited Liability Company бажарди.'

```

In JavaScript, `englishSpans(text)` and the option `skipEnglish`:

```js
import { convert, englishSpans } from "./akademtranslit/js/src/index.js";

englishSpans("Maqola nashr etildi. The article describes the history of the city."); // [[21, 67]]
convert("Maqola nashr etildi. The article describes the history of the city.", "auto", "cyrillic", {"skipEnglish": true}); // "Мақола нашр этилди. The article describes the history of the city."
```

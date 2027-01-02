# Checking a text and a conversion

- [Check a text](#check-a-text): `validate`, what does not belong to the orthography
- [See how sure a conversion is](#see-how-sure-a-conversion-is): `convert_detailed`

## Check a text

`validate(text, orthography)` lists what in a text does not belong to the
orthography it is meant to be in, and what to write instead:

```python
>>> from akademtranslit import validate
>>> validate("Oʻzbekiston va Toshkent shahri", "latin_2026")  # doctest: +NORMALIZE_WHITESPACE
[(0, 11, 'latin-1995-word', 'Özbekiston'), (15, 23, 'digraph', 'Toşkent'),
 (24, 30, 'digraph', 'şahri')]
>>> validate("o'zbek va oʼzbek", "latin_1995")
[(0, 6, 'mark-form', 'oʻzbek'), (10, 16, 'wrong-mark', 'oʻzbek')]
>>> validate("Тошкент oʻrdak, Google", "cyrillic")
[(8, 14, 'latin-1995-word', 'ўрдак')]

```

Each finding is `(start, end, code, suggestion)`, in order: `text[start:end]`
is what was found, `code` says what it is, and `suggestion` is the form to
use, or `None`. `orthography` is a name or a language tag, not `"auto"`.
Protected spans are not checked; `protect` works as for `convert`. The first
two codes are about characters, in any orthography. The others are about
words, at most one per word: the first row of the table that applies. After
the last row comes `decomposed` again, for a Latin word that only NFC writes
differently; so every word that a Latin orthography writes differently gets
a code.

| Code | In | Finds | Suggestion |
| --- | --- | --- | --- |
| `invisible` | all | a run of the characters `strip_invisible` removes (soft hyphen, zero-width space, …) | `""` |
| `decomposed` | all | text that NFC writes differently: mostly a letter and the combining marks after it (`O` and U+0308); rarely, in Latin text, a word with a compatibility character, such as U+212A KELVIN SIGN for `K` | the NFC form: `Ö`, or the word |
| `mixed-script` | all | a word with Cyrillic and Latin letters, but not a Roman numeral, a technical abbreviation or a name of the lists with a Cyrillic suffix (`IIIда`, `PDFга`; since 0.12.0) | the word after `fold_homoglyphs`, or `None` when that leaves it as it is |
| `cyrillic-word` | Latin | a Cyrillic word, or a Cyrillic suffix after one of those (`PDFга`) | the word converted |
| `latin-1995-word` | Cyrillic, 2026 | `oʻ` or `gʻ`; in 2026 text also `sʼh` | the word converted |
| `latin-2026-word` | Cyrillic, 1995 | `ş ç ğ ö`; in Cyrillic text also their other forms | the word converted |
| `look-alike` | Latin | o with breve, acute or tilde, g with macron or acute, in place of `ö`/`oʻ` and `ğ`/`gʻ` | the word with `ö ğ` (2026) or `oʻ gʻ` (1995) |
| `letter-form` | Latin | o with macron or caron, s with comma below: the other forms of `ö` and `ş` | the word with `ö ş` (2026) or `oʻ sh` (1995) |
| `digraph` | 2026 | `sh` or `ch` | the word with `ş ç` |
| `wrong-mark` | Latin | `ʻ` where the tutuq belgisi `ʼ` belongs, or `ʼ` in `oʻ` or `gʻ` | the word with the right mark |
| `mark-form` | Latin | another character for one of the two marks, such as `'` | the word with `ʻ` and `ʼ` |

"Latin" is `latin_1995` and `latin_2026`. Other Latin words in Cyrillic text,
such as `Google`, are not findings. Two codes ask for a reader rather than a
fix:

- A `digraph` in 2026 text may be left from 1995, but it may also be a real s
  and h (`Ishoq`, `ashob`) or part of a foreign name (`Chrome`).
- A `look-alike` letter may have been typed for `oʻ`/`gʻ` or `ö`/`ğ`, but it
  may also be the real letter of a foreign word (`Nókis`).

There is no code for a letter of another alphabet: a foreign word is not a
mistake in Uzbek text. `Facebook`, `Straße` and, since 0.13.0, `STRAẞE` and
`ǅemal` are not findings (the capital `ẞ` and `ǅ ǈ ǋ ǲ` were `decomposed`
before, with `STRASSE` and `ǆemal` as the suggestion).

To report some codes only, pass `codes` (0.7.0): a list, tuple, set or
frozenset of codes of the table (`akademtranslit.checks.CODES`).
`validate_counts` takes the same arguments and returns how many findings
each code has, in the order of the table, without the codes that have none:

```python
>>> from akademtranslit import validate_counts
>>> text = "Oʻzbekiston va Toshkent shahri"
>>> validate(text, "latin_2026", codes=["digraph"])
[(15, 23, 'digraph', 'Toşkent'), (24, 30, 'digraph', 'şahri')]
>>> validate_counts(text, "latin_2026")
{'latin-1995-word': 1, 'digraph': 2}
>>> validate_counts(text, "latin_2026", codes={"digraph", "mark-form"})
{'digraph': 2}
>>> validate("Toshkеnt shahri", "latin_2026")  # a Cyrillic е, U+0435
[(0, 8, 'mixed-script', 'Toshkent'), (9, 15, 'digraph', 'şahri')]
>>> validate("Toshkеnt shahri", "latin_2026", codes=["digraph"])
[(9, 15, 'digraph', 'şahri')]

```

The findings are made first and picked after, so a word still gets at most
one, and a word whose finding is left out gets none in its place: in the
last example the word with a Cyrillic `е` is not a `digraph`. `codes=None`,
the default, reports every code, and an empty collection reports nothing. A
code that is not in the table raises `ValueError`, which lists the codes;
one string, such as `codes="digraph"`, raises `TypeError`, so that it is not
read as its letters. In JavaScript `codes` is an option, an array or a
`Set`, and `validateCounts` returns a plain object, its keys in the same
order:

```js
import { validate, validateCounts } from "./akademtranslit/js/src/index.js";

validate("Oʻzbekiston va Toshkent shahri", "latin_2026", {"codes": ["digraph"]}); // [[15, 23, "digraph", "Toşkent"], [24, 30, "digraph", "şahri"]]
validateCounts("Oʻzbekiston va Toshkent shahri", "latin_2026"); // {"latin-1995-word": 1, "digraph": 2}
```

## See how sure a conversion is

`validate` checks a text against one orthography; `convert_detailed`
(0.8.0) converts it and says, word by word, what the letters could not
tell. It takes the arguments of `convert` and returns a list of `Word`,
named tuples `(start, end, source, result, confidence, reasons,
alternatives)`: one for each word, each protected span and each piece of
text between them, so that the results join to what `convert` returns:

```python
>>> from akademtranslit import convert_detailed
>>> words = convert_detailed("Obyekt, Botsvana, 'bog' va funksiya", "latin_1995", "cyrillic", lexicon=False)
>>> "".join(word.result for word in words)
"Обект, Боцвана, 'бог' ва функсия"
>>> for word in words:
...     if word.confidence == "ambiguous":
...         print(word.source, "->", word.result, word.reasons, word.alternatives)
Obyekt -> Обект ('ye-after-consonant',) ('Объект', 'Обьект')
Botsvana -> Боцвана ('ts-split',) ('Ботсвана',)
bog' -> бог' ('closing-quote',) ('боғ',)
funksiya -> функсия ('siya-tsiya',) ('функция',)
>>> [(word.result, word.reasons) for word in convert_detailed("Obyekt, Botsvana", "latin_1995", "cyrillic")]
[('Объект', ('lexicon',)), (', ', ()), ('Ботсвана', ('proper-name',))]

```

`confidence` is `ambiguous` when one of the reasons is, `certain`
otherwise, and `alternatives` are the other forms the result may have,
without the result. The reasons, `REASONS`, in their order:

| Reason | Confidence | When | Alternatives |
| --- | --- | --- | --- |
| `lexicon` | certain | a stem of the table of stems was used (to Cyrillic) | |
| `proper-name` | certain | an official name of the table (to Cyrillic) | |
| `protected` | certain | a protected span, as it is | |
| `russian-skipped` | certain | a word of a passage that `skip_russian=True` keeps | |
| `english-skipped` | certain | a word of a passage that `skip_english=True` keeps (0.11.0), or a single English word (0.18.0) | |
| `homoglyph-folded` | certain | `fold=True` wrote the word in one alphabet | |
| `closing-quote` | ambiguous | the mark after `o` or `g` at its end closes a quote | the mark read as `oʻ` or `gʻ` |
| `ts-split` | ambiguous | to Cyrillic: the rules wrote `ц` for `ts`, which the table does not have there | with `тс` |
| `siya-tsiya` | ambiguous | to Cyrillic: the rules wrote `-сия` for `siya` after a consonant | with `-ция` |
| `ye-after-consonant` | ambiguous | to Cyrillic: the rules wrote `е` for `ye` after a consonant | with `ъе`, with `ье` |
| `foreign-letter-c-w` | ambiguous | a word read as Latin has `c` (not of `ch`) or `w`, and is kept as it is; not `°C`, `CO`, `Wh`, `kW` and their like, nor `Wi-Fi` (0.18.0) | |
| `code-or-abbreviation` | ambiguous | capitals with `SH` or `CH`, a hyphen and a number, `SH-200`: an abbreviation, whose letters are converted, or the code of a model (0.18.0) | the text as it is |
| `name-with-ts` | ambiguous | to Latin: a name with `Ц` first, `Цой`, or an initial, `Ц.`, written with `S` (0.18.0) | with `Ts` |
| `soft-sign-lost` | certain | to Latin: a `ь` that Latin does not write (not the one before `о`) | |

A word may have several reasons. An ambiguous word is not a wrong one:
`operatsiya` is `операция`, and still `ts-split`, since the letters do not
show it. The text between words is `certain`, with no reasons; where NFC
changes the text (a letter typed with a combining mark), a record may hold
more than one word, so that each starts and ends where the input can be
cut.

The JavaScript port has it since 0.9.0: `convertDetailed(text, source,
target, options)`, with the options of `convert`, gives an array of frozen
`Word` objects, `{ start, end, source, result, confidence, reasons,
alternatives }`, the same records as Python's, `start` and `end` in code
points; `REASONS` is exported too.

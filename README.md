# AkademTranslit

Uzbek transliteration across three orthographies — Cyrillic, the 1995 Latin
alphabet, and the 2026 Latin alphabet — plus a normalization key that makes one
word searchable across all three, and alphabetical sorting in each.

Pure Python, standard library only, no dependencies. There is a
[JavaScript port](#javascript) with the same results.

```python
>>> from akademtranslit import to_latin, to_cyrillic, convert, normalize
>>> to_latin("Тошкент давлат университети")
'Toşkent davlat universiteti'
>>> to_latin("Тошкент давлат университети", variant="latin_1995")
'Toshkent davlat universiteti'
>>> to_cyrillic("Oʻzbekiston Respublikasi")
'Ўзбекистон Республикаси'
>>> normalize("Şoşimova") == normalize("Shoshimova") == normalize("Шошимова")
True

```

[Install](#install) · [What it is used for](#what-it-is-used-for) ·
[Command line](#command-line) · [JavaScript](#javascript) ·
[Guarantees](#guarantees-in-brief) · [Documentation](#documentation) ·
[Where the old sections are](#where-the-sections-of-this-page-went)

## Why

Uzbek is written three ways at once, and will be for years.

Cyrillic carries the archives, the older scholarly record and a large share of
the press. The Latin alphabet adopted in 1993 and revised in 1995 carries
official documents and most of the web; it writes four sounds with digraphs and
modifier marks — `sh`, `ch`, `gʻ`, `oʻ`. The 2026 alphabet, set by Law No.
O'RQ-1184 (signed 21 October 2026, in force from 22 April 2027), replaces those
four with single letters — `ş`, `ç`, `ğ`, `ö` — giving 28 letters plus the
tutuq belgisi.

For a reader this is an inconvenience. For a search index it is a correctness
problem: the same author, journal or institution arrives spelled three
different ways in three different records, and string equality finds none of
the matches. `Шошимова`, `Shoshimova` and `Şoşimova` are one person.

This library does separate jobs, and keeping them separate is the point:

- **Transliteration** (`to_latin`, `to_cyrillic`, `convert`) — display-grade,
  preserves case and punctuation, and leaves URLs, markup, placeholders and
  the like alone. Use it to show text to people and to migrate a corpus from
  one alphabet to another.
- **Normalization** (`normalize`) — deliberately lossy, produces a match key
  nobody should ever display. Use it for search, deduplication and equality.
- **Sorting** (`sort_key`) — the alphabetical order of each orthography, which
  code-point order gets wrong in all three.
- **Documents** (`akademtranslit.documents`) — the text of a DOCX, PPTX, XLSX,
  ODT, ODP, ODS, EPUB, HTML page, subtitles or a file of translations converted,
  with the rest of the file as it is.
- **Words** — the word of a list that a form belongs to (`stems`), and where a
  word may be divided at the end of a line (`syllables`, `hyphenate`).
- **Mending** (`mend`) — a text copied from a PDF put together again, before it
  is converted: `bo ‘yicha`, and a word cut at the end of a line.

## Install

```bash
pip install akademtranslit
```

Requires Python 3.9 or newer. No dependencies.

## What it is used for

### 1. Convert a text

`convert` reads each word in the orthography it shows and writes the 2026
alphabet, unless you name others:

```python
>>> convert("Тошкентда Google ва Telegram хизматлари ишлайди")
'Toşkentda Google va Telegram xizmatlari işlaydi'
>>> convert("Toshkent shahri", source="latin_1995", target="latin_2026")
'Toşkent şahri'
>>> convert("Avtomobil va kompyuterlar, 1991-yil 1-sentabr", target="cyrillic")
'Автомобиль ва компьютерлар, 1991 йил 1 сентябрь'

```

Name the source when you know it: a short text shows little.
[converting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/converting.md)
has detection, language tags (`uz-Latn-2026`) and the way to move a corpus to the 2026
alphabet.

### 2. Keep what is not Uzbek

URLs, e-mail addresses, code and technical abbreviations stay as they are, units are
written by a table, and a suffix is converted. Name what else should stay, such as a company:

```python
>>> from akademtranslit import Protect
>>> to_cyrillic("Email: info@shahar.uz, QR kod, iPhoneni, 50 Hz")
'Email: info@shahar.uz, QR код, iPhoneни, 50 Гц'
>>> to_cyrillic("AKADEMTECHning sayti", protect=Protect(terms=["AKADEMTECH"]))
'AKADEMTECHнинг сайти'
>>> to_cyrillic("Maqola nashr etildi. The article describes the history of the city.", skip_english=True)
'Мақола нашр этилди. The article describes the history of the city.'

```

More: [protecting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/protecting.md),
and [passages.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/passages.md)
on Russian and English in an Uzbek text.

### 3. Names and logins

The name in a field is not a text: `convert_name` reads it by the rules of names, and
`to_ascii` makes a login or a file name of it.

```python
>>> from akademtranslit import convert_name, to_ascii
>>> convert_name("Vasilyeva Olga I, MBA", target="cyrillic")
'Васильева Ольга И, MBA'
>>> to_ascii("Чўлпон"), to_ascii("Gʻafur Gʻulom")
('Cholpon', 'Gafur Gulom')

```

More: [names.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/names.md).

### 4. Search in all three orthographies

Store the key of `normalize` beside the text, and look for the key of the query:

```python
>>> index = {}
>>> for record in ["Şoşimova N.", "Shoshimova N.", "Шошимова Н."]:
...     index.setdefault(normalize(record), []).append(record)
>>> index
{'shoshimova n': ['Şoşimova N.', 'Shoshimova N.', 'Шошимова Н.']}

```

More: [search-key.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/search-key.md).

### 5. Sort by the alphabet

```python
>>> from akademtranslit import sort_key
>>> sorted(["tabiat", "çaqmoq", "sabr", "şahar"], key=lambda w: sort_key(w, "latin_2026"))
['sabr', 'şahar', 'çaqmoq', 'tabiat']

```

More: [search-key.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/search-key.md#sort-in-alphabetical-order).

### 6. Convert a document

`convert_document` takes the bytes of a file and returns bytes; the format of the
document stays as it is:

```python
>>> from akademtranslit.documents import convert_document
>>> page = "<p>Тошкент <b>шаҳри</b></p>".encode("utf-8")
>>> convert_document(page, target="latin_2026", format="html").data.decode("utf-8")
'<p>Toşkent <b>şahri</b></p>'

```

For DOCX, PPTX, XLSX, ODT, ODP, ODS and EPUB no `format` is needed. More:
[documents.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/documents.md).

### 7. Check a text and a conversion

`validate` lists what does not belong to an orthography, and `convert_detailed` the words
that may have another reading:

```python
>>> from akademtranslit import convert_detailed, validate
>>> validate("Toshkent şahri", "latin_2026")
[(0, 8, 'digraph', 'Toşkent')]
>>> [(w.source, w.result, w.alternatives) for w in convert_detailed("SH-200")]
[('SH-200', 'Ş-200', ('SH-200',))]

```

More: [validating.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/validating.md).

### 8. Mend a text copied from a PDF

Mend first, then convert:

```python
>>> from akademtranslit import mend
>>> text = "O ‘zbekiston bo ‘yicha ma ’lumot"
>>> mend(text)
'Oʻzbekiston boʻyicha maʼlumot'
>>> to_cyrillic(mend(text))
'Ўзбекистон бўйича маълумот'

```

More: [mend.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/mend.md).

### 9. Find a word by its form, suggest a spelling

Both need a list of words. The library ships none: give it yours.

```python
>>> from akademtranslit import WordList, stems, suggest_near
>>> words = WordList(["universitet", "vazirlik", "oʻqimoq", "hafta"])
>>> stems("universitetlarimizdan", words), stems("Вазирлигининг", words), stems("oʻqiyman", words)
(['universitet'], ['vazirlik'], ['oʻqimoq'])
>>> suggest_near("Xaftada", words)
['Haftada']

```

More: [word-forms.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/word-forms.md)
and [spelling.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/spelling.md).

### 10. Divide words at the end of a line

```python
>>> from akademtranslit import hyphenate, syllables
>>> syllables("maktab"), syllables("ўқитувчи")
(['mak', 'tab'], ['ў', 'қи', 'тув', 'чи'])
>>> hyphenate("Кутубхонамизда янги дафтарлар бор.", "-")
'Ку-туб-хо-на-миз-да янги даф-тар-лар бор.'

```

Without `"-"` it puts soft hyphens, which show only where a line breaks. More:
[hyphenation.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/hyphenation.md).

## Command line

The package installs a command, `akademtranslit`; `python -m akademtranslit`
runs the same tool.

```console
$ printf "Oʻzbekiston Respublikasi\nma'no https://shahar.uz\n" > matn.txt
$ akademtranslit convert --from latin_1995 matn.txt
Özbekiston Respublikasi
maʼno https://shahar.uz
$ akademtranslit validate --orthography latin_1995 matn.txt
matn.txt:2:1: mark-form: ma'no -> maʼno
```

`akademtranslit document maqola.docx maqola-2026.docx` converts a document. The other
commands are `report`, `normalize`, `hyphenate`, `mend` and `texts`:
[command-line.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/command-line.md).

## JavaScript

[`js/`](https://github.com/AkademTech/akademtranslit/blob/main/js/README.md) holds a port of the library to JavaScript: ES modules
with no dependencies, the same files in Node and in a browser. It reproduces
the golden vectors of the same release byte for byte
(`js/test/golden.test.js`, run in CI). It is not on npm; its README says how
to use it from a clone of this repository. It has everything but the
spelling suggestions, which are Python only.

```js
import { convert, normalize, toCyrillic } from "./akademtranslit/js/src/index.js";

convert("Тошкент давлат университети"); // "Toşkent davlat universiteti"
toCyrillic("Oʻzbekiston Respublikasi"); // "Ўзбекистон Республикаси"
normalize("Шошимова"); // "shoshimova"
```

The [table of stems](https://github.com/AkademTech/akademtranslit/blob/main/docs/table-of-stems.md) is a module of its
own in the port, `akademtranslit/lexicon`, which the main module does not
load: pages that never write Cyrillic do not carry its 25 KB (gzipped).
Passed as an option, `toCyrillic(text, { lexicon })`, it gives the Python
library's default output byte for byte; without it, the port gives what
Python gives with `lexicon=False`.

Documents are a module of their own too, `akademtranslit/documents`
(0.11.0), 58 KB (gzipped) beside the main module, and so are the forms of a
word, `akademtranslit/forms` (0.12.0), 7 KB, and the mending of a text,
`akademtranslit/mend` (0.18.0), 17 KB. The main module loads none of them.

## Guarantees in brief

- **1995 ↔ 2026 is lossless** for text in canonical form: it comes back as it was.
- **Protected spans come out byte for byte**, for every source and target.
- **Cyrillic ↔ Latin is measured** on the 105,832 word forms that lex.uz writes in both
  scripts: 99.65 % as lex.uz has them from Cyrillic to the 1995 alphabet, 98.93 % from it
  to Cyrillic. Cyrillic has letters that Latin does not show, so this way back cannot be
  lossless.
- **The output is sealed.** `golden/` holds the output of each release, and the changelog
  lists every change to it. `normalize` does not change in a patch release.
- **Nothing leaves the computer.** The library does not use the network, and stores nothing.
- **Official spelling rules for the 2026 alphabet have not been adopted yet** (December
  2026). Until they are, the 1995 rules are applied with the four letters replaced.

The guarantees in full, and what the library does where the letters do not tell:
[limits.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/limits.md).

## Documentation

| Page | What is in it |
| --- | --- |
| [api.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/api.md) | every public name, in Python and JavaScript, with its signature |
| [converting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/converting.md) | sources and targets, mixed text, detection, language tags, migration, apostrophes |
| [protecting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/protecting.md) | what stays as it is: URLs, code, terms, abbreviations, codes; units of measurement |
| [passages.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/passages.md) | Russian and English in an Uzbek text |
| [names.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/names.md) | the names of people; ASCII for logins |
| [search-key.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/search-key.md) | the search key and sorting |
| [documents.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/documents.md) | DOCX, PPTX, XLSX, ODT, ODP, ODS, EPUB, HTML, SRT, WebVTT, PO, JSON |
| [mend.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/mend.md) | text copied from a PDF |
| [validating.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/validating.md) | checking a text; how sure a conversion is |
| [word-forms.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/word-forms.md) | the word a form belongs to |
| [spelling.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/spelling.md) | spelling suggestions from your list of words |
| [hyphenation.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/hyphenation.md) | syllables and soft hyphens; patterns for TeX and LibreOffice |
| [command-line.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/command-line.md) | the command, its options and exit codes |
| [orthographies.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/orthographies.md) | the alphabets, the rules, dates, Roman numerals, the two marks |
| [table-of-stems.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/table-of-stems.md) | loanwords and names that no rule can tell, and the measurements |
| [limits.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/limits.md) | guarantees, known limitations, `RULES_VERSION` |
| [development.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/development.md) | tests, golden vectors, release files, versioning |
| [architecture.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/architecture.md) | how the package is put together |

[CHANGELOG.md](https://github.com/AkademTech/akademtranslit/blob/main/CHANGELOG.md) lists every change. To
take part, see [CONTRIBUTING.md](https://github.com/AkademTech/akademtranslit/blob/main/CONTRIBUTING.md);
this project follows a
[code of conduct](https://github.com/AkademTech/akademtranslit/blob/main/CODE_OF_CONDUCT.md).

## Security and privacy

See [SECURITY.md](https://github.com/AkademTech/akademtranslit/blob/main/SECURITY.md). The library does not use the network and
stores nothing; see [PRIVACY.md](https://github.com/AkademTech/akademtranslit/blob/main/PRIVACY.md).

## License

MIT — see [LICENSE](https://github.com/AkademTech/akademtranslit/blob/main/LICENSE).

The files in `cldr/transforms/`, `cldr/collation/` and `cldr/reference/` are
Unicode CLDR data or derived from it, under the Unicode License v3 (see
[cldr/LICENSE](https://github.com/AkademTech/akademtranslit/blob/main/cldr/LICENSE)). They are not part of the Python package.

## Who

AkademTranslit is owned and maintained by AKADEMTECH MChJ, a limited
liability company registered in Uzbekistan
([akademtech.org](https://akademtech.org)). Contact: contact@akademtech.org.

## Where the sections of this page went

Until 0.18.0 this page was the whole documentation. For a link to one of its sections:

| Section | Now |
| --- | --- |
| Convert between the three orthographies | [converting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/converting.md#convert-between-the-three-orthographies) |
| Text in more than one orthography | [converting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/converting.md#text-in-more-than-one-orthography) |
| Protect URLs, code and names | [protecting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/protecting.md) |
| Name the orthography with a language tag | [converting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/converting.md#name-the-orthography-with-a-language-tag) |
| Migrate an existing corpus to the 2026 alphabet | [converting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/converting.md#migrate-an-existing-corpus-to-the-2026-alphabet) |
| The names of people | [names.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/names.md#the-name-in-a-field) |
| ASCII for names and logins | [names.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/names.md#ascii-for-names-and-logins) |
| Build a cross-script search key | [search-key.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/search-key.md#build-a-cross-script-search-key) |
| Sort in alphabetical order | [search-key.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/search-key.md#sort-in-alphabetical-order) |
| Put the apostrophes in one form | [converting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/converting.md#put-the-apostrophes-in-one-form) |
| Mend a text copied from a PDF | [mend.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/mend.md) |
| Detect what you were handed | [converting.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/converting.md#detect-what-you-were-handed) |
| Russian passages; English passages | [passages.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/passages.md) |
| Documents, with its sections | [documents.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/documents.md) |
| Check a text; See how sure a conversion is | [validating.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/validating.md) |
| Find the word a form belongs to | [word-forms.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/word-forms.md) |
| Divide words at the end of a line | [hyphenation.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/hyphenation.md) |
| Suggest spellings | [spelling.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/spelling.md) |
| Supported orthographies | [orthographies.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/orthographies.md) |
| Context-dependent rules | [orthographies.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/orthographies.md#context-dependent-rules) |
| Two spellings from the official dictionary | [orthographies.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/orthographies.md#two-spellings-from-the-official-dictionary) |
| Words the letters cannot tell: the table of stems | [table-of-stems.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/table-of-stems.md) |
| Dates and month names | [orthographies.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/orthographies.md#dates-and-month-names) |
| Roman numerals | [orthographies.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/orthographies.md#roman-numerals) |
| The two modifier marks | [orthographies.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/orthographies.md#the-two-modifier-marks) |
| Guarantees, and their limits | [limits.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/limits.md#guarantees-and-their-limits) |
| Known limitations | [limits.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/limits.md#known-limitations) |
| Golden vectors; Release files; Versioning; Development | [development.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/development.md) |

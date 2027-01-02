# akademtranslit for JavaScript

The JavaScript port of [akademtranslit](https://github.com/AkademTech/akademtranslit), the Python library for
Uzbek in its three orthographies: Cyrillic, the 1995 Latin alphabet and the
2026 Latin alphabet (Law No. O'RQ-1184). ES modules, no dependencies, the same
files in Node and in a browser.

Version 0.19.0, the same as the Python library, without its spelling
suggestions (Python only); its `russian_spans` and `convert_detailed`,
Python only in 0.8.0, are ported since 0.9.0.

## What is measured

Every number below is the output of a test in this directory, run on Node
24.16 against the Python library at the same commit.

| Check | Result |
| --- | --- |
| `golden/golden-0.19.0.json`, every input and every field, `russian_spans`, `convert_detailed_to_*` and `mend` too, with the table of stems (`test/golden.test.js`) | 64,845 / 64,845 values (45 fields x 1,441 inputs) |
| the same file, `tags` and `scripts` sections | 57 / 57 and 6 / 6 |
| `migrationReport`, with and without `protect`, on every golden input (`test/migration.test.js`) | 2,882 / 2,882 |
| calls the golden file does not make (`protect: false`, terms, terms in any case, the strip options, `homoglyphSpans`, Python's `lexicon=False`, the port's default, `validateCounts` and `validate` with `codes`, and `convertDetailed` in full -- `start`, `end`, `alternatives` -- with the defaults and with every option changed, `skipRussian`, `englishSpans` and `skipEnglish`) on every golden input | 53,317 / 53,317 |
| the table of stems (`src/lexicon.js`): the entries, the prefixes and the official names of the Python library's `lexicon_data.py`, line for line (`test/lexicon.test.js`) | equal |
| 78 inputs made for the places where JavaScript differs from Python, through all of the above, and 85 calls with wrong or edge-case arguments, most of which raise | all equal |
| `str.isalpha`, `isupper`, `isspace`, `isalnum`, `re`'s `\w`, `\d`, `\s`, `unicodedata.combining`, case mappings, NFC, NFKC, NFKD, on all 1,114,112 code points (`test/traps.test.js`) | equal wherever Python 3.12's Unicode 15.0 has a character, except the case of four letters (see below) |
| `russianSpans` and `toLatin(..., { skipRussian: true })` on the 100 sentences of `evaluation/russian-2026-12/` (`test/changes-0.9.0.test.js`) | 200 / 200 |
| `convertDetailed`: the results join to `convert`, the sources to the text (in code points), on every golden and trap input, in every direction, with the options (`test/changes-0.9.0.test.js`) | 49,782 calls, all |
| the four kinds of input on which 0.3.0 took quadratic time: the new code against the 0.3.0 code on 20,000 random inputs each, and six long inputs timed, each at two lengths (`test/linear.test.js`) | the same results; twice the length takes less than three times as long |
| the rules of 0.3.2 (Roman numerals, month names, dates, a word-final ц, `toAscii` and U+2011), with the tables of `tests/test_changes_0_3_2.py` (`test/changes-0.3.2.test.js`) | all equal |
| the rules of 0.4.0 (`е-` and the possessive of `mavqe`), with the tables of `tests/test_changes_0_4_0.py` (`test/changes-0.4.0.test.js`) | all equal |
| the changes of 0.4.1 (`ts` before `-simon` and `-siz`, the shorter stems and the medical stems of the table, five words after a Roman numeral, `.int`), with the tables of `tests/test_changes_0_4_1.py`, and every medical stem of `evaluation/medical-2026-12/` (`test/changes-0.4.1.test.js`) | all equal |
| the changes of 0.5.0 (the review of the table and the first parts of compounds, a suffix after a token that ends in a digit or two capitals or after a term, a Roman numeral of `I`, `V` and `X` with a suffix, words with a letter Uzbek does not have (`c`, `w`, `ó`...), `caseInsensitive`), with the tables of `tests/test_changes_0_5_0.py`, and every row of `evaluation/lexicon-review-2026-12/` (`test/changes-0.5.0.test.js`) | all equal |
| the fixes of 0.5.1 (a term does not start after a letter and a mark; with `caseInsensitive` a suffix follows a term only in its own case), with the tables of `tests/test_changes_0_5_1.py` (`test/changes-0.5.1.test.js`) | all equal |
| the change of 0.6.0 (`sortKey`: the tutuq belgisi after the last letter in both Latin orthographies), with the tables of `tests/test_changes_0_6_0.py` (`test/changes-0.6.0.test.js`) | all equal |
| the fixes of 0.6.1 (the quote marks around a word; two marks after `o` or `g` in one word; the capital of an initial-capital word at its first letter with case), with the tables of `tests/test_changes_0_6_1.py` (`test/changes-0.6.1.test.js`) | all equal |
| the additions of 0.7.0 (`validate` with `codes`, `validateCounts`), with the tables of `tests/test_changes_0_7_0.py`, and both on the 1,276 golden inputs of 0.7.0 against `golden/golden-0.6.1.json` (`test/changes-0.7.0.test.js`) | all equal |
| the changes of 0.8.0 (the quote that closes a word after `o` or `g`; the official names of the table; the option `fold`), with the tables of `tests/test_changes_0_8_0.py`, and the classifier check of `evaluation/places-2026-12/` (`test/changes-0.8.0.test.js`) | all equal |
| the changes of 0.9.0 (20 more official names, found in `latin_2026` as it writes them; in Cyrillic, a closing `ʻ` or `ʼ` written by the mark that opens the word; a quote that pairs with its closing mark on its line; from `latin_1995`, a word with a letter the 1995 alphabet has not, foreign; the option `dates`; `russianSpans`, `skipRussian` and `convertDetailed`, with the tables of `tests/test_changes_0_8_0.py` for them), with the tables of `tests/test_changes_0_9_0.py`, and the classifier check of `evaluation/places-2026-12/`, 245 same (`test/changes-0.9.0.test.js`) | all equal |
| the changes of 0.10.0 (`normalize` folds the letters Uzbek does not have to ASCII and drops the signs of romanization; `validate` on `İ`), with the tables of `tests/test_changes_0_10_0.py`, the 510 Latin letters and 128 table letters as a property, and the key of each letter of eight blocks against Python's (`test/changes-0.10.0.test.js`) | all equal |
| the additions of 0.11.0 for text (`englishSpans`, `skipEnglish`), with the tables of `tests/test_changes_0_11_0.py`, and the 170 texts of `evaluation/english-2026-12/` (`test/changes-0.11.0.test.js`) | all equal |
| the changes of 0.12.0 for text (the technical abbreviations and names that stay in every direction; `foldHomoglyphs` and `validate` on `PDFга`; `toAscii`; network paths; the names that `englishSpans` finds; `convertName`), with the tables of `tests/test_changes_0_12_0.py` and `tests/test_names.py` (`test/changes-0.12.0.test.js`, `test/names.test.js`) | all equal |
| the change of 0.13.0 in `validate` (the capitals that lower case loses, `ẞ ǅ ǈ ǋ ǲ`), with the tables of `tests/test_changes_0_13_0.py` (`test/changes-0.13.0.test.js`) | all equal |
| the change of 0.14.0 in the table (the loanwords, and the words that stay), with the tables of `tests/test_changes_0_14_0.py` (`test/changes-0.14.0.test.js`) | all equal |
| the changes of 0.15.0 for text (the names of places and people, in `convert` with the table and in `convertName`; the misspelt loanwords of the table; a double `ц`), with the tables of `tests/test_changes_0_15_0.py` (`test/changes-0.15.0.test.js`) | all equal |
| the changes of 0.16.0 for text (the abbreviations of Uzbek in every direction, `DXX` and `MXX`, `TS` in a short word in capitals, the mark before a suffix; the new stems of the table; `-soz`, `ketsaydi`, `yigitsan` and other suffixes after a `t`; what `stems` reads and does not read; a Russian word in an Uzbek sentence, with the 335 sentences of `evaluation/russian-2026-12/one-word.tsv`), with the tables of `tests/test_changes_0_16_0.py` (`test/changes-0.16.0.test.js`) | all equal |
| the changes of 0.17.0 for text (the roots of scientific terms, with the 462 terms of `evaluation/terms-2026-12/terms.tsv`; the wish of a verb and more of what closes a form in `stems`; `ketsaydinglar`, `tijoratsaroy` and other words in which a `t` and an `s` meet; five more abbreviations), with the tables of `tests/test_changes_0_17_0.py` (`test/changes-0.17.0.test.js`) | all equal |
| the changes of 0.17.1 in the table (the names of cells in `-sit`; the loanwords with `s` for `z`, with the 155 words of `evaluation/misspellings-2026-12/sz.tsv`; a root, a stem and a name before a particle or a verb made with `-la-`), with the tables of `tests/test_changes_0_17_1.py` (`test/changes-0.17.1.test.js`) | all equal |
| the changes of 0.18.0 for text (the terms in `-oz` and `-oza` with `s`, with the 97 words of `evaluation/misspellings-2026-12/oz.tsv`; `aytingki` in `stems`; the single English words that `skipEnglish` keeps, with the 100 sentences of `evaluation/english-2026-12/`; codes, units and names with `Ц`), with the tables of `tests/test_changes_0_18_0.py`, `tests/english_samples.py` and `tests/code_samples.py` (`test/changes-0.18.0.test.js`) | all equal |
| the changes of 0.19.0 for text (what stays in Latin, and the suffix after it; the units of measurement; a word in `-ni` in `stems`, on the 14,688 forms of 204 words; the eight known limits that are no more), with the tables of `tests/test_changes_0_19_0.py`, `tests/kept_samples.py` and `tests/limit_samples.py` (`test/changes-0.19.0.test.js`) | all equal |
| `mend` and `mendDetailed` (0.18.0) on 2,318 texts, damaged, whole and made at random (`tests/mend_samples.py`, `evaluation/mend-2026-12/`), each with and without `lines` and `words`; and the closed lists of the rules (`test/mend.test.js`) | all equal |
| `convertName` (0.12.0; the `ь` of Russian names, 0.13.0) on the names of `tests/name_samples.py`, in three cases, with endings, in both Latin alphabets and in Cyrillic (`test/names.test.js`) | all equal |
| `syllables` and `hyphenate` (0.13.0) on the words and texts of `tests/hyphenation_samples.py` and every 60th word of `evaluation/lexuz-2026-12/`, in the three orthographies (`test/hyphenation.test.js`) | all equal |
| `convertDocument` on 119 documents, workbooks and books (`tests/document_samples.py`, `mend_documents.py`, `workbook_samples.py`, `program_workbooks.py`, `page_samples.py`), 99 converted and 20 refused, and on 103 text files (`page_samples.py`, `text_samples.py`, `mend_documents.py`), 78 and 25, 20 of them all with `mend: true`: every part, unpacked, the report and the errors as Python's; and the golden inputs in a DOCX, a workbook and a page, cut at random places, against `convert` (`test/documents.test.js`) | all equal |
| `documentTexts` and `replaceInDocument` (0.14.0) on the same documents and files, with two of every three words of each replaced (`test/documents.test.js`) | all equal |
| what is a word in a formula (0.18.0): 7,686 words, in a formula and in an index, with and without spaces around them, to Cyrillic and to Latin (`test/documents.test.js`) | all equal |
| the JavaScript examples in the library's README and in `docs/` (`test/readme.test.js`) | all give what the page says |

The golden test compares values as JSON: a Python tuple is an array, `None`
is `null`, and order counts. The golden files are checked against
`golden/SHA256SUMS` first.

## Use

The port is not published to npm, so it is used from a clone of the
repository. The module is `js/src/index.js`, and it needs nothing else:

```sh
git clone https://github.com/AkademTech/akademtranslit.git
```

```js
// from a script next to the clone; any path to js/src/index.js will do
import { convert, normalize, toCyrillic, toLatin, validate, validateCounts } from "./akademtranslit/js/src/index.js";

toLatin("Тошкент давлат университети");               // "Toşkent davlat universiteti"
toLatin("Тошкент давлат университети", "latin_1995"); // "Toshkent davlat universiteti"
toCyrillic("Oʻzbekiston Respublikasi");                // "Ўзбекистон Республикаси"
convert("Gʻafurov", "latin_1995", "latin_2026");       // "Ğafurov"
normalize("Şoşimova") === normalize("Шошимова");      // true

convert("Manba: https://shahar.uz", "auto", "cyrillic");           // "Манба: https://shahar.uz"
convert("https://shahar.uz", "auto", "cyrillic", { protect: false }); // "ҳттпс://шаҳар.уз"

validate("Toshkent shahri", "latin_2026");
// [[0, 8, "digraph", "Toşkent"], [9, 15, "digraph", "şahri"]]
validateCounts("Oʻzbekiston va Toshkent shahri", "latin_2026", { codes: ["digraph", "mark-form"] });
// { digraph: 2 }
```

`syllables` and `hyphenate` (0.13.0) divide words at the end of a line. A
browser shows a soft hyphen only where it breaks the line:

```js
import { convert, hyphenate, syllables } from "./akademtranslit/js/src/index.js";

syllables("maktab"); // ["mak", "tab"]
syllables("taklif"); // null: the letters do not tell
hyphenate("Maktabimizda", "-"); // "Mak-ta-bi-miz-da"
element.textContent = hyphenate(convert("Мактабимизда янги дафтарлар бор.")); // convert first
```

A reader who copies such a text copies the soft hyphens too, so keep the text
itself elsewhere if it is to be searched or converted. See
[docs/hyphenation.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/hyphenation.md).

In a browser, serve `js/src/` with the page and import the same file from a
module script or a module Worker (see "Browsers" below).

### The table of stems

The Python library writes Cyrillic with a table of 2,011 stems that the
letters cannot tell (`obyekt` → объект, `avtomobil` → автомобиль; since 0.14.0
`budjet` → бюджет, `neft` → нефть), with
the first parts of 49 compound words (`fotoobyektiv` → фотообъектив) and,
since 0.8.0, with official foreign names, 25 since 0.14.0 (`Botsvana` →
Ботсвана, `Polsha` → Польша), and since 0.15.0 with names of places and
people, now 101 (`Irkutsk` → Иркутск), which `convertName` has without the
table, and since 0.17.0 with the roots of scientific terms (`intraserebral` →
интрацеребрал, `reinfeksiya` → реинфекция); see
[docs/table-of-stems.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/table-of-stems.md).
Here the table is a module of its own, `src/lexicon.js`
(`akademtranslit/lexicon` in `package.json`), which `index.js` does not
import: 79 KB, 25 KB gzipped, loaded only by the pages that write Cyrillic.
Pass it to `convert`, `toCyrillic`, `validate` and `validateCounts`:

```js
import { lexicon } from "./akademtranslit/js/src/lexicon.js";
// or, when a page needs it: const { lexicon } = await import("./akademtranslit/js/src/lexicon.js");

toCyrillic("obyektlar va kompyuterlar", { lexicon }); // "объектлар ва компьютерлар"
toCyrillic("obyektlar va kompyuterlar");              // "обектлар ва компютерлар"
convert("Avtomobil", "latin_2026", "cyrillic", { lexicon }); // "Автомобиль"
```

With the table, the port gives the Python library's default output byte for
byte; without it, what Python gives with `lexicon=False`. `lexicon: true` is a
`TypeError` that says where the table is: the port cannot load it on the
spot.

### Documents

DOCX, PPTX, ODT and ODP (0.11.0), XLSX, ODS, EPUB, HTML, SRT, WebVTT, PO
and JSON (0.12.0) are converted by a module of their own,
`src/documents.js` (`akademtranslit/documents` in `package.json`), which
`index.js` does not import. It shares most of its files with the main module;
those only it needs are 58 KB gzipped.

```js
import { convertDocument, documentFormat } from "./akademtranslit/js/src/documents.js";
import { lexicon } from "./akademtranslit/js/src/lexicon.js";

const bytes = new Uint8Array(await file.arrayBuffer()); // a File of an <input type="file">
await documentFormat(bytes); // "docx"
const { data, report } = await convertDocument(bytes, "auto", "cyrillic", { lexicon });
// data: a Uint8Array, the document in Cyrillic; report: { format, parts, paragraphs, words, changed, ambiguous, warnings }
```

What it converts and what it does not, the warnings and the errors are those
of Python's `convert_document`: see
[docs/documents.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/documents.md). The document
is converted where the code runs; it is not sent anywhere.

`documentTexts` gives the paragraphs of a document, and `replaceInDocument`
writes one word for another in it (0.14.0; Python's `document_texts` and
`replace_in_document`):

```js
import { documentTexts, replaceInDocument } from "./akademtranslit/js/src/documents.js";

await documentTexts(bytes); // ["Yangi reja", "Kelgusi xafta, xaftalik reja"]
const { data, report } = await replaceInDocument(bytes, { xafta: "hafta" });
// report: { format, parts, paragraphs, words, changed, replaced: { xafta: 1 }, warnings }
```

Their options are `format` and `maxUnpacked`. The words are a plain object, not
a `Map`; a value that is not a string is a `TypeError`, an empty one a
`RangeError`. Which apostrophe the file has does not matter: `oʻquvchi` is found
in `o'quvchi` and `o‘quvchi`, and `replaced` counts the two apart (0.15.0).

- All these functions give a promise, since the ZIP file is unpacked and packed
  with the `DecompressionStream` and `CompressionStream` of the platform.
  They have to know the format `"deflate-raw"`, so `engines` asks for Node
  20.12 or later. CI runs the tests on Node 20.12 and 24 (since 0.12.0), and
  not in a browser.
- To keep the name of a company or a product as it is, name it, as in
  `convert`: `convertDocument(bytes, "auto", "cyrillic", { lexicon, protect:
  new Protect({ terms: ["AKADEMTECH"] }) })`, with `Protect` from
  `src/index.js`. Its suffix is converted.
- `data` is a `Uint8Array` (a `Buffer` is one). It is copied at the start, so
  it may change while the promise is pending.
- The options are those of `convert`, with `skipEnglish` `true` unless given,
  and `maxUnpacked`, the most bytes the document may have unpacked (512 MiB
  unless given). Give a smaller one in a browser if memory is short.
- `mend: true` (0.18.0) mends each paragraph first, for a document made from a PDF, and
  `report.mended` counts the places. The module `mend.js` is loaded with `import()` then,
  and only then. A service worker has no `import()`: bundle the modules into one file
  there.
- The words in the formulas of Word and PowerPoint are converted too (0.18.0), and
  variables and functions stay. In a workbook so is what a formula gives,
  `IF(A1>5,"Кўп","Кам")`, and the text in quotes of the format of a number.
- A text file is read when `format` says what it is (0.12.0): `convertDocument(
  bytes, "auto", "latin_2026", { format: "html" })`, or `"srt"`, `"vtt"`, `"po"`,
  `"json"`. It takes the bytes of a file, not a page that is open in the
  browser.
- A file that cannot be converted rejects with a `DocumentError`, a
  `RangeError` with a `code`.
- The converted parts are those of Python byte for byte once unpacked; the
  packed bytes of a part that changed may differ, as they do between two
  versions of zlib.

### Word forms

`stems` and `isForm` (0.12.0) are a module of their own,
`src/forms.js` (`akademtranslit/forms` in `package.json`), which `index.js`
does not import. The list is yours: a `Set`, a `Map` or anything with `has()`.

```js
import { isForm, stems } from "./akademtranslit/js/src/forms.js";

stems("vazirligining", new Set(["vazirlik"])); // ["vazirlik"]
stems("bordik", new Set(["bormoq"])); // ["bormoq"]: a verb is in the list as its -moq word
stems("borolmadi", new Set(["bormoq"])); // ["bormoq"] (0.13.0)
stems("bordingizlar", new Set(["bormoq"])); // ["bormoq"] (0.14.0)
stems("ekanligi", new Set(["emoq"])); // ["emoq"]: edi, ekan, emish, emas, esa (0.15.0)
stems("DNKga", new Set(["dnk"])); // ["dnk"], as "DNKka" is (0.15.0)
stems("PQda", new Set(["pq"])); // ["pq"], and "pqda" is not (0.16.0)
stems("borgim", new Set(["bor", "bormoq"])); // ["bormoq"]: only a verb has the wish (0.17.0)
stems("aqlli", new Set(["aql"]), { derived: true }); // ["aql"]
isForm("shahrimizda", "shahar"); // true
```

The results are those of Python's `stems` and `is_form`: see
[docs/word-forms.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/word-forms.md).

### Text copied from a PDF

`mend` and `mendDetailed` (0.18.0) are a module of their own, `src/mend.js`
(`akademtranslit/mend` in `package.json`), which `index.js` does not import: 50 KB, 17 KB
gzipped beside the main module. Mend first, then convert:

```js
import { convert } from "./akademtranslit/js/src/index.js";
import { mend, mendDetailed } from "./akademtranslit/js/src/mend.js";

const text = "O ‘zbekiston bo ‘yicha ma ’lumot";
mend(text); // "Oʻzbekiston boʻyicha maʼlumot"
convert(mend(text), "auto", "cyrillic"); // "Ўзбекистон бўйича маълумот"
mend("Suv kecha-\nkunduz oqdi, ish-\nlar bitdi."); // "Suv kecha-kunduz oqdi, ishlar bitdi."
mend("Bu tad- qiqot yangi.", { words: new Set(["tadqiqot"]) }); // "Bu tadqiqot yangi."
mend(pasted, { lines: true }); // the lines of each paragraph joined, too
mendDetailed("bo ‘yicha"); // [Mended { start: 1, end: 4, old: "o ‘", new: "oʻ", kind: "mark" }]
```

`words` is a function, or anything with `has()`. `start` and `end` count code points, as
Python's do. The results are those of Python's `mend` and `mend_detailed`: see
[docs/mend.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/mend.md) for what is mended and what is left.

What each function does is documented once, in the Python library's
docstrings and its [pages](https://github.com/AkademTech/akademtranslit#documentation); the port does the same.

## The API, from Python

The exports are Python's `__all__`, but the spelling suggestions
(`WordList`, `Suggestion`, `Change`, `suggest_spelling`, `apply_spelling` of
0.5.0; `Budget`, `suggest_near`, `cyrillic_spelling` of 0.14.0), which are
Python only, and what is in a module of its own (`stems`, `is_form`; `Mended`, `mend`,
`mend_detailed`), and nothing else (`test/api.test.js`):

- functions in camelCase: `convert`, `convertDetailed`, `convertName`, `toCyrillic`,
  `toLatin`, `toAscii`, `normalize`, `normalizeApostrophes`,
  `detectScript`, `scriptClass`, `scriptSpans`, `segments`, `isCyrillic`,
  `cyrillicLanguage`, `russianSpans`, `englishSpans`, `foldCyrillic`, `foldHomoglyphs`,
  `homoglyphSpans`, `syllables`, `hyphenate`, `sortKey`, `validate`, `validateCounts`,
  `migrationReport`, `scriptForTag`, `tagForScript`;
- constants as they are: `RULES_VERSION`, `CYRILLIC`, `LATIN_1995`,
  `LATIN_2026`, `SCRIPTS`, the three `*_ALPHABET`s, `TURNED_COMMA`, `TUTUQ`,
  `REFORM_PAIRS`, `REASONS`, and the classes `Protect` and `Word`;
  `__version__` is `VERSION`.

`convertDetailed` gives frozen `Word` objects, `{ start, end, source,
result, confidence, reasons, alternatives }`, where Python gives named
tuples; `start` and `end` count code points, as Python's indices do, and so
do the pairs of `russianSpans` and `englishSpans` (`text.slice` counts UTF-16 units: use
`Array.from(text).slice(start, end)`).

Positional arguments come in Python's order, with Python's defaults.
Python's keyword-only arguments go in a last options object, in camelCase.
One default differs: Python's `lexicon=True` is the table itself here, and
leaving it out is Python's `lexicon=False` (see "The table of stems"):

```js
convert(text, source = "auto", target = "latin_2026", { protect = true, lexicon, fold = false, skipRussian = false, skipEnglish = false, dates = true } = {})
convertDetailed(text, source = "auto", target = "latin_2026", { protect, lexicon, fold, skipRussian, skipEnglish, dates })
convertName(name, source = "auto", target = "latin_2026")   // 0.12.0, no options
toLatin(text, variant = "latin_2026", { protect, fold, skipRussian, skipEnglish, dates })
toCyrillic(text, { protect, lexicon, fold, skipEnglish, dates })
russianSpans(text)
englishSpans(text)
syllables(word)                         // 0.13.0
hyphenate(text, mark = "\u00ad", { protect })
normalizeApostrophes(text, style = "unicode", { stripInvisible = false, stripStress = false })
validate(text, orthography, { protect, lexicon, codes })
validateCounts(text, orthography, { protect, lexicon, codes })
migrationReport(text, { protect, skipEnglish })
segments(text, protect = true)          // positional, as in Python
sortKey(text, orthography)              // orthography is required
new Protect({ urls, emails, dois, placeholders, markup, paths, tokens, terms, caseInsensitive })
```

Values are Python's: `"cyrillic"`, `"latin_1995"`, `"latin_2026"`, `"auto"`,
and BCP 47 tags such as `"uz-Cyrl"` and `"uz-Latn-2026"`.

### Errors

| Python | JavaScript |
| --- | --- |
| `ValueError` | `RangeError` |
| `TypeError` | `TypeError` |

The port also throws `TypeError` for text that is not a string, for an
unknown option and for options that are not an object (Python: an unexpected
keyword argument), and for a missing required argument. The same table is in
`src/index.d.ts`.

### Where the result has another shape

- `scriptForTag(tag)` returns `{ script, warning }`. Python returns the
  orthography and emits a `FutureWarning` for `"uz"` and `"uz-Latn"`; here
  `warning` is `"FutureWarning"` for those and `null` otherwise, and nothing
  is written to the console. This is the shape the golden file records. The
  functions that take an orthography read those two tags silently.
- `codes` (0.7.0), Python's list, tuple, set or frozenset of codes, is an
  array or a `Set`; `null` or left out is Python's `None`, every code.
  `validateCounts()` returns a plain object, code -> number, with its keys
  in Python's order, the order of the codes.
- `migrationReport()` returns an object with Python's keys in Python's order:
  `words`, `changed`, `protected`, `round_trip`, `rules_version`, `check`,
  `result`.
- `sortKey()` returns `[weights, text]`, arrays for Python's tuples. To sort,
  compare the weights element by element (a prefix first), then the text.
- `Protect` is built with `new` and compared with `equals()`; it is frozen.
- Indices (`validate`, `homoglyphSpans`, `migrationReport().check`) count
  code points, as Python's do: in `"😀 Toshkent"` the word starts at 2, not 3.

### Known limitations

The port has the library's: see
[docs/limits.md](https://github.com/AkademTech/akademtranslit/blob/main/docs/limits.md#known-limitations).

## Unicode versions

Python 3.12 uses Unicode 15.0; Node 24.16 uses Unicode 17.0 (ICU 78.3). The
port does not pin either. Measured over every code point, the two disagree
only on code points that Unicode 15.0 leaves unassigned, and on the case of
four letters that got a capital later: ƛ U+019B, ɤ U+0264, ꟓ U+A7D3 and ꟕ
U+A7D5 (`toUpperCase()` gives a capital; Python 3.12 does not).

`src/unicode.js` holds Python's character classes as JavaScript sees them
(`re`'s `\w` is `[\p{L}\p{N}_]`, its `[^\W\d_]` is `[\p{L}\p{Nl}\p{No}]`,
`str.isspace()` is 29 code points, `re.IGNORECASE` also matches `İ ı ſ K`),
each with a comment and a test. Terms in any case (`caseInsensitive`) use
the RegExp flags `i` and `u` and spell out the letters where Python's
`re.IGNORECASE` and the flags differ: `i`, `I`, `İ` and `ı` are one letter.

## Browsers

`src/` has only relative `.js` imports and no Node built-ins
(`test/api.test.js` checks it), so it runs as is in a module Worker. It needs
RegExp lookbehind and `\p{…}`, `Array.prototype.at`, private class fields and
`??=`: Chrome 92, Firefox 90, Safari 16.4 or later. (Until 0.13.0 this said Chrome
85 and Firefox 78, which was too low.) Documents need more (see
"Documents" above).

## Speed

`convert` from Cyrillic to `latin_2026`, median of three runs on an Apple
Silicon Mac, Node 24.16 and Python 3.12.13, on the same text:

| Characters | JavaScript | Python |
| ---: | ---: | ---: |
| 10,000 | 0.015 s | 0.009 s |
| 100,000 | 0.060 s | 0.080 s |
| 1,000,000 | 0.544 s | 0.846 s |

A DOCX of 100,000 words, best of three runs, takes 0.5 to 0.9 s in JavaScript
and 1.2 to 2.7 s in Python (0.12.0), the most to Cyrillic with the table of
stems. From Cyrillic to `latin_2026`, a page of 1,000,000 characters takes 0.5 s
in JavaScript and 1.4 s in Python, and a workbook of 100,000 cells, each with
two words of its own, 1.7 s in JavaScript.

## Tests

```sh
node --test test/             # in js/; npm test runs the same
```

The fixtures in `test/fixtures/` are made from the Python library, never by
hand:

```sh
.venv/bin/python js/tools/make-fixtures.py           # from the repository root
.venv/bin/python js/tools/make-fixtures.py --check
```

CI runs the check before the tests, with Python 3.12 (any 3.12.x).
`unicode-15.0.0.json` records the minor version of the Python that made it,
3.12, whose Unicode data the fixtures depend on: make the fixtures with a
3.12.x, or change the version in `.github/workflows/ci.yml` with them.

## License

MIT, as the Python library; see [LICENSE](https://github.com/AkademTech/akademtranslit/blob/main/js/LICENSE).

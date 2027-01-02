# Documents

`akademtranslit.documents` (0.11.0) converts the text of a document (DOCX,
PPTX, ODT, ODP) or, since 0.12.0, of a workbook (XLSX, ODS), a book (EPUB), a
web page (HTML), subtitles (SRT, WebVTT) or a file of translations (PO, JSON),
and leaves its format as it is. It takes the bytes of a file and returns bytes:

```python
from pathlib import Path
from akademtranslit.documents import convert_document

result = convert_document(Path("maqola.docx").read_bytes(), target="latin_2026")
Path("maqola-2026.docx").write_bytes(result.data)
print(result.report)
```

```text
{'format': 'docx', 'parts': ['word/document.xml'], 'paragraphs': 3, 'words': 18, 'changed': 8, 'ambiguous': {}, 'warnings': []}
```

- [What is converted, and what is not](#what-is-converted-and-what-is-not)
- [The report, the warnings and the errors](#the-report-the-warnings-and-the-errors)
- [Limits to know](#limits-to-know)
- [Formulas](#formulas)
- [Workbooks](#workbooks)
- [Books and web pages](#books-and-web-pages)
- [Subtitles and translations](#subtitles-and-translations)
- [The texts of a document, and words in them](#the-texts-of-a-document-and-words-in-them)

`import akademtranslit` does not load the module. The arguments are those of
`convert`, and hold for each paragraph; one default differs: `skip_english`
is `True`, since the abstract and the references of a paper are often in
English; since 0.18.0 it keeps single English words too (see
[passages.md](passages.md#english-passages)). On the command line it
is `akademtranslit document IN OUT` (see [command-line.md](command-line.md)).

`mend=True` (0.18.0) mends each paragraph before it is converted, for a document made
from a PDF (see [mend.md](mend.md)): the marks, and the words that a line
break inside a paragraph divides. `result.report` then has `mended`, the number of
places. A word divided between two paragraphs is not put together.

A word processor cuts a word into pieces wherever its format changes
(`Тош` in bold, `кент` not), so a paragraph is converted whole and each word
is given back to the pieces it came from. What changes in the XML is the
texts, the attributes that hold text (the alternative text of a picture, the
title and the description of a table) and the script of the Uzbek language
tags; the rest does not, byte for byte, and a part of the file with no change
keeps its compressed bytes. The tests check it on every sample.

The JavaScript port has it as `akademtranslit/documents`, with the same
result: see its [README](../js/README.md#documents).

## What is converted, and what is not

| | Converted |
| --- | --- |
| DOCX | the text, with tables and text boxes; headers and footers; footnotes, endnotes and comments; building blocks; charts and diagrams; deleted and moved text of tracked changes, on its own |
| PPTX | slides, their notes and comments; charts and diagrams; layouts and masters, but not the prompts of their placeholders ("Click to add a title") |
| XLSX, ODS | the texts of cells; comments; shapes and charts; headers and footers; messages of data validation; and what looks for the text of a cell (see [Workbooks](#workbooks)) |
| EPUB, HTML | the text of the pages, and the values that are read out or shown; the contents, the title and the description of the book (see [Books and web pages](#books-and-web-pages)) |
| SRT, WebVTT, PO, JSON | the text of the subtitles, the translations, the values (see [Subtitles and translations](#subtitles-and-translations)) |
| ODT, ODP | every paragraph and heading, with those of headers, footers, notes, comments and tables, but not the prompts of the placeholders in the masters of an ODP (since 0.12.0): the frames and shapes there with a class such as `title` or `outline`, while the text of a header, a footer, a date and a page number is converted |
| DOCX, PPTX, and the shapes of an XLSX | the words in formulas (0.18.0): `масса`, `агар x>0 бўлса`; see [Formulas](#formulas) |
| all but EPUB and the text files | the title, the subject, the description and the keywords of the document; the alternative text of pictures; the title and the description of tables; the script of the language tags of Uzbek (`uz-Cyrl-UZ` ↔ `uz-Latn-UZ`) |

**Not converted:**

- the instructions of fields, with the addresses of links; the results of
  the fields of a date, a page number, a person, a file name or a merged
  value (those of a link, a table of contents or a reference to a place in
  the document are converted);
- the variables and functions of formulas, and all of a formula in ODF and HTML
  (MathML); the names of authors, styles, bookmarks and files; `customXml`;
- the files in a document, the charts of ODT and ODP among them; but the
  workbook of a chart in a DOCX or PPTX is converted with the chart (since
  0.12.0), so that it does not go back to the old text when its data is
  edited;
- the text of list numbers (`1-боб`), of WordArt and of a watermark; the
  items of a drop-down list and the titles of content controls; the custom
  properties of a document; the declarations of headers and footers in ODP;
- a paragraph with more than 100 combining marks in a row, which no text has.

## The report, the warnings and the errors

`result.report` has the `format`, the names of the `parts` that changed, the
number of `paragraphs`, of `words` and of those `changed`, the `ambiguous`
words with how often each comes (as `convert_detailed` calls them), and
`warnings`. A text box of Word is in the file twice, for the programs that
know it and for the others: both change, and it is counted once (since
0.12.0). In a workbook each text is counted once, however many cells have it.
Each warning has a `code` and the `part` it is about:

| Warning | What it means |
| --- | --- |
| `macro` | the document has macros; they stay, and a text they look for may have changed |
| `signature` | the document has a digital signature, no longer valid after a change |
| `embedded-file` | a file in the document, not converted |
| `not-utf-8` | a part in another encoding, left as it is |
| `data-binding` | a control whose text comes from `customXml`: Word may write the old text again |
| `formula-text` | a formula, a filter or a rule looks for `texts` that no cell has whole (`"Тош*"`): they stay, and may not find what they did; or a word is in the format of `TEXT` (0.18.0), which stays too |
| `sheet-name` | the name of a `sheet` that the target would write in another way: it stays |
| `kept-text` | `texts` of a workbook that stay as they are, everywhere in it: two names would become one, or the text too long for Excel |

A file that cannot be converted raises `DocumentError`, a `ValueError` whose
`code` says why, and no part of it is returned:

| Code | The file is |
| --- | --- |
| `not-a-document` | not a ZIP file; a text file, such as HTML, when `format` does not say what it is |
| `old-format` | an OLE file: DOC, XLS, PPT or another file of Office 97–2003, or a DOCX, XLSX or PPTX with a password; save it as DOCX, XLSX or PPTX without one |
| `encrypted` | an ODT, ODP or ODS with a password, an EPUB with DRM, or a ZIP file with an encrypted entry |
| `unsupported-format` | a ZIP file of something else, such as XLSB, a ZIP64 file, or not of the `format` given |
| `damaged` | cut or broken: a wrong checksum, a tag that does not close, a declaration (`<!DOCTYPE`), two entries with one name; JSON or PO that cannot be read, subtitles with no time (the message has the line) |
| `not-utf-8` | a text file in another encoding, or an HTML page or a PO file that names another |
| `too-large` | larger unpacked than `max_unpacked` (512 MiB unless you give it), of more than 20,000 entries, or with an entry longer than it says |

`document_format(data)` tells the format, or `None`; for a text file `None`
too, since what is in it does not say what it is.

## Limits to know

A word is cut between two pieces where its letters are, but a
letter that comes of two (`s` and `h` in two pieces) goes whole to the first.
Where a date gets a space at the edge of a piece that Word would trim
(`1991-` and `yil`), it is a no-break space. Lines may break elsewhere, since
the words have other lengths: look at the result before you print it. The
authors, the dates and the other properties of the document stay in it. The
document is unpacked in memory, and no file is written; one of 100,000 words
takes 1.4 to 3.7 s (Python 3.12, Apple Silicon), the most from Latin to
Cyrillic. In a Latin document about a third of that is the search for English,
which `skip_english=False` leaves out.

## Formulas

A formula of Word or PowerPoint has words beside its variables, and since 0.18.0 the
words are converted. The letters tell which is which, and when they do not, the text
stays:

| Converted | Stays |
| --- | --- |
| Cyrillic in small letters, two or more, one of which looks like no Latin letter, in an index too: `ва`, `см`, `ўрт`, `мин` | one letter, `ж`; two that all look like Latin ones, `ас`, which may be `a·c` |
| any other word of three letters or more: `масса`, `bo‘lsa`, `KATTA`; `sh` and `ch` count as one letter | a word of one letter or two: `Ва`, `sm`, `ish` |
| in an index, one of four or more | an index of three letters or fewer: `min`, `o‘rt` |
| `va` with a space on both sides: `x>0 va y<0` | any other `va`, `F=va`, which may be `v·a` |
| an abbreviation in capitals such as `ЯИМ` and `ҚҚС` | capitals that may be points, `АВС`, and other capitals of three or four letters from A–F and K–T, `SON` |
| | functions, with their arguments: `sin`, `tgx`; products and units: `mgh`, `abh` |

A formula is read on its own, and not with the paragraph around it. Its words count in
`words` and `changed`, not in `paragraphs`. `mend=True` does not mend it, and
`document_texts` and `replace_in_document` leave it out.

## Workbooks

The text of a cell is not only read, it is looked up: `COUNTIF(A:A;"Тошкент")`
counts the cells whose text it is, and with the cells converted and the formula
not, it gives 0 without a word. So in an XLSX or ODS (0.12.0) each text is
converted on its own, one text gives one result in the whole workbook, and
these change together:

| Where | What changes |
| --- | --- |
| a formula | a text in quotes that is, whole, the text of a cell, of a column or of a list, also after `=`, `<>` or another sign: `COUNTIF(A:A;"<>Тошкент")`; upper and lower case are the same, as they are to Excel |
| a table | the name of a column with its header cell, and `Савдо[Сони]` in the formulas |
| data validation | the values of a list, `"Ҳа,Йўқ"` |
| filters, conditional formats | the values they look for |
| pivot tables, slicers | the fields and the items, as they are saved |
| charts | the names and the categories, as they are saved |
| the saved result of a formula | its text; and Excel is asked to calculate all formulas when it opens the workbook |
| what a formula gives (0.18.0) | the formula itself when it is a text; the results in `IF`, `IFS`, `SWITCH`, `CHOOSE`, `IFERROR`, `IFNA`, `HYPERLINK`; the parts of a text put together with `&`, `CONCATENATE`, `CONCAT`, `TEXTJOIN`; one in another too |
| the format of a number (0.18.0) | the text in quotes, `#,##0" сўм"`, also in a chart |

A text that a formula gives whole is looked for as that of a cell. With
`IF(A1>5;"Кўп";"Кам")` in a cell, `COUNTIF(B:B;"Кам")` and a filter by `Кам` change
too, though no cell may have that text now. A part, `"Жами: "&A1`, is not.

These stay: the names of sheets, ranges, tables and functions; links to
other files; numbers and dates, and the codes of their formats; the format in
`TEXT(A1;"0 сўм")`; the names of a data cube. A text in any other place of a formula
stays, unless it is the text of a cell: what is compared (`A1="Кам"`), an array
(`{"Кам";"Кўп"}`), an argument of a function that the table does not name
(`UPPER("кам")`, `LET`), and the value of a name.

Three warnings say where to look, with the sheet and the first ten texts:
`formula-text`, `sheet-name` and `kept-text`. A part of a text that is looked for
(`"Тош*"`, `LEFT(A1;3)="Тош"`) is not changed, since `Тош` may be another word: write it
again by hand. `INDIRECT` is in `formula-text` too, when the workbook has a name
that it may look for. A formula may also depend on the letters in a way that no
warning finds: `LEN` and `MID` count `ш` and `sh` differently, and a lookup in a
sorted column (`VLOOKUP` without `FALSE`, `MATCH` without `0`) needs it sorted
again, since the alphabets have different orders.

Not converted in a workbook: macros and what they look for (`macro`); old
form controls and WordArt; the names in a query or a scenario; a comment that
mentions a person. A workbook of 100,000 cells takes 6 s when each has a text of
its own and 0.6 s when they have 2,000 texts between them (Python 3.12, Apple
Silicon), with about 0.2 GB of memory at most.

## Books and web pages

An HTML page is converted when `format` says that it is one; on the command
line, when the name of the file ends with `.html`, `.htm` or `.xhtml`:

```python
>>> from akademtranslit.documents import convert_document
>>> page = '<p title="Шаҳар"><b>Тош</b>кент &mdash; <code>шаҳар</code><p>Чирчиқ'
>>> convert_document(page.encode(), format="html").data.decode()
'<p title="Şahar"><b>Toş</b>kent &mdash; <code>шаҳар</code><p>Çirçiq'

```

The page is read as a browser reads it: an element that does not end, a value
with no quotes, an old element are no errors, and stay byte for byte. So do
all tags and the references (`&mdash;`) of words that do not change. A `<` of the
text is written `&lt;` where a Latin letter comes after it now: `а<б` is text to a
browser, and `a<b` would begin a tag (0.18.0).

| | Converted | Not converted |
| --- | --- | --- |
| text | all, a paragraph whole: `<b>`, `<a>`, `<span>` and the like do not end a word | `script`, `style`, `code`, `pre`, `kbd`, `samp`, `var`, `math`, comments, and a `textarea` with `code`, `lang` or `language` in its class |
| values | `title`, `alt`, `aria-label`, `placeholder`, `<meta name="description">` | any other: addresses, `id`, `class`, `value`, `data-…`, `og:title`, `keywords` |
| language | `lang` and `xml:lang` of Uzbek: `uz-Cyrl` ↔ `uz-Latn` | `uz` with no script, other languages |

In an EPUB, the pages that its package lists are converted in the same way,
and the contents (`nav` and `ncx`), the title, the description and the
language of the book. Its authors, publisher and subjects stay, and so do
pictures in files of their own (SVG). `mimetype` stays first and not packed.
A book with DRM is `encrypted`; one whose fonts only are is converted.

Limits. A page has to be UTF-8; to one that does not name its encoding, add
`<meta charset="utf-8">`. Text that a script puts in the page is not in the
file. A template (`{{ name }}`, `<?php … ?>`) keeps its marks, but a form may
send other text: an `<option>` with no `value` sends what it shows. Where a tag,
a comment or a `script` has no end, the rest of the file is a part of it, and
stays. A page of 1,000,000 characters takes 1.4 s (Python 3.12, Apple Silicon).

## Subtitles and translations

SRT, WebVTT, PO and JSON files (0.12.0) are read when `format` says `"srt"`,
`"vtt"`, `"po"` or `"json"`; on the command line, by the end of the name. What
is in a text file is never guessed.

```python
>>> srt = "1\n00:00:01,000 --> 00:00:03,000\n{\\an8}<i>Тош</i>кент\nшаҳри\n"
>>> print(convert_document(srt.encode(), format="srt").data.decode(), end="")
1
00:00:01,000 --> 00:00:03,000
{\an8}<i>Toş</i>kent
şahri
>>> po = 'msgid "%d шаҳар"\nmsgid_plural "%d шаҳар"\nmsgstr[0] "%d шаҳар"\n'
>>> print(convert_document(po.encode(), format="po").data.decode(), end="")
msgid "%d шаҳар"
msgid_plural "%d шаҳар"
msgstr[0] "%d şahar"
>>> messages = '{ "шаҳар": "Шаҳар: {name}" }'
>>> convert_document(messages.encode(), format="json").data.decode()
'{ "шаҳар": "Şahar: {name}" }'

```

| | Converted | Not converted |
| --- | --- | --- |
| SRT, WebVTT | the text of each subtitle: its lines are read as one sentence, and each keeps its words | numbers, times and the place after them, `<i>`, `<font …>`, `<v Name>`, `{\an8}`; in WebVTT the header, the names of cues, `NOTE`, `STYLE`, `REGION` |
| PO | every `msgstr`, with the forms of the plural; `Language` in the header: `uz_Cyrl` ↔ `uz_Latn`, `uz@cyrillic` ↔ `uz@latin`, and `uz` becomes `uz@cyrillic` | `msgid`, `msgctxt`, comments, entries in comments (`#~`), the rest of the header |
| JSON | every string that is a value | keys; a value that is only a tag, such as `uz-Latn`, but its script changes; all that a key with `@` has (the notes of ARB), but the script in `@@locale` changes |

`%s`, `%(name)s`, `{name}`, `{{ name }}`, ICU messages and HTML in a text are
kept, as `protect` keeps them in any text, and in JSON also the names of other
messages: `$t(key)`, `$NAME$`, `@:key`. The order, the spaces and the escapes
stay; a word that a JSON file writes as `\u0448…` is written so again.

Limits. Every value of a JSON file is read as a text for people: do not convert
one with codes, colors or file names among its values (`"icon": "home"`) to
Cyrillic. `protect=False` converts `%s` too. The name of a speaker in
`<v Name>` stays. SRT files are often in Windows-1251: save them as UTF-8
first. 20,000 texts of six words take 1.6 to 2.3 s in each format.

## The texts of a document, and words in them

To check the spelling of a document, a program has to read its text, and then
to write the corrections into it. `document_texts` (0.14.0) gives the
paragraphs of any document that `convert_document` reads, each whole, however
many pieces it is cut into; `replace_in_document` (0.14.0) writes one word for
another, and leaves the rest of the file as it is, byte for byte:

```python
>>> from akademtranslit.documents import document_texts, replace_in_document
>>> page = "<h1>Yangi reja</h1><p>Kelgusi <b>xaf</b>ta, xaftalik reja</p>".encode()
>>> document_texts(page, format="html")
['Yangi reja', 'Kelgusi xafta, xaftalik reja']
>>> result = replace_in_document(page, {"xafta": "hafta"}, format="html")
>>> result.data.decode()
'<h1>Yangi reja</h1><p>Kelgusi <b>haf</b>ta, xaftalik reja</p>'
>>> result.report["replaced"]
{'xafta': 1}

```

`words` is a dict, word → what to write for it, in any of the three
orthographies. A word is replaced where it stands whole and in this spelling:
`xafta`, but not `Xafta` or `xaftalik`. Each part of a word with a hyphen is a
word (`xafta-xafta` is two), so a key with a hyphen or a space is never found.
Links, e-mail addresses and the other protected spans stay. An empty word, or an
empty text to write for it, is a `ValueError`.

Since 0.15.0 it does not matter which character the file has for an apostrophe,
nor whether a letter is one character or two (`Ў`, or `У` and U+0306). The report
counts each word as the file has it:

```python
>>> page = "<p>Bir o'quvchi, ikki o‘quvchi</p>".encode()
>>> result = replace_in_document(page, {"oʻquvchi": "talaba"}, format="html")
>>> result.data.decode(), result.report["replaced"]
('<p>Bir talaba, ikki talaba</p>', {"o'quvchi": 1, 'o‘quvchi': 1})

```

When the dict has the very spelling of the file too, that key is taken. When two
other keys would do and give different words, the word stays as it is.

- The texts are those that `convert_document` converts, counted as there: a
  text box, which Word writes twice, once, and a text of a workbook once,
  however many cells have it. What is marked as deleted is not in the list and
  not replaced. Neither are the instructions of fields and formulas.
- The parts of a document come in the order in which the file has them, which
  for the slides of a PPTX or the pages of an EPUB is not always that of
  reading.
- The report has what that of `convert_document` has, but for `ambiguous`;
  `changed` counts the words replaced, and `replaced` has each of them with
  how often. A word that is there in none of its spellings was not found.
- In a workbook, a formula that looks for the text of a cell changes with the
  cell (see [Workbooks](#workbooks)), and Excel is asked to calculate the formulas again.
  That and the texts are all that changes.
- Language tags stay. The result can go into `convert_document`, and what
  `convert_document` gives can go into either function.

On the command line, `akademtranslit texts IN` writes the paragraphs, one in a
line.

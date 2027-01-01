# Privacy

AkademTranslit is a library. It runs inside the program that calls it; it is
not a service.

- It collects no data. Each function works only on the arguments it is given
  and returns a result; nothing is kept between calls.
- It opens no network connections and reads or writes no files. The library
  imports three standard-library modules, `re`, `unicodedata` and `warnings`,
  and `akademtranslit.documents` a fourth, `zlib`;
  `tests/test_privacy.py` fails if that changes.
- A document does not leave the computer. `convert_document` takes its bytes
  and returns bytes; it is unpacked in memory, and no temporary file is
  written. The authors, dates and other properties in it stay as they are:
  converting a document does not remove personal data from it. This holds for
  every kind of file (workbooks, books, pages, subtitles, translations; since
  0.12.0), with the comments in it, and for `document_texts` and
  `replace_in_document` (0.14.0) as well.
- `document_texts` gives the program the text of the document, with that of its
  comments and notes. `akademtranslit texts` writes it to standard output.
- The report of `convert_document` has words of the document: those that are
  `ambiguous`, and since 0.12.0 the `texts` and the name of the `sheet` of a
  warning. The command-line tool writes them to standard error. The report of
  `replace_in_document` has the words that were `replaced`. Where the document is
  confidential, so is its report.
- The only message it emits is a `FutureWarning` when a language tag names no
  orthography (see [the tags](docs/converting.md#name-the-orthography-with-a-language-tag)). Python's `warnings` module handles it; it
  contains the tag, never the text being converted.
- It has no telemetry, analytics or update checks.

The command-line tool (`akademtranslit`, `python -m akademtranslit`) reads the
one file named on its command line, or standard input, and writes only to
standard output and standard error; `akademtranslit document IN OUT` writes
the file `OUT` too. It opens no network connections and imports, besides the
package, only `argparse`, `json`, `sys` and `warnings`, and `samefile` of
`os.path`, to refuse an `OUT` that is `IN`.
`tests/test_privacy.py` checks both parts. The library does not import the
tool.

Text passed to the library may contain personal data, such as names. The
application that passes it decides how that data is collected, stored and
shared, and is responsible for it under the laws that apply to that
application.

## Privacy questions

The Digital Public Goods Standard asks six privacy questions. For this
library:

- **Minimum data.** None is collected.
- **How users are told.** There is nothing to collect, so nothing to tell;
  this file states it.
- **Where personal data is processed.** Only inside the calling program, in
  memory, for the duration of one function call. No component of the library
  stores or sends it.
- **Deletion.** Nothing is kept, so there is nothing to delete.
- **Retention.** None. The library keeps no copy of any text, and neither
  does the command-line tool: it saves nothing but the document it is asked
  to write.
- **Access.** The maintainers have no access to any user's data.

AkademTranslit is owned and maintained by AKADEMTECH MChJ. Questions:
contact@akademtech.org.

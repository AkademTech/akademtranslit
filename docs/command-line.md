# Command line

The package installs a command, `akademtranslit`; `python -m akademtranslit`
runs the same tool.

```text
akademtranslit [--version] COMMAND ...
akademtranslit convert   [FILE] [--from SCRIPT] [--to SCRIPT] [--no-protect] [--keep WORD ...]
                         [--no-lexicon] [--fold] [--no-dates] [--skip-english]
akademtranslit validate  [FILE] --orthography SCRIPT [--codes CODES] [--ignore CODES] [--counts]
                         [--no-protect] [--no-lexicon] [--json]
akademtranslit report    [FILE] [--no-protect] [--skip-english] [--json]
akademtranslit normalize [FILE]
akademtranslit hyphenate [FILE] [--mark TEXT] [--no-protect]
akademtranslit mend      [FILE] [--lines] [--words LIST]
akademtranslit document  IN OUT [--from SCRIPT] [--to SCRIPT] [--no-protect] [--keep WORD ...]
                         [--no-lexicon] [--fold] [--no-dates] [--no-skip-english] [--mend] [--force]
akademtranslit texts     IN [--json]
```

Each command but `document` and `texts` reads `FILE`, or standard input when it
is `-` or not given, as UTF-8, and writes UTF-8 to standard output. Line ends
come out as they went in, and no file is written. `SCRIPT` is `cyrillic`,
`latin_1995`, `latin_2026` or a language tag for one of them.

- `convert` writes `convert` of the text and nothing else. `--from` defaults
  to `auto` and `--to` to `latin_2026`; `--fold` (0.8.0) is `fold=True`,
  `--no-dates` (0.9.0) is `dates=False`, `--skip-english` (0.11.0) is
  `skip_english=True`, off unless it is given. `--keep WORD` (0.12.0) keeps a word as it is, such as
  the name of a company, and converts the suffix after it; give it once for
  each word (`--keep AKADEMTECH --keep AslMatn`). It is
  `Protect(terms=[...])`, and with `--no-protect` its words are all that is
  protected.
- `validate` writes one line per finding of `validate`:
  `FILE:LINE:COLUMN: CODE: FOUND -> SUGGESTION`, without the arrow when there
  is no suggestion. Lines and columns count from 1, columns in characters.
  `invisible` and `decomposed` are shown as code points. `--codes` (0.7.0)
  reports only the codes it lists, and `--ignore` leaves out the codes it
  lists, each separated by commas; with both, the codes of `--codes` that
  `--ignore` does not list. They are the `codes` argument of `validate`, so
  a word whose finding is left out gets no other. `--counts` (0.7.0) writes
  `CODE: NUMBER` for each code with a finding instead, in the order of the
  table in [Check a text](validating.md#check-a-text) (`validate_counts`).
- `report` writes `migration_report` of a `latin_1995` text: the counts, then
  what to check, in the form `validate` uses. `--skip-english` (0.18.0) keeps English
  as `convert --skip-english` does, and lists it with the code `english-skipped`.
- `normalize` writes the search key (`normalize`) of each line.
- `hyphenate` (0.13.0) writes the text with soft hyphens where its words may be
  divided, or with `--mark TEXT` there: `--mark -` shows the places.
- `mend` (0.18.0) writes `mend` of the text: `--lines` is `lines=True`, and `--words LIST`
  a file with your list of words, one in a line.
- `document` (0.11.0) converts the document `IN`, a DOCX, PPTX, XLSX, ODT,
  ODP, ODS or EPUB, into the file `OUT` (see [documents.md](documents.md)). An `IN` whose name ends
  with `.html`, `.htm`, `.xhtml`, `.srt`, `.vtt`, `.po` or `.json` is read as that
  text file (0.12.0). It writes over an `OUT` that exists only with `--force`, and never over `IN`. The options are those of
  `convert`, but English passages are kept unless `--no-skip-english` is
  given; `--mend` (0.18.0) is `mend=True`. The report goes to standard error: the counts, each ambiguous word
  with how often it comes, and each warning, with the sheet and the texts it
  is about.
- `texts` (0.14.0) writes the paragraphs of the document `IN`, which is read as
  by `document`, to standard output: one in a line, with one space for each run
  of spaces and line ends in it. `--json` writes a list of them as they are.

`--json` writes the findings, the counts, the report or the texts as JSON instead. `--no-protect`
converts and checks URLs, e-mail addresses and the other protected spans too.
`--no-lexicon` writes Cyrillic, and suggests it, by the rules alone, without
the table of stems (`lexicon=False`).
The library's warnings, such as the one for the tag `uz`, go to standard
error as `akademtranslit: warning: ...`.

| Exit code | Meaning |
| --- | --- |
| 0 | done; nothing found |
| 1 | `validate` found something; or `report` found that the text does not come back, or something to check besides `separator` and `english-skipped` |
| 2 | an error: a file that cannot be read or written, input that is not UTF-8, an unknown orthography, tag or code, `--codes` with no code, a document that cannot be read as one (the message has the code), an `OUT` that exists |

```console
$ printf "Oʻzbekiston Respublikasi\nma'no https://shahar.uz\n" > matn.txt
$ akademtranslit convert --from latin_1995 matn.txt
Özbekiston Respublikasi
maʼno https://shahar.uz
$ akademtranslit validate --orthography latin_1995 matn.txt
matn.txt:2:1: mark-form: ma'no -> maʼno
$ akademtranslit validate --orthography latin_2026 --counts matn.txt
latin-1995-word: 1
mark-form: 1
$ akademtranslit report matn.txt
words: 3
changed: 1
protected: 1
round trip: yes
rules: uz-2026-alphabet+project-2027.01
to check: 1
matn.txt:2:1: mark-form: ma'no -> maʼno
$ echo $?
1
$ akademtranslit document maqola.docx maqola-2026.docx
format: docx
words: 18
changed: 8
ambiguous: 0
warnings: 0
```

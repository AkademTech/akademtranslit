# Privacy

AkademTranslit is a library. It runs inside the program that calls it; it is
not a service.

- It collects no data. Each function works only on the arguments it is given
  and returns a result; nothing is kept between calls.
- It opens no network connections and writes no files. It reads a file only
  when the calling program names one: `WordList.from_file(path)` (0.5.0)
  reads the list of words at `path` for spelling suggestions, and nothing
  else does. The library imports four standard-library modules, `re`,
  `unicodedata`, `warnings` and `dataclasses` (0.5.0), and
  `tests/test_privacy.py` fails if either changes.
- The only message it emits is a `FutureWarning` when a language tag names no
  orthography (see the README). Python's `warnings` module handles it; it
  contains the tag, never the text being converted.
- It has no telemetry, analytics or update checks.

The command-line tool (`akademtranslit`, `python -m akademtranslit`) reads the
one file named on its command line, or standard input, and writes only to
standard output and standard error. It opens no network connections and
imports, besides the package, only `argparse`, `json`, `sys` and `warnings`.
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
  does the command-line tool: it saves nothing.
- **Access.** The maintainers have no access to any user's data.

AkademTranslit is owned and maintained by AKADEMTECH MChJ. Questions:
contact@akademtech.org.

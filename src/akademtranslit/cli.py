"""The command-line tool: ``akademtranslit`` and ``python -m akademtranslit``.

::

    akademtranslit [--version] COMMAND ...
    akademtranslit convert   [FILE] [--from SCRIPT] [--to SCRIPT] [--no-protect] [--keep WORD ...]
                             [--no-lexicon] [--fold] [--no-dates] [--skip-english]
    akademtranslit validate  [FILE] --orthography SCRIPT [--codes CODES] [--ignore CODES] [--counts]
                             [--no-protect] [--no-lexicon] [--json]
    akademtranslit report    [FILE] [--no-protect] [--skip-english] [--json]
    akademtranslit normalize [FILE]
    akademtranslit hyphenate [FILE] [--mark TEXT] [--no-protect]
    akademtranslit mend      [FILE] [--lines] [--words LIST]
    akademtranslit document IN OUT [--from SCRIPT] [--to SCRIPT] [--no-protect] [--keep WORD ...]
                             [--no-lexicon] [--fold] [--no-dates] [--no-skip-english] [--mend] [--force]
    akademtranslit texts    IN [--json]

Each command but ``document`` and ``texts`` reads ``FILE``, or standard input
when it is ``-`` or not given, as UTF-8, and writes UTF-8 to standard output;
line ends come out as they went in. Nothing else is read or written. ``SCRIPT`` is one
of :data:`~akademtranslit.tables.SCRIPTS` or a language tag for one of them.

* ``convert`` writes :func:`~akademtranslit.convert` of the text (``--from``
  is ``auto`` and ``--to`` is ``latin_2026`` unless given); ``--fold``
  (0.8.0) is its ``fold=True``, ``--no-dates`` (0.9.0) its ``dates=False``
  and ``--skip-english`` (0.11.0) its ``skip_english=True``, which keeps
  single English words too since 0.18.0. ``--keep WORD``
  (0.12.0), once for each word, is ``protect=Protect(terms=[WORD, ...])``:
  ``--keep AKADEMTECH`` keeps the name, and converts the suffix after it.
  With ``--no-protect`` the words of ``--keep`` are all that is protected.
* ``validate`` writes one line per finding of
  :func:`~akademtranslit.validate`, ``NAME:LINE:COLUMN: CODE: FOUND``, with
  ``-> SUGGESTION`` when there is one; lines and columns count from 1,
  columns in code points. ``invisible`` and ``decomposed`` show code points.
  ``--codes`` (0.7.0) keeps only the codes it lists and ``--ignore`` leaves
  out the codes it lists, each separated by commas; with both, the codes of
  ``--codes`` that ``--ignore`` does not list. They are the ``codes``
  argument of :func:`~akademtranslit.validate`, so a word whose finding is
  left out gets no other. ``--counts`` (0.7.0) writes
  :func:`~akademtranslit.validate_counts` instead, ``CODE: NUMBER`` per
  line.
* ``report`` writes :func:`~akademtranslit.migration_report` of the text;
  ``--skip-english`` (0.18.0) is its ``skip_english=True``.
* ``normalize`` writes :func:`~akademtranslit.normalize` of each line.
* ``hyphenate`` (0.13.0) writes :func:`~akademtranslit.hyphenate` of the text:
  soft hyphens where its words may be divided at the end of a line, or
  ``--mark TEXT`` in their place (``--mark -`` shows them).
* ``mend`` (0.18.0) writes :func:`~akademtranslit.mend` of the text, which was
  copied from a PDF; ``--lines`` is its ``lines=True``, and ``--words LIST``
  its ``words``: a file of words in ``latin_1995``, one in a line, in UTF-8,
  read as :meth:`~akademtranslit.WordList.from_file` reads it.
* ``document`` (0.11.0) reads the document ``IN`` (DOCX, PPTX, ODT or ODP,
  and XLSX, ODS or EPUB since 0.12.0, or a text file, which is told by the end
  of its name: ``.html``, ``.srt``, ``.vtt``, ``.po``, ``.json``) and writes :func:`~akademtranslit.documents.convert_document` of it to
  ``OUT``. An ``OUT`` that exists is an error, unless ``--force`` is given;
  one that is ``IN`` is always an error. English passages are kept unless
  ``--no-skip-english`` is given; ``--mend`` (0.18.0) is its ``mend=True``,
  for a document whose text was copied from a PDF. The format, the numbers of
  words, with ``--mend`` the number of places mended, the ambiguous words and
  the warnings go to standard error.
* ``texts`` (0.14.0) writes :func:`~akademtranslit.documents.document_texts` of
  a document, which is read as by ``document``, to standard output: a line for
  each paragraph, with one space for each run of spaces, line ends and control
  characters in it. ``--json`` writes a list of the paragraphs as they are.

``--json`` writes a JSON document instead. Exit codes: 0; 1 when
``validate`` finds something, or when ``report`` finds a text that does not
come back from ``latin_2026`` or anything but ``separator`` and
``english-skipped`` to check; 2 for
an error (a file that cannot be read or written, input that is not UTF-8, a
document that cannot be read as one, an unknown orthography or code,
``--codes`` with no code). The library's warnings go to
standard error as ``akademtranslit: warning: ...``.

Not imported by the package: ``import akademtranslit`` does not load it.
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from os.path import samefile

from . import SCRIPTS, Protect, WordList, __version__, convert, hyphenate, mend, migration_report, normalize, validate, validate_counts
from .checks import CODES, ENGLISH_SKIPPED, SEPARATOR
from .documents import DocumentError, convert_document, document_texts
from .hyphenation import SOFT_HYPHEN
from .tables import RULES_VERSION
from .tags import _orthography

PROG = "akademtranslit"
STDIN = "-"
STDIN_NAME = "<stdin>"

# The end of a file's name -> its format, for the text files.
_BY_NAME = {"html": "html", "htm": "html", "xhtml": "html", "srt": "srt", "vtt": "vtt", "po": "po", "json": "json"}

# The codes whose found text and suggestion are written as code points.
_BY_CODE_POINT = ("invisible", "decomposed")

# What is a space in a line of ``texts``: line ends and control characters.
_BLANKS = dict.fromkeys([*range(0x20), *range(0x7F, 0xA0), 0x2028, 0x2029], " ")


def main(argv=None) -> int:
    """Run the tool with ``argv`` (default: ``sys.argv[1:]``); return the
    exit code. An error raises :class:`SystemExit` with code 2."""
    parser = _parser()
    args = parser.parse_args(argv)
    caught = []
    try:
        return args.run(args.parser, args, caught)
    finally:
        for warning in caught:
            sys.stderr.write(f"{PROG}: warning: {warning.message}\n")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Uzbek transliteration across three orthographies.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", action="version", version=f"{PROG} {__version__} (rules {RULES_VERSION})"
    )
    commands = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)

    def command(name, run, summary, document=False):
        sub = commands.add_parser(name, help=summary, description=summary)
        if document:
            sub.add_argument("file", metavar="IN", help="the document to read")
        else:
            sub.add_argument(
                "file", nargs="?", default=STDIN, metavar="FILE", help="a file, or - for standard input (the default)"
            )
        sub.set_defaults(run=run, parser=sub)
        return sub

    def conversion(sub):
        """The options of ``convert`` that ``document`` has too."""
        sub.add_argument(
            "--from", dest="source", default="auto", metavar="SCRIPT",
            help="the orthography of the text (default: auto)",
        )
        sub.add_argument(
            "--to", dest="target", default="latin_2026", metavar="SCRIPT",
            help="the orthography to write (default: latin_2026)",
        )
        sub.add_argument("--no-protect", action="store_true", help="convert URLs, e-mail addresses and the like too")
        sub.add_argument(
            "--keep", action="append", default=[], metavar="WORD",
            help="keep WORD, such as the name of a company, as it is; may be given more than once (0.12.0)",
        )
        sub.add_argument(
            "--no-lexicon", action="store_true", help="write Cyrillic by the rules alone, without the table of stems"
        )
        sub.add_argument(
            "--fold", action="store_true",
            help="write a word of both alphabets in one first, as fold_homoglyphs does (0.8.0)",
        )
        sub.add_argument(
            "--no-dates", action="store_true",
            help="keep the separator after the number of a year or a day as the text has it (0.9.0)",
        )

    sub = command("convert", _convert, "convert a text to another orthography")
    conversion(sub)
    sub.add_argument(
        "--skip-english", action="store_true",
        help="keep the passages that look English, and the English words of a list, as they are (0.11.0; default: convert them)",
    )

    sub = command("validate", _validate, "check a text against one orthography")
    sub.add_argument(
        "--orthography", required=True, metavar="SCRIPT", help="the orthography the text is meant to be in"
    )
    sub.add_argument(
        "--codes", type=_some_codes, default=None, metavar="CODES",
        help="the only codes to report, separated by commas (default: all)",
    )
    sub.add_argument(
        "--ignore", type=_codes, default=(), metavar="CODES", help="codes to leave out, separated by commas"
    )
    sub.add_argument("--counts", action="store_true", help="write the number of findings of each code")
    sub.add_argument("--no-protect", action="store_true", help="check URLs, e-mail addresses and the like too")
    sub.add_argument(
        "--no-lexicon", action="store_true", help="suggest Cyrillic by the rules alone, without the table of stems"
    )
    sub.add_argument("--json", action="store_true", help="write JSON")

    sub = command("report", _report, "report on converting a latin_1995 text to latin_2026")
    sub.add_argument(
        "--no-protect", action="store_true", help="convert and check URLs, e-mail addresses and the like too"
    )
    sub.add_argument(
        "--skip-english", action="store_true", help="keep what looks English, as convert --skip-english does, and list it (0.18.0)"
    )
    sub.add_argument("--json", action="store_true", help="write JSON")

    command("normalize", _normalize, "write the search key of each line")

    sub = command("hyphenate", _hyphenate, "mark where the words of a text may be divided at the end of a line (0.13.0)")
    sub.add_argument("--mark", default=SOFT_HYPHEN, metavar="TEXT", help="what to write there (default: a soft hyphen, U+00AD)")
    sub.add_argument("--no-protect", action="store_true", help="divide the words of URLs, e-mail addresses and the like too")

    sub = command("mend", _mend, "mend a text copied from a PDF: marks apart from their letters, divided words (0.18.0)")
    sub.add_argument("--lines", action="store_true", help="join the lines of a paragraph too")
    sub.add_argument(
        "--words", metavar="LIST", help="a file of words, one in a line: with it words divided within a line are joined too"
    )

    sub = command("document", _document, "convert a DOCX, PPTX, XLSX, ODT, ODP, ODS, EPUB, HTML, SRT, VTT, PO or JSON file (0.11.0)", document=True)
    sub.add_argument("out", metavar="OUT", help="the file to write")
    conversion(sub)
    sub.add_argument(
        "--skip-english", action=argparse.BooleanOptionalAction, default=True,
        help="keep the passages that look English, and the English words of a list, as they are, unless --no-skip-english is given",
    )
    sub.add_argument(
        "--mend", action="store_true", help="mend the texts first, as the command mend does: they were copied from a PDF (0.18.0)"
    )
    sub.add_argument("--force", action="store_true", help="write over OUT if it exists")

    sub = command("texts", _texts, "write the paragraphs of a document, one in a line (0.14.0)", document=True)
    sub.add_argument("--json", action="store_true", help="write JSON, with the paragraphs as they are")
    return parser


def _codes(value: str) -> tuple:
    codes = tuple(code for code in value.split(",") if code)
    for code in codes:
        if code not in CODES:
            raise argparse.ArgumentTypeError(f"unknown code: {code!r}; expected one of {', '.join(CODES)}")
    return codes


def _some_codes(value: str) -> tuple:
    """``--codes``: at least one code. An empty list would report nothing and
    exit 0, as a check that passes; it is an error instead."""
    codes = _codes(value)
    if not codes:
        raise argparse.ArgumentTypeError(f"no code given; expected one or more of {', '.join(CODES)}")
    return codes


# --- the commands -----------------------------------------------------------------


def _protected(args):
    """The ``protect`` argument that ``--no-protect`` and ``--keep`` give:
    with both, the words of ``--keep`` are all that is protected."""
    if not args.keep:
        return not args.no_protect
    if not args.no_protect:
        return Protect(terms=args.keep)
    return Protect(
        urls=False, emails=False, dois=False, placeholders=False, markup=False, paths=False, tokens=False,
        terms=args.keep,
    )


def _convert(parser, args, caught) -> int:
    with _Calls(parser, caught):
        source = _script(args.source, "--from", auto=True)
        target = _script(args.target, "--to")
        protect = _protected(args)
    name, text = _read(parser, args.file)
    with _Calls(parser, caught):
        result = convert(
            text, source, target, protect=protect, lexicon=not args.no_lexicon, fold=args.fold,
            dates=not args.no_dates, skip_english=args.skip_english,
        )
    _write(result)
    return 0


def _validate(parser, args, caught) -> int:
    with _Calls(parser, caught):
        orthography = _script(args.orthography, "--orthography")
    name, text = _read(parser, args.file)
    codes = None
    if args.codes is not None or args.ignore:
        codes = [code for code in (CODES if args.codes is None else args.codes) if code not in args.ignore]
    options = dict(protect=not args.no_protect, lexicon=not args.no_lexicon, codes=codes)
    if args.counts:
        with _Calls(parser, caught):
            counts = validate_counts(text, orthography, **options)
        if args.json:
            _write_json(counts)
        else:
            _write("".join(f"{code}: {number}\n" for code, number in counts.items()))
        return 1 if counts else 0
    with _Calls(parser, caught):
        found = validate(text, orthography, **options)
    if args.json:
        _write_json(_objects(text, found))
    else:
        _write("".join(line + "\n" for line in _lines(name, text, found)))
    return 1 if found else 0


def _report(parser, args, caught) -> int:
    name, text = _read(parser, args.file)
    with _Calls(parser, caught):
        report = migration_report(text, protect=not args.no_protect, skip_english=args.skip_english)
    if args.json:
        _write_json(dict(report, check=_objects(text, report["check"])))
    else:
        summary = [
            f"words: {report['words']}",
            f"changed: {report['changed']}",
            f"protected: {report['protected']}",
            f"round trip: {'yes' if report['round_trip'] else 'no'}",
            f"rules: {report['rules_version']}",
            f"to check: {len(report['check'])}",
        ]
        _write("".join(line + "\n" for line in summary + _lines(name, text, report["check"])))
    fine = report["round_trip"] and all(finding[2] in (SEPARATOR, ENGLISH_SKIPPED) for finding in report["check"])
    return 0 if fine else 1


def _normalize(parser, args, caught) -> int:
    name, text = _read(parser, args.file)
    with _Calls(parser, caught):
        _write("".join(normalize(line) + "\n" for line in text.splitlines()))
    return 0


def _hyphenate(parser, args, caught) -> int:
    name, text = _read(parser, args.file)
    with _Calls(parser, caught):
        _write(hyphenate(text, args.mark, protect=not args.no_protect))
    return 0


def _mend(parser, args, caught) -> int:
    words = None
    if args.words is not None:
        words = WordList.from_file(_read(parser, args.words)[1].splitlines())
    name, text = _read(parser, args.file)
    with _Calls(parser, caught):
        _write(mend(text, lines=args.lines, words=words))
    return 0


def _document(parser, args, caught) -> int:
    with _Calls(parser, caught):
        source = _script(args.source, "--from", auto=True)
        target = _script(args.target, "--to")
        protect = _protected(args)
    try:
        same = samefile(args.file, args.out)
    except OSError:  # one of them does not exist
        same = False
    if same:
        parser.error("OUT is the same file as IN")
    data = _read_bytes(parser, args.file)
    with _Calls(parser, caught):
        try:
            result = convert_document(
                data, source, target, protect=protect, lexicon=not args.no_lexicon, fold=args.fold,
                dates=not args.no_dates, skip_english=args.skip_english, mend=args.mend, format=_format(args.file),
            )
        except DocumentError as exc:
            parser.error(f"cannot convert {args.file}: {exc.code}: {_printable(str(exc))}")
    try:
        with (open(args.out, "wb") if args.force else open(args.out, "xb")) as f:
            f.write(result.data)
    except FileExistsError:
        parser.error(f"{args.out} exists; --force writes over it")
    except OSError as exc:
        parser.error(f"cannot write {args.out}: {exc.strerror or exc}")
    report = result.report
    lines = [f"{key}: {report[key]}" for key in ("format", "words", "changed", "mended") if key in report]
    lines.append(f"ambiguous: {sum(report['ambiguous'].values())}")
    lines += [f"  {word}: {number}" for word, number in report["ambiguous"].items()]
    lines.append(f"warnings: {len(report['warnings'])}")
    lines += [_warning(**warning) for warning in report["warnings"]]
    sys.stderr.write("".join(_printable(line) + "\n" for line in lines))
    return 0


def _texts(parser, args, caught) -> int:
    data = _read_bytes(parser, args.file)
    try:
        texts = document_texts(data, format=_format(args.file))
    except DocumentError as exc:
        parser.error(f"cannot read {args.file} as a document: {exc.code}: {_printable(str(exc))}")
    if args.json:
        _write_json(texts)
    else:
        _write("".join(_line(text) + "\n" for text in texts))
    return 0


def _line(text: str) -> str:
    """``text`` in one line, with one space for each run of blanks. A
    no-break space is a character as any other."""
    return " ".join(word for word in text.translate(_BLANKS).split(" ") if word)


def _format(name: str):
    """The ``format`` argument for a file of that name: a text file is told
    by the end of it, and any other by what is in it."""
    return _BY_NAME.get(name.rpartition(".")[2].lower())


def _warning(code, part, sheet=None, texts=()) -> str:
    """``CODE: PART (SHEET): TEXT, TEXT``, with what the warning has."""
    where = part if sheet is None else f"{part} ({sheet})"
    return f"  {code}: {where}" + (": " + ", ".join(texts) if texts else "")


# --- input, output and the library -------------------------------------------------


class _Calls:
    """Around calls to the library: keep its warnings in ``caught``, and make
    a :class:`ValueError` an error of ``parser`` (exit code 2)."""

    def __init__(self, parser, caught):
        self.parser = parser
        self.caught = caught
        self.warnings = warnings.catch_warnings(record=True)

    def __enter__(self):
        self.record = self.warnings.__enter__()
        warnings.simplefilter("always")

    def __exit__(self, kind, exc, traceback):
        self.warnings.__exit__(kind, exc, traceback)
        self.caught.extend(self.record)
        if isinstance(exc, ValueError):
            self.parser.error(str(exc))
        return False


def _script(value: str, option: str, auto: bool = False) -> str:
    """The orthography ``value`` of ``option`` names, read before the input."""
    if value in SCRIPTS or (auto and value == "auto"):
        return value
    expected = f"{SCRIPTS} or 'auto'" if auto else f"{SCRIPTS}"
    return _orthography(
        value, f"argument {option}: unknown orthography: {value!r}; expected one of {expected}", stacklevel=2
    )


def _read_bytes(parser, name: str) -> bytes:
    try:
        with open(name, "rb") as f:
            return f.read()
    except OSError as exc:
        parser.error(f"cannot read {name}: {exc.strerror or exc}")


def _printable(line: str) -> str:
    """``line`` with escapes for what is not printable: the names in a
    document are not to move the cursor of a terminal."""
    return "".join(ch if ch.isprintable() else ascii(ch)[1:-1] for ch in line)


def _read(parser, name: str) -> tuple:
    """``(the name to show, the text)`` of ``name``, a path or ``-``."""
    shown = STDIN_NAME if name == STDIN else name
    if name == STDIN:
        try:
            data = sys.stdin.buffer.read()
        except OSError as exc:
            parser.error(f"cannot read {shown}: {exc.strerror or exc}")
    else:
        data = _read_bytes(parser, name)
    try:
        return shown, data.decode("utf-8")
    except UnicodeDecodeError as exc:
        parser.error(f"{shown} is not UTF-8 (byte {exc.start})")


def _write(text: str) -> None:
    sys.stdout.buffer.write(text.encode("utf-8"))
    sys.stdout.buffer.flush()


def _write_json(obj) -> None:
    _write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _where(text: str, starts: list) -> list:
    """``(line, column)`` of each of ``starts``, in order, counting from 1;
    columns count code points."""
    out = []
    line, line_start, pos = 1, 0, 0
    for start in starts:
        newlines = text.count("\n", pos, start)
        if newlines:
            line += newlines
            line_start = text.rfind("\n", pos, start) + 1
        pos = start
        out.append((line, start - line_start + 1))
    return out


def _code_points(text: str) -> str:
    return " ".join(f"U+{ord(ch):04X}" for ch in text)


def _lines(name: str, text: str, found: list) -> list:
    out = []
    for (line, column), (start, end, code, suggestion) in zip(_where(text, [f[0] for f in found]), found):
        shown = text[start:end]
        if code in _BY_CODE_POINT:
            shown = _code_points(shown)
            suggestion = _code_points(suggestion) if suggestion else None
        tail = "" if suggestion is None else f" -> {suggestion}"
        out.append(f"{name}:{line}:{column}: {code}: {shown}{tail}")
    return out


def _objects(text: str, found: list) -> list:
    return [
        {
            "line": line,
            "column": column,
            "start": start,
            "end": end,
            "code": code,
            "text": text[start:end],
            "suggestion": suggestion,
        }
        for (line, column), (start, end, code, suggestion) in zip(_where(text, [f[0] for f in found]), found)
    ]

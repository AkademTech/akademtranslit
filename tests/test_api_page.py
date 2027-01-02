"""docs/api.md has every public name of the library, and nothing else, with the
signature that Python gives (0.19.0). ``js/test/api.test.js`` asks the same of the
JavaScript names of the page."""

from __future__ import annotations

import importlib
import inspect
import re
from pathlib import Path

import pytest

import akademtranslit
from akademtranslit import documents

REPO = Path(__file__).resolve().parent.parent
PAGE = REPO / "docs" / "api.md"
PACKAGE = Path(akademtranslit.__file__).parent


def _tables() -> list:
    """``(section, header, rows)`` of each table of the page, its cells as text."""
    tables, section, header = [], "", None
    for line in PAGE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line[3:]
        if not line.startswith("| "):
            header = None
            continue
        cells = [cell.strip() for cell in line.strip("| ").split(" | ")]
        if header is None:
            header = cells
            tables.append((section, header, []))
        elif set(cells[0]) != {"-"}:
            assert len(cells) == len(header), line
            tables[-1][2].append(cells)
    return tables


TABLES = _tables()
#: (name, the signature without it or "", the cells by their column)
ROWS = [
    (*re.fullmatch(r"`(\w+)(\(.*)?`", row[0]).groups(""), {"section": section, **dict(zip(header, row))})
    for section, header, rows in TABLES
    if header[0] == "Python" and section != "Options"
    for row in rows
]
OPTIONS = [row for section, _, rows in TABLES if section == "Options" for row in rows]


def _signature(value) -> str:
    """What ``inspect.signature`` gives, without the quotes of the annotations,
    and without the ``-> None`` of a class."""
    text = re.sub(r"(: |-> )'([^']*)'", r"\1\2", str(inspect.signature(value)))
    return re.sub(r" -> None$", "", text) if inspect.isclass(value) else text


def test_the_page_has_every_public_name_once():
    main = [name for name, _, cells in ROWS if cells["section"] != "Documents"]
    assert sorted(main) == sorted(akademtranslit.__all__)
    of_documents = [name for name, _, cells in ROWS if cells["section"] == "Documents"]
    assert sorted(of_documents) == sorted(documents.__all__)


def test_the_other_modules_have_no_names_of_their_own():
    """A module with an ``__all__`` is public; the page names the two whose names it lists and the other four."""
    public = {}
    for path in PACKAGE.glob("*.py"):
        if path.stem.startswith("__") or "__all__" not in path.read_text(encoding="utf-8"):
            continue
        public[path.stem] = importlib.import_module(f"akademtranslit.{path.stem}")
    assert sorted(public) == ["documents", "forms", "hyphenation", "mend", "spelling"]
    for stem, module in public.items():
        if module is documents:
            continue
        for name in module.__all__:
            assert getattr(akademtranslit, name) is getattr(module, name), (stem, name)


@pytest.mark.parametrize("name, signature, cells", ROWS, ids=[name for name, _, _ in ROWS])
def test_the_signature_is_that_of_the_library(name, signature, cells):
    value = getattr(documents if cells["section"] == "Documents" else akademtranslit, name)
    assert signature == (_signature(value) if callable(value) else "")
    if inspect.isclass(value) and not issubclass(value, tuple):
        # What a class has beside its arguments is named in its row.
        parameters = inspect.signature(value).parameters
        members = [member for member in vars(value) if not member.startswith("_") and member not in parameters]
        assert [member for member in members if f"{member}`" not in cells["What it is"]] == []


def test_every_option_is_explained():
    functions = [value for module in (akademtranslit, documents) for value in map(module.__dict__.get, module.__all__) if inspect.isfunction(value)]
    options = {
        parameter.name for function in functions for parameter in inspect.signature(function).parameters.values()
        if parameter.kind is inspect.Parameter.KEYWORD_ONLY
    }
    assert sorted(row[0].strip("`") for row in OPTIONS) == sorted(options)


def test_the_errors_are_those_the_page_names():
    convert = akademtranslit.convert
    for call in (
        lambda: convert("a", target="x"), lambda: akademtranslit.script_for_tag("ru"),
        lambda: akademtranslit.validate("a", "cyrillic", codes=["x"]), lambda: akademtranslit.normalize_apostrophes("a", "x"),
        lambda: convert("a", protect=5),
    ):
        with pytest.raises(ValueError):
            call()
    for option in ("lexicon", "fold", "skip_russian", "skip_english", "dates"):
        with pytest.raises(TypeError):
            convert("a", **{option: 5})
    with pytest.raises(documents.DocumentError):
        documents.convert_document(b"a")


def test_the_releases_are_in_the_changelog():
    releases = set(re.findall(r"^## (\d+\.\d+\.\d+) ", (REPO / "CHANGELOG.md").read_text(encoding="utf-8"), re.M))
    for text in (row[header.index("Since")] for _, header, rows in TABLES for row in rows):
        assert re.fullmatch(r"\d+\.\d+\.\d+( \(JavaScript \d+\.\d+\.\d+\))?", text), text
        assert set(re.findall(r"[\d.]+", text)) <= releases, text

"""The examples in README.md and in the pages of docs/ run, and give what the page
says they give; the links between them lead somewhere (0.19.0: until then
README.md was the whole documentation, with docs/mend.md)."""

from __future__ import annotations

import doctest
import re
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from document_samples import docx, p  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
README = REPO / "README.md"
DOCS = REPO / "docs"
PAGES = [README, *sorted(DOCS.glob("*.md"))]
GITHUB = "https://github.com/AkademTech/akademtranslit/blob/main/"


def _text(page: Path) -> str:
    return page.read_text(encoding="utf-8")


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_the_examples_of_a_page(page):
    """Each page is a session of its own, so it imports what it uses."""
    result = doctest.testfile(str(page), module_relative=False, encoding="utf-8")
    assert result.failed == 0
    assert result.attempted == len(re.findall(r"^ *>>> ", _text(page), re.M))


def test_the_pages_with_examples():
    """That no page lost its examples: how many of them there are, at least."""
    examples = {page.name: len(re.findall(r"^ *>>> ", _text(page), re.M)) for page in PAGES}
    assert sum(examples.values()) >= 250
    assert [name for name, number in examples.items() if not number] == [
        "api.md", "architecture.md", "command-line.md", "development.md",
    ]


def _maqola() -> None:
    """``maqola.docx`` of the examples, a paper with an English abstract."""
    parts = docx(
        p("Тошкент шаҳрининг шевалари") + p("Мақолада Тош", "кент", " шаҳрининг шевалари ўрганилди.")
        + p("The article describes the dialects of the city of Tashkent.")
    )
    with zipfile.ZipFile("maqola.docx", "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts:
            archive.writestr(name, content)


def test_the_document_example(tmp_path, monkeypatch, capsys):
    """The example of docs/documents.md that converts ``maqola.docx`` (0.11.0)."""
    monkeypatch.chdir(tmp_path)
    _maqola()
    example = re.search(
        r'```python\n([^`]*"maqola\.docx"[^`]*)```\n\n```text\n([^`]*)```', _text(DOCS / "documents.md")
    )
    exec(example[1], {})
    assert capsys.readouterr().out == example[2]
    with zipfile.ZipFile("maqola-2026.docx") as archive:
        new = archive.read("word/document.xml").decode("utf-8")
    assert "".join(re.findall("<w:t[^>]*>([^<]*)", new)) == (
        "Toşkent şahrining şevalariMaqolada Toşkent şahrining şevalari örganildi."
        "The article describes the dialects of the city of Tashkent."
    )


@pytest.mark.parametrize("page, least", [(README, 3), (DOCS / "command-line.md", 7)], ids=["README.md", "command-line.md"])
def test_the_console_examples(page, least, tmp_path, monkeypatch, capsys):
    """Each ``$`` line of a console block gives the lines after it (0.19.0).
    ``printf`` makes the file, ``echo $?`` is the exit code of the command before."""
    from akademtranslit.cli import main

    monkeypatch.chdir(tmp_path)
    _maqola()
    commands, code = 0, None
    for block in re.findall(r"^```console\n(.*?)^```$", _text(page), re.M | re.S):
        for command, output in re.findall(r"^\$ (.*)\n((?:(?!\$ ).*\n)*)", block, re.M):
            commands += 1
            if command.startswith("printf "):
                content, name = re.fullmatch(r'printf "(.*)" > (\S+)', command).groups()
                Path(name).write_bytes(content.replace("\\n", "\n").encode("utf-8"))
                assert output == ""
            elif command == "echo $?":
                assert output == f"{code}\n"
            else:
                program, *arguments = command.split()
                assert program == "akademtranslit"
                code = main(arguments)
                printed = capsys.readouterr()
                assert printed.out + printed.err == output, command
    assert commands >= least


def test_the_report_example_names_the_rules_version():
    """The ``rules:`` line of the ``report`` example is RULES_VERSION (0.8.0)."""
    from akademtranslit import RULES_VERSION

    lines = [line for line in _text(DOCS / "command-line.md").splitlines() if line.startswith("rules: ")]
    assert lines == [f"rules: {RULES_VERSION}"]


def test_the_table_of_known_limitations():
    """Each row of the table of docs/limits.md is what convert gives (0.19.0)."""
    from akademtranslit import convert

    text = _text(DOCS / "limits.md")
    section = text[text.index("### Each limit with an example"):text.index("### More about some of them")]
    rows = re.findall(r"^\| `([^`]+)` \| (\w+) \| `([^`]+)` \| (.+) \|$", section, re.M)
    assert len(rows) == section.count("\n| `") == 35
    for source, target, result, _ in rows:
        assert convert(source, target=target.lower()) == result


def _without_code(text: str) -> str:
    return re.sub(r"^ *```.*?^ *```$", "", text, flags=re.M | re.S)


def _anchors(page: Path) -> set[str]:
    """The anchors GitHub gives the headings of a page."""
    anchors: set[str] = set()
    for heading in re.findall(r"^#{1,6} (.+)$", _without_code(_text(page)), re.M):
        heading = re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", heading)
        anchor = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        assert anchor not in anchors, f"{page.name}: two headings {heading!r}"
        anchors.add(anchor)
    return anchors


def _links(page: Path) -> list[str]:
    return re.findall(r"\]\(([^)\s]+)\)", _without_code(_text(page)))


OTHERS = ["CHANGELOG.md", "CONTRIBUTING.md", "PRIVACY.md", "SECURITY.md", "js/README.md"]


@pytest.mark.parametrize(
    "page", [*PAGES, *(REPO / name for name in OTHERS if (REPO / name).exists())],
    ids=lambda page: page.relative_to(REPO).as_posix(),
)
def test_the_links_of_a_page(page):
    """A link to a file of the repository, or to a heading, has one. What the sdist
    leaves out (js/, cldr/, the word list) is looked for in a clone only."""
    clone = (REPO / "js").is_dir()
    for link in _links(page):
        if link.startswith(GITHUB):
            path, _, anchor = link[len(GITHUB):].partition("#")
            target = REPO / path
        elif "://" in link:
            continue
        else:
            path, _, anchor = link.partition("#")
            target = (page.parent / path).resolve() if path else page
        if not target.exists():
            assert not clone, f"{page.name}: {link}"
            continue
        if anchor:
            assert anchor in _anchors(target), f"{page.name}: {link}"


def test_the_readme_is_short_and_works_on_pypi():
    """At most 400 lines, and no link that only GitHub understands; npm shows
    js/README.md, which has none either."""
    assert len(_text(README).splitlines()) <= 400
    for page in (README, REPO / "js" / "README.md"):
        if page.exists():
            assert [link for link in _links(page) if "://" not in link and not link.startswith("#")] == []


def test_the_readme_lists_every_page():
    text = _text(README)
    table = text[text.index("## Documentation"):text.index("## Security and privacy")]
    for page in DOCS.glob("*.md"):
        assert f"| [{page.name}]({GITHUB}docs/{page.name}) |" in table, page.name

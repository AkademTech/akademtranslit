"""The examples in README.md run, and give what the README says they give; and
those of docs/mend.md (0.18.0)."""

from __future__ import annotations

import doctest
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from document_samples import docx, p  # noqa: E402

README = Path(__file__).resolve().parent.parent / "README.md"


def test_readme_examples():
    result = doctest.testfile(str(README), module_relative=False, encoding="utf-8")
    assert result.attempted > 0
    assert result.failed == 0


def test_the_examples_of_the_page_of_mend():
    result = doctest.testfile(str(README.parent / "docs" / "mend.md"), module_relative=False, encoding="utf-8")
    assert result.attempted > 15
    assert result.failed == 0


def test_readme_report_example_names_the_rules_version():
    """The ``rules:`` line of the ``report`` example under "Command line" is
    RULES_VERSION: a console block, which doctest does not run (0.8.0)."""
    from akademtranslit import RULES_VERSION

    text = README.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.startswith("rules: ")]
    assert lines == [f"rules: {RULES_VERSION}"]


def test_readme_document_examples(tmp_path, monkeypatch, capsys):
    """The two examples that convert ``maqola.docx``, a paper with an English
    abstract, in Python and on the command line (0.11.0)."""
    from akademtranslit.cli import main

    monkeypatch.chdir(tmp_path)
    parts = docx(
        p("Тошкент шаҳрининг шевалари") + p("Мақолада Тош", "кент", " шаҳрининг шевалари ўрганилди.")
        + p("The article describes the dialects of the city of Tashkent.")
    )
    with zipfile.ZipFile("maqola.docx", "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts:
            archive.writestr(name, content)

    text = README.read_text(encoding="utf-8")
    example = re.search(r'```python\n([^`]*"maqola\.docx"[^`]*)```\n\n```text\n([^`]*)```', text)
    exec(example[1], {})
    assert capsys.readouterr().out == example[2]
    with zipfile.ZipFile("maqola-2026.docx") as archive:
        new = archive.read("word/document.xml").decode("utf-8")
    assert "".join(re.findall("<w:t[^>]*>([^<]*)", new)) == (
        "Toşkent şahrining şevalariMaqolada Toşkent şahrining şevalari örganildi."
        "The article describes the dialects of the city of Tashkent."
    )

    Path("maqola-2026.docx").unlink()
    command, report = re.search(r"\$ akademtranslit (document maqola.docx .*)\n([^`]*)```", text).groups()
    assert main(command.split()) == 0
    assert capsys.readouterr().err == report

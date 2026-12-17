"""The examples in README.md run, and give what the README says they give."""

from __future__ import annotations

import doctest
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"


def test_readme_examples():
    result = doctest.testfile(str(README), module_relative=False, encoding="utf-8")
    assert result.attempted > 0
    assert result.failed == 0


def test_readme_report_example_names_the_rules_version():
    """The ``rules:`` line of the ``report`` example under "Command line" is
    RULES_VERSION: a console block, which doctest does not run (0.8.0)."""
    from akademtranslit import RULES_VERSION

    text = README.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.startswith("rules: ")]
    assert lines == [f"rules: {RULES_VERSION}"]

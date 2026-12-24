"""Which golden file and inputs ``cldr/tools/check_cldr.py`` takes (0.10.0).

The check itself needs PyICU, which the test suite does not have: only the
choice of the file and of the inputs is tested here, with a stand-in for the
``icu`` module.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

import akademtranslit

REPO = Path(__file__).resolve().parent.parent
CHECK = REPO / "cldr" / "tools" / "check_cldr.py"


@pytest.fixture
def check_cldr(monkeypatch):
    """The module, loaded with the two constants it reads from ``icu`` at import."""
    if not CHECK.exists():
        pytest.skip("cldr/ is not here")
    directions = types.SimpleNamespace(FORWARD=0, REVERSE=1)
    monkeypatch.setitem(sys.modules, "icu", types.SimpleNamespace(UTransDirection=directions))
    spec = importlib.util.spec_from_file_location("check_cldr", CHECK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _folder(path: Path, *names: str) -> Path:
    for name in names:
        (path / name).write_text("{}", encoding="utf-8")
    return path


def test_the_version_is_compared_as_numbers(check_cldr, tmp_path):
    """By name, golden-0.9.0.json comes after golden-0.10.0.json."""
    folder = _folder(tmp_path, "golden-0.9.0.json", "golden-0.10.0.json", "inputs.json", "tag-inputs.json")
    assert check_cldr.newest_golden(folder).name == "golden-0.10.0.json"
    _folder(tmp_path, "golden-0.10.1.json", "golden-0.2.11.json")
    assert check_cldr.newest_golden(folder).name == "golden-0.10.1.json"
    _folder(tmp_path, "golden-1.0.0.json")
    assert check_cldr.newest_golden(folder).name == "golden-1.0.0.json"


def test_the_golden_file_of_the_repository(check_cldr):
    assert check_cldr.newest_golden(REPO / "golden").name == f"golden-{akademtranslit.__version__}.json"


@pytest.mark.parametrize(
    "name",
    ["golden-new.json", "golden-.json", "golden-0.10.0-rc1.json", "golden-0.10.0 2.json", "golden-v0.10.0.json",
     "golden-0..1.json", "golden-0.10.json.json"],
)
def test_a_name_without_a_version_stops_the_check(check_cldr, tmp_path, name):
    """Not passed over, wherever it would come in the order."""
    folder = _folder(tmp_path, "golden-0.9.0.json", name, "golden-0.10.0.json")
    with pytest.raises(SystemExit) as error:
        check_cldr.newest_golden(folder)
    assert name in str(error.value)


def test_a_folder_without_a_golden_file_stops_the_check(check_cldr, tmp_path):
    with pytest.raises(SystemExit, match="no golden-<version>.json in "):
        check_cldr.newest_golden(_folder(tmp_path, "inputs.json"))


def test_the_check_takes_that_file(check_cldr, tmp_path, monkeypatch):
    """main() reads it: it stops at the version inside, before it needs ICU."""
    (tmp_path / "inputs.json").write_text('{"cases": []}', encoding="utf-8")
    for version in ("0.9.0", "0.10.0"):
        doc = {"library_version": f"made by {version}", "results": {}}
        (tmp_path / f"golden-{version}.json").write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["check_cldr.py", str(tmp_path)])
    with pytest.raises(SystemExit, match="^golden made by 0.10.0 != installed "):
        check_cldr.main()


def test_the_inputs_that_test_only_normalize_are_left_out(check_cldr):
    """They are not Uzbek text; the others stay, in their order."""
    tags = {
        "c1": ["latin_1995"],
        "c2": ["normalize-letters"],
        "c3": ["cyrillic"],
        "c4": ["normalize-signs"],
        "c5": [],
        "c6": ["latin_1995", "normalize-letters"],
        "c7": ["normalize-signs", "cyrillic"],
        "c8": ["latin_2026", "cyrillic"],
        "c9": ["technical-abbreviations", "latin"],  # a word list (0.12.0)
        "c10": ["names", "latin"],  # convert_name (0.12.0)
    }
    cases = [{"id": case_id, "text": "a", "tags": case_tags} for case_id, case_tags in tags.items()]
    kept = check_cldr.uzbek_cases({"cases": cases})
    assert [c["id"] for c in kept] == ["c1", "c3", "c5", "c8"]
    assert kept == [cases[0], cases[2], cases[4], cases[7]]

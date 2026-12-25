"""``syllables`` and ``hyphenate`` (0.13.0), and the patterns for TeX and
LibreOffice that ``tools/make_hyphenation.py`` makes from the same rules."""

from __future__ import annotations

import gzip
import importlib.util
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hyphenation_samples as samples  # noqa: E402
from akademtranslit import Protect, convert, hyphenate, normalize, syllables, validate_counts  # noqa: E402
from akademtranslit.hyphenation import NOT_SUFFIXES, SUFFIX_STARTS, may_open, opens_suffix  # noqa: E402
from akademtranslit.tables import LATIN_1995_ALPHABET  # noqa: E402
from timing import linear  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
TOOL = REPO / "tools" / "make_hyphenation.py"
LEXUZ = REPO / "evaluation" / "lexuz-2026-12" / "lexuz-core-2026-12-06.tsv.gz"
SOFT_HYPHEN = chr(0x00AD)


# --- syllables ----------------------------------------------------------------------


@pytest.mark.parametrize("divided", samples.SYLLABLES + samples.SYLLABLES_2026 + samples.SYLLABLES_CYRILLIC)
def test_syllables(divided):
    assert syllables(divided.replace("|", "")) == divided.split("|")


@pytest.mark.parametrize("start", SUFFIX_STARTS)
def test_a_suffix_opens_a_syllable(start):
    """After a stop or a fricative, and after two consonants (0.15.0)."""
    rest = start.rstrip(".") + ("" if start.endswith(".") or start[-1] in "aiou" else "a")
    for head in ("tob", "dost", "tuq", "tosh"):
        found = hyphenate(head + rest, "|")
        assert found.startswith(head + "|"), (start, found)


@pytest.mark.parametrize("before, after", NOT_SUFFIXES)
def test_a_loanword_with_the_letters_of_a_suffix_is_not_parted_there(before, after):
    head = before[1:] if before.startswith(".") else "ta" + before
    word = head + after.rstrip(".")
    assert "|" not in hyphenate(word, "|")[len(head):len(head) + 2] and syllables(word) is None, word
    assert opens_suffix(f".tob{after.rstrip('.')}.", 4)


@pytest.mark.parametrize("word", samples.NO_ANSWER)
def test_no_answer_where_the_letters_do_not_tell(word):
    assert syllables(word) is None


def test_the_three_orthographies_are_divided_at_the_same_places():
    for divided in samples.SYLLABLES:
        # Ishoq of 2026 shows no orthography: the test after the next one.
        if divided.upper() == divided or "\u2019" in divided or "'" in divided or divided == "Is\u02bc|hoq":
            continue
        word = divided.replace("|", "")
        for target in ("latin_2026", "cyrillic"):
            found = syllables(convert(word, "latin_1995", target))
            assert [convert(part, target, "latin_1995") for part in found] == divided.split("|"), (word, target, found)


def test_syllables_composes_and_keeps_the_case():
    assert syllables("o\u0308qi") == ["\u00f6", "qi"]
    assert syllables("MAKTAB") == ["MAK", "TAB"]


def test_sh_without_a_sign_of_the_orthography_is_one_letter():
    """So in ``latin_2026`` the word alone is read wrongly, and with a letter
    that shows it, or in a text that does, it is not."""
    assert syllables("mushaf") == ["mu", "shaf"]
    assert syllables("mushaf\u015funos") == ["mus", "haf", "\u015fu", "nos"]
    assert hyphenate("mushaf", "-") == "mu-shaf"
    assert hyphenate("mushaf \u015fahar", "-") == "mushaf \u015fa-har"
    assert syllables("Is\u02bchoq") == ["Is\u02bc", "hoq"]


# --- hyphenate ----------------------------------------------------------------------


@pytest.mark.parametrize("marked", samples.HYPHENATED)
def test_hyphenate(marked):
    text = marked.replace("|", "")
    assert hyphenate(text, "|") == marked
    assert hyphenate(text) == marked.replace("|", SOFT_HYPHEN)
    assert hyphenate(marked.replace("|", SOFT_HYPHEN)) == marked.replace("|", SOFT_HYPHEN)


def test_where_syllables_answers_hyphenate_agrees_but_for_single_letters():
    for divided in samples.SYLLABLES + samples.SYLLABLES_2026 + samples.SYLLABLES_CYRILLIC:
        word = divided.replace("|", "")
        if word[1:] != word[1:].lower():
            continue
        found = hyphenate(word, "|")
        places = {len(found[:at].replace("|", "")) for at in range(len(found)) if found[at] == "|"}
        whole = {len(divided[:at].replace("|", "")) for at in range(len(divided)) if divided[at] == "|"}
        assert places <= whole
        for at in whole - places:
            ends = [re.sub("[\u02bb\u02bc'\u2019\u044a\u044c]", "", part) for part in (word[:at], word[at:])]
            assert min(map(len, ends)) == 1, (word, at)


def test_protect():
    assert hyphenate("kitob.uz", "-", protect=False) == "ki-tob.uz"
    assert hyphenate("kitob.uz", "-") == "kitob.uz"
    assert hyphenate("Maktab kitob", "-", protect=Protect(terms=["Maktab"])) == "Maktab ki-tob"
    # The suffix of a protected name is not a word.
    assert hyphenate("SpO2larda", "-") == "SpO2larda"


def test_an_abbreviation_with_a_suffix_stays():
    for text in ("AQSHda", "BMTning", "MChJlarga", "MAKTAB", "McDonald"):
        assert hyphenate(text, "|") == text


def test_words_beside_something_else_stay():
    for text in ("maktab2", "2maktab", "maktab_", "_maktab", "@maktab", "#maktab", "maktab\u0301", "\u200bmaktab", "maktab\u00ad"):
        assert hyphenate(text, "|") == text, ascii(text)
    for text in ("maktab.", "(maktab)", "\u00abmaktab\u00bb", "maktab-maktab", "\U0001f600maktab", "maktab/"):
        assert "|" in hyphenate(text, "|"), ascii(text)


def test_nothing_but_the_marks_changes():
    text = "Maktabimizda\r\n\tyangi  kitoblar bor;  \u201cустоз\u201d va https://misol.uz/a?b=maktab\u2026 \U0001f600"
    assert hyphenate(text).replace(SOFT_HYPHEN, "") == text
    assert hyphenate("") == "" and hyphenate("maktab", "") == "maktab"
    assert hyphenate("o\u0308quvc\u0327i", "|") == "\u00f6quv|\u00e7i"  # composed, as by convert


def test_convert_first_and_hyphenate_after():
    """What the documentation says of a text that has its soft hyphens."""
    assert convert(hyphenate("maktabimiz"), "latin_1995", "cyrillic") == hyphenate("мактабимиз")
    for source, target, word, plain, through in (
        ("latin_1995", "cyrillic", "konsert", "концерт", "кон|серт"),
        ("cyrillic", "latin_1995", "сентябрь", "sentabr", "sen|tyabr"),
        ("cyrillic", "latin_1995", "объект", "obyekt", "ob\u02bc|yekt"),
    ):
        assert convert(word, source, target) == plain
        assert convert(hyphenate(word), source, target) == through.replace("|", SOFT_HYPHEN)
        assert hyphenate(convert(word, source, target), "|").replace("|", "") == plain
    assert normalize(hyphenate("maktab")) != normalize("maktab")
    assert validate_counts(hyphenate("Maktab"), "latin_2026") == {"invisible": 1}


def test_arguments():
    for call in (lambda: syllables(5), lambda: syllables(None), lambda: hyphenate(5), lambda: hyphenate("a", None)):
        with pytest.raises(TypeError):
            call()
    with pytest.raises(ValueError):
        hyphenate("a", protect=5)
    with pytest.raises(TypeError):
        hyphenate("a", "-", False)


@pytest.mark.parametrize("piece", ["maktab ", "maktab", "reklamablar", "\u02bca", "rr", "объе", "ь", "\u00ada", "a.", "\u02bb"])
def test_linear_time(piece):
    linear(lambda n: piece * (n // len(piece)), hyphenate, 40_000)
    linear(lambda n: piece * (n // len(piece)), syllables, 40_000)


# --- the patterns -------------------------------------------------------------------


@pytest.fixture(scope="module")
def tool():
    if not TOOL.exists():
        pytest.skip("no tools/ here")
    spec = importlib.util.spec_from_file_location("make_hyphenation", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_files_are_what_the_tool_makes(tool):
    made = tool.files()
    assert sorted(made) == sorted(path.name for path in tool.FOLDER.iterdir() if path.suffix in (".tex", ".dic"))
    for name, text in made.items():
        assert (tool.FOLDER / name).read_bytes() == text.encode("utf-8"), name


def test_the_form_of_the_files(tool):
    for name, text in tool.files().items():
        lines = text.split("\n")
        if name.endswith(".dic"):
            assert lines[:3] == ["UTF-8", "LEFTHYPHENMIN 2", "RIGHTHYPHENMIN 2"]
        else:
            assert lines[0].startswith(f"% {name}: ") and lines[-2] == "}"
        assert "MIT License" in text and max(map(len, lines)) < 100
        listed = [line for line in lines if line and re.fullmatch(r"\.?[0-9]?(?:[^\W\d_][0-9]?)+\.?", line)]
        assert len(listed) == len(set(listed)) > 1500
        # Two patterns of the same letters would be a mistake for TeX.
        assert len({re.sub("[0-9]", "", line) for line in listed}) == len(listed)


def test_libhyphen_reads_the_dic_as_tex_reads_the_tex(tool):
    """It takes one pattern at each letter: the ``.dic`` files have more."""
    table = tool.read("UTF-8\nLEFTHYPHENMIN 2\nRIGHTHYPHENMIN 2\nabc1de\n1c\n2bc\nb3\n")
    assert tool.places("xabcx", table) == [3] and tool.places_libhyphen("xabcx", table) == []
    assert tool.for_libhyphen(["abc1de", "1c", "2bc", "b3"]) == ["ab3", "a2b1c", "abc1de", "b3", "2b1c", "1c"]
    for orthography, (_, tex, dic, _) in tool.FILES.items():
        ours, theirs = tool.read(tool.files()[tex]), tool.read(tool.files()[dic])
        letters = "".join(sorted({ch for made in ours for ch in made} - {"."}))
        words = [f"{a}{made.strip('.')}{b}" for made in ours for a in ("", "a", "\u043a") for b in ("", "a", "\u0438")]
        words += ["октябрига", "сентябрдан", "oktabriga", "sentabrdan", letters]
        for word in words:
            assert tool.places_libhyphen(word, theirs) == tool.places(word, ours) == tool.places(word, theirs), (orthography, word)


def test_the_reader(tool):
    """Liang's own example, by the patterns of hyphen.tex that match it."""
    table = tool.read("UTF-8\nLEFTHYPHENMIN 2\nRIGHTHYPHENMIN 2\nhy3ph\nhe2n\nhena4\nhen5at\n1na\nn2at\n1tio\n2io\n")
    assert tool.places("hyphenation", table) == [2, 6]


def test_the_patterns_on_the_samples(tool):
    for orthography, words in (
        ("latin_1995", samples.SYLLABLES), ("latin_2026", samples.SYLLABLES_2026), ("cyrillic", samples.SYLLABLES_CYRILLIC),
    ):
        plain = [word.replace("|", "").lower() for word in words if "'" not in word and "\u2019" not in word]
        both, false, missed = tool.compare(orthography, plain)
        assert both > 10 and not false and not missed


def test_the_patterns_never_divide_where_hyphenate_does_not(tool):
    if not LEXUZ.exists():
        pytest.skip("evaluation/lexuz-2026-12 is not in the source distribution")
    rows = [line.split("\t") for line in gzip.decompress(LEXUZ.read_bytes()).decode("utf-8").split("\n")]
    words = sorted({cells[1] for cells in rows if len(cells) > 3 and cells[2] == "word" and int(cells[3]) >= 20})[::4]
    # Words: one that begins with four consonants is an abbreviation with a suffix.
    words = [word for word in words if re.match("[^aeiou]{0,3}[aeiou]", re.sub("sh|ch|g\u02bb", "s", word))]
    assert len(words) > 3000
    for orthography, limit in (("latin_1995", 0), ("latin_2026", 0), ("cyrillic", 0.001)):
        both, false, missed = tool.compare(orthography, [convert(word, "latin_1995", orthography) for word in words])
        assert false == []
        assert both > 5000 and len(missed) <= limit * both


def test_the_patterns_and_the_rules_know_the_same_pairs(tool):
    """Two consonants between two vowels, all of them: the patterns part them
    where the rules do."""
    vowels = ("a", "e", "i", "o", "u", "o\u02bb")
    consonants = [letter for letter in LATIN_1995_ALPHABET if letter not in vowels]
    words = [f"ta{a}{b}at" for a in consonants for b in consonants] + [f"tar{a}{b}at" for a in consonants for b in consonants]
    for orthography in tool.FILES:
        if orthography == "cyrillic":
            words = [word for word in words if not re.search("[yj]|s\u02bch|ts", word)]
        both, false, missed = tool.compare(orthography, [convert(word, "latin_1995", orthography) for word in words])
        assert both > 500 and not false and not missed, (false[:5], missed[:5])


def test_may_open():
    for pair in ("pr", "kl", "st", "sk", "sp", "ps", "kv", "ng", "pt"):
        assert may_open(*pair), pair
    for pair in ("rt", "lm", "md", "nt", "mb", "ss"):
        assert not may_open(*pair), pair

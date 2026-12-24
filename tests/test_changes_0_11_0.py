"""Changes in 0.11.0.

B. English passages: ``english_spans(text)``, the sentences, and the quotes
   and brackets in a sentence, that look English: three words or more, enough
   English function words among them, and no sign of Uzbek (a function word,
   an ending, a letter or a mark). ``convert``, ``convert_detailed``,
   ``to_latin`` and ``to_cyrillic`` take ``skip_english=False``; ``True``
   keeps the passages as they are, as protected spans, from any source.
   ``REASONS`` has ``english-skipped``. ``tools/evaluate_english.py`` measures
   it on ``evaluation/english-2026-12`` and on sentences made of the words of
   ``evaluation/lexuz-2026-12``. The command line has ``convert
   --skip-english``.

The documents of 0.11.0 (``akademtranslit.documents``) have test files of
their own, ``tests/test_documents*.py``.

``js/test/changes-0.11.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

import gzip
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

import pytest

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    REASONS,
    SCRIPTS,
    Protect,
    convert,
    convert_detailed,
    english_spans,
    russian_spans,
    to_cyrillic,
    to_latin,
)
from akademtranslit import english
from akademtranslit.cli import main

REPO = Path(__file__).resolve().parent.parent


def _tool(name):
    """The module ``tools/<name>.py``, with the installed library as its ``lib``."""
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    import akademtranslit

    module.lib = akademtranslit
    return module


evaluate_english = _tool("evaluate_english")
ROWS = evaluate_english.read_rows()

# --- B: english_spans ----------------------------------------------------------------------

# (text, the passages found).
ENGLISH = [
    ("", []),
    ("   \n  ", []),
    ("The role of the family in society.", ["The role of the family in society."]),
    ("  The role of the family in society.  ", ["The role of the family in society."]),
    ("Annotatsiya. The role of the family in society.", ["The role of the family in society."]),
    ("The role of the family in society. Maktab ochildi.", ["The role of the family in society."]),
    ("The role of the family\nMaktab ochildi", ["The role of the family"]),
    ("Where is the nearest pharmacy?!", ["Where is the nearest pharmacy?!"]),
    # The limits: words, signs, two strong words, of with an English spelling.
    ("The city", []),
    ("The old house", []),
    ("From the house", ["From the house"]),
    ("University of Cambridge", ["University of Cambridge"]),
    ("Digital Games", []),
    ("Union of Teachers", ["Union of Teachers"]),  # 0.12.0, and the next: words of names
    ("Limited Liability Company", ["Limited Liability Company"]),
    # In capitals; a word in capitals among others is an abbreviation.
    ("THE HISTORY OF THE CITY", ["THE HISTORY OF THE CITY"]),
    ("THE HISTORY OF QASHQADARYO", []),
    ("WHO, IT, US vakili", []),
    # A sign of Uzbek: a function word, an ending, a mark, a letter.
    ("The role of the family va of the school", []),
    ("The role of the family of the bolalari", []),
    ("The role of the family of the oʻquv", []),
    ("The role of the family of the o'quv", []),
    ("The role of the family of the öquv", []),
    ("The role of the family of the maʼno", []),
    # ... but not in a name, and not at the end of an English word.
    ("Samples were taken by Gʻofurov in the Qashqadaryo region.", ["Samples were taken by Gʻofurov in the Qashqadaryo region."]),
    ("He's been there and doesn't know the way.", ["He's been there and doesn't know the way."]),
    ("He’s been there since ten o’clock with the others.", ["He’s been there since ten o’clock with the others."]),
    # Quotes and brackets in an Uzbek sentence, in Latin and in Cyrillic.
    ("Maqola «The role of water in the city» deb nomlangan.", ["The role of water in the city"]),
    ("Мақола «The role of water in the city» деб номланган.", ["The role of water in the city"]),
    ("Мақола The role of water in the city деб номланган.", ["The role of water in the city"]),
    ("Talabalar “How to write an essay” mavzusida suhbatlashdi.", ["How to write an essay"]),
    ("U „The way to the city“ kitobini oʻqidi.", ["The way to the city"]),
    ('Eshikda "This door is closed" degan yozuv bor.', ["This door is closed"]),
    ("Xalqaro tasnif (International Classification of Functioning) yangilandi.", ["International Classification of Functioning"]),
    ("Xalqaro tasnif [International Classification of Functioning] yangilandi.", ["International Classification of Functioning"]),
    ("Maqola «The role of water in the city deb nomlangan.", []),
    # An English sentence with a quote: whole, or without an Uzbek quote.
    ("The word «river» is used in the text.", ["The word «river» is used in the text."]),
    ("The word «daryolari» is used in the text.", ["The word «", "» is used in the text."]),
    # A reference is one passage; the dot of an initial or an abbreviation ends none.
    (
        "Smith J., Brown A. The role of nutrition // Journal of Medicine. – 2019. – Vol. 12, No. 3. – P. 45–50.",
        ["Smith J., Brown A. The role of nutrition // Journal of Medicine. – 2019. – Vol. 12, No. 3. – P. 45–50."],
    ),
    ("Mr. Smith was in the city.", ["Mr. Smith was in the city."]),
    # A short sentence between two English ones on a line.
    ("This was in the city. Results. They were in the house.", ["This was in the city.", "Results.", "They were in the house."]),
    ("Natijalar. This was in the city.", ["This was in the city."]),
    # Uzbek words that English has too, and names in an Uzbek sentence.
    ("May oyida but va haykallar koʻrgazmasi ochildi.", []),
    ("On is, it his, do but, in no.", []),
    ("The Lancet jurnalida chop etilgan maqola.", []),
    ("Microsoft Word for Mac dasturi yangilandi.", []),
    ("The New York Times gazetasi", []),
]


def found(text):
    return [text[a:b] for a, b in english_spans(text)]


@pytest.mark.parametrize("text, expected", ENGLISH)
def test_english_spans(text, expected):
    assert found(text) == expected
    spans = english_spans(text)
    assert all(a < b for a, b in spans)
    assert all(one[1] <= two[0] for one, two in zip(spans, spans[1:]))


def test_the_evaluation_set():
    """The numbers of evaluation/english-2026-12/README.md, README and docs."""
    result = evaluate_english.measure(ROWS)
    assert sum(result["counts"].values()) == 170
    assert (sum(result["found"].values()), sum(result["counts"].values()) - result["counts"]["uz"]) == (68, 80)  # 57 before 0.12.0
    assert result["found"] == {
        "en-abstract": 19, "en-name": 14, "en-address": 6, "en-reference": 3, "en-title": 11, "en-sentence": 6,
        "en-quote": 9,
    }
    assert result["false"] == {"uz": 0, "en-quote": 0}


@pytest.mark.parametrize("sort", evaluate_english.SORTS)
def test_no_false_signal_in_the_words_of_evaluation(sort):
    """Fewer sentences than the tool makes; the same generator."""
    texts = evaluate_english.made_sentences(sort, 1500)
    assert len(texts) == 3000 and evaluate_english.false_signals(texts) == []


def test_no_false_signal_in_the_other_files_of_evaluation():
    cells = evaluate_english.other_cells()
    assert len(cells) > 300 and evaluate_english.false_signals(cells) == []


def test_the_strong_words_are_no_uzbek_words():
    """Of the words of evaluation/lexuz-2026-12, none is a strong word; of and
    and are, and so are helpers."""
    data = gzip.decompress(evaluate_english.WORDS.read_bytes()).decode("utf-8")
    forms = {line.split("\t")[1] for line in data.split("\n") if line and not line.startswith(("#", "cyrl\t"))}
    assert not english.STRONG_WORDS & forms
    assert english.LINKING_WORDS <= forms and {"but", "may", "in", "it", "his", "on", "do", "no"} <= forms
    assert not (english.STRONG_WORDS | english.HELPER_WORDS | english.LINKING_WORDS) & english.UZBEK_WORDS
    assert not english.STRONG_WORDS & (english.HELPER_WORDS | english.LINKING_WORDS)


# --- B: skip_english ---------------------------------------------------------------------------

SKIP = "Maktab ochildi. The school is in the city. Bolalar keldi."


def test_skip_english():
    assert convert(SKIP, target=CYRILLIC) == "Мактаб очилди. Тҳе счоол ис ин тҳе city. Болалар келди."
    kept = "The school is in the city."
    assert convert(SKIP, target=CYRILLIC, skip_english=True) == f"Мактаб очилди. {kept} Болалар келди."
    assert to_cyrillic(SKIP, skip_english=True) == f"Мактаб очилди. {kept} Болалар келди."
    assert convert("She said that this is hers. Shahar", target=LATIN_2026, skip_english=True) == (
        "She said that this is hers. Şahar"
    )
    assert to_latin("She said that this is hers. Shahar", skip_english=True) == "She said that this is hers. Şahar"


def test_skip_english_is_off_by_default():
    for text, passages in ENGLISH:
        for target in SCRIPTS:
            off = convert(text, target=target)
            assert off == convert(text, target=target, skip_english=False)
            assert [w.reasons for w in convert_detailed(text, target=target) if "english-skipped" in w.reasons] == []
            if not passages:
                assert off == convert(text, target=target, skip_english=True)
    assert convert("She said that this is hers.") == "Şe said that this is hers."


@pytest.mark.parametrize("source", ["auto", *SCRIPTS])
@pytest.mark.parametrize("target", SCRIPTS)
def test_skip_english_from_every_source(source, target):
    """Unlike skip_russian, whatever the source: the passage as it is, byte
    for byte (a decomposed letter, a URL in it)."""
    passage = "The cafe\u0301 is at https://shahar.uz in the city."
    out = convert(f"Maktab. {passage} Bola.", source, target, skip_english=True)
    assert passage in out
    assert out == convert("Maktab.", source, target) + f" {passage} " + convert("Bola.", source, target)


def test_a_passage_does_not_count_for_auto():
    text = "She said that this is the show. Moskva"
    assert convert(text, target=LATIN_2026, skip_english=True).endswith(" Moskva")
    text = "The ship is in the harbour with the fish. Işonç sahar"
    assert convert(text, target=LATIN_1995, skip_english=True) == "The ship is in the harbour with the fish. Ishonch sahar"


def test_both_russian_and_english():
    text = "Мы ещё не закончили работу. The school is in the city. Ҳисобот тайёр."
    assert convert(text, target=LATIN_2026, skip_russian=True, skip_english=True) == (
        "Мы ещё не закончили работу. The school is in the city. Hisobot tayyor."
    )
    # A passage in a Russian one is Russian.
    text = "Мы ещё не знали the way to the city, что делать."
    assert [text[a:b] for a, b in russian_spans(text)] == [text]
    assert found(text) == ["the way to the city,"]
    reasons = {w.reasons for w in convert_detailed(text, skip_russian=True, skip_english=True) if w.reasons}
    assert reasons == {("russian-skipped",)}


def test_the_reason():
    assert REASONS.index("english-skipped") == REASONS.index("russian-skipped") + 1
    words = convert_detailed(SKIP, target=CYRILLIC, skip_english=True)
    assert "".join(w.result for w in words) == convert(SKIP, target=CYRILLIC, skip_english=True)
    skipped = [w for w in words if w.reasons == ("english-skipped",)]
    assert [w.source for w in skipped] == ["The", "school", "is", "in", "the", "city"]
    assert all(w.result == w.source and w.confidence == "certain" and w.alternatives == () for w in skipped)


def test_names_in_an_uzbek_sentence_are_kept_with_terms():
    text = "Limited Liability Company nomi"
    assert found(text) == []
    protect = Protect(terms=["Limited Liability Company"])
    assert convert(text, target=CYRILLIC, protect=protect) == "Limited Liability Company номи"


@pytest.mark.parametrize("bad", [None, 1, 0, "yes"])
def test_skip_english_is_true_or_false(bad):
    for call in (convert, convert_detailed, to_latin, to_cyrillic):
        with pytest.raises(TypeError, match="skip_english must be True or False"):
            call("a", skip_english=bad)


def test_the_command_line(monkeypatch):
    out = io.BytesIO()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(SKIP.encode("utf-8")), encoding="utf-8"))
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(out, encoding="utf-8", write_through=True))
    assert main(["convert", "--to", "cyrillic", "--skip-english"]) == 0
    assert out.getvalue().decode("utf-8") == convert(SKIP, target=CYRILLIC, skip_english=True)


# --- B: linear time ------------------------------------------------------------------------------

LONG = {
    "sentences": "The school is in the city. Maktab ochildi. ",
    "one sentence": "the school of the city and ",
    "open quotes": "«the school of „the city “and [",
    "quotes": "«The school of the city» deb ",
    "between Cyrillic words": "The school of the city мактаб ",
    "dots": "a. b. .",
    "spaces after a dot": "a.      ",
    "letters": "a",
}


@pytest.mark.parametrize("name", LONG)
def test_english_spans_is_linear(name):
    """Eight times the text takes less than 40 times the time (64 for a
    quadratic algorithm; the shortest of three runs)."""
    import time

    def seconds(size):
        text = (LONG[name] * (size // len(LONG[name]) + 1))[:size]
        best = None
        for _ in range(3):
            start = time.perf_counter()
            english_spans(text)
            best = min(best or 1e9, time.perf_counter() - start)
        return best

    assert seconds(160_000) < 40 * max(seconds(20_000), 0.0005)


def test_golden_0_11_0_is_0_10_0():
    """The options are off by default: no output of 0.10.0 changes."""
    old, new = (json.loads((REPO / "golden" / f"golden-{version}.json").read_bytes().decode("utf-8"))
                for version in ("0.10.0", "0.11.0"))
    assert (old["library_version"], new["library_version"]) == ("0.10.0", "0.11.0")
    assert old["rules_version"] == new["rules_version"] == "uz-2026-alphabet+project-2026.12.6"
    for section in ("results", "tags", "scripts"):
        assert old[section] == new[section], section


def test_the_readme_of_the_set_has_the_numbers():
    text = (REPO / "evaluation" / "english-2026-12" / "README.md").read_text(encoding="utf-8")
    assert re.search(r"\| English passages found \| 68 of 80 \(85 %\) \|", text)

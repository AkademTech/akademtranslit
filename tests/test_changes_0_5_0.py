"""Changes in 0.5.0.

* A: a review of the table (``evaluation/lexicon-review-2026-12/review.tsv``,
  ``tools/build_lexicon.py`` step 8) takes six stems out (tasir таьсир),
  makes two take suffixes only (senti, pult) and adds 33 (atelye ателье,
  premyer премьер; sinklin синклин keeps sink цинк out of sinklinal); and
  the first parts of compound words (``prefixes.tsv``) let a stem of the
  table be found after them: fotoobyektiv -> фотообъектив.
* B1: an Uzbek suffix after a token or a term is not protected, and is
  converted: SpO2da -> SpO2да, AslMatnning -> AslMatnнинг with the term.

``js/test/changes-0.5.0.test.js`` has the same tables for the JavaScript port.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

import akademtranslit
from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, Protect, convert, segments, to_cyrillic, to_latin
from akademtranslit.lexicon import Lexicon, builtin
from akademtranslit.rules import lexicon_word_to_cyrillic

REPO = Path(__file__).resolve().parent.parent
REVIEW = REPO / "evaluation" / "lexicon-review-2026-12" / "review.tsv"
PREFIXES = REPO / "evaluation" / "lexicon-review-2026-12" / "prefixes.tsv"
GENERATOR = REPO / "tools" / "build_lexicon.py"

LATIN = (LATIN_1995, LATIN_2026)


def latin_2026(latin: str) -> str:
    return convert(latin, source=LATIN_1995, target=LATIN_2026)


def _rows(path: Path) -> list:
    """The rows of a TSV file of the review, after its ``#`` lines and header."""
    if not path.is_file():
        return []
    rows, header = [], None
    for line in path.read_text(encoding="utf-8").split("\n"):
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if header is None:
            header = fields
            continue
        rows.append(dict(zip(header, fields)))
    return rows


REVIEW_ROWS = _rows(REVIEW)
ADDED = [(row["latn"], row["cyrl"]) for row in REVIEW_ROWS if row["action"] == "add"]
DROPPED = [row["latn"] for row in REVIEW_ROWS if row["action"] == "drop"]
SUFFIXES_ONLY = [row["latn"] for row in REVIEW_ROWS if row["action"] == "suffixes"]
PREFIX_ROWS = [row["prefix"] for row in _rows(PREFIXES)]

needs_the_review = pytest.mark.skipif(not REVIEW_ROWS, reason="evaluation/lexicon-review-2026-12 is not here")


# --- A: the review of the table --------------------------------------------------------


@needs_the_review
def test_the_review_file():
    assert len(REVIEW_ROWS) == 41
    assert (len(DROPPED), len(SUFFIXES_ONLY), len(ADDED)) == (6, 2, 33)
    assert DROPPED == ["tasir", "mamuriy", "taminot", "tamirlash", "qatiy", "suniy"]
    assert SUFFIXES_ONLY == ["senti", "pult"]


@needs_the_review
@pytest.mark.parametrize("latin, cyrillic", ADDED or [("", "")])
def test_an_added_row(latin, cyrillic):
    # Each row is the 1995 spelling of its Cyrillic, and the table writes it so.
    assert convert(cyrillic, source=CYRILLIC, target=LATIN_1995, protect=False) == latin
    assert convert(latin, source=LATIN_1995, target=CYRILLIC) == cyrillic
    assert convert(latin.capitalize(), source=LATIN_1995, target=CYRILLIC) == cyrillic.capitalize()
    assert convert(latin_2026(latin), source=LATIN_2026, target=CYRILLIC) == cyrillic
    assert to_cyrillic(latin) == cyrillic


@needs_the_review
def test_the_review_in_the_table():
    table = builtin()
    stems = {stem: (alone, before, only) for stem, alone, before, only in table.items()}
    assert not set(DROPPED) & set(stems)
    assert all(stems[stem][2] for stem in SUFFIXES_ONLY)
    for latin, cyrillic in ADDED:
        assert stems[latin] == (cyrillic, cyrillic, False), latin


# The examples of the review: what the dropped, suffixes-only and blocking rows change.
REVIEW_WORDS = [
    ("tasir-tusur", "тасир-тусур"),  # tasir таьсир is dropped
    ("mamuriy", "мамурий"),  # maʼmuriy is the word; маьмурий was lex.uz without the tutuq
    ("sentimental", "сентиментал"),  # senti центи takes suffixes only
    ("pultopar", "пултопар"),  # pult пульт takes suffixes only: pul + topar
    ("pultlari", "пультлари"),
    ("sinkretik", "синкретик"),  # sinkret keeps sink цинк out
    ("sink", "цинк"),
    ("sinklinal", "синклинал"),
    ("sinkopa", "синкопа"),
    ("konkistadorlar", "конкистадорлар"),  # konkistador keeps konki коньки out
    ("konkida", "конькида"),
    ("premyer-ministr", "премьер-министр"),
    ("atelye", "ателье"),
    ("felyeton", "фельетон"),
    # Uzbek compounds with ye keep е: they are not in the review.
    ("oqyelka", "оқелка"),
    ("gulyetim", "гулетим"),
]


@pytest.mark.parametrize("latin, cyrillic", REVIEW_WORDS)
@pytest.mark.parametrize("source", LATIN)
def test_the_review_on_words(latin, cyrillic, source):
    text = latin if source == LATIN_1995 else latin_2026(latin)
    assert convert(text, source=source, target=CYRILLIC) == cyrillic


# --- A: the prefixes of compound words ------------------------------------------------

COMPOUNDS = [
    ("fotoobyektiv", "фотообъектив"),
    ("kinopremyera", "кинопремьера"),
    ("avtoinspeksiya", "автоинспекция"),
    ("aerostansiya", "аэростанция"),
    ("ultrafiltr", "ультрафильтр"),  # ultra is a stem of the table: ультра
    ("teleintervyu", "телеинтервью"),
    ("Fotoobyektivlar", "Фотообъективлар"),
    ("KINOPREMYERA", "КИНОПРЕМЬЕРА"),
]

# As 0.4.1 writes them: a rest of three letters or fewer, a longer stem of the
# table, a rest that begins with no stem, and geosinklinal, where the review's
# sinklin keeps sink цинк out (without it, геоцинклинал).
NOT_COMPOUNDS = [
    ("telefon", "телефон"),
    ("avtobus", "автобус"),
    ("antiqa", "антиқа"),
    ("geolog", "геолог"),
    ("postda", "постда"),
    ("avtomobil", "автомобиль"),
    ("transport", "транспорт"),
    ("monopoliya", "монополия"),
    ("biologiya", "биология"),
    ("geosinklinal", "геосинклинал"),
]


@pytest.mark.parametrize("latin, cyrillic", COMPOUNDS + NOT_COMPOUNDS)
@pytest.mark.parametrize("source", LATIN)
def test_compounds(latin, cyrillic, source):
    text = latin if source == LATIN_1995 else latin_2026(latin)
    assert convert(text, source=source, target=CYRILLIC) == cyrillic


@pytest.mark.parametrize("latin", [latin for latin, _ in COMPOUNDS])
def test_compounds_need_the_table(latin):
    # Without the table, the rules alone, as before.
    assert convert(latin, source=LATIN_1995, target=CYRILLIC, lexicon=False) == convert(
        latin, source=LATIN_1995, target=CYRILLIC, lexicon=Lexicon("")
    )


@pytest.mark.skipif(not PREFIX_ROWS, reason="evaluation/lexicon-review-2026-12 is not here")
def test_the_table_has_the_prefixes_of_the_file():
    assert len(PREFIX_ROWS) == 49
    assert builtin().prefixes == tuple(PREFIX_ROWS)


def test_a_lexicon_of_ones_own_has_no_prefixes():
    table = Lexicon("obyekt объект\n")
    assert table.prefixes == ()
    assert lexicon_word_to_cyrillic("fotoobyektiv", table) == "фотообектив"
    assert lexicon_word_to_cyrillic("fotoobyektiv", Lexicon("obyekt объект\n", "", ("foto",))) == "фотообъектив"


def test_lexicon_prefixes_must_be_strings():
    with pytest.raises(TypeError):
        Lexicon("", "", "foto")
    with pytest.raises(TypeError):
        Lexicon("", "", ("foto", ""))
    with pytest.raises(TypeError):
        Lexicon("", "", ("foto", 1))


@pytest.mark.parametrize("entries, prefixes, word, cyrillic", [
    # The prefix's Cyrillic: the table's if it is a stem of it, the rules' otherwise.
    ("ultra ультра\nfiltr фильтр\n", ("ultra",), "ultrafiltr", "ультрафильтр"),
    ("filtr фильтр\n", ("elektro",), "elektrofiltr", "электрофильтр"),
    # A rest of four letters, and of three.
    ("bust бюст\n", ("avto",), "avtobust", "автобюст"),
    ("bus бусс\n", ("avto",), "avtobus", "автобус"),
    # A longer stem of the table that begins the word.
    ("avtomobil автомобиль\nmobil мобил\n", ("avto",), "avtomobil", "автомобиль"),
    # The rest must begin with a stem; a stem that takes suffixes only, before suffixes only.
    ("sex+ цех\n", ("mini",), "minisexlar", "миницехлар"),
    ("sex+ цех\n", ("mini",), "minisexrli", "минисехрли"),
    # The prefix ends where a letter ends: in mashoxlik, mas ends inside sh.
    ("hoxlik ҳохлик\n", ("mas",), "mashoxlik", "машохлик"),
    ("hoxlik ҳохлик\n", ("ma",), "mahoxlik", "маҳохлик"),
    # The longest prefix that gives a compound.
    ("obyekt объект\n", ("foto", "fotoo"), "fotoobyekt", "фотообъект"),
    # A stem, a block: sink alone makes геоцинклинал.
    ("sink цинк\n", ("geo",), "geosinklinal", "геоцинклинал"),
    ("sink цинк\nsinklin синклин\n", ("geo",), "geosinklinal", "геосинклинал"),
])
def test_the_compound_rule(entries, prefixes, word, cyrillic):
    assert lexicon_word_to_cyrillic(word, Lexicon(entries, "test", prefixes)) == cyrillic


# --- A: the generator, step 8 -------------------------------------------------------------


@pytest.fixture(scope="module")
def bl():
    if not GENERATOR.is_file():
        pytest.skip("tools/ is not here")
    spec = importlib.util.spec_from_file_location("build_lexicon_050", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.lib = akademtranslit
    return module


def _review(bl, *rows):
    return [bl.Pair(cyrl, latn, "review", 0, 0, {"latn": latn, "action": action, "cyrl": cyrl, "note": ""})
            for latn, action, cyrl in rows]


def _build(bl, rows, review):
    pairs = bl.prepare([bl.Pair(*row) for row in rows])
    return bl.build(pairs, review=review)


OBYEKT = [("объект", "obyekt", "word", 100, 10), ("объектлари", "obyektlari", "word", 50, 10)]


def test_step_8_drop_and_suffixes(bl):
    rows = OBYEKT + [("цех", "sex", "word", 100, 10), ("цехлар", "sexlar", "word", 50, 10)]
    result = _build(bl, rows, _review(bl, ("obyekt", "drop", ""), ("sex", "suffixes", ""), ("budjet", "drop", "")))
    assert result["entries"] == [("sex", "цех", "цех", True)]
    review = result["review"]
    assert review["dropped"] == ["obyekt"] and review["suffixes"] == ["sex"]
    assert [row.latn for row in review["absent"]] == ["budjet"]


def test_step_8_add(bl):
    review = _review(
        bl,
        ("atelye", "add", "ателье"),  # added
        ("kitob", "add", "китоб"),  # the rules write it so already
        ("patsient", "add", "пациент"),  # not the 1995 spelling: patsiyent
        ("obyekt", "add", "обьект"),  # in place of the entry from the pairs
    )
    result = _build(bl, OBYEKT, review)
    assert {entry[0]: entry[1] for entry in result["entries"]} == {"atelye": "ателье", "obyekt": "обьект"}
    report = result["review"]
    assert report["added"] == ["atelye", "obyekt"]
    assert [row.latn for row in report["right"]] == ["kitob"]
    assert [row.latn for row in report["not_1995"]] == ["patsient"]
    assert [(row.latn, entry[1]) for row, entry in report["conflicts"]] == [("obyekt", "объект")]


def test_step_8_an_added_row_takes_the_break_check(bl):
    # sex цех would write sexrli цехрли, which the rules write right: it takes suffixes only.
    rows = [("сехрли", "sexrli", "word", 100, 10), ("цехлар", "sexlar", "word", 5, 1)]
    result = _build(bl, rows, _review(bl, ("sex", "add", "цех")))
    assert ("sex", "цех", "цех", True) in result["entries"]
    assert result["review"]["suffixes_only"] == ["sex"]


@needs_the_review
def test_the_files_of_the_review(bl):
    rows = bl.read_review(REVIEW)
    assert [row.row["action"] for row in rows].count("add") == 33
    assert bl.read_prefixes(PREFIXES) == PREFIX_ROWS


# --- B1: a suffix after a token or a term ------------------------------------------------

TOKEN_SUFFIXES = [
    ("SpO2da", "SpO2да"),
    ("mmHgga", "mmHgга"),
    ("ChatGPTda", "ChatGPTда"),
    ("iPhoneni", "iPhoneни"),
    ("SpO2dagi", "SpO2даги"),  # the longest suffix: SpO2 + dagi
    ("SpO2i", "SpO2и"),  # one letter after a digit
    ("B12dan", "B12дан"),
    ("COVID19ga", "COVID19га"),
    ("3Di", "3Dи"),  # one letter after a capital that follows no lowercase letter
    # WiF + ida would leave a capital after a lowercase letter; WiFi + da does not.
    ("WiFida", "WiFiда"),
    ("PhDga", "PhDга"),  # no other split: PhD + ga
    ("pHda", "pHда"),
    # Not split: one letter after a capital that follows a lowercase letter
    # (Fi), no suffix, a suffix after an apostrophe, a capital in the suffix.
    ("WiFi", "WiFi"),
    ("HiFi", "HiFi"),
    ("HbA1c", "HbA1c"),
    ("pHi", "pHi"),
    ("SpO2'da", "SpO2'da"),
    ("ChatGPTDA", "ChatGPTDA"),
    ("iPhonex", "iPhonex"),
]


@pytest.mark.parametrize("word, cyrillic", TOKEN_SUFFIXES)
def test_a_suffix_after_a_token(word, cyrillic):
    assert to_cyrillic(word) == cyrillic
    assert convert(word, source=LATIN_1995, target=CYRILLIC) == cyrillic
    # The Latin is the same in both orthographies, unless the suffix has sh or ch.
    assert to_latin(word) == to_latin(word, variant=LATIN_1995) == word


def test_a_suffix_after_a_token_is_a_piece_of_its_own():
    assert segments("SpO2dagi va pH") == [("SpO2", "token"), ("dagi va ", None), ("pH", "token")]
    assert segments("iPhoneni") == [("iPhone", "token"), ("ni", None)]
    assert segments("WiFi") == [("WiFi", "token")]
    assert segments("SpO2'da") == [("SpO2'da", "token")]
    # Converted with the text: in latin_2026, ch is ç.
    assert to_latin("SpO2chi") == "SpO2çi"
    assert to_latin("SpO2chi", variant=LATIN_1995) == "SpO2chi"


@pytest.mark.parametrize("word, terms, cyrillic", [
    ("NIHSSga", (), "НИҲССга"),  # no term: converted, as before
    ("NIHSSga", ("NIHSS",), "NIHSSга"),
    ("AslMatnning", ("AslMatn",), "AslMatnнинг"),
    ("Facebookda", ("Facebook",), "Facebookда"),
    ("NIHSSGA", ("NIHSS",), "НИҲССГА"),  # a suffix is lowercase
    ("NIHSSi", ("NIHSS",), "NIHSSи"),
    ("Matnlar", ("Matn",), "Matnлар"),
    ("Matnx", ("Matn",), "Матнх"),  # no suffix: not the term
])
def test_a_suffix_after_a_term(word, terms, cyrillic):
    assert to_cyrillic(word, protect=Protect(tokens=False, terms=terms)) == cyrillic


def test_a_suffix_after_a_term_is_a_piece_of_its_own():
    terms = Protect(terms=("NIHSS",))
    assert segments("NIHSSga, NIHSS", terms) == [("NIHSS", "term"), ("ga, ", None), ("NIHSS", "term")]
    # A shorter term, where the longest is followed by no suffix: Matl + ar, Mat + lar.
    assert segments("Matlar", Protect(tokens=False, terms=("Mat", "Matl"))) == [("Mat", "term"), ("lar", None)]
    assert segments("Matlar", Protect(tokens=False, terms=("Matl",))) == [("Matlar", None)]


# --- B2: a Roman numeral and a suffix --------------------------------------------------------

ROMAN_SUFFIXES = [
    ("IIIda", "IIIда"),
    ("IVga", "IVга"),
    ("XXIda", "XXIда"),
    ("XIXda", "XIXда"),
    ("MMXXVIdagi", "MMXXVIдаги"),
    ("IIi", "IIи"),  # a suffix of one letter after a numeral
    ("XXI asrning IIIda", "XXI асрнинг IIIда"),
    # As 0.4.1: no suffix (asrda, a), a capital in the suffix, a numeral that
    # is not well formed, one letter (a name, Ida; I-da as before).
    ("XIXasrda", "ХИХасрда"),
    ("IIa", "ИИа"),
    ("XXIDA", "ХХИДА"),
    ("IIIIda", "ИИИИда"),
    ("Ida", "Ида"),
    ("I-da", "И-да"),
    ("Vga", "Вга"),
]


@pytest.mark.parametrize("text, cyrillic", ROMAN_SUFFIXES)
@pytest.mark.parametrize("source", LATIN + ("auto",))
def test_a_roman_numeral_with_a_suffix(text, cyrillic, source):
    if source == LATIN_2026:
        text = latin_2026(text)
    assert convert(text, source=source, target=CYRILLIC) == cyrillic


def test_a_roman_numeral_with_a_suffix_in_latin():
    # Latin targets keep the numeral, as they keep every capital word.
    assert to_latin("IIIda va XXIdagi") == to_latin("IIIda va XXIdagi", variant=LATIN_1995) == "IIIda va XXIdagi"
    # With a numeral of one letter after a capitalised word (Pyotr I), as before.
    assert to_cyrillic("Pyotr I-da") == "Пётр I-да"

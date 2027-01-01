"""Changes in 0.5.0.

* A: a review of the table (``evaluation/lexicon-review-2026-12/review.tsv``,
  ``tools/build_lexicon.py`` step 8) takes six stems out (tasir таьсир),
  makes two take suffixes only (senti, pult) and adds 33 (atelye ателье,
  premyer премьер; sinklin синклин keeps sink цинк out of sinklinal); and
  the first parts of compound words (``prefixes.tsv``) let a stem of the
  table be found after them: fotoobyektiv -> фотообъектив.
* B1: an Uzbek suffix after a token that ends in a digit or in two capitals,
  or after a term, is not protected, and is converted: SpO2da -> SpO2да,
  ChatGPTda -> ChatGPTда, AslMatnning -> AslMatnнинг with the term; any
  other token is whole, as 0.4.1 has it (eLearning, mmHgga), but for the
  names of a list since 0.19.0 (iPhoneni).

``js/test/changes-0.5.0.test.js`` has the same tables for the JavaScript port.
"""

from __future__ import annotations

import importlib.util
import json
import unicodedata
from pathlib import Path

import pytest

import akademtranslit
from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, Protect, convert, rules, segments, to_cyrillic, to_latin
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
    ("sinklinallar", "синклиналлар"),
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
    ("geosinklinallar", "геосинклиналлар"),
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

# A token is split only where it plainly ends: in a digit, or in two capitals
# (a capital after a capital or a digit); the suffix is all the lowercase
# letters after it, of any length.
TOKEN_SUFFIXES = [
    ("SpO2da", "SpO2да"),
    ("SpO2dagi", "SpO2даги"),  # the longest suffix: SpO2 + dagi
    ("SpO2i", "SpO2и"),  # one letter after a digit
    ("ChatGPTda", "ChatGPTда"),
    ("iOSda", "iOSда"),
    ("3Dda", "3Dда"),  # a capital after a digit
    ("3Di", "3Dи"),
    ("B12dan", "B12дан"),
    ("COVID19ga", "COVID19га"),
    ("AkademIDning", "AkademIDнинг"),
    ("ChatGPTi", "ChatGPTи"),
    # The names of tables.TECHNICAL_NAMES (0.12.0; whole before).
    ("GitHubda", "GitHubда"),
    ("WiFida", "WiFiда"),
    # Those of tables.MIXED_CASE_NAMES (0.19.0; whole before).
    ("iPhoneni", "iPhoneни"),
    ("YouTubeda", "YouTubeда"),
    ("PhDga", "PhDга"),
]

# Any other token is whole, its suffix too, as 0.4.1 has it: one that ends in a
# lowercase letter or in one capital after a lowercase letter.
WHOLE_TOKENS = [
    "eLearning",
    "iBanking",
    "mBanking",
    "eKundalik",
    "eTalim",
    "eSim",
    "eGovda",
    "AkademTechda",
    "pHda",
    "mmHgga",
    "WiFi",
    "HiFida",
    "IgGga",
    # No suffix, a suffix after an apostrophe, a capital in the suffix.
    "HiFi",
    "HbA1c",
    "pHi",
    "SpO2'da",
    "ChatGPTDA",
    "iPhonex",
]


@pytest.mark.parametrize("word, cyrillic", TOKEN_SUFFIXES + [(word, word) for word in WHOLE_TOKENS])
def test_a_suffix_after_a_token(word, cyrillic):
    assert to_cyrillic(word) == cyrillic
    assert convert(word, source=LATIN_1995, target=CYRILLIC) == cyrillic
    # The Latin is the same in both orthographies, unless the suffix has sh or ch.
    assert to_latin(word) == to_latin(word, variant=LATIN_1995) == word


@pytest.mark.parametrize("word", WHOLE_TOKENS)
def test_a_token_that_does_not_plainly_end_is_whole(word):
    assert segments(word) == [(word, "token")]


def test_a_suffix_after_a_token_is_a_piece_of_its_own():
    assert segments("SpO2dagi va pH") == [("SpO2", "token"), ("dagi va ", None), ("pH", "token")]
    assert segments("3Dda") == [("3D", "token"), ("da", None)]
    assert segments("iPhoneni") == [("iPhone", "token"), ("ni", None)]  # whole until 0.19.0
    assert segments("SpO2'da") == [("SpO2'da", "token")]
    # Converted with the text: in latin_2026, ch is ç.
    assert to_latin("SpO2chi") == "SpO2çi"
    assert to_latin("SpO2chi", variant=LATIN_1995) == "SpO2chi"


# A term with its suffix is as long as the word, and a term comes before a
# token: the token that is the whole word (mmHgga) gives way.
TERMS_OVER_TOKENS = [
    ("mmHgga", ("mmHg",), "mmHgга"),
    ("WiFida", ("WiFi",), "WiFiда"),
    ("iPhoneni", ("iPhone",), "iPhoneни"),
    ("eLearningda", ("eLearning",), "eLearningда"),
    ("AslMatnning", ("AslMatn",), "AslMatnнинг"),
    ("ChatGPTda", ("Chat",), "ChatGPTда"),  # Chat is not the term here: G follows
    ("AslMatn'ning", ("AslMatn",), "AslMatn'ning"),  # the token is longer, as 0.4.1
]


@pytest.mark.parametrize("word, terms, cyrillic", TERMS_OVER_TOKENS)
def test_a_term_with_its_suffix_wins_over_a_token(word, terms, cyrillic):
    assert to_cyrillic(word, protect=Protect(terms=terms)) == cyrillic


def test_a_term_with_its_suffix_is_two_pieces():
    assert segments("mmHgga va WiFi", Protect(terms=("mmHg", "WiFi"))) == [
        ("mmHg", "term"), ("ga va ", None), ("WiFi", "term"),
    ]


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
    ("XXXIXda", "XXXIXда"),  # 39, the largest of I, V and X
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
    # As 0.4.1: a numeral with L, C, D or M before a suffix is a word, most
    # often an Uzbek abbreviation (DXX, Davlat xavfsizlik xizmati).
    ("DXXga", "ДХХга"),
    ("MXXning", "МХХнинг"),
    ("MIXda", "МИХда"),
    ("DIVga", "ДИВга"),
    ("LIda", "ЛИда"),
    ("MDga", "МДга"),
    ("MMlar", "ММлар"),
    ("LXda", "ЛХда"),
    ("XLga", "ХЛга"),
    ("XLIda", "ХЛИда"),
    ("MMXXVIdagi", "ММХХВИдаги"),
    # With c: capitals with c stay as they are (B3), and since 0.19.0 the
    # suffix after them is converted.
    ("CDda", "CDда"),
    ("XCIXda", "XCIXда"),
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


# --- B3: words with c or w ------------------------------------------------------------------

FOREIGN = [
    ("Facebookda", "Facebookda", "Facebookda"),
    ("COVID-19ga", "COVID-19га", "COVID-19ga"),
    ("WHOning", "WHOнинг", "WHOning"),  # an abbreviation in capitals: whole until 0.19.0
    ("Microsoft", "Microsoft", "Microsoft"),
    ("Chicago", "Chicago", "Chicago"),  # was Чиcаго, Çicago
    ("show", "show", "show"),  # was шоw, şow
    ("web-sayt", "web-сайт", "web-sayt"),  # each part of a hyphenated word on its own
    ("kyc", "kyc", "kyc"),
    ("face-id", "face-ид", "face-id"),
    ("Wo'rd", "Wo'rd", "Wo'rd"),  # as it is, the apostrophe too
    # The c of ch is Uzbek: as before.
    ("Chilonzor", "Чилонзор", "Çilonzor"),
    ("choy", "чой", "çoy"),
    ("MChJ", "МЧЖ", "MÇJ"),
]


@pytest.mark.parametrize("latin, cyrillic, latin_2026_form", FOREIGN)
def test_a_word_with_c_or_w(latin, cyrillic, latin_2026_form):
    assert to_cyrillic(latin) == cyrillic
    assert convert(latin, source=LATIN_1995, target=CYRILLIC) == cyrillic
    assert to_latin(latin) == convert(latin, source=LATIN_1995, target=LATIN_2026) == latin_2026_form
    if rules.foreign_word(latin):
        # From 2026 and within one orthography too.
        assert convert(latin, source=LATIN_2026, target=LATIN_1995) == latin
        assert convert(latin, source=LATIN_1995, target=LATIN_1995) == latin


# Any other Latin letter that Uzbek does not have keeps the word as it is too
# (c0949-c0952 of the golden inputs: 0.4.1 gave Нóкис, áке, úй, қоńıр).
OTHER_LATIN = [
    ("Nókis", "Nókis", "Nókis"),
    ("áke", "áke", "áke"),
    ("úy", "úy", "úy"),
    ("qońır", "qońır", "qońır"),
    ("Nókisda", "Nókisda", "Nókisda"),
    ("Kóshe", "Kóshe", "Kóshe"),  # sh too: the word is not Uzbek
    ("Straße", "Straße", "Straße"),
    ("İstanbul", "İstanbul", "İstanbul"),  # capital I with a dot (0.4.1: И̇станбул)
    ("Ŏzbekiston", "Ŏzbekiston", "Ŏzbekiston"),  # o with breve: a look-alike, not an accepted form
    ("Nókis-shahar", "Nókis-шаҳар", "Nókis-şahar"),  # each part on its own
]


@pytest.mark.parametrize("latin, cyrillic, latin_2026_form", OTHER_LATIN)
def test_a_word_with_another_latin_letter(latin, cyrillic, latin_2026_form):
    assert to_cyrillic(latin) == cyrillic
    assert convert(latin, source=LATIN_1995, target=CYRILLIC) == cyrillic
    assert convert(latin, source="auto", target=CYRILLIC) == cyrillic
    assert to_latin(latin) == latin_2026_form
    assert convert(latin_2026_form, source=LATIN_2026, target=LATIN_1995) == latin


def test_the_latin_letters_of_uzbek():
    assert rules.UZBEK_LATIN_LETTERS == frozenset(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "ğöşçĞÖŞÇ"
        "ōǒșŌǑȘ"  # o with macron and caron, s with comma below
    )
    # The other forms of ö and ş that the library accepts are Uzbek: converted.
    assert convert("Ōzbekiston Toșkent Ǒrta", source=LATIN_2026, target=CYRILLIC) == "Ўзбекистон Тошкент Ўрта"
    assert convert("Özbekiston Şahar Çorak Ğalaba", source=LATIN_2026, target=CYRILLIC) == "Ўзбекистон Шаҳар Чорак Ғалаба"
    # The marks are not letters: any form of them is Uzbek.
    for word in ("o'zbek", "o‘zbek", "o`zbek", "maʼno", "ma´no", "maʹno"):
        assert not rules.foreign_word(word), word
    for word in ("Nókis", "qońır", "ı", "İ", "ß", "ñ", "é", "ü", "ø", "ǵ", "ﬁ", "Ŏ"):
        assert rules.foreign_word(word), word


def test_a_word_with_c_or_w_in_latin_2026():
    assert convert("Çicago va Microsoft", source=LATIN_2026, target=CYRILLIC) == "Çicago ва Microsoft"
    assert convert("Microsoft va şahar", source=LATIN_2026, target=LATIN_1995) == "Microsoft va shahar"


def test_a_word_with_c_or_w_takes_a_term_for_its_suffix():
    assert to_cyrillic("Facebookda", protect=Protect(terms=("Facebook",))) == "Facebookда"
    assert to_cyrillic("WHOning", protect=Protect(terms=("WHO",))) == "WHOнинг"


def test_validate_is_as_before_on_words_with_c_or_w():
    from akademtranslit import migration_report, validate

    assert validate("Chicago", "latin_2026") == [(0, 7, "digraph", "Çicago")]
    assert validate("show", "latin_2026") == [(0, 4, "digraph", "şow")]
    assert validate("Wo'rd", "latin_1995") == [(0, 5, "mark-form", "Woʻrd")]
    assert validate("Тошкент Wo'rd", "cyrillic") == [(8, 13, "latin-1995-word", "Wўрд")]
    # migration_report counts what the conversion does: Chicago stays.
    report = migration_report("show va Chicago")
    assert report["result"] == "show va Chicago" and report["changed"] == 0


# --- B4: Protect(case_insensitive=...) -------------------------------------------------------


def test_case_insensitive_terms():
    # Tokens off: NiHsS would be a token anyway.
    plain = Protect(tokens=False, terms=("NIHSS",))
    any_case = Protect(tokens=False, terms=("NIHSS",), case_insensitive=True)
    text = "NIHSS, nihss, Nihssga, NiHsS"
    assert to_cyrillic(text, protect=plain) == "NIHSS, ниҳсс, Ниҳссга, НиҲсС"
    # The text is kept as it is written. Since 0.5.1 a suffix follows a term
    # only in the term's own case: Nihssga is a word and is converted (0.5.0
    # gave Nihssга), and aslmatnning is one piece (0.5.0: aslmatn + ning).
    assert to_cyrillic(text, protect=any_case) == "NIHSS, nihss, Ниҳссга, NiHsS"
    assert segments("aslmatnning", Protect(terms=("AslMatn",), case_insensitive=True)) == [
        ("aslmatnning", None),
    ]
    assert segments("AslMatnning", Protect(terms=("AslMatn",), case_insensitive=True)) == [
        ("AslMatn", "term"), ("ning", None),
    ]
    # Cyrillic terms too, and a suffix stays lowercase.
    assert segments("ЎЗБЕК ўзбек", Protect(terms=("Ўзбек",), case_insensitive=True)) == [
        ("ЎЗБЕК", "term"), (" ", None), ("ўзбек", "term"),
    ]
    assert to_cyrillic("NIHSSGA", protect=any_case) == "НИҲССГА"


def test_case_insensitive_is_a_setting():
    import pickle

    any_case = Protect(terms=("NIHSS",), case_insensitive=True)
    assert any_case.case_insensitive is True and Protect().case_insensitive is False
    assert repr(any_case) == "Protect(terms=('NIHSS',), case_insensitive=True)"
    assert repr(Protect(terms=("NIHSS",))) == "Protect(terms=('NIHSS',))"
    assert any_case == Protect(terms=("NIHSS",), case_insensitive=1)
    assert any_case != Protect(terms=("NIHSS",))
    assert hash(any_case) == hash(Protect(terms=("NIHSS",), case_insensitive=True))
    assert len({any_case, Protect(terms=("NIHSS",))}) == 2
    assert pickle.loads(pickle.dumps(any_case)) == any_case
    assert pickle.loads(pickle.dumps(any_case)).case_insensitive is True
    with pytest.raises(AttributeError):
        any_case.case_insensitive = False
    # No terms: nothing to match, in any case.
    assert segments("NIHSS", Protect(tokens=False, case_insensitive=True)) == [("NIHSS", None)]


def test_a_protect_pickled_by_0_4_1_still_loads():
    # 0.4.1 pickled a Protect as _rebuild with eight arguments.
    from akademtranslit.protect import _rebuild

    old = _rebuild(True, True, True, True, True, True, False, ("AslMatn",))
    assert old == Protect(tokens=False, terms=("AslMatn",)) and old.case_insensitive is False


def _script_of(ch: str):
    """``"L"`` for a Latin letter (its Unicode name begins with LATIN: a-z,
    and ó, á, ú, ń, ı of c0949-c0952 too), ``"C"`` for a Cyrillic letter."""
    if not ch.isalpha():
        return None
    if unicodedata.name(ch, "").startswith("LATIN "):
        return "L"
    return "C" if unicodedata.name(ch, "").startswith("CYRILLIC") else None


def _mixed(word: str) -> bool:
    return {_script_of(ch) for ch in word} - {None} == {"L", "C"}


def _a_suffix_after_latin(word: str, text: str, before: str = "") -> bool:
    """Latin and then a Cyrillic suffix: a token or a term of ``text`` (B1),
    a Roman numeral (B2), or a technical abbreviation or name, which may be
    beside another in the text ``before`` (0.12.0)."""
    cut = next(i for i, ch in enumerate(word) if _script_of(ch) == "C")
    head, tail = word[:cut], word[cut:]
    if any(_script_of(ch) == "L" for ch in tail):
        return False
    latin = head + convert(tail, source=CYRILLIC, target=LATIN_1995)
    kept = rules.technical_abbreviation(latin, LATIN_1995, latin, len(latin), before)
    if rules.roman_numeral_suffix(latin) is not None or kept is not None:
        return True
    return (head, "token") in segments(text) or (head, "term") in segments(text)


def test_no_word_of_latin_text_comes_out_in_both_scripts():
    """The golden inputs with no Cyrillic letter, to Cyrillic: no word of the
    output has a Latin and a Cyrillic letter, but a token or a term with its
    suffix (B1) and a Roman numeral with its suffix (B2)."""
    doc = json.loads((REPO / "golden" / "inputs.json").read_bytes().decode("utf-8"))
    checked = 0
    for case in doc["cases"]:
        text = case["text"]
        if any(_script_of(ch) == "C" for ch in text):
            continue
        checked += 1
        sources = ["auto"] + [o for o in LATIN if o in case["tags"]]
        for source in sources:
            out = convert(text, source=source, target=CYRILLIC)
            for found in rules._WORD_RE.finditer(out):
                word = found.group()
                assert not _mixed(word) or _a_suffix_after_latin(word, text, out[:found.start()]), (case["id"], source, word)
    assert checked > 700
    for text in ("SpO2dagi XIXda Facebookda", "COVID-19ga WHOning web-sayt", "Nókis qońır-da Straße İstanbulda"):
        words = rules._WORD_RE.findall(to_cyrillic(text))
        assert all(not _mixed(word) or _a_suffix_after_latin(word, text) for word in words)

"""Changes in 0.4.1.

* A: ``t`` before the suffixes ``-simon`` and ``-siz`` is т + с, with more
  suffixes after them (otsimon -> отсимон, rahatsizlantiradi ->
  раҳатсизлантиради); ц stays ц elsewhere.
* B: an entry of the table that is a shorter stem and suffixes gives way to
  the shorter stem (aksenti -> aksent, so aksent is акцент too), unless that
  would change a word the table wrote right.
* C: one I, V or X before ``tip``, ``trimestr``, ``davr``, ``faza`` or
  ``juft`` is a numeral (I tip -> I тип).
* D: a bare domain may end in ``.int`` (who.int).
* E: the table has entries from a list of medical stems
  (``evaluation/medical-2026-12/``) too: konsult -> консульт, puls ->
  пульс.

``js/test/changes-0.4.1.test.js`` has the same tables for the JavaScript port.
"""

from __future__ import annotations

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, convert, segments, to_cyrillic, to_latin

LATIN = (LATIN_1995, LATIN_2026)


def latin_2026(latin: str) -> str:
    return convert(latin, source=LATIN_1995, target=LATIN_2026)


# --- A: t + -simon, -siz ------------------------------------------------------------

# -simon (-like), which 0.4.0 did not know: ts was ц.
TS_SIMON = [
    ("otsimon", "отсимон"),
    ("qurtsimon", "қуртсимон"),
    ("betsimon", "бетсимон"),
    ("toʻqimatsimon", "тўқиматсимон"),
    ("daraxtsimon", "дарахтсимон"),
    ("savatsimon", "саватсимон"),
    ("otsimonlar", "отсимонлар"),
    ("skatsimonlarga", "скатсимонларга"),
    ("Qanotsimon", "Қанотсимон"),
]

# -siz (-less) with more suffixes than 0.4.0 knew after it: a possessive
# after -lik and the plural, and verbs made with -lan and -lash.
TS_SIZ = [
    ("rahatsizlantiradi", "раҳатсизлантиради"),
    ("harakatsizlantirish", "ҳаракатсизлантириш"),
    ("harakatsizliklari", "ҳаракатсизликлари"),
    ("harakatsizliklaridan", "ҳаракатсизликларидан"),
    ("rahatsizlanish", "раҳатсизланиш"),
    ("rahatsizlanmagan", "раҳатсизланмаган"),
    ("qobiliyatsizlashtirilgan", "қобилиятсизлаштирилган"),
    ("RAHATSIZLANTIRADI", "РАҲАТСИЗЛАНТИРАДИ"),
]

# What 0.4.0 already wrote right, and still does.
TS_SIZ_BEFORE = [
    ("rahatsiz", "раҳатсиз"),
    ("otsiz", "отсиз"),
    ("soatsiz", "соатсиз"),
    ("harakatsizligi", "ҳаракатсизлиги"),
    ("qobiliyatsizlikka", "қобилиятсизликка"),
    ("ketsa", "кетса"),
    ("adabiyotshunos", "адабиётшунос"),
]


@pytest.mark.parametrize("latin, cyrillic", TS_SIMON + TS_SIZ + TS_SIZ_BEFORE)
@pytest.mark.parametrize("lexicon", (True, False))
def test_t_before_simon_and_siz(latin, cyrillic, lexicon):
    # A rule, not the table: the same with lexicon=False.
    assert convert(latin, source=LATIN_1995, target=CYRILLIC, lexicon=lexicon) == cyrillic
    assert convert(latin_2026(latin), source=LATIN_2026, target=CYRILLIC, lexicon=lexicon) == cyrillic


@pytest.mark.parametrize("latin, cyrillic", TS_SIMON + TS_SIZ + TS_SIZ_BEFORE)
def test_t_before_simon_and_siz_auto_and_back(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    assert to_cyrillic(f"Matnda {latin} soʻzi") == f"Матнда {cyrillic} сўзи"
    assert to_latin(cyrillic, variant=LATIN_1995) == latin


# ц stays ц: -tsiya and the other loans, and words where ts before siz is
# not the suffix (natsizm, pretsizion, -tsiziya).
TS_LOANS = [
    ("ratsion", "рацион"),
    ("operatsiya", "операция"),
    ("meditsina", "медицина"),
    ("natsizm", "нацизм"),
    ("mozaitsizm", "мозаицизм"),
    ("gipokortitsizm", "гипокортицизм"),
    ("pretsizion", "прецизион"),
    ("pretsiziya", "прецизия"),
    ("ekstsiziya", "эксцизия"),
    ("aktsiz", "акциз"),
]

# ц that the table writes, which the rule must leave to it.
TABLE_LOANS = [
    ("funksiya", "функция"),
    ("aksiya", "акция"),
    ("stansiya", "станция"),
    ("funksiyasiz", "функциясиз"),
]


@pytest.mark.parametrize("latin, cyrillic", TS_LOANS)
@pytest.mark.parametrize("lexicon", (True, False))
def test_ts_is_still_ts_in_loans(latin, cyrillic, lexicon):
    assert convert(latin, source=LATIN_1995, target=CYRILLIC, lexicon=lexicon) == cyrillic


@pytest.mark.parametrize("latin, cyrillic", TS_LOANS + TABLE_LOANS)
@pytest.mark.parametrize("source", LATIN)
def test_ts_is_still_ts_with_the_table(latin, cyrillic, source):
    text = latin if source == LATIN_1995 else latin_2026(latin)
    assert convert(text, source=source, target=CYRILLIC) == cyrillic


# --- B: a stem of the table and its form without suffixes ------------------------------

# The table had aksenti (акценти), not aksent: aksent was аксент. Now the
# shorter stem is the entry, and both are акцент... (tools/build_lexicon.py,
# step 6).
SHORTER_STEMS = [
    ("aksent", "акцент"),
    ("aksenti", "акценти"),
    ("aksentlar", "акцентлар"),
    ("Aksentni", "Акцентни"),
    ("kultura", "культура"),
    ("kulturasi", "культураси"),
    ("kulturani", "культурани"),
    ("distansiya", "дистанция"),
    ("proporsiyalarni", "пропорцияларни"),
]

# A shorter stem that would change a word the table wrote right is not
# taken: ats (атс) would write atseton атсетон, sent (цент) sentabr
# центабр, konk (коньк) konkurs конькурс. The longer entries stay.
SHORTER_STEMS_NOT_TAKEN = [
    ("atslar", "атслар"),
    ("atseton", "ацетон"),
    ("senti", "центи"),
    ("sentabr", "сентябрь"),
    ("konki", "коньки"),
    ("konkurs", "конкурс"),
]


@pytest.mark.parametrize("latin, cyrillic", SHORTER_STEMS + SHORTER_STEMS_NOT_TAKEN)
@pytest.mark.parametrize("source", LATIN)
def test_a_shorter_stem_of_the_table(latin, cyrillic, source):
    text = latin if source == LATIN_1995 else latin_2026(latin)
    assert convert(text, source=source, target=CYRILLIC) == cyrillic
    assert to_cyrillic(text) == cyrillic


# --- C: one Roman numeral before five more words -----------------------------------------

# tip, trimestr, davr, faza and juft make one I, V or X before them a numeral,
# as the other words of the list do: in any case, with any suffix, after a
# space, U+00A0, - or U+2011. Before 0.4.1 it was a letter: I tip -> И тип.
ROMAN_0_4_1 = [
    ("I tip", "I тип"),
    ("V juft", "V жуфт"),
    ("I trimestr", "I триместр"),
    ("V davr", "V давр"),
    ("X faza", "X фаза"),
    ("I tipdagi", "I типдаги"),
    ("II trimestrda", "II триместрда"),
    ("V JUFT", "V ЖУФТ"),
    ("I-tip", "I-тип"),
    ("I\N{NO-BREAK SPACE}trimestr", "I\N{NO-BREAK SPACE}триместр"),
    ("II tip qandli diabet", "II тип қандли диабет"),
    ("I va II tip", "I ва II тип"),
    ("V juft kranial nervlar", "V жуфт краниал нервлар"),
]

# Still letters: before a word that is not on the list, and before harf.
ROMAN_STILL_LETTERS = [
    ("V tez", "В тез"),
    ("I tovushi", "И товуши"),
    ("V harfi", "В ҳарфи"),
]


@pytest.mark.parametrize("latin, cyrillic", ROMAN_0_4_1 + ROMAN_STILL_LETTERS)
@pytest.mark.parametrize("source", LATIN + ("auto",))
def test_one_roman_numeral_before_five_more_words(latin, cyrillic, source):
    text = latin_2026(latin) if source == LATIN_2026 else latin
    assert convert(text, source=source, target=CYRILLIC) == cyrillic
    assert convert(text, source=source, target=CYRILLIC, lexicon=False) == cyrillic


def test_the_five_words_in_the_rule():
    from akademtranslit.rules import is_roman_numeral

    for word in ("tip", "trimestr", "davr", "faza", "juft"):
        assert is_roman_numeral("I", following=word)
        assert is_roman_numeral("V", following=word.capitalize() + "lar")
        assert not is_roman_numeral("L", following=word)  # one L, C, D or M is a letter


# --- D: the ending .int ---------------------------------------------------------------

INT_DOMAINS = [
    ("Manba: who.int", ["who.int"]),
    ("Batafsil: www.who.int/news/item/2026", ["www.who.int/news/item/2026"]),
    ("Batafsil: who.int/news/item/2026.", ["who.int/news/item/2026"]),
    ("JSST (WHO.INT) maʼlumoti", ["WHO.INT"]),
    ("iris.who.int va kun.uz", ["iris.who.int", "kun.uz"]),
    # Any label before the ending makes a domain, as nuqta.uz does.
    ("Nuqta.int", ["Nuqta.int"]),
]


@pytest.mark.parametrize("text, urls", INT_DOMAINS)
def test_a_bare_domain_ending_in_int_is_protected(text, urls):
    assert [piece for piece, kind in segments(text) if kind == "url"] == urls
    for url in urls:
        assert url in to_cyrillic(text)
        assert url in convert(text, source=LATIN_1995, target=LATIN_2026)


# Words that begin or end with int are words; int after a dot is an ending
# only as a whole label, with no letter, digit or - after it.
INT_WORDS = [
    ("integral", "интеграл"),
    ("internet", "интернет"),
    ("intensiv", "интенсив"),
    ("Internet tarmogʻi", "Интернет тармоғи"),
    ("print", "принт"),
    ("int", "инт"),
    ("sayt.internet", "сайт.интернет"),
    ("sayt.intensiv", "сайт.интенсив"),
    ("sayt.int-", "сайт.инт-"),
]


@pytest.mark.parametrize("latin, cyrillic", INT_WORDS)
def test_words_with_int_are_converted(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic


# --- E: the medical stems ---------------------------------------------------------------

# Entries made from evaluation/medical-2026-12/stems.tsv (tests/test_medical_stems.py
# has every row), with suffixes. puls takes suffixes only: pulsiz is pul + siz.
MEDICAL_WORDS = [
    ("konsult", "консульт"),
    ("konsultatsiya", "консультация"),
    ("ultra", "ультра"),
    ("ultratovush", "ультратовуш"),
    ("sirkul", "циркул"),
    ("moʻjiza", "мўъжиза"),
    ("moʻjizasi", "мўъжизаси"),
    ("alsgeymer", "альцгеймер"),
    ("puls", "пульс"),
    ("pulsi", "пульси"),
    ("pulslar", "пульслар"),
    ("pulsiz", "пулсиз"),
    ("puli", "пули"),
    ("konvulsiya", "конвульсия"),
    ("mkmol", "мкмоль"),
    ("serebral", "церебрал"),
    ("serebro", "церебро"),
    ("sefalosporin", "цефалоспорин"),
    ("sefalosporinlar", "цефалоспоринлар"),
    ("endarterektomiya", "эндартерэктомия"),
    ("vitrektomiya", "витрэктомия"),
    ("Bemorda Alsgeymer kasalligi", "Беморда Альцгеймер касаллиги"),
]

# differensi is a stem that ends in i (дифференци), not differens + i: the
# entry is as the row has it, and the longer stems of lex.uz still win.
DIFFERENSI = [
    ("differensi", "дифференци"),
    ("differensial", "дифференциал"),
    ("differensiatsiya", "дифференциация"),
    ("differensiyalashgan", "дифференциялашган"),
    ("differensirovka", "дифференцировка"),
]


@pytest.mark.parametrize("latin, cyrillic", MEDICAL_WORDS + DIFFERENSI)
@pytest.mark.parametrize("source", LATIN)
def test_medical_stems(latin, cyrillic, source):
    text = latin if source == LATIN_1995 else latin_2026(latin)
    assert convert(text, source=source, target=CYRILLIC) == cyrillic


def test_medical_entries():
    from akademtranslit.lexicon import builtin

    table = builtin()
    assert table.get("differensi") == ("дифференци", "дифференци")
    assert table.get("differens") is None
    assert table.get("mkmol") == ("мкмоль", "мкмоль")  # one Cyrillic, alone and before a suffix
    assert ("puls", "пульс", "пульс", True) in table.items()
    # Not the 1995 spelling: no entry. patsient has one since 0.15.0, as a misspelt loanword.
    for stem in ("nitrogliserin", "braxiosefal"):
        assert table.get(stem) is None
    assert table.get("patsient") == ("пациент", "пациент")


def test_the_shorter_stem_is_the_entry():
    from akademtranslit.lexicon import builtin

    table = builtin()
    assert table.get("aksent") == ("акцент", "акцент") and table.get("aksenti") is None
    assert table.get("kultura") == ("культура", "культура") and table.get("kulturasi") is None
    assert table.get("ats") is None and table.get("atslar") == ("атслар", "атслар")

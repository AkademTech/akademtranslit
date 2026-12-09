"""Changes in 0.4.1.

* A: ``t`` before the suffixes ``-simon`` and ``-siz`` is т + с, with more
  suffixes after them (otsimon -> отсимон, rahatsizlantiradi ->
  раҳатсизлантиради); ц stays ц elsewhere.
* B: an entry of the table that is a shorter stem and suffixes gives way to
  the shorter stem (aksenti -> aksent, so aksent is акцент too), unless that
  would change a word the table wrote right.

``js/test/changes-0.4.1.test.js`` has the same tables for the JavaScript port.
"""

from __future__ import annotations

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, convert, to_cyrillic, to_latin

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


def test_the_shorter_stem_is_the_entry():
    from akademtranslit.lexicon import builtin

    table = builtin()
    assert table.get("aksent") == ("акцент", "акцент") and table.get("aksenti") is None
    assert table.get("kultura") == ("культура", "культура") and table.get("kulturasi") is None
    assert table.get("ats") is None and table.get("atslar") == ("атслар", "атслар")

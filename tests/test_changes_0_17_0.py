"""Changes in 0.17.0.

A. Families of scientific terms (``evaluation/terms-2026-12/``): roots that the
   table finds inside a word too (``intraserebral`` интрацеребрал,
   ``reinfeksiya`` реинфекция, ``mielit`` миелит, ``appendektomiya``
   аппендэктомия, ``multivitamin`` мультивитамин), the fifth argument of
   ``Lexicon``. Cyrillic to Latin is as it was.
B. The wish of a verb and more of what closes a form (``borgim``, ``tekkim``,
   ``borsamikan``, ``kimdirga``): ``tests/form_samples.py``. More of т + с
   (``ketsaydinglar`` кетсайдинглар, ``tijoratsaroy`` тижоратсарой), and
   ``kunitsa``, ``ostritsa``, ``indometatsin`` with ц.

``js/test/changes-0.17.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from timing import linear

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    convert,
    convert_detailed,
    cyrillic_spelling,
    is_form,
    stems,
    to_cyrillic,
)
from akademtranslit.lexicon import Lexicon, builtin

REPO = Path(__file__).resolve().parent.parent
TERMS = REPO / "evaluation" / "terms-2026-12"


def _rows(name: str) -> list:
    path = TERMS / name
    if not path.is_file():
        pytest.skip("evaluation/terms-2026-12 is not here")
    lines = path.read_bytes().decode("utf-8").splitlines()
    return [line.split("\t") for line in lines if not line.startswith("#")][1:]


def _capital(word: str) -> str:
    return word[:1].upper() + word[1:]


# --- A: the files ---------------------------------------------------------------------------


@pytest.mark.parametrize("case", [str, _capital, str.upper])
def test_every_term_of_the_table(case):
    rows = _rows("terms.tsv")
    assert len(rows) == 462
    assert [row for row in rows if to_cyrillic(case(row[0])) != case(row[1])] == []


def test_the_families_are_the_file():
    rows = _rows("families.tsv")
    assert builtin().families == tuple(tuple(row[1:5]) for row in rows) and len(rows) == 186
    assert {row[0] for row in rows} == {"ц", "кц", "пц", "е", "э", "ь"}
    # Each row's example, alone, with suffixes and in capitals.
    for *_, latin, cyrillic in rows:
        assert to_cyrillic(latin) == cyrillic
        assert to_cyrillic(latin.upper()) == cyrillic.upper()
        assert to_cyrillic(latin + "lar") == cyrillic + "лар"
        assert to_cyrillic(latin, lexicon=False) != cyrillic or latin.startswith(("alfa", "volt"))


# --- A: words that are in no file --------------------------------------------------------------

FAMILY_WORDS = [
    # ц
    ("sitoliz, sitopeniya, immunositokimyo", "цитолиз, цитопения, иммуноцитокимё"),
    ("mikrosefal, braxisefaliya, sefalotoraks", "микроцефал, брахицефалия, цефалоторакс"),
    ("polisiklik, siklooksigenaza, siklotron", "полициклик, циклооксигеназа, циклотрон"),
    ("infraserebral, serebrovaskulit", "инфрацеребрал, цереброваскулит"),
    ("endoservitsit, servikobraxial", "эндоцервицит, цервикобрахиал"),
    ("giperkalsiyemiya, giperkalsemiya, kalsifikat", "гиперкальциемия, гиперкальциемия, кальцификат"),
    ("bakteritsid, insektitsidlar, virutsid", "бактерицид, инсектицидлар, вируцид"),
    # кц, пц
    ("superinfeksiya, dezinfeksiya, dezinfeksiyalash", "суперинфекция, дезинфекция, дезинфекциялаш"),
    ("vazokonstriksiya, dissektsiya, transseksiya", "вазоконстрикция, диссекция, транссекция"),
    ("nosisepsiya, notsitsepsiya, retseptiv", "ноцицепция, ноцицепция, рецептив"),
    # е
    ("mielografiya, meningomiyelit, mieloid", "миелография, менингомиелит, миелоид"),
    ("piyelit, pieloektaziya, koeffitsient", "пиелит, пиелоэктазия, коэффициент"),
    # э
    ("tonzillektomiya, laminektomiya, gisterektomiya", "тонзиллэктомия, ламинэктомия, гистерэктомия"),
    # ь
    ("multisentrik, multifokal, ultratovushli", "мультицентрик, мультифокал, ультратовушли"),
    ("sulfasalazin, sulfometoksazol, valvulotomiya", "сульфасалазин, сульфометоксазол, вальвулотомия"),
    ("salmonellalar, SALMONELLYOZGA", "сальмонеллалар, САЛЬМОНЕЛЛЁЗГА"),
]


@pytest.mark.parametrize("latin,cyrillic", FAMILY_WORDS)
def test_families(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    assert to_cyrillic(latin.upper()) == cyrillic.upper()
    assert convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC) == cyrillic


# The same Cyrillic for both spellings.
SPELLINGS = [
    ("mikrosirkulyatsiya", "mikrotsirkulyatsiya", "микроциркуляция"),
    ("pielonefrit", "piyelonefrit", "пиелонефрит"),
    ("kontrasepsiya", "kontratsepsiya", "контрацепция"),
    ("gidrosefaliya", "gidrotsefaliya", "гидроцефалия"),
    ("nutrient", "nutriyent", "нутриент"),
    ("mielit", "miyelit", "миелит"),
    ("gipokalsemiya", "gipokalsiyemiya", "гипокальциемия"),
]


@pytest.mark.parametrize("one,other,cyrillic", SPELLINGS)
def test_both_spellings(one, other, cyrillic):
    for suffix, written in (("", ""), ("ni", "ни"), ("larning", "ларнинг"), ("da", "да")):
        assert to_cyrillic(one + suffix) == to_cyrillic(other + suffix) == cyrillic + written


def test_with_suffixes():
    assert to_cyrillic("sitokinlarning, Mielitda, VALVULITNI") == "цитокинларнинг, Миелитда, ВАЛЬВУЛИТНИ"


# Words that have the letters of a root and not the root.
LEFT_ALONE = [
    ("sitora, Sitora, sitoralar, sitogʻ, yassitogʻ", "ситора, Ситора, ситоралар, ситоғ, ясситоғ"),
    ("sirka, sirkor, sirkalash, sirkasi", "сирка, сиркор, сиркалаш, сиркаси"),
    ("serob, servis, serjant, seriya, sessiya, sensor", "сероб, сервис, сержант, серия, сессия, сенсор"),
    ("sifat, silliq, kalit, kalitlar, sentabr", "сифат, силлиқ, калит, калитлар, сентябрь"),
    ("simob, sistema, sigir, sinov, sinfiy", "симоб, система, сигир, синов, синфий"),
    ("refleksiya, fleksiya, apopleksiya", "рефлексия, флексия, апоплексия"),
    ("gipoksiya, ataksiya, anafilaksiya, profilaktika", "гипоксия, атаксия, анафилаксия, профилактика"),
    ("epilepsiya, biopsiya, sepsis, aseptik, antiseptik", "эпилепсия, биопсия, сепсис, асептик, антисептик"),
    ("kesiklik, toksiklik, mumsiklik, trusiklar", "кесиклик, токсиклик, мумсиклик, трусиклар"),
    ("valvala, sulton, algol, kultepa, multfilm", "валвала, султон, алгол, култепа, мультфильм"),
    ("fonendoskop, densitometr, eksiton, oksitotsin", "фонендоскоп, денситометр, экситон, окситоцин"),
    ("bemisli, tinglovchilar, saksovul, taksiga", "бемисли, тингловчилар, саксовул, таксига"),
]


@pytest.mark.parametrize("latin,cyrillic", LEFT_ALONE)
def test_words_that_are_left_alone(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    assert to_cyrillic(latin.upper()) == cyrillic.upper()


def test_only_from_latin_to_cyrillic_and_only_with_the_table():
    assert to_cyrillic("intraserebral", lexicon=False) == "интрасеребрал"
    assert convert("интрацеребрал, миелит, реинфекция", CYRILLIC, LATIN_1995) == "intratserebral, miyelit, reinfeksiya"
    assert convert("intraserebral", LATIN_1995, LATIN_2026) == "intraserebral"


def test_cyrillic_spelling_of_terms():
    for right in ("цитокин", "миелит", "реинфекция", "аппендэктомия", "мультивитамин", "ситора"):
        assert cyrillic_spelling(right) is None
    assert cyrillic_spelling("ситокин") == "цитокин"
    assert cyrillic_spelling("Интрасеребрал") == "Интрацеребрал"


def test_convert_detailed_has_the_word_whole():
    text = "Gidrosefaliyada intraserebral"
    words = convert_detailed(text, LATIN_1995, CYRILLIC)
    assert "".join(word.result for word in words) == "Гидроцефалияда интрацеребрал" == to_cyrillic(text)


# --- A: the families argument of Lexicon --------------------------------------------------------


def test_find_families():
    table = Lexicon("neyro нейро\n", families=[
        ("", "sefal", "", "цефал"), ("^", "sit", "(?=o)", "цит"), ("", "sid", "(?=~)", "цид"), ("", "sefa", "", "x"),
    ])
    assert table.families[1] == ("^", "sit", "(?=o)", "цит")
    assert table.find_families("mikrosefaliya") == [(5, 10, "цефал")]
    assert table.find_families("sitosefal") == [(0, 3, "цит"), (4, 9, "цефал")]
    assert table.find_families("sitosefal", 1) == [(4, 9, "цефал")]  # ^ is the word's beginning
    assert table.find_families("bosit") == [] == table.find_families("")
    assert table.find_families("gomisidlarning") == [(4, 7, "цид")] and table.find_families("sidor") == []
    # In what a stem leaves, and only where a letter ends.
    assert to_cyrillic("neyrosefal") == "нейроцефал"
    assert convert("neyrosefal", LATIN_1995, CYRILLIC, lexicon=table) == "нейроцефал"
    letters = Lexicon("", families=[("", "s", "", "ц")])
    assert convert("asosh", LATIN_1995, CYRILLIC, lexicon=letters) == "ацош"
    assert Lexicon("").families == () and Lexicon("").find_families("sefal") == []


@pytest.mark.parametrize("families,error", [
    ("sefal", TypeError),
    ([("sefal", "цефал")], TypeError),
    ([("", "", "", "цефал")], TypeError),
    ([("", "sefal", "", "")], TypeError),
    ([("", "sefal", None, "цефал")], TypeError),
    ([("", "(sefal)", "", "цефал")], ValueError),
    ([("(?<=(a))", "sefal", "", "цефал")], ValueError),
    ([("", "s?", "", "ц")], ValueError),
])
def test_families_that_are_refused(families, error):
    with pytest.raises(error):
        Lexicon("", families=families)


def test_linear_time_of_the_families():
    table = builtin()
    for piece in ("sefal", "sid", "seps", "sito", "siklsi", "ens", "sillinlar", "kals"):
        linear(lambda n, piece=piece: (piece * n)[:n], table.find_families, 20_000)
        linear(lambda n, piece=piece: (piece * n)[:n], to_cyrillic, 4_000)


# --- B: t + s -----------------------------------------------------------------------------------

T_AND_S = [
    ("ketsaydinglar, ketsaydingizlar, aytsaydinglar", "кетсайдинглар, кетсайдингизлар, айтсайдинглар"),
    ("ketsaydikan, yotsaydikanmi, ketsaydimikan", "кетсайдикан, ётсайдиканми, кетсайдимикан"),
    ("ketsanglarki, ketsanglar, ketsangizlar, ketsangizlarchi", "кетсангларки, кетсанглар, кетсангизлар, кетсангизларчи"),
    ("tijoratsaroy, tijoratsaroyi, tijoratsaroylarida", "тижоратсарой, тижоратсаройи, тижоратсаройларида"),
    ("oziqovqatsanoat, goʻshtsutsanoat", "озиқовқатсаноат, гўштсутсаноат"),
    # and ц
    ("kunitsa, kunitsalar, ostritsa, ostritsaning", "куница, куницалар, острица, острицанинг"),
    ("yedinitsa, pshenitsa, mokritsa", "единица, пшеница, мокрица"),
    ("indometatsin, indometatsinni, karbetotsin", "индометацин, индометацинни, карбетоцин"),
    ("litsey, konsert, abzats, abzatsi", "лицей, концерт, абзац, абзаци"),
]


@pytest.mark.parametrize("latin,cyrillic", T_AND_S)
def test_t_and_s(latin, cyrillic):
    for lexicon in (True, False):
        if lexicon or "konsert" not in latin:
            assert to_cyrillic(latin, lexicon=lexicon) == cyrillic
            assert to_cyrillic(latin.upper(), lexicon=lexicon) == cyrillic.upper()
    assert convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC) == cyrillic


def test_linear_time_of_t_and_s():
    for piece in ("sanoat", "saroylar", "saydikan", "sanglar", "tsin"):
        linear(lambda n, piece=piece: "ket" + (piece * n)[:n], to_cyrillic, 4_000)


# --- B: forms -----------------------------------------------------------------------------------


def test_the_wish_of_a_verb():
    words = {"bor", "bormoq", "ekmoq", "egmoq", "bildirgi", "bilmoq", "yangi", "yanmoq"}
    assert stems("borgim", words) == ["bormoq"]
    assert stems("Экким", words) == ["ekmoq", "egmoq"]
    assert stems("yangisi", words) == ["yangi", "yanmoq"]  # his new one; he feels like burning
    assert stems("bildirgisi", words) == ["bildirgi", "bilmoq"]
    assert is_form("БОРГИНГИЗ", "bormoq") and is_form("uxlagisi", "ухламоқ")

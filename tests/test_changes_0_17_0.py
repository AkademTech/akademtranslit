"""Changes in 0.17.0.

A. Families of scientific terms (``evaluation/terms-2026-12/``): roots that the
   table finds inside a word too (``intraserebral`` интрацеребрал,
   ``reinfeksiya`` реинфекция, ``mielit`` миелит, ``appendektomiya``
   аппендэктомия, ``multivitamin`` мультивитамин), the fifth argument of
   ``Lexicon``. Cyrillic to Latin is as it was.
B. The wish of a verb and more of what closes a form (``borgim``, ``teggim``,
   ``borsamikan``, ``kimdirga``): ``tests/form_samples.py``. More of т + с
   (``ketsaydinglar`` кетсайдинглар, ``tijoratsaroy`` тижоратсарой), and
   ``kunitsa``, ``ostritsa``, ``indometatsin`` with ц.
C. ``suggest_marks(word, words, u=True)``: ``u`` for ``oʻ`` (``tulov``
   toʻlov). Python only, as all of the spelling functions.
D. Five more abbreviations (``REV`` РЭВ), ``cyrillic_spelling`` of ``айцайдим``
   (айтсайдим), and ``timing.linear``, which no short pause fails.

``js/test/changes-0.17.0.test.js`` has the same tables for the JavaScript
port.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import timing
from timing import linear

from akademtranslit import (
    CYRILLIC,
    LATIN_1995,
    LATIN_2026,
    Budget,
    WordList,
    convert,
    convert_detailed,
    cyrillic_spelling,
    is_form,
    stems,
    suggest_marks,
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
    assert builtin().families == tuple(tuple(row[1:5]) for row in rows) and len(rows) == 201  # 200 before 0.19.0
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


# --- A: where a word and its suffix meet -------------------------------------------------------


@pytest.mark.parametrize("case", [str, _capital, str.upper])
def test_borders(case):
    # sirka + dan is not sirkad-, jami + si + ni not -misin, tirkal + sin + mi not kalsi-; and a term keeps its root before a suffix.
    rows = _rows("borders.tsv")
    assert len(rows) == 154 and {row[2] for row in rows} == {"word", "term"}
    assert [row for row in rows if to_cyrillic(case(row[0])) != case(row[1])] == []


def test_borders_in_cyrillic_spelling():
    # The Cyrillic of such a word is right: no root says anything of сиркадан, жамисини, немисини.
    assert [row for row in _rows("borders.tsv") if cyrillic_spelling(row[1]) is not None] == []


SUFFIXES = [
    ("lar", "лар"), ("i", "и"), ("ini", "ини"), ("ining", "ининг"), ("im", "им"), ("ingiz", "ингиз"), ("larimizdan", "ларимиздан"),
    ("li", "ли"), ("lik", "лик"), ("siz", "сиз"), ("chi", "чи"), ("cha", "ча"), ("dagi", "даги"), ("niki", "ники"), ("dir", "дир"),
    ("mi", "ми"), ("roq", "роқ"), ("ga", "га"),
]
WITH_SUFFIXES = [
    # terms
    ("gentamisin", "гентамицин"), ("eritromisin", "эритромицин"), ("penisillin", "пенициллин"), ("doksisiklin", "доксициклин"),
    ("gliserin", "глицерин"), ("glisin", "глицин"), ("leysin", "лейцин"), ("antasid", "антацид"), ("fungisid", "фунгицид"),
    ("sianid", "цианид"), ("kalsitonin", "кальцитонин"), ("bulbar", "бульбар"), ("pnevmoimpuls", "пневмоимпульс"), ("silfon", "сильфон"),
    ("nutrient", "нутриент"), ("multik", "мультик"), ("absess", "абсцесс"), ("insiziv", "инцизив"),
    # words that end as a root begins
    ("nemis", "немис"), ("kesik", "кесик"), ("kanal", "канал"), ("usul", "усул"), ("qabul", "қабул"), ("laplasian", "лапласиан"),
    ("marketpleys", "маркетплейс"), ("haykal", "ҳайкал"), ("bepul", "бепул"), ("asos", "асос"), ("raqam", "рақам"),
]


@pytest.mark.parametrize("latin,cyrillic", WITH_SUFFIXES)
def test_a_suffix_changes_nothing_before_it(latin, cyrillic):
    for suffix, written in SUFFIXES:
        assert to_cyrillic(latin + suffix) == cyrillic + written


VERBS = [("tirkal", "тиркал"), ("tikal", "тикал"), ("isit", "исит"), ("kesil", "кесил"), ("sanal", "санал"), ("yoʻqol", "йўқол")]


@pytest.mark.parametrize("latin,cyrillic", VERBS)
def test_a_suffix_of_a_verb_changes_nothing_before_it(latin, cyrillic):
    for suffix, written in [
        ("sin", "син"), ("sinmi", "синми"), ("sinlarki", "синларки"), ("sa", "са"), ("sami", "сами"), ("san", "сан"), ("ib", "иб"),
        ("ish", "иш"), ("ishidan", "ишидан"), ("magan", "маган"),
    ]:
        assert to_cyrillic(latin + suffix) == cyrillic + written


def test_a_short_stem_that_begins_a_longer_term():
    # multik мультик takes suffixes only, so multikultural is not multik + ultural.
    assert to_cyrillic("multik, multikni, multiklarda") == "мультик, мультикни, мультикларда"
    assert to_cyrillic("multikultural, multikulturalizm, multikomponent") == "мультикультурал, мультикультурализм, мультикомпонент"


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


# --- C: suggest_marks(u=True) --------------------------------------------------------------------


MARKED = WordList([
    "toʻlov", "oʻqituvchi", "toʻgʻri", "koʻrsatmoq", "oʻzbek", "sutka", "uchun", "kutubxona", "bulamoq", "boʻlmoq", "gʻuncha", "goʻncha",
    "koʻl", "koʻzgu", "yoʻl",
])


@pytest.mark.parametrize("word,found", [
    ("tulov", "toʻlov"), ("Uqituvchilar", "Oʻqituvchilar"), ("tugri", "toʻgʻri"), ("kursatish", "koʻrsatish"), ("UZBEKLAR", "OʻZBEKLAR"),
    ("tulovlarimizdan", "toʻlovlarimizdan"), ("tugrirogi", "toʻgʻrirogʻi"), ("kuzgu", "koʻzgu"), ("koʻzgu", None), ("bulgan", "boʻlgan"),
    # a known word, one of less than four letters, no such word, a mark that is there
    ("sutka", None), ("uchun", None), ("kutubxona", None), ("buladi", None), ("kul", None), ("yul", None), ("tuluv", None), ("tuʻlov", None),
    # not one word of latin_1995
    ("tulov-tulov", None), ("töluv", None), ("tulov1", None), ("u" * 65, None),
])
def test_u_for_o_with_its_mark(word, found):
    assert suggest_marks(word, MARKED, u=True) == ([found] if found else [])
    assert suggest_marks(word, MARKED) == suggest_marks(word, MARKED, u=False) == []


def test_u_comes_after_o_and_g():
    # What is found without u is all there is: guncha is gʻuncha, not goʻncha.
    assert suggest_marks("guncha", MARKED) == suggest_marks("guncha", MARKED, u=True) == ["gʻuncha"]
    assert suggest_marks("togri", MARKED, u=True) == ["toʻgʻri"]
    assert suggest_marks("тулов", MARKED, u=True) == suggest_marks("тулов", MARKED) == ["тўлов"]
    assert suggest_marks("burgon", WordList(["boʻrgʻon", "burgʻon"]), u=True) == ["burgʻon"]
    assert suggest_marks("burgon", WordList(["boʻrgʻon"]), u=True) == ["boʻrgʻon"]


def test_the_budget_with_u():
    for word in ("tulov", "Uqituvchilar"):
        budget = Budget(100)
        assert suggest_marks(word, MARKED, budget=budget, u=True)
        spent = 100 - budget.left
        assert 0 < spent < 10
        assert suggest_marks(word, MARKED, budget=spent, u=True) and not suggest_marks(word, MARKED, budget=spent - 1, u=True)
    # What costs nothing without u, a known word, costs nothing with it, and what is found without u costs the same.
    for word in ("sutka", "togri", "guncha"):
        one, other = Budget(100), Budget(100)
        assert suggest_marks(word, MARKED, budget=one) == suggest_marks(word, MARKED, budget=other, u=True)
        assert one.left == other.left
    like = WordList(["goʻ" * n for n in range(1, 13)] + ["gʻu" * n for n in range(1, 13)])
    budget = Budget(200)
    suggest_marks("gu" * 12, like, budget=budget, u=True)
    assert budget.left > 100


@pytest.mark.parametrize("piece", ["u", "gu", "ug", "tugri", "ugi", "lar"])
def test_linear_time_with_u(piece):
    suggest_marks("tugri", MARKED, u=True)  # the tables of the list

    def run(words):
        for word in words:
            suggest_marks(word, MARKED, u=True)

    linear(lambda n: [(piece * n)[:n]] * 100, run, 32)
    linear(lambda n: [(piece * n)[:n]], run, 50_000)


# --- D: abbreviations, т + с in cyrillic_spelling, and the measure of time ------------------------


@pytest.mark.parametrize("latin,cyrillic", [
    ("REV, REVni, REVGA", "РЭВ, РЭВни, РЭВГА"),
    ("TAXE usuli, TAXEdan", "ТАХЭ усули, ТАХЭдан"),
    ("VEJX, VEJXning", "ВЭЖХ, ВЭЖХнинг"),
    ("MGES, MGESlar, GES", "МГЭС, МГЭСлар, ГЭС"),
    ("MET, METlarda", "МЭТ, МЭТларда"),
])
def test_five_more_abbreviations(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    for source, target in ((LATIN_1995, LATIN_2026), (LATIN_2026, LATIN_1995)):
        assert convert(latin, source, target) == latin
    for target in (LATIN_1995, LATIN_2026):
        assert convert(cyrillic, CYRILLIC, target) == latin
    # The words are not the abbreviations.
    assert to_cyrillic("met, Rev, METRO, METAN, REVMATIZM") == "мет, Рев, МЕТРО, МЕТАН, РЕВМАТИЗМ"


@pytest.mark.parametrize("word,right", [
    ("айцайдим", "айтсайдим"), ("Кецайдинглар", "Кетсайдинглар"), ("ёцайдик", "ётсайдик"), ("айца", "айтса"), ("кецинки", "кетсинки"),
    ("кецангларки", "кетсангларки"), ("ҳаёциз", "ҳаётсиз"), ("қобилияцизлик", "қобилиятсизлик"), ("тижорацарой", "тижоратсарой"),
    ("спорцмен", "спортсмен"),
    # right with ц, though their ends are as those of -са, -син and -сиз
    ("лицей", None), ("концерт", None), ("меценат", None), ("столовица", None), ("живица", None), ("колпицалар", None), ("вакцин", None),
    ("вакцинлар", None), ("резорцин", None), ("карбетоцин", None), ("пицца", None), ("пиццанглар", None), ("марганца", None), ("акциз", None),
    ("нацизм", None), ("эксциз", None), ("царь", None), ("цирк", None), ("лица", None), ("куница", None), ("цинк", None), ("сцинки", None),
    # т + с
    ("айтсайдим", None), ("кетсинки", None), ("ҳаётсиз", None), ("тижоратсарой", None),
])
def test_cyrillic_spelling_of_t_and_s(word, right):
    assert cyrillic_spelling(word) == right


def test_the_measure_of_time(monkeypatch):
    # Quadratic work fails, though its shorter time is less than a millisecond, and pauses do not fail linear work.
    now = [0.0]
    monkeypatch.setattr(timing, "_clock", lambda: now[0])
    monkeypatch.setattr(timing, "_wait", lambda seconds: None)

    def work(cost):
        def run(n):
            now[0] += cost(n)
        return run

    for unit in (1e-3, 1e-5, 1e-6):
        with pytest.raises(AssertionError, match="times, size 25"):
            linear(lambda n: n, work(lambda n: unit * n * n), 100)
        linear(lambda n: n, work(lambda n: unit * n), 100)
    # 30 ms in each of the first runs of the long text.
    pauses = [0.03] * 12
    linear(lambda n: n, work(lambda n: 1e-6 * n + (pauses.pop() if n == 200 and pauses else 0)), 100)


# --- B: forms, with a list of several words ------------------------------------------------------


def test_the_wish_of_a_verb():
    words = {"bor", "bormoq", "ekmoq", "egmoq", "bildirgi", "bilmoq", "yangi", "yanmoq"}
    assert stems("borgim", words) == ["bormoq"]
    # The rules of 1995, § 37: k after k, q after q, and g after anything else, g and gʻ too.
    assert stems("Экким", words) == ["ekmoq"] and stems("Эггим", words) == ["egmoq"]
    assert is_form("йиғгиси", "yigʻmoq") and is_form("yigʻgisi", "yigʻmoq") and not is_form("yiqqisi", "yigʻmoq")
    assert stems("yangisi", words) == ["yangi", "yanmoq"]  # his new one; he feels like burning
    assert stems("bildirgisi", words) == ["bildirgi", "bilmoq"]
    assert is_form("БОРГИНГИЗ", "bormoq") and is_form("uxlagisi", "ухламоқ")

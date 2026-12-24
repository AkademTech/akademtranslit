"""convert_name: the name of a person (0.12.0).

It differs from ``convert`` in the points of its docstring only. Every name
here is invented.
"""

from __future__ import annotations

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, SCRIPTS, convert, convert_name, to_latin
from akademtranslit.rules import latin_1995_word_to_cyrillic
from akademtranslit.tables import (
    APOSTROPHE_VARIANTS,
    DEGREES,
    RUSSIAN_BEGINNINGS,
    RUSSIAN_E_NAMES,
    RUSSIAN_E_SPELLINGS,
    RUSSIAN_NAMES,
    RUSSIAN_SOFT_NAMES,
)
from name_samples import OTHERS, PAIRS
from timing import linear

# The list as it was decided (0120b), and its Cyrillic.
LISTED = {
    "Elena": "Елена", "Ekaterin": "Екатерин", "Evgen": "Евген", "Egor": "Егор", "Elizavet": "Елизавет",
    "Efim": "Ефим", "Evdokiy": "Евдокий", "Evdokim": "Евдоким", "Elisey": "Елисей", "Elisee": "Елисее",
    "Emelyan": "Емельян", "Eremey": "Еремей", "Eremin": "Еремин", "Ermol": "Ермол", "Ermak": "Ермак",
    "Erofe": "Ерофе", "Efrem": "Ефрем", "Efrosin": "Ефросин", "Ershov": "Ершов", "Evse": "Евсе", "Eltsin": "Ельцин",
    "Esenin": "Есенин", "Elagin": "Елагин", "Esipov": "Есипов",
}

# --- the first letter Е ---------------------------------------------------------------------


def test_the_list():
    assert list(RUSSIAN_E_NAMES) == [name.lower() for name in LISTED]
    assert all(spelling in {name.lower() for name in LISTED.values()} for _, spelling in RUSSIAN_E_SPELLINGS)


@pytest.mark.parametrize("name, cyrillic", LISTED.items())
def test_a_listed_beginning(name, cyrillic):
    assert convert_name(name, target=CYRILLIC) == cyrillic
    assert convert_name("Y" + name.lower(), target=CYRILLIC) == cyrillic
    assert convert_name(name.upper(), target=CYRILLIC) == cyrillic.upper()
    assert convert_name(name.lower(), LATIN_1995, CYRILLIC) == cyrillic.lower()
    assert convert_name("Karimova-" + name, target=CYRILLIC) == "Каримова-" + cyrillic
    for target in (LATIN_1995, LATIN_2026):
        assert convert_name(name, target=target) == convert(name, target=target)


@pytest.mark.parametrize("name, cyrillic", [
    ("Elena Egorova", "Елена Егорова"),
    ("Yelena Yegorova", "Елена Егорова"),
    ("Ekaterina Efimova", "Екатерина Ефимова"),
    ("Evgeniy Eliseev", "Евгений Елисеев"),
    ("Evdokiya Erofeeva", "Евдокия Ерофеева"),
    ("Eliseenko", "Елисеенко"),
    ("Eltsina Emelyanova", "Ельцина Емельянова"),
    ("Er\u015fov", "Ершов"),
    ("Er\u0219ova", "Ершова"),  # s with comma below
    # Uzbek names, and Russian ones that are not in the list, as in convert.
    ("Elbek Erkin Eldor Eshmat", "Элбек Эркин Элдор Эшмат"),
    ("Elyor Ergashev Eson", "Элёр Эргашев Эсон"),
    ("Eduard Emma", "Эдуард Эмма"),
])
def test_the_first_letter(name, cyrillic):
    assert convert_name(name, target=CYRILLIC) == cyrillic


def test_convert_does_not_use_the_list():
    assert convert("Elena Egorova", target=CYRILLIC) == "Элена Эгорова"


# --- the ь of Russian names (0.13.0) ----------------------------------------------------------


def test_there_are_enough_pairs():
    assert len(PAIRS) == len(dict(PAIRS)) == 107


@pytest.mark.parametrize("name, cyrillic", PAIRS + OTHERS)
def test_the_soft_sign(name, cyrillic):
    assert convert_name(name, target=CYRILLIC) == cyrillic
    assert convert_name(name, LATIN_1995, CYRILLIC) == cyrillic
    assert convert_name(to_latin(name, LATIN_2026), LATIN_2026, CYRILLIC) == cyrillic


@pytest.mark.parametrize("name, cyrillic", PAIRS)
def test_the_soft_sign_in_every_case_and_with_endings(name, cyrillic):
    assert convert_name(name.upper(), target=CYRILLIC) == cyrillic.upper()
    assert convert_name(name.lower(), target=CYRILLIC) == cyrillic.lower()
    stem = cyrillic[:-1] if cyrillic.endswith("ь") else cyrillic
    for latin, ending in (("ga", "га"), ("ning", "нинг"), ("ni", "ни"), ("da", "да"), ("dan", "дан"), ("lar", "лар")):
        assert convert_name(name + latin, target=CYRILLIC) == stem + ending
    if name.endswith(("ov", "yev", "in")) and name not in ("Lyubov", "Elchin", "Muhyiddin"):  # a surname
        assert convert_name(name + "a", target=CYRILLIC) == cyrillic + "а"
        assert convert_name(name + "aning", target=CYRILLIC) == cyrillic + "анинг"


@pytest.mark.parametrize("name, cyrillic", PAIRS)
def test_from_cyrillic_nothing_changes(name, cyrillic):
    for target in (LATIN_1995, LATIN_2026):
        assert convert_name(cyrillic, target=target) == convert(cyrillic, target=target)
        assert convert_name(name, target=target) == convert(name, target=target)


def test_convert_does_not_write_the_soft_sign():
    assert convert("Vasilyev Solovyov Belskiy Kuzmin Igor", target=CYRILLIC) == "Василев Соловёв Белский Кузмин Игор"


def test_the_lists_of_the_soft_sign():
    """Each spelling is what the rules give, and the ь."""
    names = dict(PAIRS)
    for name, spelling in RUSSIAN_NAMES:
        assert names[name.capitalize()].lower() == spelling
        assert spelling.replace("ь", "") == latin_1995_word_to_cyrillic(name).replace("йи", "и")
        assert not spelling.endswith("ь")
    for by_letters, spelling in RUSSIAN_BEGINNINGS:
        assert spelling.replace("ь", "") == by_letters
        assert any(cyrillic.lower().startswith(spelling) for cyrillic in names.values())
    assert {name + "ь" for name in RUSSIAN_SOFT_NAMES} == {c.lower() for c in names.values() if c.endswith("ь")}


def test_degrees():
    assert DEGREES == ("PhD", "DSc", "MD", "MBA")
    for degree in DEGREES:
        for source in ("auto", LATIN_1995, LATIN_2026):
            assert convert_name(f"Karimov I, {degree}", source, CYRILLIC) == f"Каримов И, {degree}"
        for target in SCRIPTS:
            assert convert_name(f"Каримов И, {degree}", target=target).endswith(f", {degree}")


# --- the mark before a word -----------------------------------------------------------------


@pytest.mark.parametrize("mark", APOSTROPHE_VARIANTS)
def test_a_mark_before_a_word_is_dropped(mark):
    for target, ali, karimov in ((CYRILLIC, "Али", "Каримов"), (LATIN_1995, "Ali", "Karimov"), (LATIN_2026, "Ali", "Karimov")):
        for source in ("auto", LATIN_1995, LATIN_2026):
            assert convert_name(f"{mark}Ali Karimov", source, target) == f"{ali} {karimov}"
            assert convert_name(f"Karimov {mark}{mark}Ali", source, target) == f"{karimov} {ali}"
            closing = "\u2019" if mark == "\u2018" else mark
            assert convert_name(f"{mark}Ali{closing} Karimov", source, target) == f"{ali} {karimov}"
        assert convert_name(f"{mark}Али Каримов", target=target) == f"{ali} {karimov}"


@pytest.mark.parametrize("name, cyrillic, latin_2026", [
    ("A'zam Is'hoqov", "Аъзам Исҳоқов", "A\u02bczam Ishoqov"),
    ("O'ktam G'aniyev", "Ўктам Ғаниев", "\u00d6ktam \u011eaniyev"),
    ("Rabi\u02bc Karimov", "Рабиъ Каримов", "Rabi\u02bc Karimov"),
    ("'A'zam' Karimov", "Аъзам Каримов", "A\u02bczam Karimov"),
    ("\u2018Ali\u2019 Karimov", "Али Каримов", "Ali Karimov"),
    ("'Olgo' Karimov", "Олго Каримов", "Olgo Karimov"),
    ("Karimov.'Ali", "Каримов.Али", "Karimov.Ali"),
    ("3'Ali", "3'Али", "3'Ali"),
    ("Karimov '", "Каримов '", "Karimov '"),
])
def test_a_mark_inside_a_word_stays(name, cyrillic, latin_2026):
    assert convert_name(name, target=CYRILLIC) == cyrillic
    assert convert_name(name) == latin_2026


# --- initials and numerals --------------------------------------------------------------------

# (latin_1995, Cyrillic, latin_2026), in every direction.
INITIALS = [
    ("Karimov I", "Каримов И", "Karimov I"),
    ("Karimov I.", "Каримов И.", "Karimov I."),
    ("Karimov V. X.", "Каримов В. Х.", "Karimov V. X."),
    ("KARIMOV I.", "КАРИМОВ И.", "KARIMOV I."),
    ("I. V. Karimov", "И. В. Каримов", "I. V. Karimov"),
    ("Karimov I.X.", "Каримов И.Х.", "Karimov I.X."),
    ("Karimov Sh.", "Каримов Ш.", "Karimov \u015e."),
    ("Karimov Ch.", "Каримов Ч.", "Karimov \u00c7."),
    ("Karimov Yu.", "Каримов Ю.", "Karimov Yu."),
    ("Karimov Ya.", "Каримов Я.", "Karimov Ya."),
    ("Karimov O\u02bb.", "Каримов Ў.", "Karimov \u00d6."),
    ("Karimov G\u02bb. Yo.", "Каримов Ғ. Ё.", "Karimov \u011e. Yo."),
    ("Sh.Ch. Karimov", "Ш.Ч. Каримов", "\u015e.\u00c7. Karimov"),
]


@pytest.mark.parametrize("old, cyrillic, new", INITIALS)
def test_initials(old, cyrillic, new):
    forms = {LATIN_1995: old, CYRILLIC: cyrillic, LATIN_2026: new}
    for source in SCRIPTS:
        for target in SCRIPTS:
            assert convert_name(forms[source], source, target) == forms[target]
            assert convert_name(forms[source], target=target) == forms[target]


@pytest.mark.parametrize("name, cyrillic", [
    # Every one of these is a numeral, or stays, in convert.
    ("Karimov I Aliyev V", "Каримов И Алиев В"),
    ("Karimov I-V", "Каримов И-В"),
    ("KARIMOV SH.", "КАРИМОВ Ш."),
    ("LI VIKTOR", "ЛИ ВИКТОР"),
    ("DI ANNA", "ДИ АННА"),
    # Two letters or more of I, V and X are a numeral.
    ("Karimov II", "Каримов II"),
    ("KARIMOV III", "КАРИМОВ III"),
    ("Karimov IIIga", "Каримов IIIга"),
])
def test_numerals(name, cyrillic):
    assert convert_name(name, target=CYRILLIC) == cyrillic


# --- what is not used -------------------------------------------------------------------------


@pytest.mark.parametrize("name, cyrillic", [
    ("Unsiya", "Унсия"),  # the table of stems has unsiya -> унция
    ("Belarus", "Беларус"),  # and the names Беларусь
    ("RAM KARIMOV", "РАМ КАРИМОВ"),  # technical abbreviations and names
    ("Zoom", "Зоом"),
    ("ali@karimov.uz", "али@каримов.уз"),  # protected spans
    ("1991 yil", "1991 йил"),  # dates
    ("Victor Karimov", "Victor Каримов"),  # a foreign word stays, as in convert
])
def test_rules_for_texts_are_not_used(name, cyrillic):
    assert convert_name(name, target=CYRILLIC) == cyrillic


def test_a_date_and_a_passage_are_letters():
    assert convert_name("1991-yil", target=CYRILLIC) == "1991-йил" != convert("1991-yil", target=CYRILLIC)
    russian = "Мы ещё не закончили работу"
    assert convert_name(russian) == convert(russian)


@pytest.mark.parametrize("name", [
    "Karimov Ali Vali o\u02bbg\u02bbli", "Aliyeva Zuhra Karim qizi", "Toshmatova-Karimova", "TOSHMATOV", "Sobirov Jo\u02bbra",
    "Каримов Али Вали ўғли", "Қодирова Ҳулкар", "Цой Анна",
])
def test_other_names_are_as_in_convert(name):
    for target in SCRIPTS:
        assert convert_name(name, target=target) == convert(name, target=target, lexicon=False)


# --- arguments --------------------------------------------------------------------------------


def test_arguments():
    assert convert_name("") == ""
    assert convert_name("Eshmat") == "E\u015fmat"
    assert convert_name("Eshmat", "uz-Latn-1995", "uz-Cyrl") == "Эшмат"
    with pytest.warns(FutureWarning) as caught:
        assert convert_name("Eshmat", "uz-Latn", "uz-Cyrl") == "Эшмат"
    assert caught[0].filename == __file__  # the warning points at the caller
    assert convert_name(name="Эшмат", source=CYRILLIC, target=LATIN_1995) == "Eshmat"
    assert convert_name("O\u0308ktam", target=CYRILLIC) == "Ўктам"  # O and a combining mark
    for bad in ({"source": "auto2"}, {"target": "auto"}, {"target": None}):
        with pytest.raises(ValueError):
            convert_name("Ali", **bad)
        with pytest.raises(ValueError):
            convert("Ali", **bad)
    for bad in (None, 5, ["Ali"]):
        with pytest.raises(TypeError):
            convert_name(bad)
    with pytest.raises(TypeError):
        convert_name("Ali", protect=False)


@pytest.mark.parametrize("piece", [
    "'Ali' ", "'", "\u02bc", "Elena ", "I. ", "'a", "a'", "I", "lyev", "lyevlar", "vyova", "lsk", "lshansk", "PhD", "olga",
])
def test_names_are_linear(piece):
    linear(lambda n: (piece * n)[:n], lambda text: convert_name(text, target=CYRILLIC), 20_000)

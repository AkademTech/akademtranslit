"""Changes in 0.14.0.

A. Loanwords: ``evaluation/loanwords-2026-12/stems.tsv``, over the other
   sources of the Latin -> Cyrillic table (step 10 of
   ``tools/build_lexicon.py``, tested in ``test_lexicon.py``). ``budjet`` is
   бюджет and ``neft`` нефть; a final ``ь`` is written in the word alone and
   goes before a suffix (``modelning`` моделнинг), and one inside the stem
   stays (``albomlar`` альбомлар). The words that a stem of the list could
   have changed are as they were (``KEPT``). ``Sent-Kits`` is a name of the
   table. Cyrillic -> Latin has no change.

Text out of documents, words replaced in them and spelling suggestions have
test files of their own. ``js/test/changes-0.14.0.test.js`` has the same
tables for the JavaScript port.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from akademtranslit import CYRILLIC, LATIN_1995, LATIN_2026, convert, to_cyrillic, to_latin

GOLDEN = Path(__file__).resolve().parent.parent / "golden"

LOANWORDS = [
    # the Latin is not the 1995 spelling of the Cyrillic
    ("budjet", "бюджет"), ("budjetlashtirish", "бюджетлаштириш"), ("apellatsiya", "апелляция"),
    ("kostumlar", "костюмлар"), ("rejissorning", "режиссёрнинг"), ("batalon", "батальон"),
    # the final ь: in the word alone, not before a suffix
    ("neft", "нефть"), ("neftning", "нефтнинг"), ("neftni", "нефтни"), ("neftchi", "нефтчи"),
    ("model", "модель"), ("modelning", "моделнинг"), ("modellar", "моделлар"),
    ("medal", "медаль"), ("medallar", "медаллар"), ("rol", "роль"), ("roli", "роли"),
    ("tekstil", "текстиль"), ("korol", "король"), ("korollik", "короллик"),
    # one inside the stem stays
    ("albom", "альбом"), ("albomlar", "альбомлар"), ("oftalmologiya", "офтальмология"), ("kobaltli", "кобальтли"),
    # ц, э, ъ
    ("abzas", "абзац"), ("abzaslar", "абзацлар"), ("sitata", "цитата"), ("kvars", "кварц"), ("gersog", "герцог"),
    ("sendvichlar", "сэндвичлар"), ("reket", "рэкет"), ("meriya", "мэрия"), ("adyutant", "адъютант"),
    ("syomka", "съёмка"),
    # in the table before, without the ь
    ("konslager", "концлагерь"), ("konslagerlar", "концлагерлар"),
    ("kronsirkul", "кронциркуль"), ("kronsirkulni", "кронциркулни"),
    # each part of a word with a hyphen on its own
    ("vitse-kansler", "вице-канцлер"), ("neft-gaz", "нефть-газ"),
]

# Words that begin as a stem of the list, or have one after a prefix.
KEPT = [
    ("polimeriya", "полимерия"), ("mezomeriya", "мезомерия"), ("Los-Anjeles", "Лос-Анжелес"),
    ("Sent-Luis", "Сент-Луис"), ("Sent-Vinsent", "Сент-Винсент"), ("Sent-Lyusiya", "Сент-Люсия"),
    ("rolik", "ролик"), ("rulon", "рулон"), ("sirena", "сирена"), ("alfavit", "алфавит"), ("gelos", "гелос"),
    ("talkin", "талкин"), ("mazmun", "мазмун"), ("mazkur", "мазкур"), ("mazali", "мазали"),
    ("sent-vinsent", "сент-винсент"), ("rulet", "рулет"), ("modem", "модем"), ("rolikli", "роликли"),
    # left out of the list: a name, an abbreviation, or lex.uz writes it so
    ("Bill", "Билл"), ("Jek", "Жек"), ("Sangali", "Сангали"), ("Kokil", "Кокил"), ("ALT", "АЛТ"),
    ("polimialgiya", "полимиалгия"), ("sent", "сент"),
]


@pytest.mark.parametrize("latin, cyrillic", LOANWORDS + KEPT)
def test_loanwords(latin, cyrillic):
    assert to_cyrillic(latin) == cyrillic
    assert to_cyrillic(latin.upper()) == cyrillic.upper()
    assert to_cyrillic(latin[0].upper() + latin[1:]) == cyrillic[0].upper() + cyrillic[1:]
    assert convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC) == cyrillic


def test_sent_kits_is_a_name():
    assert to_cyrillic("Sent-Kits, SENT-KITS, Sent-Kitsda") == "Сент-Китс, СЕНТ-КИТС, Сент-Китсда"
    assert to_cyrillic("Sent-Kits va Nevis") == "Сент-Китс ва Невис"
    assert to_cyrillic("Sent-Kits", lexicon=False) == "Сент-Киц"


def test_the_rules_alone_and_the_other_direction_are_as_before():
    assert to_cyrillic("budjet, neft, model", lexicon=False) == "буджет, нефт, модел"
    assert to_latin("бюджет, нефть, модель, моделлар, абзац", variant=LATIN_1995) == (
        "byudjet, neft, model, modellar, abzas"
    )


def test_the_golden_file_changes_in_latin_to_cyrillic_only():
    old, new = (json.loads((GOLDEN / f"golden-{version}.json").read_bytes().decode("utf-8"))
                for version in ("0.13.0", "0.14.0"))
    assert (old["rules_version"], new["rules_version"]) == (
        "uz-2026-alphabet+project-2026.12.7", "uz-2026-alphabet+project-2026.12.8"
    )
    changed = {}
    for i, row in old["results"].items():
        for field, value in row.items():
            if new["results"][i][field] != value:
                changed.setdefault(i, set()).add(field)
    assert sorted(changed) == ["c0510", "c1014", "c1015", "c1124", "c1226", "c1305"]
    fields = set().union(*changed.values())
    assert all(field.endswith("to_cyrillic") for field in fields) and "convert_from_cyrillic_to_cyrillic" not in fields
    assert new["results"]["c0510"]["to_cyrillic"] == "ципрофлоксацин"

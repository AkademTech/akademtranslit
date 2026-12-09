// Changes in 0.4.1 (as tests/test_changes_0_4_1.py for the Python library,
// with the same tables).
//
// A: t before the suffixes -simon and -siz is т + с, with more suffixes after
// them; ц stays ц elsewhere.

import assert from "node:assert/strict";
import { test } from "node:test";

import * as lib from "../src/index.js";
import { LATIN_1995, LATIN_2026, CYRILLIC, toLatin } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";

// Python writes Cyrillic with the table of stems by default; so does the port, given it.
const convert = (text, source, target, options) => lib.convert(text, source, target, { lexicon, ...options });
const toCyrillic = (text, options) => lib.toCyrillic(text, { lexicon, ...options });
const latin2026 = (latin) => lib.convert(latin, LATIN_1995, LATIN_2026);

const LATIN = [LATIN_1995, LATIN_2026];

// --- A: t + -simon, -siz ------------------------------------------------------------

const TS_SIMON = [
  ["otsimon", "отсимон"],
  ["qurtsimon", "қуртсимон"],
  ["betsimon", "бетсимон"],
  ["toʻqimatsimon", "тўқиматсимон"],
  ["daraxtsimon", "дарахтсимон"],
  ["savatsimon", "саватсимон"],
  ["otsimonlar", "отсимонлар"],
  ["skatsimonlarga", "скатсимонларга"],
  ["Qanotsimon", "Қанотсимон"],
];

const TS_SIZ = [
  ["rahatsizlantiradi", "раҳатсизлантиради"],
  ["harakatsizlantirish", "ҳаракатсизлантириш"],
  ["harakatsizliklari", "ҳаракатсизликлари"],
  ["harakatsizliklaridan", "ҳаракатсизликларидан"],
  ["rahatsizlanish", "раҳатсизланиш"],
  ["rahatsizlanmagan", "раҳатсизланмаган"],
  ["qobiliyatsizlashtirilgan", "қобилиятсизлаштирилган"],
  ["RAHATSIZLANTIRADI", "РАҲАТСИЗЛАНТИРАДИ"],
];

const TS_SIZ_BEFORE = [
  ["rahatsiz", "раҳатсиз"],
  ["otsiz", "отсиз"],
  ["soatsiz", "соатсиз"],
  ["harakatsizligi", "ҳаракатсизлиги"],
  ["qobiliyatsizlikka", "қобилиятсизликка"],
  ["ketsa", "кетса"],
  ["adabiyotshunos", "адабиётшунос"],
];

const TS_LOANS = [
  ["ratsion", "рацион"],
  ["operatsiya", "операция"],
  ["meditsina", "медицина"],
  ["natsizm", "нацизм"],
  ["mozaitsizm", "мозаицизм"],
  ["gipokortitsizm", "гипокортицизм"],
  ["pretsizion", "прецизион"],
  ["pretsiziya", "прецизия"],
  ["ekstsiziya", "эксцизия"],
  ["aktsiz", "акциз"],
];

const TABLE_LOANS = [
  ["funksiya", "функция"],
  ["aksiya", "акция"],
  ["stansiya", "станция"],
  ["funksiyasiz", "функциясиз"],
];

test("A: t before -simon and -siz, with the table and without it", () => {
  for (const [latin, cyrillic] of [...TS_SIMON, ...TS_SIZ, ...TS_SIZ_BEFORE]) {
    for (const options of [{}, { lexicon: null }]) {
      assert.equal(convert(latin, LATIN_1995, CYRILLIC, options), cyrillic, latin);
      assert.equal(convert(latin2026(latin), LATIN_2026, CYRILLIC, options), cyrillic, latin);
    }
  }
});

test("A: t before -simon and -siz, auto and back", () => {
  for (const [latin, cyrillic] of [...TS_SIMON, ...TS_SIZ, ...TS_SIZ_BEFORE]) {
    assert.equal(toCyrillic(latin), cyrillic, latin);
    assert.equal(toCyrillic(`Matnda ${latin} soʻzi`), `Матнда ${cyrillic} сўзи`, latin);
    assert.equal(toLatin(cyrillic, LATIN_1995), latin, cyrillic);
  }
});

test("A: ts is still ц in loans", () => {
  for (const [latin, cyrillic] of TS_LOANS) {
    for (const options of [{}, { lexicon: null }]) {
      assert.equal(convert(latin, LATIN_1995, CYRILLIC, options), cyrillic, latin);
    }
  }
  for (const [latin, cyrillic] of [...TS_LOANS, ...TABLE_LOANS]) {
    assert.equal(convert(latin, LATIN_1995, CYRILLIC), cyrillic, latin);
    assert.equal(convert(latin2026(latin), LATIN_2026, CYRILLIC), cyrillic, latin);
  }
});

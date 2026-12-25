// Changes in 0.4.1 (as tests/test_changes_0_4_1.py for the Python library,
// with the same tables).
//
// A: t before the suffixes -simon and -siz is т + с, with more suffixes after
// them; ц stays ц elsewhere. B: an entry of the table that is a shorter stem
// and suffixes gives way to the shorter stem (aksenti -> aksent). C: one I, V
// or X before tip, trimestr, davr, faza or juft is a numeral. D: a bare domain
// may end in .int. E: the table has entries from a list of medical stems too.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import * as lib from "../src/index.js";
import { LATIN_1995, LATIN_2026, CYRILLIC, segments, toLatin } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { isRomanNumeral } from "../src/rules.js";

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

// --- B: a stem of the table and its form without suffixes ------------------------------

const SHORTER_STEMS = [
  ["aksent", "акцент"],
  ["aksenti", "акценти"],
  ["aksentlar", "акцентлар"],
  ["Aksentni", "Акцентни"],
  ["kultura", "культура"],
  ["kulturasi", "культураси"],
  ["kulturani", "культурани"],
  ["distansiya", "дистанция"],
  ["proporsiyalarni", "пропорцияларни"],
];

const SHORTER_STEMS_NOT_TAKEN = [
  ["atslar", "атслар"],
  ["atseton", "ацетон"],
  ["senti", "центи"],
  ["sentabr", "сентябрь"],
  ["konki", "коньки"],
  ["konkurs", "конкурс"],
];

test("B: a shorter stem of the table", () => {
  for (const [latin, cyrillic] of [...SHORTER_STEMS, ...SHORTER_STEMS_NOT_TAKEN]) {
    for (const source of LATIN) {
      const text = source === LATIN_1995 ? latin : latin2026(latin);
      assert.equal(convert(text, source, CYRILLIC), cyrillic, text);
      assert.equal(toCyrillic(text), cyrillic, text);
    }
  }
});

// --- E: the medical stems ---------------------------------------------------------------

const MEDICAL_WORDS = [
  ["konsult", "консульт"],
  ["konsultatsiya", "консультация"],
  ["ultra", "ультра"],
  ["ultratovush", "ультратовуш"],
  ["sirkul", "циркул"],
  ["moʻjiza", "мўъжиза"],
  ["moʻjizasi", "мўъжизаси"],
  ["alsgeymer", "альцгеймер"],
  ["puls", "пульс"],
  ["pulsi", "пульси"],
  ["pulslar", "пульслар"],
  ["pulsiz", "пулсиз"],
  ["puli", "пули"],
  ["konvulsiya", "конвульсия"],
  ["mkmol", "мкмоль"],
  ["serebral", "церебрал"],
  ["serebro", "церебро"],
  ["sefalosporin", "цефалоспорин"],
  ["sefalosporinlar", "цефалоспоринлар"],
  ["endarterektomiya", "эндартерэктомия"],
  ["vitrektomiya", "витрэктомия"],
  ["Bemorda Alsgeymer kasalligi", "Беморда Альцгеймер касаллиги"],
];

const DIFFERENSI = [
  ["differensi", "дифференци"],
  ["differensial", "дифференциал"],
  ["differensiatsiya", "дифференциация"],
  ["differensiyalashgan", "дифференциялашган"],
  ["differensirovka", "дифференцировка"],
];

test("E: medical stems", () => {
  for (const [latin, cyrillic] of [...MEDICAL_WORDS, ...DIFFERENSI]) {
    for (const source of LATIN) {
      const text = source === LATIN_1995 ? latin : latin2026(latin);
      assert.equal(convert(text, source, CYRILLIC), cyrillic, text);
    }
  }
  assert.deepEqual(lexicon.get("differensi"), ["дифференци", "дифференци"]);
  assert.equal(lexicon.get("differens"), null);
  assert.deepEqual(lexicon.get("mkmol"), ["мкмоль", "мкмоль"]);
  assert.ok(lexicon.items().some(([stem, , , only]) => stem === "puls" && only));
  for (const stem of ["nitrogliserin", "braxiosefal"]) assert.equal(lexicon.get(stem), null);
  assert.deepEqual(lexicon.get("patsient"), ["пациент", "пациент"]); // a misspelt loanword (0.15.0)
});

// Every row of evaluation/medical-2026-12/stems.tsv whose Latin is the 1995
// spelling of its Cyrillic (as tests/test_medical_stems.py).
test("E: every medical stem", () => {
  const text = readFileSync(new URL("../../evaluation/medical-2026-12/stems.tsv", import.meta.url), "utf8");
  const rows = text
    .split("\n")
    .filter((line) => line && !line.startsWith("#"))
    .slice(1)
    .map((line) => line.split("\t"));
  assert.equal(rows.length, 80);
  const notStandard = [];
  for (const [latin, cyrillic] of rows) {
    if (lib.convert(cyrillic, CYRILLIC, LATIN_1995, { protect: false }) !== latin) {
      notStandard.push(latin);
      continue;
    }
    assert.equal(convert(latin, LATIN_1995, CYRILLIC), cyrillic, latin);
    assert.equal(convert(latin2026(latin), LATIN_2026, CYRILLIC), cyrillic, latin);
  }
  assert.deepEqual(notStandard, ["braxiosefal", "nitrogliserin", "patsient"]);
});

test("B: the shorter stem is the entry", () => {
  assert.deepEqual(lexicon.get("aksent"), ["акцент", "акцент"]);
  assert.equal(lexicon.get("aksenti"), null);
  assert.deepEqual(lexicon.get("kultura"), ["культура", "культура"]);
  assert.equal(lexicon.get("kulturasi"), null);
  assert.equal(lexicon.get("ats"), null);
  assert.deepEqual(lexicon.get("atslar"), ["атслар", "атслар"]);
});

// --- C: one Roman numeral before five more words -----------------------------------------

const ROMAN_0_4_1 = [
  ["I tip", "I тип"],
  ["V juft", "V жуфт"],
  ["I trimestr", "I триместр"],
  ["V davr", "V давр"],
  ["X faza", "X фаза"],
  ["I tipdagi", "I типдаги"],
  ["II trimestrda", "II триместрда"],
  ["V JUFT", "V ЖУФТ"],
  ["I-tip", "I-тип"],
  ["I\u{A0}trimestr", "I\u{A0}триместр"],
  ["II tip qandli diabet", "II тип қандли диабет"],
  ["I va II tip", "I ва II тип"],
  ["V juft kranial nervlar", "V жуфт краниал нервлар"],
];

const ROMAN_STILL_LETTERS = [
  ["V tez", "В тез"],
  ["I tovushi", "И товуши"],
  ["V harfi", "В ҳарфи"],
];

test("C: one Roman numeral before five more words", () => {
  for (const [latin, cyrillic] of [...ROMAN_0_4_1, ...ROMAN_STILL_LETTERS]) {
    for (const source of [...LATIN, "auto"]) {
      const text = source === LATIN_2026 ? latin2026(latin) : latin;
      assert.equal(convert(text, source, CYRILLIC), cyrillic, `${source}: ${text}`);
      assert.equal(convert(text, source, CYRILLIC, { lexicon: null }), cyrillic, `${source}: ${text}`);
    }
  }
});

test("C: the five words in the rule", () => {
  for (const word of ["tip", "trimestr", "davr", "faza", "juft"]) {
    assert.ok(isRomanNumeral("I", "", "", word), word);
    assert.ok(isRomanNumeral("V", "", "", word[0].toUpperCase() + word.slice(1) + "lar"), word);
    assert.ok(!isRomanNumeral("L", "", "", word), word);
  }
});

// --- D: the ending .int ---------------------------------------------------------------

const INT_DOMAINS = [
  ["Manba: who.int", ["who.int"]],
  ["Batafsil: www.who.int/news/item/2026", ["www.who.int/news/item/2026"]],
  ["Batafsil: who.int/news/item/2026.", ["who.int/news/item/2026"]],
  ["JSST (WHO.INT) maʼlumoti", ["WHO.INT"]],
  ["iris.who.int va kun.uz", ["iris.who.int", "kun.uz"]],
  ["Nuqta.int", ["Nuqta.int"]],
];

const INT_WORDS = [
  ["integral", "интеграл"],
  ["internet", "интернет"],
  ["intensiv", "интенсив"],
  ["Internet tarmogʻi", "Интернет тармоғи"],
  ["print", "принт"],
  ["int", "инт"],
  ["sayt.internet", "сайт.интернет"],
  ["sayt.intensiv", "сайт.интенсив"],
  ["sayt.int-", "сайт.инт-"],
];

test("D: a bare domain ending in .int is protected", () => {
  for (const [text, urls] of INT_DOMAINS) {
    const found = segments(text)
      .filter(([, kind]) => kind === "url")
      .map(([piece]) => piece);
    assert.deepEqual(found, urls, text);
    for (const url of urls) {
      assert.ok(toCyrillic(text).includes(url), text);
      assert.ok(lib.convert(text, LATIN_1995, LATIN_2026).includes(url), text);
    }
  }
});

test("D: words with int are converted", () => {
  for (const [latin, cyrillic] of INT_WORDS) assert.equal(toCyrillic(latin), cyrillic, latin);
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

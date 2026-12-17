// Changes in 0.6.1 (as tests/test_changes_0_6_1.py for the Python library,
// with the same tables): ʼ and ʻ before a word are quotes, not letters; two
// marks after o or g are one word.
//
// 1. The marks before the first letter of a word are not part of it, and
//    stay as they are.
// 2. A mark after the last letter is part of the word, except that where k
//    marks open it, as many as k marks at the end close it, each the same
//    character as the one that opens it, outermost first.
// 3. With an initial capital, the first code point of the result that has
//    case is made a capital.
// 4. After o or g, two marks before a letter are the turned comma and the
//    tutuq belgisi: mo''jiza is moʻʼjiza.
// A mark with no letter after it is read as before (golden c0271). normalize()
// is as in 0.6.0: its output does not change in a patch release.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  Protect,
  convert,
  migrationReport,
  normalize,
  normalizeApostrophes,
  scriptSpans,
  sortKey,
  validate,
} from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { applyCase, mapWords, words } from "../src/rules.js";
import { APOSTROPHE_VARIANTS } from "../src/tables.js";

const C = CYRILLIC;
const L95 = LATIN_1995;
const L26 = LATIN_2026;

// Python's convert() uses the table of stems by default; here it is passed.
const conv = (text, source, target, options) => convert(text, source, target, { lexicon, ...options });

function check(rows) {
  for (const [text, source, target, expected] of rows) {
    assert.equal(conv(text, source, target), expected, `${text} ${source} -> ${target}`);
  }
}

// --- the rows of the report ----------------------------------------------------------------

// [text, source, target, 0.6.1]; the comment is what 0.6.0 gave.
const FIXED = [
  ["ʼЕрʼ", C, L95, "ʼYerʼ"], // ʼerʼ
  ["ʼМоскваʼ", C, L95, "ʼMoskvaʼ"], // ʼmoskvaʼ
  ["ʻТошкентʻ", C, L95, "ʻToshkentʻ"], // ʼtoshkentʼ
  ["ʼYerʼ", C, L95, "ʼYerʼ"], // ʼyerʼ (Latin text read as Cyrillic)
  ["ʼYerʼ dedi", L95, C, "ʼЕрʼ деди"], // Ъеръ деди
  ["ʻYerʻ dedi", L95, C, "ʻЕрʻ деди"], // Ъеръ деди
  ["ʼYerʼ dedi", L95, L26, "ʼYerʼ dedi"], // ʼyerʼ dedi
  ["ʼjamʼʼ", L95, C, "ʼжамъʼ"], // ъжамъъ
  ["ʼжамъʼ", C, L95, "ʼjamʼʼ"], // as 0.6.0
];

// As in 0.6.0.
const SAME = [
  ["'Yer' dedi", L95, C, "'Ер' деди"],
  ["‘Oʻzbekiston’", L95, C, "‘Ўзбекистон’"],
  ["jamʼ", L95, C, "жамъ"],
  ["shamʼ", L95, C, "шамъ"],
  ["manʼ etildi", L95, C, "манъ этилди"],
  ["mamnuʼ", L95, C, "мамнуъ"],
  ["«jamʼ»", L95, C, "«жамъ»"],
  ["maʼno", L95, C, "маъно"],
  ["Oʻzbekiston", L95, C, "Ўзбекистон"],
  ["OʻZBEKISTON", L95, C, "ЎЗБЕКИСТОН"],
  ["MChJ", L95, C, "МЧЖ"],
  ["ToshDU", L95, C, "ТошДУ"],
  ["AQShda", L95, C, "АҚШда"],
  ["maʼno", L95, L26, "maʼno"],
  ["Oʻzbekiston", L95, L26, "Özbekiston"],
  ["OʻZBEKISTON", L95, L26, "ÖZBEKISTON"],
  ["MChJ", L95, L26, "MÇJ"],
  ["ToshDU", L95, L26, "ToşDU"],
  ["AQShda", L95, L26, "AQŞda"],
];

test("the rows", () => {
  check(FIXED);
  check(SAME);
});

// --- the edges -----------------------------------------------------------------------------

const EDGES = [
  ["ʼʼЕрʼʼ", C, L95, "ʼʼYerʼʼ"], // two at each end
  ["ʼЕр", C, L95, "ʼYer"], // at the start only
  ["Ерʼ", C, L95, "Yerʼ"], // at the end only: part of the word, as in 0.6.0
  ["ʼЕрʻ", C, L95, "ʼYerʼ"], // another mark at the end: part of the word
  ["ʼʻЕрʻʼ", C, L95, "ʼʻYerʻʼ"], // two marks, closed outermost first
  ["ʼʻЕрʼʻ", C, L95, "ʼʻYerʼʼ"], // not in that order: part of the word
  ["ʼЕрʼʼ", C, L95, "ʼYerʼʼ"], // one opens, one closes, one is the word's
  ["ʹЕрʹ", C, L95, "ʹYerʹ"], // the prime, the third mark that is a letter
  ["(ʼЕрʼ)", C, L95, "(ʼYerʼ)"], // beside punctuation
  ["ʼЎЗБЕКИСТОНʼ", C, L95, "ʼOʻZBEKISTONʼ"], // all caps
  ["ʼЕрʼ ва ʻҚумʻ", C, L26, "ʼYerʼ va ʻQumʻ"],
  ["ʼbogʼ", L95, C, "ʼбогʼ"], // the same mark closes it, after g too
  ["ʻbogʻʻ", L95, C, "ʻбоғʻ"],
  ["ʼXIXʼ asr", L95, C, "ʼXIXʼ аср"], // a Roman numeral in quotes
  ["2026 ʼyilʼ", L95, C, "2026 ʼйилʼ"], // a quoted word is not a date's, as before
  ["ʼYerʼ dedi", "auto", C, "ʼЕрʼ деди"],
  ["ʼЕрʼ деди", "auto", L26, "ʼYerʼ dedi"],
];

test("the edges", () => check(EDGES));

test("a mark with no letter after it is read as before", () => {
  check([
    ["ʼ", L95, C, "ъ"], // golden c0271: the tutuq belgisi on its own
    ["ʻ", L95, C, "ъ"], // golden c0339
    ["a ʼ b", L95, C, "а ъ б"],
    ["ʼ2026ʼ", L95, C, "ъ2026ъ"],
    ["ʼ2026ʼ", C, L95, "ʼ2026ʼ"],
  ]);
});

test("a protected URL stays as it is", () => {
  const url = "https://example.com/ʼЕрʼ";
  assert.equal(conv(url, C, L95), url);
  assert.equal(conv("ʼЕрʼ " + url, C, L95), "ʼYerʼ " + url);
  assert.equal(conv("ʼЕрʼ " + url, C, L95, { protect: false }), "ʼYerʼ https://example.com/ʼYerʼ");
});

test("every mark before a word", () => {
  for (const mark of APOSTROPHE_VARIANTS) {
    assert.equal(conv(mark + "Ер", C, L95), mark + "Yer");
    assert.equal(conv(mark + "Yer dedi", L95, C), mark + "Ер деди");
  }
});

// --- two marks after o or g ----------------------------------------------------------------

// [text, source, target, 0.6.1]; the comment is what 0.6.0 gave.
const TWO_MARKS = [
  ["mo''jiza", L95, L95, "moʻʼjiza"], // moʻ'jiza
  ["mo''jiza", L95, C, "мўъжиза"], // мў'жиза
  ["mo''jiza", L95, L26, "möʼjiza"], // mö'jiza
  ["mo‘’jiza", L95, C, "мўъжиза"], // мў’жиза
  ["mo’’jiza", L95, C, "мўъжиза"],
  ["mo``jiza", L95, C, "мўъжиза"],
  ["Mo''tabar", L95, C, "Мўътабар"],
  ["Mo''tabar", L95, L26, "Möʼtabar"],
  ["mo''tadil", L95, C, "мўътадил"],
  ["MO''JIZA", L95, C, "МЎЪЖИЗА"],
  ["go''zal", L95, L95, "goʻʼzal"],
  ["ʼmo''jizaʼ", L95, C, "ʼмўъжизаʼ"],
  // as in 0.6.0
  ["moʻʼjiza", L95, L26, "möʼjiza"],
  ["moʻʼjiza", L95, C, "мўъжиза"],
  ["мўъжиза", C, L95, "moʻjiza"],
  ["mo'ʼjiza", L95, L95, "moʻʼjiza"],
  ["moʻ'jiza", L95, L95, "moʻʼjiza"],
  ["ma'no", L95, L95, "maʼno"],
  ["o'zbek", L95, L95, "oʻzbek"],
  ["sun'iy", L95, L95, "sunʼiy"],
  ["bo'", L95, L95, "boʻ"], // one mark at the end
  ["bo''", L95, L95, "boʻ'"], // two at the end: no letter after them
  ["ma''no", L95, L95, "ma''no"], // not after o or g
  ["mo'''jiza", L95, L95, "moʻ''jiza"], // three
];

test("two marks after o or g", () => check(TWO_MARKS));

test("two marks after o or g are one word", () => {
  assert.deepEqual(validate("mo''jiza", L95), [[0, 8, "mark-form", "moʻʼjiza"]]);
  assert.deepEqual(validate("mo‘’jiza", L95), [[0, 8, "mark-form", "moʻʼjiza"]]);
  assert.deepEqual(validate("moʻʼjiza", L95), []);
  assert.deepEqual(scriptSpans("mo''jiza"), [["mo''jiza", "latin_1995"]]);
  const report = migrationReport("mo''jiza");
  assert.deepEqual([report.words, report.round_trip, report.result], [1, true, "möʼjiza"]);
  for (const text of ["mo''jiza", "mo‘’jiza", "moʻʼjiza"]) {
    assert.equal(normalizeApostrophes(text), "moʻʼjiza");
    // 0.6.0 left the marks of moʻʼjiza as they were in "ascii"; both are marks
    // of the word, so both are ' now.
    assert.equal(normalizeApostrophes(text, "ascii"), "mo''jiza");
    for (const style of ["unicode", "ascii"]) {
      const once = normalizeApostrophes(text, style);
      assert.equal(normalizeApostrophes(once, style), once);
      assert.equal(normalizeApostrophes(once), "moʻʼjiza");
    }
    assert.deepEqual(sortKey(text, L95)[0], [22, 35, 39, 19, 18, 34, 11]);
    assert.equal(normalize(text), "mojiza");
  }
});

// --- out of scope, as in 0.6.0 -------------------------------------------------------------

test("out of scope rows are as they were", () => {
  check([
    ["IgЕ", C, L95, "IgYe"], // a Latin word with a Cyrillic Е
    ["Оʼзбек", C, L95, "Oʼzbek"], // a Cyrillic О and the tutuq belgisi
    ["'ma'no'", L95, C, "'маъно'"], // an ASCII closing quote after o: 'маънў until 0.8.0
    ["Botsvana", L95, C, "Ботсвана"], // Боцвана until 0.8.0, the table of official names
    ["Prinsipi", L95, C, "Принципи"], // alone, not the name San-Tome va Prinsipi
  ]);
});

// The rule looks at one word: a quote around two or more keeps its closing mark
// in the last word, and a mark beside a protected span has no word to open.
test("the rule looks at one word", () => {
  for (const [text, protect, expected] of [
    ["ʼV asrʼ", true, "ʼV асръ"], // 0.6.0: Ъв асръ
    ["ʼe-ilovaʼ", true, "ʼе-иловаъ"], // 0.6.0: ъе-иловаъ
    ["ʼToshkent shahriʼ", true, "ʼТошкент шаҳриъ"], // 0.6.0: Ътошкент шаҳриъ
    ["ʼAslMatnʼ", new Protect({ terms: ["AslMatn"] }), "ъAslMatnъ"], // as in 0.6.0
    ["ʼSpO2ʼ", true, "ъSpO2ъ"], // as in 0.6.0
  ]) {
    assert.equal(conv(text, L95, C, { protect }), expected, text);
  }
});

// --- the other functions that split words --------------------------------------------------

test("case starts at the first letter with case", () => {
  assert.equal(applyCase("Ер", "ʼyer"), "ʼYer");
  assert.equal(applyCase("𝐀Ş", "𝐀ş"), "𝐀Ş"); // 𝐀 is a letter without case
  assert.equal(applyCase("Ер", "yer"), "Yer");
});

test("words: the runs without the quotes", () => {
  const spans = {
    "ʼЕрʼ": [1, 3],
    "ʼjamʼʼ": [1, 5],
    "ʼʼЕрʼʼ": [2, 4],
    "ʼЕр": [1, 3],
    "Ерʼ": [0, 3],
    "ʼЕрʻ": [1, 4],
    "ʼʻЕрʻʼ": [2, 4],
    "ʼʻЕрʼʻ": [2, 6],
    "ʼ": [0, 1],
    "ʼʼ": [0, 2],
  };
  for (const [run, [start, end]] of Object.entries(spans)) {
    const found = words(run);
    assert.equal(found.length, 1, run);
    assert.deepEqual([found[0].index, found[0].index + found[0][0].length], [start, end], run);
  }
});

test("mapWords keeps the quotes", () => {
  assert.equal(
    mapWords("ʼЕрʼ ва ʼjamʼʼ", (word) => word.toUpperCase()),
    "ʼЕРʼ ВА ʼJAMʼʼ",
  );
});

test("validate and scriptSpans see the word", () => {
  assert.deepEqual(validate("ʼЕрʼ", L95), [[1, 3, "cyrillic-word", "Yer"]]);
  assert.deepEqual(validate("ʼYerʼ dedi", C), []);
  assert.deepEqual(scriptSpans("ʼЕрʼ"), [
    ["ʼ", null],
    ["Ер", "cyrillic"],
    ["ʼ", null],
  ]);
  const report = migrationReport("ʼYerʼ dedi");
  assert.deepEqual([report.words, report.check, report.result], [2, [], "ʼYerʼ dedi"]);
});

test("normalizeApostrophes leaves the quotes", () => {
  // 0.6.0 read the closing ʼ after o or g as the turned comma: ʼRadioʻ.
  for (const style of ["unicode", "ascii"]) {
    assert.equal(normalizeApostrophes("ʼRadioʼ va ʼbogʼ", style), "ʼRadioʼ va ʼbogʼ");
  }
});

test("sortKey does not count the quotes", () => {
  for (const orthography of [L95, L26]) {
    const primary = (text) => sortKey(text, orthography)[0];
    assert.deepEqual(primary("ʼmanoʼ"), primary("mano"));
    assert.deepEqual(primary("ʻmanoʻ"), primary("mano"));
    assert.deepEqual(primary("ʼmano"), primary("mano"));
    assert.deepEqual(primary("ʼjamʼʼ"), primary("jamʼ"));
    assert.deepEqual(primary("ʼ"), [39]); // the tutuq belgisi on its own, as in 0.6.0
    assert.deepEqual(primary("a ʼ b"), [11, 0, 39, 0, 12]);
  }
});

test("normalize is as in 0.6.0", () => {
  assert.equal(normalize("ʼЕрʼ"), "er");
  assert.equal(normalize("Ерʼ"), "yer");
  assert.equal(normalize("ʼYerʼ"), "yer");
  assert.equal(normalize("ʻТошкентʻ"), "toshkent");
});

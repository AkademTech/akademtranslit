// Changes in 0.8.0 (as tests/test_changes_0_8_0.py for the Python library,
// with the same tables).
//
// B. A quote that closes a word after o or g: in Latin text, one of the six
//    marks ' ‘ ’ ʻ ʼ ` after o, O, g or G at the end of a word closes a
//    quote, and is not the mark of oʻ or gʻ, when the end of the text, a space
//    or punctuation (not another mark) follows it and the word begins with a
//    quote mark after the start of the text, a space or an opening bracket:
//    'ma'no' -> 'маъно'. convert (every direction from Latin),
//    normalizeApostrophes, validate and migrationReport read it.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  convert,
  migrationReport,
  normalize,
  normalizeApostrophes,
  scriptSpans,
  sortKey,
  toAscii,
  toCyrillic,
  toLatin,
  validate,
} from "../src/index.js";
import { QUOTE_MARKS, closingQuote, words } from "../src/rules.js";
import { APOSTROPHE_VARIANTS } from "../src/tables.js";

// --- B: the closing quote ------------------------------------------------------------------

// [text, source, target, 0.8.0, 0.7.0].
const CLOSING = [
  ["'ma'no'", LATIN_1995, CYRILLIC, "'маъно'", "'маънў"],
  ["‘ma’no’", LATIN_1995, CYRILLIC, "‘маъно’", "‘маънў"],
  ["'bog'", LATIN_1995, CYRILLIC, "'бог'", "'боғ"],
  ["'bog'", LATIN_1995, LATIN_2026, "'bog'", "'boğ"],
  ["'bog'", LATIN_1995, LATIN_1995, "'bog'", "'bogʻ"],
  ["'bog'", LATIN_2026, LATIN_1995, "'bog'", "'bogʻ"],
  ["'bog'", LATIN_2026, CYRILLIC, "'бог'", "'боғ"],
  ["'bog'", "auto", CYRILLIC, "'бог'", "'боғ"],
  ["U 'tog' dedi.", "auto", LATIN_2026, "U 'tog' dedi.", "U 'toğ dedi."],
  ["('bog')", LATIN_1995, CYRILLIC, "('бог')", "('боғ)"],
  ["['bog'] {'bog'}", LATIN_1995, CYRILLIC, "['бог'] {'бог'}", "['боғ] {'боғ}"],
  ["'BOG', 'Tog'!", LATIN_1995, CYRILLIC, "'БОГ', 'Тог'!", "'БОҒ, 'Тоғ!"],
  ["'o'", LATIN_1995, CYRILLIC, "'о'", "'ў"],
  ["ʼbogʻ", LATIN_1995, CYRILLIC, "ʼбогʻ", "ʼбоғ"],
  ["`bog`", LATIN_1995, CYRILLIC, "`бог`", "`боғ"],
  [
    "'Toshkentga bordik' dedi va 'bog'?",
    LATIN_1995,
    CYRILLIC,
    "'Тошкентга бордик' деди ва 'бог'?",
    "'Тошкентга бордик' деди ва 'боғ?",
  ],
];

// [text, source, target, output]: as 0.7.0 gives them.
const UNCHANGED = [
  ["'bog''", LATIN_1995, CYRILLIC, "'боғ'"],
  ["Bu 'yo'q' degani", LATIN_1995, CYRILLIC, "Бу 'йўқ' дегани"],
  ["(to'g'ri')", LATIN_1995, CYRILLIC, "(тўғри')"],
  ["bog'", LATIN_1995, CYRILLIC, "боғ"],
  ["tog'.", LATIN_1995, CYRILLIC, "тоғ."],
  ["'bog'5", LATIN_1995, CYRILLIC, "'боғ5"],
  ["'bog'x", LATIN_1995, CYRILLIC, "'боғх"],
  ["\"'bog'\"", LATIN_1995, CYRILLIC, "\"'боғ\""],
  ["x 'bog´", LATIN_1995, CYRILLIC, "х 'боғ"],
  ["x 'bogʹ", LATIN_1995, CYRILLIC, "х 'боғ"],
  ["ʻbogʻ", LATIN_1995, CYRILLIC, "ʻбогʻ"],
  ["'Тоғ'", "auto", LATIN_1995, "'Togʻ'"],
];

test("B: a quote that closes a word after o or g", () => {
  for (const [text, source, target, neu, old] of CLOSING) {
    assert.equal(convert(text, source, target), neu, text);
    assert.notEqual(neu, old);
  }
});

test("B: the mark of oʻ and gʻ where no quote closes", () => {
  for (const [text, source, target, expected] of UNCHANGED) assert.equal(convert(text, source, target), expected, text);
});

test("B: the six marks and what may follow", () => {
  assert.deepEqual([...QUOTE_MARKS].sort(), [..."'‘’ʻʼ`"].sort());
  for (const mark of QUOTE_MARKS) assert.ok(APOSTROPHE_VARIANTS.includes(mark));
  for (const mark of QUOTE_MARKS) {
    for (const after of ["", " ", ",", ".", "!", "?", ")", "»", ":", "\n", "\u{A0}"]) {
      assert.equal(convert(`'bog${mark}${after}`, LATIN_1995, CYRILLIC), `'бог${mark}${after}`);
      assert.equal(convert(`${mark}bog'${after}`, LATIN_1995, CYRILLIC), `${mark}бог'${after}`);
    }
    for (const after of [...APOSTROPHE_VARIANTS, "5", "+", "x"]) {
      assert.ok(!convert(`'bog${mark}${after}`, LATIN_1995, CYRILLIC).includes(`бог${mark}`), `${mark}${after}`);
    }
  }
});

test("B: the closing quote helper", () => {
  assert.ok(closingQuote("'ma'no'", 1, 7));
  assert.ok(!closingQuote("'ma'no'", 1, 7, 1));
  assert.ok(closingQuote("x 'bog' y", 3, 7));
  assert.ok(closingQuote("x('bog' y", 3, 7));
  assert.ok(!closingQuote("x'bog' y", 2, 6));
  assert.ok(!closingQuote("'bog'y", 1, 5));
  assert.ok(closingQuote("'bog'y", 1, 5, 0, 5));
  // Code points beside the marks: an astral space-like letter is not a space.
  assert.ok(!closingQuote("\u{1D400}'bog' y", 3, 7));
  assert.ok(closingQuote("'bog'\u{1F600}".slice(0, 5), 1, 5));
  assert.deepEqual(words("'ma'no' va bog'", true).map((m) => m[0]), ["ma'no", "va", "bog'"]);
  assert.deepEqual(words("'ma'no' va bog'").map((m) => m[0]), ["ma'no'", "va", "bog'"]);
});

test("B: normalizeApostrophes keeps a closing quote", () => {
  assert.equal(normalizeApostrophes("‘ma’no’"), "‘maʼno’");
  assert.equal(normalizeApostrophes("'ma'no'", "ascii"), "'ma'no'");
  assert.equal(normalizeApostrophes("'bog' va bog'"), "'bog' va bogʻ");
  assert.equal(normalizeApostrophes("'bog''"), "'bogʻ'");
  assert.equal(normalizeApostrophes("(to'g'ri')"), "(toʻgʻri')");
});

test("B: validate reads the word without its closing quote", () => {
  assert.deepEqual(validate("'ma'no'", LATIN_1995), [[1, 6, "mark-form", "maʼno"]]);
  assert.deepEqual(validate("'bog'", LATIN_1995), []);
  assert.deepEqual(validate("bog'", LATIN_1995), [[0, 4, "mark-form", "bogʻ"]]);
  assert.deepEqual(validate("'bog'", LATIN_2026), []);
  assert.deepEqual(validate("Тоғ 'bog'", CYRILLIC), []);
});

test("B: migrationReport, toLatin, toCyrillic and toAscii", () => {
  const report = migrationReport("'bog' va bog'");
  assert.equal(report.result, "'bog' va boğ");
  assert.deepEqual([report.words, report.changed], [3, 1]);
  assert.equal(toCyrillic("'bog'"), "'бог'");
  assert.equal(toLatin("'bog'"), "'bog'");
  assert.equal(toAscii("'tog' bog'"), "tog bog");
});

test("B: the other functions keep the words of 0.7.0", () => {
  assert.deepEqual(scriptSpans("'bog'"), [["'", null], ["bog'", "latin_1995"]]);
  assert.equal(normalize("'bog'"), normalize("'bogʻ"));
  assert.deepEqual(sortKey("'bog'", LATIN_1995)[0], sortKey("'bogʻ", LATIN_1995)[0]);
});

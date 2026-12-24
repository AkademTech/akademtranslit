// Changes in 0.13.0. The same tables as tests/test_changes_0_13_0.py, whose
// head describes the changes.
//
// M. validate(): a word with a capital that toLowerCase() and then
//    toUpperCase() do not give back (the capital ß, and ǅ ǈ ǋ ǲ) is not
//    decomposed.
//
// The names, the word forms and the syllables have test files of their own.

import assert from "node:assert/strict";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, SCRIPTS, convert, migrationReport, validate, validateCounts } from "../src/index.js";

const LATIN = [LATIN_1995, LATIN_2026];

// --- M: validate and the capitals that have no way back ----------------------------------

const NO_FINDINGS = [
  "STRAẞE", "ẞ", "Straße", "ǅemal", "ǈuba", "ǋiva", "ǲado", "ǅ", "ǄEMAL", "ǆemal", "ƻ", "ẞƻǅ", "Facebook",
  "ẞaʼno", // was a wrong-mark in latin_1995: SS is one letter longer
];

// [word, orthography, code, suggestion]
const FINDINGS = [
  ["ẞa'no", LATIN_1995, "mark-form", "ẞaʼno"],
  ["Oʼẞ", LATIN_1995, "wrong-mark", "Oʻẞ"],
  ["Oʻẞ", LATIN_2026, "latin-1995-word", "Öẞ"],
  ["SCHLOẞ", LATIN_2026, "digraph", "SÇLOẞ"],
  ["ƻshǅ", LATIN_2026, "digraph", "ƻşǅ"],
  ["ẞö", LATIN_1995, "latin-2026-word", "ẞoʻ"],
  ["ẞó", LATIN_2026, "look-alike", "ẞö"],
  ["Oʻẞ", CYRILLIC, "latin-1995-word", "Ўẞ"],
  ["\u212Aẞ", LATIN_2026, "decomposed", "Kẞ"],
];

test("M: a foreign word with a capital that has no way back is no finding", () => {
  for (const orthography of LATIN) {
    for (const word of NO_FINDINGS) {
      const text = `Bu ${word} edi`;
      assert.deepEqual(validate(text, orthography), [], text);
      assert.deepEqual(validateCounts(text, orthography), {}, text);
      assert.deepEqual(migrationReport(text).check, [], text);
      for (const target of LATIN) assert.equal(convert(text, orthography, target).split(" ")[1], word);
    }
  }
});

test("M: its other findings stay, with its own letter in the suggestion", () => {
  for (const [word, orthography, code, suggestion] of FINDINGS) {
    assert.deepEqual(validate(word, orthography), [[0, word.length, code, suggestion]], word);
  }
});

test("M: decomposed is what NFC changes", () => {
  // On every letter that has a case or that NFC changes, but the ideographs.
  let seen = 0;
  for (let cp = 0x80; cp < 0x20000; cp++) {
    const ch = String.fromCodePoint(cp);
    if (!/\p{L}/u.test(ch) || (cp >= 0xf900 && cp < 0xfb00)) continue;
    if (ch.toLowerCase() === ch && ch.toUpperCase() === ch && ch.normalize("NFC") === ch) continue;
    seen += 1;
    for (const word of [`${ch}a`, `A${ch}A`]) {
      for (const orthography of SCRIPTS) {
        for (const [, , code, suggestion] of validate(word, orthography)) {
          if (code !== "decomposed") continue;
          assert.equal(suggestion, word.normalize("NFC"));
          assert.notEqual(suggestion, word);
        }
      }
    }
  }
  assert.ok(seen > 2_000);
});

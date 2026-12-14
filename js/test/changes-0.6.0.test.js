// Changes in 0.6.0 (as tests/test_changes_0_6_0.py for the Python library,
// with the same tables): the tutuq belgisi sorts after the letters.
//
// sortKey in latin_1995 and latin_2026 gives the tutuq belgisi a weight of
// its own, right after the last letter of the alphabet: 11 + 28, after z in
// 2026 and after ch in 1995, where the laws on both alphabets list it. That is
// ʼ and every apostrophe mark the library reads as it (in a word, not after o
// or g). Before, it was not counted: maʼno had the key of mano. Unchanged:
// cyrillic, punctuation and quotes around a word, the turned comma of oʻ and
// gʻ, the 1995 order z oʻ gʻ sh ch.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_1995_ALPHABET,
  LATIN_2026,
  LATIN_2026_ALPHABET,
  TUTUQ,
  sortKey,
} from "../src/index.js";
import { APOSTROPHE_VARIANTS } from "../src/tables.js";

const primary = (text, orthography) => sortKey(text, orthography)[0];

// Python's tuple order: the weights element by element (a prefix first), then the text.
function compareKeys([a, s], [b, t]) {
  for (let i = 0; i < Math.min(a.length, b.length); i++) {
    if (a[i] !== b[i]) return a[i] - b[i];
  }
  if (a.length !== b.length) return a.length - b.length;
  return s < t ? -1 : s > t ? 1 : 0;
}

function assertSorts(expected, orthography) {
  const keyed = (words) => words.map((w) => [sortKey(w, orthography), w]);
  for (const words of [[...expected].reverse(), [...expected.slice(1), expected[0]]]) {
    const sorted = keyed(words)
      .sort(([a], [b]) => compareKeys(a, b))
      .map(([, w]) => w);
    assert.deepEqual(sorted, expected);
  }
}

// --- the weight ------------------------------------------------------------------------------

test("the tutuq belgisi weighs one more than the last letter", () => {
  for (const [orthography, alphabet] of [
    [LATIN_1995, LATIN_1995_ALPHABET],
    [LATIN_2026, LATIN_2026_ALPHABET],
  ]) {
    assert.deepEqual(primary(alphabet[alphabet.length - 1], orthography), [11 + alphabet.length - 1]);
    assert.deepEqual(primary(TUTUQ, orthography), [11 + alphabet.length]);
    assert.deepEqual(primary(TUTUQ, orthography), [39]);
    assert.equal(primary("maʼno", orthography)[2], 39);
  }
});

// --- the order -------------------------------------------------------------------------------

// [orthography, words in order], as ORDER in the Python test.
const ORDER = [
  [LATIN_2026, ["mano", "mazza", "maʼno", "me"]], // 0.5.1: mano, maʼno, mazza, me
  [LATIN_1995, ["mano", "mazza", "machit", "maʼno", "me"]], // after ch, the last 1995 unit
  [LATIN_2026, ["az", "aʼ", "aw"]], // after z; w is not in the alphabet
  [LATIN_1995, ["az", "ach", "aʼ", "aw"]],
  [LATIN_1995, ["Isʼhoq", "Ishonch"]], // s + ʼ + h before sh, as before
  [LATIN_1995, ["zarar", "oʻrik", "gʻoz", "shamol", "choy"]], // as before
  [LATIN_2026, ["sabr", "şahar", "çaqmoq", "tabiat"]], // as before
];

test("the tutuq belgisi sorts after the last letter", () => {
  for (const [orthography, expected] of ORDER) assertSorts(expected, orthography);
});

test("the examples", () => {
  assert.ok(compareKeys(sortKey("maʼno", LATIN_2026), sortKey("mazza", LATIN_2026)) > 0);
  assert.ok(compareKeys(sortKey("maʼno", LATIN_2026), sortKey("me", LATIN_2026)) < 0);
  assert.ok(compareKeys(sortKey("Isʼhoq", LATIN_1995), sortKey("Ishonch", LATIN_1995)) < 0);
});

// --- every mark the library reads as the tutuq belgisi --------------------------------------

test("every form of the mark in a word weighs the same", () => {
  for (const orthography of [LATIN_1995, LATIN_2026]) {
    for (const mark of APOSTROPHE_VARIANTS) {
      assert.deepEqual(primary(`ma${mark}no`, orthography), primary("maʼno", orthography), mark);
      assert.deepEqual(primary(`MA${mark}NO`, orthography), primary("maʼno", orthography), mark);
    }
  }
});

// --- what stays as it was ------------------------------------------------------------------

test("cyrillic does not count the mark", () => {
  assert.deepEqual(primary("maʼno", CYRILLIC), primary("mano", CYRILLIC));
  assert.notDeepEqual(primary("маъно", CYRILLIC), primary("мано", CYRILLIC)); // ъ is a letter, as before
});

test("quotes and punctuation around a word are not counted", () => {
  // Not after o or g: a closing quote there reads as the turned comma of oʻ, gʻ.
  for (const orthography of [LATIN_1995, LATIN_2026]) {
    for (const text of ["'taʼqib'", "‘taʼqib’", "«taʼqib»", "(taʼqib)"]) {
      assert.deepEqual(primary(text, orthography), primary("taʼqib", orthography), text);
    }
  }
});

test("a mark after o or g is the turned comma", () => {
  // In latin_1995 part of oʻ and gʻ; in latin_2026 not counted (oʻ reads as o).
  for (const mark of APOSTROPHE_VARIANTS) {
    assert.deepEqual(primary(`go${mark}zal`, LATIN_1995), primary("goʻzal", LATIN_1995), mark);
    assert.deepEqual(primary(`go${mark}zal`, LATIN_2026), primary("gozal", LATIN_2026), mark);
    assert.deepEqual(primary(`bog${mark}`, LATIN_2026), primary("bog", LATIN_2026), mark);
  }
});

// syllables() and hyphenate() (0.13.0). A mirror of tests/test_hyphenation.py;
// the words, the texts and Python's results are those of the fixture made from
// tests/hyphenation_samples.py and evaluation/lexuz-2026-12.

import assert from "node:assert/strict";
import { test } from "node:test";

import { Protect, convert, hyphenate, syllables } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { linear, readFixture } from "./support.js";

const SOFT_HYPHEN = "\u00ad";

test("syllables, hyphenate: Python's results on the samples and the words of lexuz", () => {
  const { results } = readFixture(/^hyphenation-/u);
  assert.ok(results.length > 4000);
  const misses = [];
  for (const [text, divided, marked] of results) {
    const found = [syllables(text), hyphenate(text, "|")];
    if (JSON.stringify(found) !== JSON.stringify([divided, marked])) misses.push([text, divided, marked, ...found]);
  }
  assert.deepEqual(misses, []);
});

test("syllables: the rules, in the three orthographies", () => {
  assert.deepEqual(syllables("O\u02bbzbekiston"), ["O\u02bbz", "be", "kis", "ton"]);
  assert.deepEqual(syllables("san\u02bcat"), ["san\u02bc", "at"]);
  assert.deepEqual(syllables("\u015fahar"), ["\u015fa", "har"]);
  assert.deepEqual(syllables("дарё"), ["дар", "ё"]);
  assert.deepEqual(syllables("объект"), ["объ", "ект"]);
  for (const word of ["yaproq", "singil", "darslik", "non", "kitob2", "ota-ona", "", "Facebook"]) assert.equal(syllables(word), null, word);
});

test("hyphenate: the mark, what is protected, and what is there already", () => {
  assert.equal(hyphenate("maktab"), `mak${SOFT_HYPHEN}tab`);
  assert.equal(hyphenate("Maktab", ""), "Maktab");
  assert.equal(hyphenate("https://misol.uz/maktab kitob", "-"), "https://misol.uz/maktab ki-tob");
  assert.equal(hyphenate("kitob.uz", "-", { protect: false }), "ki-tob.uz");
  assert.equal(hyphenate("Maktab kitob", "-", { protect: new Protect({ terms: ["Maktab"] }) }), "Maktab ki-tob");
  const once = hyphenate("Maktabimizda yangi kitoblar bor.");
  assert.equal(hyphenate(once), once);
  assert.equal(once.replaceAll(SOFT_HYPHEN, ""), "Maktabimizda yangi kitoblar bor.");
  assert.equal(hyphenate("Kitob \u{1F600}kitob", "-"), "Ki-tob \u{1F600}ki-tob");
});

test("convert reads the two sides of a soft hyphen as two words", () => {
  assert.equal(convert(hyphenate("maktab"), "latin_1995", "cyrillic"), `мак${SOFT_HYPHEN}таб`);
  assert.equal(convert("konsert", "latin_1995", "cyrillic", { lexicon }), "концерт");
  assert.equal(convert(hyphenate("konsert"), "latin_1995", "cyrillic", { lexicon }), `кон${SOFT_HYPHEN}серт`);
});

test("hyphenate, syllables: arguments", () => {
  assert.throws(() => hyphenate(), TypeError);
  assert.throws(() => hyphenate("a", null), TypeError);
  assert.throws(() => hyphenate("a", "-", { protekt: false }), TypeError);
  assert.throws(() => hyphenate("a", "-", { protect: 5 }), RangeError);
  assert.throws(() => syllables(), TypeError);
});

test("syllables and hyphenate take linear time", async () => {
  for (const piece of ["maktab ", "maktab", "ʼa", "rr", "объе", "ь", "\u00ada", "a.", "ʻ"]) {
    // Eight times as long: linear work takes 8 times as long and quadratic
    // work 64. Most of these texts are one word, which leaves so much for the
    // garbage collector that the ratio of 2 to 1 says little.
    const make = (n) => piece.repeat(n / piece.length);
    await linear(make, (text) => hyphenate(text), 5_000, piece, 8, 24);
    await linear(make, (text) => syllables(text), 5_000, piece, 8, 24);
  }
});

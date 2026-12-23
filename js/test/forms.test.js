// The forms of a word (0.12.0): stems() and isForm() against Python's results
// for tests/form_samples.py and a part of evaluation/lexuz-2026-12, and the
// grammar and its lists against Python's.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import * as forms from "../src/forms.js";
import { isForm, stems } from "../src/forms.js";
import { VERSION } from "../src/index.js";
import { readFixture } from "./support.js";

const fixture = readFixture(new RegExp(`^forms-${VERSION.replaceAll(".", "\\.")}\\.json$`, "u"));

const asJson = (value) => {
  if (value instanceof Map) return Object.fromEntries([...value].map(([k, v]) => [k, asJson(v)]));
  if (value instanceof Set) return [...value].sort();
  return value;
};

test("the grammar and its lists are Python's", () => {
  assert.equal(forms.GRAMMAR, fixture.grammar);
  assert.equal(forms.DERIVED, fixture.derived);
  assert.equal(forms.MAX_WORD, fixture.max_word);
  assert.deepEqual(Object.keys(forms.CLOSED).sort(), Object.keys(fixture.lists).sort());
  for (const [name, value] of Object.entries(fixture.lists)) assert.deepEqual(asJson(forms.CLOSED[name]), value, name);
});

test("isForm() of each pair", () => {
  assert.ok(fixture.pairs.length > 200);
  for (const [word, stem, plain, derived] of fixture.pairs) {
    assert.equal(isForm(word, stem), plain, `${word} ${stem}`);
    assert.equal(isForm(word, stem, { derived: true }), derived, `${word} ${stem}, derived`);
  }
});

test("stems() of each word", () => {
  const words = new Set(fixture.words);
  assert.ok(fixture.results.length > 2000);
  const misses = [];
  for (const [word, plain, derived] of fixture.results) {
    const found = [stems(word, words), stems(word, words, { derived: true })];
    if (JSON.stringify(found) !== JSON.stringify([plain, derived])) misses.push([word, plain, derived, found]);
  }
  assert.deepEqual(misses, []);
});

test("what words may be, and the errors", () => {
  for (const words of [new Set(["kitob"]), new Map([["kitob", 1]]), { has: (word) => word === "kitob" }]) {
    assert.deepEqual(stems("kitoblar", words), ["kitob"]);
  }
  for (const words of [undefined, null, "kitob", ["kitob"], {}]) assert.throws(() => stems("kitoblar", words), TypeError);
  assert.throws(() => stems(3, new Set()), TypeError);
  assert.throws(() => isForm("a"), TypeError);
  assert.throws(() => isForm("a", "a", { derive: true }), TypeError);
});

test("a long word is not read", () => {
  const words = new Set(["kitob"]);
  assert.deepEqual(stems(`kitob${"lar".repeat(100_000)}`, words, { derived: true }), []);
});

test("forms.d.ts declares every export", () => {
  const dts = readFileSync(new URL("../src/forms.d.ts", import.meta.url), "utf8");
  for (const name of Object.keys(forms)) {
    assert.match(dts, new RegExp(`^export declare (?:const|function) ${name}\\b`, "mu"));
  }
});

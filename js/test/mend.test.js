// Text copied from a PDF, mended (0.18.0): mend() and mendDetailed() against
// Python's results for tests/mend_samples.py, evaluation/mend-2026-12 and random
// texts, and the closed classes of the rules against Python's.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { VERSION } from "../src/index.js";
import * as module from "../src/mend.js";
import { mend, mendDetailed, Mended } from "../src/mend.js";
import { linear, readFixture } from "./support.js";

const fixture = readFixture(new RegExp(`^mend-${VERSION.replaceAll(".", "\\.")}\\.json$`, "u"));
const FOLDER = new URL("../../evaluation/mend-2026-12/", import.meta.url);

test("the closed classes are Python's", () => {
  const { patterns, ...lists } = module.CLOSED;
  assert.deepEqual([...module.KINDS], fixture.kinds);
  assert.deepEqual(Object.keys(lists).sort(), Object.keys(fixture.lists).sort());
  for (const [name, value] of Object.entries(fixture.lists)) {
    assert.deepEqual(lists[name] instanceof Set ? [...lists[name]].sort() : lists[name], value, name);
  }
  assert.deepEqual(Object.keys(patterns).sort(), Object.keys(fixture.patterns).sort());
  for (const [name, pattern] of Object.entries(fixture.patterns)) {
    const source = patterns[name].source.replace(/\\u([0-9a-f]{4})/gu, (_, code) => String.fromCharCode(parseInt(code, 16)));
    // Python's fullmatch() and match() are written as anchors.
    assert.ok([`^${pattern}$`, `^(?:${pattern})$`, `^(?:${pattern})`].includes(source), `${name}: ${source}`);
  }
});

test("mend() and mendDetailed() of each text", () => {
  const words = new Set(fixture.words);
  const options = [undefined, { lines: true }, { words }, { lines: true, words }];
  assert.ok(fixture.results.length > 1500);
  const misses = [];
  for (const [text, ...results] of fixture.results) {
    const chars = [...text]; // the offsets count code points
    results.forEach((want, i) => {
      const got = mendDetailed(text, options[i]);
      let done = 0;
      let out = "";
      for (const change of got) {
        out += chars.slice(done, change.start).join("") + change.new;
        assert.equal(change.old, chars.slice(change.start, change.end).join(""), text);
        done = change.end;
      }
      out += chars.slice(done).join("");
      const same = JSON.stringify(got.map((c) => [c.start, c.end, c.old, c.new, c.kind])) === JSON.stringify(want);
      if (!same || mend(text, options[i]) !== out) misses.push([text, i, want, got]);
      assert.equal(mend(out, options[i]), out, text);
    });
  }
  assert.deepEqual(misses, []);
});

test("the sentences of evaluation/mend-2026-12", () => {
  const words = new Set(fixture.words);
  const rows = readFileSync(new URL("tiklash.tsv", FOLDER), "utf8").split("\n").slice(1).filter(Boolean);
  assert.equal(rows.length, 66);
  for (const row of rows) {
    const [text, right, group] = row.split("\t").map((cell) => cell.replaceAll("\\n", "\n"));
    assert.equal(mend(text, { lines: group === "satr", words: group === "ichki" ? words : undefined }), right);
  }
  const lines = readFileSync(new URL("tegilmasin.txt", FOLDER), "utf8").split("\n").filter(Boolean);
  assert.equal(lines.length, 37);
  for (const line of lines) assert.equal(mend(line, { lines: true, words }), line);
});

test("the records", () => {
  const changes = mendDetailed("😀 oﬁs, to ‘g ‘ri");
  assert.deepEqual(changes.map((c) => ({ ...c })), [
    { start: 3, end: 4, old: "ﬁ", new: "fi", kind: "character" },
    { start: 8, end: 11, old: "o ‘", new: "oʻ", kind: "mark" },
    { start: 11, end: 14, old: "g ‘", new: "gʻ", kind: "mark" },
  ]);
  assert.ok(changes[0] instanceof Mended && Object.isFrozen(changes[0]));
  assert.deepEqual(mendDetailed("Bogʻ ichida"), []);
});

test("what words may be, and the errors", () => {
  const text = "tad- qiqot";
  const known = (word) => word === "tadqiqot";
  for (const words of [new Set(["tadqiqot"]), new Map([["tadqiqot", 1]]), { has: known }, known]) {
    assert.equal(mend(text, { words }), "tadqiqot");
  }
  assert.equal(mend(text, { words: null }), text);
  for (const words of ["tadqiqot", ["tadqiqot"], {}, 3]) assert.throws(() => mend(text, { words }), TypeError);
  for (const run of [mend, mendDetailed]) {
    assert.throws(() => run(), TypeError);
    assert.throws(() => run(null), TypeError);
    assert.throws(() => run(3), TypeError);
    assert.throws(() => run("a", { line: true }), TypeError);
    assert.throws(() => run("a", true), TypeError);
  }
});

test("the time grows with the length of the text", async () => {
  const pieces = ["o ‘", "to ‘g ‘ri ", "‘a ", " ‘a", "‘", "a-\n", "ma-\nsa ", "- ", "\u00ad ", "\n", " \n", "ма ъ", "ma\n", "5-\n", "   ", "https://a.uz/o ‘"];
  for (const piece of pieces) {
    const make = (n) => piece.repeat(Math.ceil(n / piece.length)).slice(0, n);
    await linear(make, (text) => mend(text, { lines: true, words: () => false }), 16_000, JSON.stringify(piece));
  }
});

test("mend.d.ts declares every export", () => {
  const dts = readFileSync(new URL("../src/mend.d.ts", import.meta.url), "utf8");
  for (const name of Object.keys(module)) {
    assert.match(dts, new RegExp(`^export declare (?:const|function|class) ${name}\\b`, "mu"));
  }
});

test("index.js does not load the module", () => {
  const seen = new Set();
  const visit = (name) => {
    if (seen.has(name)) return;
    seen.add(name);
    const text = readFileSync(new URL(`../src/${name}`, import.meta.url), "utf8");
    for (const match of text.matchAll(/^(?:import|export)\b[^;]*?\bfrom\s+"\.\/([^"]+)"/gmu)) visit(match[1]);
  };
  visit("index.js");
  assert.ok(seen.has("convert.js") && !seen.has("mend.js"));
});

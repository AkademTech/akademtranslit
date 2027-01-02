// The JavaScript examples in README.md and in the pages of docs/ run, and give
// what the page says they give, as tests/test_readme.py runs the Python ones
// with doctest.
//
// An example is one line of a ```js block: `name(arguments); // result`, where
// the arguments and the result are JSON. Any other line of such a block, other
// than an import, a comment or a blank line, fails the test, so an example
// cannot be skipped by mistake.

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

import * as main from "../src/index.js";
import { mend } from "../src/mend.js";

const lib = { ...main, mend };
const EXAMPLE = /^(\w+)\((.*)\); \/\/ (.+)$/u;

const blocksOf = (path) => {
  const page = readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
  return [...page.matchAll(/^```js\n([\s\S]*?)^```$/gmu)].map((match) => match[1]);
};

const check = (blocks) => {
  let checked = 0;
  for (const block of blocks) {
    for (const line of block.split("\n")) {
      if (line === "" || line.startsWith("import ") || line.startsWith("//")) continue;
      const match = EXAMPLE.exec(line);
      assert.ok(match, `not an example: ${line}`);
      const [, name, args, result] = match;
      assert.equal(typeof lib[name], "function", name);
      assert.deepEqual(lib[name](...JSON.parse(`[${args}]`)), JSON.parse(result), line);
      checked += 1;
    }
  }
  return checked;
};

// How many examples each page has; a page that is not here has none.
const PAGES = {
  "README.md": 3,
  "docs/mend.md": 2,
  "docs/orthographies.md": 8,
  "docs/passages.md": 4,
  "docs/validating.md": 2,
};

for (const [path, number] of Object.entries(PAGES)) {
  test(`${path}: the JavaScript examples`, () => assert.equal(check(blocksOf(path)), number));
}

test("no other page has JavaScript examples", () => {
  const pages = readdirSync(new URL("../../docs/", import.meta.url)).filter((name) => name.endsWith(".md"));
  const others = pages.map((name) => `docs/${name}`).filter((path) => !(path in PAGES));
  assert.deepEqual(others.filter((path) => blocksOf(path).length > 0), []);
});

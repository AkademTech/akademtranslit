// The JavaScript examples in README.md and docs/mend.md (0.18.0) run, and give
// what the page says they give, as tests/test_readme.py runs the Python ones
// with doctest.
//
// An example is one line of a ```js block: `name(arguments); // result`, where
// the arguments and the result are JSON. Any other line of such a block, other
// than an import, a comment or a blank line, fails the test, so an example
// cannot be skipped by mistake.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import * as main from "../src/index.js";
import { mend } from "../src/mend.js";

const lib = { ...main, mend };
const EXAMPLE = /^(\w+)\((.*)\); \/\/ (.+)$/u;

const examples = (path, least) => {
  const page = readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
  const blocks = [...page.matchAll(/^```js\n([\s\S]*?)^```$/gmu)].map((match) => match[1]);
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
  assert.ok(blocks.length >= 1 && checked >= least, `${blocks.length} blocks, ${checked} examples`);
};

test("README.md: the JavaScript examples", () => examples("README.md", 7));

test("docs/mend.md: the JavaScript examples", () => examples("docs/mend.md", 2));

// The Latin -> Cyrillic exceptions table (0.4.0), as tests/test_lexicon.py
// for the Python library: the Lexicon class, and the table in ../src/lexicon.js,
// which must have the entries of src/akademtranslit/lexicon_data.py.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { lexicon } from "../src/lexicon.js";
import { Lexicon, lexiconWordToCyrillic } from "../src/rules.js";

const PYTHON_TABLE = new URL("../../src/akademtranslit/lexicon_data.py", import.meta.url);

test("the table has the entries of lexicon_data.py, in its order", () => {
  const python = readFileSync(PYTHON_TABLE, "utf8");
  const body = python.slice(python.indexOf('ENTRIES = """\\\n') + 15, python.lastIndexOf('"""'));
  const lines = lexicon.items().map(([stem, alone, before]) => (before === alone ? `${stem} ${alone}\n` : `${stem} ${alone} ${before}\n`));
  assert.equal(lines.join(""), body);
  assert.ok(lexicon.size > 1000);
  assert.equal(lexicon.source, "lexuz-core-2026-12-06");
  assert.equal(python.match(/^SOURCE = "(.*)"$/mu)[1], lexicon.source);
});

test("Lexicon", () => {
  const table = new Lexicon("avtomobil автомобиль автомобил\nobyekt объект\n", "test");
  assert.equal(table.size, 2);
  assert.equal(table.source, "test");
  assert.deepEqual(table.get("avtomobil"), ["автомобиль", "автомобил"]);
  assert.deepEqual(table.get("obyekt"), ["объект", "объект"]);
  assert.equal(table.get("avto"), null);
  assert.deepEqual(table.items(), [["avtomobil", "автомобиль", "автомобил"], ["obyekt", "объект", "объект"]]);
  assert.throws(() => new Lexicon(["avtomobil автомобиль"]), TypeError);
  assert.ok(Object.isFrozen(table));
});

test("lexiconWordToCyrillic: the stem alone, before a suffix, at a letter's end, the longest", () => {
  const table = new Lexicon("avtomobil автомобиль автомобил\nkompleks комплекс\nsex цех\nsexr сеҳр\n");
  const cases = [
    ["avtomobil", "автомобиль"],
    ["avtomobillar", "автомобиллар"],
    ["komplekslar", "комплекслар"],
    ["kompleksh", "комплекш"], // sh is one letter
    ["sexrli", "сеҳрли"],
    ["sexlar", "цехлар"],
    ["yangi", "янги"],
  ];
  for (const [latin, cyrillic] of cases) assert.equal(lexiconWordToCyrillic(latin, table), cyrillic, latin);
});

test("the table on words of lex.uz", () => {
  const cases = [
    ["avtomobil", "автомобиль"],
    ["avtomobillar", "автомобиллар"],
    ["kompyuter", "компьютер"],
    ["kompyuterlar", "компьютерлар"],
    ["obyektlarining", "объектларининг"],
    ["rekonstruksiya", "реконструкция"],
    ["neft", "нефт"],
    ["sexrli", "сехрли"],
    ["yulduz", "юлдуз"],
  ];
  for (const [latin, cyrillic] of cases) assert.equal(lexiconWordToCyrillic(latin, lexicon), cyrillic, latin);
});

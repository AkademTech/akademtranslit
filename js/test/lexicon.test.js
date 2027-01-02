// The Latin -> Cyrillic exceptions table (0.4.0), as tests/test_lexicon.py
// for the Python library: the Lexicon class, and the table in ../src/lexicon.js,
// which must have the entries of src/akademtranslit/lexicon_data.py.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, convert, toCyrillic, toLatin, validate } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { Lexicon, lexiconWordToCyrillic } from "../src/rules.js";
import { KNOWN_NAMES } from "../src/tables.js";

const PYTHON_TABLE = new URL("../../src/akademtranslit/lexicon_data.py", import.meta.url);

test("the table has the entries of lexicon_data.py, in its order", () => {
  const python = readFileSync(PYTHON_TABLE, "utf8");
  const body = python.slice(python.indexOf('ENTRIES = """\\\n') + 15, python.lastIndexOf('"""'));
  const lines = lexicon.items().map(([stem, alone, before, only]) => {
    const key = only ? `${stem}+` : stem;
    return before === alone ? `${key} ${alone}\n` : `${key} ${alone} ${before}\n`;
  });
  assert.equal(lines.join(""), body);
  assert.equal(lexicon.size, 2011);
  assert.equal(
    lexicon.source,
    "lexuz-core-2026-12-06+medical-2026-12+review-2026-12+loanwords-2026-12+misspellings-2026-12+terms-2026-12",
  );
  assert.equal(python.match(/^SOURCE = "(.*)"$/mu)[1], lexicon.source);
  // The prefixes of compound words (0.5.0): PREFIXES = (...) in Python.
  const tuple = python.slice(python.indexOf("PREFIXES = (\n"), python.indexOf(")\n", python.indexOf("PREFIXES = (\n")));
  assert.deepEqual([...lexicon.prefixes], [...tuple.matchAll(/"([^"]+)",/gu)].map((m) => m[1]));
  assert.equal(lexicon.prefixes.length, 49);
  // The official names (0.8.0; 25 since 0.14.0): PROPER_NAMES = (...) in Python;
  // KNOWN_NAMES of ../src/tables.js after them (0.15.0).
  const at = python.indexOf("PROPER_NAMES = (\n");
  const names = python.slice(at, python.indexOf("\n)\n", at));
  const official = [...names.matchAll(/\("([^"]+)", "([^"]+)"\),/gu)].map((m) => [m[1], m[2]]);
  assert.equal(official.length, 25);
  assert.deepEqual(lexicon.names, [...official, ...KNOWN_NAMES]);
  // The families of terms (0.17.0): FAMILIES = (...) in Python.
  const from = python.indexOf("FAMILIES = (\n");
  const families = python.slice(from, python.indexOf("\n)\n", from));
  assert.deepEqual(lexicon.families, [...families.matchAll(/^ {4}\("(.*)", "(.+)", "(.*)", "(.+)"\),$/gmu)].map((m) => m.slice(1)));
  assert.equal(lexicon.families.length, 201); // 200 before 0.19.0
});

test("Lexicon", () => {
  const table = new Lexicon("avtomobil автомобиль автомобил\nobyekt объект\n", "test");
  assert.equal(table.size, 2);
  assert.equal(table.source, "test");
  assert.deepEqual(table.get("avtomobil"), ["автомобиль", "автомобил"]);
  assert.deepEqual(table.get("obyekt"), ["объект", "объект"]);
  assert.equal(table.get("avto"), null);
  assert.deepEqual(table.items(), [["avtomobil", "автомобиль", "автомобил", false], ["obyekt", "объект", "объект", false]]);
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

test("Lexicon: a stem that takes suffixes only", () => {
  const table = new Lexicon("sex+ цех\nsentr+ центр\n");
  assert.deepEqual(table.items(), [["sentr", "центр", "центр", true], ["sex", "цех", "цех", true]]);
  const cases = [
    ["sex", "цех"],
    ["sexlar", "цехлар"],
    ["sexlarining", "цехларининг"],
    ["sexrli", "сехрли"], // r is no suffix
    ["sentrlashtirish", "центрлаштириш"],
    ["sentrilobulyar", "сентрилобуляр"],
  ];
  for (const [latin, cyrillic] of cases) assert.equal(lexiconWordToCyrillic(latin, table), cyrillic, latin);
  assert.equal(convert("Sexi", LATIN_1995, CYRILLIC, { lexicon: table }), "Цехи");
  const shorter = new Lexicon("obyekt объект\nobyektiv+ объективъ\n");
  assert.equal(lexiconWordToCyrillic("obyektivlar", shorter), "объективълар");
  assert.equal(lexiconWordToCyrillic("obyektivizm", shorter), "объективизм");
});

test("the table on words of lex.uz", () => {
  const cases = [
    ["avtomobil", "автомобиль"],
    ["avtomobillar", "автомобиллар"],
    ["kompyuter", "компьютер"],
    ["kompyuterlar", "компьютерлар"],
    ["obyektlarining", "объектларининг"],
    ["rekonstruksiya", "реконструкция"],
    ["neft", "нефть"], // a loanword (0.14.0)
    ["neftni", "нефтни"],
    ["sexrli", "сехрли"],
    ["yulduz", "юлдуз"],
    ["sex", "цех"],
    ["sexlar", "цехлар"],
    ["sirk", "цирк"],
    ["sirka", "сирка"],
  ];
  for (const [latin, cyrillic] of cases) assert.equal(lexiconWordToCyrillic(latin, lexicon), cyrillic, latin);
});

test("the lexicon option: convert, toCyrillic; none by default", () => {
  assert.equal(toCyrillic("Avtomobil va obyektlar", { lexicon }), "Автомобиль ва объектлар");
  assert.equal(toCyrillic("Avtomobil va obyektlar"), "Автомобил ва обектлар");
  for (const none of [undefined, null, false]) assert.equal(toCyrillic("obyekt", { lexicon: none }), "обект");
  assert.equal(convert("obyekt", LATIN_1995, CYRILLIC, { lexicon }), "объект");
  assert.equal(convert("obyektşunos", LATIN_2026, CYRILLIC, { lexicon }), "объектшунос");
  assert.equal(convert("AVTOMOBILLAR", "auto", CYRILLIC, { lexicon }), "АВТОМОБИЛЛАР");
  assert.equal(convert("Kompyuter", "auto", CYRILLIC, { lexicon }), "Компьютер");
  for (const target of [LATIN_1995, LATIN_2026]) {
    assert.equal(convert("объект obyekt", "auto", target, { lexicon }), "obyekt obyekt");
  }
});

test("the lexicon option: validate suggests with it", () => {
  assert.deepEqual(validate("Тошкент obyektgoʻshti", "cyrillic", { lexicon }), [[8, 21, "latin-1995-word", "объектгўшти"]]);
  assert.deepEqual(validate("Тошкент obyektgoʻshti", "cyrillic"), [[8, 21, "latin-1995-word", "обектгўшти"]]);
});

test("the lexicon option: only a Lexicon", () => {
  assert.throws(() => convert("obyekt", "auto", CYRILLIC, { lexicon: true }), /import \{ lexicon \} from "akademtranslit\/lexicon"/u);
  assert.throws(() => toCyrillic("obyekt", { lexicon: "yes" }), TypeError);
  assert.throws(() => validate("", "cyrillic", { lexicon: {} }), TypeError);
  assert.throws(() => toLatin("объект", LATIN_1995, { lexicon }), TypeError); // to_latin has no lexicon
});

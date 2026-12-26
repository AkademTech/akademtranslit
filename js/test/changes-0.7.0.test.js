// Changes in 0.7.0 (as tests/test_changes_0_7_0.py for the Python library,
// with the same tables): validate(text, orthography, { codes }) and
// validateCounts().
//
// 1. codes: null or left out returns every finding, as 0.6.1 does; an array
//    or a Set of codes of CODES returns the findings with one of them only,
//    in the same order; an empty one returns []. An unknown code is a
//    RangeError (Python's ValueError); one string, another kind of
//    collection or a code that is not a string is a TypeError.
// 2. The findings are made first and picked after: a word whose finding is
//    left out gets none in its place.
// 3. validateCounts: a plain object of code -> number, the codes with a
//    finding only, in the order of CODES; the arguments and errors of
//    validate().
// tools/make-fixtures.py records the same calls on every golden input
// (test/traps.test.js) and the errors (test/api.test.js).

import assert from "node:assert/strict";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, SCRIPTS, migrationReport, validate, validateCounts } from "../src/index.js";
import { CODES } from "../src/checks.js";
import { lexicon } from "../src/lexicon.js";
import { readGolden } from "./support.js";

const HIDDEN = ["invisible", "decomposed", "latin-1995-word", "latin-2026-word"];
const SHOWN = CODES.filter((code) => !HIDDEN.includes(code));

// --- three texts, every code -----------------------------------------------------------------

// [text, orthography, every finding]: between them, all 11 codes.
const TEXTS = [
  [
    "Tosh­kent Özbek Toshkеnt Тошкент Oʻzbekiston Ŏzbek Ōzbek",
    LATIN_2026,
    [
      [0, 4, "digraph", "Toş"],
      [4, 5, "invisible", ""],
      [10, 12, "decomposed", "Ö"],
      [17, 25, "mixed-script", "Toshkent"],
      [26, 33, "cyrillic-word", "Toşkent"],
      [34, 45, "latin-1995-word", "Özbekiston"],
      [46, 51, "look-alike", "Özbek"],
      [52, 57, "letter-form", "Özbek"],
    ],
  ],
  [
    "Özbekiston oʼzbek o'zbek o'zbеk Ŏzbek",
    LATIN_1995,
    [
      [0, 10, "latin-2026-word", "Oʻzbekiston"],
      [11, 17, "wrong-mark", "oʻzbek"],
      [18, 24, "mark-form", "oʻzbek"],
      [25, 31, "mixed-script", "o'zbek"],
      [32, 37, "look-alike", "Oʻzbek"],
    ],
  ],
  [
    "Тошкент oʻrdak, şahar, Тошкeнт, Google", // a Latin e
    CYRILLIC,
    [
      [8, 14, "latin-1995-word", "ўрдак"],
      [16, 21, "latin-2026-word", "шаҳар"],
      [23, 30, "mixed-script", "Тошкент"],
    ],
  ],
];

// The same counts, in the order of CODES.
const COUNTS = [
  {
    invisible: 1,
    decomposed: 1,
    "mixed-script": 1,
    "cyrillic-word": 1,
    "latin-1995-word": 1,
    "look-alike": 1,
    "letter-form": 1,
    digraph: 1,
  },
  { "mixed-script": 1, "latin-2026-word": 1, "look-alike": 1, "wrong-mark": 1, "mark-form": 1 },
  { "mixed-script": 1, "latin-1995-word": 1, "latin-2026-word": 1 },
];

// Python's validate() writes Cyrillic with the table of stems by default.
const check = (text, orthography, options) => validate(text, orthography, { lexicon, ...options });
const counts = (text, orthography, options) => validateCounts(text, orthography, { lexicon, ...options });
const picked = (found, codes) => found.filter(([, , code]) => codes.includes(code));

test("the texts have every code", () => {
  assert.deepEqual(new Set(TEXTS.flatMap(([, , found]) => found.map(([, , code]) => code))), new Set(CODES));
});

test("without codes, every finding", () => {
  for (const [text, orthography, found] of TEXTS) {
    assert.deepEqual(check(text, orthography), found);
    assert.deepEqual(check(text, orthography, { codes: null }), found);
    assert.deepEqual(check(text, orthography, { codes: undefined }), found);
    assert.deepEqual(check(text, orthography, { codes: CODES }), found);
    assert.deepEqual(check(text, orthography, { codes: new Set(CODES) }), found);
  }
});

test("each code alone", () => {
  for (const code of CODES) {
    let hits = 0;
    for (const [text, orthography, found] of TEXTS) {
      const result = check(text, orthography, { codes: [code] });
      assert.deepEqual(result, picked(found, [code]), `${code}: ${text}`);
      hits += result.length;
    }
    assert.ok(hits >= 1, code);
  }
});

test("several codes keep the order, in an array or a Set", () => {
  const lists = [
    ["digraph", "invisible"],
    ["mark-form", "wrong-mark", "latin-2026-word"],
    ["mixed-script", "cyrillic-word", "latin-1995-word", "latin-2026-word"],
    ["digraph", "digraph", "letter-form"],
    SHOWN,
    HIDDEN,
  ];
  for (const codes of lists) {
    for (const [text, orthography, found] of TEXTS) {
      assert.deepEqual(check(text, orthography, { codes }), picked(found, codes));
      assert.deepEqual(check(text, orthography, { codes: new Set(codes) }), picked(found, codes));
    }
  }
});

test("no code, no finding", () => {
  for (const [text, orthography] of TEXTS) {
    for (const empty of [[], new Set()]) {
      assert.deepEqual(check(text, orthography, { codes: empty }), []);
      assert.deepEqual(counts(text, orthography, { codes: empty }), {});
    }
  }
});

test("what the integrator shows", () => {
  const [text, orthography] = TEXTS[0];
  assert.deepEqual(check(text, orthography, { codes: SHOWN }), [
    [0, 4, "digraph", "Toş"],
    [17, 25, "mixed-script", "Toshkent"],
    [26, 33, "cyrillic-word", "Toşkent"],
    [46, 51, "look-alike", "Özbek"],
    [52, 57, "letter-form", "Özbek"],
  ]);
  assert.deepEqual(Object.entries(counts(text, orthography, { codes: SHOWN })), [
    ["mixed-script", 1],
    ["cyrillic-word", 1],
    ["look-alike", 1],
    ["letter-form", 1],
    ["digraph", 1],
  ]);
});

// --- one finding per word, after the filter too ---------------------------------------------

test("a word left out gets no other finding", () => {
  // o'zbеk, with a Cyrillic е: mixed-script comes first.
  const word = "o'zbеk";
  assert.deepEqual(validate(word, LATIN_1995), [[0, 6, "mixed-script", "o'zbek"]]);
  assert.deepEqual(validate("o'zbek", LATIN_1995), [[0, 6, "mark-form", "oʻzbek"]]);
  assert.deepEqual(validate(word, LATIN_1995, { codes: ["mark-form"] }), []);
  assert.deepEqual(validate(word, LATIN_1995, { codes: CODES.filter((c) => c !== "mixed-script") }), []);
  assert.deepEqual(validateCounts(word, LATIN_1995, { codes: ["mark-form"] }), {});
  // Toshkеnt, with a Cyrillic е.
  const text = "Toshkеnt shahri";
  assert.deepEqual(validate(text, LATIN_2026), [
    [0, 8, "mixed-script", "Toshkent"],
    [9, 15, "digraph", "şahri"],
  ]);
  assert.deepEqual(validate(text, LATIN_2026, { codes: new Set(["digraph"]) }), [[9, 15, "digraph", "şahri"]]);
  assert.deepEqual(validateCounts(text, LATIN_2026, { codes: new Set(["digraph"]) }), { digraph: 1 });
});

test("a character finding and a word finding are picked apart", () => {
  const text = "Tosh­kent Özbek";
  assert.deepEqual(validate(text, LATIN_2026), [
    [0, 4, "digraph", "Toş"],
    [4, 5, "invisible", ""],
    [10, 12, "decomposed", "Ö"],
  ]);
  assert.deepEqual(validate(text, LATIN_2026, { codes: ["invisible", "decomposed"] }), [
    [4, 5, "invisible", ""],
    [10, 12, "decomposed", "Ö"],
  ]);
  assert.deepEqual(validate(text, LATIN_2026, { codes: ["digraph"] }), [[0, 4, "digraph", "Toş"]]);
});

test("indices still count code points", () => {
  const text = "\u{1D400}\u{1D401} Toshkent Oʻzbekiston";
  assert.deepEqual(validate(text, LATIN_2026, { codes: ["latin-1995-word"] }), [
    [12, 23, "latin-1995-word", "Özbekiston"],
  ]);
});

// --- the golden inputs: no codes is 0.6.1, and the codes only pick ------------------------------

// The 1276 golden inputs of 0.7.0 (c0001-c1276): the ones added after may
// have findings that a later release changes (0.8.0, a closing quote). Three
// suggestions changed since: пицца is pitsa (0.15.0), and MÇJ and МЧЖнинг are
// MChJ and MChJning (0.16.0).
const cases = JSON.parse(readGolden("inputs.json").toString("utf8")).cases.filter(({ id }) => Number(id.slice(1)) <= 1276);
const SINCE = [["pitssa", "pitsa"], ["MCHJ", "MChJ"], ["MCHJning", "MChJning"]];
const golden061 = JSON.parse(
  SINCE.reduce((text, [old, now]) => text.replaceAll(`"${old}"`, `"${now}"`), readGolden("golden-0.6.1.json").toString("utf8")),
).results;

test("without codes, validate is 0.6.1's on every golden input", () => {
  assert.equal(cases.length, 1276);
  for (const { id, text } of cases) {
    for (const orthography of SCRIPTS) {
      const expected = golden061[id][`validate_${orthography}`];
      assert.deepEqual(check(text, orthography), expected, id);
      assert.deepEqual(check(text, orthography, { codes: null }), expected, id);
    }
  }
});

test("codes pick from the findings of every golden input", () => {
  for (const codes of [...CODES.map((code) => [code]), SHOWN, HIDDEN]) {
    for (const { id, text } of cases) {
      for (const orthography of SCRIPTS) {
        const expected = picked(golden061[id][`validate_${orthography}`], codes);
        assert.deepEqual(check(text, orthography, { codes }), expected, `${id} ${codes}`);
      }
    }
  }
});

test("validateCounts on every golden input", () => {
  for (const { id, text } of cases) {
    for (const orthography of SCRIPTS) {
      const expected = {};
      for (const code of CODES) {
        const n = golden061[id][`validate_${orthography}`].filter(([, , c]) => c === code).length;
        if (n) expected[code] = n;
      }
      const result = counts(text, orthography);
      // deepEqual does not compare the order of the keys: the entries do.
      assert.deepEqual(Object.entries(result), Object.entries(expected), id);
    }
  }
});

// --- validateCounts ---------------------------------------------------------------------------

test("validateCounts", () => {
  TEXTS.forEach(([text, orthography, found], i) => {
    const result = counts(text, orthography);
    assert.deepEqual(Object.entries(result), Object.entries(COUNTS[i]));
    assert.deepEqual(
      Object.keys(result),
      CODES.filter((code) => code in COUNTS[i]),
    );
    assert.equal(
      Object.values(result).reduce((a, b) => a + b, 0),
      found.length,
    );
    const two = ["mixed-script", "look-alike"];
    assert.deepEqual(
      Object.entries(counts(text, orthography, { codes: two })),
      Object.entries(COUNTS[i]).filter(([code]) => two.includes(code)),
    );
  });
});

test("validateCounts: the keys follow CODES, not the text", () => {
  assert.deepEqual(Object.entries(validateCounts("Toshkent shahri Oʻzbekiston", LATIN_2026)), [
    ["latin-1995-word", 1],
    ["digraph", 2],
  ]);
});

test("validateCounts of empty text, and a plain object", () => {
  for (const orthography of SCRIPTS) {
    assert.deepEqual(validateCounts("", orthography), {});
    assert.deepEqual(validateCounts("", orthography, { codes: ["digraph"] }), {});
  }
  assert.deepEqual(validateCounts("Toshkent", LATIN_1995), {});
  assert.equal(Object.getPrototypeOf(validateCounts("Toshkent", LATIN_2026)), Object.prototype);
});

test("validateCounts takes the arguments of validate", () => {
  assert.deepEqual(validateCounts("Тошкент obyektgoʻshti", "uz-Cyrl"), { "latin-1995-word": 1 });
  const text = "Toshkent https://shahar.uz";
  assert.deepEqual(validateCounts(text, "uz-Latn-2026"), { digraph: 1 });
  assert.deepEqual(validateCounts(text, LATIN_2026, { protect: false }), { digraph: 2 });
  assert.deepEqual(validateCounts(text, LATIN_2026, { protect: false, codes: ["mixed-script"] }), {});
});

// --- errors ----------------------------------------------------------------------------------

// [codes, error, message]: Python's ValueError is RangeError.
const BAD = [
  ["digraph", TypeError, /not one str/u],
  ["", TypeError, /not one str/u],
  [5, TypeError, /not number/u],
  [{ digraph: 1 }, TypeError, /not object/u],
  [new Map([["digraph", 1]]), TypeError, /not object/u],
  [[1], TypeError, /a code must be a str, not number/u],
  [["digraph", null], TypeError, /a code must be a str, not null/u],
  [["foo"], RangeError, /unknown code: 'foo'/u],
  [["digraph", "Digraph"], RangeError, /unknown code: 'Digraph'/u],
  [["round-trip"], RangeError, /unknown code: 'round-trip'/u],
  [new Set(["separator"]), RangeError, /unknown code: 'separator'/u],
  // Every element is checked for its type before any for its value.
  [[1, "foo"], TypeError, /a code must be a str/u],
  [["foo", 1], TypeError, /a code must be a str/u],
];

test("bad codes", () => {
  for (const func of [validate, validateCounts]) {
    for (const [codes, error, message] of BAD) {
      // Before the text is read: empty text throws too.
      for (const text of ["Toshkent", ""]) {
        assert.throws(() => func(text, LATIN_2026, { codes }), (e) => e instanceof error && message.test(e.message));
      }
    }
  }
});

test("an unknown code lists the codes", () => {
  assert.throws(
    () => validate("Toshkent", LATIN_2026, { codes: ["foo"] }),
    (e) => e.message.endsWith(`expected one of ${CODES.join(", ")}`),
  );
});

test("the orthography is checked first", () => {
  for (const func of [validate, validateCounts]) {
    assert.throws(() => func("x", "auto", { codes: "digraph" }), RangeError);
    assert.throws(() => func("x"), TypeError);
  }
});

test("migrationReport is as before", () => {
  assert.deepEqual(migrationReport("Isʼhoq va asʼhob, ma'no").check, [
    [0, 6, "separator", "Ishoq"],
    [10, 16, "separator", "ashob"],
    [18, 23, "mark-form", "maʼno"],
  ]);
  assert.throws(() => migrationReport("x", { codes: ["digraph"] }), TypeError);
});

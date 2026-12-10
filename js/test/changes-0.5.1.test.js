// Changes in 0.5.1 (as tests/test_changes_0_5_1.py for the Python library,
// with the same tables): two fixes to new Protect({ terms }).
//
// A: a term does not start after a letter or digit and a mark (ʻ, ʼ and the
// other forms of APOSTROPHE_VARIANTS): boʻsh with the term sh -> бўш (was
// бўsh). A mark after no letter (an opening quote) does not stop a term.
// B: with caseInsensitive a term in any case is a term only as a whole word;
// a suffix follows it only where it is written as it is given: parda with
// the term PAR -> парда (0.5.0: parда), PARda -> PARда.

import assert from "node:assert/strict";
import { test } from "node:test";

import * as lib from "../src/index.js";
import { Protect, segments } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { APOSTROPHE_VARIANTS } from "../src/tables.js";

// Python writes Cyrillic with the table of stems by default; so does the port, given it.
const toCyrillic = (text, options) => lib.toCyrillic(text, { lexicon, ...options });

// --- A: a term does not start after a letter and a mark ----------------------------------

const TERM_AFTER_A_MARK = [
  ["boʻsh", ["sh"], "бўш"], // 0.4.1 and 0.5.0: бўsh
  ["qoʻshing", ["sh"], "қўшинг"], // 0.5.0: қўshинг
  ["boʻshlar", ["sh"], "бўшлар"], // 0.5.0: бўshлар
  ["Oʻzbekiston", ["zbekiston"], "Ўзбекистон"], // 0.4.1 and 0.5.0: Ўzbekiston
  ["taʼsh", ["sh"], "таъш"], // 0.4.1 and 0.5.0: таъsh
  // A mark after no letter does not stop a term: as in 0.5.0.
  ["‘AslMatn’ga", ["AslMatn"], "‘AslMatn’ga"],
  ["'AslMatn'", ["AslMatn"], "'AslMatn'"],
];

test("A: a term does not start after a letter and a mark", () => {
  for (const [text, terms, expected] of TERM_AFTER_A_MARK) {
    assert.equal(toCyrillic(text, { protect: new Protect({ terms }) }), expected, text);
  }
});

test("A: every mark", () => {
  const noTokens = new Protect({ tokens: false, terms: ["sh"] });
  for (const mark of APOSTROPHE_VARIANTS) {
    // After a letter and any form of the mark, not a term; after the mark alone, a term.
    assert.deepEqual(segments(`bo${mark}sh`, noTokens), [[`bo${mark}sh`, null]], mark);
    assert.deepEqual(segments(`${mark}sh`, noTokens), [[mark, null], ["sh", "term"]], mark);
    assert.deepEqual(segments(`x ${mark}AslMatn`, new Protect({ terms: ["AslMatn"] })), [
      [`x ${mark}`, null],
      ["AslMatn", "term"],
    ]);
  }
});

test("A: the place after a letter and a mark", () => {
  const noTokens = new Protect({ tokens: false, terms: ["sh"] });
  // A term still starts at the start of a word, after a space or a mark alone.
  assert.deepEqual(segments("sh boʻsh", noTokens), [["sh", "term"], [" boʻsh", null]]);
  assert.deepEqual(segments("boʻ sh", noTokens), [["boʻ ", null], ["sh", "term"]]);
  assert.deepEqual(segments("ʻʻsh", noTokens), [["ʻʻ", null], ["sh", "term"]]);
  // A digit counts as a letter, as everywhere in Protect; so does a letter outside the BMP.
  assert.deepEqual(segments("2ʻsh", noTokens), [["2ʻsh", null]]);
  assert.deepEqual(segments("\u{1D400}ʻsh", noTokens), [["\u{1D400}ʻsh", null]]);
  // A Cyrillic term too, and in any case.
  assert.deepEqual(segments("oʻЎзбек", new Protect({ terms: ["Ўзбек"] })), [["oʻЎзбек", null]]);
  assert.equal(toCyrillic("taʼsh", { protect: new Protect({ terms: ["SH"], caseInsensitive: true }) }), "таъш");
  // «...» and (...) are not marks.
  assert.equal(toCyrillic("«AslMatn»ga (AslMatn)", { protect: new Protect({ terms: ["AslMatn"] }) }), "«AslMatn»га (AslMatn)");
});

test("A: the end of a term is as before", () => {
  // A suffix after an apostrophe is still not one.
  assert.equal(toCyrillic("AslMatn'ning", { protect: new Protect({ terms: ["AslMatn"] }) }), "AslMatn'ning");
  assert.equal(toCyrillic("AslMatnning", { protect: new Protect({ terms: ["AslMatn"] }) }), "AslMatnнинг");
});

// --- B: caseInsensitive: a suffix only in the term's own case ----------------------------

const PAR_PORT_START = ["PAR", "PORT", "START"];

// [input, terms, output], all with caseInsensitive: the task's table.
const IN_ANY_CASE = [
  ["parda", PAR_PORT_START, "парда"], // 0.5.0: parда
  ["portda", PAR_PORT_START, "портда"], // 0.5.0: portда
  ["startdan", PAR_PORT_START, "стартдан"], // 0.5.0: startдан
  ["PARda", PAR_PORT_START, "PARда"],
  ["PORTga", PAR_PORT_START, "PORTга"],
  ["par", PAR_PORT_START, "par"], // a whole word, as 0.5.0
  ["Port", PAR_PORT_START, "Port"],
  ["nihss", ["NIHSS"], "nihss"],
  ["NIHSSga", ["NIHSS"], "NIHSSга"],
  ["Nihssga", ["NIHSS"], "Ниҳссга"], // 0.5.0: Nihssга
];

// The same inputs with caseInsensitive false, the default: as in 0.5.0.
const IN_ITS_OWN_CASE = [
  ["parda", PAR_PORT_START, "парда"],
  ["portda", PAR_PORT_START, "портда"],
  ["startdan", PAR_PORT_START, "стартдан"],
  ["PARda", PAR_PORT_START, "PARда"],
  ["PORTga", PAR_PORT_START, "PORTга"],
  ["par", PAR_PORT_START, "пар"],
  ["Port", PAR_PORT_START, "Порт"],
  ["nihss", ["NIHSS"], "ниҳсс"],
  ["NIHSSga", ["NIHSS"], "NIHSSга"],
  ["Nihssga", ["NIHSS"], "Ниҳссга"],
];

test("B: a term in any case takes a suffix only in its own case", () => {
  for (const [text, terms, expected] of IN_ANY_CASE) {
    assert.equal(toCyrillic(text, { protect: new Protect({ terms, caseInsensitive: true }) }), expected, text);
  }
});

test("B: caseInsensitive false is as before", () => {
  for (const [text, terms, expected] of IN_ITS_OWN_CASE) {
    assert.equal(toCyrillic(text, { protect: new Protect({ terms }) }), expected, text);
  }
});

test("B: segments in any case", () => {
  const anyCase = new Protect({ terms: PAR_PORT_START, caseInsensitive: true });
  assert.deepEqual(segments("parda", anyCase), [["parda", null]]);
  assert.deepEqual(segments("PARda", anyCase), [["PAR", "term"], ["da", null]]);
  assert.deepEqual(segments("par Port", anyCase), [["par", "term"], [" ", null], ["Port", "term"]]);
  const text = "PARda par Par parda PORTni portni";
  assert.equal(toCyrillic(text, { protect: anyCase }), "PARда par Par парда PORTни портни");
  // Of two terms that differ only in case, the one written as in the text takes the suffix.
  const both = new Protect({ terms: ["PAR", "Par"], caseInsensitive: true });
  assert.equal(toCyrillic("PARda Parda parda", { protect: both }), "PARда Parда парда");
  // A suffix of one letter, too.
  const nihss = new Protect({ terms: ["NIHSS"], caseInsensitive: true });
  assert.equal(toCyrillic("NIHSSi Nihssi", { protect: nihss }), "NIHSSи Ниҳсси");
});

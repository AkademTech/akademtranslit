// Changes in 0.8.0 (as tests/test_changes_0_8_0.py for the Python library,
// with the same tables).
//
// B. A quote that closes a word after o or g: in Latin text, one of the six
//    marks ' ‘ ’ ʻ ʼ ` after o, O, g or G at the end of a word closes a
//    quote, and is not the mark of oʻ or gʻ, when the end of the text, a space
//    or punctuation (not another mark) follows it and the word begins with a
//    quote mark after the start of the text, a space or an opening bracket:
//    'ma'no' -> 'маъно'. convert (every direction from Latin),
//    normalizeApostrophes, validate and migrationReport read it.
// C. Official foreign names: the four of evaluation/places-2026-12, found
//    whole, as the table writes them or in capitals, the last word with
//    Uzbek suffixes or none, before the stems and the rules, with the table
//    (the option lexicon): Botsvana -> Ботсвана.
// D. The option fold of convert, toLatin and toCyrillic (default false):
//    true runs foldHomoglyphs on the text outside the protected spans, after
//    NFC, before it is read: IgЕ (a Cyrillic Е) -> IgE in latin_1995.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  convert,
  migrationReport,
  normalize,
  normalizeApostrophes,
  scriptSpans,
  sortKey,
  toAscii,
  toCyrillic,
  toLatin,
  validate,
} from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { Lexicon, QUOTE_MARKS, closingQuote, words } from "../src/rules.js";
import { APOSTROPHE_VARIANTS } from "../src/tables.js";
import { isLowerText, isUpperText } from "../src/unicode.js";

const PLACES = new URL("../../evaluation/places-2026-12/", import.meta.url);

// --- B: the closing quote ------------------------------------------------------------------

// [text, source, target, 0.8.0, 0.7.0].
const CLOSING = [
  ["'ma'no'", LATIN_1995, CYRILLIC, "'маъно'", "'маънў"],
  ["‘ma’no’", LATIN_1995, CYRILLIC, "‘маъно’", "‘маънў"],
  ["'bog'", LATIN_1995, CYRILLIC, "'бог'", "'боғ"],
  ["'bog'", LATIN_1995, LATIN_2026, "'bog'", "'boğ"],
  ["'bog'", LATIN_1995, LATIN_1995, "'bog'", "'bogʻ"],
  ["'bog'", LATIN_2026, LATIN_1995, "'bog'", "'bogʻ"],
  ["'bog'", LATIN_2026, CYRILLIC, "'бог'", "'боғ"],
  ["'bog'", "auto", CYRILLIC, "'бог'", "'боғ"],
  ["U 'tog' dedi.", "auto", LATIN_2026, "U 'tog' dedi.", "U 'toğ dedi."],
  ["('bog')", LATIN_1995, CYRILLIC, "('бог')", "('боғ)"],
  ["['bog'] {'bog'}", LATIN_1995, CYRILLIC, "['бог'] {'бог'}", "['боғ] {'боғ}"],
  ["'BOG', 'Tog'!", LATIN_1995, CYRILLIC, "'БОГ', 'Тог'!", "'БОҒ, 'Тоғ!"],
  ["'o'", LATIN_1995, CYRILLIC, "'о'", "'ў"],
  ["ʼbogʻ", LATIN_1995, CYRILLIC, "ʼбогʻ", "ʼбоғ"],
  ["`bog`", LATIN_1995, CYRILLIC, "`бог`", "`боғ"],
  [
    "'Toshkentga bordik' dedi va 'bog'?",
    LATIN_1995,
    CYRILLIC,
    "'Тошкентга бордик' деди ва 'бог'?",
    "'Тошкентга бордик' деди ва 'боғ?",
  ],
];

// [text, source, target, output]: as 0.7.0 gives them.
const UNCHANGED = [
  ["'bog''", LATIN_1995, CYRILLIC, "'боғ'"],
  ["Bu 'yo'q' degani", LATIN_1995, CYRILLIC, "Бу 'йўқ' дегани"],
  ["(to'g'ri')", LATIN_1995, CYRILLIC, "(тўғри')"],
  ["bog'", LATIN_1995, CYRILLIC, "боғ"],
  ["tog'.", LATIN_1995, CYRILLIC, "тоғ."],
  ["'bog'5", LATIN_1995, CYRILLIC, "'боғ5"],
  ["'bog'x", LATIN_1995, CYRILLIC, "'боғх"],
  ["\"'bog'\"", LATIN_1995, CYRILLIC, "\"'боғ\""],
  ["x 'bog´", LATIN_1995, CYRILLIC, "х 'боғ"],
  ["x 'bogʹ", LATIN_1995, CYRILLIC, "х 'боғ"],
  ["ʻbogʻ", LATIN_1995, CYRILLIC, "ʻбогʻ"],
  ["'Тоғ'", "auto", LATIN_1995, "'Togʻ'"],
];

test("B: a quote that closes a word after o or g", () => {
  for (const [text, source, target, neu, old] of CLOSING) {
    assert.equal(convert(text, source, target), neu, text);
    assert.notEqual(neu, old);
  }
});

test("B: the mark of oʻ and gʻ where no quote closes", () => {
  for (const [text, source, target, expected] of UNCHANGED) assert.equal(convert(text, source, target), expected, text);
});

test("B: the six marks and what may follow", () => {
  assert.deepEqual([...QUOTE_MARKS].sort(), [..."'‘’ʻʼ`"].sort());
  for (const mark of QUOTE_MARKS) assert.ok(APOSTROPHE_VARIANTS.includes(mark));
  for (const mark of QUOTE_MARKS) {
    for (const after of ["", " ", ",", ".", "!", "?", ")", "»", ":", "\n", "\u{A0}"]) {
      // 0.9.0: in Cyrillic a closing ʻ or ʼ after ' is ' (changes-0.9.0.test.js).
      const closing = "ʻʼ".includes(mark) ? "'" : mark;
      assert.equal(convert(`'bog${mark}${after}`, LATIN_1995, CYRILLIC), `'бог${closing}${after}`);
      assert.equal(convert(`${mark}bog'${after}`, LATIN_1995, CYRILLIC), `${mark}бог'${after}`);
    }
    for (const after of [...APOSTROPHE_VARIANTS, "5", "+", "x"]) {
      assert.ok(!convert(`'bog${mark}${after}`, LATIN_1995, CYRILLIC).includes(`бог${mark}`), `${mark}${after}`);
    }
  }
});

test("B: the closing quote helper", () => {
  assert.ok(closingQuote("'ma'no'", 1, 7));
  assert.ok(!closingQuote("'ma'no'", 1, 7, 1));
  assert.ok(closingQuote("x 'bog' y", 3, 7));
  assert.ok(closingQuote("x('bog' y", 3, 7));
  assert.ok(!closingQuote("x'bog' y", 2, 6));
  assert.ok(!closingQuote("'bog'y", 1, 5));
  assert.ok(closingQuote("'bog'y", 1, 5, 0, 5));
  // Code points beside the marks: an astral space-like letter is not a space.
  assert.ok(!closingQuote("\u{1D400}'bog' y", 3, 7));
  assert.ok(closingQuote("'bog'\u{1F600}".slice(0, 5), 1, 5));
  // 0.9.0: the quote pairs with its closing mark on its line; of the marks after o or g
  // that pair with it, the last closes it (0.8.0: ["ma'no", "va", "bog'"]).
  assert.deepEqual(words("'ma'no' va bog'", true).map((m) => m[0]), ["ma'no'", "va", "bog"]);
  assert.deepEqual(words("'ma'no' va bog'").map((m) => m[0]), ["ma'no'", "va", "bog'"]);
});

test("B: normalizeApostrophes keeps a closing quote", () => {
  assert.equal(normalizeApostrophes("‘ma’no’"), "‘maʼno’");
  assert.equal(normalizeApostrophes("'ma'no'", "ascii"), "'ma'no'");
  assert.equal(normalizeApostrophes("'bog' va bog'"), "'bogʻ va bog'"); // 0.9.0 (0.8.0: "'bog' va bogʻ")
  assert.equal(normalizeApostrophes("'bog''"), "'bogʻ'");
  assert.equal(normalizeApostrophes("(to'g'ri')"), "(toʻgʻri')");
});

test("B: validate reads the word without its closing quote", () => {
  assert.deepEqual(validate("'ma'no'", LATIN_1995), [[1, 6, "mark-form", "maʼno"]]);
  assert.deepEqual(validate("'bog'", LATIN_1995), []);
  assert.deepEqual(validate("bog'", LATIN_1995), [[0, 4, "mark-form", "bogʻ"]]);
  assert.deepEqual(validate("'bog'", LATIN_2026), []);
  // In Cyrillic text the rule is not read: a Latin word with gʻ, as 0.7.0 finds it.
  assert.deepEqual(validate("Тоғ 'bog'", CYRILLIC), [[5, 9, "latin-1995-word", "боғ"]]);
});

test("B: from Cyrillic the rule is not read", () => {
  assert.equal(convert("'bog'", CYRILLIC, LATIN_1995), "'bogʻ");
  assert.equal(convert("'bog'", CYRILLIC, CYRILLIC), "'bogʻ");
  assert.equal(convert("'bog'", "auto", LATIN_1995), "'bog'");
});

test("B: migrationReport, toLatin, toCyrillic and toAscii", () => {
  const report = migrationReport("'bog' va bog'");
  assert.equal(report.result, "'boğ va bog'"); // 0.9.0: the last mark closes (0.8.0: "'bog' va boğ")
  assert.deepEqual([report.words, report.changed], [3, 1]);
  assert.equal(toCyrillic("'bog'"), "'бог'");
  assert.equal(toLatin("'bog'"), "'bog'");
  assert.equal(toAscii("'tog' bog'"), "tog bog");
});

test("B: the other functions keep the words of 0.7.0", () => {
  assert.deepEqual(scriptSpans("'bog'"), [["'", null], ["bog'", "latin_1995"]]);
  assert.equal(normalize("'bog'"), normalize("'bogʻ"));
  assert.deepEqual(sortKey("'bog'", LATIN_1995)[0], sortKey("'bogʻ", LATIN_1995)[0]);
});

// --- C: the official names ------------------------------------------------------------------

// [text, source, 0.8.0, 0.7.0], to Cyrillic with the table.
const NAMES = [
  ["Botsvana", LATIN_1995, "Ботсвана", "Боцвана"],
  ["Montserrat", LATIN_1995, "Монтсеррат", "Монцеррат"],
  ["Sent-Kits va Nevis", LATIN_1995, "Сент-Китс ва Невис", "Сент-Киц ва Невис"],
  ["San-Tome va Prinsipi", LATIN_1995, "Сан-Томе ва Принсипи", "Сан-Томе ва Принципи"],
  ["BOTSVANA", LATIN_1995, "БОТСВАНА", "БОЦВАНА"],
  ["SAN-TOME VA PRINSIPI", LATIN_1995, "САН-ТОМЕ ВА ПРИНСИПИ", "САН-ТОМЕ ВА ПРИНЦИПИ"],
  ["Botsvanada", LATIN_1995, "Ботсванада", "Боцванада"],
  ["San-Tome va Prinsipining", LATIN_1995, "Сан-Томе ва Принсипининг", "Сан-Томе ва Принципининг"],
  ["BOTSVANADA, BOTSVANAda", LATIN_1995, "БОТСВАНАДА, БОТСВАНАда", "БОЦВАНАДА, БОЦВАНАда"],
  ["Montserratdagi", "auto", "Монтсерратдаги", "Монцерратдаги"],
  ["Botsvanaçi va Montserratni", LATIN_2026, "Ботсваначи ва Монтсерратни", "Боцваначи ва Монцерратни"],
  ["Sent-Kits va Nevisga Botsvanadan", LATIN_1995, "Сент-Китс ва Невисга Ботсванадан", "Сент-Киц ва Невисга Боцванадан"],
];

// [text, source, output]: as 0.7.0 gives them, but Kits, a name since 0.15.0.
const NOT_NAMES = [
  ["prinsipi", LATIN_1995, "принципи"],
  ["Prinsipi", LATIN_1995, "Принципи"],
  ["botsvana", LATIN_1995, "боцвана"],
  ["San-Tome Va Prinsipi", LATIN_1995, "Сан-Томе Ва Принципи"],
  ["San-Tome  va Prinsipi", LATIN_1995, "Сан-Томе  ва Принципи"],
  ["Sent Kits va Nevis", LATIN_1995, "Сент Китс ва Невис"],
  ["Botsvanax", LATIN_1995, "Боцванах"],
  ["BotsvanaDA", LATIN_1995, "BotsvanaDA"],
  ["Botsvana Тошкент шаҳри", "auto", "Botsvana Тошкент шаҳри"],
];

// The names of proper-names.tsv at 0.8.0; 0.9.0 has 20 more.
const NAMES_0_8_0 = ["Botsvana", "Montserrat", "San-Tome va Prinsipi", "Sent-Kits va Nevis"];

/** The table of 0.7.0: the stems and prefixes of ./lexicon.js, no names. */
function withoutNames() {
  const entries = lexicon
    .items()
    .map(([stem, alone, before, only]) => `${stem}${only ? "+" : ""} ${alone}${before === alone ? "" : ` ${before}`}\n`)
    .join("");
  return new Lexicon(entries, lexicon.source, lexicon.prefixes);
}

test("C: the official names", () => {
  const old = withoutNames();
  for (const [text, source, neu, before] of NAMES) {
    assert.equal(convert(text, source, CYRILLIC, { lexicon }), neu, text);
    assert.equal(convert(text, source, CYRILLIC, { lexicon: old }), before, text);
  }
  for (const [text, source, expected] of NOT_NAMES) assert.equal(convert(text, source, CYRILLIC, { lexicon }), expected, text);
});

test("C: the names are for Cyrillic with the table only", () => {
  assert.equal(toCyrillic("Botsvana", { lexicon }), "Ботсвана");
  assert.equal(toCyrillic("Botsvana"), "Боцвана"); // the port's default: no table
  assert.equal(convert("Ботсвана", CYRILLIC, LATIN_1995), "Botsvana");
  assert.equal(convert("Botsvana", LATIN_1995, LATIN_2026, { lexicon }), "Botsvana");
});

test("C: the table of names", () => {
  const rows = readFileSync(new URL("proper-names.tsv", PLACES), "utf8")
    .split("\n")
    .slice(2)
    .filter(Boolean)
    .map((line) => line.split("\t").slice(0, 2));
  // 0.9.0: 24 names, the four of 0.8.0 among them (changes-0.9.0.test.js); 0.14.0: 25;
  // 0.15.0: KNOWN_NAMES after them (changes-0.15.0.test.js).
  assert.equal(rows.length, 25);
  assert.deepEqual(lexicon.names.slice(0, 25), rows);
  for (const name of NAMES_0_8_0) assert.ok(rows.some(([latin]) => latin === name), name);
  const table = new Lexicon("", "test", [], [["Botsvana", "Ботсвана"]]);
  assert.deepEqual(table.names.map((pair) => [...pair]), [["Botsvana", "Ботсвана"]]);
  assert.equal(table.size, 0);
  assert.equal(convert("Botsvanada", LATIN_1995, CYRILLIC, { lexicon: table }), "Ботсванада");
  assert.deepEqual(new Lexicon("").names, []);
  assert.throws(() => new Lexicon("", "", [], "Botsvana"), TypeError);
  assert.throws(() => new Lexicon("", "", [], [["Botsvana"]]), TypeError);
  assert.throws(() => new Lexicon("", "", [], [["Botsvana", 1]]), TypeError);
  assert.throws(() => new Lexicon("", "", [], [["Sent-Kits va Nevis", "Сент Китс ва Невис"]]), RangeError);
  assert.throws(() => new Lexicon("", "", [], [["Sent-Kits  va", "Сент-Китс  ва"]]), RangeError);
  assert.throws(() => new Lexicon("", "", [], [["Botsvana2", "Ботсвана2"]]), RangeError);
});

test("C: the classifier check, 221 -> 225 same", () => {
  // The 20 rows of the names that 0.9.0 adds, none of them the same at 0.8.0,
  // are left to changes-0.9.0.test.js (245 same); Sent-Kits alone (0.14.0) is not in the classifier.
  const earlier = new Set(NAMES_0_8_0.map((name) => name.toUpperCase()));
  const later = new Set(lexicon.names.slice(0, 25).map(([latin]) => latin.toUpperCase()).filter((name) => !earlier.has(name)));
  assert.equal(later.size, 21);
  let header = null;
  let same = 0;
  for (const line of readFileSync(new URL("classifier-check.tsv", PLACES), "utf8").split("\n")) {
    if (!line || line.startsWith("#")) continue;
    const fields = line.split("\t");
    if (header === null) {
      header = fields;
      continue;
    }
    const row = Object.fromEntries(header.map((name, i) => [name, fields[i]]));
    if (later.has(row.latin.toUpperCase())) continue;
    const got = convert(row.latin, LATIN_1995, CYRILLIC, { lexicon });
    if (row.class === "ts-or-s") assert.equal(got, row.cyrillic_official.toUpperCase(), row.latin);
    else assert.equal(got, row.cyrillic_0_7_0, row.latin);
    if (got.toUpperCase() === row.cyrillic_official.toUpperCase()) same++;
  }
  assert.equal(same, 225);
});

// --- D: fold -------------------------------------------------------------------------------

const CYR_E = "\u{415}";
const CYR_O = "\u{43E}";

// [text, source, target, fold true, fold false].
const FOLD = [
  [`Ig${CYR_E}`, "auto", LATIN_1995, "IgE", "IgYe"],
  [`Ig${CYR_E}`, "auto", LATIN_2026, "IgE", "IgYe"],
  [`Ig${CYR_E}`, "auto", CYRILLIC, "ИгЭ", `Ig${CYR_E}`],
  ["Тошк\u{65}нт", "auto", LATIN_1995, "Toshkent", "Toshkent"], // a Latin e
  ["Тошк\u{65}нт", CYRILLIC, LATIN_2026, "Toşkent", "Toşkent"],
  ["Toshk\u{435}nt", LATIN_1995, CYRILLIC, "Тошкент", "Тошкент"],
  [`T${CYR_O}shkent`, "auto", CYRILLIC, "Тошкент", `T${CYR_O}shkent`],
  ["Тошкент IgE", "auto", LATIN_1995, "Toshkent IgE", "Toshkent IgE"],
  ["Ta\u{219}kent", LATIN_2026, LATIN_1995, "Tashkent", "Tashkent"],
];

test("D: fold", () => {
  for (const [text, source, target, folded, plain] of FOLD) {
    assert.equal(convert(text, source, target, { lexicon, fold: true }), folded, text);
    assert.equal(convert(text, source, target, { lexicon }), plain, text);
    assert.equal(convert(text, source, target, { lexicon, fold: false }), plain, text);
  }
});

test("D: fold leaves the protected spans", () => {
  const url = `https://t${CYR_O}shkent.uz/Ig${CYR_E}`;
  const text = `Ig${CYR_E} ${url} {Ig${CYR_E}}`;
  assert.equal(convert(text, "auto", LATIN_1995, { fold: true }), `IgE ${url} {Ig${CYR_E}}`);
  assert.ok(convert(text, "auto", LATIN_1995, { fold: true, protect: false }).startsWith("IgE https://toshkent.uz/IgE"));
});

test("D: fold in toLatin and toCyrillic, and what it takes", () => {
  assert.equal(toLatin(`Ig${CYR_E}`, LATIN_1995, { fold: true }), "IgE");
  assert.equal(toLatin(`Ig${CYR_E}`, LATIN_1995), "IgYe");
  assert.equal(toCyrillic(`T${CYR_O}shkent`, { fold: true, lexicon }), "Тошкент");
  assert.equal(toCyrillic(`T${CYR_O}shkent`, { fold: true }), "Тошкент");
  for (const bad of [null, 1, "yes"]) {
    assert.throws(() => convert("a", "auto", LATIN_2026, { fold: bad }), TypeError);
    assert.throws(() => toLatin("a", LATIN_2026, { fold: bad }), TypeError);
    assert.throws(() => toCyrillic("a", { fold: bad }), TypeError);
  }
});

test("C: str.islower() and str.isupper() of Python", () => {
  for (const [text, lower, upper] of [
    ["da", true, false],
    ["DA", false, true],
    ["Da", false, false],
    ["ʼda", true, false],
    ["ʼ", false, false],
    ["ǅa", false, false], // a titlecase letter
    ["ß", true, false],
    ["\u{1D41A}", true, false], // MATHEMATICAL BOLD SMALL A
  ]) {
    assert.equal(isLowerText(text), lower, text);
    assert.equal(isUpperText(text), upper, text);
  }
});

// Changes in 0.9.0 (as tests/test_changes_0_9_0.py for the Python library,
// with the same tables).
//
// A. Official foreign names: the 24 of evaluation/places-2026-12, 20 more
//    than 0.8.0 (Polsha -> Польша, Pitkern -> Питкэрн, Fransiya -> Франция),
//    found as 0.8.0 finds them; a word read as latin_2026 is compared with
//    the name as latin_2026 writes it (Polşa). men and Men alone, malta and
//    polsha are as before. classifier-check.tsv: 245 same (225 at 0.8.0).
// B. The closing quote in Cyrillic: to Cyrillic, a closing ʻ or ʼ (the rule
//    of 0.8.0) is written by the mark that opens the word: ' and ` as
//    themselves, ‘ and ’ as ’; after ʻ or ʼ it stays. 'bogʻ dedi -> 'бог' деди.
// C. The option dates of convert, toLatin and toCyrillic (default true):
//    false does not run dates(), so the separator of a date stays as the
//    source has it: 2017 йил 25 декабрдаги -> 2017 yil 25 dekabrdagi.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  convert,
  normalizeApostrophes,
  toCyrillic,
  toLatin,
  validate,
} from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { CYRILLIC_CLOSING_MARKS, Lexicon, cyrillicClosingMark } from "../src/rules.js";

const PLACES = new URL("../../evaluation/places-2026-12/", import.meta.url);

// --- A: the official names ------------------------------------------------------------------

// The names of proper-names.tsv at 0.8.0, and the 20 that 0.9.0 adds.
const NAMES_0_8_0 = ["Botsvana", "Montserrat", "San-Tome va Prinsipi", "Sent-Kits va Nevis"];
const NAMES_0_9_0 = [
  "Angilya", "Belarus", "Belgiya", "Fransiya", "Maldiv", "Malta", "Mayotta", "Men oroli", "Myanma",
  "Pitkern", "Polsha", "Reyunon", "Salvador", "Sen-Pyer va Mikelon", "Shpitsbergen va Yan-Mayen",
  "Shveysariya", "Syerra-Leone", "Tayvan", "Vyetnam", "Xerd va Makdonald",
];

// [text, source, 0.9.0, 0.8.0], to Cyrillic with the table.
const NAMES = [
  ["Polsha", LATIN_1995, "Польша", "Полша"],
  ["Vyetnam", LATIN_1995, "Вьетнам", "Ветнам"],
  ["Fransiya", LATIN_1995, "Франция", "Франсия"],
  ["Shveysariya", LATIN_1995, "Швейцария", "Швейсария"],
  ["Pitkern", LATIN_1995, "Питкэрн", "Питкерн"],
  ["Polshada", LATIN_1995, "Польшада", "Полшада"],
  ["Vyetnamga", LATIN_1995, "Вьетнамга", "Ветнамга"],
  ["Fransiyaning", LATIN_1995, "Франциянинг", "Франсиянинг"],
  ["Sen-Pyer va Mikelonda", LATIN_1995, "Сен-Пьер ва Микелонда", "Сен-Пер ва Микелонда"],
  ["SHVEYSARIYA", LATIN_1995, "ШВЕЙЦАРИЯ", "ШВЕЙСАРИЯ"],
  ["SHVEYSARIYA", "auto", "ШВЕЙЦАРИЯ", "ШВЕЙСАРИЯ"],
  ["Shpitsbergen va Yan-Mayen", LATIN_1995, "Шпицберген ва Ян-Майен", "Шпицберген ва Ян-Маен"],
  ["Xerd va Makdonaldga", LATIN_1995, "Херд ва Макдональдга", "Херд ва Макдоналдга"],
  ["Men oroli", LATIN_1995, "Мэн ороли", "Мен ороли"],
  ["MEN OROLI", LATIN_1995, "МЭН ОРОЛИ", "МЕН ОРОЛИ"],
  ["Men orolida", LATIN_1995, "Мэн оролида", "Мен оролида"],
  ["Malta va Polsha", "auto", "Мальта ва Польша", "Малта ва Полша"],
  ["Syerra-Leone, Tayvan, Myanma", LATIN_1995, "Сьерра-Леоне, Тайвань, Мьянма", "Серра-Леоне, Тайван, Мянма"],
  // latin_2026 writes sh as ş: the name is found as latin_2026 writes it.
  ["Polşa", LATIN_2026, "Польша", "Полша"],
  ["Polşada", LATIN_2026, "Польшада", "Полшада"],
  ["ŞVEYSARIYA", LATIN_2026, "ШВЕЙЦАРИЯ", "ШВЕЙСАРИЯ"],
  ["Şpitsbergen va Yan-Mayen", LATIN_2026, "Шпицберген ва Ян-Майен", "Шпицберген ва Ян-Маен"],
  ["Polşa va Şveysariya", "auto", "Польша ва Швейцария", "Полша ва Швейсария"],
  ["Vyetnamdan", LATIN_2026, "Вьетнамдан", "Ветнамдан"],
];

// [text, source, output]: as 0.8.0 gives them.
const NOT_NAMES = [
  ["men", LATIN_1995, "мен"],
  ["Men", LATIN_1995, "Мен"],
  ["Men oroldan qaytdim", LATIN_1995, "Мен оролдан қайтдим"],
  ["Men keldim.", LATIN_1995, "Мен келдим."],
  ["men oroli", LATIN_1995, "мен ороли"],
  ["Men  oroli", LATIN_1995, "Мен  ороли"],
  ["malta", LATIN_1995, "малта"],
  ["polsha", LATIN_1995, "полша"],
  ["Polsha", LATIN_2026, "Полсҳа"],
  ["Polsha bilan şartnoma", "auto", "Полсҳа билан шартнома"],
  ["Polshax", LATIN_1995, "Полшах"],
  ["Polsha Тошкент шаҳри", "auto", "Polsha Тошкент шаҳри"],
];

/** The stems and prefixes of ./lexicon.js, with ``names``. */
function withNames(names) {
  const entries = lexicon
    .items()
    .map(([stem, alone, before, only]) => `${stem}${only ? "+" : ""} ${alone}${before === alone ? "" : ` ${before}`}\n`)
    .join("");
  return new Lexicon(entries, lexicon.source, lexicon.prefixes, names);
}

test("A: the official names", () => {
  const old = withNames(lexicon.names.filter(([latin]) => NAMES_0_8_0.includes(latin)).map((pair) => [...pair]));
  for (const [text, source, neu, before] of NAMES) {
    assert.equal(convert(text, source, CYRILLIC, { lexicon }), neu, text);
    assert.equal(convert(text, source, CYRILLIC, { lexicon: old }), before, text);
  }
  for (const [text, source, expected] of NOT_NAMES) {
    assert.equal(convert(text, source, CYRILLIC, { lexicon }), expected, text);
    assert.equal(convert(text, source, CYRILLIC, { lexicon: old }), expected, text);
  }
});

test("A: no table, no names", () => {
  assert.equal(toCyrillic("Polsha", { lexicon }), "Польша");
  assert.equal(toCyrillic("Polsha"), "Полша"); // the port's default: no table
  assert.equal(convert("Men oroli", LATIN_1995, CYRILLIC), "Мен ороли");
  assert.equal(convert("Польша", CYRILLIC, LATIN_1995), "Polsha");
  assert.equal(convert("Polsha", LATIN_1995, LATIN_2026, { lexicon }), "Polşa");
});

test("A: the table of 24 names", () => {
  const stems = withNames([]);
  const rows = readFileSync(new URL("proper-names.tsv", PLACES), "utf8")
    .split("\n")
    .slice(2)
    .filter(Boolean)
    .map((line) => line.split("\t").slice(0, 2));
  assert.deepEqual(lexicon.names.map((pair) => [...pair]), rows);
  assert.equal(rows.length, 24);
  assert.deepEqual(rows.map(([latin]) => latin).sort(), [...NAMES_0_8_0, ...NAMES_0_9_0].sort());
  for (const [latin, cyrillic] of rows) {
    const spelled2026 = convert(latin, LATIN_1995, LATIN_2026);
    for (const [text, source] of [
      [latin, LATIN_1995],
      [spelled2026, LATIN_2026],
      [latin, "auto"],
    ]) {
      assert.equal(convert(text, source, CYRILLIC, { lexicon }), cyrillic, text);
      assert.equal(convert(text.toUpperCase(), source, CYRILLIC, { lexicon }), cyrillic.toUpperCase(), text);
      assert.equal(convert(`${text}da`, source, CYRILLIC, { lexicon }), `${cyrillic}да`, text);
    }
    assert.notEqual(convert(latin, LATIN_1995, CYRILLIC, { lexicon: stems }), cyrillic, latin);
  }
});

test("A: nameForms in latin_2026", () => {
  const has = (forms, form) => forms.some((f) => JSON.stringify(f) === JSON.stringify(form));
  assert.deepEqual(lexicon.nameForms("P"), lexicon.nameForms("P", LATIN_1995));
  assert.ok(has(lexicon.nameForms("P"), [["Polsha"], [], ["Польша"], false]));
  assert.ok(has(lexicon.nameForms("P", LATIN_2026), [["Polşa"], [], ["Польша"], false]));
  assert.ok(!has(lexicon.nameForms("P", LATIN_2026), [["Polsha"], [], ["Польша"], false]));
  assert.ok(has(lexicon.nameForms("Ş", LATIN_2026), [["ŞVEYSARIYA"], [], ["ШВЕЙЦАРИЯ"], true]));
  assert.deepEqual(lexicon.nameForms("Ş"), []);
  assert.deepEqual(lexicon.nameForms("B", LATIN_2026), lexicon.nameForms("B"));
  assert.throws(() => lexicon.nameForms("P", CYRILLIC), RangeError);
});

test("A: the classifier check, 225 -> 245 same", () => {
  const names = new Set(lexicon.names.map(([latin]) => latin.toUpperCase()));
  let header = null;
  let same = 0;
  let taken = 0;
  for (const line of readFileSync(new URL("classifier-check.tsv", PLACES), "utf8").split("\n")) {
    if (!line || line.startsWith("#")) continue;
    const fields = line.split("\t");
    if (header === null) {
      header = fields;
      continue;
    }
    const row = Object.fromEntries(header.map((name, i) => [name, fields[i]]));
    const got = convert(row.latin, LATIN_1995, CYRILLIC, { lexicon });
    if (names.has(row.latin.toUpperCase())) {
      taken++;
      assert.equal(got, row.cyrillic_official.toUpperCase(), row.latin);
    } else {
      assert.equal(got, row.cyrillic_0_7_0, row.latin);
    }
    if (got.toUpperCase() === row.cyrillic_official.toUpperCase()) same++;
  }
  assert.deepEqual([taken, same], [24, 245]);
});

// --- B: the closing quote in Cyrillic ----------------------------------------------------------

// [text, source, 0.9.0, 0.8.0], to Cyrillic.
const CLOSING = [
  ["'bogʻ dedi", LATIN_1995, "'бог' деди", "'богʻ деди"],
  ["'bogʻ dedi", LATIN_2026, "'бог' деди", "'богʻ деди"],
  ["'bogʻ dedi", "auto", "'бог' деди", "'богʻ деди"],
  ["‘maʼnoʻ", LATIN_1995, "‘маъно’", "‘маъноʻ"],
  ["`togʻ", LATIN_1995, "`тог`", "`тогʻ"],
  ["’togʻ", LATIN_1995, "’тог’", "’тогʻ"],
  ["'bogʼ", LATIN_1995, "'бог'", "'богʼ"],
  ["'bogʻ, 'togʻ", LATIN_1995, "'бог', 'тог'", "'богʻ, 'тогʻ"],
  ["('bogʻ)", LATIN_1995, "('бог')", "('богʻ)"],
  ["U ‘BOGʻ!", "auto", "У ‘БОГ’!", "У ‘БОГʻ!"],
];

// [text, source, output]: to Cyrillic, as 0.8.0 gives them.
const CLOSING_UNCHANGED = [
  ["ʻbogʻ", LATIN_1995, "ʻбогʻ"],
  ["ʼbogʻ", LATIN_1995, "ʼбогʻ"],
  ["bogʻ", LATIN_1995, "боғ"],
  ["'bogʻ5", LATIN_1995, "'боғ5"],
  ["'bog'", LATIN_1995, "'бог'"],
  ["‘ma’no’", LATIN_1995, "‘маъно’"],
  ["`bog`", LATIN_1995, "`бог`"],
  ["'bog’", LATIN_1995, "'бог’"],
  ["'Тоғ'", "auto", "'Тоғ'"],
  ["'Тоғʻ", "auto", "'Тоғʼ"],
];

test("B: a closing mark in Cyrillic follows the opening one", () => {
  for (const [text, source, neu, old] of CLOSING) {
    assert.equal(convert(text, source, CYRILLIC, { lexicon }), neu, text);
    assert.equal(convert(text, source, CYRILLIC), neu, text);
    assert.notEqual(neu, old);
  }
  for (const [text, source, expected] of CLOSING_UNCHANGED) {
    assert.equal(convert(text, source, CYRILLIC, { lexicon }), expected, text);
  }
});

test("B: the closing marks", () => {
  assert.deepEqual([...CYRILLIC_CLOSING_MARKS], [["'", "'"], ["`", "`"], ["‘", "’"], ["’", "’"]]);
  for (const opening of "'`‘’ʻʼ") {
    for (const closing of "'`‘’ʻʼ") {
      const expected = "ʻʼ".includes(closing) && CYRILLIC_CLOSING_MARKS.has(opening) ? CYRILLIC_CLOSING_MARKS.get(opening) : closing;
      assert.equal(cyrillicClosingMark(opening, closing), expected, opening + closing);
    }
  }
});

test("B: toCyrillic too, and the Latin targets as before", () => {
  assert.equal(toCyrillic("'bogʻ dedi", { lexicon }), "'бог' деди");
  assert.equal(toCyrillic("‘maʼnoʻ"), "‘маъно’");
  for (const target of [LATIN_1995, LATIN_2026]) {
    assert.equal(convert("'bogʻ dedi", LATIN_1995, target), "'bogʻ dedi");
    assert.equal(toLatin("‘maʼnoʻ", target), "‘maʼnoʻ");
  }
  assert.equal(normalizeApostrophes("'bogʻ dedi"), "'bogʻ dedi");
  assert.equal(normalizeApostrophes("‘maʼnoʻ", "ascii"), "‘ma'noʻ");
  assert.deepEqual(validate("'bogʻ dedi", LATIN_1995), []);
  assert.equal(convert("'бог' деди", CYRILLIC, LATIN_1995), "'bog' dedi");
});

// --- C: dates ---------------------------------------------------------------------------------

// [text, source, target, dates true, dates false].
const DATES = [
  ["2017 йил 25 декабрдаги", CYRILLIC, LATIN_1995, "2017-yil 25-dekabrdagi", "2017 yil 25 dekabrdagi"],
  ["2017 йил 25 декабрдаги", "auto", LATIN_2026, "2017-yil 25-dekabrdagi", "2017 yil 25 dekabrdagi"],
  ["1991-yil 1-sentabr", LATIN_1995, CYRILLIC, "1991 йил 1 сентябрь", "1991-йил 1-сентябрь"],
  ["1991-yil 1-sentabr", "auto", CYRILLIC, "1991 йил 1 сентябрь", "1991-йил 1-сентябрь"],
  ["1991-yilning 1-sentabri", LATIN_2026, CYRILLIC, "1991 йилнинг 1 сентябри", "1991-йилнинг 1-сентябри"],
  [
    "1956\u{A0}йил 22\u{A0}сентябрь",
    CYRILLIC,
    LATIN_1995,
    "1956\u{2011}yil 22\u{2011}sentabr",
    "1956\u{A0}yil 22\u{A0}sentabr",
  ],
  ["2000 йил давомида", CYRILLIC, LATIN_1995, "2000-yil davomida", "2000 yil davomida"],
];

// [text, source, target]: the same either way.
const NO_DATES = [
  ["Ilmiy jurnal, 12-son", "auto", LATIN_2026],
  ["2026 yil", LATIN_1995, LATIN_2026],
  ["Тошкент шаҳри", CYRILLIC, LATIN_1995],
  ["Oʻzbekiston Respublikasi", LATIN_1995, CYRILLIC],
  ["Davomida 2000 kishi", LATIN_1995, CYRILLIC],
];

test("C: dates", () => {
  for (const [text, source, target, withDates, without] of DATES) {
    assert.equal(convert(text, source, target, { lexicon }), withDates, text);
    assert.equal(convert(text, source, target, { lexicon, dates: true }), withDates, text);
    assert.equal(convert(text, source, target, { lexicon, dates: false }), without, text);
  }
  for (const [text, source, target] of NO_DATES) {
    assert.equal(convert(text, source, target, { lexicon, dates: false }), convert(text, source, target, { lexicon }), text);
  }
});

test("C: dates in toLatin and toCyrillic", () => {
  assert.equal(toLatin("2017 йил 25 декабрдаги", LATIN_1995), "2017-yil 25-dekabrdagi");
  assert.equal(toLatin("2017 йил 25 декабрдаги", LATIN_1995, { dates: false }), "2017 yil 25 dekabrdagi");
  assert.equal(toLatin("2017 йил 25 декабрдаги", undefined, { dates: false }), "2017 yil 25 dekabrdagi");
  assert.equal(toCyrillic("1991-yil 1-sentabr", { lexicon, dates: false }), "1991-йил 1-сентябрь");
  assert.equal(toCyrillic("1991-yil 1-sentabr", { dates: false }), "1991-йил 1-сентябрь");
});

test("C: dates takes true or false", () => {
  for (const value of [null, 0, 1, "false", [], "yes"]) {
    assert.throws(() => convert("1991-yil", "auto", CYRILLIC, { dates: value }), TypeError);
    assert.throws(() => toLatin("1991 йил", LATIN_2026, { dates: value }), TypeError);
    assert.throws(() => toCyrillic("1991-yil", { dates: value }), TypeError);
    assert.throws(() => convert("", "auto", LATIN_2026, { dates: value }), TypeError);
  }
});

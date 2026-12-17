// Changes in 0.9.0 (as tests/test_changes_0_9_0.py for the Python library,
// with the same tables).
//
// A. Official foreign names: the 24 of evaluation/places-2026-12, 20 more
//    than 0.8.0 (Polsha -> Польша, Pitkern -> Питкэрн, Fransiya -> Франция),
//    found as 0.8.0 finds them; a word read as latin_2026 is compared with
//    the name as latin_2026 writes it (Polşa). men and Men alone, malta and
//    polsha are as before. classifier-check.tsv: 245 same (225 at 0.8.0).

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, convert, toCyrillic } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { Lexicon } from "../src/rules.js";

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

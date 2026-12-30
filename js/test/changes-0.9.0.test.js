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
// D. Python's russian_spans, skip_russian and convert_detailed (0.8.0) in
//    the port: russianSpans, the option skipRussian of convert, toLatin and
//    convertDetailed, convertDetailed, Word and REASONS, with the tables of
//    tests/test_changes_0_8_0.py (E and F); start and end count code points.
//    The golden fields russian_spans and convert_detailed_* (golden.test.js),
//    convertDetailed in full on every golden input (options fixture) and the
//    trap inputs (traps fixture), and the 100 sentences of
//    evaluation/russian-2026-12 (russian fixture) are Python's.
// F. A quote pairs with its closing mark on its line (rules.js, closers;
//    QUOTE_PAIRS): 'Sogʻ boʻl' dedi -> 'Соғ бўл' деди, 'Yaxshi boʻling'
//    dedi -> 'Яхши бўлинг' деди. B as it was: a closing ʻ or ʼ of several
//    words pairs only with the same mark, and stays. Golden: c1283.
// G. Read from latin_1995 (not "auto"), a word with a letter the 1995
//    alphabet has not (NOT_LATIN_1995_LETTERS: ö ğ ş ç, ō ǒ ș, in both
//    cases) is foreign and comes out as it is, as Călărași with ă did:
//    Iași, Toşkent, Köln va Toshkent -> Köln ва Тошкент. auto, latin_2026,
//    validate and wordClass as before.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  REASONS,
  SCRIPTS,
  Word,
  convert,
  convertDetailed,
  migrationReport,
  normalizeApostrophes,
  russianSpans,
  toCyrillic,
  toLatin,
  validate,
} from "../src/index.js";
import { AMBIGUOUS_REASONS } from "../src/detailed.js";
import { lexicon } from "../src/lexicon.js";
import {
  CYRILLIC_CLOSING_MARKS,
  LATIN_2026_WORD,
  Lexicon,
  NOT_LATIN_1995_LETTERS,
  QUOTE_MARKS,
  QUOTE_PAIRS,
  UZBEK_LATIN_LETTERS,
  closingQuote,
  cyrillicClosingMark,
  foreignInLatin1995,
  foreignWord,
  wordClass,
  words as wordsOf,
} from "../src/rules.js";
import { LATIN_1995_ALPHABET, LATIN_2026_ALPHABET } from "../src/tables.js";
import { MIN_FUNCTION_WORDS, MIN_WORDS, RUSSIAN_FUNCTION_WORDS } from "../src/russian.js";
import { linear, readFixture, readGolden, sha256 } from "./support.js";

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
  ["shveysariya", LATIN_1995, "швейсария"],
  ["Polsha", LATIN_2026, "Полсҳа"],
  ["Polsha bilan şartnoma", "auto", "Полсҳа билан шартнома"],
  ["Maltax", LATIN_1995, "Малтах"],
  ["Polsha Тошкент шаҳри", "auto", "Polsha Тошкент шаҳри"],
];

// Four of them are stems of the table too since 0.14.0, so in lowercase as well.
const LOANWORDS_0_14_0 = ["belarus", "belgiya", "polsha", "vyetnam"];

/** The stems and prefixes of ./lexicon.js, but ``without``, with ``names``. */
function withNames(names, without = []) {
  const entries = lexicon
    .items()
    .filter(([stem]) => !without.includes(stem))
    .map(([stem, alone, before, only]) => `${stem}${only ? "+" : ""} ${alone}${before === alone ? "" : ` ${before}`}\n`)
    .join("");
  return new Lexicon(entries, lexicon.source, lexicon.prefixes, names);
}

test("A: the official names", () => {
  const names = lexicon.names.filter(([latin]) => NAMES_0_8_0.includes(latin)).map((pair) => [...pair]);
  const old = withNames(names, LOANWORDS_0_14_0);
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
  assert.equal(rows.length, 25); // 0.14.0: Sent-Kits
  assert.deepEqual(lexicon.names.slice(0, 25), rows); // 0.15.0: KNOWN_NAMES after them
  assert.deepEqual(rows.map(([latin]) => latin).sort(), [...NAMES_0_8_0, ...NAMES_0_9_0, "Sent-Kits"].sort());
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
    const byStems = convert(latin, LATIN_1995, CYRILLIC, { lexicon: stems }) === cyrillic;
    assert.equal(byStems, LOANWORDS_0_14_0.includes(latin.toLowerCase()), latin);
  }
  assert.equal(
    convert("polsha, Polshax, belarusning", LATIN_1995, CYRILLIC, { lexicon }),
    "польша, Польшах, беларуснинг",
  );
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
  const names = new Set(lexicon.names.slice(0, 25).map(([latin]) => latin.toUpperCase()));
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
    assert.throws(() => convertDetailed("1991-yil", "auto", CYRILLIC, { dates: value }), TypeError);
  }
});

// --- D: russianSpans, skipRussian, convertDetailed -------------------------------------------

/** Python's text[a:b]: code points. */
const cpSlice = (text, a, b) => Array.from(text).slice(a, b).join("");

const found = (text) => russianSpans(text).map(([a, b]) => cpSlice(text, a, b));

// [text, the passages found] (tests/test_changes_0_8_0.py, RUSSIAN).
const RUSSIAN = [
  ["", []],
  ["Мы ещё не закончили работу.", ["Мы ещё не закончили работу."]],
  ["  Мы ещё не закончили работу.  ", ["Мы ещё не закончили работу."]],
  ["Ҳисобот тайёр. Мы ещё не закончили работу.", ["Мы ещё не закончили работу."]],
  ["Мы ещё не закончили работу. Ҳисобот тайёр.", ["Мы ещё не закончили работу."]],
  ["Мы ещё не закончили работу\nҲисобот тайёр", ["Мы ещё не закончили работу"]],
  ["Это решение было принято единогласно!!! Йўқ.", ["Это решение было принято единогласно!!!"]],
  ["Вы получили наше письмо?", ["Вы получили наше письмо?"]],
  ["Она не знала, что сказать…", ["Она не знала, что сказать…"]],
  ["Мы здесь", []],
  ["Вода в реке была холодной.", ["Вода в реке была холодной."]],
  ["Погода сегодня тёплая и солнечная.", []],
  ["И он и он.", ["И он и он."]],
  ["Он сказал он.", []],
  ["Мы ещё здесь, shahar.uz или 3.5 раз.", ["Мы ещё здесь, shahar.uz или 3.5 раз."]],
  ["Мы ещё здесь, см. сайт.", ["Мы ещё здесь, см."]],
  ["Мы шўх бўлдик ва ещё.", []],
  ["ЭТО РЕШЕНИЕ НЕ ПРИНЯТО.", ["ЭТО РЕШЕНИЕ НЕ ПРИНЯТО."]],
  ["У менга «Как дела у вас, что нового?» деб ёзди.", ["Как дела у вас, что нового?"]],
  ['Газетада "Новый мост откроют в сентябре" деб ёзилган.', ["Новый мост откроют в сентябре"]],
  ["У „Не забудь взять документы“ деди.", ["Не забудь взять документы"]],
  ["У «Как дела? Что нового?» деди.", ["Как дела? Что нового?"]],
  ["У «Как дела у вас, что нового деди.", ["У «Как дела у вас, что нового деди."]],
  ["Он сказал «Ўзбекистон» и мы ушли.", ["Он сказал «", "» и мы ушли."]],
  ["Он сказал «правда» и мы ушли.", ["Он сказал «правда» и мы ушли."]],
  ["Ҳайдовчи «Мы приедем через полчаса» деб хабар берди.", ["Мы приедем через полчаса"]],
  ["Toshkent shahri. Мы ещё здесь.", ["Мы ещё здесь."]],
  ["Тошкент шаҳри", []],
  // Code points (0.9.0): an emoji before the sentence, an astral letter in it
  // (a letter, not a Cyrillic word: the passage begins with it).
  ["\u{1F600} Тошкент. \u{1D400} Мы ещё не закончили работу.", ["\u{1D400} Мы ещё не закончили работу."]],
];

test("D: russianSpans", () => {
  for (const [text, expected] of RUSSIAN) {
    assert.deepEqual(found(text), expected, text);
    const spans = russianSpans(text);
    assert.ok(spans.every(([a, b], i) => a < b && (i === 0 || spans[i - 1][1] <= a)), text);
  }
  assert.deepEqual(russianSpans("\u{1F600} Тошкент. \u{1D400} Мы ещё не закончили работу."), [[11, 40]]); // Python's
  assert.throws(() => russianSpans(5), TypeError);
});

test("D: the words it counts, and the tables, are Python's", () => {
  const tables = readFixture(/^tables-.*\.json$/u);
  assert.deepEqual([MIN_WORDS, MIN_FUNCTION_WORDS], [3, 2]);
  assert.deepEqual([...RUSSIAN_FUNCTION_WORDS], tables.russian.RUSSIAN_FUNCTION_WORDS);
  assert.deepEqual([MIN_WORDS, MIN_FUNCTION_WORDS], [tables.russian.MIN_WORDS, tables.russian.MIN_FUNCTION_WORDS]);
  assert.deepEqual(tables.russian._SENTENCE_ENDS, [".", "!", "?", "\u{2026}"].sort());
  assert.deepEqual(tables.russian._QUOTE_PAIRS, { "\u{AB}": "\u{BB}", "\u{201E}": "\u{201C}", '"': '"' });
  assert.deepEqual([...REASONS], tables.detailed.REASONS);
  assert.deepEqual([...AMBIGUOUS_REASONS].sort(), tables.detailed.AMBIGUOUS_REASONS);
  assert.deepEqual(Object.fromEntries(CYRILLIC_CLOSING_MARKS), tables.rules.CYRILLIC_CLOSING_MARKS);
  assert.deepEqual([...QUOTE_MARKS].sort(), tables.rules.QUOTE_MARKS);
});

test("D: the 100 sentences of evaluation/russian-2026-12, as Python reads them", () => {
  const fixture = readFixture(/^russian-.*\.json$/u);
  const data = readFileSync(new URL("../../evaluation/russian-2026-12/sentences.tsv", import.meta.url));
  assert.equal(sha256(data), fixture.inputs_sha256);
  let header = null;
  let rows = 0;
  for (const line of data.toString("utf8").split("\n")) {
    if (!line || line.startsWith("#")) continue;
    const fields = line.split("\t");
    if (header === null) {
      header = fields;
      continue;
    }
    const row = Object.fromEntries(header.map((name, i) => [name, fields[i]]));
    const want = fixture.results[row.id];
    assert.deepEqual(russianSpans(row.text), want.russian_spans, row.id);
    assert.equal(toLatin(row.text, LATIN_1995, { skipRussian: true }), want.to_latin_skip_russian_latin_1995, row.id);
    rows++;
  }
  assert.equal(rows, 100);
});

const SKIP = "Йиғилиш бўлди. Мы ещё не закончили работу. Ҳисобот тайёр.";

test("D: skipRussian", () => {
  assert.equal(convert(SKIP), "Yiğiliş böldi. Mi yeşyo ne zakonçili rabotu. Hisobot tayyor.");
  assert.equal(convert(SKIP, "auto", LATIN_2026, { skipRussian: true }), "Yiğiliş böldi. Мы ещё не закончили работу. Hisobot tayyor.");
  assert.equal(
    convert(SKIP, CYRILLIC, LATIN_1995, { skipRussian: true }),
    "Yigʻilish boʻldi. Мы ещё не закончили работу. Hisobot tayyor.",
  );
  assert.equal(toLatin(SKIP, LATIN_2026, { skipRussian: true }), convert(SKIP, "auto", LATIN_2026, { skipRussian: true }));
  assert.equal(toLatin(SKIP, LATIN_1995, { skipRussian: true }), convert(SKIP, CYRILLIC, LATIN_1995, { skipRussian: true }));
  // Byte for byte: е and U+0308, not ё; a URL in the passage.
  const text = "Ҳисобот. Мы ещ\u{435}\u{308} не закончили работу.";
  assert.ok(convert(text, "auto", LATIN_2026, { skipRussian: true }).endsWith("Мы ещ\u{435}\u{308} не закончили работу."));
  const url = "Мы ещё не открыли https://shahar.uz сайт.";
  assert.equal(convert(url, "auto", LATIN_2026, { skipRussian: true }), url);
  // From Latin it changes nothing.
  for (const source of [LATIN_1995, LATIN_2026]) {
    for (const target of SCRIPTS) {
      assert.equal(convert(SKIP, source, target, { skipRussian: true }), convert(SKIP, source, target));
    }
  }
  // The passages do not count for auto.
  const mixed = "Мы ещё не закончили работу. Telegram Kanal";
  assert.equal(convert(mixed, "auto", CYRILLIC), mixed);
  assert.equal(convert(mixed, "auto", CYRILLIC, { skipRussian: true }), "Мы ещё не закончили работу. Телеграм Канал");
  for (const bad of [null, 1, "yes"]) {
    assert.throws(() => convert("a", "auto", LATIN_2026, { skipRussian: bad }), TypeError);
    assert.throws(() => toLatin("a", LATIN_2026, { skipRussian: bad }), TypeError);
  }
  // toCyrillic has no skipRussian, as Python's to_cyrillic has no skip_russian.
  assert.throws(() => toCyrillic("a", { skipRussian: true }), TypeError);
});

test("D: REASONS", () => {
  assert.deepEqual(
    [...REASONS],
    [
      "lexicon",
      "proper-name",
      "protected",
      "russian-skipped",
      "english-skipped", // 0.11.0
      "homoglyph-folded",
      "closing-quote",
      "ts-split",
      "siya-tsiya",
      "ye-after-consonant",
      "foreign-letter-c-w",
      "code-or-abbreviation", // 0.18.0
      "name-with-ts", // 0.18.0
      "soft-sign-lost",
    ],
  );
  assert.ok(Object.isFrozen(REASONS));
});

/** The first record with a reason; the only one but for a Russian passage. */
function firstWord(text, source, target, options) {
  const words = convertDetailed(text, source, target, options).filter((w) => w.reasons.length);
  assert.ok(words.length === 1 || words.every((w) => w.reasons.join() === "russian-skipped"), text);
  return words[0];
}

// [text, source, target, options, source, result, confidence, reasons, alternatives]
// (tests/test_changes_0_8_0.py, EXAMPLES; Python's lexicon=True is { lexicon } here).
const EXAMPLES = [
  ["obyekt", LATIN_1995, CYRILLIC, { lexicon }, "obyekt", "объект", "certain", ["lexicon"], []],
  ["Botsvanada", LATIN_1995, CYRILLIC, { lexicon }, "Botsvanada", "Ботсванада", "certain", ["proper-name"], []],
  ["https://shahar.uz", "auto", CYRILLIC, { lexicon }, "https://shahar.uz", "https://shahar.uz", "certain", ["protected"], []],
  ["Тошкент. Мы ещё не закончили.", "auto", LATIN_2026, { skipRussian: true }, "Мы", "Мы", "certain", ["russian-skipped"], []],
  ["Toshk\u{435}nt", "auto", LATIN_2026, { fold: true }, "Toshk\u{435}nt", "Toşkent", "certain", ["homoglyph-folded"], []],
  ["'bog'", LATIN_1995, CYRILLIC, { lexicon }, "bog'", "бог'", "ambiguous", ["closing-quote"], ["боғ"]],
  ["'Tog'", LATIN_1995, LATIN_2026, {}, "Tog'", "Tog'", "ambiguous", ["closing-quote"], ["Toğ"]],
  ["Botsvana", LATIN_1995, CYRILLIC, {}, "Botsvana", "Боцвана", "ambiguous", ["ts-split"], ["Ботсвана"]],
  ["funksiya", LATIN_1995, CYRILLIC, {}, "funksiya", "функсия", "ambiguous", ["siya-tsiya"], ["функция"]],
  ["OBYEKT", LATIN_1995, CYRILLIC, {}, "OBYEKT", "ОБЕКТ", "ambiguous", ["ye-after-consonant"], ["ОБЪЕКТ", "ОБЬЕКТ"]],
  ["Facebook", LATIN_1995, CYRILLIC, { lexicon }, "Facebook", "Facebook", "ambiguous", ["foreign-letter-c-w"], []],
  ["show", LATIN_1995, LATIN_2026, {}, "show", "show", "ambiguous", ["foreign-letter-c-w"], []],
  ["альбом", CYRILLIC, LATIN_1995, {}, "альбом", "albom", "certain", ["soft-sign-lost"], []],
  ["Сентябрь", CYRILLIC, LATIN_2026, {}, "Сентябрь", "Sentabr", "certain", ["soft-sign-lost"], []],
  // 0.9.0: B, the closing mark in Cyrillic.
  ["'bogʻ dedi", LATIN_1995, CYRILLIC, { lexicon }, "bogʻ", "бог'", "ambiguous", ["closing-quote"], ["боғ"]],
];

test("D: an example of each reason", () => {
  for (const [text, source, target, options, word, result, confidence, reasons, alternatives] of EXAMPLES) {
    const got = firstWord(text, source, target, options);
    assert.deepEqual(
      [got.source, got.result, got.confidence, [...got.reasons], [...got.alternatives]],
      [word, result, confidence, reasons, alternatives],
      text,
    );
    assert.equal(cpSlice(text, got.start, got.end), got.source);
  }
});

test("D: what has no reason, and several reasons with the other forms of each", () => {
  for (const [text, source, target] of [
    ["бульон", CYRILLIC, LATIN_1995],
    ["Toshkent shahri", LATIN_1995, CYRILLIC],
    ["poyezd", LATIN_1995, CYRILLIC],
    ["Chilonzor", LATIN_1995, CYRILLIC],
    ["versiya", LATIN_1995, LATIN_2026],
    ["1991-yil", LATIN_1995, CYRILLIC],
  ]) {
    assert.deepEqual(convertDetailed(text, source, target, { lexicon }).filter((w) => w.reasons.length), [], text);
  }
  let word = firstWord("syezdi va", LATIN_1995, CYRILLIC);
  assert.deepEqual([word.result, [...word.reasons], [...word.alternatives]], ["сезди", ["ye-after-consonant"], ["съезди", "сьезди"]]);
  word = firstWord("'Botsvana'", LATIN_1995, CYRILLIC);
  assert.deepEqual([word.source, [...word.reasons], [...word.alternatives]], ["Botsvana", ["ts-split"], ["Ботсвана"]]);
  word = firstWord("'Tsiklog'", LATIN_1995, CYRILLIC);
  assert.deepEqual(
    [word.source, word.result, word.confidence, [...word.reasons], [...word.alternatives]],
    ["Tsiklog'", "Циклог'", "ambiguous", ["closing-quote", "ts-split"], ["Циклоғ", "Тсиклог'"]],
  );
  const reasoned = convertDetailed("Funksiya OBYEKTI", LATIN_1995, CYRILLIC)
    .filter((w) => w.reasons.length)
    .map((w) => [w.result, [...w.reasons], [...w.alternatives]]);
  assert.deepEqual(reasoned, [
    ["Функсия", ["siya-tsiya"], ["Функция"]],
    ["ОБЕКТИ", ["ye-after-consonant"], ["ОБЪЕКТИ", "ОБЬЕКТИ"]],
  ]);
  word = firstWord("Funksiyaçi", LATIN_2026, CYRILLIC);
  assert.deepEqual([word.result, [...word.alternatives]], ["Функсиячи", ["Функциячи"]]);
  const withTable = convertDetailed("Funksiya OBYEKTI Sentabr", LATIN_1995, CYRILLIC, { lexicon })
    .filter((w) => w.reasons.length)
    .map((w) => [w.start, w.end, w.source, w.result, w.confidence, [...w.reasons], [...w.alternatives]]);
  assert.deepEqual(withTable, [
    [0, 8, "Funksiya", "Функция", "certain", ["lexicon"], []],
    [9, 16, "OBYEKTI", "ОБЪЕКТИ", "certain", ["lexicon"], []],
  ]);
});

test("D: decomposed text is cut where it can be; empty text; the Word", () => {
  const text = "O\u{308}zbek va x\u{301}y";
  const words = convertDetailed(text, "auto", CYRILLIC, { lexicon });
  assert.equal(words.map((w) => w.source).join(""), text);
  assert.equal(words.map((w) => w.result).join(""), convert(text, "auto", CYRILLIC, { lexicon }));
  assert.deepEqual([words[0].source, words[0].result], ["O\u{308}zbek", "Ўзбек"]);
  assert.deepEqual(convertDetailed(""), []);
  const word = convertDetailed("ma'no", LATIN_1995, CYRILLIC)[0];
  assert.ok(word instanceof Word);
  assert.deepEqual(
    { ...word, reasons: [...word.reasons], alternatives: [...word.alternatives] },
    { start: 0, end: 5, source: "ma'no", result: "маъно", confidence: "certain", reasons: [], alternatives: [] },
  );
  assert.deepEqual(Object.keys(word), ["start", "end", "source", "result", "confidence", "reasons", "alternatives"]);
  assert.ok(Object.isFrozen(word) && Object.isFrozen(word.reasons) && Object.isFrozen(word.alternatives));
  assert.throws(() => {
    "use strict";
    word.result = "x";
  }, TypeError);
  assert.deepEqual(
    JSON.parse(JSON.stringify(new Word(1, 2, "a", "а", "certain", [], []))),
    { start: 1, end: 2, source: "a", result: "а", confidence: "certain", reasons: [], alternatives: [] },
  );
});

test("D: convertDetailed takes the arguments of convert", () => {
  assert.throws(() => convertDetailed("a", "klingon"), RangeError);
  assert.throws(() => convertDetailed("a", "auto", LATIN_2026, { fold: 1 }), TypeError);
  assert.throws(() => convertDetailed("a", "auto", LATIN_2026, { skipRussian: null }), TypeError);
  assert.throws(() => convertDetailed("a", "auto", LATIN_2026, { lexicon: "yes" }), TypeError);
  assert.throws(() => convertDetailed("a", "auto", LATIN_2026, { colour: 1 }), TypeError);
  assert.throws(() => convertDetailed(5), TypeError);
});

// The invariant (0.9.0, as Python's since 0.8.0): the results join to
// convert(), the sources to the text, in code points, one after another; on
// the golden inputs and the trap inputs, in every direction, with the
// options.
const OPTIONS = [
  {},
  { protect: false },
  { lexicon: null },
  { fold: true },
  { skipRussian: true },
  { dates: false },
  { protect: false, lexicon: null, fold: true, skipRussian: true, dates: false },
];

function invariant(text, source, target, options) {
  const words = convertDetailed(text, source, target, options);
  const where = JSON.stringify([text, source, target, options]);
  assert.equal(words.map((w) => w.result).join(""), convert(text, source, target, options), where);
  const chars = Array.from(text);
  let at = 0;
  for (const w of words) {
    assert.ok(w.start === at && w.start < w.end && chars.slice(w.start, w.end).join("") === w.source, where);
    assert.ok(!w.alternatives.includes(w.result), where);
    assert.equal(w.confidence, w.reasons.some((r) => AMBIGUOUS_REASONS.includes(r)) ? "ambiguous" : "certain", where);
    assert.deepEqual([...w.reasons], REASONS.filter((r) => w.reasons.includes(r)), where);
    at = w.end;
  }
  assert.equal(at, chars.length, where);
}

test("D: the records join to convert, on every golden input and trap input", (t) => {
  const cases = JSON.parse(readGolden("inputs.json").toString("utf8")).cases;
  const traps = readFixture(/^traps-.*\.json$/u).cases;
  let calls = 0;
  for (const { text } of cases) {
    for (const source of ["auto", ...SCRIPTS]) {
      for (const target of SCRIPTS) {
        invariant(text, source, target, { lexicon });
        calls++;
      }
    }
    for (const target of SCRIPTS) {
      for (const options of OPTIONS.slice(1)) {
        invariant(text, "auto", target, { lexicon, ...options });
        calls++;
      }
    }
  }
  for (const { text } of traps) {
    for (const source of ["auto", ...SCRIPTS]) {
      for (const target of SCRIPTS) {
        for (const options of OPTIONS) {
          invariant(text, source, target, { lexicon, ...options });
          calls++;
        }
      }
    }
  }
  t.diagnostic(`invariant: ${calls} calls`);
});

// --- F: a quote pairs with its closing mark on its line ---------------------------------------

// [text, Cyrillic, latin_2026], from latin_1995 (as tests/test_changes_0_9_0.py, PAIRED).
const PAIRED = [
  ["'Sogʻ boʻling' dedi", "'Соғ бўлинг' деди", "'Soğ böling' dedi"],
  ["'Sogʻ boʻl' dedi", "'Соғ бўл' деди", "'Soğ böl' dedi"],
  ["‘Sogʻ boʻling’ dedi", "‘Соғ бўлинг’ деди", "‘Soğ böling’ dedi"],
  ["'Yaxshi boʻling' dedi", "'Яхши бўлинг' деди", "'Yaxşi böling' dedi"],
  ["'Bor, keling' - dedi", "'Бор, келинг' - деди", "'Bor, keling' - dedi"],
  ["'Toʻgʻ boʻl' dedi", "'Тўғ бўл' деди", "'Töğ böl' dedi"],
  ["«'Sogʻ boʻling' dedi»", "«'Соғ бўлинг' деди»", "«'Soğ böling' dedi»"],
  ["'Sogʻ boʻling', dedi u, 'yaxshi boʻling'.", "'Соғ бўлинг', деди у, 'яхши бўлинг'.",
    "'Soğ böling', dedi u, 'yaxşi böling'."],
  ["'Sogʻ boʻling' dedi.\n'Bogʻ' dedi", "'Соғ бўлинг' деди.\n'Боғ' деди", "'Soğ böling' dedi.\n'Boğ' dedi"],
];

// [text, Cyrillic], from latin_1995: as before the pairing (PAIRED_UNCHANGED).
const PAIRED_UNCHANGED = [
  ["'Keling' dedi", "'Келинг' деди"],
  ["'bogʻ dedi", "'бог' деди"],
  ["‘maʼnoʻ", "‘маъно’"],
  ["U 'bogʻ' dedi, keyin 'tog' dedi.", "У 'боғ' деди, кейин 'тог' деди."],
  ["'Sogʻ' dedi, keyin bog'.", "'Соғ' деди, кейин боғ."],
  ["'bogʻ dedi, jamʼ bor", "'бог' деди, жамъ бор"],
  ["(\"Sog' bo'ling\")", "(\"Соғ бўлинг\")"],
  // A closing ʻ of several words pairs only with the same opening ʻ: here none does
  // (README, Known limitations).
  ["'Sogʻ boʻlingʻ dedi", "'Сог' бўлинғ деди"],
];

// [text, Cyrillic], from latin_1995: B as it was (PAIRED_CLOSING_MARKS).
const PAIRED_CLOSING_MARKS = [
  ["ʻYaxshi boʻlingʻ dedi", "ʻЯхши бўлингʻ деди"],
  ["ʼYaxshi boʻlingʼ dedi", "ʼЯхши бўлингʼ деди"],
  ["'Yaxshi boʻlingʻ dedi", "'Яхши бўлинғ деди"],
  ["'bogʻ dedi", "'бог' деди"],
  ["‘Sogʻ boʻling’ va ‘bogʻ dedi", "‘Соғ бўлинг’ ва ‘бог’ деди"],
];

test("F: a quote pairs with its closing mark", () => {
  for (const [text, cyrillic, latin2026] of PAIRED) {
    assert.equal(convert(text, LATIN_1995, CYRILLIC, { lexicon }), cyrillic, text);
    assert.equal(convert(text, LATIN_1995, LATIN_2026), latin2026, text);
    assert.equal(convert(text, LATIN_1995, CYRILLIC), cyrillic, text);
    assert.equal(toCyrillic(text, { lexicon }), cyrillic, text);
    assert.equal(toLatin(text), latin2026, text);
    assert.equal(convert(text, LATIN_1995, LATIN_1995), text, text);
  }
});

test("F: what the pairing leaves as it was", () => {
  for (const [text, cyrillic] of [...PAIRED_UNCHANGED, ...PAIRED_CLOSING_MARKS]) {
    assert.equal(convert(text, LATIN_1995, CYRILLIC, { lexicon }), cyrillic, text);
  }
});

test("F: the pairs", () => {
  assert.deepEqual(new Set(QUOTE_PAIRS.keys()), QUOTE_MARKS);
  assert.deepEqual(Object.fromEntries(QUOTE_PAIRS), { "'": "'’", "‘": "’'", "’": "’", "`": "`'", "ʻ": "ʻ", "ʼ": "ʼ" });
  assert.deepEqual(Object.fromEntries(QUOTE_PAIRS), readFixture(/^tables-.*\.json$/u).rules.QUOTE_PAIRS);
});

test("F: the closing quote helper pairs on a line", () => {
  assert.ok(!closingQuote("'Sogʻ boʻl' dedi", 1, 5));
  assert.ok(closingQuote("'Yaxshi boʻling' dedi", 8, 16));
  assert.ok(closingQuote("«'Sogʻ boʻling' dedi»", 7, 15));
  assert.ok(!closingQuote("x'Sogʻ boʻling' dedi", 7, 15));
  assert.ok(closingQuote("'Sogʻ\nboʻling' dedi", 1, 5));
  assert.ok(!closingQuote("'Sogʻ\nboʻling' dedi", 6, 14));
  assert.ok(closingQuote("x 'Yaxshi boʻling' dedi", 10, 18, 2));
  assert.ok(!closingQuote("x 'Yaxshi boʻling' dedi", 10, 18, 3));
  assert.deepEqual(wordsOf("'Sog' bo'l\n'bog' dedi", true).map((m) => m[0]), ["Sog", "bo'l", "bog", "dedi"]);
  // UTF-16: an astral letter in the first word, and before the opening mark.
  assert.ok(!closingQuote("'Sa\u{1D400}gʻ boʻl' dedi", 1, 7));
  assert.ok(!closingQuote("\u{1D400}'Yaxshi boʻling' dedi", 10, 18));
});

test("F: the functions that read the words pair the quote", () => {
  assert.deepEqual(validate("'Yaxshi bo'ling' dedi", LATIN_1995), [[8, 15, "mark-form", "boʻling"]]);
  assert.deepEqual(validate("'Sog' bo'l' dedi", LATIN_1995), [[1, 5, "mark-form", "Sogʻ"], [6, 10, "mark-form", "boʻl"]]);
  assert.equal(normalizeApostrophes("'Yaxshi bo'ling' dedi"), "'Yaxshi boʻling' dedi");
  assert.equal(normalizeApostrophes("'Sog' bo'l' dedi"), "'Sogʻ boʻl' dedi");
  assert.equal(migrationReport("'Yaxshi boʻling' dedi").result, "'Yaxşi böling' dedi");
  const records = convertDetailed("'Yaxshi boʻling' dedi", LATIN_1995, CYRILLIC, { lexicon });
  assert.deepEqual(
    records.filter((w) => w.reasons.length).map((w) => [w.source, w.result, w.reasons, w.alternatives]),
    [["boʻling'", "бўлинг'", ["closing-quote"], ["бўлинғ"]]],
  );
  assert.ok(!convertDetailed("'Sogʻ boʻl' dedi", LATIN_1995, CYRILLIC, { lexicon }).some((w) => w.reasons.length));
  // The same ʻ around a word is a quote as 0.6.1 reads it, and its record as 0.8.0 has it.
  const word = convertDetailed("ʻbogʻ, dedi", LATIN_1995, CYRILLIC, { lexicon })[1];
  assert.deepEqual([word.source, word.result, word.reasons, word.alternatives], ["bogʻ", "богʻ", ["closing-quote"], ["боғ"]]);
  for (const [text] of [...PAIRED, ...PAIRED_UNCHANGED, ...PAIRED_CLOSING_MARKS]) {
    for (const source of [LATIN_1995, "auto"]) {
      for (const target of [CYRILLIC, LATIN_2026]) {
        const all = convertDetailed(text, source, target, { lexicon });
        assert.equal(all.map((w) => w.result).join(""), convert(text, source, target, { lexicon }), text);
        assert.ok(all.every((w) => !w.alternatives.includes(w.result)), text);
      }
    }
  }
});

test("F: the pairing from latin_2026 and auto", () => {
  assert.equal(convert("'Yaxşi boʻling' dedi", LATIN_2026, CYRILLIC, { lexicon }), "'Яхши бўлинг' деди");
  assert.equal(toCyrillic("'Sogʻ boʻl' dedi", { lexicon }), "'Соғ бўл' деди");
  assert.equal(convert("'Sogʻ boʻl' dedi", CYRILLIC, LATIN_1995), "'Sogʻ boʻl' dedi");
});

test("F: the pairing takes linear time", async () => {
  const pair = (text) => assert.ok(closingQuote(text, text.length - 4, text.length));
  await linear((n) => "'bo'g'a ".repeat(n) + "'bog'", pair, 40_000);
  await linear((n) => "'bo" + "gʻ ".repeat(n) + "bog'", pair, 100_000);
  await linear((n) => "'Sogʻ boʻl' dedi\n".repeat(n) + "'bog'", pair, 20_000);
});

// --- G: from latin_1995, a word with a letter the 1995 alphabet has not is foreign --------------

// [text, Cyrillic, latin_2026], from latin_1995 (as tests/test_changes_0_9_0.py, FOREIGN_TO_1995).
const FOREIGN_TO_1995 = [
  ["Iași", "Iași", "Iași"],
  ["Botoșani okrugi", "Botoșani округи", "Botoșani okrugi"],
  ["Şiret", "Şiret", "Şiret"],
  ["Toşkent", "Toşkent", "Toşkent"],
  ["Tōkyō", "Tōkyō", "Tōkyō"],
  ["Köln va Toshkent", "Köln ва Тошкент", "Köln va Toşkent"],
  ["Köln-Toshkent, Buxoro", "Köln-Тошкент, Бухоро", "Köln-Toşkent, Buxoro"],
  ["Toşkentda va oʻzbek", "Toşkentda ва ўзбек", "Toşkentda va özbek"],
  ["Călărași va Iași", "Călărași ва Iași", "Călărași va Iași"],
];

test("G: a word with a letter 1995 has not is foreign", () => {
  for (const [text, cyrillic, latin2026] of FOREIGN_TO_1995) {
    assert.equal(convert(text, LATIN_1995, CYRILLIC, { lexicon }), cyrillic, text);
    assert.equal(convert(text, LATIN_1995, CYRILLIC), cyrillic, text);
    assert.equal(convert(text, LATIN_1995, LATIN_2026), latin2026, text);
    assert.equal(convert(text, "uz-Latn-1995", CYRILLIC, { lexicon }), cyrillic, text);
    const records = convertDetailed(text, LATIN_1995, CYRILLIC, { lexicon });
    assert.equal(records.map((w) => w.result).join(""), cyrillic, text);
    for (const w of records) {
      if (foreignInLatin1995(w.source)) assert.deepEqual([w.result, w.alternatives], [w.source, []], text);
    }
  }
});

test("G: the letters 1995 has not", () => {
  const letters = [..."öğşçÖĞŞÇ", "\u{14D}", "\u{1D2}", "\u{219}", "\u{14C}", "\u{1D1}", "\u{218}"];
  assert.deepEqual(new Set(NOT_LATIN_1995_LETTERS), new Set(letters));
  assert.deepEqual([...NOT_LATIN_1995_LETTERS].sort(), readFixture(/^tables-.*\.json$/u).rules.NOT_LATIN_1995_LETTERS);
  for (const letter of letters) assert.ok(UZBEK_LATIN_LETTERS.has(letter));
  assert.deepEqual(
    [...NOT_LATIN_1995_LETTERS].filter((letter) => LATIN_2026_ALPHABET.includes(letter)).sort(),
    LATIN_2026_ALPHABET.filter((letter) => !LATIN_1995_ALPHABET.includes(letter)).sort(),
  );
  assert.ok(foreignInLatin1995("Toşkent") && foreignInLatin1995("IAȘI"));
  assert.ok(!foreignInLatin1995("Toshkent"));
  assert.ok(!foreignWord("Iași") && foreignWord("Călărași"));
});

test("G: auto and latin_2026 read such a word as before", () => {
  assert.equal(toCyrillic("Iași", { lexicon }), "Иаши");
  assert.equal(toCyrillic("Toşkent", { lexicon }), "Тошкент");
  assert.equal(toLatin("Toşkent", LATIN_1995), "Toshkent");
  assert.equal(convert("Iași", LATIN_2026, CYRILLIC, { lexicon }), "Иаши");
  assert.equal(convert("Köln va Toshkent", LATIN_2026, CYRILLIC, { lexicon }), "Кўлн ва Тосҳкент");
  // A known limitation of auto (README).
  assert.equal(toCyrillic("Brașov va Toshkent", { lexicon }), "Брашов ва Тосҳкент");
});

test("G: validate and the classes as before", () => {
  assert.deepEqual(validate("Toşkent", LATIN_1995), [[0, 7, "latin-2026-word", "Toshkent"]]);
  assert.deepEqual(validate("Köln", LATIN_1995), [[0, 4, "latin-2026-word", "Koʻln"]]);
  assert.deepEqual(validate("Toşkent", LATIN_2026), []);
  assert.equal(wordClass("Iași"), LATIN_2026_WORD);
  const report = migrationReport("Iași va Toshkent");
  assert.equal(report.result, "Iași va Toşkent");
  assert.deepEqual(report.check, [[0, 4, "letter-form", "Iashi"]]);
});

test("G: a decomposed letter 1995 has not", () => {
  assert.equal(convert("O\u{308}zbekiston", LATIN_1995, CYRILLIC, { lexicon }), "Özbekiston");
  assert.equal(convert("Ias\u{326}i", LATIN_1995, LATIN_2026), "Iași");
});

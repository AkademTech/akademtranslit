// Changes in 0.11.0. The same tables as tests/test_changes_0_11_0.py, whose
// head describes the changes.
//
// B. englishSpans, and the option skipEnglish of convert, convertDetailed,
//    toLatin and toCyrillic; REASONS has english-skipped. The fields
//    english_spans, convert_skip_english_to_* and convert_detailed_options_*
//    of every golden input (options fixture) and of the trap inputs (traps
//    fixture; migration and traps tests), and the rows of
//    evaluation/english-2026-12 (english fixture), are Python's.
//
// convertDetailed gives the records of a long piece (0.11.0): it failed when
// there were more than a call may have arguments.

import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  Protect,
  REASONS,
  SCRIPTS,
  convert,
  convertDetailed,
  englishSpans,
  russianSpans,
  toCyrillic,
  toLatin,
} from "../src/index.js";
import * as english from "../src/english.js";
import { lexicon } from "../src/lexicon.js";
import { readFixture } from "./support.js";

const cpSlice = (text, a, b) => Array.from(text).slice(a, b).join("");
const found = (text) => englishSpans(text).map(([a, b]) => cpSlice(text, a, b));

// [text, the passages found] (tests/test_changes_0_11_0.py, ENGLISH).
const ENGLISH = [
  ["", []],
  ["   \n  ", []],
  ["The role of the family in society.", ["The role of the family in society."]],
  ["  The role of the family in society.  ", ["The role of the family in society."]],
  ["Annotatsiya. The role of the family in society.", ["The role of the family in society."]],
  ["The role of the family in society. Maktab ochildi.", ["The role of the family in society."]],
  ["The role of the family\nMaktab ochildi", ["The role of the family"]],
  ["Where is the nearest pharmacy?!", ["Where is the nearest pharmacy?!"]],
  ["The city", []],
  ["The old house", []],
  ["From the house", ["From the house"]],
  ["University of Cambridge", ["University of Cambridge"]],
  ["Digital Games", []],
  ["Union of Teachers", ["Union of Teachers"]], // 0.12.0, and the next: words of names
  ["Limited Liability Company", ["Limited Liability Company"]],
  ["THE HISTORY OF THE CITY", ["THE HISTORY OF THE CITY"]],
  ["THE HISTORY OF QASHQADARYO", []],
  ["WHO, IT, US vakili", []],
  ["The role of the family va of the school", ["school"]], // 0.18.0: a word of the list
  ["The role of the family of the bolalari", []],
  ["The role of the family of the oʻquv", []],
  ["The role of the family of the o'quv", []],
  ["The role of the family of the öquv", []],
  ["The role of the family of the maʼno", []],
  ["Samples were taken by Gʻofurov in the Qashqadaryo region.", ["Samples were taken by Gʻofurov in the Qashqadaryo region."]],
  ["He's been there and doesn't know the way.", ["He's been there and doesn't know the way."]],
  ["He’s been there since ten o’clock with the others.", ["He’s been there since ten o’clock with the others."]],
  ["Maqola «The role of water in the city» deb nomlangan.", ["The role of water in the city"]],
  ["Мақола «The role of water in the city» деб номланган.", ["The role of water in the city"]],
  ["Мақола The role of water in the city деб номланган.", ["The role of water in the city"]],
  ["Talabalar “How to write an essay” mavzusida suhbatlashdi.", ["How to write an essay"]],
  ["U „The way to the city“ kitobini oʻqidi.", ["The way to the city"]],
  ['Eshikda "This door is closed" degan yozuv bor.', ["This door is closed"]],
  ["Xalqaro tasnif (International Classification of Functioning) yangilandi.", ["International Classification of Functioning"]],
  ["Xalqaro tasnif [International Classification of Functioning] yangilandi.", ["International Classification of Functioning"]],
  ["Maqola «The role of water in the city deb nomlangan.", []],
  ["The word «river» is used in the text.", ["The word «river» is used in the text."]],
  ["The word «daryolari» is used in the text.", ["The word «", "» is used in the text."]],
  [
    "Smith J., Brown A. The role of nutrition // Journal of Medicine. – 2019. – Vol. 12, No. 3. – P. 45–50.",
    ["Smith J., Brown A. The role of nutrition // Journal of Medicine. – 2019. – Vol. 12, No. 3. – P. 45–50."],
  ],
  ["Mr. Smith was in the city.", ["Mr. Smith was in the city."]],
  ["This was in the city. Results. They were in the house.", ["This was in the city.", "Results.", "They were in the house."]],
  ["Natijalar. This was in the city.", ["This was in the city."]],
  ["May oyida but va haykallar koʻrgazmasi ochildi.", []],
  ["On is, it his, do but, in no.", []],
  ["The Lancet jurnalida chop etilgan maqola.", []],
  ["Microsoft Word for Mac dasturi yangilandi.", []],
  ["The New York Times gazetasi", []],
];

test("B: englishSpans", () => {
  for (const [text, expected] of ENGLISH) {
    assert.deepEqual(found(text), expected, text);
    const spans = englishSpans(text);
    assert.ok(spans.every(([a, b], i) => a < b && (i === 0 || spans[i - 1][1] <= a)), text);
  }
  assert.throws(() => englishSpans(5), TypeError);
});

test("B: the words and the limits are Python's", () => {
  const { english: python } = readFixture(/^tables-.*\.json$/u);
  assert.equal(Object.keys(python).length, 17); // 10 before 0.18.0
  for (const [name, value] of Object.entries(python)) {
    assert.deepEqual(Array.isArray(value) ? [...english[name]] : english[name], value, name);
  }
});

test("B: the 170 texts of evaluation/english-2026-12, as Python reads them", () => {
  const fixture = readFixture(/^english-.*\.json$/u);
  const data = readFileSync(new URL("../../evaluation/english-2026-12/sentences.tsv", import.meta.url));
  assert.equal(createHash("sha256").update(data).digest("hex"), fixture.inputs_sha256);
  const lines = data
    .toString("utf8")
    .split("\n")
    .filter((line) => line && !line.startsWith("#"))
    .slice(1);
  assert.equal(lines.length, 170);
  let passages = 0;
  for (const line of lines) {
    const [id, , text] = line.split("\t");
    const want = fixture.results[id];
    assert.deepEqual(englishSpans(text), want.english_spans, id);
    assert.equal(toCyrillic(text, { skipEnglish: true, lexicon }), want.to_cyrillic_skip_english, id);
    passages += want.english_spans.length;
  }
  assert.ok(passages >= 57);
});

const SKIP = "Maktab ochildi. The school is in the city. Bolalar keldi.";

test("B: skipEnglish", () => {
  assert.equal(convert(SKIP, "auto", CYRILLIC), "Мактаб очилди. Тҳе счоол ис ин тҳе city. Болалар келди.");
  const kept = "Мактаб очилди. The school is in the city. Болалар келди.";
  assert.equal(convert(SKIP, "auto", CYRILLIC, { skipEnglish: true }), kept);
  assert.equal(toCyrillic(SKIP, { skipEnglish: true }), kept);
  assert.equal(convert("She said that this is hers."), "Şe said that this is hers.");
  assert.equal(toLatin("She said that this is hers. Shahar", LATIN_2026, { skipEnglish: true }), "She said that this is hers. Şahar");
  // From every source, byte for byte.
  const passage = "The cafe\u{301} is at https://shahar.uz in the city.";
  for (const source of ["auto", ...SCRIPTS]) {
    for (const target of SCRIPTS) {
      const out = convert(`Maktab. ${passage} Bola.`, source, target, { skipEnglish: true });
      assert.equal(out, `${convert("Maktab.", source, target)} ${passage} ${convert("Bola.", source, target)}`);
    }
  }
  // Off by default.
  for (const [text] of ENGLISH) assert.equal(convert(text), convert(text, "auto", LATIN_2026, { skipEnglish: false }));
  // The passages do not count for auto.
  assert.equal(
    convert("The ship is in the harbour with the fish. Işonç sahar", "auto", LATIN_1995, { skipEnglish: true }),
    "The ship is in the harbour with the fish. Ishonch sahar",
  );
  for (const bad of [null, 1, 0, "yes"]) {
    assert.throws(() => convert("a", "auto", LATIN_2026, { skipEnglish: bad }), TypeError);
    assert.throws(() => convertDetailed("a", "auto", LATIN_2026, { skipEnglish: bad }), TypeError);
    assert.throws(() => toLatin("a", LATIN_2026, { skipEnglish: bad }), TypeError);
    assert.throws(() => toCyrillic("a", { skipEnglish: bad }), TypeError);
  }
});

test("B: Russian and English passages", () => {
  const both = { skipRussian: true, skipEnglish: true };
  assert.equal(
    convert("Мы ещё не закончили работу. The school is in the city. Ҳисобот тайёр.", "auto", LATIN_2026, both),
    "Мы ещё не закончили работу. The school is in the city. Hisobot tayyor.",
  );
  const text = "Мы ещё не знали the way to the city, что делать.";
  assert.deepEqual(russianSpans(text), [[0, text.length]]);
  assert.deepEqual(found(text), ["the way to the city,"]);
  const reasons = convertDetailed(text, "auto", LATIN_2026, both).flatMap((w) => w.reasons);
  assert.deepEqual([...new Set(reasons)], ["russian-skipped"]);
});

test("B: the reason", () => {
  assert.equal(REASONS.indexOf("english-skipped"), REASONS.indexOf("russian-skipped") + 1);
  const words = convertDetailed(SKIP, "auto", CYRILLIC, { skipEnglish: true });
  assert.equal(words.map((w) => w.result).join(""), convert(SKIP, "auto", CYRILLIC, { skipEnglish: true }));
  const skipped = words.filter((w) => w.reasons.join() === "english-skipped");
  assert.deepEqual(
    skipped.map((w) => w.source),
    ["The", "school", "is", "in", "the", "city"],
  );
  assert.ok(skipped.every((w) => w.result === w.source && w.confidence === "certain" && !w.alternatives.length));
});

test("B: a short name is kept with terms", () => {
  const protect = new Protect({ terms: ["Limited Liability Company"] });
  assert.equal(convert("Limited Liability Company nomi", "auto", CYRILLIC, { protect }), "Limited Liability Company номи");
});

test("convertDetailed: more records than a call may have arguments", () => {
  const text = "ва ".repeat(150_000);
  const words = convertDetailed(text, "auto", LATIN_2026);
  assert.equal(words.length, 300_000);
  assert.equal(words.at(-1).end, text.length);
});

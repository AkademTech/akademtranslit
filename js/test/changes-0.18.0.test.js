// Changes in 0.18.0. The same tables as tests/test_changes_0_18_0.py, whose
// head describes the changes.
//
// A. Terms in -oz and -oza written with s: glukosa глюкоза, stenos стеноз;
//    asos, kosmos, fasad and trombosit are as they were.
// B. stems, isForm: -ki after an imperative, aytingki.
// C. skipEnglish keeps single English words too: the texts of
//    tests/english_samples.py, from the fixture (tests/test_english_words.py).
// D. Codes (ID-CH-0045) are tokens; convertDetailed marks SH-200 and names
//    with Ц: the texts of tests/code_samples.py (tests/test_codes.py).

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { isForm, stems } from "../src/forms.js";
import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  Protect,
  convert,
  convertDetailed,
  englishSpans,
  migrationReport,
  segments,
  toCyrillic,
  toLatin,
} from "../src/index.js";
import { convertDocument } from "../src/documents.js";
import { SH_CH_ABBREVIATIONS, TS_NAMES, TS_WORDS } from "../src/tables.js";
import { lexicon } from "../src/lexicon.js";
import { linear, readFixture } from "./support.js";

const cyrillic = (text) => toCyrillic(text, { lexicon });
const capital = (word) => word[0].toUpperCase() + word.slice(1);
const upper = (word) => word.toUpperCase();

function rows() {
  const text = readFileSync(new URL("../../evaluation/misspellings-2026-12/oz.tsv", import.meta.url), "utf8");
  return text.split("\n").filter((line) => line && !line.startsWith("#")).slice(1).map((line) => line.split("\t"));
}

test("A: every word of the file", () => {
  const words = rows();
  assert.equal(words.length, 97);
  for (const change of [(word) => word, capital, upper]) {
    assert.deepEqual(words.filter(([latin, cyrl]) => cyrillic(change(latin)) !== change(cyrl)), []);
  }
  for (const [latin, cyrl] of words) {
    const in2026 = convert(latin, LATIN_1995, LATIN_2026, { lexicon });
    assert.equal(convert(in2026, LATIN_2026, CYRILLIC, { lexicon }), cyrl);
    assert.equal(in2026, convert(latin, LATIN_1995, LATIN_2026));
  }
});

const SUFFIXES = [
  ["", ""], ["lar", "лар"], ["i", "и"], ["ni", "ни"], ["ning", "нинг"], ["larimizdan", "ларимиздан"], ["da", "да"], ["dagi", "даги"],
  ["ga", "га"], ["li", "ли"], ["siz", "сиз"], ["mi", "ми"], ["ku", "ку"],
];

test("A: with every suffix a misspelt term is written as the right one", () => {
  let done = 0;
  for (const [wrong, cyrl, kind] of rows()) {
    if (kind !== "misspelt" || wrong === "glukosamin") continue;
    for (const [suffix, written] of SUFFIXES) {
      const s = suffix === "i" && wrong.endsWith("a") ? "s" : "";
      assert.equal(cyrillic(wrong + s + suffix), cyrl + (s && "с") + written);
    }
    done += 1;
  }
  assert.equal(done, 55);
});

test("A: words with an s of their own", () => {
  for (const [latin, cyrl] of [
    ["fasadda, fasadning, fasadlar", "фасадда, фасаднинг, фасадлар"], ["psixosotsial, nefrostoma", "психосоциал, нефростома"],
    ["artroskopik, fibroskopiya", "артроскопик, фиброскопия"], ["nekrosperm, mikosfera", "некросперм, микосфера"],
    ["trombositoz, trombositlarning", "тромбоцитоз, тромбоцитларнинг"], ["basalt, basavur", "басалт, басавур"],
    ["asosi, asoslar, asosiy", "асоси, асослар, асосий"], ["bosa, basharti, bas", "боса, башарти, бас"],
    ["qiyosi, libosi, qasosi", "қиёси, либоси, қасоси"], ["hosa, kosasi, rosa", "ҳоса, косаси, роса"],
  ]) {
    assert.equal(cyrillic(latin), cyrl);
    assert.equal(cyrillic(upper(latin)), upper(cyrl));
  }
});

test("B: -ki after an imperative", () => {
  for (const [form, verb] of [
    ["aytingki", "aytmoq"], ["aytingizki", "aytmoq"], ["bilingki", "bilmoq"], ["bilingizki", "bilmoq"], ["koʻringki", "koʻrmoq"],
    ["koʻringizki", "koʻrmoq"], ["oʻylangki", "oʻylamoq"], ["bilinglarki", "bilmoq"], ["aytmangizki", "aytmoq"],
  ]) {
    assert.equal(isForm(form, verb), true, form);
    assert.deepEqual(stems(form, new Set([verb, "ayt", "bil", "kitob"])), [verb]);
    for (const target of [LATIN_2026, CYRILLIC]) {
      assert.equal(isForm(convert(form, LATIN_1995, target), convert(verb, LATIN_1995, target)), true, form);
    }
  }
  for (const [form, stem] of [["kitobingki", "kitob"], ["kitobingizki", "kitob"], ["aytingkilar", "aytmoq"], ["aytingkida", "aytmoq"]]) {
    assert.equal(isForm(form, stem), false, form);
  }
  assert.equal(isForm("kitobing", "kitob") && isForm("ayting", "aytmoq"), true);
});

test("C: single English words, as Python keeps them", () => {
  const { words } = readFixture(/^english-.*\.json$/u);
  assert.ok(words.length > 140);
  const skipEnglish = true;
  for (const want of words) {
    const { text } = want;
    assert.deepEqual(englishSpans(text), want.english_spans, text);
    assert.equal(convert(text, "auto", LATIN_2026, { skipEnglish }), want.latin_2026, text);
    assert.equal(convert(text, "auto", CYRILLIC, { skipEnglish, lexicon }), want.cyrillic, text);
    const pieces = convertDetailed(text, "auto", LATIN_2026, { skipEnglish });
    assert.deepEqual(pieces.map((w) => [w.start, w.end, w.result, [...w.reasons]]), want.detailed, text);
    assert.deepEqual(migrationReport(text, { skipEnglish }), want.report, text);
  }
});

test("C: off by default", () => {
  assert.equal(toLatin("Chrome va Search"), "Çrome va Searç");
  assert.equal(cyrillic("Search tugmasi"), "Сеарч тугмаси");
  const text = "Chromega oʻtdim. Search tugmasi.";
  assert.deepEqual(migrationReport(text), migrationReport(text, { skipEnglish: false }));
  assert.throws(() => migrationReport("a", { skipEnglish: null }), TypeError);
  for (const word of ["Chrome", "English", "branch"]) {
    const protect = new Protect({ terms: [word] });
    for (const suffix of ["", "ga", "larning", "ʼni", "'da", "-uz"]) {
      for (const target of [CYRILLIC, LATIN_1995, LATIN_2026]) {
        assert.equal(convert(word + suffix, "auto", target, { skipEnglish: true }), convert(word + suffix, "auto", target, { protect }));
      }
    }
  }
});

test("D: codes, units and names with Ц, as Python marks them", () => {
  const python = readFixture(/^tables-.*\.json$/u);
  for (const [name, value] of Object.entries({ SH_CH_ABBREVIATIONS, TS_WORDS, TS_NAMES })) {
    assert.deepEqual([...value], python.tables[name], name);
  }
  assert.ok(python.detailed.texts.length > 120);
  for (const [text, target, pieces, words] of python.detailed.texts) {
    assert.deepEqual(segments(text), pieces, text);
    const got = convertDetailed(text, "auto", target, { lexicon });
    assert.deepEqual(got.map((w) => [w.start, w.end, w.source, w.result, w.confidence, [...w.reasons], [...w.alternatives]]), words, text);
  }
});

test("D: codes stay, SH-200 and Цой are marked", () => {
  assert.equal(convert("Kod: ID-CH-0045, UZ-SH-2026-17-son", "auto", LATIN_2026), "Kod: ID-CH-0045, UZ-SH-2026-17-son");
  assert.equal(cyrillic("Kod: ID-CH-0045, SCH-15-Xga, UZ-AB-0045"), "Код: ID-CH-0045, SCH-15-Xга, УЗ-АБ-0045");
  assert.equal(convert("ID-CH-0045", "auto", LATIN_2026, { protect: false }), "ID-Ç-0045");
  assert.equal(cyrillic("20 °C, 68 °F, 68 F"), "20 °C, 68 °F, 68 Ф");
  const marked = (text) => convertDetailed(text).filter((w) => w.confidence === "ambiguous").map((w) => [w.source, w.result, ...w.alternatives]);
  assert.deepEqual(marked("Model SH-200, 5-SH, MCHJ-2; 20 °C, Wi-Fi"), [["SH-200", "Ş-200", "SH-200"]]);
  assert.deepEqual(marked("Цой, Эргашев Ц. Цемент"), [["Цой", "Soy", "Tsoy"], ["Ц.", "S.", "Ts."]]);
});

test("D: the letters alone are written in a document", async () => {
  const page = "<p>Model <b>SH</b>&#45;200, UZ-SH-2026-17. Цой, Эргашев Ц&#46;</p>";
  const { data, report } = await convertDocument(new TextEncoder().encode(page), "auto", LATIN_2026, { format: "html" });
  assert.equal(new TextDecoder().decode(data), "<p>Model <b>Ş</b>&#45;200, UZ-SH-2026-17. Soy, Ergaşev S&#46;</p>");
  assert.deepEqual(report.ambiguous, { "SH-200": 1, "Цой": 1, "Ц.": 1 });
});

test("D: codes are found in linear time", async () => {
  for (const piece of ["SH", "CH-", "SH-2", "ID-CH-0045 ", "SH-A-", "CH-1a"]) {
    await linear((n) => piece.repeat(Math.ceil(n / piece.length)).slice(0, n), segments, 40_000);
  }
});

test("C: the words are found in linear time", async () => {
  for (const piece of ["search Chromega ", "search", "Chrome'ga'", "Englishlarlar", "The search of the machine ", "Marshall  ", "«the search va» "]) {
    await linear((n) => piece.repeat(Math.ceil(n / piece.length)).slice(0, n), englishSpans, 40_000);
  }
});

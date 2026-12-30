// Changes in 0.18.0. The same tables as tests/test_changes_0_18_0.py, whose
// head describes the changes.
//
// A. Terms in -oz and -oza written with s: glukosa глюкоза, stenos стеноз;
//    asos, kosmos, fasad and trombosit are as they were.
// B. stems, isForm: -ki after an imperative, aytingki.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { isForm, stems } from "../src/forms.js";
import { CYRILLIC, LATIN_1995, LATIN_2026, convert, toCyrillic } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";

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

// Changes in 0.17.1. The same tables as tests/test_changes_0_17_1.py, whose
// head describes the changes.
//
// A. -sit is -цит only in the names of cells (leykosit лейкоцит): not in
//    opposit, kosit, tosit. Loanwords with s for z (deposit депозит, visa
//    виза), and meyoz мейоз, stupitsa ступица, sokol цоколь.
//    (cyrillic_spelling is Python only.)

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, convert, convertName, toCyrillic } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";

const cyrillic = (text) => toCyrillic(text, { lexicon });
const capital = (word) => word[0].toUpperCase() + word.slice(1);
const upper = (word) => word.toUpperCase();

function rows() {
  const text = readFileSync(new URL("../../evaluation/misspellings-2026-12/sz.tsv", import.meta.url), "utf8");
  return text.split("\n").filter((line) => line && !line.startsWith("#")).slice(1).map((line) => line.split("\t"));
}

// --- A: the file -----------------------------------------------------------------------------

// With a capital it is a name, and stays as it was.
const SOKOL = { sokol: "сокол", sokolda: "соколда" };

test("A: every word of the file", () => {
  const words = rows();
  assert.equal(words.length, 155);
  assert.deepEqual(words.filter(([latin, cyrl]) => cyrillic(latin) !== cyrl), []);
  for (const change of [capital, upper]) {
    assert.deepEqual(words.filter(([latin, cyrl]) => cyrillic(change(latin)) !== change(SOKOL[latin] ?? cyrl)), []);
  }
  for (const [latin, cyrl] of words) {
    const in2026 = convert(latin, LATIN_1995, LATIN_2026, { lexicon });
    assert.equal(convert(in2026, LATIN_2026, CYRILLIC, { lexicon }), cyrl);
    assert.equal(in2026, convert(latin, LATIN_1995, LATIN_2026));
  }
});

// --- A: -sit -----------------------------------------------------------------------------------

// Cells that are in no file.
const CELLS = [
  ["astrosit", "астроцит"], ["podosit", "подоцит"], ["keratinosit", "кератиноцит"], ["oligodendrosit", "олигодендроцит"],
  ["timosit", "тимоцит"], ["miosit", "миоцит"], ["kardiomiosit", "кардиомиоцит"], ["melanosit", "меланоцит"],
  ["lipofagosit", "липофагоцит"], ["liposit", "липоцит"], ["preadiposit", "преадипоцит"], ["oosit", "ооцит"],
  ["ovosit", "овоцит"], ["perisit", "перицит"], ["spermatosit", "сперматоцит"], ["amebosit", "амебоцит"],
  ["pinosit", "пиноцит"], ["enterosit", "энтероцит"],
];

test("A: cells", () => {
  const suffixes = [
    ["", ""], ["lar", "лар"], ["i", "и"], ["larning", "ларнинг"], ["da", "да"], ["oz", "оз"], ["ar", "ар"], ["cha", "ча"],
  ];
  for (const [latin, cyrl] of CELLS) {
    for (const [suffix, written] of suffixes) {
      for (const change of [(s) => s, capital, upper]) {
        assert.equal(cyrillic(change(latin + suffix)), change(cyrl + written));
      }
    }
  }
});

test("A: words that only look like cells", () => {
  for (const [latin, cyrl] of [
    ["nosit", "носит"], ["prosit", "просит"], ["imposit", "импосит"], ["transposit", "транспосит"], ["disposit", "диспосит"],
    ["Abdubosit, Abdulbosit", "Абдубосит, Абдулбосит"], ["bevosita, audiovosita", "бевосита, аудиовосита"],
    ["bositlar, tositadi, kositgan", "боситлар, тоситади, коситган"], ["opposito, posito", "оппосито, посито"],
  ]) {
    assert.equal(cyrillic(latin), cyrl);
    assert.equal(cyrillic(upper(latin)), upper(cyrl));
  }
});

// --- A: s for z ----------------------------------------------------------------------------------

test("A: the same Cyrillic for both spellings", () => {
  const suffixes = [
    ["", ""], ["lar", "лар"], ["i", "и"], ["ni", "ни"], ["ning", "нинг"], ["larimizdan", "ларимиздан"], ["da", "да"], ["dagi", "даги"],
    ["ga", "га"], ["li", "ли"], ["chi", "чи"], ["mi", "ми"],
  ];
  for (const [wrong, right, cyrl] of [
    ["deposit", "depozit", "депозит"], ["visa", "viza", "виза"], ["president", "prezident", "президент"],
    ["resurs", "resurs", "ресурс"], ["magasin", "magazin", "магазин"], ["plasma", "plazma", "плазма"],
    ["organisator", "organizator", "организатор"], ["sintes", "sintez", "синтез"], ["desinfektsiya", "dezinfektsiya", "дезинфекция"],
  ]) {
    for (const [suffix, written] of suffixes) {
      assert.equal(cyrillic(wrong + suffix), cyrl + written);
      assert.equal(cyrillic(right + suffix), cyrl + written);
    }
  }
});

test("A: words with an s of their own", () => {
  for (const [latin, cyrl] of [
    ["resurs, visol, tasir, hosil, vosita, nosir, musika", "ресурс, висол, тасир, ҳосил, восита, носир, мусика"],
    ["protest, plasmassa, diagnostika, prognostik", "протест, пласмасса, диагностика, прогностик"],
    ["analitik, sintetik, nevrologiya, musiqa", "аналитик, синтетик, неврология, мусиқа"],
  ]) {
    assert.equal(cyrillic(latin), cyrl);
    assert.equal(cyrillic(upper(latin)), upper(cyrl));
  }
});

// --- A: three words of other fields ----------------------------------------------------------------

test("A: sokol, meyoz, stupitsa", () => {
  // sokol is a word in lowercase, a name with a capital or all in capitals.
  assert.equal(cyrillic("sokol, sokoli, sokolni, sokollar"), "цоколь, цоколи, цоколни, цоколлар");
  assert.equal(cyrillic("Sokol, Sokolda, Sokolov, Sokolova, SOKOL"), "Сокол, Соколда, Соколов, Соколова, СОКОЛ");
  assert.equal(cyrillic("sokolov"), "соколов");
  assert.equal(convertName("Sokol, sokol", LATIN_1995, CYRILLIC), "Сокол, сокол");
  assert.equal(cyrillic("meyoz, Meyozning, meyotik"), "мейоз, Мейознинг, мейотик");
  assert.equal(cyrillic("stupitsa, stupitsani, STUPITSALAR"), "ступица, ступицани, СТУПИЦАЛАР");
  assert.equal(toCyrillic("stupitsa"), "ступица"); // the rules alone
});

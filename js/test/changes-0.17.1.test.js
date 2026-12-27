// Changes in 0.17.1. The same tables as tests/test_changes_0_17_1.py, whose
// head describes the changes.
//
// A. -sit is -цит only in the names of cells (leykosit лейкоцит): not in
//    opposit, kosit, tosit. Loanwords with s for z (deposit депозит, visa
//    виза), and meyoz мейоз, stupitsa ступица, sokol цоколь.
//    (cyrillic_spelling is Python only.)
// B. linear() measures again after a wait, so that a machine that is slow for
//    some seconds fails nothing.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, convert, convertName, toCyrillic } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { linear } from "./support.js";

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

// --- B: the measure of time ------------------------------------------------------------------------

/** A clock that only run(n), by cost(n, now) milliseconds, and the waits move. */
function machine(cost) {
  let at = 0;
  const waits = [];
  return {
    waits,
    at: () => at,
    run: (n) => {
      at += cost(n, at);
    },
    clocks: {
      now: () => at,
      clock: async (run) => {
        const start = at;
        await run();
        return at - start;
      },
      wait: async (ms) => {
        waits.push(ms);
        at += ms;
      },
    },
  };
}

test("B: a slow spell fails nothing", async () => {
  // The times of the run that failed by chance (Python): 36.9 ms and 1,042.8 ms, 295 ms on a quiet machine.
  const slowUntil = 18_000;
  const { run, clocks, waits, at } = machine((n, now) => (n === 5_000 ? 36.9 : now < slowUntil ? 1_042.8 : 295));
  await linear((n) => n, run, 20_000, "", clocks);
  assert.deepEqual(waits, [500]);
  assert.ok(at() > slowUntil && at() < slowUntil + 5_000);
});

test("B: quadratic work fails after all the waits, and linear work does not wait", async () => {
  for (const unit of [1e-5, 1e-4, 3e-4]) {
    const { run, clocks, waits, at } = machine((n) => unit * n * n);
    await assert.rejects(linear((n) => n, run, 1_000, "", clocks), /times, size 250: .* ms; size 2000: .* ms/);
    assert.ok(waits.length > 0);
    assert.deepEqual(waits, [500, 1_000, 2_000, 4_000, 8_000].slice(0, waits.length));
    assert.ok(at() < 12 * unit * (250 ** 2 + 2_000 ** 2) + 1_000 + 20_000);
  }
  const { run, clocks, waits } = machine((n) => 0.01 * n);
  await linear((n) => n, run, 1_000, "", clocks);
  assert.deepEqual(waits, []);
});

// --- B: a long word of many ts -----------------------------------------------------------------------

test("B: linear time of a long word of ts", async () => {
  for (const piece of ["ts", "tsa", "tsin"]) await linear((n) => piece.repeat(n).slice(0, n), cyrillic, 60_000);
});

test("B: ts by what stands around it", () => {
  for (const [latin, cyrl] of [
    ["glitsin, oksitotsin, rifampitsin, amikatsin, aktsiz, patsan", "глицин, окситоцин, рифампицин, амикацин, акциз, пацан"],
    ["azitromitsin, doksorubitsin, levofloksatsin, meditsinam", "азитромицин, доксорубицин, левофлоксацин, медицинам"],
    ["tablitsada, chechevitsa, chechevitsasi", "таблицада, чечевица, чечевицаси"],
    ["kontaktsiz, bitsin, ketsa, patsiz, hayotsizlik", "контактсиз, битсин, кетса, патсиз, ҳаётсизлик"],
    ["adabiyotshunos, tsement, operatsiya, tijoratsaroy", "адабиётшунос, цемент, операция, тижоратсарой"],
  ]) {
    assert.equal(toCyrillic(latin), cyrl);
  }
});

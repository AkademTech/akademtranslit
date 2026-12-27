// Changes in 0.14.0. The same tables as tests/test_changes_0_14_0.py, whose
// head describes the changes.
//
// A. Loanwords in the table of stems: budjet бюджет, neft нефть; a final ь in
//    the word alone and not before a suffix (modelning моделнинг). The words
//    that a stem of the list could have changed are as they were.
//
// Text out of documents and words replaced in them have a test file of their own.

import assert from "node:assert/strict";
import { statSync } from "node:fs";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, convert, toCyrillic, toLatin } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";

// --- A: loanwords -------------------------------------------------------------------------

const LOANWORDS = [
  ["budjet", "бюджет"], ["budjetlashtirish", "бюджетлаштириш"], ["apellatsiya", "апелляция"],
  ["kostumlar", "костюмлар"], ["rejissorning", "режиссёрнинг"], ["batalon", "батальон"],
  ["neft", "нефть"], ["neftning", "нефтнинг"], ["neftni", "нефтни"], ["neftchi", "нефтчи"],
  ["model", "модель"], ["modelning", "моделнинг"], ["modellar", "моделлар"],
  ["medal", "медаль"], ["medallar", "медаллар"], ["rol", "роль"], ["roli", "роли"],
  ["tekstil", "текстиль"], ["korol", "король"], ["korollik", "короллик"],
  ["albom", "альбом"], ["albomlar", "альбомлар"], ["oftalmologiya", "офтальмология"], ["kobaltli", "кобальтли"],
  ["abzas", "абзац"], ["abzaslar", "абзацлар"], ["sitata", "цитата"], ["kvars", "кварц"], ["gersog", "герцог"],
  ["sendvichlar", "сэндвичлар"], ["reket", "рэкет"], ["meriya", "мэрия"], ["adyutant", "адъютант"],
  ["syomka", "съёмка"],
  ["konslager", "концлагерь"], ["konslagerlar", "концлагерлар"],
  ["kronsirkul", "кронциркуль"], ["kronsirkulni", "кронциркулни"],
  ["vitse-kansler", "вице-канцлер"], ["neft-gaz", "нефть-газ"],
];

const KEPT = [
  ["polimeriya", "полимерия"], ["mezomeriya", "мезомерия"], ["Los-Anjeles", "Лос-Анжелес"],
  ["Sent-Luis", "Сент-Луис"], ["Sent-Vinsent", "Сент-Винсент"], ["Sent-Lyusiya", "Сент-Люсия"],
  ["rolik", "ролик"], ["rulon", "рулон"], ["sirena", "сирена"], ["alfavit", "алфавит"], ["gelos", "гелос"],
  ["talkin", "талкин"], ["mazmun", "мазмун"], ["mazkur", "мазкур"], ["mazali", "мазали"],
  ["sent-vinsent", "сент-винсент"], ["rulet", "рулет"], ["modem", "модем"], ["rolikli", "роликли"],
  ["Bill", "Билл"], ["Jek", "Жек"], ["Sangali", "Сангали"], ["Kokil", "Кокил"], ["ALT", "АЛТ"],
  ["polimialgiya", "полимиалгия"], ["sent", "сент"],
];

const first = (word) => word[0].toUpperCase() + word.slice(1);

test("A: loanwords, and the words that stay", () => {
  for (const [latin, cyrillic] of [...LOANWORDS, ...KEPT]) {
    assert.equal(toCyrillic(latin, { lexicon }), cyrillic);
    assert.equal(toCyrillic(latin.toUpperCase(), { lexicon }), cyrillic.toUpperCase());
    assert.equal(toCyrillic(first(latin), { lexicon }), first(cyrillic));
    assert.equal(convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC, { lexicon }), cyrillic);
  }
});

test("A: Sent-Kits is a name of the table", () => {
  assert.equal(toCyrillic("Sent-Kits, SENT-KITS, Sent-Kitsda", { lexicon }), "Сент-Китс, СЕНТ-КИТС, Сент-Китсда");
  assert.equal(toCyrillic("Sent-Kits va Nevis", { lexicon }), "Сент-Китс ва Невис");
  assert.equal(toCyrillic("Sent-Kits"), "Сент-Киц");
});

test("A: the rules alone and the other direction are as before", () => {
  assert.equal(toCyrillic("budjet, neft, model"), "буджет, нефт, модел");
  assert.equal(toLatin("бюджет, нефть, модель, моделлар, абзац", LATIN_1995), "byudjet, neft, model, modellar, abzas");
});

test("A: the file of the table stays small", () => {
  // 70,000 until 0.17.0, which has the families of terms too.
  assert.ok(statSync(new URL("../src/lexicon.js", import.meta.url)).size <= 80_000);
});

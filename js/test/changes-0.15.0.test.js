// Changes in 0.15.0. The same tables as tests/test_changes_0_15_0.py, whose
// head describes the changes.
//
// A. Names of places and of people, KNOWN_NAMES of ../src/tables.js: Irkutsk
//    Иркутск, Nyu-York Нью-Йорк, Marselga Марселга; in convert() with the
//    table, in convertName() always.
// B. Misspelt loanwords in the table: klient клиент, obekt объект; from
//    Cyrillic, a double ц is written as one: пицца pitsa.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  convert,
  convertDetailed,
  convertName,
  hyphenate,
  normalize,
  toCyrillic,
} from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { Lexicon } from "../src/rules.js";
import { KNOWN_NAMES } from "../src/tables.js";

// --- A: names of places and of people ----------------------------------------------------

const capital = (word) =>
  word
    .split("-")
    .map((part) => part[0].toUpperCase() + part.slice(1))
    .join("-");

const withTable = (text, source, target) => convert(text, source, target, { lexicon });

test("A: every name, in every case, alphabet and with suffixes", () => {
  assert.equal(KNOWN_NAMES.length, 101); // 100 until 0.17.1: Sokol
  for (const name of KNOWN_NAMES) {
    const [latin, cyrillic, before] = [name[0], name[1], name.at(-1)].map(capital);
    const in2026 = convert(latin, LATIN_1995, LATIN_2026);
    const suffixes = [
      latin.endsWith("k") ? ["ka", "ка"] : ["ga", "га"],
      ["ning", "нинг"], ["da", "да"], ["dan", "дан"], ["lik", "лик"], ["liklar", "ликлар"], ["lari", "лари"],
    ];
    for (const f of [withTable, convertName]) {
      for (const [text, source] of [[latin, LATIN_1995], [latin, "auto"], [in2026, LATIN_2026]]) {
        assert.equal(f(text, source, CYRILLIC), cyrillic);
        assert.equal(f(text.toUpperCase(), source, CYRILLIC), cyrillic.toUpperCase());
        for (const [ending, written] of suffixes) {
          assert.equal(f(text + ending, source, CYRILLIC), before + written);
          assert.equal(f((text + ending).toUpperCase(), source, CYRILLIC), (before + written).toUpperCase());
        }
      }
    }
    assert.equal(convertName(name[0].toLowerCase(), LATIN_1995, CYRILLIC), name[1].toLowerCase());
    if (name[0] === name[0].toLowerCase()) {
      assert.equal(withTable(name[0], LATIN_1995, CYRILLIC), name[1]);
      assert.equal(withTable(`${name[0]}da`, LATIN_1995, CYRILLIC), `${name.at(-1)}да`);
    }
  }
});

// [latin_1995, convert, convertName]
const TEXTS = [
  ["Marselga", "Марселга", "Марселга"],
  ["Gogolning", "Гоголнинг", "Гоголнинг"],
  ["Irkutskda", "Иркутскда", "Иркутскда"],
  ["Irkutskka", "Иркутскка", "Иркутскка"],
  ["Nyu-Yorklik", "Нью-Йорклик", "Нью-Йорклик"],
  ["Nyu-Yorklikka", "Нью-Йоркликка", "Нью-Йоркликка"],
  ["Nyu-Yorkkacha", "Нью-Йорккача", "Нью-Йорккача"],
  ["Albert Rudolf Mendel", "Альберт Рудольф Мендель", "Альберт Рудольф Мендель"],
  ["albert, elza", "алберт, элза", "альберт, эльза"],
  ["versal, Versal, VERSAL", "версал, Версаль, ВЕРСАЛЬ", "версаль, Версаль, ВЕРСАЛЬ"],
  ["Syerra-Leone, Syerra", "Сьерра-Леоне, Сьерра", "Сьерра-Леоне, Сьерра"],
  ["Sent-Kits va Nevis, Kits", "Сент-Китс ва Невис, Китс", "Сент-Китс ва Невис, Китс"],
];

// Words that begin as a name of the list does, and are no form of it: as in 0.14.0.
const KEPT = [
  ["Mendeleyev", "Менделеев"], ["Mendeleyevga", "Менделеевга"], ["Kazanova", "Казанова"], ["kazanova", "казанова"],
  ["Bazelyuk", "Базелюк"], ["Olimpiya", "Олимпия"], ["permanganat", "перманганат"], ["Permanent", "Перманент"],
  ["tverdogo", "твердого"], ["Lilliput", "Лиллипут"], ["kitsimon", "китсимон"], ["Danielyan", "Даниэлян"],
  ["Alberto", "Алберто"], ["Elzaxon", "Элзахон"], ["Sibiryak", "Сибиряк"], ["Nobeliy", "Нобелий"],
  ["Perma", "Перма"], ["Kits-Kot", "Китс-Кот"], ["bratsk", "брацк"], ["Vatsonov", "Вацонов"], ["Betsiy", "Беций"],
];

test("A: texts, and words that begin as a name", () => {
  for (const [latin, cyrillic, name] of TEXTS) {
    assert.equal(withTable(latin, LATIN_1995, CYRILLIC), cyrillic);
    assert.equal(convertName(latin, LATIN_1995, CYRILLIC), name);
  }
  for (const [latin, cyrillic] of KEPT) assert.equal(toCyrillic(latin, { lexicon }), cyrillic);
});

test("A: the names are for Cyrillic with the table only", () => {
  assert.equal(toCyrillic("Irkutsk, Nyu-York"), "Иркуцк, Ню-Ёрк");
  assert.equal(withTable("Irkutsk, Nyu-York, Marselga", LATIN_1995, LATIN_2026), "Irkutsk, Nyu-York, Marselga");
  assert.equal(convertName("Иркутск, Нью-Йорк, Марсель", CYRILLIC, LATIN_1995), "Irkutsk, Nyu-York, Marsel");
  const [word] = convertDetailed("Marselga", LATIN_1995, CYRILLIC, { lexicon });
  assert.deepEqual([word.result, word.reasons], ["Марселга", ["proper-name"]]);
  assert.equal(toCyrillic("Belarusda", { lexicon }), "Беларусьда");
});

test("A: a table with names in lowercase", () => {
  const names = [["marsel", "марсель", "марсел"], ["Versal", "Версаль"], ["shosh-kent", "шошь-кент"]];
  const table = new Lexicon("", "test", [], names);
  assert.deepEqual(table.names, names);
  for (const [latin, cyrillic] of [
    ["marsel Marsel MARSEL", "марсель Марсель МАРСЕЛЬ"], ["marselga MARSELGA", "марселга МАРСЕЛГА"],
    ["versal Versal Versalga", "версал Версаль Версальга"], ["Shosh-Kent shosh-kentda", "Шошь-Кент шошь-кентда"],
  ]) {
    assert.equal(convert(latin, LATIN_1995, CYRILLIC, { lexicon: table }), cyrillic);
    assert.equal(convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC, { lexicon: table }), cyrillic);
  }
  assert.equal(table.nameBeforeSuffix(["Марсель"]), "Марсел");
  assert.equal(table.nameBeforeSuffix(["Версаль"]), "Версаль");
  assert.throws(() => new Lexicon("", "", [], [["marsel", "марсель", "марс"]]), RangeError);
  assert.throws(() => new Lexicon("", "", [], [["marsel", "марсел", "марсел"]]), RangeError);
  assert.throws(() => new Lexicon("", "", [], [["a", "а", "а", "а"]]), TypeError);
});

// --- B: misspelt loanwords, and a double ц ----------------------------------------------

const MISSPELT = [
  ["audiensiya", "аудиенция"], ["dieta", "диета"], ["dietolog", "диетолог"], ["gigiena", "гигиена"],
  ["gigienik", "гигиеник"], ["gradient", "градиент"], ["ierarxiya", "иерархия"], ["ieroglif", "иероглиф"],
  ["iezuit", "иезуит"], ["ingredient", "ингредиент"], ["klient", "клиент"], ["koeffitsient", "коэффициент"],
  ["konstitusiya", "конституция"], ["lisenziya", "лицензия"], ["lisey", "лицей"], ["obekt", "объект"],
  ["obektiv", "объектив"], ["organizasiya", "организация"], ["orientalist", "ориенталист"],
  ["orientatsiya", "ориентация"], ["orientir", "ориентир"], ["pasient", "пациент"], ["patsient", "пациент"],
  ["proekt", "проект"], ["prosent", "процент"], ["prosess", "процесс"], ["resept", "рецепт"], ["sezd", "съезд"],
  ["subekt", "субъект"], ["subektiv", "субъектив"], ["traektoriya", "траектория"],
];

const MISSPELT_FORMS = [
  ["klientlar", "клиентлар"], ["klientura", "клиентура"], ["dietasi", "диетаси"], ["dietologiya", "диетология"],
  ["obektlarining", "объектларининг"], ["subektivlik", "субъективлик"], ["proektor", "проектор"],
  ["proektlashtirish", "проектлаштириш"], ["konstitusiyaviy", "конституциявий"], ["reseptor", "рецептор"],
  ["prosessor", "процессор"], ["prosessual", "процессуал"], ["lisenziyalash", "лицензиялаш"],
  ["traektoriyasi", "траекторияси"], ["sezdning", "съезднинг"], ["sezdda", "съездда"],
  ["fotoobektiv", "фотообъектив"],
];

const NOT_MISSPELT = [
  ["dielektrik", "диэлектрик"], ["poliefir", "полиэфир"], ["duet", "дуэт"], ["siluet", "силуэт"],
  ["poeziya", "поэзия"], ["aeroport", "аэропорт"], ["dietantioat", "диэтантиоат"],
  ["sezdi", "сезди"], ["sezdim", "сездим"], ["sezdilar", "сездилар"], ["sezdirmoq", "сездирмоқ"],
  ["sezdirmaslik", "сездирмаслик"], ["sezish", "сезиш"], ["lobektomiya", "лобэктомия"],
  ["loyiha", "лойиҳа"], ["prosodiya", "просодия"],
];

const first = (word) => word[0].toUpperCase() + word.slice(1);

test("B: misspelt loanwords, their forms, and words that are right", () => {
  for (const [latin, cyrillic] of [...MISSPELT, ...MISSPELT_FORMS, ...NOT_MISSPELT]) {
    const in2026 = convert(latin, LATIN_1995, LATIN_2026);
    for (const [text, source] of [[latin, LATIN_1995], [latin, "auto"], [in2026, LATIN_2026]]) {
      assert.equal(withTable(text, source, CYRILLIC), cyrillic);
      assert.equal(withTable(text.toUpperCase(), source, CYRILLIC), cyrillic.toUpperCase());
      assert.equal(withTable(first(text), source, CYRILLIC), first(cyrillic));
    }
  }
  for (const [latin, cyrillic] of MISSPELT) {
    assert.equal(withTable(latin, LATIN_1995, LATIN_2026), latin);
    assert.equal(withTable(latin, LATIN_2026, LATIN_1995), latin);
    assert.equal(withTable(convert(cyrillic, CYRILLIC, LATIN_1995), LATIN_1995, CYRILLIC), cyrillic);
  }
});

const DOUBLE_TS = [
  ["пицца", "pitsa"], ["Ницца", "Nitsa"], ["НИЦЦА", "NITSA"], ["пиццани", "pitsani"], ["Ниццада", "Nitsada"],
  ["пиццерия", "pitseriya"], ["папарацци", "paparatsi"], ["Гоцци", "Gotsi"],
];

test("B: a double ц is written as one, wherever it stands", () => {
  for (const [cyrillic, latin] of DOUBLE_TS) {
    assert.equal(convert(cyrillic, CYRILLIC, LATIN_1995), latin);
    assert.equal(convert(cyrillic, CYRILLIC, LATIN_2026), latin);
    assert.equal(convert(cyrillic, "auto", LATIN_2026), latin);
    if (cyrillic !== "Гоцци") assert.equal(withTable(latin, LATIN_1995, CYRILLIC), cyrillic);
  }
  for (const double of ["блицц", "маццлар", "ццирк", "концция", "пицццца", "аццца", "ЦЦ", "Мацц", "ццц"]) {
    const single = double.replace(/(ц)ц+/giu, "$1");
    const [a, b] = [double, single].map((word) => convert(word, CYRILLIC, LATIN_1995).toLowerCase());
    assert.equal(a, b, double);
  }
  assert.equal(convert("милиция, лицей, цирк, шприц", CYRILLIC, LATIN_1995), "militsiya, litsey, sirk, shpris");
  assert.equal(normalize("пицца"), "pitssa");
  assert.equal(hyphenate("пицца", "|"), "пиц|ца");
  assert.equal(hyphenate("pitsa", "|"), "pit|sa");
});

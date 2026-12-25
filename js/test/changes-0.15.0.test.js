// Changes in 0.15.0. The same tables as tests/test_changes_0_15_0.py, whose
// head describes the changes.
//
// A. Names of places and of people, KNOWN_NAMES of ../src/tables.js: Irkutsk
//    Иркутск, Nyu-York Нью-Йорк, Marselga Марселга; in convert() with the
//    table, in convertName() always.

import assert from "node:assert/strict";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, convert, convertDetailed, convertName, toCyrillic } from "../src/index.js";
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
  assert.equal(KNOWN_NAMES.length, 90);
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
  ["Perma", "Перма"], ["Kits-Kot", "Китс-Кот"],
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

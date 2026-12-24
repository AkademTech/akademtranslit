// convertName(): the name of a person (0.12.0). A mirror of tests/test_names.py;
// the golden fields convert_name_to_* and the fixtures compare the rest. Every
// name here is invented.

import assert from "node:assert/strict";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, SCRIPTS, convert, convertName } from "../src/index.js";
import { APOSTROPHE_VARIANTS, RUSSIAN_E_NAMES } from "../src/tables.js";
import { linear, readFixture } from "./support.js";

const LISTED = [
  "Елена", "Екатерин", "Евген", "Егор", "Елизавет", "Ефим", "Евдокий", "Евдоким", "Елисей", "Елисее", "Емельян", "Еремей",
  "Еремин", "Ермол", "Ермак", "Ерофе", "Ефрем", "Ефросин", "Ершов", "Евсе", "Ельцин", "Есенин", "Елагин", "Есипов",
];

const cyrillic = (name) => convertName(name, "auto", CYRILLIC);

test("convertName: every beginning of the list", () => {
  assert.equal(RUSSIAN_E_NAMES.length, LISTED.length);
  RUSSIAN_E_NAMES.forEach((lower, n) => {
    const name = lower[0].toUpperCase() + lower.slice(1);
    assert.equal(cyrillic(name), LISTED[n]);
    assert.equal(cyrillic("Y" + lower), LISTED[n]);
    assert.equal(cyrillic(name.toUpperCase()), LISTED[n].toUpperCase());
    assert.equal(convertName(lower, LATIN_1995, CYRILLIC), LISTED[n].toLowerCase());
    for (const target of [LATIN_1995, LATIN_2026]) assert.equal(convertName(name, "auto", target), convert(name, "auto", target));
  });
});

test("convertName: names into Cyrillic", () => {
  for (const [name, expected] of [
    ["Elena Egorova", "Елена Егорова"],
    ["\u02BBAli Karimov I", "Али Каримов И"],
    ["Evdokiya Erofeeva", "Евдокия Ерофеева"],
    ["Eltsina Emelyanova", "Ельцина Емельянова"],
    ["Er\u015Fov", "Ершов"],
    ["Elbek Erkin Eldor Eshmat", "Элбек Эркин Элдор Эшмат"],
    ["Unsiya", "Унсия"],
    ["RAM KARIMOV", "РАМ КАРИМОВ"],
    ["Karimov I-V", "Каримов И-В"],
    ["LI VIKTOR", "ЛИ ВИКТОР"],
    ["Karimov II", "Каримов II"],
    ["Karimov IIIga", "Каримов IIIга"],
    ["Victor Karimov", "Victor Каримов"],
    ["'A'zam' Karimov", "Аъзам Каримов"],
    ["Karimov.'Ali", "Каримов.Али"],
    ["3'Ali", "3'Али"],
    ["\u{1F600}'Ali", "\u{1F600}Али"],
    ["O\u0308ktam", "Ўктам"],
    ["", ""],
  ]) {
    assert.equal(cyrillic(name), expected, name);
  }
  assert.equal(convert("Elena Egorova", "auto", CYRILLIC), "Элена Эгорова");
});

test("convertName: every mark before a word, in every direction", () => {
  for (const mark of APOSTROPHE_VARIANTS) {
    const closing = mark === "\u2018" ? "\u2019" : mark;
    for (const [target, ali] of [[CYRILLIC, "Али"], [LATIN_1995, "Ali"], [LATIN_2026, "Ali"]]) {
      assert.equal(convertName(`${mark}Ali`, "auto", target), ali);
      assert.equal(convertName(`${mark}${mark}Ali`, LATIN_1995, target), ali);
      assert.equal(convertName(`${mark}Ali${closing}`, "auto", target), ali);
      assert.equal(convertName(`${mark}Али`, "auto", target), ali);
    }
  }
});

test("convertName: initials in every direction", () => {
  for (const forms of [
    ["Каримов И", "Karimov I", "Karimov I"],
    ["Каримов В. Х.", "Karimov V. X.", "Karimov V. X."],
    ["Каримов Ш. Ч.", "Karimov Sh. Ch.", "Karimov \u015E. \u00C7."],
    ["Каримов Ю. Я. Ў.", "Karimov Yu. Ya. O\u02BB.", "Karimov Yu. Ya. \u00D6."],
    ["Каримов Ғ. Ё.", "Karimov G\u02BB. Yo.", "Karimov \u011E. Yo."],
  ]) {
    SCRIPTS.forEach((source, a) =>
      SCRIPTS.forEach((target, b) => {
        assert.equal(convertName(forms[a], source, target), forms[b]);
        assert.equal(convertName(forms[a], "auto", target), forms[b]);
      }),
    );
  }
});

test("convertName: Python's results on the names of the traps", () => {
  const trap = readFixture(/^traps-/u).cases.find(({ id }) => id === "j078");
  assert.equal(convertName(trap.text, LATIN_1995, CYRILLIC), trap.results.convert_name_latin_1995_to_cyrillic);
});

test("convertName: the ь of Russian names, and degrees (0.13.0)", () => {
  for (const [name, expected] of [
    ["Grigoryevna Tatyana", "Григорьевна Татьяна"],
    ["Hojiyev Ziyoyev", "Ҳожиев Зиёев"],
    ["Solovyov Kovalyov", "Соловьёв Ковалёв"],
    ["Belskiy Olshanskiy Olshevskaya", "Бельский Ольшанский Ольшевская"],
    ["Igor Igorevich Kuzmin", "Игорь Игоревич Кузьмин"],
    ["Kamil Komil Jamil", "Камиль Комил Жамил"],
    ["Maryam Marya Ilyos Ilya", "Марям Марья Илёс Илья"],
    ["Vasilyevaga IGORga KUZMINga", "Васильевага ИГОРга КУЗЬМИНга"],
    ["Karimov I, PhD", "Каримов И, PhD"],
    ["Ol\u015Fanskiy \u015Eamil", "Ольшанский Шамиль"],
  ]) {
    assert.equal(cyrillic(name), expected, name);
  }
  assert.equal(convert("Vasilyev Igor", "auto", CYRILLIC), "Василев Игор");
});

test("convertName: Python's results on tests/name_samples.py, in every case and with endings", () => {
  const { directions, results } = readFixture(/^names-/u);
  assert.ok(results.length > 2000);
  const misses = [];
  for (const [name, ...expected] of results) {
    const found = directions.map(([source, target]) => convertName(name, source, target));
    if (JSON.stringify(found) !== JSON.stringify(expected)) misses.push([name, expected, found]);
  }
  assert.deepEqual(misses, []);
});

test("convertName takes linear time", async () => {
  for (const piece of ["Elena ", "I. ", "'a", "lyev", "lyevlar", "vyova", "lsk", "PhD", "olga"]) {
    await linear((n) => piece.repeat(n / piece.length), (text) => cyrillic(text), 40_000, piece);
  }
});

test("convertName: arguments", () => {
  assert.equal(convertName("Eshmat"), "E\u015Fmat");
  assert.equal(convertName("Eshmat", "uz-Latn-1995", "uz-Cyrl"), "Эшмат");
  assert.throws(() => convertName("Ali", "auto2"), RangeError);
  assert.throws(() => convertName("Ali", "auto", "auto"), RangeError);
  assert.throws(() => convertName(), TypeError);
});

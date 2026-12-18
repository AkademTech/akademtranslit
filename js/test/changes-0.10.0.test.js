// Changes in 0.10.0 (as tests/test_changes_0_10_0.py for the Python library,
// with the same tables).
//
// A. normalize(): a letter that Uzbek does not have becomes the ASCII letter
//    nearest to it, where 0.9.0 left a gap (Cyrillic) or a space
//    that split the word (Latin). Latin: NFKD without the marks, and
//    LATIN_LETTERS; Cyrillic: CYRILLIC_LETTERS, the letters of Karakalpak,
//    Kazakh, Kyrgyz, Tatar, Bashkir, Tajik, Ukrainian, Belarusian and
//    Serbian. The historic letters and those of other alphabets are dropped
//    as before, ў is the Uzbek letter, and foldCyrillic() is as it was.
// B. The key of every letter of seven blocks, alone in a word, is Python's
//    (the tables fixture, normalize.keys). The golden field normalize is
//    checked in golden.test.js.

import assert from "node:assert/strict";
import { test } from "node:test";

import { VERSION, foldCyrillic, normalize } from "../src/index.js";
import { CYRILLIC_FOLD, CYRILLIC_LETTERS, LATIN_2026_FOLD, LATIN_LETTERS } from "../src/normalize.js";
import { isCombining } from "../src/unicode.js";
import { readFixture } from "./support.js";

const fixture = readFixture(new RegExp(`^tables-${VERSION.replaceAll(".", "\\.")}\\.json$`, "u"));

// --- A: one key for a Karakalpak word ---------------------------------------------------

// [Latin 2016, Latin 1995, Cyrillic, key].
const KARAKALPAK = [
  ["Nókis", "No'kis", "Нөкис", "nokis"],
  ["Jańalıqlar", "Jan'ali'qlar", "Жаңалықлар", "janaliqlar"],
  ["qońır", "qon'i'r", "қоңыр", "qonir"],
  ["Tiykarǵı", "Tiykarg'i'", "Тийкарғы", "tiykargi"],
  ["Qońırat", "Qon'i'rat", "Қоңырат", "qonirat"],
  ["Shımbay", "Shi'mbay", "Шымбай", "shimbay"],
  ["Taxtakópir", "Taxtako'pir", "Тахтакөпир", "taxtakopir"],
  ["áke", "a'ke", "әке", "ake"],
  ["úy", "u'y", "үй", "uy"],
  ["kún", "ku'n", "күн", "kun"],
];

test("a Karakalpak word has one key in both Latin alphabets and in Cyrillic", () => {
  for (const [latin2016, latin1995, cyrillic, key] of KARAKALPAK) {
    for (const text of [latin2016, latin1995, latin1995.replaceAll("'", "’"), cyrillic]) {
      assert.equal(normalize(text), key, text);
      assert.equal(normalize(text.toUpperCase()), key, text);
    }
  }
});

test("Cyrillic is read by the Uzbek rules: ў is o, е at the start of a word ye", () => {
  assert.equal(normalize("еки"), "yeki");
  assert.equal(normalize("eki"), "eki");
  assert.equal(normalize("жазыў"), "jazio");
  assert.equal(normalize("jazıw"), "jaziw");
  assert.equal(normalize("jazi'w"), "jaziw");
  assert.equal(normalize("ўзбек"), "ozbek");
});

// --- A: letters that Uzbek does not have ------------------------------------------------

// [text, key].
const FOREIGN = [
  ["Tiykarģı", "tiykargi"],
  ["LATÍN JAZÍWÍNA", "latin jaziwina"],
  ["José", "jose"],
  ["İzmir", "izmir"],
  ["Kraków", "krakow"],
  ["Łódź", "lodz"],
  ["Zürich", "zurich"],
  ["café", "cafe"],
  ["Ñandú", "nandu"],
  ["Øresund", "oresund"],
  ["Straße", "strasse"],
  ["STRAẞE", "strasse"],
  ["Ærø", "aero"],
  ["Đorđević", "dordevic"],
  ["Þór", "thor"],
  ["cœur", "coeur"],
  ["Azərbaycan", "azarbaycan"],
  ["Đà Nẵng", "da nang"],
  // The letters of the 2026 alphabet are read as Uzbek, as before.
  ["Işık", "ishik"],
  ["Çelik", "chelik"],
  ["Iași", "iashi"],
  ["Köln", "koln"],
];

// [text, key]: Cyrillic of other languages.
const CYRILLIC_WORDS = [
  ["Өскемен", "oskemen"],
  ["Ұлытау", "ulitau"],
  ["тілі", "tili"],
  ["Өзгөн", "ozgon"],
  ["үңкүр", "unkur"],
  ["җәй", "jay"],
  ["Өфө", "ofo"],
  ["ҡаҙ", "qaz"],
  ["баҫма", "basma"],
  ["һыу", "hiu"],
  ["Хуҷанд", "xujand"],
  ["тоҷикӣ", "tojiki"],
  ["Кӯлоб", "kulob"],
  ["ґанок", "ganok"],
  ["Чернігів", "chernigiv"],
  ["Мінск", "minsk"],
];

// [Cyrillic, Latin, key]: Serbian.
const SERBIAN = [
  ["Ђердап", "Đerdap", "derdap"],
  ["Ћуприја", "Ćuprija", "cuprija"],
  ["Љубљана", "Ljubljana", "ljubljana"],
  ["њива", "njiva", "njiva"],
  ["џеп", "džep", "dzep"],
];

test("no letter is lost", () => {
  for (const [text, key] of [...FOREIGN, ...CYRILLIC_WORDS]) {
    assert.equal(normalize(text), key, text);
    assert.equal(normalize(text.toLowerCase()), key, text);
    assert.equal(normalize(text.normalize("NFD")), key, text);
    assert.equal(normalize(key), key);
  }
  for (const [cyrillic, latin, key] of SERBIAN) {
    assert.equal(normalize(cyrillic), key, cyrillic);
    assert.equal(normalize(latin), key, latin);
  }
});

test("a mark of its own does not split a word", () => {
  const stress = "\u0301";
  assert.equal(normalize(`То${stress}шкент`), "toshkent");
  assert.equal(normalize(`поли${stress}ция`), "politsiya");
  assert.equal(normalize("x\u0304y"), "xy");
  // U+034F is an invisible character, not a mark: a space, as a soft hyphen is.
  assert.equal(normalize("a\u034Fb"), "a b");
  assert.equal(normalize("a\u00ADb"), "a b");
});

// --- A: every letter, as a property -----------------------------------------------------

/** Latin-1 Supplement, Latin Extended-A, Latin Extended Additional. */
const LATIN_BLOCKS = [
  [0x0080, 0x00ff],
  [0x0100, 0x017f],
  [0x1e00, 0x1eff],
];

// NFKC writes these as a letter and a sign that is a space in the key.
const WITH_A_SIGN = "Ŀŀẚ";

const latinLetters = LATIN_BLOCKS.flatMap(([first, last]) =>
  Array.from({ length: last - first + 1 }, (_, i) => String.fromCodePoint(first + i)),
).filter(
  (ch) =>
    /^\p{L}$/u.test(ch) &&
    Array.from(ch.normalize("NFKD")).some((c) => !isCombining(c) && /^[A-Za-z]$/u.test(c)),
);

test("every letter has an ASCII key, the same in both cases", () => {
  const tableLetters = [...LATIN_LETTERS.keys(), ...CYRILLIC_LETTERS.keys()];
  assert.deepEqual([latinLetters.length, tableLetters.length], [415, 35]);
  for (const ch of [...latinLetters, ...tableLetters]) {
    const key = normalize(ch);
    assert.match(key, /^[a-z]+$/u, ch);
    assert.equal(normalize(ch.toUpperCase()), key, ch);
    assert.equal(normalize(ch.toLowerCase()), key, ch);
    assert.equal(normalize(ch.normalize("NFD")), key, ch);
    if (!WITH_A_SIGN.includes(ch)) assert.equal(normalize(`x${ch}x`), `x${key}x`, ch);
  }
});

test("the tables hold what nothing else folds", () => {
  for (const [ch, base] of LATIN_LETTERS) {
    assert.match(base, /^[a-z]+$/u, ch);
    assert.equal(ch.normalize("NFKD"), ch);
    assert.ok(!LATIN_2026_FOLD.has(ch), ch);
  }
  for (const [ch, base] of CYRILLIC_LETTERS) {
    assert.match(base, /^[a-z]+$/u, ch);
    assert.ok(!CYRILLIC_FOLD.has(ch), ch);
    // foldCyrillic() still drops them: normalize() folds them by itself.
    assert.equal(foldCyrillic(`a${ch}b`), "ab", ch);
  }
  assert.equal(normalize("aѫb"), "ab"); // historic, as before (golden c0327)
});

// --- B: Python's keys -------------------------------------------------------------------

test("the key of every letter is Python's", () => {
  const keys = Object.entries(fixture.normalize.keys);
  assert.ok(keys.length > 1000, String(keys.length));
  const misses = keys.filter(([ch, key]) => normalize(`x${ch}x`) !== key);
  assert.deepEqual(misses, []);
});

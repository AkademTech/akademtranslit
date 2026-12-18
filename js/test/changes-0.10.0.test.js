// Changes in 0.10.0 (as tests/test_changes_0_10_0.py for the Python library,
// with the same tables).
//
// A. normalize(): a letter that Uzbek does not have becomes the ASCII letter
//    nearest to it, where 0.9.0 left a gap (Cyrillic) or a space
//    that split the word (Latin). Latin: NFKD without the marks, and
//    LATIN_LETTERS; Cyrillic: the letters of every living alphabet, one that
//    is a letter and a mark as that letter, the others by CYRILLIC_LETTERS.
//    The historic letters are dropped as before, ў is the Uzbek letter, and
//    foldCyrillic() is as it was. The signs ʾ ʿ ʽ ˀ ˁ ʔ ʕ Ɂ ɂ ʹ ʺ ′ ″ ˈ ˌ go
//    as the apostrophes do (SIGNS).
// B. validate(): a word with İ (U+0130) is not decomposed. İ in lower case is
//    i and a combining dot, so the suggestion came out as I and the dot.
// C. The key of every letter of eight blocks, alone in a word, is Python's
//    (the tables fixture, normalize.keys). The golden fields normalize and
//    validate_* are checked in golden.test.js.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  VERSION,
  convert,
  foldCyrillic,
  migrationReport,
  normalize,
  normalizeApostrophes,
  validate,
  validateCounts,
} from "../src/index.js";
import { CYRILLIC_FOLD, CYRILLIC_LETTERS, LATIN_2026_FOLD, LATIN_LETTERS, SIGNS } from "../src/normalize.js";
import { APOSTROPHE_VARIANTS } from "../src/tables.js";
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
  // Latin Extended-B and IPA Extensions.
  ["Ɓamako", "bamako"],
  ["bɔgɔlanfini", "bogolanfini"],
  ["Eʋegbe", "evegbe"],
  ["Fɔ̀ngbè", "fongbe"],
  ["sääʹmǩiõll", "saamkioll"],
  ["ǯ Ǯ ʒ Ʒ", "z z z z"],
  ["Oƣuz", "oguz"],
  ["Ⱪǝxⱪǝr", "kexker"],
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
  ["чӑваш", "chavash"],
  ["Ҫӗнӗ Шупашкар", "sene shupashkar"],
  ["јаҥы кӧл", "jani kol"],
  ["чӱрек", "churek"],
  ["өңнүк", "onnuk"],
  ["Аҕа дойду", "aga doydu"],
  ["күһүн", "kuhun"],
  ["ӱжара", "ujara"],
  ["ӹлӹмӓш", "ilimash"],
  ["кӧч", "koch"],
  ["ӟеч ӝыт", "zech jit"],
  ["ӵукна", "chukna"],
  ["Хөвсгөл", "xovsgol"],
  ["Улаан-Үдэ", "ulaan ude"],
  ["җирһл", "jirhl"],
  ["Дзӕуджыхъӕу", "dzaeudjixaeu"],
  ["Аԥсны", "apsni"],
  ["Аҧсны", "apsni"],
  ["Аҟәа", "aqaa"],
  ["Гәдоуҭа", "gadouta"],
  ["ѕвезда", "dzvezda"],
  ["куќа", "kuka"],
  ["Соьлжа-ГӀала", "solja gala"],
  ["мацӀ", "mats"],
  ["Ҝәнҹә", "ganja"],
  ["ӂер", "jer"],
  ["ԝәлат", "walat"],
  ["ӄораӈы", "qorani"],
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

// PRIME and DOUBLE PRIME are punctuation, the other signs letters to Unicode.
const PRIMES = ["\u2032", "\u2033"];

// [text, key].
const SIGN_WORDS = [
  ["Qurʔān", "quran"],
  ["Qurʽān", "quran"],
  ["Qurˀān", "quran"],
  ["Qurˁān", "quran"],
  ["Saʕīd", "said"],
  ["p′yer", "pyer"],
  ["ob″yekt", "obyekt"],
  ["5′10″", "510"],
  ["ɂa", "a"],
  ["aɂa", "aa"],
  ["Ɂa", "a"],
  ["AɁA", "aa"],
  ["ʔalif va ʕayn", "alif va ayn"],
  ["5′ 10″ va 3‴", "5 10 va 3"],
  ["t\u02E4ab", "tab"], // NFKC makes U+02E4 ʕ
];

test("a sign of romanization does not split a word", () => {
  for (const [text, key] of SIGN_WORDS) {
    assert.equal(normalize(text), key, text);
    assert.equal(normalize(text.toUpperCase()), key, text);
    assert.equal(normalize(text.toLowerCase()), key, text);
  }
});

test("a sign at each place of a word: the word is one, and only the sign is gone", () => {
  for (const [word, key] of [["shahar", "shahar"], ["шаҳар", "shahar"], ["Kitobxon", "kitobxon"], ["КИТОБХОН", "kitobxon"]]) {
    for (const sign of [...SIGNS, "\u02B9", "\u2034"]) {
      for (let i = 0; i <= word.length; i++) {
        const text = word.slice(0, i) + sign + word.slice(i);
        assert.equal(normalize(text), key, text);
        assert.equal(normalize(`bir ${text} bor`), `bir ${key} bor`, text);
      }
    }
  }
});

test("the primes are one sign each number of times: NFKC makes ″ two ′ and ‴ three", () => {
  for (const place of ["_", "_olim_", "Qur_on", "Қур_он", "_салом_", "_Ер", "ма_ед", "ма_цал", "ис_ҳоқ", "_ _", "об_ект"]) {
    const primes = ["′", "″", "′′", "‴", "′′′", "⁗", "′′′′", "''"];
    assert.equal(new Set(primes.map((prime) => normalize(place.replaceAll("_", prime)))).size, 1, place);
  }
  // In a Cyrillic word as two ASCII apostrophes, not as one ʼ: е after them is ye.
  assert.equal(normalize("об″ект"), "obyekt");
  assert.equal(normalize("объект"), "obyekt");
  assert.equal(normalize("П′ер"), "pyer");
  assert.equal(normalize("ма′ед"), "mayed");
  assert.equal(normalize("маʔед"), "maed");
});

test("a sign goes as an apostrophe does", () => {
  assert.equal(normalize("Qurʾān"), "quran");
  assert.equal(normalize("ʿAlī"), "ali");
  assert.equal(normalize("Pʹyer"), "pyer");
  assert.equal(normalize("obʺekt"), "obekt");
  assert.equal(normalize("ˈToshˌkent"), "toshkent");
  for (const sign of [...SIGNS, "\u02B9"].filter((ch) => !PRIMES.includes(ch))) {
    // Alone, at each place of a word, in both scripts: what ʼ gives.
    for (const text of ["_", "_olim_", "Qur_on", "Қур_он", "_салом_", "_Ер", "ма_ед", "ма_цал", "ис_ҳоқ", "_ _"]) {
      assert.equal(normalize(text.replaceAll("_", sign)), normalize(text.replaceAll("_", "ʼ")), text);
    }
    assert.equal(normalize(`Қур${sign}он`), "quron");
  }
});

test("the signs are as they were in every other function", () => {
  for (const sign of SIGNS) {
    assert.ok(!APOSTROPHE_VARIANTS.includes(sign));
    const text = `ma${sign}no`;
    assert.equal(convert(text, "latin_1995", "latin_1995"), text);
    assert.equal(normalizeApostrophes(text), text);
  }
});

// --- A: every letter, as a property -----------------------------------------------------

/** Latin-1 Supplement, Latin Extended-A and Extended-B, Latin Extended Additional. */
const LATIN_BLOCKS = [
  [0x0080, 0x00ff],
  [0x0100, 0x017f],
  [0x0180, 0x024f],
  [0x1e00, 0x1eff],
];

// NFKC writes these as l and a middle dot, which is a space in the key.
const WITH_A_SIGN = "Ŀŀ";

/** Latin Extended-B and IPA Extensions, whose letters with a capital are in the table. */
const TABLE_BLOCKS = [
  [0x0180, 0x024f],
  [0x0250, 0x02af],
];

// But not these, with no one ASCII letter near them (ƛ and ɤ have a capital
// since Unicode 16, in Node and not in Python 3.12), nor the clicks. The
// glottal stop ɂ is one of SIGNS: it gives nothing.
const NO_ASCII_LETTER = "ƅƨƽƹƕȝɒɥɯʇʌʞƛɤ";
const CLICKS = "ǀǁǂǃ";

// What the key has nothing for: the signs, and the historic letters.
const CYRILLIC_SIGNS = "ъьӏҍ";
const HISTORIC = "ѡѣѥѧѩѫѭѯѱѳѵѷѹѻѽѿҁԁԃԅԇԉԋԍԏԕԗԙԟԡԣԫԭ";

const latinLetters = LATIN_BLOCKS.flatMap(([first, last]) =>
  Array.from({ length: last - first + 1 }, (_, i) => String.fromCodePoint(first + i)),
).filter(
  (ch) =>
    /^\p{L}$/u.test(ch) &&
    Array.from(ch.normalize("NFKD")).some((c) => !isCombining(c) && /^[A-Za-z]$/u.test(c)),
);

test("every letter has an ASCII key, the same in both cases", () => {
  const tableLetters = [...LATIN_LETTERS.keys(), ...CYRILLIC_LETTERS.keys()];
  assert.deepEqual([latinLetters.length, tableLetters.length], [510, 128]);
  for (const ch of [...latinLetters, ...tableLetters]) {
    const key = normalize(ch);
    assert.match(key, /^[a-z]+$/u, ch);
    assert.equal(normalize(ch.toUpperCase()), key, ch);
    assert.equal(normalize(ch.toLowerCase()), key, ch);
    assert.equal(normalize(ch.normalize("NFD")), key, ch);
    if (!WITH_A_SIGN.includes(ch)) assert.equal(normalize(`x${ch}x`), `x${key}x`, ch);
  }
});

test("every letter that an alphabet writes is kept", () => {
  for (const [first, last] of TABLE_BLOCKS) {
    for (let cp = first; cp <= last; cp++) {
      const ch = String.fromCodePoint(cp);
      const lower = ch.toLowerCase();
      if (lower === ch.toUpperCase() || NO_ASCII_LETTER.includes(lower)) continue;
      assert.match(normalize(`x${ch}x`), SIGNS.has(ch) ? /^xx$/u : /^x[a-z]+x$/u, ch);
    }
  }
  for (const ch of NO_ASCII_LETTER + CLICKS) assert.equal(normalize(`x${ch}x`), "x x", ch);
});

test("only the signs and the historic letters of Cyrillic are dropped", () => {
  const dropped = new Set();
  for (let cp = 0x0400; cp <= 0x052f; cp++) {
    const ch = String.fromCodePoint(cp);
    if (/\p{L}/u.test(ch) && normalize(`a${ch}b`) === "ab") dropped.add(ch.toLowerCase());
  }
  assert.deepEqual([...dropped].sort(), [...(CYRILLIC_SIGNS + HISTORIC)].sort());
});

test("the tables hold what nothing else folds", () => {
  for (const [ch, base] of LATIN_LETTERS) {
    assert.match(base, /^[a-z]+$/u, ch);
    assert.equal(ch.normalize("NFKD"), ch);
    assert.ok(!LATIN_2026_FOLD.has(ch), ch);
  }
  for (const [ch, base] of CYRILLIC_LETTERS) {
    assert.match(base, /^[a-z]+$/u, ch);
    assert.equal(ch.normalize("NFD"), ch);
    assert.ok(!CYRILLIC_FOLD.has(ch), ch);
    // foldCyrillic() still drops them: normalize() folds them by itself.
    assert.equal(foldCyrillic(`a${ch}b`), "ab", ch);
  }
  assert.equal(normalize("aѫb"), "ab"); // historic, as before (golden c0327)
});

// --- B: validate and İ ------------------------------------------------------------------

test("a word with a dotted capital I is not decomposed", () => {
  for (const orthography of ["latin_1995", "latin_2026"]) {
    for (const text of ["İzmir", "İ", "İSTANBUL", "İZMİR", "Antalya va İzmir", "TiKİ", "İsmaʼil"]) {
      assert.deepEqual(validate(text, orthography), [], text);
      assert.deepEqual(validateCounts(text, orthography), {}, text);
    }
  }
  // Its other findings stay, with a suggestion in NFC.
  assert.deepEqual(validate("I\u0307zmir", "latin_2026"), [[0, 2, "decomposed", "İ"]]);
  assert.deepEqual(validate("İsmo'il", "latin_1995"), [[0, 7, "mark-form", "İsmoʻil"]]);
  assert.deepEqual(validate("İsma'il", "latin_1995"), [[0, 7, "mark-form", "İsmaʼil"]]);
  assert.deepEqual(validate("İshoq", "latin_2026"), [[0, 5, "digraph", "İşoq"]]);
  assert.deepEqual(validate("İşoq", "latin_1995"), [[0, 4, "latin-2026-word", "İshoq"]]);
  assert.deepEqual(validate("\u212AİLO", "latin_2026"), [[0, 4, "decomposed", "KİLO"]]);
  assert.deepEqual(migrationReport("İzmir").check, []);
});

// --- C: Python's keys -------------------------------------------------------------------

test("the key of every letter is Python's", () => {
  const keys = Object.entries(fixture.normalize.keys);
  assert.ok(keys.length > 1000, String(keys.length));
  const misses = keys.filter(([ch, key]) => normalize(`x${ch}x`) !== key);
  assert.deepEqual(misses, []);
});

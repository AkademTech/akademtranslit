// Changes in 0.4.0: two rules from the official spelling dictionary (as
// tests/test_changes_0_4_0.py for the Python library, with the same tables).
//
// е- (electronic): a lone е before a hyphen and a letter is e in both
// directions. мавқе with the third-person possessive is mavqeyi.

import assert from "node:assert/strict";
import { test } from "node:test";

import * as lib from "../src/index.js";
import { CYRILLIC, LATIN_1995, LATIN_2026, normalize, toLatin } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { convertCyrillicWord, cyrillicWordToLatin1995, ePrefix } from "../src/rules.js";

// Python writes Cyrillic with the table of stems by default; so does the port, given it.
const convert = (text, source, target, options) => lib.convert(text, source, target, { lexicon, ...options });
const toCyrillic = (text, options) => lib.toCyrillic(text, { lexicon, ...options });

const LATIN = [LATIN_1995, LATIN_2026];

// --- е- (electronic) ----------------------------------------------------------------

const E_PREFIX_PAIRS = [
  ["е-имзо", "e-imzo"],
  ["е-мейл", "e-meyl"],
  ["е-хат", "e-xat"],
  ["е-илова", "e-ilova"],
  ["е-ижара", "e-ijara"],
  ["Е-имзо", "E-imzo"],
  ["Е-ИМЗО", "E-IMZO"],
  ["е-иловаларга", "e-ilovalarga"],
  ["е\u{2011}илова", "e\u{2011}ilova"],
  ["е\u{2010}илова", "e\u{2010}ilova"],
  ["Хат е-хат орқали", "Xat e-xat orqali"],
];

test("е-: to Latin", () => {
  for (const variant of LATIN) {
    for (const [cyrillic, latin] of E_PREFIX_PAIRS) {
      assert.equal(toLatin(cyrillic, variant), latin, cyrillic);
      assert.equal(convert(cyrillic, CYRILLIC, variant), latin, cyrillic);
    }
  }
});

test("е-: to Cyrillic", () => {
  for (const source of LATIN) {
    for (const [cyrillic, latin] of E_PREFIX_PAIRS) {
      assert.equal(toCyrillic(latin), cyrillic, latin);
      assert.equal(convert(latin, source, CYRILLIC), cyrillic, latin);
    }
  }
});

test("е-: before a word with a table word", () => {
  assert.ok(toCyrillic("e-auksion").startsWith("е-"));
  assert.equal(toLatin("е-аукцион", LATIN_1995), "e-auksion");
});

const E_PREFIX_NOT_CYRILLIC = [
  ["е", "ye"],
  ["Е", "Ye"],
  ["е, илова", "ye, ilova"],
  ["е -илова", "ye -ilova"],
  ["е–илова", "ye–ilova"],
  ["е-5", "ye-5"],
  ["е-", "ye-"],
  ["ее-илова", "yeye-ilova"],
  ["эга", "ega"],
  ["э-транзит", "e-tranzit"],
];

const E_PREFIX_NOT_LATIN = [
  ["e", "э"],
  ["ega", "эга"],
  ["eʼlon", "эълон"],
  ["e -imzo", "э -имзо"],
  ["e–imzo", "э–имзо"],
  ["e-5", "э-5"],
  ["e-", "э-"],
  ["ye-ilova", "е-илова"],
  ["ee-imzo", "ээ-имзо"],
];

test("е-: boundaries", () => {
  for (const [cyrillic, latin] of E_PREFIX_NOT_CYRILLIC) assert.equal(toLatin(cyrillic, LATIN_1995), latin, cyrillic);
  for (const [latin, cyrillic] of E_PREFIX_NOT_LATIN) assert.equal(toCyrillic(latin), cyrillic, latin);
});

test("е-: the letter is read in its own script", () => {
  assert.equal(convert("e-ilova", CYRILLIC, LATIN_1995), "e-ilova");
  assert.equal(convert("е-илова", LATIN_1995, CYRILLIC), "е-илова");
  assert.equal(convert("е-илова", CYRILLIC, CYRILLIC), "е-илова");
  assert.equal(convert("e-ilova", LATIN_1995, LATIN_2026), "e-ilova");
});

test("е-: ePrefix", () => {
  assert.ok(ePrefix("е-илова", 1) && ePrefix("e-x", 1) && ePrefix("e\u{2011}x", 1));
  assert.ok(!ePrefix("e-", 1) && !ePrefix("e-5", 1) && !ePrefix("e–x", 1) && !ePrefix("e", 1));
  assert.ok(ePrefix("e-\u{1D400}", 1));
});

test("е-: round trip, protected span, normalize", () => {
  for (const [cyrillic, latin] of E_PREFIX_PAIRS) {
    assert.equal(toCyrillic(toLatin(cyrillic, LATIN_1995)), cyrillic);
    assert.equal(toLatin(toCyrillic(latin), LATIN_1995), latin);
  }
  assert.equal(toCyrillic("https://e-ilova.uz, e-ilova"), "https://e-ilova.uz, е-илова");
  assert.equal(normalize("е-илова"), "ye ilova");
  assert.equal(normalize("e-ilova"), "e ilova");
});

// --- мавқе with the third-person possessive --------------------------------------------

const MAVQE_PAIRS = [
  ["мавқеи", "mavqeyi"],
  ["мавқеини", "mavqeyini"],
  ["мавқеига", "mavqeyiga"],
  ["мавқеидан", "mavqeyidan"],
  ["мавқеида", "mavqeyida"],
  ["Мавқеи", "Mavqeyi"],
  ["МАВҚЕИ", "MAVQEYI"],
  ["Халқаро мавқеини", "Xalqaro mavqeyini"],
];

const MAVQE_UNCHANGED = [
  ["мавқе", "mavqe"],
  ["мавқени", "mavqeni"],
  ["мавқега", "mavqega"],
  ["мавқели", "mavqeli"],
  ["мавқенинг", "mavqening"],
];

test("мавқеи: both directions", () => {
  for (const [cyrillic, latin] of MAVQE_PAIRS) {
    for (const variant of LATIN) assert.equal(toLatin(cyrillic, variant), latin, cyrillic);
    assert.equal(toCyrillic(latin), cyrillic, latin);
    for (const source of LATIN) assert.equal(convert(latin, source, CYRILLIC), cyrillic, latin);
  }
});

test("мавқе: without the possessive", () => {
  for (const [cyrillic, latin] of MAVQE_UNCHANGED) {
    assert.equal(toLatin(cyrillic, LATIN_1995), latin, cyrillic);
    assert.equal(toCyrillic(latin), cyrillic, latin);
  }
  assert.equal(toLatin("мавқейи", LATIN_1995), "mavqeyi");
  assert.equal(toCyrillic("mavqeyi"), "мавқеи");
});

test("мавқе: the other words with -yi need no rule", () => {
  for (const [cyrillic, latin] of [["парвойи", "parvoyi"], ["авзойи", "avzoyi"], ["обрўйи", "obroʻyi"]]) {
    assert.equal(toLatin(cyrillic, LATIN_1995), latin);
    assert.equal(toCyrillic(latin), cyrillic);
  }
});

test("мавқе: a whole-word rule; auto and protected", () => {
  assert.equal(convertCyrillicWord("мавқеи"), "mavqeyi");
  assert.equal(cyrillicWordToLatin1995("мавқеи"), "mavqei");
  assert.equal(normalize("мавқеи"), "mavqei");
  assert.equal(toLatin("мавқеи mavqeyi", LATIN_1995), "mavqeyi mavqeyi");
  assert.equal(toCyrillic("mavqeyi https://mavqeyi.uz"), "мавқеи https://mavqeyi.uz");
});

// Changes in 0.5.0 (as tests/test_changes_0_5_0.py for the Python library,
// with the same tables).
//
// A: a review of the table (evaluation/lexicon-review-2026-12/review.tsv)
// takes six stems out, makes two take suffixes only and adds 33; the first
// parts of compound words (prefixes.tsv) let a stem of the table be found
// after them: fotoobyektiv -> фотообъектив. B1: an Uzbek suffix after a
// token that ends in a digit or two capitals, or after a term, is converted:
// SpO2da -> SpO2да; other tokens are whole (eLearning, mmHgga), but for the
// names of a list since 0.19.0 (iPhoneni).

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import * as lib from "../src/index.js";
import { CYRILLIC, LATIN_1995, LATIN_2026, Protect, segments, toLatin } from "../src/index.js";
import { lexicon } from "../src/lexicon.js";
import { Lexicon, UZBEK_LATIN_LETTERS, foreignWord, lexiconWordToCyrillic } from "../src/rules.js";

// Python writes Cyrillic with the table of stems by default; so does the port, given it.
const convert = (text, source, target, options) => lib.convert(text, source, target, { lexicon, ...options });
const toCyrillic = (text, options) => lib.toCyrillic(text, { lexicon, ...options });
const latin2026 = (latin) => lib.convert(latin, LATIN_1995, LATIN_2026);
const capitalize = (word) => word.charAt(0).toUpperCase() + word.slice(1);

const LATIN = [LATIN_1995, LATIN_2026];

/** The rows of a TSV file of the review, after its # lines and header. */
function rows(name) {
  const text = readFileSync(new URL(`../../evaluation/lexicon-review-2026-12/${name}`, import.meta.url), "utf8");
  let header = null;
  const out = [];
  for (const line of text.split("\n")) {
    if (!line || line.startsWith("#")) continue;
    const fields = line.split("\t");
    if (header === null) header = fields;
    else out.push(Object.fromEntries(header.map((key, i) => [key, fields[i]])));
  }
  return out;
}

// --- A: the review of the table --------------------------------------------------------

const REVIEW = rows("review.tsv");
const ADDED = REVIEW.filter((row) => row.action === "add");

test("A: the review file", () => {
  assert.equal(REVIEW.length, 41);
  assert.deepEqual(
    REVIEW.filter((row) => row.action === "drop").map((row) => row.latn),
    ["tasir", "mamuriy", "taminot", "tamirlash", "qatiy", "suniy"],
  );
  assert.deepEqual(REVIEW.filter((row) => row.action === "suffixes").map((row) => row.latn), ["senti", "pult"]);
  assert.equal(ADDED.length, 33);
});

test("A: every added row", () => {
  for (const { latn, cyrl } of ADDED) {
    assert.equal(lib.convert(cyrl, CYRILLIC, LATIN_1995, { protect: false }), latn, latn);
    assert.equal(convert(latn, LATIN_1995, CYRILLIC), cyrl, latn);
    assert.equal(convert(capitalize(latn), LATIN_1995, CYRILLIC), capitalize(cyrl), latn);
    assert.equal(convert(latin2026(latn), LATIN_2026, CYRILLIC), cyrl, latn);
    assert.equal(toCyrillic(latn), cyrl, latn);
  }
});

test("A: the review in the table", () => {
  const stems = new Map(lexicon.items().map(([stem, ...rest]) => [stem, rest]));
  for (const row of REVIEW) {
    if (row.action === "drop") assert.equal(stems.has(row.latn), false, row.latn);
    else if (row.action === "suffixes") assert.equal(stems.get(row.latn)[2], true, row.latn);
    else assert.deepEqual(stems.get(row.latn), [row.cyrl, row.cyrl, false], row.latn);
  }
});

const REVIEW_WORDS = [
  ["tasir-tusur", "тасир-тусур"],
  ["mamuriy", "мамурий"],
  ["sentimental", "сентиментал"],
  ["pultopar", "пултопар"],
  ["pultlari", "пультлари"],
  ["sinkretik", "синкретик"],
  ["sink", "цинк"],
  ["sinklinallar", "синклиналлар"],
  ["sinkopa", "синкопа"],
  ["konkistadorlar", "конкистадорлар"],
  ["konkida", "конькида"],
  ["premyer-ministr", "премьер-министр"],
  ["atelye", "ателье"],
  ["felyeton", "фельетон"],
  ["oqyelka", "оқелка"],
  ["gulyetim", "гулетим"],
];

test("A: the review on words", () => {
  for (const [latin, cyrillic] of REVIEW_WORDS) {
    for (const source of LATIN) {
      const text = source === LATIN_1995 ? latin : latin2026(latin);
      assert.equal(convert(text, source, CYRILLIC), cyrillic, `${source} ${latin}`);
    }
  }
});

// --- A: the prefixes of compound words ------------------------------------------------

const COMPOUNDS = [
  ["fotoobyektiv", "фотообъектив"],
  ["kinopremyera", "кинопремьера"],
  ["avtoinspeksiya", "автоинспекция"],
  ["aerostansiya", "аэростанция"],
  ["ultrafiltr", "ультрафильтр"],
  ["teleintervyu", "телеинтервью"],
  ["Fotoobyektivlar", "Фотообъективлар"],
  ["KINOPREMYERA", "КИНОПРЕМЬЕРА"],
];

const NOT_COMPOUNDS = [
  ["telefon", "телефон"],
  ["avtobus", "автобус"],
  ["antiqa", "антиқа"],
  ["geolog", "геолог"],
  ["postda", "постда"],
  ["avtomobil", "автомобиль"],
  ["transport", "транспорт"],
  ["monopoliya", "монополия"],
  ["biologiya", "биология"],
  ["geosinklinallar", "геосинклиналлар"],
];

test("A: compounds", () => {
  for (const [latin, cyrillic] of [...COMPOUNDS, ...NOT_COMPOUNDS]) {
    for (const source of LATIN) {
      const text = source === LATIN_1995 ? latin : latin2026(latin);
      assert.equal(convert(text, source, CYRILLIC), cyrillic, `${source} ${latin}`);
    }
  }
});

test("A: the table has the prefixes of the file; a Lexicon of one's own has none", () => {
  assert.deepEqual([...lexicon.prefixes], rows("prefixes.tsv").map((row) => row.prefix));
  assert.ok(Object.isFrozen(lexicon.prefixes));
  const table = new Lexicon("obyekt объект\n");
  assert.deepEqual([...table.prefixes], []);
  assert.equal(lexiconWordToCyrillic("fotoobyektiv", table), "фотообектив");
  assert.equal(lexiconWordToCyrillic("fotoobyektiv", new Lexicon("obyekt объект\n", "", ["foto"])), "фотообъектив");
  assert.throws(() => new Lexicon("", "", "foto"), TypeError);
  assert.throws(() => new Lexicon("", "", ["foto", ""]), TypeError);
  assert.throws(() => new Lexicon("", "", ["foto", 1]), TypeError);
});

const COMPOUND_RULE = [
  ["ultra ультра\nfiltr фильтр\n", ["ultra"], "ultrafiltr", "ультрафильтр"],
  ["filtr фильтр\n", ["elektro"], "elektrofiltr", "электрофильтр"],
  ["bust бюст\n", ["avto"], "avtobust", "автобюст"],
  ["bus бусс\n", ["avto"], "avtobus", "автобус"],
  ["avtomobil автомобиль\nmobil мобил\n", ["avto"], "avtomobil", "автомобиль"],
  ["sex+ цех\n", ["mini"], "minisexlar", "миницехлар"],
  ["sex+ цех\n", ["mini"], "minisexrli", "минисехрли"],
  ["hoxlik ҳохлик\n", ["mas"], "mashoxlik", "машохлик"],
  ["hoxlik ҳохлик\n", ["ma"], "mahoxlik", "маҳохлик"],
  ["obyekt объект\n", ["foto", "fotoo"], "fotoobyekt", "фотообъект"],
  ["sink цинк\n", ["geo"], "geosinklinal", "геоцинклинал"],
  ["sink цинк\nsinklin синклин\n", ["geo"], "geosinklinal", "геосинклинал"],
];

test("A: the compound rule", () => {
  for (const [entries, prefixes, word, cyrillic] of COMPOUND_RULE) {
    assert.equal(lexiconWordToCyrillic(word, new Lexicon(entries, "test", prefixes)), cyrillic, word);
  }
});

// --- B1: a suffix after a token or a term ------------------------------------------------

// Split only where the token plainly ends: in a digit, or in two capitals.
const TOKEN_SUFFIXES = [
  ["SpO2da", "SpO2да"],
  ["SpO2dagi", "SpO2даги"],
  ["SpO2i", "SpO2и"],
  ["ChatGPTda", "ChatGPTда"],
  ["iOSda", "iOSда"],
  ["3Dda", "3Dда"],
  ["3Di", "3Dи"],
  ["B12dan", "B12дан"],
  ["COVID19ga", "COVID19га"],
  ["AkademIDning", "AkademIDнинг"],
  ["ChatGPTi", "ChatGPTи"],
  // The names of TECHNICAL_NAMES (0.12.0; whole before).
  ["GitHubda", "GitHubда"],
  ["WiFida", "WiFiда"],
  // Those of MIXED_CASE_NAMES (0.19.0; whole before).
  ["iPhoneni", "iPhoneни"],
  ["YouTubeda", "YouTubeда"],
  ["PhDga", "PhDга"],
];

// Any other token is whole, as 0.4.1 has it.
const WHOLE_TOKENS = [
  "eLearning",
  "iBanking",
  "mBanking",
  "eKundalik",
  "eTalim",
  "eSim",
  "eGovda",
  "AkademTechda",
  "pHda",
  "mmHgga",
  "WiFi",
  "HiFida",
  "IgGga",
  "HiFi",
  "HbA1c",
  "pHi",
  "SpO2'da",
  "ChatGPTDA",
  "iPhonex",
];

test("B1: a suffix after a token", () => {
  for (const [word, cyrillic] of [...TOKEN_SUFFIXES, ...WHOLE_TOKENS.map((word) => [word, word])]) {
    assert.equal(toCyrillic(word), cyrillic, word);
    assert.equal(convert(word, LATIN_1995, CYRILLIC), cyrillic, word);
    assert.equal(toLatin(word), word, word);
    assert.equal(toLatin(word, LATIN_1995), word, word);
  }
  for (const word of WHOLE_TOKENS) assert.deepEqual(segments(word), [[word, "token"]], word);
  assert.deepEqual(segments("SpO2dagi va pH"), [["SpO2", "token"], ["dagi va ", null], ["pH", "token"]]);
  assert.deepEqual(segments("3Dda"), [["3D", "token"], ["da", null]]);
  assert.deepEqual(segments("SpO2'da"), [["SpO2'da", "token"]]);
  assert.equal(toLatin("SpO2chi"), "SpO2çi");
  assert.equal(toLatin("SpO2chi", LATIN_1995), "SpO2chi");
});

// A term with its suffix is as long as the word and comes before a token.
const TERMS_OVER_TOKENS = [
  ["mmHgga", ["mmHg"], "mmHgга"],
  ["WiFida", ["WiFi"], "WiFiда"],
  ["iPhoneni", ["iPhone"], "iPhoneни"],
  ["eLearningda", ["eLearning"], "eLearningда"],
  ["AslMatnning", ["AslMatn"], "AslMatnнинг"],
  ["ChatGPTda", ["Chat"], "ChatGPTда"],
  ["AslMatn'ning", ["AslMatn"], "AslMatn'ning"],
];

test("B1: a term with its suffix wins over a token", () => {
  for (const [word, terms, cyrillic] of TERMS_OVER_TOKENS) {
    assert.equal(toCyrillic(word, { protect: new Protect({ terms }) }), cyrillic, word);
  }
  assert.deepEqual(segments("mmHgga va WiFi", new Protect({ terms: ["mmHg", "WiFi"] })), [
    ["mmHg", "term"],
    ["ga va ", null],
    ["WiFi", "term"],
  ]);
});

const TERM_SUFFIXES = [
  ["NIHSSga", [], "НИҲССга"],
  ["NIHSSga", ["NIHSS"], "NIHSSга"],
  ["AslMatnning", ["AslMatn"], "AslMatnнинг"],
  ["Facebookda", ["Facebook"], "Facebookда"],
  ["NIHSSGA", ["NIHSS"], "НИҲССГА"],
  ["NIHSSi", ["NIHSS"], "NIHSSи"],
  ["Matnlar", ["Matn"], "Matnлар"],
  ["Matnx", ["Matn"], "Матнх"],
];

test("B1: a suffix after a term", () => {
  for (const [word, terms, cyrillic] of TERM_SUFFIXES) {
    assert.equal(toCyrillic(word, { protect: new Protect({ tokens: false, terms }) }), cyrillic, word);
  }
  const nihss = new Protect({ terms: ["NIHSS"] });
  assert.deepEqual(segments("NIHSSga, NIHSS", nihss), [["NIHSS", "term"], ["ga, ", null], ["NIHSS", "term"]]);
  assert.deepEqual(segments("Matlar", new Protect({ tokens: false, terms: ["Mat", "Matl"] })), [
    ["Mat", "term"],
    ["lar", null],
  ]);
  assert.deepEqual(segments("Matlar", new Protect({ tokens: false, terms: ["Matl"] })), [["Matlar", null]]);
});

// --- B2: a Roman numeral and a suffix --------------------------------------------------------

const ROMAN_SUFFIXES = [
  ["IIIda", "IIIда"],
  ["IVga", "IVга"],
  ["XXIda", "XXIда"],
  ["XIXda", "XIXда"],
  ["XXXIXda", "XXXIXда"],
  ["IIi", "IIи"],
  ["XXI asrning IIIda", "XXI асрнинг IIIда"],
  ["XIXasrda", "ХИХасрда"],
  ["IIa", "ИИа"],
  ["XXIDA", "ХХИДА"],
  ["IIIIda", "ИИИИда"],
  ["Ida", "Ида"],
  ["I-da", "И-да"],
  ["Vga", "Вга"],
  // As 0.4.1: L, C, D or M before a suffix is a word (DXX, an abbreviation).
  ["DXXga", "ДХХга"],
  ["MXXning", "МХХнинг"],
  ["MIXda", "МИХда"],
  ["DIVga", "ДИВга"],
  ["LIda", "ЛИда"],
  ["MDga", "МДга"],
  ["MMlar", "ММлар"],
  ["LXda", "ЛХда"],
  ["XLga", "ХЛга"],
  ["XLIda", "ХЛИда"],
  ["MMXXVIdagi", "ММХХВИдаги"],
  ["CDda", "CDда"], // whole until 0.19.0
  ["XCIXda", "XCIXда"],
];

test("B2: a Roman numeral with a suffix", () => {
  for (const [latin, cyrillic] of ROMAN_SUFFIXES) {
    for (const source of [...LATIN, "auto"]) {
      const text = source === LATIN_2026 ? latin2026(latin) : latin;
      assert.equal(convert(text, source, CYRILLIC), cyrillic, `${source} ${latin}`);
    }
  }
  assert.equal(toLatin("IIIda va XXIdagi"), "IIIda va XXIdagi");
  assert.equal(toLatin("IIIda va XXIdagi", LATIN_1995), "IIIda va XXIdagi");
  assert.equal(toCyrillic("Pyotr I-da"), "Пётр I-да");
});

// --- B3: words with c or w ------------------------------------------------------------------

const FOREIGN = [
  ["Facebookda", "Facebookda", "Facebookda"],
  ["COVID-19ga", "COVID-19га", "COVID-19ga"],
  ["WHOning", "WHOнинг", "WHOning"], // whole until 0.19.0
  ["Microsoft", "Microsoft", "Microsoft"],
  ["Chicago", "Chicago", "Chicago"],
  ["show", "show", "show"],
  ["web-sayt", "web-сайт", "web-sayt"],
  ["kyc", "kyc", "kyc"],
  ["face-id", "face-ид", "face-id"],
  ["Wo'rd", "Wo'rd", "Wo'rd"],
  ["Chilonzor", "Чилонзор", "Çilonzor"],
  ["choy", "чой", "çoy"],
  ["MChJ", "МЧЖ", "MÇJ"],
];

// Any other Latin letter that Uzbek does not have keeps the word too (c0949-c0952).
const OTHER_LATIN = [
  ["Nókis", "Nókis", "Nókis"],
  ["áke", "áke", "áke"],
  ["úy", "úy", "úy"],
  ["qońır", "qońır", "qońır"],
  ["Nókisda", "Nókisda", "Nókisda"],
  ["Kóshe", "Kóshe", "Kóshe"],
  ["Straße", "Straße", "Straße"],
  ["İstanbul", "İstanbul", "İstanbul"],
  ["Ŏzbekiston", "Ŏzbekiston", "Ŏzbekiston"],
  ["Nókis-shahar", "Nókis-шаҳар", "Nókis-şahar"],
];

test("B3: the Latin letters of Uzbek", () => {
  const expected = new Set([
    ..."abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
    ..."ğöşçĞÖŞÇ",
    ..."ōǒșŌǑȘ",
  ]);
  assert.deepEqual([...UZBEK_LATIN_LETTERS].sort(), [...expected].sort());
  assert.equal(convert("Ōzbekiston Toșkent Ǒrta", LATIN_2026, CYRILLIC), "Ўзбекистон Тошкент Ўрта");
  assert.equal(convert("Özbekiston Şahar Çorak Ğalaba", LATIN_2026, CYRILLIC), "Ўзбекистон Шаҳар Чорак Ғалаба");
  for (const word of ["o'zbek", "o‘zbek", "o`zbek", "maʼno", "ma´no", "maʹno"]) assert.equal(foreignWord(word), false, word);
  for (const word of ["Nókis", "qońır", "ı", "İ", "ß", "ñ", "é", "ü", "ø", "ǵ", "ﬁ", "Ŏ"]) assert.equal(foreignWord(word), true, word);
});

test("B3: a word with c or w", () => {
  for (const [latin, cyrillic, latin2026Form] of FOREIGN) {
    assert.equal(toCyrillic(latin), cyrillic, latin);
    assert.equal(convert(latin, LATIN_1995, CYRILLIC), cyrillic, latin);
    assert.equal(toLatin(latin), latin2026Form, latin);
    assert.equal(lib.convert(latin, LATIN_1995, LATIN_2026), latin2026Form, latin);
    if (foreignWord(latin)) {
      assert.equal(lib.convert(latin, LATIN_2026, LATIN_1995), latin, latin);
      assert.equal(lib.convert(latin, LATIN_1995, LATIN_1995), latin, latin);
    }
  }
  for (const [latin, cyrillic, latin2026Form] of OTHER_LATIN) {
    assert.equal(toCyrillic(latin), cyrillic, latin);
    assert.equal(convert(latin, LATIN_1995, CYRILLIC), cyrillic, latin);
    assert.equal(convert(latin, "auto", CYRILLIC), cyrillic, latin);
    assert.equal(toLatin(latin), latin2026Form, latin);
    assert.equal(lib.convert(latin2026Form, LATIN_2026, LATIN_1995), latin, latin);
  }
  assert.equal(convert("Çicago va Microsoft", LATIN_2026, CYRILLIC), "Çicago ва Microsoft");
  assert.equal(lib.convert("Microsoft va şahar", LATIN_2026, LATIN_1995), "Microsoft va shahar");
  assert.equal(toCyrillic("Facebookda", { protect: new Protect({ terms: ["Facebook"] }) }), "Facebookда");
  assert.equal(toCyrillic("WHOning", { protect: new Protect({ terms: ["WHO"] }) }), "WHOнинг");
});

// --- B4: new Protect({ caseInsensitive }) -------------------------------------------------

test("B4: terms in any case", () => {
  const plain = new Protect({ tokens: false, terms: ["NIHSS"] });
  const anyCase = new Protect({ tokens: false, terms: ["NIHSS"], caseInsensitive: true });
  const text = "NIHSS, nihss, Nihssga, NiHsS";
  assert.equal(toCyrillic(text, { protect: plain }), "NIHSS, ниҳсс, Ниҳссга, НиҲсС");
  // Since 0.5.1 a suffix follows a term only in the term's own case: Nihssga
  // is a word and is converted (0.5.0 gave Nihssга), and aslmatnning is one
  // piece (0.5.0: aslmatn + ning).
  assert.equal(toCyrillic(text, { protect: anyCase }), "NIHSS, nihss, Ниҳссга, NiHsS");
  assert.deepEqual(segments("aslmatnning", new Protect({ terms: ["AslMatn"], caseInsensitive: true })), [
    ["aslmatnning", null],
  ]);
  assert.deepEqual(segments("AslMatnning", new Protect({ terms: ["AslMatn"], caseInsensitive: true })), [
    ["AslMatn", "term"],
    ["ning", null],
  ]);
  assert.deepEqual(segments("ЎЗБЕК ўзбек", new Protect({ terms: ["Ўзбек"], caseInsensitive: true })), [
    ["ЎЗБЕК", "term"],
    [" ", null],
    ["ўзбек", "term"],
  ]);
  assert.equal(toCyrillic("NIHSSGA", { protect: anyCase }), "НИҲССГА");
  // i, I, İ and ı are one letter, as in Python.
  assert.deepEqual(segments("BİLİM bılım", new Protect({ terms: ["bilim"], caseInsensitive: true })), [
    ["BİLİM", "term"],
    [" ", null],
    ["bılım", "term"],
  ]);
});

test("B4: caseInsensitive is a setting", () => {
  const anyCase = new Protect({ terms: ["NIHSS"], caseInsensitive: true });
  assert.equal(anyCase.caseInsensitive, true);
  assert.equal(new Protect().caseInsensitive, false);
  assert.equal(String(anyCase), 'Protect({ terms: ["NIHSS"], caseInsensitive: true })');
  assert.ok(anyCase.equals(new Protect({ terms: ["NIHSS"], caseInsensitive: 1 })));
  assert.ok(!anyCase.equals(new Protect({ terms: ["NIHSS"] })));
  assert.ok(Object.isFrozen(anyCase));
  assert.throws(() => new Protect({ case_insensitive: true }), TypeError);
});

test("B3: validate is as before on words with c or w; migrationReport follows convert", () => {
  assert.deepEqual(lib.validate("Chicago", "latin_2026"), [[0, 7, "digraph", "Çicago"]]);
  assert.deepEqual(lib.validate("show", "latin_2026"), [[0, 4, "digraph", "şow"]]);
  assert.deepEqual(lib.validate("Wo'rd", "latin_1995"), [[0, 5, "mark-form", "Woʻrd"]]);
  assert.deepEqual(lib.validate("Тошкент Wo'rd", "cyrillic", { lexicon }), [[8, 13, "latin-1995-word", "Wўрд"]]);
  const report = lib.migrationReport("show va Chicago");
  assert.equal(report.result, "show va Chicago");
  assert.equal(report.changed, 0);
});

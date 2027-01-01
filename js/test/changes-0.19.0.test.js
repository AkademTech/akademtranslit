// Changes in 0.19.0. The same as tests/test_changes_0_19_0.py, whose head
// describes the changes; the texts of tests/kept_samples.py and of
// tests/limit_samples.py are in the tables fixture, which
// changes-0.18.0.test.js reads (segments and convertDetailed of each, to the
// three orthographies).
//
// A. email, e-mail, online, offline, ID IP QR HR AI EU USA GPT SEO LED stay in
//    Latin; the suffix after capitals with c or w and after the names of a list
//    is converted: CRMga CRMга, iPhoneni iPhoneни; units: 50 Hz 50 Гц,
//    Quvvati, kVt Қуввати, кВт; altmetrika альтметрика.
// B. stems() and isForm(): qoʻshningiz is a form of qoʻshni.
// D. Known limits that are no more: I–IIIda, MIX, TermizDU, GOOGLE,
//    Botsvanaʼga, 1000 йиллик.

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  Protect,
  convert,
  foldHomoglyphs,
  normalize,
  segments,
  toAscii,
  toCyrillic,
  validate,
} from "../src/index.js";
import { isForm, stems } from "../src/forms.js";
import { lexicon } from "../src/lexicon.js";
import { numeralAbbreviation, technicalAbbreviation, unitOfMeasurement } from "../src/rules.js";
import {
  KEPT_ABBREVIATIONS,
  KEPT_WORDS,
  MIXED_CASE_NAMES,
  TECHNICAL_ABBREVIATIONS,
  UNITS,
  UNITS_BESIDE_A_NUMBER,
} from "../src/tables.js";
import { linear, readFixture } from "./support.js";

const PAIRS = [
  ["email manzili", "email манзили"],
  ["Email: info@example.uz", "Email: info@example.uz"],
  ["e-mail orqali yuboring", "e-mail орқали юборинг"],
  ["E-mail manzilingiz", "E-mail манзилингиз"],
  ["emailga javob", "emailга жавоб"],
  ["emaillar", "emailлар"],
  ["ID raqami", "ID рақами"],
  ["ID sini yozing", "ID сини ёзинг"],
  ["IDsi topilmadi", "IDси топилмади"],
  ["ID-karta", "ID-карта"],
  ["(ID)", "(ID)"],
  ["IP manzil", "IP манзил"],
  ["IP-manzilga", "IP-манзилга"],
  ["QR kod", "QR код"],
  ["QR-kodni skanerlang", "QR-кодни сканерланг"],
  ["HR boʻlimi", "HR бўлими"],
  ["AI yordamchi", "AI ёрдамчи"],
  ["AIga savol", "AIга савол"],
  ["EU mamlakatlari", "EU мамлакатлари"],
  ["USA", "USA"],
  ["SMS kod, PIN-kod, SIM karta, VIP mijoz, IT soha", "СМС код, ПИН-код, СИМ карта, ВИП мижоз, ИТ соҳа"],
  ["PR menejer, TV dasturi, NATO, FIFA, DNK, MRT", "ПР менежер, ТВ дастури, НАТО, ФИФА, ДНК, МРТ"],
  ["5 kVt, 10 kVt·soat, 3 MVt, 220 V", "5 кВт, 10 кВт·соат, 3 МВт, 220 В"],
  ["2 GHz, 50 Hz, 101 kPa, 5 kg, 60 km/soat, 20 °C", "2 ГГц, 50 Гц, 101 кПа, 5 кг, 60 км/соат, 20 °C"],
  ["altmetrika, altmetrikaning, altmetrik koʻrsatkich", "альтметрика, альтметриканинг, альтметрик кўрсаткич"],
  ["ID KARTA OLISH TARTIBI, IDNI, QR-KODNI", "ID КАРТА ОЛИШ ТАРТИБИ, IDНИ, QR-КОДНИ"],
  ["QRIM, AIDA, IPLAR, IPAK, IDORA, id, ip, Aida", "ҚРИМ, АИДА, ИПЛАР, ИПАК, ИДОРА, ид, ип, Аида"],
  ["AI-95 benzini, AI-2027", "АИ-95 бензини, AI-2027"],
  ["100 ming kVt, 200 g/kVt·soat, 50Hz, 5 kVtli", "100 минг кВт, 200 г/кВт·соат, 50Гц, 5 кВтли"],
  ["Quvvati, kVt; Bosim, MPa; Chastotasi (MHz); kVt-soat narxi", "Қуввати, кВт; Босим, МПа; Частотаси (МГц); кВт-соат нархи"],
  ["Chastotasi, Hz", "Частотаси, Гц"],
  ["iPhoneni, iPadda, YouTubedagi, WhatsAppga, TikTokka", "iPhoneни, iPadда, YouTubeдаги, WhatsAppга, TikTokка"],
  ["PhDga, Windowsda, MacBookning, OpenAIning", "PhDга, Windowsда, MacBookнинг, OpenAIнинг"],
  ["CRMga, CVni, CVsiz, CEOga, CRM-tizim, WHOning", "CRMга, CVни, CVсиз, CEOга, CRM-тизим, WHOнинг"],
  ["CVss, HTTPd, CRMs, iPhonex, SEOUL", "CVss, HTTPd, CRMs, iPhonex, СЕОУЛ"],
  ["GPTga, SEOni, LEDli, LED EKRAN", "GPTга, SEOни, LEDли, LED ЭКРАН"],
  ["online dars, Offlinega, onlayn, oflayn", "online дарс, Offlineга, онлайн, офлайн"],
];

test("A: what stays in Latin, units and altmetrika, both ways", () => {
  for (const [latin, cyrillic] of PAIRS) {
    const in2026 = convert(latin, LATIN_1995, LATIN_2026);
    for (const [source, text] of [[LATIN_1995, latin], ["auto", latin], [LATIN_2026, in2026], ["auto", in2026]]) {
      assert.equal(convert(text, source, CYRILLIC, { lexicon }), cyrillic);
    }
    for (const source of [CYRILLIC, "auto"]) {
      assert.equal(convert(cyrillic, source, LATIN_1995), latin);
      assert.equal(convert(cyrillic, source, LATIN_2026), in2026);
    }
  }
});

test("A: the tables are Python's", () => {
  const { tables } = readFixture(/^tables-.*\.json$/u);
  assert.deepEqual([...KEPT_ABBREVIATIONS], tables.KEPT_ABBREVIATIONS);
  assert.deepEqual([...KEPT_WORDS], tables.KEPT_WORDS);
  assert.deepEqual([...MIXED_CASE_NAMES], tables.MIXED_CASE_NAMES);
  assert.deepEqual([...UNITS_BESIDE_A_NUMBER], tables.UNITS_BESIDE_A_NUMBER);
  assert.deepEqual(UNITS.map((pair) => [...pair]), tables.UNITS);
  assert.ok(KEPT_ABBREVIATIONS.every((name) => !TECHNICAL_ABBREVIATIONS.includes(name)));
  for (const [unit, other] of UNITS) {
    for (const protect of [true, false]) {
      assert.equal(convert(`5 ${unit}, 5${unit}`, "auto", CYRILLIC, { protect }), `5 ${other}, 5${other}`);
      assert.equal(convert(`5 ${other}, 5${other}`, "auto", LATIN_2026, { protect }), `5 ${unit}, 5${unit}`);
    }
  }
});

test("A: the rules themselves", () => {
  assert.deepEqual(technicalAbbreviation("IDsi", LATIN_1995), ["ID", "si"]);
  assert.deepEqual(technicalAbbreviation("IDси", CYRILLIC), ["ID", "си"]);
  assert.deepEqual(technicalAbbreviation("IDNI", LATIN_1995), ["ID", "NI"]);
  assert.equal(technicalAbbreviation("IPNI", LATIN_1995), null);
  assert.deepEqual(technicalAbbreviation("e", LATIN_1995, "e-mail", 1), ["e", ""]);
  assert.equal(technicalAbbreviation("e", LATIN_1995, "e-mailov", 1), null);
  assert.deepEqual(technicalAbbreviation("mail", LATIN_1995, "mail", 4, "e-"), ["mail", ""]);
  assert.equal(technicalAbbreviation("mail", LATIN_1995, "the-mail", 8), null);
  assert.deepEqual(unitOfMeasurement("Hz", LATIN_2026, CYRILLIC, "Hz", 0, "50 "), ["Гц", ""]);
  assert.deepEqual(unitOfMeasurement("Гцда", CYRILLIC, LATIN_2026, "50Гцда", 2), ["Hz", "да"]);
  assert.equal(unitOfMeasurement("Hz", LATIN_1995, CYRILLIC, "Hz", 0), null);
  assert.equal(unitOfMeasurement("Hz", LATIN_1995, LATIN_2026, "50 Hz", 3), null);
  assert.deepEqual(unitOfMeasurement("kVt", LATIN_1995, CYRILLIC, "kVt", 0), ["кВт", ""]);
  assert.deepEqual(unitOfMeasurement("Hz", LATIN_1995, CYRILLIC, "a, Hz", 3), ["Гц", ""]);
  assert.deepEqual(unitOfMeasurement("Hz", LATIN_1995, CYRILLIC, "(Hz)", 1), ["Гц", ""]);
  // Letters after the capitals that are no suffix keep the word whole.
  assert.deepEqual(technicalAbbreviation("CRMga", LATIN_1995), ["CRM", "ga"]);
  assert.equal(technicalAbbreviation("CVss", LATIN_1995), null);
  assert.deepEqual(technicalAbbreviation("HTTPda", LATIN_1995), ["HTTP", "da"]);
  assert.deepEqual(technicalAbbreviation("HTTPd", LATIN_1995), ["HTTPd", ""]);
  assert.deepEqual(technicalAbbreviation("iPhoneni", LATIN_1995), ["iPhone", "ni"]);
  assert.equal(technicalAbbreviation("iPhonex", LATIN_1995), null);
  assert.equal(convert("PDFlashtirish", LATIN_2026, CYRILLIC), "PDFласҳтирисҳ");
});

test("A: the mark between a name and its suffix", () => {
  for (const [latin, cyrillic] of [
    ["iPhoneʼga, Windows'da, GitHub’ni, CRMʼga, CEO'ning", "iPhoneга, Windowsда, GitHubни, CRMга, CEOнинг"],
    ["PDFʼda, SEOʼni, IDʼni", "PDFʼда, SEOʼни, IDʼни"],
    ["iphone, Youtube, IPHONE", "ипҳоне, Ёутубе, ИПҲОНЕ"],
  ]) {
    for (const source of [LATIN_1995, LATIN_2026, "auto"]) {
      assert.equal(convert(latin, source, CYRILLIC, { lexicon }), cyrillic);
    }
  }
});

test("A: what else reads the lists, and the search keys", () => {
  assert.deepEqual(segments("5 kVt, kVt, 50Hz, (Hz)"), [["5 kVt, kVt, 50Hz, (Hz)", null]]);
  assert.deepEqual(segments("5 kVtmetr"), [["5 ", null], ["kVtmetr", "token"]]);
  assert.deepEqual(segments("iPhoneni, iPhone'ga, iPhonex"), [
    ["iPhone", "token"],
    ["ni, iPhone'ga, ", null],
    ["iPhonex", "token"],
  ]);
  assert.equal(toCyrillic("5 kVt", { protect: new Protect({ terms: ["kVt"] }) }), "5 kVt");
  const text = "IDси, emailга, e-mail, 50 Гц";
  assert.deepEqual(validate(text, CYRILLIC), []);
  assert.equal(foldHomoglyphs(text), text);
  assert.deepEqual(validate("50 Гц", LATIN_2026), [[3, 5, "cyrillic-word", "Hz"]]);
  assert.equal(toAscii("50 Гц, IDси"), "50 Hz, IDsi");
  // A name and its suffix in two alphabets are no mistake of typing, and keep their letters.
  for (const [given, latin] of [["CRMга", "CRMga"], ["iPhoneга", "iPhonega"], ["CEOнинг", "CEOning"], ["SEOнинг", "SEOning"]]) {
    assert.deepEqual(validate(given, CYRILLIC), []);
    assert.deepEqual(validate(given, LATIN_1995), [[0, given.length, "cyrillic-word", latin]]);
    assert.equal(foldHomoglyphs(given), given);
    assert.equal(convert(given, "auto", LATIN_2026, { fold: true }), latin);
  }
  // From Latin to Latin the mark is written as after any word.
  for (const target of [LATIN_1995, LATIN_2026]) {
    assert.equal(convert("iPhone'da, CRM’da, WhatsAppʻda, PDF'da", LATIN_1995, target), "iPhoneʼda, CRMʼda, WhatsAppʼda, PDFʼda");
  }
  assert.equal(toCyrillic("iPhone, iPhoneni, CRMga", { protect: false }), "iPhone, iPhoneни, CRMга");
  for (const [given, key] of [["50 Гц", "50 gs"], ["50 Hz", "50 hz"], ["email, ID", "email id"], ["5 кВт", "5 kvt"], ["CRMga", "crmga"], ["Частота, Гц", "chastota gs"]]) {
    assert.equal(normalize(given), key);
  }
});

/** The forms of a stem: paradigm() of tests/form_samples.py. */
function paradigm(stem) {
  const kept = ["bank", "park", "blok", "huquq", "ittifoq", "axloq"];
  const owned = (word) => {
    const last = word.at(-1);
    if ("aeiou".includes(last)) return ["", "m", "ng", "si", "miz", "ngiz"].map((end) => word + end);
    const soft = "kq".includes(last) && !kept.includes(word) && word.match(/[aeiou]/gu).length > 1;
    const head = soft ? word.slice(0, -1) + (last === "k" ? "g" : "gʻ") : word;
    return [word, ...["im", "ing", "i", "imiz", "ingiz"].map((end) => head + end)];
  };
  const cases = (word) => ["", "ni", "ning", { k: "ka", q: "qa" }[word.at(-1)] ?? "ga", "da", "dan"].map((end) => word + end);
  return [stem, `${stem}lar`].flatMap(owned).flatMap(cases);
}

test("B: each form of 200 stems that end as a suffix does gives its stem back", () => {
  const all = readFixture(/^forms-.*\.json$/u).stems;
  const words = new Set(all);
  assert.ok(all.length >= 200);
  for (const stem of all) {
    const forms = paradigm(stem);
    assert.equal(forms.length, 72);
    assert.deepEqual(forms.filter((form) => !isForm(form, stem) || !stems(form, words).includes(stem)), [], stem);
  }
});

test("B: a word in -ni before -ng", () => {
  const words = new Set(["qoʻshni", "qoʻsh", "kitob", "kitobni", "kun", "kuni"]);
  for (const form of ["qoʻshningiz", "qoʻshningizdan", "qoʻshningni", "qoʻshningga", "Қўшнингизга", "qoʻshningiz-chi"]) {
    assert.deepEqual(stems(form, words), ["qoʻshni"], form);
  }
  for (const [form, found] of [["qoʻshning", "qoʻsh"], ["kitobning", "kitob"], ["kitobningdir", "kitob"], ["kuningiz", "kun"], ["kuningda", "kun"]]) {
    assert.deepEqual(stems(form, words), [found], form);
  }
  assert.deepEqual(stems("qoʻshning", new Set(["qoʻshni"])), ["qoʻshni"]);
  assert.deepEqual(stems("qoʻshning", new Set(["qoʻshning", "qoʻshni"])), ["qoʻshning"]);
  assert.deepEqual(stems("qoʻshningiz", new Set(["qoʻshningiz", "qoʻshni"])), ["qoʻshningiz", "qoʻshni"]);
  assert.deepEqual(stems("NIngiz", new Set(["ni"])), ["ni"]);
});

test("D: known limits that are no more", async () => {
  const toLatin1995 = (text) => convert(text, "auto", LATIN_1995);
  for (const [latin, cyrillic] of [
    ["I–IIIda, I va IIda, I, IIda", "I–IIIда, I ва IIда, I, IIда"],
    ["I–Vda, V harfi, V va X harflari", "И–Вда, В ҳарфи, В ва Х ҳарфлари"],
    ["TEMIR MIX, MIX va DIV", "ТЕМИР МИХ, МИХ ва ДИВ"],
    ["MIX yil, DIV bob, MVIII–MIX", "MIX йил, DIV боб, MVIII–MIX"],
    ["TermizDU, QarshiDUda, AndijonDU", "ТермизДУ, ҚаршиДУда, АндижонДУ"],
    ["AndijonDTU, ToshKent, StackedUp, ToshDU'ga", "AndijonDTU, ToshKent, StackedUp, ToshDU'ga"],
    ["GOOGLE, GOOGLEDA, GOOGLEda", "GOOGLE, GOOGLEДА, GOOGLEда"],
    ["WI-FI VA WI-FIDA, GITHUBDAN", "WI-FI ВА WI-FIДА, GITHUBДАН"],
    ["google, BINGO, ZOOMER, TELEGRAM", "гоогле, БИНГО, ЗООМЕР, ТЕЛЕГРАМ"],
    ["Botsvanaʼga, Botsvana'da, BOTSVANAʼGA", "Ботсванага, Ботсванада, БОТСВАНАГА"],
    ["Marselʼga, San-Tome va Prinsipiʼda", "Марселга, Сан-Томе ва Принсипида"],
    ["Toshkentʼga, Botsvanaʼxx", "Тошкентъга, Боцванаъхх"],
  ]) {
    assert.equal(toCyrillic(latin, { lexicon }), cyrillic);
    assert.equal(toCyrillic(cyrillic, { lexicon }), cyrillic);
  }
  for (const [cyrillic, latin] of [
    ["1000 йиллик тарих, 2000 йиллиги", "1000 yillik tarix, 2000 yilligi"],
    ["2000 йил аввал, 1500\u00a0йил олдин", "2000 yil avval, 1500\u00a0yil oldin"],
    ["2000 ЙИЛ МУҚАДДАМ, 1000 йил илгари.", "2000 YIL MUQADDAM, 1000 yil ilgari."],
    ["2024 йил аввалида, 2000 йил давомида", "2024-yil avvalida, 2000-yil davomida"],
  ]) {
    assert.equal(toLatin1995(cyrillic), latin);
    assert.equal(toCyrillic(latin), cyrillic);
  }
  assert.deepEqual(technicalAbbreviation("GOOGLEDA", LATIN_1995), ["GOOGLE", "DA"]);
  assert.equal(technicalAbbreviation("FI", LATIN_1995, "Wi-FI", 5), null);
  assert.equal(numeralAbbreviation("MIX"), true);
  assert.equal(numeralAbbreviation("MIX", "йил"), false);
  for (const piece of ["I–", "I va ", "IIda–", "Botsvana'", "GOOGLE"]) {
    await linear((n) => piece.repeat(Math.ceil(n / piece.length)).slice(0, n), (text) => toCyrillic(text, { lexicon }), 20_000);
  }
});

test("A: in linear time", async () => {
  const pieces = ["5 kVt ", "kVt", "e-mail", "e-", "IDni", "5 mlrd. ", "kVt/", "ID'", "Hz5"];
  pieces.push("iPhone", "iPhoneʼ", "iPhoneni ", "CRMga", "CRM'", "CRM", "(Hz) ", ", Hz", "onlineda ", "CVdagi");
  for (const piece of pieces) {
    await linear((n) => piece.repeat(Math.ceil(n / piece.length)).slice(0, n), (text) => toCyrillic(text), 40_000);
  }
});

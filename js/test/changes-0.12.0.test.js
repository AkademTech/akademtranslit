// Changes in 0.12.0. The same tables as tests/test_changes_0_12_0.py, whose
// head describes the changes.
//
// B. TECHNICAL_ABBREVIATIONS stay in Latin in Cyrillic text (PDFga -> PDFга);
//    englishSpans finds names with no function word (NAME_WORDS). The golden
//    fields and the fixtures compare both with Python's.
//
// stems and isForm (akademtranslit/forms) have a test file of their own,
// forms.test.js, and the documents documents.test.js.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  convert,
  convertDetailed,
  englishSpans,
  normalize,
  toCyrillic,
  toLatin,
} from "../src/index.js";
import * as english from "../src/english.js";
import { lexicon } from "../src/lexicon.js";
import { technicalAbbreviation } from "../src/rules.js";
import { TECHNICAL_ABBREVIATIONS } from "../src/tables.js";

const LIST = (
  "PDF DOC DOCX XLS XLSX PPT PPTX ODT ODS ODP RTF CSV XML HTML XHTML CSS JSON YAML SQL PHP HTTP HTTPS FTP SFTP SSH SSL TLS TCP UDP DNS URL URI API SDK " +
  "USB HDMI VGA CPU GPU RAM ROM SSD HDD BIOS PNG JPG JPEG GIF SVG TIFF BMP WEBP AVI MKV WAV MP3 MP4 ZIP RAR EPUB ISBN ISSN DOI ORCID GPS GSM LTE VPN NFC RFID IMEI IBAN SWIFT"
).split(" ");

// [Latin, Cyrillic], read from latin_1995, latin_2026 and "auto" (ABBREVIATIONS).
const ABBREVIATIONS = [
  ["PDF", "PDF"],
  ["PDFga", "PDFга"],
  ["PDF-fayl", "PDF-файл"],
  ["USB-kabel", "USB-кабель"],
  ["Bu PDF fayli.", "Бу PDF файли."],
  ["(PDF, HTML/CSS)", "(PDF, HTML/CSS)"],
  ["HTMLlarning, URLdagi, APIsiz, GPSni", "HTMLларнинг, URLдаги, APIсиз, GPSни"],
  ["DOCXga, CSVda, WEBPni", "DOCXга, CSVда, WEBPни"],
  ["DOCda, XLSXda, PPTXda, HTTPSda, XHTMLda", "DOCда, XLSXда, PPTXда, HTTPSда, XHTMLда"],
  ["PDFlashtirish, APIchi", "PDFлаштириш, APIчи"],
  ["APIs, URLs", "APIs, URLs"],
  ["PDFé, PDFcalc", "PDFé, PDFcalc"],
  ["PDFLARGA, USBDA", "PDFЛАРГА, USBДА"],
  ["PDFFAYL, PDFFayl", "ПДФФАЙЛ, ПДФФайл"],
  ["ROMLAR, RAMI, RAMAZON", "РОМЛАР, РАМИ, РАМАЗОН"],
  ["ROMda, RAMning", "ROMда, RAMнинг"],
  ["PDF'ga, PNG’ga, DOCXʼni", "PDFʼга, PNGʻга, DOCXʼни"],
  ["«PDF», 'PNG', ‘JPG’", "«PDF», 'PNG', ‘JPG’"],
  ["MP3ga, MP4-fayl", "MP3га, MP4-файл"],
  ["HTML5da", "HTML5да"],
  ["pdf, Pdf, Html, usbga", "пдф, Пдф, Ҳтмл, усбга"],
  ["SMS SIM ATM POS ISO LED QR IP IT TV ID PIN", "СМС СИМ АТМ ПОС ИСО ЛЕД ҚР ИП ИТ ТВ ИД ПИН"],
  ["MCHJ, BMT, OTMda", "МЧЖ, БМТ, ОТМда"],
  ["XPDF, PDFX", "ХПДФ, ПДФХ"],
];

// [text, the passages found] (NAMES).
const NAMES = [
  ["Limited Liability Company", ["Limited Liability Company"]],
  ["LIMITED LIABILITY COMPANY", ["LIMITED LIABILITY COMPANY"]],
  ["Union of Teachers", ["Union of Teachers"]],
  ["Tashkent State University", ["Tashkent State University"]],
  ["World Trade Organization", ["World Trade Organization"]],
  ["Ministry of Culture. Tashkent State University.", ["Ministry of Culture.", "Tashkent State University."]],
  ["Annual report", ["Annual report"]],
  ["Contract No. 12", ["Contract No. 12"]],
  ["Annual meeting", []],
  ["World Bank", []],
  ["Microsoft Office 2019", []],
  ["Jahon banki (Annual report) kredit ajratdi.", []],
  ["12 Garden Street", ["12 Garden Street"]],
  ["Garden Street", []],
  ["Bobur Street, 12, Andijon", ["Bobur Street, 12, Andijon"]],
  ["P.O. Box 77, Hill Town, New Province", ["P.O. Box 77, Hill Town, New Province"]],
  ["Office 14, 3rd floor, Hill Building", ["Office 14, 3rd floor, Hill Building"]],
  ["Agreement on mutual cooperation", ["Agreement on mutual cooperation"]],
  ["International Trade Center ochiq", []],
  ["International katta zamonaviy Trade Center", []],
  ["Yangi Trade Center", []],
  ["Samarqand Trade Center", []],
  ["Trade Center binosi", []],
  ["TRADE CENTER BINOSI", []],
  ["Trade Center va Business Center", []],
  ["Kompaniya nomi [Limited Liability Company] toʻliq yozilsin.", ["Limited Liability Company"]],
  ["Компания номи «Limited Liability Company» тўлиқ ёзилсин.", ["Limited Liability Company"]],
  ["Xat (12 Garden Street) manziliga yuborildi.", ["12 Garden Street"]],
  ["Limited Liability Company \"Bahor\"", ["Limited Liability Company \"Bahor\""]],
  ["Limited Liability Company «Yoz yogʻdusi»", ["Limited Liability Company «"]],
  ["Биз Limited Liability Company билан ишладик.", []],
  ["Biz Limited Liability Company bilan ishladik.", []],
  ["This was in the city. Annual report. Results. They were in the house.", ["This was in the city.", "Annual report.", "Results.", "They were in the house."]],
  ["Annual report. Toshkent. Annual report.", ["Annual report.", "Annual report."]],
];

const cyrillic = (text, options = {}) => toCyrillic(text, { lexicon, ...options });

test("B: the list of technical abbreviations", () => {
  assert.deepEqual([...TECHNICAL_ABBREVIATIONS].sort(), [...LIST].sort());
  assert.equal(new Set(LIST).size, 73);
});

test("B: an abbreviation stays in Cyrillic, its suffix is converted", () => {
  for (const [latin, expected] of ABBREVIATIONS) {
    assert.equal(cyrillic(latin), expected);
    assert.equal(convert(latin, LATIN_1995, CYRILLIC, { lexicon }), expected);
    if (!/[cs]h/u.test(latin)) assert.equal(convert(latin, LATIN_2026, CYRILLIC, { lexicon }), expected);
    assert.equal(cyrillic(expected), expected);
    assert.equal(normalize(expected), normalize(latin));
  }
});

test("B: each abbreviation, with and without protection", () => {
  for (const name of LIST) {
    for (const source of [LATIN_1995, LATIN_2026, "auto"]) {
      for (const protect of [true, false]) {
        assert.equal(convert(name, source, CYRILLIC, { protect }), name);
        assert.equal(convert(`${name}ga`, source, CYRILLIC, { protect }), `${name}га`);
        assert.equal(convert(`${name}-fayl`, source, CYRILLIC, { protect }), `${name}-файл`);
      }
    }
    assert.equal(toLatin(`${name}га`, LATIN_1995), `${name}ga`);
  }
  assert.equal(convert("PDFgaça, PDFÇI", LATIN_2026, CYRILLIC), "PDFгача, PDFЧИ");
});

test("B: between the two Latin orthographies nothing is kept", () => {
  assert.equal(convert("SSH", LATIN_1995, LATIN_2026), "SŞ");
  assert.equal(convert("PDF'ga", LATIN_1995, LATIN_2026), "PDFʼga");
});

test("B: the record of an abbreviation", () => {
  const [word] = convertDetailed("PDFga yuklang", "auto", CYRILLIC);
  assert.deepEqual([word.source, word.result, word.confidence, [...word.reasons]], ["PDFga", "PDFга", "certain", []]);
});

test("B: technicalAbbreviation", () => {
  assert.deepEqual(technicalAbbreviation("PDF", LATIN_1995), ["PDF", ""]);
  assert.deepEqual(technicalAbbreviation("PNG'ga", LATIN_1995), ["PNGʻ", "ga"]);
  assert.deepEqual(technicalAbbreviation("URLs", LATIN_1995), ["URLs", ""]);
  assert.deepEqual(technicalAbbreviation("MP", LATIN_1995, "MP3", 2), ["MP", ""]);
  for (const [word, text] of [["MP", "MP5"], ["MP", "MP34"], ["MP", "MP"], ["aMP", "aMP3"], ["PDFX", ""], ["pdf", ""], ["ROMI", ""]]) {
    assert.equal(technicalAbbreviation(word, LATIN_1995, text, word.length), null, word);
  }
});

test("B: names in englishSpans", () => {
  for (const [text, expected] of NAMES) {
    const letters = Array.from(text);
    assert.deepEqual(englishSpans(text).map(([a, b]) => letters.slice(a, b).join("")), expected, text);
  }
  assert.equal(english.NAME_WORDS.length, 150);
  assert.equal(
    cyrillic("Limited Liability Company\nMasʼuliyati cheklangan jamiyat", { skipEnglish: true }),
    "Limited Liability Company\nМасъулияти чекланган жамият",
  );
});

test("B: the closed set of evaluation/english-2026-12", () => {
  const file = new URL("../../evaluation/english-2026-12/holdout.tsv", import.meta.url);
  const rows = readFileSync(file, "utf8").split("\n").filter((line) => line && !line.startsWith("#")).slice(1);
  const counts = { en: 0, found: 0, whole: 0, uz: 0, false: 0 };
  for (const row of rows) {
    const [, kind, text] = row.split("\t");
    const spans = englishSpans(text);
    counts[kind] += 1;
    if (spans.length) counts[kind === "en" ? "found" : "false"] += 1;
    if (kind === "en" && spans.length === 1 && spans[0][0] === 0 && spans[0][1] === text.length) counts.whole += 1;
  }
  assert.deepEqual(counts, { en: 50, found: 41, whole: 38, uz: 30, false: 0 });
});

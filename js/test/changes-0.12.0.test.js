// Changes in 0.12.0. The same tables as tests/test_changes_0_12_0.py, whose
// head describes the changes.
//
// B. TECHNICAL_ABBREVIATIONS and TECHNICAL_NAMES stay as they are in every
//    direction, the suffix after one is converted (PDFga -> PDFга), and
//    foldHomoglyphs and validate read the two parts; englishSpans finds names
//    with no function word (NAME_WORDS). The golden fields and the fixtures
//    compare all with Python's.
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
  VERSION,
  convert,
  convertDetailed,
  englishSpans,
  foldHomoglyphs,
  homoglyphSpans,
  migrationReport,
  normalize,
  segments,
  toAscii,
  toCyrillic,
  toLatin,
  validate,
} from "../src/index.js";
import * as english from "../src/english.js";
import { lexicon } from "../src/lexicon.js";
import { keptAndSuffix, technicalAbbreviation } from "../src/rules.js";
import { TECHNICAL_ABBREVIATIONS, TECHNICAL_NAMES } from "../src/tables.js";
import { linear } from "./support.js";

const LIST = (
  "PDF DOC DOCX XLS XLSX PPT PPTX ODT ODS ODP RTF CSV XML HTML XHTML CSS JSON YAML SQL PHP HTTP HTTPS FTP SFTP SSH SSL TLS TCP UDP DNS URL URI API SDK " +
  "USB HDMI VGA CPU GPU RAM ROM SSD HDD BIOS PNG JPG JPEG GIF SVG TIFF BMP WEBP AVI MKV WAV MP3 MP4 ZIP RAR EPUB ISBN ISSN DOI ORCID GPS GSM LTE VPN NFC RFID IMEI IBAN SWIFT " +
  "BYD" // 0.16.0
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
  ["SMS SIM ATM POS ISO LED QR IP IT TV ID PIN", "СМС СИМ АТМ ПОС ИСО LED QR IP ИТ ТВ ID ПИН"], // LED, QR, IP, ID: 0.19.0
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
  assert.equal(new Set(LIST).size, 74);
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

const KEPT_NAMES = "Wi-Fi WiFi Bluetooth Google Gmail Yahoo Skype Zoom GitHub LinkedIn Apple Adobe Bing".split(" ");

// [Latin, Cyrillic] (NAMES_AND_PARTS).
const NAMES_AND_PARTS = [
  ["Wi-Fi, Wi-Fida, Wi‑Fi", "Wi-Fi, Wi-Fiда, Wi‑Fi"],
  ["WiFining, GitHubga, LinkedInda", "WiFiнинг, GitHubга, LinkedInда"],
  ["Googleda, Google’ning, Google-disk", "Googleда, Googleʼнинг, Google-диск"],
  ["Zoomlardagi, Skypeni", "Zoomлардаги, Skypeни"],
  // All in capitals it is the name since 0.19.0.
  ["google, GOOGLE, wi-fi, WI-FI, Fi, Fi-fi", "гоогле, GOOGLE, wi-фи, WI-FI, Фи, Фи-фи"],
  ["Bingo, Zoomer, Applet, Adobes", "Бинго, Зоомер, Апплет, Адобес"],
  ["Telegram, Instagram, Telegramda", "Телеграм, Инстаграм, Телеграмда"],
  ["TCP/IP, PDF/A, PDF/X, USB-A", "TCP/IP, PDF/A, PDF/X, USB-A"],
  ["TCP/IPda, TCP/IP’ning, TCP/IP-manzil", "TCP/IPда, TCP/IPʼнинг, TCP/IP-манзил"],
  ["TCP‐IP, TCP‑IP", "TCP‐IP, TCP‑IP"],
  ["PDF-fayl, PDF-Ali, PDF/a, PDF/Ada", "PDF-файл, PDF-Али, PDF/а, PDF/Ада"],
  ["GPS/GLONASS, HTML/IT-PARK", "GPS/ГЛОНАСС, HTML/IT-ПАРК"],
  ["TCP/IP/IT, HTML/PDF/IT", "TCP/IP/ИТ, HTML/PDF/IT"],
  ["ISO/IT, XPDF/A, PDFga/IT, 5PDF/A", "ИСО/ИТ, ХПДФ/А, PDFга/ИТ, 5PDF/А"],
  ["PDF / A, PDF — A, PDF.A, PDF_A", "PDF / А, PDF — А, PDF.А, PDF_А"],
  ["MP3/AVA, MP4-AVAda", "MP3/AVA, MP4-AVAда"],
  ["PDF-FAYL, PDF-FAYLLAR", "PDF-FAYL, PDF-ФАЙЛЛАР"],
];

test("B: names and the part beside an abbreviation", () => {
  assert.deepEqual([...TECHNICAL_NAMES], KEPT_NAMES);
  for (const [latin, expected] of NAMES_AND_PARTS) {
    const canonical = latin.replaceAll("’", "ʼ");
    for (const protect of [true, false]) {
      assert.equal(cyrillic(latin, { protect }), expected);
      assert.equal(cyrillic(expected, { protect }), expected);
      for (const source of [LATIN_1995, LATIN_2026]) {
        assert.equal(convert(latin, source, CYRILLIC, { lexicon, protect }), expected);
        for (const target of [LATIN_1995, LATIN_2026]) assert.equal(convert(latin, source, target, { protect }), canonical);
      }
      for (const variant of [LATIN_1995, LATIN_2026]) assert.equal(toLatin(expected, variant, { protect }), canonical);
    }
  }
});

test("B: every direction keeps a name", () => {
  const suffixes = [["", ""], ["da", "да"], ["ning", "нинг"], ["larimiz", "ларимиз"], ["ni", "ни"]];
  for (const name of [...LIST, ...KEPT_NAMES]) {
    for (const [a, b] of suffixes) {
      const [latin, expected] = [name + a, name + b];
      for (const protect of [true, false]) {
        for (const fold of [true, false]) {
          for (const [source, text] of [[LATIN_1995, latin], [LATIN_2026, latin], [CYRILLIC, expected], ["auto", latin], ["auto", expected]]) {
            for (const [target, result] of [[LATIN_1995, latin], [LATIN_2026, latin], [CYRILLIC, expected]]) {
              assert.equal(convert(text, source, target, { lexicon, protect, fold }), result, `${text} ${source} ${target}`);
            }
          }
        }
        assert.deepEqual(validate(latin, LATIN_1995, { lexicon, protect }), [], latin);
        assert.deepEqual(validate(latin, LATIN_2026, { lexicon, protect }), [], latin);
        assert.deepEqual(validate(expected, CYRILLIC, { lexicon, protect }), [], expected);
      }
      const report = migrationReport(latin);
      assert.deepEqual([report.result, report.changed, report.round_trip, report.check], [latin, 0, true, []]);
      assert.equal(foldHomoglyphs(expected), expected);
      assert.equal(foldHomoglyphs(latin), latin);
    }
  }
});

test("B: SSH, the one that has the letters of a digraph", () => {
  assert.equal(convert("SSH orqali ulanish", LATIN_1995, LATIN_2026), "SSH orqali ulaniş");
  assert.equal(convert("SSH orqali ulaniş", LATIN_2026, LATIN_1995), "SSH orqali ulanish");
  assert.equal(toLatin("SSHНИНГ, SSHдаги"), "SSHNING, SSHdagi");
  assert.equal(cyrillic("SSHga"), "SSHга");
  assert.deepEqual(validate("SSH va SSHNING", LATIN_2026), []);
  assert.equal(convert("SSHchi, PDFgʻa", LATIN_1995, LATIN_2026), "SSHçi, PDFğa");
  assert.equal(convert("PDF'ga, PNG'ga", LATIN_1995, LATIN_2026), "PDFʼga, PNGʼga");
});

// [text, folded] (FOLDED); а U+0430, Р U+0420, С U+0421 and a U+0061 by number.
const FOLDED = [
  ["PPTнинг, CSSга, PHPда, TCPни, APIлар, BMPдан, SSHНИНГ"],
  ["Googleнинг, Wi-Fiда, TCP/IPнинг, MP3да"],
  ["XXнинг, IIIда, XIXдаги"],
  ["PDFl\u0430r", "PDFlar"],
  ["PDFg\u0430", "PDFga"],
  ["PDFларг\u0061", "PDFларга"],
  ["\u0420DF", "PDF"],
  ["T\u0421P/IPларг\u0061", "TCP/IPларга"],
  ["ACМЕ"],
  ["XМда", "ХМда"],
];

test("B: folding reads the kept part and the suffix", () => {
  for (const [text, folded = text] of FOLDED) {
    assert.equal(foldHomoglyphs(text), folded);
    assert.equal(foldHomoglyphs(folded), folded);
    assert.equal(homoglyphSpans(text).length === 0, text === folded, text);
  }
  assert.equal(convert("MP3/ABнинг", "auto", LATIN_1995, { fold: true }), "MP3/ABning");
});

// [text, orthography, the findings] (VALIDATED).
const VALIDATED = [
  ["PDFга", CYRILLIC, []],
  ["PDFга", LATIN_1995, [[0, 5, "cyrillic-word", "PDFga"]]],
  ["PDFга", LATIN_2026, [[0, 5, "cyrillic-word", "PDFga"]]],
  ["PPTнинг", LATIN_2026, [[0, 7, "cyrillic-word", "PPTning"]]],
  ["XXIда, Googleга, TCP/IPнинг", CYRILLIC, []],
  ["XXIда", LATIN_2026, [[0, 5, "cyrillic-word", "XXIda"]]],
  ["TCP/IPнинг", LATIN_1995, [[4, 10, "cyrillic-word", "IPning"]]],
  ["PDFgʻa", CYRILLIC, [[0, 6, "latin-1995-word", "PDFға"]]],
  ["PDFğa", LATIN_1995, [[0, 5, "latin-2026-word", "PDFgʻa"]]],
  ["PDFchi", LATIN_2026, [[0, 6, "digraph", "PDFçi"]]],
  ["PDF'ga", LATIN_1995, [[0, 6, "mark-form", "PDFʼga"]]],
  ["PNGʻga", LATIN_1995, []],
  ["PNGʻga", LATIN_2026, [[0, 6, "wrong-mark", "PNGʼga"]]],
  ["PNGʼга", CYRILLIC, []],
  ["PDFg\u0430", CYRILLIC, [[0, 5, "mixed-script", "PDFga"]]],
  ["PDFла\u0070", CYRILLIC, [[0, 6, "mixed-script", "PDFлар"]]],
  ["PDFларGa", CYRILLIC, [[0, 8, "mixed-script", null]]],
  ["ACМЕ", CYRILLIC, [[0, 4, "mixed-script", null]]],
];

test("B: validate checks only the suffix", () => {
  for (const [text, orthography, findings] of VALIDATED) {
    const found = validate(text, orthography, { lexicon });
    assert.deepEqual(found.map((finding) => [...finding]), findings, text);
  }
});

test("B: a run of suffixes takes linear time", async () => {
  // chilik was read as itself and as chi + lik: n of them in 2 ** n ways.
  const both = (text) => {
    cyrillic(text);
    validate(text, CYRILLIC, { lexicon });
  };
  for (const word of ["XXI", "SpO2", "Google", "TCP/IP", "obyekt", "PDF"]) {
    await linear((n) => word + "chilik".repeat(n) + "x", both, 1_000);
  }
});

test("a network path is protected", () => {
  for (const [text, path] of [
    ["\\\\SERVER\\Papka\\fayl", "\\\\SERVER\\Papka\\fayl"],
    ["Fayl «\\\\hisob-server.ichki\\Umumiy$\\shahar.docx», shu", "\\\\hisob-server.ichki\\Umumiy$\\shahar.docx"],
    ["(\\\\?\\C:\\shahar).", "\\\\?\\C:\\shahar"],
  ]) {
    assert.deepEqual(segments(text).filter(([, kind]) => kind), [[path, "path"]], text);
  }
  for (const text of ["\\\\", "\\Papka\\fayl", "\\\\SERVER", "\\\\SERVER\\", "\\\\ SERVER\\Papka", "a\\\\SERVER\\Papka", "\\\\\\Papka"]) {
    assert.deepEqual(segments(text), [[text, null]], text);
  }
});

test("toAscii: every letter of the blocks of the tables is Python's", () => {
  const name = `./fixtures/tables-${VERSION}.json`;
  const { ascii } = JSON.parse(readFileSync(new URL(name, import.meta.url), "utf8")).normalize;
  const letters = Object.entries(ascii);
  assert.ok(letters.length > 1000, String(letters.length));
  assert.deepEqual(letters.filter(([ch, [small, capital]]) => toAscii(`b${ch}b`) !== small || toAscii(`B${ch}B`) !== capital), []);
});

test("toAscii: a letter Uzbek does not have", () => {
  for (const [text, expected] of [
    ["Нөкис", "Nokis"],
    ["Үргенч", "Urgench"],
    ["ҮРГЕНЧ", "URGENCH"],
    ["Әжинияз, Жаңалық", "Ajiniyaz, Janaliq"],
    ["Чӑваш, Соьлжа-ГӀала", "Chavash, Solja-Gala"],
    ["Łódź, Straße, Ağrı, Ørsted", "Lodz, Strasse, Agri, Orsted"],
    ["Љубљана, ЉУБЉАНА, Њ", "Ljubljana, LJUBLJANA, Nj"],
    ["Æsir, ÆSIR, ǼSIR, ẞ", "Aesir, AESIR, AESIR, Ss"],
    ["https://kun.uz/янгилик", "https://kun.uz/yangilik"],
    ["Qurʾān, ʿAlī, Qurʔān", "Quran, Ali, Quran"],
    ["Ѣ, Ελλάδα, 日本, ǀ, ѷ", "?, ??????, ??, ?, ?"],
    ["«№ 5» — 2026 °C ☎", "No 5  2026 C "],
  ]) {
    assert.equal(toAscii(text), expected);
    assert.equal(toAscii(expected), expected);
  }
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
  // What comes before the word, in the text and before it.
  assert.deepEqual(technicalAbbreviation("IT", LATIN_1995, "TCP/IT", 6), ["IT", ""]);
  assert.deepEqual(technicalAbbreviation("IT", LATIN_1995, "IT", 2, "TCP/"), ["IT", ""]);
  assert.deepEqual(technicalAbbreviation("IT", LATIN_1995, "/IT", 3, "TCP"), ["IT", ""]);
  assert.equal(technicalAbbreviation("IT", LATIN_1995, "XTCP/IT", 7), null);
  assert.equal(technicalAbbreviation("IT", LATIN_1995, "P/IT", 4, "XTC"), null);
  assert.deepEqual(technicalAbbreviation("Fida", LATIN_1995, "Wi-Fida", 7), ["Fi", "da"]);
  assert.equal(technicalAbbreviation("Fida", LATIN_1995, "Fida", 4), null);
  assert.deepEqual(keptAndSuffix("IIIда", LATIN_1995), ["III", "да"]);
  assert.deepEqual(keptAndSuffix("PDFга", LATIN_1995), ["PDF", "га"]);
  for (const word of ["IIIda", "IIIба", "IIIIда"]) assert.equal(keptAndSuffix(word, LATIN_1995), null, word);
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
    // The passages alone (0.18.0): a single word of the list is not the text found.
    const spans = english.passages(text);
    counts[kind] += 1;
    if (spans.length) counts[kind === "en" ? "found" : "false"] += 1;
    if (kind === "en" && spans.length === 1 && spans[0][0] === 0 && spans[0][1] === text.length) counts.whole += 1;
  }
  assert.deepEqual(counts, { en: 50, found: 42, whole: 39, uz: 30, false: 0 }); // 41, 38 before 0.18.0
});

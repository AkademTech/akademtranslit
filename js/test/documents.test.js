// akademtranslit/documents: DOCX, PPTX, ODT and ODP converted (0.11.0; as
// tests/test_documents.py for the Python library), and XLSX, ODS, EPUB, HTML,
// SRT, WebVTT, PO and JSON (0.12.0; tests/test_workbooks.py, test_pages.py,
// test_texts.py).
//
// The documents and what Python makes of them are in
// fixtures/documents-<version>.json, from tests/document_samples.py,
// tests/workbook_samples.py, page_samples.py and text_samples.py. The files are made and read here with node:zlib, which src/ does not use.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { deflateRawSync, inflateRawSync } from "node:zlib";

import * as lib from "../src/index.js";
import * as documents from "../src/documents.js";
import { lexicon } from "../src/lexicon.js";
import { mend, mendDetailed } from "../src/mend.js";
import { Part, isFormulaWord } from "../src/parts.js";
import { cpuTime, linear, readFixture } from "./support.js";

const { DocumentError, convertDocument, documentFormat, documentTexts, replaceInDocument } = documents;

const version = lib.VERSION.replaceAll(".", "\\.");
const { cases, texts, formula_words: formulaWords } = readFixture(new RegExp(`^documents-${version}\\.json$`, "u"));
const good = cases.filter((item) => item.error === undefined);
const byId = new Map(cases.map((item) => [item.id, item]));

// --- a ZIP file, written and read ---------------------------------------------------------

const encoder = new TextEncoder();
const decoder = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });

const bytes = (data) => {
  if (typeof data === "string") return encoder.encode(data);
  return data instanceof Uint8Array ? data : Uint8Array.from(data.latin1, (ch) => ch.charCodeAt(0));
};

function concat(parts) {
  const out = new Uint8Array(parts.reduce((size, part) => size + part.length, 0));
  let at = 0;
  for (const part of parts) {
    out.set(part, at);
    at += part.length;
  }
  return out;
}

/** CRC-32, a bit at a time: node:zlib has crc32 since Node 22.2, and the tests run on 20.12 too. */
function crc32(data) {
  let crc = 0xffffffff;
  for (const byte of data) {
    crc ^= byte;
    for (let k = 0; k < 8; k++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

const le = (...fields) => {
  const out = [];
  for (const [value, size] of fields) for (let k = 0; k < size; k++) out.push(Math.floor(value / 2 ** (8 * k)) % 256);
  return Uint8Array.from(out);
};

/** A ZIP file of ``parts``, [name, data] pairs; ``change`` may edit the fields of each entry. */
function zip(parts, { stored = false, level = 6, change = () => {} } = {}) {
  const out = [];
  const central = [];
  let at = 0;
  for (const [name, data] of parts) {
    const raw = bytes(data);
    const method = stored || name === "mimetype" ? 0 : 8;
    const entry = {
      name: encoder.encode(name),
      method,
      flags: 0x800,
      crc: crc32(raw),
      size: raw.length,
      packed: method ? new Uint8Array(deflateRawSync(raw, { level })) : raw,
      header: at,
    };
    change(entry, name);
    const common = [
      le([20, 2], [entry.flags, 2], [entry.method, 2], [0x5bc0_5bc0, 4], [entry.crc, 4]),
      le([entry.length ?? entry.packed.length, 4], [entry.size, 4], [entry.name.length, 2]),
    ];
    const local = [le([0x04034b50, 4]), ...common, le([0, 2]), entry.localName ?? entry.name, entry.packed];
    central.push(
      le([0x02014b50, 4], [0x0314, 2]), ...common, le([0, 6], [1, 2], [0o644 * 65536, 4], [entry.header, 4]), entry.name,
    );
    out.push(...local);
    at += concat(local).length;
  }
  const directory = concat(central);
  const count = parts.length;
  return concat([...out, directory, le([0x06054b50, 4], [0, 4], [count, 2], [count, 2], [directory.length, 4], [at, 4], [0, 2])]);
}

/** The entries of a ZIP file with no comment: [{name, method, packed, data}]. */
function unzip(data) {
  const view = new DataView(data.buffer, data.byteOffset, data.byteLength);
  const end = data.length - 22;
  assert.equal(view.getUint32(end, true), 0x06054b50);
  const out = [];
  let at = view.getUint32(end + 16, true);
  for (let n = view.getUint16(end + 10, true); n > 0; n--) {
    const [size, name, extra, comment] = [20, 28, 30, 32].map((k) => (k === 20 ? view.getUint32(at + k, true) : view.getUint16(at + k, true)));
    const header = view.getUint32(at + 42, true);
    const start = header + 30 + view.getUint16(header + 26, true) + view.getUint16(header + 28, true);
    const packed = data.subarray(start, start + size);
    const method = view.getUint16(at + 10, true);
    const content = method ? new Uint8Array(inflateRawSync(packed)) : packed;
    assert.equal(crc32(content), view.getUint32(at + 16, true));
    assert.equal(content.length, view.getUint32(at + 24, true));
    out.push({ name: decoder.decode(data.subarray(at + 46, at + 46 + name)), method, packed, data: content });
    at += 46 + name + extra + comment;
  }
  return out;
}

const contents = (data) => new Map(unzip(data).map((entry) => [entry.name, entry.data]));

test("crc32 of these tests: the value that everyone checks it with", () => {
  assert.equal(crc32(encoder.encode("123456789")), 0xcbf43926);
  assert.equal(crc32(new Uint8Array(0)), 0);
});

// --- the samples, against Python --------------------------------------------------------------

const camel = (name) => name.replace(/_([a-z])/gu, (_, c) => c.toUpperCase());

/** The options of the port for Python's: the table of stems is its default there, and given here. */
function optionsOf(item) {
  const options = { lexicon };
  for (const [key, value] of Object.entries(item.options)) options[camel(key)] = value;
  return options;
}

const convertCase = (item, archive = zip(item.parts)) =>
  convertDocument(archive, item.source, item.target, optionsOf(item));

for (const item of good) {
  test(`${item.id}: Python's parts and report, and nothing else changes`, async () => {
    const archive = zip(item.parts);
    const { data, report } = await convertCase(item, archive);
    assert.equal(JSON.stringify(report), JSON.stringify(item.report));
    const before = unzip(archive);
    const after = unzip(data);
    assert.deepEqual(after.map((entry) => [entry.name, entry.method]), before.map((entry) => [entry.name, entry.method]));
    after.forEach((entry, n) => {
      const changed = item.changed[entry.name];
      if (changed === undefined) assert.deepEqual(entry.packed, before[n].packed, entry.name);
      else if (typeof changed === "string") assert.equal(decoder.decode(entry.data), changed, entry.name);
      else {
        // The workbook of a chart: a ZIP file in the document.
        const inner = unzip(entry.data).map((one) => [one.name, decoder.decode(one.data)]);
        assert.deepEqual(inner, Object.entries(changed), entry.name);
      }
    });
    if (!report.parts.length) assert.deepEqual(data, archive);
    assert.equal(await documentFormat(archive), item.report.format);
  });
}

test("the samples that are refused: Python's code and message", async () => {
  const refused = cases.filter((item) => item.error !== undefined);
  assert.ok(refused.length >= 19);
  for (const item of refused) {
    await assert.rejects(convertCase(item), (error) => {
      assert.ok(error instanceof DocumentError && error instanceof RangeError);
      assert.deepEqual({ code: error.code, message: error.message }, item.error, item.id);
      return true;
    });
  }
  for (const id of ["other-xlsb", "other-odg", "other-zip", "other-password", "bad-main", "bad-odt", "epub-drm", "epub-no-package"]) {
    assert.equal(await documentFormat(zip(byId.get(id).parts)), null, id);
  }
});

for (const { id, format, target, text, options = {}, converted, report, error } of texts) {
  test(`${format} ${id}: Python's text and report`, async () => {
    const data = encoder.encode(text);
    const more = options.protect === undefined ? options : { ...options, protect: new lib.Protect({ terms: options.protect }) };
    const promise = convertDocument(data, "auto", target, { format, lexicon, ...more });
    if (error !== undefined) {
      await assert.rejects(promise, (found) => {
        assert.deepEqual({ code: found.code, message: found.message }, error);
        return found instanceof DocumentError;
      });
      return;
    }
    const made = await promise;
    assert.equal(decoder.decode(made.data), converted);
    assert.equal(JSON.stringify(made.report), JSON.stringify(report));
    if (text === converted) assert.deepEqual(made.data, data);
    assert.equal(await documentFormat(data), null);
  });
}

// --- the texts read, and words replaced (0.14.0), against Python -----------------------------------------

for (const item of good) {
  test(`${item.id}: Python's texts, and its words replaced`, async () => {
    const archive = zip(item.parts);
    const { words, texts: expected, changed: written, report } = item.replaced;
    assert.deepEqual(await documentTexts(archive), expected);
    const made = await replaceInDocument(archive, words);
    assert.equal(JSON.stringify(made.report), JSON.stringify(report));
    const before = unzip(archive);
    const after = unzip(made.data);
    assert.deepEqual(after.map((entry) => entry.name), before.map((entry) => entry.name));
    after.forEach((entry, n) => {
      const text = written[entry.name];
      if (text === undefined) assert.deepEqual(entry.packed, before[n].packed, entry.name);
      else if (typeof text === "string") assert.equal(decoder.decode(entry.data), text, entry.name);
      else assert.deepEqual(unzip(entry.data).map((one) => [one.name, decoder.decode(one.data)]), Object.entries(text), entry.name);
    });
    assert.deepEqual((await replaceInDocument(archive, {})).data, archive);
  });
}

for (const { id, format, text, error, replaced } of texts) {
  test(`${format} ${id}: Python's texts, and its words replaced`, async () => {
    const data = encoder.encode(text);
    if (error !== undefined) {
      // One after the other: a promise that is refused while another is awaited has no handler yet.
      for (const read of [() => documentTexts(data, { format }), () => replaceInDocument(data, { а: "б" }, { format })]) {
        await assert.rejects(read, (found) => {
          assert.deepEqual({ code: found.code, message: found.message }, error);
          return found instanceof DocumentError;
        });
      }
      return;
    }
    assert.deepEqual(await documentTexts(data, { format }), replaced.texts);
    const made = await replaceInDocument(data, replaced.words, { format });
    assert.equal(decoder.decode(made.data), replaced.changed);
    assert.equal(JSON.stringify(made.report), JSON.stringify(replaced.report));
    assert.deepEqual((await replaceInDocument(data, {}, { format })).data, data);
  });
}

test("the samples that convertDocument refuses: the same code and message", async () => {
  for (const item of cases.filter(({ error }) => error !== undefined)) {
    // max_unpacked is the one option of a sample that these functions have too.
    const { maxUnpacked } = optionsOf(item);
    const archive = zip(item.parts);
    for (const read of [() => documentTexts(archive, { maxUnpacked }), () => replaceInDocument(archive, { а: "б" }, { maxUnpacked })]) {
      await assert.rejects(read, (error) => {
        assert.deepEqual({ code: error.code, message: error.message }, item.error, item.id);
        return error instanceof DocumentError;
      });
    }
  }
});

const replacedIn = async (html, words) => {
  const { data, report } = await replaceInDocument(encoder.encode(html), words, { format: "html" });
  return [decoder.decode(data), report.replaced];
};

test("a word is replaced where it stands whole, in this spelling, outside protected spans", async () => {
  const words = { xafta: "hafta" };
  assert.deepEqual(await replacedIn("<p>xafta Xafta xaftalik xafta-xafta «xafta» xafta.</p>", words), [
    "<p>hafta Xafta xaftalik hafta-hafta «hafta» hafta.</p>", { xafta: 5 },
  ]);
  for (const text of [
    "xafta2", "2xafta", "xafta_a", "a_xafta", "xafta\u0301", "xafta\u{10400}", "\u{10400}xafta", "\u{1D7CE}xafta", "xafta\u00ADlik", "a\u200Dxafta",
    "https://xafta.uz/xafta", "a@xafta.uz", "o\u2018xafta",
  ]) {
    assert.deepEqual(await replacedIn(`<p>${text}</p>`, words), [`<p>${text}</p>`, {}], text);
  }
  assert.equal((await replacedIn("<p>\u{1F600}xafta\u{1F600} \u00ADxafta\u00AD</p>", words))[0], "<p>\u{1F600}hafta\u{1F600} \u00ADhafta\u00AD</p>");
  assert.equal((await replacedIn("<p>‘xafta’</p>", words))[0], "<p>‘hafta’</p>");
  // Each word is looked at once; all three orthographies; one that stays is no change.
  assert.equal((await replacedIn("<p>bir ikki хафта şahar</p>", { bir: "ikki", ikki: "bir", хафта: "ҳафта", şahar: "şahr" }))[0], "<p>ikki bir ҳафта şahr</p>");
  assert.deepEqual(await replacedIn("<p>xafta</p>", { xafta: "xafta" }), ["<p>xafta</p>", {}]);
  // Over elements: the letters that are the same stay where they are.
  assert.equal((await replacedIn("<p><b>xaf</b><i>ta</i></p>", words))[0], "<p><b>haf</b><i>ta</i></p>");
});

test("a word is found with any apostrophe, and with a letter of two characters (0.15.0)", async () => {
  const text = "o'gil o\u02BBgil o`gil O'gil ogil";
  assert.deepEqual(await replacedIn(text, { "o\u2018gil": "o\u02BBg\u02BBil" }), [
    "o\u02BBg\u02BBil o\u02BBg\u02BBil o\u02BBg\u02BBil O'gil ogil", { "o'gil": 1, "o\u02BBgil": 1, "o`gil": 1 },
  ]);
  // The key in this very spelling goes first; two others that give different words leave it.
  assert.equal((await replacedIn(text, { "o'gil": "a", "o\u02BBgil": "b" }))[0], "a b o`gil O'gil ogil");
  assert.equal((await replacedIn(text, { "o'gil": "a", "o\u02BBgil": "a" }))[0], "a a a O'gil ogil");
  assert.equal((await replacedIn(text, { "o'gil": "a", "o\u02BBgil": "o\u02BBgil" }))[0], "a o\u02BBgil a O'gil ogil");
  // What is right already is not written again.
  assert.deepEqual(await replacedIn("o'quv o\u02BBquv", { "o'quv": "o\u02BBquv" }), ["o\u02BBquv o\u02BBquv", { "o'quv": 1 }]);
  for (const word of ["ўзбек", "özbek", "ЙЎЛ"]) {
    const apart = word.normalize("NFD");
    for (const key of [word, apart]) {
      assert.deepEqual(await replacedIn(`${apart} ${word} ${apart}\u0301 ${apart}lar`, { [key]: "X" }), [
        `X X ${apart}\u0301 ${apart}lar`, { [apart]: 1, [word]: 1 },
      ]);
    }
  }
  assert.equal((await replacedIn("<b>маи\u0306</b><i>дон</i> <b>o'q</b><i>uvchi</i>", { майдон: "майдони", oʻquvchi: "oʻqituvchi" }))[0],
    "<b>май</b><i>дони</i> <b>oʻq</b><i>ituvchi</i>");
});

test("words: an object of strings that are not empty", async () => {
  const data = encoder.encode("<p>xafta</p>");
  const refused = (words, type) => assert.rejects(replaceInDocument(data, words, { format: "html" }), (error) => error instanceof type && !(error instanceof DocumentError));
  for (const words of [undefined, null, "xafta", 1, ["xafta"], new Map([["xafta", "hafta"]]), new Date(0), { xafta: 1 }, { xafta: null }, { xafta: ["a"] }]) {
    await refused(words, TypeError);
  }
  for (const words of [{ "": "a" }, { " ": "a" }, { xafta: "" }, { xafta: "\u00A0" }, { xafta: "a\nb" }, { xafta: "a\0" }, { xafta: "\uD800" }, { xafta: "a\u2028" }, { xafta: "\uFFFF" }]) {
    await refused(words, RangeError);
  }
  const bare = Object.assign(Object.create(null), { xafta: "hafta" });
  assert.deepEqual((await replaceInDocument(data, bare, { format: "html" })).report.replaced, { xafta: 1 });
  // A name that every object has is a word as any other.
  assert.deepEqual(await replacedIn("<p>constructor toString</p>", { a: "b" }), ["<p>constructor toString</p>", {}]);
  assert.deepEqual(await replacedIn("<p>constructor</p>", { constructor: "yasovchi" }), ["<p>yasovchi</p>", { constructor: 1 }]);
});

test("the options of documentTexts and replaceInDocument: format and maxUnpacked", async () => {
  const data = encoder.encode("<p>xafta</p>");
  for (const call of [(...args) => documentTexts(...args), (file, options) => replaceInDocument(file, { xafta: "hafta" }, options)]) {
    await assert.rejects(call(data), (error) => error.code === "not-a-document");
    await assert.rejects(call(data, { format: "html", maxUnpacked: 5 }), (error) => error.code === "too-large");
    await assert.rejects(call(data, { format: "htm" }), RangeError);
    await assert.rejects(call(data, { format: "html", lexicon }), TypeError);
    await assert.rejects(call(data, { format: "html", maxUnpacked: "5" }), TypeError);
    await assert.rejects(call("<p>xafta</p>", { format: "html" }), TypeError);
  }
});

test("words cut at random over runs: the runs join to the text with its words replaced", async () => {
  const next = random(1225);
  const alphabet = Array.from("abdeхйў-");
  const lines = Array.from({ length: 1500 }, () =>
    Array.from({ length: 1 + Math.floor(next() * 14) }, () => (next() < 0.25 ? " " : alphabet[Math.floor(next() * alphabet.length)])).join(""));
  const cut = lines.map((text) => {
    const pieces = [""];
    for (const ch of text) {
      if (pieces.at(-1) && next() < 0.5) pieces.push("");
      pieces[pieces.length - 1] += ch;
    }
    return pieces;
  });
  const words = {};
  for (const line of lines) {
    for (const word of line.split(/[ -]+/u)) {
      if (word && next() < 0.7) words[word] = ["ab", word.slice(1) || "q", `${word}lar`, `x${word}`, "bdeў"][Math.floor(next() * 5)];
    }
  }
  const archive = zip(docx(cut.map((pieces) => p(...pieces)).join("")));
  const { data } = await replaceInDocument(archive, words);
  const after = paragraphs(data);
  assert.equal(after.length, cut.length);
  after.forEach((found, n) => {
    assert.equal(found.length, cut[n].length);
    assert.equal(found.join(""), lines[n].replace(/[^ -]+/gu, (word) => (Object.hasOwn(words, word) ? words[word] : word)), lines[n]);
  });
});

// --- a paragraph is converted whole --------------------------------------------------------------

const DOCX = byId.get("docx-same").parts;
const MAIN = "word/document.xml";
const W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
const docx = (content, ...more) => [
  DOCX[0],
  [MAIN, `<w:document xmlns:w="${W}"><w:body>${content}</w:body></w:document>`],
  ...more,
];
const escaped = (text) => text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const p = (...texts) =>
  `<w:p>${texts.map((text) => `<w:r><w:t xml:space="preserve">${escaped(text)}</w:t></w:r>`).join("")}</w:p>`;
const read = (text) =>
  text.replaceAll("&lt;", "<").replaceAll("&gt;", ">").replaceAll("&quot;", '"').replaceAll("&apos;", "'").replaceAll("&amp;", "&");
const textsOf = (xml) => [...xml.matchAll(/<w:t(?: [^>]*)?>([^<]*)<\/w:t>/gu)].map((match) => read(match[1]));
const paragraphs = (data) =>
  decoder.decode(contents(data).get(MAIN)).split("</w:p>").slice(0, -1).map(textsOf);

/** A generator of numbers from 0 to 1 with a seed (mulberry32). */
function random(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

test("the golden inputs, cut at random: the runs join to convert() of the paragraph", async () => {
  const golden = JSON.parse(readFileSync(new URL("../../golden/inputs.json", import.meta.url), "utf8")).cases
    .map((item) => item.text)
    .filter((text) => text && !/[\x00-\x1F\x7F-\x9F\uFFFE\uFFFF]/u.test(text));
  assert.ok(golden.length > 1300);
  const next = random(1224);
  const cut = golden.map((text) => {
    const pieces = [""];
    const often = [0, 0.1, 0.4, 1][Math.floor(next() * 4)];
    for (const ch of text) {
      if (pieces.at(-1) && next() < often) pieces.push("");
      pieces[pieces.length - 1] += ch;
    }
    return pieces;
  });
  const archive = zip(docx(cut.map((pieces) => p(...pieces)).join("")));
  for (const [source, target] of [
    ["auto", "latin_2026"], ["auto", "latin_1995"], ["auto", "cyrillic"], ["latin_1995", "cyrillic"],
    ["latin_2026", "cyrillic"], ["cyrillic", "latin_1995"],
  ]) {
    const { data } = await convertDocument(archive, source, target, { lexicon, skipEnglish: false });
    const after = paragraphs(data);
    assert.equal(after.length, cut.length);
    after.forEach((texts, n) => {
      assert.equal(texts.length, cut[n].length);
      assert.equal(texts.join(""), lib.convert(cut[n].join(""), source, target, { lexicon }), `${source} ${target}`);
    });
  }
});

// --- formulas (0.18.0) -------------------------------------------------------------------------------------

test("what is a word in a formula: Python's answers", () => {
  assert.ok(formulaWords.length > 1500, formulaWords.length);
  for (const [word, bits] of formulaWords) {
    let found = 0;
    for (const [n, target] of ["cyrillic", "latin_2026"].entries()) {
      for (let place = 0; place < 4; place++) {
        for (const apart of [0, 1]) if (isFormulaWord(word, place, target, apart === 1)) found |= 1 << (place + 4 * n + 8 * apart);
      }
    }
    assert.equal(found, bits, word);
  }
});

// --- texts copied from a PDF (0.18.0) ----------------------------------------------------------------------

test("options.mend: the runs join to convert(mend()) of the paragraph, and report.mended counts its records", async () => {
  const given = readFixture(new RegExp(`^mend-${version}\\.json$`, "u")).results.map(([text]) => text)
    .filter((text) => text && !/[\x00-\x09\x0B-\x1F\x7F-\x9F\u2028\uFFFE\uFFFF]/u.test(text));
  assert.ok(given.length > 900, given.length);
  const next = random(1800);
  // A line end is a line break of its own, <w:br/>.
  const body = given.map((text) => {
    const often = [0, 0.1, 0.4, 1][Math.floor(next() * 4)];
    let xml = "";
    for (const [n, line] of text.split("\n").entries()) {
      if (n) xml += "<w:r><w:br/></w:r>";
      const pieces = [""];
      for (const ch of line) {
        if (pieces.at(-1) && next() < often) pieces.push("");
        pieces[pieces.length - 1] += ch;
      }
      xml += pieces.map((piece) => `<w:r><w:t xml:space="preserve">${escaped(piece)}</w:t></w:r>`).join("");
    }
    return `<w:p>${xml}</w:p>`;
  }).join("");
  const archive = zip(docx(body));
  for (const [source, target] of [["auto", "latin_2026"], ["auto", "cyrillic"], ["latin_1995", "latin_1995"]]) {
    const { data, report } = await convertDocument(archive, source, target, { lexicon, skipEnglish: false, mend: true });
    const after = decoder.decode(contents(data).get("word/document.xml")).split("</w:p>").slice(0, -1)
      .map((xml) => [...xml.matchAll(/<w:t(?: [^>]*)?>([^<]*)<\/w:t>|<w:br\/>/gu)].map((match) => (match[1] === undefined ? "\n" : read(match[1]))).join(""));
    let places = 0;
    given.forEach((text, n) => {
      places += mendDetailed(text).length;
      assert.equal(after[n], lib.convert(mend(text), source, target, { lexicon }), JSON.stringify(text));
    });
    assert.equal(report.mended, places);
  }
});

test("options.mend is true or false, and the report has mended only with it", async () => {
  const archive = zip(docx(p("Bo", " ‘lim o ‘zi")));
  for (const mend of [1, 0, null, "yes", {}]) {
    await assert.rejects(convertDocument(archive, "auto", "cyrillic", { mend }), (error) => {
      assert.ok(error instanceof TypeError);
      return /^mend must be true or false, not /u.test(error.message);
    });
  }
  const keys = ["format", "parts", "paragraphs", "words", "changed", "ambiguous", "warnings"];
  for (const options of [undefined, { mend: false }, { mend: undefined }]) {
    assert.deepEqual(Object.keys((await convertDocument(archive, "auto", "cyrillic", options)).report), keys);
  }
  const { data, report } = await convertDocument(archive, "auto", "cyrillic", { mend: true, lexicon });
  assert.deepEqual(Object.keys(report), [...keys.slice(0, 5), "mended", ...keys.slice(5)]);
  assert.deepEqual([report.mended, paragraphs(data)], [2, [["Бў", "лим ўзи"]]]);
});

test("a document that changes while mend.js is loaded is converted as it was given", async () => {
  const archive = zip(docx(p("Bo ‘lim")));
  const promise = convertDocument(archive, "auto", "cyrillic", { mend: true });
  archive.fill(0);
  assert.deepEqual(paragraphs((await promise).data), [["Бўлим"]]);
});

// --- workbooks (0.12.0) --------------------------------------------------------------------------------

const BOOK = byId.get("xlsx-same").parts;
const X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
/** A workbook of one sheet: its content, and its texts as x:si has them. */
const xlsx = (page, items = [], more = []) => [
  ...BOOK.filter(([name]) => !name.endsWith("sheet1.xml") && !name.endsWith("sharedStrings.xml") && !more.some(([other]) => other === name)),
  ["xl/worksheets/sheet1.xml", `<worksheet xmlns="${X}">${page}</worksheet>`],
  ["xl/sharedStrings.xml", `<sst xmlns="${X}">${items.map((item) => `<si>${item}</si>`).join("")}</sst>`],
  ...more,
];
const t = (text) => `<t xml:space="preserve">${escaped(text)}</t>`;

test("the golden inputs in cells, in runs and in formulas: convert() of each, and the formula finds the cell", async () => {
  const golden = JSON.parse(readFileSync(new URL("../../golden/inputs.json", import.meta.url), "utf8")).cases
    .map((item) => item.text)
    .filter((text) => text && !/[\x00-\x1F\x7F-\x9F\uFFFE\uFFFF]/u.test(text));
  const next = random(1201);
  const items = golden.flatMap((text) => {
    const chars = Array.from(text);
    const at = 1 + Math.floor(next() * chars.length);
    return [t(text), `<r>${t(chars.slice(0, at).join(""))}</r><r>${t(chars.slice(at).join(""))}</r>`];
  });
  const rows = golden.map((text) => `<c><f>COUNTIF(A:A,"${escaped(text.replaceAll('"', '""'))}")</f></c>`).join("");
  const archive = zip(xlsx(`<sheetData><row>${rows}</row></sheetData>`, items));
  for (const [source, target] of [["auto", "latin_2026"], ["auto", "cyrillic"], ["cyrillic", "latin_1995"]]) {
    const { data } = await convertDocument(archive, source, target, { lexicon, skipEnglish: false });
    const parts = contents(data);
    const texts = decoder.decode(parts.get("xl/sharedStrings.xml")).split("</si>").slice(0, -1)
      .map((item) => [...item.matchAll(/<t [^>]*>([^<]*)<\/t>/gu)].map((match) => read(match[1])).join(""));
    const formulas = [...decoder.decode(parts.get("xl/worksheets/sheet1.xml")).matchAll(/<f>([^<]*)<\/f>/gu)];
    golden.forEach((text, n) => {
      const expected = lib.convert(text, source, target, { lexicon });
      assert.equal(texts[2 * n], expected);
      assert.equal(texts[2 * n + 1], expected);
      if (Array.from(expected).length > 255) return;
      assert.equal(read(formulas[n][1]), `COUNTIF(A:A,"${expected.replaceAll('"', '""')}")`);
    });
  }
});

test("the workbook of a chart: maxUnpacked is for the document and what is in it", async () => {
  const { parts } = byId.get("docx-chart-workbook");
  const name = "word/embeddings/Microsoft_Excel_Worksheet.xlsx";
  const sum = (sizes) => sizes.reduce((a, b) => a + b, 0);
  const inner = sum(unzip(bytes(parts.find(([part]) => part === name)[1])).map((entry) => entry.data.length));
  const size = sum(parts.map(([, data]) => bytes(data).length)) + inner;
  const converted = async (maxUnpacked) => (await convertDocument(zip(parts), "auto", "latin_2026", { maxUnpacked })).report;
  assert.ok((await converted(size)).parts.includes(name));
  const less = await converted(size - 1);
  assert.ok(!less.parts.includes(name));
  assert.ok(less.warnings.some((warning) => warning.code === "embedded-file" && warning.part === name));
});

test("an attribute with the name of a property of an object is not one of those that hold text", async () => {
  const page = '<hyperlinks><hyperlink constructor="шаҳар" toString="шаҳар" display="шаҳар"/></hyperlinks>';
  const { data } = await convertDocument(zip(xlsx(page)));
  assert.ok(decoder.decode(contents(data).get("xl/worksheets/sheet1.xml")).includes('constructor="шаҳар" toString="шаҳар" display="şahar"'));
});

// --- pages and books (0.12.0) ------------------------------------------------------------------------------

const ofPage = async (text, target = "latin_2026") =>
  decoder.decode((await convertDocument(encoder.encode(text), "auto", target, { format: "html", lexicon })).data);

test("the golden inputs in a page: a paragraph, a value, a paragraph cut by elements", async () => {
  const golden = JSON.parse(readFileSync(new URL("../../golden/inputs.json", import.meta.url), "utf8")).cases
    .map((item) => item.text)
    .filter((text) => text && !/[\x00-\x1F\x7F-\x9F\uFFFC\uFFFE\uFFFF]/u.test(text));
  const next = random(120);
  const inHtml = (text) => escaped(text).replaceAll('"', "&quot;");
  const page = golden.map((text) => {
    const chars = Array.from(text);
    const at = Math.floor(next() * chars.length);
    const [a, b] = [chars.slice(0, at).join(""), chars.slice(at).join("")];
    return `<p>${inHtml(text)}</p><p title="${inHtml(text)}">${inHtml(a)}<b>${inHtml(b)}</p>`;
  }).join("");
  const readHtml = (text) => read(text.replaceAll("&#39;", "'"));
  for (const [source, target] of [["auto", "latin_2026"], ["auto", "cyrillic"], ["cyrillic", "latin_1995"]]) {
    const { data } = await convertDocument(encoder.encode(page), source, target, { format: "html", lexicon, skipEnglish: false });
    const found = [...decoder.decode(data).matchAll(/<p>([^<]*)<\/p><p title="([^"]*)">([^<]*)<b>([^<]*)<\/p>/gu)];
    assert.equal(found.length, golden.length);
    found.forEach(([, whole, title, a, b], n) => {
      const expected = lib.convert(golden[n], source, target, { lexicon });
      assert.deepEqual([whole, title, a + b].map(readHtml), [expected, expected, expected], golden[n]);
    });
  }
});

test("options.format: a text file is never guessed, a page has to be UTF-8", async () => {
  const rejected = (promise, code) => assert.rejects(promise, (error) => error instanceof DocumentError && error.code === code);
  await rejected(convertDocument(encoder.encode("<!DOCTYPE html><p>Шаҳар")), "not-a-document");
  await rejected(convertDocument(Uint8Array.of(0xd8, 0x20), "auto", "latin_2026", { format: "html" }), "not-utf-8");
  await rejected(ofPage("<meta charset=windows-1251>ш"), "not-utf-8");
  await rejected(convertDocument(encoder.encode("<p>шаҳар"), "auto", "latin_2026", { format: "html", maxUnpacked: 8 }), "too-large");
  const book = zip(byId.get("epub-book").parts);
  await rejected(convertDocument(book, "auto", "latin_2026", { format: "docx" }), "unsupported-format");
  assert.equal((await convertDocument(book, "auto", "latin_2026", { format: "epub" })).report.format, "epub");
  assert.equal((await convertDocument(book, "auto", "latin_2026", { format: null })).report.format, "epub");
  for (const format of ["doc", "HTML", "", 1]) await assert.rejects(convertDocument(book, "auto", "latin_2026", { format }), RangeError);
});

test("the names of references: those of pages.py", async () => {
  const python = readFileSync(new URL("../../src/akademtranslit/pages.py", import.meta.url), "utf8");
  const pairs = [...python.matchAll(/\b([A-Za-z]+):([0-9A-F]{2,4})\b/gu)].map((match) => match[0]);
  const js = readFileSync(new URL("../src/pages.js", import.meta.url), "utf8");
  assert.ok(pairs.length > 45);
  for (const pair of pairs) assert.ok(js.includes(pair), pair);
  assert.equal(await ofPage("<p>&SHcy;а&#1203;ар&rsquo; &nbsp;&foo;"), "<p>Şahar&rsquo; &nbsp;&foo;");
});

// --- the interface ---------------------------------------------------------------------------------

test("the exports of akademtranslit/documents, and their declarations", () => {
  assert.deepEqual(Object.keys(documents).sort(), [
    "DocumentError", "FORMATS", "MAX_ENTRIES", "MAX_UNPACKED", "TEXT_FORMATS", "WARNINGS", "convertDocument", "documentFormat",
    "documentTexts", "replaceInDocument",
  ]);
  const dts = readFileSync(new URL("../src/documents.d.ts", import.meta.url), "utf8");
  for (const name of Object.keys(documents)) {
    assert.match(dts, new RegExp(`^export declare (?:function|const|class) ${name}\\b`, "mu"));
  }
  assert.deepEqual([...documents.FORMATS], ["docx", "pptx", "odt", "odp", "xlsx", "ods", "epub", "html", "srt", "vtt", "po", "json"]);
  assert.deepEqual([...documents.TEXT_FORMATS], ["html", "srt", "vtt", "po", "json"]);
  for (const name of documents.FORMATS) assert.ok(dts.includes(`"${name}"`), name);
  const warned = new Set(good.flatMap((item) => item.report.warnings.map((warning) => warning.code)));
  assert.deepEqual([...documents.WARNINGS].sort(), [...warned].sort());
  for (const name of documents.WARNINGS) assert.ok(dts.includes(`"${name}"`), name);
  assert.deepEqual([documents.MAX_UNPACKED, documents.MAX_ENTRIES], [512 * 1024 * 1024, 20_000]);
  const { exports, engines } = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
  assert.deepEqual(exports["./documents"], { types: "./src/documents.d.ts", default: "./src/documents.js" });
  assert.equal(engines.node, ">=20.12");
});

/** The modules that ``name`` loads, and those that they load. */
function loadedBy(name) {
  const seen = new Set();
  const visit = (one) => {
    if (seen.has(one)) return;
    seen.add(one);
    const text = readFileSync(new URL(`../src/${one}`, import.meta.url), "utf8");
    for (const match of text.matchAll(/from "\.\/([a-z0-9-]+\.js)"/gu)) visit(match[1]);
  };
  visit(name);
  return seen;
}

test("documents.js loads mend.js only for options.mend", () => {
  const seen = loadedBy("documents.js");
  assert.ok(seen.has("parts.js") && seen.has("texts.js") && !seen.has("mend.js"));
  const text = readFileSync(new URL("../src/documents.js", import.meta.url), "utf8");
  assert.deepEqual(text.match(/.{0,13}\bimport\([^)]*\)/gu), ['mend ? await import("./mend.js")']);
});

test("index.js does not load the documents", () => {
  const seen = loadedBy("index.js");
  assert.ok(seen.has("convert.js"));
  for (const name of ["documents.js", "parts.js", "spreadsheets.js", "pages.js", "texts.js", "words.js", "archive.js", "markup.js", "lexicon.js"]) assert.ok(!seen.has(name), name);
});

test("arguments: convert()'s, skipEnglish true unless given, maxUnpacked", async () => {
  const kept = "The article describes the role of water in the village.";
  const archive = zip(docx(p(kept) + p("Matn")));
  const texts = async (...args) => paragraphs((await convertDocument(archive, ...args)).data).map((one) => one.join(""));
  assert.deepEqual(await texts("auto", "cyrillic"), [kept, "Матн"]);
  assert.deepEqual(await texts("auto", "cyrillic", { skipEnglish: undefined }), [kept, "Матн"]);
  assert.match((await texts("uz-Latn-1995", "uz-Cyrl", { skipEnglish: false }))[0], /^Тҳе article/u);
  await assert.rejects(convertDocument(archive, "auto2"), RangeError);
  await assert.rejects(convertDocument(archive, "auto", "auto"), RangeError);
  await assert.rejects(convertDocument(archive, "auto", "cyrillic", { skip_english: false }), TypeError);
  await assert.rejects(convertDocument(archive, "auto", "cyrillic", { skipEnglish: 1 }), TypeError);
  await assert.rejects(convertDocument(archive, "auto", "cyrillic", { lexicon: true }), TypeError);
  for (const data of ["Matn", undefined, null, [80, 75], archive.buffer]) {
    await assert.rejects(convertDocument(data), TypeError);
    await assert.rejects(documentFormat(data), TypeError);
  }
  for (const maxUnpacked of ["1", null, 1.5, NaN, true]) {
    await assert.rejects(convertDocument(archive, "auto", "cyrillic", { maxUnpacked }), TypeError);
  }
  for (const maxUnpacked of [0, -1]) {
    await assert.rejects(
      convertDocument(archive, "auto", "cyrillic", { maxUnpacked }),
      (error) => error instanceof RangeError && !(error instanceof DocumentError),
    );
  }
});

test("the bytes given are not changed, nor returned; a view into a larger array is read", async () => {
  const archive = zip(docx(p("Matn")));
  const larger = concat([new Uint8Array(7), archive, new Uint8Array(9)]);
  const view = larger.subarray(7, 7 + archive.length);
  const copy = larger.slice();
  const { data } = await convertDocument(view, "auto", "cyrillic");
  assert.deepEqual(paragraphs(data), [["Матн"]]);
  assert.deepEqual(larger, copy);
  const same = await convertDocument(view, "latin_2026");
  assert.deepEqual(same.data, archive);
  assert.notEqual(same.data.buffer, larger.buffer);
  assert.deepEqual(paragraphs((await convertDocument(Buffer.from(archive), "auto", "cyrillic")).data), [["Матн"]]);
  // The caller writes on while the document is read.
  const mine = archive.slice();
  const promise = convertDocument(mine, "auto", "cyrillic");
  mine.fill(0);
  assert.deepEqual(paragraphs((await promise).data), [["Матн"]]);
});

// --- what is refused ----------------------------------------------------------------------------------

const PARTS = docx(p("Матн, шаҳар"), ["word/media/image1.png", "расм".repeat(50)]);
const isImage = (name) => name.endsWith(".png");
const isMain = (name) => name === MAIN;
/** The file with the fields ``fields`` of the entries that ``which`` picks. */
const changed = (which, fields, options = {}) =>
  zip(PARTS, { ...options, change: (entry, name) => which(name) && Object.assign(entry, typeof fields === "function" ? fields(entry) : fields) });
const END_AT = zip(PARTS).length - 22;
/** The file with ``fields``, [offset, value, size], written at the end record. */
const ended = (...fields) => {
  const data = zip(PARTS);
  for (const [at, value, size] of fields) data.set(le([value, size]), END_AT + at);
  return data;
};

const REFUSED = [
  ["empty", new Uint8Array(0), "not-a-document"],
  ["text", bytes("Матн"), "not-a-document"],
  ["bytes before the archive", concat([bytes("x"), zip(PARTS)]), "not-a-document"],
  ["OLE", concat([Uint8Array.from([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]), new Uint8Array(504)]), "old-format"],
  ["an empty archive", zip([]), "unsupported-format"],
  ["only the start", zip(PARTS).slice(0, 200), "damaged"],
  ["the end cut", zip(PARTS).slice(0, -1), "damaged"],
  ["bytes after the archive", concat([zip(PARTS), new Uint8Array(1)]), "damaged"],
  ["more entries than there are", ended([8, 9, 2], [10, 9, 2]), "damaged"],
  ["fewer entries than there are", ended([8, 2, 2], [10, 2, 2]), "damaged"],
  ["two disks", ended([4, 1, 2]), "damaged"],
  ["the directory out of the file", ended([16, END_AT, 4]), "damaged"],
  ["ZIP64: the count", ended([8, 0xffff, 2], [10, 0xffff, 2]), "unsupported-format"],
  ["ZIP64: the directory", ended([16, 0xffffffff, 4]), "unsupported-format"],
  ["ZIP64: an entry", changed(isImage, { size: 0xffffffff }), "unsupported-format"],
  ["an encrypted entry", changed(isMain, { flags: 1 }), "encrypted"],
  ["another method", changed(isImage, { method: 12 }), "damaged"],
  ["the checksum of the text", changed(isMain, { crc: 1 }), "damaged"],
  ["the checksum of an image", changed(isImage, { crc: 1 }), "damaged"],
  ["the checksum of a stored image", changed(isImage, { crc: 1 }, { stored: true }), "damaged"],
  ["an entry longer than it says", changed(isMain, { size: 10 }), "too-large"],
  ["an image longer than it says", changed(isImage, { size: 10 }), "too-large"],
  ["an entry shorter than it says", changed(isMain, { size: 9999 }), "damaged"],
  ["compressed data cut", changed(isImage, (entry) => ({ packed: entry.packed.slice(0, 5) })), "damaged"],
  ["compressed data that is not", changed(isMain, { packed: new Uint8Array(20).fill(255) }), "damaged"],
  ["the place of an entry", changed(isImage, { header: 7 }), "damaged"],
  ["two entries over the same bytes", changed(isImage, { header: 0 }), "damaged"],
  ["another name before the data", changed(isImage, { localName: bytes("word/media/image2.png") }), "damaged"],
  ["two entries of one name", zip([...PARTS, PARTS[1]]), "damaged"],
  ["too many entries", zip(Array.from({ length: 20_001 }, (_, n) => [String(n), ""]), { stored: true }), "too-large"],
];

test("a file that is refused, with Python's code", async () => {
  for (const [name, data, code] of REFUSED) {
    await assert.rejects(convertDocument(data), (error) => {
      assert.ok(error instanceof DocumentError, `${name}: ${error}`);
      assert.equal(error.code, code, name);
      return true;
    });
    assert.equal(await documentFormat(data) === null || code === "damaged" || code === "too-large", true, name);
  }
});

test("maxUnpacked: the sum of the sizes", async () => {
  const size = PARTS.reduce((sum, [, data]) => sum + bytes(data).length, 0);
  assert.equal((await convertDocument(zip(PARTS), "auto", "latin_2026", { maxUnpacked: size })).report.changed, 2);
  await assert.rejects(convertDocument(zip(PARTS), "auto", "latin_2026", { maxUnpacked: size - 1 }), { code: "too-large" });
});

test("a bomb is not unpacked: reading stops at the size it says", async () => {
  // Not in a number of seconds (0.13.0): 200 MB take less than twice the time
  // of 20 MB, the shortest of five runs of each; unpacked, they took ten times.
  const bomb = (size) =>
    changed(isImage, { packed: new Uint8Array(deflateRawSync(new Uint8Array(size), { level: 9 })), size: 100 });
  const bombs = [bomb(20_000_000), bomb(200_000_000)];
  const best = [Infinity, Infinity];
  for (let turn = 0; turn < 5; turn++) {
    for (const [n, data] of bombs.entries()) {
      const run = () => assert.rejects(convertDocument(data), { code: "too-large" });
      best[n] = Math.min(best[n], await cpuTime(run));
    }
  }
  assert.ok(best[1] < 2 * Math.max(best[0], 1), `${best[0].toFixed(1)} ms, ${best[1].toFixed(1)} ms`);
});

test("only a DocumentError gets out: bytes and texts changed at random", async () => {
  const next = random(20261224);
  const below = (n) => Math.floor(next() * n);
  const ids = ["docx-fields", "docx-escapes", "docx-pictures", "odt-parts"];
  const archives = ids.flatMap((id) => [true, false].map((stored) => zip(byId.get(id).parts, { stored })));
  const counts = { ok: 0, damaged: 0 };
  const attempt = async (data) => {
    try {
      await convertDocument(data);
      counts.ok += 1;
    } catch (error) {
      if (!(error instanceof DocumentError)) throw error;
      counts[error.code] = (counts[error.code] ?? 0) + 1;
    }
  };
  for (let n = 0; n < 1500; n++) {
    let data = archives[below(archives.length)].slice();
    for (let k = [1, 1, 2, 5][below(4)]; k > 0; k--) {
      const at = below(data.length);
      if (below(3)) data[at] = below(256);
      else data = concat([data.subarray(0, at), data.subarray(at + below(40))]);
    }
    await attempt(data);
  }
  const pieces = ["<", ">", "&", ";", '"', "'", "/", "=", "<w:p>", "</w:p>", "<w:t>", "</w:t>", "<!--", "-->", "<![CDATA[", "]]>",
    "<?", "?>", "xmlns:w='x'", "&#x", "&#1096;", "\0", "\u{301}", '<w:fldChar w:fldCharType="end"/>', "</w:r>", "\u{1F600}"];
  const before = counts.ok;
  for (let n = 0; n < 1500; n++) {
    const parts = byId.get(ids[below(3)]).parts.map((one) => [...one]);
    for (let k = [1, 2, 4][below(3)]; k > 0; k--) {
      const chars = Array.from(parts[1][1]);
      chars.splice(below(chars.length), [0, 0, 1, 9][below(4)], pieces[below(pieces.length)]);
      parts[1][1] = chars.join("");
    }
    await attempt(zip(parts, { stored: true }));
  }
  assert.ok(counts.damaged > 1000 && counts.ok - before > 50, JSON.stringify(counts));
});

// --- what is written can be read (0.12.0; tests/test_written_parts.py) ----------------------------------------

const TOKENS_RE = new RegExp(
  "([^<]*)(?:(<!--(?:(?!--)[^])*-->)|(<!\\[CDATA\\[(?:(?!\\]\\]>)[^])*\\]\\]>)|<\\?(xml(?=\\s))?(?:(?!\\?>)[^])*\\?>|(<!DOCTYPE[^>\\[]*>)"
  + "|<(/?)([\\p{L}_][\\p{L}\\p{N}_.:-]*)((?:\\s+[^\\s<>=/\"']+\\s*=\\s*(?:\"[^\"<]*\"|'[^'<]*'))*)\\s*(/?)>|$)",
  "uy",
);

/**
 * The tags of a part in order, with the names of their attributes, or null for
 * what is not XML. No code of src/ reads it. Left out are what asks Excel for
 * a calculation, and xml:space.
 */
function outline(xml) {
  const out = [];
  const open = [];
  let root = false;
  TOKENS_RE.lastIndex = 0;
  if (/[\x00-\x08\x0B\x0C\x0E-\x1F]/u.test(xml)) return null;
  while (TOKENS_RE.lastIndex < xml.length) {
    const at = TOKENS_RE.lastIndex;
    const match = TOKENS_RE.exec(xml);
    if (match === null) return null;
    const [, text, , cdata, declaration, , end, name, attributes = "", empty] = match;
    if (/&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[\dA-Fa-f]+);)|\]\]>/u.test(text + attributes)) return null;
    if (!open.length && (cdata || text.trim())) return null;
    if (declaration && at + text.length) return null;
    if (name === undefined) continue;
    const keys = [...attributes.matchAll(/([^\s=]+)\s*=\s*(?:"[^"]*"|'[^']*')/gu)].map((one) => one[1]);
    if (new Set(keys).size < keys.length) return null;
    if (end) {
      if (keys.length || empty || open.pop() !== name) return null;
    } else {
      if (!open.length && root) return null;
      root = true;
      if (!empty) open.push(name);
    }
    if (!/(?:^|:)calcPr$/u.test(name)) out.push([end, name, empty, ...keys.filter((key) => key !== "xml:space")].join(" "));
  }
  return open.length || !root ? null : out;
}

/** Convert, and read each XML part that changed again: how many were read. */
async function check(parts, target, where) {
  const archive = zip(parts, { stored: true });
  const { data, report } = await convertDocument(archive, "auto", target, { lexicon });
  const before = contents(archive);
  const now = contents(data);
  assert.deepEqual([...now.keys()], [...before.keys()], where);
  let count = 0;
  for (const [name, old] of before) {
    const same = Buffer.compare(old, now.get(name)) === 0;
    assert.equal(report.parts.includes(name), !same, `${where}: ${name}`);
    if (same || !/\.(?:xml|rels|xhtml|opf|ncx)$/u.test(name)) continue;
    const tags = outline(decoder.decode(old));
    if (tags === null) continue; // not XML from the start
    assert.deepEqual(outline(decoder.decode(now.get(name))), tags, `${where}: ${name}`);
    count += 1;
  }
  return { data, report, count };
}

test("the reader of these tests: what is XML and what is not", () => {
  assert.deepEqual(outline('<?xml version="1.0"?>\n<a b="1"><c/>x<!-- - --></a>\n'), [" a  b", " c /", "/ a "]);
  for (const text of ["", "x", "<a>", "<a/><a/>", "<a></b>", '<a/>1<?xml version="1.0"?><a/>', "<a>&b;</a>", "<a b='1' b='2'/>", "<a b=1/>", "<a><</a>"]) {
    assert.equal(outline(text), null, text);
  }
});

test("x:calcPr: every state, with what may be next to it", async () => {
  const asked = '<calcPr fullCalcOnLoad="1"/>';
  const states = [
    ["", asked],
    ["<calcPr/>", asked],
    ['<calcPr calcId="1"/>', '<calcPr fullCalcOnLoad="1" calcId="1"/>'],
    ['<calcPr calcId="1" fullCalcOnLoad="0"/>', '<calcPr calcId="1" fullCalcOnLoad="1"/>'],
    ['<calcPr calcId="124519" fullCalcOnLoad="1"/>'],
    ['<calcPr calcId="1" fullCalcOnLoad="true"/>'],
    ["<calcPr fullCalcOnLoad='false' calcId='1'/>", "<calcPr fullCalcOnLoad='1' calcId='1'/>"],
    ['<calcPr fullCalcOnLoad=""/>', asked],
    ['<calcPr fullCalcOnLoad="1"></calcPr>'],
    ['<calcPr fullCalcOnLoad="0"/><calcPr calcId="2"/>', '<calcPr fullCalcOnLoad="1"/><calcPr fullCalcOnLoad="1" calcId="2"/>'],
    [`<x:calcPr xmlns:x="${X}" fullCalcOnLoad="1"/>`],
  ];
  const names = '<definedNames><definedName name="a">Varaq!$A$1</definedName></definedNames>';
  const name = "xl/workbook.xml";
  const main = (more) => `<workbook xmlns="${X}"><sheets><sheet name="Varaq" sheetId="1"/></sheets>${more}<extLst/></workbook>`;
  const page = '<sheetData><row><c t="s"><v>0</v></c><c><f>COUNTIF(A:A,"шаҳар")</f><v>1</v></c></row></sheetData>';
  for (const [old, written = old] of states) {
    for (const beside of ["", names, "<definedNames/>", "<definedNames></definedNames>", `<functionGroups/><externalReferences/>${names}`]) {
      for (const order of old && beside ? [0, 1] : [0]) {
        const more = (calculation) => main(order ? calculation + beside : beside + calculation);
        const { data } = await check(xlsx(page, [t("шаҳар")], [[name, more(old)]]), "latin_2026", old + beside);
        assert.equal(decoder.decode(contents(data).get(name)), more(written));
        assert.equal((await convertDocument(data)).report.changed, 0);
      }
    }
    // With no formula there is nothing to calculate.
    const { data } = await check(xlsx("<sheetData/>", [t("шаҳар")], [[name, main(old)]]), "latin_2026", old);
    assert.equal(decoder.decode(contents(data).get(name)), main(old));
  }
});

test("xml:space: a text that gets a space at an edge, or at both", async () => {
  // Written once, in place of the value it has; Excel does not open a
  // workbook with an attribute twice.
  const run = (space, text) => `<r><t${space}>${text}</t></r>`;
  const strings = async (runs) => {
    const { data } = await check(xlsx("<sheetData/>", [runs], []), "cyrillic", runs);
    const part = decoder.decode(contents(data).get("xl/sharedStrings.xml"));
    return [...part.matchAll(/<t([^>]*)>([^<]*)<\/t>/gu)].map(([, space, text]) => [space, text]);
  };
  for (const [space, written] of [
    ["", ' xml:space="preserve"'],
    [' xml:space="default"', ' xml:space="preserve"'],
    [" xml:space='default'", " xml:space='preserve'"],
    [' xml:space=""', ' xml:space="preserve"'],
    ['  xml:space = "preseve" ', '  xml:space = "preserve" '],
    [' a="1" xml:space="default" b="2"', ' a="1" xml:space="preserve" b="2"'],
  ]) {
    for (const [text, expected] of [
      ["-yil", " йил"],
      ["-yil 1992-", " йил 1992 "],
      ["-yil katta shahar bor edi, 1992-", " йил катта шаҳар бор эди, 1992 "],
    ]) {
      const found = await strings(run("", "1991") + run(space, text) + run("", "yil"));
      assert.deepEqual(found, [["", "1991"], [written, expected], ["", "йил"]]);
    }
  }
});

test("a part with an attribute twice is not written", async () => {
  const made = Part.prototype.result;
  try {
    for (const broken of ['<a b="1" b="1"/>', "<a><c b='1' d='2' b = '3'></c></a>", '<a b="1" c/>', "<a b=1/>"]) {
      Part.prototype.result = () => broken;
      await assert.rejects(convertDocument(zip(byId.get("xlsx-openpyxl-0").parts)), { code: "damaged" }, broken);
    }
  } finally {
    Part.prototype.result = made;
  }
});

test("every kind of document, changed at random: a DocumentError, or parts with the tags they had", async () => {
  const next = random(120224);
  const below = (n) => Math.floor(next() * n);
  const sources = cases.filter((item) => item.parts.some(([name, data]) => typeof data === "string" && data && name !== "mimetype"));
  assert.ok(sources.filter((item) => /^xlsx-(?:openpyxl|libreoffice|excel)-/u.test(item.id)).length >= 18);
  const pieces = ["<", ">", "&", ";", '"', "'", "/", "=", "<!--", "-->", "<![CDATA[", "]]>", "<?", "?>", "&#1096;", "&#x", "\0", "\u{301}", " ",
    "шаҳар", ' fullCalcOnLoad="1"', ' fullCalcOnLoad="0"', "<calcPr/>", "<definedNames/>", "<a/>", "<a>шаҳар</a>", " a='ш'", ' xml:space="default"'];
  const counts = { refused: 0, converted: 0, read: 0 };
  for (let turn = 0; turn < 2000; turn++) {
    const { id, parts: given } = sources[turn % sources.length];
    const parts = given.map((one) => [...one]);
    for (let k = [0, 1, 1, 1, 2][below(5)]; k > 0; k--) {
      const texts = parts.filter(([name, data]) => typeof data === "string" && data && name !== "mimetype");
      if (!texts.length) break; // the only one is empty by now
      const part = texts[below(texts.length)];
      const text = part[1];
      const action = below(5);
      if (action < 2) {
        // A whole element, or a tag: moved or doubled.
        const tags = [...text.matchAll(/<([^\s<>/]+)[^<>]*\/>|<([^\s<>/]+)[^<>/]*>[^<>]*<\/\2>/gu)];
        if (!tags.length) continue;
        const [one] = tags[below(tags.length)];
        const at = tags[below(tags.length)].index;
        part[1] = text.slice(0, at) + one + (action ? text.slice(at) : text.slice(at).replace(one, () => ""));
      } else {
        const a = below(text.length);
        const b = a + [1, 5, 40][below(3)];
        const at = below(text.length);
        if (action === 2) part[1] = text.slice(0, a) + text.slice(b);
        else part[1] = text.slice(0, at) + (action === 3 ? text.slice(a, b) : pieces[below(pieces.length)]) + text.slice(at);
      }
    }
    try {
      counts.read += (await check(parts, ["latin_2026", "latin_1995", "cyrillic"][below(3)], `${turn} ${id}`)).count;
      counts.converted += 1;
    } catch (error) {
      if (!(error instanceof DocumentError)) throw error;
      counts.refused += 1;
    }
  }
  assert.ok(counts.refused > 200 && counts.converted > 700 && counts.read > 1300, JSON.stringify(counts));
});

test("a part is read before it is written, and changes over one another are refused", async () => {
  const made = Part.prototype.result;
  try {
    for (const broken of ["<a>", '1<?xml version="1.0"?><a><b></a>', "<a/><a/>", "шаҳар"]) {
      Part.prototype.result = () => broken;
      await assert.rejects(convertDocument(zip(byId.get("xlsx-openpyxl-0").parts)), { code: "damaged" }, broken);
    }
  } finally {
    Part.prototype.result = made;
  }
  for (const changes of [[[3, 6, "x"], [5, 8, "y"]], [["", 3, "x"]], [[3, undefined, "x"]], [[6, 3, "x"]]]) {
    const part = new Part("<a>шаҳар</a>", new Map());
    part.changes = changes;
    assert.throws(() => part.result(), { code: "damaged" });
  }
});

// --- linear time ------------------------------------------------------------------------------------------

const equation = (xml) => `<w:p><m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">${xml}</m:oMath></w:p>`;
const mr = (text, style = "") => `<m:r>${style && `<m:rPr>${style}</m:rPr>`}<m:t>${text}</m:t></m:r>`;
const LONG = {
  // As LONG of tests/test_formulas.py (0.18.0).
  "a formula of runs": (n) => equation(mr("тез").repeat(n / 30)),
  "a formula of styles": (n) => equation((mr("тез", "<m:nor/>") + mr("v")).repeat(n / 90)),
  "a formula of one word": (n) => equation(mr("т".repeat(n))),
  "a function and arguments": (n) => equation(mr(`sin${"dx".repeat(n / 2)}`)),
  "indexes in one another": (n) => equation("<m:sub>".repeat(n / 16) + mr("тезлик") + "</m:sub>".repeat(n / 16)),
  "bases in one another": (n) => equation(`<m:e>${mr("тезлик")}`.repeat(n / 50) + "</m:e>".repeat(n / 50)),
  "one paragraph": (n) => p("шаҳар ҳақида ".repeat(n / 13)),
  "a paragraph of runs": (n) => `<w:p>${"<w:r><w:t>шаҳ</w:t></w:r>".repeat(n / 4)}</w:p>`,
  "long words of runs": (n) =>
    `<w:p>${`${"<w:r><w:t>ш</w:t></w:r>".repeat(60)}<w:r><w:tab/></w:r>`.repeat(n / 600)}</w:p>`,
  "a long tag": (n) => `<w:p w:a="${"б".repeat(n)}">${p("шаҳар").slice(5)}`,
  "a tag of attributes": (n) => `<w:p${" a='б'".repeat(n / 4)}>${p("шаҳар").slice(5)}`,
  "a tag with no end": (n) => `<w:p a='${'"'.repeat(n)}`,
  "tags with no xmlns": (n) => "<w:a/>".repeat(n / 4),
  "elements in one another": (n) => "<w:p>".repeat(n / 8) + "</w:p>".repeat(n / 8),
  "namespaces in one another": (n) =>
    Array.from({ length: n / 16 }, (_, k) => `<a xmlns:x${k}="u">`).join("") + "</a>".repeat(n / 16),
  references: (n) => `<w:p><w:r><w:t>${"&#1096;а".repeat(n / 8)}</w:t></w:r></w:p>`,
  "combining marks": (n) => p(`ш\u{306}${"\u{301}\u{316}".repeat(n / 2)}и\u{306}`),
  "open fields": (n) => `<w:p>${'<w:r><w:fldChar w:fldCharType="begin"/></w:r>'.repeat(n / 16)}</w:p>`,
};

test("convertDocument takes linear time", async () => {
  const run = (data) => convertDocument(data).catch((error) => assert.ok(error instanceof DocumentError));
  for (const [name, make] of Object.entries(LONG)) {
    await linear((n) => zip(docx(make(n)), { level: 1 }), run, 48_000, name);
  }
});

const formulaOf = (text) => xlsx(`<sheetData><row><c><f>${escaped(text)}</f></c></row></sheetData>`, [t("шаҳар")]);
const LONG_BOOKS = {
  cells: (n) => xlsx(`<sheetData><row>${'<c t="s"><v>0</v></c>'.repeat(n / 24)}</row></sheetData>`, [t("шаҳар")]),
  texts: (n) => xlsx("<sheetData/>", Array.from({ length: n / 24 }, (_, k) => t(`шаҳар ${k}`))),
  "quotes in a formula": (n) => formulaOf(`"${'"'.repeat(n)}`),
  "names in a formula": (n) => formulaOf("'".repeat(n)),
  "brackets in a formula": (n) => formulaOf("T[[а],".repeat(n / 6)),
  "calls in a formula": (n) => formulaOf("IF(".repeat(n / 3)),
  "texts in a formula": (n) => formulaOf('"<>шаҳар"&'.repeat(n / 10)),
  "groups in a formula": (n) => formulaOf('("а"&'.repeat(n / 5)),
  "arguments of a formula": (n) => formulaOf(`IFS(${'1,"а",'.repeat(n / 6)}`),
  "spaces in a formula": (n) => formulaOf(`"а"${" (".repeat(n / 2)}`),
  "arrays in a formula": (n) => formulaOf('{"а",'.repeat(n / 5)),
  ...Object.fromEntries(
    ['"', "[", "\\", '"а"', '["'].map((one) => [
      `${one} in a format`,
      (n) => {
        const types = BOOK[0][1].replace("</Types>", '<Override PartName="/xl/s.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>');
        const format = escaped(one.repeat(n / one.length)).replaceAll('"', "&quot;");
        return xlsx("<sheetData/>", [], [[BOOK[0][0], types], ["xl/s.xml", `<styleSheet xmlns="${X}"><numFmt formatCode="${format}"/></styleSheet>`]]);
      },
    ]),
  ),
  header: (n) => xlsx(`<headerFooter><oddHeader>${"&amp;Lш".repeat(n / 7)}</oddHeader></headerFooter>`),
  "quotes in a header": (n) => xlsx(`<headerFooter><oddHeader>${'&amp;"'.repeat(n / 6)}</oddHeader></headerFooter>`),
  "escapes of Excel": (n) => xlsx("<sheetData/>", [t("_x0448_".repeat(n / 7))]),
  "a list": (n) =>
    xlsx(`<dataValidations><dataValidation type="list"><formula1>"${"а,".repeat(n / 2)}"</formula1></dataValidation></dataValidations>`),
  "columns with one name": (n) => {
    const columns = Array.from({ length: n / 40 }, (_, k) => `<tableColumn name="${k % 2 ? "ш" : "ş"}${k >> 1}"/>`).join("");
    const types = BOOK[0][1].replace("</Types>", '<Override PartName="/xl/t.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml"/></Types>');
    return xlsx("<sheetData/>", [], [[BOOK[0][0], types], ["xl/t.xml", `<table xmlns="${X}" name="T">${columns}</table>`]]);
  },
};

// As LONG of tests/test_document_mend.py.
const CELL_OF = (inside) => [
  ["mimetype", "application/vnd.oasis.opendocument.spreadsheet"],
  ...byId.get("mend-ods").parts.filter(([name]) => name !== "mimetype" && name !== "content.xml"),
  [
    "content.xml",
    byId.get("mend-ods").parts.find(([name]) => name === "content.xml")[1].replace(
      /<office:spreadsheet>.*<\/office:spreadsheet>/su,
      () => `<office:spreadsheet><table:table><table:table-row><table:table-cell office:value-type="string">${inside}</table:table-cell></table:table-row></table:table></office:spreadsheet>`,
    ),
  ],
];
const LONG_MENDED = {
  "marks over runs": (n) => docx(`<w:p>${"<w:r><w:t>bo </w:t></w:r><w:r><w:t>‘yicha </w:t></w:r>".repeat(n / 50)}</w:p>`),
  "words over line breaks": (n) => docx(`<w:p><w:r>${"<w:t>lar masa-</w:t><w:br/>".repeat(n / 25)}</w:r></w:p>`),
  "line breaks and nothing else": (n) => docx(`<w:p><w:r><w:t>a-</w:t>${"<w:br/>".repeat(n / 7)}</w:r></w:p>`),
  "pictures in words": (n) => docx(`<w:p><w:r>${"<w:t>bo</w:t><w:drawing/><w:t>‘yicha o ‘zi</w:t>".repeat(n / 50)}</w:r></w:p>`),
  "characters that do not show": (n) => docx(p(`a${"\u200b".repeat(n)}b`)),
  "paragraphs of a cell": (n) => CELL_OF("<text:p>masa-</text:p><text:p>lani</text:p>".repeat(n / 50)),
  "empty paragraphs of a cell": (n) => CELL_OF(`<text:p>a</text:p>${"<text:p/>".repeat(n / 9)}`),
};

test("a document that is mended takes linear time", async () => {
  const run = (data) => convertDocument(data, "auto", "cyrillic", { mend: true });
  for (const [name, make] of Object.entries(LONG_MENDED)) {
    await linear((n) => zip(make(n), { level: 1 }), run, 48_000, name);
  }
});

test("a page that is mended takes linear time", async () => {
  const run = (data) => convertDocument(data, "auto", "cyrillic", { mend: true, format: "html" });
  for (const one of ["masa-<br>\n lani ", "<br>\n", "\n ", "<\u200b"]) {
    await linear((n) => encoder.encode(`<p>a${one.repeat(n / one.length)}b</p>`), run, 48_000, JSON.stringify(one));
  }
});

test("a workbook takes linear time", async () => {
  const run = async (data) => assert.equal((await convertDocument(data)).report.format, "xlsx");
  for (const [name, make] of Object.entries(LONG_BOOKS)) {
    await linear((n) => zip(make(n), { level: 1 }), run, 48_000, name);
  }
});

const LONG_PAGES = {
  text: "шаҳар ҳақида ", tags: "<b>ш</b>", open: "<div>", attributes: "<p title='ш' title=ш a>", quotes: "<p a=\"'", comments: "<!-- ш -->",
  "short comments": "<!-->", "open scripts": "<script>", scripts: "<script></script>", titles: "<title>ш</title>", code: "<code>",
  deleted: "<del>ш", references: "&#1096;", ampersands: "&", "less-than": "<", closing: "</p>", svg: "<svg><![CDATA[ш]]>",
  instructions: "<?php ?>", declarations: "<!a>", spaces: "<p   =   ", runs: "ш<i>",
};

test("a page takes linear time", async () => {
  const run = (data) => convertDocument(data, "auto", "latin_2026", { format: "html" });
  for (const [name, one] of Object.entries(LONG_PAGES)) {
    await linear((n) => encoder.encode(one.repeat(n / one.length)), run, 48_000, name);
  }
});

const TIME = "00:01.000 --> 00:02.000";
const LONG_TEXTS = {
  "srt cues": ["srt", `00:${TIME}\nшаҳар\n\n`],
  "srt one cue": ["srt", "шаҳар ҳақида\n", `00:${TIME}\n`],
  "srt tags": ["srt", "<i>ш{\\i0}", `00:${TIME}\n`],
  "srt open": ["srt", "<i{\\", `00:${TIME}\n`],
  "vtt open": ["vtt", "<", `WEBVTT\n\n${TIME}\n`],
  "vtt notes": ["vtt", "NOTE\nшаҳар\n\n", "WEBVTT\n\n"],
  "po entries": ["po", 'msgid "a"\nmsgstr "шаҳар"\n'],
  "po strings": ["po", '"ш"\n', 'msgid "a"\nmsgstr '],
  "po escapes": ["po", "\\n\\101", 'msgid "a"\nmsgstr "', '"'],
  "json list": ["json", '"шаҳар",', "[", "1]"],
  "json escapes": ["json", "\\u0448", '"', '"'],
  "json open": ["json", '{"a":['],
  "json names": ["json", "$t(@:$", '"', '"'],
};

test("a text file takes linear time", async () => {
  for (const [name, [format, one, before = "", after = ""]] of Object.entries(LONG_TEXTS)) {
    const run = (data) =>
      convertDocument(data, "auto", "latin_2026", { format }).catch((error) => assert.equal(error.code, "damaged"));
    await linear((n) => encoder.encode(before + one.repeat(n / one.length) + after), run, 48_000, name);
  }
});

test("a paragraph of 1,000,000 letters, and one of 100,000 runs", async () => {
  let result = await convertDocument(zip(docx(p("шаҳар ҳақида ".repeat(77_000)))));
  assert.equal(paragraphs(result.data)[0][0], "şahar haqida ".repeat(77_000));
  result = await convertDocument(zip(docx(p(...Array.from({ length: 100_000 }, (_, n) => (n % 2 ? "аҳар " : "ш"))))));
  assert.equal(paragraphs(result.data)[0].join("|"), Array.from({ length: 50_000 }, () => "ş|ahar ").join("|"));
  // One word over all the runs: longer than a word is, so the first run has it.
  result = await convertDocument(zip(docx(p(...Array.from({ length: 100_000 }, () => "ш")))));
  const [first, ...others] = paragraphs(result.data)[0];
  assert.ok(first === "ş".repeat(100_000) && others.length === 99_999 && others.every((text) => text === ""));
});

test("more than 100 combining marks in a row are left as they are", async () => {
  const text = `ша${"\u{301}".repeat(101)}ҳар`;
  assert.deepEqual(paragraphs((await convertDocument(zip(docx(p(text) + p("шаҳар"))))).data), [[text], ["şahar"]]);
  const fewer = `ша${"\u{301}".repeat(100)}ҳар`;
  assert.deepEqual(paragraphs((await convertDocument(zip(docx(p(fewer))))).data), [[lib.convert(fewer)]]);
});

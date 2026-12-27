// Changes in 0.17.0. The same tables as tests/test_changes_0_17_0.py, whose
// head describes the changes.
//
// A. Families of scientific terms: roots that the table finds inside a word too
//    (intraserebral интрацеребрал, reinfeksiya реинфекция, mielit миелит,
//    appendektomiya аппендэктомия, multivitamin мультивитамин), the fifth
//    argument of Lexicon.
// B. The wish of a verb and more of what closes a form (borgim, teggim,
//    borsamikan, kimdirga): the forms fixture. More of т + с (ketsaydinglar
//    кетсайдинглар, tijoratsaroy тижоратсарой), and kunitsa, ostritsa,
//    indometatsin with ц.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { CYRILLIC, LATIN_1995, LATIN_2026, convert, convertDetailed, toCyrillic } from "../src/index.js";
import { isForm, stems } from "../src/forms.js";
import { lexicon } from "../src/lexicon.js";
import { Lexicon } from "../src/rules.js";
import { linear } from "./support.js";

const cyrillic = (text) => toCyrillic(text, { lexicon });

function rows(name) {
  const text = readFileSync(new URL(`../../evaluation/terms-2026-12/${name}`, import.meta.url), "utf8");
  return text.split("\n").filter((line) => line && !line.startsWith("#")).slice(1).map((line) => line.split("\t"));
}

// --- A: the files ----------------------------------------------------------------------------

test("A: every term of the table", () => {
  const terms = rows("terms.tsv");
  assert.equal(terms.length, 462);
  for (const change of [(s) => s, (s) => s[0].toUpperCase() + s.slice(1), (s) => s.toUpperCase()]) {
    assert.deepEqual(terms.filter(([latin, cyrl]) => cyrillic(change(latin)) !== change(cyrl)), []);
  }
});

test("A: the families are the file", () => {
  const families = rows("families.tsv");
  assert.deepEqual(lexicon.families, families.map((row) => row.slice(1, 5)));
  assert.ok(Object.isFrozen(lexicon.families) && lexicon.families.every(Object.isFrozen));
  for (const [, , , , , latin, cyrl] of families) {
    assert.equal(cyrillic(latin), cyrl);
    assert.equal(cyrillic(latin.toUpperCase()), cyrl.toUpperCase());
    assert.equal(cyrillic(`${latin}lar`), `${cyrl}лар`);
  }
});

// --- A: words that are in no file --------------------------------------------------------------

const FAMILY_WORDS = [
  // ц
  ["sitoliz, sitopeniya, immunositokimyo", "цитолиз, цитопения, иммуноцитокимё"],
  ["mikrosefal, braxisefaliya, sefalotoraks", "микроцефал, брахицефалия, цефалоторакс"],
  ["polisiklik, siklooksigenaza, siklotron", "полициклик, циклооксигеназа, циклотрон"],
  ["infraserebral, serebrovaskulit", "инфрацеребрал, цереброваскулит"],
  ["endoservitsit, servikobraxial", "эндоцервицит, цервикобрахиал"],
  ["giperkalsiyemiya, giperkalsemiya, kalsifikat", "гиперкальциемия, гиперкальциемия, кальцификат"],
  ["bakteritsid, insektitsidlar, virutsid", "бактерицид, инсектицидлар, вируцид"],
  // кц, пц
  ["superinfeksiya, dezinfeksiya, dezinfeksiyalash", "суперинфекция, дезинфекция, дезинфекциялаш"],
  ["vazokonstriksiya, dissektsiya, transseksiya", "вазоконстрикция, диссекция, транссекция"],
  ["nosisepsiya, notsitsepsiya, retseptiv", "ноцицепция, ноцицепция, рецептив"],
  // е
  ["mielografiya, meningomiyelit, mieloid", "миелография, менингомиелит, миелоид"],
  ["piyelit, pieloektaziya, koeffitsient", "пиелит, пиелоэктазия, коэффициент"],
  // э
  ["tonzillektomiya, laminektomiya, gisterektomiya", "тонзиллэктомия, ламинэктомия, гистерэктомия"],
  // ь
  ["multisentrik, multifokal, ultratovushli", "мультицентрик, мультифокал, ультратовушли"],
  ["sulfasalazin, sulfometoksazol, valvulotomiya", "сульфасалазин, сульфометоксазол, вальвулотомия"],
  ["salmonellalar, SALMONELLYOZGA", "сальмонеллалар, САЛЬМОНЕЛЛЁЗГА"],
];

// Words that have the letters of a root and not the root.
const LEFT_ALONE = [
  ["sitora, Sitora, sitoralar, sitogʻ, yassitogʻ", "ситора, Ситора, ситоралар, ситоғ, ясситоғ"],
  ["sirka, sirkor, sirkalash, sirkasi", "сирка, сиркор, сиркалаш, сиркаси"],
  ["serob, servis, serjant, seriya, sessiya, sensor", "сероб, сервис, сержант, серия, сессия, сенсор"],
  ["sifat, silliq, kalit, kalitlar, sentabr", "сифат, силлиқ, калит, калитлар, сентябрь"],
  ["simob, sistema, sigir, sinov, sinfiy", "симоб, система, сигир, синов, синфий"],
  ["refleksiya, fleksiya, apopleksiya", "рефлексия, флексия, апоплексия"],
  ["gipoksiya, ataksiya, anafilaksiya, profilaktika", "гипоксия, атаксия, анафилаксия, профилактика"],
  ["epilepsiya, biopsiya, sepsis, aseptik, antiseptik", "эпилепсия, биопсия, сепсис, асептик, антисептик"],
  ["kesiklik, toksiklik, mumsiklik, trusiklar", "кесиклик, токсиклик, мумсиклик, трусиклар"],
  ["valvala, sulton, algol, kultepa, multfilm", "валвала, султон, алгол, култепа, мультфильм"],
  ["fonendoskop, densitometr, eksiton, oksitotsin", "фонендоскоп, денситометр, экситон, окситоцин"],
  ["bemisli, tinglovchilar, saksovul, taksiga", "бемисли, тингловчилар, саксовул, таксига"],
];

test("A: families in words that are in no file, and words that are left alone", () => {
  for (const [latin, cyrl] of [...FAMILY_WORDS, ...LEFT_ALONE]) {
    assert.equal(cyrillic(latin), cyrl);
    assert.equal(cyrillic(latin.toUpperCase()), cyrl.toUpperCase());
  }
  for (const [latin, cyrl] of FAMILY_WORDS) {
    assert.equal(convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC, { lexicon }), cyrl);
  }
});

test("A: both spellings, with suffixes too", () => {
  for (const [one, other, cyrl] of [
    ["mikrosirkulyatsiya", "mikrotsirkulyatsiya", "микроциркуляция"],
    ["pielonefrit", "piyelonefrit", "пиелонефрит"],
    ["kontrasepsiya", "kontratsepsiya", "контрацепция"],
    ["gidrosefaliya", "gidrotsefaliya", "гидроцефалия"],
    ["nutrient", "nutriyent", "нутриент"],
    ["mielit", "miyelit", "миелит"],
    ["gipokalsemiya", "gipokalsiyemiya", "гипокальциемия"],
  ]) {
    for (const [suffix, written] of [["", ""], ["ni", "ни"], ["larning", "ларнинг"], ["da", "да"]]) {
      assert.equal(cyrillic(one + suffix), cyrl + written);
      assert.equal(cyrillic(other + suffix), cyrl + written);
    }
  }
  assert.equal(cyrillic("sitokinlarning, Mielitda, VALVULITNI"), "цитокинларнинг, Миелитда, ВАЛЬВУЛИТНИ");
});

test("A: where a word and its suffix meet", () => {
  const borders = rows("borders.tsv");
  assert.equal(borders.length, 154);
  for (const change of [(s) => s, (s) => s[0].toUpperCase() + s.slice(1), (s) => s.toUpperCase()]) {
    assert.deepEqual(borders.filter(([latin, cyrl]) => cyrillic(change(latin)) !== change(cyrl)), []);
  }
});

test("A: a suffix changes nothing before it", () => {
  const suffixes = [
    ["lar", "лар"], ["i", "и"], ["ini", "ини"], ["ining", "ининг"], ["im", "им"], ["ingiz", "ингиз"], ["larimizdan", "ларимиздан"],
    ["li", "ли"], ["lik", "лик"], ["siz", "сиз"], ["chi", "чи"], ["cha", "ча"], ["dagi", "даги"], ["niki", "ники"], ["dir", "дир"],
    ["mi", "ми"], ["roq", "роқ"], ["ga", "га"],
  ];
  const words = [
    // terms
    ["gentamisin", "гентамицин"], ["eritromisin", "эритромицин"], ["penisillin", "пенициллин"], ["doksisiklin", "доксициклин"],
    ["gliserin", "глицерин"], ["glisin", "глицин"], ["leysin", "лейцин"], ["antasid", "антацид"], ["fungisid", "фунгицид"],
    ["sianid", "цианид"], ["kalsitonin", "кальцитонин"], ["bulbar", "бульбар"], ["pnevmoimpuls", "пневмоимпульс"], ["silfon", "сильфон"],
    ["nutrient", "нутриент"], ["multik", "мультик"], ["absess", "абсцесс"], ["insiziv", "инцизив"],
    // words that end as a root begins
    ["nemis", "немис"], ["kesik", "кесик"], ["kanal", "канал"], ["usul", "усул"], ["qabul", "қабул"], ["laplasian", "лапласиан"],
    ["marketpleys", "маркетплейс"], ["haykal", "ҳайкал"], ["bepul", "бепул"], ["asos", "асос"], ["raqam", "рақам"],
  ];
  for (const [latin, cyrl] of words) {
    for (const [suffix, written] of suffixes) assert.equal(cyrillic(latin + suffix), cyrl + written);
  }
  const ofVerbs = [
    ["sin", "син"], ["sinmi", "синми"], ["sinlarki", "синларки"], ["sa", "са"], ["sami", "сами"], ["san", "сан"], ["ib", "иб"],
    ["ish", "иш"], ["ishidan", "ишидан"], ["magan", "маган"],
  ];
  const verbs = [
    ["tirkal", "тиркал"], ["tikal", "тикал"], ["isit", "исит"], ["kesil", "кесил"], ["sanal", "санал"], ["yoʻqol", "йўқол"],
  ];
  for (const [latin, cyrl] of verbs) {
    for (const [suffix, written] of ofVerbs) assert.equal(cyrillic(latin + suffix), cyrl + written);
  }
  assert.equal(cyrillic("multik, multiklarda, multikultural, multikomponent"), "мультик, мультикларда, мультикультурал, мультикомпонент");
});

test("A: only from Latin to Cyrillic, and only with the table", () => {
  assert.equal(toCyrillic("intraserebral"), "интрасеребрал");
  assert.equal(convert("интрацеребрал, миелит, реинфекция", CYRILLIC, LATIN_1995), "intratserebral, miyelit, reinfeksiya");
  assert.equal(convert("intraserebral", LATIN_1995, LATIN_2026, { lexicon }), "intraserebral");
  const words = convertDetailed("Gidrosefaliyada intraserebral", LATIN_1995, CYRILLIC, { lexicon });
  assert.equal(words.map((word) => word.result).join(""), "Гидроцефалияда интрацеребрал");
});

// --- A: the families argument of Lexicon --------------------------------------------------------

test("A: findFamilies", () => {
  const families = [["", "sefal", "", "цефал"], ["^", "sit", "(?=o)", "цит"], ["", "sid", "(?=~)", "цид"], ["", "sefa", "", "x"]];
  const table = new Lexicon("neyro нейро\n", "", [], [], families);
  assert.deepEqual(table.families[1], ["^", "sit", "(?=o)", "цит"]);
  assert.deepEqual(table.findFamilies("mikrosefaliya"), [[5, 10, "цефал"]]);
  assert.deepEqual(table.findFamilies("sitosefal"), [[0, 3, "цит"], [4, 9, "цефал"]]);
  assert.deepEqual(table.findFamilies("sitosefal", 1), [[4, 9, "цефал"]]);
  assert.deepEqual(table.findFamilies("bosit"), []);
  assert.deepEqual(table.findFamilies(""), []);
  assert.deepEqual(table.findFamilies("gomisidlarning"), [[4, 7, "цид"]]);
  assert.deepEqual(table.findFamilies("sidor"), []);
  assert.equal(convert("neyrosefal", LATIN_1995, CYRILLIC, { lexicon: table }), "нейроцефал");
  const letters = new Lexicon("", "", [], [], [["", "s", "", "ц"]]);
  assert.equal(convert("asosh", LATIN_1995, CYRILLIC, { lexicon: letters }), "ацош");
  assert.deepEqual(new Lexicon("").families, []);
  assert.deepEqual(new Lexicon("").findFamilies("sefal"), []);
});

test("A: families that are refused", () => {
  for (const [families, error] of [
    ["sefal", TypeError],
    [null, TypeError],
    [[["sefal", "цефал"]], TypeError],
    [[["", "", "", "цефал"]], TypeError],
    [[["", "sefal", "", ""]], TypeError],
    [[["", "sefal", null, "цефал"]], TypeError],
    [[["", "(sefal)", "", "цефал"]], RangeError],
    [[["(?<=(a))", "sefal", "", "цефал"]], RangeError],
    [[["", "s?", "", "ц"]], RangeError],
  ]) {
    assert.throws(() => new Lexicon("", "", [], [], families), error);
  }
});

test("A: linear time of the families", async () => {
  for (const piece of ["sefal", "sid", "seps", "sito", "siklsi", "ens", "sillinlar", "kals"]) {
    const make = (n) => piece.repeat(n).slice(0, n);
    await linear(make, (text) => lexicon.findFamilies(text), 20_000);
    await linear(make, cyrillic, 4_000);
  }
});

// --- B: t + s -----------------------------------------------------------------------------------

test("B: t + s", () => {
  for (const [latin, cyrl] of [
    ["ketsaydinglar, ketsaydingizlar, aytsaydinglar", "кетсайдинглар, кетсайдингизлар, айтсайдинглар"],
    ["ketsaydikan, yotsaydikanmi, ketsaydimikan", "кетсайдикан, ётсайдиканми, кетсайдимикан"],
    ["ketsanglarki, ketsanglar, ketsangizlar, ketsangizlarchi", "кетсангларки, кетсанглар, кетсангизлар, кетсангизларчи"],
    ["tijoratsaroy, tijoratsaroyi, tijoratsaroylarida", "тижоратсарой, тижоратсаройи, тижоратсаройларида"],
    ["oziqovqatsanoat, goʻshtsutsanoat", "озиқовқатсаноат, гўштсутсаноат"],
    // and ц
    ["kunitsa, kunitsalar, ostritsa, ostritsaning", "куница, куницалар, острица, острицанинг"],
    ["yedinitsa, pshenitsa, mokritsa", "единица, пшеница, мокрица"],
    ["indometatsin, indometatsinni, karbetotsin", "индометацин, индометацинни, карбетоцин"],
    ["litsey, konsert, abzats, abzatsi", "лицей, концерт, абзац, абзаци"],
  ]) {
    assert.equal(cyrillic(latin), cyrl);
    assert.equal(cyrillic(latin.toUpperCase()), cyrl.toUpperCase());
    assert.equal(convert(convert(latin, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC, { lexicon }), cyrl);
    if (!latin.includes("konsert")) assert.equal(toCyrillic(latin), cyrl);
  }
});

// --- D: five more abbreviations, and the measure of time ----------------------------------------

test("D: REV, TAXE, VEJX, MGES and MET", () => {
  for (const [latin, cyrl] of [
    ["REV, REVni, REVGA", "РЭВ, РЭВни, РЭВГА"],
    ["TAXE usuli, TAXEdan", "ТАХЭ усули, ТАХЭдан"],
    ["VEJX, VEJXning", "ВЭЖХ, ВЭЖХнинг"],
    ["MGES, MGESlar, GES", "МГЭС, МГЭСлар, ГЭС"],
    ["MET, METlarda", "МЭТ, МЭТларда"],
  ]) {
    assert.equal(cyrillic(latin), cyrl);
    assert.equal(toCyrillic(latin), cyrl);
    assert.equal(convert(latin, LATIN_1995, LATIN_2026), latin);
    for (const target of [LATIN_1995, LATIN_2026]) assert.equal(convert(cyrl, CYRILLIC, target), latin);
  }
  assert.equal(cyrillic("met, Rev, METRO, METAN, REVMATIZM"), "мет, Рев, МЕТРО, МЕТАН, РЕВМАТИЗМ");
});

test("D: pauses do not fail linear work", async () => {
  // 30 ms in each of the first runs of the long text. Python's test has quadratic work too, which fails.
  let pauses = 12;
  const run = (n) => {
    const end = process.cpuUsage().user + (n === 2400 && pauses-- > 0 ? 30_000 : 0);
    let sum = 0;
    for (let i = 0; i < 50 * n; i++) sum += Math.sqrt(i);
    while (process.cpuUsage().user < end) sum += 1;
    return sum;
  };
  await linear((n) => n, run, 1200);
  assert.ok(pauses <= 0);
});

test("B: linear time of t + s", async () => {
  for (const piece of ["sanoat", "saroylar", "saydikan", "sanglar", "tsin"]) {
    await linear((n) => `ket${piece.repeat(n).slice(0, n)}`, cyrillic, 4_000);
  }
});

// --- B: forms -----------------------------------------------------------------------------------

test("B: the wish of a verb", () => {
  const words = new Set(["bor", "bormoq", "ekmoq", "egmoq", "bildirgi", "bilmoq", "yangi", "yanmoq"]);
  assert.deepEqual(stems("borgim", words), ["bormoq"]);
  // The rules of 1995, § 37: k after k, q after q, and g after anything else, g and gʻ too.
  assert.deepEqual(stems("Экким", words), ["ekmoq"]);
  assert.deepEqual(stems("Эггим", words), ["egmoq"]);
  assert.ok(isForm("йиғгиси", "yigʻmoq") && isForm("yigʻgisi", "yigʻmoq") && !isForm("yiqqisi", "yigʻmoq"));
  assert.deepEqual(stems("yangisi", words), ["yangi", "yanmoq"]);
  assert.deepEqual(stems("bildirgisi", words), ["bildirgi", "bilmoq"]);
  assert.ok(isForm("БОРГИНГИЗ", "bormoq") && isForm("uxlagisi", "ухламоқ"));
});

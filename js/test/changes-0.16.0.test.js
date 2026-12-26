// Changes in 0.16.0. The same tables as tests/test_changes_0_16_0.py, whose
// head describes the changes.
//
// A. Abbreviations of Uzbek, UZBEK_ABBREVIATIONS of ../src/tables.js: YTT ЯТТ,
//    GES ГЭС, МЧЖ MChJ, in every direction and in capitals only; DXX ДХХ, but
//    DXX yil; TS is ТС in a short word all in capitals; no mark between an
//    abbreviation and a suffix in Cyrillic (AQSh'ga АҚШга).
// B. More misspelt loanwords (reestr реестр), and t + s where two parts meet
//    (sportsmen спортсмен), in the table of stems; -soz, -sifat and -sira- after
//    a t by the rules (soatsoz соатсоз), and the endings of a verb and -san
//    (ketsaydi кетсайди, yigitsan йигитсан); emasmisiz is a form of emoq.
// C. With derived: true, stems() does not read boshlik where the list has
//    boshliq, metallli for metalli, nor yozmoqli.
// D. stems() reads an abbreviation of two capitals (PQda), and a Russian word in
//    an Uzbek sentence does not make it Russian for russianSpans(). known() is
//    in Python only.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  CYRILLIC,
  LATIN_1995,
  LATIN_2026,
  convert,
  convertDetailed,
  convertName,
  migrationReport,
  normalize,
  russianSpans,
  segments,
  toAscii,
  toCyrillic,
  validate,
} from "../src/index.js";
import { stems } from "../src/forms.js";
import { lexicon } from "../src/lexicon.js";
import { NOT_UZBEK_ENDINGS, UZBEK_ENDINGS, UZBEK_WORDS } from "../src/russian.js";
import { TS_SHORT_WORDS, UZBEK_ABBREVIATIONS } from "../src/tables.js";
import { readFixture, sha256 } from "./support.js";

// --- A: the list ----------------------------------------------------------------------------

const SUFFIXES = [["lar", "лар"], ["ga", "га"], ["ning", "нинг"], ["da", "да"], ["dagi", "даги"], ["i", "и"]];

test("A: every abbreviation in every direction, alone and with suffixes", () => {
  assert.equal(UZBEK_ABBREVIATIONS.length, 46); // 41 in 0.16.0, 5 more in 0.17.0
  for (const options of [{ lexicon }, {}]) {
    for (const [latin, cyrillic] of UZBEK_ABBREVIATIONS) {
      const forms = { [LATIN_1995]: latin, [CYRILLIC]: cyrillic, [LATIN_2026]: convert(latin, LATIN_1995, LATIN_2026) };
      for (const [source, text] of Object.entries(forms)) {
        for (const [target, expected] of Object.entries(forms)) {
          assert.equal(convert(text, source, target, options), expected);
          for (const [ending, written] of SUFFIXES) {
            const given = text + (source === CYRILLIC ? written : ending);
            const wanted = expected + (target === CYRILLIC ? written : ending);
            assert.equal(convert(given, source, target, options), wanted);
            if (["DXXI", "MXXI"].includes(given.toUpperCase())) continue; // numerals
            assert.equal(convert(given.toUpperCase(), source, target, options), wanted.toUpperCase());
          }
        }
      }
    }
  }
});

const TO_CYRILLIC = [
  ["DTS talablari", "ДТС талаблари"],
  ["ATSlar", "АТСлар"],
  ["YTT sifatida", "ЯТТ сифатида"],
  ["YIDXPga", "ЯИДХПга"],
  ["TDYU rektori", "ТДЮУ ректори"],
  ["GES, SES, MEK, MAGATE", "ГЭС, СЭС, МЭК, МАГАТЭ"],
  ["MChJ, MCHJ, MChJning, MCHJning", "МЧЖ, МЧЖ, МЧЖнинг, МЧЖнинг"],
  ["QYoSV, SNiP, SNiPga, SNiPʼga", "ҚЙоСВ, СНиП, СНиПга, СНиПга"],
  ["MEKka, TEQQqa", "МЭКка, ТЭҚҚқа"],
  ["GES-1, «GES», 'DTS', ATS-32", "ГЭС-1, «ГЭС», 'ДТС', АТС-32"],
  ["ges, met, ytt, Ytt, Ges", "гес, мет, йтт, Йтт, Гес"],
  ["TESLA, SESSIYA, MEKKA, TEOREMA, PETROV", "ТЕСЛА, СЕССИЯ, МЕККА, ТЕОРЕМА, ПЕТРОВ"],
  ["SESHANBA, TESHIK, GRESIYA", "СЕШАНБА, ТЕШИК, ГРЕСИЯ"],
  // TS in a short word in capitals.
  ["OITS, OITSga", "ОИТС, ОИТСга"],
  ["RTS, RTSga, UTS, JOʻTS, KVTS", "РТС, РТСга, УТС, ЖЎТС, КВТС"],
  ["TST, TSR", "ТСТ, ТСР"],
  ["KONSTITUTSIYA, LITSEY, TSEX, SOTSIAL, TSIRK", "КОНСТИТУЦИЯ, ЛИЦЕЙ, ЦЕХ, СОЦИАЛ, ЦИРК"],
  ["LITSENZIYA, STANSIYA, AKTSIZ, SITSILIYA", "ЛИЦЕНЗИЯ, СТАНЦИЯ, АКЦИЗ, СИЦИЛИЯ"],
  ["BLITS, SPETS, LITSA, PITSA, KATS", "БЛИЦ, СПЕЦ, ЛИЦА, ПИЦЦА, КАЦ"],
  ["rts, Rts", "рц, Рц"],
];

test("A: abbreviations to Cyrillic, and TS in capitals", () => {
  for (const [text, cyrillic] of TO_CYRILLIC) {
    assert.equal(convert(text, LATIN_1995, CYRILLIC, { lexicon }), cyrillic);
    assert.equal(toCyrillic(text, { lexicon }), cyrillic);
    assert.equal(convert(convert(text, LATIN_1995, LATIN_2026), LATIN_2026, CYRILLIC, { lexicon }), cyrillic);
  }
  for (const word of TS_SHORT_WORDS) assert.ok(toCyrillic(word.toUpperCase(), { lexicon }).includes("Ц"), word);
});

const FROM_CYRILLIC = [
  ["МЧЖнинг", "MChJning", "MÇJning"],
  ["ЯТТ, ЯИДХП, АЁҚШ, ТДЮУ", "YTT, YIDXP, AYQSH, TDYU", "YTT, YIDXP, AYQŞ, TDYU"],
  ["ДХХнинг, ТЭЦга, ШЭС", "DXXning, TETSga, SHES", "DXXning, TETSga, ŞES"],
  ["МЧЖЛАР, ЯТТНИНГ", "MCHJLAR, YTTNING", "MÇJLAR, YTTNING"],
  ["ятт, Ятт, юсти", "yatt, Yatt, yusti", "yatt, Yatt, yusti"],
  ["АҚШда", "AQSHda", "AQŞda"],
];

test("A: abbreviations from Cyrillic and from 2026", () => {
  for (const [cyrillic, latin1995, latin2026] of FROM_CYRILLIC) {
    assert.equal(convert(cyrillic, CYRILLIC, LATIN_1995), latin1995);
    assert.equal(convert(cyrillic, CYRILLIC, LATIN_2026), latin2026);
    assert.equal(convert(cyrillic, CYRILLIC, CYRILLIC), cyrillic);
  }
  assert.equal(convert("MÇJ, ŞESga", LATIN_2026, LATIN_1995), "MChJ, SHESga");
  assert.equal(convert("MCHJ, MChJ", LATIN_1995, LATIN_1995), "MCHJ, MChJ");
});

// BYD is a make of cars, and stays; БЮД goes by the rules, both ways.
const BYD = [
  ["BYD avtomobili", "BYD автомобили"],
  ["BYDga, BYDning, BYDlar, BYD'da", "BYDга, BYDнинг, BYDлар, BYDʼда"],
  ["BYD, «BYD», BYD-avtomobil", "BYD, «BYD», BYD-автомобиль"],
  ["BYUD, BYUDga, BYUDNING", "БЮД, БЮДга, БЮДНИНГ"],
];

test("A: BYD stays as it is", () => {
  for (const [latin, cyrillic] of BYD) {
    for (const source of [LATIN_1995, LATIN_2026, "auto"]) {
      assert.equal(convert(latin, source, CYRILLIC, { lexicon }), cyrillic);
    }
    const canonical = latin.replace("'", "ʼ");
    for (const target of [LATIN_1995, LATIN_2026]) {
      assert.equal(convert(cyrillic, CYRILLIC, target), canonical);
      assert.equal(convert(latin, LATIN_1995, target), canonical);
    }
  }
});

test("A: ts-split gives both readings", () => {
  const short = ({ result, confidence, reasons, alternatives }) => [result, confidence, [...reasons], [...alternatives]];
  assert.deepEqual(convertDetailed("RTS", "auto", CYRILLIC, { lexicon }).map(short), [
    ["РТС", "ambiguous", ["ts-split"], ["РЦ"]],
  ]);
  assert.deepEqual(convertDetailed("YTTlar", "auto", CYRILLIC, { lexicon }).map(short), [["ЯТТлар", "certain", [], []]]);
});

// --- A: DXX and MXX -----------------------------------------------------------------------

const NUMERALS = [
  ["DXX, MXX, DXXga, MXXning", "ДХХ, МХХ, ДХХга, МХХнинг"],
  ["Oʻzbekiston Respublikasi DXX", "Ўзбекистон Республикаси ДХХ"],
  ["DXX va MXX xodimlari, DXX boʻlimi", "ДХХ ва МХХ ходимлари, ДХХ бўлими"],
  ["XXI asr, XIX, MMXXVI", "XXI аср, XIX, MMXXVI"],
  ["DXX yil, DXX-yil, DXX YIL, MXX asrda, DXX bob", "DXX йил, DXX-йил, DXX ЙИЛ, MXX асрда, DXX боб"],
  ["DXIX–DXX, MXIX, MXX va MXXI", "DXIX–DXX, MXIX, MXX ва MXXI"],
];

test("A: DXX and MXX are abbreviations, and numerals beside a word that says so", () => {
  for (const [text, cyrillic] of NUMERALS) {
    assert.equal(convert(text, LATIN_1995, CYRILLIC, { lexicon }), cyrillic);
    assert.equal(toCyrillic(text, { lexicon }), cyrillic);
  }
});

// --- A: the mark between an abbreviation and a suffix ------------------------------------------

const MARKS = [
  ["MChJʼning", "МЧЖнинг"],
  ["AQSh'ga", "АҚШга"],
  ["AQSHʼda", "АҚШда"],
  ["BMT’dagilar", "БМТдагилар"],
  ["BMK`ka", "БМКка"],
  ["OʻzMU'ga", "ЎзМУга"],
  ["RTS'ga", "РТСга"],
  ["MAʼno, SANʼat", "МАЪно, САНЪат"],
  ["TOGʻga", "ТОҒга"],
  ["maʼno, sanʼat", "маъно, санъат"],
  ["'BMT', 'BMTga'", "'БМТ', 'БМТга'"],
  ["PDF'ga", "PDFʼга"],
];

test("A: Cyrillic has no mark before a suffix, Latin keeps it", () => {
  for (const [text, cyrillic] of MARKS) assert.equal(convert(text, LATIN_1995, CYRILLIC, { lexicon }), cyrillic);
  for (const mark of ["ʻ", "ʼ", "’", "‘", "´", "ʹ", "'", "`"]) {
    assert.equal(toCyrillic(`MChJ${mark}ning`, { lexicon }), "МЧЖнинг");
    assert.equal(toCyrillic(`AQSh${mark}ga`, { lexicon }), "АҚШга");
  }
  assert.equal(convert("MChJʼning, AQSh'ga, TEO'ga", LATIN_1995, LATIN_2026), "MÇJʼning, AQŞʼga, TEOʼga");
  assert.equal(convert("MÇJʼning, AQŞʼga, TEOʼga", LATIN_2026, LATIN_1995), "MChJʼning, AQSHʼga, TEOʻga");
  assert.equal(convert("AQSh'ga", LATIN_1995, LATIN_1995), "AQShʼga");
});

// --- A: the other functions --------------------------------------------------------------------

test("A: the keys do not change, nor the names", () => {
  assert.deepEqual(["ЯТТ", "YTT"].map((word) => normalize(word)), ["yatt", "ytt"]);
  assert.deepEqual(["ДХХ", "DXX", "МЧЖ", "MChJ", "MÇJ"].map((word) => normalize(word)), ["dxx", "dxx", "mchj", "mchj", "mchj"]);
  assert.equal(toAscii("МЧЖ, ЯТТ"), "MChJ, YTT");
  assert.deepEqual(validate("МЧЖ", LATIN_1995), [[0, 3, "cyrillic-word", "MChJ"]]);
  assert.deepEqual(migrationReport("MChJning, YTTlar").check, []);
  assert.deepEqual(segments("QYoSV va SNiPga"), [["QYoSV va SNiPga", null]]);
  assert.equal(convertName("GES", LATIN_1995, CYRILLIC), "ГЕС");
});

// --- B: more misspelt loanwords, and t + s where two parts meet -----------------------------------

const MISSPELT = [
  ["dietik", "диетик"], ["gigienist", "гигиенист"], ["ierarxik", "иерархик"], ["kariera", "карьера"],
  ["orientatsion", "ориентацион"], ["pietet", "пиетет"], ["proeksion", "проекцион"], ["proeksiya", "проекция"],
  ["reestr", "реестр"], ["siesta", "сиеста"],
];
const TWO_PARTS = [
  ["otsoqol", "отсоқол"], ["oʻtsochar", "ўтсочар"],
  ["autsayder", "аутсайдер"], ["bestseller", "бестселлер"], ["butsi", "бутси"], ["detsad", "детсад"],
  ["detskiy", "детский"], ["internetsayt", "интернетсайт"], ["jitsu", "житсу"], ["kibersportsmen", "киберспортсмен"],
  ["otsos", "отсос"], ["otstavka", "отставка"], ["postskriptum", "постскриптум"], ["postsovet", "постсовет"],
  ["postsovetsk", "постсоветск"], ["sovetsk", "советск"], ["sportsmen", "спортсмен"],
  ["studentskiy", "студентский"], ["yaxtsmen", "яхтсмен"],
];

const FORMS = [
  ["reestri", "реестри"], ["reestrlarda", "реестрларда"], ["proeksiyasi", "проекцияси"],
  ["proeksiyalash", "проекциялаш"], ["proeksionlik", "проекционлик"], ["karierasi", "карьераси"],
  ["karieramdan", "карьерамдан"], ["gigienistlar", "гигиенистлар"], ["ierarxiklik", "иерархиклик"],
  ["soatsozlik", "соатсозлик"], ["soatsozning", "соатсознинг"], ["yotsiramoq", "ётсирамоқ"],
  ["yotsirash", "ётсираш"], ["yotsiradi", "ётсиради"], ["yotsirab", "ётсираб"], ["yotsiramasdan", "ётсирамасдан"],
  ["oʻtsocharlar", "ўтсочарлар"], ["otsoqolning", "отсоқолнинг"],
  ["sportsmenlar", "спортсменлар"], ["sportsmenka", "спортсменка"], ["sportsmenlik", "спортсменлик"],
  ["avtosportsmen", "автоспортсмен"], ["kibersportsmenlarning", "киберспортсменларнинг"], ["butsilar", "бутсилар"],
  ["butsisi", "бутсиси"], ["detsadga", "детсадга"], ["sovetskiy", "советский"], ["postsovetskiy", "постсоветский"],
  ["jiu-jitsu", "жиу-житсу"], ["otstavkada", "отставкада"], ["internetsaytsiz", "интернетсайтсиз"],
];

// Right before 0.16.0 too: by the rules, and by the table (samolyot).
const RIGHT_BEFORE = [
  ["hayotsevar", "ҳаётсевар"], ["davlatsevar", "давлатсевар"], ["soatsimon", "соатсимон"], ["baytsiz", "байтсиз"],
  ["samolyotsozlik", "самолётсозлик"], ["ketsa", "кетса"], ["litsey", "лицей"], ["konditsioner", "кондиционер"],
  ["reyestr", "реестр"], ["proyeksiya", "проекция"], ["karyera", "карьера"], ["proeksiyaviy", "проекциявий"],
  ["karier", "кариэр"], ["poetik", "поэтик"], ["soat", "соат"], ["yot", "ёт"],
];

const first = (word) => word[0].toUpperCase() + word.slice(1);
const withTable = (text, source, target) => convert(text, source, target, { lexicon });

test("B: the new stems of the table, and their forms", () => {
  for (const [latin, cyrillic] of [...MISSPELT, ...TWO_PARTS, ...FORMS, ...RIGHT_BEFORE]) {
    const in2026 = convert(latin, LATIN_1995, LATIN_2026);
    for (const [text, source] of [[latin, LATIN_1995], [latin, "auto"], [in2026, LATIN_2026]]) {
      assert.equal(withTable(text, source, CYRILLIC), cyrillic);
      assert.equal(withTable(text.toUpperCase(), source, CYRILLIC), cyrillic.toUpperCase());
      assert.equal(withTable(first(text), source, CYRILLIC), first(cyrillic));
    }
  }
  for (const [latin, cyrillic] of MISSPELT) {
    assert.equal(withTable(latin, LATIN_1995, LATIN_2026), latin);
    assert.equal(withTable(latin, LATIN_2026, LATIN_1995), latin);
    const right = withTable(cyrillic, CYRILLIC, LATIN_1995);
    assert.notEqual(right, latin);
    assert.equal(withTable(right, LATIN_1995, CYRILLIC), cyrillic);
  }
  for (const [latin, cyrillic] of TWO_PARTS) assert.equal(withTable(cyrillic, CYRILLIC, LATIN_1995), latin);
});

// --- B: -soz, -sifat and -sira- after a t --------------------------------------------------------

// By the rules, with the table and without it.
const BY_THE_RULES = [
  ["avtomatsoz", "автоматсоз"], ["avtomatsozlik", "автоматсозлик"], ["vertolyotsozlik", "вертолётсозлик"],
  ["samolyotsozlik", "самолётсозлик"], ["fotosuratsoz", "фотосуратсоз"], ["soatsozlar", "соатсозлар"],
  ["dastursoz", "дастурсоз"], ["itsifat", "итсифат"], ["yotsiramoq", "ётсирамоқ"], ["yotsiradi", "ётсиради"],
  ["qimmatsiramoq", "қимматсирамоқ"],
  ["soatsoz", "соатсоз"], ["soatsozi", "соатсози"], ["soatsozniki", "соатсозники"], ["soatsozman", "соатсозман"],
  ["avtomatsozlarimizdan", "автоматсозларимиздан"], ["avtomatsozligiga", "автоматсозлигига"],
  ["avtomatsozlikka", "автоматсозликка"], ["avtomatsozlikkacha", "автоматсозликкача"],
  ["itsifatlar", "итсифатлар"], ["itsifatli", "итсифатли"], ["itsifatroq", "итсифатроқ"], ["otsimonroq", "отсимонроқ"],
  ["yotsira", "ётсира"], ["yotsirab", "ётсираб"], ["yotsirama", "ётсирама"], ["yotsiraydi", "ётсирайди"],
  ["yotsirayapti", "ётсираяпти"], ["yotsirayotgan", "ётсираётган"], ["yotsiragandi", "ётсираганди"],
  ["yotsiraganlardan", "ётсираганлардан"], ["yotsiramaslikka", "ётсирамасликка"], ["yotsirasa", "ётсираса"],
  ["yotsirashmoqda", "ётсирашмоқда"], ["yotsirashi", "ётсираши"], ["yotsiratgan", "ётсиратган"],
  ["yotsiragunicha", "ётсирагунича"], ["yotsirarkan", "ётсираркан"], ["yotsirardim", "ётсирардим"],
  ["yotsirayveribdi", "ётсирайверибди"], ["yotsiramogʻi", "ётсирамоғи"], ["yotsirov", "ётсиров"],
  ["yotsirovchining", "ётсировчининг"], ["qimmatsiradi", "қимматсиради"], ["qimmatsiraganlik", "қимматсираганлик"],
];
// These stay ц, with the table and without it: nothing of them begins one of the three.
const STAY = [
  ["tsirk", "цирк"], ["tsirkuldan", "циркулдан"], ["natsist", "нацист"], ["natsizm", "нацизм"],
  ["leykotsitoz", "лейкоцитоз"], ["fagotsitoz", "фагоцитоз"], ["litsey", "лицей"], ["mototsikl", "мотоцикл"],
  ["bitseps", "бицепс"], ["militsiyasiz", "милициясиз"], ["mozaitsizm", "мозаицизм"], ["pretsizion", "прецизион"],
  ["glyantsirovka", "глянцировка"], ["glyantsirovkaning", "глянцировканинг"], ["meditsina", "медицина"],
];
// Words with a ts that the change must not touch, and names in -тск- that Uzbek writes with ц.
const WITH_TS = [
  ["donetsk", "донецк"], ["Donetsk", "Донецк"], ["Lipetsk", "Липецк"], ["Visotskiy", "Висоцкий"],
  ["Trotskiy", "Троцкий"], ["Gorodetskiy", "Городецкий"], ["Kamchatskiy", "Камчацкий"], ["botsman", "боцман"],
  ["lotsman", "лоцман"], ["Potsdam", "Поцдам"], ["Motsart", "Моцарт"], ["Artsimovich", "Арцимович"],
  ["blits", "блиц"], ["marts", "марц"], ["transsendent", "трансцендент"], ["bratsk", "брацк"], ["vatson", "вацон"],
  ["portsmut", "порцмут"],
];

test("B: the suffixes -soz, -sifat and -sira- after a t, and words with ts that stay", () => {
  for (const [latin, cyrillic] of [...BY_THE_RULES, ...STAY]) {
    for (const [text, source] of [[latin, LATIN_1995], [convert(latin, LATIN_1995, LATIN_2026), LATIN_2026]]) {
      for (const options of [{ lexicon }, {}]) {
        assert.equal(convert(text, source, CYRILLIC, options), cyrillic);
        assert.equal(convert(text.toUpperCase(), source, CYRILLIC, options), cyrillic.toUpperCase());
        assert.equal(convert(first(text), source, CYRILLIC, options), first(cyrillic));
      }
    }
  }
  for (const [latin, cyrillic] of WITH_TS) {
    assert.equal(toCyrillic(latin, { lexicon }), cyrillic);
    if (["bratsk", "vatson", "portsmut"].includes(latin)) continue; // in capitals these are the names
    assert.equal(toCyrillic(latin.toUpperCase(), { lexicon }), cyrillic.toUpperCase());
  }
  assert.equal(toCyrillic("SPORTSMEN, DETSAD, BUTSI", { lexicon }), "СПОРТСМЕН, ДЕТСАД, БУТСИ");
  assert.equal(toCyrillic("METSO-SOPRANO, metso-soprano, Metso", { lexicon }), "МЕЦО-СОПРАНО, мецо-сопрано, Мецо");
  assert.equal(toCyrillic("BRATSK, VATSONGA, Vatsonning", { lexicon }), "БРАТСК, ВАТСОНГА, Ватсоннинг");
});

// --- B: the endings of a verb, and -san after a noun ----------------------------------------------

const VERBS_AND_PERSONS = [
  ["ketsaydi", "кетсайди"], ["aytsaydim", "айтсайдим"], ["yetsaydik", "етсайдик"],
  ["kuzatsaydingiz", "кузатсайдингиз"], ["eshitsaydilar", "эшитсайдилар"], ["ketsaydimi", "кетсайдими"],
  ["ketsaydingmi", "кетсайдингми"], ["ketsaydiyu", "кетсайдию"],
  ["ketsamdi", "кетсамди"], ["ketsakdi", "кетсакди"], ["ketsangdi", "кетсангди"], ["ketsangizdi", "кетсангизди"],
  ["ketsalardi", "кетсаларди"], ["ketsayam", "кетсаям"], ["ketsamam", "кетсамам"], ["ketsamikin", "кетсамикин"],
  ["ketsaki", "кетсаки"], ["aytsalaringiz", "айтсаларингиз"], ["aytsalaringizmi", "айтсаларингизми"],
  ["ketsinki", "кетсинки"], ["aytsinlarki", "айтсинларки"], ["ketsindi", "кетсинди"], ["aytsinlardi", "айтсинларди"],
  ["ketsinikin", "кетсиникин"], ["ketsinam", "кетсинам"], ["aytsinlaryoq", "айтсинларёқ"],
  ["yigitsan", "йигитсан"], ["yigitsanmi", "йигитсанми"], ["doʻstsan", "дўстсан"], ["baxtsan", "бахтсан"],
  ["hayotsanki", "ҳаётсанки"], ["studentsan", "студентсан"], ["studentsanlar", "студентсанлар"],
  ["yigitsanda", "йигитсанда"], ["yigitsanku", "йигитсанку"],
];
// Loanwords that end or go on like those: ц, with the table and without it.
const LOANWORDS_LIKE_THEM = [
  ["patsan", "пацан"], ["patsanlar", "пацанлар"], ["patsanmi", "пацанми"], ["patsanga", "пацанга"],
  ["patsani", "пацани"], ["matsanov", "мацанов"], ["metsenat", "меценат"], ["glitsin", "глицин"],
  ["glitsinki", "глицинки"], ["azitromitsin", "азитромицин"], ["azitromitsinmikan", "азитромицинмикан"],
  ["natsist", "нацист"], ["meditsinam", "медицинам"], ["meditsinamda", "медицинамда"],
  ["telemeditsinam", "телемедицинам"], ["vaktsinam", "вакцинам"], ["tablitsaki", "таблицаки"],
  ["aktsizdi", "акцизди"],
];

test("B: the endings of a verb and -san after a t, and loanwords like them", () => {
  for (const [latin, cyrillic] of [...VERBS_AND_PERSONS, ...LOANWORDS_LIKE_THEM]) {
    for (const [text, source] of [[latin, LATIN_1995], [convert(latin, LATIN_1995, LATIN_2026), LATIN_2026]]) {
      for (const options of [{ lexicon }, {}]) {
        assert.equal(convert(text, source, CYRILLIC, options), cyrillic);
        assert.equal(convert(text.toUpperCase(), source, CYRILLIC, options), cyrillic.toUpperCase());
        assert.equal(convert(first(text), source, CYRILLIC, options), first(cyrillic));
      }
    }
  }
  // The table has these: the rules alone read -sa in them.
  for (const [latin, cyrillic] of [["pitsada", "пиццада"], ["litsam", "лицам"]]) {
    assert.equal(toCyrillic(latin, { lexicon }), cyrillic);
    assert.equal(toCyrillic(latin.toUpperCase(), { lexicon }), cyrillic.toUpperCase());
    assert.equal(toCyrillic(first(latin), { lexicon }), first(cyrillic));
  }
  // Only patsan is the loanword, not all that begins with pats.
  assert.equal(toCyrillic("patsiz, patsizlik, patsimon", { lexicon }), "патсиз, патсизлик, патсимон");
});

test("B: the questions of the defective verb", () => {
  for (const word of ["emasmisan", "emasmisiz", "emasmiz", "emasmidi", "Эмасмисиз", "EMASMISIZ"]) {
    assert.deepEqual(stems(word, new Set(["emoq"])), ["emoq"], word);
  }
  for (const word of ["emasmisi", "emasmisizlar", "emasmiman", "emasmisanlar", "edimisiz"]) {
    assert.deepEqual(stems(word, new Set(["emoq"])), [], word);
  }
});

// --- C: three misspellings that derived: true read ------------------------------------------------

// The word, the list, with derived: true, by default.
const DERIVED = [
  ["boshlik", "bosh boshliq", "", ""],
  ["boshligi", "bosh boshliq", "", ""],
  ["boshliklarning", "bosh boshliq", "", ""],
  ["бошлиги", "bosh boshliq", "", ""],
  ["boshligʻi", "bosh boshliq", "boshliq", "boshliq"],
  ["boshliqlar", "bosh boshliq", "boshliq", "boshliq"],
  ["boshlik", "bosh", "bosh", ""],
  ["boshligi", "bosh", "bosh", ""],
  ["boshli", "bosh boshliq", "bosh", ""],
  ["boshligina", "bosh boshliq", "bosh", ""], // bosh + li + gina
  ["sogʻligiga", "sogʻ sogʻliq", "", ""],
  ["sogʻligʻiga", "sogʻ sogʻliq", "sogʻliq", "sogʻliq"],
  ["otalikni", "ota otaliq", "", ""],
  ["otalikni", "ota otaliq otalik", "otalik ota", "otalik"],
  ["metallli", "metall", "", ""],
  ["metalli", "metall", "metall", "metall"],
  ["metallilarning", "metall", "metall", ""],
  ["metalllilarning", "metall", "", ""],
  ["metallli", "metal metall", "", ""],
  ["koʻngilli", "koʻngil", "koʻngil", ""],
  ["yozmoqli", "yozmoq", "", ""],
  ["yozmoqlilar", "yozmoq yoz", "", ""],
  ["yozmoqlik", "yozmoq", "yozmoq", ""],
  ["yozmoqchi", "yozmoq", "yozmoq", "yozmoq"],
  ["chaqmoqli", "chaqmoq", "chaqmoq", ""],
  ["koʻp-tarmoqli", "koʻp-tarmoq", "koʻp-tarmoq", ""],
  ["hurmatli", "hurmat", "hurmat", ""],
  ["hurmatsizligi", "hurmat", "hurmat", ""],
  ["asabiylik", "asab asabiy", "asabiy asab", ""],
];

test("C: derived forms", () => {
  const list = (text) => text.split(" ").filter(Boolean);
  for (const [word, listed, derived, byDefault] of DERIVED) {
    const words = new Set(list(listed));
    assert.deepEqual(stems(word, words, { derived: true }), list(derived), word);
    assert.deepEqual(stems(word, words), list(byDefault), word);
  }
});

// --- D: abbreviations of two letters, a Russian word in an Uzbek sentence --------------------

const TWO_CAPITALS = [
  ["PQda", "pq"], ["PQga", "pq"], ["PQqa", "pq"], ["PQning", "pq"], ["PQlarda", "pq"], ["PQda-chi", "pq"],
  ["XKning", "xk"], ["XKka", "xk"], ["XKga", "xk"], ["JKda", "jk"], ["ПҚда", "pq"], ["ХКнинг", "xk"], ["ЖКга", "jk"],
  ["PQ", "pq"], ["pq", "pq"], ["OʻTlar", "oʻt"], ["oʻtlar", "oʻt"],
  ["GʻKda", "gʻk"], ["G'Kga", "gʻk"], ["ҒКда", "gʻk"], ["KGʻda", "kgʻ"], ["КҒда", "kgʻ"], ["gʻkda", ""], ["Gʻkda", ""], ["GʻKDA", ""],
  ["pqda", ""], ["PQDA", ""], ["Pqda", ""], ["pQda", ""], ["пқда", ""], ["ПҚДА", ""], ["PQka", ""], ["Tayoq", ""], ["TAYoq", ""],
  ["PQdA", ""], ["PQda1", ""],
];

test("D: abbreviations of two letters", () => {
  const words = new Set(["pq", "xk", "jk", "sh", "ta", "oʻt", "gʻk", "kgʻ"]);
  for (const [word, stem] of TWO_CAPITALS) {
    assert.deepEqual(stems(word, words), stem ? [stem] : [], word);
    assert.deepEqual(stems(word, words, { derived: true }), stem ? [stem] : [], word);
  }
});

const ONE_RUSSIAN_WORD = [
  ["Сырдарё вилояти маркази.", []],
  ["Дадам борщ пиширди.", []],
  ["Бу товарищ келди.", []],
  ["Плащ сотиб олди.", []],
  ["ДАДАМ БОРЩ ПИШИРДИ.", []],
  ["Она борщ пиширди.", []], // она: mother
  ["Акам «Новый мир» журналини олди.", []],
  ["Ҳужжат: «Дадам борщ пиширди».", []],
  ["Он купил новый плащ", ["Он купил новый плащ"]],
  ["Она варит борщ.", ["Она варит борщ."]],
  ["Щука, борщ, плащ.", ["Щука, борщ, плащ."]],
  ["Тренинг и скрининг выросли.", ["Тренинг и скрининг выросли."]],
  ["Доллар вырос, суперлиги закрыты.", ["Доллар вырос, суперлиги закрыты."]],
  ["Мы билан не вышли.", ["Мы билан не вышли."]], // two function words, as before
  ["Я купил плащ билан.", ["Я купил плащ билан."]], // as many function words as Uzbek ones
  ["Чемпион лыжани ечди.", ["Чемпион лыжани ечди."]], // a known limit
  ["Игрок сыграл ва-банк.", []], // a known limit: ва is the Uzbek "and"
  // Russian words and names that Uzbek has too, or that end like Uzbek ones
  ["Яна купила новый плащ.", ["Яна купила новый плащ."]],
  ["Стальные балки выдержали нагрузку.", ["Стальные балки выдержали нагрузку."]],
  ["Рабочим выдали СИЗ бесплатно.", ["Рабочим выдали СИЗ бесплатно."]],
  ["Производство зубных паст выросло.", ["Производство зубных паст выросло."]],
  ["Майнинг требует большие мощности.", ["Майнинг требует большие мощности."]],
  ["Тили-тили тесто, мальчики весёлые.", ["Тили-тили тесто, мальчики весёлые."]],
  ["Ҳисобот тайёр. Он купил новый плащ. Плащ сотиб олди.", ["Он купил новый плащ."]],
];

test("D: a Russian word in an Uzbek sentence", () => {
  for (const [text, found] of ONE_RUSSIAN_WORD) {
    assert.deepEqual(russianSpans(text).map(([a, b]) => text.slice(a, b)), found, text); // all in the BMP
    const kept = convert(text, "auto", LATIN_2026, { skipRussian: true });
    if (found.length) for (const piece of found) assert.ok(kept.includes(piece), text);
    else assert.equal(kept, convert(text, "auto", LATIN_2026), text);
  }
});

test("D: the 335 sentences of evaluation/russian-2026-12/one-word.tsv, and the words, are Python's", () => {
  const fixture = readFixture(/^russian-.*\.json$/u);
  const data = readFileSync(new URL("../../evaluation/russian-2026-12/one-word.tsv", import.meta.url));
  assert.equal(sha256(data), fixture.one_word_sha256);
  const rows = data.toString("utf8").split("\n").filter((line) => /^[uv]\d/u.test(line)).map((line) => line.split("\t"));
  assert.equal(rows.length, 335);
  for (const [id, , text] of rows) assert.deepEqual(russianSpans(text), fixture.one_word[id], id);
  const { russian } = readFixture(/^tables-.*\.json$/u);
  assert.deepEqual([...UZBEK_WORDS], russian.UZBEK_WORDS);
  assert.deepEqual([UZBEK_ENDINGS, NOT_UZBEK_ENDINGS], [russian.UZBEK_ENDINGS, russian.NOT_UZBEK_ENDINGS]);
});

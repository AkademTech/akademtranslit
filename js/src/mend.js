// Text copied from a PDF, mended (0.18.0): marks apart from their letters,
// words divided at the end of a line, glyphs for two letters, lines that end
// inside a paragraph. A port of src/akademtranslit/mend.py; the rules and the
// reasons are in its docstrings and comments. A module of its own,
// "akademtranslit/mend": a page that does not use it does not load it.

import { englishSpansUnits } from "./english.js";
import { cuts, mayOpen, VOWELS } from "./hyphenation.js";
import { settingsFor, spans } from "./protect.js";
import {
  APOS_CLASS,
  canonicalizeMarks,
  cyrillicWordToLatin1995,
  FOREIGN_LETTER_RE,
  isRomanNumeral,
  latin2026WordTo1995,
  QUOTE_MARKS,
  QUOTE_PAIRS,
  UZBEK_LATIN_LETTERS,
  wordClass,
} from "./rules.js";
import { russianSpansUnits } from "./russian.js";
import { APOSTROPHE_VARIANTS, TURNED_COMMA, TUTUQ } from "./tables.js";
import { codePointIndexer, isAlnum, readOptions, requireArgument, requireString, typeName } from "./unicode.js";

const CHARACTER = "character";
const MARK = "mark";
const HYPHEN = "hyphen";
const INNER_HYPHEN = "inner-hyphen";
const LINE = "line";

/** What a Mended may have as its kind. */
export const KINDS = Object.freeze([CHARACTER, MARK, HYPHEN, INNER_HYPHEN, LINE]);

const ROUNDS = 5;
const MAX_WORD = 64;
const MAX_DIVISIONS = 8;

const split = (text) => new Set(text.split(" "));

// --- characters -------------------------------------------------------------------------

const LIGATURES = new Map([["\ufb00", "ff"], ["\ufb01", "fi"], ["\ufb02", "fl"], ["\ufb03", "ffi"], ["\ufb04", "ffl"]]);
const SOFT_HYPHEN = "\u00ad";
const CHARACTER_RE = /[\u00ad\u200b\ufeff\ufb00-\ufb04]/gu;

const MARKS = new Set(APOSTROPHE_VARIANTS);
const CYRILLIC = new Set();
for (let code = 0x400; code < 0x530; code++) if (code < 0x482 || code >= 0x48a) CYRILLIC.add(String.fromCharCode(code));
const LETTERS = new Set([...UZBEK_LATIN_LETTERS, ...CYRILLIC]);
const DIGITS = new Set("0123456789");
const SPACES = new Set(" \u00a0");

const NEWLINE = "(?:\\r\\n|\\r(?!\\n)|[\\n\\x0b\\u2028])";
const NEWLINE_RE = new RegExp(NEWLINE, "gu");
const NEWLINES = new Set("\r\n\x0b\u2028");
const BLANKS = "[ \\t\\u00a0]*";

// --- marks --------------------------------------------------------------------------------

const MARK_RE = new RegExp(APOS_CLASS, "gu");
const SIGN_RE = /[ъЪ]/gu;
const VOWEL_LETTERS = new Set("aeiou");

const BEFORE_TUTUQ = split(
  "a ba da e fa fe la ma me mo mu na ne nu qa ra sa sha she shu su ta va ya "
  + "iste suiiste noma umumta umume "
  + "an hay in jur juz mas mash qal qat qit qur san shar sun sur tab",
);
const ALSO_WORDS = split("a an as da in is na ne qa san shu va ya tab qat");
const AFTER_WORDS_RE = new RegExp(
  "^(?:a\u02bc(?:lo|zo|yon|mol|zam)|an\u02bcana|da\u02bcv|in\u02bc(?:om|ikos|eks)|na\u02bc(?:mat|muna|ra|sha)"
  + "|ne\u02bc(?:mat|mon)|qa\u02bcr|san\u02bcat|shu\u02bc(?:ba|la|ur)|va\u02bc(?:da|z)|ya\u02bc(?:ni|juj)"
  + "|tab\u02bciy|qat\u02bci|as\u02bc(?:ad|hob)|is\u02bchoq)",
  "u",
);
const ENDS_IN_TUTUQ = split("daf jam jome man mavze mavqe naf qat raf shuro tab tama tobe");
const BEFORE_O_RE = /^(?:(?:sh|ch|g\u02bb|[a-z])?o|noto|qorako|qizilo|temiryo|avtoyo|makkajo|teleko)$/u;
const ENDS_IN_O = "obro";
const ENDS_IN_G_RE = /^(?:(?!yoping).*ing|.*(?:olog|gog)|(?:kata|dia|ana|b)log|barg|.?eng|so\u02bbng|t[ao]ng|rang|jang|ong)$/u;
const AFTER_LETTERS = split("va yoki ham hamda esa bilan kabi deb uchun g\u02bb");
const NAMES_LETTERS = ["harf", "tovush", "unli", "undosh", "belgi", "yoz", "deyil", "lotin", "kirill"];

const QUOTE_SCAN_RE = new RegExp(
  `[${[...QUOTE_MARKS].join("")}]|[.!?\\u2026](?=[ \\t\\r\\n\\u00a0])|${NEWLINE}${BLANKS}(?=${NEWLINE})`,
  "gu",
);
const BEFORE_QUOTE = new Set(" \t\r\n\u00a0([{«“„\"-–—/");
const OPENED_BY = new Map(
  [...QUOTE_PAIRS.keys()].map((mark) => [mark, [...QUOTE_PAIRS].filter(([, closing]) => closing.includes(mark)).map(([o]) => o)]),
);

const LETTER_2026_RE = /[\u00e7\u00c7\u011f\u011e\u00f6\u00d6\u015f\u015e]/u;
const LETTER_1995_RE = new RegExp(`[oOgG]${APOS_CLASS}[a-zA-Z]`, "u");
const ONE_LETTER = { o: "\u00f6", O: "\u00d6", g: "\u011f", G: "\u011e" };

// --- hyphens ------------------------------------------------------------------------------

const DIGRAPH_RE = /sh|ch|[og]\u02bb/gu;
const HYPHENS = new Set("-\u2010\u00ad");
const BREAK = `[-\\u2010\\u00ad](?:${BLANKS}(${NEWLINE})${BLANKS}|[ \\u00a0])`;
const BREAK_RE = new RegExp(BREAK, "gu");
const BREAK_AT_RE = new RegExp(BREAK, "uy");

const PAIRS =
  // people
  "ota-ona ota-bobo ota-oʻgʻil ona-bola ona-qiz bobo-buvi aka-uka aka-singil opa-singil opa-uka togʻa-jiyan amaki-jiyan "
  + "er-xotin xotin-qiz oʻgʻil-qiz qiz-yigit yigit-qiz kelin-kuyov quda-anda bola-chaqa nabira-chevara avlod-ajdod "
  + "ajdod-avlod qarindosh-urugʻ qavm-qarindosh xesh-aqrabo urugʻ-aymoq qoʻni-qoʻshni yor-doʻst yor-birodar doʻst-yor "
  + "doʻst-birodar doʻst-dushman el-yurt el-xalq mehmon-izlom ustoz-shogird ustoz-murabbiy usta-shogird yosh-qari "
  + "yosh-yalang erkak-ayol ayol-erkak bolalar-oʻsmirlar talaba-yoshlar professor-oʻqituvchi trener-oʻqituvchi "
  + "general-mayor general-leytenant general-polkovnik al-xorazmiy al-buxoriy al-farobiy al-fargʻoniy "
  // the house, food and things
  + "uy-joy hovli-joy turar-joy idish-tovoq qozon-tovoq kosa-tovoq qoshiq-sanchqi koʻrpa-toʻshak kiyim-kechak kiyim-bosh "
  + "ust-bosh usti-bosh asbob-uskuna asbob-anjom jihoz-anjom daftar-kitob daftar-qalam kitob-daftar qogʻoz-qalam "
  + "oltin-kumush oziq-ovqat nooziq-ovqat non-tuz non-choy osh-non osh-suv choy-non choy-qand qand-qurs goʻsht-yogʻ "
  + "goʻsht-sut sut-qatiq un-yogʻ yogʻ-moy sabzi-piyoz meva-cheva meva-sabzavot qovun-tarvuz don-dun don-dukkak "
  + "yem-xashak dori-darmon oʻq-dori qurol-yarogʻ qurol-aslaha bino-inshoot xom-ashyo uy-muzey uy-roʻzgʻor "
  + "muzey-qoʻriqxona kreslo-aravacha ip-kalava lak-boʻyoq xat-xabar shtrix-kod "
  // nature and the body
  + "yer-suv yer-osmon osmon-yer yer-mulk suv-havo ob-havo atrof-muhit togʻ-tosh togʻ-kon bogʻ-rogʻ bogʻ-dala dala-dasht "
  + "choʻl-biyobon oʻt-oʻlan dov-daraxt gul-chechak qurt-qumursqa qoʻy-echki ot-ulov chang-toʻzon chang-gʻubor loy-balchiq "
  + "qum-shagʻal qum-tosh tosh-shagʻal qor-yomgʻir yomgʻir-qor sel-toshqin oy-yulduz "
  + "qoʻl-oyoq oyoq-qoʻl bosh-koʻz bosh-oyoq bosh-miya yurak-qon yurak-tomir qon-tomir qon-qarindosh koʻz-quloq "
  + "quloq-burun oʻpka-yurak asab-ruhiy nerv-mushak asab-mushak suyak-mushak suyak-boʻgʻim jigar-buyrak teri-tanosil "
  + "oshqozon-ichak daraxt-buta tuproq-iqlim "
  // work and money
  + "ish-harakat ish-kuch hisob-kitob hisobvaraq-faktura mol-mulk mol-hol mol-qoʻy pul-mablagʻ narx-navo kirim-chiqim "
  + "daromad-xarajat daromad-buromad sarf-xarajat foyda-zarar zarar-foyda foyda-ziyon import-eksport eksport-import "
  + "oldi-sotdi oldi-berdi oldi-qochdi bordi-keldi bordi-boʻldi kirdi-chiqdi kasb-hunar kasb-kor chora-tadbir "
  + "tartib-intizom tartib-taomil tartib-qoida qonun-qoida huquq-majburiyat huquq-tartibot maqsad-vazifa "
  + "taklif-mulohaza arz-shikoyat savol-javob ogʻzaki-yozma yozuv-chizuv taʼlim-tarbiya maktab-internat maktab-gimnaziya "
  + "tajriba-sinov reja-jadval reja-grafik biznes-reja media-reja toʻlov-kontrakt toʻlov-shartnoma targʻibot-tashviqot "
  + "yoʻl-transport yoʻl-yoʻriq yoʻl-qurilish yigʻim-terim qoʻllab-quvvat asrab-avayla oʻrta-maxsus kredit-modul "
  + "seminar-trening master-klass press-klub press-reliz press-konferensiya fors-major talon-toroj jinoyat-protsessual "
  + "nazorat-kassa kripto-aktiv kripto-birja tovar-moddiy tovar-xom apparat-dasturiy fan-texnika "
  + "togʻ-metallurgiya kon-metallurgiya neft-gaz neft-kimyo gaz-kimyo gaz-kondensat kimyo-texnologiya temir-beton "
  + "paxta-toʻqimachilik gʻalla-paxta charm-poyabzal tikuv-trikotaj yuk-yoʻlovchi avtomobil-transport bank-moliya "
  + "kredit-moliya soliq-bojxona audit-konsalting sud-tergov sud-huquq sud-ekspert sud-tibbiy "
  + "davlat-xususiy "
  // the mind and the heart
  + "ilm-fan ilm-maʼrifat ilm-hikmat bilim-koʻnikma aql-idrok aql-hush aql-farosat aql-zakovat ong-tafakkur fikr-mulohaza "
  + "fikr-xayol oʻy-xayol oʻy-fikr orzu-umid orzu-havas orzu-istak baxt-saodat baxt-iqbol shod-xurram "
  + "oʻyin-kulgi gʻam-tashvish gʻam-gʻussa gʻam-alam dard-alam dard-hasrat azob-uqubat jabr-zulm jabr-sitam mehr-oqibat "
  + "mehr-muhabbat mehr-shafqat mehr-muruvvat mehr-saxovat hurmat-ehtirom izzat-hurmat izzat-ikrom obroʻ-eʼtibor "
  + "qadr-qimmat shon-sharaf shon-shuhrat or-nomus odob-axloq xulq-atvor xulq-odob urf-odat rasm-rusum toʻy-hasham "
  + "toʻy-maʼraka toʻy-tomosha kuch-quvvat kuch-qudrat kuch-gʻayrat gʻayrat-shijoat xatti-harakat saʼy-harakat shart-sharoit "
  + "mazmun-mohiyat maʼno-mazmun maʼno-mohiyat sir-asror xavf-xatar shubha-gumon xato-kamchilik yutuq-kamchilik "
  + "gap-soʻz soʻz-gap bahs-munozara imo-ishora hiyla-nayrang shovqin-suron urush-janjal janjal-toʻpolon ahvol-ruhiya "
  + "hol-ahvol sihat-salomat ism-sharif ismi-sharif nom-nishon "
  // what sort, how and when
  + "katta-kichik baland-past past-baland uzoq-yaqin issiq-sovuq achchiq-chuchuk yaxshi-yomon oson-qiyin ogʻir-yengil "
  + "boy-kambagʻal toʻgʻri-notoʻgʻri rost-yolgʻon yolgʻon-yashiq bor-yoʻq oz-koʻp ozmi-koʻp kam-koʻst past-past "
  + "tinch-omon tinch-totuv ahil-inoq ahil-totuv inoq-ahil eson-omon omon-eson sogʻ-salomat sogʻ-omon toza-ozoda "
  + "aniq-ravshan ochiq-oydin ochiq-oshkor yakka-yolgʻiz uzil-kesil uzuq-yuluq ola-bula egri-bugri qingʻir-qiyshiq rang-barang "
  + "turli-tuman qarama-qarshi mayda-chuyda chala-chulpa chala-yarim yarim-yorti pala-partish apil-tapil "
  + "shosha-pisha asta-sekin sekin-asta birin-ketin oldin-ketin oldinma-ketin kecha-kunduz kunduz-kecha kecha-bugun "
  + "bugun-erta erta-indin erta-kech kun-tun tun-kun qishin-yozin ora-sira onda-sonda unda-bunda ana-mana yon-atrof "
  + "qishloq-shahar shahar-qishloq koʻcha-koʻy xilma-xil biror-bir folklor-etnografik";
// By their first words: what the second begins with, also before a suffix.
const PAIRS_BY_FIRST = new Map();
for (const pair of PAIRS.split(" ")) {
  const [first, second] = pair.split("-");
  const some = PAIRS_BY_FIRST.get(first) ?? [];
  some.push(second);
  if (second.endsWith("k")) some.push(`${second.slice(0, -1)}g`);
  if (second.endsWith("q")) some.push(`${second.slice(0, -1)}g\u02bb`);
  PAIRS_BY_FIRST.set(first, some);
}

// Two words of one class are a pair.
const CLASSES = [
  "yanvar fevral mart aprel may iyun iyul avgust sentabr sentyabr oktabr oktyabr noyabr dekabr",
  "dushanba seshanba chorshanba payshanba juma shanba yakshanba",
  "bahor yoz kuz qish",
  "shimol shimoli shimoliy janub janubi janubiy sharq sharqiy gʻarb gʻarbiy",
  "bir ikki uch toʻrt besh olti yetti sakkiz toʻqqiz oʻn yigirma oʻttiz qirq ellik oltmish yetmish sakson toʻqson yuz ming",
  "oq qora qizil yashil sariq koʻk",
  "oʻzbek rus ingliz nemis fransuz ispan italyan arab fors turk moʻgʻul qozoq qirgʻiz tojik turkman qoraqalpoq tatar uygʻur "
  + "xitoy koreys yapon hind lotin yunon",
].map((names) => names.split(" "));

// The suffixes that a line may begin with after a hyphen that divides a word,
// in latin_1995: those of a noun, one after another, and those of a verb.
const NOUN_ENDS =
  "(?:lar(?:aro|cha)?)?(?:si|im|ing|imiz|ingiz|i|m|ng|miz|ngiz)?(?:ning|niki|ni|[gkq]a(?:cha)?|da(?:n|gi)?|dek|day)?"
  + "(?:man|san|miz|siz|dir)?(?:lar)?(?:mi|ki|chi|gina|mikan|mikin|yoq|oq)?";
const VERB_ENDS =
  "(?:ma)?(?:(?:di|sa)(?:m|ng|k|ngiz|lar)?"
  + "|(?:[gkq]an|[ay]?(?:digan|yotgan)|mas|moq|mog\u02bb|[iu]?sh|uv|[ou]?vchi)(?:li[kg])?" + NOUN_ENDS
  + "|moq(?:da|chi)(?:man|san|miz|siz|lar)?|yap(?:ti|man|san|miz|siz)?(?:lar)?|yoti[br]"
  + "|sin(?:lar)?|i?b|ng(?:iz|lar)?|[gkq]a(?:ch|ni|li)|[gkq]un(?:cha|ga(?:cha)?|icha|iga)|gudek|gin"
  + "|(?:a|y)(?:di(?:lar)?|man|san|miz|siz|lik)?|(?:a|i)?r(?:lar)?|may(?:di|man|san|miz|siz)?(?:lar)?)(?:mi|ki|chi)?";
const SUFFIXES_RE = new RegExp(
  "^(?:(?:roq|(?:li|siz|dor|dosh|simon|chi|cha|viy|[gkq]i)?(?:li[kgq]\u02bb?)?" + NOUN_ENDS + ")"
  + "|(?:l(?:a(?:n|sh|t)?|o)|tir|dir|[gkq]az|[gkq]iz|sat)(?:tir|il|in|ish|t)*" + VERB_ENDS
  + "|(?:man|san|miz|siz|di|digan)(?:lar)?|kin|kan|lab|(?:ma|lama|siya|ta|don|tali[kg]|tirma|tirgich|movchili[kg])" + NOUN_ENDS
  + "|(?:li)?ligicha|" + VERB_ENDS + ")$",
  "u",
);
const SUFFIXES_AFTER_VOWEL_RE = new RegExp(
  "^(?:(?:t|r|l|n|sh)(?:tir|il|in|ish|t)*" + VERB_ENDS + "|ya(?:t|viy)?" + NOUN_ENDS
  + "|(?:sh|ch|g\u02bb|[^aeiou])i(?:m|ng|miz|ngiz)?(?:ning|ni|ga|da(?:n|gi)?|siz|dir)?)$",
  "u",
);
// The second parts of compounds that are written together.
const SECOND_PARTS_RE = new RegExp(
  "^(?:(?:xona|noma|shunos|go\u02bby|boz|do\u02bbz|kash|paz|soz|parvar|parast|furush|kor|gar|gir|bon|dor|zor|baxsh|bop|poya|navis"
  + "|xo\u02bbr|iston|obod|tepa|goh|saroy|qoq|bardosh|buzar|vara(?:q|g\u02bb)|meyster|oldi|langar|tejam|sevar|rang|mijoz|sifat"
  + "|talab|tushdi).*)$",
  "u",
);
const SHORT_ADJECTIVES = split("ilmiy diniy ruhiy asliy aqliy");
const NOT_FIRST = split("xomash osoyish strik konflik videofik polik");
const FIRST_WORDS = split(
  "agrar axborot o\u02bbquv savdo moliya sanoat qurilish loyiha arxitektura konsert transport normativ kommunal tijorat "
  + "veb energetika yoqilg\u02bbi",
);
const VERBAL_NOUN_RE = new RegExp(`^.{2,}[ia]sh(?:${NOUN_ENDS})$`, "u");
const IK_IY_RE = new RegExp(`^.{3,}(?:i[ky]|ig)(?:li[kg])?(?:${NOUN_ENDS})$`, "u");

const VERB = "di(?:m|ng|k|ngiz|lar)|(?:[^aeious\u02bb]|.ma)sa(?:m|ng|k|ngiz|lar)?|yapti(?:lar)?";
const PAST = `(?:[^aeioud]|.a)di|(?:o\u02bbq|to\u02bbq|tan)idi|${VERB}`;
const VERBS_BEFORE = {
  da: PAST,
  yu: PAST,
  u: `${PAST}|gan`,
  a: `${PAST}|gan`,
  ya: `[^aeioudnr]di|${VERB}`,
  chi: `${PAST}|ing(?:iz|lar)?|aylik|sin(?:lar)?`,
};
const VERBS_BEFORE_RE = new Map(
  Object.entries(VERBS_BEFORE).map(([particle, ends]) => [particle, new RegExp(`^.+(?:${ends})$`, "u")]),
);
const IMPERATIVES = split("ayt ber bor boʻl eshit kel ket koʻr kut och oʻqi oʻyla qara qil qoʻy tingla tur yoz yur");
const NOT_VERBS =
  "(?:old|omad|qand|.*(?:band|fond|stend|brend|trend|raund|jild|yezd|farzand|vard|dard|mard|ahd|qasd|naqd"
  + "|qayd|dend|maqsad|sanad|adad|daromad|kamomad|chiqind|yig\u02bbind|cho\u02bbkind|qirind|oqind))i(?:lar)?"
  + "|.*(?:xo|qa|o)dim|siydik";
const NOT_VERB_RE = new RegExp(`^(?:${NOT_VERBS})$`, "u");
const NOT_TWICE = split("mar bar kus pur qich shar tan vas zil");
const TWICE = split("o\u02bbz oz uy ich");
const FIRST_PARTS = split(
  "umum butun tele teleradio inter multi milli poli para anti texno tetra xush aero avia amino angio dermato fito immuno "
  + "info kardio kiber post serebro surdo ultra g\u02bbayri yig\u02bbma qora yakka plast kimyo agrokimyo",
);
const INTENSIVE_RE =
  /^(?!qop-qo(?:q|g\u02bb))(?:((?:sh|ch|g\u02bb|[^aeiou\u02bb])?(?:o\u02bb|[aeiou]))p{1,2}a?-\1|yam-ya|kum-ku).*$/u;
const ALIKE_RE = /^(?:.{3,}(iy|cha)-.{3,}\1(?:lar|lik|ga|da|dan|ni|ning)*|.{2,}(gan|mi|ib)-.{2,}\2(?:lar|ga|da|dagi|dan|ni|ning)*)$/u;
const AFTER_HANGING = split("va yoki hamda");
const BEFORE_VA = split("chor kala konser muqo rezer sho\u02bbr suvoqo");
const SURNAME_RE = /^.*(?:o|[iy]e)$/u;
const PREFIXES = split(
  "agro audio avto bio elektro etno evro foto geo gidro kino makro mikro mono moto nano neyro pnevmo psixo radio "
  + "sotsio termo video yevro",
);

// --- lines ----------------------------------------------------------------------------------

const MIN_LINE = 20;
const MAX_LINE = 160;
const ITEM_AT_RE = new RegExp(
  "[-\\u2010-\\u2015*\\u2022\\u2023\\u25a0-\\u25ff\\u2713-\\u2718\\u00b7\\u00a7\\u2116\\uf0b7]"
  + "|\\(?[0-9]{1,3}(?:\\.[0-9]{1,3})*[.)]|[0-9]{1,3}(?:\\.[0-9]{1,3})+[ \\t\\u00a0]"
  + "|\\(?(?:[A-Za-z\\u0400-\\u045f]|[IVXivx]{1,5})\\)|[IVX]{1,5}\\.",
  "uy",
);
const NUMBER_RE = /^[0-9 \u00a0.\u2013-]*$/u;
const SENTENCE_END_RE = /[.!?\u2026]["'»”’)\]]{0,3}$/u;
const TABLE_RE = /\t|[ \u00a0]{3}/u;
const GREETINGS = ["hurmatli ", "qadrli ", "aziz ", "assalomu ", "ҳурматли ", "қадрли ", "азиз ", "ассалому "];
const CLOSINGS = ["hurmat bilan", "ehtirom bilan", "ҳурмат билан", "эҳтиром билан"];

/** The closed classes of the rules, for the test that compares them with Python's. */
export const CLOSED = Object.freeze({
  after_hanging: AFTER_HANGING,
  after_letters: AFTER_LETTERS,
  also_words: ALSO_WORDS,
  before_tutuq: BEFORE_TUTUQ,
  before_va: BEFORE_VA,
  classes: CLASSES,
  closings: CLOSINGS,
  ends_in_tutuq: ENDS_IN_TUTUQ,
  first_parts: FIRST_PARTS,
  first_words: FIRST_WORDS,
  greetings: GREETINGS,
  imperatives: IMPERATIVES,
  names_letters: NAMES_LETTERS,
  not_first: NOT_FIRST,
  not_twice: NOT_TWICE,
  not_verbs: NOT_VERBS,
  pairs: PAIRS,
  patterns: {
    after_words: AFTER_WORDS_RE,
    alike: ALIKE_RE,
    before_o: BEFORE_O_RE,
    ends_in_g: ENDS_IN_G_RE,
    ik_iy: IK_IY_RE,
    intensive: INTENSIVE_RE,
    second_parts: SECOND_PARTS_RE,
    suffixes: SUFFIXES_RE,
    suffixes_after_vowel: SUFFIXES_AFTER_VOWEL_RE,
    surname: SURNAME_RE,
    verbal_noun: VERBAL_NOUN_RE,
  },
  prefixes: PREFIXES,
  short_adjectives: SHORT_ADJECTIVES,
  twice: TWICE,
  verbs_before: VERBS_BEFORE,
});

// --- the functions ----------------------------------------------------------------------------

/**
 * One change of mendDetailed(): the text from ``start`` to ``end``, in code
 * points as Python counts them, which is ``old``, becomes ``new``; ``kind`` is
 * one of KINDS. Frozen.
 */
export class Mended {
  constructor(start, end, old, text, kind) {
    this.start = start;
    this.end = end;
    this.old = old;
    this.new = text;
    this.kind = kind;
    Object.freeze(this);
  }
}

/**
 * ``text``, copied from a PDF, with its marks, words and letters put together
 * again (Python's mend). Options: lines, words.
 */
export function mend(text, options = undefined) {
  return applied(text, changesOf(text, options, "mend"));
}

/** What mend() changes, as Mended records in the order of the text (Python's mend_detailed). Options: lines, words. */
export function mendDetailed(text, options = undefined) {
  const changes = changesOf(text, options, "mendDetailed");
  if (!changes.length) return [];
  const cp = codePointIndexer(text);
  return changes.map(([start, end, letters, kind]) => new Mended(cp(start), cp(end), text.slice(start, end), letters, kind));
}

/**
 * The changes of mend(): [start, end, new, kind], in order, in UTF-16 offsets.
 * The terms of ``settings``, a Protect, stay too. (Python's _changes.)
 */
export function changesOf(text, options, where, settings = null) {
  requireString(requireArgument(text, "text", where), "text", where);
  const { lines = false, words } = readOptions(options, ["lines", "words"], where);
  const known = asker(words, where);
  let out = [];
  for (let n = 0; n < ROUNDS; n++) {
    const changes = round(text, Boolean(lines), known, settings);
    if (!changes.length) break;
    out = composed(out, changes);
    text = applied(text, changes);
  }
  return out;
}

/** The changes of one round (Python's _round). */
function round(text, lines, known, settings) {
  let first = characters(text);
  let clean = applied(text, first);
  const then = steps(clean, new Uint8Array(clean.length), lines, known);
  if (!first.length && !then.length) return [];
  let closed = closedOf(clean, settings);
  if (closed === null) return composed(first, then);
  const kept = outside(first, closed);
  if (kept.length !== first.length) {
    first = kept;
    clean = applied(text, first);
    closed = closedOf(clean, settings) ?? new Uint8Array(clean.length);
  }
  return composed(first, steps(clean, closed, lines, known));
}

/** The changes of a round after those of the characters (Python's _steps). */
function steps(text, closed, lines, known) {
  const first = marks(text, closed, known);
  text = applied(text, first);
  closed = moved(closed, first);
  let [then, joined] = hyphens(text, closed, known);
  if (lines) then = inOrder([...then, ...linesOf(text, closed, joined)]);
  return composed(first, then);
}

/** A function that says whether ``words`` knows a word, or null (Python's _asker). */
function asker(words, where) {
  if (words === undefined || words === null) return null;
  let ask;
  if (typeof words === "function") ask = words;
  else if (typeof words === "object" && typeof words.has === "function") ask = (word) => words.has(word);
  else throw new TypeError(`${where}(): words must be a function or have has(), not ${typeName(words)}`);
  return (word) => {
    word = canonicalizeMarks(word.toLowerCase());
    if (ask(word)) return true;
    const latin = latinOf(word);
    return latin !== word && Boolean(ask(latin));
  };
}

// --- changes -------------------------------------------------------------------------------------

const inOrder = (changes) => changes.sort((a, b) => a[0] - b[0]);

/** ``text`` with ``changes`` made. */
export function applied(text, changes) {
  if (!changes.length) return text;
  const out = [];
  let done = 0;
  for (const [start, end, letters] of changes) {
    out.push(text.slice(done, start), letters);
    done = end;
  }
  out.push(text.slice(done));
  return out.join("");
}

/** ``first`` and ``then``, changes of what ``first`` makes, as changes of the text (Python's _composed). */
export function composed(first, then) {
  if (!first.length || !then.length) return first.length ? first : then;
  const out = [];
  let shift = 0;
  let n = 0;
  for (let [start, end, letters, kind] of then) {
    for (; n < first.length; n++) {
      const [a, b, some] = first[n];
      if (a - shift + some.length > start) break;
      out.push(first[n]);
      shift += b - a - some.length;
    }
    let oldStart = start + shift;
    for (; n < first.length; n++) {
      const [a, b, some] = first[n];
      const at = a - shift;
      if (at >= end) break;
      if (at < start) {
        letters = some.slice(0, start - at) + letters;
        oldStart = a;
      }
      if (at + some.length > end) {
        letters += some.slice(end - at);
        end = at + some.length;
      }
      shift += b - a - some.length;
    }
    out.push([oldStart, end + shift, letters, kind]);
  }
  for (; n < first.length; n++) out.push(first[n]);
  return out;
}

/**
 * ``edits``, changes of mend() in ``whole``, as changes of one character each:
 * a letter or a mark that stays is where it was, in the format that it had
 * (Python's _by_character, in parts.py).
 */
export function byCharacter(whole, edits) {
  const out = [];
  for (const [start, end, letters, kind] of edits) {
    const found = [];
    let done = 0;
    for (let at = start; at < end; at++) {
      const ch = whole[at];
      let letter = letters.slice(done, done + 1);
      if (letter && (ch === letter || (MARKS.has(ch) && MARKS.has(letter)))) done += 1;
      else letter = "";
      if (ch !== letter) found.push([at, at + 1, letter, kind]);
    }
    if (done === letters.length) out.push(...found);
    else for (let at = start; at < end; at++) out.push([at, at + 1, at === start ? letters : "", kind]);
  }
  return out;
}

/** ``closed`` for the text that ``changes`` make: what is new is open (Python's _moved). */
function moved(closed, changes) {
  if (!changes.length) return closed;
  let size = closed.length;
  for (const [start, end, letters] of changes) size += letters.length - (end - start);
  const out = new Uint8Array(size);
  let done = 0;
  let at = 0;
  for (const [start, end, letters] of changes) {
    out.set(closed.subarray(done, start), at);
    at += start - done + letters.length;
    done = end;
  }
  out.set(closed.subarray(done), at);
  return out;
}

/** Those of ``changes`` that are not inside a closed part of what they make (Python's _outside). */
function outside(changes, closed) {
  let shift = 0;
  return changes.filter(([start, end, letters]) => {
    const at = start - shift;
    shift += end - start - letters.length;
    if (letters) return !closed[at];
    return !(at > 0 && at < closed.length && closed[at - 1] === closed[at] && closed[at] !== 0);
  });
}

/** What of ``text`` stays as it is, not 0 where it does; null if nothing (Python's _closed). */
function closedOf(text, settings) {
  const closed = new Uint8Array(text.length);
  let some = false;
  let n = 1;
  const named = settings?.terms.length ? spans(text, settings) : [];
  for (const [a, b, kind] of [...spans(text, settingsFor(true)), ...named]) {
    if (kind === null) continue;
    closed.fill(n, a, b);
    n = 3 - n;
    some = true;
  }
  for (const [a, b] of [...englishSpansUnits(text), ...russianSpansUnits(text)]) {
    closed.fill(3, a, b);
    some = true;
  }
  return some ? closed : null;
}

// --- characters ------------------------------------------------------------------------------------

/** The changes of glyphs and of what does not show (Python's _characters). */
function characters(text) {
  const out = [];
  for (const match of text.matchAll(CHARACTER_RE)) {
    const at = match.index;
    if (match[0] === SOFT_HYPHEN && at && inAWord(text[at - 1])) {
      BREAK_AT_RE.lastIndex = at;
      const divided = BREAK_AT_RE.exec(text);
      if (divided !== null && inAWord(text[at + divided[0].length])) continue;
    }
    out.push([at, at + 1, LIGATURES.get(match[0]) ?? "", CHARACTER]);
  }
  return out;
}

// --- words ---------------------------------------------------------------------------------------------

const inAWord = (ch) => LETTERS.has(ch) || MARKS.has(ch) || DIGITS.has(ch);

/** Where the letters that end at ``end`` begin (Python's _start_of). */
function startOf(text, end) {
  let at = end;
  const least = Math.max(0, end - MAX_WORD - 1);
  while (at > least) {
    const ch = text[at - 1];
    if (!LETTERS.has(ch) && !(MARKS.has(ch) && at > 1 && LETTERS.has(text[at - 2]))) break;
    at--;
  }
  return at;
}

/** Where the letters that begin at ``start`` end (Python's _end_of). */
function endOf(text, start) {
  let at = start;
  const most = Math.min(text.length, start + MAX_WORD + 1);
  while (at < most) {
    const ch = text[at];
    if (!LETTERS.has(ch)) {
      const before = at > start ? text[at - 1] : "";
      if (!MARKS.has(ch) || !LETTERS.has(before) || !("oOgG".includes(before) || LETTERS.has(text[at + 1]))) break;
    }
    at++;
  }
  return at;
}

/** ``ch``, one code point, makes the letters beside it a part of something else (Python's _goes_on). */
const goesOn = (ch) => (isAlnum(ch) && !MARKS.has(ch)) || ch === "_";

/** The character at ``at``, and the one that ends there, as Python counts them; "" where there is none. */
const charAt = (text, at) => (at < text.length ? String.fromCodePoint(text.codePointAt(at)) : "");
const charBefore = (text, at) => [...text.slice(Math.max(0, at - 2), at)].pop() ?? "";

const every = (set, text) => {
  for (const ch of text) if (!set.has(ch)) return false;
  return true;
};
const none = (set, text) => {
  for (const ch of text) if (set.has(ch)) return false;
  return true;
};

/** ``word`` in lowercase latin_1995, with the marks of the library (Python's _latin). */
function latinOf(word) {
  word = canonicalizeMarks(word.toLowerCase());
  if (!none(CYRILLIC, word)) return cyrillicWordToLatin1995(word);
  return LETTER_2026_RE.test(word) ? latin2026WordTo1995(word) : word;
}

const capitals = (word) => word === word.toUpperCase();
const small = (ch) => ch === ch.toLowerCase();

/** ``left`` and ``right`` may be two parts of one word by their capitals (Python's _one_case). */
function oneCase(left, right) {
  if (small(right[0])) return left.length < 2 || !capitals(left);
  return capitals(left) && capitals(right) && (left.length > 1 || right.length > 1 || "OG".includes(left));
}

// --- marks --------------------------------------------------------------------------------------------------

/** The mark at ``mark`` with a space beside it, or null (Python's _apart). */
function apartOf(text, closed, mark) {
  const before = mark > 1 && SPACES.has(text[mark - 1]);
  const after = SPACES.has(text[mark + 1]);
  if (!before && !after) return null;
  const at = before ? mark - 1 : mark;
  if (at === 0 || !LETTERS.has(text[at - 1]) || closed[at - 1]) return null;
  const start = startOf(text, at);
  if (start && goesOn(charBefore(text, start))) return null;
  const then = after ? mark + 2 : mark + 1;
  let right = "";
  if (then < text.length && LETTERS.has(text[then]) && !closed[then]) {
    const end = endOf(text, then);
    if (end < text.length && goesOn(charAt(text, end))) return null;
    right = text.slice(then, end);
  } else if (then < text.length && (goesOn(charAt(text, then)) || MARKS.has(text[then]))) {
    return null;
  }
  return { start, at, then, before, after, left: text.slice(start, at), right };
}

/** The changes of the marks that stand apart from their letters (Python's _marks). */
function marks(text, closed, known) {
  const apart = new Map();
  for (const match of text.matchAll(MARK_RE)) {
    const mark = match.index;
    if (closed[mark]) continue;
    const it = apartOf(text, closed, mark);
    if (it !== null && none(CYRILLIC, it.left + it.right) && !FOREIGN_LETTER_RE.test(it.left + it.right)) apart.set(mark, it);
  }
  const out = signs(text, closed);
  if (!apart.size) return out;
  const quoted = quotes(text, closed, apart);
  const isNew = LETTER_2026_RE.test(text) && !LETTER_1995_RE.test(text);
  let word = ""; // the word that the last change put together, up to its right part
  let whole = ""; // with that part
  let follows = -1; // where that part begins
  let letters = []; // the changes of oʻ and gʻ in it
  const in2026 = () => {
    if (isNew || LETTER_2026_RE.test(whole)) for (const change of letters) change[2] = ONE_LETTER[change[2][0]];
  };
  for (const [mark, it] of apart) {
    const chained = it.start === follows;
    const left = chained ? word + it.left : it.left;
    if (left.length + it.right.length > MAX_WORD) continue;
    let join = markJoins(text[mark], it, latinOf(left), quoted.has(mark), known);
    if (join === BOTH && !oneCase(left, it.right)) join = NEITHER;
    if (join === NEITHER) continue;
    if (!chained) {
      in2026();
      letters = [];
    }
    const letter = left[left.length - 1];
    const ofLetter = "oOgG".includes(letter);
    const sign = ofLetter ? TURNED_COMMA : TUTUQ;
    const change = [it.at - 1, join === BOTH ? it.then : mark + 1, letter + sign, MARK];
    if (ofLetter) letters.push(change);
    out.push(change);
    word = left + sign;
    whole = word + it.right;
    follows = join === BOTH ? it.then : -1;
  }
  in2026();
  return inOrder(out);
}

// What markJoins says of a mark: nothing changes; it goes to the letter before
// it; that, and the letters after it follow.
const NEITHER = 0;
const LEFT = 1;
const BOTH = 2;

/** ``left``, before a mark, is a part of a word and no word (Python's _is_part). */
function isPart(left, right) {
  if (!markBetween(left, right)) return false;
  if (left.endsWith("o")) return BEFORE_O_RE.test(left);
  if (left.endsWith("g")) return left === "g" || (left.endsWith("o\u02bbg") && right.startsWith("ri"));
  if (ALSO_WORDS.has(left)) return AFTER_WORDS_RE.test(left + TUTUQ + right);
  return BEFORE_TUTUQ.has(left);
}

/** A mark may stand between these letters (Python's _mark_between). */
function markBetween(left, right) {
  const vowel = VOWEL_LETTERS.has(right[0]);
  const last = left[left.length - 1];
  if (last === "g") return vowel || left !== "g";
  return right !== "" && (vowel !== VOWEL_LETTERS.has(last) || ((left === "as" || left === "is") && right[0] === "h"));
}

/** What the mark of ``it`` joins (Python's _mark_joins). */
function markJoins(mark, it, left, quote, known) {
  const right = latinOf(it.right);
  const last = left[left.length - 1];
  if (!(last >= "a" && last <= "z")) return NEITHER;
  const inG = (last === "g" && !ENDS_IN_G_RE.test(left)) || left === ENDS_IN_O;
  const opens = mark === "\u2018" || mark === "\u02bb";
  if (!right) return inG && it.before && !quote && opens ? LEFT : NEITHER;
  if (known !== null && known(left + (last === "o" || last === "g" ? TURNED_COMMA : TUTUQ) + right)) {
    if ((it.after && !it.before) || !(known(left) && known(right))) return BOTH;
  }
  if (quote) return NEITHER;
  if (
    (left === "o" || left === "g")
    && (AFTER_LETTERS.has(right) || NAMES_LETTERS.some((name) => right.startsWith(name)) || !markBetween(left, right))
  ) {
    return it.before && it.after ? LEFT : NEITHER;
  }
  if (!markBetween(left, right)) return inG && it.before && it.after && opens ? LEFT : NEITHER;
  if (isPart(left, right)) return BOTH;
  if (it.before && !it.after) {
    if (known !== null && known(left) && known(right)) return NEITHER;
    if (last === "o" || inG) return BOTH;
    return last !== "g" && (mark === "\u2019" || mark === "\u02bc") ? BOTH : NEITHER;
  }
  if (last === "o" && none(VOWEL_LETTERS, right)) return BOTH;
  if (opens) {
    if (it.before) return inG ? LEFT : NEITHER;
    if (last === "o" && left !== ENDS_IN_O) return BOTH;
  }
  return NEITHER;
}

/** The changes of ъ apart from its letters (Python's _signs). */
function signs(text, closed) {
  const out = [];
  for (const match of text.matchAll(SIGN_RE)) {
    const mark = match.index;
    if (closed[mark]) continue;
    const it = apartOf(text, closed, mark);
    if (it === null || !it.right || "ъЪ".includes(it.right[0]) || !every(CYRILLIC, it.left + it.right)) continue;
    if (!oneCase(it.left, it.right)) continue;
    if (it.after && !isPart(latinOf(it.left), latinOf(it.right))) continue;
    out.push([it.at, it.then, text[mark], MARK]);
  }
  return out;
}

/** The marks that open or close a quote (Python's _quotes). */
function quotes(text, closed, apart) {
  const out = new Set();
  let open = new Map(); // the mark, and whether it is after a part of a word: [[offset, sentence]]
  let sentence = 0;
  for (const match of text.matchAll(QUOTE_SCAN_RE)) {
    const mark = match.index;
    const ch = text[mark];
    if (!QUOTE_MARKS.has(ch)) {
      sentence++;
      if (NEWLINES.has(ch)) open = new Map();
      continue;
    }
    if (closed[mark]) continue;
    let it = apart.get(mark) ?? null;
    if (it !== null && !it.right) it = null;
    const after = text[mark + 1];
    if (after !== undefined && inAWord(after)) {
      if (!DIGITS.has(after) && (mark === 0 || BEFORE_QUOTE.has(text[mark - 1]))) {
        const part = it !== null && !dividedBefore(text, it.start) && isPart(latinOf(it.left), latinOf(it.right));
        const key = ch + part;
        if (!open.has(key)) open.set(key, []);
        open.get(key).push([mark, sentence]);
      }
      continue;
    }
    if (mark === 0 || " \t\u00a0".includes(text[mark - 1]) || NEWLINES.has(text[mark - 1])) continue;
    for (const part of mayClose(text, mark, it)) {
      let found = null;
      for (const opening of OPENED_BY.get(ch)) {
        const some = open.get(opening + part);
        if (!some || !some.length) continue;
        const [at, where] = some[some.length - 1];
        if ((!part || where === sentence) && (found === null || at > found[found.length - 1][0])) found = some;
      }
      if (found !== null) {
        out.add(found.pop()[0]);
        out.add(mark);
        break;
      }
    }
  }
  return out;
}

/** The letters from ``start`` follow a hyphen at the end of a line (Python's _divided_before). */
const dividedBefore = (text, start) => start > 1 && NEWLINES.has(text[start - 1]) && HYPHENS.has(text[start - 2]);

/** What the mark at ``mark`` may close: quotes after a word, false, and after a part of one, true (Python's _may_close). */
function mayClose(text, mark, it) {
  if (!LETTERS.has(text[mark - 1])) return [false, true];
  const start = startOf(text, mark);
  const left = latinOf(text.slice(start, mark));
  if (start && QUOTE_MARKS.has(text[start - 1])) return [false];
  if (ENDS_IN_TUTUQ.has(left) || (it !== null && isPart(left, latinOf(it.right)))) return [];
  if (left.endsWith("o") || left.endsWith("g")) return "'`\u2019".includes(text[mark]) ? [false] : [];
  return [false, true];
}

// --- hyphens -----------------------------------------------------------------------------------------------

// What stays() says of a hyphen at the end of a line: a word is divided there;
// the hyphen is the word's own; nothing changes.
const DIVISION = 0;
const STAYS = 1;
const LEAVE = 2;

/** The changes of the hyphens, and the newlines that they take away (Python's _hyphens). */
function hyphens(text, closed, known) {
  const out = [];
  const joined = new Set();
  let group = []; // the divisions one after another: [start, at, end, newline]
  for (const match of text.matchAll(BREAK_RE)) {
    const at = match.index;
    const end = at + match[0].length;
    const newline = match[1] === undefined ? -1 : text.indexOf(match[1], at);
    if (newline < 0 && known === null && text[at] !== SOFT_HYPHEN) continue;
    if (at === 0 || end >= text.length || closed[at - 1] || closed[at] || closed[end]) continue;
    if (newline >= 0 && itemAt(text, end)) continue;
    const before = text[at - 1];
    const then = text[end];
    if (DIGITS.has(before) || DIGITS.has(then)) {
      if (newline >= 0 && inAWord(before) && inAWord(then) && !MARKS.has(then)) {
        out.push([at, end, hard(text[at]), HYPHEN]);
        joined.add(newline);
      }
      continue;
    }
    if (!LETTERS.has(then)) continue;
    const start = startOf(text, at);
    if (start === at) continue;
    if (group.length && group[group.length - 1][2] !== start) {
      divided(text, group, known, out, joined);
      group = [];
    }
    group.push([start, at, end, newline]);
  }
  if (group.length) divided(text, group, known, out, joined);
  return [inOrder(out), joined];
}

/** The hyphen to write for ``hyphen`` where it stays. */
const hard = (hyphen) => (hyphen === SOFT_HYPHEN ? "-" : hyphen);

/** An item of a list begins at ``at``. */
function itemAt(text, at) {
  ITEM_AT_RE.lastIndex = at;
  return ITEM_AT_RE.test(text);
}

/** The changes of ``group``, divisions with letters between them only (Python's _divided). */
function divided(text, group, known, out, joined) {
  const first = group[0][0];
  if (group.length > MAX_DIVISIONS || (first && goesOn(charBefore(text, first)))) return;
  const then = group[group.length - 1][2];
  const last = endOf(text, then);
  if (last < text.length && goesOn(charAt(text, last))) return;
  const pieces = [...group.map(([start, at]) => text.slice(start, at)), text.slice(then, last)];
  const whole = pieces.join("");
  if (whole.length > MAX_WORD || FOREIGN_LETTER_RE.test(whole)) return;
  const change = (n, letters) => {
    const [, at, end, newline] = group[n];
    out.push([at, end, letters, newline < 0 ? INNER_HYPHEN : HYPHEN]);
    if (newline >= 0) joined.add(newline);
  };
  if (!every(CYRILLIC, whole) && !none(CYRILLIC, whole)) {
    if (group.length === 1 && group[0][3] >= 0 && isRomanNumeral(pieces[0], "", "", latinOf(pieces[1]))) {
      change(0, hard(text[group[0][1]]));
    }
    return;
  }
  // Runs of pieces, [first, after the last], without the inner hyphens that
  // words does not know; what it knows is one piece.
  const runs = [[[0, 1]]];
  let n = 0;
  while (n < group.length) {
    const run = runs[runs.length - 1];
    if (group[n][3] >= 0 || text[group[n][1]] === SOFT_HYPHEN) {
      run.push([n + 1, n + 2]);
      n++;
      continue;
    }
    const since = run[run.length - 1][0];
    let stop = 0;
    if (oneCase(pieces.slice(since, n + 1).join(""), pieces[n + 1])) {
      for (stop = pieces.length; stop > n + 1; stop--) if (known(pieces.slice(since, stop).join(""))) break;
      if (stop === n + 1) stop = 0;
    }
    if (stop) {
      for (let k = n; k < stop - 1; k++) change(k, "");
      run[run.length - 1] = [since, stop];
      n = stop - 1;
    } else {
      runs.push([[n + 1, n + 2]]);
      n++;
    }
  }
  for (const run of runs) {
    dividedAtLines(text, run.map(([a, b]) => pieces.slice(a, b).join("")), run.slice(0, -1).map(([, b]) => b - 1), group, known, change);
  }
}

/** The changes of the divisions ``breaks`` between ``pieces`` (Python's _divided_at_lines). */
function dividedAtLines(text, pieces, breaks, group, known, change) {
  let parts = [pieces[0]];
  let waiting = [];
  for (let i = 0; i <= breaks.length; i++) {
    const end = i === breaks.length;
    const n = breaks[i];
    let verdict = LEAVE;
    if (!end) {
      verdict = group[n][3] < 0 ? DIVISION : stays(parts.join(""), pieces.slice(i + 1).join(""), pieces[i + 1], known);
      if (verdict === DIVISION) {
        waiting.push(n);
        parts.push(pieces[i + 1]);
        continue;
      }
    }
    if (waiting.length) {
      const sure = new Set(waiting.map((_, k) => k).filter((k) => group[waiting[k]][3] < 0));
      if (sure.size === waiting.length || (known !== null && known(parts.join(""))) || fits(parts, sure)) {
        for (const m of waiting) change(m, "");
      }
    }
    if (verdict === STAYS) change(n, hard(text[group[n][1]]));
    if (!end) {
      parts = [pieces[i + 1]];
      waiting = [];
    }
  }
}

/** What the hyphen between ``left`` and ``right`` is (Python's _stays). */
function stays(left, right, piece, known) {
  const a = latinOf(left);
  const b = latinOf(right);
  let oneWord = false;
  if (known !== null) {
    oneWord = known(left + right);
    const twoWords = known(`${left}-${right}`);
    if (oneWord && twoWords) { // The list has both and says nothing.
      oneWord = false;
      known = null;
    } else if (twoWords) {
      return STAYS;
    }
  }
  const letters = lettersOf(a);
  if (hangs(left, a, b) && !oneWord) return LEAVE;
  if ((PAIRS_BY_FIRST.get(a) ?? []).some((second) => b.startsWith(second))) return STAYS;
  if (b.startsWith(a) && ((letters > 2 && !NOT_TWICE.has(a)) || TWICE.has(a))) return STAYS;
  if (!oneWord && pairByRule(a, b)) return STAYS;
  if (a.endsWith("ma") && a.length > 3 && b.startsWith(a.slice(0, -2))) return STAYS;
  if ((a.endsWith("dan") && a.length > 4 && b.startsWith(a.slice(0, -3))) || (a === "o\u02bbzini" && b === "o\u02bbzi")) {
    return STAYS;
  }
  if (!small(piece[0])) {
    if (left.length > 1 && capitals(left) && capitals(right)) return oneWord ? DIVISION : LEAVE;
    return STAYS;
  }
  if (capitals(left) && a !== "o\u02bb") return isRomanNumeral(left, "", "", b) ? STAYS : LEAVE;
  if (letters < 2 && a !== "o\u02bb") return LEAVE;
  if (b === "ku") return STAYS;
  if (VERBS_BEFORE_RE.has(b)) {
    if ((VERBS_BEFORE_RE.get(b).test(a) && !NOT_VERB_RE.test(a)) || (b === "chi" && IMPERATIVES.has(a))) return STAYS;
    if (b === "a" || b === "u" || b === "yu") return LEAVE;
  }
  if (oneWord) return DIVISION;
  if (ALIKE_RE.test(`${a}-${b}`) || INTENSIVE_RE.test(`${a}-${b}`)) return STAYS;
  if (known !== null && knownPair(a, b) && known(left) && known(right)) return STAYS;
  return DIVISION;
}

/** How many letters ``word``, in ``latin_1995``, has: ``sh`` is one. */
const lettersOf = (word) => word.replace(DIGRAPH_RE, "-").length;

/** ``b`` is the end of the word that ``a`` begins (Python's _is_a_part). */
const isAPart = (a, b) =>
  SUFFIXES_RE.test(b) || SECOND_PARTS_RE.test(b) || (VOWEL_LETTERS.has(a.at(-1)) && SUFFIXES_AFTER_VOWEL_RE.test(b));

/** Two words that ``words`` knows are a pair (Python's _known_pair). */
function knownPair(a, b) {
  if (Math.min(lettersOf(a), lettersOf(b)) < 4 || lettersOf(a) + lettersOf(b) < 9) return false;
  if (VOWEL_LETTERS.has(a.at(-1)) && VOWEL_LETTERS.has(b[0])) return false;
  return !(isAPart(a, b) || PREFIXES.has(a) || FIRST_PARTS.has(a));
}

/** ``a`` and ``b`` are a pair by what they are (Python's _pair_by_rule). */
function pairByRule(a, b) {
  if (CLASSES.some((names) => names.includes(a) && names.some((name) => b.startsWith(name)))) return true;
  if (NOT_FIRST.has(a) || isAPart(a, b)) return false;
  const letters = lettersOf(a);
  const after = lettersOf(b);
  if (SHORT_ADJECTIVES.has(a) || FIRST_WORDS.has(a) || (letters > 5 && /(?:iy|lik)$/u.test(a))) return after > 2;
  if ((letters > 5 && a.endsWith("chi")) || (letters > 6 && a.endsWith("iya"))) return after > 3;
  if (a.endsWith("ik")) return letters > 4 && (after > 4 || IK_IY_RE.test(b));
  if (/[ia]sh$/u.test(a)) return (letters > 4 && after > 4) || (letters > 3 && VERBAL_NOUN_RE.test(b));
  return false;
}

/** The hyphen after ``left`` stands for the end of the next word (Python's _hangs). */
function hangs(left, a, b) {
  if (!AFTER_HANGING.has(b)) return false;
  if (b !== "va") return true;
  if (a.length < 4 || BEFORE_VA.has(a)) return false;
  return !(!small(left[0]) && SURNAME_RE.test(a) && !PREFIXES.has(a));
}

/** A word may be divided into ``pieces`` at the ends of lines (Python's _fits). */
function fits(pieces, sure) {
  const word = pieces.join("");
  const [places, sounds] = cuts(word, wordClass(word), true);
  if (places === null || !places.length) return false;
  const vowels = [];
  sounds.forEach((some, at) => {
    for (const sound of some) if (VOWELS.has(sound)) vowels.push(at);
  });
  let at = 0;
  for (let n = 0; n < pieces.length; n++) {
    const piece = pieces[n];
    const letters = [...piece].filter((ch) => !MARKS.has(ch)).length;
    if (letters < 2 && !(n === 0 && latinOf(piece) === "o\u02bb")) return false;
    at += piece.length;
    if (n === pieces.length - 1 || sure.has(n)) continue;
    const i = places.findIndex((_, k) => vowels[k] < at && at <= vowels[k + 1]);
    if (i < 0) return false;
    if (places[i] !== null) {
      if (places[i] !== at) return false;
      continue;
    }
    const opening = sounds.slice(at, vowels[i + 1] + 1).flat().filter((sound) => !VOWELS.has(sound));
    if (!sounds[at].length || !opening.length || opening.length > 2) return false;
    if (opening.length === 2 && !mayOpen(opening[0], opening[1])) return false;
  }
  return true;
}

// --- lines ----------------------------------------------------------------------------------------------------

// What nextLine() says: the lines are joined already; the next one begins with
// a small letter; with a capital, a digit or a sign; the line ends here.
const JOINED = 0;
const SMALL = 1;
const LARGE = 2;
const ENDS = 3;

const isBlank = (ch) => ch === " " || ch === "\t" || ch === "\u00a0";

/** The changes of the lines that end inside a paragraph (Python's _lines). */
function linesOf(text, closed, joined) {
  const out = [];
  const cp = codePointIndexer(text);
  const lines = []; // where a line begins, and its text begins and ends
  const ends = [];
  let start = 0;
  const line = (stop) => {
    let first = start;
    let last = stop;
    while (first < last && isBlank(text[first])) first++;
    while (last > first && isBlank(text[last - 1])) last--;
    lines.push([start, first, last]);
  };
  for (const match of text.matchAll(NEWLINE_RE)) {
    line(match.index);
    ends.push(match.index);
    start = match.index + match[0].length;
  }
  line(text.length);
  for (let n = 0; n < lines.length; ) {
    let stop = n;
    while (stop < lines.length && lines[stop][1] < lines[stop][2]) stop++;
    paragraph(text, closed, joined, lines.slice(n, stop), ends.slice(n, stop), cp, out);
    n = stop + 1;
  }
  return out;
}

/** linesOf() for the lines of one paragraph (Python's _paragraph). ``cp`` counts code points. */
function paragraph(text, closed, joined, lines, ends, cp, out) {
  if (lines.length < 2 || lines.some(([, begins, last]) => cp(last) - cp(begins) > MAX_LINE)) return;
  const follows = [];
  let wide = 0; // how long a line is that surely goes on
  for (let n = 0; n < lines.length - 1; n++) {
    const kind = joined.has(ends[n]) ? JOINED : nextLine(text, closed, ends[n], lines[n], lines[n + 1]);
    follows.push(kind);
    if (kind === JOINED || kind === SMALL) wide = Math.max(wide, cp(lines[n][2]) - cp(lines[n][0]));
  }
  let head = -1; // where the line that is put together begins
  let length = 0;
  follows.forEach((kind, n) => {
    const [start, begins, last] = lines[n];
    if (head < 0) head = begins;
    length += cp(last) - cp(begins);
    if (kind === JOINED) return;
    if (kind !== ENDS && !greets(text, head, last)) {
      let join = length >= MIN_LINE;
      if (kind === LARGE) {
        const full = SENTENCE_END_RE.test(text.slice(Math.max(begins, last - 4), last));
        join = wide >= 2 * MIN_LINE && (cp(last) - cp(start)) * 20 >= wide * (full ? 18 : 15);
      }
      if (join) {
        out.push([last, lines[n + 1][1], " ", LINE]);
        length++;
        return;
      }
    }
    head = -1;
    length = 0;
  });
}

/** How a line goes on into the next (Python's _next_line). */
function nextLine(text, closed, newline, [, begins, last], [nextStart, nextBegins, nextLast]) {
  if (closed[newline] || closed[last - 1] === 3 || closed[nextBegins] === 3) return ENDS;
  if (nextBegins - nextStart > 1 || text[nextStart] === "\t" || text[last - 1] === ":" || text[last - 1] === ";") return ENDS;
  const following = text.slice(nextBegins, nextLast);
  if (TABLE_RE.test(text.slice(begins, last)) || TABLE_RE.test(following)) return ENDS;
  if (itemAt(following, 0) || NUMBER_RE.test(following)) return ENDS;
  if (startsWithOne(text, nextBegins, CLOSINGS)) return ENDS;
  if (last - 1 > begins && HYPHENS.has(text[last - 1]) && inAWord(text[last - 2])) {
    // A hyphen that hyphens() left: only ilmiy- va oʻquv is one line.
    const left = text.slice(startOf(text, last - 1), last - 1);
    if (!left || !hangs(left, latinOf(left), latinOf(text.slice(nextBegins, endOf(text, nextBegins))))) return ENDS;
  }
  let at = nextBegins;
  while (at < nextLast - 1 && at < nextBegins + 3 && "(«“„\"‘'".includes(text[at])) at++;
  return LETTERS.has(text[at]) && small(text[at]) ? SMALL : LARGE;
}

/** What begins at ``at`` begins with one of ``names``, in any case. */
function startsWithOne(text, at, names) {
  const begins = text.slice(at, at + 20).toLowerCase();
  return names.some((name) => begins.startsWith(name));
}

/** The line from ``head`` to ``last`` is a greeting or a signature (Python's _greets). */
function greets(text, head, last) {
  return startsWithOne(text, head, CLOSINGS) || (startsWithOne(text, head, GREETINGS) && "!,".includes(text[last - 1]));
}

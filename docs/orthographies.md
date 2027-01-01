# The three orthographies and their rules

- [The alphabets](#the-alphabets)
- [Context-dependent rules](#context-dependent-rules)
- [Two spellings from the official dictionary](#two-spellings-from-the-official-dictionary)
- [Dates and month names](#dates-and-month-names)
- [Roman numerals](#roman-numerals)
- [The two modifier marks](#the-two-modifier-marks)

What no rule can tell, `ц`, `ъ`, `ь` and `э` in loanwords, is in a table:
[table-of-stems.md](table-of-stems.md).

## The alphabets

The three alphabets, in their alphabetical order, are exposed as
`LATIN_2026_ALPHABET`, `LATIN_1995_ALPHABET` and `CYRILLIC_ALPHABET`:

| Orthography | Letters, in order |
| --- | --- |
| `latin_2026` (28) | A B D E F G Ğ H I J K L M N O Ö P Q R S Ş Ç T U V X Y Z |
| `latin_1995` (28) | A B D E F G H I J K L M N O P Q R S T U V X Y Z Oʻ Gʻ Sh Ch |
| `cyrillic` (35) | А Б В Г Д Е Ё Ж З И Й К Л М Н О П Р С Т У Ф Х Ц Ч Ш Ъ Ь Э Ю Я Ў Қ Ғ Ҳ |

The tutuq belgisi `ʼ` belongs to both Latin alphabets but is not a letter: it
is a separate sign, `TUTUQ`, and is in neither list. Both laws list it last,
and `sort_key` sorts it there, after the last letter.

| Sound | `cyrillic` | `latin_1995` | `latin_2026` |
| --- | --- | --- | --- |
| /ʃ/ | ш | sh | **ş** |
| /tʃ/ | ч | ch | **ç** |
| /ʁ/ | ғ | gʻ | **ğ** |
| /oʻ/ | ў | oʻ | **ö** |
| /q/ | қ | q | q |
| /h/ | ҳ | h | h |
| /x/ | х | x | x |
| /dʒ/ | ж | j | j |
| glottal stop | ъ | ʼ | ʼ |

Only the four bolded rows differ between the two Latin alphabets. Everything
else is shared, which is why `latin_1995` serves as the pivot for every
conversion.

### Other forms of `ö` and `ş`

Law No. O'RQ-1184 writes the letters as `ö`
and `ş`, and that is what this library emits. Three other glyphs are accepted
for them: o with macron (U+014D) and o with caron (U+01D2) for `ö`, and s
with comma below (U+0219), the Romanian letter that keyboards and fonts show
like `ş` (s with cedilla, U+015F), for `ş`. They are read as `ö` and `ş`
whenever the text is read as, or converted to, the 2026 orthography, and
never appear in 2026 output. `detect_script` counts them as 2026 letters, and
`normalize` and `sort_key` read them as `ö` and `ş`:

```python
>>> from akademtranslit import to_latin
>>> to_latin("ōrdak")
'ördak'
>>> to_latin("To" + chr(0x0219) + "kent")
'Toşkent'

```

## Context-dependent rules

Seven readings depend on position rather than on the letter alone:

| Rule | Example |
| --- | --- |
| `е` is `ye` word-initially and after a vowel, `e` otherwise | Ер → Yer, поезд → poyezd, тезда → tezda |
| `ц` is `s` at the end of a word and before Uzbek suffixes only, `ts` after a vowel elsewhere, `s` otherwise — see below | марганец → marganes, ненецлар → neneslar, милиция → militsiya, функция → funksiya, цирк → sirk |
| `ts` is `т` + `с` before an Uzbek suffix, `т` + `ш` before `h`, `ц` otherwise — a heuristic, see below | ketsa → кетса, hayotsiz → ҳаётсиз, adabiyotshunos → адабиётшунос, operatsiya → операция |
| `с` before `ҳ` takes a separator in `latin_1995` | Исҳоқ → Isʼhoq (not `Ishoq`) |
| `ъ` is dropped after a consonant before `е ё ю я` and after `ў`, `ʼ` otherwise | объект → obyekt, мўъжиза → moʻjiza, маъно → maʼno |
| `ь` is `y` before `о` and is dropped otherwise | бульон → bulyon, павильон → pavilyon, альбом → albom |
| `e` is `э` word-initially and after a vowel, except before `v`; `е` otherwise | ekran → экран, poeziya → поэзия, aeroport → аэропорт, tezda → тезда, Aliev → Алиев |

The `v` exception keeps surnames romanized the Russian way as they are written
in Cyrillic: Aliev, Alievning and Kiev give Алиев, Алиевнинг and Киев. The
standard spellings Aliyev and Kiyev give the same Cyrillic.

### `ц`, from Cyrillic to Latin

The rule, in order (0.3.2):

| Where `ц` is | Latin | Examples |
| --- | --- | --- |
| at the end of a word | `s` | марганец → marganes, ненец → nenes, шприц → shpris, кварц → kvars |
| before Uzbek suffixes only: `-лар`, `-лари`, `-ларим`, `-ларинг`, `-ларимиз`, `-ларингиз`, then `-нинг`, `-ни`, `-га`, `-да`, `-дан`, `-даги` or `-гача`, each if it is there | `s` | ненецлар → neneslar, шприцни → shprisni, ненецларнинг → neneslarning |
| after a vowel, anywhere else | `ts` | милиция → militsiya, лицей → litsey, боцман → botsman, плацдарм → platsdarm, шприци → shpritsi |
| at the start of a word or after a consonant | `s` | цирк → sirk, функция → funksiya |
| a double `ц` is read as one (0.15.0) | | пицца → pitsa, Ницца → Nitsa |

The first row, measured on the 183 words with `ц` of the 1999
Cyrillic-Latin spelling dictionary, gives 144 right where the `ts`/`s` rule
alone gave 142, and breaks none; `ts` only between two vowels would break
five (`botsman`, `platsdarm`, …). The second row follows the «Oʻzbek
tilining katta imlo lugʻati» (2023), which writes `neneslar`. Surnames
follow the rule too: `Кац` → `Kas`, `Швец` → `Şves`. The other direction
does not change: `marganes` → `марганес` (see
[Known lossy mappings](limits.md#known-lossy-mappings)).

### `sʼh`

The separator needs a note. In `latin_1995`, `sh` is a digraph, so a genuine
s+h sequence has to be separated with the tutuq belgisi or it reads as `ш`. The
2026 alphabet does not need the separator, because `ş` carries that sound —
`Isʼhoq` becomes simply `Ishoq`, while `ish` (work) becomes `iş`. The pair
survives the round trip in both directions.

### `ts`, from Latin to Cyrillic

The `ts` rule needs a note of its own. In loanwords `ts` is the letter `ц`;
where a stem ending in `t` meets a suffix beginning with `s` it is two letters:
`ketsa` (if he goes) is кетса, not кеца. There is no dictionary, only a short
list of loanwords, so the reading comes from the shape of the word. The checks
run in order and the first that applies wins:

- the `s` starts `sh` → `т` + `ш`: adabiyotshunos → адабиётшунос;
- the word starts with `ts` → `ц`: tsement → цемент;
- `i` and then a vowel or `y` follow → `ц`: operatsiya → операция, ratsion →
  рацион;
- a loanword whose tail would pass for suffixes → `ц`. The list: names in
  `-mitsin`, `-rubitsin`, `-floksatsin` and `-leytsin`, plus `glitsin`,
  `oksitotsin`, `rifampitsin`, `amikatsin` and `aktsiz`; and words beginning
  with one of the `-ица` stems `tablits`, `teplits`, `stolits`, `ulits`,
  `bolnits`, `granits`, `gostinits`, and since 0.17.0 `kunits`, `ostrits`,
  `yedinits`, `pivnits`, `pshenits`, `mokrits`, `chechevits`, and since 0.17.1 `stupits`
  (`TS_LOANWORD_STEMS` in `tables.py`); since 0.16.0 `patsan` (пацан), and
  `-meditsina` and `vaktsina` (meditsinam → медицинам); since 0.17.0
  `indometatsin`, `aminatsin`, `karbetotsin`, `melanotsin`, `pentazotsin` and
  names in `-tetradetsin`. Inflected forms count too: levofloksatsinni → левофлоксацинни,
  tablitsada → таблицада. The list exists to split `ts`; it is not a dictionary and is not
  meant to grow. Uzbek words with the same endings keep `т` + `с` — bitsa,
  bitsin, oʻqitsa, koʻrsatsin, and nouns in `-kt` with `-siz` such as
  kontaktsiz;
- the rest of the word is Uzbek suffixes → `т` + `с`. The `s` must open one of
  `-sa`, `-sak`, `-sam`, `-sang`, `-sangiz`, `-salar`, `-sin`, `-sinlar`,
  `-siz`, `-sizlik` or `-sevar`, and anything after it must be further suffixes
  or particles (`-lik`, `-lar`, `-ga`, `-da`, `-ni`, `-man`, `-mi`, `-gina`,
  `-yu`, `-ku`, `-yoq`, `-mikan`, …): ketsinmi → кетсинми, hayotsizlik →
  ҳаётсизлик, aytsangizgina → айтсангизгина. Since 0.4.1 the `s` may also open
  `-simon`, and after `-siz` and `-simon` come the suffixes of a noun, each in
  its place (`-lik` or `-lar`, a possessive, a case, a particle), or a verb
  made with `-lan` or `-lash` and its suffixes: otsimonlar → отсимонлар,
  harakatsizliklari → ҳаракатсизликлари, rahatsizlantiradi →
  раҳатсизлантиради. Since 0.16.0 the same may follow `-soz` and `-sifat`
  (avtomatsozlik → автоматсозлик, itsifat → итсифат), and the forms of a verb
  follow `-sira-` (yotsiradi → ётсиради). Since 0.16.0 too, `-sa` and `-sin`
  take more endings (ketsaydi → кетсайди, aytsalaringiz → айтсаларингиз,
  ketsinki → кетсинки), and `-san` or `-sanlar` may follow a noun (yigitsan →
  йигитсан), with particles after them; since 0.17.0 also ketsaydinglar →
  кетсайдинглар, ketsaydikan → кетсайдикан and ketsanglarki → кетсангларки,
  and the compounds in `-saroy` and `-sanoat` (tijoratsaroy → тижоратсарой,
  oziqovqatsanoat → озиқовқатсаноат). Starting with the right letters is
  not enough, so meditsina (`sin` + `a`), natsizm (`siz` + `m`) and pretsizion
  keep `ц`;
- otherwise `ц`: leykotsit → лейкоцит, protsent → процент.

The known misses:

- A loanword off that list whose tail looks like a suffix gets `т` + `с`:
  stolovitsa → столовитса (столовица). oksitotsin, rifampitsin and the
  `-rubitsin` names had this problem in 0.1.1 and are on the list since 0.2.0.
- A stem on the list also takes a native ending: granitsiz (granite + `-siz`)
  → границиз, not гранитсиз.
- An Uzbek word whose `t` + `s` boundary is not in the list keeps `ц`:
  compounds such as oʻtsoʻndirgich → ўцўндиргич (ўтсўндиргич) and
  tijoratsaroy → тижорацарой (тижоратсарой). `-simon` was one until 0.4.1
  (otsimon was оцимон), and `-soz` and ketsaydi until 0.16.0. The
  [table of stems](table-of-stems.md) has some compounds, such as otsoqol (отсоқол).
- pitsa and nitsa are wrong by the rules either way: питса and нитса now, пица
  and ница before 0.1.1. The table of stems has them, пицца since 0.14.0
  and Ницца since 0.15.0.

## Two spellings from the official dictionary

Since 0.4.0. The «Oʻzbek tilining katta imlo lugʻati» (Kafolat print, 2023) settles two
spellings that the letters alone get wrong, in both directions:

- A lone `е` before a hyphen and a letter is the `e` of *elektron*:
  `е-илова` ↔ `e-ilova`, `Е-имзо` ↔ `E-imzo`, as the dictionary writes
  `e-imzo`, `e-meyl` and `e-xat` (before 0.4.0, `ye-ilova` and `Э-имзо`).
  The hyphen is `-`, U+2010 or U+2011. An `e` with no hyphen after it
  (`ega`, `eʼlon`) and `ye-` keep the letter rules.
- The dictionary adds the third-person possessive to `parvo`, `avzo`, `obroʻ`
  and `mavqe` as `-yi`. Cyrillic writes парвойи, авзойи and обрўйи with
  `й`, which the letters read as `y`, but мавқеи without it: a word that
  begins with мавқеи is `mavqeyi` (мавқеини → `mavqeyini`), and back.
  мавқе and the accusative мавқени stay `mavqe` and `mavqeni`.

```python
>>> from akademtranslit import to_cyrillic, to_latin
>>> to_latin("е-илова, Е-ИМЗО, мавқеини", variant="latin_1995")
'e-ilova, E-IMZO, mavqeyini'
>>> to_cyrillic("e-imzo, mavqeyidan, eʼlon")
'е-имзо, мавқеидан, эълон'

```

`normalize` keeps its keys for both (`ye ilova`, `mavqei`), as it did for the
rules of 0.3.2.

The 36 words of `evaluation/official/rasmiy-yozuvlar.tsv` are headwords in
the official spelling dictionaries, «Oʻzbek tilining katta imlo lugʻati» and
«Oʻzbek tilining oʻquv imlo lugʻati» (Kafolat print, 2023);
`tests/test_official_spellings.py` checks that each comes back from Cyrillic
unchanged and, where lex.uz writes it in both scripts, as lex.uz does
(`byudjet` ↔ бюджет, `obyekt` ↔ объект, `pavilyon` ↔ павильон). The month
names `sentyabr` and `oktyabr` come back as `sentabr` and `oktabr` (see
the next section).

## Dates and month names

Cyrillic writes no hyphen after the number of a year or of a day of the
month, as the 1956 spelling rules do (paragraph 47); Latin writes one (rule
56 of Resolution No. 339 of 1995). From 0.3.2 `convert`, `to_latin` and
`to_cyrillic` write the separator as the target does when a date changes
script. Within one script — `latin_1995` ↔ `latin_2026`, or an orthography
to itself — the separator is the author's and stays as written:

```python
>>> from akademtranslit import convert
>>> to_cyrillic("1991-yilning 1-sentabri")
'1991 йилнинг 1 сентябри'
>>> to_latin("1956 йил 22 сентябрь")
'1956-yil 22-sentabr'
>>> to_latin("2026 yil 1 sentabr")
'2026 yil 1 sentabr'
>>> convert("1991-йилда", source="cyrillic", target="cyrillic")
'1991-йилда'

```

The script is the one the word after the number is read in: with a named
`source`, that source; with `source="auto"`, the one `convert` reads that
word in, so in a text with both, each date goes by its own word
(`1956 йил va 1956 yil` to Latin gives `1956-yil va 1956 yil`).

Other ordinals keep the hyphen in both: `5-sinf` ↔ `5-синф`, `39-son` ↔
`39-сон`, `60-yillar` ↔ `60-йиллар`. A number is a date when no letter or
digit comes before it, exactly one hyphen or space comes after it, and then

- a year: to Cyrillic, three or four digits and a word that begins with
  `йил` (`йил`, `йили`, `йилда`, `йилнинг`, `йиллар`, …); to Latin, 1000 to
  2099 and a word that begins with `yil`, since a smaller number is mostly a
  count (`5 yil ishladi`, five years);
- a day: 1 to 31 and a month name, with `ь`, the possessive `-i` and one of
  the case endings `-ning`, `-ni`, `-ga`, `-da`, `-dan`, `-dagi`, `-gacha`,
  each if it is there (`1-sentabri`, `8-martda`, `31-dekabrgacha`).

U+2011 NON-BREAKING HYPHEN becomes U+00A0 NO-BREAK SPACE and back, so the
date stays on one line. Protected spans keep their text.

`dates=False` (since 0.9.0; `convert`, `to_latin`, `to_cyrillic`,
`convert_detailed`; `{ dates: false }` in JavaScript, `--no-dates` on the
command line) leaves the separator as the source has it, for a
letter-for-letter conversion of an official text. The default, `True`, is
the rule above:

```python
>>> to_latin("2017 йил 25 декабрдаги", "latin_1995"), to_latin("2017 йил 25 декабрдаги", "latin_1995", dates=False)
('2017-yil 25-dekabrdagi', '2017 yil 25 dekabrdagi')
>>> to_cyrillic("1991-yil 1-sentabr", dates=False)
'1991-йил 1-сентябрь'

```

Month names are written as the «Oʻzbek tilining katta imlo lugʻati» writes
them: `сентябр` and `октябр`, with any suffix, are `sentabr` and `oktabr`,
and from Latin a month name standing alone gets back the `ь` that Latin does
not write:

```python
>>> to_latin("Сентябрь, октябрнинг, ноябрь")
'Sentabr, oktabrning, noyabr'
>>> to_cyrillic("yanvar, iyun, SENTABR, sentabrda")
'январь, июнь, СЕНТЯБРЬ, сентябрда'

```

`yanvar`, `fevral`, `aprel`, `iyun`, `iyul`, `sentabr` (or `sentyabr`),
`oktabr` (or `oktyabr`), `noyabr` and `dekabr` alone give `январь`,
`февраль`, `апрель`, `июнь`, `июль`, `сентябрь`, `октябрь`, `ноябрь` and
`декабрь`; with a suffix there is no `ь` (`yanvarda` → `январда`), and
`mart`, `may` and `avgust` have none. `latin_1995` ↔ `latin_2026` keeps the
spelling: `sentyabr` stays `sentyabr`.

In JavaScript (`js/test/readme.test.js` runs these lines):

```js
import { toCyrillic, toLatin } from "./akademtranslit/js/src/index.js";

toCyrillic("1991-yilning 1-sentabri"); // "1991 йилнинг 1 сентябри"
toLatin("1956 йил 22 сентябрь"); // "1956-yil 22-sentabr"
toLatin("Сентябрь, октябрнинг, ноябрь"); // "Sentabr, oktabrning, noyabr"
toCyrillic("yanvar, iyun, SENTABR, sentabrda"); // "январь, июнь, СЕНТЯБРЬ, сентябрда"
toCyrillic("XIX asr, IV bob, Pyotr I"); // "XIX аср, IV боб, Пётр I"
toCyrillic("V asr, I jahon urushi, Nikolay I"); // "V аср, I жаҳон уруши, Николай I"
toCyrillic("V harfi"); // "В ҳарфи"
toLatin("марганец, ненецлар"); // "marganes, neneslar"
```

The known limits:

- A count of 1000 to 2099 years is read as a year: `2000 йил давомида` (for
  2000 years) gives `2000-yil davomida`, and `2000 йиллик тарих` gives
  `2000-yillik tarix`.
- `5 майда` is read as 5 May, `5-mayda`; `майда` also means "small".
- A word that only begins like a month name is not one: `3 марта` (three
  times), `5-мартаба`, `2-майдон` keep their separator.
- From Cyrillic to Latin a year below 1000 keeps its space (`476 йил` →
  `476 yil`), while to Cyrillic `476-yil` gives `476 йил`.

## Roman numerals

A Roman numeral stays Latin when Latin text is converted to Cyrillic (0.3.2):

```python
>>> to_cyrillic("XIX asr, IV bob, Pyotr I")
'XIX аср, IV боб, Пётр I'
>>> to_cyrillic("I. Boʻriyev va M. Asadullayev")
'И. Бўриев ва М. Асадуллаев'
>>> to_cyrillic("V asr, I jahon urushi, Nikolay I")
'V аср, I жаҳон уруши, Николай I'
>>> to_cyrillic("V harfi")
'В ҳарфи'
>>> to_cyrillic("D guruhida, M harfi, Lotin V harfi")
'Д гуруҳида, М ҳарфи, Лотин В ҳарфи'
>>> to_cyrillic("V–VI asrlar, I, II va III boblar, V-asr, V va X")
'V–VI асрлар, I, II ва III боблар, V-аср, В ва Х'
>>> to_cyrillic("V – VI asrlar, I VA II JAHON URUSHLARI")
'V – VI асрлар, I ВА II ЖАҲОН УРУШЛАРИ'
>>> to_cyrillic("I Xalqaro ilmiy-amaliy konferensiya")
'I Халқаро илмий-амалий конференция'

```

The word must be only the capitals `I V X L C D M` and a well-formed
numeral from 1 to 3999 (`XIX`, `MMXXVI`; not `IIII`, `Xix` or `XIXasr`).
Two letters or more are a numeral wherever they stand. Since 0.5.0 a
numeral of two letters or more of `I`, `V` and `X` only -- up to 39,
`XXXIX`: stages, centuries, chapters -- is one before a suffix in the same
word too: lowercase letters that make up the library's suffixes of a noun
(`rules.STEM_SUFFIXES`), which are converted:

```python
>>> to_cyrillic("IIIda, IVga, XXIdagi; XIXasrda, Ida, DXXga, MIXda")
'IIIда, IVга, XXIдаги; ХИХасрда, Ида, ДХХга, МИХда'

```

(`asrda` is no suffix, and one letter before a suffix, `Ida`, is a word:
a name. With `L`, `C`, `D` or `M` before a suffix the word is more often
an Uzbek abbreviation, `DXX` for Davlat xavfsizlik xizmati, and is
converted as before; with `c` it is left as it is, `CDda`.) `DXX` and `MXX`
alone are abbreviations too since 0.16.0, `ДХХ` and `МХХ`, and numerals only
before a word that begins with `yil`, `asr`, `bob`, `jild` or `tom` (`DXX yil`)
or in a series with another numeral (`DXIX–DXX`). One `L`, `C`, `D`
or `M` is always a letter, whatever stands beside it: such numerals are
rare, the letters are not (`D guruhida` → `Д гуруҳида`, `C toifa` →
`C тоифа`, `M harfi` → `М ҳарфи`; `C` is not in the alphabet and stays).
One `I`, `V` or `X` is most often the letter itself (`V` → `В`), so it is
a numeral only in context:

- before a word that begins, in any case, with `asr`, `ming`, `bob`,
  `qism`, `jild`, `tom`, `sinf`, `kurs`, `boʻlim`, `guruh`, `chorak`,
  `bosqich`, `daraja`, `toifa`, `qurultoy`, `syezd`, `sessiya`, `chaqiriq`,
  `jahon`, `kvartal`, `semestr`, `smena`, `kitob`, `kategoriya`, `oʻrin`,
  `yarim`, `yarmi`, `xalqaro`, `respublika`, `konferensiya`, `kongress`,
  `anjuman`, `simpozium`, `tip`, `trimestr`, `davr`, `faza` or `juft`
  (the last five since 0.4.1), or with the 2026 form of one (`bölim`,
  `çorak`, `bosqiç`, `çaqiriq`, `örin`), after one space, U+00A0
  NO-BREAK SPACE, `-` or U+2011 NON-BREAKING HYPHEN: `V asr` → `V аср`,
  `V-asr` → `V-аср`, `I kvartal` → `I квартал`;
- after a word of two letters or more that begins with a capital, with
  one space or U+00A0 between and no full stop after: `Pyotr I` →
  `Пётр I`;
- in a series with a numeral: `V–VI asrlar` → `V–VI асрлар`,
  `I va II jahon urushlari` → `I ва II жаҳон урушлари`.

A series is two numerals or more linked by a hyphen or dash (`-`, U+2010
to U+2014) with no space around it or with one space or U+00A0 on each
side (`V – VI asrlar` → `V – VI асрлар`), by a comma and one space or
U+00A0, or by `va` or `yoki`, in any case, with one space or U+00A0 on
each side (`I VA II JAHON URUSHLARI` → `I ВА II ЖАҲОН УРУШЛАРИ`). A member
is a numeral of two letters or more, or one `I`, `V` or `X` with no full
stop after it, so a dash before another word links nothing:
`X – nomaʼlum, V – tezlik` → `Х – номаълум, В – тезлик`. When one member
is a numeral on its own — two letters or more, or one letter by the two
rules above — every member is (`I, II va III boblar` →
`I, II ва III боблар`); otherwise they are letters (`V va X` → `В ва Х`).

Before a word that begins, in any case, with `harf` or `tovush` (2026:
`tovuş`) one letter is a letter whatever else stands beside it: `V harfi`
→ `В ҳарфи`, `Lotin V harfi` → `Лотин В ҳарфи`. After a series every
member of one letter is a letter, even one that is a numeral on its own,
and the members of two letters or more stay numerals:
`Ushbu V va X harflari` → `Ушбу В ва Х ҳарфлари`, `V, X va XV harflari`
→ `В, Х ва XV ҳарфлари`.

One letter followed by a full stop is an initial: `I. Boʻriyev` →
`И. Бўриев`. From Cyrillic to Latin a numeral is already Latin and stays.

The known limits:

- an Uzbek word in capitals that is also a
  numeral stays Latin (`MIX`, `DIV`);
- a numeral before a suffix is not a
  member of a series, so one letter before it is read on its own,
  `I–IIIda` → `И–IIIда` (`I–III boblarda` → `I–III бобларда` is right);
- `Pyotr I.` and `Karl V.` at the end of
  a sentence are read as initials, `Пётр И.`, `Карл В.`;
- any capitalised
  word before one letter makes it a numeral, the first word of a sentence
  too, `Variant V` → `Вариант V`;
- a ruler's numeral linked by a comma to a
  letter before `harf` is read as a letter, `Nikolay I, V harfi` →
  `Николай И, В ҳарфи`;
- in a list numbered with a spaced dash one
  letter is a letter, `I – kirish, II – asosiy qism` →
  `И – кириш, II – асосий қисм`: with no numeral after the dash, one letter
  cannot be told from a numeral, as in `X – nomaʼlum, V – tezlik` →
  `Х – номаълум, В – тезлик`.

## The two modifier marks

`ʻ` (U+02BB, turned comma) is part of the letters `oʻ` and `gʻ`. `ʼ` (U+02BC,
modifier apostrophe) is the tutuq belgisi. Most people type both as a plain
`'`, so the library recovers the distinction from context: after `o` or `g` the
mark is a turned comma, elsewhere it is the tutuq belgisi.

A mark before the first letter of a word is a quote, not part of the word,
and so is the same mark after its last letter when one opens it: `ʼЕрʼ`
gives `ʼYerʼ`, while `jamʼ` keeps its tutuq belgisi, and two marks after `o`
or `g` are `oʻ` and the tutuq belgisi in one word (`mo''jiza` → `moʻʼjiza`;
both since 0.6.1).

After `o` or `g` at the end of a word, one mark may close a quote, and then
it is not the turned comma of `oʻ` or `gʻ` (since 0.8.0). The mark is one of
six -- `'`, `‘`, `’`, `ʻ`, `ʼ` and `` ` `` -- and after it comes the end of
the line, a space, or punctuation other than a mark. It closes a quote when
it pairs with one that opens before it on the same line (since 0.9.0; 0.8.0
asked that the word itself begin with the quote). A quote opens at one of the
six before a letter, after the start of the line, a space, an opening
bracket or an opening quotation mark such as `«`; its closing mark is looked
for up to the next mark at the start of a word, or the end of the line:

- a mark after another letter closes it when it pairs with the opening mark:
  `'` with `'` or `’`, `‘` with `’` or `'`, `’` with `’`, `` ` `` with
  `` ` `` or `'`, `ʻ` with `ʻ` and `ʼ` with `ʼ`. The marks after `o` or `g`
  before it are letters';
- otherwise the last mark after `o` or `g` that pairs with the opening one
  closes it, and the ones before it are letters'; when none pairs, the mark
  at the end of the first word closes it.

So `'Sogʻ boʻl' dedi` gives `'Соғ бўл' деди` (0.8.0: `'Согʻ бўл' деди`), and
`'Yaxshi boʻling' dedi` gives `'Яхши бўлинг' деди` (0.8.0: `'Яхши бўлинғ
деди`). `'ma'no'` gives `'маъно'`, and the closing
mark comes out as it went in -- except in Cyrillic, which has no letter
that `ʻ` or `ʼ` marks: there a closing `ʻ` or `ʼ` is written by the mark
that opens the quote, `'` and `` ` `` as themselves, `‘` and `’` as `’`
(since 0.9.0: `'bogʻ dedi` gives `'бог' деди`); after `ʻ` or `ʼ` it stays
as it is. `convert` (from either Latin orthography),
`to_latin`, `to_cyrillic`, `normalize_apostrophes`, `validate`,
`migration_report` and the spelling suggestions read it; `sort_key`,
`script_spans`, the homoglyph functions and `normalize` read the word as
before. Two marks after the letter, or no quote that opens before it on
its line, leave `oʻ` and `gʻ` as they were:

```python
>>> from akademtranslit import convert, normalize_apostrophes
>>> convert("'ma'no'", "latin_1995", "cyrillic")
"'маъно'"
>>> convert("'bogʻ dedi, ‘maʼnoʻ", "latin_1995", "cyrillic"), convert("'bogʻ dedi", "latin_1995", "latin_2026")
("'бог' деди, ‘маъно’", "'bogʻ dedi")
>>> convert("'Sogʻ boʻl' dedi, 'yaxshi boʻling' dedi", "latin_1995", "cyrillic")
"'Соғ бўл' деди, 'яхши бўлинг' деди"
>>> normalize_apostrophes("‘ma’no’")
'‘maʼno’'
>>> convert("'bog'' va (to'g'ri') bog'. Bu 'yo'q' degani", "latin_1995", "cyrillic")
"'боғ' ва (тўғри') боғ. Бу 'йўқ' дегани"

```

Input accepts eight characters for either mark: `ʻ` U+02BB, `ʼ` U+02BC, `’`
U+2019, `‘` U+2018, `´` U+00B4, `ʹ` U+02B9, `'` U+0027 and `` ` `` U+0060.
Conversion always emits the canonical two, which makes it idempotent and its
output safe to store; `normalize_apostrophes` does the same without converting,
or writes `'` for both with `style="ascii"`. `normalize` drops all eight, so the
mark a word was typed with never changes its key (since 0.2.0 this includes
`´`, which Unicode normalization used to turn into a space).

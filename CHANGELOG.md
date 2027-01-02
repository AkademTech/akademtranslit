# Changelog

## 0.19.0 — 2027-01-02

`email`, `ID`, `QR` and `SEO` stay in Latin in Cyrillic text: `QR kod` → `QR код`. The suffix after
a name or an abbreviation that stays in Latin is converted: `iPhoneni` → `iPhoneни`, `CRMga` →
`CRMга`. Units of measurement are written by a table, in both directions: `50 Hz` ↔ `50 Гц`,
`Quvvati, kVt` ↔ `Қуввати, кВт`. `stems` finds `qoʻshni` for `qoʻshningiz`. Eight known limits are
lifted, and the others are in one table with an example each. The README is a short page now; the
rest of it is in `docs/`.

**The rules of `convert` change:** `RULES_VERSION` is `uz-2026-alphabet+project-2027.01`. By
default only this changes: from Latin to Cyrillic, the words, units and limits below; from
Cyrillic to Latin, the units and a number of years before `йиллик` or `йил аввал`; from Latin to
Latin, the mark between a name or an abbreviation that stays and its suffix, `iPhone'da` →
`iPhoneʼda`. The key of `normalize` does not change.

### Added

- **`email`, `e-mail`, `online`, `offline` and the abbreviations `ID IP QR HR AI EU USA GPT SEO LED`
  stay in Latin** in Cyrillic text. They came out as `эмаил`, `онлине`, `ИД`, `ҚР` and `СЕО`. The
  suffix and the word after a hyphen are converted: `IDsi` → `IDси`, `QR-kodni` → `QR-кодни`,
  `emailga` → `emailга`. The abbreviations are read in capitals only. `SMS`, `PIN`, `SIM`, `VIP`,
  `IT`, `PR` and `TV` are converted as before, and so are words that only begin so: `QRIM`, `AIDA`,
  `IPLAR`, `SEOUL`, and `AI-95`, the petrol. `onlayn` and `oflayn` are `онлайн` and `офлайн`, as before.
- **The suffix after an abbreviation with `c` or `w` is converted:** `CRMga` → `CRMга`, `CVsiz` →
  `CVсиз`, `WHOning` → `WHOнинг`. Such words of two capitals or more stayed whole. Letters that are no
  suffix of the library still leave the word whole: `CVss`, `CRMs`.
- **The suffix after 19 names is converted:** `iPhone iPad iOS MacBook YouTube WhatsApp TikTok
  LinkedIn ChatGPT GitHub PayPal PowerPoint JavaScript TypeScript WordPress OpenAI DeepSeek PhD
  Windows` (`MIXED_CASE_NAMES`), in this spelling: `iPhoneni` → `iPhoneни`, `YouTubedagi` →
  `YouTubeдаги`. A mark before the suffix is dropped, `iPhoneʼga` → `iPhoneга`, and so it is after
  `CRM`. `OpenAI` stays in Latin too; it was `ОпенАИ`.
- **23 units of measurement,** in both directions, with a suffix too: `Hz kHz MHz GHz`, `Vt kVt MVt
  GVt`, `kV kVA MVA kVAr`, `Om kOm MOm`, `Pa kPa MPa GPa`, `dB dBA`, `kJ`, `kN`. `50 Hz` was `50 Ҳз`,
  `50 Гц` was `50 Gs`, and `5 kVt` stayed in Latin. They need no number, as in the heading of a table:
  `Bosim, MPa` → `Босим, МПа`, `Частота (МГц)` → `Chastota (MHz)`. Only `Hz`, `Vt`, `Om` and `Pa` are units
  in two places alone: after a number, also with `ming` or `mlrd` (`2,5 mlrd kVt`) or another unit
  and `/` or `·` between them (`200 g/kVt·soat`); and by themselves after a comma or a bracket
  (`Chastota, Hz`).
- `altmetrika` and its family are written with `ь`: `альтметрика`.
- **`stems` and `is_form` read `-ng` and `-ngiz` after a word in `-ni`:** `qoʻshningiz` and
  `qoʻshningga` are forms of `qoʻshni`. The letters `ning` were always read as the genitive. Of
  14,688 forms of 204 words all give their word back, 99.59 % in 0.18.0. Where the letters may be
  the genitive of another word of your list, that word is given, as before.
- **`docs/api.md`:** every public name in one place, with its signature, what it gives, the release
  that brought it and its name in JavaScript. The tests compare the page with the library.

### Changed

- **Eight known limits are no more:** the suffix of `iPhoneni` and the unit of `Quvvati, kVt`, as
  above, and
  - the last numeral of a series may have a suffix: `I–IIIda` → `I–IIIда` (was `И–IIIда`);
  - `MIX` (a nail) and `DIV` (a giant) in capitals are words, `МИХ` and `ДИВ`, and numerals only
    where `DXX` is one: before `yil` and its like, or in a series with another numeral;
  - an Uzbek abbreviation may have any number of small letters before `DU`: `TermizDU` →
    `ТермизДУ` (it stayed);
  - the names that stay in Latin do so in capitals too: `GOOGLE` (was `ГООГЛЕ`), `WI-FI`;
  - a mark between a name of the table and its suffix is dropped: `Botsvanaʼga` → `Ботсванага`
    (was `Боцванаъга`);
  - a number of 1000 to 2099 is a count before `йиллик`, `йиллиги` and `йил аввал`, `олдин`,
    `илгари`, `муқаддам` or `бурун`, and keeps its space: `1000 йиллик` → `1000 yillik` (was
    `1000-yillik`).
- `DXX` and `MXX` are numerals before `йил`, `аср`, `боб`, `жилд` and `том` in Cyrillic letters too,
  in a text of both scripts: `DXX йил, DXX` → `DXX йил, ДХХ` (was `ДХХ йил, ДХХ`).
- Letters after a technical abbreviation that are no suffix of the library are not converted:
  `HTTPd` stays (was `HTTPд`). Any lowercase letters were, since 0.12.0.
- **In Latin the mark after these names is written as after any word:** `iPhone'da`, `CRM’da` and
  `WhatsAppʻda` have `ʼ` in either alphabet, as `PDF'da` had. They stayed as they were typed.
- **What the other functions say of these words:**
  - `segments` has no `token` for a unit (`kVt`, `dB`), and a name of the list and its suffix are two
    pieces, `iPhone` and `ni`. So `migration_report` counts such words in `words`, and a unit no more
    in `protected`; `convert_detailed` has the reason `protected` for the name alone.
  - `validate` takes `CRMга` and `iPhoneга` for Cyrillic words: they were `mixed-script`.
  - `fold_homoglyphs`, `homoglyph_spans` and `fold=True` leave `CEOнинг` and `SEOнинг` as they are.
    The Latin letters became Cyrillic ones, and `to_latin` with `fold=True` gave `SEOning` for `CEOнинг`.
  - With `protect=False` the names stay too: `iPhone` was `иПҳоне`.
- **The README is a page of under 400 lines,** and its sections are in `docs/` by topic. A table at
  its end says where each one went. `docs/limits.md` has every known limit with an example, and the
  tests convert each. The wheel is as before, without `docs/`; the sdist has them.

### Golden

- **Golden diff 0.18.0 → 0.19.0, of 1441 inputs: 3, in Cyrillic only.** `c1193` is `MIX`; `c1381` has
  `LED`, `QR`, `IP` and `ID`; `c1405` has `WI-FI`. `tags` 0 / 57, `scripts` 0 / 6. No inputs are added.

## 0.18.0 — 2026-12-31

`mend` puts a text copied from a PDF together again, before it is converted: `bo ‘yicha` →
`boʻyicha`, and a word cut at the end of a line. `convert_document(..., mend=True)` does so in
a document. `skip_english=True` keeps single English words too, `search` and `Chrome`. The words
in the formulas of Word and PowerPoint are converted, and so are the texts that the formulas of a
workbook give and those in its formats. Codes such as `ID-CH-0045` stay. Terms typed with `s` for
the `z` of `-oz` and `-oza` are written right in Cyrillic: `glukosa` → `глюкоза`.

**The rules of `convert` change:** `RULES_VERSION` is
`uz-2026-alphabet+project-2026.12.13`. By default only this changes: the terms below, from
Latin to Cyrillic; the codes with `SH` or `CH`, from Latin; and the unit `°F`, which was `°Ф`
in Cyrillic. Cyrillic to Latin and the key of `normalize` do not change.

### Added

- **`mend(text, *, lines=False, words=None)` and `mend_detailed`**, which gives a `Mended` record
  (`start`, `end`, `old`, `new`, `kind`) for each change. They mend a mark apart from its letter
  (`O ‘zbekiston`, `o‘ rganish`, `ma ’lumot`, `ма ълумот`), a word divided at the end of a line
  (`masa-` / `lani`; the hyphen of `kecha-kunduz`, `2020-yil` and `keldi-ku` stays), the glyphs
  for two letters (`ﬁ`) and characters that do not show. Pairs of words are told by their form
  (`moddiy-texnika`, `yanvar-fevral`, `olish-sotish`) or by a list of 406. `lines=True` joins the
  lines of a paragraph; with `words`, your list of words, a word divided within a line is joined
  too, and more pairs are found.
  When in doubt the text stays, a whole text comes back byte for byte, and no letter is lost.
  See [docs/mend.md](docs/mend.md), also for what is left as it is.
- **`convert_document(..., mend=True)`** mends each paragraph and then converts it, over runs of
  any format and over the line breaks inside a paragraph. The report has `mended`, the number of
  places. It is off unless you ask for it.
- On the command line, `akademtranslit mend [--lines] [--words LIST]` and `document --mend`.
- In JavaScript, `mend` and `mendDetailed` in a module of their own, `akademtranslit/mend`
  (50 KB, 17 KB compressed), and `options.mend` of `convertDocument`, which loads that module
  with `import()`. The main module does not load it.
- **`skip_english=True` keeps single English words,** not passages only: 581 words with `sh` or
  `ch` with their regular endings (`search`, `searching`), 104 names (`Chrome`) and 6
  abbreviations (`english_words.py`). An Uzbek suffix is converted: `Chromega` → `Chromeга`.
  `english_spans` finds them too, and with them more passages: `The guide speaks English`,
  `«Teaching English to children»`. **It is off by default, as before, but in documents.**
- `migration_report(text, skip_english=True)` and `akademtranslit report --skip-english`: what is
  kept is listed with the code `english-skipped`. In JavaScript `skipEnglish`.
- **Two reasons of `convert_detailed`,** both ambiguous: `code-or-abbreviation` for `SH-200`, which
  is converted (`Ş-200`) and may be the code of a model; `name-with-ts` for a name or an initial
  with `Ц` first, `Цой` → `Soy`, which a passport may have as `Tsoy`.
- **51 stems of terms with `s` for `z`** (`evaluation/misspellings-2026-12/`): `stenos` →
  `стеноз` (was `стенос`), `trombos` → `тромбоз`, `laktosa` → `лактоза`, `basa` → `база`.
  There is no rule: `asos`, `ixlos`, `kosmos` and `trombosit` have an `s` of their own and stay.
  `oz.tsv` there has 97 words to check it with. The table has 2,011 stems (1,960 before).
- `stems` and `is_form` read `-ki` after an imperative: `aytingki`, `bilingizki`.
- `evaluation/mend-2026-12/`: 66 damaged sentences, 37 that only look damaged, 348 words at the
  end of a line and 17 with a list of words. `evaluation/english-2026-12/` has 48 sentences with
  an English word (`words.tsv`) and 52 with none (`words-uzbek.txt`).

### Changed

- **Codes with `SH` or `CH` stay:** three parts or more, of Latin capitals or a number, joined by
  hyphens. `ID-CH-0045` was `ID-Ç-0045` in the 2026 alphabet and `ИД-Ч-0045` in Cyrillic. Other
  codes (`ID-AB-0045`, `PF-60`) are converted as before.
- `°F` stays in Cyrillic; it was `°Ф`. The `C` of `°C`, `CO`, `Wh`, `kW` and `Wi-Fi` are no longer
  ambiguous in `convert_detailed`; their text is as before.
- **The words in the formulas of a DOCX and a PPTX are converted,** and those in the shapes of
  an XLSX: `масса`, `агар x>0 ва y<0 бўлса`, the index `ўрт`. A formula stayed whole before. A
  variable, a function, a product (`mgh`) and points (`АВС`) stay. To Cyrillic, `va` is a word
  only between spaces: `F=va` stays. The words count in `words` and `changed` of the report. The
  formulas of ODF and of HTML (MathML) are as before.
- **In a workbook, what a formula gives is converted,** also when no cell has it:
  `IF(A1>5;"Кўп";"Кам")`, `"Жами: "&A1&" сўм"`, `IFS`, `SWITCH`, `CHOOSE`, `IFERROR`, `HYPERLINK`,
  `TEXTJOIN` and others. A formula or a filter that looks for such a text whole changes with it.
  What is compared, looked for in part or in `TEXT` stays, and `formula-text` names it.
- **The text in quotes in the format of a number is converted,** `#,##0" сўм"`, in a workbook and
  in a chart. So `xl/styles.xml` is read now: when it is not well-formed, `DocumentError` says
  `damaged`, as for any other part; before, such a workbook was converted.
- **In a page, a `<` of the text no longer becomes a tag:** `а<б` was `a<b`, and is `a&lt;b`. Every
  other `<` stays. In an EPUB too, and in `replace_in_document`.

### Golden

- **Golden diff 0.17.1 → 0.18.0, of 1441 inputs: 0 in the text of any result.** In
  `convert_detailed` two inputs have `Wi-Fi` certain now (`c1405`, `c1408`). `tags` 0 / 57,
  `scripts` 0 / 6. No inputs are added. The file has one field more, `mend`: it changes 2 of the
  inputs, which have a character that does not show.

## 0.17.1 — 2026-12-27

Loanwords typed with `s` for `z` are written right in Cyrillic: `deposit` → `депозит`,
`president` → `президент`. Only the name of a cell has `-цит`: `leykosit` → `лейкоцит`,
but `opposit` → `оппосит`. A root is found before a particle and before a verb in `-la-`
too.

**The rules of `convert` change:** `RULES_VERSION` is
`uz-2026-alphabet+project-2026.12.12`. Only the conversion from Latin to Cyrillic
changes, in the words below. Cyrillic to Latin and the key of `normalize` do not change.

### Added

- **75 stems of loanwords with `s` for `z`** (`evaluation/misspellings-2026-12/`):
  `deposit` → `депозит` (was `депоцит`), `positsiya` → `позиция`, `magasin` → `магазин`,
  `visa` → `виза`, `reseksiya` → `резекция`. There is no rule: `resurs`, `visol`, `tasir`,
  `hosil`, `vosita` and `musika` have an `s` of their own and stay. `sz.tsv` there has 155
  words to check it with; 155 are right, and 46 were in 0.17.0.
- `motosikl` → `мотоцикл` with every suffix (`motosikllar` was `мотосикллар`), `meyoz` →
  `мейоз`, `stupitsa` → `ступица`, `sokol` → `цоколь` (the ground floor).
- **`cyrillic_spelling`** gives `депозит` for `депосит`. It says nothing of `висит` and
  `сокол`, which are words too. Python only.

### Changed

- **`-sit` is `-цит` in the names of cells only,** and in all of them: `leykosit`, `monosit`,
  `oosit`, `podosit`. What tells them is the front of the word. `opposit`, `kosit`,
  `rosit` and `tosit` have `с` again, as before 0.17.0.
- **A root, a stem that takes suffixes only, and a name are found before a particle,
  before a verb made with `-la-`, and before `-m` and `-ng` after a vowel:** `leykositku` →
  `лейкоцитку` (was `лейкоситку`), `dietalab` → `диеталаб`, `sexmikan` → `цехмикан`,
  `Irkutskku` → `Иркутскку`, `dietam` → `диетам` (was `диэтам`).
- Of the places where a word and its suffix look like a root, five pairs are left of
  12: `laplasianidor`, `ortoftalmi` and `tirkalsinidir` have `с` and no `ь` now.
- **`sokol` in lowercase is `цоколь`,** and `Sokol` and `SOKOL` are the name, `Сокол`. In
  lex.uz that makes five forms right (82 times) and one wrong, the abbreviation `СОКОЛ`
  typed in lowercase (9 times). 104,696 of its 105,832 forms are written as they are
  there (104,692 before), and 12,580 of 31.4 million words differ (12,662 before).
- The table has 1,960 stems (1,883 before) and 101 names. `lexicon.js` is 78 KB, 25 KB
  compressed.

### Fixed

- **`cyrillic_spelling` took quadratic time on a long word of `ц`:** 40,000 letters took 17
  times as long as 5,000, and take 8 times as long now. Python only; the JavaScript
  library had linear time. Latin to Cyrillic takes as long as in 0.17.0.
- The tests of time no longer fail on a machine that is slow for some seconds: a ratio
  that is too large is measured again after a wait.

### Golden

- **Golden diff 0.17.0 → 0.17.1, of 1441 inputs: 0.** None of the inputs has one of the
  changed words. `tags` 0 / 57, `scripts` 0 / 6. No inputs are added.

## 0.17.0 — 2026-12-27

Scientific and medical terms are written right in Cyrillic, also those that are in no
list: `intraserebral` → `интрацеребрал`, `reinfeksiya` → `реинфекция`, `mielit` →
`миелит`. `stems` and `is_form` read `borgim` (*my wish to go*) and more particles.
`suggest_marks(..., u=True)` finds `toʻlov` for `tulov`.

**The rules of `convert` change:** `RULES_VERSION` is
`uz-2026-alphabet+project-2026.12.11`. Only the conversion from Latin to Cyrillic
changes: in scientific terms, in some words in which a `t` and an `s` meet, and in five
abbreviations in capitals. Cyrillic to Latin and the key of `normalize` do not change.

### Added

- **200 roots of scientific terms** (`evaluation/terms-2026-12/families.tsv`), which the
  library finds inside a word too. The Latin alphabet of 1995 does not show the `ц`, the
  `ь` or the `э` of such a word, and until now the table had to have its stem. Now
  `intraserebral` → `интрацеребрал` (was `интрасеребрал`), `kontrasepsiya` →
  `контрацепция` (was `контрасепсия`), `tonzillektomiya` → `тонзиллэктомия` (was
  `тонзиллектомия`), `multivitamin` → `мультивитамин` (was `мултивитамин`). Both spellings
  of a term give the same: `pielonefrit` and `piyelonefrit` → `пиелонефрит`. Words that
  only look like a term stay as they were: `sitora` → `ситора`, `sirka` → `сирка`,
  `refleksiya` → `рефлексия`. So do words that look like one with their suffix:
  `sirkadan` → `сиркадан`, `jamisini` → `жамисини`, `tirkalsinmi` → `тиркалсинми`.
  14 terms that no root writes are stems of the table (`niatsin` → `ниацин`).
- **`stems` and `is_form` read the wish of a verb:** `borgim`, `koʻrgingiz`, `uxlagisi`
  (as in `uxlagisi keldi`), with the consonant that the rules of 1995 ask for: `ekkim` of
  `ekmoq`, `chiqqim` of `chiqmoq`, `teggim` of `tegmoq`. Only a verb has it: `borgim` is a
  form of `bormoq` and not of `bor`, and `kitobgim` is a form of nothing.
- **More of what closes a form:** `borsamikan`, `borganmikin`, `borgandirsan`,
  `yozganmishsan`, `borarmish`, `borgachgina`, `ketsaydikan`, `ertagayoq` (of `ertaga`;
  before only of `erta`), and after a few pronouns `kimdirga`, `nimadirni`,
  `bizningcha`, `menikidan`.
- **`suggest_marks(word, words, u=True)`** also looks for a word whose `oʻ` was typed as
  `u`: `tulov` → `toʻlov`, `uqituvchi` → `oʻqituvchi`, `tugri` → `toʻgʻri`. It does so
  in a word of at least four letters, and only if it finds nothing with `o`. A word that
  your list knows, such as `sutka`, has no suggestion. It is off by default, and without
  it nothing changes. The longest words take 1.3 times as long with it. Python only.
- **Five more abbreviations,** in capitals only: `REV` → `РЭВ`, `TAXE` → `ТАХЭ`, `VEJX` →
  `ВЭЖХ`, `MGES` → `МГЭС`, `MET` → `МЭТ`. The list has 46 now.
- `Lexicon` takes the roots as a fifth argument, `families`. A `Lexicon` made without it
  works as before.

### Changed

- **`ts` is `тс` in more words:** `ketsaydinglar` → `кетсайдинглар` (was `кецайдинглар`),
  `ketsaydikan` → `кетсайдикан`, `ketsanglarki` → `кетсангларки`, and in compounds with
  `saroy` and `sanoat`: `tijoratsaroy` → `тижоратсарой` (was `тижорацарой`). It is `ц`
  in `kunitsa` → `куница` (was `кунитса`), `ostritsa` → `острица`, `indometatsin` →
  `индометацин`, `karbetotsin` → `карбетоцин` and a few more.
- **`cyrillic_spelling`** gives `айтсайдим` for `айцайдим`, `ҳаётсиз` for `ҳаёциз` and
  `кетса` for `кеца`, as versions before 0.16.0 wrote them. It also knows the roots of terms:
  `сервикал` → `цервикал`. Words that are right with a `ц` have no suggestion: `лицей`,
  `концерт`, `меценат`. Python only.
- **55 words of lex.uz that were written as lex.uz writes them are not now,** 285 times
  in 31.4 million words. lex.uz has these terms without the `ц`, the `ь` or the `э` of
  the root: `valgus` → `вальгус` (lex.uz: `валгус`), `servikal` → `цервикал`
  (`сервикал`), `laringektomiya` → `ларингэктомия` (`ларингектомия`), or without another
  letter: `absess` → `абсцесс` (`абцесс`). 124 others (447 times) are right now, so 12,662
  of the 31.4 million differ in all; with 0.16.0 it was 12,824.
- Abbreviations in capitals, 349,909 of them in lex.uz: from Latin to Cyrillic 2,347
  differ (2,980 before). From Cyrillic to Latin it is 324, as before.
- A few nouns in `-gi` with a possessive are now forms of a verb too, if your list has
  it: `bildirgisi` of `bildirgi`, as before, and of `bildirmoq`; `yangisi` of `yangi` and
  of `yanmoq`.
- The table has 1,883 stems (1,874 before). `lexicon.js` is 76 KB, 24 KB compressed (64
  and 20 before). Latin to Cyrillic takes some 15 % longer with the roots.
- The README said that 0.16.0 writes 104,620 of the 105,832 forms of lex.uz as they are
  there. It is 104,622 (98.86 %). 0.17.0 writes 104,692 (98.92 %).

### Golden

- **Golden diff 0.16.0 → 0.17.0, of 1441 inputs: 0.** None of the inputs has one of the
  new words. `tags` 0 / 57, `scripts` 0 / 6. No inputs are added.

## 0.16.0 — 2026-12-26

Abbreviations of Uzbek are written right in every direction: `YTT` → `ЯТТ`, `GES` →
`ГЭС`, `МЧЖ` → `MChJ`. More words with `t` + `s` are right in Cyrillic: `sportsmen` →
`спортсмен`, `avtomatsoz` → `автоматсоз`. So are more misspelt ones: `reestr` →
`реестр`. With `skip_russian=True` one Russian word no longer keeps a whole Uzbek
sentence in Cyrillic: `Дадам борщ пиширди.` is converted.

**The rules of `convert` change:** `RULES_VERSION` is
`uz-2026-alphabet+project-2026.12.10`. The changes are in words in capitals
(abbreviations), in words with `-soz`, `-sifat`, `-sira-`, `-san` or more forms of
`-sa` and `-sin` after a `t`, and in 29 stems and 10 names. The key of `normalize`
does not change.

### Added

- **41 abbreviations of Uzbek** (`evaluation/abbreviations-2026-12/`) whose letters do
  not show the other alphabet: `YTT` → `ЯТТ`, `DTS` → `ДТС`, `MAGATE` → `МАГАТЭ`,
  `ТДЮУ` → `TDYU`. A suffix may follow: `МЧЖнинг` → `MChJning`. They are read in
  capitals only: `ytt` and `Ges` are words like any other.
- **`BYD` stays as it is, as `PDF` does:** `BYDga` → `BYDга` (was `БЙДга`). It is mostly
  the make of cars. `БЮД`, *bojxona yuk deklaratsiyasi*, is `BYUD` in Latin, as before.
- **10 more loanwords as they are often misspelt in Latin**
  (`evaluation/misspellings-2026-12/`): `reestr` → `реестр`, `proeksiya` → `проекция`,
  `kariera` → `карьера`. Only the Cyrillic is put right. From one Latin alphabet to the
  other such a word stays as you typed it.
- **`-soz`, `-sifat` and `-sira-` after a `t`:** the `ts` is `тс` and not `ц`, with any
  suffix after them: `avtomatsozlik` → `автоматсозлик` (was `автомацозлик`), `itsifat` →
  `итсифат`, `yotsiradi` → `ётсиради`. So it is in more forms of a verb, and before
  `-san`: `ketsaydi` → `кетсайди` (was `кецайди`), `aytsaydim` → `айтсайдим`,
  `ketsinki` → `кетсинки`, `yigitsan` → `йигитсан` (was `йигицан`). `patsan` and
  `meditsinam` (*my medicine*) keep their `ц`.
- **19 stems and 10 names in which a `t` and an `s` meet:** `sportsmen` → `спортсмен`
  (was `спорцмен`), `detsad` → `детсад`, `sovetskiy` → `советский`, `otsoqol` →
  `отсоқол`, `Vatson` → `Ватсон`, `Bratsk` → `Братск`. The names are found only with a
  capital. There is no rule for `-tsk-`: `Donetsk` is `Донецк`, as before.
- **`stems` and `is_form` read abbreviations of two letters:** `PQda`, `PQga` and
  `XKning`. Both letters have to be capitals and the suffix small: `pqda` is not read.
  `emasmisan` and `emasmisiz` are forms of `emoq` now.

### Changed

- **`DXX` and `MXX` are abbreviations, `ДХХ` and `МХХ`.** They are Roman numerals only
  before `yil`, `asr`, `bob`, `jild` and `tom`, or beside another numeral: `DXX yil` →
  `DXX йил`.
- **`TS` is `ТС` in a short word in capitals:** `RTSga` → `РТСга` (was `РЦга`). It is so
  in words of at most five letters that the library does not know. `LITSEY` and `TSEX`
  are `ЛИЦЕЙ` and `ЦЕХ`, as before.
- **The apostrophe between an abbreviation and its suffix is left out in Cyrillic:**
  `AQSh'ga` → `АҚШга` (was `АҚШЪга`). In Latin it stays.
- **`russian_spans` and `skip_russian`:** a sentence with `щ` or `ы` is Uzbek if it has
  more Uzbek words than Russian function words. `Сырдарё вилояти маркази.` is Uzbek
  now, and `Он купил новый плащ` is Russian, as before. In 200 Uzbek sentences with one
  such word (`evaluation/russian-2026-12/one-word.tsv`), 3 of the 549 other words are
  still taken for Russian; before it was all of them. In 35 sentences that were not
  used to make the rule it is 14 of 93 words.
- **`stems` and `is_form` with `derived=True`** do not read three misspellings:
  `boshlik` if your list has `boshliq` (`stems` only, since `is_form` does not see your
  list), `metallli`, and `yozmoqli`. `metallilar`, which is right, is read now. Without
  `derived=True` nothing changes here.
- **`WordList.known`** knows `DNKka` and `OAQqa`, as it knows `DNKga`. An abbreviation
  of two letters that is in your list is known before a suffix too: `PQda` and `ПҚда`,
  but not `pqda` or `PQDA`. Python only.
- **`cyrillic_spelling`** gives `спортсмен` for `спорцмен` and `Ватсон` for `Вацон`, and
  no longer suggests a `ц` for `спортсмен`, `автоматсоз` or `айтсайдим`, which are
  right. Python only.
- The table of stems has 1,874 stems (1,846 before). In the texts of lex.uz, 31.4
  million words, 12,824 differ from what is written there, abbreviations not counted;
  with 0.15.0 it was 12,848. Abbreviations in capitals, 349,909 of them: from Cyrillic
  to Latin 324 differ (9,362 before), from Latin to Cyrillic 2,980 (14,402 before).
  262 of each are `БЮД`, which lex.uz mostly writes `BYD`.
- Two words that were as in lex.uz are not now, `реэстридан` and `реэстрдан`, 4 times
  in all. It misspells them, and they are written right now (`реестридан`).

### Golden

- **Golden diff 0.15.0 → 0.16.0, of 1441 inputs: 2:** c1173 (`MÇJ va AQŞ`) and c1177
  (`АҚШда ва МЧЖнинг`), where `MCHJ` is now `MChJ` in the 1995 alphabet. `tags` 0 / 57,
  `scripts` 0 / 6. No inputs are added.

## 0.15.0 — 2026-12-25

Names of places and people are written right in Cyrillic: `Irkutsk` → `Иркутск`,
`Nyu-York` → `Нью-Йорк`. So are loanwords that are often misspelt: `klient` →
`клиент`. Words are divided before `-lar`, `-lik` and `-roq`: `kitob-lar`. Two new
functions help to check spelling: `togri` → `toʻgʻri`, `raxmat` → `rahmat`.

**The rules of `convert` change:** `RULES_VERSION` is
`uz-2026-alphabet+project-2026.12.9`. From Cyrillic to Latin only words with `цц`
change. With `lexicon=False`, that is the only change in both directions.

### Added

- **90 names of places and people in Cyrillic** (`evaluation/names-2026-12/`), in
  `convert` and in `convert_name`: `Irkutsk` → `Иркутск`, `Marsel` → `Марсель`,
  `Albert` → `Альберт`. Suffixes may follow: `Marselga` → `Марселга`. Places are
  found in lowercase too (`irkutsk`), first names only with a capital. Words that
  only begin like a name stay as they were: `Mendeleyev`, `permanganat`.
- **31 loanwords as they are often misspelt in Latin**
  (`evaluation/misspellings-2026-12/`): `klient` → `клиент`, `obekt` → `объект`,
  `resept` → `рецепт`. Only the Cyrillic is put right. From one Latin alphabet to the
  other such a word stays as you typed it.
- **`suggest_marks(word, words, *, most=3, budget=None)`** finds a word whose marks
  were left out, any number of them: `togri` → `toʻgʻri`, `укувчи` → `ўқувчи`. Python
  only.
- **`suggest_x_h(word, words, *, most=3, budget=None)`** finds a word with `x` and `h`
  in each other's place: `raxmat` → `rahmat`, `hursand` → `xursand`. Python only.
- **`Mistakes(table)`** is your table of mistakes for `suggest_spelling` and
  `apply_spelling`, read once. With 1,000 mistakes, a call for one word is some 45
  times as fast as with a dict; a dict still works. Python only.
- **`stems` and `is_form` read the verb `emoq`:** `edi`, `ekan`, `emish`, `emas`,
  `esa`, with their persons and what is made of them (`ekanligi`, `emasmidi`). An
  abbreviation in `K` or `Q` may take `-ga` as well: `DNKga` beside `DNKka`, and
  `MJtKga`.
- **The release on GitHub has the JavaScript port as a package,**
  `akademtranslit-0.15.0.tgz`. Its hash is in `SHA256SUMS-dist`.

### Changed

- **`syllables` and `hyphenate` divide before a suffix that begins with `l` or
  `r`,** from any consonant: `kitob-lar`, `doʻst-lik`, `sing-lim`, `sovuq-roq`. In
  0.14.0 `syllables("kitoblar")` was `None`, and `hyphenate` left the place out. Of the
  103,449 words of `evaluation/lexuz-2026-12/`, `syllables` now divides 78.6 %
  (63.1 % before). No place of 0.14.0 is lost. The patterns for TeX and LibreOffice
  have the new places too.
- **`цц` is one `ts` in Latin:** `пицца` → `pitsa` (was `pitssa`), `Ницца` → `Nitsa`.
  `normalize` reads it as before, so search keys do not change.
- **`replace_in_document` finds a word in any spelling of its letters.** The key
  `oʻquvchi` also replaces `o‘quvchi` and `o'quvchi`, and a word in which `й` is two
  characters. In 0.14.0 only exactly the same characters were found. The report
  counts each spelling as the document has it. To change one spelling and keep
  another, give both: `{"o'quvchi": "oʻquvchi", "o‘quvchi": "o‘quvchi"}`. If two keys
  are one word but ask for different words, a third spelling of it stays as it is.
- **`suggest_near`** tries a left out `ʼ` at every place: `meyor` → `meʼyor`,
  `hayat` → `hayʼat`.
- **`suggest_spelling` with your table** also finds a form in which the end of the
  stem changes: with `{"shaxar": "shahar"}`, `shaxri` → `shahri`.
- **`cyrillic_spelling`** leaves `тс` inside a word of less than five letters
  (`атс`), and knows the 90 names: `Ню-Йорк` → `Нью-Йорк`.
- The table of stems has 1,846 stems (1,812 before). In the texts of lex.uz, 31.4
  million words, 12,848 differ from what is written there, abbreviations not
  counted; with 0.14.0 it was 13,214.
- A few words that were as in lex.uz are not now. To Cyrillic they are 36 of the
  31.4 million, all misspellings of its own that are now written right (`обект` 20
  times, `ню-ёрк` 3). From Cyrillic they are 32, with `цц` (`кортина-дʼампеццо` 20).

### Golden

- **Golden diff 0.14.0 → 0.15.0, of 1441 inputs: 6** in the fields of conversion:
  c1224 (`пицца` → `pitsa`), c1285 and c1286 (`Sent-Kits` in a name → `Сент-Китс`),
  c1288 (`Kits` → `Китс`), c1302 (`Syerra-Leone` in a name → `Сьерра-Леоне`) and c1433
  (`GOGOL` → `ГОГОЛЬ`). In 36 inputs `hyphenate` has new places. `tags` 0 / 57,
  `scripts` 0 / 6. No inputs are added.

### Data

- `evaluation/names-2026-12/names.tsv` and `evaluation/misspellings-2026-12/stems.tsv`:
  the names and the misspelt loanwords, each with its Cyrillic, and a README each.

## 0.14.0 — 2026-12-25

737 loanwords are written right in Cyrillic: `budjet` → `бюджет`, `neft` →
`нефть`. The texts of a document can be read, and words in them replaced. To check
spelling, the library finds the known words near an unknown one, takes your own
table of mistakes, and gives the `ь`, `ъ`, `ц` or `э` that a word in Cyrillic lacks.

**The rules of `convert` change, from Latin to Cyrillic only:** `RULES_VERSION` is
`uz-2026-alphabet+project-2026.12.8`. From Cyrillic to Latin, and with
`lexicon=False`, the output is that of 0.13.0.

### Added

- **`document_texts(data, *, format=None)`** in `akademtranslit.documents` gives the
  paragraphs of a document, each whole, however many pieces the file cuts it into:
  all formats that `convert_document` reads. Text marked as deleted, and the
  instructions of fields and formulas, are not in it.
- **`replace_in_document(data, words, *, format=None)`** writes one word for
  another in a document: `{"xafta": "hafta"}`. A whole word in exactly that spelling is
  replaced, not in links and other protected spans, and the rest of the file stays
  byte for byte. In a workbook the formulas that look for the text of a cell change
  with it. The report says how often each word was replaced. README, "The texts of a
  document, and words in them".
- **`suggest_near(word, words, *, most=3, budget=None)`** gives the words of your
  list near one that it does not know, the likeliest first: `xafta` → `hafta`,
  `mutaxasis` → `mutaxassis`, `universtet` → `universitet`, `kelyabdi` →
  `kelyapti`. **`Budget(n)`** limits the work for a whole text. Python only.
- **`cyrillic_spelling(word)`** gives a loanword in Cyrillic with the `ь`, `ъ`, `ц`
  or `э` that it lacks: `албом` → `альбом`, `аксия` → `акция`, `патсиент` →
  `пациент`; `None` for a word that is right, or that it does not know. Python only.
- **`suggest_spelling(..., mistakes=...)`**, and `apply_spelling` too: a table of your
  own, `{"kitop": "kitob"}`. The forms of a word are found by it as well
  (`kitoplar` → `kitoblar`), and the rule of the suggestion is `mistake`. The
  library has no such table.
- The command `akademtranslit texts IN [--json]`: the paragraphs of a document, one
  in a line.
- The JavaScript port has `documentTexts` and `replaceInDocument`.

### Changed

- **The table of stems is made with a list of 737 loanwords too,** and has 1,812
  stems (1,082 before). The letters of such a word in Latin do not show its `ь`,
  `ъ`, `ц`, `э`, `ю` or `ё`:
  `model` → `модель` (was `модел`), `abzas` → `абзац` (`абзас`), `duel` → `дуэль`
  (`дуэл`), `rejissor` → `режиссёр` (`режиссор`). A `ь` at the end is written in
  the word alone and not before a suffix: `neft` → `нефть`, `neftning` →
  `нефтнинг`. In the texts of lex.uz, 31.4 million words, 13,214 now differ from
  what is written there, abbreviations not counted; with 0.13.0 it was 89,878.
- 143 forms that 0.13.0 wrote as they are in lex.uz are written otherwise now
  (2,583 of those 31.4 million words): lex.uz has some words in two spellings
  (`нефт` and `нефть`), and a few only in the old one (`лобектомиялар`, now
  `лобэктомиялар`).
- **`MAZ`** alone, the lorry, becomes `МАЗЬ`: `maz` is the ointment, which is more
  frequent. Give `Protect(terms=["MAZ"])` to keep it.
- **`Sent-Kits`** on its own is `Сент-Китс` (was `Сент-Киц`), as with `va Nevis`.
- **`stems` and `is_form`** read the plural of address, `-sizlar` and `-ngizlar`:
  `yozasizlar` and `yozdingizlar` are forms of `yozmoq`. Every other answer for the
  103,449 words of `evaluation/lexuz-2026-12/` is as before.
- `lexicon.js`, the table for the JavaScript port, is 20 KB compressed (was 13 KB);
  the module for documents 50 KB (was 47 KB).

### Golden

- **Golden diff 0.13.0 → 0.14.0, of 1441 inputs: 6**, all in fields to Cyrillic:
  c0510 (`siprofloksatsin` → `ципрофлоксацин`), c1014 (`syomka` → `съёмка`), c1015
  (`adyutant` → `адъютант`), c1124 (`duel` → `дуэль`), c1226 (`shpris` → `шприц`)
  and c1305 (`polsha` → `польша`). `tags` 0 / 57, `scripts` 0 / 6. No inputs are
  added.

### Data

- `evaluation/loanwords-2026-12/stems.tsv`: the loanwords, each with its Cyrillic,
  and a README that says how they were chosen.

## 0.13.0 — 2026-12-24

Words can be divided at the end of a line: `syllables`, `hyphenate`, and patterns
for TeX and LibreOffice. `convert_name` writes the `ь` of Russian names, and
`stems` reads a second verb in one word with the first.

**The rules of `convert` do not change:** `RULES_VERSION` is still
`uz-2026-alphabet+project-2026.12.7`. `convert_name` writes some names otherwise.

### Added

- **`syllables(word)`** gives the syllables of a word in any of the three
  orthographies: `maktab` → `mak`, `tab`; `ўқитувчи` → `ў`, `қи`, `тув`, `чи`. Where
  the letters do not tell (`yap-roq`, but `dia-gramma`; `ng`; three consonants
  between two vowels) it gives `None`, and no guess.
- **`hyphenate(text, mark="\u00ad")`** puts soft hyphens where the words of a text
  may be divided at the end of a line: only at places that are certain, and never
  so that one letter is left alone. Protected spans, abbreviations, words with a
  digit, `@names` and words that have soft hyphens stay as they are. Convert first,
  then hyphenate: `convert` reads what is on each side of a soft hyphen as a word.
  README, "Divide words at the end of a line".
- **Hyphenation patterns** for TeX and LibreOffice in `hyphenation/`, for each
  orthography, made from the same rules by `tools/make_hyphenation.py`. On the
  103,449 words of `evaluation/lexuz-2026-12/` they divide no word where
  `hyphenate` does not, but for abbreviations with a suffix, which patterns cannot
  tell from words; in Cyrillic they miss 0.04 % of its places. LuaTeX and
  LibreOffice read them as the small reader of the tests does. In the source
  distribution, not in the wheel.
- The command `akademtranslit hyphenate [FILE] [--mark TEXT] [--no-protect]`.
- The JavaScript port has `syllables` and `hyphenate` in its main module.

### Changed

- **`convert_name` writes the `ь` of Russian names in Cyrillic**, which their Latin
  spelling does not show: before `-yev`, `-yeva`, `-yevich` and `-yevna` after a
  consonant (`Grigoryevna` → `Григорьевна`, was `Григоревна`), before `-yov` and
  `-yova` after `v` and `b` (`Solovyov` → `Соловьёв`), in `-lsk-`, `-lshansk-` and
  `-lshevsk-` (`Belskiy` → `Бельский`), and in the names of a closed list (`Olga`,
  `Igor`, `Tatyana`, `Kuzmin`, `Melnikov`, `Kamil`...). Case endings may follow.
  `Hojiyev`, `Kovalyov`, `Komil`, `Maryam` and `Ilyos` are as before. Of a list of
  10,980 Uzbek first names one changes, `Ilich`, which the closed list has.
  README, "The names of people".
- **`Ermolov` begins with `Е`**: the beginning `ermola` of the list is `ermol`.
- **`PhD`, `DSc`, `MD` and `MBA` stay in Latin** in `convert_name`: `Karimov I, PhD` →
  `Каримов И, PhD`, was `ПҳД`.
- `convert_name` to either Latin alphabet, and `convert`, are as before.
- **`stems` and `is_form` read more forms of a verb:** what one can do
  (`topolmadim`, `oʻqiyolmadi`), what goes on (`kelaveradi`, `oʻqiyverdi`),
  `edi` and `ekan` in one word with it (`topgandi`, `topsaydim`, `borarmidi`,
  `borarkan`, `topganakan`), `topuvdi` and `topmovdi`, `topdinglar`,
  `topgulik`, `kelgusida`, `deyishadi`, `deya`; `meniki` and `seniki`; and with
  `derived=True` `-jon` (`onajon`). Contracted spellings (`topvordi`,
  `boʻvotti`) and wrong ones (`topalmadim`, `oʻqiolmadi`) are forms of nothing.
  Every answer of 0.12.0 for the 103,449 words of `evaluation/lexuz-2026-12/`
  is still there, and 25 of them have one more.

### Fixed

- **`validate` on a word with `ẞ`, `ǅ`, `ǈ`, `ǋ` or `ǲ`.** These capitals do not
  come back from lower case, so such a word differed from its own suggestion and
  was `decomposed`, with another word to write: `STRASSE` for `STRAẞE`. A foreign
  word is no finding, and now these are none either. What else is wrong in such a
  word is still found, and the suggestion keeps its letters (`Oʼẞ` → `Oʻẞ`).

### Golden

- **Golden diff 0.12.0 → 0.13.0, of the 1424 inputs of 0.12.0: 2**, both in
  `convert_name_to_cyrillic`: c1128 (`Rafael` → `Рафаэль`) and c1172 (`PhD` stays).
  Nothing in the fields of conversion, `tags` 0 / 57, `scripts` 0 / 6.
- 17 inputs are added (c1425 to c1441): capitals that lower case loses, Russian
  names, and words to divide. Of these, 3 differ from 0.12.0 in `validate_*`
  and 7 in `convert_name_to_cyrillic`, as described above. A new field,
  `hyphenate`: 44 fields. The golden files of 0.1.1 to 0.12.0 are made again from
  their tags with the new inputs; their results on the old ones do not change.

### Documentation

- `stems` and `is_form`: a verb has to be in the list as its `-moq` word.
  `bordik` is found with `{"bormoq"}`, and not with `{"bor"}`.
- The architecture document names every module, port file and tool.
- `js/README.md`: the port needs Chrome 92, Firefox 90 or Safari 16.4. It said
  Chrome 85 and Firefox 78, too low for `Array.prototype.at` and private class
  fields, which earlier releases use too.

### Tests

- The tests of time compare a text with a shorter one, by the time of the
  processor, and have no limit in seconds any more: they no longer fail on a busy
  machine.
- `tools/golden.py --check` does not ask for a new `RULES_VERSION` when only
  `convert_name` changes: it is the version of `convert`, `to_latin` and
  `to_cyrillic`.

## 0.12.0 — 2026-12-24

Workbooks, books, web pages, subtitles and files of translations are converted
with their format as it is: XLSX, ODS, EPUB, HTML, SRT, WebVTT, PO and JSON,
beside the DOCX, PPTX, ODT and ODP of 0.11.0. `stems` finds the word of a list
that a form belongs to. `convert_name` reads the name of a person. Technical
abbreviations stay in Latin in Cyrillic text (`PDFга`), and `english_spans`
finds names.

**The rules change:** `RULES_VERSION` is `uz-2026-alphabet+project-2026.12.7`,
for the abbreviations and names below.

### Changed

- **Technical abbreviations stay as they are, in every direction.** The 73 of a
  closed list (`PDF`, `HTML`, `XLSX`, `USB`...), in capitals, are kept, and the
  suffix after one is converted: `PDFga` gives `PDFга`, and not `ПДФга`, and
  `SSH` stays `SSH` in the 2026 alphabet. So does one part of up to four
  capitals after it and `/` or a hyphen (`TCP/IP`, `PDF/A`), and 13 names in
  their own spelling (`Google`, `Wi-Fi`, `GitHub`...). Other abbreviations
  (`AQSH`, `BMT`) are converted as before. README, "Technical abbreviations and
  names".
- **`PDFга` is one word of two alphabets on purpose**: `validate` and
  `migration_report` check only the suffix of such a word, and of `IIIда`, which
  were `mixed-script`; `fold_homoglyphs` and `fold=True` leave the abbreviation
  as it is (`PPTнинг` was `RRTning`).
- **`to_ascii` loses no letter unseen.** A letter that Uzbek does not have is
  written as in the key of `normalize` (`Нөкис` → `Nokis`, was `Nkis`), and one of
  no table (Greek, Chinese) is `?`. `ASCII_SCHEME` and `ASCII_CAPITALS` are the
  same.
- **A network path is protected**: `\\SERVER\Papka\fayl`, with `paths`.
- **`english_spans` finds names and addresses with no small word** (`Limited
  Liability Company`), by a closed list of 150 words: 68 of the 80 passages of
  its test set (57 in 0.11.0), and nothing in its 90 Uzbek texts. On 80 texts
  it had not seen, measured once, when the rule was finished: a passage in 41 of
  50, whole in 38 (26 and 25 in 0.11.0), and nothing in 30 Uzbek ones. It
  changes what `skip_english=True` keeps, and so what `convert_document` keeps,
  where it is on unless you say otherwise.
- **Documents.** A text box of Word, which is in the file twice, is counted once
  in the report. The prompts of the placeholders in the masters of an ODP stay,
  as those of a PPTX do, also in one that LibreOffice made from a PPTX. The
  workbook of a chart in a DOCX or PPTX is converted with the chart, and is no
  longer an `embedded-file` warning. A changed part is read once more before it
  is written: a fault of the library is a `DocumentError`, not a broken file.

### Fixed

- **Exponential time.** From 0.5.0 on, `chilik` repeated right after a Roman
  numeral (`XXIchilikchilik...`), a protected token (`ChatGPT`, `SpO2`), a term
  of `Protect` or a word of a `WordList` took twice as long with each repetition,
  in Python and in JavaScript: 0.04 s for 16 of them, so more than an hour for a
  word of 200 characters. With the default options it reached `convert` in every
  direction, `validate`, `to_ascii`, `migration_report` and `suggest_spelling`.
  It is linear now, and gives the same results. If you read text that others
  send, update.
- `suggest_spelling` took cubic time on a very long word (100,000 letters: 20 s
  and 8 GB). A word more than 40 letters longer than the longest of the list is
  left out.

### Added

- **`convert_name(name, source="auto", target="latin_2026")`**: the name of a
  person is not a text. The Russian names of a closed list of 24 beginnings have
  `Е` in Cyrillic (`Elena` → `Елена`, `Elbek` → `Элбек`), a mark before a word is
  dropped (`ʻAli` → `Али`), one letter is an initial (`Karimov I` → `Каримов И`),
  and no table, list or protected span is used. It does not guess, and does not
  replace the spelling in a passport. README, "The names of people".
- **XLSX and ODS** in `convert_document`. A text in a workbook is looked up by
  formulas, filters and lists, so each is converted once and gives the same
  everywhere; a text in a formula changes when it is, whole, the text of a cell,
  and `Table[Column]` with its header. Excel is asked to calculate again. What
  looks for a part of a text, or for the name of a sheet, stays, and three new
  warnings name it: `formula-text`, `sheet-name`, `kept-text`, with the `sheet`
  and the `texts`. README, "Workbooks".
- **EPUB**: the pages, the contents, the title, the description and the language.
  A book with DRM is refused (`encrypted`).
- **HTML, SRT, WebVTT, PO, JSON**, when the new argument `format` names one
  (`TEXT_FORMATS`): what is in a text file is never guessed. All but the words
  that change stays byte for byte. README, "Books and web pages" and
  "Subtitles and translations". A text file in another encoding is the new error
  `not-utf-8`.
- **`stems(word, words)` and `is_form(word, stem)`**: the words of your list that
  a word may be a form of (`vazirligining` → `vazirlik`), by a closed grammar of
  suffixes, in any of the three orthographies. `derived=True` reads the suffixes
  that make a new word too. The library ships no list. Of the 103,449 words of
  `evaluation/lexuz-2026-12/`, 64.2 % lead to another of them; of 300 links drawn
  at random and read by hand, 6 were wrong.
- **`--keep WORD`** of `convert` and `document` on the command line: a word that
  stays as it is, such as the name of a company. `document` tells a text file by
  the end of its name (`.html`, `.htm`, `.xhtml`, `.srt`, `.vtt`, `.po`, `.json`).

### Golden

- **Golden diff 0.11.0 → 0.12.0: 3 of 1374 inputs in the fields of
  conversion**, all to Cyrillic: `c1032` (`ДОИ:` → `DOI:`), `c1066` (`ИСБН` →
  `ISBN`) and `c1183` (`Гоогле` → `Google`, read from a Latin alphabet that is
  given); **46 in `to_ascii`**, each with letters that were lost before. `tags`
  0 / 57, `scripts` 0 / 6. Three fields are new, `convert_name_to_*`. 50 inputs
  are added, `c1375` to `c1424`, and the files of the earlier releases are made
  again with them, from their code.
- The accuracy measured by `tools/evaluate.py` is that of 0.10.0.
- The CLDR data (`cldr/`) and the inputs of its check do not change:
  `cldr/tools/check_cldr.py` leaves out the inputs that need a list of words, and
  the names.

### JavaScript

- All of the above, but for the command line and `suggest_spelling`:
  `convertName`, `stems` and `isForm` (these two in an entry of their own,
  `akademtranslit/forms`), and `convertDocument` with the option `format`. Its
  converted parts, reports and errors are Python's.
- Gzipped, the main module is 80 KB (73 KB in 0.11.0), what only documents need
  47 KB (18 KB) and `forms.js` 5 KB. The main module loads neither.

### Development

- The package has 28 files, 572 KB (416 KB in 0.11.0); packed as a wheel is, 194
  KB (143 KB). New modules: `forms.py`, `parts.py` (from `documents.py`),
  `spreadsheets.py`, `pages.py`, `texts.py`. `import akademtranslit` loads none
  of the last four.
- `tests/test_forms.py`, `test_workbooks.py`, `test_written_parts.py`,
  `test_pages.py`, `test_texts.py`, `test_names.py` and `test_changes_0_12_0.py`,
  with their samples, all invented; `program_workbooks.py` makes workbooks in the
  forms of openpyxl, LibreOffice and Excel. Files of every kind are changed at
  random, in both languages, and give a result or a `DocumentError`; the changed
  parts of a document are read again, and have the tags they had. The golden
  inputs that a DOCX, XLSX, HTML, PO, JSON, SRT or WebVTT can hold are put into
  one, and come out as `convert` of them.
- `tools/evaluate_forms.py`; `tools/evaluate_english.py` measures
  `evaluation/english-2026-12/holdout.tsv` too.
- CI runs the port on Node 20.12 as well as 24, and macOS once a week.
- `.gitleaks.toml` allows the name of a golden field in the fixture of options.

## 0.11.0 — 2026-12-24

Documents: DOCX, PPTX, ODT and ODP are converted with their format as it is,
in Python, in JavaScript and on the command line. English passages of a text
can be kept as they are. Nothing that 0.10.0 gives changes: the conversion
rules are the same, and `RULES_VERSION` is still
`uz-2026-alphabet+project-2026.12.6`.

### Added

- **`akademtranslit.documents`.** `convert_document(data, source="auto",
  target="latin_2026", ...)` takes the bytes of a DOCX, PPTX, ODT or ODP and
  returns a `DocumentResult`, `data` and `report`; `document_format(data)`
  names the format. `import akademtranslit` does not load the module.
  - A paragraph is converted whole, and each word given back to the pieces it
    came from: `и|сҳ|оқ`, cut by a change of format, gives `i|sʼh|oq` in the
    1995 alphabet, as `исҳоқ` gives `isʼhoq` in one piece. The pieces join to
    `convert` of the paragraph, but for one character: a space at the edge of
    a piece that Word would trim is written as a no-break space.
  - The texts, the attributes that hold text (the alternative text of a
    picture, the title and the description of a table) and the script of the
    Uzbek language tags change. The rest of the XML does not, byte for byte; a part
    with no change keeps its compressed bytes, and a document with no change
    is returned as it came.
  - What is converted in each format and what is not, the report and its
    warnings, and the errors: README, "Documents". Not converted, among
    others: addresses of links, formulas, dates and page numbers, authors,
    the files in a document (the workbook of a chart), the text of list
    numbers, WordArt.
  - `skip_english` is `True` there, unlike in `convert`.
  - A file is not trusted: the size unpacked (`max_unpacked`, 512 MiB) and the
    number of entries are limited, each entry is checked against its size and
    its checksum, `<!DOCTYPE` is refused, no name in the file is used as a
    path, and the time is linear in the size. What is refused raises
    `DocumentError`, a `ValueError` with a `code`.
  - XLSX and ODS are not converted: the texts in formulas and the names of
    table columns have to change with the cells.
- **`akademtranslit document IN OUT`** on the command line, with the options
  of `convert`, `--no-skip-english` and `--force`, without which it does not
  write over a file. The report goes to standard error.
- **`english_spans(text)`** finds the passages that look English, and
  **`skip_english=True`** of `convert`, `convert_detailed`, `to_latin` and
  `to_cyrillic` (`convert --skip-english`) keeps them as they are: a
  sentence, or the inside of a quote or of brackets, with three words or more,
  enough of the small words and spellings of English, and no sign of Uzbek.
  Off by default. `REASONS` has `english-skipped`, after `russian-skipped`.
  - Measured by `tools/evaluate_english.py` on `evaluation/english-2026-12/`,
    170 texts written for it: 57 of 80 English passages found, and nothing in
    the 90 Uzbek texts, nor in 120,000 sentences made of the words of lex.uz.
  - A short name with no small word (`Limited Liability Company`) is missed:
    keep it with `Protect(terms=...)`.

### Fixed

- `russian_spans` on a line with many opening quotes and no closing one took
  quadratic time: the closing one was looked for again from each. The passages
  it finds are the same.

### Unchanged

- **Golden diff 0.10.0 → 0.11.0: 0 of 1374 inputs**, `tags` 0 / 57, `scripts`
  0 / 6. No input is added.
- The accuracy measured by `tools/evaluate.py` is that of 0.10.0.
- `import akademtranslit` imports `re`, `unicodedata` and `warnings`, as
  before. `akademtranslit.documents` imports `zlib` too, and no module opens a
  file but the command-line tool.
- The CLDR data (`cldr/`).

### JavaScript

- `convertDocument(bytes, source, target, options)` and
  `documentFormat(bytes)`, in an entry of their own, `akademtranslit/documents`,
  which the main module does not load: 18 KB gzipped beside it. Both give a
  promise. The converted parts, the report and the errors are Python's.
- `englishSpans` and the option `skipEnglish`, as in Python. With them, the
  main module has 5 KB more, gzipped (73 KB).
- **`engines` is Node 20.12 or later** (it was Node 20): documents need
  `CompressionStream` and `DecompressionStream` with the format
  `deflate-raw`, which came to Node after 20.0. The tests run on Node 24. The
  other modules use nothing new.
- **Fixed:** `convertDetailed` gave a `RangeError` for a long text with no
  protected span in it (150,000 words): it passed all the records of a piece
  to one call as arguments.

### Development

- `tests/test_documents.py` and `tests/document_samples.py`: 47 documents
  written by hand as XML, with invented texts, 15 of them to be refused. On
  each, readers that share no code with the library check that nothing but
  the texts, the alternative texts and the language tags changes. The golden
  inputs are cut into runs at random places, and the runs join to `convert`.
  Documents changed at random give a `DocumentError` or a result, never
  another error. `js/test/documents.test.js` has the same, against
  `documents-<version>.json`, which `js/tools/make-fixtures.py` writes.
- `tests/test_changes_0_11_0.py` and `js/test/changes-0.11.0.test.js`, with
  the same tables, for English passages.
- `tests/test_privacy.py` allows `zlib` in `archive.py`, and `samefile` and
  the one file that `document` writes in `cli.py`; [PRIVACY.md](PRIVACY.md)
  says the same, and [SECURITY.md](SECURITY.md) has documents in its scope.
- JS fixtures under their 0.11.0 names (`git mv`); `.gitleaks.toml` allows the
  trap fixture under that name.

## 0.10.0 — 2026-12-19

`normalize` folds to ASCII the letters that it lost: the Latin letters with
diacritics of Karakalpak and of foreign names, the Latin letters of African
and other alphabets, and the Cyrillic letters of every living alphabet. The
signs of romanization (`Qurʾān`) do not split a word in it. `validate` does
not call a word with `İ` decomposed. The conversion rules are those of 0.9.0:
`RULES_VERSION` is still `uz-2026-alphabet+project-2026.12.6`.

### Changed

- **`normalize`: a letter that Uzbek does not have is folded, not lost.** A
  Latin one became a space, which split the word, and a Cyrillic one was
  dropped. Now it becomes the ASCII letter nearest to it:

  | text | 0.9.0 | 0.10.0 |
  | --- | --- | --- |
  | `Nókis`, `Нөкис` | `n kis`, `nkis` | `nokis` |
  | `Jańalıqlar`, `Жаңалықлар` | `ja al qlar`, `jaaliqlar` | `janaliqlar` |
  | `José`, `Kraków`, `Łódź` | `jos`, `krak w`, `d` | `jose`, `krakow`, `lodz` |
  | `İzmir`, `Straße` | `i zmir`, `stra e` | `izmir`, `strasse` |
  | `Ɓamako`, `bɔgɔlanfini` | `amako`, `b g lanfini` | `bamako`, `bogolanfini` |
  | `чӑваш`, `Аԥсны`, `ѕвезда` | `chvash`, `asni`, `vezda` | `chavash`, `apsni`, `dzvezda` |

  - **Latin.** The letters lose their diacritics (NFKD), and those that NFKD
    does not take apart are in a table: `ı ø æ œ ß đ ð þ ł ħ ŋ ĸ ŧ ə`; the
    letters of Latin Extended-B and IPA Extensions that some alphabet writes,
    so that they have a capital (`ɓ ɗ ƙ ƴ ɛ ɔ ʒ ƒ ɲ ʃ ɣ ɨ ʉ ǝ` and others),
    but those with no one ASCII letter near them (`ɯ`, `ʌ`, the tone
    letters); and those of the Turkic Latin alphabets of the 20th century, the
    old Uzbek one among them (`ƣ ʙ ꞑ ⱨ ⱪ ⱬ`).
  - **Cyrillic.** A letter and a mark is the letter: Chuvash `ӑ ӗ ӳ`, Altai
    `ӧ ӱ`, Mari `ӓ ӹ`, Udmurt `ӝ ӟ ӥ ӵ`, Tajik `ӣ ӯ`. The others are in a
    table: the letters of Karakalpak, Kazakh, Kyrgyz, Tatar, Bashkir, Tajik,
    Ukrainian, Belarusian, Serbian, Macedonian, Mongolian, Buryat, Tuvan,
    Kalmyk, Yakut, Khakas, Ossetian, Abkhaz, Azerbaijani, Kurdish, Juhuri and
    the languages of Siberia and the North (`ә ө ү ң һ җ ґ ђ љ ѕ ҕ ҥ ӕ ҟ ҵ`
    and others). The palochka `ӏ` gives nothing and does not split a word, as
    before.
  - A Karakalpak word has one key in the Latin alphabet of 2016, in the one of
    1995 and in Cyrillic, but where the Uzbek rules read the Cyrillic
    otherwise: `ў` is `o`, where Karakalpak has `w`, and `е` at the start of a
    word or after a vowel is `ye`, where it has `e`.
  - The key is wider than before, on purpose: `José` and `Jose` have one. The
    letters of the 2026 alphabet are read as Uzbek, as before (`Işık` gives
    `ishik`).
  - A look-alike is read as the letter it is: a Cyrillic `ѕ` typed by mistake
    in a Latin word gives `dz`, so run `fold_homoglyphs` first on such text.
- **`normalize`: a mark or a sign does not split the word.** A combining mark
  that no letter takes goes: the stress mark of `то́шкент` gave `to shkent`,
  and the key is `toshkent`. The signs of romanization and of stress go as
  the apostrophes do, in `normalize` only:
  - hamza and ayn, as half rings (`ʾ ʿ`), as a reversed comma (`ʽ`), as
    raised glottal stops (`ˀ ˁ`) and as the letters of IPA (`ʔ ʕ`), and the
    letter of the glottal stop that some alphabets write (`Ɂ ɂ`): `Qurʾān`
    gave `qur n`, and it is `quran`, as `Qurʔān` and `Qurʽān` are; `ʿAlī` is
    `ali`;
  - the double prime `ʺ`, and the typographic primes `′ ″ ‴`, written for `ь`
    and `ъ`: `p′yer` is `pyer` and `ob″yekt` is `obyekt`. `5′10″` is `510`,
    as `5'10` was. `ʹ` was read as an apostrophe before;
  - the stress lines `ˈ ˌ`.
- **Stored keys.** If you store keys, compute again those of texts with such
  letters, marks or signs. The keys of other texts are the same.
- **Golden diff 0.9.0 → 0.10.0: 18 of the 1318 inputs of 0.9.0**, the
  Karakalpak letters and words c0936-c0952 and c1188 (`Ӧzbekiston` with a
  Cyrillic `Ӧ`), in `normalize` only. `tags` 0 / 57, `scripts` 0 / 6. 56
  inputs added, c1319-c1374 (Karakalpak words in three alphabets, foreign
  names and words, Cyrillic of other languages, signs of romanization);
  0.10.0 differs from 0.9.0 on 47 of them, in `normalize`, and on one,
  `İzmir` (c1337), in `validate` too.

### Fixed

- **`validate`: a word with `İ` (U+0130) is not `decomposed`.** In both Latin
  orthographies `İzmir` gave `(0, 5, "decomposed", ...)`, though it is in NFC,
  and the right `ʼ` of `İsmaʼil` a `wrong-mark`, in every release since 0.3.0,
  the first with `validate`. The suggestion is made in lower case, where `İ`
  is `i` and a combining dot, and came out as `I` and the dot. It is put in
  NFC now, in the other findings of such a word too. `validate_counts` and
  the `check` of `migration_report` follow.

### Unchanged

- The conversion (`convert`, `to_latin`, `to_cyrillic`, `convert_detailed`),
  `sort_key`, `fold_cyrillic` (it still drops the letters above:
  `normalize` folds them before it), `fold_homoglyphs` and every other
  function.
- The keys of Uzbek words: the 212,153 word forms of `evaluation/`, in both
  scripts, have the keys of 0.9.0. Historic Cyrillic letters (`ѣ`, `ѫ`) are
  dropped, and any other letter (of another script, or a Latin one in no
  table, such as the clicks `ǀ ǁ`) is a space, as before.
- The accuracy measured by `tools/evaluate.py` is that of 0.5.0 (README,
  "Words the letters cannot tell").
- The CLDR data (`cldr/`): not changed. Its check, run with ICU 74.2 and the
  0.10.0 golden vectors, gives the same results as with 0.9.0: the 56 new
  inputs test only `normalize` and are left out of it (see Development).

### JavaScript

- `normalize` as in Python, with the same tables (`CYRILLIC_LETTERS`,
  `LATIN_LETTERS` and `SIGNS` in `src/normalize.js`), and `validate` on `İ`.

### Development

- `tests/test_changes_0_10_0.py` and `js/test/changes-0.10.0.test.js`, with
  the same tables. As a property: the 510 letters of Latin-1 Supplement,
  Latin Extended-A, Latin Extended-B and Latin Extended Additional that have
  a Latin base, and the 128 letters of the two tables, have an ASCII key, the
  same in both cases, and do not split a word; so do the letters of 29
  Cyrillic alphabets and the letters with a capital of Latin Extended-B and
  IPA Extensions, but the 12 named in the test and the glottal stop, a sign.
  Each sign goes at every place of a word, in both scripts. The test has the
  whole list of the Cyrillic letters that are still dropped.
- `js/tools/make-fixtures.py`: the tables and the key of each letter of
  eight blocks in the tables fixture; one trap input (marks that do not
  compose, letters that NFKC writes as two).
- The golden files of 0.1.1 to 0.9.0 are made again from their tags
  (`tools/golden.py --src`) with the 56 new inputs; their results on the
  1318 are unchanged. JS fixtures under their 0.10.0 names (`git mv`);
  `.gitleaks.toml` allows the trap fixture under that name.
- The 0.9.0 test that read every golden input after c1300 reads c1301-c1318.
- `cldr/tools/check_cldr.py` takes the golden file of the highest version,
  compared as numbers. It took the last one by name, and `golden-0.9.0.json`
  comes after `golden-0.10.0.json`. A name whose version it cannot read stops
  it, and so does a folder without a golden file. It leaves out the inputs
  tagged `normalize-letters` and `normalize-signs`, which are not Uzbek text;
  `tests/check-report.txt` says 0.10.0. `tests/test_check_cldr.py` tests the
  choice and the inputs it leaves out, without PyICU.

## 0.9.0 — 2026-12-18

20 more official foreign names are written as their official Cyrillic, a
quote pairs with its closing mark on its line and is written as a quote in
Cyrillic, a word with a letter that the 1995 alphabet does not have comes
out of `latin_1995` as it is, `dates` keeps the separator of a date as the
source has it, and the JavaScript port has `russianSpans`, `skipRussian`
and `convertDetailed`. The default output of `convert`, `to_cyrillic` and
`to_latin` changes on such text, so `RULES_VERSION` is
`uz-2026-alphabet+project-2026.12.6`.

### Added

- **`dates`.** `convert(..., dates=True)`, `to_latin(..., dates=True)`,
  `to_cyrillic(..., dates=True)` and `convert_detailed(..., dates=True)`:
  with `dates=False`, the separator after the number of a year or a day of
  the month stays as the source has it, for a letter-for-letter conversion
  of an official text: `2017 йил 25 декабрдаги` gives `2017 yil 25
  dekabrdagi` in `latin_1995` (`2017-yil 25-dekabrdagi` by default), and
  `1991-yil 1-sentabr` gives `1991-йил 1-сентябрь` in Cyrillic (`1991 йил
  1 сентябрь`). `True` or `False`, a `TypeError` otherwise. Command line:
  `convert --no-dates`. JavaScript: the option `dates`.
- **JavaScript: `russianSpans`, `skipRussian`, `convertDetailed`, `Word`,
  `REASONS`** -- the port of Python's `russian_spans`, `skip_russian`
  (`convert`, `toLatin`, `convertDetailed`) and `convert_detailed` of
  0.8.0, with the same rules, records, reasons and other forms; `start` and
  `end` of a `Word`, and the pairs of `russianSpans`, count code points, as
  Python's do. `Word` is a frozen class with the fields of Python's named
  tuple. `index.d.ts` declares them.
- **`evaluation/places-2026-12/proper-names.tsv`**: 24 names, 20 more (the
  `soft-sign` and `e-or-yo` rows of `classifier-check.tsv`, and `Fransiya`
  and `Shveysariya`, whose official Cyrillic writes `ц` for the Latin `s`).

### Changed

- **20 more official names.** Converting to Cyrillic with the table
  (`lexicon=True`), `Angilya`, `Belarus`, `Belgiya`, `Fransiya`, `Maldiv`,
  `Malta`, `Mayotta`, `Men oroli`, `Myanma`, `Pitkern`, `Polsha`,
  `Reyunon`, `Salvador`, `Sen-Pyer va Mikelon`, `Shpitsbergen va
  Yan-Mayen`, `Shveysariya`, `Syerra-Leone`, `Tayvan`, `Vyetnam` and `Xerd
  va Makdonald` are their official Cyrillic: `Polshada` → `Польшада`
  (0.8.0: `Полшада`), `Vyetnamga` → `Вьетнамга`, `Fransiyaning` →
  `Франциянинг`, `Sen-Pyer va Mikelonda` → `Сен-Пьер ва Микелонда`,
  `SHVEYSARIYA` → `ШВЕЙЦАРИЯ`. The mechanism of 0.8.0: whole, as written
  or in capitals, the last word with Uzbek suffixes or none, before the
  stems and the rules. One addition: a name whose first word is read as
  `latin_2026` is found as `latin_2026` writes it (`Polşa` → `Польша`;
  `Polsha` read as `latin_2026` is s and h, as before), with
  `Lexicon.name_forms(first, "latin_2026")`. `men`, `Men` alone, `Men
  oroldan`, `malta` and `polsha` are as before. On the classifier's 249
  short names, `same` 225 → 245; the four other `other` rows are as
  before. `tools/build_lexicon.py` step 9 asks that a name come back from
  its `latin_2026` spelling, where 0.8.0 asked for the same spelling.
- **A closing quote in Cyrillic.** Converting to Cyrillic, a quote that
  closes a word after `o` or `g` (the rule of 0.8.0), when it is `ʻ` or
  `ʼ`, is written by the mark that opens the word: after `'` as `'`, after
  `` ` `` as `` ` ``, after `‘` or `’` as `’`; after `ʻ` or `ʼ` it stays.
  `'bogʻ dedi` → `'бог' деди` (0.8.0: `'богʻ деди`), `‘maʼnoʻ` →
  `‘маъно’`. `convert_detailed` keeps `closing-quote` on the word; its
  result and other forms end in the new mark.
- **A quote pairs with its closing mark on its line.** An integrator
  reported that in a quote of several words the mark of the first word's
  `oʻ` or `gʻ` was read as the closing quote: `'Sogʻ boʻl' dedi` gave
  `'Согʻ бўл' деди` in 0.8.0. The closing mark after a last word that ends
  in `g` was read as `gʻ`, in every release: `'Yaxshi boʻling' dedi` gave
  `'Яхши бўлинғ деди`. 0.8.0 read a mark after `o` or `g` as a closing
  quote when the word itself begins with a quote; now it is one when it
  pairs with a quote that opens before it on its line: `'Соғ бўл' деди`,
  `'Яхши бўлинг' деди`. A quote may also open after an opening quotation
  mark (`«'Sogʻ boʻling' dedi»`). Of several marks after `o` or `g` that
  pair, with no other closing mark, the last one closes the quote:
  `'bog' va bog'` → `'боғ ва бог'` (0.8.0: `'бог' ва боғ`). With no such
  later mark, a quote around one word reads as before (`'bogʻ dedi` →
  `'бог' деди`). `normalize_apostrophes`, `validate`,
  `migration_report`, the spelling suggestions and `convert_detailed` read
  it so too. The pairs: `rules.QUOTE_PAIRS`; the rule and its known limit:
  README, "The two modifier marks" and "Known limitations".
- **From `latin_1995`, a word with a letter that the 1995 alphabet does not
  have is foreign.** With `source="latin_1995"`, a word with `ö`, `ğ`, `ş`,
  `ç` or one of their other input forms (`ō`, `ǒ`, `ș`), in either case,
  comes out as it is, to every target, as a word with `ă` or `ó` does since
  0.5.0: `Iași` → `Iași` (0.8.0: `Иаșи`, and `Iaşi` in `latin_2026`),
  `Köln va Toshkent` → `Köln ва Тошкент`, `Tōkyō` → `Tōkyō`.
  `source="auto"` and `source="latin_2026"` read such a word as before
  (`to_cyrillic("Iași")` → `Иаши`), and so do `validate` and the functions
  that classify words; `migration_report`, which converts from
  `latin_1995`, keeps the word in its `result`.
- **Golden diff 0.8.0 → 0.9.0: 75 of the 1300 inputs of 0.8.0.** c1283
  (`bog' tog'. 'Bu bog'`: the quote pairs), in 18 of its 37 fields; and the
  74 inputs with a letter that the 1995 alphabet does not have, only in
  `convert_from_latin_1995_to_cyrillic` (70) and
  `convert_from_latin_1995_to_latin_2026` (13). `tags` 0 / 57, `scripts`
  0 / 6. 18 inputs added, c1301-c1318 (the names, the closing quote, dates,
  the quote that pairs, the foreign words); on them 0.9.0 differs from
  0.8.0 on 15 (not c1305, c1309 and c1310), in `validate_cyrillic` on 1
  (c1304: the suggestion for `Polşa` is `Польша`). Three fields added:
  `convert_nodates_to_*`.
- `RULES_VERSION`: `uz-2026-alphabet+project-2026.12.6`.

### Unchanged

- The rest of the conversion: every other text converts as in 0.8.0;
  `dates=True`, the default, gives it. `normalize`, `sort_key`,
  `detect_script`, `script_spans`, the homoglyph functions and the tag
  functions are as in 0.8.0; so is `russian_spans` in Python.
  `normalize_apostrophes`, `validate` in the Latin orthographies and
  `migration_report` differ only where a quote pairs on its line, and
  `migration_report` where a word is foreign in `latin_1995` (Changed);
  `convert_detailed` follows `convert`.
- The CLDR data (`cldr/`): not changed, and its check not run with the
  0.9.0 golden vectors in this release (PyICU).

### JavaScript

- The 24 names (in `src/lexicon.js`; `Lexicon.nameForms(first, script)`),
  the closing mark in Cyrillic, the quote that pairs on its line
  (`closingQuotes`, `QUOTE_PAIRS`), the foreign words of `latin_1995`
  (`foreignInLatin1995`, `NOT_LATIN_1995_LETTERS`; all in `src/rules.js`)
  and the option `dates`, as in Python; and
  `russianSpans`, `skipRussian`, `convertDetailed`, `Word` and `REASONS`
  (Added). The golden test reads every field, the four Python-only ones
  of 0.8.0 too.
- `src/unicode.js`: `isAlnum` (`str.isalnum`) and `isCombining`
  (`unicodedata.combining`, a table of 192 ranges), checked on every code
  point against Python.

### Development

- `tests/test_changes_0_9_0.py` and `js/test/changes-0.9.0.test.js`, with
  the same tables, and the tables of `tests/test_changes_0_8_0.py` for the
  ported parts; in JavaScript, on every golden and trap input, in 12
  directions and with seven sets of options, the records of
  `convertDetailed` join to `convert` (45,252 calls).
- `js/tools/make-fixtures.py`: `convert_detailed` in full (`start`, `end`,
  `alternatives`) and `skip_russian` on every golden and trap input; seven
  trap inputs (Russian passages, closing quotes and quotes of several
  words beside astral characters, line ends, decomposed letters); the
  Russian words, `REASONS`, `QUOTE_PAIRS` and `NOT_LATIN_1995_LETTERS` in
  the tables fixture; `isalnum` and `combining` in the
  unicode fixture; a new fixture, `russian-<version>.json`, the 100
  sentences of `evaluation/russian-2026-12/`. `tools/golden.py` writes the
  keys of the short `convert_detailed` in sorted order (the golden files
  are the same).
- The golden files of 0.1.1 to 0.8.0 are made again from their tags
  (`tools/golden.py --src`) with the 18 new inputs; their results on the
  1300 are unchanged. JS fixtures under their 0.9.0 names (`git mv`);
  `.gitleaks.toml` allows the trap fixture under that name.
- The 0.8.0 tests that counted four names, read every row of the
  classifier as 0.7.0 wrote it, expected a closing `ʻ` after `'` to come
  out as it went in to Cyrillic, or read "every" golden input after c1276,
  now count 24, leave the 20 rows to the 0.9.0 tests, expect `'`, or read
  c1277-c1300. The 0.8.0 tests that read the first of two marks after `o`
  or `g` as the closing quote, and the 0.3.0 tests that read `ō` and `ǒ`
  from `latin_1995` as `ö`, expect the new output; `tests/test_protect.py`
  has a list and a SHA-256 of their own for the 65 inputs of c0001-c1139
  that change with `protect=False`.

## 0.8.0 — 2026-12-17

A quote that closes a word after `o` or `g` is a quote, four official
foreign names are written as their official Cyrillic, and four additions:
`fold`, `russian_spans` with `skip_russian`, and `convert_detailed`. The
output of `convert`, `to_latin` and `to_cyrillic` changes on such text, so
`RULES_VERSION` is `uz-2026-alphabet+project-2026.12.5`.

### Added

- **`fold`.** `convert(..., fold=False)`, `to_latin(..., fold=False)` and
  `to_cyrillic(..., fold=False)`: with `fold=True`, the text outside the
  protected spans goes through `fold_homoglyphs` after NFC, before it is
  read, so a word with letters of both alphabets is read in the alphabet
  most of its letters are in: `IgЕ` (a Cyrillic `Е`) gives `IgE` in
  `latin_1995`, `IgYe` without it. The protected spans are not touched.
  `True` or `False`, a `TypeError` otherwise. Command line: `convert
  --fold`. JavaScript: the option `fold`.
- **`russian_spans(text)`** (Python only): the sentences, and the quotes in
  a sentence, that look Russian -- at least three Cyrillic words, none of
  `ў қ ғ ҳ`, and `щ` or `ы` or two different Russian function words (28,
  `akademtranslit.russian.RUSSIAN_FUNCTION_WORDS`) -- as `(start, end)`
  pairs. A heuristic, not language identification.
- **`skip_russian`.** `convert(..., skip_russian=False)` and `to_latin(...,
  skip_russian=False)` (Python only): with `True`, when the source is
  `cyrillic` or `auto`, the passages of `russian_spans` come out byte for
  byte, as the protected spans, and do not count when `auto` reads the
  rest. From Latin it changes nothing.
- **`convert_detailed(text, source, target, *, protect, lexicon, fold,
  skip_russian)`** (Python only): `convert`, a record at a time -- each
  word, each protected span and each piece of text between them -- as
  `Word`, a named tuple `(start, end, source, result, confidence, reasons,
  alternatives)`. The results join to `convert` with the same arguments.
  `REASONS`: `lexicon`, `proper-name`, `protected`, `russian-skipped`,
  `homoglyph-folded`, `soft-sign-lost` (certain); `closing-quote`,
  `ts-split`, `siya-tsiya`, `ye-after-consonant`, `foreign-letter-c-w`
  (ambiguous, with the other forms of the result where there are some).
  `Word`, `REASONS` and `convert_detailed` are in `__all__` (43 names).
- **The official foreign names** (`evaluation/places-2026-12/`): the short
  names of the classifier of the countries of the world (State Customs
  Committee, 2016) with what 0.7.0 writes for them, and the four whose
  official Cyrillic writes `тс` or `с` where the rules write `ц`, in
  `proper-names.tsv`. `Lexicon(entries, source, prefixes, names)`;
  `tools/build_lexicon.py` step 9 writes them as `PROPER_NAMES`.
- **`evaluation/russian-2026-12/`**: 100 short sentences written for
  `russian_spans`, and `tools/evaluate_russian.py`: it finds 24 of 40
  Russian passages (18 of 30 sentences, 6 of 10 quotes in Uzbek
  sentences) and marks 1 of 60 Uzbek sentences (`музыка` with `ы`).
- **README:** "Known limitations", "Russian passages (Python only)", "See
  how sure a conversion is (Python only)".

### Changed

- **A quote that closes a word after `o` or `g`.** In Latin text, one of
  `'` `‘` `’` `ʻ` `ʼ` and the grave accent after `o`, `O`, `g` or `G` at
  the end of a word is a closing quote, not the mark of `oʻ` or `gʻ`, when
  the end of the text, a space or punctuation (not a mark) follows it and
  the word begins with one of the six after the start of the text, a space
  or an opening bracket: `'ma'no'` gives `'маъно'` (0.7.0: `'маънў`), and
  `normalize_apostrophes("‘ma’no’")` gives `‘maʼno’`. Read by `convert`
  from Latin and `auto`, `to_latin`, `to_cyrillic`, `to_ascii`,
  `normalize_apostrophes`, `validate` in the Latin orthographies,
  `migration_report` and the spelling suggestions; not by `sort_key`,
  `script_spans`, the homoglyph functions or `normalize`. `'bog''`, `Bu
  'yo'q' degani`, `(to'g'ri')`, `bog'` and `tog'.` are as before.
- **Official names before the stems and the rules.** Converting to
  Cyrillic with the table (`lexicon=True`), `Botsvana`, `Montserrat`,
  `Sent-Kits va Nevis` and `San-Tome va Prinsipi`, found whole as written
  or in capitals, their last word with Uzbek suffixes or none, are
  `Ботсвана`, `Монтсеррат`, `Сент-Китс ва Невис`, `Сан-Томе ва Принсипи`
  (0.7.0: `Боцвана`, `Монцеррат`, `Сент-Киц ва Невис`, `Сан-Томе ва
  Принципи`). `prinsipi` and `Prinsipi` alone are as before. On the
  classifier's 249 short names, `same` 221 → 225.
- **Golden diff 0.7.0 → 0.8.0: none on the 1276 inputs of 0.7.0**, in all
  30 fields; `tags` 0 / 57, `scripts` 0 / 6. 24 inputs added, c1277-c1300
  (the closing quote, the names, `fold`, Russian passages, Uzbek
  loanwords, `convert_detailed`); on them 0.8.0 differs from 0.7.0 in the
  conversions from Latin, `to_*`, `validate` in the Latin orthographies and
  `normalize_apostrophes`. Seven fields added: `convert_fold_to_*`,
  `russian_spans`, `convert_detailed_to_*`.
- `RULES_VERSION`: `uz-2026-alphabet+project-2026.12.5`.
- **CLDR data (`cldr/`):** `tools/check_cldr.py` names the closing quote
  as a reason a character transform differs; `SHA256SUMS`. The check was
  not run with the 0.8.0 golden vectors in this release (PyICU).

### Unchanged

- The rest of the conversion: every other text converts as in 0.7.0, and
  `fold=False` and `skip_russian=False`, the defaults, give it.
  `normalize`, `sort_key`, `script_spans`, `fold_homoglyphs`,
  `segments` and the tag functions are as in 0.7.0.

### JavaScript

- The closing quote, the official names (in `src/lexicon.js`, the fourth
  argument of `Lexicon`; `Lexicon.names`), and the option `fold` of
  `convert`, `toLatin` and `toCyrillic`, as in Python.
  `russian_spans`, `skip_russian` and `convert_detailed` come in 0.9.0; the
  golden test leaves out their four fields.

### Development

- `tests/test_changes_0_8_0.py` and `js/test/changes-0.8.0.test.js`, with
  the same tables but for the Python-only parts; on every golden input,
  in 12 directions and with the options, the records of
  `convert_detailed` join to `convert`; no golden input but the ones tagged
  `russian-0.8.0` has a Russian passage. `tests/test_readme.py`: the
  `rules:` line of the README is `RULES_VERSION`.
- The golden files of 0.1.1 to 0.7.0 are made again from their tags
  (`tools/golden.py --src`) with the 24 new inputs; their results on the
  1276 are unchanged. JS fixtures under their 0.8.0 names (`git mv`);
  `.gitleaks.toml` allows the trap fixture under that name.
- The 0.6.1 and 0.7.0 tests that pinned `'ma'no'` and `Botsvana` as out of
  scope, or that read "every" golden input, now say 0.8.0 or read the
  1276 of 0.7.0.

## 0.7.0 — 2026-12-14

`validate` takes `codes`, to return the findings of some codes only, and
`validate_counts` counts the findings by code. The conversion rules are
those of 0.6.1: `RULES_VERSION` is still
`uz-2026-alphabet+project-2026.12.4`.

### Added

- **`validate(..., codes=None)`.** An integrator shows the findings of
  `validate` to users as a list of mistakes, but not every code: not
  `invisible` and `decomposed`, and not `latin-1995-word` and
  `latin-2026-word` until the target orthography is chosen. `codes=None`,
  the default, returns every finding, as before; a list, tuple, set or
  frozenset of codes of `akademtranslit.checks.CODES` returns the findings
  with one of them only, in the same order; an empty one returns `[]`. The
  findings are made first and picked after, so a word still gets at most
  one finding, and a word whose finding is left out gets none in its place:
  `o'zbеk` with a Cyrillic `е` is a `mixed-script` finding, and with
  `codes=["mark-form"]` no finding at all. A code that is not in `CODES`
  (`round-trip` and `separator` are `migration_report`'s) raises
  `ValueError`, which lists the codes; one `str` (`codes="digraph"`),
  another kind of collection or a code that is not a `str` raises
  `TypeError`. Every argument is checked before the text is read.
- **`validate_counts(text, orthography, *, protect=True, lexicon=True,
  codes=None)`**: the number of findings of each code, as a dict with the
  codes that have one or more, in the order of `CODES`; `{}` for empty
  text. The arguments and the errors of `validate`.
  `validate_counts("Oʻzbekiston va Toshkent shahri", "latin_2026")` is
  `{'latin-1995-word': 1, 'digraph': 2}`. In `__all__`.
- **Command line:** `validate --codes CODES` reports only the codes it
  lists, separated by commas; with `--ignore` too, the codes of `--codes`
  that `--ignore` does not list. `validate --counts` writes `CODE: NUMBER`
  for each code with a finding instead, or one JSON object with `--json`;
  the exit code is 1 when it counts a finding. `--codes` with no code
  (`--codes ""`) is an error, exit code 2: it would check nothing and exit
  0.
- **JavaScript:** `validate(text, orthography, { codes })` and
  `validateCounts(text, orthography, { codes })`, a plain object with its
  keys in the same order. `codes` is an array or a `Set`; `null` or left
  out is every code. `RangeError` where Python raises `ValueError`.
  `index.d.ts`: `ValidateOptions`, `ValidateCounts`.

### Changed

- **CLDR data (`cldr/`): the check at 0.6.1.** `tools/check_cldr.py`, run
  on the 0.6.1 golden vectors (1276 inputs), counted the 20 new inputs as
  unexplained: a character transform reads `ʼ` and `ʻ` before a word as
  letters and each of two marks after `o` or `g` by itself. The two rules
  of 0.6.1 are now a reason of their own in every direction, and words in
  quotes are no entries of the collation word lists, as `sort_key` reads
  them without the quotes. The test files are made again under ICU 74.2
  with 0.6.1: the check passes, 15 of 15 test files; `README.md` gives the
  results at 0.6.1; `SHA256SUMS`, 27 files.

### Unchanged

- `convert`, `to_latin`, `to_cyrillic` and every other output: golden diff
  0.6.1 → 0.7.0 on the same 1276 inputs, no field changes, `tags` 0 / 57,
  `scripts` 0 / 6. `validate` without `codes` gives what it gave, so
  `migration_report` does too.
- `RULES_VERSION`: `uz-2026-alphabet+project-2026.12.4`. No release that
  leaves the output of `convert`, `to_latin` and `to_cyrillic` as it was
  changes it.

### Development

- `tests/test_changes_0_7_0.py`, `js/test/changes-0.7.0.test.js`, with the
  same tables: each code alone and several, none, the kinds of collection,
  the errors, one finding per word after the filter, and on every golden
  input `validate` without `codes` as in `golden-0.6.1.json`, the codes
  picking from its findings, and `validate_counts`. `tests/test_cli.py`:
  `--codes`, `--counts`, with `--ignore` and `--json`, and the errors.
- `js/tools/make-fixtures.py`: `validate_counts` and `validate` with
  `codes` in each orthography on every golden input (`options`, 23
  fields), and 24 calls with `codes` or of `validate_counts` (`traps`, 66
  calls). JS fixtures under their 0.7.0 names; `.gitleaks.toml` allows the
  trap fixture under that name.

## 0.6.1 — 2026-12-14

`ʼ` and `ʻ` before a word are quotes, not letters of it, and two marks after
`o` or `g` are one word. `convert`, `to_latin` and `to_cyrillic` change on
such text, so `RULES_VERSION` is `uz-2026-alphabet+project-2026.12.4`.
`normalize` is unchanged.

### Fixed

- **`ʼ` and `ʻ` around a word are quotes.** An integrator reported that a
  word in quotes written with `ʼ` (U+02BC) or `ʻ` (U+02BB), as typed or as
  a normalizer that turns `'` into `ʼ` writes it, was misread: the two are
  letters to Unicode (category Lm), so the word took them in. `ʼЕрʼ` gave
  `ʼerʼ`, `ʻТошкентʻ` gave `ʼtoshkentʼ`, `ʼYerʼ dedi` gave `Ъеръ деди` and
  `ʼjamʼʼ` gave `ъжамъъ`; now `ʼYerʼ`, `ʻToshkentʻ`, `ʼЕрʼ деди` and
  `ʼжамъʼ`. The marks before the first letter of a word (any of
  `APOSTROPHE_VARIANTS`) are not part of it and stay as they are: an Uzbek
  word does not begin with the tutuq belgisi or `ʻ`. A mark after the last
  letter still is (`jamʼ`, `boʻ`), except that where marks open the word, as
  many of the same mark at its end close it, outermost first: `ʼjamʼʼ` is
  `ʼ` + `jamʼ` + `ʼ`, while `ʼЕрʻ` and `Ерʼ` keep their last mark. Every
  function that splits text into words reads them so: `convert` in all
  directions and with `source="auto"`, `validate`, `migration_report`,
  `suggest_spelling`, `apply_spelling`, `script_spans`, `homoglyph_spans`,
  `normalize_apostrophes` (`ʼRadioʼ` stays; it gave `ʼRadioʻ`) and
  `sort_key`, which does not count the quotes (`ʼmanoʼ` sorts as `mano`).
  Sort keys stored by an earlier version differ for text with such quotes
  and for words with two marks after `o` or `g`: compute them again.
  As before: `'Yer' dedi` → `'Ер' деди`, `‘Oʻzbekiston’` → `‘Ўзбекистон’`,
  `«jamʼ»` → `«жамъ»`, and a mark with no letter after it, which is the
  tutuq belgisi on its own (`ʼ` → `ъ`, and so `ʼ2026ʼ` → `ъ2026ъ`). The rule
  looks at one word: a quote around two keeps its closing mark in the last
  (`ʼV asrʼ` → `ʼV асръ`).
- **Two marks after `o` or `g` are one word.** `moʻʼjiza` is often typed
  `mo''jiza` or `mo‘’jiza`: `oʻ` and the tutuq belgisi. The word was cut
  after the first mark: `мў'жиза`, `moʻ'jiza`, `mö'jiza`. Now the two marks
  before a letter are the turned comma and the tutuq belgisi in one word:
  `мўъжиза`, `moʻʼjiza`, `möʼjiza`, and `validate` reports the whole word.
  `normalize_apostrophes` writes them `ʻʼ`, or `''` with `style="ascii"`
  (which left `moʻʼjiza` as it was before). One mark (`maʼno`, `oʻzbek`),
  marks at the end of a word, `moʻʼjiza` itself and `мўъжиза` → `moʻjiza`
  are as before.
- **An initial capital goes on the first letter with case.** `apply_case`
  made the first character of the result a capital, though it may have no
  case: `𝐀Ş` (U+1D400 is a letter without case) gave `𝐀ş`, now `𝐀Ş`.

### Unchanged

- `normalize`: its output does not change in a patch release, so it reads
  the words as 0.6.0 did, quotes included: `normalize("ʼЕрʼ")` is still
  `er`.

### Output changes

Golden diff 0.6.0 → 0.6.1: on the 1256 inputs of 0.6.0 no field changes.
`golden/inputs.json` gains 20 inputs, c1257–c1276: the reported rows, the
edges of the rule and the two marks after `o` or `g`. On 18 of them 0.6.1
differs from 0.6.0, in the conversion fields, `to_ascii`, the Latin sort
keys, `script_spans`, `validate` and `normalize_apostrophes`; `normalize`
is the same on all 20. The golden files of 0.1.1 to 0.6.0 are made again
from their tags with the new inputs; their results on the earlier inputs
are unchanged. On the lex.uz word pairs (`tools/evaluate.py`, against
0.6.0) both directions are the same, form for form: Latin → Cyrillic
104,288 of 105,832 forms (98.54 %).

### Known

- Words written in two scripts: `IgЕ` (Latin with a Cyrillic `Е`) →
  `IgYe`; `Оʼзбек` (a Cyrillic `О`) → `Oʼzbek`.
- An ASCII closing quote after `o` or `g` reads as the turned comma:
  `'ma'no'` → `'маънў`.
- `ts` and `s` in foreign proper names become `ц`: `Botsvana` → `Боцвана`,
  and `Prinsipi` → `Принципи` through the table of stems.

### JavaScript

- The same three fixes, byte for byte with the Python library on the
  golden vectors and the fixtures.

### Development

- `tests/test_changes_0_6_1.py`, `js/test/changes-0.6.1.test.js`: the
  reported rows, the edges, every mark, the two marks after `o` or `g`,
  what stays as it was, and each function that splits words. JS fixtures
  under their 0.6.1 names: `traps` changes in j061 (marks before two of its
  words) and, by the capital rule, in j005, j028, j041 and j054 (`𝐀` and
  `𝐁` before a capital); `migration` and `options` gain the new inputs.
  `test_changes_0_3_2.py` checks that its inputs are in a row, no longer
  that they are the last.

## 0.6.0 — 2026-12-14

The tutuq belgisi now sorts after the letters in `sort_key`; the collation
proposal in `cldr/` becomes one `uz` collation. The conversion rules are
those of 0.5.1: `RULES_VERSION` is still
`uz-2026-alphabet+project-2026.12.3`.

### Changed (incompatible)

- **`sort_key`: the tutuq belgisi sorts after the last letter.** In
  `latin_1995` and `latin_2026` the tutuq belgisi `ʼ` has a weight of its
  own, `11 + 28`: after `z` in 2026 and after `ch` in 1995, where the laws on
  both Latin alphabets list it, last. Before, it was not counted, so `maʼno`
  had the key of `mano` and sorted before `mazza`; now `maʼno` sorts after
  `mazza` and before `me`. The mark is the one the library reads as the tutuq
  belgisi: `ʼ`, and any apostrophe mark inside a word that does not follow `o`
  or `g` (`maʼno`, `ma'no`, `ma’no` have one key). Letters outside the
  alphabet (`1000 + code point`) still sort after it. Unchanged: `cyrillic`;
  punctuation and quotes around a word; the turned comma of `oʻ` and `gʻ`
  (a letter of its own in `latin_1995`, read as `o` and `g` in `latin_2026`);
  the 1995 order `z oʻ gʻ sh ch`; `Isʼhoq` before `Ishonch` in 1995 (`s`
  before `sh`). Keys stored by an earlier version differ for text with the
  mark: compute them again.

### Output changes

Golden diff 0.5.1 → 0.6.0, on the same 1256 inputs: `sort_key_latin_1995`
and `sort_key_latin_2026` change on 33 inputs each, the inputs that have the
tutuq belgisi; each new key is the old one with `39` where the mark is.
The other 28 fields, `tags` and `scripts` change on no input, and
`convert`, `to_latin` and `to_cyrillic` give what they gave.

### CLDR data (`cldr/`)

- `collation/uz.xml` holds two collations in place of the two options:
  `standard`, the 2026 alphabet with the tutuq belgisi in root order (no rule
  for it) and the 1995 `oʻ` and `gʻ` (written with U+02BB, U+2018 or U+0027)
  as tertiary variants of `ö` and `ğ`, without the 1995 contractions `sh` and
  `ch`; and `traditional`, the existing CLDR rules unchanged, for data in the
  1995 orthography (`uz-u-co-trad`). The rule
  `&[last primary ignorable]<<ʼ` is gone.
- `exemplars.md`: `auxiliary` gains `{oʻ} {gʻ}`; the alternative set for the
  transition years gives way to one sentence. `README.md`: the Collation
  section.

### Documentation

- `SECURITY.md`: fixes are released for the latest release only, named
  without a version number (it still said 0.2.x).

### JavaScript

- The same change to `sortKey`, byte for byte with the Python library on the
  golden vectors and the fixtures.

### Development

- `tests/test_changes_0_6_0.py`, `js/test/changes-0.6.0.test.js`: the weight,
  the order, every form of the mark and what stays as it was;
  `test_collation.py` tests the new order where it tested that the mark was
  not counted. JS fixtures under their 0.6.0 names: `traps` changes in the
  sort keys of the five trap inputs with the mark, the others only in
  `library_version`.

## 0.5.1 — 2026-12-10

Two fixes to the terms of `Protect`. The conversion rules are those of
0.5.0: `RULES_VERSION` is still `uz-2026-alphabet+project-2026.12.3`.

### Fixed

- **A term no longer starts inside a word after `ʻ` or `ʼ`.** A term was
  found where no letter or digit was just before it. The marks are not
  letters, so the place after `oʻ`, `gʻ` or a tutuq inside a word counted
  as the start of a word: with the term `sh`, `boʻsh` → `бўsh` and `taʼsh`
  → `таъsh` (as early as 0.4.1), `qoʻshing` → `қўshинг` and `boʻshlar` →
  `бўshлар` (0.5.0, with the suffix after a term); with the term
  `zbekiston`, `Oʻzbekiston` → `Ўzbekiston`. A term now does not start
  after a letter or digit and a mark (`ʻ`, `ʼ` or another of their forms in
  `APOSTROPHE_VARIANTS`): `бўш`, `таъш`, `қўшинг`, `бўшлар`, `Ўзбекистон`.
  A mark after no letter, such as an opening quote, does not stop a term:
  `‘AslMatn’ga` and `'AslMatn'` with the term `AslMatn` are as in 0.5.0.
  The end of a term is as before; a suffix after an apostrophe
  (`AslMatn'ning`) is still not one.
- **With `case_insensitive=True`, a suffix follows a term only in its own
  case.** A term found in any case was also followed by a suffix, so with
  terms such as `PAR`, `PORT` and `START`, Uzbek words that begin with them
  were cut: `parda` → `parда`, `portda` → `portда`, `startdan` →
  `startдан`. A term in a case other than its own is now a term only as a
  whole word (`par`, `Port`, `nihss` stay as they are, as in 0.5.0), and a
  suffix follows a term only where it is written as it is given (`PARda` →
  `PARда`, `PORTga` → `PORTга`, `NIHSSga` → `NIHSSга`): `parda`, `portda`,
  `startdan` → `парда`, `портда`, `стартдан`. With `case_insensitive=False`,
  the default, nothing changes.

### Changed (incompatible)

- With `case_insensitive=True`, a term in another case followed by a
  suffix is now an Uzbek word and is converted: `Nihssga` with the term
  `NIHSS` → `Ниҳссга` (0.5.0: `Nihssга`). To keep it, name that form too:
  `terms=("NIHSS", "Nihss")`.

### Output changes

Golden diff 0.5.0 → 0.5.1, on the same 1256 inputs: no value changes; the
two files differ only in `library_version`. On the lex.uz word pairs
(`tools/evaluate.py`, against 0.5.0) both directions are the same, form for
form: neither fix touches a text converted without terms.

### JavaScript

- The same two fixes, byte for byte with the Python library on the golden
  vectors and the fixtures.

### Development

- `tests/test_changes_0_5_1.py`, `js/test/changes-0.5.1.test.js`: every row
  of the two fixes, and every form of the mark. JS fixtures: trap j061 (a
  term after a letter and a mark); j057 (terms in any case) changes with the
  second fix. The 0.5.0 tests and README example of `case_insensitive`
  have the 0.5.1 output, with a note.

## 0.5.0 — 2026-12-10

A review of the table of stems and the first parts of compound words; an
Uzbek suffix after a token that plainly ends, a term or a Roman numeral of
`I`, `V` and `X` is converted; words with a Latin letter that Uzbek does
not have (`c`, `w`, `ó`, `ı`...) are left as they are; terms in any case;
and spelling suggestions from a list of words (Python only). The library
still reads no file and imports only `re`, `unicodedata` and `warnings`.
`RULES_VERSION` is `uz-2026-alphabet+project-2026.12.3`.

### Changed (incompatible)

- **A word with a letter Uzbek does not have is no longer converted.**
  Neither Latin orthography of Uzbek has `w`, or `c` outside `ch`, or any
  Latin letter but `a`-`z`, `ğ ö ş ç` and the other forms of them the
  library accepts (o with macron or caron, s with comma below). A word with
  one -- `w`, a `c` not before `h`, `á ó ú ń ı é ü ß`... -- read as Latin,
  now comes out of `convert`, `to_latin` and `to_cyrillic` as it is, to
  every target (marks included), so one word no longer mixes two scripts:
  `Facebookda`, `Microsoft`, `WHOning`, `show`, `Chicago`, `Nókis`,
  `qońır` (were `Фаcебоокда`, `Миcрософт`, `WҲОнинг`, `шоw`, `Нóкис`,
  `қоńıр` in Cyrillic, `şow`, `Çicago` in 2026). Each part of a hyphenated
  word is a word of its own (`web-sayt` → `web-сайт`, `COVID-19ga` →
  `COVID-19га`, `Nókis-shahar` → `Nókis-шаҳар`); `ch` is Uzbek
  (`Chilonzor` → `Чилонзор`). `rules.foreign_word` is the test, and
  `rules.UZBEK_LATIN_LETTERS` the letters. `validate` is unchanged: it
  still suggests `Çicago` in 2026 text.
- **The suffix after a token that plainly ends, or after a term, is
  converted.** A token that ends in a digit or in two capitals (a capital
  after a capital or a digit) is no longer protected with the lowercase
  letters after it when they are an Uzbek suffix -- lowercase letters that
  `rules.STEM_SUFFIXES` matches whole, one or more: `SpO2da`, `SpO2dagi`,
  `SpO2i`, `ChatGPTda`, `iOSda`, `3Dda` → `SpO2да`, `SpO2даги`, `SpO2и`,
  `ChatGPTда`, `iOSда`, `3Dда`. Any other token is whole, as before:
  `eLearning`, `iBanking`, `eKundalik`, `iPhoneni`, `YouTubeda`, `PhDga`,
  `mmHgga`, `WiFida`. A term takes a suffix whatever it ends in
  (`AslMatnning` with the term `AslMatn` → `AslMatnнинг`); before, a term
  matched only a whole word. A term with its suffix wins over a token that
  is the whole word, so naming a token as a term converts its suffix:
  `mmHgga` with the term `mmHg` → `mmHgга`. `segments` shows the suffix as
  a piece of its own.

### Added

- **A review of the table** (`evaluation/lexicon-review-2026-12/review.tsv`,
  AkademTranslit's review, December 2026), the table's third source,
  applied over the other two (`tools/build_lexicon.py`, step 8): six stems
  out (`tasir` таьсир, from misspelt lex.uz pairs, which made `tasir-tusur`
  таьсир-тусур; `mamuriy` маьмурий, `taminot`, `tamirlash`, `qatiy`,
  `suniy`, from lex.uz pairs without the tutuq); two take suffixes only
  (`senti`, which began `sentimental`; `pult`, which began `pultopar`); 33
  added -- 29 loanwords with a consonant and `ye`, written as in Russian
  (`atelye` → `ателье`, `premyer` → `премьер`, `felyeton` → `фельетон`),
  and four that keep a shorter stem out of a longer word (`sinklin`,
  `sinkret`, `sinkop`, `konkistador`: `sinkretik` → `синкретик`,
  `konkistadorlar` → `конкистадорлар`). The table has 1,082 stems;
  `Lexicon.source` is `lexuz-core-2026-12-06+medical-2026-12+review-2026-12`.
- **The first parts of compound words** (`prefixes.tsv` there): 49, such as
  `foto`, `kino`, `avto`, `aero`, `tele`, `ultra`. A word that begins with
  one, where no longer stem of the table begins it and the rest (four
  letters or more) begins with a stem of the table, is the part and then the
  rest as the table writes it: `fotoobyektiv` → `фотообъектив`,
  `kinopremyera` → `кинопремьера`, `avtoinspeksiya` → `автоинспекция`,
  `aerostansiya` → `аэростанция`, `ultrafiltr` → `ультрафильтр`. `telefon`,
  `geolog`, `avtomobil`, `transport` are as before. `Lexicon(entries,
  source, prefixes=())` takes them; the built-in table has the 49, a
  `Lexicon` of your own none.
- **A Roman numeral before a suffix.** A numeral of two letters or more of
  `I`, `V` and `X` only (up to 39, `XXXIX`: stages, centuries, chapters)
  followed in the same word by a suffix stays Latin in Cyrillic, and the
  suffix is converted: `IIIda` → `IIIда`, `IVga` → `IVга`, `XIXda` →
  `XIXда`, `XXIda` → `XXIда` (were `ИИИда` …). With `L`, `C`, `D` or `M`
  the word is more often an Uzbek abbreviation and is converted as before
  (`DXXga` → `ДХХга`, `MIXda` → `МИХда`, `LIda` → `ЛИда`; with `c`, as
  above, `CDda` stays). `XIXasrda`, `IIa` and one letter (`Ida`) are words
  as before.
- **`Protect(..., case_insensitive=False)`.** With `True` the terms match
  in any case, as `re.IGNORECASE` matches, and are kept as written:
  `nihss`, `Nihssga` with the term `NIHSS` → `nihss`, `Nihssга`. `repr`,
  `==`, `hash` and pickling take it; a `Protect` pickled by 0.4.1 loads.
- **Spelling suggestions (Python only)**, `akademtranslit.spelling`, also
  exported from the package: `WordList` (from strings, or from the lines
  of a file you have opened, `WordList.from_file(fp)`; `|`, `union`,
  `len`, `in`, `known`), `suggest_spelling(text, words, *, protect=True,
  tutuq_min_length=5)` and `apply_spelling(...)`, with `Suggestion` and
  `Change`, immutable records (`==`, `hash`, `repr`, pickling as a frozen
  dataclass has them). Three fixes, one or two to a word: `ye` (`patsient` →
  `patsiyent`), `ts` (`nitrogliserin` → `nitroglitserin`) and `tutuq`
  (`taqib` → `taʼqib`, in words of five letters or more), suggested where
  the list knows the result and each fix is inside the word of the list,
  not its suffixes (`statusi` is not `statutsi`). A word with a letter
  Uzbek does not have is not checked. The library ships no list. A known
  limit: `tamga` (for `tamgʻa`) gets `taʼmga` when the list has `taʼm`.

### Privacy

Unchanged. The library reads and writes no files and imports only `re`,
`unicodedata` and `warnings`: `WordList.from_file` takes a file the caller
has opened (`with open("sozlar.txt", encoding="utf-8") as f:
WordList.from_file(f)`), or any lines, and `Suggestion` and `Change` are
not dataclasses. `PRIVACY.md` and `tests/test_privacy.py` are those of
0.4.1.

### Measured

On the lex.uz word pairs (`tools/evaluate.py`, against 0.4.1), Latin →
Cyrillic is right for 104,288 of 105,832 forms (98.54 %; 0.4.1: 98.52 %)
and 99.677 % of occurrences, as in 0.4.1: 30 forms (151 occurrences) are
now right, and 10 (201) now differ from lex.uz -- seven are lex.uz's own
spellings without the tutuq that the review takes out (`tamirlash`
таьмирлаш, 144), three are written two ways by lex.uz (`kontrsiklik`,
`neoadyuvant`, `polisulfidlar`). On the stems held out of a table made
without them: 96.35 % → 96.37 % of forms. Cyrillic → Latin is the same,
form for form. Words with `c` or `w` change two lex.uz forms, `kyc` and
`face-id` (6 occurrences), which were wrong before and still differ from
lex.uz; no lex.uz form has another Latin letter that Uzbek does not have.
On the headwords of a spelling dictionary (86,908 words), 151 change with
the table, the same 151 as the review expected, and 51 have `c` or `w`;
none has another such letter, and neither has a list of 10,980 personal
names or of 3,033 place names. No word of the Cyrillic output has both a
Latin and a Cyrillic letter (0.4.1: 51 in the dictionary).

### Output changes

Golden diff 0.4.1 → 0.5.0, on the same 1256 inputs: `to_cyrillic` 6,
`convert` from `latin_1995` and from `latin_2026` to Cyrillic 6 each, on 6
inputs: `premyer` → `премьер` (the review); `XIXda` → `XIXда` (a Roman
numeral before a suffix); and `Nókis`, `áke`, `úy`, `qońır`, left as they
are (were `Нóкис`, `áке`, `úй`, `қоńıр`). The suffixes after tokens and
terms, words with `c` or `w` and `case_insensitive` change no golden value;
every other field is unchanged.

### JavaScript

- The port has the same rules, the same table and prefixes
  (`new Lexicon(entries, source, prefixes)`), and `new Protect({ ...,
  caseInsensitive })`, byte for byte on the golden vectors and the
  fixtures. It has no spelling functions.

### Development

- `tools/build_lexicon.py`: step 8, the review; the prefixes written into
  both table files; `--report` shows both. `tools/evaluate.py` builds its
  tables with the review and measures them with the prefixes.
- `tests/test_changes_0_5_0.py`, `js/test/changes-0.5.0.test.js`,
  `tests/test_spelling.py`. JS fixtures: traps j053-j060, terms in any case
  on every golden input. Tests that had `ChatGPTda`, `SpO2ni` and `XIXda` as
  one piece or one word now have the 0.5.0 output, with a note.
- JS: the Latin letter ranges are in `unicode.js` (still exported from
  `detection.js`), so that `rules.js` reads them without a cycle of imports.

## 0.4.1 — 2026-12-09

### Fixed

Three rules, two small additions and a second source for the table of
stems. They change the output of `convert` and `to_cyrillic` to Cyrillic,
`validate`'s suggestion for a Latin word in Cyrillic text, and `segments`
on a domain ending in `.int`; Cyrillic → Latin and Latin → Latin are
unchanged. `RULES_VERSION` is `uz-2026-alphabet+project-2026.12.2`.

- **`t` before `-simon` and `-siz`.** `ts` is `т` + `с` where a stem ending
  in `t` meets `-simon` (-like), which 0.4.0 did not know, or `-siz` (-less)
  with more suffixes after it: the suffixes of a noun, each in its place
  (`-lik` or the plural, a possessive, a case, a particle), or a verb made
  with `-lan` or `-lash` and its suffixes. `otsimon` → `отсимон`,
  `qurtsimon` → `қуртсимон`, `toʻqimatsimon` → `тўқиматсимон`,
  `rahatsizlantiradi` → `раҳатсизлантиради`, `harakatsizliklari` →
  `ҳаракатсизликлари` (were `оцимон` … `ҳаракацизликлари`). `ц` stays:
  `ratsion`, `operatsiya`, `meditsina`, `natsizm`, `pretsizion`; and
  `funksiya`, `aksiya`, `stansiya` from the table.
- **A stem of the table and its form without suffixes.** The table had
  `aksenti` (`акценти`), which lex.uz has, but not `aksent`, so `aksent`
  was `аксент`. An entry that is a shorter stem and suffixes now gives way
  to the shorter stem, when that stem passes the same checks and changes
  no word the table wrote right: `aksent` → `акцент`, `kultura` →
  `культура`, `distansiya` → `дистанция`. 121 shorter stems take the place
  of 135 entries; 19 entries stay, because their shorter stem would change
  a word (`ats` would make `atseton` `атсетон`).
- **One Roman numeral before five more words.** `tip`, `trimestr`, `davr`,
  `faza` and `juft` make one `I`, `V` or `X` before them a numeral, as the
  other words of the list do: `I tip` → `I тип`, `V juft` → `V жуфт`,
  `I trimestr` → `I триместр`, `I tipdagi` → `I типдаги` (were `И тип` …).
- **`.int`.** A bare domain may end in `.int`: `who.int`,
  `who.int/news/...` are protected. Words with `int` (`integral`,
  `internet`) are converted as before.
- **Medical stems.** The table has a second source,
  `evaluation/medical-2026-12/`: 80 medical stems from the AkademTech
  medical terms list, December 2026. A row makes an entry when its Latin is
  the 1995 spelling of its Cyrillic, the rules and the table from lex.uz
  write it otherwise, and it changes no word of lex.uz of another stem that
  the rules get right, taking suffixes only if it must: 14 entries,
  `konsult` → `консульт`, `ultra` → `ультра`, `sirkul` → `циркул`,
  `moʻjiza` → `мўъжиза`, `alsgeymer` → `альцгеймер`, `puls` → `пульс`
  (`pulsiz` stays `пулсиз`) and others. Three rows are not the 1995
  spelling and make no entry (`patsient`: `patsiyent`). The table has
  1,055 stems; `Lexicon.source` of the built-in table is
  `lexuz-core-2026-12-06+medical-2026-12`.

Measured on the lex.uz word pairs (`tools/evaluate.py`, against 0.4.0),
Latin → Cyrillic is right for 98.52 % of 105,832 word forms and 99.677 % of
their occurrences (0.4.0: 98.48 %, 99.673 %): 56 forms (1,470 occurrences)
are now right and 7 (106 occurrences) now wrong -- lex.uz's less common
spellings of medical stems, such as `серебрал` (49, against `церебрал`
249). On 20 % of the stems held out of a table made without them, it goes
from 96.03 % to 96.35 % of forms. Cyrillic → Latin is unchanged (99.65 %,
99.744 %).

### Output changes

Golden diff 0.4.0 → 0.4.1, on the same 1256 inputs: `to_cyrillic` 4,
`convert` from `latin_1995` and from `latin_2026` to Cyrillic 4 each, and
`validate_cyrillic` 1, on 4 inputs: `rahatsizlantiradi` (`-siz`) and the
medical stems `puls`, `pulsi` and `moʻjiza` (`пульс`, `пульси`,
`мўъжиза`). The shorter stems, the Roman numerals and `.int` change no
golden input. Every other field is unchanged.

### Data

- `evaluation/medical-2026-12/stems.tsv`: the medical stems, with their
  Cyrillic and whether AkademTech reviewed them (`confirmed`) or they come
  from the list (`listed`). It is in the sdist.
- `cldr/`: the check and its test files brought up to 0.4.1 (one more 2026
  input read with т + с; the Cyrillic collation list has 599 words).

### JavaScript

- The port has the same rules and the same table, byte for byte on the
  golden vectors.

### Development

- `tools/build_lexicon.py` has two more steps: a shorter stem in place of
  the entries that are it and suffixes (6), and the medical stems (7);
  `--report` lists what each made. `tools/evaluate.py` builds its tables
  with the medical stems.
- `tests/test_changes_0_4_1.py`, `js/test/changes-0.4.1.test.js`,
  `tests/test_medical_stems.py` (every medical stem that is the 1995
  spelling). The kept 0.3.0 expression of a bare domain in the
  differential tests of 0.3.1 has the ending `int` too.

## 0.4.0 — 2026-12-07

### Changed

Latin is written in Cyrillic with a table of stems, and two spellings follow
the official spelling dictionary. The table changes the output of `convert`
and `to_cyrillic` to Cyrillic, and `validate`'s suggestion for a Latin word
in Cyrillic text; the two spellings change `convert` in both directions, and
so `to_latin`, `to_cyrillic` and `to_ascii`. `RULES_VERSION` is
`uz-2026-alphabet+project-2026.12`.

- **The table of stems.** The 1995 Latin alphabet has no letter for `ц`
  after a consonant, for `ъ` and `ь`, or for `э` inside a word, so the
  rules cannot tell `rekonstruksiya`, `obyekt`, `avtomobil` from words
  without them. To Cyrillic, `convert` and `to_cyrillic` now also use a
  table of 1,066 stems made from the words lex.uz writes in both scripts:
  `rekonstruksiya` → `реконструкция`, `obyektlari` → `объектлари`,
  `avtomobil` → `автомобиль`, `kompyuterlar` → `компьютерлар` (were
  `реконструксия`, `обектлари`, `автомобил`, `компютерлар`), while
  `avtomobillar` stays `автомобиллар`, as lex.uz writes it. The longest stem a word
  begins with is written as the table has it, alone or before a suffix,
  and the rest by the rules; the case is the word's. A stem goes in when at
  least 90 % of its occurrences in lex.uz agree on it, in at least 3
  documents, and when it changes no word of another stem that the rules get
  right; eleven stems take suffixes only for that reason (`sex` → `цех`,
  `sexlar` → `цехлар`, `sexrli` → `сехрли`). Abbreviations make no entry
  but count in the vote. Stems lex.uz is not sure of stay as the rules
  write them: `neft` → `нефт` (нефть 3,014, нефт 476), `mat` → `мат`
  (235, against мать 5).
- New keyword argument `lexicon` of `convert`, `to_cyrillic` and
  `validate`: `True` (the default) uses the table, `False` gives the rules
  alone. The command-line tool has `--no-lexicon` for `convert` and
  `validate`. The table does not touch Cyrillic → Latin or Latin → Latin.
- **`е-` (electronic).** A lone `е` before a hyphen and a letter is the `e`
  of `e-ilova`, in both directions: `е-илова` → `e-ilova` (was
  `ye-ilova`), `e-imzo` → `е-имзо` (was `э-имзо`), as the «Oʻzbek tilining
  katta imlo lugʻati» writes `e-imzo`, `e-meyl`, `e-xat`. An `e` with no
  hyphen after it and `ye-` are unchanged.
- **The possessive of `mavqe`.** The dictionary adds the third-person
  possessive to `parvo`, `avzo`, `obroʻ` and `mavqe` as `-yi`; Cyrillic
  writes it with `й` except in мавқеи. A word that begins with мавқеи is
  now `mavqeyi` (мавқеини → `mavqeyini`, was `mavqeini`), and `mavqeyi` is
  мавқеи (was мавқейи). мавқе and мавқени are unchanged; парвойи, авзойи
  and обрўйи needed no change.
- `normalize` and `rules.cyrillic_word_to_latin_1995` keep their output.

Measured on the lex.uz word pairs (`tools/evaluate.py`), Latin → Cyrillic is
right for 98.48 % of 105,832 word forms and 99.673 % of their occurrences
(0.3.2: 95.75 %, 98.665 %), and Cyrillic → Latin for 99.65 % and 99.744 %
(99.64 %, 99.741 %). On 20 % of the stems held out of a table made without
them, Latin → Cyrillic goes from 95.75 % to 96.03 % of forms, and no form
that the rules got right comes out wrong. On the whole data 98 forms (1,391
occurrences) that the rules got right do: the less common spelling of a
stem in the table, such as автомобил (371 times, against автомобиль 16,367).
With the table, a Cyrillic word whose stem is in it comes back from Latin as
lex.uz writes it most often (`мебел` → `mebel` → `мебель`). See the README.

### Output changes

Golden diff 0.3.2 → 0.4.0, on the same 1256 inputs: `to_cyrillic` 23,
`convert` from `latin_1995` and from `latin_2026` to Cyrillic 23 each, and
`validate_cyrillic` 2. All of them are the table's, on 23 inputs: `pyesa`,
`sirk`, `konsert`, `kompyuter`, `albom`, `funksiya`, `aksiya`, `stansiya`,
`kalsiy`, `mmol`, `reaksiya`, `sistit`, `sikl`, `sitologiya`, `albumin`,
`sitologiyasi`, `subyektiv`, `podyezd`, `obyekt`, `inyeksiya`, `moʻtabar`,
`moʻtadil` and `I Xalqaro ilmiy-amaliy konferensiya` (`пьеса`, `цирк`,
`концерт` ... `конференция`). The `е-` and `mavqe` rules change no golden
input. Every other field, `normalize` among them, is unchanged.

### Data

- `evaluation/lexuz-2026-12/`: 105,832 Cyrillic and 1995 Latin word forms
  from lex.uz, with occurrences and documents, from which the table is made
  and on which the library is measured. `evaluation/official/`: 36 words and
  whether the official spelling dictionaries have them as headwords.
- `cldr/proposed/uz_Cyrl-uz_Latn.xml`: the existing CLDR `uz_Cyrl-uz_Latn`
  transform (1995 orthography) with six defects fixed and nothing else
  changed, with test data and a check, for a CLDR ticket.
- `cldr/tools/check_cldr.py` compares with the rules alone
  (`lexicon=False`), as a transform has no word list; its docstring and
  `cldr/README.md` say so, and the README's check installs 0.4.0.

### JavaScript

- The port has the two rules and the table. The table is a module of its
  own, `akademtranslit/lexicon` (`js/src/lexicon.js`), which `index.js`
  does not import; `convert`, `toCyrillic` and `validate` take it as
  `options.lexicon`. With it, the output is the Python library's default
  byte for byte (the golden test runs with it); without it, Python's
  `lexicon=False` (the `options` fixture has those fields).

### Development

- `tools/build_lexicon.py` makes the table, `src/akademtranslit/lexicon_data.py`
  and `js/src/lexicon.js`, from the lex.uz data; `--check` runs in CI.
  `tools/evaluate.py` measures both directions, on the whole data and on
  held-out stems.
- `tests/test_changes_0_4_0.py`, `js/test/changes-0.4.0.test.js`,
  `tests/test_lexicon.py`, `js/test/lexicon.test.js` and
  `tests/test_official_spellings.py` pin the changes. Tests that state what
  the rules alone cannot restore say `lexicon=False`. The JS fixtures are
  named for 0.4.0; `.gitleaks.toml` names the renamed trap fixture.

## 0.3.2 — 2026-11-26

### Changed

The output of `convert`, `to_latin` and `to_cyrillic` changes in four rules,
and `to_ascii` writes U+2011 as a hyphen. `RULES_VERSION` is `uz-2026-alphabet+project-2026.11.2`: the release that
changes the output is the second in November 2026, and from now on such a
release adds its number in the month.

- Roman numerals stay Latin in Cyrillic: converting `latin_1995` or
  `latin_2026` to Cyrillic keeps a word that is a well-formed Roman numeral
  in capitals, `XIX asr` → `XIX аср`, `IV bob` → `IV боб` (were `ХИХ аср`,
  `ИВ боб`). Two letters or more are a numeral wherever they stand. One
  `L`, `C`, `D` or `M` is a letter wherever it stands, as before:
  `D guruhida` → `Д гуруҳида`, `M harfi` → `М ҳарфи`. One `I`, `V` or `X`
  is most often the letter itself, so it is a numeral only in context:
  - before a word that begins with `asr`, `ming`, `bob`, `qism`, `jild`,
    `tom`, `sinf`, `kurs`, `boʻlim`, `guruh`, `chorak`, `bosqich`,
    `daraja`, `toifa`, `qurultoy`, `syezd`, `sessiya`, `chaqiriq`,
    `jahon`, `kvartal`, `semestr`, `smena`, `kitob`, `kategoriya`,
    `oʻrin`, `yarim`, `yarmi`, `xalqaro`, `respublika`, `konferensiya`,
    `kongress`, `anjuman` or `simpozium` (or the 2026 form of one:
    `bölim`, `çorak`, `bosqiç`, `çaqiriq`, `örin`), after one space,
    U+00A0, `-` or U+2011: `V asr` → `V аср`, `V-asr` → `V-аср`,
    `I jahon urushi` → `I жаҳон уруши`, `I Xalqaro ilmiy-amaliy
    konferensiya` → `I Халқаро илмий-амалий конференсия`;
  - after a word of two letters or more that begins with a capital, with
    one space or U+00A0 between and no full stop after: `Pyotr I` →
    `Пётр I`, `Nikolay I` → `Николай I`;
  - in a series with a numeral: two numerals or more linked by a hyphen or
    dash (U+002D, U+2010 to U+2014) with no space around it or with one
    space on each side, by a comma and one space, or by `va` or `yoki`,
    in any case, with one space on each side, of which one is a numeral
    on its own: `V–VI asrlar` → `V–VI асрлар`, `V – VI asrlar` →
    `V – VI асрлар`, `I, II va III boblar` → `I, II ва III боблар`,
    `I va II jahon urushlari` → `I ва II жаҳон урушлари`,
    `I VA II JAHON URUSHLARI` → `I ВА II ЖАҲОН УРУШЛАРИ` (were `В аср`,
    `И жаҳон уруши`, `Пётр И`, `В–ВИ асрлар`, `И, ИИ ва ИИИ боблар`). A
    dash before a word that is not a numeral links nothing:
    `X – nomaʼlum, V – tezlik` → `Х – номаълум, В – тезлик`.

  Before a word that begins with `harf` or `tovush` it is a letter even
  so, and after a series every member of one letter is a letter, while
  those of two letters or more stay numerals: `V harfi` → `В ҳарфи`,
  `Lotin V harfi` → `Лотин В ҳарфи`, `Ushbu V va X harflari` →
  `Ушбу В ва Х ҳарфлари`, `V, X va XV harflari` → `В, Х ва XV ҳарфлари`.
  Otherwise it is a letter, as before: `V` → `В`, `V va X` → `В ва Х`,
  `I. Boʻriyev` → `И. Бўриев`. Known limits: `Pyotr I.` and `Karl V.` at
  the end of a sentence are read as initials; any capitalised word before
  one letter makes it a numeral, the first of a sentence too,
  `Variant V` → `Вариант V`; a ruler's numeral linked by a comma to a
  letter before `harf` is read as a letter, `Nikolay I, V harfi` →
  `Николай И, В ҳарфи`; in a list numbered with a spaced dash one letter
  is a letter, `I – kirish, II – asosiy qism` →
  `И – кириш, II – асосий қисм`: with no numeral after the dash, one
  letter cannot be told from a numeral, `X – nomaʼlum, V – tezlik` →
  `Х – номаълум, В – тезлик`.
- Dates: Cyrillic writes no hyphen after the number of a year or of a day of
  the month, as the 1956 spelling rules do, and Latin writes one:
  `1991-yilning 1-sentabri` → `1991 йилнинг 1 сентябри`,
  `1956 йил 22 сентябрь` → `1956-yil 22-sentabr` (were
  `1991-йилнинг 1-сентабри`, `1956 yil 22 sentyabr`). The separator changes
  only when the date changes script: the word after the number was read in
  Latin and the target is Cyrillic, or the other way round. Within one
  script — `latin_1995` ↔ `latin_2026`, or an orthography to itself — it is
  the author's and stays: `2026 yil` stays `2026 yil`, `1991-йил` stays
  `1991-йил`. With `source="auto"` each date goes by the script its word is
  read in. A year is three or four digits and a word in `йил…` to Cyrillic,
  1000 to 2099 and a word in `yil…` to Latin; a day is 1 to 31 and a month
  name. U+2011 NON-BREAKING HYPHEN and U+00A0 NO-BREAK SPACE take each
  other's place. Other ordinals keep the hyphen (`5-sinf`, `60-yillar`).
- Month names: Cyrillic `сентябр` and `октябр` are `sentabr` and `oktabr`,
  with any suffix: `Сентябрь` → `Sentabr`, `октябрнинг` → `oktabrning` (were
  `Sentyabr`, `oktyabrning`). From Latin, `sentabr` and `oktabr` are
  `сентябр` and `октябр`, and a month name standing alone gets its `ь`:
  `iyun` → `июнь`, `sentabr` → `сентябрь` (were `июн`, `сентабр`).
- A word-final `ц` is `s` from Cyrillic to Latin, and so is a `ц` followed
  by Uzbek suffixes only: `марганец` → `marganes`, `шприц` → `shpris`,
  `ненецлар` → `neneslar`, `шприцни` → `shprisni` (were `marganets`,
  `shprits`, `nenetslar`, `shpritsni`). Surnames too: `Кац` → `Kas`, `Швец`
  → `Şves`. Latin to Cyrillic does not change: `marganes` → `марганес`.
- `to_ascii` writes U+2011 NON-BREAKING HYPHEN as `-`. It removed it before,
  with the other characters that are not ASCII, so a date that Latin writes
  with it ran together: `1956` U+00A0 `йил 22` U+00A0 `сентябрь` →
  `1956-yil 22-sentabr` (was `1956yil 22sentabr`). U+00A0 is a space, as
  before.

`to_ascii`, `migration_report` and the suggestions of `validate` follow
`convert`. `migration_report` converts within the Latin script, so it keeps
a date's separator, as `validate` does. `normalize` does not
change, as in every patch release: it reads
`марганец` and `сентябрь` as before (`marganets`, `sentyabr`), so their
keys are not the keys of the new Latin spellings. The same holds for
`rules.cyrillic_word_to_latin_1995`, which code outside the library builds
keys with; `convert` reads Cyrillic with the new
`rules.convert_cyrillic_word`.

### Output changes

Golden diff 0.3.1 → 0.3.2, on 1256 inputs (68 added in 0.3.2):
`to_cyrillic` 36, `to_latin_1995` 11, `to_latin_2026` 11, `to_ascii` 12,
`validate_latin_1995` 9, `validate_latin_2026` 9, and `convert` from
Cyrillic to `latin_1995` and `latin_2026` 14 each and from `latin_1995`
and `latin_2026` to Cyrillic 43 each. `convert` within one script —
Cyrillic to Cyrillic and among the Latin orthographies — changes nothing.
On the 1188 inputs that 0.3.1 had, 6 change, each only where it changes
script:

- Roman numerals: 2 — `XXI asr` and `XXI аср`, in the Cyrillic fields;
- dates: 3 — `ilmiy jurnal 2026 yil 12 son` read as Cyrillic and
  converted to Latin, `Ilmiy jurnal, 2026-yil, 12-son` converted to
  Cyrillic, and `Тошкент давлат университети, 2026-йил` read as Latin and
  converted to Cyrillic;
- month names: 1 — `iyun`;
- word-final `ц`: none.

The 68 new inputs cover each rule and its limits; 48 of them convert
differently from 0.3.1. `normalize`, the `sort_key` fields,
`normalize_apostrophes`, `segments`, `script_spans`, `fold_homoglyphs` and
the other fields are unchanged. The golden files of 0.1.1, 0.2.0, 0.3.0 and
0.3.1 are made again from their tags with the new inputs; their results on
the earlier inputs are unchanged.

### Documentation

- README and `cldr/README.md`: IANA added the variant subtags `1995` and
  `2026` to the Language Subtag Registry on 18 November 2026. Tags that use
  them are valid BCP 47.
- `CONTRIBUTING.md`: contributions are accepted under the MIT license, the
  project's license.
- README: dates and month names, Roman numerals, the `ц` rule as a table,
  the rules version with a number in the month, their known limits, and
  that `normalize` keeps its key. `docs/architecture.md`: where the rules
  for whole words and the date step run.

### Development

- The JavaScript port's Unicode fixture records only the minor version of
  the Python that made it (`3.12`, not `3.12.13`). CI checks the fixtures on
  any Python 3.12.x.
- `tests/test_changes_0_3_2.py` and `js/test/changes-0.3.2.test.js` pin the
  four rules and `to_ascii`'s U+2011; `js/test/readme.test.js` runs the
  README's JavaScript examples. The JS fixtures are named for 0.3.2 and
  have six more trap inputs, for the new rules; `.gitleaks.toml` names the
  renamed trap fixture.

## 0.3.1 — 2026-11-18

### Fixed

- Protected spans: a URL, a DOI or a file path followed by a very long run of
  closing brackets took time quadratic in the run (the known issue of 0.3.0).
  It now takes linear time. The output is unchanged.
- Protected spans: `%` followed by a very long run of zeros (`%000…0!`) took
  time quadratic in the run. It now takes linear time. The output is
  unchanged.
- Protected spans: a very long run of dot-separated labels with no ending of
  a bare domain (`a.a.a…`) took time quadratic in the run. It now takes
  linear time. The output is unchanged.
- Protected spans: a very long word of letters joined by apostrophes
  (`a'a'a'…`) took time quadratic in its length. It now takes linear time.
  The output is unchanged.

### Added

- `js/`: the JavaScript port (ES modules, no dependencies, Node and
  browsers). It reproduces the golden vectors byte for byte. It is not on
  npm.

### Release

- The GitHub release also has `SHA256SUMS-dist`, the SHA-256 of the wheel and
  the sdist; `SHA256SUMS` keeps the hashes of the golden files.
- The wheel is built with `SOURCE_DATE_EPOCH` set to the time of the tagged
  commit, so that it can be built again from the tag; the README says how.

## 0.3.0 — 2026-11-18

### Added

- Language tags: every `source`, `target`, `variant` and `orthography`
  argument also takes a BCP 47 tag (`uz-Cyrl`, `uz-Latn-1995`,
  `uz-Latn-2026`, `uz-1995`, `uz-2026`). `script_for_tag()` and
  `tag_for_script()` convert between tags and orthography names. `uz-Latn` and
  `uz` without a variant are read as the 1995 orthography with a
  `FutureWarning`: from 1.0.0 they will mean the 2026 one.
- `RULES_VERSION`: which rules the conversion functions follow.
- Golden vectors, schema 2: `convert` for all nine source and target pairs,
  `fold_cyrillic`, `is_cyrillic`, the tag functions on
  `golden/tag-inputs.json`, and the rules version.
- Protected spans: `convert`, `to_latin` and `to_cyrillic` leave URLs,
  e-mail addresses, DOIs, ICU and printf placeholders, HTML and XML markup,
  file paths, mixed-case and alphanumeric tokens (`pH`, `SpO2`, `iPhone`) and
  caller-given terms unchanged, byte for byte. `Protect` sets which;
  `protect=False` turns it off. `segments()` shows how a text is split.
- `to_ascii()`: ASCII for names and logins (`Çölpon`, `Чўлпон` → `Cholpon`), a
  project scheme with a frozen table.
- `normalize_apostrophes(..., strip_invisible=True)` removes default-ignorable
  characters (zero-width space, soft hyphen, BOM, …);
  `strip_stress=True` removes the combining acute accent used as a stress mark.
- `script_spans()`: the words of a text and the orthography each one shows
  (`cyrillic`, `latin_2026`, `latin_1995`, `latin`, or `mixed` for a word
  with letters from both alphabets). `fold_homoglyphs()` writes such a word in
  the alphabet most of its letters are in, by the look-alike pairs of
  `HOMOGLYPHS` (from the Unicode confusables), and leaves a word alone when a
  letter has no look-alike; `homoglyph_spans()` says which words it changes.
- `ș` (s with comma below, U+0219, the Romanian letter that looks like `ş`) is
  an input form of `ş`, as o with macron and o with caron are of `ö`:
  `detect_script` counts it as a 2026 letter, conversion reads it as `ş`, and
  `normalize` and `sort_key` read it as `ş`.
- `validate(text, orthography)`: what in a text does not belong to the
  orthography it is meant to be in, as `(start, end, code, suggestion)`:
  invisible characters, decomposed letters, words with letters from both
  alphabets, words that show another orthography, look-alike letters, other
  forms of `ö` and `ş`, `sh` and `ch` in 2026 text, and other forms of the
  two marks. Eleven codes; protected spans are not checked.
- `migration_report(text)`: what converting a 1995 text to the 2026
  orthography does to it: the words, how many change, the protected spans,
  whether the result comes back, the rules version, the result, and the
  words to check (`validate` in 1995, `round-trip` and `separator`).
- A command-line tool, `akademtranslit` (and `python -m akademtranslit`):
  `convert`, `validate`, `report` and `normalize`. It reads one file or
  standard input as UTF-8, writes to standard output, keeps line ends, writes
  no file, and exits with 1 when `validate` or `report` finds something and 2
  on an error. The library does not import it.

### Fixed

- `detect_script` did not recognise capital `Ǒ` (U+01D1) as a 2026 letter.
- `ō` and `ǒ` came out unchanged when the input was already in the 2026
  orthography: `to_latin("ōrdak")` gave `ōrdak`; it now gives `ördak`.
- The `convert` docstring said DOIs pass through untouched; in 0.2.0 they
  did not. Now they do, as protected spans (see Added).
- Latin to Cyrillic: `e` after a vowel is `э`: `aeroport` → `аэропорт`,
  `poeziya` → `поэзия` (were `аеропорт`, `поезия`). Before `v` it stays `е`:
  `Aliev` → `Алиев`.
- Cyrillic to Latin: `ь` before `о` is `y`: `бульон` → `bulyon` (was `bulon`).
- `ō` and `ǒ` in a Latin word inside Cyrillic text are read as `ö` when the
  text is converted to the 2026 orthography: `to_latin("Тошкент ōrdak")` gives
  `Toşkent ördak`.
- A letter typed as a base letter and a combining mark was not converted:
  `O` + U+0308 + `zbekiston` gave Cyrillic O (U+041E) + U+0308 + `збекистон`
  in Cyrillic, not `Ўзбекистон`, and `detect_script` did not read it as 2026.
  `convert`, `to_latin` and `to_cyrillic` now compose the text outside
  protected spans (NFC) before converting it, so their output is in NFC
  there; `detect_script` reads the text in NFC. Protected spans still come out
  byte for byte.

### Changed

- Cyrillic is U+0400–U+052F in every function. `is_cyrillic`, and through it
  `detect_script` and `normalize`, used U+0400–U+04FF, so a letter from the
  Cyrillic Supplement block now counts as Cyrillic there too.
- The library imports `warnings`, for the `FutureWarning` above, besides `re`
  and `unicodedata`.
- `normalize` gives a different key for words with `ьо` (`бульон`: `bulon` →
  `bulyon`, now the same key as Latin `bulyon`) and for words with a letter
  from U+0500–U+052F inside (`тош` + U+0501 + `кент`: `tosh kent` →
  `toshkent`). Rebuild search keys made with 0.2.0 for such words.
- Case is kept per letter unit, not re-applied to the whole word: `MChJ` →
  `MÇJ`, `AQSh` → `АҚШ`, `ToshDU` → `ToşDU`, `pH` and `McDonald` stay as they
  are (were `Mçj`, `Ақш`, `Toşdu`, `ph`, `Mcdonald`). A word with irregular
  case keeps it: `OʻzBEKISTON` → `ÖzBEKISTON`.
- An abbreviation keeps its case before a suffix: a word is also split where
  two or more capitals are followed by a lowercase letter, and each unit is
  cased by its own letters. `AQShda` → `AQŞda`, `MChJning` → `МЧЖнинг`,
  `ToshDUga` → `ToşDUga`, `TerSh` → `TerŞ` (were `Aqşda`, `Мчжнинг`,
  `Toşduga`, `Terş`). An Uzbek abbreviation with a suffix is not a token
  (`ToshDUga`, `SamDUda`); `ChatGPTda` is.
- With `source="auto"` each word is read in its own orthography: a Latin word
  in Cyrillic text is converted when it shows its orthography (`ŞAHAR`,
  `oʻrdak`), and a 1995 text with a foreign `ö` or `ō` stays 1995.
  `detect_script` is unchanged.

### Output changes

Golden diff 0.2.0 → 0.3.0, on 1188 inputs (67 added in 0.3.0):
`detect_script` 5, `normalize` 7, `sort_key_latin_2026` 1, `to_cyrillic` 64,
`to_latin_1995` 38, `to_latin_2026` 52. `detect_script` changes on capital o
with caron (2), on `ș` (1) and on decomposed letters (2), `normalize` on `ьо`
(6) and on `ș` (1), and `sort_key_latin_2026` on `ș` (1). Of the last three:

- the rule changes under Fixed: 11, 8 and 16;
- protected spans: 32, 11 and 19 — 13, 6 and 6 on inputs that 0.2.0 already
  had (the tokens `McDonald`, `ToshKent`, `tOSHKENT`, `SpO2`, `pH`, `B12` and
  `PaCO2`, two DOIs, two URLs, three e-mail addresses) and 19, 5 and 13 on the
  28 inputs added for them;
- case per letter unit: 3 in each (`OʻzBEKISTON`, `«AKADEMTECH» MChJ`,
  `AQSh va BMT`);
- the 8 inputs added for case units, numbers with a suffix and Uzbek
  abbreviations: 5 in each;
- word-level `auto`: 3, 2 and 0 on inputs added before it
  (`Toshkent viloyati Тошкент`, `Тошкент ŞAHAR`, and a Latin word with o with
  macron in Cyrillic text);
- the 13 inputs added for abbreviations with a suffix, word-level `auto`,
  `ș` and homoglyphs: 8, 7 and 7;
- decomposed letters, composed before converting: 2 in each (`O` + U+0308 +
  `zbekiston` and `o` + U+0308 + `zbek`, inputs that 0.2.0 already had).

The other `sort_key` fields, `normalize_apostrophes`, `script_class` and
`cyrillic_language` are unchanged. Schema 2 has seven new fields, `segments`,
`to_ascii`, `script_spans`, `fold_homoglyphs`, `validate_cyrillic`,
`validate_latin_1995` and `validate_latin_2026`.

### Documentation

- `PRIVACY.md`: what the library does and does not do with data, with
  answers to the six privacy questions of the Digital Public Goods Standard.
- `docs/architecture.md`: how the package is put together.
- README: who owns and maintains the library; the 2026 spelling rules are
  not adopted yet, and what the library does until they are.
- `LICENSE`: the copyright line names the legal owner, AKADEMTECH MChJ.
- README: language tags, the rules version, the CLDR licence.
- `PRIVACY.md`: the `warnings` module.
- README: protected spans and their limits, `to_ascii`, invisible characters
  and stress marks.
- README: case per letter unit; numbers with a suffix and Uzbek abbreviations
  are not tokens.
- README: text in more than one orthography and `source="auto"`;
  abbreviations with a suffix; `ș`; homoglyphs. The README and the comments
  no longer say that drafts of the reform used o with macron and o with
  caron (no source was found for o with caron); both are described as
  input forms only.
- README: checking a text (`validate` and its codes), `migration_report`,
  the command line, and that conversion composes the text (NFC).
  `PRIVACY.md`: the command-line tool.
- README and `docs/architecture.md`: the command line (its commands,
  options, exit codes and output formats) is public interface and falls
  under semantic versioning.
- README and `cldr/README.md`: the variant subtags `1995` and `2026` were
  approved by the Language Subtag Reviewer on 18 November 2026; IANA has yet
  to add them to the Language Subtag Registry.

### Tests

- `tests/test_privacy.py` fails if the library imports a module other than
  `re`, `unicodedata` and `warnings`, or calls `open`, `exec`, `eval`,
  `compile`, `__import__`, `input` or `breakpoint`.
- `tests/test_protect.py`: every kind of protected span, with the cases that
  must stay text; on every golden input, each protected piece comes out of
  all nine conversions unchanged; `protect=False` gives the output from
  before protected spans, except the case of seven mixed-case inputs, three
  inputs that word-level `auto` reads differently and two inputs with a
  decomposed letter.
  `tests/test_ascii.py`: `to_ascii`.
- `tests/test_scripts.py`: `script_spans`, `homoglyph_spans`,
  `fold_homoglyphs` and the `HOMOGLYPHS` table; `fold_homoglyphs` is
  idempotent on every golden input.
- `tests/test_checks.py`: `validate` and `migration_report`; on every golden
  input, a text without findings is its own conversion (but for a lone mark).
  `tests/test_cli.py`: the command-line tool, in this process and through
  `python -m akademtranslit`.
- `tests/test_privacy.py` checks the library and the command-line tool
  apart: the tool may also import `argparse`, `json` and `sys`, and may open
  a file only to read it; no library module imports it.

### Data

- `cldr/`: data for a Unicode CLDR proposal for the 2026 orthography
  (transforms, collation, exemplar characters, tests).
- `cldr/`: the e and ьо rules follow the library; checked against 0.3.0 and
  its 1139 golden inputs.
- `cldr/`: checked against 1175 golden inputs, with the library's output taken
  with `protect=False`, since the transforms protect nothing.
- `cldr/`: checked against 1188 golden inputs, with the library composing its
  input (NFC) and reading each word in its own orthography; `ș` is read as
  `ş` in both 2026 transforms.

### Known issues

- Protected spans: a URL, DOI or file path followed by a very long run of
  closing brackets (tens of thousands) takes time quadratic in the run.
  Output is unaffected. Fixed in the next release.

## 0.2.0 — 2026-11-08

### Added

- `sort_key(text, orthography)`: alphabetical order in `cyrillic`,
  `latin_1995` or `latin_2026`. In `latin_2026`, `ç` comes after `ş`. In
  `latin_1995`, `oʻ gʻ sh ch` are single letters after `z`. In Cyrillic,
  `Ў Қ Ғ Ҳ` come after `Я`. The orthography is required; there is no
  detection.
- `normalize_apostrophes(text, style="unicode")`: rewrites the marks in Latin
  words to `ʻ`/`ʼ` (`"unicode"`) or `'` (`"ascii"`) without converting anything
  else.
- `script_class(text)` (`latin`, `cyrillic` or `mixed`) and
  `cyrillic_language(text)` (`uz`, `ru`, `mixed` or `unknown`): closed-set
  answers for routing. `detect_script` is unchanged.
- `LATIN_1995_ALPHABET` (28 units: 24 letters, then `oʻ gʻ sh ch`) and
  `CYRILLIC_ALPHABET` (35 letters).
- Golden vectors in `golden/`: 1121 inputs, the 0.1.1 and 0.2.0 outputs and
  their SHA-256 sums, with `tools/golden.py` to write, check and diff them.
- The README examples and the docstring examples run as tests. A test pins the
  module-level names that downstream code imports.

### Changed

- `LATIN_2026_ALPHABET` is in the order of Law No. O'RQ-1184: `ç` moved from
  after `b` to after `ş`. No conversion output depends on it.
- `__version__` is the only place the version is written.

### Fixed

- Cyrillic → Latin: `ъ` is dropped after a consonant before `е ё ю я`
  (`объект` → `obyekt`, `съёмка` → `syomka`) and after `ў` (`мўъжиза` →
  `moʻjiza`), as the 1995 spelling writes them; it was `ʼ` everywhere
  (`obʼyekt`, `moʻʼjiza`). Elsewhere it is still `ʼ` (`маъно` → `maʼno`). The
  reverse direction is unchanged (`obyekt` → `обект`), so this is a documented
  lossy mapping.
- Latin → Cyrillic: `ts` is `т` + `с` before the particles `-gina`, `-kina`,
  `-yu`, `-u`, `-ku`, `-yoq` and `-mikan` after a suffix: `aytsangizgina` →
  `айтсангизгина`, `ketsayu` → `кетсаю`, `tutsinmikan` → `тутсинмикан`; they
  came out with `ц`.
- Latin → Cyrillic: `oksitotsin`, `rifampitsin` and the `-rubitsin` drugs keep
  `ц` again (`окситоцин`, `рифампицин`, `доксорубицин`), as in 0.1.0; 0.1.1
  gave `окситотсин`. Verbs with the same ending (`bitsin`, `ketsin`) keep
  `т` + `с`.
- `normalize`: `´` (U+00B4) reads as an apostrophe, like the other seven
  marks. Unicode normalization (NFKC) used to turn it into a space and a
  combining accent, so `normalize("o´zbek")` was `"o zbek"`; it is now
  `"ozbek"`, the same key as `oʻzbek` and `o'zbek`. No other input's key
  changes.

### Output changes

Golden diff, 0.1.1 → 0.2.0, over 1121 inputs
(`python tools/golden.py --diff golden/golden-0.1.1.json golden/golden-0.2.0.json`):

| Field | Changed |
| --- | ---: |
| `normalize` | 5 |
| `detect_script` | 0 |
| `to_cyrillic` | 13 |
| `to_latin_1995` | 9 |
| `to_latin_2026` | 9 |

- `to_latin_1995` and `to_latin_2026`: the nine inputs with a dropped `ъ`, e.g.
  `объект` `obʼyekt` → `obyekt`, `мўъжиза` `moʻʼjiza` → `moʻjiza` (2026:
  `möʼjiza` → `möjiza`).
- `to_cyrillic`: seven particle forms (`aytsangizgina` `айцангизгина` →
  `айтсангизгина`) and six drug names (`oksitotsin` `окситотсин` →
  `окситоцин`).
- `normalize`: the five inputs with `´` inside a word: `o´zbek` `o zbek` →
  `ozbek`, `g´alaba`, `ma´no`, `jur´at` and `O´ZBEKISTON` likewise. A search
  index built with 0.1.x needs these keys rebuilt.

### Packaging

- License metadata in the PEP 639 form (`license = "MIT"`,
  `license-files`); the license classifier is gone, as PEP 639 asks.
- `py.typed` is shipped. The sdist includes `CHANGELOG.md`, `tests/`, `golden/`
  and `tools/`, so the test suite can run from it.
- The version is read from `akademtranslit.__version__`; the build needs
  `setuptools>=77`.
- Version classifiers name only the Python versions the test suite has run on.
- Dropped the `Natural Language :: Uzbek` classifier: it is not in the PyPI
  classifier list, and PyPI rejects uploads that carry it.
  `tools/check_classifiers.py` now checks the list in CI and before every
  release.
- Still Python 3.9 or newer, and still no dependencies.

## 0.1.1 — 2026-10-16

### Fixed

- Latin → Cyrillic: `y` before `oʻ` is `й` + `ў` (`yoʻq` → `йўқ`), not `ё` and a stray mark (`ёʻқ`).
- Latin → Cyrillic: `ts` is `т` + `с` before an Uzbek suffix (`ketsa` → `кетса`, `hayotsiz` → `ҳаётсиз`) and `т` + `ш` before `h` (`adabiyotshunos` → `адабиётшунос`); loanwords keep `ц`, with the misses listed in the README. A short list of loanwords whose tail reads like a suffix keeps `ц` as well (`aktsiz`, `tablitsa`, `levofloksatsin`, `leytsin`).
- Words in all caps that contain `ʻ` or `ʼ` stay in all caps (`OʻZBEKISTON` → `ЎЗБЕКИСТОН`, `ÖZBEKISTON`); they came out as `Ўзбекистон`.

## 0.1.0 — 2026-08-15

First release.

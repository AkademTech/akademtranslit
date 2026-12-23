# CLDR-19783: `uz` in the 2026 Uzbek Latin orthography — review document

Draft of 23 December 2026 (for the ticket comment of 24 December). AKADEMTECH LLC, Tashkent.

This document has three parts, as asked on the ticket:
1. the values changed by the rule alone;
2. the values decided one by one;
3. the normalization of marks.

Each part is a commit of its own in the PR (table below), so that any one of them can be taken out. The full list of changed values is `cldr-19783-uz-2026-review.csv`, one row per value, with the part each belongs to.

**Base:** `unicode-org/cldr` `main` at `4a097b0`. Its `common/main/uz.xml` is byte for byte that of `release-49`.

**Converter:** akademtranslit 0.9.0 (MIT; PyPI), `latin_1995` → `latin_2026`. The transform of part (f) has the same rules.

## Corrections to our comment of 18 December

Two numbers in that comment were not right:
- **`subdivisions/uz.xml`:** 203 is the number of values reviewed, not the number changed. 181 of 1,309 change (14%); the other 22 are names kept in their own spelling (section 2). That comment said 24 names: a native speaker pointed out that `Chhattisgarh` and `Oddar Meanchey` read as Uzbek words do, so they now follow the rule (`Çhattisgarh`, `Oddar Meançey`), as `Chandigarh` and `Chagang` do.
- **Words outside the dictionary:** 516, not 518. `Botoșani` and `Iași` have `ș` (U+0219, s with comma below), which the converter no longer changes, so they are not among the changed words. That comment also said they were checked "by hand"; at that time they had been reviewed with AI assistance only. A native speaker has since read them all in the table (section 1).

## The PR in parts

| part | files | what | minimal v50 set |
| --- | --- | --- | :---: |
| a | `main/uz_Latn_UZ_1995.xml` (new) | today's `uz.xml`, byte for byte; only `<script>`, `<territory>`, `<variant type="1995">` added to the identity | ✓ |
| b | `main/uz.xml` | 2026 orthography by rule: 592 values, plus the main, auxiliary and index exemplar sets | ✓ |
| c | `collation/uz.xml`, `collation/uz_Latn_UZ_1995.xml` (new) | `standard` sorts 2026, with 1995 `oʻ gʻ` as variants of `ö ğ`; `traditional` is today's rules unchanged; `uz_Latn_UZ_1995` sets `defaultCollation` to `traditional`, as `zh_Hant` does for `stroke` | ✓ |
| d | `annotations/uz_Latn_UZ_1995.xml` (new), `annotations/uz.xml` | a 1995 copy; then 2,569 values by rule, of which 23 lists lose a keyword written twice | |
| e | `subdivisions/uz_Latn_UZ_1995.xml` (new), `subdivisions/uz.xml` | a 1995 copy; then 181 values by rule; 22 names in their own spelling kept | |
| f | `transforms/uz_Latn_1995-uz_Latn_2026.xml`, `transforms/uz_Cyrl-uz_Latn_2026.xml`, 4 files in `testData/transforms/` | new transforms, both directions | ✓ |
| g | — | no change to the existing transforms in this ticket (see the positions document) | |
| h1 | `main/uz.xml`, `main/uz_Latn_UZ_1995.xml` | 2 CLDR typos fixed (2 values), in 2026 and in the 1995 copy | |
| h2 | `annotations/uz.xml`, `annotations/uz_Latn_UZ_1995.xml` | 3 CLDR typos fixed (4 values; `to‘g‘ temiryo‘li` is in a keyword list and in a name), in 2026 and in the 1995 copy | |
| i | `main/uz_Latn_UZ_2026.xml` (new) | identity only; inherits `uz`; needs no coverage line (see the positions document) | |

**Dependencies:**
- Each part applies to the tree before it, and every file of every part parses as XML.
- h1 needs a and b; h2 needs d.
- b applies without a, but then nothing keeps the 1995 data: a and b belong together.
- Without h1 and h2, the typos stay as the rule converts them (`öʼtgan yil`, `{0}/nkeça`, `qʼişt`). The 1995 copies stay byte for byte today's data.
- Parts a, c, d, e and i use the variant subtags `1995` and `2026`. `validity/variant.xml` gets them in CLDR-19964; at `4a097b0` they are not in it yet.
- All nine parts, applied in order to `4a097b0`, give the same files as the PR branch (checked with `git apply` on the full tree).
- The 1995 copy of a file goes in the same part as its conversion. If d or e is left out, nothing of annotations or subdivisions changes.

## 1. Changed by the rule alone

The 2026 alphabet (Law No. OʻRQ-1184 of 21 October 2026, in force 22 April 2027) writes four sounds with one letter each:

| 1995 | 2026 |
| --- | --- |
| oʻ | ö |
| gʻ | ğ |
| sh | ş |
| ch | ç |

The capitals change alike. Nothing else in the spelling changes; the tutuq belgisi `ʼ` (U+02BC) stays.

The rule is deterministic: the same 1995 text always gives the same 2026 text, and back.

| change | `main` | `annotations` | `subdivisions` | all |
| --- | ---: | ---: | ---: | ---: |
| 2026 letters | 561 | 2,529 | 181 | 3,271 |
| marks only | 15 | 13 | — | 28 |
| abbreviation | 14 | — | — | 14 |
| exemplar characters | 3 | — | — | 3 |
| duplicate keyword removed | — | 23 | — | 23 |
| unchanged | — | — | 22 | 22 |
| CLDR typo fixed | 2 | 4 | — | 6 |
| **rows** | **595** | **2,569** | **203** | **3,367** |

Notes on the kinds:
- `marks only` — only the apostrophe changes (section 3).
- `abbreviation` — `AQSH` (USA) → `AQŞ`.
- `exemplar characters` — the three sets of part b.
- `duplicate keyword removed` — a keyword list that had one word twice, once with each mark after o or g (`do‘kon | doʻkon`), has it once in 2026. This is a rule too: the two 1995 spellings are one 2026 word.
- `unchanged` and `CLDR typo fixed` are section 2.

**Checks:**
- **ICU 74.2.** With the transform of part (f), ICU gives the same value as the converter for every text value of the three files (8,704), except:
  - the 23 lists above, whose duplicates are removed after the conversion;
  - five names with `c` or `w` that the converter does not change, so they are not in the table: Chaco, Schleswig-Holstein, Aïn Témouchent, Gloucestershire, Pakwach.
- **Back to 1995.** Each of the 3,313 rule-only rows converts back to its 1995 value, with the marks normalized.

**Review:**
- The changed values have 1,913 distinct words. 1,397 are headwords of the Uzbek spelling dictionary; the other 516 were reviewed one by one with AI assistance — mostly inflected forms and place names in Uzbek transcription.
- On 20 and 23 December a native speaker read all 3,367 rows of the table. In the conversion, this changed two names, `Chhattisgarh` and `Oddar Meanchey` (section 2). The other notes are about typos, wording and translation in today's data, for example `taqamlari` for `raqamlari` and `filipincha` for `filippincha`; they are not corrected in this PR.

Sample (four rows of each kind):

| part | file | current (1995) | proposed (2026) | change |
| --- | --- | --- | --- | --- |
| b | `main` | achin | açin | 2026 letters |
| d | `annotations` | barcha \| berilgan \| hamma \| hamma uchun \| universal | barça \| berilgan \| hamma \| hamma uçun \| universal | 2026 letters |
| d | `annotations` | cho‘qqiga chiqayotgan odam | çöqqiga çiqayotgan odam | 2026 letters |
| d | `annotations` | boshqaruv pulti \| kontroller \| o‘yin \| oʻyin-kulgi \| video o‘yin | boşqaruv pulti \| kontroller \| öyin \| öyin-kulgi \| video öyin | 2026 letters |
| b | `main` | noma’lum til | nomaʼlum til | marks only |
| b | `main` | Noma’lum mintaqa | Nomaʼlum mintaqa | marks only |
| b | `main` | (noma’lum valyuta) | (nomaʼlum valyuta) | marks only |
| d | `annotations` | amerika \| dunyo \| globus \| globusda amerika qit’asi \| yer | amerika \| dunyo \| globus \| globusda amerika qitʼasi \| yer | marks only |
| b | `main` | ingliz (AQSH) | ingliz (AQŞ) | abbreviation |
| b | `main` | AQSH | AQŞ | abbreviation |
| b | `main` | AQSH | AQŞ | abbreviation |
| b | `main` | Tog‘ standart vaqti (AQSH) | Toğ standart vaqti (AQŞ) | abbreviation |
| d | `annotations` | hamdardlik \| ochiq \| og‘iz \| og‘zi katta ochiq yuz \| ogʻiz \| yuz | hamdardlik \| oçiq \| oğiz \| oğzi katta oçiq yuz \| yuz | duplicate keyword removed |
| d | `annotations` | buqa \| burj \| hayvon \| ho‘kiz \| hoʻkiz | buqa \| burj \| hayvon \| hökiz | duplicate keyword removed |
| d | `annotations` | o‘rgimchak to‘ri \| oʻrgimchak \| oʻrgimchak toʻri \| toʻr | örgimçak töri \| örgimçak \| tör | duplicate keyword removed |
| d | `annotations` | asbob \| pistolet \| qurol \| revolver \| suvli pistolet \| to‘pponcha \|… | asbob \| pistolet \| qurol \| revolver \| suvli pistolet \| töpponça… | duplicate keyword removed |

## 2. Decided one by one (28 values)

The 516 words reviewed one by one (section 1) gave no value to write otherwise than by the rule, except the 22 names and the 5 typos below.

### 22 names kept in their own spelling (part e)

Each of these names is written in the spelling of its own language, or of English or French, not in Uzbek transcription. In some of them the letters have another sound: `ch` in French `Cher` is not the Uzbek `ch`. In the others the sound is close, but the word is still a foreign one (`Parish`, `Massachusetts`). The rule would change only `ch`, `sh`, `g` or `o` and mix two spellings (`Pariş`, `Massaçusetts`), so they stay as they are. What they need is an Uzbek name, and that is a question of translation, not of orthography.

| current = proposed | the rule alone would give | spelling |
| --- | --- | --- |
| Flemish Brabant | Flemiş Brabant | English |
| Tshuapa | Tşuapa | French (DR Congo) |
| Niedersachsen | Niedersaçsen | German |
| Khenchela viloyati | Khençela viloyati | French transcription (Algeria) |
| Antsla Parish | Antsla Pariş | Estonian, English |
| Jõgeva Parish | Jõgeva Pariş | Estonian, English |
| Rõuge Parish | Rõuge Pariş | Estonian, English |
| Castilla-La Mancha | Castilla-La Mança | Spanish |
| Ardeche | Ardeçe | French |
| Bouches-du-Rhône | Bouçes-du-Rhône | French |
| Charente | Çarente | French |
| Cher (departament) | Çer (departament) | French |
| Loir-et-Cher | Loir-et-Çer | French |
| Derbyshire | Derbyşire | English |
| L’Aquila | LʼAquila | Italian |
| Chieti | Çieti | Italian |
| Gharb-Chrarda-Béni Hssen | Gharb-Çrarda-Béni Hssen | French transcription (Morocco) |
| Marrakech-Safi | Marrakeç-Safi | French transcription (Morocco) |
| Botoșani okrugi | same | Romanian |
| Iași okrugi | same | Romanian |
| Sheema tumani | Şeema tumani | English (Uganda) |
| Massachusetts | Massaçusetts | English |

`Botoșani` and `Iași` have `ș` (U+0219, s with comma below), which is not the 2026 letter `ş` (U+015F, s with cedilla). The rule leaves them as they are; they are listed because an earlier version of the converter changed them.

`L’Aquila` keeps its apostrophe as it is in CLDR. Its replacement with `ʼ` is not proposed.

A name already in Uzbek transcription is converted by the rule like any Uzbek word: `Kinshasa` → `Kinşasa`, `Michigan` → `Miçigan`, `Saskachevan` → `Saskaçevan`.

### 5 CLDR typos in 6 values (parts h1 and h2)

The rule converts them as written; parts h1 and h2 fix them in the 2026 data and in the 1995 copy. If h1 and h2 are left out, the rule-alone values stay.

| part | file | current (1995) | rule alone (2026) | proposed (2026) | 1995 copy | why |
| --- | --- | --- | --- | --- | --- | --- |
| h1 | `main` | o‘ʻtgan yil | öʼtgan yil | ötgan yil | o‘tgan yil | CLDR typo: two marks after o (o‘ʻ); written ö. The uz_Latn_UZ_1995 copy gets o‘tgan yil. |
| h1 | `main` | {0}/nkecha | {0}/nkeça | {0}/keça | {0}/kecha | CLDR typo: a stray n in {0}/nkecha (per night, narrow); written {0}/keça, the short form. Also fixed in the uz_Latn_UZ_1995 copy. |
| h2 | `annotations` | g‘isht devor \| g‘isht terish \| g‘ishtin \| q‘isht \| terish | ğişt devor \| ğişt teriş \| ğiştin \| qʼişt \| teriş | ğişt \| ğişt devor \| ğişt teriş \| ğiştin \| teriş | g‘isht \| g‘isht devor \| g‘isht terish \| g‘ishtin \| terish | CLDR typo: q‘isht for g‘isht (brick); written ğişt. Also fixed in the uz_Latn_UZ_1995 copy. |
| h2 | `annotations` | mashina \| sayohat \| temir yoʻl \| temiryo‘l \| to‘g‘ temiryo‘li \| tog‘ \| togʻ temir yoʻli \| transport | maşina \| sayohat \| temir yöl \| temiryöl \| töğ temiryöli \| toğ \| toğ temir yöli \| transport | maşina \| sayohat \| temir yöl \| temiryöl \| toğ \| toğ temiryöli \| toğ temir yöli \| transport | mashina \| sayohat \| temir yoʻl \| temiryo‘l \| tog‘ \| tog‘ temiryo‘li \| togʻ temir yoʻli \| transport | CLDR typo: to‘g‘ (straight) for tog‘ (mountain), mountain railway; written toğ. Also fixed in the uz_Latn_UZ_1995 copy. |
| h2 | `annotations` | to‘g‘ temiryo‘li | töğ temiryöli | toğ temiryöli | tog‘ temiryo‘li | CLDR typo: to‘g‘ (straight) for tog‘ (mountain), mountain railway; written toğ. Also fixed in the uz_Latn_UZ_1995 copy. |
| h2 | `annotations` | g‘ishtin \| g‘ishtin kartasi \| gʻisht \| karta \| o‘yin \| q‘ishtin \| qarta \| romb | ğiştin \| ğiştin kartasi \| ğişt \| karta \| öyin \| qʼiştin \| qarta \| romb | ğiştin \| ğiştin kartasi \| ğişt \| karta \| öyin \| qarta \| romb | g‘ishtin \| g‘ishtin kartasi \| gʻisht \| karta \| o‘yin \| qarta \| romb | CLDR typo: q‘ishtin, a second g‘ishtin (diamonds); dropped. Also fixed in the uz_Latn_UZ_1995 copy. |


The word lists in h2 are given in CLDR's sorted order. Ideally these fixes go through the Survey Tool instead; parts h1 and h2 exist so that they can be dropped from the PR without touching the rest.

## 3. Normalization of marks

The 1995 data writes the mark after o and g in three ways, and the tutuq belgisi in three ways. These are counts of the characters in the text values of the three files, exemplar sets excluded:

| mark | after o / g in the source | elsewhere (tutuq belgisi) |
| --- | ---: | ---: |
| ‘ U+2018 | 1,407 | 3 |
| ʻ U+02BB | 1,203 | 1 |
| ʼ U+02BC | 18 | 43 |
| ’ U+2019 | 0 | 51 |
| ' U+0027 | 0 | 4 |

**After o or g**, any of these is the turned comma of oʻ / gʻ. In 2026 the letter is `ö` or `ğ` and the mark is gone. The standard `uz` collation already treats `o'` and `o‘` as `oʻ`, because people type them.

**Elsewhere**, the mark is the tutuq belgisi. In 2026 it is always `ʼ` (U+02BC), the character the law names:
- `noma’lum` → `nomaʼlum`, `qit’asi` → `qitʼasi`;
- `Kot-d’Ivuar` → `Kot-dʼIvuar` — the French apostrophe of elision is written as Uzbek writes the apostrophe.

Names in Uzbek transcription take the Uzbek `ʼ` (`Kot-dʼIvuar`); names kept in their own spelling (part e) keep their own mark (`L’Aquila`).

The rows where only this changes are the 28 `marks only` rows. In all 1,016 rows of the CSV with `marks normalized = yes`, the 1995 value has at least one mark that is not the canonical one for its place: `ʻ` after o or g, `ʼ` elsewhere.

`ʻ` (U+02BB) after o or g, used in 1,203 places, is the canonical form, and the one akademtranslit writes. The other forms are typing variants of it.

## Iran and Morocco: 26 subdivision names with a newer meaning of the code

In today's `subdivisions/uz.xml`, 26 names follow the meaning that ISO 3166-2 gave these codes when it renumbered the regions of Morocco (2018) and the provinces of Iran (2020). CLDR keeps the older meaning of each code: `en`, `fr`, `de`, `ru` and `tr` all follow it. So in `uz` each of these codes names another region; `ir07`, for example, is Tehran in `en` and Fars (`Fors²`) in `uz`.

This was there before this PR, and the PR does not change it: these names only get the 2026 spelling, like every other value. Subdivision names are not shown in the Survey Tool as far as we know; we would bring the corrections in a separate ticket.

| code | `en` (CLDR meaning) | `uz` today | the region the `uz` name means | its code in CLDR |
| --- | --- | --- | --- | --- |
| `ir03` | Ardabil | Sharqiy Ozarbayjon ustoni² | East Azerbaijan | `ir01` |
| `ir04` | Isfahan | Gʻarbiy Ozarbayjon ustoni² | West Azerbaijan | `ir02` |
| `ir05` | Ilam | Kirmonshoh viloyati | Kermanshah | `ir17` |
| `ir06` | Bushehr | Xuziston ustoni² | Khuzestan | `ir10` |
| `ir07` | Tehran | Fors² | Fars | `ir14` |
| `ir08` | Chaharmahal and Bakhtiari | Kirmon viloyati | Kerman | `ir15` |
| `ir12` | Semnan | Kurdiston ustoni² | Kurdistan | `ir16` |
| `ir15` | Kerman | Luriston² | Lorestan | `ir20` |
| `ir17` | Kermanshah | Koʻhgiluya va Buyir-Ahmad ustoni | Kohgiluyeh and Boyer-Ahmad | `ir18` |
| `ir18` | Kohgiluyeh and Boyer-Ahmad | Bushehr (viloyat) | Bushehr | `ir06` |
| `ir22` | Markazi | Hurmuzgon ustoni | Hormozgan | `ir23` |
| `ir23` | Hormozgan | Tehron ustoni | Tehran | `ir07` |
| `ir24` | Hamadan | Ardabil ustoni | Ardabil | `ir03` |
| `ir25` | Yazd | Qum ustoni | Qom | `ir26` |
| `ir26` | Qom | Qazvin province | Qazvin | `ir28` |
| `ir28` | Qazvin | Shimoliy Xuroson ustoni | North Khorasan | `ir31` |
| `ma01` | Tangier-Tétouan | Tanger-Tetouan-Al Hoceima | Tanger-Tétouan-Al Hoceïma | — |
| `ma04` | Oriental | Rabat-Salé-Kénitra | Rabat-Salé-Kénitra | — |
| `ma05` | Fès-Boulemane | Béni Mellal-Khénifra | Béni Mellal-Khénifra | — |
| `ma06` | Meknès-Tafilalet | Casablanca-Settat | Casablanca-Settat | — |
| `ma07` | Rabat-Salé-Zemmour-Zaer | Marrakech-Safi | Marrakech-Safi | — |
| `ma08` | Grand Casablanca | Drâa-Tafilalet | Drâa-Tafilalet | — |
| `ma09` | Chaouia-Ouardigha | Souss-Massa | Souss-Massa | — |
| `ma10` | Doukkala-Abda | Guelmim-Oued Noun | Guelmim-Oued Noun | — |
| `ma11` | Marrakesh-Tensift-El Haouz | Laâyoune-Sakia El Hamra | Laâyoune-Sakia El Hamra | — |
| `ma12` | Tadla-Azilal | Dakhla-Oued Ed-Dahab | Dakhla-Oued Ed-Dahab | — |

The Moroccan names are the regions of 2015, which have no code of their own in CLDR.

## Not in this document

- `annotationsDerived/uz.xml` — CLDR's own tool makes it from `annotations`; it is not edited by hand.
- **Collation and transforms** — parts c and f have their own test files (`testData/transforms/`) and are reviewed with them.

## Appendix

`cldr-19783-uz-2026-review.csv` — 3,367 rows.

Columns:
- `no`;
- `part`;
- `file`;
- `section`;
- `xpath`;
- `current (uz, 1995)`, `proposed (uz, 2026)`;
- `change`;
- `marks normalized`;
- `proper name`;
- `note`.

For a typo row, the note gives the value the rule alone gives.

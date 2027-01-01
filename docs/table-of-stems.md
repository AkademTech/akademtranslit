# Words the letters cannot tell: the table of stems

The 1995 Latin alphabet has no letter for `ц` after a consonant, for `ъ` and
`ь`, or for `э` inside a word, so the [rules](orthographies.md#context-dependent-rules) cannot tell
`rekonstruksiya` (реконструкция) from a word with `с`, or `obyekt` (объект)
from one without `ъ`. Those are facts about words, not rules, and the
library keeps them as data (0.4.0): a table of 2,011 stems, made from the words that
lex.uz writes in both scripts, since 0.4.1 from a list of medical stems,
since 0.5.0 with a review of the table and the first parts of compound
words, since 0.14.0 from a list of loanwords, since 0.15.0 from a short list
of misspelt ones, and since 0.17.0 with the roots of scientific terms.
Converting to Cyrillic uses it by default;
`lexicon=False` gives the rules alone:

```python
>>> from akademtranslit import convert, to_cyrillic, to_latin
>>> to_cyrillic("Avtomobil va kompyuterlar, obyektlarning rekonstruksiyasi")
'Автомобиль ва компьютерлар, объектларнинг реконструкцияси'
>>> to_cyrillic("Avtomobil va kompyuterlar, obyektlarning rekonstruksiyasi", lexicon=False)
'Автомобил ва компютерлар, обектларнинг реконструксияси'

```

- [How a stem is found](#how-a-stem-is-found)
- [Where the stems come from](#where-the-stems-come-from)
- [The first parts of compounds](#the-first-parts-of-compounds)
- [The roots of scientific terms](#the-roots-of-scientific-terms)
- [Names of places and people](#names-of-places-and-people)
- [Measurements](#measurements)

## How a stem is found

The table has one entry per stem, not per word form. The longest stem of the
table that a word begins with, ending where a letter ends, is written as the
table has it, and the rest of the word by the rules; the case is the word's
(`AVTOMOBILLAR` → `АВТОМОБИЛЛАР`). A stem has two forms: alone, and before a
suffix, where lex.uz drops a final `ь` (`avtomobil` → `автомобиль`,
`avtomobillar` → `автомобиллар`). A `ь` inside the stem stays
(`kompyuterlar` → `компьютерлар`). 128 stems take suffixes only, because
as the start of any word they could change another one: `sex` → `цех` and
`sexlar` → `цехлар`, but `sexrli` → `сехрли`; `maz` → `мазь`, but `mazmun` →
`мазмун`. Since 0.17.1 a particle, a verb made with `-la-`, and `-m` and `-ng` after a
vowel are suffixes too: `sexku` → `цехку`, `dietalab` → `диеталаб`, `visam` → `визам`.

## Where the stems come from

`tools/build_lexicon.py` makes the table from `evaluation/lexuz-2026-12/`
(see the [README](../evaluation/lexuz-2026-12/README.md) there): 105,832 word forms that lex.uz writes in Cyrillic
and in Latin, with how often each occurs and in how many documents. It takes
a stem only from forms whose Cyrillic the library converts to their Latin;
it takes one when at least 90 % of the occurrences of its forms agree on its
Cyrillic, alone and before a suffix, and a form that agrees is in at least 3
documents; an abbreviation makes no entry but counts in the vote; and it
leaves out a stem that would change a word of another stem that the rules
get right. So `mat` stays `мат` (235 times, against мать 5); and lex.uz alone
gives no entry for `neft`, which it writes нефть 3,014 times and нефт 476 times
(the loanwords below do). Since 0.4.1 an
entry that is a shorter stem and suffixes gives way to the shorter stem
when it passes the same checks and changes no word the table wrote right:
the data have `aksenti` (акценти) but not `aksent`, and the table has
`aksent` → `акцент`. `tools/build_lexicon.py
--check`, run in CI, makes the table again and compares; `--report` lists what
was left out.

The second source (0.4.1) is `evaluation/medical-2026-12/stems.tsv` (see the
README there): 80 medical stems with their Cyrillic, from the AkademTech
medical terms list, December 2026. A row makes an entry when (1) its Latin is
the 1995 spelling of its Cyrillic, which three rows are not (`patsient`, the
1995 spelling being `patsiyent`); (2) the rules and the table from lex.uz
write it otherwise, which 63 rows they do not; and (3) it changes no word of
another stem that the rules get right, the same check as for lex.uz, taking
suffixes only if it must. Where lex.uz has an entry for the same stem with
other Cyrillic, lex.uz's stays. So 14 stems come from the list: `konsult` →
`консульт`, `ultra` → `ультра`, `alsgeymer` → `альцгеймер`, `moʻjiza` →
`мўъжиза` and others; `puls` → `пульс` takes suffixes only, as `pulsiz` is
`pul` + `siz`.

The third source (0.5.0) is `evaluation/lexicon-review-2026-12/review.tsv`
(see the README there), AkademTranslit's review of the table, December
2026, which `tools/build_lexicon.py` applies over the table of the other two.
It takes out six stems, whatever source gives them: `tasir` (таьсир, from
misspelt lex.uz pairs, which wrote `tasir-tusur` таьсир-тусур) and five that lex.uz pairs written without the tutuq gave
(`mamuriy` маьмурий, for `maʼmuriy`; `taminot`, `tamirlash`, `qatiy`,
`suniy`). It makes two take suffixes only: `senti` (центи began
`sentimental`) and `pult` (пульт began `pultopar`, `pul` + `topar`). And it
adds 33 stems, each, like a medical stem, the 1995 spelling of its
Cyrillic, written otherwise by the rules and the table, and changing no word
of lex.uz: 29 loanwords with a consonant and `ye`, written as the loanword
is spelt in Russian (`atelye` → `ателье`, `premyer` → `премьер`,
`felyeton` → `фельетон`), and four stems that keep a shorter one out of a
longer word (`sinklin` keeps `sink` → `цинк` out of `sinklinal`, `konkistador`
keeps `konki` → `коньки` out of `konkistadorlar`). Uzbek compounds with `ye`
(`oqyelka`, `gulyetim`) keep `е`.

The fourth source (0.14.0) is `evaluation/loanwords-2026-12/stems.tsv` (see the
README there): 737 stems of loanwords with their Cyrillic, AkademTranslit's
choice, December 2026. They come over all the others, and none of the checks
above is asked, since these are the words the checks keep out: words whose
usual Latin is not the 1995 spelling of the Cyrillic (`budjet`), words that
lex.uz writes in two ways (`neft`), and common words that are rare there
(`abzas`, `gersog`):

```python
>>> to_cyrillic("budjet, apellatsiya, neft, model, abzas, kvars, meriya")
'бюджет, апелляция, нефть, модель, абзац, кварц, мэрия'
>>> to_cyrillic("modelning, modellar, neftni, albomlar")
'моделнинг, моделлар, нефтни, альбомлар'
>>> to_cyrillic("mazmun, rolik, gelos, polimeriya, Los-Anjeles")
'мазмун, ролик, гелос, полимерия, Лос-Анжелес'

```

The fifth source (0.15.0) is `evaluation/misspellings-2026-12/stems.tsv` (see
the README there): loanwords as they are often misspelt in Latin, where it is
clear which word is meant, 31 in 0.15.0 and 41 since 0.16.0. In Cyrillic they are
written right; from one Latin alphabet to the other the word stays as it was
typed. The list is not a rule: an `e` after a vowel is `э` in most words. Since
0.16.0 it also has 19 stems in which a `t` and an `s` of two parts meet, which is
not `ц`: `sportsmen`, `detsad`, `sovetskiy`, `otsoqol`. Only these words are
changed: `Donetsk` and `Trotskiy` are written with `ц`, as before. Since 0.17.1 it has
75 stems more with `s` for `z` (`deposit`, `president`, `magasin`), and `motosikl`, and
since 0.18.0 51 terms in `-oz` and `-oza` (`stenos`, `glukosa`, `sellulosa`). There
is no rule for them either: `resurs`, `hosil`, `asos` and `kosmos` have an `s` of their own.

```python
>>> to_cyrillic("klient, obektlar, dieta, proekt, resept, prosessor")
'клиент, объектлар, диета, проект, рецепт, процессор'
>>> to_cyrillic("reestr, proeksiya, kariera")
'реестр, проекция, карьера'
>>> to_cyrillic("glukosa, stenosi, trombosit, asos, kosmos")
'глюкоза, стенози, тромбоцит, асос, космос'
>>> to_cyrillic("sportsmenlar, detsad, sovetskiy, otsoqol, Donetsk, Trotskiy")
'спортсменлар, детсад, советский, отсоқол, Донецк, Троцкий'
>>> to_cyrillic("dielektrik, poliefir, duet, sezdi")
'диэлектрик, полиэфир, дуэт, сезди'
>>> to_cyrillic("deposit, presidentlar, magasin, positsiya, motosikl")
'депозит, президентлар, магазин, позиция, мотоцикл'
>>> to_cyrillic("resurs, visol, hosil, vosita, protest, plasmassa")
'ресурс, висол, ҳосил, восита, протест, пласмасса'
>>> to_latin("пицца, Ницца", "latin_1995"), convert("klient", "latin_1995", "latin_2026")
('pitsa, Nitsa', 'klient')

```

## The first parts of compounds

The table also has the first parts of 49 compound loanwords (0.5.0;
`prefixes.tsv` in `evaluation/lexicon-review-2026-12/`): `aero`, `avto`, `foto`, `kino`, `tele`, `ultra` and
others. A word that begins with one, ending where a letter ends, is written
as that part and then the rest as the table writes it, when no longer stem
of the table begins the word, and the rest has four letters or more and
begins with a stem of the table. The part is written as the table has it,
if it is a stem of the table (`ultra`), and by the rules otherwise:

```python
>>> to_cyrillic("fotoobyektiv, kinopremyera, avtoinspeksiya, ultrafiltr")
'фотообъектив, кинопремьера, автоинспекция, ультрафильтр'
>>> to_cyrillic("telefon, geolog, avtomobil, transport")
'телефон, геолог, автомобиль, транспорт'

```

`telefon` and `geolog` have a rest of three letters, `avtomobil` is a longer
stem of the table, and `transport` has no stem of the table after `trans`.
A `Lexicon` of your own has no such parts unless you give them:
`Lexicon(entries, source, prefixes)`.

## The roots of scientific terms

Since 0.17.0 the table also has the roots of scientific terms, 200 of them, 201 since 0.19.0
(`evaluation/terms-2026-12/families.tsv`): `sit-` and `sefal-` цит-, цефал-,
`-feksiya` -фекция, `-sepsiya` -цепция, `miel-` миел-, `-ektomiya` -эктомия,
`mult-` мульт-, and `altmetr-` альтметр- (0.19.0). They are found inside a word too, in what no stem of the table
writes, so a term need not be in any list. Both spellings of a term give the
same Cyrillic:

```python
>>> to_cyrillic("sitokin, intraserebral, gidrosefaliya, reinfeksiya, kontrasepsiya")
'цитокин, интрацеребрал, гидроцефалия, реинфекция, контрацепция'
>>> to_cyrillic("mielitda, appendektomiya, multivitaminlar, nutrient, altmetrikaning")
'миелитда, аппендэктомия, мультивитаминлар, нутриент, альтметриканинг'
>>> to_cyrillic("mikrosirkulyatsiya, mikrotsirkulyatsiya, pielonefrit, piyelonefrit")
'микроциркуляция, микроциркуляция, пиелонефрит, пиелонефрит'
>>> to_cyrillic("sitora, sirka, serob, servis, refleksiya, epilepsiya, fonendoskop")
'ситора, сирка, сероб, сервис, рефлексия, эпилепсия, фонендоскоп'
>>> to_cyrillic("sirkadan, jamisini, nemising, kesiklida; gentamisini, glisini")
'сиркадан, жамисини, немисинг, кесиклида; гентамицини, глицини'
>>> to_cyrillic("leykosit, podosit, oosit, opposit, tosit; leykositku, leykositlanish")
'лейкоцит, подоцит, ооцит, оппосит, тосит; лейкоцитку, лейкоцитланиш'

```

A root has conditions on the letters around it, which keep it out of the words of
the fourth and fifth examples, also where a word and its suffix only look like a root
together. Since 0.17.1 `-sit` is `-цит` after the front of a cell's name only, and no
root comes or goes before a particle or before a verb made with `-la-`. Only the way
to Cyrillic uses the roots; the Latin of a Cyrillic term is as before. A `Lexicon` of
your own takes them as its fifth argument, `families`, each as `(before, root, after,
cyrillic)`: three parts of a regular expression and the Cyrillic of the root.

## Names of places and people

Since 0.8.0 the table also has official foreign names
(`evaluation/places-2026-12/`): 24 names of the classifier of the
countries of the world (State Customs Committee, 2016) whose official
Cyrillic no rule gives back -- four since 0.8.0, with `тс` or `с` where the
rules write `ц`, and 20 since 0.9.0, with a `ь`, `э` or `й` that the Latin
does not show, or `ц` for a Latin `s` (`Polsha` → `Польша`, `Pitkern` →
`Питкэрн`, `Fransiya` → `Франция`) -- and, since 0.14.0, `Sent-Kits` on its
own (`Сент-Китс`, as lex.uz writes it). A name is found
whole -- all its words, with the space or hyphen between each two -- as the
table writes it, first letters capital, or all in capitals, and its last word
may have Uzbek suffixes after it. Read as `latin_2026`, it is found as
`latin_2026` writes it (`Polşa`; since 0.9.0). It comes before the stems and
the rules; a word of a name on its own, or a name in another case, is
converted as before:

```python
>>> to_cyrillic("Botsvana, SAN-TOME VA PRINSIPI, Montserratdagi, Sent-Kits va Nevisga")
'Ботсвана, САН-ТОМЕ ВА ПРИНСИПИ, Монтсерратдаги, Сент-Китс ва Невисга'
>>> to_cyrillic("Polshada, Vyetnamga, Fransiyaning, SHVEYSARIYA, Men oroli")
'Польшада, Вьетнамга, Франциянинг, ШВЕЙЦАРИЯ, Мэн ороли'
>>> to_cyrillic("Prinsipi, botsvana, malta, Men keldim")
'Принципи, боцвана, малта, Мен келдим'

```

Of the other 225 short names of the classifier, the rules write 221 as the
classifier does; four have another form in the other script, a Russian
word or an apostrophe, and stay with the rules on purpose (see
[evaluation/places-2026-12/README.md](../evaluation/places-2026-12/README.md)).

Since 0.15.0 there are names of places and of people after them
(`evaluation/names-2026-12/`, AkademTranslit's choice), 100 since 0.16.0: 70
places, 19 people known by one name, and 11 first names. A place or a
person is found in any case, but `versal`, which is also a kind of capital
letter; a first name only with a capital, since `albert` in lowercase is no
name, and so are the ten names of 0.16.0, which have `тс` (`Vatson`, `Bratsk`).
A `ь` that ends such a name goes before a suffix, as in the loanwords:

```python
>>> to_cyrillic("Irkutsk, Nyu-York, Marsel, Nobel, Albert, IRKUTSK")
'Иркутск, Нью-Йорк, Марсель, Нобель, Альберт, ИРКУТСК'
>>> to_cyrillic("Irkutskda, Nyu-Yorklik, Marselga, Gogolning")
'Иркутскда, Нью-Йорклик, Марселга, Гоголнинг'
>>> to_cyrillic("Mendeleyev, Kazanova, permanganat, versal harflar, albert")
'Менделеев, Казанова, перманганат, версал ҳарфлар, алберт'
>>> to_cyrillic("Vatsonning, Bratsk, Massachusets, BRATSK")
'Ватсоннинг, Братск, Массачусетс, БРАТСК'

```

Any other foreign name is written
by the rules: keep one as it is written with `Protect(terms=...)`.
`lexicon=False` leaves the names out too. A `Lexicon` of your own has none
unless you give them: `Lexicon(entries, source, prefixes, names)`, each name a
pair, or three strings with its Cyrillic before a suffix, and in lowercase to be
found in any case.

## Measurements

Measured by `tools/evaluate.py`: a form is right when converting one side
gives exactly the other, counted once per form and once per occurrence. On
the whole data, from which the table was made:

| | Cyrillic → `latin_1995`, forms | occurrences | `latin_1995` → Cyrillic, forms | occurrences |
| --- | ---: | ---: | ---: | ---: |
| 0.3.2 | 105,450 / 105,832 (99.64 %) | 99.741 % | 101,333 / 105,832 (95.75 %) | 98.665 % |
| 0.4.0, `lexicon=False` | 105,466 / 105,832 (99.65 %) | 99.744 % | 101,344 / 105,832 (95.76 %) | 98.667 % |
| 0.4.0 | 105,466 / 105,832 (99.65 %) | 99.744 % | 104,219 / 105,832 (98.48 %) | 99.673 % |
| 0.4.1, `lexicon=False` | 105,466 / 105,832 (99.65 %) | 99.744 % | 101,359 / 105,832 (95.77 %) | 98.668 % |
| 0.4.1 | 105,466 / 105,832 (99.65 %) | 99.744 % | 104,268 / 105,832 (98.52 %) | 99.677 % |
| 0.5.0, `lexicon=False` | 105,466 / 105,832 (99.65 %) | 99.744 % | 101,359 / 105,832 (95.77 %) | 98.668 % |
| 0.5.0 | 105,466 / 105,832 (99.65 %) | 99.744 % | 104,288 / 105,832 (98.54 %) | 99.677 % |
| 0.10.0, `lexicon=False` | 105,466 / 105,832 (99.65 %) | 99.744 % | 101,359 / 105,832 (95.77 %) | 98.668 % |
| 0.10.0 | 105,466 / 105,832 (99.65 %) | 99.744 % | 104,288 / 105,832 (98.54 %) | 99.677 % |
| 0.13.0, `lexicon=False` | 105,466 / 105,832 (99.65 %) | 99.744 % | 101,359 / 105,832 (95.77 %) | 98.668 % |
| 0.13.0 | 105,466 / 105,832 (99.65 %) | 99.744 % | 104,288 / 105,832 (98.54 %) | 99.677 % |
| 0.14.0, `lexicon=False` | 105,466 / 105,832 (99.65 %) | 99.744 % | 101,359 / 105,832 (95.77 %) | 98.668 % |
| 0.14.0 | 105,466 / 105,832 (99.65 %) | 99.744 % | 104,624 / 105,832 (98.86 %) | 99.919 % |
| 0.15.0, `lexicon=False` | 105,462 / 105,832 (99.65 %) | 99.744 % | 101,359 / 105,832 (95.77 %) | 98.668 % |
| 0.15.0 | 105,462 / 105,832 (99.65 %) | 99.744 % | 104,620 / 105,832 (98.85 %) | 99.920 % |
| 0.16.0, `lexicon=False` | 105,462 / 105,832 (99.65 %) | 99.744 % | 101,359 / 105,832 (95.77 %) | 98.668 % |
| 0.16.0 | 105,462 / 105,832 (99.65 %) | 99.744 % | 104,622 / 105,832 (98.86 %) | 99.920 % |
| 0.17.0, `lexicon=False` | 105,462 / 105,832 (99.65 %) | 99.744 % | 101,368 / 105,832 (95.78 %) | 98.668 % |
| 0.17.0 | 105,462 / 105,832 (99.65 %) | 99.744 % | 104,692 / 105,832 (98.92 %) | 99.920 % |
| 0.17.1, `lexicon=False` | 105,462 / 105,832 (99.65 %) | 99.744 % | 101,368 / 105,832 (95.78 %) | 98.668 % |
| 0.17.1 | 105,462 / 105,832 (99.65 %) | 99.744 % | 104,696 / 105,832 (98.93 %) | 99.921 % |
| 0.18.0, `lexicon=False` | 105,462 / 105,832 (99.65 %) | 99.744 % | 101,368 / 105,832 (95.78 %) | 98.668 % |
| 0.18.0 | 105,462 / 105,832 (99.65 %) | 99.744 % | 104,696 / 105,832 (98.93 %) | 99.921 % |
| 0.19.0, `lexicon=False` | 105,462 / 105,832 (99.65 %) | 99.744 % | 101,368 / 105,832 (95.78 %) | 98.668 % |
| 0.19.0 | 105,462 / 105,832 (99.65 %) | 99.744 % | 104,696 / 105,832 (98.93 %) | 99.921 % |

Every release is in this table or here: the numbers of 0.6.0 to 0.9.0 are
those of 0.5.0, in this table and in the next one (0.9.0 was measured), and
the numbers of 0.11.0 and 0.12.0 are those of 0.10.0 (both were measured).

The step of 0.14.0 is the loanwords: without the abbreviations, 13,214 of
31,416,125 occurrences are wrong, where 0.13.0 had 89,878, more than two thirds of
them `budjet` and its forms. No table can get below 7,529, since lex.uz itself
writes some words in two ways. 143 forms (2,583 occurrences) that 0.13.0 wrote as
lex.uz does now differ from it: in 107 of them (2,225 occurrences) lex.uz has the
new spelling more often (нефть 3,014 times, нефт 476), in 16 (267) as often or less
(дистрибьютор 19, дистрибютор 65), and in 20 (91) it has that form in the old
spelling only (лобектомиялар, next to лобэктомия).

In 0.15.0, 12,848 occurrences of the 31,416,125 are wrong. The names of places and
people bring 402 right (нью-йорк 392) and 3 wrong (ню-ёрк). Two choices of 0.15.0
differ from lex.uz on purpose: six forms in 33 occurrences are its own
misspellings, which the table now writes right (обект 20, объект here), and from
Cyrillic four forms in 32 occurrences have a double `ц`, which lex.uz writes `tss`
(кортина-дʼампеццо 20).

In 0.16.0, 12,824 are wrong: `reestri` (22), `soatsozlik` (4) and `bestsellerlar`
(2) are right now, and lex.uz has реэстридан and реэстрдан, misspelt, 4 times. The
abbreviations are in lowercase in this data and are not converted as
abbreviations; in capitals see [Abbreviations of Uzbek](protecting.md#abbreviations-of-uzbek).

In 0.17.0, 12,662 are wrong. The roots of scientific terms and the new forms in
`т` + `с` bring 124 forms right (447 occurrences). 55 forms (285 occurrences) that
were as in lex.uz differ from it now: it writes these terms without the `ц`, the `ь`
or the `э` of the root, as валгус for вальгус, сервикал for цервикал and
ларингектомия for ларингэктомия, or without another letter (абцесс for абсцесс).
Some of these roots it writes both ways (церебрал 249 times, серебрал 49).

In 0.17.1, 12,580 are wrong: five forms of `sokol` (цоколь, the ground floor) are
right now, 82 times, and `sokol` in lowercase is not where it stands for the abbreviation
СОКОЛ, 9 times. `Sokol` and `SOKOL` are the name, Сокол, as before. No other word of
lex.uz is written otherwise than in 0.17.0.

0.5.0 writes 30 forms (151 occurrences) right that 0.4.1 wrote wrong, and
10 (201 occurrences) differ from lex.uz that did not: seven are lex.uz's own
spellings without the tutuq that the review takes out (`tamirlash`
таьмирлаш 144, `qatiy` қатьий, `suniy` суньий, `taminot`, `mamuriy`, `tasiri`,
`tasiridan`), and three are words that lex.uz writes two ways, which the
first parts of compounds now write the other way (`kontrsiklik`, контрсиклик
12; `neoadyuvant`, неоадювант 12 against неоадъювант 66; `polisulfidlar`).

And on the 20 % of the stems that `tools/evaluate.py` holds out (8,471 of
42,845, with all their forms), with a table made without them, to see what
the table does to words it has not seen:

| | Cyrillic → `latin_1995`, forms | occurrences | `latin_1995` → Cyrillic, forms | occurrences |
| --- | ---: | ---: | ---: | ---: |
| 0.3.2 | 21,449 / 21,518 (99.68 %) | 99.956 % | 20,602 / 21,518 (95.74 %) | 99.032 % |
| 0.4.0, `lexicon=False` | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,604 / 21,518 (95.75 %) | 99.032 % |
| 0.4.0, a table without them | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,663 / 21,518 (96.03 %) | 99.045 % |
| 0.4.1, `lexicon=False` | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,605 / 21,518 (95.76 %) | 99.032 % |
| 0.4.1, a table without them | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,733 / 21,518 (96.35 %) | 99.148 % |
| 0.5.0, `lexicon=False` | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,605 / 21,518 (95.76 %) | 99.032 % |
| 0.5.0, a table without them | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,737 / 21,518 (96.37 %) | 99.149 % |
| 0.10.0, `lexicon=False` | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,605 / 21,518 (95.76 %) | 99.032 % |
| 0.10.0, a table without them | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,737 / 21,518 (96.37 %) | 99.149 % |
| 0.13.0, `lexicon=False` | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,605 / 21,518 (95.76 %) | 99.032 % |
| 0.13.0, a table without them | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,737 / 21,518 (96.37 %) | 99.149 % |
| 0.14.0, `lexicon=False` | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,605 / 21,518 (95.76 %) | 99.032 % |
| 0.14.0, a table without them | 21,453 / 21,518 (99.70 %) | 99.957 % | 20,806 / 21,518 (96.69 %) | 99.209 % |
| 0.15.0, `lexicon=False` | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,605 / 21,518 (95.76 %) | 99.032 % |
| 0.15.0, a table without them | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,806 / 21,518 (96.69 %) | 99.209 % |
| 0.16.0, `lexicon=False` | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,605 / 21,518 (95.76 %) | 99.032 % |
| 0.16.0, a table without them | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,805 / 21,518 (96.69 %) | 99.209 % |
| 0.17.0, `lexicon=False` | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,609 / 21,518 (95.78 %) | 99.033 % |
| 0.17.0, a table without them | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,981 / 21,518 (97.50 %) | 99.301 % |
| 0.17.1, `lexicon=False` | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,609 / 21,518 (95.78 %) | 99.033 % |
| 0.17.1, a table without them | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,981 / 21,518 (97.50 %) | 99.301 % |
| 0.18.0, `lexicon=False` | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,609 / 21,518 (95.78 %) | 99.033 % |
| 0.18.0, a table without them | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,981 / 21,518 (97.50 %) | 99.301 % |
| 0.19.0, `lexicon=False` | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,609 / 21,518 (95.78 %) | 99.033 % |
| 0.19.0, a table without them | 21,452 / 21,518 (99.69 %) | 99.956 % | 20,981 / 21,518 (97.50 %) | 99.301 % |

The loanwords of 0.14.0 are in that table too, and they were chosen by looking at
the errors on all of this data, so the rows from 0.14.0 on say less about words that
the table has not seen than the rows before them. So do those of 0.17.0: a root is
found in a word that is in no list, but each root was tried on all of this data.

The table made without them gains little on those forms: most words are
stems of their own, and a stem the table has not seen is written by the
rules. It has the medical stems, the review and the first parts of compounds
all the same, which are not held out; the forms it writes wrong that the
rules write right are lex.uz's less common spellings of three medical stems
and one compound, 4 forms in 20 occurrences: мўжизаси, ултра, консултант and
неоадювант (0.4.0: none; 0.4.1: the first three), and since 0.14.0 of the
loanwords too, 37 forms in 796 occurrences, нефт (476) first (0.16.0: 38, 798).
With the roots of 0.17.0 it is 57 forms in 934 occurrences in all, валгус and
лобектомиялар among them.
On the whole data, the table writes 309 forms (4,412 occurrences) wrong that the
rules write right (0.4.1: 105, 1,497; 0.5.0: 107, 1,518; 0.15.0: 257, 4,137;
0.16.0: 259, 4,141; 0.17.0: 308, 4,403): the less common spelling of a stem
the table has, such as автомобил (371 times, against автомобиль 16,367) and, of
the medical stems, серебрал (49, against церебрал 249). What is still wrong in
0.4.0 is mostly not the table's to fix: forms in fewer than 3 documents (611),
the less common of two Cyrillic forms of one Latin form (457), a Latin spelling
that is not the library's (260, such as `budjet` for бюджет, which 0.14.0 has),
abbreviations (113) and hyphenated words (102). The Cyrillic → Latin direction does not use the
table; it changes there only by the rules of
[the official dictionary](orthographies.md#two-spellings-from-the-official-dictionary).

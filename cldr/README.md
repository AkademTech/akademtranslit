# Uzbek, 2026 orthography — data for Unicode CLDR

Prepared by AkademTranslit (AkademTech) on 8 November 2026 as the data for a
CLDR ticket. The ticket and the proposal text are AkademTech's; this folder
holds the rules, the tests and the measurements behind them. The results,
the test files and the check were brought up to `akademtranslit` 0.3.2 on
26 November 2026; the transforms and collations are unchanged. On 4 December
2026 `proposed/` was added: the existing 1995 transform with its six defects
fixed and nothing else changed, for a ticket of its own (see "Ticket 1").
On 7 December 2026 the check was brought up to `akademtranslit` 0.4.0; the
numbers did not change. On 9 December 2026 it was brought up to 0.4.1, which
reads one more 2026 input (`rahatsizlantiradi`) with т + с before an Uzbek
suffix; the other numbers did not change. On 10 December 2026 it was brought
up to 0.5.0, which leaves a word with c or w as it is written and keeps a
Roman numeral of two letters or more in Latin before a suffix (`XIXda` →
`XIXда`); the check explains both (below), and the Cyrillic words of the
collation check are one fewer (598). On 14 December 2026 the two collation
options were replaced by one `uz` collation file with a `standard` (2026) and
a `traditional` (1995) collation, and the tutuq belgisi left to root order
(see "Collation"). The check was brought up to `akademtranslit` 0.6.0, whose
sort key puts the tutuq belgisi after the 28 letters, as root does: both
collations now give the library's order. Since 0.5.1 the library leaves a
word with a letter outside the Uzbek alphabet as it is written (`Nókis`);
the check explains it as before, and one fewer input has э where the library
writes е (139). With 0.6.1 the library reads `ʼ` and `ʻ` before a word as
quotes and two marks after `o` or `g` as one word; a character transform reads
each mark by itself, so the check explains such inputs by these rules (below)
and leaves words in quotes out of the collation word lists. With 0.8.0 the
library also reads a mark after `o` or `g` that closes a quote opened before
the same word as a quote, and with 0.9.0 one that closes a quote opened earlier
on its line; the check explains such inputs by that rule (below). With 0.12.0
the library keeps a closed list of technical abbreviations in Latin (`PDF`,
`HTML`); a transform has no word list, so the check takes the library's output
without that list, and its inputs and results stay as they were.

Law of the Republic of Uzbekistan No. ZRU-1184 (OʻRQ-1184; signed
21 October 2026, in force 22 April 2027; https://lex.uz/docs/-8548754)
changes four letters of the Uzbek Latin alphabet:
oʻ → ö, gʻ → ğ, sh → ş, ch → ç. The alphabet becomes A B D E F G Ğ H I J K L
M N O Ö P Q R S Ş Ç T U V X Y Z (28 letters) plus the tutuq belgisi ʼ (U+02BC).
CLDR today has the 1995 orthography only.

## Contents

| Path | What |
| --- | --- |
| `transforms/uz_Latn_1995-uz_Latn_2026.xml` | new: 1995 ↔ 2026, both directions |
| `transforms/uz_Cyrl-uz_Latn_2026.xml` | new: Cyrillic ↔ 2026, both directions; based on the existing `uz_Cyrl-uz_Latn` |
| `collation/uz.xml` | the `uz` collation: `standard` for the 2026 orthography, with the 1995 oʻ and gʻ as variants of ö and ğ; `traditional`, the existing rules unchanged, for 1995 data |
| `collation/uz_Cyrl.xml` | new: Uzbek Cyrillic alphabetical order |
| `exemplars.md` | exemplar characters to enter in the Survey Tool |
| `tests/cldr/` | test cases in CLDR's `common/testData/transforms` format |
| `tests/*.tsv`, `tests/collation-*.txt` | the same cases with ids; sorted word lists |
| `tests/check-report.txt` | the output of the check below |
| `tools/check_cldr.py` | the check |
| `reference/` | the current CLDR files these build on, unchanged |
| `proposed/uz_Cyrl-uz_Latn.xml` | ticket 1: the existing `uz_Cyrl-uz_Latn` (1995) with its six defects fixed; tests `tests/cldr/uz-Latn-t-uz-Cyrl.txt`, `tests/cldr/uz-Cyrl-t-uz-Latn.txt` and the `.tsv` files of the same names |

`reference/` was taken from `unicode-org/cldr`, branch `main`, on 8 November
2026:

```
8faa52fe0086206f1556700b8cad03f91135817b59acdffd9f46fc03054afd0c  reference/uz_Cyrl-uz_Latn.xml   (common/transforms/)
a6bcec2e3cb99486882f310685fe3ec8f643e4918acf613ca01d62467fcc195e  reference/collation_uz.xml      (common/collation/uz.xml)
```

## Identifiers

Following UTS #35 (General, "Transforms"): source and target are locale
identifiers, and the BCP 47 alias reverses the order around `-t-`.

| Transform | `alias` | `backwardAlias` |
| --- | --- | --- |
| `uz_Latn_1995-uz_Latn_2026` | `uz-Latn-2026-t-uz-latn-1995` | `uz-Latn-1995-t-uz-latn-2026` |
| `uz_Cyrl-uz_Latn_2026` | `uz-Latn-2026-t-uz-cyrl` | `uz-Cyrl-t-uz-latn-2026` |

The aliases need the variant subtags `1995` and `2026` for `uz` in the IANA
Language Subtag Registry. They were requested on the ietf-languages list on
22 October 2026 (revised on 25 October). On 9 November 2026 the Language
Subtag Reviewer posted the proposed records, unchanged from the request, and
extended the review period to 15 November 2026, Anywhere on Earth. On
18 November 2026 the Reviewer approved them, unchanged
(https://mailarchive.ietf.org/arch/msg/ietf-languages/ADDgtJg5pZ1GMiGsc3pa59aB-V4/),
and IANA added them to the Language Subtag Registry the same day
(`Added: 2026-11-18`, registry `File-Date: 2026-11-18`). The records below
are as registered.

| Subtag | Description | Prefix | Comments |
| --- | --- | --- | --- |
| `1995` | Uzbek Latin orthography of 1995 | `uz`, `uz-Latn` | Uzbek Latin orthography with the digraphs sh and ch and the letters oʻ and gʻ |
| `2026` | Uzbek Latin orthography of 2026 | `uz`, `uz-Latn` | Uzbek Latin orthography with the letters ö, ğ, ş and ç in place of oʻ, gʻ, sh and ch |

The existing transform calls the 1995 orthography plain `uz_Latn`. The new
files name it `uz_Latn_1995`, so that `uz_Latn` can later follow whichever
orthography is in common use.

## The transforms

### 1995 ↔ 2026

- The four letters. Going back to 1995, the second letter of SH and CH is
  capital next to another capital (ŞOŞIMOVA → SHOSHIMOVA, IŞ → ISH) and small
  otherwise (Şoşimova → Shoshimova, Ş. → Sh.).
- A real s + h: written sʼh in 1995 (Isʼhoq), plain sh in 2026 (Ishoq), where
  ş is the digraph.
- Input marks, 1995 → 2026: after o or g any apostrophe-like mark
  (ʻ ʼ ‘ ’ ' \` ´ ʹ) is read as the turned comma of oʻ or gʻ; between other
  letters it is the tutuq belgisi. The standard `uz` collation already treats
  o' and o‘ as oʻ for the same reason: people type them.
- Input marks, 2026 → 1995: the 2026 orthography has no turned comma, so a mark
  inside a word is the tutuq belgisi (except after o or g).
- ō and ǒ are read as ö, as in the AkademTranslit library.
- ș (s with a comma below, U+0219), which many fonts draw like ş, is read as ş.

Both directions are lossless for text in canonical form.

### Cyrillic ↔ 2026

The existing `uz_Cyrl-uz_Latn` with these changes:

- ў → ö, ғ → ğ, ш → ş, ч → ç. These are single letters, so the Sh/SH and Ch/CH
  case rules are gone.
- с + ҳ → sh. The 1995 transform writes it as sh too, which reads back as ш
  (Исҳоқ → Ishoq → Ишоқ); in 2026 sh is unambiguous, so Исҳоқ round-trips.
- Ё Ю Я Ц and the word-initial Е: both Latin letters capital only next to
  another capital, so initials are Yo. Yu. Ya. Ts. Ye. (the existing transform
  gives YO. YU. …).
- ь before о → y (бульон → bulyon, павильон → pavilyon); elsewhere ь is
  dropped, as before. The existing transform drops it before о too (bulon).
- Latin → Cyrillic: e is э at the start of a word and after a vowel, and е
  elsewhere (tezda → тезда, poeziya → поэзия). After a vowel and before v it
  is е, so surnames romanized the Russian way keep their Cyrillic form
  (Aliev → Алиев; the standard Aliyev gives the same). yö is йў
  (yöl → йўл); t before ş is т (adabiyotşunos → адабиётшунос); an
  apostrophe-like mark inside a word is the tutuq belgisi.
- A word boundary is "not a letter and not a combining mark". The rules run on
  NFD text, where ş is s + U+0327; with the existing `[:^L:]` boundary, Алишер
  would come out as Alişyer.

## Collation

`collation/uz.xml` holds two collations.

**`standard` — the 2026 orthography.** `&G<ğ`, `&O<ö`, `&S<ş<ç` give the
alphabet of Law No. O'RQ-1184: A B D E F G Ğ H I J K L M N O Ö P Q R S Ş Ç T U
V X Y Z. The tutuq belgisi ʼ (U+02BC) needs no rule: root gives it a primary
weight after the Latin letters, which is where the law lists it, so maʼno
sorts after mazza and before me.

For the transition years, the 1995 spellings of ö and ğ are tertiary variants
of them: oʻ, o‘ and o'' after ö, and the same for Ö, ğ and Ğ (U+02BB, U+2018
and U+0027; a pair of apostrophes encodes one). So 1995 and 2026 text sort
together. sh and ch do not contract: in 2026 text s + h is a real sequence
(Ishoq, ashob, Ishoqov), and ş and ç are letters of their own. A 1995 word with
sh or ch therefore sorts under s or c; data in the 1995 orthography as a whole
has `traditional`.

**`traditional` — the 1995 orthography.** The existing CLDR rules, unchanged
(the `<cr>` of `reference/collation_uz.xml`): oʻ gʻ sh ch after z. For older
data in the 1995 orthography; BCP 47 `uz-u-co-trad`.

**`uz_Cyrl`** (`collation/uz_Cyrl.xml`, new): Ё after Е, and Ў Қ Ғ Ҳ after Я,
as in the Uzbek Cyrillic alphabet. There is no `uz_Cyrl` collation today, so
root order applies: ё sorts as a variant of е, and ў қ ғ ҳ right after у к г х.

## Results

ICU 74.2 (Unicode 15.1), `akademtranslit` 0.10.0 and its golden vectors
(1318 inputs; plus 720 inputs in the 2026 orthography: the golden ones and the
library's 2026 output for every Cyrillic and 1995 input). The library's output
is taken with `protect=False`, since the transforms protect nothing (URLs,
tokens such as pH), and its Cyrillic with `lexicon=False`, since a transform
has no word list (below). Full output: `tests/check-report.txt`. With 0.3.2
to 0.7.0 the numbers were the same, apart from the inputs of 0.4.1, 0.5.0,
0.5.1, 0.6.1, 0.8.0 and 0.9.0 above and the collation rows. With 0.3.1 (1188 inputs) the kinds of difference
were the same, apart from the rules of the library that are new in 0.3.2
(below). 0.10.0 gives the same results as 0.9.0: its 56 new inputs test only
`normalize` (tags `normalize-letters` and `normalize-signs`), are not Uzbek
text, and are left out.

| Check | Result |
| --- | --- |
| 1995 → 2026, against the library | 700 inputs; 16 differ, explained: a mark after o or g that closes a quote (12); a word in quotes (2); a lone mark; a word with c or w |
| 2026 → 1995, against the library | 720 inputs; 14 differ, explained: a mark after o or g that closes a quote (10); a word in quotes (2); a text with ō and a word with sh, which the library reads word by word; a word with c or w |
| Cyrillic → 2026 = existing `uz_Cyrl-uz_Latn` then 1995 → 2026 | 473 inputs; 16 differ, all intended: с + ҳ (4), ь before о (7), a single capital Е Ё Ю Я Ц (5) |
| Cyrillic → 2026 → Cyrillic | 375 of 473 come back unchanged; the existing Cyrillic → 1995 → Cyrillic: 296 |
| 2026 → 1995 → 2026 | 692 of 720 unchanged; 13 are ō ǒ ș, which come back as ö ş; 1 has an apostrophe written ' in a word with c or w, which comes back as ʼ; 14 have a mark after o or g that closes a quote, which comes back as ö ğ |
| Collation, `uz` `standard` | 2026 words: 718, same order as the library (`latin_2026`) |
| Collation, `uz` `traditional` | 1995 words: 719, same order as the library (`latin_1995`) |
| Collation, `uz_Cyrl` | 685 words, same order as the library |
| Ticket 1, Cyrillic → 1995, proposed against existing | 473 inputs; 19 differ, all one of the defects: с + ҳ (4), ь before о (7), a capital written with two letters (8) |
| Ticket 1, 1995 → Cyrillic, proposed against existing | 676 inputs with letters; 242 differ, all one of the defects: e after a consonant (135), an apostrophe after o or g (95), y before oʻ (7), s + ʼ + h (5) |
| Ticket 1, э where the library writes е | existing 158 of 676, proposed 0 of 676 |
| Ticket 1, Cyrillic → 1995 → Cyrillic | existing 296 of 473 come back unchanged, proposed 372 of 473 |

The test files in `tests/` are the output of the proposed rules under ICU. The
check regenerates them and fails if they change.

### Rules of the library that the transforms do not have

Since 0.3.2 the library applies three rules that look at whole words and the
text around them. A character transform cannot apply them, and they are not
part of this proposal. The check counts a difference as explained when these
rules are all of it: 9 of 473 Cyrillic inputs and 47 of 720 2026 inputs
converted to Cyrillic (one of the 47 also has a word with c or w, below).

- Dates. Cyrillic writes no hyphen after the number of a year or of a day of
  the month (`1956 йил 22 сентябрь`), Latin writes one (`1956-yil
  22-sentabr`). The library changes the separator only when a date moves
  between Cyrillic and Latin.
- Month names. The 2026 orthography writes `sentabr` and `oktabr`; Cyrillic
  writes `сентябрь`, `октябрь` and the other months with ь when they stand
  without a suffix.
- Roman numerals. Converting Latin to Cyrillic, the library keeps a Roman
  numeral in Latin letters (`XIX asr` → `XIX аср`). Two letters or more are
  always a numeral; one letter (`I`, `V`, `X`) only by the words around it,
  so `V asr` → `V аср` but `V harfi` → `В ҳарфи`. From 0.5.0 a numeral of
  two letters or more stays Latin before a suffix too (`XIXda` → `XIXда`).

The transforms convert these words letter by letter, as the existing
`uz_Cyrl-uz_Latn` does.

From 0.4.0 the library also writes some words from Latin in Cyrillic by a
table of stems made from the Cyrillic and Latin texts of lex.uz (`albom` →
`альбом`, `sirk` → `цирк`): their Cyrillic spelling cannot be read from the
Latin letters. A transform has no word list, so the check takes the library's
Cyrillic with `lexicon=False`, and the table does not count. The official
foreign names of 0.8.0 and 0.9.0 (`Botsvana` → `Ботсвана`, `Polsha` → `Польша`) are part of the same table
and do not count either.

From 0.5.0 the library leaves a word with c or w (a c not before h) as it is
written, from Latin to Cyrillic and between the Latin orthographies
(`Facebook`, `abcd`): neither letter is in the Uzbek alphabet, and converting
the other letters would mix two scripts in one word. The transforms convert
such a word letter by letter. The check takes the transform's output for each
such word, puts the word back as it is written and counts the difference as
explained when nothing else is left: 1 input each way between 1995 and 2026
and 12 of 720 2026 inputs converted to Cyrillic.

From 0.6.1 the library reads `ʼ` and `ʻ` before a word as quotes, not letters
of it (`ʼYerʼ` → `ʼЕрʼ`; a transform gives `ЪЕръ`), and two marks after `o`
or `g` before a letter as one word, the turned comma and the tutuq belgisi
(`mo''jiza` → `мўъжиза`). A character transform reads each mark by itself.
The check counts a difference as explained by these rules when the input has
a mark before a word or two marks after `o` or `g`: 1 input each way between
1995 and 2026, 10 of 720 2026 inputs converted to Cyrillic and 1 Cyrillic input. A word in quotes is not an entry
of a sorted word list, so the collation check leaves out the words that begin
with `ʼ` or `ʻ`; the library's `sort_key` reads them without the quotes.

From 0.8.0 the library reads a mark after `o` or `g` as a quote when it closes
a quote opened before the same word and a space, a punctuation mark or the
end of the text follows it (`'ma'no'` → `'maʼno'` in 2026, `'маъно'`; a
transform gives `'maʼnö`). From 0.9.0 it pairs the quotes of a line: the mark
closes a quote opened earlier on its line (`'Yaxshi boʻling' dedi` →
`'Yaxşi böling' dedi`; a transform gives `'Yaxşi bölinğ dedi`), and a mark
after `o` or `g` before the closing quote is a letter's (`'Sogʻ boʻl' dedi` →
`'Soğ böl' dedi`). The check counts a difference as explained by this rule
when the library pairs such a mark in the input (its own pairing,
`rules._closers`): 12 inputs 1995 → 2026 and 10 inputs 2026 → 1995, and 14
of 720 2026 inputs in the round trip 2026 → 1995 → 2026, where the mark comes
back as the ö or ğ of the letter before it.

## Left as in the existing transform

Three choices follow the existing `uz_Cyrl-uz_Latn` rather than the rules of
the AkademTranslit library, because CLDR's guidelines put a lossless round
trip first for script transliterations. The numbers are the differences from
the library. The library's rules are meant to follow the 1995 spelling rules
(Cabinet of Ministers resolution No. 339 of 24 August 1995,
https://lex.uz/docs/-1625271); that has not been checked against the text of
the resolution.

| | Existing transform and this proposal | AkademTranslit library | Differences |
| --- | --- | --- | --- |
| ц | always ts: tsirk, funktsiya | s at the start of a word and after a consonant: sirk, funksiya; ts after a vowel (litsey), but s at the end of a word, also before a suffix (marganes, şpris, şprisni) | 33 of 466 Cyrillic inputs |
| ъ | always ʼ: obʼyekt, möʼjiza | dropped before е ё ю я after a consonant, and after ў: obyekt, möjiza | 9 of 466 |
| Latin ts | always ц: ketsa → кеца | т + с before an Uzbek suffix: ketsa → кетса | 58 of 681 2026 inputs |

Following the library would make Cyrillic → Latin closer to published
spelling, but those words would no longer come back to the same Cyrillic. The
choice is CLDR's; the library's behaviour is documented in its README.

## Defects in the existing `uz` transforms

Outside the 2026 proposal, but found by the same check. All are in the current
`uz_Cyrl-uz_Latn` (CLDR `main`, unchanged from 8 November to 4 December 2026;
identical to the one in ICU 74.2 on all 1256 golden inputs, both directions):

1. Latin → Cyrillic writes e as э after a consonant too: tezda → тэзда,
   Oʻzbekiston → Ўзбэкистон, kelajak → кэлажак. Of 648 golden 1995 inputs
   that contain letters, 141 have э where the library writes е (check,
   section "Ticket 1"; with 0.6.0, 139 of 639; with 0.5.0, 140).
2. yoʻl → ёʻл (should be йўл): yo is taken before oʻ.
3. Исҳоқ → Ishoq, which reads back as Ишоқ. The 1995 orthography writes
   Isʼhoq; Isʼhoq → Исъҳоқ.
4. Initials: Ш. Рашидов → SH. Rashidov (should be Sh.).
5. An ASCII apostrophe is not read as part of oʻ or gʻ: o'zbek → о'збэк.
6. ь before о is dropped: бульон → bulon (should be bulyon).

The new transforms do not have 1–4 and 6, and the 1995 → 2026 transform reads o'
and g' as oʻ and gʻ.

## Ticket 1: the existing 1995 transform, fixed

`proposed/uz_Cyrl-uz_Latn.xml` is `reference/uz_Cyrl-uz_Latn.xml` with the six
defects above fixed, by the same rules as the 2026 transform, and nothing else
changed: the 1995 orthography, ц, ъ and Latin ts stay as they are (see "Left
as in the existing transform"). A comment at the head of its rules lists the
changes; `diff reference/uz_Cyrl-uz_Latn.xml proposed/uz_Cyrl-uz_Latn.xml`
shows them.

The check (section "Ticket 1") runs the existing and the proposed rules on
the same golden inputs in one run and sorts every difference between them by
defect; a difference of any other kind fails the check. The numbers are in
the table under "Results". The test files `tests/cldr/uz-Latn-t-uz-Cyrl.txt`
(Cyrillic → 1995) and `tests/cldr/uz-Cyrl-t-uz-Latn.txt` (1995 → Cyrillic)
are the output of the proposed rules under ICU.

## Running the check

```bash
pip install PyICU akademtranslit==0.10.0    # PyICU needs the ICU library
python tools/check_cldr.py PATH/TO/golden    # golden/ of the akademtranslit repository
python tools/check_cldr.py PATH/TO/golden --write-tests
```

The installed `akademtranslit` must be the version of the newest
`golden-<version>.json` in that folder; otherwise the check stops at once.
Exit code 0 means every difference is one of the explained kinds and the test
files match.

## Licence

The files in `transforms/`, `collation/`, `proposed/` and `reference/` are
CLDR data or derived from it, under the Unicode License v3, and keep its
notice. The Unicode License v3 is in [LICENSE](LICENSE), copied from the
`unicode-org/cldr` repository (`LICENSE`, branch `main`, 11 November 2026). The check and the test
cases are AkademTranslit's (MIT). A pull request to `unicode-org/cldr` needs a
Unicode Contributor License Agreement (individual or corporate) on file first.

# Abbreviations of Uzbek, December 2026

`abbreviations.tsv` lists 46 abbreviations in the three orthographies (41 in
0.16.0; `MET`, `MGES`, `REV`, `TAXE` and `VEJX` since 0.17.0). The
letters of one alphabet do not give the other: `YTT` is ЯТТ, from *yakka*, `TDYU`
ТДЮУ, `GES` ГЭС, `DTS` ДТС and not ДЦ, `DXX` ДХХ and not the numeral 520, and
МЧЖ is `MChJ` in the 1995 Latin alphabet and `MÇJ` in that of 2026.

## Source

23 are marked `lex.uz`: they are taken from pairs of one document in both
alphabets on lex.uz (`evaluation/lexuz-2026-12/` has the counts). lex.uz does
not always write them alike: МЭК and МЕК, ГЭС and ГЕС.
The other 23, marked `team`, are AkademTranslit's choice, December 2026, from
general knowledge.

БЮД (*bojxona yuk deklaratsiyasi*) is not in the list. lex.uz writes it `BYD` and
`BYUD`, and in other text `BYD` is mostly the make of cars. So `BYD` stays as it is
in every direction, in `TECHNICAL_ABBREVIATIONS`, and БЮД is `BYUD` by the rules.

## Format

UTF-8 TSV: a comment line starting with `#`, a header, then one row per
abbreviation, sorted by the Latin.

| Column | Content |
| --- | --- |
| `latin_1995` | the abbreviation in the 1995 Latin alphabet |
| `cyrillic` | in Cyrillic |
| `latin_2026` | in the 2026 Latin alphabet: `latin_1995` by the rules |
| `source` | `lex.uz` or `team` |
| `meaning` | what it stands for, in Uzbek |

## How the library uses it

`UZBEK_ABBREVIATIONS` of `src/akademtranslit/tables.py` and `js/src/tables.js`
has the same pairs (a test compares them, and the 2026 column with what the
library writes). `convert` finds them in every direction, whatever `lexicon` is.
An abbreviation is found in capitals only, as the list writes it or all in
capitals (`MChJ`, `MCHJ`), alone or before a suffix: `YTTlar` ЯТТлар, `YTTLAR`
ЯТТЛАР. `ytt`, `Ytt` and `ges` are read by the rules. `DXX` and `MXX` are numerals
before *yil*, *asr*, *bob*, *jild* and *tom*, and in a series with another
numeral.

`normalize` and `sort_key` do not use the list: ЯТТ and `YTT` have different keys.

## License

The same as the repository: MIT.

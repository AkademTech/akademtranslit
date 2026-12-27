# Names of places and of people, December 2026

`names.tsv` lists 101 names in the 1995 Latin alphabet with their Cyrillic.
Each but `Sokol` has a letter in Cyrillic that its Latin spelling does not show: `ь`
(`Marsel` Марсель), `ц` (`Syurix` Цюрих), `й` (`Nyu-York` Нью-Йорк), `ё`
(`Kyoln` Кёльн), `э` (`Uels` Уэльс), or `т` + `с` where the rules read `ц`
(`Irkutsk` Иркутск). Ten of the last kind are of 0.16.0: `Betsi`, `Bratsk`,
`Bratskiy`, `Getsbi`, `Massachusets`, `Massachusetts`, `Portsmut`, `Robertson`,
`Uotson` and `Vatson`. `Sokol` (Сокол) is of 0.17.1: `sokol` in lowercase is
цоколь, and the name must not become that. The other 90 are of 0.15.0.

## Source

AkademTranslit's choice, December 2026, from general knowledge: 71 places, 19
people known by one name, and 11 first names. No list was copied. lex.uz has
three of them (`evaluation/lexuz-2026-12/`): `nyu-york` нью-йорк 392 times and
ню-ёрк 3 times, `syurix` цюрих twice, and `versal`, which there is an ordinary
word, версал, 3 times.

## Format

UTF-8 TSV: a comment line starting with `#`, a header, then one row per name,
sorted by the Latin.

| Column | Content |
| --- | --- |
| `latin_1995` | the name in the 1995 Latin alphabet |
| `cyrillic` | its Cyrillic |
| `kind` | `place`, `person` or `first-name` |
| `case` | `any`: found in lowercase too. `capital`: only with its first letter a capital, or all in capitals |

`capital` is for the first names, for `Versal`, since `versal` in lowercase
is another word, for the ten names of 0.16.0, and for `Sokol`. From Cyrillic Массачусетс comes
as `Massachusets`; `Massachusetts` is there for texts that have it so.

## How the library uses it

`KNOWN_NAMES` of `src/akademtranslit/tables.py` and `js/src/tables.js` has the
same names (a test compares them). `convert` finds them with its table
(`lexicon=True`), and `convert_name` always, in any case. A name is found whole,
alone or before Uzbek suffixes. A `ь` that ends it is written in the name alone
and goes before a suffix, as in the loanwords: `Marsel` Марсель, `Marselga`
Марселга. So `Mendeleyev`, `Kazanova` and `Bazelyuk`, which only begin like a
name of the list, are written by the rules.

## License

The same as the repository: MIT.

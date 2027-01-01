# The names of people

- [The name in a field](#the-name-in-a-field): `convert_name`
- [ASCII for names and logins](#ascii-for-names-and-logins): `to_ascii`

## The name in a field

`convert` reads a text. The name in a field of a form, a table or a card is not
a text, and `convert_name` (0.12.0) reads it by the rules of names:

```python
>>> from akademtranslit import convert, convert_name
>>> convert_name("Elena Egorova", target="cyrillic")
'Елена Егорова'
>>> convert_name("ʻAli Karimov I", target="cyrillic")
'Али Каримов И'
>>> convert_name("Eshmatov Sh. Oʻ.", target="cyrillic"), convert_name("Эшматов Ш. Ў.")
('Эшматов Ш. Ў.', 'Eşmatov Ş. Ö.')
>>> convert_name("Vasilyeva Olga I, MBA", target="cyrillic"), convert("Vasilyeva Olga I, MBA", target="cyrillic")
('Васильева Ольга И, MBA', 'Василева Олга I, МБА')

```

`source` and `target` are those of `convert`, and there are no other arguments.
The letters and their case are as in `convert` (`oʻgʻli`, `qizi`, a surname with a
hyphen); only these points differ:

| In a name | `convert_name` | `convert` |
| --- | --- | --- |
| A Russian name that begins with `E` | `Elena` → `Елена` | `Элена` |
| Any other one, as before | `Elbek` → `Элбек` | `Элбек` |
| The `ь` of a Russian name (0.13.0) | `Vasilyeva Olga` → `Васильева Ольга` | `Василева Олга` |
| `PhD`, `DSc`, `MD` and `MBA` stay (0.13.0) | `Karimov I, MBA` → `Каримов И, MBA` | `Каримов I, МБА` |
| A mark before a word is dropped, with the quote that closes around that word | `ʻAli`, `'Ali'` → `Али` | `ʻАли`, `'Али'` |
| The 101 names of places and people of the table are found in any case (0.15.0) | `albert` → `альберт` | `алберт` |
| The table of stems is not used | `Unsiya` → `Унсия` | `Унция` |
| One letter is an initial, not a Roman numeral | `Karimov I` → `Каримов И` | `Каримов I` |
| `LI`, `DI` in capitals are names; `II`, `III`, `IV` are numerals | `LI VIKTOR` → `ЛИ ВИКТОР` | `LI ВИКТОР` |
| No technical abbreviations and names, no abbreviations of Uzbek (0.16.0), no protected spans, no dates | `RAM KARIMOV` → `РАМ КАРИМОВ` | `RAM КАРИМОВ` |

The Russian names are a closed list of 24 beginnings, `RUSSIAN_E_NAMES` in
`tables.py`: `Elena Ekaterin Evgen Egor Elizavet Efim Evdokiy Evdokim Elisey
Elisee Emelyan Eremey Eremin Ermol Ermak Erofe Efrem Efrosin Ershov Evse Eltsin
Esenin Elagin Esipov`. A word that begins so has `Е`, and the beginning is spelled
as Russian spells it (`Eltsin` → `Ельцин`, `Emelyanov` → `Емельянов`); with
`Ye` (`Yelena`) the result is the same.

The `ь` of a Russian name is not in its Latin spelling. It is written (0.13.0):

- before `-yev`, `-yeva`, `-yevich` and `-yevna` after a consonant: `Grigoryevna` →
  `Григорьевна`. After a vowel there is none: `Hojiyev` → `Ҳожиев`;
- before `-yov` and `-yova` after `v` and `b`: `Solovyov` → `Соловьёв`, but
  `Kovalyov` → `Ковалёв`;
- in `-lsk-`, `-lshansk-` and `-lshevsk-`: `Belskiy` → `Бельский`;
- in the names of a closed list, whole: `Olga Natalya Tatyana Darya Sofya Marya Ilya
  Ilyich Ilich Ilyin Ilyina Ilyinichna Kuzma Kuzmin Kuzmina Kuzmich Dyachenko
  Kovalchuk`; as a beginning: `Lukyan- Ulyan- Tretyak- Dyak- Melnik-`; and at the
  end of `Igor Lyubov Gogol Ravil Shamil Kamil Marsel Emil Rafael`. `Komil`,
  `Maryam` and `Ilyos` are other names, and have none.

A case ending may follow (`Vasilyevaga` → `Васильевага`, `Olganing`). Before one, the
`ь` that ends a name goes, as it does in the names of the months: `Игорь`, `Игорга`.

This is a rule, and it does not guess. **It does not replace the spelling in a
passport**: where a document has the name in the other alphabet, take it from
there. What the rule cannot know:

- a `ь` that is in none of the rules above: `Ilyinskiy` → `Илйинский`;
- which of two names is meant: `Ilich` is always `Ильич`, and `Kamil` `Камиль`;
- a degree in another spelling (`PHD`, `Ph.D.`), whose letters are converted;
- whether the initial `E.` is `Е.` or `Э.`: it is `Э.`;
- a name with a letter Uzbek does not have stays as it is (`Victor`, `McDonald`),
  and so do two letters or more of `I`, `V` and `X`, even if they are a surname
  (`XI`);
- quotes around more than one word: `'Ali Karimov'` loses only the first;
- the way back: `Елена` is `Yelena` in Latin.

## ASCII for names and logins

`to_ascii` writes a name in plain ASCII, for logins, file names and systems
that take nothing else:

```python
>>> from akademtranslit import to_ascii
>>> to_ascii("Чўлпон"), to_ascii("Çölpon"), to_ascii("Gʻafur Gʻulom")
('Cholpon', 'Cholpon', 'Gafur Gulom')

```

It converts the text to the 1995 orthography with `to_latin`, keeping protected
spans, so `McDonald` keeps its case. Then it writes `oʻ` and `gʻ` as `o` and
`g`, and any `ş ç ğ ö` still there as `sh ch g o`; a capital `Ş` or `Ç` is
`SH` or `CH` when the character before or after it is a capital, `Sh` or `Ch`
otherwise. It removes the tutuq belgisi and the other apostrophe marks, takes
the accents off other letters (`é` → `e`), and writes the letters that Uzbek
does not have as the key of `normalize` does (0.12.0; see
[Build a cross-script search key](search-key.md#build-a-cross-script-search-key)):
those of Karakalpak, Kazakh, Turkish, Polish and others. A letter
that no table has, of Greek or Chinese for example, becomes `?`, one for each,
so a name that lost letters shows it: look for `?` in the result before you
use it as a login or a file name. Before 0.12.0 both kinds were removed without
a sign (`Nkis`, `rgench`):

```python
>>> to_ascii("Нөкис"), to_ascii("Үргенч"), to_ascii("Łódź")
('Nokis', 'Urgench', 'Lodz')
>>> to_ascii("Ελένη Каримова")
'????? Karimova'

```

A sign that is not ASCII, such as `«` or `—`, is removed as before. Case,
spaces, digits and ASCII punctuation stay. A date that Latin
writes with U+2011 NON-BREAKING HYPHEN (from U+00A0 NO-BREAK SPACE in
Cyrillic; see [Dates and month names](orthographies.md#dates-and-month-names)) keeps a plain hyphen, from 0.3.2, and
U+00A0 is a space:

```python
>>> to_ascii("1956\N{NO-BREAK SPACE}йил 22\N{NO-BREAK SPACE}сентябрь")
'1956-yil 22-sentabr'

```

| Input | Output |
| --- | --- |
| Шавкат, Şavkat | Shavkat |
| Oʻktam | Oktam |
| Gʻafur Gʻulom | Gafur Gulom |
| Isʼhoq, Исҳоқ | Ishoq |
| Ёқуб | Yoqub |
| Çölpon | Cholpon |
| José | Jose |
| ŞOŞIMOVA | SHOSHIMOVA |
| Ўзбекистон | Ozbekiston |
| McDonald | McDonald |
| Тошкент ŞAHAR | Toshkent SHAHAR |

This is a project scheme, not a passport standard. Its tables, `ASCII_SCHEME`
and `ASCII_CAPITALS` in `tables.py`, change only in a major release.

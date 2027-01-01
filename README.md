# AkademTranslit

Uzbek transliteration across three orthographies — Cyrillic, the 1995 Latin
alphabet, and the 2026 Latin alphabet — plus a normalization key that makes one
word searchable across all three, and alphabetical sorting in each.

Pure Python, standard library only, no dependencies.

```python
>>> from akademtranslit import to_latin, to_cyrillic, convert, normalize
>>> to_latin("Тошкент давлат университети")
'Toşkent davlat universiteti'
>>> to_latin("Тошкент давлат университети", variant="latin_1995")
'Toshkent davlat universiteti'
>>> to_cyrillic("Oʻzbekiston Respublikasi")
'Ўзбекистон Республикаси'
>>> normalize("Şoşimova") == normalize("Shoshimova") == normalize("Шошимова")
True

```

## Why

Uzbek is written three ways at once, and will be for years.

Cyrillic carries the archives, the older scholarly record and a large share of
the press. The Latin alphabet adopted in 1993 and revised in 1995 carries
official documents and most of the web; it writes four sounds with digraphs and
modifier marks — `sh`, `ch`, `gʻ`, `oʻ`. The 2026 alphabet, set by Law No.
O'RQ-1184 (signed 21 October 2026, in force from 22 April 2027), replaces those
four with single letters — `ş`, `ç`, `ğ`, `ö` — giving 28 letters plus the
tutuq belgisi.

For a reader this is an inconvenience. For a search index it is a correctness
problem: the same author, journal or institution arrives spelled three
different ways in three different records, and string equality finds none of
the matches. `Шошимова`, `Shoshimova` and `Şoşimova` are one person.

This library does separate jobs, and keeping them separate is the point:

- **Transliteration** (`to_latin`, `to_cyrillic`, `convert`) — display-grade,
  preserves case and punctuation, and leaves URLs, markup, placeholders and
  the like alone. Use it to show text to people and to migrate a corpus from
  one alphabet to another.
- **Normalization** (`normalize`) — deliberately lossy, produces a match key
  nobody should ever display. Use it for search, deduplication and equality.
- **Sorting** (`sort_key`) — the alphabetical order of each orthography, which
  code-point order gets wrong in all three.
- **Documents** (`akademtranslit.documents`) — the text of a DOCX, PPTX, XLSX,
  ODT, ODP, ODS, EPUB, HTML page, subtitles or a file of translations converted,
  with the rest of the file as it is.
- **Words** — the word of a list that a form belongs to (`stems`), and where a
  word may be divided at the end of a line (`syllables`, `hyphenate`).
- **Mending** (`mend`) — a text copied from a PDF put together again, before it
  is converted: `bo ‘yicha`, and a word cut at the end of a line.

## Install

```bash
pip install akademtranslit
```

Requires Python 3.9 or newer. No dependencies.

## Usage

### Convert between the three orthographies

```python
>>> from akademtranslit import convert
>>> convert("Тошкент", source="cyrillic", target="latin_2026")
'Toşkent'
>>> convert("Toshkent", source="latin_1995", target="latin_2026")
'Toşkent'
>>> convert("Toşkent", source="latin_2026", target="cyrillic")
'Тошкент'

```

`source` defaults to `"auto"`, which reads each word in the orthography it
shows (see the next section), and `target` defaults to `"latin_2026"`.

### Text in more than one orthography

With `source="auto"`, each word is read in the orthography it shows:

| A word with | is read as |
| --- | --- |
| a Cyrillic letter | `cyrillic` |
| `ş`, `ç`, `ğ` or `ö` (or `ș`, see "Other forms of `ö` and `ş`") | `latin_2026` |
| `oʻ` or `gʻ`, with any apostrophe mark | `latin_1995` |
| o with macron or o with caron | `latin_2026`, without counting below |
| `sh` or `ch` only, or none of these | the Latin orthography of the text |

The Latin orthography of the text is `latin_2026` when the words with
`ş ç ğ ö` outnumber those with `oʻ`, `gʻ`, `sh` or `ch`, or equal them with no
`oʻ` or `gʻ` in the text; otherwise it is `latin_1995`. Words with o with
macron or o with caron are not counted, since foreign names carry them too.
So one foreign word does not turn a 1995 text into 2026, and the words of a
2026 text that show nothing are read as 2026:

```python
>>> from akademtranslit import to_cyrillic, to_latin
>>> to_cyrillic("Gödel teoremasi Toshkentda shu yil oʻqitiladi")
'Гўдел теоремаси Тошкентда шу йил ўқитилади'
>>> to_latin("Ishoq Şoşimov Toşkentda yaşaydi", variant="latin_1995")
'Isʼhoq Shoshimov Toshkentda yashaydi'

```

A Latin word in Cyrillic text is converted when it shows its orthography. A
text is mostly Cyrillic when it has a Cyrillic word and no more Latin words
than Cyrillic ones; converted to Cyrillic, it keeps the Latin words that show
nothing as they are, so a name such as Telegram stays:

```python
>>> to_cyrillic("Тошкент ŞAHAR")
'Тошкент ШАҲАР'
>>> to_cyrillic("Тошкентда Google ва Telegram хизматлари ишлайди")
'Тошкентда Google ва Telegram хизматлари ишлайди'
>>> to_latin("Тошкентда Google ва Telegram хизматлари ишлайди")
'Toşkentda Google va Telegram xizmatlari işlaydi'

```

Only the text outside protected spans is counted (see the next section).
`detect_script` still names one orthography for the whole text (see "Detect
what you were handed").

**Known limitations.** A short text has little to go on. In `Toshkent Gödel`
the one 2026 word outweighs the one word with `sh`, so `Toshkent` is read as
2026 and `to_cyrillic` gives `Тосҳкент Гўдел`. And a word that shows nothing
is read as the text around it: `Ishoq` alone is 1995 and gives `Ишоқ`, while
in a 2026 text it is the name Исҳоқ. Pass `source` when the orthography is
known.

### Protect URLs, code and names

Text to be converted often carries things that are not Uzbek words: a URL, an
e-mail address, a DOI, a placeholder in a message template, HTML, a file path,
a brand name, a lab value. Converting them breaks them, so `convert`,
`to_latin` and `to_cyrillic` leave them as they are, byte for byte, and convert
the text around them:

```python
>>> from akademtranslit import to_cyrillic
>>> to_cyrillic("Batafsil: https://shahar.uz, info@shahar.uz")
'Батафсил: https://shahar.uz, info@shahar.uz'
>>> to_cyrillic("{count, plural, one {# ta shahar} other {# ta shahar}}")
'{count, plural, one {# та шаҳар} other {# та шаҳар}}'
>>> to_cyrillic("SpO2 92%, pH 7,35")
'SpO2 92%, pH 7,35'

```

| Kind | What is protected | Example |
| --- | --- | --- |
| `url` | `http://`, `https://`, `ftp://` or `www.` up to the next space; a bare domain only with `.uz .com .org .net .ru .info .edu .gov .io .int` | `https://gazeta.uz/oz/`, `kun.uz`, `who.int` |
| `email` | `local@domain.tld`, with `mailto:` if it is there | `info@shahar.uz` |
| `doi` | `10.`, 4–9 digits, `/` and the rest up to a space, with `doi:` if it is there | `doi:10.1234/chashma.2026.01` |
| `markup` | tags, comments and entities; the text between tags is converted | `<b>`, `<a href="…">`, `&nbsp;` |
| `placeholder` | ICU MessageFormat arguments (in `plural` and `select`, only the messages are converted), printf directives, `{{ … }}` | `{name}`, `{n, number}`, `%s`, `%(soni)d` |
| `path` | `/`, `./`, `../`, `~/`, `C:\` or (0.12.0) `\\server\` up to the next space; a file name with a known extension | `/home/user/shahar.txt`, `\\SERVER\Papka\fayl`, `hisobot.docx` |
| `term` | a string you name, exactly, as a whole word or before an Uzbek suffix (with `case_insensitive=True` also in any other case, but then as a whole word only); not after a letter and `ʻ` or `ʼ` | `Protect(terms=("AslMatn",))` |
| `token` | an ASCII word with both a letter and a digit, or with a lowercase letter before a capital, and no `oʻ` or `gʻ`; not a number with a suffix, not an Uzbek abbreviation; an Uzbek suffix after a digit or two capitals is not part of it | `SpO2`, `B12`, `pH`, `iPhone`, `McDonald`, `ChatGPT` |

Trailing punctuation is not part of a URL, DOI or path (`https://shahar.uz.`
ends before the dot), except a `)` that closes a `(` inside it. `kirill/lotin`
is not a path, `a < b` is not a tag, and a `{` without its `}` is an ordinary
character. The module `akademtranslit.protect` gives the exact rules.

Three kinds of word look like tokens and are converted instead: an Uzbek
abbreviation with `Sh` or `Ch` (`MChJ`, `AQSh`: `Sh` and `Ch` after a capital
count as one capital); a number with a suffix or a unit, digits followed by
lowercase letters only (`10ta`, `2026yil`, `100mg`); and an Uzbek abbreviation
of a capital, one to four lowercase letters and two or more capitals
(`ToshDU`, `SamDU`, `ToshPTI`), also with a suffix (`ToshDUga`, `SamDUda`), or
one of the list below with a small letter in it (`QYoSV`, `SNiP`; 0.16.0).
`ChatGPT`, `PhD` and `AkademID` do not have that shape and stay tokens:

```python
>>> to_cyrillic("10ta kitob, ToshDU va MChJ, ChatGPT")
'10та китоб, ТошДУ ва МЧЖ, ChatGPT'

```

**A suffix after a token or a term** (0.5.0). In medical and technical text
a token often takes an Uzbek suffix. Where the token plainly ends -- in a
digit, or in two capitals (a capital after a capital or a digit) -- the
lowercase letters after it that make up the library's suffixes of a noun
(`rules.STEM_SUFFIXES`), one letter or more, are not protected and are
converted with the text, so one word does not mix the two scripts in its
Uzbek part:

```python
>>> from akademtranslit import Protect, segments, to_latin
>>> to_cyrillic("SpO2da, SpO2dagi, SpO2i, ChatGPTda, iOSda va 3Dda")
'SpO2да, SpO2даги, SpO2и, ChatGPTда, iOSда ва 3Dда'
>>> segments("SpO2dagi")
[('SpO2', 'token'), ('dagi', None)]

```

Any other token is whole, as before 0.5.0: where a token ends in a
lowercase letter, or in one capital after a lowercase letter, its end
cannot be told from a suffix. `eLearning` and `eKundalik` are names, not
`eLearn` + `ing` and `eKunda` + `lik`. Only `WiFi`, `GitHub` and `LinkedIn`,
which the library knows (0.12.0; see "Technical abbreviations and names"
below), take a suffix:

```python
>>> to_cyrillic("eLearning, eKundalik, iPhoneni, YouTubeda, PhDga, mmHgga, WiFida")
'eLearning, eKundalik, iPhoneni, YouTubeda, PhDga, mmHgga, WiFiда'
>>> to_cyrillic("WiFi, HbA1c, SpO2'da")
"WiFi, HbA1c, SpO2'da"

```

A suffix after an apostrophe (`SpO2'da`) is not one. A term takes a suffix
whatever it ends in (one letter, `i`, only after a digit or a capital that
does not follow a lowercase letter), and the term with its suffix comes
before a token that is the whole word. So naming a token as a term is how
to have its suffix converted, and a word that is not a token takes a
suffix only through a term:

```python
>>> to_cyrillic("NIHSSga")
'НИҲССга'
>>> to_cyrillic("NIHSSga, mmHgga, iPhoneda, AslMatnning",
...             protect=Protect(terms=("NIHSS", "mmHg", "iPhone", "AslMatn")))
'NIHSSга, mmHgга, iPhoneда, AslMatnнинг'

```

**Words with letters Uzbek does not have** (0.5.0). Neither Latin
orthography of Uzbek has `w`, or `c` outside `ch`, or any other Latin
letter but `a`-`z`, the 2026 letters `ğ ö ş ç` and the other forms of them
the library accepts (o with macron or caron, s with comma below): not `á`,
`ó`, `ú`, `ń`, `ı`, `é`, `ü`, `ß`. A word with one, read as Latin, is not
Uzbek -- a foreign name, or Karakalpak, Kazakh or Turkish: it comes out as
it is, to Cyrillic and to either Latin orthography, so one word does not
mix the two scripts. Each part of a hyphenated word is a word of its own,
and `ch` is Uzbek:

```python
>>> to_cyrillic("Facebookda, Microsoft, WHOning, COVID-19ga, web-sayt, Chilonzor")
'Facebookda, Microsoft, WHOning, COVID-19га, web-сайт, Чилонзор'
>>> to_cyrillic("Nókis, qońır, Straße va Nókis-shahar")
'Nókis, qońır, Straße ва Nókis-шаҳар'
>>> to_latin("Chicago va show")
'Chicago va show'

```

Its suffix is converted only with a term: `to_cyrillic("Facebookda",
protect=Protect(terms=("Facebook",)))` is `'Facebookда'`. `validate` is
unchanged: it still suggests `Çicago` for `Chicago` in 2026 text.

**Technical abbreviations and names** (0.12.0). The names of file formats,
protocols, hardware and identifiers of a closed list of 73 stay as they are in
every direction, and the suffix after one is converted (0.11.0: `ПДФга`,
`ҲТМЛ`, `ХЛСХ`, but `DOCXga`). Since 0.16.0 so does `BYD`, the make of cars
(`BYDga` → `BYDга`):

```python
>>> to_cyrillic("PDFga, HTML va XLSX, USB-kabel, DOCXda, PDF'ni")
'PDFга, HTML ва XLSX, USB-кабель, DOCXда, PDFʼни'
>>> to_latin("SSHda PDFга, TCP/IPнинг")
'SSHda PDFga, TCP/IPning'
>>> to_cyrillic("SMS, SIM, PIN, MCHJ, BMT")
'СМС, СИМ, ПИН, МЧЖ, БМТ'

```

The list is `TECHNICAL_ABBREVIATIONS` in `tables.py`. It is read in capitals
only (`pdf` gives `пдф`). An abbreviation whose Cyrillic form is in wide use
too is not in it (`SMS SIM ATM POS ISO LED VIP IT PR TV PIN`), nor are
Uzbek ones; keep another with `Protect(terms=...)`. In a heading in capitals
`ROM` is the abbreviation, not *rom*, while `ROMLAR` is the Uzbek word.

`ID IP QR HR AI EU USA` stay as well (`KEPT_ABBREVIATIONS`), and so do `email` and
`e-mail`, with a capital and in capitals too (0.19.0; until then they came out as `ИД`,
`ҚР` and `эмаил`). The suffix is converted, and so is the word after a hyphen:

```python
>>> to_cyrillic("IDsi, QR-kodni, emailga, E-mail manzili, ID KARTA OLISH")
'IDси, QR-кодни, emailга, E-mail манзили, ID КАРТА ОЛИШ'
>>> to_cyrillic("QRIM, AIDA, IPLAR, AI-95 benzini")
'ҚРИМ, АИДА, ИПЛАР, АИ-95 бензини'

```

They are read in capitals only, and a word that merely begins with them is another word.
In a heading in capitals `IP` is the abbreviation, not *ip* (thread).

After an abbreviation of the list and `/` or a hyphen, one more part of up to
four Latin capitals stays too, also before a suffix if it has two or more. Any
other part is converted, so an Uzbek word of four capitals there is the price
of it: `PDF-FAYL` stays.

```python
>>> to_cyrillic("TCP/IPda, PDF/A, USB-A, PDF-fayl")
'TCP/IPда, PDF/A, USB-A, PDF-файл'

```

Thirteen names stay as well, in exactly this spelling, and a suffix after one
is converted: `Wi-Fi WiFi Bluetooth Google Gmail Yahoo Skype Zoom GitHub
LinkedIn Apple Adobe Bing` (`TECHNICAL_NAMES`). The rules give no word for
them (`Гоогле`). `Telegram` and `Instagram`, which Cyrillic writes in its own
letters, are not in the list:

```python
>>> to_cyrillic("Google, Googleda, Wi-Fida, GitHubning, Telegram, google")
'Google, Googleда, Wi-Fiда, GitHubнинг, Телеграм, гоогле'

```

**Codes** (0.18.0). A code of three parts or more, joined by hyphens, stays in both
directions when it has `SH` or `CH`, which are one letter in the other alphabets. Each
part is one to four Latin capitals or a number; two parts at least have letters, and one
has digits. Any other code is converted as before, and so are `SH-200` and `CHM-7`, which
may be abbreviations: `convert_detailed` marks these two.

```python
>>> convert("ID-CH-0045, UZ-SH-2026-17-son, SH-200")
'ID-CH-0045, UZ-SH-2026-17-son, Ş-200'
>>> to_cyrillic("ID-CH-0045, UZ-SH-2026-17-son, UZ-AB-0045")
'ID-CH-0045, UZ-SH-2026-17-сон, УЗ-АБ-0045'

```

**Units of measurement** (0.19.0). After a number these units are written by a table
(`UNITS`), in both directions, with a suffix too: `Hz kHz MHz GHz`, `Vt kVt MVt GVt`,
`kV kVA MVA kVAr`, `Om kOm MOm`, `Pa kPa MPa GPa`, `dB dBA`, `kJ` and `kN`. `Hz` is `Гц`;
the others used to stay in Latin (`kVt`), as the names of products do:

```python
>>> to_cyrillic("50 Hz, 5 kVt, 10 kVt·soat, 200 g/kVt·soat, 2,5 mlrd kVt, 50Hzda")
'50 Гц, 5 кВт, 10 кВт·соат, 200 г/кВт·соат, 2,5 млрд кВт, 50Гцда'
>>> to_latin("50 Гц, 2,4 ГГц, 101 кПа, 60 км/соат")
'50 Hz, 2,4 GHz, 101 kPa, 60 km/soat'

```

The number is right before the unit, or a space, a word such as `ming` or `mlrd`, or
another unit and `/` or `·` are between them. Anywhere else `Hz` is read by its letters
(`Ҳз`) and `kVt` stays. The other units are written by their letters, `kg`, `Gkal`, `V`, or
stay (`5 mA`, `5 kB`): the table has those that lex.uz writes in Cyrillic.

A word such as `PDFга`, with one of these or a Roman numeral (`IIIда`) and a
Cyrillic suffix, is in two alphabets on purpose. `validate` and
`migration_report` check the suffix only, so what the library writes passes its
own check, and `fold=True` replaces no letter of the two unless one of them has
letters of both alphabets itself. `script_spans` still calls the word `mixed`.

**Abbreviations of Uzbek** (0.16.0). The letters of an abbreviation are the first
letters of words, so one alphabet often does not show the other: `YTT` is ЯТТ,
from *yakka*. `UZBEK_ABBREVIATIONS` in `tables.py` has 46 of them in the three
orthographies (0.17.0 added `REV` РЭВ, `TAXE` ТАХЭ, `VEJX` ВЭЖХ, `MGES` МГЭС and
`MET` МЭТ), and `convert` reads them in every direction, whatever `lexicon`
is (0.15.0: `ЙТТ`, `ДЦ`, `ГЕС`, and `DXX` as a numeral):

```python
>>> to_cyrillic("YTTlar, DTS talablari, GES va MAGATE, TDYU, DXX")
'ЯТТлар, ДТС талаблари, ГЭС ва МАГАТЭ, ТДЮУ, ДХХ'
>>> to_latin("МЧЖнинг, ЯТТ, АЁҚШ", variant="latin_1995"), to_latin("МЧЖнинг, ЯТТ, АЁҚШ")
('MChJning, YTT, AYQSH', 'MÇJning, YTT, AYQŞ')

```

They are read in capitals only, as the list has them or all in capitals (`MChJ`,
`MCHJ`), alone or with a suffix: `ytt` and `Ges` are words, and give `йтт` and
`Гес`. The list with its sources is in
[evaluation/abbreviations-2026-12/](evaluation/abbreviations-2026-12/README.md).
Two rules read the abbreviations that are not in it. In a word all in capitals
of at most five letters `TS` is `ТС`, not `Ц`, unless the word is one the library
knows, or begins with `TS` and has a vowel. And an apostrophe between an
abbreviation and its suffix, which Cyrillic does not write, is dropped there;
from one Latin alphabet to the other it stays:

```python
>>> to_cyrillic("RTSga, TST; LITSEY, TSEX, BLITS")
'РТСга, ТСТ; ЛИЦЕЙ, ЦЕХ, БЛИЦ'
>>> to_cyrillic("MChJʼning, AQSh'ga"), convert("MChJʼning", "latin_1995", "latin_2026")
('МЧЖнинг, АҚШга', 'MÇJʼning')

```

`normalize` and `sort_key` do not read the list: ЯТТ and `YTT` have two keys,
`yatt` and `ytt`. An index that should find the one by the other adds the key of
`convert(word, target=...)`.

Of the 1,951 abbreviations of `evaluation/lexuz-2026-12/`, with their suffixes, in
capitals (349,909 occurrences), 0.16.0 writes 324 occurrences otherwise than
lex.uz from Cyrillic to the 1995 alphabet (0.15.0: 9,362) and 2,980 the other
way (0.15.0: 14,402; 0.17.0: 2,347). Many of those are numerals (`XX`) or
abbreviations of another language (`GPS`). 262 in each direction are БЮД
(*bojxona yuk deklaratsiyasi*),
which lex.uz writes `BYD` 262 times and `BYUD` 83 times. In other text `BYD` is
mostly the make of cars, so it stays as it is, and БЮД is `BYUD`.

Read from `latin_1995` (`source="latin_1995"`), a word with a letter that the
1995 alphabet does not have is not Uzbek either (since 0.9.0): one of the
2026 letters `ö ğ ş ç`, or one of their other forms (o with macron or caron,
s with comma below). It comes out as it is, not in two alphabets or rewritten
as 2026 (0.8.0: `Кöлн`, `Иаșи`, and `Iaşi` in `latin_2026`). With
`source="auto"` such a word is still read as `latin_2026`:

```python
>>> from akademtranslit import convert
>>> convert("Köln va Toshkent, Iași, Tōkyō", "latin_1995", "cyrillic")
'Köln ва Тошкент, Iași, Tōkyō'
>>> convert("Köln va Toshkent, Iași", "latin_1995", "latin_2026")
'Köln va Toşkent, Iași'
>>> to_cyrillic("Iași")
'Иаши'

```

`segments` shows how a text is split; `None` marks the pieces that are
converted:

```python
>>> from akademtranslit import segments
>>> segments("Salom, {name}! pH 7,4")
[('Salom, ', None), ('{name}', 'placeholder'), ('! ', None), ('pH', 'token'), (' 7,4', None)]

```

`Protect` chooses the kinds, all of them on by default. `terms` adds strings
of your own, matched exactly, case included; with `case_insensitive=True`
(0.5.0) in any case, as Python's `re.IGNORECASE` matches, and kept as they
are written. In a case other than its own a term is a whole word only: a
suffix follows a term only where it is written as it is given (0.5.1), so
with the term `PAR`, `parda` is an Uzbek word and is converted. A term
starts where a word starts, not after a letter and `ʻ` or `ʼ` (0.5.1): the
term `sh` is not found in `boʻsh` or `taʼsh`, while a quote before a word,
as in `‘AslMatn’`, does not stop one:

```python
>>> from akademtranslit import Protect, convert
>>> convert("Toshkent shahri", source="latin_1995", target="latin_2026",
...         protect=Protect(terms=("Toshkent",)))
'Toshkent şahri'
>>> convert("pH va https://shahar.uz", source="latin_1995", target="cyrillic",
...         protect=Protect(urls=False))
'pH ва ҳттпс://шаҳар.уз'
>>> convert("NIHSS, nihss, Nihssga", source="latin_1995", target="cyrillic",
...         protect=Protect(terms=("NIHSS",), case_insensitive=True))
'NIHSS, nihss, Ниҳссга'
>>> convert("PARda, par, parda", source="latin_1995", target="cyrillic",
...         protect=Protect(terms=("PAR",), case_insensitive=True))
'PARда, par, парда'
>>> to_cyrillic("boʻsh, taʼsh, ‘AslMatn’", protect=Protect(terms=("sh", "AslMatn")))
'бўш, таъш, ‘AslMatn’'

```

`protect=False` (or `Protect.NONE`) converts everything, as versions before
0.3.0 did; only the case of a mixed-case word comes out differently, kept per
letter unit (`McDonald`, where 0.2.0 gave `Mcdonald`; see Case below):

```python
>>> to_cyrillic("https://shahar.uz", protect=False)
'ҳттпс://шаҳар.уз'

```

With `source="auto"`, only the text outside the protected spans decides the
orthography, so a `ş` inside a URL does not make the text 2026. `normalize` and
`sort_key` do not use protection: a search key and a sort order treat the whole
text alike.

**Known limitations.** Whether a word is a token is decided by its shape, not
by a dictionary:

- An Uzbek abbreviation with five or more lowercase letters, such as
  `TermizDU`, is a token and is not converted.
- An Uzbek word typed with broken case, such as `ToshKent` or `tOSHKENT`, looks
  like a token and is left unconverted.
- A token that ends in a lowercase letter, or in one capital after a
  lowercase letter, keeps an Uzbek suffix after it unconverted, as before
  0.5.0: `iPhoneni`, `PhDga` (but `WiFi`, `GitHub` and `LinkedIn` do not, since
  0.12.0). Name the token as a term,
  `Protect(terms=("iPhone",))`, to have the suffix converted: `iPhoneни`.

### Name the orthography with a language tag

Wherever a function takes an orthography, it also takes a BCP 47 language
tag:

```python
>>> from akademtranslit import convert, script_for_tag, tag_for_script
>>> convert("Тошкент", source="uz-Cyrl", target="uz-Latn-2026")
'Toşkent'
>>> script_for_tag("uz-Latn-1995")
'latin_1995'
>>> tag_for_script("latin_2026")
'uz-Latn-2026'

```

| Tag | Orthography |
| --- | --- |
| `uz-Cyrl` | `cyrillic` |
| `uz-Latn-1995`, `uz-1995` | `latin_1995` |
| `uz-Latn-2026`, `uz-2026` | `latin_2026` |
| `uz-Latn`, `uz` | `latin_1995` in 0.x, `latin_2026` from 1.0.0 |

Tags are matched without regard to case, and `_` is accepted in place of `-`.
A region (`uz-Latn-UZ`), extensions (`-t-…`, `-u-…`) and a private-use part
(`-x-…`) do not change the orthography and are ignored. Anything else raises
`ValueError`: another language or script, an unknown variant, a variant on
`uz-Cyrl`, a malformed tag. Nothing is guessed.

`uz-Latn` and `uz` name no orthography. In 0.x the library reads them as the
1995 orthography and raises a `FutureWarning`: version 1.0.0, due after Law
No. O'RQ-1184 takes effect on 22 April 2027, will read them as the 2026 one.
Name the variant to avoid both the warning and the change. The library never
decides by the date: a call gives the same output on any day.

The variant subtags `1995` and `2026` (prefixes `uz` and `uz-Latn`) are in the
[IANA Language Subtag Registry](https://www.iana.org/assignments/language-subtag-registry).
The Language Subtag Reviewer
[approved them](https://mailarchive.ietf.org/arch/msg/ietf-languages/ADDgtJg5pZ1GMiGsc3pa59aB-V4/)
after review on the ietf-languages list, and IANA added them on 18 November
2026. Tags that use them, such as `uz-Latn-1995` and `uz-Latn-2026`, are valid
BCP 47.

### Migrate an existing corpus to the 2026 alphabet

The 1995 ↔ 2026 conversion is lossless in both directions, so a migration can
be verified and, if needed, reversed.

```python
>>> old = "Mirzo Ulugʻbek nomidagi Oʻzbekiston Milliy universiteti"
>>> new = convert(old, source="latin_1995", target="latin_2026")
>>> new
'Mirzo Uluğbek nomidagi Özbekiston Milliy universiteti'
>>> convert(new, source="latin_2026", target="latin_1995") == old
True

```

`migration_report` does that check for one text and says what to look at
before the result is stored:

```python
>>> from akademtranslit import migration_report
>>> report = migration_report("Oʻzbekiston Respublikasi va AQSh")
>>> report["words"], report["changed"], report["protected"], report["round_trip"]
(4, 2, 0, False)
>>> report["check"]
[(28, 32, 'round-trip', 'AQSH')]
>>> report["result"]
'Özbekiston Respublikasi va AQŞ'

```

The report is a dict: `words` outside protected spans, how many of them
`changed`, how many spans are `protected`, whether the result converted back
gives the text (`round_trip`, with its marks in canonical form), the
`rules_version`, what to `check`, and the `result`. `check` holds the findings
of `validate(text, "latin_1995")` (see "Check a text") and two more codes for
the words without one: `round-trip`, a word that does not come back as it was
(the suggestion is what comes back), and `separator`, a word with `sʼh`
(`Isʼhoq`), which the 2026 alphabet writes as `sh` (`Ishoq`). A `separator`
word is converted correctly; it is listed because `validate` on the 2026 text
reports its `sh` as a `digraph`. `AQSh` comes back as `AQSH` (see Case, under
"Guarantees, and their limits"), so the report lists it as `round-trip`. `MChJ`
comes back as it is since 0.16.0, and `MCHJ` as `MChJ`.

### The names of people

`convert` reads a text. The name in a field of a form, a table or a card is not
a text, and `convert_name` (0.12.0) reads it by the rules of names:

```python
>>> from akademtranslit import convert_name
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

### ASCII for names and logins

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
does not have as the key of `normalize` does (0.12.0; see "Build a cross-script
search key"): those of Karakalpak, Kazakh, Turkish, Polish and others. A letter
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
Cyrillic; see "Dates and month names") keeps a plain hyphen, from 0.3.2, and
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

### Build a cross-script search key

```python
>>> from akademtranslit import normalize
>>> index = {}
>>> for record in ["Şoşimova N.", "Shoshimova N.", "Шошимова Н."]:
...     index.setdefault(normalize(record), []).append(record)
>>> index
{'shoshimova n': ['Şoşimova N.', 'Shoshimova N.', 'Шошимова Н.']}

```

`normalize` is idempotent and folds orthography, case, punctuation and every
apostrophe style in use: all eight accepted marks (see below) give the same
key, so `o'zbek`, `o’zbek`, `o´zbek` and `oʻzbek` all match. It reads letters, not
words: `ЯТТ` and `YTT` are one abbreviation to `convert` (0.16.0) and two keys here,
`yatt` and `ytt`.

**Letters Uzbek does not have** (0.10.0). Such a letter, in a foreign name or
in a word of another language, becomes the ASCII letter nearest to it. A Latin
letter loses its diacritics (`é` → `e`, `ń` → `n`, `ż` → `z`), and the letters that
are not a base letter and a mark are in a table (`ı` → `i`, `ø` → `o`, `æ` →
`ae`, `œ` → `oe`, `ß` → `ss`, `đ` and `ð` → `d`, `þ` → `th`, `ł` → `l`, `ə` →
`a`, and others, such as the African `ɓ` → `b`, `ɛ` → `e`, `ɔ` → `o`). So does
a Cyrillic letter of any living alphabet: one that is a letter and a mark is
that letter (Chuvash `ӑ` → `a`, Altai `ӧ` → `o`), and the others are in a
table (`ә` → `a`, `ө` → `o`, `ү` → `u`, `ң` → `n`, `җ` → `j`, `љ` → `lj`, Yakut
`ҕ` → `g`, Ossetian `ӕ` → `ae`, Abkhaz `ҵ` → `ts`). Before 0.10.0 such a
letter left a gap or split the word: `Kraków` gave `krak w`, `Нөкис` `nkis`.
A Karakalpak word now has one key in the Latin alphabet of 2016, in the one
of 1995, written with apostrophes, and in Cyrillic:

```python
>>> normalize("Nókis"), normalize("No'kis"), normalize("Нөкис")
('nokis', 'nokis', 'nokis')
>>> normalize("Tiykarǵı"), normalize("Tiykarg'i'"), normalize("Тийкарғы")
('tiykargi', 'tiykargi', 'tiykargi')
>>> normalize("José"), normalize("Łódź"), normalize("Zürich")
('jose', 'lodz', 'zurich')
>>> normalize("чӑваш"), normalize("Дзӕуджыхъӕу"), normalize("bɔgɔlanfini")
('chavash', 'dzaeudjixaeu', 'bogolanfini')
>>> normalize("Qurʾān"), normalize("ʿAlī"), normalize("Pʹyer")
('quran', 'ali', 'pyer')
>>> normalize("Qurʔān"), normalize("Saʕīd"), normalize("ob″yekt")
('quran', 'said', 'obyekt')

```

- The signs of romanization and of stress go as the apostrophes do, and do
  not split the word: hamza and ayn, written `ʾ ʿ`, `ʽ`, `ˀ ˁ` or `ʔ ʕ`, the
  letter `Ɂ ɂ` of the glottal stop, the primes `ʹ ʺ` and `′ ″ ‴`, and the
  stress lines `ˈ ˌ`. So `5′10″` is `510`, as `5'10` is. So does the palochka
  `ӏ` of Chechen, Avar and other languages of the Caucasus (`ГӀала` gives
  `gala`). This is the key only: the conversion reads `ʹ` as an apostrophe,
  and leaves the other signs as they are.
- Cyrillic is read by the Uzbek rules in any text, since the key does not
  know its language. So a Karakalpak word has another key in Cyrillic where
  those rules differ: `ў` is `o`, where Karakalpak writes `w` in Latin
  (`жазыў` gives `jazio`, `jazıw` gives `jaziw`), and `е` at the start of a
  word or after a vowel is `ye`, where it writes `e` (`еки` gives `yeki`,
  `eki` stays `eki`).
- The key is wider than the word: `José` and `Jose` have one key, and so do
  `Łódź` and `Lodz`. This is on purpose: the key is for matching. Compare the
  texts themselves where the difference counts.
- The letters of the 2026 alphabet are read as Uzbek in any word, as before:
  `ş` is `sh`, `ç` `ch`, `ğ` `g` and `ö` `o`, so `Işık` gives `ishik` and
  `Çelik` gives `chelik`.
- A mark typed after a letter that has no form with it (the stress of
  `то́шкент`) does not split the word: `toshkent`.
- A look-alike letter is read as the letter it is: a Cyrillic `ѕ` typed for a
  Latin `s` is the Macedonian letter, `dz`. Run `fold_homoglyphs` first on
  text that may have such letters.
- Historic Cyrillic letters (`ѣ`, `ѫ`) are dropped, and any other letter -- of
  another script, or a Latin one with no one ASCII letter near it, such as
  the clicks `ǀ ǁ` or `ɯ` -- is a space, as before. `fold_cyrillic` does not
  change.

```python
>>> normalize("José") == normalize("Jose"), normalize("Işık")
(True, 'ishik')
>>> normalize("жазыў"), normalize("еки")
('jazio', 'yeki')

```

Keys stored by an earlier version differ for text with such letters: compute
them again.

The output of `normalize` does not change in a patch release (see
Versioning), so in 0.3.2 it reads Cyrillic as 0.3.1 did. The word-final `ц`
and the month names of 0.3.2 are conversion rules only:
`normalize("Марганец")` is still `marganets` and `normalize("Сентябрь")`
`sentyabr`, while `to_latin` now writes `Marganes` and `Sentabr`, whose keys
are `marganes` and `sentabr`.

```python
>>> normalize("Сентябрь"), normalize(to_latin("Сентябрь"))
('sentyabr', 'sentabr')

```

### Sort in alphabetical order

`sort_key(text, orthography)` sorts by the alphabet of the orthography you
name. It has to be named — there is no detection — because the same string
sorts differently in different orthographies.

```python
>>> from akademtranslit import sort_key
>>> sorted(["tabiat", "çaqmoq", "sabr", "şahar"], key=lambda w: sort_key(w, "latin_2026"))
['sabr', 'şahar', 'çaqmoq', 'tabiat']
>>> sorted(["me", "maʼno", "mazza"], key=lambda w: sort_key(w, "latin_2026"))
['mazza', 'maʼno', 'me']
>>> sorted(["choy", "shamol", "zarar", "oʻrik", "gʻoz"], key=lambda w: sort_key(w, "latin_1995"))
['zarar', 'oʻrik', 'gʻoz', 'shamol', 'choy']
>>> sorted(["ҳаво", "ғоз", "ялпиз", "қовун", "ўрик"], key=lambda w: sort_key(w, "cyrillic"))
['ялпиз', 'ўрик', 'қовун', 'ғоз', 'ҳаво']

```

In `latin_1995`, `oʻ`, `gʻ`, `sh` and `ch` are single letters after `z`, while
a separated `sʼh` is two: `Isʼhoq` sorts before `Ishonch`. The tutuq belgisi
sorts after every letter of the alphabet — after `z` in `latin_2026`, after
`ch` in `latin_1995` — where the laws on both alphabets list it: `maʼno` comes
after `mazza` and before `me` (before 0.6.0 it was not counted, and `maʼno`
sorted next to `mano`). Whitespace sorts before digits, digits before
letters, and letters outside the alphabet after the tutuq belgisi;
punctuation is not counted. When two keys tie on letters, the text itself
decides, so the order is total.

### Put the apostrophes in one form

```python
>>> from akademtranslit import normalize_apostrophes
>>> normalize_apostrophes("O'zbekiston, ma'no, bog'")
'Oʻzbekiston, maʼno, bogʻ'
>>> normalize_apostrophes("Oʻzbekiston, maʼno", style="ascii")
"O'zbekiston, ma'no"

```

Only marks inside Latin words change; quotes around a word, digits,
punctuation and words with a Cyrillic letter are left as they are. It does not
convert anything, so it is safe on text whose orthography is unknown.

Text copied from web pages and documents also carries characters nobody can
see: a soft hyphen or a zero-width space splits a word in two, a byte order
mark sits before the first letter. `strip_invisible=True` removes them, all
4174 default-ignorable code points of Unicode 15.1, from the whole text.
`strip_stress=True` removes the combining acute accent (U+0301) after a letter,
the stress mark of dictionaries. Both are off by default:

```python
>>> text = "Tosh" + chr(0x00AD) + "kent"
>>> normalize_apostrophes(text, strip_invisible=True)
'Toshkent'
>>> normalize_apostrophes("То" + chr(0x0301) + "шкент", strip_stress=True)
'Тошкент'

```

Run it before `normalize` on such text: `normalize` reads a soft hyphen as a
space, so `text` above gives the key `tosh kent`.

### Mend a text copied from a PDF

What is copied from a PDF has marks apart from their letters and words cut at the
end of a line, and `convert` converts it as it is. `mend` (0.18.0) puts it together
first:

```python
>>> from akademtranslit import mend, mend_detailed, to_cyrillic
>>> text = "O ‘zbekiston bo ‘yicha ma ’lumot"
>>> mend(text)
'Oʻzbekiston boʻyicha maʼlumot'
>>> to_cyrillic(text), to_cyrillic(mend(text))
('О ‘збекистон бо ‘йича ма ’лумот', 'Ўзбекистон бўйича маълумот')
>>> mend("Suv kecha-\nkunduz oqdi, ish-\nlar bitdi.")
'Suv kecha-kunduz oqdi, ishlar bitdi.'
>>> mend_detailed("bo ‘yicha")
[Mended(start=1, end=4, old='o ‘', new='oʻ', kind='mark')]

```

When in doubt it leaves the text as it is, and a text that is whole comes back
unchanged. A pair of words keeps its hyphen when its form tells (`moddiy-texnika`,
`olish-sotish`) or it is one of 406 in a list; another one is joined, `gaz-` / `suv` →
`gazsuv`. `lines=True` joins the lines of a paragraph, too. `words` takes your list of
words, for the places where the letters do not tell: with one, `tad- qiqot` within a line
is `tadqiqot`, and with `gaz-suv` in it that pair stays. For a document it is
`convert_document(data, mend=True)`.
[docs/mend.md](docs/mend.md) has all of it: the kinds of damage, what it leaves, and two
readings that may be wrong.

In JavaScript it is a module of its own:

```js
import { mend } from "./akademtranslit/js/src/mend.js";

mend("O ‘zbekiston bo ‘yicha ma ’lumot"); // "Oʻzbekiston boʻyicha maʼlumot"
```

### Detect what you were handed

```python
>>> from akademtranslit import detect_script, script_class, cyrillic_language
>>> detect_script("Самарқанд"), detect_script("Oʻzbekiston"), detect_script("Özbekiston")
('cyrillic', 'latin_1995', 'latin_2026')
>>> script_class("Тошкент"), script_class("Toshkent"), script_class("Tоshkent")
('cyrillic', 'latin', 'mixed')
>>> cyrillic_language("Ўзбекистон"), cyrillic_language("Мы здесь"), cyrillic_language("бир")
('uz', 'ru', 'unknown')

```

`detect_script` names one orthography for the whole text, read in NFC as
`convert` reads it (`O` followed by U+0308 COMBINING DIAERESIS is `Ö`);
conversion with `source="auto"` reads each word instead. `script_class` answers a narrower
question with a closed set — `latin`, `cyrillic` or `mixed` — for the text as a
whole: the `о` in the third example is Cyrillic. `cyrillic_language` tells
Uzbek Cyrillic from Russian by the letters only one of them has (`ў қ ғ ҳ`
against `щ ы`); it is a routing heuristic, not a language identifier, and
short text is often `unknown`.

`script_spans` goes word by word. Each word gets the orthography it shows —
`cyrillic`, `latin_2026` (`ş ç ğ ö`), `latin_1995` (`oʻ`, `gʻ`), or `latin`
for a word written alike in both — and a word with letters from both alphabets
is `mixed`. Such a word is usually a slip: a Cyrillic `е` (U+0435) typed in a
Latin word looks right, matches nothing in a search, and makes the word
Cyrillic to `convert`. `fold_homoglyphs` writes each such word in the alphabet
most of its letters are in, replacing the others by their look-alikes
(`HOMOGLYPHS` in `tables.py`, chosen from the Unicode confusables); a word
with a letter that has no look-alike, or with as many letters of each, is left
alone. It also writes `ș`, s with comma below, as `ş` in a Latin word.
`homoglyph_spans` says which words it changes. Run text that people type
through `fold_homoglyphs` before `convert`:

```python
>>> from akademtranslit import fold_homoglyphs, homoglyph_spans, script_spans, to_cyrillic
>>> text = "Toshk" + chr(0x0435) + "nt shahri"  # U+0435 is a Cyrillic е
>>> [kind for piece, kind in script_spans(text)]
['mixed', None, 'latin']
>>> to_cyrillic(text) == text
True
>>> homoglyph_spans(text)
[(0, 8, 'Toshkent')]
>>> to_cyrillic(fold_homoglyphs(text))
'Тошкент шаҳри'

```

Since 0.8.0 `convert`, `to_latin` and `to_cyrillic` do this themselves with
`fold=True`: they run `fold_homoglyphs` on the text outside the protected
spans, after composing it, and leave the protected spans as they are. The
default is `fold=False`, the output of before; on the command line it is
`convert --fold`:

```python
>>> to_cyrillic(text, fold=True)
'Тошкент шаҳри'
>>> to_latin("Ig" + chr(0x0415), "latin_1995"), to_latin("Ig" + chr(0x0415), "latin_1995", fold=True)
('IgYe', 'IgE')

```

### Russian passages

Cyrillic text is converted as Uzbek, Russian sentences and quotes in it
included. `russian_spans(text)` (0.8.0) finds the passages that look
Russian, and `convert(..., skip_russian=True)` and `to_latin(...,
skip_russian=True)` keep them as they are -- byte for byte, as the protected
spans, and with `source="auto"` they do not count when the rest is read --
when the source is Cyrillic or `auto`; from Latin it changes nothing:

```python
>>> from akademtranslit import russian_spans
>>> text = "Йиғилиш бўлди. Мы ещё не закончили работу."
>>> [text[a:b] for a, b in russian_spans(text)]
['Мы ещё не закончили работу.']
>>> to_latin(text), to_latin(text, skip_russian=True)
('Yiğiliş böldi. Mi yeşyo ne zakonçili rabotu.', 'Yiğiliş böldi. Мы ещё не закончили работу.')

```

A passage is a sentence, or the inside of a quote (`«…»`, `"…"`, `„…“`) in
a sentence; it is Russian when it has three Cyrillic words or more, none of
`ў қ ғ ҳ`, and two different Russian function words (`в`, `на`, `и`, `не`,
`что`, `это`, `он`, `мы` and 20 others), or `щ` or `ы`.

One Russian word or name does not make an Uzbek sentence Russian (0.16.0). A
sentence with `щ` or `ы` is Uzbek if it has more Uzbek words than Russian
function words: frequent words that Russian does not have (`билан`, `келди`,
`янги`), and words that end as no Russian word does (`-лар`, `-нинг`, `-илди`).
Then all of it is converted, the Russian word too:

```python
>>> russian_spans("Дадам борщ пиширди."), russian_spans("Он купил новый плащ.")
([], [(0, 20)])
>>> to_latin("Сырдарё вилояти маркази.", skip_russian=True)
'Sirdaryo viloyati markazi.'

```

It is a heuristic, not language identification. On `evaluation/russian-2026-12/`,
100 short sentences written for it, it finds 24 of 40 Russian passages (18 of 30
sentences, 6 of 10 quotes in Uzbek sentences) and marks none of 60 Uzbek
sentences. On 200 Uzbek sentences with one word in `щ` or `ы`, in the same
place, it takes 3 of the 549 other words for Russian; 0.15.0 took all of them.
The lists were made with these sentences at hand: of 35 written afterwards it
still reads 7 as Russian. No Uzbek input of the golden vectors has a passage.
It is off by default.

The JavaScript port has it since 0.9.0: `russianSpans(text)`, with the
offsets in code points as Python counts them, and the option `skipRussian`
of `convert`, `toLatin` and `convertDetailed`:

```js
import { convert, russianSpans } from "./akademtranslit/js/src/index.js";

russianSpans("Йиғилиш бўлди. Мы ещё не закончили работу."); // [[15, 42]]
convert("Йиғилиш бўлди. Мы ещё не закончили работу.", "auto", "latin_2026", {"skipRussian": true}); // "Yiğiliş böldi. Мы ещё не закончили работу."
```

### English passages

Uzbek Latin and English share their letters, so English in a text is
converted as Uzbek too. `english_spans(text)` (0.11.0) finds the passages that
look English, and `skip_english=True` of `convert`, `convert_detailed`,
`to_latin` and `to_cyrillic` keeps them as they are, from any source, as
`skip_russian` keeps Russian ones:

```python
>>> from akademtranslit import english_spans
>>> text = "Maqola nashr etildi. The article describes the history of the city."
>>> [text[a:b] for a, b in english_spans(text)]
['The article describes the history of the city.']
>>> to_cyrillic(text)
'Мақола нашр этилди. Тҳе article describes тҳе ҳисторй оф тҳе city.'
>>> to_cyrillic(text, skip_english=True)
'Мақола нашр этилди. The article describes the history of the city.'

```

A passage is a sentence, or the inside of a quote or of brackets in one. It
is English when it has three words or more, enough of the small words of
English (`the`, `of`, `with`, `were`, …) and of its spellings (`w`, `th`,
`tion`, …) among them, and no sign of Uzbek: a word such as `va` or `uchun`,
an ending such as `-lari`, a letter or a mark that English has not. A name
with no such small word is found by a closed list of 150 words of names,
addresses and documents (since 0.12.0), as the second column of a form has
them:

```python
>>> for text in ["LIMITED LIABILITY COMPANY", "Tashkent State University", "12 Garden Street"]:
...     print(to_cyrillic(text, skip_english=True))
LIMITED LIABILITY COMPANY
Tashkent State University
12 Garden Street

```

The rule is in the docstring of `english_spans`. It is a heuristic with no
dictionary, and it would rather miss an English passage than keep an Uzbek
one. On `evaluation/english-2026-12/`, 170 short texts written for it, it
finds 70 of 80 English passages (19 of 20 sentences of abstracts, 14 of 14
names, 9 of 10 quotes, 3 of 8 references; 68 of 80 in 0.12.0) and marks none
of the 90 Uzbek texts, nor any of 120,000 sentences made of the words of
lex.uz; its limits were chosen on these texts. On a set of 50 English texts and
30 Uzbek ones, closed until the rule of 0.12.0 was finished, it finds a passage
in 42 of the English texts, 39 of them whole (41 and 38 in 0.12.0), and in none
of the Uzbek ones.

**Single English words** (0.18.0). `skip_english=True` also keeps an English word
in an Uzbek sentence: `search` would be `searç` in the 2026 alphabet. The words
are those of a list, `english_words.py`: 581 English words with `sh` or `ch`, also
with a regular ending (`searches`, `searching`), 104 names with a capital
(`Chrome`), and 6 abbreviations in capitals. An Uzbek suffix after one is
converted. `english_spans` finds these words, and `convert_detailed` gives them
the reason `english-skipped`:

```python
>>> from akademtranslit import convert
>>> text = "Chromega searchda yozing, Englishcha matn."
>>> convert(text)
'Çromega searçda yozing, Englişça matn.'
>>> convert(text, skip_english=True)
'Chromega searchda yozing, Englishça matn.'
>>> to_cyrillic(text, skip_english=True)
'Chromeга searchда ёзинг, Englishча матн.'

```

A word that Uzbek has too is not in the list (`match`, `finish`, `chat`), nor is one
with neither `sh` nor `ch`: `file` gives `филе` in Cyrillic. `torch` is in it, but
`torchi`, a musician, is not read as `torch` and a suffix. Of the 105,832 words
of lex.uz it keeps five, all English: `fashion`, `rich`, `shopping`,
`sponsorship`, `road-shou`.

**None of this is the default in text.** `convert`, `to_latin`, `to_cyrillic`,
`convert_detailed` and `migration_report` keep neither passages nor single words
unless you pass `skip_english=True` (`--skip-english`, `skipEnglish: true`). Only
documents have it on; `skip_english=False` turns it off there (see the next section).

**A short English name may be missed.** In an Uzbek sentence, a name is
looked for in quotes and brackets only; elsewhere it is converted, but for the
words of the list, as is one with none of the words that the rule knows. Name it
in `Protect(terms=...)` to keep it:

```python
>>> from akademtranslit import Protect
>>> text = "Ishni Limited Liability Company bajardi."
>>> to_cyrillic(text, skip_english=True)
'Ишни Лимитед Лиабилитй Company бажарди.'
>>> to_cyrillic(text, protect=Protect(terms=["Limited Liability Company"]))
'Ишни Limited Liability Company бажарди.'

```

In JavaScript, `englishSpans(text)` and the option `skipEnglish`:

```js
import { convert, englishSpans } from "./akademtranslit/js/src/index.js";

englishSpans("Maqola nashr etildi. The article describes the history of the city."); // [[21, 67]]
convert("Maqola nashr etildi. The article describes the history of the city.", "auto", "cyrillic", {"skipEnglish": true}); // "Мақола нашр этилди. The article describes the history of the city."
```

### Documents

`akademtranslit.documents` (0.11.0) converts the text of a document (DOCX,
PPTX, ODT, ODP) or, since 0.12.0, of a workbook (XLSX, ODS), a book (EPUB), a
web page (HTML), subtitles (SRT, WebVTT) or a file of translations (PO, JSON),
and leaves its format as it is. It takes the bytes of a file and returns bytes:

```python
from pathlib import Path
from akademtranslit.documents import convert_document

result = convert_document(Path("maqola.docx").read_bytes(), target="latin_2026")
Path("maqola-2026.docx").write_bytes(result.data)
print(result.report)
```

```text
{'format': 'docx', 'parts': ['word/document.xml'], 'paragraphs': 3, 'words': 18, 'changed': 8, 'ambiguous': {}, 'warnings': []}
```

`import akademtranslit` does not load the module. The arguments are those of
`convert`, and hold for each paragraph; one default differs: `skip_english`
is `True`, since the abstract and the references of a paper are often in
English; since 0.18.0 it keeps single English words too. On the command line it
is `akademtranslit document IN OUT` (see "Command line").

`mend=True` (0.18.0) mends each paragraph before it is converted, for a document made
from a PDF (see "Mend a text copied from a PDF"): the marks, and the words that a line
break inside a paragraph divides. `result.report` then has `mended`, the number of
places. A word divided between two paragraphs is not put together.

A word processor cuts a word into pieces wherever its format changes
(`Тош` in bold, `кент` not), so a paragraph is converted whole and each word
is given back to the pieces it came from. What changes in the XML is the
texts, the attributes that hold text (the alternative text of a picture, the
title and the description of a table) and the script of the Uzbek language
tags; the rest does not, byte for byte, and a part of the file with no change
keeps its compressed bytes. The tests check it on every sample.

| | Converted |
| --- | --- |
| DOCX | the text, with tables and text boxes; headers and footers; footnotes, endnotes and comments; building blocks; charts and diagrams; deleted and moved text of tracked changes, on its own |
| PPTX | slides, their notes and comments; charts and diagrams; layouts and masters, but not the prompts of their placeholders ("Click to add a title") |
| XLSX, ODS | the texts of cells; comments; shapes and charts; headers and footers; messages of data validation; and what looks for the text of a cell (see "Workbooks" below) |
| EPUB, HTML | the text of the pages, and the values that are read out or shown; the contents, the title and the description of the book (see "Books and web pages" below) |
| SRT, WebVTT, PO, JSON | the text of the subtitles, the translations, the values (see "Subtitles and translations" below) |
| ODT, ODP | every paragraph and heading, with those of headers, footers, notes, comments and tables, but not the prompts of the placeholders in the masters of an ODP (since 0.12.0): the frames and shapes there with a class such as `title` or `outline`, while the text of a header, a footer, a date and a page number is converted |
| DOCX, PPTX, and the shapes of an XLSX | the words in formulas (0.18.0): `масса`, `агар x>0 бўлса`; see "Formulas" below |
| all but EPUB and the text files | the title, the subject, the description and the keywords of the document; the alternative text of pictures; the title and the description of tables; the script of the language tags of Uzbek (`uz-Cyrl-UZ` ↔ `uz-Latn-UZ`) |

**Not converted:**

- the instructions of fields, with the addresses of links; the results of
  the fields of a date, a page number, a person, a file name or a merged
  value (those of a link, a table of contents or a reference to a place in
  the document are converted);
- the variables and functions of formulas, and all of a formula in ODF and HTML
  (MathML); the names of authors, styles, bookmarks and files; `customXml`;
- the files in a document, the charts of ODT and ODP among them; but the
  workbook of a chart in a DOCX or PPTX is converted with the chart (since
  0.12.0), so that it does not go back to the old text when its data is
  edited;
- the text of list numbers (`1-боб`), of WordArt and of a watermark; the
  items of a drop-down list and the titles of content controls; the custom
  properties of a document; the declarations of headers and footers in ODP;
- a paragraph with more than 100 combining marks in a row, which no text has.

`result.report` has the `format`, the names of the `parts` that changed, the
number of `paragraphs`, of `words` and of those `changed`, the `ambiguous`
words with how often each comes (as `convert_detailed` calls them), and
`warnings`. A text box of Word is in the file twice, for the programs that
know it and for the others: both change, and it is counted once (since
0.12.0). In a workbook each text is counted once, however many cells have it.
Each warning has a `code` and the `part` it is about:

| Warning | What it means |
| --- | --- |
| `macro` | the document has macros; they stay, and a text they look for may have changed |
| `signature` | the document has a digital signature, no longer valid after a change |
| `embedded-file` | a file in the document, not converted |
| `not-utf-8` | a part in another encoding, left as it is |
| `data-binding` | a control whose text comes from `customXml`: Word may write the old text again |
| `formula-text` | a formula, a filter or a rule looks for `texts` that no cell has whole (`"Тош*"`): they stay, and may not find what they did; or a word is in the format of `TEXT` (0.18.0), which stays too |
| `sheet-name` | the name of a `sheet` that the target would write in another way: it stays |
| `kept-text` | `texts` of a workbook that stay as they are, everywhere in it: two names would become one, or the text too long for Excel |

A file that cannot be converted raises `DocumentError`, a `ValueError` whose
`code` says why, and no part of it is returned:

| Code | The file is |
| --- | --- |
| `not-a-document` | not a ZIP file; a text file, such as HTML, when `format` does not say what it is |
| `old-format` | an OLE file: DOC, XLS, PPT or another file of Office 97–2003, or a DOCX, XLSX or PPTX with a password; save it as DOCX, XLSX or PPTX without one |
| `encrypted` | an ODT, ODP or ODS with a password, an EPUB with DRM, or a ZIP file with an encrypted entry |
| `unsupported-format` | a ZIP file of something else, such as XLSB, a ZIP64 file, or not of the `format` given |
| `damaged` | cut or broken: a wrong checksum, a tag that does not close, a declaration (`<!DOCTYPE`), two entries with one name; JSON or PO that cannot be read, subtitles with no time (the message has the line) |
| `not-utf-8` | a text file in another encoding, or an HTML page or a PO file that names another |
| `too-large` | larger unpacked than `max_unpacked` (512 MiB unless you give it), of more than 20,000 entries, or with an entry longer than it says |

`document_format(data)` tells the format, or `None`; for a text file `None`
too, since what is in it does not say what it is.

Limits to know. A word is cut between two pieces where its letters are, but a
letter that comes of two (`s` and `h` in two pieces) goes whole to the first.
Where a date gets a space at the edge of a piece that Word would trim
(`1991-` and `yil`), it is a no-break space. Lines may break elsewhere, since
the words have other lengths: look at the result before you print it. The
authors, the dates and the other properties of the document stay in it. The
document is unpacked in memory, and no file is written; one of 100,000 words
takes 1.4 to 3.7 s (Python 3.12, Apple Silicon), the most from Latin to
Cyrillic. In a Latin document about a third of that is the search for English,
which `skip_english=False` leaves out.

The JavaScript port has it as `akademtranslit/documents`, with the same
result: see its [README](js/README.md#documents).

#### Formulas

A formula of Word or PowerPoint has words beside its variables, and since 0.18.0 the
words are converted. The letters tell which is which, and when they do not, the text
stays:

| Converted | Stays |
| --- | --- |
| Cyrillic in small letters, two or more, one of which looks like no Latin letter, in an index too: `ва`, `см`, `ўрт`, `мин` | one letter, `ж`; two that all look like Latin ones, `ас`, which may be `a·c` |
| any other word of three letters or more: `масса`, `bo‘lsa`, `KATTA`; `sh` and `ch` count as one letter | a word of one letter or two: `Ва`, `sm`, `ish` |
| in an index, one of four or more | an index of three letters or fewer: `min`, `o‘rt` |
| `va` with a space on both sides: `x>0 va y<0` | any other `va`, `F=va`, which may be `v·a` |
| an abbreviation in capitals such as `ЯИМ` and `ҚҚС` | capitals that may be points, `АВС`, and other capitals of three or four letters from A–F and K–T, `SON` |
| | functions, with their arguments: `sin`, `tgx`; products and units: `mgh`, `abh` |

A formula is read on its own, and not with the paragraph around it. Its words count in
`words` and `changed`, not in `paragraphs`. `mend=True` does not mend it, and
`document_texts` and `replace_in_document` leave it out.

#### Workbooks

The text of a cell is not only read, it is looked up: `COUNTIF(A:A;"Тошкент")`
counts the cells whose text it is, and with the cells converted and the formula
not, it gives 0 without a word. So in an XLSX or ODS (0.12.0) each text is
converted on its own, one text gives one result in the whole workbook, and
these change together:

| Where | What changes |
| --- | --- |
| a formula | a text in quotes that is, whole, the text of a cell, of a column or of a list, also after `=`, `<>` or another sign: `COUNTIF(A:A;"<>Тошкент")`; upper and lower case are the same, as they are to Excel |
| a table | the name of a column with its header cell, and `Савдо[Сони]` in the formulas |
| data validation | the values of a list, `"Ҳа,Йўқ"` |
| filters, conditional formats | the values they look for |
| pivot tables, slicers | the fields and the items, as they are saved |
| charts | the names and the categories, as they are saved |
| the saved result of a formula | its text; and Excel is asked to calculate all formulas when it opens the workbook |
| what a formula gives (0.18.0) | the formula itself when it is a text; the results in `IF`, `IFS`, `SWITCH`, `CHOOSE`, `IFERROR`, `IFNA`, `HYPERLINK`; the parts of a text put together with `&`, `CONCATENATE`, `CONCAT`, `TEXTJOIN`; one in another too |
| the format of a number (0.18.0) | the text in quotes, `#,##0" сўм"`, also in a chart |

A text that a formula gives whole is looked for as that of a cell. With
`IF(A1>5;"Кўп";"Кам")` in a cell, `COUNTIF(B:B;"Кам")` and a filter by `Кам` change
too, though no cell may have that text now. A part, `"Жами: "&A1`, is not.

These stay: the names of sheets, ranges, tables and functions; links to
other files; numbers and dates, and the codes of their formats; the format in
`TEXT(A1;"0 сўм")`; the names of a data cube. A text in any other place of a formula
stays, unless it is the text of a cell: what is compared (`A1="Кам"`), an array
(`{"Кам";"Кўп"}`), an argument of a function that the table does not name
(`UPPER("кам")`, `LET`), and the value of a name.

Three warnings say where to look, with the sheet and the first ten texts:
`formula-text`, `sheet-name` and `kept-text`. A part of a text that is looked for
(`"Тош*"`, `LEFT(A1;3)="Тош"`) is not changed, since `Тош` may be another word: write it
again by hand. `INDIRECT` is in `formula-text` too, when the workbook has a name
that it may look for. A formula may also depend on the letters in a way that no
warning finds: `LEN` and `MID` count `ш` and `sh` differently, and a lookup in a
sorted column (`VLOOKUP` without `FALSE`, `MATCH` without `0`) needs it sorted
again, since the alphabets have different orders.

#### Books and web pages

An HTML page is converted when `format` says that it is one; on the command
line, when the name of the file ends with `.html`, `.htm` or `.xhtml`:

```python
>>> from akademtranslit.documents import convert_document
>>> page = '<p title="Шаҳар"><b>Тош</b>кент &mdash; <code>шаҳар</code><p>Чирчиқ'
>>> convert_document(page.encode(), format="html").data.decode()
'<p title="Şahar"><b>Toş</b>kent &mdash; <code>шаҳар</code><p>Çirçiq'

```

The page is read as a browser reads it: an element that does not end, a value
with no quotes, an old element are no errors, and stay byte for byte. So do
all tags and the references (`&mdash;`) of words that do not change. A `<` of the
text is written `&lt;` where a Latin letter comes after it now: `а<б` is text to a
browser, and `a<b` would begin a tag (0.18.0).

| | Converted | Not converted |
| --- | --- | --- |
| text | all, a paragraph whole: `<b>`, `<a>`, `<span>` and the like do not end a word | `script`, `style`, `code`, `pre`, `kbd`, `samp`, `var`, `math`, comments, and a `textarea` with `code`, `lang` or `language` in its class |
| values | `title`, `alt`, `aria-label`, `placeholder`, `<meta name="description">` | any other: addresses, `id`, `class`, `value`, `data-…`, `og:title`, `keywords` |
| language | `lang` and `xml:lang` of Uzbek: `uz-Cyrl` ↔ `uz-Latn` | `uz` with no script, other languages |

In an EPUB, the pages that its package lists are converted in the same way,
and the contents (`nav` and `ncx`), the title, the description and the
language of the book. Its authors, publisher and subjects stay, and so do
pictures in files of their own (SVG). `mimetype` stays first and not packed.
A book with DRM is `encrypted`; one whose fonts only are is converted.

Limits. A page has to be UTF-8; to one that does not name its encoding, add
`<meta charset="utf-8">`. Text that a script puts in the page is not in the
file. A template (`{{ name }}`, `<?php … ?>`) keeps its marks, but a form may
send other text: an `<option>` with no `value` sends what it shows. Where a tag,
a comment or a `script` has no end, the rest of the file is a part of it, and
stays. A page of 1,000,000 characters takes 1.4 s (Python 3.12, Apple Silicon).

#### Subtitles and translations

SRT, WebVTT, PO and JSON files (0.12.0) are read when `format` says `"srt"`,
`"vtt"`, `"po"` or `"json"`; on the command line, by the end of the name. What
is in a text file is never guessed.

```python
>>> srt = "1\n00:00:01,000 --> 00:00:03,000\n{\\an8}<i>Тош</i>кент\nшаҳри\n"
>>> print(convert_document(srt.encode(), format="srt").data.decode(), end="")
1
00:00:01,000 --> 00:00:03,000
{\an8}<i>Toş</i>kent
şahri
>>> po = 'msgid "%d шаҳар"\nmsgid_plural "%d шаҳар"\nmsgstr[0] "%d шаҳар"\n'
>>> print(convert_document(po.encode(), format="po").data.decode(), end="")
msgid "%d шаҳар"
msgid_plural "%d шаҳар"
msgstr[0] "%d şahar"
>>> messages = '{ "шаҳар": "Шаҳар: {name}" }'
>>> convert_document(messages.encode(), format="json").data.decode()
'{ "шаҳар": "Şahar: {name}" }'

```

| | Converted | Not converted |
| --- | --- | --- |
| SRT, WebVTT | the text of each subtitle: its lines are read as one sentence, and each keeps its words | numbers, times and the place after them, `<i>`, `<font …>`, `<v Name>`, `{\an8}`; in WebVTT the header, the names of cues, `NOTE`, `STYLE`, `REGION` |
| PO | every `msgstr`, with the forms of the plural; `Language` in the header: `uz_Cyrl` ↔ `uz_Latn`, `uz@cyrillic` ↔ `uz@latin`, and `uz` becomes `uz@cyrillic` | `msgid`, `msgctxt`, comments, entries in comments (`#~`), the rest of the header |
| JSON | every string that is a value | keys; a value that is only a tag, such as `uz-Latn`, but its script changes; all that a key with `@` has (the notes of ARB), but the script in `@@locale` changes |

`%s`, `%(name)s`, `{name}`, `{{ name }}`, ICU messages and HTML in a text are
kept, as `protect` keeps them in any text, and in JSON also the names of other
messages: `$t(key)`, `$NAME$`, `@:key`. The order, the spaces and the escapes
stay; a word that a JSON file writes as `\u0448…` is written so again.

Limits. Every value of a JSON file is read as a text for people: do not convert
one with codes, colors or file names among its values (`"icon": "home"`) to
Cyrillic. `protect=False` converts `%s` too. The name of a speaker in
`<v Name>` stays. SRT files are often in Windows-1251: save them as UTF-8
first. 20,000 texts of six words take 1.6 to 2.3 s in each format.

Not converted in a workbook: macros and what they look for (`macro`); old
form controls and WordArt; the names in a query or a scenario; a comment that
mentions a person. A workbook of 100,000 cells takes 6 s when each has a text of
its own and 0.6 s when they have 2,000 texts between them (Python 3.12, Apple
Silicon), with about 0.2 GB of memory at most.

#### The texts of a document, and words in them

To check the spelling of a document, a program has to read its text, and then
to write the corrections into it. `document_texts` (0.14.0) gives the
paragraphs of any document that `convert_document` reads, each whole, however
many pieces it is cut into; `replace_in_document` (0.14.0) writes one word for
another, and leaves the rest of the file as it is, byte for byte:

```python
>>> from akademtranslit.documents import document_texts, replace_in_document
>>> page = "<h1>Yangi reja</h1><p>Kelgusi <b>xaf</b>ta, xaftalik reja</p>".encode()
>>> document_texts(page, format="html")
['Yangi reja', 'Kelgusi xafta, xaftalik reja']
>>> result = replace_in_document(page, {"xafta": "hafta"}, format="html")
>>> result.data.decode()
'<h1>Yangi reja</h1><p>Kelgusi <b>haf</b>ta, xaftalik reja</p>'
>>> result.report["replaced"]
{'xafta': 1}

```

`words` is a dict, word → what to write for it, in any of the three
orthographies. A word is replaced where it stands whole and in this spelling:
`xafta`, but not `Xafta` or `xaftalik`. Each part of a word with a hyphen is a
word (`xafta-xafta` is two), so a key with a hyphen or a space is never found.
Links, e-mail addresses and the other protected spans stay. An empty word, or an
empty text to write for it, is a `ValueError`.

Since 0.15.0 it does not matter which character the file has for an apostrophe,
nor whether a letter is one character or two (`Ў`, or `У` and U+0306). The report
counts each word as the file has it:

```python
>>> page = "<p>Bir o'quvchi, ikki o‘quvchi</p>".encode()
>>> result = replace_in_document(page, {"oʻquvchi": "talaba"}, format="html")
>>> result.data.decode(), result.report["replaced"]
('<p>Bir talaba, ikki talaba</p>', {"o'quvchi": 1, 'o‘quvchi': 1})

```

When the dict has the very spelling of the file too, that key is taken. When two
other keys would do and give different words, the word stays as it is.

- The texts are those that `convert_document` converts, counted as there: a
  text box, which Word writes twice, once, and a text of a workbook once,
  however many cells have it. What is marked as deleted is not in the list and
  not replaced. Neither are the instructions of fields and formulas.
- The parts of a document come in the order in which the file has them, which
  for the slides of a PPTX or the pages of an EPUB is not always that of
  reading.
- The report has what that of `convert_document` has, but for `ambiguous`;
  `changed` counts the words replaced, and `replaced` has each of them with
  how often. A word that is there in none of its spellings was not found.
- In a workbook, a formula that looks for the text of a cell changes with the
  cell (see "Workbooks"), and Excel is asked to calculate the formulas again.
  That and the texts are all that changes.
- Language tags stay. The result can go into `convert_document`, and what
  `convert_document` gives can go into either function.

On the command line, `akademtranslit texts IN` writes the paragraphs, one in a
line.

### Check a text

`validate(text, orthography)` lists what in a text does not belong to the
orthography it is meant to be in, and what to write instead:

```python
>>> from akademtranslit import validate
>>> validate("Oʻzbekiston va Toshkent shahri", "latin_2026")  # doctest: +NORMALIZE_WHITESPACE
[(0, 11, 'latin-1995-word', 'Özbekiston'), (15, 23, 'digraph', 'Toşkent'),
 (24, 30, 'digraph', 'şahri')]
>>> validate("o'zbek va oʼzbek", "latin_1995")
[(0, 6, 'mark-form', 'oʻzbek'), (10, 16, 'wrong-mark', 'oʻzbek')]
>>> validate("Тошкент oʻrdak, Google", "cyrillic")
[(8, 14, 'latin-1995-word', 'ўрдак')]

```

Each finding is `(start, end, code, suggestion)`, in order: `text[start:end]`
is what was found, `code` says what it is, and `suggestion` is the form to
use, or `None`. `orthography` is a name or a language tag, not `"auto"`.
Protected spans are not checked; `protect` works as for `convert`. The first
two codes are about characters, in any orthography. The others are about
words, at most one per word: the first row of the table that applies. After
the last row comes `decomposed` again, for a Latin word that only NFC writes
differently; so every word that a Latin orthography writes differently gets
a code.

| Code | In | Finds | Suggestion |
| --- | --- | --- | --- |
| `invisible` | all | a run of the characters `strip_invisible` removes (soft hyphen, zero-width space, …) | `""` |
| `decomposed` | all | text that NFC writes differently: mostly a letter and the combining marks after it (`O` and U+0308); rarely, in Latin text, a word with a compatibility character, such as U+212A KELVIN SIGN for `K` | the NFC form: `Ö`, or the word |
| `mixed-script` | all | a word with Cyrillic and Latin letters, but not a Roman numeral, a technical abbreviation or a name of the lists with a Cyrillic suffix (`IIIда`, `PDFга`; since 0.12.0) | the word after `fold_homoglyphs`, or `None` when that leaves it as it is |
| `cyrillic-word` | Latin | a Cyrillic word, or a Cyrillic suffix after one of those (`PDFга`) | the word converted |
| `latin-1995-word` | Cyrillic, 2026 | `oʻ` or `gʻ`; in 2026 text also `sʼh` | the word converted |
| `latin-2026-word` | Cyrillic, 1995 | `ş ç ğ ö`; in Cyrillic text also their other forms | the word converted |
| `look-alike` | Latin | o with breve, acute or tilde, g with macron or acute, in place of `ö`/`oʻ` and `ğ`/`gʻ` | the word with `ö ğ` (2026) or `oʻ gʻ` (1995) |
| `letter-form` | Latin | o with macron or caron, s with comma below: the other forms of `ö` and `ş` | the word with `ö ş` (2026) or `oʻ sh` (1995) |
| `digraph` | 2026 | `sh` or `ch` | the word with `ş ç` |
| `wrong-mark` | Latin | `ʻ` where the tutuq belgisi `ʼ` belongs, or `ʼ` in `oʻ` or `gʻ` | the word with the right mark |
| `mark-form` | Latin | another character for one of the two marks, such as `'` | the word with `ʻ` and `ʼ` |

"Latin" is `latin_1995` and `latin_2026`. Other Latin words in Cyrillic text,
such as `Google`, are not findings. Two codes ask for a reader rather than a
fix:

- A `digraph` in 2026 text may be left from 1995, but it may also be a real s
  and h (`Ishoq`, `ashob`) or part of a foreign name (`Chrome`).
- A `look-alike` letter may have been typed for `oʻ`/`gʻ` or `ö`/`ğ`, but it
  may also be the real letter of a foreign word (`Nókis`).

There is no code for a letter of another alphabet: a foreign word is not a
mistake in Uzbek text. `Facebook`, `Straße` and, since 0.13.0, `STRAẞE` and
`ǅemal` are not findings (the capital `ẞ` and `ǅ ǈ ǋ ǲ` were `decomposed`
before, with `STRASSE` and `ǆemal` as the suggestion).

To report some codes only, pass `codes` (0.7.0): a list, tuple, set or
frozenset of codes of the table (`akademtranslit.checks.CODES`).
`validate_counts` takes the same arguments and returns how many findings
each code has, in the order of the table, without the codes that have none:

```python
>>> from akademtranslit import validate_counts
>>> text = "Oʻzbekiston va Toshkent shahri"
>>> validate(text, "latin_2026", codes=["digraph"])
[(15, 23, 'digraph', 'Toşkent'), (24, 30, 'digraph', 'şahri')]
>>> validate_counts(text, "latin_2026")
{'latin-1995-word': 1, 'digraph': 2}
>>> validate_counts(text, "latin_2026", codes={"digraph", "mark-form"})
{'digraph': 2}
>>> validate("Toshkеnt shahri", "latin_2026")  # a Cyrillic е, U+0435
[(0, 8, 'mixed-script', 'Toshkent'), (9, 15, 'digraph', 'şahri')]
>>> validate("Toshkеnt shahri", "latin_2026", codes=["digraph"])
[(9, 15, 'digraph', 'şahri')]

```

The findings are made first and picked after, so a word still gets at most
one, and a word whose finding is left out gets none in its place: in the
last example the word with a Cyrillic `е` is not a `digraph`. `codes=None`,
the default, reports every code, and an empty collection reports nothing. A
code that is not in the table raises `ValueError`, which lists the codes;
one string, such as `codes="digraph"`, raises `TypeError`, so that it is not
read as its letters. In JavaScript `codes` is an option, an array or a
`Set`, and `validateCounts` returns a plain object, its keys in the same
order:

```js
import { validate, validateCounts } from "./akademtranslit/js/src/index.js";

validate("Oʻzbekiston va Toshkent shahri", "latin_2026", {"codes": ["digraph"]}); // [[15, 23, "digraph", "Toşkent"], [24, 30, "digraph", "şahri"]]
validateCounts("Oʻzbekiston va Toshkent shahri", "latin_2026"); // {"latin-1995-word": 1, "digraph": 2}
```

### See how sure a conversion is

`validate` checks a text against one orthography; `convert_detailed`
(0.8.0) converts it and says, word by word, what the letters could not
tell. It takes the arguments of `convert` and returns a list of `Word`,
named tuples `(start, end, source, result, confidence, reasons,
alternatives)`: one for each word, each protected span and each piece of
text between them, so that the results join to what `convert` returns:

```python
>>> from akademtranslit import convert_detailed
>>> words = convert_detailed("Obyekt, Botsvana, 'bog' va funksiya", "latin_1995", "cyrillic", lexicon=False)
>>> "".join(word.result for word in words)
"Обект, Боцвана, 'бог' ва функсия"
>>> for word in words:
...     if word.confidence == "ambiguous":
...         print(word.source, "->", word.result, word.reasons, word.alternatives)
Obyekt -> Обект ('ye-after-consonant',) ('Объект', 'Обьект')
Botsvana -> Боцвана ('ts-split',) ('Ботсвана',)
bog' -> бог' ('closing-quote',) ('боғ',)
funksiya -> функсия ('siya-tsiya',) ('функция',)
>>> [(word.result, word.reasons) for word in convert_detailed("Obyekt, Botsvana", "latin_1995", "cyrillic")]
[('Объект', ('lexicon',)), (', ', ()), ('Ботсвана', ('proper-name',))]

```

`confidence` is `ambiguous` when one of the reasons is, `certain`
otherwise, and `alternatives` are the other forms the result may have,
without the result. The reasons, `REASONS`, in their order:

| Reason | Confidence | When | Alternatives |
| --- | --- | --- | --- |
| `lexicon` | certain | a stem of the table of stems was used (to Cyrillic) | |
| `proper-name` | certain | an official name of the table (to Cyrillic) | |
| `protected` | certain | a protected span, as it is | |
| `russian-skipped` | certain | a word of a passage that `skip_russian=True` keeps | |
| `english-skipped` | certain | a word of a passage that `skip_english=True` keeps (0.11.0), or a single English word (0.18.0) | |
| `homoglyph-folded` | certain | `fold=True` wrote the word in one alphabet | |
| `closing-quote` | ambiguous | the mark after `o` or `g` at its end closes a quote | the mark read as `oʻ` or `gʻ` |
| `ts-split` | ambiguous | to Cyrillic: the rules wrote `ц` for `ts`, which the table does not have there | with `тс` |
| `siya-tsiya` | ambiguous | to Cyrillic: the rules wrote `-сия` for `siya` after a consonant | with `-ция` |
| `ye-after-consonant` | ambiguous | to Cyrillic: the rules wrote `е` for `ye` after a consonant | with `ъе`, with `ье` |
| `foreign-letter-c-w` | ambiguous | a word read as Latin has `c` (not of `ch`) or `w`, and is kept as it is; not `°C`, `CO`, `Wh`, `kW` and their like, nor `Wi-Fi` (0.18.0) | |
| `code-or-abbreviation` | ambiguous | capitals with `SH` or `CH`, a hyphen and a number, `SH-200`: an abbreviation, whose letters are converted, or the code of a model (0.18.0) | the text as it is |
| `name-with-ts` | ambiguous | to Latin: a name with `Ц` first, `Цой`, or an initial, `Ц.`, written with `S` (0.18.0) | with `Ts` |
| `soft-sign-lost` | certain | to Latin: a `ь` that Latin does not write (not the one before `о`) | |

A word may have several reasons. An ambiguous word is not a wrong one:
`operatsiya` is `операция`, and still `ts-split`, since the letters do not
show it. The text between words is `certain`, with no reasons; where NFC
changes the text (a letter typed with a combining mark), a record may hold
more than one word, so that each starts and ends where the input can be
cut.

The JavaScript port has it since 0.9.0: `convertDetailed(text, source,
target, options)`, with the options of `convert`, gives an array of frozen
`Word` objects, `{ start, end, source, result, confidence, reasons,
alternatives }`, the same records as Python's, `start` and `end` in code
points; `REASONS` is exported too.

### Find the word a form belongs to

`stems` gives the words of a list that a word may be a form of, and `is_form`
asks it of two words (0.12.0). The library ships no list: give it yours, a
set, a dict or a `WordList`, in lowercase `latin_1995`, a verb as its `-moq`
word. The word itself may be in any of the three orthographies.

```python
>>> from akademtranslit import is_form, stems
>>> words = {"universitet", "vazirlik", "shahar", "oʻqimoq", "saylamoq", "metall", "aql"}
>>> stems("universitetlarimizdan", words), stems("Вазирлигининг", words), stems("şahrida", words)
(['universitet'], ['vazirlik'], ['shahar'])
>>> stems("oʻqiyman", words), stems("saylovchilar", words), stems("metallar", words)
(['oʻqimoq'], ['saylamoq'], ['metall'])
>>> is_form("vazirligining", "vazirlik"), is_form("gulxan", "gul"), is_form("boshqa", "bosh")
(True, False, False)

```

**A verb must be in the list as its `-moq` word.** The stem alone (`bor`,
`yoz`) is read as a noun, and the forms of the verb are not found:

```python
>>> stems("bordik", {"bormoq"}), stems("bordik", {"bor"})
(['bormoq'], [])
>>> is_form("yozmadim", "yozmoq"), is_form("yozmadim", "yoz")
(True, False)

```

If your list has verbs in another shape, add `moq` to their stems first.

- The result is a list, the longest stem first; the word itself, if the list
  has it, comes before them. There can be several: `ishlar` is a form of
  `ish` and of `ishlamoq`, and the letters do not say which is meant.
- By default only the suffixes that change a word are read: the plural, the
  possessives, the cases, the predicate (`talabaman`), the comparative, and
  the forms of a verb, with its voices (`yozilgan`), participles and nouns of
  action (`yozish`, `saylov`, `saylovchi`). `derived=True` also reads those
  that make a new word: `aqlli` and `aqlsiz` are then forms of `aql`,
  `kitobcha` of `kitob`, `onajon` of `ona`. They follow a misspelt word as
  easily (`xamkor`, for `hamkor`, is `xam` + `kor`): use them to link words,
  not to check them.
- Three misspellings are not read with `derived=True` since 0.16.0. `boshlik` and
  `boshligi` are not forms of `bosh` if your list has `boshliq` and does not have
  `boshlik` (with both, as `otaliq` and `otalik`, they are two words and
  `otalikni` is read). `metallli` is not a form of `metall`, `metalli` is: a third
  `l` is not written. `yozmoqli` is not a form of `yozmoq`, since a verb takes no
  `-li`; `tarmoqli` and `ilmoqli` are read, since those are nouns. `is_form` knows
  only the two words that you give it, so it cannot see `boshliq`.
- A second verb written in one word with the first is read since 0.13.0:
  `-ol-` (`topolmadim`, `oʻqiyolmadi`), `-aver-`, `-yver-` (`kelaveradi`,
  `oʻqiyverdi`), `edi` and `ekan` (`topgandi`, `topsaydim`, `borarmidi`,
  `borarkan`), and `topuvdi`, `topmovdi`. Only in the literary spelling:
  `topvordi`, `boʻvotti`, `topalmadim` and `oʻqiolmadi` are forms of nothing.
- `-ng` and `-ngiz` are read after a word in `-ni` since 0.19.0: `qoʻshningiz` is a form
  of `qoʻshni`. The same letters may be `-ning` or `-ing` after a shorter word, and that
  one comes first: with both `qoʻshni` and `qoʻsh` in the list, `qoʻshning` gives
  `qoʻsh`, and `qoʻshningiz` and `qoʻshningni` give `qoʻshni`.
- The plural of address, `-sizlar` and `-ngizlar`, is read since 0.14.0:
  `yozasizlar`, `yozdingizlar`, `yozgansizlar` are forms of `yozmoq`. After a
  noun it is not: `bolasizlar` are most often those without a child.
- The defective verb is read since 0.15.0, as forms of `emoq`: `edi`, `edim`,
  `edingiz`, `ekan`, `ekanman`, `ekanligi`, `emish`, `emas`, `emasman`,
  `emasligi`, `esa`, and since 0.16.0 `emasmisan`, `emasmisiz`. If your list
  has `emas` or `ekan` as a word of its own, that comes before `emoq`.
- The wish of a verb is read since 0.17.0: `borgim`, `koʻrgingiz`, `uxlagisi`
  (as in `uxlagisi keldi`, he felt sleepy). By § 37 of the rules of 1995 it is `-ki`
  after `k` (`ekkim` of `ekmoq`), `-qi` after `q` (`chiqqim` of `chiqmoq`), and `-gi`
  after anything else, `g` and `gʻ` too (`teggim` of `tegmoq`, `yigʻgisi` of
  `yigʻmoq`). Only a verb has it: `borgim` is a form of `bormoq` and not of `bor`,
  and `ekgim`, `chiqgim`, `tekkim` and `kitobgim` are forms of nothing. `yangisi` is
  then a form of `yangi`, and of `yanmoq` if your list has it.
- More of what closes a form is read since 0.17.0: `borsamikan`, `borganmikin`,
  `borgandirsan`, `yozganmishsan`, `borarmish`, `borgachgina`, `ketsaydikan`,
  `ertagayoq`, and after a few pronouns `kimdirga`, `nimadirni`, `bizningcha`,
  `menikidan`. Since 0.18.0 `-ki` after an imperative too: `aytingki`, `bilingizki`.
- An abbreviation that ends in `K` or `Q` takes `-ga` as well as `-ka` and `-qa`
  (0.15.0), since its letters are read by their names: `DNKga` and `DNKka` are
  forms of `dnk`, and `MJtKga` of `mjtk`. The `K` or `Q` has to be a capital and
  the `g` after it a small letter: `dnkga` and `DNKGA` are forms of nothing, as
  `bankga` is not a form of `bank` (`bankka`).
- An abbreviation of two letters is read since 0.16.0, if both are capitals and
  the suffix is in small letters: `PQda`, `PQga` and `PQqa` are forms of `pq`, and
  `XKning` of `xk`. `pqda` and `PQDA` are forms of nothing: any other word of two
  letters that begins with a consonant is no stem for a suffix (`ta` in `tayoq`).
- **A misspelt form is a form of nothing**, so that `stems` can be used to check
  words. `yozayapman` is one: after a consonant the present tense is `-yap-`
  (`yozyapman`). `boʻlsada` is another: the particle `-da` is written with a
  hyphen (`boʻlsa-da`).
- What changes in the stem is known: `k` and `q` (`vazirligi`, but `huquqi`),
  a vowel that goes (`shahri`), one that changes (`saylovchi`), `metallar`,
  `dohiysi`, `obroʻyi`. What only some words take is a closed list in
  `forms.py`: numerals (`beshov`, `ikkinchi`), words of time and place
  (`kuzgi`, `ichki`), the causatives of single verbs (`koʻrsatmoq`).
- A particle that the rules write with a hyphen is read with it only:
  `keldi-ku` is a form of `kelmoq`, `keldiku` is not.
- The imperative without a suffix is not read: `yoz` is also a word of its own
  (summer), as many bare stems are, and `yozma` is mostly an adjective.
  `yozing` and `yozsin` are forms of `yozmoq`.
- **The search key does not change.** `normalize` reads no suffixes:
  `normalize("kitoblar")` is not `normalize("kitob")`. To find the forms of a
  word, index the stems beside the key.

Measured on the 103,449 words of `evaluation/lexuz-2026-12/`: 64.3 % lead to
another word of the set (70.8 % with `derived=True`). The rest are mostly
stems themselves, abbreviations and names. In 300 of the links, chosen at
random and read by hand, 6 were wrong (2.0 %): a word that only begins and
ends as a form does, such as `arini` (`ari` + `ni`) read as `ar` + `i` + `ni`.
Short stems are wrong more often. `tools/evaluate_forms.py` counts and draws
the links again.

### Divide words at the end of a line

`syllables` divides a word, and `hyphenate` puts soft hyphens into the words
of a text: characters (U+00AD) that a browser, a PDF or a text processor shows
as a hyphen where a line ends, and nowhere else (0.13.0). Both read all three
orthographies.

```python
>>> from akademtranslit import hyphenate, syllables
>>> syllables("maktab"), syllables("sanʼat"), syllables("ўқитувчи"), syllables("şahar")
(['mak', 'tab'], ['sanʼ', 'at'], ['ў', 'қи', 'тув', 'чи'], ['şa', 'har'])
>>> syllables("kitoblar"), syllables("doʻstlik"), syllables("совуқроқ")
(['ki', 'tob', 'lar'], ['doʻst', 'lik'], ['со', 'вуқ', 'роқ'])
>>> syllables("taklif"), syllables("diagramma"), syllables("singil"), syllables("ilmdan")
(None, None, None, None)
>>> hyphenate("Kutubxonamizda yangi daftarlar bor.") == "Ku\u00adtub\u00adxo\u00adna\u00admiz\u00adda yangi daf\u00adtar\u00adlar bor."
True
>>> hyphenate("Кутубхонамизда янги дафтарлар бор.", "-")
'Ку-туб-хо-на-миз-да янги даф-тар-лар бор.'

```

**No answer is better than a wrong one.** The letters do not always tell where
a word is parted, and there `syllables` gives `None`:

| Between two vowels | Why | Examples |
| --- | --- | --- |
| `b p d t g k f v gʻ q x s z sh ch` before `r` or `l`, where no suffix begins | parted in some words and not in others | `tak-lif`, but `dia-gramma` |
| `ng` | one sound or two | `si-ngil`, but `men-ga` |
| three consonants or more | after the second or after the first | `ilm-dan`, but `silin-drik` |

A suffix that begins with `l` or `r` is parted from any consonant (0.15.0):
`-lar`, `-li`, `-lik` (`-liq`), `-lash`, `-lab`, `-lan`, `-la` in a verb, `-lim`
and `-roq`, as in `maktab-lar`, `hisob-lash`, `sing-lim` and `sovuq-roq`. The
rule knows them by the letters that follow, and by a short list the loanwords
where the same letters are no suffix: `respublika`, `reklama`, `deklaratsiya`.

It also gives `None` for a word of one vowel, and for what is not one word in
one of the orthographies: with a letter Uzbek does not have (`Washington`), of
two alphabets, with a digit or a hyphen.

`hyphenate` does not need the whole word: it marks the places that are certain
and leaves out the others.

- `ilmdan` is `ilm-dan` and `doʻstga` is `doʻst-ga`, since no syllable begins
  with `md` or `tg`; `kongress` has no mark, since one may begin with `gr`.
- One letter is never left alone at the end of a line or at its beginning:
  `oila` is `oi-la`, and `aka` has no mark.
- Protected spans stay as they are (`protect` is that of `convert`), and so do
  abbreviations (`AQSH`, `BMTga`), words with a digit, `@names`, `#tags`, words
  with a letter Uzbek does not have, and a word that has a soft hyphen already.
  The parts of a word with a hyphen are read as words.
- A place inside a Cyrillic letter is none: `милиция` is `ми-лиция`, where the
  1995 spelling has `mi-lit-si-ya`.

**Convert first, then hyphenate.** `convert` keeps soft hyphens, but it reads
what is on each side of one as a word, and the rules for a whole word do not
work then:

```python
>>> from akademtranslit import convert
>>> hyphenate(convert("konsert", target="cyrillic"), "-")
'кон-церт'
>>> convert(hyphenate("konsert"), target="cyrillic").replace("\u00ad", "-")
'кон-серт'

```

If a text has soft hyphens already, take them out before `convert`
(`text.replace("\u00ad", "")`) and before `normalize`, whose key is otherwise
that of another word. `validate` reports them as `invisible`.

**Known limitation.** A word with `sh` or `ch` that shows no orthography is
read as 1995, where they are one letter: `mushaf` alone gives `mu-shaf`, also if
it is the `mus-haf` of the 2026 alphabet. In a text with a word of 2026
`hyphenate` leaves such a word as it is.

Measured on the 103,449 words of `evaluation/lexuz-2026-12/`, abbreviations
among them: `syllables` divides 78.6 %, and `hyphenate` marks a place in 90.6 %
(63.1 % and 89.6 % before the suffixes of 0.15.0). On a spelling list of 87,775
words, which is not in the repository, they are 78.7 % and 95.0 %. In 400 of its
divided words, chosen at random and read by hand, no place was wrong, nor in 400
more with a place that is new in 0.15.0. In the 5,000 most frequent words of
`evaluation/lexuz-2026-12/` a word has 2.44 places instead of 2.30; all 692 that
changed were read, and no place was wrong.

**Patterns for TeX and LibreOffice.** [`hyphenation/`](hyphenation/README.md)
has the same rules as Liang patterns, for each of the three orthographies: TeX
files and `.dic` files, made by `tools/make_hyphenation.py`. A small reader of
such patterns gives the places of `hyphenate` on all of those words, and others
only in abbreviations (`bmt-da`), which patterns cannot tell from words; in
Cyrillic 0.04 % of the places are missing. LuaTeX and LibreOffice divided 20,000
of the words, chosen at random, exactly as that reader does; that was with the
patterns of 0.13.0. They are in the repository and in the source distribution,
not in the installed package.

### Suggest spellings (Python only)

Three slips are common in Uzbek Latin text, and the letters cannot tell
them: `e` for `ye` after a vowel (`patsient` for `patsiyent`), `s` for `ts`
after a vowel (`nitrogliserin` for `nitroglitserin`), and the tutuq belgisi
left out between a vowel and a consonant (`taqib` for `taʼqib`). A list of
correctly spelt words can tell them (0.5.0). The library ships no list: give
it yours as a `WordList`.

```python
>>> from akademtranslit import WordList, apply_spelling, suggest_spelling
>>> words = WordList(["patsiyent", "taʼqib", "aʼzo", "statut", "kitob"])
>>> suggest_spelling("Patsientga taqib, azolar va statusi", words)  # doctest: +NORMALIZE_WHITESPACE
[Suggestion(start=0, end=10, word='Patsientga', suggestions=('Patsiyentga',), rules=('ye',)),
 Suggestion(start=11, end=16, word='taqib', suggestions=('taʼqib',), rules=('tutuq',)),
 Suggestion(start=18, end=24, word='azolar', suggestions=('aʼzolar',), rules=('tutuq',))]
>>> apply_spelling("Patsientga taqib", words)  # doctest: +NORMALIZE_WHITESPACE
('Patsiyentga taʼqib',
 [Change(start=0, end=10, old='Patsientga', new='Patsiyentga', rule='ye'),
  Change(start=11, end=16, old='taqib', new='taʼqib', rule='tutuq')])

```

- **`WordList(words)`**, **`WordList.from_file(fp)`**: the list, from strings
  or from the lines of a text file you have opened, one word a line (`#`
  lines and empty lines left out; any iterable of lines will do). The
  library opens no file:

  ```python
  with open("sozlar.txt", encoding="utf-8") as f:
      words = WordList.from_file(f)
  ```

  Words are kept in lowercase and NFC, with the marks as the library
  writes them (`a'zo` is `aʼzo`); a word with a space is left out and
  counted in `skipped`. `a | b` and `WordList.union(a, b, …)` join lists;
  `len()` and `in` work. `known(word)` is true for a word of the list, and
  for one that begins with a word of the list of three letters or more
  followed only by Uzbek suffixes (`kitoblar`). After an abbreviation that ends
  in a capital `K` or `Q` they are `-ka` and `-qa` too (`DNKka`; 0.16.0). An
  abbreviation of two letters is read before a suffix when both are capitals and
  the suffix is in small letters: with `pq` in the list, `PQda` and `ПҚда`, not
  `pqda` or `PQDA` (0.16.0). Apart from that form it does not look for a word in
  Cyrillic in a list in Latin, so `китоблар` and `ПҚ` are not known there: convert
  the word first.
- **`suggest_spelling(text, words, *, protect=True, tutuq_min_length=5, mistakes=None)`**
  checks each word of the text outside the protected spans (`protect` as for
  `convert`; each part of a hyphenated word on its own) that is `latin_1995`:
  not one with a Cyrillic or a 2026 letter, a digit beside it, or a letter
  Uzbek does not have (`c`, `w`, `ó`, as conversion reads them), and not
  one the list knows; nor one more than 40 characters longer than the longest
  word of the list (0.12.0), the room for its suffixes. It tries one or two fixes -- `ye` (`e` after
  `a e i o u`), `ts` (`s` after a vowel, not the `s` of `sh`), `tutuq` (`ʼ`
  between a vowel and a consonant, not `y`, not beside `oʻ`, `gʻ` or another
  mark, only in a word of `tutuq_min_length` letters or more) -- and
  suggests the spellings the list knows, where each fix is inside the word of
  the list, not in its suffixes: `statusi` is not `statutsi` (`statut` +
  `si`). Each `Suggestion` has the place of the word, the word, the
  suggestions (sorted, in the case of the word: `PATSIENT` -> `PATSIYENT`)
  and the names of the fixes.
- **`apply_spelling(...)`** makes the suggestion where a word has only one,
  and returns the text and a list of `Change(start, end, old, new, rule)`,
  in the order of the text; a word with two suggestions or more is left as
  it is.

**Your own table of mistakes.** `mistakes` is a dict of the wrong spellings you
know, each with the right one (0.14.0); the library has none. A word of the
table is suggested as the table says, and so is a word that the list does not
know whose stem is in it, with its suffixes. The rule is then `mistake`. A verb
is in the table as its `-moq` word.

```python
>>> mistakes = {"kitop": "kitob", "qishlok": "qishloq", "oʻqmoq": "oʻqimoq"}
>>> suggest_spelling("Kitoplar", words, mistakes=mistakes)
[Suggestion(start=0, end=8, word='Kitoplar', suggestions=('Kitoblar',), rules=('mistake',))]
>>> apply_spelling("qishlokka kitop, taqib, oʻqdi", words, mistakes=mistakes)[0]
'qishloqqa kitob, taʼqib, oʻqidi'

```

The dict is read at each call. If you check many texts, or one word at a time,
read it once with `Mistakes(table)` and give that (0.15.0): with a table of 1,000
words, a call for one word is then some 45 times as fast, and with a longer table
more.

```python
>>> from akademtranslit import Mistakes
>>> ready = Mistakes({"shaxar": "shahar", "kitop": "kitob"})
>>> [suggest_spelling(word, words, mistakes=ready)[0].suggestions for word in ("shaxri", "kitopi")]
[('shahri',), ('kitobi',)]

```

**A word near an unknown one.** `suggest_near(word, words, *, most=3,
budget=None)` gives the spellings the list knows that differ from one word by
one mistake, the likeliest first (0.14.0): `x` for `h`; a consonant once for
twice, `e` for `ye`, `s` for `ts`, a tutuq left out, since 0.15.0 at any place
(`meyor`, `hayat`); letters whose sounds are
near (`k` and `q`, `b` and `p`, `o` and `a`), a vowel left out; a letter too
many, or two that changed places. A word the list knows, itself or by its stem
as `stems` reads it, has none; nor has a word of another orthography or with a
letter Uzbek does not have. A consonant that is missing and is not one of a pair
is not looked for, nor are two mistakes.

```python
>>> from akademtranslit import Budget, suggest_near
>>> words = WordList(["hafta", "mutaxassis", "universitet", "kitob", "kelmoq"])
>>> [suggest_near(word, words) for word in ("Xaftada", "mutaxasis", "universtet", "kelyabdi", "kitob")]
[['Haftada'], ['mutaxassis'], ['universitet'], ['kelyapti'], []]

```

A word takes about 1 ms with a list of 87,000 words. For a whole text give all
its calls one `Budget(n)`: it counts the spellings that the list is asked about,
up to about 100 for a word, and when it runs out the answers are empty.

**One kind of mistake, at any number of places.** Two functions with the same
arguments look for the words of the list that are typed like the given one
(0.15.0). `suggest_marks` puts in the marks that were left out: `oʻ` and `gʻ` for
`o` and `g`, and in Cyrillic `ў`, `қ`, `ғ` and `ҳ` for `у`, `к`, `г` and `х`.
`suggest_x_h` has `x` and `h` in each other's place. The list is in `latin_1995`
for both scripts.

```python
>>> from akademtranslit import suggest_marks, suggest_x_h
>>> words = WordList(["toʻgʻri", "oʻzbek", "oʻquvchi", "ogʻil", "oʻgʻil", "rahmat", "xursand"])
>>> [suggest_marks(word, words) for word in ("togri", "Ozbeklar", "укувчи", "ogil", "oʻzbek")]
[['toʻgʻri'], ['Oʻzbeklar'], ['ўқувчи'], ['ogʻil', 'oʻgʻil'], []]
>>> [suggest_x_h(word, words) for word in ("Raxmat", "hursandman", "рахмат", "rahmat")]
[['Rahmat'], ['xursandman'], ['раҳмат'], []]

```

The word with the longest stem comes first. A mark that is there stays, and the
`h` of `sh` and `ch` is not touched. A word that the list knows has no
suggestion, though another may have been meant (`oz` for `oʻz`). On words of
lex.uz with all their marks left out, or with every `x` and `h` in the other's
place, the right word came first for 98 to 99 %. A call takes about 0.1 ms and
one or two of the `Budget`, however many letters may be wrong; the first call
with a list of 87,000 words takes 0.2 s more, to put them in order.

Some write `u` for `oʻ` in Latin: `tulov`, `uqituvchi`, `kursatish`. With `u=True`
(0.17.0) `suggest_marks` looks for those too, along with `g` for `gʻ`, in a word of
at least four letters and only if it finds nothing with `o`:

```python
>>> words = WordList(["toʻlov", "oʻqituvchi", "toʻgʻri", "koʻrsatmoq", "sutka", "boʻlmoq", "bulamoq"])
>>> [suggest_marks(word, words, u=True) for word in ("tulov", "Uqituvchilar", "tugri", "kursatish", "sutka")]
[['toʻlov'], ['Oʻqituvchilar'], ['toʻgʻri'], ['koʻrsatish'], []]
>>> suggest_marks("tulov", words), suggest_marks("buladi", words, u=True)
([], [])

```

Use it for a short text, a search or a message, that has no marks in it at all. In a
text that has some, a `u` is most often a `u`: of the words of lex.uz that a list of
87,000 words does not know, `kurilish` is `qurilish` and not `koʻrilish`. For a word
that the list knows the function gives nothing, here as before: `buladi` may be
`boʻladi`, but it is a form of `bulamoq` too. Of the words of that list with `oʻ`,
typed with `u`, the right one came first for 92 %, and 5 % were words as they were
typed. The longest words take 1.3 times as long as without `u`.

**A word in Cyrillic.** `cyrillic_spelling(word)` gives a word that lacks a
`ь`, `ъ`, `ц` or `э` with it, and `None` for one that is right or that the
library cannot tell to be wrong (0.14.0). It needs no list: it knows the
loanwords of the
[table of stems](#words-the-letters-cannot-tell-the-table-of-stems-040), and
since 0.15.0 its names.

```python
>>> from akademtranslit import cyrillic_spelling
>>> [cyrillic_spelling(word) for word in ("албом", "Аксия", "патсиентлар", "альбом", "АТС")]
['альбом', 'Акция', 'пациентлар', None, None]
>>> [cyrillic_spelling(word) for word in ("Марсел", "Ню-Йорк", "Марсель", "Иркутск")]
['Марсель', 'Нью-Йорк', None, None]
>>> [cyrillic_spelling(word) for word in ("спорцмен", "Вацон", "спортсмен", "автоматсоз")]
['спортсмен', 'Ватсон', None, None]
>>> [cyrillic_spelling(word) for word in ("айцайдим", "ҳаёциз", "сервикал", "лицей", "концерт")]
['айтсайдим', 'ҳаётсиз', 'цервикал', None, None]
>>> [cyrillic_spelling(word) for word in ("депосит", "магасинлар", "ресурс", "висит", "сокол")]
['депозит', 'магазинлар', None, None, None]

```

It adds those letters, writes `з` for `с` in the loanwords that the table has so
(`депосит`; 0.17.1; not in `висит` and `сокол`, which are words of their own), writes
`тс` for a `ц` where the table has a stem or a name with `тс` (0.16.0) or where the
word ends as a form in `т` + `с` does (`айцайдим`; 0.17.0), writes the roots of
scientific terms (0.17.0), and changes nothing else, so
`обьект` (for `объект`) is `None`. So is a word with a capital after its first
letter, which may be an abbreviation: give the words of a heading in lowercase. In a
word of less than five letters `тс` is `ц` only at the start (`тсех`, but not `атс`;
0.15.0). A longer word with `тс` that is two parts of a compound, or an abbreviation in
lowercase, can be read wrong (`ўтсўндиргич`).

**Known limitations.** The fixes are tried on the letters alone, so a word
the list knows in another sense can be suggested. A word written without
the `ʻ` of `gʻ` may read as a short word with the tutuq and a suffix:
`tamga` (for `tamgʻa`) gets `taʼmga` when the list has `taʼm` (`taʼm` +
`ga`), and `apply_spelling` makes it. The `ʻ` of `oʻ` and `gʻ` is not one
of the fixes of `suggest_spelling`: tried on real text, it suggested far more
wrong spellings than right ones (`oyda` → `oʻyda`). `suggest_marks` tries it for
one word, and `apply_spelling` does not use that. The suggestions are for a reader
to accept.

`WordList.from_file` reads the lines it is given and opens no file itself,
and `Suggestion` and `Change` are plain immutable classes: the library still
reads and writes no files and imports only `re`, `unicodedata` and
`warnings`, and `zlib` for documents (see [PRIVACY.md](PRIVACY.md)). The JavaScript port has no
spelling functions.

## Command line

The package installs a command, `akademtranslit`; `python -m akademtranslit`
runs the same tool.

```text
akademtranslit [--version] COMMAND ...
akademtranslit convert   [FILE] [--from SCRIPT] [--to SCRIPT] [--no-protect] [--keep WORD ...]
                         [--no-lexicon] [--fold] [--no-dates] [--skip-english]
akademtranslit validate  [FILE] --orthography SCRIPT [--codes CODES] [--ignore CODES] [--counts]
                         [--no-protect] [--no-lexicon] [--json]
akademtranslit report    [FILE] [--no-protect] [--skip-english] [--json]
akademtranslit normalize [FILE]
akademtranslit hyphenate [FILE] [--mark TEXT] [--no-protect]
akademtranslit mend      [FILE] [--lines] [--words LIST]
akademtranslit document  IN OUT [--from SCRIPT] [--to SCRIPT] [--no-protect] [--keep WORD ...]
                         [--no-lexicon] [--fold] [--no-dates] [--no-skip-english] [--mend] [--force]
akademtranslit texts     IN [--json]
```

Each command but `document` and `texts` reads `FILE`, or standard input when it
is `-` or not given, as UTF-8, and writes UTF-8 to standard output. Line ends
come out as they went in, and no file is written. `SCRIPT` is `cyrillic`,
`latin_1995`, `latin_2026` or a language tag for one of them.

- `convert` writes `convert` of the text and nothing else. `--from` defaults
  to `auto` and `--to` to `latin_2026`; `--fold` (0.8.0) is `fold=True`,
  `--no-dates` (0.9.0) is `dates=False`, `--skip-english` (0.11.0) is
  `skip_english=True`, off unless it is given. `--keep WORD` (0.12.0) keeps a word as it is, such as
  the name of a company, and converts the suffix after it; give it once for
  each word (`--keep AKADEMTECH --keep AslMatn`). It is
  `Protect(terms=[...])`, and with `--no-protect` its words are all that is
  protected.
- `validate` writes one line per finding of `validate`:
  `FILE:LINE:COLUMN: CODE: FOUND -> SUGGESTION`, without the arrow when there
  is no suggestion. Lines and columns count from 1, columns in characters.
  `invisible` and `decomposed` are shown as code points. `--codes` (0.7.0)
  reports only the codes it lists, and `--ignore` leaves out the codes it
  lists, each separated by commas; with both, the codes of `--codes` that
  `--ignore` does not list. They are the `codes` argument of `validate`, so
  a word whose finding is left out gets no other. `--counts` (0.7.0) writes
  `CODE: NUMBER` for each code with a finding instead, in the order of the
  table in "Check a text" (`validate_counts`).
- `report` writes `migration_report` of a `latin_1995` text: the counts, then
  what to check, in the form `validate` uses. `--skip-english` (0.18.0) keeps English
  as `convert --skip-english` does, and lists it with the code `english-skipped`.
- `normalize` writes the search key (`normalize`) of each line.
- `hyphenate` (0.13.0) writes the text with soft hyphens where its words may be
  divided, or with `--mark TEXT` there: `--mark -` shows the places.
- `mend` (0.18.0) writes `mend` of the text: `--lines` is `lines=True`, and `--words LIST`
  a file with your list of words, one in a line.
- `document` (0.11.0) converts the document `IN`, a DOCX, PPTX, XLSX, ODT,
  ODP, ODS or EPUB, into the file `OUT` (see "Documents"). An `IN` whose name ends
  with `.html`, `.htm`, `.xhtml`, `.srt`, `.vtt`, `.po` or `.json` is read as that
  text file (0.12.0). It writes over an `OUT` that exists only with `--force`, and never over `IN`. The options are those of
  `convert`, but English passages are kept unless `--no-skip-english` is
  given; `--mend` (0.18.0) is `mend=True`. The report goes to standard error: the counts, each ambiguous word
  with how often it comes, and each warning, with the sheet and the texts it
  is about.
- `texts` (0.14.0) writes the paragraphs of the document `IN`, which is read as
  by `document`, to standard output: one in a line, with one space for each run
  of spaces and line ends in it. `--json` writes a list of them as they are.

`--json` writes the findings, the counts, the report or the texts as JSON instead. `--no-protect`
converts and checks URLs, e-mail addresses and the other protected spans too.
`--no-lexicon` writes Cyrillic, and suggests it, by the rules alone, without
the table of stems (`lexicon=False`).
The library's warnings, such as the one for the tag `uz`, go to standard
error as `akademtranslit: warning: ...`.

| Exit code | Meaning |
| --- | --- |
| 0 | done; nothing found |
| 1 | `validate` found something; or `report` found that the text does not come back, or something to check besides `separator` and `english-skipped` |
| 2 | an error: a file that cannot be read or written, input that is not UTF-8, an unknown orthography, tag or code, `--codes` with no code, a document that cannot be read as one (the message has the code), an `OUT` that exists |

```console
$ printf "Oʻzbekiston Respublikasi\nma'no https://shahar.uz\n" > matn.txt
$ akademtranslit convert --from latin_1995 matn.txt
Özbekiston Respublikasi
maʼno https://shahar.uz
$ akademtranslit validate --orthography latin_1995 matn.txt
matn.txt:2:1: mark-form: ma'no -> maʼno
$ akademtranslit validate --orthography latin_2026 --counts matn.txt
latin-1995-word: 1
mark-form: 1
$ akademtranslit report matn.txt
words: 3
changed: 1
protected: 1
round trip: yes
rules: uz-2026-alphabet+project-2027.01
to check: 1
matn.txt:2:1: mark-form: ma'no -> maʼno
$ echo $?
1
$ akademtranslit document maqola.docx maqola-2026.docx
format: docx
words: 18
changed: 8
ambiguous: 0
warnings: 0
```

## JavaScript

[`js/`](js/README.md) holds a port of the library to JavaScript: ES modules
with no dependencies, the same files in Node and in a browser. It reproduces
the golden vectors of the same release byte for byte
(`js/test/golden.test.js`, run in CI). It is not on npm; its README says how
to use it from a clone of this repository. It has everything but the
spelling suggestions, which are Python only.

The table of stems (see "Words the letters cannot tell") is a module of its
own in the port, `akademtranslit/lexicon`, which the main module does not
load: pages that never write Cyrillic do not carry its 25 KB (gzipped).
Passed as an option, `toCyrillic(text, { lexicon })`, it gives the Python
library's default output byte for byte; without it, the port gives what
Python gives with `lexicon=False`.

Documents are a module of their own too, `akademtranslit/documents`
(0.11.0), 58 KB (gzipped) beside the main module, and so are the forms of a
word, `akademtranslit/forms` (0.12.0), 7 KB, and the mending of a text,
`akademtranslit/mend` (0.18.0), 17 KB. The main module loads none of them.

## Supported orthographies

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

### Context-dependent rules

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

The `ц` rule, from Cyrillic to Latin, in order (0.3.2):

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
does not change: `marganes` → `марганес` (see "Known lossy mappings").

The separator needs a note. In `latin_1995`, `sh` is a digraph, so a genuine
s+h sequence has to be separated with the tutuq belgisi or it reads as `ш`. The
2026 alphabet does not need the separator, because `ş` carries that sound —
`Isʼhoq` becomes simply `Ishoq`, while `ish` (work) becomes `iş`. The pair
survives the round trip in both directions.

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
  (otsimon was оцимон), and `-soz` and ketsaydi until 0.16.0. The table of
  stems below has some compounds, such as otsoqol (отсоқол).
- pitsa and nitsa are wrong by the rules either way: питса and нитса now, пица
  and ница before 0.1.1. The table of stems below has them, пицца since 0.14.0
  and Ницца since 0.15.0.

### Two spellings from the official dictionary (0.4.0)

The «Oʻzbek tilining katta imlo lugʻati» (Kafolat print, 2023) settles two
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
"Dates and month names").

### Words the letters cannot tell: the table of stems (0.4.0)

The 1995 Latin alphabet has no letter for `ц` after a consonant, for `ъ` and
`ь`, or for `э` inside a word, so the rules above cannot tell
`rekonstruksiya` (реконструкция) from a word with `с`, or `obyekt` (объект)
from one without `ъ`. Those are facts about words, not rules, and the
library keeps them as data: a table of 2,011 stems, made from the words that
lex.uz writes in both scripts, since 0.4.1 from a list of medical stems,
since 0.5.0 with a review of the table and the first parts of compound
words, since 0.14.0 from a list of loanwords, since 0.15.0 from a short list
of misspelt ones, and since 0.17.0 with the roots of scientific terms.
Converting to Cyrillic uses it by default;
`lexicon=False` gives the rules alone:

```python
>>> to_cyrillic("Avtomobil va kompyuterlar, obyektlarning rekonstruksiyasi")
'Автомобиль ва компьютерлар, объектларнинг реконструкцияси'
>>> to_cyrillic("Avtomobil va kompyuterlar, obyektlarning rekonstruksiyasi", lexicon=False)
'Автомобил ва компютерлар, обектларнинг реконструксияси'

```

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

`tools/build_lexicon.py` makes the table from `evaluation/lexuz-2026-12/`
(see the README there): 105,832 word forms that lex.uz writes in Cyrillic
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

The table also has the first parts of 49 compound loanwords (0.5.0;
`prefixes.tsv` there): `aero`, `avto`, `foto`, `kino`, `tele`, `ultra` and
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

Since 0.17.0 the table also has the roots of scientific terms, 200 of them
(`evaluation/terms-2026-12/families.tsv`): `sit-` and `sefal-` цит-, цефал-,
`-feksiya` -фекция, `-sepsiya` -цепция, `miel-` миел-, `-ektomiya` -эктомия,
`mult-` мульт-. They are found inside a word too, in what no stem of the table
writes, so a term need not be in any list. Both spellings of a term give the
same Cyrillic:

```python
>>> to_cyrillic("sitokin, intraserebral, gidrosefaliya, reinfeksiya, kontrasepsiya")
'цитокин, интрацеребрал, гидроцефалия, реинфекция, контрацепция'
>>> to_cyrillic("mielitda, appendektomiya, multivitaminlar, nutrient")
'миелитда, аппендэктомия, мультивитаминлар, нутриент'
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
`evaluation/places-2026-12/README.md`).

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
abbreviations; in capitals see "Abbreviations of Uzbek".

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
table; it changes there only by the two rules above.

### Dates and month names

Cyrillic writes no hyphen after the number of a year or of a day of the
month, as the 1956 spelling rules do (paragraph 47); Latin writes one (rule
56 of Resolution No. 339 of 1995). From 0.3.2 `convert`, `to_latin` and
`to_cyrillic` write the separator as the target does when a date changes
script. Within one script — `latin_1995` ↔ `latin_2026`, or an orthography
to itself — the separator is the author's and stays as written:

```python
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

### Roman numerals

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
`И. Бўриев`. The known limits: an Uzbek word in capitals that is also a
numeral stays Latin (`MIX`, `DIV`); a numeral before a suffix is not a
member of a series, so one letter before it is read on its own,
`I–IIIda` → `И–IIIда` (`I–III boblarda` → `I–III бобларда` is right);
`Pyotr I.` and `Karl V.` at the end of
a sentence are read as initials, `Пётр И.`, `Карл В.`; any capitalised
word before one letter makes it a numeral, the first word of a sentence
too, `Variant V` → `Вариант V`; a ruler's numeral linked by a comma to a
letter before `harf` is read as a letter, `Nikolay I, V harfi` →
`Николай И, В ҳарфи`; and in a list numbered with a spaced dash one
letter is a letter, `I – kirish, II – asosiy qism` →
`И – кириш, II – асосий қисм`: with no numeral after the dash, one letter
cannot be told from a numeral, as in `X – nomaʼlum, V – tezlik` →
`Х – номаълум, В – тезлик`. From Cyrillic to Latin a numeral is already
Latin and stays.

### The two modifier marks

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

## Guarantees, and their limits

**Lossless.** `latin_1995` ↔ `latin_2026` round-trips exactly for text in
canonical form: marks written as `ʻ` and `ʼ`, and each word, or each letter
unit of it (`ToshDU`, `OʻzBEKISTON`; see Case below), in lower case, with an
initial capital, or in all caps (`OʻZBEKISTON` included); protected spans,
such as `McDonald`, come back as they were, and so does a word with a
letter Uzbek does not have -- `c`, `w`, `ó`, `ı` (0.5.0) -- its marks
included. Other input comes back
canonicalised — `o'zbek` as `oʻzbek`, `AQSh` as `AQSH`, `MCHJ` as `MChJ`, which
is how the list of abbreviations has it (0.16.0). `migration_report`
checks one text and lists the words that do not come back (see "Migrate an
existing corpus to the 2026 alphabet").
Cyrillic → Latin → Cyrillic round-trips exactly over the native Uzbek letter
inventory, with two gaps: `т` followed by `с` comes back as `ц` unless the `s`
starts a suffix the `ts` rule knows (`ўтсўндиргич`, `тижоратсарой`; see
Context-dependent rules), and `ъ` after `ў` does not come back (`мўъжиза` →
`moʻjiza` → `мўжиза`). Both are enforced by the test suite. That is with
`lexicon=False`. With the table of stems, the default, a word whose stem is
in the table comes back as the table has it -- as lex.uz writes it most
often, or as the medical list or the review does -- which may not be how it
was written:
`мебел` → `mebel` → `мебель`, while `мўъжиза` now comes back. A date written
with a hyphen in Cyrillic comes back as the 1956 rules write it, without one
(`2026-йил` → `2026-yil` → `2026 йил`; see "Dates and month names").

**Case.** Case is kept per letter unit, not re-applied to the whole word. A
word is split where a lowercase letter is followed by a capital, and each part
keeps its own case. `Sh` and `Ch` are one letter in `latin_1995`, so the `h`
after a capital `S` or `C` counts as a capital when the word has another
capital. A word is also split where two or more capitals are followed by a
lowercase letter, so an abbreviation keeps its case before a suffix:
`AQSh|da`, `Tosh|DU|ga`. Each unit is cased by its own letters: the `Sh` of
`TerSh` has no other capital, so it is an initial capital, `TerŞ` in 2026. A
word with irregular case keeps it letter by letter when the output is as long
as the input:

```python
>>> to_latin("«AKADEMTECH» MChJ, AQSh va ToshDU")
'«AKADEMTEÇ» MÇJ, AQŞ va ToşDU'
>>> to_cyrillic("OʻzMU va AQSh"), to_latin("OʻzBEKISTON", variant="latin_1995")
('ЎзМУ ва АҚШ', 'OʻzBEKISTON')
>>> to_latin("AQShda va ToshDUga"), to_cyrillic("MChJning")
('AQŞda va ToşDUga', 'МЧЖнинг')

```

A word typed with broken case keeps it too: `OʻzBEKISTON` gives `ÖzBEKISTON`,
as the CLDR transform does. One known limitation: `АҚШ` and `AQŞ` have a
single letter for `Sh`, so they give `AQSH` in `latin_1995`, and `АҚШда` gives
`AQSHda`, where the official spelling is `AQSh`, `AQShda`. Telling the two
apart takes a list: `МЧЖ` is in that of 0.16.0, and gives `MChJ`.

**Protected spans.** Every span that `segments` finds — a URL, an e-mail
address, a DOI, markup, a placeholder, a path, a term, a token — comes out of
`convert`, `to_latin` and `to_cyrillic` byte for byte, for every source and
target; the test suite checks this on every golden input. Since 0.5.0 an
Uzbek suffix after a term, or after a token that ends in a digit or in two
capitals, is not part of its span, and is converted.

**Composed text.** `convert`, `to_latin` and `to_cyrillic` compose the text
outside protected spans (Unicode NFC) before they convert it. A letter typed
as a base letter and a combining mark — `O` followed by U+0308 COMBINING
DIAERESIS — is converted as the one letter, `Ö`, and the converted text comes
out in NFC; protected spans still come out byte for byte. `detect_script`
reads the text in NFC too. `script_spans`, `homoglyph_spans`,
`fold_homoglyphs`, `segments` and `normalize_apostrophes` do not compose:
their pieces join to the input exactly as it was. `validate` reports such a
letter as `decomposed`.

**Known lossy mappings.** Four Cyrillic letters occur only in Russian
loanwords, and folding them is deliberate; `ъ` is dropped where the 1995
spelling drops it:

| Letter | Behaviour | Reason |
| --- | --- | --- |
| щ | merges with ш → `sh` | no distinct sound in Uzbek |
| ы | merges with и → `i` | no distinct sound in Uzbek |
| ь | dropped, except `y` before `о` (`бульон` → `bulyon`); not reversible by the rules, except in a month name standing alone (`iyun` → `июнь`); the table of stems has the common words (`avtomobil` → `автомобиль`) | not represented in either Latin alphabet |
| ц | `s` at the end of a word and before Uzbek suffixes only, `ts` after a vowel elsewhere, `s` otherwise; not reversible by the rules (`марганец` → `marganes` → `марганес`); the table of stems has the common words (`rekonstruksiya` → `реконструкция`) | a heuristic; loanword spelling is genuinely inconsistent |
| ъ | dropped after a consonant before `е ё ю я` and after `ў` (`объект` → `obyekt`, `мўъжиза` → `moʻjiza`), `ʼ` elsewhere; not reversible by the rules; the table of stems has the common words (`obyekt` → `объект`) | the 1995 spelling writes no mark there, so the Latin side has nothing to restore it from |

The table of stems (see "Words the letters cannot tell") restores these
letters in the words that lex.uz writes them in; other words come back by
the rules.

**Script detection is a heuristic.** A `latin_2026` word containing none of
the four reformed letters is indistinguishable from a `latin_1995` one. That is
harmless for nearly every word — the two orthographies write them identically —
but not for a separated s+h: `Ishoq` is Исҳоқ in `latin_2026` and Ишоқ in
`latin_1995`. With `source="auto"` such a word is read as the words around it
show (see "Text in more than one orthography"), and a short text may show too
little. Pass `source` explicitly when the orthography is known from context.

**Out of scope.** `normalize` folds orthography, not romanization choice. It
does not treat `Xomidov` and `Khomidov`, or `Jasur` and `Zhasur`, as the same
string — those are different transcription conventions, and collapsing them
would merge names belonging to different people. Handle them upstream as scored
candidates. Translation matching and fuzzy or edit-distance matching are
likewise out of scope.

**Other forms of `ö` and `ş`.** Law No. O'RQ-1184 writes the letters as `ö`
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

## Known limitations

What the letters of a text do not tell, and what the library does then.
Each is a choice, not an accident; the tests hold the library to it.

- **A word in two scripts.** A word typed with letters of both alphabets --
  a Cyrillic `Е` (U+0415) in `IgE`, a Latin `e` in `Тошкeнт` -- has a
  Cyrillic letter, so it is read as Cyrillic: `IgЕ` gives `IgYe` in
  `latin_1995`. Pass `fold=True` (since 0.8.0), or run `fold_homoglyphs`
  first, to read it in the alphabet most of its letters are in (see "Detect
  what you were handed"). It is not the default: a word with as many
  letters of each, or with a letter that has no look-alike, cannot be told,
  and `fold` leaves it as it is.
- **A mark at the end of a word.** After `o` or `g`, a mark at the end of a
  word is a closing quote when it pairs with a quote that opens before it on
  its line (since 0.9.0; see "The two modifier marks"): `'ma'no'` gives
  `'маъно'`, but `'bog'` gives `'бог'` too, though it may be `bogʻ` with its
  closing quote missing. A closing `ʻ` pairs only with the same opening `ʻ`:
  in `'Sogʻ boʻlingʻ dedi` it does not pair with `'`, so the mark at the end
  of the first word is the closing one, the reading of 0.8.0: `'Сог' бўлинғ
  деди`, not `'Соғ бўлинг' деди`. `convert_detailed` marks such a word
  `closing-quote`, with the other reading.
- **One 2026 word in a short text read with `auto`.** `source="auto"` reads a
  whole text as `latin_2026` when its words with a 2026 letter -- `ş ç ğ ö`,
  or `ș`, as Romanian names have it -- are no fewer than those with `sh` or
  `ch` and none has `oʻ` or `gʻ` (see "Text in more than one orthography"),
  and then `sh` is s and h: `Brașov va Toshkent` → `Брашов ва Тосҳкент`.
  When the text is known to be 1995, pass `source="latin_1995"`: `Brașov`
  is then foreign and stays as it is (since 0.9.0), `Brașov ва Тошкент`.
- **`ts` and `s` in foreign proper names.** The rules write `ц` for `ts`
  (see "Context-dependent rules"), and the table of stems has common words.
  Of names it has the official ones of countries and territories
  whose official Cyrillic no rule gives back, four since 0.8.0 with `тс`
  or `с` there (`Botsvana` → `Ботсвана`) and 20 since 0.9.0, and since 0.15.0
  a list of places and people, now 101 (`Irkutsk` → `Иркутск`; see the next
  item and "Words the letters cannot tell"). Any other name is
  written by the rules; keep one as it is written with
  `Protect(terms=...)`. `convert_detailed` marks each `ц` the rules wrote
  for `ts` as `ts-split`, with the form with `тс`.
- **`ь`, `э` and `йо` that the Latin does not show.** The 1995 Latin
  alphabet has no letter for `ь`, for `э` inside a word, or for `йо` apart
  from `yo`; where a Latin word gives no sign of them, they are not put back
  (`Olga` → `Олга`, `Igor` → `Игор`, for Ольга, Игорь). This is on
  purpose: the library writes the Cyrillic of the 1995 rules, and the table
  restores these letters only in the words lex.uz writes them in and, since
  0.9.0, in the 20 official names of the classifier that have them
  (`Belgiya` → `Бельгия`, `Pitkern` → `Питкэрн`, `Mayotta` → `Майотта`;
  0.8.0 wrote `Белгия`, `Питкерн`, `Маётта`), and, since 0.15.0, in the
  names of its list of places and people. An official name of the table keeps
  its Cyrillic before a suffix as it is: `Belarusda` → `Беларусьда`,
  `Tayvanga` → `Тайваньга`; whether official Cyrillic writes the `ь` there
  is an open question. `Men oroli` with its suffixes is the name (`Men
  orolida` → `Мэн оролида`), even in a sentence that begins with the
  pronoun `Men` and goes on with `oroli...`.
- **A name, then an apostrophe and a suffix.** After an abbreviation Cyrillic
  drops the mark since 0.16.0 (`BMT'ga` → `БМТга`), but `Botsvanaʼga` is read by
  the rules for now, as one word with the tutuq belgisi in it: `Боцванаъга` (a
  name of the table is not found with a mark after it). Keep such a word as it
  is written with `Protect(terms=...)`. After a technical abbreviation or name,
  which stays in Latin (0.12.0), the mark stays: `PDF'ga` → `PDFʼга`.
- **Abbreviations that are not in the list.** `RMK`, `BMT` and most others need no
  list. One whose Cyrillic has a letter that the Latin does not show, `REV`
  for `РЭВ`, is read by the rules (`РЕВ`) until it is in
  `UZBEK_ABBREVIATIONS`. In a word of six capitals or more `TS` is `Ц`, also when
  it is an abbreviation with its suffix in capitals (`RTSLAR` → `РЦЛАР`).
- **A part beside a technical abbreviation.** The rule sees capitals, not
  words: `PDF-FAYL` stays, though `FAYL` is Uzbek, and `PDF/A-2b` gives
  `PDF/A-2б`, since it keeps one part and no more. `Google` and the other names
  are read in their own spelling only: `GOOGLE` gives `ГООГЛЕ`.
- **`e-` and a hyphen.** `e-pochta` and `e-hukumat` give `е-почта` and
  `е-ҳукумат`: the prefix is the Cyrillic `е` with its hyphen, as official
  texts write it. This is on purpose.
- **Russian passages.** Cyrillic text is converted as Uzbek, Russian
  passages included: `щ` becomes `sh` and `ы` `i` (see "Known lossy
  mappings"). `skip_russian=True` (since 0.8.0; in JavaScript since
  0.9.0) keeps the passages `russian_spans` finds, but that is a
  heuristic: it finds 24 of 40 Russian passages of its test set (see "Russian
  passages"). A short Russian sentence, or one without `щ`,
  `ы` and two function words, is converted. An Uzbek sentence of three
  words or more without `ў қ ғ ҳ` is kept if it has two words such as `она`
  and `от`, or if it has `щ` or `ы` and no other word that the library knows to
  be Uzbek (`Чемпион лыжани ечди.`).
- **Words with two readings.** Some Latin words are two words in Cyrillic, and
  the library writes one of them, whatever the text is about. `yod` is `ёд`
  (memory) and `йод` (iodine): it gives `ёд`, and `yodli tuz` gives `ёдли туз`,
  while `yodlangan` gives `йодланган`, as lex.uz has it. To Latin both are `yod`.
  `mol` is `мол` (cattle) and `моль` (the unit of chemistry): it gives `мол`.
  `convert_detailed` does not mark these words: read a text about chemistry by
  eye.
- **English passages.** English in a text is converted as Uzbek. Into the
  1995 alphabet that changes little, but `The` gives `Тҳе` in Cyrillic, and
  `She` gives `Şe` in the 2026 alphabet. `skip_english=True` (since 0.11.0)
  keeps the passages `english_spans` finds, 70 of 80 of its test set and
  none in 90 Uzbek texts, and since 0.18.0 single words of a list (see "English
  passages"). It is off by default, but for documents. A name in an Uzbek
  sentence, outside quotes, and a title with no small word of English are
  missed; keep them with `Protect(terms=...)`.
- **Codes and numbers of models.** `SH-200` and `CHM-7` are read as abbreviations:
  `Ş-200` in the 2026 alphabet, `Ш-200` in Cyrillic. If it is the code of a
  model, it should stay: `convert_detailed` marks it (`code-or-abbreviation`,
  0.18.0), and `Protect(terms=...)` keeps it. A code of three parts or more with
  a number, `ID-CH-0045`, stays by itself when it has `SH` or `CH`; `UZ-AB-0045` is
  `УЗ-АБ-0045` in Cyrillic, and `ID-AB-0045` is `ID-АБ-0045`, since `ID` stays.
- **`Ц` at the start of a name.** `Цой` is `Soy` in Latin and `Эргашев Ц.` has `S.`,
  by the rule for `ц`. A passport may have `Tsoy`: `convert_detailed` marks such a name
  and such an initial (`name-with-ts`, 0.18.0), but no common word, `Цирк` or `Цемент`.
- **Documents.** What `convert_document` does not convert, and the two places
  where a paragraph differs from `convert`, are listed under "Documents".

**The 2026 spelling rules.** Law No. O'RQ-1184 fixes the 2026 alphabet.
Detailed spelling rules for it have not been adopted yet (December 2026). Until
they are, the library applies the 1995 rules with the four letters replaced,
and writes a real s + h without the separator. When official rules are
published, the outputs they change will change in a minor release, with a
golden diff.

**Rules version.** `RULES_VERSION` names the rules the conversion functions
follow:

```python
>>> from akademtranslit import RULES_VERSION
>>> RULES_VERSION
'uz-2026-alphabet+project-2027.01'

```

The part before `+` is the official basis: `uz-2026-alphabet` is the 2026
alphabet of Law No. O'RQ-1184, without official spelling rules. The part after
it is this project's rule set, named by the year and month of the release that
last changed the output of `convert`, `to_latin` or `to_cyrillic`. When that
release is the second or a later one in its month to change the output, its
number in the month follows: 0.3.0 was `2026.11`, 0.3.2 `2026.11.2`, 0.4.0,
with the table of stems, `2026.12`, 0.4.1 `2026.12.2`, 0.5.0 `2026.12.3`,
0.6.1, with the quote marks around a word, `2026.12.4`, 0.8.0, with the
quote that closes a word after `o` or `g` and the official names,
`2026.12.5`, 0.9.0, with 20 more official names, the closing mark in
Cyrillic, the quote that pairs on its line and the foreign words of
`latin_1995`, `2026.12.6`, and 0.12.0, with the technical abbreviations and
names that stay as they are, is `2026.12.7`. That of 0.14.0, with the loanwords of
the table of stems, is `2026.12.8`, and that of 0.15.0, with the names of places
and people, the misspelt loanwords and the double `ц`, is `2026.12.9`. That of
0.16.0, with the abbreviations of Uzbek and 14 more stems, is `2026.12.10`, and that
of 0.17.0, with the roots of scientific terms, is `2026.12.11`; that of 0.17.1, with the
names of cells and the loanwords with `s` for `z`, is `2026.12.12`, and that of 0.18.0,
with the terms in `-oz` and `-oza` written with `s`, the codes with `SH` or `CH` that stay
and the unit `°F`, is `2026.12.13`. A release
that changes none of their output keeps the value, as 0.7.0 does, and 0.11.0, whose
`skip_english` is off by default, and 0.13.0; so does one that changes only what
`Protect(terms=...)` keeps, as 0.5.1 does, or only the order of `sort_key`,
as 0.6.0 does, or only the key of `normalize`, as 0.10.0 does. The table is
part of the rules: a new table is a new value. Store it next to converted
text to know which rules produced it.

## Golden vectors

`golden/` holds the library's output, sealed:

- `inputs.json` — the inputs: every letter of the three alphabets, the context
  rules, every apostrophe form, mixed content, ecosystem traps. Append-only: an
  `id` never changes and is never reused.
- `tag-inputs.json` — language tags: every accepted form and the ways a tag
  can be wrong. Append-only, like `inputs.json`.
- `golden-<version>.json` — for that release: the output of each public text
  function on every input (`convert` for all nine source and target pairs),
  of `script_for_tag` and `tag_for_script` on every tag, and, from 0.3.0,
  `RULES_VERSION`; from 0.8.0 also `convert` with `fold=True`,
  `russian_spans`, and `convert_detailed` in short (the result of each
  record, and the confidence and reasons of those with a reason); from
  0.9.0 also `convert` with `dates=False`; from 0.12.0 also `convert_name`
  to each of the three orthographies; from 0.13.0 also `hyphenate`; from 0.18.0 also
  `mend`.
- `SHA256SUMS` — the hashes of those files.

Check them with:

```bash
cd golden
shasum -a 256 -c SHA256SUMS    # or: sha256sum -c SHA256SUMS
```

The files are the shared reference for code that switches to this library and
for the ports to other languages (JavaScript, PHP): a port is correct when it
reproduces `golden-<version>.json` byte for byte. `python tools/golden.py
--check` regenerates the file from the source and compares;
`python tools/golden.py --diff OLD NEW` lists every output that changed between
two releases.

`cldr/` holds the data for a Unicode CLDR proposal for the 2026 orthography:
transform rules, collation tailorings and exemplar characters, with tests
checked against ICU and against these golden vectors. See
[cldr/README.md](cldr/README.md).

## Release files

A GitHub release has, besides the wheel and the sdist:

- `inputs.json` and `golden-<version>.json`, the golden vectors of the
  release, and `SHA256SUMS`, the hashes of the golden files;
- from 0.15.0, `akademtranslit-<version>.tgz`, the JavaScript port (`js/` without
  its tests);
- from 0.3.1, `SHA256SUMS-dist`, the hashes of the packages: the wheel, the sdist
  and the `.tgz`.

To check them, in the folder with the downloaded files:

```bash
shasum -a 256 -c SHA256SUMS-dist
shasum -a 256 -c --ignore-missing SHA256SUMS
```

`SHA256SUMS` lists every golden file in the repository, and a release has only
two of them, so `--ignore-missing` skips the others.

From 0.3.1 the wheel is built with `SOURCE_DATE_EPOCH` set to the time of the
tagged commit. To build it again, in a clone of the repository:

```bash
git checkout v0.3.1
SOURCE_DATE_EPOCH=$(git log -1 --format=%ct v0.3.1) uv build --wheel
```

Then compare the SHA-256 of the wheel in `dist/` with `SHA256SUMS-dist`.

## Versioning

[Semantic versioning](https://semver.org). The output of `normalize()` never
changes in a patch release (0.y.Z): search indexes are built on it. Every
change to any output is listed in [CHANGELOG.md](CHANGELOG.md) with its golden
diff. The commands, options, exit codes and output formats of the command
line fall under semantic versioning too, and every change to them is listed
in the changelog.

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[test]"
.venv/bin/python -m pytest
```

Or with [uv](https://docs.astral.sh/uv/): `uv run --with pytest -- python -m
pytest`.

The suite covers the alphabet letter by letter in both directions, the context
rules, the round-trip tiers above, casing (including ALL-CAPS, where `ШОШИМОВА`
must give `ŞOŞIMOVA` and not `Şoşimova`, and `OʻZBEKISTON` must give
`ЎЗБЕКИСТОН`; and case per letter unit, where `MChJ` must give `MÇJ`), the
cross-script normalization contract, sorting, and the golden vectors. The
examples in this README and in the docstrings run as tests.
`tests/test_regressions.py` and the `tests/test_changes_*.py` of each release
pin every behaviour change since 0.1.0 (see [CHANGELOG.md](CHANGELOG.md));
the other files of `tests/` are each about one part of the library, and
[docs/architecture.md](docs/architecture.md) says which.

How the package is put together: [docs/architecture.md](docs/architecture.md).

## Security

See [SECURITY.md](SECURITY.md). The library does not use the network and
stores nothing; see [PRIVACY.md](PRIVACY.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). This project follows a
[code of conduct](CODE_OF_CONDUCT.md).

## License

MIT — see [LICENSE](LICENSE).

The files in `cldr/transforms/`, `cldr/collation/` and `cldr/reference/` are
Unicode CLDR data or derived from it, under the Unicode License v3 (see
[cldr/LICENSE](cldr/LICENSE)). They are not part of the Python package.

## Who

AkademTranslit is owned and maintained by AKADEMTECH MChJ, a limited
liability company registered in Uzbekistan
([akademtech.org](https://akademtech.org)). Contact: contact@akademtech.org.

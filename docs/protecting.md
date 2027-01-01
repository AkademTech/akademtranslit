# What is not converted: URLs, code, names, abbreviations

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

- [What is protected](#what-is-protected)
- [A suffix after a token or a term](#a-suffix-after-a-token-or-a-term)
- [Words with letters Uzbek does not have](#words-with-letters-uzbek-does-not-have)
- [Technical abbreviations and names](#technical-abbreviations-and-names)
- [Codes](#codes)
- [Units of measurement](#units-of-measurement)
- [Abbreviations of Uzbek](#abbreviations-of-uzbek)
- [See and choose what is protected](#see-and-choose-what-is-protected)
- [Known limitations](#known-limitations)

## What is protected

| Kind | What is protected | Example |
| --- | --- | --- |
| `url` | `http://`, `https://`, `ftp://` or `www.` up to the next space; a bare domain only with `.uz .com .org .net .ru .info .edu .gov .io .int` | `https://gazeta.uz/oz/`, `kun.uz`, `who.int` |
| `email` | `local@domain.tld`, with `mailto:` if it is there | `info@shahar.uz` |
| `doi` | `10.`, 4–9 digits, `/` and the rest up to a space, with `doi:` if it is there | `doi:10.1234/chashma.2026.01` |
| `markup` | tags, comments and entities; the text between tags is converted | `<b>`, `<a href="…">`, `&nbsp;` |
| `placeholder` | ICU MessageFormat arguments (in `plural` and `select`, only the messages are converted), printf directives, `{{ … }}` | `{name}`, `{n, number}`, `%s`, `%(soni)d` |
| `path` | `/`, `./`, `../`, `~/`, `C:\` or (0.12.0) `\\server\` up to the next space; a file name with a known extension | `/home/user/shahar.txt`, `\\SERVER\Papka\fayl`, `hisobot.docx` |
| `term` | a string you name, exactly, as a whole word or before an Uzbek suffix (with `case_insensitive=True` also in any other case, but then as a whole word only); not after a letter and `ʻ` or `ʼ` | `Protect(terms=("AslMatn",))` |
| `token` | an ASCII word with both a letter and a digit, or with a lowercase letter before a capital, and no `oʻ` or `gʻ`; not a number with a suffix, not an Uzbek abbreviation, not a unit of measurement (`kVt`); an Uzbek suffix after a digit, two capitals or a name of a list is not part of it | `SpO2`, `B12`, `pH`, `iPhone`, `McDonald`, `ChatGPT` |

Trailing punctuation is not part of a URL, DOI or path (`https://shahar.uz.`
ends before the dot), except a `)` that closes a `(` inside it. `kirill/lotin`
is not a path, `a < b` is not a tag, and a `{` without its `}` is an ordinary
character. The module `akademtranslit.protect` gives the exact rules.

Three kinds of word look like tokens and are converted instead: an Uzbek
abbreviation with `Sh` or `Ch` (`MChJ`, `AQSh`: `Sh` and `Ch` after a capital
count as one capital); a number with a suffix or a unit, digits followed by
lowercase letters only (`10ta`, `2026yil`, `100mg`); and an Uzbek abbreviation
of a capital, one to four lowercase letters and two or more capitals
(`ToshDU`, `SamDU`, `ToshPTI`), also with a suffix (`ToshDUga`, `SamDUda`), since
0.19.0 with any number of lowercase letters before `DU` (`TermizDU`), or
one of the list [below](#abbreviations-of-uzbek) with a small letter in it (`QYoSV`, `SNiP`; 0.16.0).
`ChatGPT`, `PhD` and `AkademID` do not have that shape and stay tokens:

```python
>>> to_cyrillic("10ta kitob, ToshDU va MChJ, ChatGPT")
'10та китоб, ТошДУ ва МЧЖ, ChatGPT'

```

## A suffix after a token or a term

Since 0.5.0. In medical and technical text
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
`eLearn` + `ing` and `eKunda` + `lik`. Only the names that the library knows,
such as `WiFi` (0.12.0) and `iPhone` (0.19.0), take a suffix; see
[Technical abbreviations and names](#technical-abbreviations-and-names):

```python
>>> to_cyrillic("eLearning, eKundalik, mmHgga, WiFida, iPhoneni, YouTubeda, PhDga")
'eLearning, eKundalik, mmHgga, WiFiда, iPhoneни, YouTubeда, PhDга'
>>> to_cyrillic("WiFi, HbA1c, SpO2'da")
"WiFi, HbA1c, SpO2'da"

```

A suffix after an apostrophe (`SpO2'da`) is not one, except after a name of the
list of 0.19.0 (`iPhone'da`). A term takes a suffix
whatever it ends in (one letter, `i`, only after a digit or a capital that
does not follow a lowercase letter), and the term with its suffix comes
before a token that is the whole word. So naming a token as a term is how
to have its suffix converted, and a word that is not a token takes a
suffix only through a term:

```python
>>> to_cyrillic("NIHSSga")
'НИҲССга'
>>> to_cyrillic("NIHSSga, mmHgga, AkademTechda, AslMatnning",
...             protect=Protect(terms=("NIHSS", "mmHg", "AkademTech", "AslMatn")))
'NIHSSга, mmHgга, AkademTechда, AslMatnнинг'

```

## Words with letters Uzbek does not have

Since 0.5.0. Neither Latin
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
'Facebookda, Microsoft, WHOнинг, COVID-19га, web-сайт, Чилонзор'
>>> to_cyrillic("Nókis, qońır, Straße va Nókis-shahar")
'Nókis, qońır, Straße ва Nókis-шаҳар'
>>> to_latin("Chicago va show")
'Chicago va show'

```

Two capitals or more with such a letter are an abbreviation, and the suffix in
lowercase after them is converted (0.19.0; they stayed whole, `CRMga`). Letters that
are no suffix of the library keep the word whole, and a mark between the two is
dropped in Cyrillic:

```python
>>> to_cyrillic("CRMga, CVni, CVsiz, CEOʼning, WHOda, CRM-tizim; CVss, CRMs")
'CRMга, CVни, CVсиз, CEOнинг, WHOда, CRM-тизим; CVss, CRMs'

```

The suffix of any other such word is converted only with a term: `to_cyrillic("Facebookda",
protect=Protect(terms=("Facebook",)))` is `'Facebookда'`. `validate` is
unchanged: it still suggests `Çicago` for `Chicago` in 2026 text.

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

## Technical abbreviations and names

Since 0.12.0. The names of file formats,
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
too is not in it (`SMS SIM ATM POS ISO VIP IT PR TV PIN`), nor are
Uzbek ones; keep another with `Protect(terms=...)`. In a heading in capitals
`ROM` is the abbreviation, not *rom*, while `ROMLAR` is the Uzbek word. Lowercase
letters after an abbreviation that are no suffix keep the word as it is: `HTTPd`
(0.19.0; it was `HTTPд`).

`ID IP QR HR AI EU USA GPT SEO LED` stay as well (`KEPT_ABBREVIATIONS`), and so do
`email`, `e-mail`, `online` and `offline` (`KEPT_WORDS`), with a capital and in capitals
too (0.19.0; until then they came out as `ИД`, `ҚР`, `СЕО` and `эмаил`). The suffix is
converted, and so is the word after a hyphen. `onlayn` and `oflayn` are Uzbek words:

```python
>>> to_cyrillic("IDsi, QR-kodni, SEOga, emailga, E-mail manzili, ID KARTA OLISH")
'IDси, QR-кодни, SEOга, emailга, E-mail манзили, ID КАРТА ОЛИШ'
>>> to_cyrillic("online dars, offlineda, onlayn dars, oflayn")
'online дарс, offlineда, онлайн дарс, офлайн'
>>> to_cyrillic("QRIM, AIDA, IPLAR, SEOUL, AI-95 benzini")
'ҚРИМ, АИДА, ИПЛАР, СЕОУЛ, АИ-95 бензини'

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

Thirteen names stay as well, in exactly this spelling or, since 0.19.0, all in
capitals (`GOOGLE`, `WI-FI`), and a suffix after one is converted: `Wi-Fi WiFi
Bluetooth Google Gmail Yahoo Skype Zoom GitHub LinkedIn Apple Adobe Bing`
(`TECHNICAL_NAMES`). The rules give no word for them (`Гоогле`). `Telegram` and
`Instagram`, which Cyrillic writes in its own letters, are not in the list:

```python
>>> to_cyrillic("Google, Googleda, Wi-Fida, GitHubning, Telegram, google")
'Google, Googleда, Wi-Fiда, GitHubнинг, Телеграм, гоогле'
>>> to_cyrillic("GOOGLE VA WI-FIDA")
'GOOGLE ВА WI-FIДА'

```

And since 0.19.0 a suffix is converted after the names of one more list,
`MIXED_CASE_NAMES`: `iPhone iPad iOS MacBook YouTube WhatsApp TikTok LinkedIn ChatGPT
GitHub PayPal PowerPoint JavaScript TypeScript WordPress OpenAI DeepSeek PhD Windows`.
They always stayed in Latin (but `OpenAI`, which came out as `ОпенАИ`), and so did the
suffix after most of them. They are read in this spelling only; `iphone` and `Youtube`
are converted by their letters, as before. The mark between the name and the suffix is
dropped in Cyrillic:

```python
>>> to_cyrillic("iPhoneni, YouTubedagi, WhatsAppga, Windowsda, PhDsi, iPhoneʼga")
'iPhoneни, YouTubeдаги, WhatsAppга, Windowsда, PhDси, iPhoneга'
>>> segments("iPhoneni")
[('iPhone', 'token'), ('ni', None)]

```

A word such as `PDFга`, with one of these or a Roman numeral (`IIIда`) and a
Cyrillic suffix, is in two alphabets on purpose. `validate` and
`migration_report` check the suffix only, so what the library writes passes its
own check, and `fold=True` replaces no letter of the two unless one of them has
letters of both alphabets itself. `script_spans` still calls the word `mixed`.

## Codes

Since 0.18.0. A code of three parts or more, joined by hyphens, stays in both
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

## Units of measurement

Since 0.19.0. These units are written by a table
(`UNITS`), in both directions, with a suffix too: `Hz kHz MHz GHz`, `Vt kVt MVt GVt`,
`kV kVA MVA kVAr`, `Om kOm MOm`, `Pa kPa MPa GPa`, `dB dBA`, `kJ` and `kN`. `Hz` is `Гц`;
most of the others used to stay in Latin (`kVt`), as the names of products do:

```python
>>> to_cyrillic("50 Hz, 5 kVt, 10 kVt·soat, 200 g/kVt·soat, 2,5 mlrd kVt, 50Hzda")
'50 Гц, 5 кВт, 10 кВт·соат, 200 г/кВт·соат, 2,5 млрд кВт, 50Гцда'
>>> to_latin("50 Гц, 2,4 ГГц, 101 кПа, 60 км/соат")
'50 Hz, 2,4 GHz, 101 kPa, 60 km/soat'

```

They need no number, so the heading of a table is converted too. Only `Hz`, `Vt`, `Om` and
`Pa` (`UNITS_BESIDE_A_NUMBER`), whose letters may be something else, are units in two
places alone: after a number, or by themselves after a comma or a bracket. The
number is right before the unit, or a space, a word such as `ming` or `mlrd`, or another
unit and `/` or `·` are between them:

```python
>>> to_cyrillic("Quvvati, kVt; Bosim (MPa); kVt-soat narxi; Chastotasi, Hz")
'Қуввати, кВт; Босим (МПа); кВт-соат нархи; Частотаси, Гц'
>>> to_latin("Частотаси (МГц)", variant="latin_1995"), to_cyrillic("Hz va kHz")
('Chastotasi (MHz)', 'Ҳз ва кГц')

```

Other units are written by their letters, `kg`, `Gkal`, `V`, or
stay (`5 mA`, `5 kB`): the table has those that lex.uz writes in Cyrillic.

## Abbreviations of Uzbek

Since 0.16.0. The letters of an abbreviation are the first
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
[evaluation/abbreviations-2026-12/](../evaluation/abbreviations-2026-12/README.md).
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

## See and choose what is protected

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
letter unit (`McDonald`, where 0.2.0 gave `Mcdonald`; see Case under
[Guarantees](limits.md#guarantees-and-their-limits)):

```python
>>> to_cyrillic("https://shahar.uz", protect=False)
'ҳттпс://шаҳар.уз'

```

With `source="auto"`, only the text outside the protected spans decides the
orthography, so a `ş` inside a URL does not make the text 2026. `normalize` and
`sort_key` do not use protection: a search key and a sort order treat the whole
text alike.

## Known limitations

Whether a word is a token is decided by its shape, not
by a dictionary, so `ToshKent`, `AndijonDTU` and the suffix of `mmHgga` are not
converted. These, and those of codes, abbreviations and units, are in the list of
[known limitations](limits.md#known-limitations).

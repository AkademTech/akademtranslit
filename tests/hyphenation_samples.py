"""Words and texts for ``syllables`` and ``hyphenate`` (0.13.0), read by
``tests/test_hyphenation.py`` and by ``js/tools/make-fixtures.py``. Not a test
file itself. The words are common ones and the texts are invented.
"""

from __future__ import annotations

#: Words with ``|`` between their syllables.
SYLLABLES = """
ki|tob mak|tab o|na o|i|la so|at ma|sa|la oʻ|qi mu|al|lim ta|la|ba|lar
Oʻz|be|kis|ton Tosh|kent sha|har qo|shiq tash|qi ich|ki togʻ|da chi|roy|li
sanʼ|at maʼ|no masʼ|ul taʼ|lim aʼ|lo Isʼ|hoq moʻ|ji|za jurʼ|at
yan|var dar|yo tay|yor sa|yo|hat qu|yosh koʻ|cha
MAK|TAB Ki|TOB o'|qi san’|at
mak|tab|lar ki|tob|lar ki|tob|la|ri|miz|dan ta|lab|lar ja|vob|lar hi|sob|lash hi|sob|lar
sa|bab|li o|dob|li ra|qib|lar gu|ruh|lar doʻst|lar kasb|lar gap|lar ot|lar mat|bu|ot|lar pul|lar
so|vuq|roq kat|roq yap|roq sing|lim oʻgʻ|lim iq|lim koʻp|lab dast|lab|ki ayb|la|nuv|chi mam|la|kat
a|dib|lar gʻo|lib|lar shi|fo|baxsh te|atr|lar metr|lar dars|lik qirq|lik doʻst|lik keng|li|gi
ish|la|moq ish|lay|di ish|la|gan saq|la|nish|dan as|li|da tub|lar sikl|lar
""".split()

SYLLABLES_2026 = """
şa|har baş|qa iş|çi|miz iç|ki ö|qi toğ|da kö|ça qo|şiq öz|be|kis|ton Şa|har
iş|la|nuv|çi|lar döst|lik boğ|liq boş|lan|ğiç ağ|dar|ma tup|roq|şu|nos
""".split()

SYLLABLES_CYRILLIC = """
мак|таб ки|тоб о|и|ла ша|ҳар ў|қи Ўз|бе|кис|тон тоғ|да
маъ|но санъ|ат масъ|ул таъ|лим Ис|ҳоқ мўъ|жи|за
дар|ё қу|ёш са|ё|ҳат дун|ё а|ён о|ят ма|я|жон
объ|ект субъ|ект по|езд буль|он ме|даль|он лек|ци|я кон|церт
ки|тоб|лар дўст|лик со|вуқ|роқ иш|ла|ёт|ган иш|ла|яп|ти боғ|лиқ синг|лим рубль|лар
""".split()

#: Words with no answer: what may be parted in two ways, one vowel, and what
#: is not one word of one of the three orthographies. In the second line l
#: and r begin no suffix (0.15.0).
NO_ANSWER = """
taklif diagramma ikra davlat singil dengiz menga ilmdan ingliz elektron
respublika problema biblioteka tablitsa kilogramm reklama deklaratsiya obligatsiya sikli ansambli tesla
non bir gʻisht maʼn oʻt pst
таклиф сингил реклама цикли милиция цирк апрель
Facebook Washington щётка рыба kitob2 ota-ona a_b mаktab
""".split() + ["", " ", "ikki soʻz", "kitob.", "ki\u00adtob", "\U0001d44eka"]

#: Texts with the marks of ``hyphenate(text, "|")``.
HYPHENATED = [
    # No letter is left alone, and only certain places are marked.
    "ona aka oi|la mu|do|faa sa|o|dat oʻqi oʻqi|di aʼlo",
    "Ki|tob taklif|da davlat|ni di|agram|ma",
    # A suffix that begins with l or r opens a syllable (0.15.0).
    "adib|lar dars|lik|da yap|roq|lar doʻst|lik sing|lim ish|lay|di|gan bosh|lan|gʻich|lar, tez|roq",
    "ки|тоб|ла|ри|миз дўст|лар|га иш|лаб döst|lar iş|la|gan",
    # Here they are a part of a loanword.
    "res|publi|ka proble|ma bibli|o|te|ka tablit|sa ki|logramm rekla|ma dekla|rat|si|ya an|sambli|ni",
    # Three consonants: here the last two begin no syllable.
    "ilm|dan ilm|li qirq|ta doʻst|ga|cha tort|moq|da sheʼr|lar",
    # Here they may begin one, so there is no mark.
    "elektron ingliz kongress",
    # Cyrillic, and the alphabet of 2026, where s and h are two letters.
    "Мак|та|би|миз|да маъ|но|ли дар|ё|дан объ|ект|га",
    "Mak|ta|bi|miz|da şa|har|lar bor, öqi|ti|liş mushaf",
    # Protected spans, abbreviations, digits, names and tags.
    "https://misol.uz/maktab va ustoz@misol.uz, maktab.docx",
    "AQSH ToshDU BMTga MAKTAB maktab2 2maktab maktab_uchun @maktab #maktab",
    # Letters that Uzbek does not have.
    "Facebook Washington щётка",
    # The hyphen of the text stays, and its parts are words.
    "ota-ona mak|tab-in|ter|nat 15-av|gust",
    # The tutuq belgisi, other marks for it, and quotes.
    "sanʼ|at|kor maʼ|no|si san'|at|kor \u201cki|tob\u201d 'ki|tob' (ki|tob)",
    # Soft hyphens that are there: the word stays as it is.
    "ki\u00adtobimiz ki|to|bi|miz",
]

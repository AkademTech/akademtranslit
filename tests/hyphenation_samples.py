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
""".split()

SYLLABLES_2026 = "şa|har baş|qa iş|çi|miz iç|ki ö|qi toğ|da kö|ça qo|şiq öz|be|kis|ton Şa|har".split()

SYLLABLES_CYRILLIC = """
мак|таб ки|тоб о|и|ла ша|ҳар ў|қи Ўз|бе|кис|тон тоғ|да
маъ|но санъ|ат масъ|ул таъ|лим Ис|ҳоқ мўъ|жи|за
дар|ё қу|ёш са|ё|ҳат дун|ё а|ён о|ят ма|я|жон
объ|ект субъ|ект по|езд буль|он ме|даль|он лек|ци|я кон|церт
""".split()

#: Words with no answer: what may be parted in two ways, one vowel, and what
#: is not one word of one of the three orthographies.
NO_ANSWER = """
yaproq diagramma ikra kitoblar singil dengiz menga darslik ilmdan qirqlik doʻstlik
non bir gʻisht maʼn oʻt pst
япроқ сингил дарслик милиция цирк апрель
Facebook Washington щётка рыба kitob2 ota-ona a_b mаktab
""".split() + ["", " ", "ikki soʻz", "kitob.", "ki\u00adtob", "\U0001d44eka"]

#: Texts with the marks of ``hyphenate(text, "|")``.
HYPHENATED = [
    # No letter is left alone, and only certain places are marked.
    "ona aka oi|la mu|do|faa sa|o|dat oʻqi oʻqi|di aʼlo",
    "Ki|tob darslik|da yaproqlar di|agram|ma",
    # Three consonants: here the last two begin no syllable.
    "ilm|dan ilm|li qirq|ta doʻst|ga|cha tort|moq|da sheʼr|lar",
    # Here they may begin one, so there is no mark.
    "darslik doʻstlik singlim elektron",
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

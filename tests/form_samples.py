"""Pairs of words for the tests of ``akademtranslit.forms``: tests/test_forms.py
and, through js/tools/make-fixtures.py, js/test/forms.test.js. Not a test file
itself."""

# (form, stem), read with the suffixes that change a word only.
FORMS = [
    # the plural and the possessives
    ("kitoblar", "kitob"), ("kitobim", "kitob"), ("bobom", "bobo"), ("kitobing", "kitob"), ("bobong", "bobo"),
    ("kitobi", "kitob"), ("bobosi", "bobo"), ("kitobimiz", "kitob"), ("bobomiz", "bobo"), ("kitobingiz", "kitob"),
    ("bobongiz", "bobo"), ("daraxtlarimizdan", "daraxt"), ("universitetlari", "universitet"),
    # k and q
    ("yuragim", "yurak"), ("vazirligining", "vazirlik"), ("qishlogʻidan", "qishloq"), ("yoʻgʻida", "yoʻq"),
    ("huquqi", "huquq"), ("haqi", "haq"), ("banki", "bank"), ("ocherki", "ocherk"), ("texnoparki", "texnopark"),
    ("mol-mulki", "mol-mulk"), ("tokka", "tok"), ("qishloqqa", "qishloq"), ("bargga", "barg"), ("bogʻga", "bogʻ"),
    ("qishloqqacha", "qishloq"), ("kichikkina", "kichik"),
    # a vowel goes
    ("shahri", "shahar"), ("shahrimizdagi", "shahar"), ("oʻrni", "oʻrin"), ("singlisi", "singlisi"),
    ("singlim", "singil"), ("yarmi", "yarim"), ("ogʻzi", "ogʻiz"),
    # ll + lar, iy + si, y before a possessive, -i after a vowel
    ("metallar", "metall"), ("metallarning", "metall"), ("dohiysi", "dohiy"), ("obroʻyi", "obroʻ"),
    ("obroʻyim", "obroʻ"), ("mavqeyidan", "mavqe"), ("mavzusi", "mavzu"), ("mavzuyim", "mavzu"), ("manbai", "manba"),
    # the cases and what follows them
    ("kitobning", "kitob"), ("ishda", "ish"), ("uygacha", "uy"), ("akamniki", "aka"), ("shahardagi", "shahar"),
    ("larzadagilarning", "larza"), ("haqidagi", "haqida"), ("ishdaligi", "ish"),
    # words of time and place
    ("kuzgi", "kuz"), ("oxirgi", "oxir"), ("soʻnggi", "soʻng"), ("ichki", "ich"), ("qishki", "qish"),
    ("keyingilarga", "keyin"),
    # likeness, degree, particles, the predicate
    ("guldek", "gul"), ("oyday", "oy"), ("togʻchalik", "togʻ"), ("bolalarcha", "bola"), ("kattaroq", "katta"),
    ("yaxshirogʻi", "yaxshi"), ("bolagina", "bola"), ("talabaman", "talaba"), ("tayyormiz", "tayyor"),
    ("bilanoq", "bilan"), ("oʻzidayoq", "oʻz"), ("maʼlumki", "maʼlum"),
    # pronouns
    ("unga", "u"), ("bunda", "bu"), ("shuncha", "shu"), ("oʻshandan", "oʻsha"), ("mening", "men"), ("seni", "sen"),
    # numerals
    ("oʻnta", "oʻn"), ("bittasi", "bir"), ("beshinchi", "besh"), ("ikkinchisi", "ikki"), ("yuztacha", "yuz"),
    ("minglab", "ming"), ("yuzlarcha", "yuz"), ("uchtadan", "uch"), ("beshov", "besh"), ("ikkov", "ikki"),
    ("uchalasi", "uch"), ("ikkalasini", "ikki"), ("yettov", "yetti"),
    # the forms of a verb
    ("yozdim", "yozmoq"), ("oʻqidik", "oʻqimoq"), ("yozganman", "yozmoq"), ("ekkan", "ekmoq"), ("chiqqan", "chiqmoq"),
    ("yozibman", "yozmoq"), ("oʻqibdi", "oʻqimoq"), ("yozadi", "yozmoq"), ("oʻqiydilar", "oʻqimoq"),
    ("oʻqiyman", "oʻqimoq"), ("yozyapman", "yozmoq"), ("oʻqiyapti", "oʻqimoq"), ("berilmayapti", "bermoq"),
    ("yozmoqdaman", "yozmoq"), ("kelayotibman", "kelmoq"), ("kelayotir", "kelmoq"), ("yozarman", "yozmoq"),
    ("oʻqirsan", "oʻqimoq"), ("yozmoqchiman", "yozmoq"), ("yozajak", "yozmoq"), ("borgay", "bormoq"),
    ("borgusi", "bormoq"), ("yozgin", "yozmoq"), ("oʻqing", "oʻqimoq"), ("oʻqisinlar", "oʻqimoq"), ("yozay", "yozmoq"),
    ("oʻqiyin", "oʻqimoq"), ("yozaylik", "yozmoq"), ("yozsam", "yozmoq"), ("yozayotgan", "yozmoq"),
    ("oʻqiydigan", "oʻqimoq"), ("yozmay", "yozmoq"), ("oʻqimayin", "oʻqimoq"), ("chiqquncha", "chiqmoq"),
    ("yozgach", "yozmoq"), ("koʻrgani", "koʻrmoq"), ("yozgali", "yozmoq"), ("yetgudek", "yetmoq"),
    ("belgilansinki", "belgilamoq"), ("bordimi", "bormoq"), ("qilganligi", "qilmoq"), ("boʻlmasligi", "boʻlmoq"),
    ("yozmasdan", "yozmoq"), ("kelmasidan", "kelmoq"), ("kelmasimizdan", "kelmoq"), ("deyilgan", "demoq"), ("yeyishdan", "yemoq"),
    # its voices
    ("yozilmagan", "yozmoq"), ("yozishdi", "yozmoq"), ("keltirildi", "kelmoq"), ("oʻqitish", "oʻqimoq"),
    ("koʻrsatilgan", "koʻrmoq"), ("oʻtkazish", "oʻtmoq"), ("qaytarildi", "qaytmoq"), ("tushirdi", "tushmoq"),
    ("yurgizdi", "yurmoq"), ("yutqazdi", "yutmoq"), ("joylashtirilgan", "joylashmoq"),
    # its nouns
    ("yozishni", "yozmoq"), ("saylovlar", "saylamoq"), ("oʻquv", "oʻqimoq"), ("yozuvchi", "yozmoq"),
    ("saylovchi", "saylamoq"), ("oʻquvchilarning", "oʻqimoq"), ("yozmoqni", "yozmoq"),
    ("qatnashmovchi", "qatnashmoq"),
]

# With derived=True only.
DERIVED_FORMS = [
    ("yoshlik", "yosh"), ("doʻstligi", "doʻst"), ("ishchi", "ish"), ("ishchilari", "ish"), ("aqlli", "aql"),
    ("tuzsiz", "tuz"), ("ishchan", "ish"), ("dardchil", "dard"), ("davlatmand", "davlat"), ("sharsimon", "shar"),
    ("tasnifiy", "tasnif"), ("malakaviy", "malaka"), ("yoʻldosh", "yoʻl"), ("sanʼatkor", "sanʼat"),
    ("bogʻdor", "bogʻ"), ("bogʻzor", "bogʻ"), ("oshxonasi", "osh"), ("bogʻbon", "bogʻ"), ("asosnoma", "asos"),
    ("tilshunoslik", "til"), ("kitobcha", "kitob"), ("gullagan", "gul"), ("tezlashtirish", "tez"),
    ("otlangan", "ot"), ("yozgich", "yozmoq"), ("oʻzgaruvchan", "oʻzgarmoq"), ("saylovchilik", "saylamoq"),
    ("tozalovchi", "toza"),
]

# Not forms, with derived=True either: another word that begins the same, or
# a misspelling.
OTHERS = [
    ("gulxan", "gul"), ("otash", "ot"), ("boshqa", "bosh"), ("kulcha", "kul"), ("qayilish", "qayiq"),
    ("barcha", "bar"), ("materialov", "material"), ("domov", "dom"), ("komitetu", "komitet"), ("kursu", "kurs"),
    ("oldiyu", "olmoq"), ("yaxshiyu", "yaxshi"), ("bola", "bol"), ("quloq", "qul"), ("tayoq", "ta"), ("kulki", "kul"),
    ("tuzilmasi", "tuzmoq"), ("hamda", "ha"), ("ham", "ha"), ("yozma", "yozmoq"), ("vazirliki", "vazirlik"), ("qishloqi", "qishloq"),
    ("huqugʻi", "huquq"), ("bogʻi", "boq"), ("shahari", "shahar"), ("dohiyi", "dohiy"), ("obroʻsi", "obroʻ"),
    ("bargka", "barg"), ("qishloqga", "qishloq"), ("ishta", "ish"), ("kitobgi", "kitob"), ("kitobki", "kitob"),
    ("birov", "bir"), ("tosh", "tomoq"), ("bardi", "barmoq"), ("kitobning", "kitobni"), ("koʻrkaz", "koʻrmoq"), ("uga", "u"), ("yozmoq", "yoz"),
]

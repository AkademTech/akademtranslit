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
    # 0.13.0: -ol-, what one can do
    ("topolmadim", "topmoq"), ("topolmayman", "topmoq"), ("topolmaydi", "topmoq"), ("topolmagan", "topmoq"),
    ("topolmay", "topmoq"), ("topolsa", "topmoq"), ("topolardi", "topmoq"), ("yozolmadi", "yozmoq"),
    ("borolmaysiz", "bormoq"), ("oʻqiyolmadi", "oʻqimoq"), ("ishlayolmadim", "ishlamoq"), ("kelolmayapti", "kelmoq"),
    ("boʻlolmaydi", "boʻlmoq"), ("topoladi", "topmoq"), ("topolaman", "topmoq"), ("borolmasligi", "bormoq"),
    ("yozolmayin", "yozmoq"), ("borolishmadi", "bormoq"), ("koʻrsatolmadi", "koʻrmoq"), ("deyolmaydi", "demoq"),
    # -aver-, -yver-, what goes on
    ("oʻqiyverdi", "oʻqimoq"), ("oʻqiyveradi", "oʻqimoq"), ("ketaveradi", "ketmoq"), ("kelaveradi", "kelmoq"),
    ("kelavermaydi", "kelmoq"), ("boʻlavermaydi", "boʻlmoq"), ("qilavering", "qilmoq"), ("qilaver", "qilmoq"),
    ("yozaverish", "yozmoq"), ("yozaverishmadi", "yozmoq"), ("kelmayverdi", "kelmoq"), ("kelmayverishdi", "kelmoq"),
    # edi and ekan, joined
    ("topgandim", "topmoq"), ("topgandi", "topmoq"), ("oʻqigandi", "oʻqimoq"), ("topayotgandi", "topmoq"),
    ("topsaydi", "topmoq"), ("topsaydim", "topmoq"), ("topmasaydi", "topmoq"), ("borarmidi", "bormoq"),
    ("boʻlarmidi", "boʻlmoq"), ("borarkan", "bormoq"), ("borarmikan", "bormoq"), ("boʻlarkan", "boʻlmoq"),
    ("qilarkansiz", "qilmoq"), ("topganakan", "topmoq"), ("bormaskan", "bormoq"), ("keldimikan", "kelmoq"),
    ("keladimikan", "kelmoq"), ("kelyaptimikan", "kelmoq"),
    # -uvdi, -movdi, -ovdi
    ("topuvdi", "topmoq"), ("topuvdim", "topmoq"), ("topmovdi", "topmoq"), ("oʻquvdi", "oʻqimoq"),
    ("ishlovdi", "ishlamoq"),
    # other endings
    ("topdinglar", "topmoq"), ("topsanglar", "topmoq"), ("kelgusida", "kelmoq"), ("kelgusidagi", "kelmoq"),
    ("topgulik", "topmoq"), ("yegulik", "yemoq"),
    ("deyishadi", "demoq"), ("deyishdi", "demoq"), ("yeyishadi", "yemoq"), ("deya", "demoq"),
    ("meniki", "men"), ("seniki", "sen"), ("menikimi", "men"),
    # 0.14.0: many who are addressed, -sizlar and -ngizlar
    ("yozasizlar", "yozmoq"), ("oʻqiysizlar", "oʻqimoq"), ("yozmaysizlar", "yozmoq"), ("yozasizlarmi", "yozmoq"),
    ("yozdingizlar", "yozmoq"), ("yozmadingizlar", "yozmoq"), ("yozdingizlarmi", "yozmoq"), ("yozsangizlar", "yozmoq"),
    ("yozgansizlar", "yozmoq"), ("yozibsizlar", "yozmoq"), ("yozyapsizlar", "yozmoq"), ("yozmoqdasizlar", "yozmoq"),
    ("yozarsizlar", "yozmoq"), ("yozmoqchisizlar", "yozmoq"), ("yozolmaysizlar", "yozmoq"), ("ishlatilasizlar", "ishlatmoq"),
    ("yozarkansizlar", "yozmoq"), ("yozgandingizlar", "yozmoq"), ("yozganmisizlar", "yozmoq"),
    ("talabamisizlar", "talaba"),
    # 0.15.0: the defective verb
    ("edi", "emoq"), ("edim", "emoq"), ("eding", "emoq"), ("edik", "emoq"), ("edingiz", "emoq"), ("edilar", "emoq"),
    ("ekan", "emoq"), ("ekanman", "emoq"), ("ekansiz", "emoq"), ("emish", "emoq"), ("emas", "emoq"), ("emasman", "emoq"),
    ("esa", "emoq"),
    ("edinglar", "emoq"), ("edimi", "emoq"), ("ekansan", "emoq"), ("ekanlar", "emoq"), ("ekanmi", "emoq"),
    ("ekanligini", "emoq"), ("ekanliklari", "emoq"), ("ekani", "emoq"), ("ekanidan", "emoq"), ("emishlar", "emoq"),
    ("emassiz", "emoq"), ("emaslar", "emoq"), ("emasligi", "emoq"), ("emaslikning", "emoq"), ("emasdi", "emoq"),
    ("emasmidi", "emoq"), ("emaskan", "emoq"), ("emasdir", "emoq"), ("emasmi", "emoq"), ("esam", "emoq"), ("esangiz", "emoq"),
    ("emasmisan", "emoq"), ("emasmisiz", "emoq"), ("emasmiz", "emoq"),
    ("emas-ku", "emoq"), ("esa-da", "emoq"),
    # an abbreviation that ends in K or Q, by the names of its letters and by its end
    ("DNKga", "dnk"), ("DNKka", "dnk"), ("DNKgacha", "dnk"), ("DNKkacha", "dnk"), ("DNKning", "dnk"), ("DNKlarga", "dnk"),
    ("HHKga", "hhk"), ("HHKka", "hhk"), ("OAQga", "oaq"), ("OAQqa", "oaq"), ("DNK-RNKga", "dnk-rnk"), ("RNKga-chi", "rnk"),
    # with small letters in it, and with two characters for its first letters
    ("MJtKga", "mjtk"), ("MJtKka", "mjtk"), ("HEtKga", "hetk"), ("YuChQga", "yuchq"), ("ShNQga", "shnq"), ("OʻRQga", "oʻrq"),
    ("OʻRQqa", "oʻrq"), ("SOʻQga", "soʻq"),
    # 0.16.0: of two letters
    ("PQda", "pq"), ("PQga", "pq"), ("PQqa", "pq"), ("XKning", "xk"), ("JKda", "jk"), ("PQlarda", "pq"), ("PQda-chi", "pq"),
    # with the hyphen that the rules ask for
    ("boʻlsa-da", "boʻlmoq"),
    # 0.17.0: the wish, -gi with a possessive; -ki after k, -qi after q, -gi after g and gʻ too
    ("borgim", "bormoq"), ("borging", "bormoq"), ("borgisi", "bormoq"), ("borgimiz", "bormoq"), ("koʻrgingiz", "koʻrmoq"),
    ("borgilari", "bormoq"), ("uxlagisi", "uxlamoq"), ("yigʻlagim", "yigʻlamoq"), ("yegim", "yemoq"), ("ichgim", "ichmoq"),
    ("koʻrishgim", "koʻrmoq"), ("yozdirgisi", "yozmoq"), ("ekkim", "ekmoq"), ("bukkisi", "bukmoq"),
    ("chiqqim", "chiqmoq"), ("chiqqingiz", "chiqmoq"), ("yoqqisi", "yoqmoq"), ("teggim", "tegmoq"), ("teggisi", "tegmoq"),
    ("teggingiz", "tegmoq"), ("eggisi", "egmoq"), ("yigʻgim", "yigʻmoq"), ("yigʻgisi", "yigʻmoq"), ("sogʻgim", "sogʻmoq"),
    ("sogʻgimiz", "sogʻmoq"), ("ogʻgisi", "ogʻmoq"), ("teggan", "tegmoq"), ("yigʻgan", "yigʻmoq"), ("sogʻguncha", "sogʻmoq"),
    ("ogʻgach", "ogʻmoq"),
    # particles and markers that close a form
    ("borsamikan", "bormoq"), ("borsammikan", "bormoq"), ("borsangmikin", "bormoq"), ("borsinmikan", "bormoq"),
    ("borganmikin", "bormoq"), ("borganmikan", "bormoq"), ("borarmikin", "bormoq"), ("bordimikin", "bormoq"),
    ("boradimikin", "bormoq"), ("boribdimikan", "bormoq"), ("kitobmikan", "kitob"), ("yaxshimikin", "yaxshi"),
    ("borgandirsan", "bormoq"), ("borgandirmiz", "bormoq"), ("boradigandirsizlar", "bormoq"),
    ("yozganmishsan", "yozmoq"), ("borganmishlar", "bormoq"), ("borarmish", "bormoq"), ("bormasmish", "bormoq"),
    ("bormoqchimishman", "bormoq"), ("borgachgina", "bormoq"), ("chiqqachgina", "chiqmoq"), ("borgachoq", "bormoq"),
    ("ketsaydikan", "ketmoq"), ("ketsaydimikan", "ketmoq"), ("ketsaydinglar", "ketmoq"),
    # after a word of a closed list
    ("ertagayoq", "erta"), ("ertagayoq", "ertaga"), ("bugundanoq", "bugun"), ("kimdirga", "kim"), ("kimdirning", "kim"),
    ("nimadirni", "nima"), ("qaysidir", "qaysi"), ("kimdirlarga", "kim"), ("bizningcha", "biz"), ("sizningcha", "siz"),
    ("meningcha", "men"), ("uningcha", "u"), ("menikidan", "men"), ("senikilarga", "sen"),
    # 0.19.0: -ng and -ngiz after a word in -ni
    ("qoʻshning", "qoʻshni"), ("qoʻshningiz", "qoʻshni"), ("qoʻshningizga", "qoʻshni"), ("qoʻshningni", "qoʻshni"),
    ("qoʻshningning", "qoʻshni"), ("qoʻshnilaringiz", "qoʻshni"), ("qoʻshnining", "qoʻshni"), ("qoʻshningizdagi-chi", "qoʻshni"),
    ("bikiningdan", "bikini"), ("treningingiz", "trening"), ("treningning", "trening"),
    # 0.18.0: -ki after an imperative
    ("aytingki", "aytmoq"), ("bilingki", "bilmoq"), ("koʻringki", "koʻrmoq"), ("koʻriningki", "koʻrinmoq"), ("aytingizki", "aytmoq"),
    ("bilingizki", "bilmoq"), ("oʻylangki", "oʻylamoq"), ("oʻylangizki", "oʻylamoq"), ("eslangki", "eslamoq"), ("bilinglarki", "bilmoq"),
    ("aytmangki", "aytmoq"), ("tasavvur qilingki", "tasavvur qilmoq"), ("dengki", "demoq"), ("aytaveringki", "aytmoq"),
]

# With derived=True only.
DERIVED_FORMS = [
    ("yoshlik", "yosh"), ("doʻstligi", "doʻst"), ("ishchi", "ish"), ("ishchilari", "ish"), ("aqlli", "aql"),
    ("tuzsiz", "tuz"), ("ishchan", "ish"), ("dardchil", "dard"), ("davlatmand", "davlat"), ("sharsimon", "shar"),
    ("tasnifiy", "tasnif"), ("malakaviy", "malaka"), ("yoʻldosh", "yoʻl"), ("sanʼatkor", "sanʼat"),
    ("bogʻdor", "bogʻ"), ("bogʻzor", "bogʻ"), ("oshxonasi", "osh"), ("bogʻbon", "bogʻ"), ("asosnoma", "asos"),
    ("tilshunoslik", "til"), ("kitobcha", "kitob"), ("gullagan", "gul"), ("tezlashtirish", "tez"),
    ("otlangan", "ot"), ("yozgich", "yozmoq"), ("oʻzgaruvchan", "oʻzgarmoq"), ("saylovchilik", "saylamoq"),
    ("tozalovchi", "toza"), ("onajon", "ona"), ("akajonim", "aka"),
    # 0.16.0: beside three misspellings that are not read (OTHERS)
    ("hurmatli", "hurmat"), ("hurmatsizligi", "hurmat"), ("asabiylik", "asabiy"), ("boshlik", "bosh"), ("otalikni", "ota"),
    ("metallilar", "metall"), ("metallilik", "metall"), ("kristallsimon", "kristall"), ("istiqbollilarini", "istiqbol"),
    ("tarmoqli", "tarmoq"), ("tomoqlilar", "tomoq"), ("ilmoqli", "ilmoq"), ("muzqaymoqli", "muzqaymoq"),
    ("kaft-barmoqli", "kaft-barmoq"), ("yozmoqlik", "yozmoq"), ("yozishli", "yozmoq"),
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
    ("birov", "bir"), ("tosh", "tomoq"), ("bardi", "barmoq"), ("koʻrkaz", "koʻrmoq"), ("uga", "u"), ("yozmoq", "yoz"),
    # 0.13.0: contracted as they are said, and misspelt
    ("topvordi", "topmoq"), ("topivordi", "topmoq"), ("topvoldi", "topmoq"), ("ketvordi", "ketmoq"),
    ("boʻvotti", "boʻlmoq"), ("qivordi", "qilmoq"), ("topolimadi", "topmoq"), ("topuldi", "topmoq"),
    ("topalmadim", "topmoq"), ("oʻqiolmadi", "oʻqimoq"), ("kelverdi", "kelmoq"), ("oʻqiverdi", "oʻqimoq"),
    ("oʻqiyaverdi", "oʻqimoq"), ("topsadi", "topmoq"), ("topganikan", "topmoq"), ("borarikan", "bormoq"),
    ("borarekan", "bormoq"), ("topganedi", "topmoq"), ("deishdi", "demoq"), ("meninki", "men"),
    ("topola", "topmoq"), ("topmaolmadi", "topmoq"), ("topolmaolmadi", "topmoq"),
    ("kelavermayvermadi", "kelmoq"),
    # 0.14.0: the bare imperative is not read, nor -lar in a place of its own
    ("yoz", "yozmoq"), ("yozma", "yoz"), ("yozasizlarlar", "yozmoq"), ("yozdinglarngiz", "yozmoq"), ("yozasizingizlar", "yozmoq"),
    # 0.15.0: misspelt, for yozyapman and boʻlsa-da, which are read. After a
    # consonant the present tense is -yap-, with no a before it, and the
    # particle -da is written with a hyphen.
    ("yozayapman", "yozmoq"), ("yozayapti", "yozmoq"), ("kelayapsiz", "kelmoq"),
    ("boʻlsada", "boʻlmoq"), ("kelsada", "kelmoq"), ("esada", "emoq"),
    # other words that begin as the defective verb, and what it does not have
    ("edinitsa", "emoq"), ("ekin", "emoq"), ("eman", "emoq"), ("emadi", "emoq"), ("emgan", "emoq"), ("esadi", "emoq"), ("ekandi", "emoq"),
    # -ga after k and q is for an abbreviation, which its last letter shows
    ("mjtkga", "mjtk"), ("Bankga", "bank"), ("Qoʻshiqga", "qoʻshiq"),
    ("dnkga", "dnk"), ("DNKGA", "dnk"), ("Dnkga", "dnk"), ("Tokga", "tok"), ("bankga", "bank"), ("DNKgi", "dnk"), ("DNKgadan", "dnk"),
    # 0.16.0: a third l, and -li after the -moq of a verb
    ("metallli", "metall"), ("metalllilar", "metall"), ("metallliligi", "metall"), ("yozmoqli", "yozmoq"),
    ("koʻtarmoqlilar", "koʻtarmoq"), ("bermoqli", "bermoq"),
    # two letters, but not two capitals and a suffix in small letters
    ("pqda", "pq"), ("PQDA", "pq"), ("Pqda", "pq"), ("PQka", "pq"), ("Tayoq", "ta"),
    # 0.17.0: the wish of a noun, with another letter, and without a possessive
    ("kitobgim", "kitob"), ("kitobgisi", "kitob"), ("borgim", "bor"), ("borgim", "bola"), ("yaxshigim", "yaxshi"),
    ("ekgim", "ekmoq"), ("chiqgim", "chiqmoq"), ("chiqkim", "chiqmoq"), ("tekim", "tegmoq"), ("tegim", "tegmoq"), ("tekkim", "tegmoq"),
    ("tekkisi", "tegmoq"), ("ekkim", "egmoq"), ("soqqim", "sogʻmoq"), ("yiqqim", "yigʻmoq"), ("yiqqisi", "yigʻmoq"),
    ("tekkan", "tegmoq"), ("yiqqan", "yigʻmoq"), ("tegkim", "tegmoq"), ("sogʻqim", "sogʻmoq"), ("chiqgisi", "chiqmoq"),
    ("soqgim", "sogʻmoq"), ("borgi", "bormoq"), ("sevgi", "sevmoq"), ("ukki", "uk"), ("borgimda", "bormoq"),
    # -dir and what follows it, -ningcha and -dikan, each after some words only
    ("kitobdirga", "kitob"), ("kitobningcha", "kitob"), ("bordikan", "bormoq"), ("bordirsan", "bormoq"), ("ketsaydikansan", "ketmoq"),
    # 0.18.0: -ki after a possessive, and what does not follow an imperative
    ("kitobingki", "kitob"), ("kitobingizki", "kitob"), ("aytingkim", "aytmoq"), ("aytingkilar", "aytmoq"), ("aytinki", "aytmoq"),
    ("aytingda", "aytmoq"), ("ayting", "aytingmoq"),
]

# Stems whose last letters are those of a suffix (0.19.0), by what they end in: -ni, -ning, -ga, -da, -dan, -i, -si, -m,
# -ng, -lar, -man, -k, -q; and words that are short beside them.
STEMS = """
qoʻshni sunni bikini martini mini | trening skrining tyuning klining kerning | liga yoga tayga kollega omega saga duga
jirga volga riga ladoga onega | foyda parda qoida jarida soda moda kunda banda lavanda brigada propaganda blokada olimpiada
veranda komanda murda oʻrda spartakiada | badan sudan sedan iordan gardan maʼdan | kishi ari boʻri teri oʻgʻri tulki eski
kirpi qaychi yigʻi chumoli oʻquvchi ishchi tinglovchi yangi | kursi taksi pepsi forsi | qalam bayram odam ilm qism muallim
kirim chiqim boʻlim taʼlim bilim olim hakim yigʻim tizim yordam rasm rejim oʻlim kiyim toʻplam dam gʻam | tong rang jang
gang yeng zang chang shtang marketing lizing reyting miting kemping kliring ring oʻng tang | dollar skalar | roman shaman
talisman dushman chaman atman | koʻylak bilak terak yurak tilak emak ertak kurak koʻrik oʻrik kamchilik vazirlik doʻstlik
tuzuk tok chek bank park blok disk tank kerak ekinchilik tinchlik oʻrdak kapalak | oʻrtoq qishloq buloq barmoq tomoq soliq
boyliq tuproq yaproq quloq oyoq bayroq qoʻshiq ayiq baliq taroq qaymoq haq xalq oq yoq huquq ittifoq axloq boshliq chaqiriq
oʻtloq | xonim bekam begim dala lola xola bobo aka uka opa qala daryo toʻda ega oʻlka tepa buva choʻpon ona ota tana bino
dengiz ildiz yulduz qiz iz tuz kundalik dastur minora doira baho dunyo soha nusxa maqola majlis
""".replace("|", " ").split()
_KEPT = ("bank", "park", "blok", "huquq", "ittifoq", "axloq")


def paradigm(stem: str) -> list:
    """The forms of ``stem``, by the grammar of the schools and not by that of the library: in the singular and the
    plural, without a possessive and with each of the five, without a case and with each of the five; the stem first."""
    def owned(word):
        if word[-1] in "aeiou":
            return [word] + [word + end for end in ("m", "ng", "si", "miz", "ngiz")]
        if word[-1] in "kq" and word not in _KEPT and sum(ch in "aeiou" for ch in word) > 1:
            head = word[:-1] + ("g" if word[-1] == "k" else "gʻ")
        else:
            head = word
        return [word] + [head + end for end in ("im", "ing", "i", "imiz", "ingiz")]

    def cases(word):
        return [word] + [word + end for end in ("ni", "ning", {"k": "ka", "q": "qa"}.get(word[-1], "ga"), "da", "dan")]

    return [form for base in (stem, stem + "lar") for word in owned(base) for form in cases(word)]

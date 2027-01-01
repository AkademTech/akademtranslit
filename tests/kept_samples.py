"""Words that stay in Latin in Cyrillic text, and units of measurement (0.19.0): the data of
``tests/test_changes_0_19_0.py``, and of the fixture that ``js/tools/make-fixtures.py`` makes of them for the
JavaScript port."""

from __future__ import annotations

# (latin_1995, Cyrillic). The Latin comes back from the Cyrillic.
PAIRS = [
    ("email manzili", "email манзили"),
    ("Email: info@example.uz", "Email: info@example.uz"),
    ("e-mail orqali yuboring", "e-mail орқали юборинг"),
    ("E-mail manzilingiz", "E-mail манзилингиз"),
    ("emailga javob", "emailга жавоб"),
    ("emaillar", "emailлар"),
    ("ID raqami", "ID рақами"),
    ("ID sini yozing", "ID сини ёзинг"),
    ("IDsi topilmadi", "IDси топилмади"),
    ("ID-karta", "ID-карта"),
    ("(ID)", "(ID)"),
    ("IP manzil", "IP манзил"),
    ("IP-manzilga", "IP-манзилга"),
    ("QR kod", "QR код"),
    ("QR-kodni skanerlang", "QR-кодни сканерланг"),
    ("HR boʻlimi", "HR бўлими"),
    ("AI yordamchi", "AI ёрдамчи"),
    ("AIga savol", "AIга савол"),
    ("EU mamlakatlari", "EU мамлакатлари"),
    ("USA", "USA"),
    ("SMS kod", "СМС код"),
    ("PIN-kod", "ПИН-код"),
    ("SIM karta", "СИМ карта"),
    ("VIP mijoz", "ВИП мижоз"),
    ("IT soha", "ИТ соҳа"),
    ("PR menejer", "ПР менежер"),
    ("TV dasturi", "ТВ дастури"),
    ("NATO", "НАТО"),
    ("FIFA", "ФИФА"),
    ("DNK", "ДНК"),
    ("MRT", "МРТ"),
    ("5 kVt", "5 кВт"),
    ("10 kVt·soat", "10 кВт·соат"),
    ("3 MVt", "3 МВт"),
    ("220 V", "220 В"),
    ("2 GHz", "2 ГГц"),
    ("50 Hz", "50 Гц"),
    ("101 kPa", "101 кПа"),
    ("5 kg", "5 кг"),
    ("60 km/soat", "60 км/соат"),
    ("20 °C", "20 °C"),
    ("altmetrika", "альтметрика"),
    ("altmetrikaning", "альтметриканинг"),
    ("altmetrik koʻrsatkich", "альтметрик кўрсаткич"),
    # Headings in capitals, and other forms of the same words.
    ("ID KARTA OLISH TARTIBI", "ID КАРТА ОЛИШ ТАРТИБИ"),
    ("IDNI TEKSHIRISH, IDLAR, IDGA", "IDНИ ТЕКШИРИШ, IDЛАР, IDГА"),
    ("QR-KODNI SKANERLASH", "QR-КОДНИ СКАНЕРЛАШ"),
    ("IP MANZIL, HR BOʻLIMI, AI, EU VA USA", "IP МАНЗИЛ, HR БЎЛИМИ, AI, EU ВА USA"),
    ("EMAIL, EMAILGA, EMAILINGIZ, E-MAIL, E-MAILLAR", "EMAIL, EMAILГА, EMAILИНГИЗ, E-MAIL, E-MAILЛАР"),
    ("Emailingiz, E-Mail, e-mailga, e\u2011mailni, x-e-mail", "Emailингиз, E-Mail, e-mailга, e\u2011mailни, х-e-mail"),
    ("IDning, IPga, QRni, HRda, AIdan, EUdagi, USAda", "IDнинг, IPга, QRни, HRда, AIдан, EUдаги, USAда"),
    ("IDʼni, emailʼga", "IDʼни, emailʼга"),
    ("IDs, emails, e-mails", "IDs, emails, e-mails"),
    ("ID/IP, QR/ID, TCP/IP/IT, ISO/IP", "ID/IP, QR/ID, TCP/IP/ИТ, ИСО/IP"),
    ("ID-0045, ID-2, IP-TV", "ID-0045, ID-2, IP-ТВ"),
    # Words that begin with the same letters.
    ("QRIM, AIDA, IPLAR, IPNI, IPAK, IDISH, IDORA, IDROK", "ҚРИМ, АИДА, ИПЛАР, ИПНИ, ИПАК, ИДИШ, ИДОРА, ИДРОК"),
    ("id, ip, Ip, ai, hr, usa, Aida", "ид, ип, Ип, аи, ҳр, уса, Аида"),
    ("AI-95 benzini, AI-92, AI-100", "АИ-95 бензини, АИ-92, АИ-100"),
    ("AI-2027, AI-yordamchi, AI 95", "AI-2027, AI-ёрдамчи, AI 95"),
    ("mail, mailga, maishiy, elektron", "маил, маилга, маиший, электрон"),
    ("e-ilova, e-imzo", "е-илова, е-имзо"),
    # Units: joined to the number, with a suffix, after a word for a large number, after another unit.
    ("50Hz, 50\u00a0Hz, 50-60 Hz, 2,4 GHz", "50Гц, 50\u00a0Гц, 50-60 Гц, 2,4 ГГц"),
    ("50 Hzda, 5 kVtli, 5kVtga, 100Vt", "50 Гцда, 5 кВтли, 5кВтга, 100Вт"),
    ("100 ming kVt, 2,5 mlrd kVt·soat, 3 mln. kVt", "100 минг кВт, 2,5 млрд кВт·соат, 3 млн. кВт"),
    ("200 g/kVt·soat, 5 kN/m², 7 kVt/soat", "200 г/кВт·соат, 5 кН/м², 7 кВт/соат"),
    ("10 kV, 25 kVA, 3 MVA, 4 kVAr", "10 кВ, 25 кВА, 3 МВА, 4 кВАр"),
    ("60 dB, 45 dBA, 3 kJ, 3 kN, 2 kOm, 2 MOm", "60 дБ, 45 дБА, 3 кЖ, 3 кН, 2 кОм, 2 МОм"),
    ("1 Pa, 5 MPa, 5 GPa, 9 kHz, 9 MHz, 2 GVt", "1 Па, 5 МПа, 5 ГПа, 9 кГц, 9 МГц, 2 ГВт"),
    # The other words of the root of altmetrika.
    ("altmetriya, altmetrikalar, Altmetrik, ALTMETRIKA", "альтметрия, альтметрикалар, Альтметрик, АЛЬТМЕТРИКА"),
    # Units without a number: most of them anywhere, Hz Vt Om Pa alone after a comma or in brackets.
    ("Quvvati, kVt", "Қуввати, кВт"),
    ("Bosim, MPa; Chastotasi (MHz); kVt-soat narxi", "Босим, МПа; Частотаси (МГц); кВт-соат нархи"),
    ("soʻm/kVt·soat, kVtda, MVt", "сўм/кВт·соат, кВтда, МВт"),
    ("Chastotasi, Hz", "Частотаси, Гц"),
    ("Chastotasi (Hz)\nQuvvati, Vt\nBosim [Pa]\nQarshiligi, Om.", "Частотаси (Гц)\nҚуввати, Вт\nБосим [Па]\nҚаршилиги, Ом."),
    # A suffix after capitals that stay in Latin for their letters, and letters that are no suffix.
    ("CRMga, CRMlar, CRM-tizim, CVsi, CFOlarimiz, CMSda", "CRMга, CRMлар, CRM-тизим, CVси, CFOларимиз, CMSда"),
    ("WHOning, UNICEFga, COVIDdan, CDda, WCda", "WHOнинг, UNICEFга, COVIDдан, CDда, WCда"),
    ("CRMsiz, CEOlik, CRMlashtirish, SDKka", "CRMсиз, CEOлик, CRMлаштириш, SDKка"),
    ("CVss, HTTPd, CRMs, PDFx, GPTs, LEDs", "CVss, HTTPd, CRMs, PDFx, GPTs, LEDs"),
    # The names with a capital inside or at the end, and letters that are no suffix.
    ("iPhonelar, iPadim, iOSda, MacBookda, TikTokka, GitHubni, PayPalga", "iPhoneлар, iPadим, iOSда, MacBookда, TikTokка, GitHubни, PayPalга"),
    ("PowerPointda, JavaScriptni, TypeScriptda, WordPressning", "PowerPointда, JavaScriptни, TypeScriptда, WordPressнинг"),
    ("OpenAIning, OpenAI, DeepSeekni, Windowslar, PhDsi", "OpenAIнинг, OpenAI, DeepSeekни, Windowsлар, PhDси"),
    ("iPhones, iPhoner, YouTubex", "iPhones, iPhoner, YouTubex"),
    ("YouTube-kanal, iPhone-15ni, GPT-4da, ChatGPT/OpenAI", "YouTube-канал, iPhone-15ни, GPT-4да, ChatGPT/OpenAI"),
    # GPT, SEO, LED, online and offline.
    ("SEO, GPTNI, LEDLAR, LED EKRAN, ONLINE DARSLAR", "SEO, GPTНИ, LEDЛАР, LED ЭКРАН, ONLINE ДАРСЛАР"),
    ("SEOUL, LEDI, led, seo, gpt", "СЕОУЛ, ЛЕДИ, лед, сео, гпт"),
    ("onlineda, Offlinega, onlinelar, onlayn, oflayn", "onlineда, Offlineга, onlineлар, онлайн, офлайн"),
    ("SEOʼni, PDFʼda", "SEOʼни, PDFʼда"),
]

# (latin_1995, Cyrillic): what is not the other way round.
TO_CYRILLIC = [
    # Hz is a unit after a number, or alone after a comma or in brackets; else it is written by its letters.
    ("kVt, kPa va Hz", "кВт, кПа ва Ҳз"),
    ("Hz, kHz; Om, Ali", "Ҳз, кГц; Ом, Али"),
    ("Chastota, Hz da", "Частота, Ҳз да"),
    ("iPhone 5 kVtmetr", "iPhone 5 kVtmetr"),
    ("5 kvt, 5 KHZ", "5 квт, 5 КҲЗ"),
    # Units that no official Cyrillic was found for stay tokens.
    ("5 mA, 5 kA, 5 mV, 5 mPa, 5 mVt, 5 mkF", "5 mA, 5 kA, 5 mV, 5 mPa, 5 mVt, 5 mkF"),
    ("5 kVt'ga, 220V", "5 кВтга, 220V"),
    ("IPv4, IP65, ID12", "IPv4, IP65, ID12"),
    ("ID-AB-0045, ID-CH-0045", "ID-АБ-0045, ID-CH-0045"),
    ("emailov, 5 Hzov", "эмаилов, 5 Ҳзов"),
    # The mark between a name, or capitals that stay for their letters, and a suffix is dropped.
    ("iPhoneʼga, Windows'da, GitHub’ni, CRMʼga, CEO'ning", "iPhoneга, Windowsда, GitHubни, CRMга, CEOнинг"),
    # The names are read in the spelling of the list only.
    ("iphone, Youtube, IPHONE, YOUTUBEDA", "ипҳоне, Ёутубе, ИПҲОНЕ, ЁУТУБЕДА"),
    ("onliner, on-line", "онлинер, он-лине"),
]

# (latin_1995, Cyrillic): what a letter or a report has, a row for each.
ROWS = [
    ("iPhoneni oldim", "iPhoneни олдим"),
    ("iPhoneʼga", "iPhoneга"),
    ("iPhone 15ni", "iPhone 15ни"),
    ("iPadda chizdi", "iPadда чизди"),
    ("YouTubeda koʻrdim", "YouTubeда кўрдим"),
    ("YouTubedagi video", "YouTubeдаги видео"),
    ("WhatsAppga yozing", "WhatsAppга ёзинг"),
    ("WhatsAppdan", "WhatsAppдан"),
    ("TikTokda", "TikTokда"),
    ("LinkedIndagi sahifa", "LinkedInдаги саҳифа"),
    ("ChatGPTning javobi", "ChatGPTнинг жавоби"),
    ("PhDga topshirdi", "PhDга топширди"),
    ("PhD darajasi", "PhD даражаси"),
    ("Windowsda ishlaydi", "Windowsда ишлайди"),
    ("MacBookning", "MacBookнинг"),
    ("CRMga ulang", "CRMга уланг"),
    ("CRMdagi", "CRMдаги"),
    ("CVni yuboring", "CVни юборинг"),
    ("CVsiz", "CVсиз"),
    ("CEOga", "CEOга"),
    ("HTTPda", "HTTPда"),
    ("Wi-Fini yoqing", "Wi-Fiни ёқинг"),
    ("GPT modeli", "GPT модели"),
    ("GPTga", "GPTга"),
    ("SEO mutaxassisi", "SEO мутахассиси"),
    ("SEOni", "SEOни"),
    ("LED chiroq", "LED чироқ"),
    ("LEDli lampa", "LEDли лампа"),
    ("online dars", "online дарс"),
    ("Online darslar", "Online дарслар"),
    ("offline rejimda", "offline режимда"),
    ("onlayn dars", "онлайн дарс"),
    ("oflayn", "офлайн"),
    ("Telegramda", "Телеграмда"),
    ("Telegram", "Телеграм"),
    ("ChatGPT va iPhone", "ChatGPT ва iPhone"),
    ("ToshDUga", "ТошДУга"),
    ("MChJning", "МЧЖнинг"),
    ("AQShda", "АҚШда"),
    ("IT-park", "ИТ-парк"),
    ("SMSni", "СМСни"),
    ("OTMda", "ОТМда"),
]

# (Cyrillic, latin_1995): what is not the other way round.
TO_LATIN = [
    ("Гц, кГц; Частотаси, Гц да", "Gs, kHz; Chastotasi, Gs da"),
    ("CRMʼга, iPhoneʼни", "CRMʼga, iPhoneʼni"),
    ("50 гц, 50 ГЦ", "50 gs, 50 GS"),
    ("50 Гцли, 1 минг кГц, 300 МГц/с", "50 Hzli, 1 ming kHz, 300 MHz/s"),
    ("email, ID, QR, IDси, e-mailга, е-mail", "email, ID, QR, IDsi, e-mailga, e-mail"),
]


def texts() -> list:
    """Every text of this file."""
    return [text for rows in (PAIRS, TO_CYRILLIC, ROWS, TO_LATIN) for row in rows for text in row]

"""HTML pages and EPUB books for the tests of documents.py (0.12.0), as
``document_samples.py``: written by hand, with invented texts.

``PAGES`` has ``(id, target, page, what it becomes)``. ``SAMPLES`` has the
books, as :class:`document_samples.Sample`.
"""

from __future__ import annotations

from document_samples import Sample

PAGES = [
    # An element in a sentence does not end a word.
    ("inline", "latin_2026", "<p><b>Тош</b>кент <a href=\"/шаҳар\">шаҳ</a>ри, Ч<span>ирчи</span>қ</p>",
     "<p><b>Toş</b>kent <a href=\"/шаҳар\">şah</a>ri, Ç<span>irçi</span>q</p>"),
    ("inline-letter", "latin_1995", "<p>Тош<i>кент</i> <em>Ш</em>ош</p>", "<p>Tosh<i>kent</i> <em>Sh</em>osh</p>"),
    ("inline-two-letters", "cyrillic", "<p>Tos<b>hkent</b> <b>1991-</b>yil</p>", "<p>Тош<b>кент</b> <b>1991 </b>йил</p>"),
    ("inline-word-break", "latin_2026", "<p>Шаҳар<wbr>лар Ша<!-- <p> -->ҳар Ша<my-mark>ҳ</my-mark>ар</p>",
     "<p>Şahar<wbr>lar Şa<!-- <p> -->har Şa<my-mark>h</my-mark>ar</p>"),
    # A block, a line break or an object ends it.
    ("blocks", "cyrillic", "<ul><li>s<li>h</ul><td>s</td><td>h</td>s<br>h s<img alt=\"shahar\">h", "<ul><li>с<li>ҳ</ul><td>с</td><td>ҳ</td>с<br>ҳ с<img alt=\"шаҳар\">ҳ"),
    ("deleted", "latin_2026", "<p>Ша<del>ҳар</del>мол <ins>шаҳар</ins></p>", "<p>Şa<del>har</del>mol <ins>şahar</ins></p>"),
    # What is not converted.
    ("kept", "latin_2026",
     "<script>var x = 'шаҳар' < 'қишлоқ';</script><style>p::after { content: 'шаҳар' }</style><p>Шаҳар <code>шаҳар</code> <kbd>Чиқиш</kbd> "
     "<samp>хато</samp> <var>ш</var></p><pre>шаҳар\n<b>шаҳар</b></pre><p>шаҳар",
     "<script>var x = 'шаҳар' < 'қишлоқ';</script><style>p::after { content: 'шаҳар' }</style><p>Şahar <code>шаҳар</code> <kbd>Чиқиш</kbd> "
     "<samp>хато</samp> <var>ш</var></p><pre>шаҳар\n<b>шаҳар</b></pre><p>şahar"),
    ("kept-open", "latin_2026", "<div><p>Шаҳар <code>шаҳар</p><p>шаҳар</p></div>", "<div><p>Şahar <code>шаҳар</p><p>şahar</p></div>"),
    ("script-in-comment", "latin_2026", "<script><!-- document.write('<script>шаҳар</script>'); шаҳар --></script><p>шаҳар</p>",
     "<script><!-- document.write('<script>шаҳар</script>'); шаҳар --></script><p>şahar</p>"),
    ("script-comment-open", "latin_2026", "<SCRIPT><!-- шаҳар </SCRIPT ><p>шаҳар</p><script><!--> шаҳар</script>шаҳар",
     "<SCRIPT><!-- шаҳар </SCRIPT ><p>şahar</p><script><!--> шаҳар</script>şahar"),
    ("textarea", "latin_2026",
     "<textarea>Шаҳар <b>&amp;</textarea><textarea class='form code'>шаҳар</textarea><textarea class=\"language-js\">шаҳар</textarea><textarea class=decode>шаҳар</textarea>",
     "<textarea>Şahar <b>&amp;</textarea><textarea class='form code'>шаҳар</textarea><textarea class=\"language-js\">шаҳар</textarea><textarea class=decode>şahar</textarea>"),
    ("comments", "latin_2026", "<!-- шаҳар --><!--> шаҳар <!---> шаҳар <![if !IE]>шаҳар<![endif]></ шаҳар>шаҳар<?php echo 'шаҳар' > 1 ?>шаҳар<!-- шаҳар",
     "<!-- шаҳар --><!--> şahar <!---> şahar <![if !IE]>şahar<![endif]></ шаҳар>şahar<?php echo 'шаҳар' > 1 ?>şahar<!-- шаҳар"),
    ("math", "latin_2026", "<p>Масофа <math><mi>ш</mi><mtext>шаҳар</mtext></math> шаҳар</p>", "<p>Masofa <math><mi>ш</mi><mtext>шаҳар</mtext></math> şahar</p>"),
    ("svg", "latin_2026", "<svg viewBox='0 0 1 1'><title/><path d='M0'/><text>Ша<tspan>ҳар</tspan></text><style/><desc>Чизма</desc><![CDATA[ш]]></svg>шаҳар",
     "<svg viewBox='0 0 1 1'><title/><path d='M0'/><text>Şa<tspan>har</tspan></text><style/><desc>Çizma</desc><![CDATA[ш]]></svg>şahar"),
    ("svg-text", "latin_2026", "<svg><title>Шаҳар</title><path d='M0'/><text>Ша<tspan>ҳар</tspan></text><desc>Чизма</desc><![CDATA[ш]]></svg>шаҳар",
     "<svg><title>Şahar</title><path d='M0'/><text>Şa<tspan>har</tspan></text><desc>Çizma</desc><![CDATA[ш]]></svg>şahar"),
    # The values of attributes.
    ("values", "latin_2026",
     "<a title=\"Шаҳар\" href='?q=шаҳар' id=шаҳар class='шаҳар' data-x='шаҳар'>ш</a><img ALT='Шаҳар \"сурати\"' src=шаҳар.png>"
     "<input aria-label=Шаҳар placeholder='Қидириш' value='шаҳар' name=\"шаҳар\"><button title = \"Чоп\" disabled>Чоп</button>",
     "<a title=\"Şahar\" href='?q=шаҳар' id=шаҳар class='шаҳар' data-x='шаҳар'>ş</a><img ALT='Şahar \"surati\"' src=шаҳар.png>"
     "<input aria-label=Şahar placeholder='Qidiriş' value='шаҳар' name=\"шаҳар\"><button title = \"Çop\" disabled>Çop</button>"),
    ("values-bare", "cyrillic", "<img alt=1991-yil title=bog'/><img alt=ma&quot;no>", "<img alt=1991&#32;йил title=боғ/><img alt=ма&quot;но>"),
    ("values-kept", "latin_2026", "<code title='Шаҳар'><b title='шаҳар'>ш</b></code><link title='шаҳар'><style title='шаҳар'></style>",
     "<code title='Şahar'><b title='шаҳар'>ш</b></code><link title='шаҳар'><style title='шаҳар'></style>"),
    ("head", "latin_2026",
     "<!DOCTYPE html PUBLIC \"-//W3C//DTD HTML 4.01//EN\">\n<HTML LANG=\"uz-Cyrl\"><HEAD><META CHARSET=\"utf-8\"><TITLE>Шаҳар &mdash; <b></TITLE>"
     "<META content='Шаҳар ҳақида' name=\"Description\"><meta name=\"author\" content=\"Ғани\"><meta property='og:title' content='Шаҳар'></HEAD>"
     "<p lang='uz-cyrl-UZ' xml:lang=\"uz-Latn\">Шаҳар<p lang=ru>шаҳар<a hreflang='uz-Cyrl' lang='uz'>ш</a>",
     "<!DOCTYPE html PUBLIC \"-//W3C//DTD HTML 4.01//EN\">\n<HTML LANG=\"uz-Latn\"><HEAD><META CHARSET=\"utf-8\"><TITLE>Şahar &mdash; <b></TITLE>"
     "<META content='Şahar haqida' name=\"Description\"><meta name=\"author\" content=\"Ғани\"><meta property='og:title' content='Шаҳар'></HEAD>"
     "<p lang='uz-Latn-UZ' xml:lang=\"uz-Latn\">Şahar<p lang=ru>şahar<a hreflang='uz-Cyrl' lang='uz'>ş</a>"),
    ("tags-only", "latin_2026", "<html lang='uz-Cyrl'><p>Toşkent", "<html lang='uz-Cyrl'><p>Toşkent"),
    # References.
    ("references", "cyrillic", "<p>ma&rsquo;no O&lsquo;zbek bog&#39; g&#x2018;oya g&#145;oya&nbsp;&laquo;Ozod&raquo; O&#699;zbek</p>",
     "<p>маъно Ўзбек боғ ғоя ғоя&nbsp;&laquo;Озод&raquo; Ўзбек</p>"),
    ("references-letters", "latin_2026", "<p>&SHcy;а&#1203;ар &shcy;&#x430;ҳар &Ubrcy;збек</p>", "<p>Şahar şahar Özbek</p>"),
    ("references-unknown", "cyrillic", "<p>sh&foo;sh s&foo;h &hearts;shahar&notin; &nbspshahar R&D &#0;sh&#xD800;sh &#99999999999999999999;sh &</p>",
     "<p>ш&foo;ш с&foo;ҳ &hearts;шаҳар&notin; &nbspшаҳар Р&Д &#0;ш&#xD800;ш &#99999999999999999999;ш &</p>"),
    ("references-values", "cyrillic", "<img alt='ma&#39;no &copy=x &copy' title=\"&lt;b&gt; bog&#39;\">", "<img alt='маъно &copy=х &copy' title=\"&lt;b&gt; боғ\">"),
    # The hyphen of a date changes, and the references before it stay.
    ("references-dates", "cyrillic", "<p>sh&hearts; 1991-yil&nbsp;&mdash;&nbsp;1992-<b>yil</b> (&foo; 5-may)</p>",
     "<p>ш&hearts; 1991 йил&nbsp;&mdash;&nbsp;1992 <b>йил</b> (&foo; 5 май)</p>"),
    ("less-than", "latin_2026", "<p>1 < 2, ш <3 ш << ш</p>", "<p>1 < 2, ş <3 ş << ş</p>"),
    # A "<" is a sign before а and would begin a tag before a: it is written &lt; there, and nowhere else.
    ("less-than-word", "latin_2026", "<p>агар а<б бўлса</p>", "<p>agar a&lt;b bölsa</p>"),
    ("less-than-letter", "latin_2026", "<p>1<ш ва б</p>", "<p>1&lt;ş va b</p>"),
    ("less-than-space", "latin_2026", "<p>а < б ва 5<х</p>", "<p>a < b va 5&lt;x</p>"),
    ("less-than-reference", "latin_2026", "<p>5<6 ва а&lt;б</p>", "<p>5<6 va a&lt;b</p>"),
    ("less-than-value", "latin_2026", "<div title='а<б'>қ</div>", "<div title='a<b'>q</div>"),
    ("less-than-1995", "latin_1995", "<p>х<ў, х<<ў, х<&#1096;а, х<Ш<b>а</b></p>", "<p>x&lt;oʻ, x<&lt;oʻ, x&lt;sha, x&lt;Sh<b>a</b></p>"),
    ("less-than-tags", "latin_2026", "<title>а<б</title><p><<b>б</b><имг src=x onerror=а()><!-- а<б --><code>а<б</code><p>ш<", "<title>a&lt;b</title><p><<b>b</b>&lt;img src=x onerror=a()><!-- а<б --><code>а<б</code><p>ş<"),
    ("less-than-cyrillic", "cyrillic", "<p>5<ş, 5<6, a <‘q’</p>", "<p>5<ш, 5<6, а <‘қ’</p>"),
    ("less-than-cdata", "latin_2026", "<?xml version=\"1.0\"?><html><p>а<![CDATA[<б]]> &lt;б</p></html>", "<?xml version=\"1.0\"?><html><p>a<![CDATA[<b]]> &lt;b</p></html>"),
    # Tags that a browser reads in its own way.
    ("old", "latin_2026", "<CENTER><FONT COLOR=RED>Ша<B>ҳар</FONT></B><P>Қиш<U>лоқ<TABLE><TR><TD>ш<TD>ч</TABLE><marquee>ш</marquee>",
     "<CENTER><FONT COLOR=RED>Şa<B>har</FONT></B><P>Qiş<U>loq<TABLE><TR><TD>ş<TD>ç</TABLE><marquee>ş</marquee>"),
    ("attributes", "latin_2026", "<p a=\"b\"c = 'd>' / e=f>g =h i>ш</p x='>'>ш<p\ntitle\n=\n'ш'>ш", "<p a=\"b\"c = 'd>' / e=f>g =h i>ş</p x='>'>ş<p\ntitle\n=\n'ş'>ş"),
    ("tag-open", "latin_2026", "<p>шаҳар <a href='шаҳар'>ш</a> <a title=\"шаҳар>шаҳар</p>", "<p>şahar <a href='шаҳар'>ş</a> <a title=\"шаҳар>шаҳар</p>"),
    ("title-open", "latin_2026", "ш<title>шаҳар <p>шаҳар", "ş<title>шаҳар <p>шаҳар"),
    ("xhtml", "latin_2026",
     "<?xml version=\"1.0\" encoding=\"UTF-8\"?><!DOCTYPE html [ <!ENTITY nbsp \"&#160;\"> ]><html xmlns=\"http://www.w3.org/1999/xhtml\"><title/>"
     "<script src=\"а.js\"/><p>ша<![CDATA[ҳар <b>]]></p><a/><textarea/>шаҳар</html>",
     "<?xml version=\"1.0\" encoding=\"UTF-8\"?><!DOCTYPE html [ <!ENTITY nbsp \"&#160;\"> ]><html xmlns=\"http://www.w3.org/1999/xhtml\"><title/>"
     "<script src=\"а.js\"/><p>şa<![CDATA[har <b>]]></p><a/><textarea/>şahar</html>"),
    # Every paragraph is read on its own, and an English one stays.
    ("english", "cyrillic", "<p>Shahar haqida</p><p>The article describes the role of water in the village.</p>",
     "<p>Шаҳар ҳақида</p><p>The article describes the role of water in the village.</p>"),
    ("protected", "cyrillic", "<p>Sayt: https://shahar.uz va {{ name }} {count}</p>", "<p>Сайт: https://shahar.uz ва {{ name }} {count}</p>"),
    ("no-text", "latin_2026", "", ""),
    ("bom", "latin_2026", "\ufeff<p>Шаҳар\r\nқишлоқ</p>\r\n", "\ufeff<p>Şahar\r\nqişloq</p>\r\n"),
]

# --- EPUB ---------------------------------------------------------------------------------------

CONTAINER = (
    '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
    '<rootfile full-path="OEBPS/kitob.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
)
XHTML = 'xmlns="http://www.w3.org/1999/xhtml"'


def package(metadata: str, *items, version: str = "3.0") -> str:
    """The package document: ``items`` are (href, media type) pairs."""
    listed = "".join(f'<item id="i{n}" href="{href}" media-type="{kind}"/>' for n, (href, kind) in enumerate(items))
    return (
        f'<?xml version="1.0" encoding="utf-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="{version}" xml:lang="uz-Cyrl">'
        f'<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">{metadata}</metadata><manifest>{listed}</manifest><spine/></package>'
    )


def page(content: str, head: str = "") -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">\n'
        f'<html {XHTML} xml:lang="uz-Cyrl" lang="uz-Cyrl"><head>{head}</head><body>{content}</body></html>'
    )


def epub(package_document: str, *files) -> list:
    return [("mimetype", "application/epub+zip"), ("META-INF/container.xml", CONTAINER), ("OEBPS/kitob.opf", package_document), *files]


_XHTML = "application/xhtml+xml"
NCX = (
    '<?xml version="1.0"?>\n<!DOCTYPE ncx PUBLIC "-//NISO//DTD ncx 2005-1//EN" "http://www.daisy.org/z3986/2005/ncx-2005-1.dtd">\n'
    '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="uz-Cyrl"><docTitle><text>Шаҳар қиссаси</text></docTitle>'
    '<docAuthor><text>Ғани Чориев</text></docAuthor><navMap><navPoint id="n1"><navLabel><text>1-боб. Чўл</text></navLabel>'
    '<content src="боб%201.xhtml#чўл"/></navPoint></navMap></ncx>'
)


def encryption(*algorithms) -> str:
    return (
        '<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" xmlns:enc="http://www.w3.org/2001/04/xmlenc#">'
        + "".join(f'<enc:EncryptedData><enc:EncryptionMethod Algorithm="{one}"/><enc:CipherData/></enc:EncryptedData>' for one in algorithms)
        + "</encryption>"
    )


FONTS = ("http://www.idpf.org/2008/embedding", "http://ns.adobe.com/pdf/enc#RC")

BOOK = epub(
    package(
        '<dc:title>Шаҳар <!-- - -->қиссаси</dc:title><dc:creator>Ғани Чориев</dc:creator><dc:language> uz-Cyrl </dc:language>'
        '<dc:language>uz</dc:language><dc:identifier>шаҳар-1</dc:identifier><dc:subject>шаҳар</dc:subject>'
        '<dc:description xml:lang="uz-Cyrl-UZ">&lt;p class="ш"&gt;Чўл ҳақида&lt;/p&gt;</dc:description>',
        ("nav.xhtml", _XHTML), ("%D0%B1%D0%BE%D0%B1%201.xhtml", _XHTML), ("../text/2.html", _XHTML), ("toc.ncx", "application/x-dtbncx+xml"),
        ("a.css", "text/css"), ("rasm.svg", "image/svg+xml"), ("yoq.xhtml", _XHTML),
    ),
    ("OEBPS/nav.xhtml", page('<nav epub:type="toc"><ol><li><a href="боб%201.xhtml">1-боб. Чўл</a></li></ol></nav>', "<title>Мундарижа</title>")),
    ("OEBPS/боб 1.xhtml", page('<h1 id="чўл">1-боб. Чўл</h1><p>Бу&nbsp;<b>Тош</b>кент <br/>шаҳри<a id="p1"/>.</p><p>Кўча<br/></p><script src="а.js"/><p>Ариқ', "<title/>")),
    ("text/2.html", page("<p>Иккинчи боб</p>")),
    ("OEBPS/toc.ncx", NCX),
    ("OEBPS/a.css", "p::after { content: 'шаҳар' }"),
    ("OEBPS/rasm.svg", "<svg><text>шаҳар</text></svg>"),
    ("OEBPS/boshqa.xhtml", page("<p>Рўйхатда йўқ</p>")),
    ("META-INF/encryption.xml", encryption(*FONTS)),
    ("META-INF/signatures.xml", "<signatures/>"),
)

_ONE = (("OEBPS/1.xhtml", page("<p>Шаҳар</p>")),)
_ONE_PACKAGE = package("<dc:title>Шаҳар</dc:title>", ("1.xhtml", _XHTML), version="2.0")

SAMPLES = [
    Sample("epub-book", "a book with everything", BOOK),
    Sample("epub-book-1995", "the same", BOOK, target="latin_1995"),
    Sample("epub-cyrillic", "a book in Latin", epub(
        package("<dc:title>O'zbek tili</dc:title><dc:language>uz-Latn</dc:language>", ("1.xhtml", _XHTML)),
        ("OEBPS/1.xhtml", page("<p>Bog&rsquo; va g<i>&lsquo;</i>oya, 1991-<b>yil</b></p>")),
    ), target="cyrillic"),
    Sample("epub-same", "nothing to change, but a tag", epub(package("<dc:title>Toşkent</dc:title>", ("1.xhtml", _XHTML)), ("OEBPS/1.xhtml", page("<p>şahar</p>")))),
    Sample("epub-utf-16", "a page in another encoding", epub(_ONE_PACKAGE, ("OEBPS/1.xhtml", page("<p>Шаҳар</p>").encode("utf-16")))),
    # Refused.
    Sample("epub-drm", "a page is encrypted", epub(_ONE_PACKAGE, *_ONE, ("META-INF/encryption.xml", encryption(FONTS[0], "http://www.w3.org/2001/04/xmlenc#aes128-cbc")))),
    Sample("epub-drm-method", "encrypted, and it does not say how", epub(_ONE_PACKAGE, *_ONE, ("META-INF/encryption.xml", encryption(FONTS[0]).replace("</encryption>", "<enc:EncryptedData/></encryption>")))),
    Sample("epub-no-container", "no container", [part for part in epub(_ONE_PACKAGE, *_ONE) if "container" not in part[0]]),
    Sample("epub-no-package", "the package document is not there", [part for part in epub(_ONE_PACKAGE, *_ONE) if "opf" not in part[0]]),
    Sample("epub-bad-ncx", "a tag of the contents does not end", epub(package("", ("toc.ncx", "application/x-dtbncx+xml")), ("OEBPS/toc.ncx", NCX.replace("</navMap>", "")))),
]
REFUSED = {
    "epub-drm": "encrypted", "epub-drm-method": "encrypted", "epub-no-container": "damaged", "epub-no-package": "damaged", "epub-bad-ncx": "damaged",
}

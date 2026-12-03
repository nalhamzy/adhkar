"""Builds the Arabic adhkar pages into site/ (GitHub Pages).

    python -X utf8 build.py

Texts come unchanged from Hisn al-Muslim as published by hisnmuslim.com (data/*.json,
fetched 2026-12-03). The only processing: bracketed notes [ ... ] are shown on their
own line, and the repeat count comes from the book's REPEAT field. Every page links
to the Nabd Al-Dhikr app, with a campaign tag so Play can count installs from it.
"""
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'docs'
BASE = 'https://nalhamzy.github.io/adhkar/'
PLAY = 'https://play.google.com/store/apps/details?id=com.idealai.dhikr&referrer=utm_source%3Dadhkar-site%26utm_medium%3Dweb%26utm_campaign%3D'
APPLE = 'https://apps.apple.com/app/id6763749238'
ICON = Path(r'C:\Users\PC\Documents\GitHub\nabddhikr-upgrade\assets\icon\app_icon.png')
E = html.escape


def chapter(n):
    d = json.loads((ROOT / 'data' / f'{n}.json').read_text(encoding='utf-8-sig'))
    title, items = next(iter(d.items()))
    return title, [(int(x['ID']), x['ARABIC_TEXT'].strip(), int(x['REPEAT'] or 1)) for x in items]


PAGES = [
    # slug, chapter, h1, title, description, intro, campaign
    ('azkar-alsabah', 27, 'أذكار الصباح مكتوبة مع عداد',
     'أذكار الصباح مكتوبة كاملة مع عداد | نبض الذكر',
     'أذكار الصباح كاملة مكتوبة بالتشكيل من حصن المسلم، مع عداد لكل ذكر يحفظ تقدمك اليوم. بلا إعلانات وبلا تسجيل.',
     'أذكار الصباح كما وردت في حصن المسلم. اضغط على الذكر لتعدّه، ويُحفظ تقدمك على جهازك حتى نهاية اليوم.', 'morning'),
    ('azkar-almasaa', 27, 'أذكار المساء مكتوبة مع عداد',
     'أذكار المساء مكتوبة كاملة مع عداد | نبض الذكر',
     'أذكار المساء كاملة مكتوبة بالتشكيل من حصن المسلم، مع ما يقال في المساء مكان الصباح، وعداد لكل ذكر. بلا إعلانات.',
     'أذكار المساء كما وردت في حصن المسلم. ما يُقال في المساء بدل الصباح مكتوب تحت الذكر نفسه. اضغط على الذكر لتعدّه.', 'evening'),
    ('azkar-alnawm', 28, 'أذكار النوم مكتوبة مع عداد',
     'أذكار النوم مكتوبة كاملة مع عداد | نبض الذكر',
     'أذكار النوم كاملة مكتوبة بالتشكيل من حصن المسلم، مع عداد لكل ذكر. بلا إعلانات وبلا تسجيل.',
     'أذكار النوم كما وردت في حصن المسلم. اضغط على الذكر لتعدّه.', 'sleep'),
    ('azkar-baad-alsalah', 25, 'الأذكار بعد الصلاة مع عداد',
     'الأذكار بعد السلام من الصلاة مكتوبة مع عداد | نبض الذكر',
     'الأذكار بعد السلام من الصلاة كاملة مكتوبة من حصن المسلم، مع عداد للتسبيح والتحميد والتكبير.',
     'الأذكار بعد السلام من الصلاة كما وردت في حصن المسلم. اضغط على الذكر لتعدّه.', 'after-prayer'),
    ('azkar-alistiqaz', 1, 'أذكار الاستيقاظ من النوم',
     'أذكار الاستيقاظ من النوم مكتوبة | نبض الذكر',
     'أذكار الاستيقاظ من النوم كاملة مكتوبة بالتشكيل من حصن المسلم، مع عداد.',
     'أذكار الاستيقاظ من النوم كما وردت في حصن المسلم.', 'waking'),
]
TASBIH = ['سُبْحَانَ اللَّهِ', 'الْحَمْدُ لِلَّهِ', 'اللَّهُ أَكْبَرُ', 'لَا إِلَهَ إِلَّا اللَّهُ', 'أَسْتَغْفِرُ اللَّهَ',
          'سُبْحَانَ اللَّهِ وَبِحَمْدِهِ', 'لَا حَوْلَ وَلَا قُوَّةَ إِلَّا بِاللَّهِ', 'اللَّهُمَّ صَلِّ وَسَلِّمْ عَلَى نَبِيِّنَا مُحَمَّدٍ']
NAV = [('', 'الرئيسية'), ('azkar-alsabah', 'الصباح'), ('azkar-almasaa', 'المساء'), ('azkar-alnawm', 'النوم'),
       ('azkar-baad-alsalah', 'بعد الصلاة'), ('sebha', 'المسبحة')]


def times(n):
    """Arabic number agreement: مرة، مرتان، 3 مرات، 11 مرة."""
    return 'مرة واحدة' if n == 1 else 'مرتان' if n == 2 else f'{n} مرات' if n <= 10 else f'{n} مرة'


def count_adhkar(n):
    return 'ذكر واحد' if n == 1 else 'ذكران' if n == 2 else f'{n} أذكار' if n <= 10 else f'{n} ذكرًا'


def split_notes(text):
    """Main text, then the book's own bracketed notes on separate lines."""
    notes = [n.strip() for n in re.findall(r'\[([^\]]+)\]', text)]
    main = re.sub(r'\s*\[[^\]]+\]', '', text).strip()
    return main, notes


def app_card(campaign, where):
    return f'''<aside class="app" aria-label="تطبيق نبض الذكر">
<img src="{'../' if where else ''}icon.png" alt="" width="56" height="56">
<div><b>نبض الذكر في جيبك</b><p>مسبحة تعدّ دون إنترنت، وأذكار يومك في مكان واحد، وانضم لحلقات ذكر مع العائلة والأصحاب.</p>
<div class="row"><a class="btn" href="{E(PLAY + campaign)}">Google Play</a><a class="btn ghost" href="{APPLE}">App Store</a></div></div>
</aside>'''


def page(slug, title, desc, body, campaign, ld=None):
    depth = '../' if slug else ''
    url = BASE + (slug + '/' if slug else '')
    nav = ''.join(f'<a href="{depth}{s + "/" if s else ""}"{" aria-current=page" if s == slug else ""}>{t}</a>' for s, t in NAV)
    ldj = '' if not ld else '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
    doc = f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}icon.png"><meta property="og:locale" content="ar_AR">
<meta name="theme-color" content="#0d3b34">
{'<meta name="google-site-verification" content="Y-gsYqESch3gqy-c6D6JP-3armjiHIMPgX2_01axOE8">' if not slug else ''}
<link rel="icon" href="{depth}icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=IBM+Plex+Sans+Arabic:wght@400;600&display=swap">
<link rel="stylesheet" href="{depth}style.css">
{ldj}
</head>
<body>
<header class="top"><a class="brand" href="{depth}">نبض الذكر</a><nav aria-label="الأقسام">{nav}</nav></header>
<main>
{body}
{app_card(campaign, slug)}
</main>
<footer>
<p>النصوص منقولة كما هي من كتاب «حصن المسلم» للشيخ سعيد بن علي القحطاني، عن موقع <a href="https://www.hisnmuslim.com/">hisnmuslim.com</a>.</p>
<p>لا إعلانات ولا تسجيل ولا ملفات تتبّع. يُحفظ تقدمك في متصفحك فقط.</p>
<p>© 2026 Ideal AI · <a href="https://nalhamzy.github.io/nabdquran-web/">نور القرآن</a></p>
</footer>
<script src="{depth}app.js" defer></script>
</body>
</html>
'''
    out = OUT / slug / 'index.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding='utf-8', newline='\n')
    return url


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copyfile(ROOT / 'style.css', OUT / 'style.css')
    shutil.copyfile(ROOT / 'app.js', OUT / 'app.js')
    from PIL import Image
    Image.open(ICON).convert('RGB').resize((192, 192), Image.LANCZOS).save(OUT / 'icon.png')
    (OUT / '.nojekyll').write_text('')
    urls = []
    for slug, n, h1, title, desc, intro, campaign in PAGES:
        book, items = chapter(n)
        cards = []
        for i, (iid, text, rep) in enumerate(items):
            main, notes = split_notes(text)
            evening = slug == 'azkar-almasaa'
            note_html = ''.join(f'<p class="note{" hl" if evening and "أمسى" in nt else ""}">{E(nt)}</p>' for nt in notes)
            cards.append(f'''<li class="dhikr" data-id="{n}-{iid}" data-n="{rep}">
<button type="button" class="tap" aria-label="عدّ هذا الذكر">
<span class="t">{E(main)}</span>{note_html}
<span class="cnt"><span class="left">{times(rep)}</span></span>
</button></li>''')
            if i == 2:
                cards.append(app_card(campaign, slug).replace('<aside', '<li class="mid"><aside', 1).replace('</aside>', '</aside></li>'))
        body = f'''<h1>{E(h1)}</h1>
<p class="lead">{E(intro)}</p>
<div class="bar" aria-live="polite"><span class="done">0</span> من {len(items)} <button type="button" class="reset">ابدأ من جديد</button></div>
<ol class="list">{''.join(cards)}</ol>
<p class="src">المصدر: حصن المسلم، باب «{E(book)}».</p>'''
        ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': h1, 'inLanguage': 'ar', 'url': BASE + slug + '/',
              'isPartOf': {'@type': 'WebSite', 'name': 'أذكار المسلم | نبض الذكر', 'url': BASE}}
        urls.append(page(slug, title, desc, body, campaign, ld))

    beads = ''.join(f'<button type="button" class="pick" data-t="{E(t)}">{E(t)}</button>' for t in TASBIH)
    body = f'''<h1>مسبحة إلكترونية</h1>
<p class="lead">اختر الذكر، واضغط على الدائرة لتعدّ. يمكنك ضبط الهدف، ويهتز الجوال عند بلوغه إن كان يدعم ذلك.</p>
<div class="picks">{beads}</div>
<div class="sebha"><p id="s-text" class="t">سُبْحَانَ اللَّهِ</p>
<button type="button" id="s-tap" class="bead" aria-label="سبّح"><span id="s-count">0</span></button>
<div class="row"><label>الهدف <select id="s-goal"><option>33</option><option selected>100</option><option>1000</option></select></label>
<button type="button" id="s-reset" class="btn ghost">تصفير</button></div>
<p id="s-total" class="src"></p></div>'''
    urls.append(page('sebha', 'مسبحة إلكترونية أونلاين: عداد التسبيح | نبض الذكر',
                     'مسبحة إلكترونية مجانية في المتصفح: عداد تسبيح واستغفار مع هدف واهتزاز. بلا إعلانات وبلا تسجيل.', body, 'sebha'))

    tiles = ''.join(f'<li><a href="{s}/"><b>{E(h)}</b><span>{count_adhkar(len(chapter(n)[1]))}</span></a></li>' for s, n, h, *_ in PAGES)
    body = f'''<h1>أذكار المسلم اليومية مع عداد</h1>
<p class="lead">أذكار الصباح والمساء والنوم وبعد الصلاة، مكتوبة كاملة من حصن المسلم، مع عداد لكل ذكر ومسبحة إلكترونية.</p>
<ul class="tiles">{tiles}<li><a href="sebha/"><b>مسبحة إلكترونية</b><span>عداد تسبيح واستغفار</span></a></li></ul>'''
    urls.insert(0, page('', 'أذكار الصباح والمساء والنوم مكتوبة مع عداد | نبض الذكر',
                        'أذكار المسلم اليومية مكتوبة كاملة من حصن المسلم: الصباح والمساء والنوم وبعد الصلاة، مع عداد ومسبحة إلكترونية. بلا إعلانات.',
                        body, 'home', {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'أذكار المسلم | نبض الذكر', 'url': BASE, 'inLanguage': 'ar'}))
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + ''.join(f'<url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n', encoding='utf-8')
    return urls


def check(urls):
    total = 0
    for n in (27, 28, 25, 1):
        for iid, text, rep in chapter(n)[1]:
            main, notes = split_notes(text)
            assert main and rep >= 1, iid
            # Nothing of the book's text may be lost by the split.
            from collections import Counter
            assert Counter(re.sub(r'\s+', '', main + ''.join(notes))) == Counter(re.sub(r'[\s\[\]]+', '', text)), iid
            total += 1
    for u in urls:
        p = OUT / u[len(BASE):] / 'index.html'
        t = p.read_text(encoding='utf-8')
        assert t.count('<h1>') == 1 and 'hisnmuslim.com' in t and 'utm_campaign' in t, u
    return total


if __name__ == '__main__':
    made = build()
    print(len(made), 'pages,', check(made), 'adhkar checked against the source')

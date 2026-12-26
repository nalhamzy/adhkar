"""Builds the Arabic adhkar pages into site/ (GitHub Pages).

    python -X utf8 build.py

Texts come unchanged from Hisn al-Muslim as published by hisnmuslim.com (data/*.json,
fetched 2026-12-03). The only processing: bracketed notes [ ... ] are shown on their
own line, and the repeat count comes from the book's REPEAT field. Every page links
to the Nabd Al-Dhikr app, with a campaign tag so Play can count installs from it.
"""
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

# Google Analytics 4 (studio property, ID G-LGG5NC67BR): goes once in every page <head>.
GA_TAG = """<!-- Google Analytics 4: property "Ideal Intelligence web sites", stream "All studio web sites", ID G-LGG5NC67BR.
     Paste once inside <head> of every page. No ads storage anywhere; in the EEA, UK and Switzerland
     GA cookies stay off (cookieless pings only). Same consent setup as Planify's public/ga.js. -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-LGG5NC67BR"></script>
<script>
window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}
(function(){var n={ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"},
eu=["AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","HU","IE","IT","LV","LT","LU","MT","NL","PL","PT","RO","SK","SI","ES","SE","IS","LI","NO","GB","CH"];
gtag("consent","default",Object.assign({analytics_storage:"denied",region:eu},n));
gtag("consent","default",Object.assign({analytics_storage:"granted"},n));})();
gtag("js",new Date());
gtag("config","G-LGG5NC67BR",{allow_google_signals:false,allow_ad_personalization_signals:false});
</script>"""

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'docs'
BASE = 'https://adhkar.idealailabs.com/'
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
    # Morning and evening are kept at equal strength: same features, same promise, each with its own wording.
    ('azkar-alsabah', 27, 'أذكار الصباح مكتوبة كاملة بخط كبير مع عداد ومسبحة',
     'أذكار الصباح مكتوبة كاملة مع عداد ومسبحة وخط كبير بدون نت',
     'أذكار الصباح مكتوبة كاملة بالتشكيل من حصن المسلم، مع عداد لكل ذكر ومسبحة وخط كبير بلمسة. تعمل بدون نت بعد أول زيارة، بلا إعلانات.',
     'أذكار الصباح كما وردت في حصن المسلم، مع عداد لكل ذكر ومسبحة أسفل الشاشة وخط كبير بلمسة، وتعمل بدون نت بعد أول زيارة. اضغط على الذكر لتعدّه.', 'morning'),
    ('azkar-almasaa', 27, 'أذكار المساء مكتوبة كاملة بخط كبير مع عداد ومسبحة',
     'أذكار المساء مكتوبة كاملة مع عداد ومسبحة وخط كبير بدون نت',
     'أذكار المساء مكتوبة كاملة بالتشكيل من حصن المسلم، مع عداد لكل ذكر ومسبحة وخط كبير بلمسة. تعمل بدون نت بعد أول زيارة، بلا إعلانات.',
     'أذكار المساء من حصن المسلم، مع عداد لكل ذكر ومسبحة أسفل الشاشة وخط كبير بلمسة، وتعمل بدون نت بعد أول زيارة. اضغط على الذكر لتعدّه.', 'evening'),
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
GUIDES = [
    # slug, chapters (in page order), h1, title, description, intro, campaign
    # Chapters added 2026-12-12. Their texts are shown whole: square brackets in them are part
    # of the dua (e.g. chapter 13), not side notes, so nothing is split out.
    ('dua-alistikhara', (26,), 'دعاء صلاة الاستخارة',
     'دعاء صلاة الاستخارة مكتوب كاملًا | نبض الذكر',
     'دعاء صلاة الاستخارة مكتوبًا كاملًا بالتشكيل كما ورد في حصن المسلم، من حديث جابر بن عبد الله رضي الله عنهما. بلا إعلانات.',
     'دعاء صلاة الاستخارة كما ورد في حصن المسلم.', 'istikhara'),
    ('dua-alsafar', (96, 95, 105), 'دعاء السفر',
     'دعاء السفر ودعاء الركوب مكتوب | نبض الذكر',
     'دعاء السفر ودعاء الركوب وذكر الرجوع من السفر، مكتوبة بالتشكيل كما وردت في حصن المسلم، مع عداد. بلا إعلانات.',
     'دعاء السفر ودعاء الركوب وذكر الرجوع من السفر كما وردت في حصن المسلم. اضغط على الذكر لتعدّه.', 'travel'),
    ('dua-almasjid', (12, 13, 14), 'دعاء دخول المسجد والخروج منه',
     'دعاء دخول المسجد والخروج منه مكتوب | نبض الذكر',
     'دعاء الذهاب إلى المسجد ودعاء دخول المسجد ودعاء الخروج منه، مكتوبة بالتشكيل كما وردت في حصن المسلم. بلا إعلانات.',
     'دعاء الذهاب إلى المسجد ودخوله والخروج منه كما ورد في حصن المسلم. اضغط على الذكر لتعدّه.', 'mosque'),
    ('dua-alhamm-walkarb', (34, 35), 'دعاء الهم والحزن ودعاء الكرب',
     'دعاء الهم والحزن ودعاء الكرب مكتوب | نبض الذكر',
     'دعاء الهم والحزن ودعاء الكرب مكتوبة بالتشكيل كما وردت في حصن المسلم، مع عداد لكل دعاء. بلا إعلانات وبلا تسجيل.',
     'دعاء الهم والحزن ودعاء الكرب كما وردت في حصن المسلم. اضغط على الدعاء لتعدّه.', 'distress'),
    ('dua-almanzil', (11, 10), 'دعاء دخول المنزل والخروج منه',
     'دعاء دخول المنزل والخروج منه مكتوب | نبض الذكر',
     'الذكر عند دخول المنزل والذكر عند الخروج منه، مكتوب بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات.',
     'الذكر عند دخول المنزل وعند الخروج منه كما ورد في حصن المسلم. اضغط على الذكر لتعدّه.', 'home'),
    ('azkar-aladhan', (15,), 'أذكار الأذان',
     'أذكار الأذان والدعاء بعد الأذان مكتوبة | نبض الذكر',
     'أذكار الأذان كما وردت في حصن المسلم: ما يقال مع المؤذن وبعد تشهده، والدعاء بعد الأذان. مع عداد وبلا إعلانات.',
     'أذكار الأذان كما وردت في حصن المسلم. اضغط على الذكر لتعدّه.', 'adhan'),
    ('dua-libs-althawb', (2, 3, 4, 5), 'دعاء لبس الثوب',
     'دعاء لبس الثوب والثوب الجديد مكتوب | نبض الذكر',
     'دعاء لبس الثوب ولبس الثوب الجديد، والدعاء لمن لبس ثوبًا جديدًا، وما يقول إذا وضع ثوبه، من حصن المسلم. بلا إعلانات.',
     'أدعية لبس الثوب كما وردت في حصن المسلم. اضغط على الدعاء لتعدّه.', 'clothes'),
    ('azkar-alwudu', (8, 9), 'أذكار الوضوء',
     'أذكار الوضوء: الذكر قبل الوضوء وبعده | نبض الذكر',
     'الذكر قبل الوضوء والذكر بعد الفراغ من الوضوء، مكتوب بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات.',
     'الذكر قبل الوضوء وبعد الفراغ منه كما ورد في حصن المسلم. اضغط على الذكر لتعدّه.', 'wudu'),
    ('dua-almareed', (49, 124), 'دعاء المريض',
     'دعاء المريض والدعاء للمريض في عيادته | نبض الذكر',
     'الدعاء للمريض في عيادته، وما يقول من أحس وجعًا في جسده، مكتوب بالتشكيل كما ورد في حصن المسلم. بلا إعلانات.',
     'الدعاء للمريض في عيادته، وما يقول من أحس وجعًا في جسده، كما ورد في حصن المسلم. اضغط على الدعاء لتعدّه.', 'sick'),
    ('dua-almatar', (64, 65, 62, 61, 63), 'دعاء نزول المطر',
     'دعاء نزول المطر والرعد والريح مكتوب | نبض الذكر',
     'الدعاء إذا نزل المطر، والذكر بعد نزوله، ودعاء الرعد والريح، ومن أدعية الاستسقاء، من حصن المسلم. بلا إعلانات.',
     'دعاء نزول المطر وما يتصل به كما ورد في حصن المسلم. اضغط على الدعاء لتعدّه.', 'rain'),
]
GUIDES += [
    # Round 2, added 2026-12-12.
    ('dua-altaam', (69, 70, 71), 'دعاء قبل الطعام وبعده',
     'دعاء قبل الطعام وبعده مكتوب | نبض الذكر',
     'الدعاء قبل الطعام، والدعاء عند الفراغ منه، ودعاء الضيف لصاحب الطعام، مكتوبة بالتشكيل كما وردت في حصن المسلم. بلا إعلانات.',
     'الدعاء قبل الطعام وبعده كما ورد في حصن المسلم. اضغط على الدعاء لتعدّه.', 'food'),
    ('dua-alkhalaa', (6, 7), 'دعاء دخول الخلاء والخروج منه',
     'دعاء دخول الخلاء والخروج منه مكتوب | نبض الذكر',
     'دعاء دخول الخلاء ودعاء الخروج منه، مكتوب بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات وبلا تسجيل.',
     'دعاء دخول الخلاء والخروج منه كما ورد في حصن المسلم. اضغط على الدعاء لتعدّه.', 'toilet'),
    ('dua-salat-aljanaza', (55, 56), 'الدعاء للميت في صلاة الجنازة',
     'الدعاء للميت في صلاة الجنازة مكتوب | نبض الذكر',
     'الدعاء للميت في الصلاة عليه، والدعاء للفرط في الصلاة عليه، مكتوب بالتشكيل كما ورد في حصن المسلم. بلا إعلانات.',
     'الدعاء للميت في الصلاة عليه كما ورد في حصن المسلم.', 'janaza'),
    ('dua-alqunut', (32, 33), 'دعاء القنوت في الوتر',
     'دعاء القنوت في الوتر مكتوب | نبض الذكر',
     'دعاء قنوت الوتر، والذكر عقب السلام من الوتر، مكتوب بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات.',
     'دعاء قنوت الوتر والذكر بعده كما ورد في حصن المسلم. اضغط على الدعاء لتعدّه.', 'qunut'),
    ('dua-alghadab', (82,), 'دعاء الغضب',
     'دعاء الغضب: ما يقال عند الغضب | نبض الذكر',
     'دعاء الغضب مكتوبًا بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات وبلا تسجيل.',
     'دعاء الغضب كما ورد في حصن المسلم.', 'anger'),
    ('dua-alutas', (77, 78), 'دعاء العطاس',
     'دعاء العطاس والرد على العاطس مكتوب | نبض الذكر',
     'دعاء العطاس وما يقال للعاطس وما يرد به، مكتوب بالتشكيل كما ورد في حصن المسلم. بلا إعلانات وبلا تسجيل.',
     'دعاء العطاس كما ورد في حصن المسلم. اضغط على الدعاء لتعدّه.', 'sneeze'),
    ('dua-alsouq', (98,), 'دعاء دخول السوق',
     'دعاء دخول السوق مكتوب | نبض الذكر',
     'دعاء دخول السوق مكتوبًا بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات وبلا تسجيل.',
     'دعاء دخول السوق كما ورد في حصن المسلم.', 'market'),
    ('dua-man-raa-mubtala', (83,), 'دعاء من رأى مبتلى',
     'دعاء من رأى مبتلى مكتوب | نبض الذكر',
     'دعاء من رأى مبتلى مكتوبًا بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات وبلا تسجيل.',
     'دعاء من رأى مبتلى كما ورد في حصن المسلم.', 'afflicted'),
    ('kaffarat-almajlis', (85, 84), 'كفارة المجلس',
     'دعاء كفارة المجلس مكتوب | نبض الذكر',
     'دعاء كفارة المجلس، وما يقال في المجلس، مكتوب بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات.',
     'كفارة المجلس وما يقال في المجلس كما ورد في حصن المسلم. اضغط على الذكر لتعدّه.', 'majlis'),
    ('dua-aliftar', (68, 73), 'دعاء الإفطار',
     'دعاء الإفطار للصائم مكتوب | نبض الذكر',
     'الدعاء عند إفطار الصائم، والدعاء إذا أفطر عند أهل بيت، مكتوب بالتشكيل كما ورد في حصن المسلم. بلا إعلانات.',
     'الدعاء عند إفطار الصائم كما ورد في حصن المسلم. اضغط على الدعاء لتعدّه.', 'iftar'),
]
GUIDES += [
    # Round 3, added 2026-12-13 (chapters 16, 41, 67; raw API files in data/).
    # Item 31 says ثَلاثاً after one phrase inside the item, not for the whole item, so its count stays 1.
    ('dua-alistiftah', (16,), 'دعاء الاستفتاح',
     'دعاء الاستفتاح في الصلاة مكتوب بصيغه الست | نبض الذكر',
     'صيغ دعاء الاستفتاح الست كما وردت في حصن المسلم، مكتوبة كاملة بالتشكيل، مع عداد لكل صيغة. بلا إعلانات وبلا تسجيل.',
     'صيغ دعاء الاستفتاح كما وردت في حصن المسلم، في باب «دعاء الاستفتاح». اضغط على الدعاء لتعدّه.', 'istiftah'),
    ('dua-qada-aldayn', (41,), 'دعاء قضاء الدين',
     'دعاء قضاء الدين مكتوب من حصن المسلم | نبض الذكر',
     'الدعاءان الواردان في باب «دعاء قضاء الدين» من حصن المسلم، مكتوبين كاملين بالتشكيل، مع عداد لكل دعاء. بلا إعلانات وبلا تسجيل.',
     'دعاء قضاء الدين كما ورد في حصن المسلم. اضغط على الدعاء لتعدّه.', 'debt'),
    ('dua-ruyat-alhilal', (67,), 'دعاء رؤية الهلال',
     'دعاء رؤية الهلال مكتوب بالتشكيل | نبض الذكر',
     'دعاء رؤية الهلال مكتوبًا بالتشكيل كما ورد في حصن المسلم، مع عداد. بلا إعلانات وبلا تسجيل.',
     'دعاء رؤية الهلال كما ورد في حصن المسلم.', 'hilal'),
]
GUIDES += [
    # Round 4, added 2026-12-15 (chapters 22, 23, 17, 19; raw API files in data/). Each item also shows
    # its hadith source (SOURCES), checked word for word (harakat removed) against the six books.
    ('altashahhud', (22, 23), 'التشهد والصلاة الإبراهيمية',
     'التشهد والصلاة الإبراهيمية مكتوبة بالتشكيل | نبض الذكر',
     'التشهد (التحيات) والصلاة الإبراهيمية مكتوبة بالتشكيل من حصن المسلم، مع رقم كل حديث في البخاري ومسلم، وعداد. بلا إعلانات.',
     'التشهد والصلاة على النبي ﷺ بعد التشهد كما وردت في حصن المسلم، وتحت كل نص مصدره من كتب الحديث. اضغط على الذكر لتعدّه.',
     'tashahhud'),
    ('dua-alrukoo-walsujood', (17, 19), 'دعاء الركوع والسجود',
     'دعاء الركوع والسجود مكتوب مع مصادره | نبض الذكر',
     'أذكار الركوع والسجود مكتوبة بالتشكيل من حصن المسلم، مع مصدر كل ذكر ورقمه في مسلم والبخاري والسنن، وعداد. بلا إعلانات.',
     'ما يقال في الركوع وفي السجود كما ورد في حصن المسلم، وتحت كل ذكر مصدره من كتب الحديث. اضغط على الذكر لتعدّه.',
     'rukoo-sujood'),
]
# Hadith sources for the round-4 items. Numbers are the standard ones (as on sunnah.com); every wording
# was found whole, harakat aside, in the hadith named (hadith-api mirror of the six books, 2026-12-15).
SOURCES = {
    52: 'رواه البخاري (6265)، ونحوه في البخاري (831) ومسلم (402)، عن ابن مسعود رضي الله عنه.',
    53: 'رواه البخاري (3370) عن كعب بن عجرة رضي الله عنه.',
    54: 'رواه مسلم (407) عن أبي حميد الساعدي رضي الله عنه.',
    33: 'رواه مسلم (772) عن حذيفة رضي الله عنه، والعدد ثلاثًا عند الترمذي (261) وابن ماجه (888).',
    34: 'رواه البخاري (794) ومسلم (484) عن عائشة رضي الله عنها.',
    35: 'رواه مسلم (487) عن عائشة رضي الله عنها.',
    37: 'رواه أبو داود (873) والنسائي (1049) عن عوف بن مالك رضي الله عنه.',
    41: 'رواه مسلم (772) عن حذيفة رضي الله عنه، والعدد ثلاثًا عند الترمذي (261) وابن ماجه (888).',
    42: 'رواه البخاري (794) ومسلم (484) عن عائشة رضي الله عنها.',
    43: 'رواه مسلم (487) عن عائشة رضي الله عنها.',
    44: 'رواه مسلم (771) عن علي رضي الله عنه.',
    45: 'رواه أبو داود (873) والنسائي (1132) عن عوف بن مالك رضي الله عنه.',
    46: 'رواه مسلم (483) عن أبي هريرة رضي الله عنه.',
    47: 'رواه مسلم (486) عن عائشة رضي الله عنها بلفظ «اللهم أعوذ»، وبزيادة «إني» عند أبي داود (1427) والنسائي (1747) وابن ماجه (3841).',
}
# Items left out: part of the text could not be checked against the six books.
SKIP = {36: 'دعاء «اللَّهُمَّ لَكَ رَكَعْتُ...» في حصن المسلم فيه زيادة بين معقوفين لم نجدها في الكتب الستة، فلم ننقله هنا؛ وأصله في صحيح مسلم (771) عن علي رضي الله عنه.'}
# The REPEAT field says 1, but the book's own text of the item gives the count: count it that many times.
REPEAT_FROM_TEXT = {148: (7, 'سبع مرات'), 119: (3, 'ثلاث مرات'), 195: (100, 'مائة مرة')}
RELATED = {
    'azkar-alsabah': ['azkar-almasaa', 'azkar-alnawm', 'azkar-baad-alsalah', 'sebha'],
    'azkar-almasaa': ['azkar-alsabah', 'azkar-alnawm', 'sebha'],
    'azkar-alnawm': ['azkar-alistiqaz', 'azkar-almasaa', 'dua-alhamm-walkarb', 'dua-alqunut'],
    'azkar-baad-alsalah': ['altashahhud', 'dua-alrukoo-walsujood', 'azkar-aladhan', 'dua-almasjid', 'dua-alistikhara', 'dua-alistiftah', 'sebha'],
    'azkar-alistiqaz': ['azkar-alsabah', 'dua-libs-althawb', 'azkar-alwudu'],
    'sebha': ['azkar-alsabah', 'azkar-almasaa', 'azkar-baad-alsalah'],
    'dua-alistikhara': ['azkar-baad-alsalah', 'dua-alhamm-walkarb', 'dua-alsafar'],
    'dua-alsafar': ['dua-almanzil', 'dua-alistikhara', 'dua-almatar', 'dua-alsouq'],
    'dua-almasjid': ['azkar-alwudu', 'azkar-aladhan', 'azkar-baad-alsalah', 'dua-alistiftah'],
    'dua-alhamm-walkarb': ['dua-alistikhara', 'dua-qada-aldayn', 'dua-almareed', 'dua-alghadab', 'azkar-alsabah'],
    'dua-almanzil': ['dua-alsafar', 'dua-almasjid', 'dua-libs-althawb', 'dua-altaam'],
    'azkar-aladhan': ['dua-almasjid', 'azkar-alwudu', 'azkar-baad-alsalah'],
    'dua-libs-althawb': ['dua-almanzil', 'azkar-alistiqaz', 'azkar-alsabah'],
    'azkar-alwudu': ['azkar-aladhan', 'dua-almasjid', 'azkar-baad-alsalah', 'dua-alkhalaa'],
    'dua-almareed': ['dua-alhamm-walkarb', 'dua-man-raa-mubtala', 'dua-salat-aljanaza', 'azkar-alsabah'],
    'dua-almatar': ['dua-alsafar', 'dua-ruyat-alhilal', 'dua-alhamm-walkarb', 'azkar-alsabah'],
    'dua-altaam': ['dua-aliftar', 'dua-almanzil', 'dua-libs-althawb'],
    'dua-alkhalaa': ['azkar-alwudu', 'dua-almanzil', 'dua-libs-althawb'],
    'dua-salat-aljanaza': ['dua-almareed', 'dua-alhamm-walkarb', 'azkar-baad-alsalah'],
    'dua-alqunut': ['azkar-baad-alsalah', 'dua-alistiftah', 'dua-alrukoo-walsujood', 'azkar-alnawm', 'dua-alistikhara'],
    'dua-alghadab': ['dua-alhamm-walkarb', 'kaffarat-almajlis', 'azkar-alsabah'],
    'dua-alutas': ['dua-man-raa-mubtala', 'kaffarat-almajlis', 'dua-altaam'],
    'dua-alsouq': ['dua-alsafar', 'dua-qada-aldayn', 'dua-almanzil', 'azkar-alsabah'],
    'dua-man-raa-mubtala': ['dua-almareed', 'dua-alutas', 'dua-alhamm-walkarb'],
    'kaffarat-almajlis': ['dua-alghadab', 'dua-alutas', 'sebha'],
    'dua-aliftar': ['dua-altaam', 'dua-ruyat-alhilal', 'azkar-almasaa', 'dua-alqunut'],
    'dua-alistiftah': ['dua-alrukoo-walsujood', 'altashahhud', 'azkar-baad-alsalah', 'dua-alqunut', 'azkar-aladhan', 'dua-almasjid'],
    'altashahhud': ['dua-alistiftah', 'dua-alrukoo-walsujood', 'azkar-baad-alsalah', 'dua-alqunut'],
    'dua-alrukoo-walsujood': ['dua-alistiftah', 'altashahhud', 'azkar-baad-alsalah', 'dua-alqunut'],
    'dua-qada-aldayn': ['dua-alhamm-walkarb', 'dua-alistikhara', 'dua-alsouq', 'azkar-alsabah'],
    'dua-ruyat-alhilal': ['dua-almatar', 'dua-aliftar', 'dua-alsafar', 'azkar-almasaa'],
}
# Chapter 27 holds the morning and the evening adhkar together. The book itself says which items are for one
# time only (إذا أصبح / إذا أمسى), so each page shows its own items; check() proves the book says so.
MORNING_ONLY, EVENING_ONLY = (93, 94, 95), (97,)
# REPEAT says 1, the item's text says سبع مرات.
PAGE_REPEAT = {83: (7, 'سبع مرات')}
# Every page except the two the directory sits on and the sebha, grouped by when it is said.
GROUPS = [
    ('الوضوء والصلاة والمسجد', ['azkar-alwudu', 'azkar-aladhan', 'dua-almasjid', 'dua-alistiftah', 'dua-alrukoo-walsujood', 'altashahhud',
                                'azkar-baad-alsalah', 'dua-alqunut', 'dua-alistikhara', 'dua-salat-aljanaza']),
    ('النوم والبيت واللباس والطعام', ['azkar-alnawm', 'azkar-alistiqaz', 'dua-libs-althawb', 'dua-alkhalaa', 'dua-almanzil', 'dua-altaam', 'dua-aliftar']),
    ('السفر والسوق والمطر والهلال', ['dua-alsafar', 'dua-alsouq', 'dua-almatar', 'dua-ruyat-alhilal']),
    ('الهم والمرض والناس', ['dua-alhamm-walkarb', 'dua-qada-aldayn', 'dua-almareed', 'dua-man-raa-mubtala', 'dua-alghadab', 'dua-alutas', 'kaffarat-almajlis']),
]
# The day the wording of a page last changed for readers (sitemap lastmod); no entry = no lastmod.
LASTMOD = {'': '2026-12-19', 'azkar-alsabah': '2026-12-20', 'azkar-almasaa': '2026-12-20'}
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


def names():
    d = {s: h for s, _, h, *_ in PAGES + GUIDES}
    d['sebha'] = 'مسبحة إلكترونية'
    return d


def related(slug):
    nm = names()
    tiles = ''.join(f'<li><a href="../{s}/"><b>{E(nm[s])}</b></a></li>' for s in RELATED[slug])
    return f'''<nav class="rel" aria-label="صفحات ذات صلة"><h2>أذكار وأدعية ذات صلة</h2>
<ul class="tiles">{tiles}<li><a href="../"><b>كل الأذكار والأدعية</b></a></li></ul></nav>'''


def bare(t):
    """Letters only: no harakat, tatweel or punctuation, one form of alef, ya and the dagger/lam-alef spellings."""
    t = re.sub(r'[\u064b-\u0652\u0670\u0640\u200f]', '', t)
    t = re.sub('[أإآٱ]', 'ا', t).replace('ى', 'ي')
    return re.sub(r'[^\u0621-\u064a]+', ' ', t).strip()


def muslim_evening():
    """The evening wording of item 77, whole, from Sahih Muslim 2723: its two quoted parts, joined."""
    raw = json.loads((ROOT / 'data' / 'muslim-2723.json').read_text(encoding='utf-8'))['text'].replace('\u200f', '')
    first, second = re.findall(r'"([^"]+)"', raw)[:2]
    return f'{first.strip()} {second.strip()}'


def page_items(slug, n):
    """(id, main text, notes shown above it, notes shown below it, repeat) for one of PAGES."""
    out = []
    for iid, text, rep in chapter(n)[1]:
        if (slug == 'azkar-almasaa' and iid in MORNING_ONLY) or (slug == 'azkar-alsabah' and iid in EVENING_ONLY):
            continue
        rep = PAGE_REPEAT.get(iid, (rep,))[0]
        main, notes = split_notes(text)
        above, below = [], notes
        if slug == 'azkar-almasaa' and notes:
            if iid == 77:
                main, below = muslim_evening(), ['صيغة المساء كاملة كما رواها مسلم (2723) عن عبد الله بن مسعود رضي الله عنه.']
            elif len(notes) == 1 and '...' not in notes[0]:  # the book writes the evening wording out in full
                main, below = notes[0].split('قال:', 1)[1].strip(), ['صيغة المساء كما في حصن المسلم.']
            else:  # the book gives only its first words: keep the morning text, with the book's note first
                above, below = notes, []
        out.append((iid, main, above, below, rep))
    return out


# How many of the first words name an item in the counts table (default 5), so that no phrase is cut badly.
FIRST = {82: 4, 83: 2, 86: 7, 87: 3, 97: 4, 98: 6}


def counts_table(items):
    """The items said more than once: first words (the text's own), and how many times."""
    rows = []
    for iid, main, _, _, rep in items:
        if rep > 1:
            words = main.lstrip('(').split('))')[0].split()
            first = 'سورة الإخلاص والمعوذتان' if iid == 76 else ' '.join(words[:FIRST.get(iid, 5)]).rstrip('،:') + (' …' if len(words) > FIRST.get(iid, 5) else '')
            assert bare(first).split()[-1] not in ('الا', 'اله', 'لا'), iid  # never cut «لا إله إلا الله» short
            rows.append(f'<tr><td><a href="#d{iid}">{E(first)}</a></td><td>{times(rep)}</td></tr>')
    return f'<div class="tw"><table><thead><tr><th>الذكر</th><th>العدد</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def directory(slug):
    """Plain links to every other page of the site, grouped by when it is said. On every page except the home page
    (which has the same list as tiles), so any page is one tap from any other."""
    nm, prefix = names(), '../'
    groups = [('الصباح والمساء والمسبحة', ['azkar-alsabah', 'azkar-almasaa', 'sebha'])] + GROUPS
    groups = [(t, [s for s in slugs if s != slug]) for t, slugs in groups]
    return '<nav class="dir" aria-label="كل الصفحات"><h2>كل الأذكار والأدعية</h2>' + ''.join(f'<h3>{E(t)}</h3><ul class="links">' + ''.join(f'<li><a href="{prefix}{s}/">{E(nm[s])}</a></li>' for s in slugs) + '</ul>'
                   for t, slugs in groups) + '</nav>'


TOOLS = (f'<span class="fs" role="group" aria-label="حجم الخط"><button type="button" class="fs-dn" aria-label="صغّر الخط">أ−</button>'
         f'<button type="button" class="fs-up" aria-label="كبّر الخط">أ+</button></span><button type="button" class="reset">ابدأ من جديد</button>')
BEAD = '<button type="button" class="fab" hidden aria-label="المسبحة: عدّ الذكر الحالي"><b></b><span>سبّح</span></button>'
OFFLINE = '<p class="src off" hidden>✓ حُفظت الصفحات في متصفحك، وتفتح الآن بدون نت.</p>'


def quick(slug):
    """One tap from the top of the morning and evening pages: large text, the counts, the other page."""
    here, other, word = ('الصباح', 'azkar-almasaa', 'المساء') if slug == 'azkar-alsabah' else ('المساء', 'azkar-alsabah', 'الصباح')
    return (f'<p class="row quick"><button type="button" class="btn ghost big" aria-pressed="false">خط كبير</button>'
            f'<a class="btn ghost" href="#counts">أذكار {here} بالعدد</a><a class="btn ghost" href="../{other}/">أذكار {word}</a></p>')


def how_to(slug, items):
    """What the morning and evening pages do. Every line here is tested (text size, counter, sebha, offline)."""
    other, word = ('azkar-almasaa', 'المساء') if slug == 'azkar-alsabah' else ('azkar-alsabah', 'الصباح')
    here = 'الصباح' if slug == 'azkar-alsabah' else 'المساء'
    left = ('ذكر «أعوذ بكلمات الله التامات» يُقال في المساء كما في الكتاب، فتجده في' if slug == 'azkar-alsabah'
            else 'في الباب نفسه ثلاثة أذكار تُقال في الصباح كما في الكتاب، فتجدها في')
    return f'''<p class="src">{left} <a href="../{other}/">أذكار {word}</a>.</p>
<h2 id="counts">أذكار {here} بالعدد</h2>
<p>في الصفحة {count_adhkar(len(items))}. هذه التي تُقال أكثر من مرة، والباقي مرة واحدة:</p>
{counts_table(items)}
<h2>العداد والمسبحة والخط الكبير وبدون نت</h2>
<ul class="how"><li><b>العداد:</b> اضغط على الذكر فينقص العدد الباقي، وعند تمامه تنتقل الصفحة إلى الذكر التالي. يُحفظ تقدمك على جهازك حتى نهاية اليوم.</li>
<li><b>المسبحة:</b> الزر المستدير أسفل الشاشة يعدّ الذكر الحالي، فلا تحتاج إلى البحث عنه بإصبعك. وللتسبيح الحر افتح <a href="../sebha/">المسبحة الإلكترونية</a>.</li>
<li><b>خط كبير:</b> زر «خط كبير» أعلى الصفحة يكبّر النص بلمسة، وزر «أ+» يكبّره درجة درجة حتى الضعف تقريبًا. يتذكر الموقع اختيارك في كل الصفحات.</li>
<li><b>بدون نت:</b> افتح الموقع مرة واحدة وأنت متصل، فيحفظ متصفحك كل صفحاته، ثم تفتحها من الرابط نفسه دون إنترنت. إن مسحت بيانات المتصفح فافتحها مرة أخرى وأنت متصل.</li></ul>'''


def dhikr_li(n, iid, main, note_html, rep, above=''):
    return f'''<li class="dhikr" id="d{iid}" data-id="{n}-{iid}" data-n="{rep}">
<button type="button" class="tap" aria-label="عدّ هذا الذكر">
{above}<span class="t">{E(main)}</span>{note_html}
<span class="cnt"><span class="left">{times(rep)}</span></span>
</button></li>'''


def guide_items(n):
    """A guide chapter's items, whole text, with the count the book's text gives."""
    book, items = chapter(n)
    out = []
    for iid, text, rep in items:
        if iid in SKIP:
            continue
        if iid in REPEAT_FROM_TEXT:
            rep, says = REPEAT_FROM_TEXT[iid]
            assert says in re.sub(r'[ً-ْ]', '', text), iid  # compared without harakat
        out.append((iid, text, rep))
    return book, out


def mid_card(campaign, slug):
    return app_card(campaign, slug).replace('<aside', '<li class="mid"><aside', 1).replace('</aside>', '</aside></li>')


def webpage_ld(slug, h1):
    return {'@context': 'https://schema.org', '@type': 'WebPage', 'name': h1, 'inLanguage': 'ar', 'url': BASE + slug + '/',
            'isPartOf': {'@type': 'WebSite', 'name': 'أذكار المسلم | نبض الذكر', 'url': BASE}}


def app_card(campaign, where):
    return f'''<aside class="app" aria-label="تطبيق نبض الذكر">
<img src="{'../' if where else ''}icon.png" alt="" width="56" height="56">
<div><b>نبض الذكر في جيبك</b><p>مسبحة تعدّ دون إنترنت، وأذكار يومك في مكان واحد، وانضم لحلقات ذكر مع العائلة والأصحاب.</p>
<div class="row"><a class="btn" href="{E(PLAY + campaign)}">Google Play</a><a class="btn ghost" href="{APPLE}">App Store</a></div></div>
</aside>'''


def store_click(store, placement):
    """GA event on a store tap (APP_BANNER_RULES.md); the link still opens the store if GA is blocked."""
    return f'''onclick="window.gtag&amp;&amp;gtag('event','store_click',{{store:'{store}',placement:'{placement}'}})"'''


def app_bar(depth):
    """The slim app bar at the very top of every page, above the header (owner, 2026-12-13).
    Both stores are live (checked 2026-12-13: App Store id6763749238 and Play com.idealai.dhikr answer 200)."""
    return (f'<aside class="appbar" aria-label="تطبيق نبض الذكر"><img src="{depth}icon.png" alt="" width="24" height="24">'
            f'<span>حمّل التطبيق مجاناً</span><span class="appbar-st">'
            f'<a href="{E(PLAY + "top-bar")}" {store_click("android", "top_bar")}>Google Play</a>'
            f'<a href="{APPLE}" {store_click("ios", "top_bar")}>App Store</a></span></aside>')


def hero_cta():
    """On the home page the app is the first call to action."""
    return (f'<p class="row hero-app"><a class="btn" href="{E(PLAY + "home-hero")}" {store_click("android", "home_hero")}>حمّل نبض الذكر من Google Play</a>'
            f'<a class="btn ghost" href="{APPLE}" {store_click("ios", "home_hero")}>App Store</a></p>')


def asset_v(name):
    """Short content hash, so a changed script or stylesheet is never mixed with an old page."""
    return hashlib.sha256((ROOT / name).read_bytes().replace(b'\r\n', b'\n')).hexdigest()[:8]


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
<link rel="stylesheet" crossorigin href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=IBM+Plex+Sans+Arabic:wght@400;600&display=swap">
<link rel="stylesheet" href="{depth}style.css?v={asset_v('style.css')}">
<script>try{{document.documentElement.style.setProperty('--fs',[1,1.2,1.45,1.75,2.1][+localStorage.getItem('adhkar:fs')||0]||1)}}catch(e){{}}</script>
{ldj}
{GA_TAG}
</head>
<body>
{app_bar(depth)}
<header class="top"><a class="brand" href="{depth}">نبض الذكر</a><nav aria-label="الأقسام">{nav}</nav></header>
<main>
{body}
{app_card(campaign, slug)}
</main>
<footer>
<p>النصوص منقولة كما هي من كتاب «حصن المسلم» للشيخ سعيد بن علي القحطاني، عن موقع <a href="https://www.hisnmuslim.com/">hisnmuslim.com</a>.</p>
<p>لا إعلانات ولا تسجيل. يُحفظ تقدمك في متصفحك فقط.</p>
<p>نستخدم Google Analytics لعدّ الزيارات: الصفحات التي تُفتح، والبلد على وجه التقريب، ونوع الجهاز. لا نعرض إعلانات ولا نبيع أي بيانات. في الاتحاد الأوروبي والمملكة المتحدة وسويسرا يعمل دون ملفات تعريف ارتباط تحليلية.</p>
<p lang="en" dir="ltr">We use Google Analytics to count visits: which pages are viewed, the rough country and the type of device. We don't run ads or sell data. In the EU, UK and Switzerland it runs without analytics cookies.</p>
<p>© 2026 Ideal AI · <a href="https://nalhamzy.github.io/nabdquran-web/">نور القرآن</a></p>
</footer>
<script src="{depth}app.js?v={asset_v('app.js')}" defer></script>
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
        book, items = chapter(n)[0], page_items(slug, n)
        both = slug in ('azkar-alsabah', 'azkar-almasaa')
        cards = []
        for i, (iid, main, above, below, rep) in enumerate(items):
            above_html = ''.join(f'<span class="note hl">{E(nt)}</span>' for nt in above)
            note_html = ''.join(f'<span class="note">{E(nt)}</span>' for nt in below)
            cards.append(dhikr_li(n, iid, main, note_html, rep, above_html))
            if i == 2:
                cards.append(mid_card(campaign, slug))
        body = f'''<h1>{E(h1)}</h1>
<p class="lead">{E(intro)}</p>
{quick(slug) if both else ''}
{OFFLINE}
<div class="bar"><span class="prog" aria-live="polite"><span class="done">0</span> من {len(items)}</span>{TOOLS}</div>
<ol class="list">{''.join(cards)}</ol>
<p class="src">المصدر: حصن المسلم، باب «{E(book)}».</p>
{how_to(slug, items) if both else ''}
{related(slug)}
{directory(slug)}
{BEAD}'''
        urls.append(page(slug, title, desc, body, campaign, webpage_ld(slug, h1)))

    for slug, chapters, h1, title, desc, intro, campaign in GUIDES:
        books, sections, total, mid = [], [], 0, False
        size = sum(len(guide_items(n)[1]) for n in chapters)
        for n in chapters:
            book, items = guide_items(n)
            books.append(book)
            cards = []
            for iid, text, rep in items:
                ref = f'<span class="note ref">{E(SOURCES[iid])}</span>' if iid in SOURCES else ''
                cards.append(dhikr_li(n, iid, text, ref, rep))
                total += 1
                # One app card in the middle, after the third item, when more items follow.
                if len(chapters) == 1 and total == 3 and size > 3:
                    cards.append(mid_card(campaign, slug))
            head = f'<h2>{E(book)}</h2>\n' if len(chapters) > 1 else ''
            skipped = ''.join(f'<p class="src">{E(SKIP[i])}</p>' for i, *_ in chapter(n)[1] if i in SKIP)
            sections.append(f'{head}<ol class="list">{"".join(cards)}</ol>{skipped}')
            if len(chapters) > 1 and not mid and total >= 3 and total < size:
                sections.append(app_card(campaign, slug))
                mid = True
        src = f'باب «{E(books[0])}»' if len(books) == 1 else 'الأبواب: ' + '، '.join(f'«{E(b)}»' for b in books)
        body = f'''<h1>{E(h1)}</h1>
<p class="lead">{E(intro)}</p>
<div class="bar"><span class="prog" aria-live="polite"><span class="done">0</span> من {total}</span>{TOOLS}</div>
{chr(10).join(sections)}
<p class="src">المصدر: حصن المسلم، {src}.</p>
{related(slug)}
{directory(slug)}'''
        urls.append(page(slug, title, desc, body, campaign, webpage_ld(slug, h1)))

    beads = ''.join(f'<button type="button" class="pick" data-t="{E(t)}">{E(t)}</button>' for t in TASBIH)
    body = f'''<h1>مسبحة إلكترونية</h1>
<p class="lead">اختر الذكر، واضغط على الدائرة لتعدّ. يمكنك ضبط الهدف، ويهتز الجوال عند بلوغه إن كان يدعم ذلك.</p>
<div class="picks">{beads}</div>
<div class="sebha"><p id="s-text" class="t">سُبْحَانَ اللَّهِ</p>
<button type="button" id="s-tap" class="bead" aria-label="سبّح"><span id="s-count">0</span></button>
<div class="row"><label>الهدف <select id="s-goal"><option>33</option><option selected>100</option><option>1000</option></select></label>
<button type="button" id="s-reset" class="btn ghost">تصفير</button></div>
<p id="s-total" class="src"></p></div>
{related('sebha')}
{directory('sebha')}'''
    urls.append(page('sebha', 'مسبحة إلكترونية أونلاين: عداد التسبيح | نبض الذكر',
                     'مسبحة إلكترونية مجانية في المتصفح: عداد تسبيح واستغفار مع هدف واهتزاز. بلا إعلانات وبلا تسجيل.', body, 'sebha'))

    size = {s: len(page_items(s, n)) for s, n, *_ in PAGES}
    size.update({s: sum(len(guide_items(n)[1]) for n in ch) for s, ch, *_ in GUIDES})
    nm = names()
    tile = lambda s: f'<li><a href="{s}/"><b>{E(nm[s])}</b><span>{count_adhkar(size[s])}</span></a></li>'
    page_slugs = [s for s, *_ in PAGES]
    tiles = ''.join(tile(s) for s in page_slugs)
    guide_tiles = ''.join(f'<h3>{E(t)}</h3>\n<ul class="tiles">{"".join(tile(s) for s in slugs if s not in page_slugs)}</ul>\n' for t, slugs in GROUPS)
    body = f'''<h1>أذكار الصباح والمساء مكتوبة كاملة مع عداد ومسبحة، بدون نت</h1>
<p class="lead">أذكار الصباح والمساء والنوم وبعد الصلاة، وأدعية اليوم، مكتوبة كاملة بالتشكيل من حصن المسلم. اضغط لتعدّ، وكبّر الخط، واقرأها دون إنترنت بعد أول زيارة.</p>
{OFFLINE}
<ul class="tiles">{tiles}<li><a href="sebha/"><b>مسبحة إلكترونية</b><span>عداد تسبيح واستغفار</span></a></li></ul>
{hero_cta()}
<h2>كيف تقرأ الأذكار هنا بدون نت؟</h2>
<ol class="how"><li>افتح الموقع مرة واحدة وأنت متصل بالإنترنت. يحفظ متصفحك كل الصفحات، وتظهر لك عبارة «حُفظت الصفحات».</li>
<li>بعدها افتح <a href="azkar-alsabah/">أذكار الصباح</a> أو <a href="azkar-almasaa/">أذكار المساء</a> من الرابط نفسه دون إنترنت، ومعها العداد و<a href="sebha/">المسبحة</a>.</li>
<li>كبّر الخط بزر «أ+» أعلى القائمة، ويبقى اختيارك محفوظًا.</li></ol>
<h2>أدعية من حصن المسلم</h2>
{guide_tiles}'''
    urls.insert(0, page('', 'أذكار الصباح والمساء مكتوبة كاملة بالمسبحة بدون نت',
                        'أذكار الصباح والمساء مكتوبة كاملة بالتشكيل من حصن المسلم، مع عداد ومسبحة وخط كبير، وتعمل بدون نت بعد أول زيارة. ومعها أذكار النوم والصلاة وأدعية اليوم.',
                        body, 'home', {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'أذكار المسلم | نبض الذكر', 'url': BASE, 'inLanguage': 'ar'}))
    (OUT / 'CNAME').write_text('adhkar.idealailabs.com\n', encoding='utf-8', newline='\n')  # GitHub Pages custom address: without it the site goes down
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n', encoding='utf-8', newline='\n')
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + ''.join(f'<url><loc>{u}</loc>{lastmod(u)}</url>\n' for u in urls) + '</urlset>\n', encoding='utf-8', newline='\n')
    service_worker(urls)
    return urls


def lastmod(url):
    d = LASTMOD.get(url[len(BASE):].strip('/'))
    return f'<lastmod>{d}</lastmod>' if d else ''


def service_worker(urls):
    """docs/sw.js: keeps every page and its assets for offline use. The cache name is a hash of them all."""
    files = ['./' + u[len(BASE):] for u in urls] + [f'./{n}?v={asset_v(n)}' for n in ('style.css', 'app.js')] + ['./icon.png']
    h = hashlib.sha256()
    for f in files:
        p = OUT / f.split('?')[0]
        h.update(f.encode() + (p / 'index.html' if p.is_dir() else p).read_bytes())
    sw = (ROOT / 'sw.js').read_text(encoding='utf-8')
    assert sw.count('__VERSION__') == 1 and sw.count('__FILES__') == 1
    (OUT / 'sw.js').write_text(sw.replace('__VERSION__', h.hexdigest()[:12]).replace('__FILES__', json.dumps(files)), encoding='utf-8', newline='\n')


def check(urls):
    from collections import Counter
    total = 0
    for n in (27, 28, 25, 1):
        for iid, text, rep in chapter(n)[1]:
            main, notes = split_notes(text)
            assert main and rep >= 1, iid
            # Nothing of the book's text may be lost by the split.
            assert Counter(re.sub(r'\s+', '', main + ''.join(notes))) == Counter(re.sub(r'[\s\[\]]+', '', text)), iid
            total += 1
    plain = lambda t: re.sub(r'[\u064b-\u0652]', '', t)
    raw27 = {iid: text for iid, text, _ in chapter(27)[1]}
    assert all('إذا أصبح' in plain(raw27[i]) for i in MORNING_ONLY) and all('إذا أمسى' in plain(raw27[i]) for i in EVENING_ONLY)
    assert all(says in plain(raw27[i]) for i, (_, says) in PAGE_REPEAT.items())
    # Muslim's evening text is the book's item 77, letter for letter, once the book's own evening words are put in.
    want77 = bare(split_notes(raw27[77])[0])
    for a, b in (('اصبحنا واصبح', 'امسينا وامسي'), ('هذا اليوم', 'هذه الليلة'), ('ما بعده', 'ما بعدها')):
        assert a in want77
        want77 = want77.replace(a, b)
    squash = lambda t: bare(t).replace(' ', '')
    assert squash(muslim_evening()) == squash(want77), (bare(muslim_evening()), want77)
    for slug, n, *_ in PAGES:
        t = (OUT / slug / 'index.html').read_text(encoding='utf-8')
        shown = {m[0]: html.unescape(m[1]) for m in re.findall(r'data-id="\d+-(\d+)".*?<span class="t">(.*?)</span>', t, re.S)}
        raw = {str(iid): text for iid, text, _ in chapter(n)[1]}
        left_out = {'azkar-almasaa': MORNING_ONLY, 'azkar-alsabah': EVENING_ONLY}.get(slug, ())
        assert shown.keys() == raw.keys() - {str(i) for i in left_out}, slug
        for k, v in shown.items():
            # What is shown is a whole piece of the book's own string (or Muslim 2723, proved above).
            assert v in re.sub(r'\s*\[[^\]]+\]', '', raw[k]) or v in raw[k] or (slug, k) == ('azkar-almasaa', '77'), (slug, k)
        if slug == 'azkar-almasaa':
            assert all(bare(shown[k]).startswith(w) for k, w in (('77', 'امسينا وامسي'), ('78', 'اللهم بك امسينا'), ('89', 'امسينا وامسي')))
    every = [s for _, slugs in GROUPS for s in slugs] + ['azkar-alsabah', 'azkar-almasaa']
    assert sorted(every) == sorted(s for s, *_ in PAGES + GUIDES), 'GROUPS must name every page once'
    for p in [''] + every + ['sebha']:  # every page links to all the others
        t, up = (OUT / p / 'index.html').read_text(encoding='utf-8'), '../' if p else ''
        assert all(f'href="{up}{s}/"' in t for s in every + ['sebha'] if s != p), p
    for slug, chapters, *_ in GUIDES:
        t = (OUT / slug / 'index.html').read_text(encoding='utf-8')
        shown = {m[0]: html.unescape(m[1]) for m in re.findall(r'data-id="([\d-]+)"[^>]*>\s*<button[^>]*>\s*<span class="t">(.*?)</span>', t, re.S)}
        want = {f'{n}-{iid}': text for n in chapters for iid, text, _ in chapter(n)[1] if iid not in SKIP}
        assert shown.keys() == want.keys(), slug
        for k, text in want.items():
            # Shown whole: same string as the book's, and the same letters (Counter) as a second proof.
            assert shown[k] == text and Counter(shown[k]) == Counter(text), (slug, k)
            total += 1
    # Round-4 pages: every item carries its checked hadith source, shown once on the page.
    for slug, chapters, *_ in GUIDES:
        ids = [iid for n in chapters for iid, *_ in chapter(n)[1]]
        if any(i in SOURCES for i in ids):
            t = (OUT / slug / 'index.html').read_text(encoding='utf-8')
            for i in ids:
                assert (i in SOURCES) != (i in SKIP), (slug, i)
                if i in SOURCES:
                    assert E(SOURCES[i]) in t, (slug, i)
    sitemap = (OUT / 'sitemap.xml').read_text(encoding='utf-8')
    for u in urls:
        p = OUT / u[len(BASE):] / 'index.html'
        t = p.read_text(encoding='utf-8')
        assert t.count('<h1>') == 1 and 'hisnmuslim.com' in t and 'utm_campaign' in t, u
        assert t.count(GA_TAG) == 1 and t.count('googletagmanager.com/gtag/js') == 1, u
        assert t.count('class="appbar"') == 1 and '<body>\n<aside class="appbar"' in t and 'utm_campaign%3Dtop-bar' in t, u
        assert f'<link rel="canonical" href="{u}">' in t and f'<loc>{u}</loc>' in sitemap, u
        title = html.unescape(re.search(r'<title>(.*?)</title>', t).group(1))
        desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', t).group(1))
        assert len(title) <= 60 and len(desc) <= 155, (u, len(title), len(desc))
    assert 'google-site-verification' in (OUT / 'index.html').read_text(encoding='utf-8')
    return total


if __name__ == '__main__':
    made = build()
    print(len(made), 'pages,', check(made), 'adhkar checked against the source')

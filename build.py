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


def dhikr_li(n, iid, main, note_html, rep):
    return f'''<li class="dhikr" data-id="{n}-{iid}" data-n="{rep}">
<button type="button" class="tap" aria-label="عدّ هذا الذكر">
<span class="t">{E(main)}</span>{note_html}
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
            cards.append(dhikr_li(n, iid, main, note_html, rep))
            if i == 2:
                cards.append(mid_card(campaign, slug))
        body = f'''<h1>{E(h1)}</h1>
<p class="lead">{E(intro)}</p>
<div class="bar" aria-live="polite"><span class="done">0</span> من {len(items)} <button type="button" class="reset">ابدأ من جديد</button></div>
<ol class="list">{''.join(cards)}</ol>
<p class="src">المصدر: حصن المسلم، باب «{E(book)}».</p>
{related(slug)}'''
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
<div class="bar" aria-live="polite"><span class="done">0</span> من {total} <button type="button" class="reset">ابدأ من جديد</button></div>
{chr(10).join(sections)}
<p class="src">المصدر: حصن المسلم، {src}.</p>
{related(slug)}'''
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
{related('sebha')}'''
    urls.append(page('sebha', 'مسبحة إلكترونية أونلاين: عداد التسبيح | نبض الذكر',
                     'مسبحة إلكترونية مجانية في المتصفح: عداد تسبيح واستغفار مع هدف واهتزاز. بلا إعلانات وبلا تسجيل.', body, 'sebha'))

    tiles = ''.join(f'<li><a href="{s}/"><b>{E(h)}</b><span>{count_adhkar(len(chapter(n)[1]))}</span></a></li>' for s, n, h, *_ in PAGES)
    guide_tiles = ''.join(f'<li><a href="{s}/"><b>{E(h)}</b><span>{count_adhkar(sum(len(guide_items(n)[1]) for n in ch))}</span></a></li>'
                          for s, ch, h, *_ in GUIDES)
    body = f'''<h1>أذكار المسلم اليومية مع عداد</h1>
<p class="lead">أذكار الصباح والمساء والنوم وبعد الصلاة، وأدعية الاستخارة والسفر والمسجد والمطر وغيرها، مكتوبة كاملة من حصن المسلم، مع عداد لكل ذكر ومسبحة إلكترونية.</p>
{hero_cta()}
<ul class="tiles">{tiles}<li><a href="sebha/"><b>مسبحة إلكترونية</b><span>عداد تسبيح واستغفار</span></a></li></ul>
<h2>أدعية من حصن المسلم</h2>
<ul class="tiles">{guide_tiles}</ul>'''
    urls.insert(0, page('', 'أذكار الصباح والمساء والنوم مكتوبة مع عداد | نبض الذكر',
                        'أذكار المسلم اليومية وأدعيته مكتوبة كاملة من حصن المسلم: الصباح والمساء والنوم وبعد الصلاة، والاستخارة والسفر والمطر، مع عداد. بلا إعلانات.',
                        body, 'home', {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'أذكار المسلم | نبض الذكر', 'url': BASE, 'inLanguage': 'ar'}))
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + ''.join(f'<url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n', encoding='utf-8')
    return urls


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

# Adhkar pages (نبض الذكر)

Arabic morning, evening, sleep, after-prayer and waking adhkar with counters, an online sebha, and dua pages (istikhara, travel, mosque, distress, home, adhan, clothes, wudu, the sick, rain) built from whole Hisn al-Muslim chapters.
Pages work offline after the first visit (sw.js, filled in by build.py), with a text-size control and a floating sebha button on the five adhkar pages.
Texts unchanged from Hisn al-Muslim via hisnmuslim.com (data/*.json); the evening page shows the evening wording: the book's own where it is written out, and Sahih Muslim 2723 for «أمسينا وأمسى الملك لله» (data/muslim-2723.json). Build: `python -X utf8 build.py` -> docs/ (GitHub Pages).
Every page links to the Nabd Al-Dhikr app with Play campaign tags (utm_source=adhkar-site).

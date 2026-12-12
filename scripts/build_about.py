"""Build the bilingual About page (about.html) and the method page (how-heocr-is-built.html).

    python3 scripts/build_about.py           # write the four pages
    python3 scripts/build_about.py --check   # fail if a page differs from this script

The text is plain and factual. Figures are not typed here: the pages link to the pages that carry them.
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

import shell

e = html.escape
ROOT = Path(__file__).resolve().parents[1]
CONTACT = "heocrproject@gmail.com"
GITHUB = "https://github.com/HeOCR"
PYPI = "https://pypi.org/project/heocr/"

# Each section: (anchor, heading, paragraphs). Paragraphs are HTML: text is escaped where it is written.
T = {
    "en": {
        "about": {
            "title": "About HeOCR",
            "desc": "Why HeOCR exists, who builds it, how it is licensed, evaluated and funded, and how to reach us.",
            "lede": "HeOCR reads Hebrew text out of public documents and makes it free to use.",
            "sections": [
                ("mission", "Mission", [
                    "Much of what is public in Hebrew, such as laws, official publications, archives, old books and forms, is published as images or "
                    "scanned PDFs. Its text cannot be searched, quoted, read aloud or analysed. HeOCR turns those pages into text, on the user's own computer.",
                    "We treat this as public language infrastructure. The reader, the models, the training data we may share and the evaluation are open, "
                    "so anyone can use them, check them and build on them.",
                    "We work in the open. The sets we test on, how we score and the results, including where other systems do better, are all published.",
                ]),
                ("founder", "Who builds it", [
                    "HeOCR was founded by Shay Palachy Affek, who leads the project.",
                    "It is built by one person directing AI coding agents. The agents write most of the code, run the experiments and prepare the "
                    "releases. A person makes the decisions on data sources, rights, evaluation and what is released.",
                ]),
                ("licences", "Licences", [
                    "Code and model weights: Apache-2.0.",
                    "Data: each dataset carries its own licence: CC0 1.0 for what HeOCR made itself, and CC BY 4.0 or CC BY-SA 4.0 where the source requires it. "
                    "Datasets under different licences are released separately and are not mixed. Rights and permitted uses are stated with each release "
                    f'on the <a href="datasets.html">datasets page</a>.',
                    f'Takedown requests and rights questions: <a href="rights.html">Rights &amp; takedown</a>.',
                ]),
                ("evaluation", "How decisions and evaluation work", [
                    "Test sets are held out: their sources are never used for training, tuning or choosing a model, and their reference texts are sealed. "
                    "A set is registered before it is scored.",
                    "Results are published on every set that is shown, including those where another system does better than HeOCR. "
                    "A new release is not published if it is worse than the release before it on any reported kind of text.",
                    f'Anyone can submit a result on public sets to the <a href="open-leaderboard.html">open leaderboard</a>, with the same scorer we use. '
                    f'How the sets are built and scored: <a href="methodology.html">benchmark methodology</a> and '
                    f'<a href="how-heocr-is-built.html">how HeOCR is built</a>.',
                ]),
                ("users", "Who uses it", [
                    "A public-interest group analysing government tenders, testing HeOCR on its own documents.",
                    "A project reviewing welfare-inspection reports, testing HeOCR on its own documents.",
                ]),
                ("funding", "Funding", [
                    "HeOCR is self-funded so far. It has no outside funding.",
                ]),
                ("contact", "Contact", [
                    f'Email: <a href="mailto:{CONTACT}">{CONTACT}</a>. Code and issues: <a href="{GITHUB}">github.com/HeOCR</a>.',
                ]),
            ],
        },
        "built": {
            "title": "How HeOCR is built",
            "desc": "The method behind HeOCR: aligned public-domain scans, rendered text, handwriting contributions, held-out evaluation and local packaging.",
            "lede": "The method behind HeOCR. Little of it is specific to Hebrew: another language with public-domain scans and existing transcriptions could reuse it.",
            "sections": [
                ("aligned-scans", "Public-domain scans aligned to existing transcriptions", [
                    "Volunteer projects have already typed out many public-domain books, and libraries have scanned the printed editions. "
                    "We pair the two: we find each printed line on a scanned page and match it to the line in the transcription. Pairs that do not "
                    "match closely are dropped. The result is real printed lines with their text, without anyone typing them again.",
                    "An example: scanned lines from Ahad Ha'am's 1903 edition, matched to the transcriptions of Project Ben-Yehuda. "
                    f'It is released as a dataset on the <a href="datasets.html">datasets page</a>.',
                ]),
                ("rendering", "Rendered text", [
                    "Real lines do not cover every font, layout and kind of damage. We also render Hebrew text in many fonts and layouts and "
                    "degrade it the way scanning, printing and photographing do. Rendered material is used for training and development only, "
                    "never to measure performance.",
                ]),
                ("handwriting", "Handwriting contributions", [
                    f'Handwriting comes from people. Anyone can print a sheet, copy the printed Hebrew text by hand, photograph or scan it and upload it '
                    f'(<a href="help.html">I want to help!</a>). The sheets carry a code and no personal details.',
                ]),
                ("evaluation", "Held-out evaluation", [
                    "Every source goes either to training or to testing, never both. Test sets are real documents: office documents, photographs, "
                    "official publications, old books, literature and handwriting. They are registered before scoring.",
                    "On each set HeOCR is compared with 12 to 14 other systems, open and commercial, run on the same images. Every figure is shown with "
                    f'its confidence interval. See the <a href="benchmarks.html">benchmarks</a> and the '
                    f'<a href="methodology.html">methodology</a>.',
                    f"Other teams' public benchmarks are run too, and an <a href=\"open-leaderboard.html\">open leaderboard</a> takes outside results "
                    "on public sets with a public scorer.",
                ]),
                ("packaging", "Local packaging", [
                    "Reading happens on the user's own device, and documents never leave it. The same reader ships as a Python package "
                    f'(<a href="{PYPI}"><bdi dir="ltr">pip install heocr</bdi></a>), as desktop apps for macOS and Windows, and as an Android app. '
                    f'An iPhone app is in preparation. See <a href="download.html">Download</a>.',
                ]),
                ("people-and-agents", "People and agents", [
                    "HeOCR is built by one person directing AI coding agents. The agents write most of the code, run the experiments and prepare the "
                    "releases. A person makes the decisions on data sources, rights, evaluation and what is released.",
                ]),
            ],
        },
        "back": "About HeOCR",
        "more": "How HeOCR is built",
    },
    "he": {
        "about": {
            "title": "אודות HeOCR",
            "desc": "למה HeOCR קיים, מי בונה אותו, איך הוא מורשה, נבדק וממומן, ואיך יוצרים קשר.",
            "lede": "HeOCR מוציא טקסט עברי ממסמכים ציבוריים ומאפשר להשתמש בו בחופשיות.",
            "sections": [
                ("mission", "המטרה", [
                    "חלק גדול ממה שפומבי בעברית, כמו חוקים, פרסומים רשמיים, ארכיונים, ספרים ישנים וטפסים, מתפרסם כתמונות או כקובצי PDF סרוקים. "
                    "את הטקסט שבהם אי אפשר לחפש, לצטט, להקריא או לנתח. HeOCR הופך את העמודים האלה לטקסט, במחשב של המשתמש עצמו.",
                    "אנחנו רואים בזה תשתית ציבורית לשפה. הכלי, המודלים, נתוני האימון שמותר לנו לשתף וההערכה פתוחים, "
                    "כדי שכל אחד יוכל להשתמש בהם, לבדוק אותם ולבנות עליהם.",
                    "אנחנו עובדים בשקיפות. הקבוצות שעליהן אנחנו בודקים, אופן החישוב והתוצאות מתפרסמות, גם כשמערכות אחרות טובות יותר.",
                ]),
                ("founder", "מי בונה אותו", [
                    "את HeOCR ייסד שי פלצ'י אפק, שמוביל את הפרויקט.",
                    "הוא נבנה בידי אדם אחד שמכוון סוכני קוד של בינה מלאכותית. הסוכנים כותבים את רוב הקוד, מריצים את הניסויים ומכינים את הגרסאות. "
                    "את ההחלטות על מקורות הנתונים, הזכויות, ההערכה ומה מתפרסם מקבל אדם.",
                ]),
                ("licences", "רישיונות", [
                    "קוד ומשקלי מודלים: Apache-2.0.",
                    "נתונים: לכל מאגר רישיון משלו: CC0 1.0 למה ש־HeOCR יצר בעצמו, ו־CC BY 4.0 או CC BY-SA 4.0 כשהמקור מחייב זאת. "
                    "מאגרים ברישיונות שונים מתפרסמים בנפרד ואינם מעורבבים. הזכויות ותנאי השימוש מפורטים לצד כל גרסה "
                    f'ב<a href="datasets.html">עמוד מאגרי הנתונים</a>.',
                    f'בקשות הסרה ושאלות על זכויות: <a href="rights.html">זכויות והסרה</a>.',
                ]),
                ("evaluation", "איך מתקבלות החלטות ואיך נעשית ההערכה", [
                    "קבוצות המבחן מוחזקות בצד: המקורות שלהן לעולם אינם משמשים לאימון, לכוונון או לבחירת מודל, וטקסטי הייחוס שלהן חתומים. "
                    "כל קבוצה נרשמת לפני שהיא נבדקת.",
                    "התוצאות מתפרסמות על כל קבוצה שמוצגת, גם כשמערכת אחרת טובה מ־HeOCR. "
                    "גרסה חדשה לא מתפרסמת אם היא גרועה מהגרסה שלפניה בסוג טקסט כלשהו שעליו אנחנו מדווחים.",
                    f'כל אחד יכול להגיש תוצאה על קבוצות פומביות ל<a href="open-leaderboard.html">טבלת הדירוג הפתוחה</a>, עם אותו כלי חישוב שבו אנחנו משתמשים. '
                    f'איך הקבוצות נבנות ונבדקות: <a href="methodology.html">שיטת המבחנים</a> ו'
                    f'<a href="how-heocr-is-built.html">איך HeOCR נבנה</a>.',
                ]),
                ("users", "מי משתמש בו", [
                    "קבוצה למען האינטרס הציבורי שמנתחת מכרזים ממשלתיים, ובודקת את HeOCR על המסמכים שלה.",
                    "פרויקט שבוחן דוחות פיקוח על מסגרות רווחה, ובודק את HeOCR על המסמכים שלו.",
                ]),
                ("funding", "מימון", [
                    "עד עכשיו HeOCR ממומן מכיס עצמי. אין לו מימון חיצוני.",
                ]),
                ("contact", "יצירת קשר", [
                    f'דוא"ל: <a href="mailto:{CONTACT}"><bdi dir="ltr">{CONTACT}</bdi></a>. קוד ודיווח על תקלות: <a href="{GITHUB}"><bdi dir="ltr">github.com/HeOCR</bdi></a>.',
                ]),
            ],
        },
        "built": {
            "title": "איך HeOCR נבנה",
            "desc": "השיטה שמאחורי HeOCR: סריקות בנחלת הכלל מותאמות לתעתיקים, טקסט מעובד, תרומות כתב יד, הערכה על קבוצות מוחזקות בצד ואריזה מקומית.",
            "lede": "השיטה שמאחורי HeOCR. רובה אינו ייחודי לעברית: שפה אחרת שיש לה סריקות בנחלת הכלל ותעתיקים קיימים יכולה להשתמש בה.",
            "sections": [
                ("aligned-scans", "סריקות בנחלת הכלל שמותאמות לתעתיקים קיימים", [
                    "מיזמי מתנדבים כבר הקלידו ספרים רבים שבנחלת הכלל, וספריות סרקו את המהדורות המודפסות. "
                    "אנחנו מצמידים את השניים: מוצאים כל שורה מודפסת בעמוד הסרוק ומתאימים לה את השורה בתעתיק. זוגות שאינם תואמים מספיק "
                    "נפסלים. התוצאה היא שורות מודפסות אמיתיות עם הטקסט שלהן, בלי שמישהו יקליד אותן מחדש.",
                    "לדוגמה: שורות סרוקות מהמהדורה של אחד העם משנת 1903, מותאמות לתעתיקים של פרויקט בן־יהודה. "
                    f'הן מתפרסמות כמאגר ב<a href="datasets.html">עמוד מאגרי הנתונים</a>.',
                ]),
                ("rendering", "טקסט מעובד", [
                    "שורות אמיתיות אינן מכסות כל גופן, פריסה וסוג של פגם. לכן אנחנו גם מעבדים טקסט עברי בגופנים ובפריסות רבים, "
                    "ופוגמים בו כמו שסריקה, הדפסה וצילום פוגמים. חומר מעובד משמש לאימון ולפיתוח בלבד, "
                    "ולעולם לא למדידת ביצועים.",
                ]),
                ("handwriting", "תרומות כתב יד", [
                    f'כתב יד מגיע מאנשים. כל אחד יכול להדפיס דף, להעתיק ביד את הטקסט העברי המודפס, לצלם או לסרוק אותו ולהעלות אותו '
                    f'(<a href="help.html">אני רוצה לעזור!</a>). על הדפים מודפס קוד, בלי פרטים אישיים.',
                ]),
                ("evaluation", "הערכה על קבוצות מוחזקות בצד", [
                    "כל מקור משויך לאימון או למבחן, לעולם לא לשניהם. קבוצות המבחן הן מסמכים אמיתיים: מסמכי משרד, צילומים, "
                    "פרסומים רשמיים, ספרים ישנים, ספרות וכתב יד. הן נרשמות לפני הבדיקה.",
                    "בכל קבוצה HeOCR מושווה ל־12 עד 14 מערכות אחרות, פתוחות ומסחריות, שרצות על אותן תמונות. כל נתון מוצג עם "
                    f'רווח הסמך שלו. ראו את <a href="benchmarks.html">מדדי הביצועים</a> ואת '
                    f'<a href="methodology.html">שיטת המבחנים</a>.',
                    f'אנחנו מריצים גם מבחנים פומביים של צוותים אחרים, ו<a href="open-leaderboard.html">טבלת הדירוג הפתוחה</a> מקבלת תוצאות מבחוץ '
                    "על קבוצות פומביות, עם כלי חישוב פומבי.",
                ]),
                ("packaging", "אריזה מקומית", [
                    f'הקריאה מתבצעת במכשיר של המשתמש, והמסמכים לא יוצאים ממנו. אותו כלי מופץ כחבילת Python '
                    f'(<a href="{PYPI}"><bdi dir="ltr">pip install heocr</bdi></a>), כאפליקציות למחשב ל־macOS ול־Windows, וכאפליקציה לאנדרואיד. '
                    f'אפליקציה לאייפון בהכנה. ראו <a href="download.html">הורדה</a>.',
                ]),
                ("people-and-agents", "אנשים וסוכנים", [
                    "HeOCR נבנה בידי אדם אחד שמכוון סוכני קוד של בינה מלאכותית. הסוכנים כותבים את רוב הקוד, מריצים את הניסויים ומכינים את הגרסאות. "
                    "את ההחלטות על מקורות הנתונים, הזכויות, ההערכה ומה מתפרסם מקבל אדם.",
                ]),
            ],
        },
        "back": "אודות HeOCR",
        "more": "איך HeOCR נבנה",
    },
}

PAGES = (("about", "about", "about.html"), ("built", "how_built", "how-heocr-is-built.html"))


def page(lang: str, which: str) -> str:
    t = T[lang]
    p = t[which]
    key = dict((w, k) for w, k, _ in PAGES)[which]
    sections = "".join(f'<section id="{anchor}"><h2>{e(heading)}</h2>' + "".join(f"<p>{para}</p>" for para in paragraphs) + "</section>\n"
                       for anchor, heading, paragraphs in p["sections"])
    link = (f'<p><a href="how-heocr-is-built.html">{e(t["more"])}</a></p>' if which == "about"
            else f'<p><a href="about.html">{e(t["back"])}</a></p>')
    return "".join([shell.head(lang, e(p["title"]), e(p["desc"]), key), shell.header(lang, key),
                    shell.page_head(e(p["title"]), f'<p class="lede">{e(p["lede"])}</p>'),
                    '<main id="main" class="wrap doc">\n', sections, link, "</main>\n",
                    shell.footer(['<p><a href="./">HeOCR</a></p>'], lang), shell.tail(lang)])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang in shell.LANGS:
        for which, _, name in PAGES:
            path = ROOT / shell.LANG_DIR[lang] / name
            s = page(lang, which)
            if a.check:
                if not path.exists() or path.read_text(encoding="utf-8") != s:
                    stale.append(str(path.relative_to(ROOT)))
            else:
                path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_about.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

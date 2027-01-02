"""Build the Hebrew volunteer guide: a first typing from scans with HeOCR Proofreader, and checking a typed file."""

from __future__ import annotations

import argparse
from html import escape as e
import json
from pathlib import Path
import re
import struct

import cta
import shell
from build_proofreader import ASSETS, COPY, ROOT, items

PAGE = "proofreader-guide"
SHOTS = ASSETS / "guide"
HELP = ASSETS / "help.json"  # a copy of the help inside the app, taken with --sync-help
TITLE = "מסריקה לקובץ Word: מדריך למתנדבים"
INTRO = ("יש לכם סריקה של ספר, ואתם רוצים להפוך אותה לקובץ Word. ‏HeOCR Proofreader קוראת את הסריקה וכותבת טיוטה, "
         "ואתם מתקנים אותה לפי הדפוס. אם אתם יודעים לפתוח קובץ Word ולשלוח מייל, אתם יודעים כל מה שצריך.")

# (id, heading, paragraphs before the list, list, paragraphs after it, picture, its caption)
STEPS = (
    ("install", "1. מתקינים", (), (
        "‏Windows: מורידים את הקובץ, לוחצים עליו פעמיים ועוברים עם „הבא” עד הסוף. פותחים את HeOCR Proofreader מתפריט „התחל”.",
        "‏Mac: מורידים את הקובץ, לוחצים עליו פעמיים וגוררים את HeOCR Proofreader לתיקייה „יישומים” (Applications). פותחים אותה משם.",
        "בפתיחה הראשונה מופיעה שאלה על תרומת עמודים. אפשר לבחור „לא עכשיו” ולהמשיך; הכול עובד גם בלי תרומה.",
     ), (), "first-start.webp", "החלון שמופיע בפתיחה הראשונה."),
    ("open", "2. פותחים את הסריקה", (), (
        "לוחצים על „פתיחת ספר” ובוחרים את קובץ ה־PDF של הסריקה. אם קיבלתם תמונות נפרדות, לוחצים על „פתיחת תיקיית תמונות”.",
        "מופיעות כמה שאלות על הספר. לא חייבים לענות. לוחצים על „המשך לעמוד”.",
     ), (), "library.webp", "המסך הראשון. מתחילים בכפתור הכחול."),
    ("read", "3. נותנים לתוכנה לקרוא", (
        "התוכנה קוראת את העמוד לבד. זה לוקח זמן, ובמחשב ישן יותר זמן. בינתיים אפשר לעיין בסריקה.",
        "כשהקריאה מסתיימת, הסריקה מופיעה משמאל והטקסט מימין. התוכנה ממשיכה לקרוא כמה עמודים קדימה בזמן שאתם עובדים.",
     ), (), (), "page.webp", "הסריקה משמאל, הטיוטה מימין. קו מתחת למילה אומר: כדאי לבדוק כאן."),
    ("correct", "4. מתקנים את המילים המסומנות", (), (
        "לוחצים על „המקום הראשון”. המילה מופיעה בגדול מתוך הסריקה, ולידה ההצעות.",
        "אם אחת ההצעות נכונה, לוחצים עליה. אם אף אחת לא נכונה, מקלידים את המילה כמו שהיא מודפסת ולוחצים על „שמירה, למקום הבא”.",
        "אם מה שכתוב כבר נכון, לוחצים על „נכון, למקום הבא”.",
        "בסוף קוראים את כל העמוד מול הסריקה, גם במקומות בלי סימון. לפעמים סימן פיסוק שגוי או שורה חסרה לא מסומנים. לתיקון לוחצים על המילה.",
        "לוחצים על „קראתי את העמוד” ועוברים לעמוד הבא.",
     ), ("כותבים את מה שמודפס, גם אם הכתיב נראה ישן או שגוי. טעיתם? לוחצים על חץ הביטול שלמעלה. הקלדתם תיקון ועוד לא שמרתם? התוכנה לא תעבור למילה אחרת עד שתלחצו Enter כדי לשמור או Esc כדי לבטל. מה ששמרתם נשאר, ואפשר לסגור את התוכנה ולהמשיך מחר מאותו מקום.",
        "אפשר לפתוח את המדריך הזה גם מתוך התוכנה: בתפריט שלוש הנקודות (…) בוחרים „עזרה וקיצורי מקשים”, ואז „מדריך עם תמונות”.",),
     "word.webp", "בסריקה מודפסות נקודתיים ובטיוטה יש נקודה. כאן ההצעה השנייה היא הנכונה."),
    ("export", "5. שומרים כקובץ Word", (), (
        "פותחים את תפריט שלוש הנקודות (…) ובוחרים „ייצוא המסמך”.",
        "לוחצים על „בחירת קובץ לשמירה”, בוחרים מקום שקל למצוא, למשל „מסמכים”, ושומרים.",
     ), ("החלון מראה כמה עמודים עוד לא סיימתם. אפשר לשמור גם באמצע העבודה, ולשמור שוב בסוף.",
         COPY["he"]["writer_note"]),
     "export.webp", "חלון השמירה. אפשר להשאיר את הבחירות כמו שהן."),
    ("send", "6. שולחים הלאה", (), (
        "לוחצים על „הצגה בתיקייה” כדי למצוא את הקובץ.",
        "פותחים אותו ב־Word ומציצים בו: ההתחלה, הסוף והערות השוליים.",
        "מצרפים אותו למייל כמו כל קובץ, ושולחים למי שביקש מכם את ההקלדה. התוכנה עצמה לא שולחת אותו לאף אחד.",
     ), (), "saved.webp", "הקובץ נשמר. „הצגה בתיקייה” פותחת את התיקייה שבה הוא נמצא."),
)
REVIEW = (
    ("כבר יש קובץ Word שמישהו הקליד מהסריקה? התוכנה יכולה להשוות אותו לדפוס ולסמן רק את המקומות שבהם הם שונים.",),
    (
        "במסך הראשון לוחצים על „בדיקת קובץ מוקלד”, או על „בדיקת קובץ מוקלד מול תיקיית תמונות”. בוחרים קודם את הסריקה, ואחריה את הקובץ המוקלד. מעבר עמוד בקובץ ה־Word מתחיל את התמונה הבאה.",
        "ממשיכים לעמוד ומחכים. הפעם התוכנה קוראת את כל הספר לפני שהיא מתחילה לסמן. שורה למעלה מראה כמה עמודים כבר נקראו, ואפשר לסגור ולחזור אחר כך. אם מספר העמודים בקובץ לא שווה למספר התמונות, השורה אומרת את זה. „לבדיקת ההתאמה” מראה איזה טקסט מונח על איזו תמונה, ואפשר להזיז אותו תמונה אחת קדימה או אחורה. אם אין בקובץ מעברי עמוד, התוכנה מחפשת בו את המילים שקראה מכל תמונה. כשלא בטוח איפה תמונה מתחילה, השורה אומרת באיזו תמונה מדובר. לוחצים על „בחירת ההתחלה” ואז על המילה הראשונה שמודפסת בה.",
        "עוברים על הסימונים כמו בצעד 4. ליד כל הצעה כתוב מאיפה היא באה: „המוקלד” הוא הקובץ שקיבלתם, ו„הדפוס (HeOCR)” הוא מה שהתוכנה קראה, וגם היא טועה לפעמים. מחליטים לפי הסריקה.",
        "בסוף בוחרים „ייצוא המסמך” מתפריט שלוש הנקודות. סוג הקובץ „הקובץ המוקלד, מתוקן” כבר נבחר. נשמרים שני קבצים: הקובץ המתוקן, ולצדו רשימת השינויים.",
    ),
    ("אם התוכנה טעתה באותו מקום שבו טעה המקליד, לא יהיה שם סימון. לכן כדאי לקרוא גם את שאר העמוד.",),
)
PRIVACY = (
    "כברירת מחדל, שום דבר לא יוצא מהמחשב. הסריקה, הטיוטה והתיקונים נשמרים אצלכם, בתיקיית „מסמכים”. יוצאים מהכלל רק הדברים האלה, ורק אם אתם בחרתם בהם:",
    (
        "‏Gemini או Claude: אם חיברתם את אחד מהם עם מפתח משלכם והפעלתם אותו בספר, תמונות של עמודים מהספר נשלחות ל־Google או ל־Anthropic, עם ההנחיות שכתבתם לספר. אם לא חיברתם, לא נשלח אליהן כלום.",
        "תרומה ל־HeOCR: עמוד נשלח אלינו רק אם הסכמתם לתרום, סימנתם שהספר בנחלת הכלל וסיימתם את העמוד. נשלחים תמונת העמוד, הטיוטה, הטקסט המתוקן, שם הספר אם כתבתם אותו, סוג הדפוס, יומן התיקונים שלכם בעמוד עם השעות, גרסת התוכנה, וקודים אקראיים שמקשרים בין העמודים ששלחתם. לא נשלחים השם שלכם או המייל. אפשר להפסיק בכל רגע ב„הגדרות”.",
        "עדכונים: אם ביקשתם לדעת על גרסה חדשה, התוכנה שואלת על כך את GitHub פעם ביום. לא נשלח דבר על הספרים שלכם.",
    ),
    "אם המחשב שלכם מגבה את „מסמכים” ל־iCloud או ל־OneDrive, גם הספרים יגובו שם. זו הגדרה של המחשב, לא של התוכנה.",
)


def sync_help(checkout: Path) -> None:
    """Copy the Hebrew help topics out of a checkout of heocr-proofreader, with the names of the buttons filled in."""
    window = checkout / "src" / "heocr_proofreader" / "window" / "ui"
    buttons = json.loads((window / "strings.json").read_text(encoding="utf-8"))["he"]

    def named(text: str) -> str:
        return re.sub(r"\{(\w+)\}", lambda match: buttons[match[1]], text)

    topics = [{"id": topic["id"], "title": topic["he"]["title"], "lead": named(topic["he"]["lead"]),
               "steps": [named(step) for step in topic["he"]["steps"]], "more": named(topic["he"]["more"])}
              for topic in json.loads((window / "help.json").read_text(encoding="utf-8"))]
    HELP.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def help_topics() -> str:
    topics = json.loads(HELP.read_text(encoding="utf-8"))
    return ('<section id="help"><h2>איך עושים את זה</h2>\n'
            "<p>אותם נושאים נמצאים גם בתוך התוכנה, עם חיפוש ובלי צורך באינטרנט: בתפריט שלוש הנקודות (…) בוחרים „עזרה וקיצורי מקשים”.</p>\n"
            + "".join(f'<details class="fold" id="help-{topic["id"]}"><summary>{e(topic["title"])}</summary>\n<p>{e(topic["lead"])}</p>\n'
                      f'<ol>\n{items(topic["steps"])}\n</ol>\n<p>{e(topic["more"])}</p>\n</details>\n' for topic in topics)
            + "</section>\n")


def webp_size(name: str) -> tuple[int, int]:
    """Width and height of a lossy, lossless or extended WebP file."""
    data = (SHOTS / name).read_bytes()[:30]
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise SystemExit(f"Not a WebP picture: {name}")
    if data[12:16] == b"VP8 ":
        width, height = struct.unpack("<HH", data[26:30])
        return width & 0x3FFF, height & 0x3FFF
    if data[12:16] == b"VP8L":
        bits = int.from_bytes(data[21:25], "little")
        return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1


def figure(name: str, caption: str) -> str:
    width, height = webp_size(name)
    source = f"assets/proofreader/guide/{name}"
    # The pictures are taken at 1.5 times the app's size: a dialog should not be blown up to the page's width.
    return (f'<figure style="max-width: {width * 2 // 3}px"><a href="{source}"><img src="{source}" alt="{e(caption)}" width="{width}" height="{height}" loading="lazy"></a>'
            f"<figcaption>{e(caption)}</figcaption></figure>\n")


def paragraphs(lines: tuple[str, ...]) -> str:
    return "".join(f"<p>{e(line)}</p>\n" for line in lines)


def section(key: str, title: str, before: tuple, steps: tuple, after: tuple, picture: str, caption: str) -> str:
    listed = f"<ol>\n{items(steps)}\n</ol>\n" if steps else ""
    link = ('<p><a class="btn primary" href="proofreader.html#download">להורדה ולהתקנה</a></p>\n'
            "<p>אם המחשב מציג אזהרה בזמן ההתקנה, ההסבר נמצא באותו עמוד.</p>\n") if key == "install" else ""
    return (f'<section id="{key}"><h2>{e(title)}</h2>\n{link}{paragraphs(before)}{listed}{paragraphs(after)}'
            f"{figure(picture, caption)}</section>\n")


def hebrew_only(html: str) -> str:
    """The shell assumes an English twin. This page has none, so its switch leads to the English Proofreader page."""
    english = shell.page_url("en", PAGE)
    alternate = f'<link rel="alternate" hreflang="en" href="{english}">\n'
    switch = f'href="en/{PAGE}.html"'
    if html.count(alternate) != 1 or html.count(switch) != 1:
        raise SystemExit("The site shell changed: check the guide's language links.")
    return html.replace(alternate, "").replace(switch, 'href="en/proofreader.html"')


def page() -> str:
    head = shell.head("he", e(TITLE), e(INTRO), PAGE)
    head = head.replace("</head>", '<link rel="stylesheet" href="assets/proofreader/proofreader.css">\n</head>')
    before, steps, after = REVIEW
    opening, choices, closing = PRIVACY
    return hebrew_only(
        head + shell.header("he", PAGE, nav_items=(), section_link=("proofreader.html", "HeOCR Proofreader"))
        + shell.page_head(e(TITLE), f'<p class="lede">{e(INTRO)}</p>')
        + '<main class="wrap doc proofreader" id="main">\n'
        + "".join(section(*step) for step in STEPS)
        + section("review", "בודקים קובץ שכבר הוקלד", before, steps, after, "review.webp",
                  "בקובץ הוקלד „העיירה”, ובסריקה מודפס „העיר”.")
        + help_topics()
        + f'<section id="privacy"><h2>מה יוצא מהמחשב שלכם</h2>\n<p>{e(opening)}</p>\n<ul>\n{items(choices)}\n</ul>\n<p>{e(closing)}</p>\n'
        '<p><a href="privacy.html#proofreader">עוד על כך בעמוד הפרטיות</a></p></section>\n'
        + '<p class="note">בצילומי המסך: עמוד מתוך „בימים ההם” מאת יהודה שטיינברג (1905), ספר בנחלת הכלל. '
        'הצילומים מגרסה <bdi>0.1.0-beta.32</bdi>.</p>\n'
        + cta.next_help("he", "proofreader_next") + "</main>\n" + shell.footer("he") + shell.tail("he"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--sync-help", type=Path, metavar="CHECKOUT", help="first copy the help topics from this checkout of heocr-proofreader")
    args = parser.parse_args()
    if args.sync_help:
        sync_help(args.sync_help)
    file, content = ROOT / shell.site_path("he", PAGE), page()
    if not args.check:
        file.write_text(content, encoding="utf-8")
    elif not file.exists() or file.read_text(encoding="utf-8") != content:
        raise SystemExit(f"Out of date: {file.name}. Run python3 scripts/build_proofreader_guide.py.")


if __name__ == "__main__":
    main()

"""Build the Hebrew and English Proofreader pages and the printable Hebrew sheet."""

from __future__ import annotations

import argparse
import hashlib
from html import escape as e
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
import urllib.request
from urllib.parse import quote

import cta
import shell

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "proofreader"
REPO = "HeOCR/heocr-proofreader"
RELEASES = f"https://github.com/{REPO}/releases"
SHEET = "tester-questions.pdf"
DRAWINGS = ("windows-warning.svg", "mac-warning.svg")
PHOTOS = (("open-a-book.webp", 1160, 405), ("correct-a-word.webp", 1160, 760))
COPY = {
    "he": {
        "title": "HeOCR Proofreader",
        "intro": "‏HeOCR Proofreader עוזרת לכם להגיה ספרים סרוקים בעברית. פתחו קובץ PDF או תמונות כדי לקבל טיוטת טקסט. השוו אותה לסריקה ותקנו לפי הדפוס. בסוף תוכלו לשמור את הטקסט בקובץ Word.",
        "download": "הורדה והתקנה",
        "news": "גרסה {version} כוללת את מנוע HeOCR 0.4.27. אפשר להתקין אותה מעל גרסת הבטא הקודמת ולשמור את הספרים, ההגדרות והתיקונים המקומיים.",
        "again": ("שמרתם „הקובץ המוקלד, מתוקן” בגרסה beta.31,‏ beta.32 או beta.33? שמרו אותו שוב מאותו ספר בגרסה הזאת.",
                  "בקובץ הישן ייתכן שאות עברה למילה הסמוכה, במקום שבו תיקנתם מילה והוספתם אחריה מילה נוספת. ייתכן גם שבחירה שחזרה על עצמה בעמודים אחרים חסרה בו. התיקונים שלכם שמורים בספר. שינויים שעשיתם ביד בקובץ הישן לא יעברו לקובץ החדש."),
        "download_win": "הורדה ל־Windows",
        "download_mac": "הורדה ל־Mac",
        "availability": "כפתורי ההורדה יופיעו כשההתקנה תהיה זמינה. אם חסר כפתור למחשב שלכם, פנו לשי.",
        "release": "עמוד הגרסה ב־GitHub",
        "checksum": "בדיקת SHA-256",
        "corrections": "לחצו על Ctrl+F או על Cmd+F כדי לחפש ולהחליף מילה, ביטוי בשורה אחת או סימן בכל העמודים שכבר נקראו. חלון העריכה מבדיל בין מקף עברי (־), קו מפריד קצר (–) ומקף מקלדת (-).",
        "steps": "הגהה של עמוד אחד",
        "guide": "המדריך המלא, צעד אחר צעד: מסריקה לקובץ Word",
        "actions": (
            "פתחו את HeOCR Proofreader. לחצו על „פתיחת ספר” ובחרו את קובץ הניסיון מתוך „הורדות”.",
            "אם מופיע חלון „פרטי הספר”, אפשר להשאיר את הבחירות כפי שהן. לחצו על „המשך לעמוד”.",
            "כשהטיוטה מופיעה, לחצו על מילה והשוו לסריקה שלצדה. בדקו גם מילים ושורות שאין להן סימון.",
            "תקנו לפי מה שמודפס. לחצו על „שמירה” או „שמירה, למקום הבא”. אם המילה כבר נכונה, אפשר ללחוץ על „נכון, למקום הבא”. בסוף לחצו על „קראתי את העמוד”.",
            "פתחו את תפריט שלוש הנקודות (…). בחרו „שמירה כ־Word” ואז „בחירת קובץ לשמירה”. שמרו ב„מסמכים” בשם שתזהו.",
        ),
        "captions": (
            "פתיחת ספר חדש מהספרייה.",
            "מילה מסומנת בטיוטה ובסריקה בזמן ההגהה.",
        ),
        "enlarge": "הגדלת התמונה",
        "samples": "הקבצים לניסיון",
        "pick": "בחרו אחד משבעת הקבצים ונסו עמוד אחד. אם שי הציע לכם קובץ, התחילו בו. אחרת, נסו את העמוד הראשון של „בימים ההם”.",
        "pdf": "הורדת קובץ PDF",
        "pages": "עמודים",
        "source": "סריקת המקור",
        "limits": "מגבלות שכדאי להכיר",
        "limits_text": "אפשר למצוא שורה חסרה גם בלי סימון. לפעמים ניקוד נשמט או זז, שורות שיר או דיבור מתחברות, והערת שוליים מתחלקת או עוברת למקום אחר. בטורים צפופים בדקו את סדר הקריאה. השוו לסריקה גם אחרי השמירה ל־Word.",
        "privacy": "תרומת עמודים",
        "donation": (
            "‏HeOCR Proofreader שולחת עמוד רק אם הסכמתם לתרום וסימנתם שהספר בנחלת הכלל.",
            "נשלחים תמונת העמוד; טיוטת ה־OCR, כלומר מה שכל קורא קרא בעמוד, עם שם הקורא וגרסתו; הטקסט כפי שתיקנתם אותו, עם סוגי השורות, מספרי הפסקאות וסימני ההערות; יומן הפעולות המלא שלכם בעמוד: כל תיקון, מחיקה וביטול, עם השעה ועם ציון אם הקלדתם אותו או בחרתם אותו מתוך קריאה; סוג הדפוס; שם הספר כפי שהקלדתם אותו (ריק אם לא הקלדתם); גרסאות האפליקציה ונוסח ההסכמה; ושלושה קודים אקראיים: אחד לעמוד, אחד שמחבר בין העמודים של אותו ספר, ואחד להתקנה שלכם, שזהה בכל העמודים שתשלחו. לא נשלחים שם ולא כתובת דואר אלקטרוני.",
            "עמודים שנתרמו משוחררים ברישיון CC0, ועמוד משוחרר רק אחרי שבדקנו שהספר שלו בנחלת הכלל.",
            "בחירה ב„לא” באפליקציה מוחקת את העמודים שממתינים לשליחה ומפסיקה את השליחה.",
            "בלי מפתח, שום דבר לא יוצא מהמחשב שלכם מלבד העמודים שהסכמתם לתרום, ואם הסכמתם לכך, שאלה יומית ל־GitHub אם יש גרסה חדשה של Proofreader, שלא מספרת דבר עליכם או על הספרים שלכם.",
        ),
        "privacy_link": "HeOCR Proofreader: מה היא שולחת",
        "feedback": "שמונה שאלות אחרי הניסיון",
        "reply": "השיבו להודעה שבה שי שלח לכם את הקישור הזה. אפשר להשיב גם אם עצרתם בהתקנה או קראתם רק עמוד אחד.",
        "sheet": "הורדת דף השאלות (PDF)",
        "questions": (
            "באיזה מחשב ניסיתם, ובאיזה קובץ פתחתם? אם נעצרתם בהתקנה, מה היה כתוב?",
            "איפה עצרתם? מה גרם לכם לעצור שם?",
            "מה חיפשתם ולא מצאתם?",
            "האם הטיוטה שינתה מילה או סימן שהיו נכונים בדפוס? אפשר דוגמה?",
            "האם מצאתם בסריקה מילה או שורה שחסרה בטיוטה, גם בלי סימון?",
            "פתחתם את הקובץ שנשמר ל־Word? מה השתנה בסדר, בשורות או בהערות? אם לא יכולתם לפתוח, ספרו למה.",
            "כמה זמן חיכיתם לטיוטה? כמה זמן קראתם ותיקנתם את העמוד?",
            "הייתם ממשיכים לספר שלם? למה?",
        ),
        "nav": "הורדת התוכנה להגהה",
        "win_steps": (
            "לחצו על כפתור ההורדה ל־Windows.",
            "פתחו את תיקיית „הורדות”. לחצו פעמיים על קובץ ההתקנה שזה עתה הורדתם. אם מופיע חלון כחול, פתחו את ההסבר שמתחת לרשימה.",
            "בחלון ההתקנה לחצו על „הבא” ופעלו לפי ההוראות. בסיום פתחו את HeOCR Proofreader מתפריט „התחל”.",
        ),
        "win_system": "מתאים למחשבי Windows מסוג x64. אם אינכם יודעים מה סוג המחשב, פתחו הגדרות › מערכת › אודות. שלחו לשי את מה שכתוב ליד „סוג מערכת”.",
        "win_warning": "Windows מציג חלון כחול",
        "win_intro": "אם אתם רואים את ההודעה „Windows הגן על המחשב שלך”, בדקו שהורדתם את הקובץ מהכפתור בעמוד הזה וששם הקובץ תואם. אם אינכם בטוחים, שלחו לשי את ההודעה לפני שתמשיכו.",
        "win_warning_steps": (
            "לחצו על „מידע נוסף” (More info).",
            "בדקו את שם הקובץ שמופיע. אם הוא תואם, לחצו על „הפעל בכל זאת” (Run anyway).",
        ),
        "win_stop": "אם הכפתור חסר, אם מופיעה אזהרה אחרת, או אם מבקשים סיסמת מנהל, עצרו ושלחו לשי את נוסח ההודעה.",
        "mac_steps": (
            "לחצו על כפתור ההורדה ל־Mac. הקובץ מתאים למחשבים עם שבב Apple וגם עם מעבד Intel. דרוש macOS 13 ומעלה.",
            "פתחו את תיקיית „הורדות”. לחצו פעמיים על קובץ ההתקנה שזה עתה הורדתם.",
            "בחלון שנפתח גררו את HeOCR Proofreader לתיקייה „יישומים” (Applications). פתחו את התוכנה משם.",
            "אם המחשב שואל רק אם לפתוח תוכנה שהורדתם מהאינטרנט, בדקו שזה שם התוכנה ולחצו על „פתח”. אם הוא כותב שלא ניתן לפתוח, פתחו את ההסבר שמתחת לרשימה.",
        ),
        "mac_warning": "ה־Mac כותב שלא ניתן לפתוח את התוכנה",
        "mac_intro": "שימו לב לנוסח ההודעה. אם כתוב שלא ניתן לאמת את המפתח או לבדוק את התוכנה, שלחו לשי את ההודעה. המשיכו רק אחרי ששי אישר שהקובץ שהורדתם תקין.",
        "mac_warning_steps": (
            "סגרו את ההודעה. פתחו „הגדרות המערכת” › „פרטיות ואבטחה” (Privacy & Security).",
            "גללו אל „אבטחה”. אם מופיע השם HeOCR Proofreader, לחצו על „פתח בכל זאת” (Open Anyway).",
            "כשתופיע שוב ההודעה עם השם HeOCR Proofreader, לחצו על „פתח” (Open).",
        ),
        "mac_stop": "אם כתוב שהקובץ פגום או מזיק, אם הכפתור חסר, או אם אינכם בטוחים, עצרו ושלחו לשי את נוסח ההודעה.",
        "technical": "פרטי התקנה ובדיקת הקובץ",
        "expected_file": "שם הקובץ להורדה",
        "setup": "אפשר לנסות בלי חשבון ובלי מפתח. אם מופיעה שאלת תרומה, אפשר לבחור „לא עכשיו” ולהמשיך.",
        "export_note": "הודעה על עמודים שטרם הושלמו צפויה בניסיון קצר. פתחו את הקובץ ששמרתם ובדקו את אותו עמוד. אם אין לכם תוכנה שקוראת קובצי Word, כתבו זאת בתשובה לשאלה 6.",
        "writer_note": "כשפותחים קובץ Word ‏(DOCX) ב־LibreOffice Writer, סימן המינוס בסכום בשקלים עשוי להופיע בצד השני של המספר. לפני הדפסה או שליחה, השוו את מיקום המינוס למסמך המקורי.",
        "other_samples": "עוד קבצים לניסיון",
        "starter": "מתאים להתחלה",
        "challenging": "מאתגר",
        "advanced": "קובץ קשה, לאמיצים",
    },
    "en": {
        "title": "HeOCR Proofreader",
        "intro": "HeOCR Proofreader helps you proofread scanned Hebrew books. Open a PDF or images to get a draft. Compare the draft with the scan and correct it to match the print. Save the text as a Word file when you finish.",
        "download": "Download and install",
        "news": "Version {version} includes the HeOCR 0.4.27 engine. Install it over the previous beta to keep your local books, settings, and corrections.",
        "again": ("Did you save “The typed file, corrected” with beta.31, beta.32 or beta.33? Save it again from the same book with this version.",
                  "In the old file, a letter may have moved into the next word where you corrected a word and added another after it. A choice repeated on other pages may also be missing. Your corrections are safe in the book. Changes you made by hand in the old file will not carry over to the new one."),
        "download_win": "Download for Windows",
        "download_mac": "Download for Mac",
        "availability": "Download buttons will appear when the installers are ready. If there’s no button for your computer, contact Shay.",
        "release": "Release on GitHub",
        "checksum": "Check the SHA-256",
        "corrections": "Press Ctrl+F or Cmd+F to find and replace a word, a phrase on one line or a sign across transcribed pages. The editor identifies Hebrew maqaf (־), en dash (–) and hyphen-minus (-).",
        "steps": "Proofread one page",
        "actions": (
            "Open HeOCR Proofreader. Click Open a book and choose the trial PDF from Downloads.",
            "If Book details opens, you can keep the choices as they are. Click Continue to page.",
            "When the draft appears, click a word and compare it with the scan. Check unmarked words and lines too.",
            "Correct the draft to match the print. Click Save or Save, then next place. If the word is already right, click Correct, go to the next. When you finish, click I’ve read this page.",
            "Open the three-dot menu (…). Choose Save as Word, then Choose a file to save. Save it in Documents with a name you’ll recognize.",
        ),
        "captions": (
            "Opening a new book from the library.",
            "A selected word in the draft and the scan.",
        ),
        "enlarge": "View larger image",
        "samples": "Trial files",
        "pick": "Pick one of these seven files and try one page. Start with the file Shay suggested, or try the first page of In Those Days.",
        "pdf": "Download PDF",
        "pages": "pages",
        "source": "Original scan",
        "limits": "Known limits",
        "limits_text": "A line can be missing without a mark. Vowel points can move or go missing, verse and dialogue lines can run together, and a footnote can split or move. Check the reading order in close columns. Compare the saved Word file with the scan, too.",
        "privacy": "Donating pages",
        "donation": (
            "HeOCR Proofreader sends a page only if you agreed to donate and marked the book as public domain.",
            "It sends the page's picture; the OCR draft, meaning what each reader read on the page, with the reader's name and version; the text as you corrected it, with line types, paragraph numbers and footnote marks; the full log of your actions on the page: every correction, deletion and undo, with its time and whether you typed it or chose it from a reader; the kind of print; the book's title as you typed it (empty if you typed none); the versions of the app and of the consent text; and three random codes: one for the page, one that keeps the pages of the same book together, and one for your installation of the app, the same on every page you send. No name and no email address are sent.",
            "Donated pages are released under CC0, and a page is released only after we have checked that its book is in the public domain.",
            "Choosing “No” in the app clears the pages waiting to be sent and stops further sending.",
            "Without a key, nothing leaves your computer except the pages you agreed to donate and, if you said yes to it, a daily question to GitHub about a newer Proofreader version, which says nothing about you or your books.",
        ),
        "privacy_link": "HeOCR Proofreader: what it sends",
        "feedback": "Eight questions after the trial",
        "reply": "Reply to the message in which Shay sent this link, even if you stopped during installation or read just one page.",
        "sheet": "Download the questions (Hebrew PDF)",
        "questions": (
            "Which computer and trial file did you use? If installation stopped you, what did the message say?",
            "Where did you stop? What made you stop there?",
            "What did you look for and have trouble finding?",
            "Did the draft change a word or mark that was correct in the print? Can you give an example?",
            "Did you spot a missing word or line, including one the draft did not mark?",
            "Could you open the Word file? What changed in the order, lines or notes? If you couldn’t open it, say why.",
            "How long did you wait for the draft? How long did you read and correct the page?",
            "Would you continue with a whole book? Why?",
        ),
        "nav": "Download the proofreader",
        "win_steps": (
            "Click Download for Windows.",
            "Open Downloads. Double-click the installer you just downloaded. If a blue window appears, open the help below these steps.",
            "Click Next and follow the installer’s instructions. Then open HeOCR Proofreader from Start.",
        ),
        "win_system": "For x64 Windows PCs. If you’re unsure, open Settings › System › About. Send Shay what you see next to System type.",
        "win_warning": "Windows shows a blue window",
        "win_intro": "If the blue window says Windows protected your PC, check that you downloaded the file from this page and that its name matches. If you’re unsure, send Shay the message before continuing.",
        "win_warning_steps": (
            "Click More info.",
            "Check the file name shown. If it matches, click Run anyway.",
        ),
        "win_stop": "If the button is missing, if you see a different warning, or if Windows asks for an administrator password, stop and send the message to Shay.",
        "mac_steps": (
            "Click Download for Mac. The same file works on Apple silicon and Intel. You need macOS 13 or later.",
            "Open Downloads. Double-click the installer you just downloaded.",
            "Drag HeOCR Proofreader into Applications. Open it from there.",
            "If macOS only asks whether to open an app downloaded from the internet, check the app’s name and click Open. If it says the app can’t be opened, open the help below these steps.",
        ),
        "mac_warning": "Your Mac says the app can’t be opened",
        "mac_intro": "Read the message. If macOS says it can’t verify the developer or check the app, send the message to Shay. Continue once Shay confirms your download.",
        "mac_warning_steps": (
            "Dismiss the alert. Open System Settings › Privacy & Security.",
            "Scroll to Security. If HeOCR Proofreader is shown, click Open Anyway.",
            "When the dialog names HeOCR Proofreader again, click Open.",
        ),
        "mac_stop": "If the message says the file is damaged or harmful, the button is missing, or you’re unsure, stop and send the message to Shay.",
        "technical": "Installer details and checksum",
        "expected_file": "Download file name",
        "setup": "You can try the app without an account or a key. If asked about donating pages, you can choose Not now and continue.",
        "export_note": "A warning about unfinished pages is expected in a short trial. Open the saved file and check the same page. If you have no app for opening Word files, say so in answer 6.",
        "writer_note": "In a Word file (DOCX), LibreOffice Writer may show the minus sign on the other side of a shekel amount. Before printing or sending the file, compare the sign’s position with the original.",
        "other_samples": "More trial files",
        "starter": "Good for a first try",
        "challenging": "Challenging",
        "advanced": "A difficult file for the brave",
    },
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def items(values: tuple[str, ...]) -> str:
    return "\n".join(f"<li>{e(value)}</li>" for value in values)


def disclosure(title: str, body: str) -> str:
    return f'<details class="fold"><summary>{e(title)}</summary>\n{body}\n</details>\n'


def warning(t: dict, system: str, drawing: str, base: str, filename: str = "") -> str:
    expected = f'<p>{e(t["expected_file"])} <bdi>{e(filename)}</bdi></p>' if filename else ""
    return disclosure(
        t[system + "_warning"],
        f'<img class="install-drawing" src="{base}/{drawing}" alt="" width="168" height="64">'
        f'<p>{e(t[system + "_intro"])}</p>{expected}'
        f'<ol>{items(t[system + "_warning_steps"])}</ol><p>{e(t[system + "_stop"])}</p>',
    )


def downloads(lang: str, version: dict) -> str:
    t = COPY[lang]
    base = f"{shell.prefix(lang)}assets/proofreader"
    blocks = []
    if not all(version[system] for system in ("windows", "macos")):
        blocks.append(f'<p class="note">{e(t["availability"])}</p>')
    else:
        news = e(t["news"]).format(version=f'<bdi dir="ltr">{e(version["tag"].removeprefix("v"))}</bdi>')
        blocks.append(f'<p>{news}</p>')
        ask, why = t["again"]
        blocks.append(f'<p class="note"><strong>{e(ask)}</strong> {e(why)}</p>')
    for system, title, platform, drawing in zip(("win", "mac"), ("Windows", "Mac"),
                                                ("windows", "macos"), DRAWINGS, strict=True):
        asset = version[platform]
        blocks.append(f'<div class="installer"><h3><bdi>{title}</bdi></h3>')
        if asset:
            download = f'{RELEASES}/download/{quote(version["tag"], safe="")}/{asset["name"]}'
            size = round(asset["size"] / 1_000_000)
            blocks.append(f'<a class="btn primary" href="{e(download)}">{e(t["download_" + system])}'
                          f' <bdi>({size} MB)</bdi></a>')
        blocks.append(f'<ol>{items(t[system + "_steps"])}</ol>')
        blocks.append(warning(t, system, drawing, base, asset["name"] if asset and system == "win" else ""))
        technical = f'<p>{e(t["win_system"])}</p>' if system == "win" else ""
        if asset:
            name = e(asset["name"])
            if system == "win":
                command = f'Get-FileHash "$env:USERPROFILE\\Downloads\\{asset["name"]}"'
            else:
                command = f'shasum -a 256 "$HOME/Downloads/{asset["name"]}"'
            technical += (f'<p>{e(t["checksum"])} <bdi>{name}</bdi></p>'
                          f'<pre><code>{e(command)}</code></pre>'
                          f'<p class="checksum"><code dir="ltr">{e(asset["sha256"])}</code></p>'
                          f'<p><a href="{RELEASES}/tag/{quote(version["tag"], safe="")}">{e(t["release"])}</a></p>')
        if technical:
            blocks.append(disclosure(t["technical"], technical))
        blocks.append("</div>")
    return "\n".join(blocks)


def sample_card(lang: str, row: dict) -> str:
    t = COPY[lang]
    base = f"{shell.prefix(lang)}assets/proofreader"
    local = row[lang]
    label = e(f'{t["pdf"]} · {local["title"]}')
    difficulty = row.get("difficulty")
    level = f'<p class="sample-level">{e(t[difficulty])}</p>' if difficulty in ("starter", "challenging") else ""
    look = f'<p>{e(local["look"])}</p>' if "look" in local else ""
    time = f'<p class="meta">{e(local["time"])}</p>' if "time" in local else ""
    return (
        f'<article class="card">{level}<h3>{e(local["title"])}</h3>'
        f'<p class="meta">{e(local["author"])} · {row["year"]} · {row["pages"]} {t["pages"]}</p>'
        f'<p>{e(local["feature"])}</p>{look}{time}<div class="row">'
        f'<a class="btn" href="{base}/samples/{e(row["file"])}" aria-label="{label}" download>{t["pdf"]}</a>'
        f'<a href="{e(row["source"])}">{t["source"]} ({e(row["archive"])})</a></div></article>'
    )


def sample_cards(lang: str, samples: list[dict]) -> str:
    starter = next(row for row in samples if row.get("difficulty") == "starter")
    more = "".join(sample_card(lang, row) for row in samples if row is not starter)
    return sample_card(lang, starter) + disclosure(COPY[lang]["other_samples"], f'<div class="grid">{more}</div>')


def section(copy: dict, key: str, body: str) -> str:
    return f'<section id="{key}"><h2>{e(copy[key])}</h2>\n{body}\n</section>\n'


def page(lang: str, version: dict, samples: list[dict]) -> str:
    t, base = COPY[lang], f"{shell.prefix(lang)}assets/proofreader"
    title = t["title"]
    head = shell.head(lang, e(title), e(t["intro"]), "proofreader")
    head = head.replace("</head>", f'<link rel="stylesheet" href="{base}/proofreader.css">\n</head>')
    pictures = "".join(
        f'<figure><img src="{base}/{name}" alt="{e(caption)}" width="{width}" height="{height}" loading="lazy">'
        f'<figcaption>{e(caption)} <a href="{base}/{name}">{e(t["enlarge"])}</a></figcaption></figure>'
        for (name, width, height), caption in zip(PHOTOS, t["captions"], strict=True) if (ASSETS / name).is_file()
    )
    donations = "\n".join(f"<p>{e(p)}</p>" for p in t["donation"])
    policy_file = ROOT / ("en" if lang == "en" else "") / "privacy.html"
    privacy = (f'<p><a href="privacy.html#proofreader">{e(t["privacy_link"])}</a></p>'
               if 'id="proofreader"' in policy_file.read_text(encoding="utf-8") else "")
    sheet = f'<p><a class="btn" href="{base}/{SHEET}" download>{e(t["sheet"])}</a></p>' if (ASSETS / SHEET).is_file() else ""
    regular = [row for row in samples if row.get("difficulty") != "advanced"]
    advanced = "".join(sample_card(lang, row) for row in samples if row.get("difficulty") == "advanced")
    return (
        head + shell.header(lang, "proofreader", nav_items=(), section_link=("#download", t["nav"]))
        + shell.page_head(f'<bdi>{e(title)}</bdi>', f'<p class="lede">{e(t["intro"])}</p>')
        + '<main class="wrap doc proofreader" id="main">\n'
        + section(t, "download", downloads(lang, version))
        + section(t, "samples", f'<p>{e(t["pick"])}</p>\n' + sample_cards(lang, regular))
        + section(t, "steps", (f'<p><a class="btn" href="proofreader-guide.html">{e(t["guide"])}</a></p>\n' if "guide" in t else "")
                  + f'<p>{e(t["setup"])}</p><ol>\n{items(t["actions"])}\n</ol>'
                  f'<p>{e(t["corrections"])}</p><p>{e(t["export_note"])}</p>'
                  f'<p>{e(t["writer_note"])}</p><div class="figures">{pictures}</div>')
        + section(t, "feedback", f'<p>{e(t["reply"])}</p><ol>\n{items(t["questions"])}\n</ol>{sheet}')
        + disclosure(t["limits"], f'<p>{e(t["limits_text"])}</p>')
        + disclosure(t["privacy"], donations + privacy)
        + section(t, "advanced", advanced)
        + cta.next_help(lang, "proofreader_next") + "</main>\n" + shell.footer(lang) + shell.tail(lang)
    )


def sheet_html() -> str:
    t = COPY["he"]
    return f"""<!doctype html>
<html lang="he" dir="rtl">
<meta charset="utf-8">
<title>{e(t['feedback'])} · HeOCR Proofreader</title>
<style>
@page {{ size: A4; margin: 19mm; }}
body {{ color: #0c1222; font: 12pt 'Arial Hebrew', Arial, sans-serif; line-height: 1.6; margin: 0; }}
header {{ border-bottom: 2pt solid #2447f9; }}
h1 {{ font-size: 23pt; margin: 3mm 0; }}
p {{ margin: 3mm 0; }}
ol {{ padding-inline-start: 7mm; }}
li {{ border-bottom: 0.6pt solid #b9c1de; padding-block: 2.5mm 7.5mm; break-inside: avoid; }}
</style>
<header><bdi>HeOCR Proofreader</bdi><h1>{e(t['feedback'])}</h1></header>
<p>{e(t['reply'])}</p>
<ol>{items(t['questions'])}</ol>
<p><a href="https://heocr.org/proofreader"><bdi>heocr.org/proofreader</bdi></a></p>
</html>
"""


def check_site_assets(samples: list[dict]) -> None:
    if len(samples) != 8 or len({row["file"] for row in samples}) != 8:
        raise SystemExit("Eight distinct trial PDFs are required.")
    for row in samples:
        if not 8 <= row["pages"] <= 12 or row["year"] >= 1929:
            raise SystemExit(f'Unsupported trial excerpt: {row["file"]}')
        if not (ASSETS / "samples" / row["file"]).is_file():
            raise SystemExit(f'Missing trial excerpt: {row["file"]}')
    for name in (*(photo[0] for photo in PHOTOS), *DRAWINGS, SHEET):
        if not (ASSETS / name).is_file():
            raise SystemExit(f"Missing page asset: {name}")
    for folder in (ROOT, ROOT / "en"):
        if 'id="proofreader"' not in (folder / "privacy.html").read_text(encoding="utf-8"):
            raise SystemExit("Merge the approved Proofreader privacy text before the download page.")


def fetch_release_file(url: str) -> bytes:
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            return response.read()
    except HTTPError as exc:
        if exc.code == 404:
            raise SystemExit("The Proofreader release or its checksums are not public yet.") from exc
        raise SystemExit(f"GitHub returned HTTP {exc.code} while reading the Proofreader release.") from exc
    except (URLError, TimeoutError) as exc:
        raise SystemExit(f"Could not read the Proofreader release: {exc}") from exc


def release_pins(tag: str) -> dict:
    """Read the two final installers from the public release and its checksum file."""
    found = re.fullmatch(r"v?(\d+\.\d+\.\d+(?:-beta\.\d+)?)(?:\+heocr\.\d+\.\d+\.\d+)?", tag)
    if not found:
        raise SystemExit(f"Expected a Proofreader release tag, got {tag!r}.")
    release = json.loads(fetch_release_file(f"https://api.github.com/repos/{REPO}/releases/tags/{quote(tag, safe='')}"))
    if release["tag_name"] != tag or release["draft"] or not release["published_at"]:
        raise SystemExit("Wait for the exact public Proofreader release.")
    assets = {asset["name"]: asset for asset in release["assets"] if asset["state"] == "uploaded"}
    prefix = f"HeOCR-Proofreader-{found[1]}-"
    mac_names = [prefix + suffix for suffix in ("macos.dmg", "macos-universal.dmg") if prefix + suffix in assets]
    if len(mac_names) != 1:
        raise SystemExit("Expected one final Mac installer, without the rehearsal suffix.")
    names = {"windows": prefix + "windows-x64.msi", "macos": mac_names[0]}
    for name in (*names.values(), "SHA256SUMS.txt"):
        if name not in assets or assets[name]["size"] <= 0:
            raise SystemExit(f"Waiting for the final release asset {name}.")
    manifest = fetch_release_file(f"{RELEASES}/download/{quote(tag, safe='')}/SHA256SUMS.txt")
    if assets["SHA256SUMS.txt"].get("digest") != "sha256:" + hashlib.sha256(manifest).hexdigest():
        raise SystemExit("The published checksum file differs from GitHub’s asset digest.")
    pins = {"tag": tag}
    for platform, name in names.items():
        digests = re.findall(rf"^([0-9a-fA-F]{{64}})[ \t]+\*?{re.escape(name)}[ \t\r]*$", manifest.decode("utf-8"), re.M)
        asset = assets[name]
        if len(digests) != 1 or asset.get("digest") != "sha256:" + digests[0].lower():
            raise SystemExit(f"The published checksums disagree with GitHub’s asset digest for {name}.")
        pins[platform] = {"name": name, "size": asset["size"], "sha256": digests[0].lower()}
    return pins


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--check-release", action="store_true")
    mode.add_argument("--sync-release", action="store_true", help="Pin the public installers and build both download pages")
    mode.add_argument("--sheet-html", action="store_true")
    args = parser.parse_args()
    if args.sheet_html:
        print(sheet_html())
        return
    version, samples = (read_json(ASSETS / name) for name in ("releases.json", "samples.json"))
    if args.sync_release or args.check_release:
        check_site_assets(samples)
        published = release_pins(version["tag"])
        if args.check_release and published != version:
            raise SystemExit("Installer pins are out of date. Run python3 scripts/build_proofreader.py --sync-release.")
        version = published
    for lang in shell.LANGS:
        file = ROOT / shell.site_path(lang, "proofreader")
        content = page(lang, version, samples)
        if args.check or args.check_release:
            if not file.exists() or file.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Out of date: {file.relative_to(ROOT)}. Run python3 scripts/build_proofreader.py.")
        else:
            file.write_text(content, encoding="utf-8")
    if args.sync_release:
        (ASSETS / "releases.json").write_text(json.dumps(version, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

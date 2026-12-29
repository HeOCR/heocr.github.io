"""Build the privacy policy pages (privacy.html, en/privacy.html) for the HeOCR apps.

    python3 scripts/build_privacy.py           # write the pages
    python3 scripts/build_privacy.py --check   # exit 1 if a page is out of date

Standard library only, on the site's shell (scripts/shell.py) and styles (site.css). The Google Play
listing links here; it describes local reading and optional actions.
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/HeOCR/heocr-desktop"
EFFECTIVE = "2026-12-29"
e = html.escape

T = {
    "en": {
        "title": "Privacy policy",
        "desc": "HeOCR reads documents on your device. Learn what happens when you choose to send a report.",
        "lede": "For HeOCR on macOS, Windows, Android, iPhone and iPad.",
        "short": "<strong>HeOCR reads documents on your device.</strong> There is no account, no analytics, no telemetry, no advertising and no automatic crash reporting. The desktop app checks GitHub for a newer version at most once a day, and you can turn that off. HeOCR Proofreader is a separate app: <a href=\"#proofreader\">what it sends</a>.",
        "sections": [
            ("Your documents", [
                "Documents, photos and images you open in HeOCR are read on your own device, and never leave it.",
                "HeOCR performs reading offline on all platforms. Android also enforces this by withholding internet permission.",
                "On Android, iPhone and iPad, files are read inside the app's private storage. Recent results and photos stay on the device and can be deleted separately or together in Settings. HeOCR excludes its saved readings from cloud backup. Removing the app removes the data in its private storage.",
            ]),
            ("Updates on macOS and Windows", [
                "The desktop app asks GitHub (api.github.com) for the latest HeOCR release when it starts, at most once a day. GitHub sees your internet address, as with any connection. The request carries no documents, no file names, no account and no user or device identifier, and there is no telemetry. To turn the check off, clear “Check GitHub for updates” in the app's About window.",
                "Automatic installation is off by default. If you turn it on, the app downloads signed updates from GitHub, checks them and installs them when you quit. New reading models are offered the same way, and by default the app asks before downloading them.",
                "Reading never uses the network. HeOCR on Android, iPhone and iPad makes no network connections at all.",
            ]),
            ("The camera", [
                "HeOCR asks for camera access when you choose to photograph a page. Camera images are read on the device. You can delete saved photos in Settings.",
            ]),
            ("Copying, sharing and saving", [
                "“Copy” puts the text on your device's clipboard, where other apps can read it, as with any copy. When you share or export a result, it goes to the destination you choose. The destination's privacy policy applies to its handling of the result.",
            ]),
            ("HeOCR Proofreader: what it sends", [
                "For donations, HeOCR Proofreader sends a page only if you agreed to donate and marked the book as public domain. It sends the page's picture; the OCR draft, meaning what each reader read on the page, with the reader's name and version; the text as you corrected it, with line types, paragraph numbers and footnote marks; the full log of your actions on the page: every correction, deletion and undo, with its time and whether you typed it or chose it from a reader; the kind of print; the book's title as you typed it (empty if you typed none); the versions of the app and of the consent text; and three random codes: one for the page, one that keeps the pages of the same book together, and one for your installation of the app, the same on every page you send. No name and no email address are sent. The picture and the text still hold whatever is printed on the page or typed by you. Separately from donating: if you add your own key for Google (Gemini) or Anthropic (Claude) and turn that reader on, the Proofreader sends it pages of the book you have open (the page you are on and a few pages ahead, or the whole book if you ask): each page's picture, a request to transcribe it and any instructions you wrote for that book. They go under your own agreement with that service, and its terms and retention rules apply. Without a key, nothing leaves your computer except reports you submit, pages you agree to donate and, if you said yes to it, a daily question to GitHub about a newer Proofreader version, which says nothing about you or your books.",
                "The page goes over HTTPS to donate.heocr.org, which runs on Cloudflare, into private storage that notes the time of upload. Your internet address is used only to limit how often one address can send, and we do not store it. A page of which only one part arrives is deleted after a day. Donated pages are released under CC0, and a page is released only after we have checked that its book is in the public domain.",
                "Choosing “No” in the app clears the pages waiting to be sent and stops further sending. To ask for a donated page to be removed, email <a href=\"mailto:heocrproject@gmail.com\">heocrproject@gmail.com</a> with the book's title and roughly when you sent it. We will delete it from our storage and leave it out of later releases; copies others have already taken from a CC0 release cannot be recalled.",
            ]),
            ("App stores and downloads", [
                "Apple's App Store and TestFlight, Google Play, F-Droid and GitHub may collect their own data when you download an app. Their privacy policies apply to those services.",
            ]),
            ("This website", [
                "heocr.github.io is hosted on GitHub Pages, which may log visits under GitHub's privacy statement, and loads its fonts from Google Fonts. The site sets no cookies; your night-mode choice is kept in your browser's local storage only.",
            ]),
            ("Reporting a problem", [
                "When you press Send, we receive what you wrote and your email address if you gave one for a reply. The desktop app and Proofreader include the app name, version, operating system and processor type shown on the form. The website tells us the report came from the site. Each form adds a random code so trying again won’t create a duplicate. On a phone the form opens in your browser. We never add document text, filenames or paths.",
                "We keep the report, its number and the time it arrived in a private Cloudflare R2 bucket used only for reports. We use your internet address to limit repeated submissions and do not store it. The HeOCR team reads reports with help from an AI assistant (Claude by Anthropic) to fix problems and reply to you.",
                "If you choose email instead, your mail service opens a draft. Choosing Gmail opens the template in Google’s website. We receive your address, message and any attachments in our Gmail mailbox only when you send the email.",
                "To ask us to delete a report, email <a href=\"mailto:heocrproject@gmail.com\">heocrproject@gmail.com</a> with the report number or the approximate date you sent it.",
            ]),
            ("Changes and contact", [
                f"Effective {EFFECTIVE}. Any change will be published on this page first. Questions: email <a href=\"mailto:heocrproject@gmail.com\">heocrproject@gmail.com</a>.",
                f"The app's code is open: <a href=\"{REPO}\">HeOCR/heocr-desktop</a>.",
            ]),
        ],
    },
    "he": {
        "title": "מדיניות פרטיות",
        "desc": "HeOCR קוראת מסמכים במכשיר שלכם. כאן מוסבר מה קורה אם תבחרו לשלוח דיווח.",
        "lede": "לאפליקציות HeOCR ל־macOS, ל־Windows, לאנדרואיד, לאייפון ולאייפד.",
        "short": "<strong>HeOCR קוראת מסמכים במכשיר שלכם.</strong> אין חשבון, אין אנליטיקה, אין טלמטריה, אין פרסומות ואין דיווח אוטומטי על קריסות. אפליקציית המחשב בודקת ב־GitHub אם יש גרסה חדשה, לכל היותר פעם ביום, ואפשר לכבות זאת. ‏HeOCR Proofreader היא אפליקציה נפרדת: <a href=\"#proofreader\">מה היא שולחת</a>.",
        "sections": [
            ("המסמכים שלכם", [
                "מסמכים, צילומים ותמונות שאתם פותחים ב־HeOCR נקראים במכשיר שלכם, ולא יוצאים ממנו.",
                "HeOCR קוראת בלי חיבור לאינטרנט בכל הפלטפורמות. באנדרואיד, מערכת ההפעלה גם אוכפת זאת באמצעות חסימת הגישה לאינטרנט לאפליקציה.",
                "באנדרואיד, באייפון ובאייפד הקבצים נקראים באחסון הפרטי של האפליקציה. תוצאות אחרונות ותמונות נשמרות במכשיר, ואפשר למחוק אותן בהגדרות, בנפרד או ביחד. HeOCR מונעת גיבוי בענן של התוצאות ששמרתם. הסרת האפליקציה מוחקת את הנתונים מהאחסון הפרטי שלה.",
            ]),
            ("עדכונים ב־macOS וב־Windows", [
                "כשאפליקציית המחשב נפתחת, היא שואלת את GitHub ‏(api.github.com) מהי הגרסה האחרונה של HeOCR, לכל היותר פעם ביום. ‏GitHub רואה את כתובת האינטרנט שלכם, כמו בכל חיבור. בבקשה אין מסמכים, אין שמות קבצים, אין חשבון ואין מזהה משתמש או מכשיר, ואין טלמטריה. כדי לכבות את הבדיקה, בטלו את הסימון ב„בדיקת עדכונים ב־GitHub” בחלון „אודות” של האפליקציה.",
                "התקנה אוטומטית כבויה כברירת מחדל. אם תפעילו אותה, האפליקציה מורידה עדכונים חתומים מ־GitHub, בודקת אותם ומתקינה אותם ביציאה. גם מודלים חדשים לקריאה מוצעים כך, וכברירת מחדל האפליקציה שואלת לפני שהיא מורידה אותם.",
                "הקריאה עצמה אף פעם לא משתמשת ברשת. ‏HeOCR באנדרואיד, באייפון ובאייפד לא מתחברת לרשת בכלל.",
            ]),
            ("המצלמה", [
                "HeOCR מבקשת גישה למצלמה כשאתם בוחרים לצלם דף. התמונות נקראות במכשיר. אפשר למחוק תמונות ששמרתם בהגדרות.",
            ]),
            ("העתקה, שיתוף ושמירה", [
                "„העתקה” שמה את הטקסט בלוח ההעתקה של המכשיר, שם אפליקציות אחרות יכולות לקרוא אותו, כמו בכל העתקה. כשאתם משתפים או מייצאים תוצאה, היא מועברת ליעד שבחרתם. על השימוש בתוצאה חלה מדיניות הפרטיות של היעד.",
            ]),
            ("HeOCR Proofreader: מה היא שולחת", [
                "בתרומת עמודים, HeOCR Proofreader שולחת עמוד רק אם הסכמתם לתרום וסימנתם שהספר בנחלת הכלל. נשלחים תמונת העמוד; טיוטת ה־OCR, כלומר מה שכל קורא קרא בעמוד, עם שם הקורא וגרסתו; הטקסט כפי שתיקנתם אותו, עם סוגי השורות, מספרי הפסקאות וסימני ההערות; יומן הפעולות המלא שלכם בעמוד: כל תיקון, מחיקה וביטול, עם השעה ועם ציון אם הקלדתם אותו או בחרתם אותו מתוך קריאה; סוג הדפוס; שם הספר כפי שהקלדתם אותו (ריק אם לא הקלדתם); גרסאות האפליקציה ונוסח ההסכמה; ושלושה קודים אקראיים: אחד לעמוד, אחד שמחבר בין העמודים של אותו ספר, ואחד להתקנה שלכם, שזהה בכל העמודים שתשלחו. לא נשלחים שם ולא כתובת דואר אלקטרוני. בתמונה ובטקסט עדיין נמצא כל מה שמודפס בעמוד או שהקלדתם. בנפרד מהתרומה: אם הוספתם מפתח משלכם ל־Google (‏Gemini) או ל־Anthropic (‏Claude) והפעלתם את הקורא הזה, ‏Proofreader שולחת אליו עמודים מהספר הפתוח (העמוד שאתם בו ועוד כמה עמודים קדימה, או את כל הספר אם ביקשתם): את תמונת העמוד, בקשה לתעתק אותו והנחיות שכתבתם לספר הזה, אם כתבתם. הם נשלחים לפי ההסכם שלכם עם אותו שירות, ותנאיו וכללי שמירת המידע שלו חלים עליהם. בלי מפתח, שום דבר לא יוצא מהמחשב שלכם מלבד דיווחים שאתם שולחים, עמודים שהסכמתם לתרום ואם הסכמתם לכך, שאלה יומית ל־GitHub אם יש גרסה חדשה של Proofreader, שלא מספרת דבר עליכם או על הספרים שלכם.",
                "העמוד נשלח ב־HTTPS אל donate.heocr.org, שפועל ב־Cloudflare, ונשמר באחסון פרטי שרושם את מועד ההעלאה. כתובת האינטרנט שלכם משמשת רק להגבלת קצב השליחה מכתובת אחת, ואנחנו לא שומרים אותה. עמוד שהגיע ממנו רק חלק אחד נמחק אחרי יום. עמודים שנתרמו משוחררים ברישיון CC0, ועמוד משוחרר רק אחרי שבדקנו שהספר שלו בנחלת הכלל.",
                "בחירה ב„לא” באפליקציה מוחקת את העמודים שממתינים לשליחה ומפסיקה את השליחה. כדי לבקש הסרה של עמוד שתרמתם, כתבו אל <a href=\"mailto:heocrproject@gmail.com\">heocrproject@gmail.com</a> וציינו את שם הספר ובערך מתי שלחתם. נמחק אותו מהאחסון שלנו ולא נכלול אותו בפרסומים הבאים; אי אפשר להשיב עותקים שאחרים כבר לקחו מפרסום ברישיון CC0.",
            ]),
            ("חנויות אפליקציות והורדות", [
                "‏App Store ו־TestFlight של Apple, ‏Google Play, ‏F-Droid ו־GitHub עשויים לאסוף מידע משלהם בזמן הורדת אפליקציה. על השירותים האלה חלה מדיניות הפרטיות שלהם.",
            ]),
            ("האתר הזה", [
                "האתר heocr.github.io מתארח ב־GitHub Pages, שעשוי לרשום ביקורים לפי הצהרת הפרטיות של GitHub, וטוען את הגופנים שלו מ־Google Fonts. האתר אינו שומר עוגיות; הבחירה במצב לילה נשמרת רק באחסון המקומי של הדפדפן.",
            ]),
            ("דיווח על בעיה", [
                "בלחיצה על „שליחה” אנחנו מקבלים את מה שכתבתם ואת כתובת המייל אם מסרתם אותה לתשובה. אפליקציית המחשב ו־Proofreader מצרפות את שם האפליקציה, הגרסה, מערכת ההפעלה וסוג המעבד שמוצגים בטופס. האתר מציין שהדיווח הגיע ממנו. כל טופס מוסיף קוד אקראי כדי שניסיון שליחה נוסף לא ייצור דיווח כפול. בטלפון הטופס נפתח בדפדפן. אנחנו לא מצרפים טקסט ממסמכים, שמות קבצים או נתיבים.",
                "הדיווח נשמר עם מספר הדיווח ומועד הקבלה באחסון פרטי ב־Cloudflare R2 שמיועד רק לדיווחים. כתובת האינטרנט משמשת להגבלת קצב השליחה ואנחנו לא שומרים אותה. צוות HeOCR קורא את הדיווחים בעזרת עוזר בינה מלאכותית (Claude של Anthropic) כדי לתקן בעיות ולענות לכם.",
                "אם תבחרו לדווח במייל, תיפתח טיוטה בשירות המייל שלכם. בחירה ב־Gmail פותחת את התבנית באתר של Google. רק כשתשלחו את המייל נקבל בתיבת ה־Gmail שלנו את הכתובת שלכם, את ההודעה ואת הקבצים שתצרפו.",
                "כדי לבקש מחיקה של דיווח, כתבו אל <a href=\"mailto:heocrproject@gmail.com\"><bdi dir=\"ltr\">heocrproject@gmail.com</bdi></a> וציינו את מספר הדיווח או מתי בערך שלחתם אותו.",
            ]),
            ("שינויים ויצירת קשר", [
                f"בתוקף מ־{EFFECTIVE}. כל שינוי יפורסם קודם בעמוד הזה. שאלות: כתבו ל־<a href=\"mailto:heocrproject@gmail.com\">heocrproject@gmail.com</a>.",
                f"הקוד של האפליקציה פתוח: <a href=\"{REPO}\"><bdi dir=\"ltr\">HeOCR/heocr-desktop</bdi></a>.",
            ]),
        ],
    },
}


def page(lang: str) -> str:
    t = T[lang]
    w = [
        shell.head(lang, e(t["title"]), e(t["desc"]), "privacy"),
        shell.header(lang, "privacy"),
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>'),
        '<main id="main" class="wrap doc">\n',
        f'<p class="warn"><span>{t["short"]}</span></p>\n',
    ]
    for heading, paragraphs in t["sections"]:
        anchor = ' id="proofreader"' if heading.startswith("HeOCR Proofreader") else ""
        if heading in ("Reporting a problem", "דיווח על בעיה"):
            anchor = ' id="reports"'
        w.append(f"<section{anchor}>\n<h2>{e(heading)}</h2>\n" + "".join(f"<p>{p}</p>\n" for p in paragraphs) + "</section>\n")
    w.append("</main>\n")
    w.append(shell.footer(lang))
    w.append(shell.tail(lang))
    return "".join(w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang, path in (("he", ROOT / "privacy.html"), ("en", ROOT / "en" / "privacy.html")):
        s = page(lang)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_privacy.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

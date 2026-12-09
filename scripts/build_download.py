"""Generate the English and Hebrew model downloads and app status pages."""

from __future__ import annotations

import argparse
from html import escape
import json
import sys
from pathlib import Path

import cta
import models_table
import shell

ROOT = Path(__file__).resolve().parents[1]
# Model names follow heocr-<role>-<domain> vX.Y. The old Hugging Face names redirect to these.
MODEL_HUB = "https://huggingface.co/HeOCR/heocr-tess-oldprint"
FULL_MODEL_HUB = "https://huggingface.co/HeOCR/heocr-tess-oldprint-full"
LITERATURE_HUB = "https://huggingface.co/HeOCR/heocr-tess-literature"
POINTED_HUB = "https://huggingface.co/HeOCR/heocr-tess-pointed"
MODERN_HUB = "https://huggingface.co/HeOCR/heocr-tess-modern"
QUICK_START_VERSION = "v1.1"
# (title, version, anchor, description key, hub, Zenodo DOI, held-out result link, result label key)
MODEL_RELEASES = (
    ("heocr-tess-modern", "v1.0", "modern-v10", "modern", MODERN_HUB, "10.5281/zenodo.24615080",
     "benchmarks.html#modern", "pmod_benchmark"),
    ("heocr-tess-literature", "v1.0", "literature-v10", "literature", LITERATURE_HUB, "10.5281/zenodo.24620176",
     "benchmarks.html#literature", "pbyh_benchmark"),
    ("heocr-tess-pointed", "v1.0", "pointed-v10", "pointed", POINTED_HUB, "10.5281/zenodo.24620184",
     "benchmarks.html#literature", "pointed_benchmark"),
    ("heocr-tess-oldprint", QUICK_START_VERSION, "phist-v11", "measured_latest", MODEL_HUB, "10.5281/zenodo.24581274",
     "benchmarks.html#old-books", "model_benchmark"),
    ("heocr-tess-oldprint", "v1.0", "phist-v10", "measured_previous", MODEL_HUB, "10.5281/zenodo.24578440",
     f"{MODEL_HUB}/blob/v1.0/README.md#held-out-evaluation-old-printed-hebrew-unpointed", "model_benchmark"),
    ("heocr-tess-oldprint-full", "v1.1", "phist-full-v11", "full_v11", FULL_MODEL_HUB, "10.5281/zenodo.24586339",
     None, None),
    ("heocr-tess-oldprint-full", "v1.0", "phist-full-v10", "full_v10", FULL_MODEL_HUB, "10.5281/zenodo.24582845",
     None, None),
)
# The choice compass (site review 2, COPY-07): document type -> model card. Each line states only
# what that model's held-out table supports. Home (apply_shell.py) lists the same four.
COMPASS = (("modern-v10", "use_modern", "why_modern"), ("phist-v11", "use_phist", "why_phist"),
           ("literature-v10", "use_literature", "why_literature"), ("pointed-v10", "use_pointed", "why_pointed"))
FAMILIES = tuple(next(r for r in MODEL_RELEASES if r[2] == anchor) for anchor, _, _ in COMPASS)
QUICK_START_MODEL = f"heocr-tess-oldprint-{QUICK_START_VERSION}"
QUICK_START = (
    "mkdir -p tessdata\n"
    f"curl -fL -o tessdata/{QUICK_START_MODEL}.traineddata \\\n"
    f"  {models_table.OLD_PRINT_HUB}/resolve/{models_table.OLD_PRINT_REVISION}/{QUICK_START_MODEL}.traineddata\n"
    f"tesseract page.png out -l {QUICK_START_MODEL} --tessdata-dir ./tessdata --psm 3"
)
# The engine wheel includes the modern recognizer, photo detector, modern scan line reader and handwriting line reader.
# Named print downloads add the shared print line reader. Automatic routing is opt-in.
PACKAGE_VERSION = "0.4.8.4"
PACKAGE_WHEEL_MB = 77  # The release wheel is 76,700,538 bytes.
PACKAGE_REPO = "https://github.com/HeOCR/heocr"
PACKAGE_PYPI = f"https://pypi.org/project/heocr/{PACKAGE_VERSION}/"
PACKAGE_INSTALL = ("pip install heocr\n"
                   "heocr file.pdf -o out.txt")
# Keep both digests empty while staging. Fill them from the verified public desktop release.
DESKTOP_VERSION = "0.4.8.4"
DESKTOP_REPO = "https://github.com/HeOCR/heocr-desktop"
DESKTOP_DOWNLOADS = (
    ("macOS", "desktop_mac", f"HeOCR-{DESKTOP_VERSION}-macos.dmg",
     "2e5828f6c229ac388865fd23a751740d0b26f7bcc148aa029ce163e74bc8f608"),
    ("Windows", "desktop_win", f"HeOCR-{DESKTOP_VERSION}-windows-x64.msi",
     "9391615c39c54622ec76ba6340a823d6e7e54bcbadf4acdd696708a8488a3a18"),
)
DESKTOP_READY = all(digest is not None for _, _, _, digest in DESKTOP_DOWNLOADS)
ANDROID_VERSION = "0.4.8.4"
ANDROID_TAG = f"android-v{ANDROID_VERSION}"
ANDROID_APK = f"HeOCR-android-{ANDROID_VERSION}-arm64.apk"
ANDROID_SHA256 = "222cbc724099b9561bfa16a52ed0a7e9e6a1901f19ec3b7170b3ebfea172daee"
ANDROID_MB = "65.5"  # 65,470,307 bytes
TESSERACT = "https://github.com/tesseract-ocr/tesseract"
# The Proofreader's published installers, as on its own page (scripts/build_proofreader.py --sync-release keeps this file).
PROOFREADER = json.loads((ROOT / "assets" / "proofreader" / "releases.json").read_text(encoding="utf-8"))
PROOFREADER_REPO = "https://github.com/HeOCR/heocr-proofreader"
T = {
    "en": {
        "title": "Download HeOCR",
        "models": "OCR models",
        "about": "HeOCR for desktop (Mac and Windows), the proofreading app and the heocr Python package. All free, open and running locally.",
        "compass": "Which model for your document?",
        "compass_note": f"Each figure is for the model file alone, an earlier Tesseract model scored before heocr 0.4. The current release, heocr {PACKAGE_VERSION}, reads with more parts: its figures, and every other reader’s, are on the <a href=\"benchmarks.html\">benchmarks page</a>.",
        "use_modern": "Modern printed document, unpointed",
        "why_modern": "The model alone, measured on the P-mod-open v0 held-out set: 14.77% character errors, not shown better than Rivok Tesseract Full (14.80%).",
        "use_phist": "Old book, newspaper or law, unpointed",
        "why_phist": "The model alone, measured on the P-hist-open v0.1 held-out set (C2): 14.07% character errors.",
        "use_literature": "Literary print, unpointed",
        "why_literature": "The model alone, measured on the PBY-H v1 held-out set (corrected run): 3.85% character errors; not shown better than Rivok Tesseract Lite.",
        "use_pointed": "Pointed (niqqud) print",
        "why_pointed": "The model alone, measured on the PBY-H pointed held-out set: 17.38% character errors. The set is small: two book editions, 21 of its 24 pages from one (Katzenelson, 1910). Google’s readers are more accurate.",
        "variants": "heocr-tess-oldprint or heocr-tess-oldprint-full?",
        "variants_text": "heocr-tess-oldprint is the version our published held-out numbers belong to. heocr-tess-oldprint-full was also trained on our public test-set pages, so it has no independent score.",
        "package_text": "The heocr Python package reads a whole document (PDF, Word files, scans and photos) and picks the right tool for each part. It needs Python 3.11 or later, and Tesseract 5 with its Hebrew data to read scans and photos.",
        "package_install": f"The {PACKAGE_VERSION} wheel is about {PACKAGE_WHEEL_MB} MB. It includes the modern-print model, the photo detector, the flattener for curled photographed sheets, the line reader for ordinary scans and the reader of handwritten lines. Use --no-ocr-line-reader to turn the line reader off, and --no-handwriting-lines to keep handwritten-looking one-line images on the print readers.",
        "package_models": "For old, literary or pointed print, run heocr --download-model old-print, modern-literature or pointed. It fetches the selected model and a shared 31 MB line reader. Then use the same name with --ocr-model.",
        "package_repo": "HeOCR/heocr on GitHub",
        "quick_start": "Quick start",
        "advanced": "Advanced: use the traineddata directly",
        "quick_start_file": f"This downloads {QUICK_START_MODEL}.traineddata, the measured model for old print.",
        "instructions": "With Tesseract 5 and curl installed, save your page as page.png and run these commands in the same directory. The result is written to out.txt.",
        "pmod_benchmark": "P-mod-open held-out result",
        "modern": "Modern unpointed printed documents. Evaluated on the P-mod-open v0 held-out set.",
        "benchmarks": "See all benchmarks",
        "model_benchmark": "Held-out result on P-hist-open (C2)",
        "pbyh_benchmark": "PBY-H held-out result",
        "pointed_benchmark": "PBY-H pointed held-out result",
        "literature": "Unpointed literary print. Evaluated on the PBY-H v1 held-out set.",
        "pointed": "Pointed (niqqud) literary print. Evaluated on the PBY-H v0.1 pointed held-out set, where Google’s readers score better.",
        "measured_latest": "Best / Latest. Evaluated on the P-hist-open held-out set (C2).",
        "measured_previous": "Previous version. Evaluated on the P-hist-open held-out set (C2).",
        "full_v10": "Also trained on our public test-set pages, so it has no independent score.",
        "apps": "Apps",
        "full_v11": "Also trained on our public test-set pages, so it has no independent score.",
        "coming": "In development.",
        "desktop_mac": "For macOS 13 or later, on Apple silicon and Intel. Signed and notarized by Apple.",
        "desktop_win": "For 64-bit Windows. This installer is not yet code-signed: when SmartScreen warns you, check the file against the SHA-256 below, then click More info and Run anyway.",
        "desktop_get": "Download {file}",
        "desktop_title": "HeOCR desktop app",
        "desktop_what": "Drop in a PDF, a Word file or a picture of a page and get its text. For any document.",
        "proof_title": "HeOCR Proofreader (trial version)",
        "proof_what": "For proofreading a scanned Hebrew book: a draft of each page, the places worth checking marked, and a Word file at the end. For Windows and Mac.",
        "proof_go": "Download, instructions and files to try",
        "desktop_about": "Version 0.4.6 uses the selected model’s line reader on suitable pages and records which model it used. Plus and minus signs stay before their numbers. Searchable PDFs can include text read from embedded images, and the app recovers tables with faint rulings. A shaded table cell marks an uncertain reading, so check that figure against the original. The app includes line readers for old, literary and pointed print and reads offline.",
        "desktop_staging": "Desktop 0.4.6 installers are being prepared. Previous installers are on GitHub.",
        "package_notes": f"What’s new in {PACKAGE_VERSION}",
        "notes": "Release notes",
        "releases": "Releases on GitHub",
        "code_signing": "Code signing policy",
        "privacy": "Privacy policy",
    },
    "he": {
        "title": "הורדת HeOCR",
        "models": "מודלים לזיהוי תווים",
        "about": "HeOCR למחשב (Mac ו־Windows), אפליקציית ההגהה וחבילת heocr לפייתון. הכול חינמי, פתוח ורץ מקומית.",
        "compass": "איזה מודל מתאים למסמך שלכם?",
        "compass_note": f"כל נתון מתייחס לקובץ המודל לבדו, מודל Tesseract קודם שנמדד לפני heocr 0.4. הגרסה הנוכחית, heocr {PACKAGE_VERSION}, קוראת עם עוד חלקים: הנתונים שלה ושל כל מנוע אחר נמצאים ב<a href=\"benchmarks.html\">עמוד מדדי הביצועים</a>.",
        "use_modern": "מסמך מודפס מודרני, ללא ניקוד",
        "why_modern": "המודל לבדו, נבדק על מערך המבחן P-mod-open v0: 14.77% שגיאות תווים; לא הוכח שהוא טוב יותר מ־Rivok Tesseract Full (14.80%).",
        "use_phist": "ספר, עיתון או חוק ישן, ללא ניקוד",
        "why_phist": "המודל לבדו, נבדק על מערך המבחן P-hist-open v0.1 (C2): 14.07% שגיאות תווים.",
        "use_literature": "ספרות בדפוס, ללא ניקוד",
        "why_literature": "המודל לבדו, נבדק על מערך המבחן PBY-H v1 (ההרצה המתוקנת): 3.85% שגיאות תווים; לא הוכח שהוא טוב יותר מ־Rivok Tesseract Lite.",
        "use_pointed": "דפוס מנוקד",
        "why_pointed": "המודל לבדו, נבדק על מערך המבחן PBY-H המנוקד: 17.38% שגיאות תווים. המערך קטן: שתי מהדורות של ספרים, ו־21 מתוך 24 העמודים שלו מאחת מהן (קצנלסון, 1910). המנועים של Google מדויקים יותר.",
        "variants": "heocr-tess-oldprint או heocr-tess-oldprint-full?",
        "variants_text": "heocr-tess-oldprint היא הגרסה שאליה שייכות התוצאות שפרסמנו על מערכי המבחן. heocr-tess-oldprint-full אומנה גם על עמודים ממערכי המבחן הפומביים שלנו, ולכן אין לה ציון בלתי תלוי.",
        "package_text": "חבילת הפייתון heocr קוראת מסמך שלם (PDF, קובצי Word, סריקות וצילומים) ובוחרת את הכלי המתאים לכל חלק בו. היא דורשת Python 3.11 ומעלה, ו־Tesseract 5 עם נתוני העברית שלו לקריאת סריקות וצילומים.",
        "package_install": f"קובץ ה־wheel של גרסה {PACKAGE_VERSION} הוא כ־{PACKAGE_WHEEL_MB} MB. הוא כולל את מודל הדפוס המודרני, את גלאי הטקסט לצילומים, את מיישר הדפים המצולמים, את קורא השורות לסריקות רגילות ואת קורא השורות בכתב יד. לכיבוי קורא השורות השתמשו ב־--no-ocr-line-reader, וכדי להשאיר תמונות של שורה אחת שנראית כתובה ביד אצל קוראי הדפוס השתמשו ב־--no-handwriting-lines.",
        "package_models": "לדפוס ישן, לספרות או לדפוס מנוקד, הריצו heocr --download-model עם old-print, modern-literature או pointed. הפקודה מורידה את המודל ואת קורא השורות המשותף, כ־31 MB. לאחר מכן בחרו באותו שם עם --ocr-model.",
        "package_repo": "HeOCR/heocr ב־GitHub",
        "quick_start": "התחלה מהירה",
        "advanced": "מתקדם: שימוש ישיר בקובצי traineddata",
        "quick_start_file": f"הפקודה מורידה את הקובץ {QUICK_START_MODEL}.traineddata, המודל שנמדד לדפוס ישן.",
        "instructions": "התקינו Tesseract 5 ו־curl, שמרו את העמוד בשם page.png והריצו את הפקודות מאותה תיקייה. התוצאה תישמר בקובץ out.txt.",
        "pmod_benchmark": "תוצאות על מערך המבחן P-mod-open",
        "modern": "מסמכים מודרניים בדפוס לא מנוקד. נבדק על מערך המבחן P-mod-open v0.",
        "benchmarks": "לכל מדדי ההערכה",
        "model_benchmark": "תוצאות על מערך המבחן P-hist-open (C2)",
        "pbyh_benchmark": "תוצאות על מערך המבחן PBY-H",
        "pointed_benchmark": "תוצאות על מערך המבחן המנוקד PBY-H",
        "literature": "ספרות בדפוס לא מנוקד. נבדק על מערך המבחן PBY-H v1.",
        "pointed": "ספרות בדפוס מנוקד. נבדק על מערך המבחן המנוקד PBY-H v0.1, שבו המנועים של Google משיגים תוצאות טובות יותר.",
        "measured_latest": "הגרסה הטובה והעדכנית ביותר. נבדקה על מערך המבחן P-hist-open (C2).",
        "measured_previous": "גרסה קודמת. נבדקה על מערך המבחן P-hist-open (C2).",
        "full_v10": "אומנה גם על עמודים ממערכי המבחן הפומביים שלנו, ולכן אין לה ציון בלתי תלוי.",
        "apps": "יישומים",
        "full_v11": "אומנה גם על עמודים ממערכי המבחן הפומביים שלנו, ולכן אין לה ציון בלתי תלוי.",
        "coming": "בפיתוח.",
        "desktop_mac": "ל־macOS 13 ומעלה, במחשבי Apple silicon ו־Intel. חתומה ומאושרת (notarized) על ידי Apple.",
        "desktop_win": "ל־Windows ‏64 ביט. המתקין עוד לא חתום בחתימת קוד: כשתופיע אזהרה של SmartScreen, בדקו את הקובץ מול ה־SHA-256 שלמטה, ואז לחצו על More info ועל Run anyway.",
        "desktop_get": "הורדת {file}",
        "desktop_title": "HeOCR לשולחן העבודה",
        "desktop_what": "גוררים לתוכה קובץ PDF, קובץ Word או תמונה של עמוד, ומקבלים את הטקסט. לכל מסמך.",
        "proof_title": "HeOCR Proofreader (גרסת ניסיון)",
        "proof_what": "להגהת ספר עברי סרוק: טיוטה של כל עמוד, סימון המקומות שכדאי לבדוק, ובסוף קובץ Word. ל־Windows ול־Mac.",
        "proof_go": "הורדה, הוראות וקבצים לניסיון",
        "desktop_about": "גרסה 0.4.6 משתמשת בקורא השורות של המודל שנבחר בדפים שמתאימים לכך, ומתעדת באיזה מודל השתמשה. סימני פלוס ומינוס נשארים לפני המספר. בקובצי PDF עם טקסט שניתן לחפש בו אפשר לקרוא גם טקסט מתוך תמונות משובצות, והאפליקציה משחזרת טבלאות עם קווים חלשים. תא מוצלל בטבלה מסמן קריאה לא ודאית, ולכן בדקו את המספר מול המקור. קוראי השורות לדפוס ישן, לספרות ולדפוס מנוקד כלולים במתקין, והקריאה מתבצעת בלי אינטרנט.",
        "desktop_staging": "המתקינים של גרסת 0.4.6 בהכנה. הגרסאות הקודמות זמינות ב־GitHub.",
        "package_notes": f"מה חדש בגרסה {PACKAGE_VERSION}",
        "notes": "הערות הגרסה",
        "releases": "גרסאות ב־GitHub",
        "code_signing": "מדיניות חתימת קוד",
        "privacy": "מדיניות פרטיות",
    },
}


T["en"].update({
    "choices": (("Modern documents", "Letters, forms, tables and reports in modern print, photos too."),
                ("Old print", "Old books, newspapers and laws, Rashi script included."),
                ("Literature", "Prose and poetry in print, without niqqud."),
                ("Pointed", "Text with niqqud.")),
    "desktop_win": "For 64-bit Windows.",
    "win_warn_title": "Windows will show a warning: how to continue?",
    "win_warn": "This installer is not yet code-signed. When SmartScreen warns you, check the file against the SHA-256 above, then click More info and Run anyway.",
    "desktop_new": "What’s new in {version}",
    "android_title": "Android (beta)",
    "android_get": "Download APK",
    "android_checksum": "SHA-256 file",
    "android_offline": "HeOCR has no internet permission.",
    "android_install": "Installation instructions",
    "android_steps": (
        "Download and open the APK on your phone.",
        "If Android asks, go to Settings and temporarily allow installation from the browser or file manager that opened it. On Android 7, use Unknown sources in Security settings.",
        "Return to the installer. You can turn off the permission again after installation. The previous beta can update in place.",
    ),
    "proof_dl": "Download for {os}",
    "older": "Previous versions",
    "package_steps": ("For old print, literature or pointed print, download the model once: <code>heocr --download-model old-print</code> (or <code>modern-literature</code>, <code>pointed</code>).",
                      "It fetches the selected model and a shared 31 MB line reader.",
                      "Then use the same name with <code>--ocr-model</code>."),
})
T["he"].update({
    "choices": (("מסמכים מודרניים", "מכתבים, טפסים, טבלאות ודוחות בדפוס חדש, גם בצילום."),
                ("דפוס ישן", "ספרים, עיתונים וחוקים ישנים, כולל דפוס רש״י."),
                ("ספרות", "פרוזה ושירה בדפוס, בלי ניקוד."),
                ("מנוקד", "טקסט עם ניקוד.")),
    "desktop_win": "ל־Windows ‏64 ביט.",
    "win_warn_title": "Windows יציג אזהרה — איך ממשיכים?",
    "win_warn": "המתקין עוד לא חתום בחתימת קוד. כשתופיע אזהרה של SmartScreen, בדקו את הקובץ מול ה־SHA-256 שלמעלה, ואז לחצו על More info ועל Run anyway.",
    "desktop_new": "מה חדש ב־{version}",
    "android_title": "אנדרואיד (גרסת בטא)",
    "android_get": "הורדת APK",
    "android_checksum": "קובץ SHA-256",
    "android_offline": "לאפליקציה אין הרשאת אינטרנט.",
    "android_install": "הוראות התקנה",
    "android_steps": (
        "הורידו את קובץ ה־APK ופתחו אותו בטלפון.",
        "אם Android מבקשת הרשאה, פתחו את ההגדרות ואפשרו זמנית התקנה ממקור זה לדפדפן או למנהל הקבצים שממנו פתחתם את הקובץ. ב־Android 7 ההרשאה נקראת ״מקורות לא מוכרים״ ומופיעה בהגדרות האבטחה.",
        "חזרו להתקנה. בסיום אפשר לכבות שוב את ההרשאה. מי שכבר התקין את גרסת הבטא הקודמת יכול לעדכן בלי להסיר אותה.",
    ),
    "proof_dl": "הורדה ל־{os}",
    "older": "גרסאות קודמות",
    "package_steps": ("לדפוס ישן, לספרות או לדפוס מנוקד, מורידים את המודל פעם אחת: <code>heocr --download-model old-print</code> (או <code>modern-literature</code>, <code>pointed</code>).",
                      "הפקודה מורידה את המודל הנבחר ואת קורא השורות המשותף, כ־31 MB.",
                      "לאחר מכן בוחרים באותו שם עם <code>--ocr-model</code>."),
})


def notes(summary: str, body: str, ident: str = "") -> str:
    """The site's collapsed box (the benchmarks page's notes box)."""
    ident = f' id="{ident}"' if ident else ""
    return (f'<details class="benchmark-notes"{ident}><summary>{escape(summary)}</summary>'
            f'<div class="benchmark-notes-body">{body}</div></details>\n')


def android_card(lang: str) -> str:
    text = T[lang]
    apk = f"{DESKTOP_REPO}/releases/download/{ANDROID_TAG}/{ANDROID_APK}"
    release = f"{DESKTOP_REPO}/releases/tag/{ANDROID_TAG}"
    steps = "".join(f"<li>{escape(step)}</li>" for step in text["android_steps"])
    install = notes(text["android_install"], f"<ol>{steps}</ol>")
    return (
        f'<article class="card" id="android"><h3>{escape(text["android_title"])}</h3>\n'
        f'<p><bdi dir="ltr">v{ANDROID_VERSION} · Android 7.0+ · ARM64 · {ANDROID_MB} MB</bdi></p>\n'
        f'<p>{escape(text["android_offline"])}</p>\n'
        f'<div class="row"><a class="btn primary" href="{apk}">{escape(text["android_get"])}</a>'
        f'<a href="{apk}.sha256">{escape(text["android_checksum"])}</a>'
        f'<a href="{release}">{escape(text["notes"])}</a></div>\n'
        f'{install}<p class="note">SHA-256 <code style="display: block; white-space: normal; word-break: break-all" '
        f'dir="ltr">{ANDROID_SHA256}</code></p></article>\n'
    )


def page(lang: str) -> str:
    raw = T[lang]
    text = {key: escape(value) if isinstance(value, str) else value for key, value in raw.items()}
    older = [r for r in MODEL_RELEASES if r[2] in ("phist-v10", "phist-full-v11", "phist-full-v10")]
    model_cards = []
    for title, version, anchor, description, hub, doi, result, result_label in older:
        benchmark = f'<a href="{result}">{text[result_label]}</a>' if result else ""
        model_cards.append(
            f'<div class="card" id="{anchor}"><h3><bdi dir="ltr">{title} {version}</bdi></h3>'
            f'<p>{text[description]}</p>'
            f'<div class="row"><a href="{hub}/tree/{version}">Hugging Face</a>'
            f'<a href="https://doi.org/{doi}">Zenodo</a>{benchmark}</div></div>\n'
        )
    choices = "".join(f"<li><strong>{escape(name)}:</strong> {escape(line)}</li>\n" for name, line in raw["choices"])
    cards = ""
    for platform, note, name, digest in DESKTOP_DOWNLOADS if DESKTOP_READY else ():
        warn = notes(raw["win_warn_title"], f'<p>{escape(raw["win_warn"])}</p>') if platform == "Windows" else ""
        cards += (f'<div class="card" id="{platform.lower()}"><h3><bdi dir="ltr">{platform} {DESKTOP_VERSION}</bdi></h3><p>{text[note]}</p>'
                  f'<div class="row"><a href="{DESKTOP_REPO}/releases/download/v{DESKTOP_VERSION}/{name}">'
                  f'{text["desktop_get"].replace("{file}", f"<bdi dir=\"ltr\">{name}</bdi>")}</a></div>'
                  f'<p class="note">SHA-256 <code style="display: block; white-space: normal; word-break: break-all" dir="ltr">{digest}</code></p>{warn}</div>\n')
    proof = PROOFREADER["tag"].removeprefix("v")
    proof_links = f'<a href="proofreader.html">{text["proof_go"]}</a>' + "".join(
        f'<a href="{PROOFREADER_REPO}/releases/download/{PROOFREADER["tag"]}/{escape(PROOFREADER[system]["name"])}">'
        f'{text["proof_dl"].replace("{os}", label)}</a>'
        for system, label in (("windows", "Windows"), ("macos", "Mac")) if PROOFREADER.get(system)
    )
    proofreader = (
        f'<h3 id="proofreader">{text["proof_title"]}</h3>\n'
        f'<div class="card"><h3><bdi dir="ltr">HeOCR Proofreader {proof}</bdi></h3><p>{text["proof_what"]}</p>'
        f'<div class="row">{proof_links}</div></div>\n'
    )
    desktop_status = (f'<p><a href="{DESKTOP_REPO}/releases/tag/v{DESKTOP_VERSION}">{text["desktop_new"].replace("{version}", DESKTOP_VERSION)}</a></p>\n'
                      if DESKTOP_READY else f'<p>{text["desktop_staging"]} <a href="{DESKTOP_REPO}/releases">{text["releases"]}</a></p>\n')
    steps = "".join(f"<li>{s}</li>\n" for s in raw["package_steps"])
    tess = text["instructions"].replace("Tesseract 5", '<a href="' + TESSERACT + '">Tesseract 5</a>', 1)
    advanced = (f'<p>{tess}</p>\n'
                f'<pre class="quick-start"><code>{escape(QUICK_START)}</code></pre>\n<p class="note">{text["quick_start_file"]}</p>')
    previous = (f'<div class="grid">\n{"".join(model_cards)}</div>\n<h3 id="variants">{text["variants"]}</h3>\n<p>{text["variants_text"]}</p>')
    return (
        shell.head(lang, text["title"], text["about"], "download")
        + shell.header(lang, "download")
        + '<main id="main" class="wrap doc">\n'
        + shell.page_head(text["title"], f'<p class="lede">{text["about"]}</p>')
        + f'<section id="apps">\n<h2>{text["apps"]}</h2>\n'
        + f'<h3 id="desktop">{text["desktop_title"]}</h3>\n<p>{text["desktop_what"]}</p>\n<div class="grid">\n{cards}</div>\n'
        + desktop_status
        + cta.download_lead(lang)
        + android_card(lang)
        + proofreader
        + '</section>\n'
        + f'<section id="quick-start">\n<h2>{text["quick_start"]}</h2>\n<p>{text["package_text"]}</p>\n'
          f'<p>{text["package_install"]}</p>\n<pre class="quick-start"><code>{escape(PACKAGE_INSTALL)}</code></pre>\n'
          f'<ul>\n{steps}</ul>\n'
          f'<p><a href="{PACKAGE_PYPI}">PyPI</a> · <a href="{PACKAGE_REPO}/releases/tag/v{PACKAGE_VERSION}">{text["package_notes"]}</a> · <a href="{PACKAGE_REPO}">{text["package_repo"]}</a></p>\n</section>\n'
        + f'<section id="models">\n<h2>{text["models"]}</h2>\n{models_table.table(lang)}'
          + notes(raw["older"], previous, "older") + '</section>\n'
        + f'<section id="tesseract">\n' + notes(raw["advanced"], advanced) + '</section>\n'
        + f'<p><a href="benchmarks.html">{text["benchmarks"]}</a></p>\n'
        + "</main>\n"
        + shell.footer([f'<p><a href="privacy.html">{text["privacy"]}</a></p>'], lang)
        + shell.tail(lang)
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang, path in (("he", ROOT / "download.html"), ("en", ROOT / "en" / "download.html")):
        s = page(lang)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_download.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

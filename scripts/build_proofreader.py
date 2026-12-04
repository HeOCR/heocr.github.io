"""Build the Hebrew and English Proofreader pages and the printable Hebrew sheet."""

from __future__ import annotations

import argparse
from html import escape as e
import json
from pathlib import Path
import re
import urllib.request

import shell

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "proofreader"
REPO = "HeOCR/heocr-proofreader"
RELEASES = f"https://github.com/{REPO}/releases"
SHEET = "tester-questions.pdf"
PHOTOS = (("open-a-book.webp", 1160, 405), ("correct-a-word.webp", 1160, 760))
COPY = {
    "he": {
        "title": "HeOCR Proofreader",
        "intro": "‏HeOCR Proofreader היא תוכנה להגהת ספרים סרוקים בעברית. פותחים קובץ PDF או תמונות, והתוכנה מכינה טיוטת טקסט על המחשב. משווים את הטיוטה לסריקה שלצדה, רואים איפה נמצאת כל מילה ומתקנים לפי הדפוס. אחרי ההגהה שומרים את הספר כקובץ Word.",
        "download": "הורדה והתקנה",
        "download_win": "הורדה ל־Windows",
        "download_mac": "הורדה ל־Mac",
        "availability": "קובצי ההתקנה יהיו זמינים בעמוד הגרסה.",
        "win": "פתחו את קובץ ההתקנה במחשב עם Windows ‏64 ביט (x64) ופעלו לפי ההוראות שיופיעו.",
        "smartscreen": "אם מופיע החלון הכחול ‎Windows protected your PC‎, ודאו שהקובץ הורד מעמוד הגרסה ושה־SHA-256 שלו תואם לערך שלמטה. לחצו על ‎More info‎ ואז על ‎Run anyway‎.",
        "mac": "אותו קובץ מתאים ל־Mac עם שבב Apple ול־Mac עם מעבד Intel. פתחו את קובץ ה־DMG וגררו את HeOCR Proofreader לתיקייה Applications. בפתיחה הראשונה ייתכן ש־macOS יבקש אישור לפתוח תוכנה שהורדתם מהאינטרנט. לחצו על „פתח”.",
        "release": "עמוד הגרסה ב־GitHub",
        "checksum": "בדיקת SHA-256",
        "steps": "צעדים ראשונים",
        "actions": (
            "הורידו אחד מהקבצים לניסיון, ופתחו את HeOCR Proofreader.",
            "לחצו על „פתיחת ספר” ובחרו את קובץ ה־PDF שהורדתם.",
            "כשהטיוטה מופיעה, לחצו על מילה והשוו אותה לסריקה.",
            "תקנו לפי מה שמודפס, גם אם האיות ישן, ובסיום לחצו על „קראתי את העמוד”.",
            "שמרו ל־Word ובדקו שגם שם סדר הטקסט והפסקאות נכון.",
        ),
        "captions": ("פתיחת ספר חדש מהספרייה.", "מילה מסומנת בטיוטה ובסריקה בזמן ההגהה."),
        "samples": "הקבצים לניסיון",
        "pick": "הסריקות כאן הן של יצירות בנחלת הכלל. בחרו קובץ שונה מזה שבחרו שאר המשתתפים. אפשר להתחיל בעמוד אחד ולציין עד איפה הגעתם.",
        "pdf": "הורדת קובץ PDF",
        "pages": "עמודים",
        "source": "סריקת המקור",
        "limits": "מגבלות שכדאי להכיר",
        "limits_text": "ניקוד יכול להישמט או להופיע במקום שגוי. בשירה עם הערות, בדקו שההערות שייכות לשורות הנכונות וששורות השיר נשמרו כיחידות נפרדות. מספר של בית בשיר עלול להיקרא כסימן הערה. כששני טורים קרובים, הטיוטה עלולה לערבב ביניהם. עברו על הטיוטה מול הסריקה לפני השמירה ל־Word.",
        "privacy": "תרומת עמודים",
        "donation": (
            "‏HeOCR Proofreader שולחת עמוד רק אם הסכמתם לתרום וסימנתם שהספר בנחלת הכלל.",
            "נשלחים תמונת העמוד; הטקסט כפי שתיקנתם אותו, עם סוגי השורות, מספרי הפסקאות וסימני ההערות; סוג הדפוס; שם הספר כפי שהקלדתם אותו (ריק אם לא הקלדתם); גרסאות האפליקציה ונוסח ההסכמה; ומזהה עמוד אקראי. לא נשלחים שם ולא כתובת דואר אלקטרוני.",
            "עמודים שנתרמו משוחררים ברישיון CC0, ועמוד משוחרר רק אחרי שבדקנו שהספר שלו בנחלת הכלל.",
            "בחירה ב„לא” באפליקציה מוחקת את העמודים שממתינים לשליחה ומפסיקה את השליחה.",
        ),
        "privacy_link": "HeOCR Proofreader: מה היא שולחת",
        "feedback": "שמונה שאלות אחרי הניסיון",
        "reply": "שלחו לשי את התשובות בהודעה, גם אם ניסיתם רק עמוד אחד.",
        "sheet": "הורדת דף השאלות (PDF)",
        "questions": (
            "באיזה מחשב ובאיזה קובץ השתמשתם?",
            "איפה עצרתם, ומה גרם לכם לעצור שם?",
            "מה חיפשתם ולא מצאתם?",
            "האם הטיוטה שינתה מילה או סימן שהיו נכונים בדפוס? אפשר לתת דוגמה?",
            "האם מצאתם מילה או שורה מהסריקה שחסרה בטיוטה?",
            "איך נראה הקובץ ששמרתם ב־Word? מה היה בו שונה מהסריקה?",
            "כמה זמן לקחה הגהה של עמוד אחד?",
            "האם הייתם ממשיכים להשתמש בתוכנה לספר שלם? למה?",
        ),
    },
    "en": {
        "title": "HeOCR Proofreader",
        "intro": "HeOCR Proofreader helps you proofread scanned Hebrew books. Open a PDF or a set of images and the app prepares a draft on your computer. Compare it with the scan alongside it, locate each word and correct the draft to match the print. When you finish proofreading, save the book as a Word file.",
        "download": "Download and install",
        "download_win": "Download for Windows",
        "download_mac": "Download for Mac",
        "availability": "The installers will be available on the release page.",
        "win": "Open the installer on a 64-bit Windows (x64) computer and follow the instructions on screen.",
        "smartscreen": "If the blue Windows protected your PC window opens, verify that you downloaded the file from the release page and that its SHA-256 matches the value below. Click More info, then Run anyway.",
        "mac": "The same file works on Mac computers with Apple silicon and Intel processors. Open the DMG and drag HeOCR Proofreader into Applications. When you first start it, macOS may ask whether to open an app downloaded from the Internet. Click Open.",
        "release": "Release on GitHub",
        "checksum": "Check the SHA-256",
        "steps": "First steps",
        "actions": (
            "Download a trial file below and open HeOCR Proofreader.",
            "Click Open a book and choose the PDF you downloaded.",
            "When the draft appears, click a word and compare it with the scan.",
            "Correct the draft to match the print, including its spelling, and click I’ve read this page when you finish.",
            "Save to Word and check that the reading order and paragraphs carry over.",
        ),
        "captions": ("Opening a new book from the library.", "A selected word in the draft and the scan."),
        "samples": "Trial files",
        "pick": "The scans below are of works in the public domain. Choose a different file from the other participants. You can start with one page and say how far you got.",
        "pdf": "Download PDF",
        "pages": "pages",
        "source": "Original scan",
        "limits": "Known limits",
        "limits_text": "Vowel points (niqqud) can be missing or attached to the wrong letters. In verse with notes, check that the notes stay with the correct lines and the verse keeps its line breaks. A stanza number can be mistaken for a footnote mark. The draft may mix up columns that sit close together. Compare the draft with the scan before saving to Word.",
        "privacy": "Donating pages",
        "donation": (
            "HeOCR Proofreader sends a page only if you agreed to donate and marked the book as public domain.",
            "It sends the page's picture; the text as you corrected it, with line types, paragraph numbers and footnote marks; the kind of print; the book's title as you typed it (empty if you typed none); the versions of the app and of the consent text; and a random page ID. No name and no email address are sent.",
            "Donated pages are released under CC0, and a page is released only after we have checked that its book is in the public domain.",
            "Choosing “No” in the app clears the pages waiting to be sent and stops further sending.",
        ),
        "privacy_link": "HeOCR Proofreader: what it sends",
        "feedback": "Eight questions after the trial",
        "reply": "Send your answers to Shay in a message, even if you only tried one page.",
        "sheet": "Download the questions (Hebrew PDF)",
        "questions": (
            "Which computer and trial file did you use?",
            "Where did you stop, and what made you stop there?",
            "What did you look for and have trouble finding?",
            "Did the draft change a word or mark that was correct in the print? Can you give an example?",
            "Did you find a word or line in the scan that was missing from the draft?",
            "How did the Word file look? What differed from the scan?",
            "How long did you spend proofreading one page?",
            "Would you keep using the app for a whole book? Why?",
        ),
    },
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def items(values: tuple[str, ...]) -> str:
    return "\n".join(f"<li>{e(value)}</li>" for value in values)


def downloads(lang: str, version: dict) -> str:
    copy = COPY[lang]
    blocks = []
    for platform, title in (("windows", "Windows"), ("macos", "Mac")):
        suffix = "win" if platform == "windows" else "mac"
        asset = version[platform]
        blocks.append(f'<article class="card"><h3 dir="ltr">{title}</h3><p>{e(copy[suffix])}</p>')
        if asset:
            url = f'{RELEASES}/download/{version["tag"]}/{asset["name"]}'
            size = round(asset["size"] / 1_000_000)
            blocks.append(f'<a class="btn primary" href="{e(url)}">{e(copy["download_" + suffix])} '
                          f'· <bdi>{size} MB</bdi></a>')
            if platform == "windows" and not asset["signed"]:
                blocks.append(f'<p>{e(copy["smartscreen"])}</p>')
            blocks.append(f'<details><summary>{e(copy["checksum"])}</summary>'
                          f'<p class="checksum"><code dir="ltr">{e(asset["sha256"])}</code></p></details>')
        else:
            blocks.append(f'<p class="note">{e(copy["availability"])}</p>')
        blocks.append("</article>")
    links = f'<p><a href="{RELEASES}/tag/{version["tag"]}">{e(copy["release"])}</a></p>' if all(
        version[platform] for platform in ("windows", "macos")
    ) else ""
    return '<div class="download-row">\n' + "\n".join(blocks) + "\n</div>\n" + links


def sample_cards(lang: str, samples: list[dict]) -> str:
    copy, base = COPY[lang], f"{shell.prefix(lang)}assets/proofreader"
    cards = []
    for row in samples:
        local = row[lang]
        label = e(f'{copy["pdf"]} · {local["title"]}')
        cards.append(
            f'<article class="card"><h3>{e(local["title"])}</h3>'
            f'<p class="meta">{e(local["author"])} · {row["year"]} · {row["pages"]} {copy["pages"]}</p>'
            f'<p>{e(local["feature"])}</p><p>{e(local["look"])}</p>'
            f'<p class="meta">{e(local["time"])}</p><div class="row">'
            f'<a href="{base}/samples/{e(row["file"])}" aria-label="{label}" download>{copy["pdf"]}</a>'
            f'<a href="{e(row["source"])}">{copy["source"]} ({e(row["archive"])})</a></div></article>'
        )
    return '<div class="grid">\n' + "\n".join(cards) + "\n</div>"


def section(copy: dict, key: str, body: str) -> str:
    return f'<section id="{key}"><h2>{e(copy[key])}</h2>\n{body}\n</section>\n'


def page(lang: str, version: dict, samples: list[dict]) -> str:
    t, base = COPY[lang], f"{shell.prefix(lang)}assets/proofreader"
    title = t["title"]
    head = shell.head(lang, e(title), e(t["intro"]), "proofreader")
    head = head.replace("</head>", f'<link rel="stylesheet" href="{base}/proofreader.css">\n</head>')
    pictures = "".join(
        f'<figure><img src="{base}/{name}" alt="{e(caption)}" width="{width}" height="{height}" loading="lazy">'
        f'<figcaption>{e(caption)}</figcaption></figure>'
        for (name, width, height), caption in zip(PHOTOS, t["captions"], strict=True) if (ASSETS / name).is_file()
    )
    donations = "\n".join(f"<p>{e(p)}</p>" for p in t["donation"])
    privacy = f'<p><a href="privacy.html#proofreader">{e(t["privacy_link"])}</a></p>'
    sheet = f'<p><a class="btn" href="{base}/{SHEET}" download>{e(t["sheet"])}</a></p>' if (ASSETS / SHEET).is_file() else ""
    return (
        head + shell.header(lang, "proofreader", nav_items=("download", "rights"))
        + shell.page_head(f'<bdi>{e(title)}</bdi>', f'<p class="lede">{e(t["intro"])}</p>')
        + '<main class="wrap doc proofreader" id="main">\n'
        + section(t, "download", downloads(lang, version))
        + section(t, "steps", f'<ol>\n{items(t["actions"])}\n</ol>\n<div class="figures">{pictures}</div>')
        + section(t, "samples", f'<p>{e(t["pick"])}</p>\n' + sample_cards(lang, samples))
        + section(t, "limits", f'<p>{e(t["limits_text"])}</p>')
        + section(t, "privacy", donations + privacy)
        + section(t, "feedback", f'<p>{e(t["reply"])}</p><ol>\n{items(t["questions"])}\n</ol>{sheet}')
        + "</main>\n" + shell.footer([], lang) + shell.tail(lang)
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


def check_release(version: dict, samples: list[dict]) -> None:
    """Check publishable assets against the public release and site files."""
    if not (version["windows"] and version["macos"]):
        raise SystemExit("Both final installers need their release sizes and SHA-256 values.")
    if len(samples) != 8 or len({row["file"] for row in samples}) != 8:
        raise SystemExit("Eight distinct trial PDFs are required.")
    for row in samples:
        if not 8 <= row["pages"] <= 12 or row["year"] >= 1929:
            raise SystemExit(f'Unsupported trial excerpt: {row["file"]}')
        if not (ASSETS / "samples" / row["file"]).is_file():
            raise SystemExit(f'Missing trial excerpt: {row["file"]}')
    for name in (*(photo[0] for photo in PHOTOS), SHEET):
        if not (ASSETS / name).is_file():
            raise SystemExit(f"Missing page asset: {name}")
    for folder in (ROOT, ROOT / "en"):
        if 'id="proofreader"' not in (folder / "privacy.html").read_text(encoding="utf-8"):
            raise SystemExit("Merge the approved Proofreader privacy text before the download page.")
    url = f'https://api.github.com/repos/{REPO}/releases/tags/{version["tag"]}'
    with urllib.request.urlopen(url, timeout=20) as response:
        release = json.load(response)
    if release["draft"]:
        raise SystemExit("The GitHub release must be public.")
    assets = {asset["name"]: asset for asset in release["assets"] if asset["state"] == "uploaded"}
    for platform, extension in (("windows", ".msi"), ("macos", ".dmg")):
        pin = version[platform]
        actual = assets.get(pin["name"], {})
        digest = f'sha256:{pin["sha256"]}'
        if (not pin["name"].endswith(extension) or (extension == ".dmg" and "-adhoc" in pin["name"])
                or not re.fullmatch("[0-9a-f]{64}", pin["sha256"]) or pin["size"] <= 0
                or actual.get("size") != pin["size"] or actual.get("digest") != digest):
            raise SystemExit(f'GitHub does not have the pinned installer: {pin["name"]}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--check-release", action="store_true")
    mode.add_argument("--sheet-html", action="store_true")
    args = parser.parse_args()
    if args.sheet_html:
        print(sheet_html())
        return
    version, samples = (read_json(ASSETS / name) for name in ("releases.json", "samples.json"))
    if args.check_release:
        check_release(version, samples)
    for lang in shell.LANGS:
        file = ROOT / shell.site_path(lang, "proofreader")
        content = page(lang, version, samples)
        if args.check or args.check_release:
            if not file.exists() or file.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Out of date: {file.relative_to(ROOT)}. Run python3 scripts/build_proofreader.py.")
        else:
            file.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()

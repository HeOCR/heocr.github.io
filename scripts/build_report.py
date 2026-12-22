"""Build the "report a problem" pages (report.html, en/report.html). The apps open them for people with no mail program.

    python3 scripts/build_report.py           # write the pages
    python3 scripts/build_report.py --check   # exit 1 if a page is out of date

There is no form: the person writes from their own mail and sends it themselves.
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EMAIL = "heocrproject@gmail.com"
e = html.escape

T = {
    "he": {
        "title": "דיווח על בעיה", "desc": "איך לדווח במייל על בעיה באפליקציות של HeOCR.",
        "lede": "משהו לא עובד? כתבו לנו במייל.",
        "button": "כתיבת מייל", "subject": "בעיה ב־HeOCR",
        "how": ("איך כותבים", "הכפתור פותח מייל חדש עם השאלות שלמטה. לא נפתח? שלחו מייל מכל מקום שנוח לכם, גם מהדפדפן, אל הכתובת הזאת:"),
        "what": "מה לכתוב",
        "questions": ("מה עשיתם?", "מה קרה?", "מה ציפיתם שיקרה?", "באיזו אפליקציה ובאיזו גרסה?", "באיזה מחשב או טלפון?"),
        "who": "את המיילים קורא צוות HeOCR, בעזרת עוזר בינה מלאכותית (Claude של Anthropic).",
        "private": ("מה לא לשלוח", "נא לא לצרף מסמכים פרטיים, ולא צילומי מסך שרואים בהם מסמך כזה. ברוב המקרים מספיק לתאר במילים."),
    },
    "en": {
        "title": "Report a problem", "desc": "How to report a problem in the HeOCR apps by email.",
        "lede": "Something isn't working? Email us.",
        "button": "Write an email", "subject": "A problem in HeOCR",
        "how": ("How to write", "The button opens a new email with the questions below. If nothing opens, write from any mail you use, including in the browser, to this address:"),
        "what": "What to write",
        "questions": ("What did you do?", "What happened?", "What did you expect to happen?", "Which app, and which version?", "Which computer or phone?"),
        "who": "The HeOCR team reads these emails, with the help of an AI assistant (Claude, by Anthropic).",
        "private": ("What not to send", "Please don't attach private documents, or screenshots that show one. A description in words is usually enough."),
    },
}


def page(lang: str) -> str:
    t = T[lang]
    body = "\r\n".join(line for q in t["questions"] for line in (q, "")) + "\r\n" + t["private"][1].split(",")[0].rstrip(".") + "."
    mail = f"mailto:{EMAIL}?subject={quote(t['subject'], safe='')}&body={quote(body, safe='')}"
    return "".join([
        shell.head(lang, e(t["title"]), e(t["desc"]), "report"), shell.header(lang, "report"),
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>'),
        '<main id="main" class="wrap doc">\n',
        f'<p style="margin-top:28px"><a class="btn primary" href="{e(mail)}">{e(t["button"])}</a></p>\n',
        f'<section>\n<h2>{e(t["how"][0])}</h2>\n<p>{e(t["how"][1])}</p>\n<p><strong><bdi dir="ltr">{EMAIL}</bdi></strong></p>\n<p>{e(t["who"])}</p>\n</section>\n',
        f'<section>\n<h2>{e(t["what"])}</h2>\n<ul>\n' + "".join(f"<li>{e(q)}</li>\n" for q in t["questions"]) + "</ul>\n</section>\n",
        f'<section>\n<h2>{e(t["private"][0])}</h2>\n<p>{e(t["private"][1])}</p>\n</section>\n</main>\n',
        shell.footer(['<p><a href="./">HeOCR</a></p>'], lang), shell.tail(lang),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang, path in (("he", ROOT / "report.html"), ("en", ROOT / "en" / "report.html")):
        s = page(lang)
        if not a.check:
            path.write_text(s, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != s:
            stale.append(str(path.relative_to(ROOT)))
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_report.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

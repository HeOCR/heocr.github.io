"""Build the "report a problem" pages (report.html, en/report.html). Phones open these pages in the browser.

    python3 scripts/build_report.py           # write the pages
    python3 scripts/build_report.py --check   # exit 1 if a page is out of date

The email fallback also works without JavaScript.
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path
from urllib.parse import quote, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EMAIL = "heocrproject@gmail.com"
e = html.escape

T = {
    "he": {
        "title": "דיווח על בעיה", "desc": "דיווח על בעיה באפליקציות של HeOCR או באתר.",
        "lede": "כתבו באיזו אפליקציה השתמשתם ומה ניסיתם לעשות.",
        "what": "מה קרה?", "email": "כתובת מייל לתשובה (לא חובה)",
        "send": "שליחה", "sending": "שולחים…", "sent": "הדיווח נשלח, תודה! מספר הדיווח",
        "failed": "לא הצלחנו לאשר שהדיווח נשלח. אפשר לנסות שוב או לשלוח במייל למטה.",
        "note": "למה שכתבתם נוסיף שהדיווח הגיע מהאתר וקוד אקראי למניעת כפילויות.",
        "who": "צוות HeOCR קורא את הדיווחים בעזרת עוזר בינה מלאכותית.", "privacy": "פרטיות",
        "alternative": "מעדיפים לשלוח במייל?", "mail": "פתיחה בתוכנת המייל שלי",
        "gmail": "כתיבה ב־Gmail", "subject": "בעיה ב־HeOCR",
        "copy": "העתקת הטקסט", "address": "העתקת הכתובת", "copied": "הועתק",
        "manual": "סמנו והעתיקו ידנית.", "hint": "לא נפתח כלום? אפשר להעתיק את הטקסט או לכתוב ב־Gmail.",
    },
    "en": {
        "title": "Report a problem", "desc": "Report a problem with a HeOCR app or the website.",
        "lede": "Tell us which app you used and what you were trying to do.",
        "what": "What happened?", "email": "Email for a reply (optional)",
        "send": "Send", "sending": "Sending…", "sent": "Sent, thank you! Report number",
        "failed": "We couldn’t confirm delivery. Try again or use email below.",
        "note": "We include what you enter, the fact that you used this site and a random code to prevent duplicates.",
        "who": "The HeOCR team reads reports with help from an AI assistant.", "privacy": "Privacy",
        "alternative": "Prefer email?", "mail": "Open in my mail app",
        "gmail": "Write in Gmail", "subject": "A problem in HeOCR",
        "copy": "Copy text", "address": "Copy address", "copied": "Copied",
        "manual": "Select and copy manually.", "hint": "Nothing opened? Copy the text, or write in Gmail.",
    },
}


def page(lang: str) -> str:
    t = T[lang]
    template = t["what"] + "\n\n" + t["lede"]
    body = template.replace("\n", "\r\n")
    mail = f"mailto:{EMAIL}?" + urlencode({"subject": t["subject"], "body": body}, quote_via=quote)
    gmail = "https://mail.google.com/mail/?" + urlencode(
        {"view": "cm", "fs": "1", "to": EMAIL, "su": t["subject"], "body": body}, quote_via=quote)
    prefix = shell.prefix(lang)
    return "".join([
        shell.head(lang, e(t["title"]), e(t["desc"]), "report"), shell.header(lang, "report"),
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>'),
        f"""<main id="main" class="wrap report">
<form id="report-form" hidden autocomplete="off">
  <label for="message">{e(t["what"])}</label>
  <textarea id="message" dir="auto" rows="5" required maxlength="4000"></textarea>
  <label for="email">{e(t["email"])}</label>
  <input id="email" type="email" dir="ltr" maxlength="254" pattern=".+@.+[.].+">
  <p class="note">{e(t["note"])}</p>
  <button class="btn primary" type="submit" data-sending="{e(t["sending"])}">{e(t["send"])}</button>
</form>
<p id="receipt" role="status" data-sent="{e(t["sent"])}" data-failed="{e(t["failed"])}"></p>
<p class="note">{e(t["who"])} <a href="privacy.html#reports">{e(t["privacy"])}</a></p>
<details id="alternative" open>
  <summary>{e(t["alternative"])}</summary>
  <p><bdi dir="ltr" id="address">{EMAIL}</bdi></p>
  <p id="template">{e(template)}</p>
  <div class="report-actions">
    <button class="btn" hidden data-copy="address">{e(t["address"])}</button>
    <button class="btn" hidden data-copy="message">{e(t["copy"])}</button>
    <a class="btn" id="mail" href="{e(mail)}">{e(t["mail"])}</a>
    <a class="btn" href="{e(gmail)}" target="_blank" rel="noreferrer">{e(t["gmail"])}</a>
  </div>
  <p class="note" id="feedback" role="status" data-copied="{e(t["copied"])}" data-manual="{e(t["manual"])}" data-hint="{e(t["hint"])}"></p>
</details>
</main>
<script src="{prefix}{shell._versioned('report.js')}"></script>
""",
        shell.footer(lang), shell.tail(lang),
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

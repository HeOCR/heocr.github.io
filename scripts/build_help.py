"""Build the help page ("I want to help!"): help.html and en/help.html, from help/packages.json.

  python3 scripts/build_help.py          # write the pages
  python3 scripts/build_help.py --check  # fail if a written page differs
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from html import escape as e
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cta  # noqa: E402
import openlb  # noqa: E402
import sentence  # noqa: E402
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "help" / "packages.json"
VERBS = ("print", "write")
DEVICES = ("phone", "scanner", "copier")
SIZES = (2, 5, 10, 15, 20, 30)

STR = {
    "he": {
        "title": "אני רוצה לעזור!",
        "desc": "עזרו ללמד מחשבים לקרוא עברית: מדפיסים כמה עמודים, מצלמים או סורקים, ומעלים.",
        "lead_in": "אני רוצה", "pages": "עמודים",
        "verb_label": "מה עושים", "device_label": "במה", "size_label": "כמה עמודים",
        "verb": {"print": "להדפיס ולצלם", "write": "להדפיס ולכתוב"},
        "device": {"phone": "בטלפון", "scanner": "בסורק", "copier": "במכונת צילום"},
        "print_step": "הורידו את הקובץ והדפיסו אותו על נייר A4, בגודל מלא (100%), בצד אחד של הדף.",
        "write_step": "הורידו את הקובץ, הדפיסו על נייר A4 בגודל מלא (100%), והעתיקו בכתב ידכם את הטקסט המודפס במקום המסומן.",
        "cover": "את דף ההוראות, הראשון בקובץ, אין צורך לצלם.", "sheets": "{n} עמודים ודף הוראות",
        "capture": {
            "phone": "צלמו כל עמוד בנפרד בטלפון. כל הדף צריך להיכנס לתמונה, כולל הקוד שעליו. צילום רגיל מספיק.",
            "scanner": "סרקו את העמודים בסורק, כל עמוד בנפרד. כל הדף צריך להופיע, כולל הקוד שעליו.",
            "copier": "סרקו את העמודים במכונת הצילום, כל עמוד בנפרד. אם המכונה רק מעתיקה, צלמו או סרקו את ההעתק. הקוד צריך להופיע.",
        },
        "upload_step": "העלו את הקבצים, מהטלפון או מהמחשב.",
        "get": "הורדת החבילה (PDF)", "another": "חבילה אחרת", "upload": "להעלאת התמונות", "package": "חבילה", "soon": "ההעלאה תיפתח ביום ראשון בבוקר.",
        "none": "החבילה לבחירה הזאת עוד בהכנה. נסו מספר עמודים אחר או חזרו בקרוב.",
        "fine": "ההשתתפות מגיל 18. אין צורך בשם, בטלפון או בדואר אלקטרוני. התמונות שתעלו ישוחררו לציבור ברישיון CC0, אחרי שתאשרו זאת בעמוד ההעלאה.",
        "why": "למה זה עוזר? כדי לקרוא סריקות וצילומים בעברית צריך הרבה דוגמאות של דפים אמיתיים, ממדפסות, טלפונים וסורקים שונים.",
        "noscript": "העמוד בוחר חבילה בעזרת JavaScript. הפעילו אותו כדי להוריד חבילה.",
        "footer": "HeOCR: קוד, מודלים ונתונים פתוחים לקריאת עברית.",
    },
    "en": {
        "title": "I want to help!",
        "desc": "Help computers learn to read Hebrew: print a few pages, photograph or scan them, and upload.",
        "lead_in": "I want to", "pages": "pages",
        "verb_label": "What to do", "device_label": "With what", "size_label": "How many pages",
        "verb": {"print": "print and photograph", "write": "print and handwrite"},
        "device": {"phone": "with my phone", "scanner": "with a scanner", "copier": "with a photocopier"},
        "print_step": "Download the file and print it on A4 paper at full size (100%), one side of each sheet.",
        "write_step": "Download the file, print it on A4 at full size (100%), and copy the printed Hebrew text by hand in the marked space.",
        "cover": "The first sheet, the instructions, does not need to be photographed.", "sheets": "{n} pages and an instruction sheet",
        "capture": {
            "phone": "Photograph each page separately with your phone. The whole sheet must be in the picture, with its code. An ordinary photo is fine.",
            "scanner": "Scan the pages, each one separately. The whole sheet must show, with its code.",
            "copier": "Scan the pages on the photocopier, each one separately. If it only copies, photograph or scan the copy. The code must show.",
        },
        "upload_step": "Upload the files, from your phone or your computer.",
        "get": "Download the package (PDF)", "another": "Another package", "upload": "Upload your pages", "package": "Package", "soon": "Uploading opens on Sunday morning.",
        "none": "The package for this choice is still being prepared. Try another number of pages, or come back soon.",
        "fine": "For ages 18 and over. No name, phone number or email needed. The images you upload are released to the public under CC0, after you agree on the upload page.",
        "why": "Why does it help? Reading Hebrew scans and photos takes many examples of real pages, from different printers, phones and scanners.",
        "noscript": "This page chooses a package with JavaScript. Turn it on to download one.",
        "footer": "HeOCR: open code, models and data for reading Hebrew.",
    },
}


def load(path: Path = DATA) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    seen = set()
    for p in data["packages"]:
        if p["id"] in seen:
            raise SystemExit(f"{path.name}: package {p['id']} twice")
        seen.add(p["id"])
        if p["verb"] not in VERBS or p["size"] not in SIZES or not p["devices"] or set(p["devices"]) - set(DEVICES):
            raise SystemExit(f"{path.name}: package {p['id']}: unknown verb, size or device")
        if not p["url"].startswith("https://") or not p["code"]:
            raise SystemExit(f"{path.name}: package {p['id']}: needs a https url and a code")
    if data["upload"] is not None and not data["upload"].startswith("https://review.heocr.org/"):
        raise SystemExit(f"{path.name}: upload must be on review.heocr.org")
    for p in data["packages"]:                # review.heocr.org reads exactly this form (P print, W handwriting)
        m = re.fullmatch(r"([PW])-(\d\d)-(0[1-9]|[1-9]\d)", p["id"])
        if not m or m[1] != {"print": "P", "write": "W"}[p["verb"]] or int(m[2]) != p["size"]:
            raise SystemExit(f"{path.name}: package id {p['id']} does not match its verb and size")
    return data


def build(lang: str, data: dict) -> str:
    t = STR[lang]
    words = " ".join((
        e(t["lead_in"]),
        sentence.pick("verb", t["verb_label"], [(v, t["verb"][v]) for v in VERBS], "print"),
        sentence.pick("device", t["device_label"], [(d, t["device"][d]) for d in DEVICES], "phone"),
        sentence.pick("size", t["size_label"], [(str(n), str(n)) for n in SIZES], "5"),
        e(t["pages"]),
    ))
    steps = "".join(
        f'<ol data-steps="{v}-{d}"{"" if (v, d) == ("print", "phone") else " hidden"}>\n'
        f'<li>{e(t[v + "_step"])}</li>\n<li>{e(t["capture"][d])} {e(t["cover"])}</li>\n<li>{e(t["upload_step"])}</li>\n</ol>\n'
        for v in VERBS for d in DEVICES
    )
    upload = f'<a class="btn" id="upload" href="{e(data["upload"])}?lang={lang}">{e(t["upload"])}</a>' if data["upload"] and data["upload_open"] else ""
    soon = "" if data["upload_open"] else f'<p class="warn">{e(t["soon"])}</p>\n'
    main = (
        f'<div class="stage">\n<h1 class="sentence">{words}</h1>\n</div>\n<div class="under">\n{steps}'
        f'<div id="package" hidden>\n<p class="actions"><a class="btn primary" id="get" href="#" download>{e(t["get"])}</a>'
        f'<button class="btn" id="another" type="button">{e(t["another"])}</button></p>\n<p class="pkg" id="pkg-name"></p>\n</div>\n'
        f'<p class="warn" id="none" hidden>{e(t["none"])}</p>\n<noscript><p class="warn">{e(t["noscript"])}</p></noscript>\n'
        + (f'<p class="actions">{upload}</p>\n' if upload else soon)
        + f'<p class="fine">{e(t["fine"])}</p>\n<p class="fine">{e(t["why"])}</p>\n</div>\n'
        + (openlb.xlink(lang, "x_help_lead", "x_help", "open-leaderboard-submit.html") + "\n" if shell.OPEN_LB_LIVE else "")
        + cta.next_ask(lang, "help_next")
        + sentence.data_block("help-data", {"lang": lang, "labels": {"package": t["package"], "sheets": t["sheets"]}, "upload": data["upload"], "packages": data["packages"]})
    )
    return sentence.page(lang, "help", t["title"], t["desc"], main, [f'<p>{e(t["footer"])}</p>'], ["sentence.js", "help.js"], listed=shell.HELP_LIVE)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    data, stale = load(), []
    for lang in shell.LANGS:
        path = ROOT / shell.site_path(lang, "help")
        new = build(lang, data)
        if not path.exists() or path.read_text(encoding="utf-8") != new:
            if a.check:
                stale.append(path.name)
            else:
                path.write_text(new, encoding="utf-8")
    if stale:
        raise SystemExit(f"out of date: {', '.join(stale)}; run python3 scripts/build_help.py")


if __name__ == "__main__":
    main()

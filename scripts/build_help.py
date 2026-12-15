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
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cta  # noqa: E402
import sentence  # noqa: E402
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "help" / "packages.json"
VERBS = ("print", "write")
PRINT_SCAN_KINDS = {"fill_form": "FB", "scan_form": "FF", "scan_table": "T"}
PACK_PREFIX = {"print": "P", **PRINT_SCAN_KINDS}
PACK_ORIGINS = {"own_synthetic", "cc0", "public_domain"}
DIGEST = re.compile(r"[a-f0-9]{64}")
DEVICES = ("phone", "scanner", "copier")
SIZES = (2, 5, 10, 15, 20, 30)

STR = {
    "he": {
        "title": "אני רוצה לעזור!",
        "desc": "עזרו ללמד מחשבים לקרוא עברית: מדפיסים כמה עמודים, מצלמים או סורקים, ומעלים.",
        "lead_in": "אני רוצה", "pages": "עמודים",
        "verb_label": "מה עושים", "device_label": "במה", "size_label": "כמה עמודים",
        "verb": {"print": "להדפיס ולצלם", "write": "להדפיס ולכתוב", "fill_form": "למלא טופס ביד",
                 "scan_form": "להדפיס ולצלם טופס מלא", "scan_table": "להדפיס ולצלם טבלאות"},
        "device": {"phone": "בטלפון", "scanner": "בסורק", "copier": "במכונת צילום"},
        "print_step": "הורידו את הקובץ והדפיסו אותו על נייר A4, בגודל מלא (100%), בצד אחד של הדף.",
        "choose_genre": "לבחירת סוג הטקסט", "written_only": "צלמו או סרקו רק את דפי הכתיבה.",
        "write_step": "היכנסו עם Google או GitHub ובחרו סוג טקסט. בכל הורדה תקבלו טקסטים חדשים. הדפיסו על דפי A4 בצד אחד והעתיקו כל שורה לדף הכתיבה עם הקוד המתאים.",
        "fill_form_step": "הדפיסו על נייר A4 בגודל 100% או בהתאמה לעמוד. מלאו את הטופס לפי דף הערכים המצורף, בכתב ידכם. השתמשו רק בערכים שניתנו.",
        "scan_form_step": "הדפיסו את הטופס המלא על נייר A4 בגודל 100% או בהתאמה לעמוד.",
        "scan_table_step": "הדפיסו את הטבלאות על נייר A4 בגודל 100% או בהתאמה לעמוד.",
        "capture_only": "השאירו אצלכם את דפי הערכים וההוראות.",
        "capture_sheets": "{n} עמודים לצילום או לסריקה",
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
        "verb": {"print": "print and photograph", "write": "print and handwrite", "fill_form": "fill a blank form by hand",
                 "scan_form": "print and capture a filled form", "scan_table": "print and capture tables"},
        "device": {"phone": "with my phone", "scanner": "with a scanner", "copier": "with a photocopier"},
        "print_step": "Download the file and print it on A4 paper at full size (100%), one side of each sheet.",
        "choose_genre": "Choose a genre", "written_only": "Include only the sheets you wrote on.",
        "write_step": "Sign in with Google or GitHub and choose a genre. Each download gives you new texts. Print one-sided on A4 and copy each line onto the writing sheet with the matching code.",
        "fill_form_step": "Print on A4 at 100% or fit to page. Fill the form by hand using only the values on the attached copy sheet.",
        "scan_form_step": "Print the filled form on A4 at 100% or fit to page.",
        "scan_table_step": "Print the tables on A4 at 100% or fit to page.",
        "capture_only": "Capture the worksheet or table pages with their codes visible. Keep any instruction or values sheets for yourself.",
        "capture_sheets": "{n} pages to capture",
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


LABEL_URL = "https://review.heocr.org/contribute"
GITHUB_URL = "https://github.com/HeOCR"
CONTRIBUTING_URL = f"{GITHUB_URL}/heocr/blob/main/CONTRIBUTING.md"
DONATION_URL = ""

ICONS = {
    "print": '<path d="M7 9V3.5h10V9"/><rect x="3.5" y="9" width="17" height="8"/><path d="M7 14h10v6.5H7z"/><path d="M7 11.5h1.5"/>',
    "code": '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>',
    "label": '<rect x="3.5" y="4" width="17" height="16"/><path d="M7 9h6M7 13h4"/><path d="M13.5 15.5l2 2 4-4.5"/>',
    "donate": '<circle cx="12" cy="12" r="8.5"/><path d="M14.8 9.3c-.6-.9-1.6-1.3-2.8-1.3-1.6 0-2.8.8-2.8 2 0 2.9 5.8 1.4 5.8 4.2 0 1.2-1.2 2-2.9 2-1.3 0-2.4-.5-3-1.4M12 6.3V8M12 16.2v1.6"/>',
    "down": '<path d="M12 4v15M6 13l6 6 6-6"/>',
    "external": '<path d="M11 5H5v14h14v-6"/><path d="M14 4h6v6M20 4l-9 9"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.5 7.8-8 9-4.5-1.2-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "info": '<rect x="3.5" y="3.5" width="17" height="17"/><path d="M12 11v6M12 7v1"/>',
    # work tracks
    "synth": '<rect x="3.5" y="3.5" width="12" height="15"/><path d="M7 8h5M7 11.5h5M7 15h3"/><path d="M18.5 8.5v4M16.5 10.5h4M19 16v3M17.5 17.5h3"/>',
    "model": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
    "pen": '<path d="M4 20l1.5-4.5L16 5l3 3L8.5 18.5z"/><path d="M13.5 7.5l3 3"/>',
    "table": '<rect x="3.5" y="4.5" width="17" height="15"/><path d="M3.5 9.5h17M3.5 14.5h17M10 9.5v10"/>',
    "doc": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    "devices": '<rect x="2.5" y="5" width="13" height="10"/><path d="M1 18.5h16"/><rect x="17.5" y="8" width="5" height="11"/>',
    "bench": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
}

WAYS = {
    "he": {
        "lede": "HeOCR לומד לקרוא עברית מדפים אמיתיים, מקוד פתוח ומאנשים. בחרו את הדרך שמתאימה לכם.",
        "ways_label": "דרכים לעזור",
        "ways": [
            ("print", "print", "להדפיס ולצלם", "מדפיסים כמה עמודים, או מעתיקים אותם בכתב יד, ומצלמים או סורקים.", "צריך מדפסת"),
            ("dev", "code", "לעזור בפיתוח", "למי שכותבים קוד, מאמנים מודלים או עובדים עם נתונים.", "כותבים קוד"),
            ("label", "label", "לתייג ולדרג ברשת", "מהמחשב או מהטלפון, בלי להדפיס: מדרגים דוגמאות ובודקים שורות.", "מכל מכשיר"),
            ("donate", "donate", "לתרום כסף", "כל התרומה מיועדת להוצאות HeOCR.", "דרך עמותה"),
        ],
        "go": {"print": "להדפסה ולצילום", "dev": "למסלולי הפיתוח", "label": "לתיוג ברשת", "donate": "לתרומה"},
        # 1
        "p_h": "להדפיס ולצלם", "p_intro": "מדפיסים עמודים, או מדפיסים ומעתיקים אותם בכתב יד, ואז מצלמים או סורקים אותם.",
        # 2
        "d_h": "לעזור בפיתוח", "d_intro": "למי שכותבים קוד, מאמנים מודלים או עובדים עם נתונים. אלה מסלולי העבודה העיקריים שלנו:",
        "tracks": [
            ("synth", "נתונים סינתטיים טובים יותר", "מסמכים מחוללים שנראים אמיתיים, כתב יד, ואפקטים של סריקה וצילום."),
            ("model", "מודלים גדולים וחזקים יותר", "קורא גדול יותר שרץ על המכשיר, ומודל שפה־ראייה למסמכים למצב GPU כבד."),
            ("pen", "כתב יד", "קריאת עברית בכתב יד, כולל טפסים שמולאו ביד."),
            ("table", "טבלאות וטפסים", "מבנה, תאים ושדות."),
            ("doc", "מסמכים דיגיטליים", "קובצי PDF ו־Office: טקסט ומבנה."),
            ("devices", "אפליקציות", "Android, אייפון ומחשב."),
            ("bench", "מדדים והערכה", "מדידה הוגנת ופתוחה על סוגי טקסט רבים."),
        ],
        "d_btn": "ל־GitHub", "d_more": "מדריך התרומה",
        # 3
        "l_h": "לתייג ולדרג ברשת", "l_intro": "עוזרים מהמחשב או מהטלפון, בלי להדפיס: מדרגים דוגמאות של כתב יד סינתטי, בודקים שורות מסופקות ומסמנים טעויות.",
        "l_steps": ["נכנסים עם Google או GitHub", "מסכימים פעם אחת לשחרור התיוגים ב־CC0", "מתחילים"],
        "l_btn": "לאזור התיוג", "l_note": "ההשתתפות מגיל 18.",
        # 4
        "m_h": "לתרום כסף", "m_intro": "התרומות עוברות דרך עמותה.",
        "promise": "100% מהתרומה ישוריינו אך ורק להוצאות פרויקט HeOCR. אין דמי טיפול, אין עלויות תפעוליות ואין שום שימוש אחר בכסף.",
        "m_pays": "הכסף משלם על זמן אימון על כרטיסי GPU, על מחשוב בענן ועל אחסון.",
        "m_btn": "לתרומה",
    },
    "en": {
        "lede": "HeOCR learns to read Hebrew from real pages, open code and people. Choose the way that fits you.",
        "ways_label": "Ways to help",
        "ways": [
            ("print", "print", "Print and photograph", "Print a few pages, or copy them by hand, then photograph or scan them.", "You need a printer"),
            ("dev", "code", "Help with development", "For people who write code, train models or work with data.", "You write code"),
            ("label", "label", "Label and rate online", "From your computer or phone, no printing: rate samples and check lines.", "Any device"),
            ("donate", "donate", "Donate money", "All of your donation goes to HeOCR expenses.", "Through a nonprofit"),
        ],
        "go": {"print": "To printing", "dev": "To the work tracks", "label": "To labeling", "donate": "To donating"},
        "p_h": "Print and photograph", "p_intro": "Print pages, or print and copy them by hand, then photograph or scan them.",
        "d_h": "Help with development", "d_intro": "For people who write code, train models or work with data. These are our main work tracks:",
        "tracks": [
            ("synth", "Better synthetic data", "Realistic generated documents, handwriting, and scan and photo effects."),
            ("model", "Bigger and stronger models", "A larger on-device reader, and a document vision-language model for a heavy GPU mode."),
            ("pen", "Handwriting", "Reading handwritten Hebrew, including forms filled in by hand."),
            ("table", "Tables and forms", "Structure, cells and fields."),
            ("doc", "Digital documents", "PDF and Office files: text and structure."),
            ("devices", "Apps", "Android, iPhone and desktop."),
            ("bench", "Benchmarks and evaluation", "Fair, open measurement on many kinds of text."),
        ],
        "d_btn": "To GitHub", "d_more": "Contribution guide",
        "l_h": "Label and rate online", "l_intro": "Help from your computer or phone, without printing: rate synthetic handwriting samples, check doubtful lines, label errors.",
        "l_steps": ["Sign in with Google or GitHub", "Agree once that your labels are released under CC0", "Start"],
        "l_btn": "To the labeling area", "l_note": "For ages 18 and over.",
        "m_h": "Donate money", "m_intro": "Donations go through a nonprofit.",
        "promise": "100% of your donation is reserved solely for HeOCR project expenses. No handling fees, no operating costs, and no other use of the money.",
        "m_pays": "The money pays for GPU training time, cloud compute and storage.",
        "m_btn": "Donate",
    },
}


def load(path: Path = DATA) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    seen = set()
    for p in data["packages"]:
        if p["id"] in seen:
            raise SystemExit(f"{path.name}: package {p['id']} twice")
        seen.add(p["id"])
        if p["verb"] not in PACK_PREFIX or p["size"] not in SIZES or not p["devices"] or set(p["devices"]) - set(DEVICES):
            raise SystemExit(f"{path.name}: package {p['id']}: unknown verb, size or device")
        if not p["url"].startswith("https://") or not p["code"]:
            raise SystemExit(f"{path.name}: package {p['id']}: needs a https url and a code")
    if data["upload"] is not None and not data["upload"].startswith("https://review.heocr.org/"):
        raise SystemExit(f"{path.name}: upload must be on review.heocr.org")
    for p in data["packages"]:
        m = re.fullmatch(r"(P|FB|FF|T)-(\d\d)-(0[1-9]|[1-9]\d)", p["id"])
        if not m or m[1] != PACK_PREFIX[p["verb"]] or int(m[2]) != p["size"]:
            raise SystemExit(f"{path.name}: package id {p['id']} does not match its verb and size")
        if p["verb"] in PRINT_SCAN_KINDS and (p.get("split") != "train" or p.get("origin") not in PACK_ORIGINS
                or p["code"] != p["id"] or p.get("pages") != p["size"]
                or not all(isinstance(p.get(key), str) and DIGEST.fullmatch(p[key])
                           for key in ("manifest_sha256", "admission_sha256", "pdf_sha256"))):
            raise SystemExit(f"{path.name}: {p['id']} needs a pinned, eval-admitted TRAIN pack")
    return data


def chooser(lang: str, data: dict, active: tuple[str, ...]) -> str:
    t = STR[lang]
    # The Worker activates the new choices. Render legacy choices while its catalogue is loading.
    words = " ".join((
        e(t["lead_in"]),
        sentence.pick("verb", t["verb_label"], [(v, t["verb"][v]) for v in VERBS], "print"),
        sentence.pick("device", t["device_label"], [(d, t["device"][d]) for d in DEVICES], "phone"),
        sentence.pick("size", t["size_label"], [(str(n), str(n)) for n in SIZES], "5"),
        e(t["pages"]),
    ))
    steps = "".join(
        f'<ol data-steps="{v}-{d}"{"" if (v, d) == ("print", "phone") else " hidden"}>\n'
        f'<li>{e(t[v + "_step"])}</li>\n<li>{e(t["capture"][d])} {e(t["written_only"] if v == "write" else t["cover"] if v == "print" else t["capture_only"])}</li>\n'
        f'<li>{e(t["upload_step"])}</li>\n</ol>\n'
        for v in active for d in DEVICES
    )
    upload = f'<a class="btn" id="upload" href="{e(data["upload"])}?lang={lang}">{e(t["upload"])}</a>' if data["upload"] and data["upload_open"] else ""
    forms = any(p["verb"] in ("fill_form", "scan_form") for p in data["packages"])
    prefix = "../" if lang == "en" else ""
    notices = f'<a id="pack-fonts" href="{prefix}help/forms-inv-font-notices.txt" hidden>SIL OFL 1.1</a>' if forms else ""
    soon = "" if data["upload_open"] else f'<p class="warn">{e(t["soon"])}</p>\n'
    return (
        f'<div class="stage">\n<p class="sentence">{words}</p>\n</div>\n<div class="under">\n{steps}'
        f'<div id="package" hidden>\n<p class="actions"><a class="btn primary" id="get" data-genre="{e(t["choose_genre"])}" href="#" download>{e(t["get"])}</a>'
        f'<button class="btn" id="another" type="button">{e(t["another"])}</button></p>\n<p class="pkg" id="pkg-name"></p>{notices}\n</div>\n'
        f'<p class="warn" id="none" hidden>{e(t["none"])}</p>\n<noscript><p class="warn">{e(t["noscript"])}</p></noscript>\n'
        + (f'<p class="actions">{upload}</p>\n' if upload else soon)
        + f'<p class="fine" id="print-privacy">{e(t["fine"])}</p>\n<p class="fine">{e(t["why"])}</p>\n</div>\n'
    )


def icon(name: str, *, flip: bool = False) -> str:
    classes = "ico flip" if flip else "ico"
    return f'<svg class="{classes}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def section_head(number: int, key: str, glyph: str, title: str, intro: str) -> str:
    return (f'<section class="way" id="{key}" aria-labelledby="{key}-h">\n'
            f'<header><span class="glyph">{icon(glyph)}</span><div>'
            f'<h2 id="{key}-h"><span class="n" aria-hidden="true">{number}</span>{e(title)}</h2>'
            f'<p class="intro">{e(intro)}</p></div></header>\n')


def ways_to_help(lang: str, print_chooser: str) -> str:
    t = WAYS[lang]
    if DONATION_URL:
        url = urlsplit(DONATION_URL)
        if url.scheme != "https" or not url.hostname:
            raise SystemExit("DONATION_URL must be an HTTPS address")
    grid_classes = "ways4 has-donation" if DONATION_URL else "ways4"
    ways = [way for way in t["ways"] if way[0] != "donate" or DONATION_URL]
    cards = "\n".join(
        f'<li class="way-card"><span class="n" aria-hidden="true">{i}</span><span class="glyph">{icon(glyph)}</span>'
        f'<h2><a class="cover" href="#{key}">{e(title)}</a></h2><p>{e(line)}</p><span class="fit">{e(fit)}</span>'
        f'<span class="go" aria-hidden="true"><span class="btn-go">{e(t["go"][key])}{icon("down")}</span></span></li>'
        for i, (key, glyph, title, line, fit) in enumerate(ways, 1)
    )
    tracks = "\n".join(
        f'<li>{icon(glyph)}<div><strong>{e(title)}</strong><span>{e(line)}</span></div></li>'
        for glyph, title, line in t["tracks"]
    )
    steps = "".join(f"<li>{e(step)}</li>" for step in t["l_steps"])
    external = icon("external", flip=True)
    donate = ""
    if DONATION_URL:
        donate = (
            section_head(4, "donate", "donate", t["m_h"], t["m_intro"])
            + f'<div class="promise">{icon("shield")}<p>{e(t["promise"])}</p></div><p class="pays">{e(t["m_pays"])}</p>\n'
            + f'<div class="way-actions"><a class="btn primary" href="{e(DONATION_URL)}">{e(t["m_btn"])}{external}</a></div>\n</section>\n'
        )
    return (
        f'<div class="help4-head"><h1>{e(STR[lang]["title"])}</h1><p class="lede">{e(t["lede"])}</p></div>\n'
        f'<nav aria-label="{e(t["ways_label"])}"><ul class="{grid_classes}">\n{cards}\n</ul></nav>\n'
        + section_head(1, "print", "print", t["p_h"], t["p_intro"])
        + f'<div class="chooser">\n{print_chooser}</div>\n</section>\n'
        + section_head(2, "dev", "code", t["d_h"], t["d_intro"])
        + f'<ul class="tracks">\n{tracks}\n</ul>\n'
        + f'<div class="way-actions"><a class="btn primary" href="{GITHUB_URL}">{e(t["d_btn"])}{external}</a>'
        + f'<a class="more" href="{CONTRIBUTING_URL}">{e(t["d_more"])}{external}</a></div>\n</section>\n'
        + section_head(3, "label", "label", t["l_h"], t["l_intro"])
        + f'<ol class="steps3">{steps}</ol>\n'
        + f'<div class="way-actions"><a class="btn primary" id="label-link" href="{LABEL_URL}">{e(t["l_btn"])}{external}</a></div>\n'
        + f'<p class="note">{icon("info")}{e(t["l_note"])}</p>\n</section>\n'
        + donate
    )


def build(lang: str, data: dict) -> str:
    t = STR[lang]
    active = VERBS + tuple(k for k in PRINT_SCAN_KINDS if any(p["verb"] == k for p in data["packages"]))
    rules = {"driver": "verb", "allowed": {
        verb: {"size": [str(s) for s in SIZES if verb in VERBS or any(
            p["verb"] == verb and p["size"] == s for p in data["packages"])],
               "device": [d for d in DEVICES if verb in VERBS or any(
                   p["verb"] == verb and d in p["devices"] for p in data["packages"])]}
        for verb in active
    }}
    main = (
        ways_to_help(lang, chooser(lang, data, active))
        + cta.next_ask(lang, "help_next")
        + (sentence.data_block("sentence-rules", rules) if len(active) > len(VERBS) else "")
        + sentence.data_block("help-data", {"lang": lang, "writing": "https://review.heocr.org/write/print", "labels": {"package": t["package"], "sheets": t["sheets"],
            "capture_sheets": t["capture_sheets"]}, "upload": data["upload"], "packages": data["packages"],
            "new_verbs": {v: t["verb"][v] for v in active[len(VERBS):]}})
    )
    return sentence.page(
        lang, "help", t["title"], t["desc"], main, [f'<p>{e(t["footer"])}</p>'],
        ["sentence.js", "help.js"], listed=shell.HELP_LIVE, styles=("heocr-help.css",), main_class="wrap help4",
    )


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

"""Keep the shared shell of the hand-written pages in sync with scripts/shell.py.

    python3 scripts/apply_shell.py           # rewrite the shell blocks of index.html, rights.html (HE at the root, EN under en/)
    python3 scripts/apply_shell.py --check   # exit 1 if a page's shell differs from shell.py

The hand-written pages carry four marked blocks, which this script owns:

    <!-- shell:head -->    … fonts, site.css, theme script, icons, link previews …   <!-- /shell:head -->
    <!-- shell:header -->  … skip link and site header …                              <!-- /shell:header -->
    <!-- shell:partner -->  … the footer's partnership strip …                       <!-- /shell:partner -->
    <!-- shell:tail -->    … theme.js …                                               <!-- /shell:tail -->

The home pages also take their release status and introduction from this builder.
The generated pages (benchmarks, htext) get the same blocks from their build scripts.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cta  # noqa: E402
import shell  # noqa: E402
from build_datasets import LICENSES, load_catalog  # noqa: E402
from build_download import COMPASS, DESKTOP_READY, DESKTOP_VERSION, FAMILIES, T as DOWNLOAD  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HAND = {"home": "index.html", "rights": "rights.html"}
HOME = {
    "en": {
        "intro": "HeOCR is an open project for getting Hebrew text out of any document: PDF and Office files, web pages, scans and photos. The code, the models and the data are open, and the tools run on your own computer or phone.",
        "apps": "Desktop app",
        "apps_text": f"HeOCR {DESKTOP_VERSION} is available for macOS and Windows. The Windows installer is not yet code-signed. The Android app is in development." if DESKTOP_READY else DOWNLOAD["en"]["desktop_staging"],
        "apps_releases": "Download the app",
        "code_signing": "Code signing policy",
        "privacy": "Privacy policy",
        "rights_link": "Rights &amp; takedown",
        "models": "Models and pipeline",
        "models_intro": "heocr picks a route for each page: a file with a text layer (digital PDF, Word) is read directly; a scan or photo goes through four steps:",
        "models_steps": ("Straightening: the page's direction, tilt, and flattening a folded sheet in a photo.", "Lines and tables: finding the lines, columns and cells.",
                         "Reading: our own neural model reads each line, and Tesseract with HeOCR models checks it.", "Reading order: columns, tables, footnotes and headings in the right order."),
        "models_head": ("What", "Model", "In the package?", "Licence"),
        "models_package": "In the package", "models_download": "One-time download", "models_app": "In the app",
        "models_rows": ("Reading modern documents", "Old print, Rashi, literature and pointed", "Tesseract for modern documents", "Tesseract for old print, literature and pointed",
                        "Flattening a curled sheet", "Finding lines in photos", "Reading order (experimental, off by default)", "Reading for the proofreading app"),
        "models_note": "Everything runs locally. The names will soon be updated to one pattern: heocr-&lt;role&gt;-&lt;domain&gt; with a version number.",
        "status": "Four HeOCR OCR models for Tesseract 5, one for each kind of printed document.",
        "model_link": "Get the OCR weights",
        "download": "Download",
        "sources": "The releases use public-domain or openly licensed sources. Each item keeps its source and credit.",
        "wikisource": "Hebrew Wikisource text appears in the training corpora and in line pairs. Releases link to source revisions and record the CC BY-SA terms.",
        "tagline": "Hebrew text out of any document",
        "bench": "Benchmarks",
        "flow_aria": "How the parts fit together",
        "flow": ("Open scans &amp; text", "Generators", "Datasets", "Trained models", "Tools &amp; apps"),
        "start": "How to use HeOCR",
        "start_cards": (
            ("No code: the desktop app", "An offline app for macOS and Windows that reads Hebrew documents on your own computer, without uploading them. The Windows installer is not yet code-signed.", "download.html#apps", "Download the app"),
            ("For developers and researchers", "Install heocr from PyPI (pip install heocr), and read PDFs, Word files, scans and photos. The default model is in the package. Or use the models directly in Tesseract 5.", "download.html#quick-start", "Quick start"),
        ),
        "code": "Code",
        "groups": (
            ("Tools", (
                ("heocr", "Python package and CLI: Hebrew text out of PDFs, Office files, web pages, scans and photos."),
                ("heocr-desktop", "HeOCR's apps for Mac, Windows and Android: Hebrew text out of documents, fully offline."),
            )),
            ("Models and data", (
                ("heocr-engine", "The models: training and packaging Hebrew OCR models."),
                ("htext", "Public-domain and openly licensed Hebrew text, for training Hebrew OCR."),
                ("hocrsyngen", "A generator of synthetic Hebrew OCR training data: lines and pages."),
                ("hdocsyngen", "A generator of synthetic Hebrew documents: Office files and PDFs, with exact structure."),
            )),
            ("Review and infrastructure", (
                ("heocr-review", "Check and correct Hebrew text against page scans, line by line."),
                ("heocr-compute", "Runs HeOCR's training jobs on rented machines: open data only, within a budget."),
            )),
        ),
        "help": "Want to help? Open an issue or a pull request in any of the repositories.",
        "demo": "What it looks like",
        "demo_caption": "Six lines of rabbinic print from Sefer ehilat Mosheh (Lublin, 1906; public domain), as scanned by the University of Toronto for the Internet Archive. Beside them, the text heocr 0.4.4 read on its old-print route, unedited, mistakes included.",
        "demo_note": "An illustration, not a measurement. The page is in none of our training, development or test sets.",
        "demo_alt": "A scanned strip of six lines of Hebrew rabbinic print",
        "demo_about": "About this example",
        "demo_source": "The page on the Internet Archive",
        "demo_model": "The model",
    },
    "he": {
        "intro": "HeOCR הוא פרויקט קוד פתוח שמחלץ טקסט בעברית מכל סוג של מסמך — קובצי PDF ו-Office, דפי אינטרנט, סריקות וצילומים. הקוד, המודלים והנתונים זמינים לכולם, והכול רץ מקומית על המחשב או הטלפון שלכם.",
        "apps": "אפליקציה למחשב",
        "apps_text": f"גרסה {DESKTOP_VERSION} זמינה להורדה ל-macOS ול-Windows (שימו לב שקובץ ההתקנה ל-Windows עדיין ללא חתימה דיגיטלית). גרסת Android נמצאת כרגע בפיתוח." if DESKTOP_READY else DOWNLOAD["he"]["desktop_staging"],
        "apps_releases": "הורדת האפליקציה",
        "code_signing": "מדיניות חתימת קוד",
        "privacy": "מדיניות פרטיות",
        "rights_link": "זכויות והסרה",
        "models": "מודלים וצינור העיבוד",
        "models_intro": "heocr בוחר דרך לכל עמוד: קובץ עם שכבת טקסט (PDF דיגיטלי, Word) נקרא ישירות; סריקה או צילום עוברים ארבעה שלבים:",
        "models_steps": ("יישור: כיוון העמוד, הטיה, ויישור של דף מקופל בצילום.", "שורות וטבלאות: איתור השורות, הטורים והתאים.",
                         "קריאה: מודל נוירוני משלנו קורא כל שורה, ו־Tesseract עם מודלי HeOCR בודק אותו.", "סדר קריאה: טורים, טבלאות, הערות שוליים וכותרות בסדר הנכון."),
        "models_head": ("מה", "מודל", "בחבילה?", "רישיון"),
        "models_package": "בחבילה", "models_download": "הורדה חד־פעמית", "models_app": "באפליקציה",
        "models_rows": ("קריאת מסמכים מודרניים", "דפוס ישן, רש\"י, ספרות ומנוקד", "Tesseract למסמכים מודרניים", "Tesseract לדפוס ישן, לספרות ולמנוקד",
                        "יישור דף מקופל", "איתור שורות בצילומים", "סדר קריאה (ניסיוני, כבוי כברירת מחדל)", "קריאה לאפליקציית ההגהה"),
        "models_note": "הכול רץ מקומית. השמות יעודכנו בקרוב למבנה אחיד: heocr-&lt;תפקיד&gt;-&lt;תחום&gt; עם מספר גרסה.",
        "status": "ארבעה מודלים של HeOCR המבוססים על Tesseract 5, שכל אחד מהם מותאם לסוג אחר של דפוס עברי.",
        "model_link": "הורדת משקלי המודל",
        "download": "הורדה",
        "sources": "כל הגרסאות מבוססות על מקורות בנחלת הכלל או ברישיון פתוח, ובכל פריט מצוינים במפורש המקור והקרדיט המלאים.",
        "wikisource": "טקסטים מוויקיטקסט העברי משמשים במאגרי האימון ובמאגרי השורות התואמות. בכל גרסה תמצאו קישורים ישירים למקורות ותיעוד מלא של תנאי רישיון CC BY-SA.",
        "tagline": "טקסט עברי מכל מסמך",
        "bench": "מדדי ביצועים",
        "flow_aria": "איך החלקים מתחברים",
        "flow": ("סריקות וטקסטים פתוחים", "מחוללים", "מאגרי נתונים", "מודלים מאומנים", "כלים ויישומים"),
        "start": "איך משתמשים ב־HeOCR",
        "start_cards": (
            ("בלי קוד: אפליקציה למחשב", "אפליקציה ל-macOS ול-Windows שממירה מסמכים בעברית לטקסט ישירות על המחשב שלכם — לגמרי אופליין, בלי להעלות קבצים לשום שרת. שימו לב: קובץ ההתקנה ל-Windows עדיין ללא חתימה דיגיטלית.", "download.html#apps", "הורדת האפליקציה"),
            ("למפתחים ולחוקרים", "התקינו את החבילה מ-PyPI‏ (pip install heocr), ותוכלו לחלץ טקסט מקובצי PDF, מסמכי Word, סריקות וצילומים. מודל ברירת המחדל כבר נמצא בחבילה. אפשר גם להריץ את המודלים ישירות מתוך Tesseract 5.", "download.html#quick-start", "התחלה מהירה"),
        ),
        "code": "קוד",
        "groups": (
            ("כלים", (
                ("heocr", "חבילת Python וכלי CLI לחילוץ טקסט בעברית מקובצי PDF, מסמכי Office, דפי אינטרנט, סריקות וצילומים."),
                ("heocr-desktop", "האפליקציות של HeOCR ל-macOS, ל-Windows ול-Android — חילוץ טקסט עברי ממסמכים, לגמרי אופליין."),
            )),
            ("מודלים ונתונים", (
                ("heocr-engine", "המודלים: אימון ואריזה של מודלי זיהוי טקסט עברי."),
                ("htext", "אוסף טקסטים בעברית בנחלת הכלל וברישיון פתוח, המשמש לאימון מודלי OCR."),
                ("hocrsyngen", "מחולל נתונים סינתטיים (שורות ועמודים) לאימון מודלי OCR בעברית."),
                ("hdocsyngen", "מחולל מסמכי Office ו-PDF סינתטיים בעברית עם מבנה מוגדר ומדויק."),
            )),
            ("בדיקה ותשתית", (
                ("heocr-review", "ממשק לבדיקה ותיקון של טקסט עברי מול סריקות מקוריות, שורה אחר שורה."),
                ("heocr-compute", "כלי להרצת אימוני המודלים של HeOCR על שרתי ענן שכורים — על נתונים פתוחים בלבד ותחת מגבלת תקציב."),
            )),
        ),
        "help": "רוצים לתרום לפרויקט? פתחו Issue או Pull Request באחד המאגרים שלנו ב-GitHub.",
        "demo": "איך זה נראה",
        "demo_caption": "שש שורות בדפוס רבני מתוך Sefer ehilat Mosheh (לובלין, 1906, נחלת הכלל), מתוך סריקה של אוניברסיטת טורונטו ב-Internet Archive. לצידן מופיע הפלט של heocr 0.4.4 במסלול הדפוס הישן בדיוק כפי שהתקבל — כולל הטעויות.",
        "demo_note": "זאת דוגמה להמחשה בלבד, לא מדד ביצועים. העמוד הזה לא הופיע בשום שלב בנתוני האימון, הפיתוח או הבדיקה שלנו.",
        "demo_alt": "רצועה סרוקה של שש שורות בדפוס רבני עברי",
        "demo_about": "על הדוגמה",
        "demo_source": "העמוד ב־Internet Archive",
        "demo_model": "המודל",
    },
}


HF = "https://huggingface.co/HeOCR"
# (names with their links, where, licence): the pins of heocr 0.4.4's models.py; "order" ships inside the wheel (no Hugging Face repo), n2 is the proofreader's, at its repo's current revision
MODEL_ROWS = (
    ((("heocr-lines-modern", f"{HF}/heocr-lines-modern/tree/9d25e1cbe2dcfea9a436e52e2617c31d744fcf8d"),), "package", "Apache-2.0"),
    ((("heocr-lines-print", f"{HF}/heocr-lines-print/tree/bc8d98f74892b8d7b8365a956a54cebb1ac99b0c"),), "download", "Apache-2.0"),
    ((("heocr modern MEASURED", f"{HF}/heocr-modern-measured/tree/4641f621ca4a212c5acf1d007f72b716bc2ca10f"),), "package", "Apache-2.0"),
    ((("P-hist", f"{HF}/heocr-p-hist-measured/tree/43999beffe4e4cd88ee80317f237194ce782123b"),
      ("literature", f"{HF}/heocr-literature-measured/tree/93cf3723b25ba9ca91a67d90d25add7dcc3b3954"),
      ("pointed", f"{HF}/heocr-pointed-measured/tree/b95796498e6049fdda45af1faf6afba455524019"), "MEASURED"), "download", "Apache-2.0"),
    ((("heocr-uvdoc-int8", f"{HF}/heocr-uvdoc-int8/tree/38c989780fa2738c9797c0b43f47287e4bd7638d"), "UVDOC"), "package", "MIT"),
    ((("PP-OCRv5 mobile", "https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/tree/e6f4fa85f00e168c862bc462aebca69eef9b3d3d"), "PADDLE"), "package", "Apache-2.0"),
    ((("order", "https://github.com/HeOCR/heocr/blob/v0.4.4/src/heocr/models_data/order.onnx"),), "package", "Apache-2.0"),
    ((("heocr-lines-n2", f"{HF}/heocr-lines-n2/tree/5b66854542f8f5561bd4212e465cffc0139741e5"),), "app", "Apache-2.0"),
)


def models_section(lang: str) -> str:
    """The home page's models and pipeline: how a page is read, then every model in a compact table (lead, 2026-12-06)."""
    t = HOME[lang]
    steps = "".join(f"      <li>{html.escape(s)}</li>\n" for s in t["models_steps"])
    base = {"he": "(על בסיס UVDoc)", "en": "(based on UVDoc)"}[lang]
    pad = {"he": "(PaddlePaddle)", "en": "(PaddlePaddle)"}[lang]
    rows = ""
    for label, (parts, where, licence) in zip(t["models_rows"], MODEL_ROWS):
        names = []
        for part in parts:
            if isinstance(part, tuple):
                names.append(f'<a href="{part[1]}"><bdi dir="ltr">{html.escape(part[0])}</bdi></a>')
            elif part == "UVDOC":
                names.append(base)
            elif part == "PADDLE":
                names.append(f'<bdi dir="ltr">{pad}</bdi>')
            else:
                names.append(f'<bdi dir="ltr">{html.escape(part)}</bdi>')
        model = " ".join(names) if len(parts) != 4 else '<bdi dir="ltr">' + ", ".join(names[:3]) + " " + names[3] + "</bdi>"
        rows += (f'        <tr><th scope="row">{html.escape(label)}</th><td>{model}</td>'
                 f'<td>{html.escape(t["models_" + where])}</td><td><bdi dir="ltr">{licence}</bdi></td></tr>\n')
    head = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in t["models_head"])
    return ('  <section id="models">\n'
            f'    <h2>{html.escape(t["models"])}</h2>\n'
            f'    <p class="sub">{html.escape(t["models_intro"])}</p>\n    <ol>\n{steps}    </ol>\n'
            f'    <div class="tablewrap models-table"><table>\n      <thead><tr>{head}</tr></thead>\n      <tbody>\n{rows}      </tbody>\n    </table></div>\n'
            f'    <p class="sub">{t["models_note"]}</p>\n'
            '  </section>')


def home_status(lang: str, text: str) -> str:
    t = HOME[lang]
    intro = html.escape(t["intro"])
    text = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{intro}">', text, count=1)
    text = re.sub(r'<p class="lede">.*?</p>', f'<p class="lede">{intro}</p>', text, count=1, flags=re.S)
    text = re.sub(r'^  <section id="models">.*?^  </section>', lambda _: models_section(lang), text, count=1, flags=re.M | re.S)
    text = re.sub(
        r'(<section id="sources">\s*<h2>[^<]+</h2>\s*<p class="sub">).*?( <a href="rights.html">.*?</p>)',
        lambda m: m[1] + html.escape(t["sources"]) + m[2],
        text,
        count=1,
    )
    # The code-signing policy has its own page (site review 2, ARCH-04 / COPY-10); home keeps a short
    # apps section in its place, and the footer links to the policy.
    text = re.sub(
        r'^  <section id="(?:code-signing|apps)">.*?^  </section>',
        lambda _: (
            '  <section id="apps">\n'
            f'    <h2>{html.escape(t["apps"])}</h2>\n'
            f'    <p class="sub">{html.escape(t["apps_text"])}</p>\n'
            f'    <p><a href="download.html#apps">{html.escape(t["apps_releases"])}</a> · '
            f'<a href="code-signing.html">{html.escape(t["code_signing"])}</a> · '
            f'<a href="privacy.html">{html.escape(t["privacy"])}</a></p>\n'
            '  </section>'
        ),
        text, count=1, flags=re.M | re.S,
    )
    text = re.sub(
        r'<p><a href="rights.html">[^<]*</a>(?: · <a href="code-signing.html">[^<]*</a>)?</p>',
        lambda _: (f'<p><a href="rights.html">{t["rights_link"]}</a> · '
                   f'<a href="code-signing.html">{html.escape(t["code_signing"])}</a></p>'),
        text, count=1,
    )
    return re.sub(
        r'(<h3><a href="https://he.wikisource.org">[^<]+</a></h3>\s*<p>).*?(</p>)',
        lambda m: m[1] + html.escape(t["wikisource"]) + m[2],
        text,
        count=1,
    )


ORG = "https://github.com/HeOCR"


DEMO = ROOT / "demo" / "demo.json"


def demo_section(lang: str) -> str:
    """A cleared public-domain strip and what a released model read on it (site review 2, ARCH-02 §2).

    demo/demo.json records the source, the clearance receipt, the model, the command and the output; the
    image must still be the cleared file. Captioned as an illustration: no metric."""
    import hashlib

    t, demo = HOME[lang], json.loads(DEMO.read_text(encoding="utf-8"))
    image = demo["image"]
    if hashlib.sha256((ROOT / image["path"]).read_bytes()).hexdigest() != image["sha256"]:
        raise SystemExit(f"{image['path']} is not the cleared demo image")
    width, height = image["px"]
    lines = "".join(f"        <p>{html.escape(line)}</p>\n" for line in demo["output"])
    return (
        f'\n  <section id="demo">\n    <h2>{html.escape(t["demo"])}</h2>\n    <div class="grid">\n'
        f'      <div class="card">\n        <img src="{shell.prefix(lang)}{image["path"]}" width="{width}" height="{height}" '
        f'alt="{html.escape(t["demo_alt"])}" style="width: 100%; height: auto">\n      </div>\n'
        f'      <div class="card" lang="he" dir="rtl">\n{lines}      </div>\n    </div>\n'
        f'    <details class="demo-more"><summary title="{html.escape(t["demo_about"])}" aria-label="{html.escape(t["demo_about"])}"></summary>\n'
        f'      <p class="sub">{html.escape(t["demo_caption"])}</p>\n'
        f'      <p class="sub">{html.escape(t["demo_note"])} <a href="{demo["source"]["url"]}">{html.escape(t["demo_source"])}</a> · '
        f'<a href="{demo["model"]["url"]}">{html.escape(t["demo_model"])}</a></p>\n    </details>\n  </section>\n'
    )


def home_layout(lang: str, text: str) -> str:
    """The home hero, "How to use" and code sections (site review 2, COPY-02/03/04/06, ARCH-02 §1).

    The tagline, intro, repo groups, one-liners and "Want to help?" line are the owner-approved wording of
    the GitHub organisation profile (HeOCR/.github profile/README.md), so the site and GitHub say the same.
    """
    t = HOME[lang]
    tag = (f'<p class="he" lang="he" dir="rtl">{HOME["he"]["tagline"]}</p>' if lang == "en"
           else f'<p class="tag">{t["tagline"]}</p>')
    arrow = " ← " if lang == "he" else " → "
    flow = arrow.join(f'<span class="step">{step}</span>' for step in t["flow"])
    hero = (
        '<div class="home-hero band gridband">\n<div class="wrap">\n'
        f'{tag}\n<h1><span class="bb" data-tag="h1 · 0.99">HeOCR</span></h1>\n'
        f'<p class="lede">{html.escape(t["intro"])}</p>\n'
        '<div class="links">\n'
        + f'      <a class="btn{"" if shell.HELP_LIVE else " primary"}" href="download.html">{html.escape(t["download"])}</a>\n'
        f'      <a class="btn" href="benchmarks.html">{html.escape(t["bench"])}</a>\n'
        f'      <a class="btn" href="{ORG}">GitHub</a>\n'
        '    </div>\n'
        + (cta.doors(lang) if shell.HELP_LIVE else "")
        + f'<div class="flow" aria-label="{t["flow_aria"]}">{flow}</div>\n'
        '</div>\n</div>\n'
    )
    text = re.sub(r'<div class="home-hero band gridband">.*?</div>\n</div>\n(?=<main)', lambda _: hero, text, count=1, flags=re.S)
    cards = "".join(
        f'      <div class="card">\n        <h3>{html.escape(title)}</h3>\n        <p>{html.escape(body)}</p>\n'
        f'        <p><a href="{href}">{html.escape(label)}</a></p>\n      </div>\n'
        for title, body, href, label in t["start_cards"]
    )
    start = (f'\n  <section id="start">\n    <h2>{html.escape(t["start"])}</h2>\n'
             f'    <div class="grid">\n{cards}    </div>\n  </section>\n')
    text = re.sub(r'(<main id="main" class="wrap home">\n)(?:\n  <section id="demo">.*?^  </section>\n)?'
                  r'(?:\n  <section id="start">.*?^  </section>\n)?',
                  lambda m: m[1] + demo_section(lang) + start, text, count=1, flags=re.M | re.S)
    groups = "".join(
        f'    <h3>{html.escape(group)}</h3>\n    <div class="grid">\n'
        + "".join(f'      <div class="card">\n        <h3><a href="{ORG}/{repo}">{repo}</a></h3>\n'
                  f'        <p>{html.escape(line)}</p>\n      </div>\n' for repo, line in repos)
        + '    </div>\n'
        for group, repos in t["groups"]
    )
    code = (f'  <section id="tools">\n    <h2>{html.escape(t["code"])}</h2>\n{groups}'
            f'    <p class="sub">{html.escape(t["help"])}</p>\n  </section>')
    return re.sub(r'^  <section id="tools">.*?^  </section>', lambda _: code, text, count=1, flags=re.M | re.S)


def block(name: str, body: str) -> str:
    return f"<!-- shell:{name} -->\n{body.rstrip()}\n<!-- /shell:{name} -->"


def render(page: str, lang: str, text: str) -> str:
    if page == "home":
        text = home_status(lang, text)
        text = home_layout(lang, text)
    title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
    desc = re.search(r'<meta name="description" content="(.*?)">', text)
    desc = desc.group(1) if desc else None
    parts = {
        "head": shell.head_assets(lang, title, desc, page),
        "header": shell.header(lang, page),
        "partner": shell.partner(lang),
        "tail": f'<script src="{shell.prefix(lang)}theme.js"></script>',
    }
    for name, body in parts.items():
        pattern = re.compile(rf"<!-- shell:{name} -->.*?<!-- /shell:{name} -->", re.S)
        if not pattern.search(text):
            raise SystemExit(f"{page}/{lang}: no <!-- shell:{name} --> block")
        text = pattern.sub(lambda _m: block(name, body), text, count=1)
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for page in HAND:
        for lang in shell.LANGS:
            rel = shell.site_path(lang, page)
            path = ROOT / rel
            old = path.read_text(encoding="utf-8")
            new = render(page, lang, old)
            if a.check:
                if new != old:
                    stale.append(rel)
            elif new != old:
                path.write_text(new, encoding="utf-8")
    if stale:
        print("shell out of date:", ", ".join(stale), "— run python3 scripts/apply_shell.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

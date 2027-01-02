"""Generate the Hebrew and English downloads pages from the release pins and approved design."""

from __future__ import annotations

import argparse
from html import escape
import json
import sys
from urllib.parse import quote
from pathlib import Path

from download_design import T as DESIGN, hero_art, ico, step_art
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
PACKAGE_VERSION = "0.4.31"
PACKAGE_WHEEL_MB = 98  # The release wheel is 97,880,184 bytes.
PACKAGE_REPO = "https://github.com/HeOCR/heocr"
PACKAGE_PYPI = f"https://pypi.org/project/heocr/{PACKAGE_VERSION}/"
PACKAGE_INSTALL = ("pip install heocr\n"
                   "heocr file.pdf -o out.txt")
# Keep both digests empty while staging. Fill them from the verified public desktop release.
DESKTOP_VERSION = "0.4.28"
DESKTOP_REPO = "https://github.com/HeOCR/heocr-desktop"
DESKTOP_DOWNLOADS = (
    ("macOS", "desktop_mac", f"HeOCR-{DESKTOP_VERSION}-macos.dmg",
     "e1ee94f9b8a2f6dcb3fea8f712c0e72b0e2ea4eaff34b8f9bd02b2346d22aacf"),
    ("Windows", "desktop_win", f"HeOCR-{DESKTOP_VERSION}-windows-x64.msi",
     "ce2ce886957cd66f1d73559c0ab460c02bb96b9b23ee8f9b7ac4bbb18c72491d"),
)
DESKTOP_READY = all(digest is not None for _, _, _, digest in DESKTOP_DOWNLOADS)
ANDROID_VERSION = "0.4.25"
ANDROID_TAG = f"android-v{ANDROID_VERSION}"
ANDROID_APK = f"HeOCR-android-{ANDROID_VERSION}-arm64.apk"
ANDROID_SHA256 = "9c8fe6a15724ec8680051522698947322e58e2d67d13f56e95b9669b173ebd9b"
ANDROID_MB = "96.1"  # 96,133,123 bytes
TESSERACT = "https://github.com/tesseract-ocr/tesseract"
# The Proofreader's published installers, as on its own page (scripts/build_proofreader.py --sync-release keeps this file).
PROOFREADER = json.loads((ROOT / "assets" / "proofreader" / "releases.json").read_text(encoding="utf-8"))
PROOFREADER_REPO = "https://github.com/HeOCR/heocr-proofreader"
T = {
    "en": {
        "models": "OCR models",
        "proof_go": "Instructions and files to try",
        "package_setup": "Quick start",
        "older": "Previous versions",
        "about": "HeOCR for desktop (Mac and Windows), the proofreading app and the heocr Python package. All free, open and running locally.",
        "variants": "heocr-tess-oldprint or heocr-tess-oldprint-full?",
        "variants_text": "heocr-tess-oldprint is the version our published held-out numbers belong to. heocr-tess-oldprint-full was also trained on our public test-set pages, so it has no independent score.",
        "package_text": "The heocr Python package reads a whole document (PDF, Word files, scans and photos) and picks the right tool for each part. It needs Python 3.11 or later, and Tesseract 5 with its Hebrew data to read scans and photos.",
        "intel_text": "On an Intel Mac, use Python 3.11, 3.12 or 3.13, and get Tesseract from conda-forge.", "intel_link": "Steps for Intel Macs",
        "package_install": f"The {PACKAGE_VERSION} wheel is about {PACKAGE_WHEEL_MB} MB. It includes the modern-print model, the Tesseract models of old, literary and pointed print, the photo detector, the flattener for curled photographed sheets, the line reader for ordinary scans, the line reader of old, literary and pointed print, the reader of handwritten lines, and the detector that finds tables on scans. The table reader, which reads table cells, is downloaded once on first use (16.9 MB; HF_HUB_OFFLINE=1 prevents it). Use --no-ocr-line-reader to turn the line reader off, and --no-handwriting-lines to keep handwritten-looking one-line images on the print readers.",
        "package_models": "Old, literary and pointed print need no download: their Tesseract models and line reader are in the package. To name the kind of print, use --ocr-model old-print, modern-literature or pointed. heocr --download-model pointed adds pointed print's own line reader.",
        "advanced": "Advanced: use the traineddata directly",
        "quick_start_file": f"This downloads {QUICK_START_MODEL}.traineddata, the measured model for old print.",
        "instructions": "With Tesseract 5 and curl installed, save your page as page.png and run these commands in the same directory. The result is written to out.txt.",
        "benchmarks": "See all benchmarks",
        "model_benchmark": "Held-out result on P-hist-open (C2)",
        "measured_previous": "Previous version. Evaluated on the P-hist-open held-out set (C2).",
        "full_v10": "Also trained on our public test-set pages, so it has no independent score.",
        "full_v11": "Also trained on our public test-set pages, so it has no independent score.",
        "desktop_staging": f"Desktop {DESKTOP_VERSION} installers are being prepared. Previous installers are on GitHub.",
        "package_notes": f"What’s new in {PACKAGE_VERSION}",
        "privacy": "Privacy policy",
    },
    "he": {
        "models": "מודלים לזיהוי תווים",
        "proof_go": "הוראות וקבצים לניסיון",
        "package_setup": "התחלה מהירה",
        "older": "גרסאות קודמות",
        "about": "HeOCR למחשב (Mac ו־Windows), אפליקציית ההגהה וחבילת heocr לפייתון. הכול חינמי, פתוח ורץ מקומית.",
        "variants": "heocr-tess-oldprint או heocr-tess-oldprint-full?",
        "variants_text": "heocr-tess-oldprint היא הגרסה שאליה שייכות התוצאות שפרסמנו על מערכי המבחן. heocr-tess-oldprint-full אומנה גם על עמודים ממערכי המבחן הפומביים שלנו, ולכן אין לה ציון בלתי תלוי.",
        "package_text": "חבילת הפייתון heocr קוראת מסמך שלם (PDF, קובצי Word, סריקות וצילומים) ובוחרת את הכלי המתאים לכל חלק בו. היא דורשת Python 3.11 ומעלה, ו־Tesseract 5 עם נתוני העברית שלו לקריאת סריקות וצילומים.",
        "intel_text": "במחשב Mac עם מעבד Intel צריך Python 3.11,‏ 3.12 או 3.13, ואת Tesseract מתקינים מ־conda-forge.", "intel_link": "השלבים ל־Mac עם Intel",
        "package_install": f"קובץ ה־wheel של גרסה {PACKAGE_VERSION} הוא כ־{PACKAGE_WHEEL_MB} MB. הוא כולל את מודל הדפוס המודרני, את מודלי ה־Tesseract של דפוס ישן, ספרות ודפוס מנוקד, את גלאי הטקסט לצילומים, את מיישר הדפים המצולמים, את קורא השורות לסריקות רגילות, את קורא השורות של דפוס ישן, ספרות ודפוס מנוקד, את קורא השורות בכתב יד ואת הגלאי שמוצא טבלאות בסריקות. קורא הטבלאות, שקורא את תאי הטבלאות, יורד פעם אחת בשימוש הראשון (‎16.9 MB; ‏HF_HUB_OFFLINE=1 מונע זאת). לכיבוי קורא השורות השתמשו ב־--no-ocr-line-reader, וכדי להשאיר תמונות של שורה אחת שנראית כתובה ביד אצל קוראי הדפוס השתמשו ב־--no-handwriting-lines.",
        "package_models": "דפוס ישן, ספרות ודפוס מנוקד לא דורשים הורדה: מודלי ה־Tesseract שלהם וקורא השורות שלהם כבר בחבילה. כדי לבחור סוג דפוס השתמשו ב־--ocr-model עם old-print, modern-literature או pointed. הפקודה heocr --download-model pointed מוסיפה את קורא השורות של דפוס מנוקד.",
        "advanced": "מתקדם: שימוש ישיר בקובצי traineddata",
        "quick_start_file": f"הפקודה מורידה את הקובץ {QUICK_START_MODEL}.traineddata, המודל שנמדד לדפוס ישן.",
        "instructions": "התקינו Tesseract 5 ו־curl, שמרו את העמוד בשם page.png והריצו את הפקודות מאותה תיקייה. התוצאה תישמר בקובץ out.txt.",
        "benchmarks": "לכל מדדי ההערכה",
        "model_benchmark": "תוצאות על מערך המבחן P-hist-open (C2)",
        "measured_previous": "גרסה קודמת. נבדקה על מערך המבחן P-hist-open (C2).",
        "full_v10": "אומנה גם על עמודים ממערכי המבחן הפומביים שלנו, ולכן אין לה ציון בלתי תלוי.",
        "full_v11": "אומנה גם על עמודים ממערכי המבחן הפומביים שלנו, ולכן אין לה ציון בלתי תלוי.",
        "desktop_staging": f"המתקינים של גרסת {DESKTOP_VERSION} בהכנה. הגרסאות הקודמות זמינות ב־GitHub.",
        "package_notes": f"מה חדש בגרסה {PACKAGE_VERSION}",
        "privacy": "מדיניות פרטיות",
    },
}


DESKTOP_MB = {"mac": "294.9 MB", "win": "201.5 MB"}  # GitHub release assets: 294,871,743 and 201,478,144 bytes.
NEXT_DESKTOP = None  # set to the next version only once it has a date
SYSTEMS = ("mac", "win", "android", "ios")
ANCHORS = {"mac": "macos", "win": "windows", "android": "android", "proof": "proofreader"}
# Populate only for published stores. Each entry is (listing URL, {lang: (official asset path, badge alt)}).
STORE_BADGES = {}
MODEL_DOWNLOADS = (
    ("heocr-tess-oldprint", f"{MODEL_HUB}/resolve/{models_table.OLD_PRINT_REVISION}/{QUICK_START_MODEL}.traineddata"),
    ("heocr-tess-oldprint-full", f"{FULL_MODEL_HUB}/resolve/v1.1/phist_v2.traineddata"),
)


def app_releases() -> dict:
    release = f"{DESKTOP_REPO}/releases"
    desktop = {
        system: {
            "version": DESKTOP_VERSION, "file": file, "size": DESKTOP_MB[system], "sha": sha,
            "ext": Path(file).suffix, "glyph": glyph, "url": f"{release}/download/v{DESKTOP_VERSION}/{file}" if DESKTOP_READY else "",
            "notes": f"{release}/tag/v{DESKTOP_VERSION}" if DESKTOP_READY else release,
        }
        for system, glyph, (_, _, file, sha) in zip(SYSTEMS[:2], ("laptop", "desktop"), DESKTOP_DOWNLOADS, strict=True)
    }
    proof_tag = quote(PROOFREADER["tag"], safe="")
    proof_base = f"{PROOFREADER_REPO}/releases"
    mac = PROOFREADER.get("macos")
    windows = PROOFREADER.get("windows")
    proof = {
        "version": PROOFREADER["tag"].removeprefix("v").split("+", 1)[0], "glyph": "proofread",
        "notes": f"{proof_base}/tag/{proof_tag}",
        "url": f"{proof_base}/download/{proof_tag}/{mac['name']}" if mac else "proofreader.html",
        "win_url": f"{proof_base}/download/{proof_tag}/{windows['name']}" if windows else "",
        "size": f"{mac['size'] / 1_000_000:.1f} MB" if mac else "",
    }
    return desktop | {
        "android": {"version": ANDROID_VERSION, "file": ANDROID_APK, "size": f"{ANDROID_MB} MB",
                    "sha": ANDROID_SHA256, "ext": ".apk", "glyph": "phone",
                    "url": f"{release}/download/{ANDROID_TAG}/{ANDROID_APK}", "notes": f"{release}/tag/{ANDROID_TAG}"},
        "ios": {"glyph": "phone-tablet"},
        "proof": proof,
    }


def num(value: str) -> str:
    return f'<bdi class="num" dir="ltr">{escape(value)}</bdi>'


def details(summary: str, body: str, ident: str, cls: str) -> str:
    return (f'<details id="{ident}" class="{cls}"><summary>{escape(summary)}</summary>'
            f'<div class="body">{body}</div></details>\n')


def badge(system: str, lang: str) -> str:
    if system not in STORE_BADGES:
        return ""
    listing, artwork = STORE_BADGES[system]
    asset, alt = artwork[lang]
    if not (ROOT / asset).is_file():
        raise ValueError(f"Missing official store badge: {asset}")
    return (f'<a class="store-badge" href="{escape(listing)}">'
            f'<img src="{shell.prefix(lang)}{escape(asset)}" alt="{escape(alt)}"></a>')


def html_link(url: str, label: str, icon: str = "") -> str:
    return f'<a href="{escape(url)}">{escape(label)}{ico(icon) if icon else ""}</a>'


def hero(lang: str, apps: dict) -> str:
    t = DESIGN[lang]
    choices = []
    alternatives = []
    for system in SYSTEMS:
        app = apps[system]
        alternatives.append(f'<a class="btn" href="#app-{system}">{escape(t["name"][system])}</a>')
        store = badge(system, lang)
        if store:
            action = store
        elif system == "ios":
            action = (f'<span class="btn-hero soon">{ico("clock")}<span>{t["hero"][system]}</span></span>'
                      f'<p class="meanwhile">{t["ios_meanwhile"]}</p>')
        elif app["url"]:
            fields = [num(app[key]) for key in ("version", "ext", "size")]
            if system == "android":
                fields.append(t["hero_beta"])
            action = (f'<a class="btn-hero" href="{escape(app["url"])}">{ico("download")}<span>'
                      f'{t["hero"][system]}<small>{" · ".join(fields)}</small></span></a>')
        else:
            continue  # The standard chooser remains visible when that desktop release is still staging.
        choices.append(f'<div data-for="{system}" hidden>{action}</div>')
    promises = "".join(f'<li>{ico(icon)}{escape(copy)}</li>' for icon, copy in t["promises"])
    return (
        f'<section class="dl-hero"><div><h1>{shell.boxed(escape(t["title"]))}</h1>\n'
        f'<p class="dl-lede">{escape(t["lede"])}</p><ul class="dl-promises">{promises}</ul>\n'
        f'<div class="dl-go" id="dl-go">{"".join(choices)}<div class="choose" data-choose>'
        f'<span class="muted">{escape(t["choose"])}</span>{"".join(alternatives)}</div>'
        f'<a class="dl-other" href="#apps">{t["other"]}{ico("chevron-down")}</a></div></div>'
        f'<div class="dl-art">{hero_art(lang)}</div></section>\n'
    )


def app_card(system: str, lang: str, app: dict) -> str:
    t, more = DESIGN[lang], T[lang]
    store = badge(system, lang)
    tags = [f'<span class="tag-state yours yours-flag">{ico("check")}{t["yours"]}</span>'] if system != "proof" else []
    for kind, show in (("beta", system == "android"), ("soon", system == "ios" and not store),
                       ("trial", system == "proof")):
        if show:
            tags.append(f'<span class="tag-state {kind}">{ico("clock") if kind == "soon" else ""}{t[kind]}</span>')
    top = (f'<div class="top"><span class="glyph">{ico(app["glyph"])}</span><div>'
           f'<h3>{escape(t["name"][system])}<span class="for">{escape(t["for"][system])}</span></h3>'
           f'<div class="tags">{"".join(tags)}</div></div></div>')
    facts, links, note = [], [], ""
    if system == "ios":
        facts.extend((("k_version", "—"), ("k_needs", "—")))
        action = store or f'<span class="btn-dl soon">{ico("clock")}{t["ios_soon_btn"]}</span>'
        if not store:
            note = t["ios_soon_note"]
    else:
        facts = [("k_version", num(app["version"]))]
        if app.get("size"):
            facts.append(("k_size", f'{num(app["size"])} · {t["file"][system]}'))
        facts.append(("k_needs", t["needs"][system]))
        if system in ("mac", "win") and not app["url"]:
            action = f'<a class="btn-dl secondary" href="{escape(app["notes"])}">GitHub</a>'
            note = more["desktop_staging"]
        elif store:
            action = store
            links.append(html_link(app["url"], t["apk_small"]))
        else:
            style = " secondary" if system == "proof" else ""
            action = f'<a class="btn-dl{style}" href="{escape(app["url"])}">{ico("download")}{t["btn"][system]}</a>'
        links.append(html_link(app["notes"], t["whatsnew"], "external"))
        if system == "mac" and NEXT_DESKTOP and NEXT_DESKTOP != DESKTOP_VERSION:
            note = ico("clock") + t["next"].format(v=num(NEXT_DESKTOP))
        if system == "proof":
            if app["win_url"]:
                links.append(html_link(app["win_url"], t["proof_win"]))
            links.append(html_link("proofreader.html", more["proof_go"]))
    fact_list = "".join(f'<dt>{t[key]}</dt><dd>{value}</dd>' for key, value in facts)
    extra = f'<div class="links">{"".join(links)}</div>' if links else ""
    if note:
        extra += f'<span class="next">{note}</span>'
    badge_slot = f' data-store-slot="{system}"' if system in ("android", "ios") else ""
    anchor = f'<span class="dl-anchor" id="{ANCHORS[system]}" aria-hidden="true"></span>' if system in ANCHORS else ""
    element, style = ("article", " quiet") if system == "proof" else ("li", "")
    return (f'<{element} class="app-card{style}" id="app-{system}" data-os="{system}">{anchor}{top}'
            f'<dl>{fact_list}</dl><div class="act"{badge_slot}>{action}{extra}</div></{element}>\n')


def first_steps(lang: str) -> str:
    t = DESIGN[lang]
    steps = "".join(
        f'<li><div class="pic">{step_art(i)}</div><h3>{escape(title)}</h3><p>{escape(body)}</p></li>'
        for i, (title, body) in enumerate(t["steps"])
    )
    warnings = "".join(
        f'<details id="{ident}"><summary>{ico(glyph)}{t[key]}{ico("chevron-down", "chev")}</summary>'
        f'<div class="body">{t[key + "_body"]}</div></details>'
        for ident, key, glyph in (("mac-help", "warn_mac", "laptop"), ("win-help", "warn_win", "desktop"),
                                  ("apk-help", "warn_android", "phone"))
    )
    return (f'<section class="dl-section" id="first-steps"><h2>{t["steps_h"]}</h2><ol class="dl-steps">{steps}</ol>'
            f'<div class="dl-warn">{warnings}</div></section>\n')


def previous_models(lang: str) -> str:
    t = T[lang]
    cards = []
    for name, version, anchor, description, hub, doi, result, result_label in MODEL_RELEASES:
        if anchor not in ("phist-v10", "phist-full-v11", "phist-full-v10"):
            continue
        links = [html_link(f"{hub}/tree/{version}", "Hugging Face"), html_link(f"https://doi.org/{doi}", "Zenodo")]
        if result:
            links.append(html_link(result, t[result_label]))
        cards.append(f'<div class="card" id="{anchor}"><h3><bdi dir="ltr">{name} {version}</bdi></h3>'
                     f'<p>{escape(t[description])}</p><div class="row">{"".join(links)}</div></div>')
    return (f'<div class="grid">{"".join(cards)}</div><h3 id="variants">{escape(t["variants"])}</h3>'
            f'<p>{escape(t["variants_text"])}</p>')


def developers(lang: str) -> str:
    t, extra = DESIGN[lang], T[lang]
    headers = "".join(f'<th scope="col">{escape(label)}</th>' for label in t["th"])
    models = "".join(
        f'<tr id="{ident}"><th class="mono" scope="row"><bdi dir="ltr">{name}</bdi></th><td class="mono">v1.1</td>'
        f'<td class="mono">5.7 MB</td><td><bdi dir="ltr">Apache-2.0</bdi></td>'
        f'<td><a href="{escape(url)}">{ico("download")}{t["get"]}</a></td></tr>'
        for ident, (name, url) in zip(("phist-v11", "oldprint-full-v11"), MODEL_DOWNLOADS, strict=True)
    )
    links = "".join(f'<li><a href="{escape(url)}">{ico(icon)}{escape(label)}</a></li>'
                    for icon, label, url in t["links"])
    quick = (f'<p>{escape(extra["package_text"])}</p><p>{escape(extra["intel_text"])} <a href="https://github.com/HeOCR/heocr/blob/main/docs/guide.md#tesseract">{escape(extra["intel_link"])}</a></p><p>{escape(extra["package_install"])}</p>'
             f'<p>{escape(extra["package_models"])}</p><pre class="quick-start"><code>{escape(PACKAGE_INSTALL)}</code></pre>'
             f'<p>{html_link(PACKAGE_PYPI, "PyPI")} · '
             f'{html_link(f"{PACKAGE_REPO}/releases/tag/v{PACKAGE_VERSION}", extra["package_notes"])}</p>')
    install = details(extra["package_setup"], quick, "python-setup", "download-extra")
    tess = escape(extra["instructions"]).replace("Tesseract 5", html_link(TESSERACT, "Tesseract 5"), 1)
    advanced = details(extra["advanced"], f'<p>{tess}</p><pre class="quick-start"><code>{escape(QUICK_START)}</code></pre>'
                       f'<p>{escape(extra["quick_start_file"])}</p>', "tesseract", "download-extra")
    catalog = details(extra["models"], models_table.table(lang) + details(extra["older"], previous_models(lang), "older", "download-extra")
                      + f'<p>{html_link("benchmarks.html", extra["benchmarks"])}</p>', "model-catalog", "download-extra")
    return (
        f'<section class="dl-dev" aria-labelledby="dev-h"><div class="wrap"><details id="dev" open>'
        f'<summary><h2><span id="dev-h">{t["dev_h"]}</span><span class="hint">{t["dev_hint"]}</span>'
        f'{ico("chevron-down", "chev")}</h2></summary><div class="inner">'
        f'<div id="quick-start"><h3>{t["pip_h"]}</h3><p>{t["pip_p"]}</p>'
        f'<div class="code-copy"><code>pip install heocr</code><button hidden type="button" data-copy="pip install heocr" '
        f'data-copied="{escape(t["copied"])}">{ico("copy")}<span aria-live="polite">{t["copy"]}</span></button></div>'
        f'<ul class="dev-links">{links}</ul>{install}</div>'
        f'<div id="models"><h3>{t["models_h"]}</h3><p>{t["models_p"]}</p>'
        f'<div class="tablewrap" tabindex="0" role="region" aria-label="{escape(t["models_h"])}">'
        f'<table><thead><tr>{headers}</tr></thead><tbody>{models}</tbody></table></div>'
        f'<p class="choose">{t["choose_model"]}</p>{catalog}{advanced}</div></div></details></div></section>\n'
    )


def page_footer(lang: str, apps: dict) -> str:
    t = DESIGN[lang]
    pins = [(app["file"], app["sha"]) for app in (apps[key] for key in SYSTEMS[:3]) if app["sha"]]
    pins.extend((PROOFREADER[system]["name"], PROOFREADER[system]["sha256"])
                for system in ("macos", "windows") if PROOFREADER.get(system))
    hashes = "".join(f'<dt>{escape(file)}</dt><dd>{escape(sha)}</dd>' for file, sha in pins)
    links = f'{html_link("release-notes.html", t["all"])} · {html_link("privacy.html", T[lang]["privacy"])}'
    return (
        f'<div class="wrap"><div class="dl-foot"><p>{t["lic"]}</p><p>{links}</p>'
        f'<details><summary>{ico("shield")}{t["sums"]}{ico("chevron-down")}</summary>'
        f'<dl class="sums">{hashes}</dl></details></div></div>\n'
    )


def page(lang: str) -> str:
    t, more = DESIGN[lang], T[lang]
    apps = app_releases()
    prefix = shell.prefix(lang)
    head = shell.head(lang, escape(t["title"]), escape(more["about"]), "download")
    assets = (f'<link rel="stylesheet" href="{prefix}{shell._versioned("heocr-download.css")}">\n'
              f'<script defer src="{prefix}{shell._versioned("heocr-download.js")}"></script>\n')
    head = head.replace("</head>", assets + "</head>")
    cards = "".join(app_card(system, lang, apps[system]) for system in SYSTEMS)
    proof = app_card("proof", lang, apps["proof"])
    return (
        head + shell.header(lang, "download")
        + f'<main id="main" class="dl"><div class="wrap">{hero(lang, apps)}'
        + f'<section class="dl-section" id="apps"><span id="desktop" class="dl-anchor" aria-hidden="true"></span>'
          f'<h2>{t["apps_h"]}</h2><p class="sub">{t["apps_sub"]}</p><ul class="dl-apps">{cards}</ul>'
          f'<div class="dl-more"><div class="label">{t["more_label"]}<p>{t["more_text"]}</p></div>{proof}</div></section>'
        + first_steps(lang) + "</div>\n" + developers(lang) + page_footer(lang, apps) + "</main>\n"
        + shell.footer(lang) + shell.tail(lang)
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

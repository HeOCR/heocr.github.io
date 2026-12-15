"""Build /lab/ and /en/lab/ offline. --refresh reads only public release records."""

from __future__ import annotations

import argparse
import json
import re
from html import escape
from pathlib import Path

import build_system_tables
import four_tables
import lab_counts
import lab_sources
import main_sets
import shell

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "scripts/lab_release.json"

# UI translations. Quantities and source membership come from the release records.
TRACKS = {
    "modern": ("דפוס מודרני", "Modern print", "reader-modern", "tess-modern"),
    "historical": ("דפוס ישן ורש״י", "Old print & Rashi", "reader-print", "tess-oldprint"),
    "literature": ("ספרות", "Literature", "tess-literature", "reader-print"),
    "pointed": ("דפוס מנוקד", "Pointed print", "reader-pointed", "tess-pointed"),
    "handwriting": ("כתב יד מסחרי", "Handwriting · commercial", "reader-handwriting"),
    "nc": ("כתב יד לא מסחרי", "Handwriting · NC", "reader-handwriting-nc"),
    "tables": ("טבלאות", "Tables", "tables"),
    "forms": ("טפסים", "Forms", "forms", "fields", "marks"),
    "digital": ("Office ו־PDF", "Office & PDF", "office", "pdf"),
    "mobile": (
        "מובייל",
        "Mobile",
        "reader-handwriting-mobile",
        "orient-v1",
        "ppocrv5_mobile_det",
        "tess-modern",
        "tess-oldprint",
        "tess-literature",
        "tess-pointed",
    ),
}
TYPES = {
    "old": ("מקור היסטורי", "Historical · real"),
    "modern": ("מקור מודרני", "Modern · real"),
    "real": ("מקורות מתקופות שונות", "Real · mixed periods"),
    "synthetic": ("יצירה סינתטית", "Synthetic"),
    "native": ("מבנה הקובץ", "File structure"),
    "geometry": ("ניתוח גאומטרי", "Geometry"),
    "external": ("מודל חיצוני", "External model"),
    "counts": ("ספירה נפרדת", "Independent counts"),
}
# Display names, origin category and data terms. The weight licence is separate.
SOURCES = {
    "rivok": ("שורות מוויקיטקסט · Rivok", "Wikisource · Rivok", "old", "CC BY-SA 4.0"),
    "pairs": ("זוגות שורות דפוס · HeOCR", "HeOCR print pairs", "old", "CC BY-SA 4.0"),
    "official": ("דברי הכנסת ורשומות", "Knesset & gazettes", "modern", "§6"),
    "sheets": ("דפים מודפסים · HeOCR", "HeOCR print captures", "modern", "CC0 · CC BY 4.0 · Unicode v3"),
    "rendered": ("דפוס בגופנים פתוחים", "Open-font renders", "synthetic", "CC0 · PD"),
    "books": ("סריקות ספרים", "Scanned books", "old", "PD · CC BY-SA"),
    "vilna": ("דפוס וילנה ורש״י", "Vilna & Rashi", "old", "PD · CC BY-SA 4.0"),
    "phone": ("צילומי טלפון · HeOCR", "HeOCR phone captures", "modern", "CC0 1.0"),
    "historical": ("הדמיית דפוס ישן", "Old-print renders", "synthetic", "card"),
    "replay": ("שורות מאימון קודם", "Replay crops", "real", "card"),
    "drawn": ("ניקוד מודרני בגופנים פתוחים", "Modern pointed renders", "synthetic", "PD · CC0 · CC BY 4.0"),
    "biblical": ("צילומי תנ״ך", "Bible photographs", "modern", "private"),
    "pointedBooks": ("סריקות ספרים מנוקדים", "Pointed book scans", "old", "PD"),
    "prayer": ("סריקות סידורים", "Prayer book scans", "old", "PD"),
    "norhand": ("NorHand · נורווגית", "NorHand · Norwegian", "old", "CC BY 4.0"),
    "belfort": ("Belfort · צרפתית", "Belfort · French", "old", "CC BY 4.0"),
    "pinkas": ("פנקסים · Pinkas", "Pinkas registers", "old", "CC BY 4.0"),
    "writers": ("כתב יד עכשווי · HeOCR", "HeOCR modern writers", "modern", "card"),
    "fonts": ("גופני כתב יד", "Handwriting fonts", "synthetic", "CC0 1.0"),
    "gen1": ("מחולל כתב יד · דור 1", "HeOCR generator · Gen 1", "synthetic", "CC0 · CC BY 4.0 · fonts"),
    "gen3": ("מחולל כתב יד · דור 3", "HeOCR generator · Gen 3", "synthetic", "CC0 · CC BY 4.0 · fonts"),
    "scripts": ("כתבי יד בשפות אחרות", "Other writing systems", "real", "MIT"),
    "biblia": ("כתבי יד מימי הביניים", "BiblIA · medieval", "old", "CC BY-NC-SA 4.0"),
    "diffusion": ("הדמיית כתב יד · DiffusionPen", "DiffusionPen", "synthetic", "CC BY 4.0"),
    "glyphs": ("הרכבת אותיות · HHD", "HHD glyph composites", "synthetic", "CC BY 3.0"),
    "captures": ("צילומים וסריקות · HeOCR", "HeOCR photos & scans", "modern", "card"),
    "simulated": ("הדמיית צילומי טלפון", "Simulated photos", "synthetic", "CC0"),
    "openFonts": ("גופנים פתוחים", "Open fonts", "synthetic", "card"),
    "detector": ("גלאי טקסט · PP-OCR", "PP-OCR text detector", "external", "card"),
    "rulings": ("קווים בסריקה", "Scanned rulings", "geometry", ""),
    "paths": ("קווים בקובץ PDF", "PDF vector paths", "geometry", ""),
    "ocrRows": ("שורות שזוהו בסריקה", "OCR rows", "geometry", ""),
    "ocrBoxes": ("תיבות מילים בסריקה", "OCR word boxes", "geometry", ""),
    "widgets": ("שדות בטופס PDF", "PDF widgets", "native", ""),
    "word": ("פסקאות ומספור", "Paragraphs & numbering", "native", ""),
    "slides": ("שקופיות ותאים", "Slides & cells", "native", ""),
    "glyphBoxes": ("תווים ומיקומם", "Characters & boxes", "native", ""),
}
RULE_INPUTS = {
    "tables": ["rulings", "paths"],
    "forms": ["widgets"],
    "fields": ["ocrRows"],
    "marks": ["ocrBoxes"],
    "office": ["word", "slides"],
    "pdf": ["glyphBoxes"],
}
UNITS = {
    "writers": ("כותבים", "writers"),
    "page_clusters": ("קבוצות עמודים", "page clusters"),
    "documents": ("מסמכים", "documents"),
    "form_families": ("משפחות טפסים", "form families"),
    "target_lines_per_side": ("שורות יעד", "target lines"),
    "scored_lines": ("שורות שנבדקו", "scored lines"),
    "masked_lines": ("שורות מוסתרות", "masked lines"),
    "printings": ("מהדורות", "printings"),
    "table_families": ("משפחות טבלאות", "table families"),
    "verified_cells": ("תאים מאומתים", "verified cells"),
    "total_cells": ("תאים בסך הכול", "total cells"),
    "variants": ("גרסאות", "variants"),
    "pages_per_variant": ("עמודים לגרסה", "pages per variant"),
    "print_and_scan_pages": ("עמודים שהודפסו ונסרקו", "print-and-scan pages"),
    "simulated_pages": ("עמודים בהדמיה", "simulated pages"),
    "publishers": ("מפרסמים", "publishers"),
    "lines": ("שורות", "lines"),
    "pages": ("עמודים", "pages"),
    "images": ("תמונות", "images"),
    "samples": ("דגימות", "samples"),
    "files": ("קבצים", "files"),
    "steps": ("צעדים", "steps"),
    "approx": ("שורות", "lines"),
    "pretrain": ("שורות באימון המקדים", "pretraining lines"),
    "specialize": ("שורות בעברית", "Hebrew lines"),
    "pages_min": ("עמודים לפחות", "pages minimum"),
    "lines_min": ("שורות לפחות", "lines minimum"),
}


def benchmarks():
    """Use the same active view and denominators as four_tables, without copying any rows."""
    data = build_system_tables.load()
    scores = main_sets.load_scores()
    pages, images = four_tables.counts(data, scores, four_tables.load_combined())["all"]
    release = json.loads(four_tables.RELEASE_CHECK.read_text())
    lit = release["kept"]["literature"] if four_tables.runs_version(data) == release["version"] else {}

    def description(path, unit):
        return lab_sources.count(json.loads(path.read_text())["description"]["en"], rf"(\d+) {unit}\b")

    tables = json.loads(four_tables.TABLE_SCANS.read_text())["results"]["columns"]
    return data["heocr_version"], {
        "modern": ("modern", dict(pages=pages, images=images)),
        "historical": ("old-books", dict(pages=scores["phist"]["leaves"])),
        "literature": ("literature-unpointed", dict(pages=lit.get("pages", scores["pbyh"]["pages"]))),
        "pointed": ("literature-pointed", dict(pages=lit.get("pointed_pages", scores["pointed"]["pages"]))),
        "handwriting": ("handwriting", dict(lines=description(four_tables.HANDWRITING, "lines"))),
        "tables": (
            "table-scans",
            dict(pages=sum(lab_sources.count(c["label"]["en"], r"(\d+) pages") for c in tables)),
        ),
        "office": ("office-files", dict(files=description(four_tables.BORN_DIGITAL, "files"))),
        "pdf": (
            "pdf-files",
            dict(
                files=description(four_tables.BORN_DIGITAL_PDF, "documents"),
                pages=description(four_tables.BORN_DIGITAL_PDF, "pages"),
            ),
        ),
    }


def numbers(values, i):
    if any(k not in UNITS or type(n) is not int or n < 0 for k, n in values.items()):
        raise ValueError("Only aggregate counts may cross the split boundary")
    return " · ".join(
        f'<bdi dir="ltr">{"≈" if k in ("approx", "pretrain") else ""}{v:,}</bdi> {UNITS[k][i]}'
        for k, v in values.items()
    )


def stages(key, rec, i):
    def t(he, en):
        return (he, en)[i]

    random = t("משקלים אקראיים", "Random weights")
    parent = rec.get("parent", "")
    if key.startswith("tess-"):
        start = "Old print " + parent if parent else "Rivok Full"
        dose = numbers(dict(steps=rec["steps"]), i) if "steps" in rec else t("אימון המשך", "Fine-tuning")
        return [start, dose, "INT8"]
    return {
        "reader-modern": [random, t("שורות דפוס", "Print lines"), "FP16"],
        "reader-print": [random, t("דפוס מרובע ורש״י", "Square & Rashi"), "FP16", "INT8"],
        "reader-pointed": [
            "Print " + parent,
            t("שיטת ניקוד", "Pointing convention") + " · " + numbers({"lines": rec.get("convention", 0)}, i),
            t("שורות מנוקדות", "Pointed lines"),
            "INT8",
        ],
        "reader-handwriting": [
            random,
            t("1 · רב־לשוני", "1 · Multilingual"),
            t("2 · עברית", "2 · Hebrew"),
            "Gen 1",
            "Gen 3",
        ],
        "reader-handwriting-nc": [
            t("אימון רב־לשוני", "Multilingual pretraining"),
            t("עברית", "Hebrew"),
            "Mishkefet-v1",
            t("עותק ללא שינוי", "Unchanged copy"),
        ],
        "reader-handwriting-mobile": [
            "Handwriting " + parent,
            t("זיקוק", "Distillation"),
            "INT8",
            "Android · iOS",
        ],
        "orient-v1": [random, t("זיהוי כיוון השורה", "Detect line orientation"), "ncnn"],
        "ppocrv5_mobile_det": ["PP-OCR", t("זיהוי אזורי טקסט", "Detect text regions"), "ncnn"],
        "tables": [
            t("זיהוי קווים", "Detect rulings"),
            t("בניית רשת", "Build grid"),
            t("קריאת תאים", "Read cells"),
        ],
        "fields": ["OCR", t("יישור שורות", "Align rows"), t("צימוד שדה וערך", "Pair labels and values")],
        "marks": ["OCR", t("איתור משבצות", "Locate boxes"), t("קריאת סימון X", "Read X marks")],
        "forms": ["AcroForm", t("זיהוי שדות", "Find fields"), t("קריאת ערכים שמורים", "Read stored values")],
        "office": ["DOCX · PPTX · XLSX", t("פענוח מבנה", "Parse structure"), t("סדר קריאה", "Reading order")],
        "pdf": ["PDFium", t("שכבת טקסט", "Text layer"), t("בניית שורות", "Line grouping")],
    }[key]


def inventory(scope, rows, i):
    """Show panels separately, without inferring model use, totals or unseen counts."""

    def t(he, en):
        return (he, en)[i]

    groups = lab_counts.groups(scope, rows, i)
    if not any(groups.values()):
        return {}, ""
    planned = scope == "forms"
    summary = {}
    sections = []
    for split, entries in groups.items():
        if not entries:
            continue
        label = t("מתוכנן", "Planned") if planned else ""
        items = []
        for name, values in entries:
            fields = []
            for unit, n in values.items():
                if n is None:
                    fields.append(f"<bdi>—</bdi> {UNITS[unit][i]}")
                elif n == 1 and unit in ("writers", "documents"):
                    fields.append(
                        {"writers": t("כותב אחד", "1 writer"), "documents": t("מסמך אחד", "1 document")}[unit]
                    )
                else:
                    fields.append(numbers({unit: n}, i))
            details = " · ".join(fields)
            items.append(f"<div><dt>{name}</dt><dd>{details}</dd></div>")
        if not label:
            if len(entries) == 1 or scope == "mobile":
                label = numbers(
                    {k: n for k, n in entries[0][1].items() if k in ("pages", "lines") and n is not None}, i
                )
            else:
                label = f"<bdi>{len(entries)}</bdi> " + t("קבוצות", "sets")
        summary[split] = label
        heading = f"<bdi>{split}</bdi>" + (f" · {label}" if planned else "")
        sections.append(f"<div><h4>{heading}</h4><dl>{''.join(items)}</dl></div>")
    note = t(
        "הספירות מתייחסות למסלול כולו. חלק מהקבוצות חופפות.",
        "Counts cover the whole track. Some sets overlap.",
    )
    if scope == "modern":
        note = t(
            "במפה מוצג גודל המדד המקושר. כאן מוצגת קבוצת בדיקה נפרדת.",
            "The map shows the linked system benchmark. The figures below cover a separate test set.",
        )
    if scope == "mobile":
        note = t(
            "קבוצת הבחירה משותפת למסלול כתב היד ולמובייל. גודל הקבוצה הסינתטית אינו ידוע.",
            "Mobile and handwriting share the same selection panel. The synthetic panel size is unknown.",
        )
    if planned:
        note = t(
            "יעדי האיסוף לכל חלוקה. האיסוף טרם החל.",
            "Collection targets for each split. Collection has yet to begin.",
        )
    title = t("גודל הקבוצות במסלול", "Set sizes across the track")
    return (
        summary,
        f"""<div class="inventory"><h3>{title} <time>{lab_counts.AS_OF}</time></h3>
<p>{note}</p><div class="split-groups">{"".join(sections)}</div></div>""",
    )


def panel(track, key, lock, tests, i, rows):
    def t(he, en):
        return (he, en)[i]

    rule = key in lab_sources.RULES
    rec = lock["training"].get(key, {})
    version = lock["engine"]
    benchmark = key if rule else track
    if track == "mobile" and key.startswith("tess-"):
        benchmark = {"tess-oldprint": "historical"}.get(key, key.removeprefix("tess-"))
    anchor, test = tests.get(benchmark, (None, {}))
    scope = "forms" if track == "forms" else benchmark
    if track == "mobile" and key != "reader-handwriting-mobile":
        scope = ""
    split_sizes, breakdown = inventory(scope, rows, i)
    dev = split_sizes.get("DEV")
    test_size = numbers(test, i) or split_sizes.get("TEST")
    inventory_note = t("פירוט הקבוצות מתחת למפה.", "See the set sizes below the map.")
    if scope == "historical":
        inventory_note = t("שורות בכתב רש״י.", "Rashi-script lines.")
    elif scope == "mobile":
        inventory_note = t("קבוצת הבחירה של קורא כתב היד באנדרואיד.", "Android handwriting selection panel.")
    if rule:
        label = {
            "office": "Office",
            "pdf": "PDF",
            "forms": "AcroForm",
            "fields": "form_grid_rows",
            "marks": "form_marks",
            "tables": "Grid",
        }[key]
        model = f"heocr {version} · {label}"
        url = f"https://github.com/HeOCR/heocr/blob/v{version}/src/heocr/{lab_sources.RULES[key][0]}"
        sources = dict.fromkeys(RULE_INPUTS[key], {})
        terms = t("כללי חילוץ", "Extraction rules")
    else:
        card = lock["cards"][key]
        model = key + " " + card["version"]
        if "repo" in card:
            url = lab_sources.HF + card["repo"] + "/tree/" + card["revision"]
        else:
            url = f"https://github.com/HeOCR/heocr/blob/v{version}/src/heocr/models_data/NOTICE.{key}"
        sources = rec["sources"]
        terms = card["licence"].upper().replace("APACHE", "Apache")
    links = (
        f'<a href="{url}">{t("קוד המקור", "Source code") if rule else t("כרטיס המודל", "Model card")} ↗</a>'
    )
    if key == "reader-handwriting-nc":
        upstream = lock["cards"]["upstream"]
        links += f'<a href="{lab_sources.HF}{upstream["repo"]}/tree/{upstream["revision"]}">Mishkefet ↗</a>'
    if anchor:
        caption = (
            t("מדד המערכת במחשב", "Desktop system benchmark")
            if track == "mobile"
            else t("מדד המערכת", "System benchmark")
        )
        links += f'<a href="../benchmarks.html#xso-{anchor}">{caption} ↗</a>'
    else:
        links += "<span>" + t("אין שורת מדד שפורסמה", "No published benchmark row") + "</span>"
    chain = "".join(f"<li><bdi>{s}</bdi></li>" for s in stages(key, rec, i))
    missing = t("לא פורסם", "Unreported")
    na = t("לא חל", "N/A")

    def node(uid, name, value, kind, detail, dest=""):
        return (
            f'<button type="button" class="node {kind}" data-id="{uid}" data-to="{dest}" '
            f'data-info="{escape(detail)}" aria-pressed="false"><b><bdi>{name}</bdi></b>'
            f"<span>{value}</span></button>"
        )

    left = []
    middle = []
    cats = {}
    for uid, counts in sources.items():
        he, en, kind, credit = SOURCES[uid]
        name = t(he, en)
        cats.setdefault(kind, []).append(uid)
        credit = {
            "card": t("ראו כרטיס מודל", "See model card"),
            "private": t("תצלומים פרטיים, טקסט בנחלת הכלל", "Private images, public-domain text"),
            "§6": t("סעיף 6 לחוק זכות יוצרים", "Copyright Act §6"),
        }.get(credit, credit)
        credit = credit.replace("fonts", t("רישיונות הגופנים", "font licences"))
        info = TYPES[kind][i] + (
            " · " + t("רישיון המקור", "Source terms") + " · " + credit if credit else " · " + model
        )
        if uid in lock["manifests"]:
            size = lock["manifests"][uid]["public_rows"]
            info += (
                " · "
                + t("שורות בחלק הציבורי של מאגר המקור", "Public rows in the source release")
                + f" · {size:,}"
            )
        if not rule and not counts:
            info += " · " + t("מספר שורות האימון לא פורסם", "Training line count unreported")
        left.append(
            node(
                uid, name, numbers(counts, i) or (credit if len(credit) <= 19 else missing), kind, info, kind
            )
        )
    for kind, group in cats.items():
        middle.append(
            node(
                kind,
                TYPES[kind][i],
                t("מקורות", "Sources") + f" · {len(group)}",
                kind,
                " · ".join(SOURCES[x][i] for x in group),
                "out",
            )
        )
    if dev or test_size:
        middle.append(
            node(
                "counts",
                TYPES["counts"][i],
                t("ללא פרטי מקור", "Totals only"),
                "counts",
                t("ספירות אלה נפרדות מנתוני האימון.", "These counts are separate from training inputs."),
                " ".join(x for x, active in (("dev", dev), ("test", test_size)) if active),
            )
        )
    train_note = t(
        "הספירה מתייחסת לשלב המוצג. אין לחבר שלבים חופפים.",
        "Counts refer to the displayed stage. Overlapping stages are not additive.",
    )
    if "samples" in rec.get("train", {}):
        train_note = t("אותה שורה יכולה להידגם פעמים רבות.", "The same line can be sampled more than once.")
    if key == "reader-handwriting":
        train_note = t(
            "סכום השורות והעמודים שדווחו במפורש, בלי לספור מחדש שורות מאימון קודם.",
            "Reported line and page counts, counting reused training groups once.",
        )
    if key == "reader-pointed":
        train_note = t("ספירת השורות בשלב השני.", "Line count for the second stage.")
    if rule:
        train_note = t("כללי מבנה ללא אימון נפרד.", "Structure rules require no separate training.")
    right = [
        node(
            "out",
            "TRAIN" if not rule else "TRAIN · " + na,
            numbers(rec.get("train", {}), i) or (stages(key, rec, i)[-1] if rule else missing),
            "train",
            train_note,
        ),
        node(
            "dev",
            "DEV",
            dev or (na if rule else "—"),
            "counts",
            inventory_note if dev else (na if rule else missing),
        ),
        node(
            "test",
            "TEST",
            test_size or "—",
            "counts",
            t("הספירה מתייחסת למדד המערכת המקושר.", "Count for the linked system benchmark.")
            if test
            else (inventory_note if test_size else missing),
        ),
    ]
    columns = "".join(
        f'<div class="lane"><h3>{heading}</h3><div>{"".join(items)}</div></div>'
        for heading, items in [
            (t("מקור", "Source"), left),
            (t("סוג", "Type"), middle),
            (t("תפקיד", "Role") if rule else t("חלוקה", "Split"), right),
        ]
    )
    return f'''<article data-model="{key}" hidden>
<div class="model"><h2 dir="ltr">{model}</h2><span class="terms">{terms}</span><div class="links">{links}</div></div>
<ol class="stages">{chain}</ol>
<div class="map"><svg aria-hidden="true" focusable="false"></svg>{columns}</div>
<div class="readout" role="status"></div>{breakdown}</article>'''


def page(lang, lock, tests, rows=None):
    if rows is None:
        rows = json.loads(lab_counts.SNAPSHOT.read_text())
    lab_counts.validate(rows)
    i = shell.LANGS.index(lang)

    def t(he, en):
        return (he, en)[i]

    title = t("מפת הנתונים", "Data map")
    subtitle = t(
        "מאילו מקורות למד כל קורא, ואיך נבדקה המערכת?",
        "What did each reader learn from, and how was the system tested?",
    )

    def nested(fragment):
        return re.sub(r'\b(href|src)="(?!#|/|[a-z]+:)', r'\1="../', fragment)

    head = nested(shell.head(lang, f"{title} · {shell.STR[lang]['nav']['lab']} · HeOCR", subtitle, "lab"))
    base = "../" + shell.prefix(lang)
    head = head.replace(
        "</head>", f'<link rel="stylesheet" href="{base}{shell._versioned("lab.css")}">\n</head>'
    )

    def variant(track, model):
        if track == "mobile":
            if model.startswith("tess-"):
                return TRACKS[{"tess-oldprint": "historical"}.get(model, model.removeprefix("tess-"))][i]
            return {
                "reader-handwriting-mobile": t("כתב יד", "Handwriting"),
                "orient-v1": t("כיוון", "Orientation"),
                "ppocrv5_mobile_det": t("זיהוי טקסט", "Detection"),
            }[model]
        if track == "forms":
            return {
                "forms": "AcroForm",
                "fields": t("שדות בסריקה", "Scanned fields"),
                "marks": t("סימוני בחירה", "Check marks"),
            }[model]
        if model in ("office", "pdf"):
            return "Office" if model == "office" else "PDF"
        return "Tesseract" if model.startswith("tess-") else t("קורא שורות", "Line reader")

    tabs, panels = [], []
    for k, item in TRACKS.items():
        tabs.append(
            f'<button role="tab" id="tab-{k}" aria-controls="panel-{k}" aria-selected="false">{item[i]}</button>'
        )
        keys = item[2:]
        switch = ""
        if len(keys) > 1:
            switch = (
                '<div class="variants">'
                + "".join(
                    f'<button data-view="{m}" aria-pressed="false">{variant(k, m)}</button>' for m in keys
                )
                + "</div>"
            )
        panels.append(
            f'<section role="tabpanel" aria-labelledby="tab-{k}" id="panel-{k}" hidden>{switch}'
            + "".join(panel(k, key, lock, tests, i, rows) for key in keys)
            + "</section>"
        )
    return (
        head
        + nested(shell.header(lang, "lab"))
        + f'''<main id="main" class="lab wrap">
<div class="intro"><div><span class="eyebrow">{t("מעבדה", "Lab")} / <bdi>HeOCR {lock["engine"]}</bdi></span>
<h1>{title}</h1><p>{subtitle}</p></div>
<button type="button" id="motion" data-pause="{t("עצירת תנועה", "Pause motion")}" data-play="{
            t("הפעלת תנועה", "Play motion")
        }"></button></div>
<div role="tablist" aria-label="{t("מסלולים", "Tracks")}">{"".join(tabs)}</div>
{"".join(panels)}
<noscript>{t("יש להפעיל JavaScript להצגת המפה.", "Enable JavaScript to explore the map.")}</noscript>
<p class="hint">{
            t(
                "בוחרים צומת כדי לראות את הקשרים ואת רישיון המקור. עובי הקווים אינו מייצג כמות. נתון חסר אינו אפס.",
                "Select a node to inspect connections and source terms. Line width does not encode volume. A missing count is unknown.",
            )
        }</p>
</main><footer class="wrap lab-foot"><a href="../datasets.html">{shell.STR[lang]["nav"]["datasets"]}</a>
<a href="../benchmarks.html">{shell.STR[lang]["nav"]["bench"]}</a>
<a href="https://github.com/HeOCR/heocr.github.io/blob/main/scripts/lab_release.json">{
            t("רשומות המקור", "Source records")
        }</a></footer>
<script src="{base}{shell._versioned("lab.js")}"></script>'''
        + nested(shell.tail(lang))
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--counts-from", type=Path, help="Project an approved public count inventory")
    args = parser.parse_args()
    rows = (
        lab_counts.project(args.counts_from)
        if args.counts_from
        else json.loads(lab_counts.SNAPSHOT.read_text())
    )
    lab_counts.validate(rows)
    version, tests = benchmarks()
    lock = lab_sources.refresh(version) if args.refresh else json.loads(LOCK.read_text())
    if lock["engine"] != version:
        raise SystemExit("Release changed. Run scripts/build_lab_datamap.py --refresh")
    files = {
        ROOT / shell.site_path(lang, "lab") / "index.html": page(lang, lock, tests, rows)
        for lang in shell.LANGS
    }
    files[lab_counts.SNAPSHOT] = json.dumps(rows, indent=2) + "\n"
    files[LOCK] = json.dumps(lock, indent=2) + "\n"
    for path, text in files.items():
        if args.check:
            if not path.exists() or path.read_text() != text:
                raise SystemExit(f"Stale Lab output: {path}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(text)


if __name__ == "__main__":
    main()

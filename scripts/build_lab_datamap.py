"""Build /lab/ and /en/lab/ offline. --refresh reads only public release records."""

from __future__ import annotations

import argparse
import json
import re
from html import escape
from pathlib import Path

import build_hw_synthetic
import build_print_synthetic
import build_system_tables
import lab_training
import lab_counts
import lab_sources
import shell

ROOT = Path(__file__).resolve().parents[1]
# The Lab may stay behind the benchmark tables: an entry {benchmark version: Lab version} holds it there, --refresh included,
# until its own refresh PR, which removes the entry.
HELD: dict[str, str] = {}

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
    "invented": ("מסמכים שהמצאנו, בהדמיית צילום", "Invented documents, simulated photos", "synthetic", "card"),
    "inventedForms": ("טפסים ומכתבים שהמצאנו", "Invented forms & letters", "synthetic", "CC0"),
    "statistics": ("טבלאות סטטיסטיות", "Statistical tables", "modern", "card"),
    "publicDocs": ("מסמכים של גופים ציבוריים", "Public bodies’ documents", "modern", "card"),
    "publicPages": ("עמודים מודפסים ממסמכים ציבוריים", "Printed public pages", "modern", "card"),
    "books": ("סריקות ספרים", "Scanned books", "old", "PD · CC BY-SA"),
    "vilna": ("דפוס וילנה ורש״י", "Vilna & Rashi", "old", "PD · CC BY-SA 4.0"),
    "phone": ("צילומי טלפון · HeOCR", "HeOCR phone captures", "modern", "CC0 1.0"),
    "historical": ("הדמיית דפוס ישן", "Old-print renders", "synthetic", "card"),
    "replay": ("שורות מאימון קודם", "Replay crops", "real", "card"),
    "drawn": ("ניקוד מודרני בגופנים פתוחים", "Modern pointed renders", "synthetic", "card"),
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
    "diffusion": ("הדמיית כתב יד · DiffusionPen", "DiffusionPen", "synthetic", "MIT"),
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
SUBGROUPS = {
    "arabic": ("ערבית", "Arabic"),
    "english": ("אנגלית", "English"),
    "norwegian": ("נורווגית", "Norwegian"),
    "pby": ("פרויקט בן־יהודה", "Project Ben-Yehuda"),
    "cbs": ("הלשכה המרכזית לסטטיסטיקה", "Central Bureau of Statistics"),
    "insurance": ("המוסד לביטוח לאומי", "National Insurance Institute"),
    "bank": ("בנק ישראל", "Bank of Israel"),
    "gazettes": ("רשומות", "Official gazettes"),
    "salkinson": ("תנ״ך זלקינסון–גינצבורג", "Salkinson–Ginsburg Bible"),
    "nachmuli": ("סידור נחמולי, קורפו", "Nachmuli prayer book, Corfu"),
    "openScans": ("ספרים מודרניים, ארכיון האינטרנט וויקישיתוף", "Modern books, Internet Archive & Wikimedia Commons"),
    "parliament": ("דברי הכנסת", "Parliamentary records"),
    "laws": ("חוקים", "Statutes"),
    "photos": ("תצלומים", "Photos"),
    "scans": ("סריקות", "Scans"),
    "ballpoint": ("עט כדורי או ג׳ל", "Ballpoint or gel"),
    "fountain": ("עט נובע", "Fountain pen"),
    "marker": ("טוש", "Marker"),
    "phone_a": ("טלפון א׳", "Phone A"),
    "phone_b": ("טלפון ב׳", "Phone B"),
}
UNITS = {
    "glyph_writers": ("כותבים למאגר האותיות", "glyph-source writers"),
    "updates": ("עדכונים", "updates"),
    "font_count": ("גופנים", "fonts"),
    "styles": ("סגנונות כתיבה", "writing styles"),
    "calibration": ("דוגמאות לכיול", "calibration crops"),
    "groups": ("קבוצות מקור", "source groups"),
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
    """Link to the public system rows. Only the approved inventory supplies split sizes."""
    return build_system_tables.load()["heocr_version"], {
        "modern": "modern",
        "historical": "old-books",
        "literature": "literature-unpointed",
        "pointed": "literature-pointed",
        "handwriting": "handwriting",
        "tables": "table-scans",
        "office": "office-files",
        "pdf": "pdf-files",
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
        "reader-modern": [random, t("שורות ממסמכים", "Document lines"), "FP16"],
        "reader-print": [random, t("דפוס מרובע ורש״י", "Square & Rashi"), "FP16", "INT8"],
        "reader-pointed": [
            "Print " + parent,
            t("1 · אימון כללי", "1 · General training") + " · " + numbers({"lines": rec.get("encoder", 0)}, i),
            t("2 · שיטות ניקוד", "2 · Pointing conventions"),
            t("3 · סימני ניקוד", "3 · Vowel marks") + " · " + numbers({"lines": rec.get("marks", 0)}, i),
        ],
        "reader-handwriting": [
            random,
            t("1 · רב־לשוני", "1 · Multilingual"),
            t("2 · עברית", "2 · Hebrew"),
            "Gen 1",
            "Gen 3 · " + numbers({"updates": rec.get("updates", 0)}, i),
        ],
        "reader-handwriting-nc": [
            t("אימון רב־לשוני", "Multilingual pretraining"),
            "Mishkefet-v1",
            t("כוונון עדין", "Fine-tuning") + " · " + numbers({"updates": rec.get("updates", 0)}, i),
            "FP16",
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
            if split == "TEST" and len(entries) > 1:
                label = " · ".join(numbers({"lines": item["lines"]}, i) for _, item in entries)
            elif len(entries) == 1 or scope == "mobile":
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
            "קבוצת הבדיקה במסלול נפרדת ממדד המערכת המקושר.",
            "The track test set is separate from the linked system benchmark.",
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
    anchor = tests.get(benchmark)
    scope = "forms" if track == "forms" else benchmark
    if track == "mobile" and key in ("orient-v1", "ppocrv5_mobile_det"):
        scope = ""
    split_sizes, breakdown = inventory(scope, rows, i)
    dev = split_sizes.get("DEV")
    test_size = split_sizes.get("TEST")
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
    missing = t("אין ספירה נפרדת", "No separate count")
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
        value = numbers(counts, i)
        if not value:
            if rule:
                value = terms
            elif key == "tess-literature":
                value = t("בספירה המשותפת", "In shared total")
            elif key == "ppocrv5_mobile_det":
                value = t("משקלים מוכנים", "Pretrained weights")
            else:
                value = credit
        left.append(node(uid, name, value, kind, info, kind))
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
    if key in lab_training.PINS:
        train_note = t(
            "שורות מקובצי האימון. ספירת העמודים כוללת רק את ההדמיות. הדגימות כוללות חזרות ויצירה בזמן האימון.",
            "Rows in the training files. Page totals cover rendered pages only. Samples include repeats and on-the-fly generation.",
        )
    if key == "reader-handwriting":
        train_note = t(
            "כל קבוצת שורות נספרת פעם אחת. מספר הכותבים מתייחס למקור האותיות של המחולל.",
            "Each group of lines is counted once. The writer count refers to the generator’s source glyphs.",
        )
    if key == "reader-pointed":
        train_note = t("ספירת השורות בשלב השני.", "Line count for the second stage.")
    if key == "ppocrv5_mobile_det":
        train_note = t("מודל חיצוני ללא אימון נוסף.", "External model used without additional training.")
    if rule:
        train_note = t("כללי מבנה ללא אימון נפרד.", "Structure rules require no separate training.")
    train = dict(rec.get("train", {}))
    if not rule:
        if rec.get("steps"):
            train["steps"] = rec["steps"]
        train["groups"] = len(sources)
    right = [
        node(
            "out",
            "TRAIN" if not rule else "TRAIN · " + na,
            numbers(train, i) or stages(key, rec, i)[-1],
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
            t("ספירות מצטברות למסלול.", "Aggregate counts for this track.") if test_size else missing,
        ),
    ]
    if rec.get("parts"):
        sub = " · ".join(
            SUBGROUPS[lang][i] + " " + numbers({"lines": n}, i) for lang, n in rec["parts"].items()
        )
        detail = t("מתוך שורות האימון המקדים", "Subsets of the pretraining lines")
        breakdown = f'<div class="inventory"><h3>{detail}</h3><p>{sub}</p></div>' + breakdown
    if rec.get("breakdown"):
        parts = []
        for stage, totals in rec["breakdown"].items():
            heading = (
                t("השלב השלישי: סימני הניקוד", "Third stage: vowel marks") if stage == "marks" else SOURCES[stage][i]
            )
            detail = " · ".join(
                SUBGROUPS[sub][i] + " " + numbers({"lines": n}, i) for sub, n in totals.items()
            )
            parts.append(f"<div><dt>{heading}</dt><dd>{detail}</dd></div>")
        breakdown = (
            '<div class="inventory"><h3>'
            + t("פירוט שורות האימון", "Training line breakdown")
            + "</h3><dl>"
            + "".join(parts)
            + "</dl></div>"
        ) + breakdown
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


def posts(lang, title, subtitle):
    """The list at the top of the Lab, newest first: (ISO date, date as shown, link, title, one line). A new post is added here."""
    i = shell.LANGS.index(lang)
    hw = build_hw_synthetic.T[lang]
    pr = build_print_synthetic.T[lang]
    items = [
        ("2026-12-25", pr["date"], "../synthetic-print.html", build_print_synthetic.read(lang)["title"], pr["line"]),
        (
            "2026-12-24",
            hw["date"],
            "../synthetic-handwriting.html",
            hw["title"],
            (
                "אימנו קורא על שורות שנוצרו במחשב, ואז הוספנו מעט שורות אמיתיות. ניסיוני.",
                "We trained a reader on computer-generated lines, then added a few real ones. Experimental.",
            )[i],
        ),
        ("2026-12-15", ("15 בדצמבר 2026", "15 December 2026")[i], "#data-map", title, subtitle),
    ]
    rows = "".join(
        f'<li><time datetime="{iso}">{shown}</time><a href="{href}">{escape(name)}</a><p>{line}</p></li>\n'
        for iso, shown, href, name, line in sorted(items, reverse=True)
    )
    return (
        f'<nav class="posts" aria-labelledby="posts-title"><h2 id="posts-title">{("פוסטים מהמעבדה", "Lab posts")[i]}</h2>\n'
        f"<ul>\n{rows}</ul></nav>\n"
    )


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
{posts(lang, title, subtitle)}<div class="intro" id="data-map"><div><span class="eyebrow">{t("מעבדה", "Lab")} / <bdi>HeOCR {lock["engine"]}</bdi></span>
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
<p class="lab-foot"><a href="../datasets.html">{shell.STR[lang]["nav"]["datasets"]}</a>
<a href="../benchmarks.html">{shell.STR[lang]["nav"]["bench"]}</a>
<a href="../handwriting-datasets.html">{t("מאגרי כתב יד", "Handwriting datasets")}</a>
<a href="../synthetic-handwriting.html">{t("ניסוי: כתב יד שנוצר במחשב", "Experiment: generated handwriting")}</a>
<a href="../synthetic-print.html">{t("ניסוי: דפוס שנוצר במחשב", "Experiment: generated print")}</a>
<a href="https://github.com/HeOCR/heocr.github.io/blob/main/scripts/lab_release.json">{
            t("רשומות המקור", "Source records")
        }</a></p>
</main>
{nested(shell.footer(lang))}<script src="{base}{shell._versioned("lab.js")}"></script>'''
        + nested(shell.tail(lang))
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument(
        "--train-from",
        nargs=1,
        type=Path,
        metavar="PRINT",
        help="Recount the pinned TRAIN label file offline",
    )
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
    lock = lab_sources.refresh(HELD.get(version, version)) if args.refresh else json.loads(LOCK.read_text())
    snapshot = (
        {k: lab_training.project(path, k) for k, path in zip(lab_training.PINS, args.train_from, strict=True)}
        if args.train_from
        else json.loads(lab_training.SNAPSHOT.read_text())
    )
    lab_training.apply(lock, snapshot)
    if not args.refresh and lock["engine"] != HELD.get(version, version):
        raise SystemExit("Release changed. Run scripts/build_lab_datamap.py --refresh")
    files = {
        ROOT / shell.site_path(lang, "lab") / "index.html": page(lang, lock, tests, rows)
        for lang in shell.LANGS
    }
    files[lab_training.SNAPSHOT] = json.dumps(snapshot, indent=2) + "\n"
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

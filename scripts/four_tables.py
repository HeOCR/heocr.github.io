"""The main benchmarks page (approved by Shay, 2026-12-03; UC-W real reports taken off 2026-12-09): modern documents, old books, literature.

Section 1 puts PH1, PS-v1 and P-mod-open in one table under two controls: which documents, and what is measured. Its combined
figure (every printed page counted once) comes from scorer's file in benchmarks/modern-documents.json and is never computed here;
until it is there, the combined cells say they are in preparation. The single-set choices show the figures already published.
Every view is in the page: without JavaScript the controls still switch them (CSS), and where CSS :has is missing all views show.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction
from pathlib import Path

import build_system_tables as tables
import ext_summary
import glance
import main_sets
import reader_access
import cta
import shell

ROOT = Path(__file__).resolve().parents[1]
COMBINED = ROOT / "benchmarks" / "modern-documents.json"
REGISTERED_V01 = ROOT / "benchmarks" / "pmod-registered-v01.json"   # the set's pooled figure per capture type, P-mod-open v0.1
WIDE_SCAN = ROOT / "benchmarks" / "wide-scan.json"        # the wide set's scan row, as eval wrote it (file named inside)
RELEASE_CHECK = ROOT / "benchmarks" / "release-0.4.12.json"
EXTERNAL = ROOT / "benchmarks" / "external-benchmarks.json"
HANDWRITING = ROOT / "benchmarks" / "handwriting.json"     # one set made by others: modern handwritten lines
TABLE_SCANS = ROOT / "benchmarks" / "table-scans.json"   # tables printed and scanned (our held-out table-scans v1)
PRINT_RELEASE = ROOT / "benchmarks" / "print-release.json"   # our release on old books and literature, and its row with defaults
BORN_DIGITAL = ROOT / "benchmarks" / "born-digital.json"   # Office files read as files (Office v1 small set)
BORN_DIGITAL_PDF = ROOT / "benchmarks" / "born-digital-pdf.json"  # PDF files with their text inside (PDF-D T small set)
e = tables.e

DOCS = ("all", "office", "official", "hard")
MEASURES = ("P", "O")
COLUMNS = {"all": ("all", "photo", "scan"), "office": ("all", "photo", "scan"),
           "official": ("all", "photo", "scan", "digital"), "hard": ("all", "flat", "angle", "crumpled", "lowlight")}
SET_OF = {"office": "ph1", "official": "p-mod-open", "hard": "psv1"}
# one system's key (also the key in scorer's combined file) -> its id on PH1 / PS-v1 and its lane on P-mod-open
HEOCR = "heocr-0.4.12"    # the lane of our runs (system-tables.json "heocr_runs"); rows are named after "heocr_version"
SYSTEMS = {
    HEOCR: ("heocr", HEOCR), "rivok-full": ("rivok_tesseract", "rivok-full"),
    "rivok-lite": ("rivok_tesseract_lite", "rivok-lite"), "rivok-paddle": ("rivok_paddle", "rivok-paddle-native"),
    "tessdata-best": ("stock_tesseract", "best"), "tessdata-fast": ("tesseract_fast", "fast"),
    "claude-haiku-5-5": ("claude_haiku", "claude-haiku-5-5"), "gemini-3-8-flash": ("gemini_flash", "gemini-3-8-flash"),
    "google-vision": ("google_vision", "google-vision"), "google-docai": ("google_docai", "google-docai"),
    "gpt-6.1-terra": ("openai_terra", "gpt-6.1-terra"),
    "mistral-ocr-4": ("mistral_ocr", "mistral-ocr-4"),
    "gemma-4-31b-it": ("gemma_4_31b", "gemma-4-31b-it"),
}
# measured on some choices only so far: a row only where the choice has a figure for it, never a row of empty cells
WHERE_MEASURED = ("gpt-6.1-terra", "mistral-ocr-4", "gemma-4-31b-it")
PMOD_CAPTURE = {"photo": ("phone-a", "phone-b"), "digital": ("issuer-render",)}

TEXT = {
    "en": {
        "title": "Benchmarks",
        "lede": "Four kinds of documents, and separately a wide set of real documents as simulated scans. For the four kinds, each family shows its best system, and a button opens everything tested.",
        "modern": "Modern documents", "old": "Old books", "literature": "Literature",
        "docs": "Documents", "measure": "What is measured",
        "choice_all": "All", "choice_office": "Office documents (PH1)", "choice_official": "Official publications (P-mod-open)", "choice_hard": "Photos in hard conditions (PS-v1)",
        "measure_P": "Full reading, order included", "measure_O": "Order and spaces ignored",
        "col_all": "All", "col_photo": "Photographed", "col_scan": "Scanned", "col_digital": "Digital", "col_flat": "Flat", "col_angle": "Angle", "col_crumpled": "Crumpled", "col_lowlight": "Dark",
        "count": "{pages} printed pages, {images} images.",
        "as_published": "The set's figures as published.",
        "once": "Each printed page counts once.",
        "combined": "Combined figure; an image's error is capped at 100%.",
        "capped": "images whose error was capped at 100%: {n}", "registered": "The set's registered figure, pooled",
        "release_registered": "heocr {version} · registered character error: {figure}",
        "release_check": "Release check",
        "earlier_set": "Earlier comparison",
        "earlier_count": "Earlier releases were compared on {pages} pages; those figures are not comparable with these.",
        "lit_kept": "{pages} retained unpointed pages from {books} printed books, and {pointed} pointed pages.",
        "lit_earlier": "Earlier releases were compared on {pages} unpointed pages; those figures are not comparable with these.",
        "same_readings": "heocr 0.4.8 and 0.4.7 produced identical text on the release-check inputs.",
        "resized_readings": "Figures for the smaller set use only the retained pages. Earlier releases were re-scored from stored readings on those pages.",
        "release_wide": "{pages} retained scan pages from {documents} documents.",
        "release_literature": "{pages} retained unpointed pages and {pointed_pages} pointed pages. The unpointed score uses the smaller set.",
        "literature_uncertainty": "Pointed figures are point estimates without a paired interval.",
        "official_source": "The official publications include public Knesset text. It may have been used in training external readers.",
        "pending": "in preparation", "not_measured": "not tested", "own_row": "in a row of its own",
        "show": "Show everything tested", "hide": "Show the best of each family",
        "o_note": "In \u201cOrder and spaces ignored\u201d the reference lines are first put in the order the reader read them, and spaces are ignored: line order and word spacing don't count.",
        "office_prefix": "Office documents: ", "lower": "Character errors, lower is better.",
        "old_line": "{pages} pages of old print; character errors, lower is better. Unpointed text only: the set's pages and regions are unpointed body text.",
        "literature_line": "{pages} pages, unpointed and pointed; character errors, lower is better.",
        "chars": "Character errors", "col_filtered": "Character errors", "col_all_lines": "All lines",
        "unpointed": "Unpointed", "pointed": "Pointed", "lit_show": "Show", "lit_both": "Both",
        "pbyh_intro": "Pages from public-domain Hebrew works in Project Ben-Yehuda, from printed books imaged from Internet Archive or Wikimedia Commons scans of the exact editions. The text has no vowel marks, and vowel marks and cantillation are removed from both sides before scoring.",
        "pbyh_intervals": "Intervals are 95%, from resampling works (28) and, separately, printed books (12). Pooled page CER, vowel marks and cantillation removed from both sides.",
        "lit_favours": "Both heocr rows measure the full system: one with the print kind selected, one with default settings. Other families are represented by the reader with the lowest error on the unpointed pages.",
        "notes": "Notes ({n})",
        "c1_v01_order": "P-mod-open v0.1 uses corrected reference line order and line breaks for every reader in the ordered figures. One person made the correction after seeing earlier pooled results, without seeing model output or page-level results. There was no second check. The order-free figures use the original reference lines.",
        "ours_tag": "print kind chosen", "defaults_tag": "defaults", "ours_old_kind": "Print kind chosen: old print.", "ours_lit_kind": "Print kind chosen: literature.",
        "ours_old_about": "heocr as a system, with old print named by the user. Its figures on this set are in preparation.",
        "ours_lit_about": "heocr as a system, with literature named by the user: unpointed for one column, pointed for the other. Its figures on these sets are in preparation.",
        "defaults": "{name}, defaults", "best": "Lowest measured error or highest measured recall in this column",
        "gemini_refs": "A Gemini model had a part in building some of the reference texts of the modern-print set.",
        "openai_refs": "OpenAI models had a part in completing some of the reference texts of the modern-print set.",
    },
    "he": {
        "title": "מדדי ביצועים",
        "lede": "ארבעה סוגי מסמכים, ובנפרד קבוצה רחבה של מסמכים אמיתיים בסריקה מדומה. בארבעת הסוגים מוצגת מכל משפחה המערכת הטובה ביותר, וכפתור פותח את כל מה שנבדק.",
        "modern": "מסמכים מודרניים", "old": "ספרים ישנים", "literature": "ספרות",
        "docs": "מסמכים", "measure": "מה נמדד",
        "choice_all": "הכול", "choice_office": "מסמכי משרד (PH1)", "choice_official": "פרסומים רשמיים (P-mod-open)", "choice_hard": "צילום בתנאים קשים (PS-v1)",
        "measure_P": "קריאה מלאה, כולל סדר", "measure_O": "בלי סדר ורווחים",
        "col_all": "הכול", "col_photo": "צילום", "col_scan": "סריקה", "col_digital": "דיגיטלי", "col_flat": "שטוח", "col_angle": "בזווית", "col_crumpled": "מקומט", "col_lowlight": "חשוך",
        "count": "{pages} עמודים מודפסים, {images} תמונות.",
        "as_published": "נתוני הקבוצה כפי שפורסמו.",
        "once": "כל עמוד מודפס נספר פעם אחת.",
        "combined": "נתון משולב; שגיאה של תמונה מוגבלת ל-100%.",
        "capped": "תמונות שהשגיאה שלהן הוגבלה ל-100%: {n}", "registered": "הנתון הרשום של הקבוצה, מצטבר",
        "release_registered": "heocr {version} · שגיאת תווים לפי המדד הרשום: {figure}",
        "release_check": "בדיקת השחרור",
        "earlier_set": "ההשוואה הקודמת",
        "earlier_count": "גרסאות קודמות הושוו על {pages} עמודים; אי אפשר להשוות את הנתונים האלה לנתונים שכאן.",
        "lit_kept": "{pages} עמודים ללא ניקוד שנשארו בסט מתוך {books} ספרים מודפסים, ו־{pointed} עמודים מנוקדים.",
        "lit_earlier": "גרסאות קודמות הושוו על {pages} עמודים ללא ניקוד; אי אפשר להשוות את הנתונים האלה לנתונים שכאן.",
        "same_readings": "גרסאות 0.4.8 ו־0.4.7 של heocr הפיקו טקסט זהה על הקלטים של בדיקת השחרור.",
        "resized_readings": "המדדים בסט המוקטן חושבו רק על העמודים שנשארו בו. הגרסאות הקודמות נמדדו מחדש מקריאות שמורות של העמודים האלה.",
        "release_wide": "{pages} עמודים שנשארו בסט הסריקה מתוך {documents} מסמכים.",
        "release_literature": "{pages} עמודים ללא ניקוד שנשארו בסט ו־{pointed_pages} עמודים מנוקדים. הציון ללא ניקוד חושב על הסט המוקטן.",
        "literature_uncertainty": "הנתונים בעמודים המנוקדים הם אומדנים ללא רווח סמך להפרש בין הקוראים.",
        "official_source": "הפרסומים הרשמיים כוללים טקסט פומבי של הכנסת, שעשוי היה לשמש לאימון מנועים חיצוניים.",
        "pending": "בהכנה", "not_measured": "לא נמדד", "own_row": "בשורה נפרדת",
        "show": "הצגת כל מה שנבדק", "hide": "הצגת הטוב ביותר מכל משפחה",
        "o_note": "ב\u201eבלי סדר ורווחים\u201d שורות הייחוס מסודרות תחילה לפי הסדר שבו המנוע קרא אותן, והרווחים לא נספרים: סדר השורות והרווחים בין המילים לא משפיעים.",
        "office_prefix": "מסמכי משרד: ", "lower": "שגיאות תווים, נמוך עדיף.",
        "old_line": "{pages} עמודים בדפוס ישן; שגיאות תווים, נמוך עדיף. טקסט ללא ניקוד בלבד: העמודים והאזורים שנבדקו הם גוף טקסט ללא ניקוד.",
        "literature_line": "{pages} עמודים, ללא ניקוד ומנוקד; שגיאות תווים, נמוך עדיף.",
        "chars": "שגיאות תווים", "col_filtered": "שגיאות תווים", "col_all_lines": "כל השורות",
        "unpointed": "ללא ניקוד", "pointed": "מנוקד", "lit_show": "הצגה", "lit_both": "שניהם",
        "pbyh_intro": "עמודים מיצירות ספרות עבריות (ללא ניקוד) מפרויקט בן-יהודה, שמקורם בסריקות של המהדורות המקוריות ב-Internet Archive וב-Wikimedia Commons. לפני חישוב הציונים הוסרו סימני ניקוד וטעמים הן מטקסט המקור והן מפלט המנועים.",
        "pbyh_intervals": "רווחי הסמך הם ברמת ביטחון של 95%, וחושבו בשתי דרכים: לפי יצירות (28 יצירות) ובנפרד לפי ספרים (12 ספרים). שיעור השגיאות (CER) מחושב במצטבר לפי עמוד, לאחר הסרת סימני ניקוד וטעמים משני הצדדים.",
        "lit_favours": "שתי השורות של heocr מתייחסות למערכת המלאה: אחת עם בחירה של סוג הדפוס, ואחת בהגדרות ברירת המחדל. בכל משפחה אחרת מוצג המנוע עם שיעור השגיאות הנמוך ביותר בעמודים ללא ניקוד.",
        "notes": "הערות ({n})",
        "c1_v01_order": "במדדים הכוללים סדר של P-mod-open v0.1, סדר השורות ומעברי השורה בתמלילי הייחוס תוקנו עבור כל המנועים. אדם אחד ערך את התיקון לאחר שראה תוצאות מצטברות קודמות, בלי לראות פלט של מודל או תוצאות לפי עמוד. לא נערכה בדיקה נוספת. המדדים ללא סדר משתמשים בשורות הייחוס המקוריות.",
        "ours_tag": "סוג הדפוס נבחר", "defaults_tag": "ברירות מחדל", "ours_old_kind": "סוג הדפוס שנבחר: ישן.", "ours_lit_kind": "סוג הדפוס שנבחר: ספרות.",
        "ours_old_about": "heocr כמערכת, כשהמשתמש מציין שזה דפוס ישן. הנתונים שלו על הקבוצה הזו בהכנה.",
        "ours_lit_about": "heocr כמערכת, כשהמשתמש מציין שזו ספרות: ללא ניקוד לעמודה אחת, ומנוקדת לאחרת. הנתונים שלו על הקבוצות האלה בהכנה.",
        "defaults": "{name}, ברירות מחדל", "best": "שיעור השגיאות הנמוך ביותר או שיעור השדות הנכון הגבוה ביותר שנמדדו בעמודה",
        "gemini_refs": "מודל Gemini השתתף בבניית חלק מטקסטי הייחוס של קבוצת הדפוס המודרני.",
        "openai_refs": "מודלים של OpenAI השתתפו בהשלמת חלק מטקסטי הייחוס של קבוצת הדפוס המודרני.",
    },
}
# One short name per reader, the same in all four tables; the exact model and the settings sit behind the grey icon.
NAMES = {
    "rivok-full": "Rivok Full", "rivok-lite": "Rivok Lite", "rivok-paddle": "Rivok Paddle", "paddle": "Rivok Paddle", "paddle-rivok": "Rivok Paddle",
    "tessdata-best": "Tesseract (Best)", "best": "Tesseract (Best)", "tessdata-fast": "Tesseract (Fast)", "fast": "Tesseract (Fast)",
    "google-vision": "Google Vision", "google-docai": "Google Document AI", "google-docai-ocr": "Google Document AI",
    "google-drive-ocr": "Google Drive", "google-drive": "Google Drive", "claude-haiku-5-5": "Claude Haiku 5.5",
    "gemini-3-8-flash": "Gemini 3.8 Flash", "gpt-6.1-terra": "OpenAI gpt-6.1-terra", "mistral-ocr-4": "Mistral OCR 4.1", "dictarashi": "DictaRashi", "gemma-4-31b-it": "Gemma 4 31B", "kraken-7-2": "Kraken", "qwen3-vl-2b": "Qwen3-VL-2B",
}
# where an old link to one set should land: its section, and for section 1 the choice that shows the set
LEGACY = {"ph1": ("modern", "office"), "psv1": ("modern", "hard"), "p-mod-open": ("modern", "official"),
          "p-hist-open": ("old-books", None), "pby-h-open": ("literature", None), "pby-h-pointed": ("literature", None),
          # the table containers of the page before the four sections
          "ph1-systems": ("modern", "office"), "psv1-systems": ("modern", "hard"), "p-mod-open-table": ("modern", "official"),
          "pby-h-open-table": ("literature", None), "pby-h-pointed-table": ("literature", None)}


# The page's date and the newest published engine. Each row still names the version it was measured on.
OPEN_BOARD = {"he": '<p class="note"><a href="open-leaderboard.html">הלוח הפתוח</a>: ציוני קוראים על קבוצות ציבוריות, וכל אחד יכול להגיש.</p>',
              "en": '<p class="note"><a href="open-leaderboard.html">Open leaderboard</a>: scores on public sets, and anyone can submit a reader.</p>'}
NEWEST_VERSION = {
    "he": '<p class="note">עודכן ב־<bdi dir="ltr">1.1.2027</bdi>. בכל שורה כתובה הגרסה שנמדדה. '
          'הגרסה החדשה ביותר היא <bdi dir="ltr">heocr 0.4.30</bdi>.</p>',
    "en": '<p class="note">Updated 1 January 2027. Each row names the version that was measured. The newest version '
          'is heocr 0.4.30.</p>',
}


def load_combined(path: Path = COMBINED) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "heocr.benchmark.modern_documents.v1":
        raise tables.DataError("not a modern documents file")
    for docs, view in data.get("views", {}).items():
        for column, systems in view.get("columns", {}).items():
            for system, entry in systems.items():
                for measure in (m for m in MEASURES if m in entry):
                    figure = entry[measure]
                    if "ratio" in figure and not len((data.get("source") or {}).get("sha256", "")) == 64:
                        raise tables.DataError(f"{docs}/{column}/{system}/{measure}: a figure without the file it came from")
    return data


def _from_cell(cell):
    return None if not cell or cell.get("value") is None else {"value": Fraction(str(cell["value"])) / 100, "detail": cell}


def registered_v01():
    return json.loads(REGISTERED_V01.read_text(encoding="utf-8"))


def _from_counts(edits, chars):
    return None if not chars else {"value": Fraction(edits, chars), "fraction": f"{edits:,} / {chars:,}"}


def published(docs, column, system, measure, data, config, scores):
    """The figure already published for a single set, or None (then the cell is in preparation)."""
    sys_id, lane = SYSTEMS[system]
    suffix = "_o" if measure == "O" else ""
    if docs == "office":
        name = {"all": "all", "photo": "phone", "scan": "scanner"}[column] + suffix
        return _from_cell(data["cells"].get(tables.cell_key("ph1", sys_id, name)))
    if docs == "hard":
        return _from_cell(data["cells"].get(tables.cell_key("psv1", sys_id, column + suffix)))
    if docs == "official":
        if column == "all":
            return _from_cell(config["cells"].get(f"p-mod-open|{lane}|{measure}"))
        # the set's registered figure per capture type: P-mod-open v0.1, pooled (benchmarks/pmod-registered-v01.json, from eval's reproduced file)
        found = registered_v01()["lanes"].get(lane, {}).get(column) if measure == "P" else None
        return _from_counts(found["edits"], found["chars"]) if found else None
    return None


def old_capture(scores, reader, column):
    """A reader's figure on one capture type of P-mod-open, from the signed score file the per-model page uses."""
    edits = chars = 0
    for capture in PMOD_CAPTURE[column]:
        found = [r for r in scores["pmod"]["views"]["filtered"][capture]["readers"] if r["reader_id"] == reader]
        if not found:
            return None
        edits, chars = edits + found[0]["edits"], chars + found[0]["chars"]
    return _from_counts(edits, chars)


def registered_of(docs, column, system, measure, data, config, scores, combined):
    """A single set's registered (pooled) figure. Ours is the measured release's own where the combined file names one: a figure
    it doesn't have is left out, never an earlier release's."""
    if docs == "all":
        return None
    release = combined.get("heocr_release")
    if system == HEOCR and release:
        value = release["registered"].get(docs, {}).get(column, {}).get(measure)
        return None if value is None else {"value": Fraction(str(value))}
    return published(docs, column, system, measure, data, config, scores)


def figure_of(docs, column, system, measure, data, config, scores, combined):
    """scorer's combined file first; for a single set it doesn't cover, the published figure; else its status."""
    entry = combined.get("views", {}).get(docs, {}).get("columns", {}).get(column, {}).get(system, {})
    given = entry.get(measure)
    if given:
        if "ratio" in given:
            registered = registered_of(docs, column, system, measure, data, config, scores, combined)
            return {"value": Fraction(str(given["ratio"])), "interval": [100 * x for x in given["ci95"]] if "ci95" in given else None,
                    "capped": entry.get("capped_captures", {}).get(measure) if column == "all" else None,
                    "registered": registered and registered["value"]}
        return {"status": given["status"]}
    found = published(docs, column, system, measure, data, config, scores) if docs != "all" else None
    if found and combined.get("views", {}).get(docs):      # the choice shows the combined measure, not delivered for this system yet
        return {"status": "pending", "registered": found["value"]}
    return found or {"status": "pending"}


COUNTS = ROOT / "benchmarks" / "test-set-counts.json"
SET_NAMES = {"ph1": "PH1", "psv1": "PS-v1", "p-mod-open": "P-mod-open"}
DOCS_SETS = {"office": ("ph1",), "hard": ("psv1",), "official": ("p-mod-open",), "all": ("ph1", "psv1", "p-mod-open")}


def set_counts(docs):
    """[(set name, N)] for the sets a combined figure covers."""
    counts = json.loads(COUNTS.read_text(encoding="utf-8"))["counts"]
    return [(SET_NAMES[key], counts[key]) for key in DOCS_SETS[docs]]


def combined_detail(lang, figure):
    """Behind the icon of a combined (page-weighted, capped) figure; the set's registered figure sits here, never in the column."""
    t, s = TEXT[lang], tables.STR[lang]
    lines = []
    if figure.get("interval"):
        low, high = figure["interval"]
        lines.append(f'{e(s["interval"])}: {low:.1f}–{high:.1f}%')
    if figure.get("sets_n"):
        label = {"en": "Evaluations on this set", "he": "הערכות על הקבוצה"}[lang] if len(figure["sets_n"]) == 1 else \
                {"en": "Evaluations on these sets", "he": "הערכות על הקבוצות"}[lang]
        lines.insert(0, f'{e(label)}: ' + ", ".join(f'{n}' if len(figure["sets_n"]) == 1 else f'{name} {n}' for name, n in figure["sets_n"]))
    if figure.get("capped"):
        lines.append(e(t["capped"].format(n=figure["capped"])))
    if figure.get("registered") is not None:
        lines.append(f'{e(t["registered"])}: {float(100 * figure["registered"]):.1f}%')
    return f'<small class="benchmark-fraction">{"<br>".join(lines)}</small>' if lines else ""


def short(name):
    return f'<bdi dir="{ext_summary.direction(name)}">{e(name)}</bdi>'


def runs_version(data):
    """The heocr version whose runs give the held-out figures: the version shown, or an earlier one with identical output."""
    return data.get("heocr_runs", {}).get("version", data["heocr_version"])


def runs_note(data, section=None):
    """The one sentence saying the shown version's output equals that of the version whose runs are shown (None if they are one).
    A section whose sets the shown version does not read identically has its own sentence ("sections"), saying where it differs."""
    runs = data.get("heocr_runs", {})
    return runs.get("sections", {}).get(section) or runs.get("note")


def runs_about(lang, data, section=None):
    note = runs_note(data, section)
    return f'<small class="benchmark-fraction">{tables.rich(note[lang])}</small>' if note else ""


def behind_icon(full, about=""):
    """The icon's content: the exact name first, then what is in it."""
    return f'<small class="benchmark-fraction">{full}</small>{about}'


def system_label(lang, data, config, system, release=None):
    """``release``: the heocr release a section was measured on, when it isn't the page's (its version, line reader and note)."""
    sys_id, _ = SYSTEMS[system]
    entry = {s["id"]: s for s in data["systems"]}[sys_id]
    ours = system == HEOCR
    version, note = data["heocr_version"], runs_note(data)
    if ours and release:
        old_reader, reader = release["reader"]
        entry = {**entry, "name": {k: v.replace(version, release["version"]) for k, v in entry["name"].items()},
                 "parts": {**entry["parts"], "recognizer": {k: v.replace(old_reader, reader) for k, v in entry["parts"]["recognizer"].items()}}}
        version, note = release["version"], release["note"]
    full = tables.rich(entry["name"][lang])
    if entry.get("about"):                                                    # a service: model and request settings
        about = behind_icon(full, f'<small class="benchmark-fraction">{tables.rich(entry["about"][lang])}</small>')
    else:
        about = behind_icon(full, tables.parts_detail(tables.STR[lang], lang, entry["parts"], entry.get("note") or (note if ours else None)))
    name = short(f'heocr {version}' if ours else NAMES[system])
    return entry, {"id": system, "name": name, "ours": ours, "family": entry.get("family"), "paid": bool(entry.get("paid")),
                   "partial": False, "about": about, "about_label": main_sets.TEXT[lang]["about"]}


def star_notes(lang, docs, data, system, entry):
    """A row's notes in this choice: closed, the table shows only an asterisk beside the name; opened, the notes under the row."""
    t, out = TEXT[lang], []
    for bench, wanted in (("ph1", ("office", "all")), ("psv1", ("hard", "all"))):
        if docs not in wanted:
            continue
        prefix = {"ph1": t["office_prefix"], "psv1": t["choice_hard"] + ": "}[bench] if docs == "all" else ""
        for note in tables.view_notes(lang, data, bench, entry):
            out.append(note.replace('<span class="row-note">', f'<span class="row-note">{e(prefix)}'))
    if entry.get("every_view_note"):          # one sentence that holds for the reader on every set of this section: written once
        out.append(f'<span class="row-note">{e(entry["every_view_note"][lang])}</span>')
    refs = {"gemini-3-8-flash": "gemini_refs", "gpt-6.1-terra": "openai_refs"}.get(system)      # a part in the reference texts
    if docs in ("official", "all") and refs:
        out.append(f'<span class="row-note">{e(t[refs])}</span>')
    return out


def extra_pmod_rows(lang, config, scores):
    """Readers measured only on P-mod-open that are neither ours nor an earlier run of a shown one: rows of that choice only."""
    set_config = config["sets"]["p-mod-open"]
    older = main_sets.pmod_rows(config, lang, scores, set_config)
    taken = {spec.get("old") for spec in set_config["lanes"].values()}
    superseded = set(set_config.get("earlier", {}))
    return [{**row, "ours": False} for row in older if row["id"] not in taken | superseded and not row["heocr"]]


def mark_best(rows, columns, families, *, higher=False, places=2):
    """Per column: the best among the rows the closed table shows, and the best among all rows, whoever they are.
    Rows that show the same figure, at the table's ``places``, all get the mark: a difference the page does not show decides nothing."""
    def seen(figure):
        return f'{float(100 * figure["value"]):.{figure.get("places", places)}f}'

    choosable = any(main_sets._choice(row) is not None for row in rows)
    shown = main_sets.shown_by_default(rows, list(families), higher=higher) if choosable else {row["id"] for row in rows}
    for kind, pool in (("closed", [r for r in rows if r["id"] in shown]), ("open", rows)):
        for column in columns:
            values = [r["figures"][column]["value"] for r in pool if "value" in r["figures"].get(column, {})]
            best = (max if higher else min)(values) if values else None
            for row in pool:
                figure = row["figures"].get(column, {})
                if "value" in figure and seen(figure) == seen({**figure, "value": best}):
                    row.setdefault("best", {}).setdefault(column, set()).add(kind)
    return rows


def score(lang, text, kinds):
    if not kinds:
        return text
    classes = " ".join(["best-mark"] + [f"mk-{'c' if k == 'closed' else 'o'}" for k in sorted(kinds)])
    return f'<span class="{classes}">{text}<span class="benchmark-sr-only"> ({e(TEXT[lang]["best"])})</span></span>'


def cell_html(lang, row, column):
    t = TEXT[lang]
    figure = row["figures"][column]
    if "status" in figure:
        extra = tables.more(tables.STR[lang]["cell_more"], combined_detail(lang, figure)) if figure.get("registered") is not None else ""
        return f'<td class="num"><span class="pending">{e(t[figure["status"]])}</span>{extra}</td>'
    extra = ""
    if "interval" in figure:
        inner = combined_detail(lang, figure)
        extra = tables.more(tables.STR[lang]["cell_more"], inner) if inner else ""
    elif figure.get("detail"):
        title = tables.STR[lang]["cell_more" if row["ours"] else "cell_more_other"]
        extra = tables.more(title, tables.detail(tables.STR[lang], figure["detail"], row["ours"], places=figure.get("places", 1)))
    elif figure.get("fraction"):
        extra = tables.more(main_sets.rel.T[lang]["cell_detail"], f'<small class="benchmark-fraction">{figure["fraction"]}</small>')
    value = f'{float(100 * figure["value"]):.{figure.get("places", 1)}f}%'
    return f'<td class="num"><strong class="benchmark-score">{score(lang, value, row.get("best", {}).get(column))}</strong>{extra}</td>'


def modern_rows(lang, docs, measure, data, config, scores, combined):
    columns = COLUMNS[docs]
    rows = []
    for system in SYSTEMS:
        entry, row = system_label(lang, data, config, system, combined.get("heocr_release"))
        row["figures"] = {c: figure_of(docs, c, system, measure, data, config, scores, combined) for c in columns}
        if system == HEOCR:      # 12-22: the evaluation count of each set behind our own figures (eval's counter, N = counted + pending)
            for figure in row["figures"].values():
                if "interval" in figure:
                    figure["sets_n"] = set_counts(docs)
            note = combined.get("views", {}).get(docs, {}).get("all_lines_note")      # 12-22: every system with all lines counted (eval)
            if note and measure == "P":
                row["about"] = f'<small class="benchmark-fraction">{e(note[lang])}</small>' + row["about"]
        if system in WHERE_MEASURED and not any("value" in figure for figure in row["figures"].values()):
            continue
        row["rank"] = row["figures"]["all"].get("value")
        # a family's row is chosen once, on the combined figure's main measure; until it is there, on the view's own
        chosen = figure_of("all", "all", system, "P", data, config, scores, combined).get("value")
        row["choice_rank"] = chosen if chosen is not None else figure_of(docs, "all", system, "P", data, config, scores, combined).get("value")
        row["notes"] = star_notes(lang, docs, data, system, entry)
        row["visible"] = [f'<span class="row-note">{e(label[lang])}</span>' for label in entry.get("visible", [])]      # in view on the row
        rows.append(row)
    if docs == "official":                                               # a reader not measured on all three has no row in "all"
        delivered = "official" in combined.get("views", {})
        for old in extra_pmod_rows(lang, config, scores):
            figures = {}
            for column in columns:
                found = None
                if measure == "P" and column != "scan":
                    found = {"value": old["values"]["cer"]} if column == "all" else old_capture(scores, old["id"], column)
                figures[column] = found or {"status": "pending"}
            about = settings_only(lang, old["about"])
            if delivered:
                pooled = config["cells"].get(f'p-mod-open|{old["id"]}|P')
                figures = {column: {"status": "not_measured"} for column in columns}
                if pooled and measure == "P":
                    registered = _from_cell(pooled)["value"]
                    about += f'<small class="benchmark-fraction">{e(TEXT[lang]["registered"])}: {main_sets.rel.percentage(registered)}</small>'
            rows.append({**old, "name": short(NAMES.get(old["id"], old["plain"])), "about": behind_icon(short(old["plain"]), about),
                         "about_label": main_sets.TEXT[lang]["about"], "figures": figures, "rank": figures["all"].get("value"),
                         "choice_rank": figures["all"].get("value"), "notes": [], "visible": []})
    return mark_best(rows, columns, config["families"], places=1)        # Shay 12-06: the best of every column of every table, the unresolved sentences stay beside them


def counts(data, scores, combined):
    """Pages and images of each choice: scorer's file where it says, else the published counts of the sets."""
    sets = combined["sets"]
    base = {"office": (sets["ph1"]["pages"], sets["ph1"]["images"]), "official": (scores["pmod"]["pages"], scores["pmod"]["carriers"]),
            "hard": (sets["psv1"]["pages"], sets["psv1"]["images"])}
    base["all"] = tuple(sum(base[k][i] for k in ("office", "official", "hard")) for i in (0, 1))
    for docs, view in combined.get("views", {}).items():
        if "pages" in view and "images" in view:
            base[docs] = (view["pages"], view["images"])
    return base


def choice_inputs(name, legend, options, checked):
    items = "".join(f'<input type="radio" name="{name}" id="{name}-{value}" value="{value}"{" checked" if value == checked else ""}>'
                    f'<label for="{name}-{value}">{e(label)}</label>' for value, label in options)
    return f'<fieldset class="choice"><legend>{e(legend)}</legend>{items}</fieldset>'


RENDERED = {}   # (lang, table id) -> the rows each table drew, for the page's at-a-glance table (Shay 12-10)

# Shay 12-13: every benchmark table shows two heocr rows. The first is heocr as a system (the newest release, its defaults),
# drawn by each table's own builder. The second is our best single model read directly on that set, drawn here from
# benchmarks/best-models.json (eval's figures) wherever that file has an entry for the table's id. No disclaimer.
BEST_MODELS = ROOT / "benchmarks" / "best-models.json"
BEST_MODEL_LABEL = {"he": "heocr – המודל הטוב ביותר שלנו לסט זה", "en": "heocr best model: {model}"}
BEST_MODEL_DATA = None          # loaded on first use; tests set it


def best_models():
    global BEST_MODEL_DATA
    if BEST_MODEL_DATA is None:
        BEST_MODEL_DATA = json.loads(BEST_MODELS.read_text(encoding="utf-8")).get("tables", {}) if BEST_MODELS.exists() else {}
    return BEST_MODEL_DATA


def best_model_row(lang, table_id, columns, entry):
    """Our best single model on this table's set, read directly: one row, its figures in percent as eval signs them."""
    model = f'{entry["model"]} v{entry["version"]}'
    if not re.fullmatch(r"[0-9a-f]{64}", entry.get("source_sha256", "")):
        raise tables.DataError(f"{table_id}: a best-model row needs eval's signed file SHA-256")
    wide = table_id.startswith("wide-")       # the wide tables keep percent values and their figure detail apart
    figures = {}
    for column in columns:
        cell = entry["figures"].get(str(column))
        if cell is None:
            figures[column] = {"status": "not_measured"}
        elif wide:
            figures[column] = {"value": float(cell["value"]),
                               "detail": {"evaluations": cell.get("evaluations"), "interval": cell.get("interval")}}
        else:
            figures[column] = {"value": Fraction(str(cell["value"])) / 100,
                               "extra": tables.detail(tables.STR[lang], cell, ours=True, places=entry.get("interval_places", 1))}
    about = [f'<small class="benchmark-fraction">{short(model)}</small>']
    if entry.get("settings"):
        about.append(f'<small class="benchmark-fraction">{e(entry["settings"][lang])}</small>')
    first = next((figures[c]["value"] for c in columns if "value" in figures[c]), None)
    if entry.get("overlap"):                  # possible overlap with training data: behind the asterisk, as on every row
        about.insert(0, f'<small class="benchmark-fraction">* {e(entry["overlap"][lang])}</small>')
    if entry.get("difference"):               # against our earlier model, where a lead isn't shown: behind the asterisk too
        about.insert(0, f'<small class="benchmark-fraction">* {e(entry["difference"][lang])}</small>')
    label = entry["name"][lang] if "name" in entry else BEST_MODEL_LABEL[lang].format(model=model)      # the release and the chosen print kind
    # The Hebrew label starts with "heocr", so its direction is set, not guessed: it reads from the right like the page.
    name = f'<bdi dir="{"rtl" if lang == "he" else "ltr"}">{e(label)}</bdi>'
    return {"id": "heocr-best-model", "name": name, "ours": True, "best_model": True,
            "family": None, "paid": False, "partial": False, "plain": "heocr", "visible": [], "notes": [], "star": bool(entry.get("overlap") or entry.get("difference")),
            "about": "".join(about), "about_label": main_sets.TEXT[lang]["about"], "figures": figures,
            "rank": figures[columns[0]].get("value"), "choice_rank": first}


def with_best_model(lang, table_id, columns, rows, higher=False):
    """The rows with our best model added, where the data has one; it takes a column's best mark when its figure is best."""
    entry = best_models().get(table_id)
    if not entry or any(row.get("best_model") for row in rows):
        return rows
    row = best_model_row(lang, table_id, columns, entry)
    for column in columns:
        value = row["figures"][column].get("value")
        if value is None or not any(column in r.get("best", {}) for r in rows):
            continue                          # a table that marks no best figure stays unmarked
        for kind in ("closed", "open"):
            marked = [r for r in rows if kind in r.get("best", {}).get(column, set())]
            current = marked[0]["figures"][column]["value"] if marked else None
            if current is None or (value > current if higher else value < current):
                for r in marked:
                    r["best"][column].discard(kind)
                row.setdefault("best", {}).setdefault(column, set()).add(kind)
            elif value == current:
                row.setdefault("best", {}).setdefault(column, set()).add(kind)
    return [*rows, row]


def render(lang, table_id, caption, columns, labels, rows, cell, families, higher=False):
    t = TEXT[lang]
    rows = with_best_model(lang, table_id, list(columns), rows, higher=higher)
    RENDERED[(lang, table_id)] = {"id": table_id, "columns": list(columns), "rows": rows, "higher": higher}
    return main_sets.render_table(lang, table_id, caption, [e(main_sets.TEXT[lang]["system"]), *labels], rows, columns, cell,
                                  families=families, higher=higher, labels=(t["show"], t["hide"]), choice_note=False, choice_mark=False)


def notes_box(lang, paragraphs):
    """The collapsible notes for a section."""
    items = [f'<p class="note">{p}</p>' for p in paragraphs if p]
    return main_sets.rel.notes_details(TEXT[lang]["notes"].format(n=len(items)), "".join(items), "table")


def release_rows(lang, section, release, columns, scope, historical, *, caveats=(), shown=None):
    """Keep the release checks out of the earlier cohorts' comparisons. ``shown``: the version the row is named after."""
    t, s = TEXT[lang], tables.STR[lang]
    figures = release["sets"][section]
    scope = t[scope].format(**{name: cell["value"] for name, cell in figures.items()})
    row = {"id": "heocr", "name": short(f'heocr {shown or release["version"]}'), "ours": True,
           "paid": False, "visible": [], "about": "".join(f'<small class="benchmark-fraction">{e(note)}</small>' for note in caveats if note),
           "about_label": main_sets.TEXT[lang]["about"]}
    row["figures"] = {
        column: {**_from_cell(figures[column]), "extra": tables.detail(s, figures[column], ours=True, places=2)}
        for column in columns
    }
    if section == "literature":
        row["tag"] = t["ours_tag"]
        book = tables.detail(s, figures["by_book"], places=2)
        row["figures"]["unpointed"]["extra"] += f'<small class="benchmark-fraction">{e(main_sets.rel.T[lang]["interval_book"])}</small>{book}'
    table = render(lang, f"{section}-release", t["release_check"], columns, [e(label) for label in columns.values()],
                   [row], lambda row, col: reader_cell(lang, row, col, s["cell_more"]), ())
    return (f'<h3>{e(t["release_check"])}</h3><p class="note">{e(scope)}</p>{table}'
            f'<p class="note">{e(t["same_readings"])} {e(t["resized_readings"])}</p>'
            f'<details class="method historical-benchmark"><summary>{e(t["earlier_set"])}</summary>'
            f'<div class="benchmark-details-body">{historical}</div></details>\n')


def heading(lang, key, codes):
    return f'<h2>{e(TEXT[lang][key])} <small class="set-code"><bdi dir="ltr">{e(codes)}</bdi></small></h2>'


def anchors(section):
    return "".join(f'<span class="legacy-anchor" id="{old}"></span>' for old, (target, _) in LEGACY.items() if target == section)


def modern_version(data, combined):
    """The heocr release the modern documents were measured on."""
    return combined.get("heocr_release", {}).get("version", data["heocr_version"])


def modern_section(lang, data, config, scores, combined):
    t, shared, rt = TEXT[lang], main_sets.TEXT[lang], main_sets.rel.T[lang]
    number = counts(data, scores, combined)
    views = []
    for docs in DOCS:
        columns = COLUMNS[docs]
        for measure in MEASURES:
            rows = modern_rows(lang, docs, measure, data, config, scores, combined)
            above = f'<p class="note view-count">{e(t["count"].format(pages=number[docs][0], images=number[docs][1]))}'
            if docs == "all" or docs in combined.get("views", {}):
                above += f' {e(t["once"])}'
            else:
                above += f' {e(t["as_published"])}'
            above += "</p>"
            above += f'<p class="view-title">{e(t["choice_" + docs])} · {e(t["measure_" + measure])}</p>'
            if docs != "all" and measure == "P":
                registered = registered_of(docs, "all", HEOCR, measure, data, config, scores, combined)
                if registered:
                    figure = f'{float(100 * registered["value"]):.2f}%'
                    above += f'<p class="note">{e(t["release_registered"].format(version=modern_version(data, combined), figure=figure))}</p>'
            table = render(lang, f"modern-{docs}-{measure}", f'{t["choice_" + docs]} · {t["measure_" + measure]}', columns,
                           [e(t["col_" + c]) for c in columns], rows, lambda row, c: cell_html(lang, row, c), config["families"])
            views.append(f'<div class="view" data-docs="{docs}" data-measure="{measure}">{above}{table}</div>')
    controls = ('<div class="controls">'
                + choice_inputs("docs", t["docs"], [(d, t["choice_" + d]) for d in DOCS], "all")
                + choice_inputs("measure", t["measure"], [(m, t["measure_" + m]) for m in MEASURES], "P") + "</div>")
    notes = notes_box(lang, [e(t["combined"]) if combined.get("views") else "", e(shared["choice_note"]), e(t["o_note"]),
                             e(t["c1_v01_order"]), e(t["official_source"])])
    return (f'<section id="modern" class="wrap domain">{anchors("modern")}{heading(lang, "modern", "PH1 · PS-v1 · P-mod-open v0.1")}'
            f'<p class="note">{e(t["lower"])}</p>{controls}{"".join(views)}{notes}</section>\n')


# eval's wording, word for word; anything not written there needs eval's sign
WIDE = {
    "en": {"reader": "{{heocr-tess-modern v1.0}}, a fine-tune of Rivok's Tesseract model; on scans, the line reader {{heocr-reader-modern v1.1}} rereads the lines it can handle",
           "title": "Real documents, simulated scan", "lower": "Character errors, lower is better.",
           "set": "474 pages from 325 documents by 236 publishers.",
           "notes": ("These are real published documents (PDF or Word). Each page was turned into an image and processed to look like a scan; no paper was scanned.",
                     "143 pages come from documents of public bodies and 331 from public websites, used for private testing only. The pages themselves are not published.",
                     "The reference text is taken from the file's text layer. Text inside pictures and logos is not part of it, for every system alike.",
                     "This set is shown on its own and does not enter the combined modern-documents figure.",
                     "Intervals are 95%, from resampling documents.")},
    "he": {"reader": "{{heocr-tess-modern v1.0}}, כוונון עדין של מודל {{Tesseract}} של {{Rivok}}; בסריקות, קורא השורות {{heocr-reader-modern v1.1}} קורא שוב את השורות שהוא יכול לקרוא",
           "title": "מסמכים אמיתיים, סריקה מדומה", "lower": "שגיאות תווים, נמוך עדיף.",
           "set": "474 עמודים מ־325 מסמכים של 236 מפרסמים.",
           "notes": ("אלה מסמכים אמיתיים שפורסמו (PDF או Word). כל עמוד הומר לתמונה ועובד כך שייראה כמו סריקה; לא נסרק נייר.",
                     "143 מהעמודים הם ממסמכים של גופים ציבוריים, ו־331 מאתרים ציבוריים, ששימשו לבדיקה פרטית בלבד. העמודים עצמם אינם מתפרסמים.",
                     "טקסט הייחוס נלקח משכבת הטקסט של הקובץ. טקסט שבתוך תמונות וסמלילים אינו נכלל בו, לכל המערכות באותה מידה.",
                     "הקבוצה מוצגת לבדה ואינה נכנסת לציון המשולב של המסמכים המודרניים.",
                     "המרווחים הם ברמת ביטחון של 95%, מדגימה חוזרת לפי מסמכים.")},
}


def wide_rows(lang, data, config, wide, measure):
    """One heocr row (the newest release) and every other reader in the file, with the names and icon text of the other tables."""
    rows = []
    for system, given in wide["rows"].items():
        if "label" in given:                                  # a reader that is in no other table yet: its label comes with its figures
            label = given["label"]
            row = {"id": system, "name": short(label["name"]), "ours": False, "family": label["family"], "paid": label["paid"], "partial": False,
                   "about": behind_icon(e(label["full"][lang]), f'<small class="benchmark-fraction">{e(label["about"][lang])}</small>'),
                   "about_label": main_sets.TEXT[lang]["about"]}
        else:
            entry, row = system_label(lang, data, config, HEOCR if system == "heocr" or system.startswith("heocr-") else system)
        if system == "heocr" or system.startswith("heocr-"):                 # this release, or an earlier one on the same pages
            version, old = wide["version"] if system == "heocr" else system.split("-", 1)[1], data["heocr_version"]
            row["id"] = system
            full = tables.rich(entry["name"][lang].replace(old, version))
            row["name"] = short(f"heocr {version}")
            row["about"] = behind_icon(full, tables.parts_detail(tables.STR[lang], lang, {**{k: v for k, v in entry["parts"].items() if k != "flatten"}, "recognizer": WIDE[lang]["reader"]},
                                                                 runs_note(data, "wide"))
                                       if system == "heocr" else f'<small class="benchmark-fraction">{e(f"heocr {version}")}</small>')   # this release's parts only
        cell = given[measure]
        detail = {"evaluations": cell.get("evaluations", wide["evaluations"]), "interval": cell["interval"],   # a row's own count, when its file gives one
                  "adjusted_interval": cell.get("adjusted"), "adjusted_of": wide.get("adjusted_for") or wide["evaluations"]}
        row["figures"] = {measure: {"value": cell["value"], "detail": detail}}
        row["rank"], row["choice_rank"] = cell["value"], given["P"]["value"]      # a family's row is chosen once, on the main measure
        row["notes"] = [f'<span class="row-note">{e(note[lang])}</span>' for note in given.get("notes", [])]
        row["visible"] = []
        if system == "heocr":
            row["visible"] = [f'<span class="row-note">{e(note[lang])}</span>' for note in wide.get("view_notes", [])]      # always in view
        rows.append(row)
    return mark_best(rows, [measure], wide_families(config), places=1)


def wide_families(config):
    return list(dict.fromkeys([*config["families"], "mistral"]))


def wide_section(lang, data, config, wide=None, release=None):
    """Real documents with a simulated scan: its own section, never inside the modern tables or their combined figure."""
    wide = json.loads(WIDE_SCAN.read_text(encoding="utf-8")) if wide is None else wide
    kept = (release or {}).get("kept", {}).get("wide")
    if kept:
        # a reader's own notes stay true on any pages; one heocr row, this release (Shay 12-09: older versions off every table)
        rows = {system: {"notes": wide["rows"].get(system, {}).get("notes", []), **row} for system, row in kept["rows"].items()
                if not system.startswith("heocr-")}
        wide = {**wide, "version": kept.get("release", data["heocr_version"]), "evaluations": kept["evaluations"], "rows": rows,
                # the number the adjusted bounds were computed for: it stays when the count grows, until eval recomputes them
                "adjusted_for": kept.get("adjusted_source", {}).get("evaluations"),
                "under_notes": kept.get("under_notes", {}), "view_notes": kept.get("view_notes", wide.get("view_notes", []))}
    t, w, views = TEXT[lang], WIDE[lang], []
    for measure in MEASURES:
        def cell(row, c):
            figure = row["figures"][c]
            title = tables.STR[lang]["cell_more" if row["ours"] else "cell_more_other"]
            return (f'<td class="num"><strong class="benchmark-score">{score(lang, f"{figure["value"]:.1f}%", row.get("best", {}).get(c))}</strong>'
                    f'{tables.more(title, tables.detail(tables.STR[lang], figure["detail"], row["ours"]))}</td>')
        table = render(lang, f"wide-{measure}", f'{w["title"]} · {t["measure_" + measure]}', [measure], [t["measure_" + measure]],
                       wide_rows(lang, data, config, wide, measure), cell, wide_families(config))
        under = "".join(f'<p class="note">{e(note[lang])}</p>' for note in wide.get("under_notes", {}).get(measure, []))
        views.append(f'<div class="view" data-measure="{measure}"><p class="view-title">{e(t["measure_" + measure])}</p>{table}{under}</div>')
    controls = ('<div class="controls">'
                + choice_inputs("wide-measure", t["measure"], [(m, t["measure_" + m]) for m in MEASURES], "P") + "</div>")
    kept = (release or {}).get("kept", {}).get("wide")
    if kept:
        # one table: every reader and this release, all on the retained pages (lead 12-09, Shay's objection to the split)
        scope = f'{t["release_wide"].format(pages=kept["pages"], documents=kept["documents"])} {t["earlier_count"].format(pages=kept["earlier_pages"])}'
        return (f'<section id="wide" class="wrap domain"><h2>{e(w["title"])} <small class="set-code"><bdi dir="ltr">wide-modern v1</bdi></small></h2>'
                f'<p class="note">{e(w["lower"])}</p><p class="note">{e(scope)}</p>'
                f'{controls}{"".join(views)}'
                f'{notes_box(lang, [e(n) for n in w["notes"][:1]] + [e(n) for n in w["notes"][2:]])}</section>\n')
    historical = f'<p class="note">{e(w["set"])}</p>{controls}{"".join(views)}{notes_box(lang, [e(n) for n in w["notes"]])}'
    if release:
        historical = release_rows(lang, "wide", release, {m: t[f"measure_{m}"] for m in MEASURES}, "release_wide", historical,
                                  caveats=[wide["view_notes"][0][lang]], shown=data["heocr_version"])
    return (f'<section id="wide" class="wrap domain"><h2>{e(w["title"])} <small class="set-code"><bdi dir="ltr">wide-modern v1</bdi></small></h2>'
            f'<p class="note">{e(w["lower"])}</p>{historical}</section>\n')


def pending_row(lang, name_key, columns, version):
    """Our row where heocr as a system has no figure yet: one row, its cells in preparation."""
    t = TEXT[lang]
    return {"id": "heocr", "name": short(f"heocr {version}"), "tag": t["ours_tag"], "plain": "heocr", "family": None, "paid": False, "ours": True,
            "heocr": True, "partial": False, "rank": None, "figures": {c: {"status": "pending"} for c in columns}, "notes": [], "visible": [],
            "about": f'<small class="benchmark-fraction">{e(t[name_key + "_kind"])} {e(t[name_key + "_about"])}</small>', "about_label": main_sets.TEXT[lang]["about"]}


def reader_cell(lang, row, column, label):
    figure = row["figures"][column]
    if "status" in figure:
        kind = "row-note" if figure["status"] == "own_row" else "pending"
        return f'<td class="num"><span class="{kind}">{e(TEXT[lang][figure["status"]])}</span></td>'
    extra = figure.get("extra", "")
    if extra.startswith('<small class="benchmark-fraction">'):
        extra = main_sets.icon(label, extra)
    star = '<span class="star" aria-hidden="true">*</span>' if figure.get("star") else ""
    # a small visible tag beside the figure, written before it so the figure itself stays in line with the column's others
    tag = f'<span class="reader-access row-tag figure-tag">{e(figure["alone_tag"])}</span> ' if figure.get("alone_tag") else ""
    shown = f'{float(figure["value"]):.3f}' if figure.get("ratio") else main_sets.rel.percentage(figure["value"])
    return (f'<td class="num">{tag}<strong class="benchmark-score">{score(lang, shown, row.get("best", {}).get(column))}{star}'
            f'</strong>{extra}</td>')


def settings_only(lang, about):
    """A row's icon text without what is only about how we worked: the test's own "descriptive" label and what a run record says."""
    about = about.replace(f'{e(main_sets.rel.T[lang]["descriptive"])}<br>', "").replace(e(main_sets.rel.T[lang]["descriptive"]), "") \
        if about else about
    unnamed = main_sets.rel.GOOGLE_TEXT[lang]["unnamed_hint"]
    return about.replace(f"; {unnamed}", "").replace(unnamed, "")


def reader_row(lang, row):
    """A reader's row of a model set, under its short name."""
    return {**row, "name": short(NAMES[row["id"]]), "about": behind_icon(short(row["plain"]), settings_only(lang, row["about"])), "about_label": main_sets.TEXT[lang]["about"],
            "ours": False, "notes": [], "visible": []}


SERVICE_FULL = {"claude-haiku-5-5": "Claude Haiku 5.5 (claude-haiku-5-5)", "gemini-3-8-flash": "Gemini 3.8 Flash (Vertex)",
                "gpt-6.1-terra": "OpenAI gpt-6.1-terra; reasoning effort: low",
                "mistral-ocr-4": "Mistral OCR 4.1 (mistral-ocr-4)", "dictarashi": "DictaRashi, a Tesseract 5.5.3 model; --oem 1 --psm 3"}


def service_row(lang, config, set_id, lane, columns):
    """A reader measured later on a model set (a service, or a free model its lane marks so): figures from its cells (filled from
    scorer's file), notes with filled counts, and a label always in view where its lane has one."""
    set_config = config["sets"][set_id]
    cells = {c: config["cells"].get(f"{set_id}|{lane}|{c}") for c in columns}
    if any(not cell or cell.get("value") is None for cell in cells.values()):
        raise main_sets.SetError(f"{set_id}: {lane} has no figure")
    notes = []
    for note in set_config.get("view_notes", {}).get(lane, []):
        numbers = {}
        for name in note["values"]:
            found = config["cells"].get(f"{set_id}|{lane}|n:{name}")
            if not found or found.get("value") is None:
                raise main_sets.SetError(f"{set_id}: {lane}'s note count {name} is not filled")
            numbers[name] = int(found["value"])
        notes.append(f'<span class="row-note">{e(note[lang].format(**numbers))}</span>')
    full, spec = SERVICE_FULL[lane], set_config["lanes"][lane]
    return {"id": lane, "name": short(NAMES[lane]), "plain": full, "family": main_sets.family_of(config, lane), "paid": spec.get("paid", True), "ours": False,
            "heocr": False, "partial": False, "about": behind_icon(short(full)), "about_label": main_sets.TEXT[lang]["about"],
            "notes": notes, "visible": [f'<span class="row-note">{e(label[lang])}</span>' for label in spec.get("visible", [])],
            "figures": {c: {"value": Fraction(str(cells[c]["value"])) / 100, "extra": tables.detail(tables.STR[lang], cells[c]),
                            **({"interval": cells[c]["interval"]} if cells[c].get("interval") else {})} for c in columns}}


def services(set_config):
    """The lanes of a model set that are services measured later (our system's lane is our row, not one of these)."""
    return [lane for lane, spec in set_config.get("lanes", {}).items() if not spec.get("system")]


def system_lane(set_config, version):
    lane = f"heocr-{version}"
    return lane if set_config.get("lanes", {}).get(lane, {}).get("system") else None


def system_figure(lang, config, set_id, lane, column):
    """Our system's figure on a model set and the row notes, from its filled cells."""
    cell = config["cells"].get(f"{set_id}|{lane}|{column}")
    if not cell or cell.get("value") is None:
        raise main_sets.SetError(f"{set_id}: {lane} has no figure")
    notes = [f'<span class="row-note">{e(n[lang])}</span>' for n in config["sets"][set_id].get("view_notes", {}).get(lane, [])]
    return {"value": Fraction(str(cell["value"])) / 100, "extra": tables.detail(tables.STR[lang], cell, ours=True),
            **({"interval": cell["interval"]} if cell.get("interval") else {})}, notes


def old_books_rows(lang, config, scores):
    set_config, columns = config["sets"]["p-hist-open"], ("filtered", "all")
    by_id = {r["id"]: r for r in scores["phist"]["readers"]}
    rows = []
    for reader in main_sets.phist_rows(config, lang, scores, set_config):
        if reader["heocr"]:
            continue
        row = reader_row(lang, reader)
        row["figures"] = {c: {"value": Fraction(by_id[reader["id"]][c]["edits"], by_id[reader["id"]][c]["chars"]),
                              "extra": f'<small class="benchmark-fraction">{by_id[reader["id"]][c]["edits"]:,} / {by_id[reader["id"]][c]["chars"]:,}</small>'}
                          for c in columns}
        rows.append(row)
    rows += [service_row(lang, config, "p-hist-open", lane, columns) for lane in services(set_config)]
    for row in rows:                                    # one column; the figure over all lines sits behind its icon
        row["figures"]["filtered"]["extra"] += (f'<small class="benchmark-fraction">{e(TEXT[lang]["col_all_lines"])}: '
                                                f'{main_sets.rel.percentage(row["figures"]["all"]["value"])}</small>')
    for row in rows:
        row["rank"] = row["figures"]["filtered"]["value"]
        row.pop("choice_rank", None)
    return rows


def print_release():
    return json.loads(PRINT_RELEASE.read_text(encoding="utf-8"))


def print_note(lang, section, kind):
    return f'<small class="benchmark-fraction">{tables.rich(print_release()["sections"][section][kind + "_note"][lang])}</small>'


def defaults_row(lang, section, ours, figures, rank):
    """heocr with default settings, beside the row with the print kind chosen (Shay 12-13, 12-17: the system, and each chosen mode)."""
    return {**ours, "id": "heocr-defaults", "tag": TEXT[lang]["defaults_tag"], "figures": figures, "rank": rank, "best": {},
            "about": print_note(lang, section, "defaults")}


def cell_figure(lang, cell):
    return {**_from_cell(cell), "interval": cell["interval"], "extra": tables.detail(tables.STR[lang], cell, ours=True, places=2)}


def old_books_section(lang, data, config, scores, version):
    """``version``: the heocr version whose lane holds our figures; the row is named after the version shown (data)."""
    t, rt, set_config = TEXT[lang], main_sets.rel.T[lang], config["sets"]["p-hist-open"]
    columns = ("filtered",)
    release = print_release()
    ours = pending_row(lang, "ours_old", columns, release["version"])
    lane = system_lane(set_config, version)
    if lane:
        ours["figures"]["filtered"], ours["notes"] = system_figure(lang, config, "p-hist-open", lane, "filtered")
        over_all, _ = system_figure(lang, config, "p-hist-open", lane, "all")
        ours["figures"]["filtered"]["extra"] += (f'<small class="benchmark-fraction">{e(t["col_all_lines"])}: '
                                                 f'{main_sets.rel.percentage(over_all["value"])}</small>')
        ours["rank"] = ours["figures"]["filtered"]["value"]
        ours["about"] = f'<small class="benchmark-fraction">{e(t["ours_old_kind"])}</small>{print_note(lang, "old-books", "chosen")}'
    given = release["sections"]["old-books"]["defaults"]
    figure = cell_figure(lang, given["filtered"])
    figure["extra"] += (f'<small class="benchmark-fraction">{e(t["col_all_lines"])}: '
                        f'{main_sets.rel.percentage(_from_cell(given["all"])["value"])}</small>')
    defaults = defaults_row(lang, "old-books", ours, {"filtered": figure}, figure["value"])
    rows = old_books_rows(lang, config, scores) + [ours, defaults]
    mark_best(rows, columns, config["families"])
    table = render(lang, "p-hist-open-table", t["old"], columns, [e(t["col_filtered"])], rows,
                   lambda row, c: reader_cell(lang, row, c, rt["cell_more"]), config["families"])
    hist = scores["phist"]
    view = rt["historical_views"][0][2].format(eligible=hist["eligible_lines"], filtered=hist["filtered_lines"], total=hist["reference_lines"])
    notes = notes_box(lang, [e(main_sets.TEXT[lang]["choice_note"]), e(rt["historical_intro"]), e(view)])
    return (f'<section id="old-books" class="wrap domain">{anchors("old-books")}{heading(lang, "old", set_config["code"])}'
            f'<p class="note">{e(t["old_line"].format(pages=hist["leaves"]))}</p>{table}{notes}</section>\n')


# readers are matched across the two literature sets by their short name
def literature_rows(lang, config, scores, version):
    t, columns = TEXT[lang], ("unpointed", "pointed")
    merged = {}
    for column, rows, primary in (("unpointed", main_sets.pbyh_rows(config, lang, scores, config["sets"]["pby-h-open"]), "cer_b"),
                                  ("pointed", main_sets.pointed_rows(config, lang, scores, config["sets"]["pby-h-pointed"]), "cer")):
        for reader in rows:
            if reader["heocr"]:
                continue
            key = NAMES[reader["id"]]
            entry = merged.setdefault(key, {**reader_row(lang, reader), "id": key, "figures": {}, "about_parts": []})
            entry["figures"][column] = {"value": reader["values"][primary], "extra": reader["extras"].get(primary, "")}
            if reader["about"]:
                entry["about_parts"].append(f'<small class="benchmark-fraction"><strong>{e(t[column])}:</strong></small>'
                                            f'{settings_only(lang, reader["about"])}')
    # services measured later: one row each across the two sets, every note prefixed with the column it belongs to
    rt = main_sets.rel.T[lang]
    for column, set_id, primary in (("unpointed", "pby-h-open", "consonantal"), ("pointed", "pby-h-pointed", "niqqud_kept")):
        set_config = config["sets"][set_id]
        for lane in services(set_config):
            service = service_row(lang, config, set_id, lane, tuple(set_config["columns"]))
            figure = service["figures"][primary]
            if column == "unpointed":                       # the published rows give both intervals: by work and by printed book
                parts = []
                for label, name in ((rt["interval_work"], "consonantal"), (rt["interval_book"], "consonantal_book")):
                    low, high = config["cells"][f"{set_id}|{lane}|{name}"]["interval"]
                    parts.append(f'{e(label)}{main_sets.rel.numbers(f"{low:.2f}–{high:.2f}")}')
                figure = {**figure, "extra": f'<small class="benchmark-fraction">{"<br>".join(parts)}</small>'}
            key = NAMES[lane]
            entry = merged.setdefault(key, {**service, "id": key, "figures": {}, "about_parts": [service["about"]], "notes": []})
            entry["figures"][column] = figure
            entry["notes"] = entry["notes"] + [note.replace('<span class="row-note">', f'<span class="row-note">{e(t[column])}: ') for note in service["notes"]]
    for entry in merged.values():
        both = [f'<span class="row-note">{e(t[c])}: ' for c in columns]
        for note in [n for n in entry.get("notes", []) if n.startswith(both[0])]:
            twin = both[1] + note[len(both[0]):]
            if twin in entry["notes"]:
                entry["notes"][entry["notes"].index(note)] = '<span class="row-note">' + note[len(both[0]):]
                entry["notes"].remove(twin)
    ours = pending_row(lang, "ours_lit", columns, version)
    for column, set_id, primary in (("unpointed", "pby-h-open", "consonantal"),
                                    ("pointed", "pby-h-pointed", "niqqud_kept")):
        lane = system_lane(config["sets"][set_id], version)
        if lane:
            figure, notes = system_figure(lang, config, set_id, lane, primary)
            if column == "unpointed":
                book, _ = system_figure(lang, config, set_id, lane, "consonantal_book")
                figure["extra"] += (f'<small class="benchmark-fraction">{e(rt["interval_book"])}</small>'
                                    f'{book["extra"]}')
            ours["figures"][column] = figure
            ours["notes"] += [n.replace('<span class="row-note">', f'<span class="row-note">{e(t[column])}: ') for n in notes]
    if any("value" in figure for figure in ours["figures"].values()):
        ours["about"] = f'<small class="benchmark-fraction">{e(t["ours_lit_kind"])}</small>'
    out = [ours]
    for entry in merged.values():
        entry["about"] = behind_icon(short(entry["plain"]), "".join(entry["about_parts"]))
        for column in columns:
            entry["figures"].setdefault(column, {"status": "not_measured"})
        entry["rank"] = entry["figures"]["unpointed"].get("value")
        entry.pop("choice_rank", None)
        out.append(entry)
    ours["rank"] = ours["figures"]["unpointed"].get("value")
    # a family's row is chosen on the first column, the larger set; a family with no figure there yet, on the second
    with_first = {r["family"] for r in out if r.get("family") and r.get("rank") is not None}
    for entry in out:
        if entry.get("family") and entry["family"] not in with_first:
            entry["choice_rank"] = entry["figures"]["pointed"].get("value")
    return out


def kept_literature_rows(lang, config, scores, release, data=None):
    """PBY-H on the retained pages (one table, lead 12-09): every reader and heocr 0.4.8, 0.4.7 and 0.4.6.
    Unpointed figures come from eval's signed kept result; the pointed set was not resized and keeps its figures."""
    t, s, rt = TEXT[lang], tables.STR[lang], main_sets.rel.T[lang]
    kept = release["kept"]["literature"]
    out = []
    for entry in literature_rows(lang, config, scores, release["version"]):
        if entry["id"] == "heocr":
            continue
        cell = kept["rows"].get(entry["id"])
        if cell is None:
            entry["figures"]["unpointed"] = {"status": "not_measured"}
        else:
            c = cell["unpointed"]
            parts = [f'{e(label)}{main_sets.rel.numbers(f"{low:.2f}–{high:.2f}")}'
                     for label, (low, high) in ((rt["interval_work"], c["work"]), (rt["interval_book"], c["book"]))]
            entry["figures"]["unpointed"] = {"value": Fraction(str(c["value"])) / 100, "interval": c["work"],   # ours is by work too
                                             "extra": f'<small class="benchmark-fraction">{"<br>".join(parts)}</small>'}
            if cell.get("blocked"):   # the refusal note counted the earlier set's images; count the retained ones
                earlier = (f' of {kept["earlier_pages"]} images', f' מתוך {kept["earlier_pages"]} תמונות')
                notes = [n for n in entry["notes"] if any(x in n for x in earlier)]
                assert len(notes) == 1, entry["id"]
                fixed = re.sub(r"\d+( of | מתוך )" + str(kept["earlier_pages"]), lambda m: f'{cell["blocked"]}{m.group(1)}{kept["pages"]}', notes[0])
                entry["notes"][entry["notes"].index(notes[0])] = fixed
        entry["rank"] = entry["figures"]["unpointed"].get("value")
        out.append(entry)
    previous_lane = f'heocr-{release["previous_version"]}'
    shown, figures = print_release()["version"], kept["ours"][print_release()["version"]]
    caveats = [t["ours_lit_kind"], *[note[lang] for note in config["sets"]["pby-h-open"]["view_notes"][previous_lane][:2]]]
    row = {"id": f"heocr-{shown}", "name": short(f"heocr {shown}"), "tag": t["ours_tag"], "plain": "heocr", "family": None,
           "paid": False, "ours": True, "heocr": True, "partial": False, "visible": [], "notes": [], "about_label": main_sets.TEXT[lang]["about"],
           "about": "".join(f'<small class="benchmark-fraction">{e(note)}</small>' for note in caveats if note) + print_note(lang, "literature", "chosen")}

    def own(cells):
        result = {column: cell_figure(lang, cells[column]) for column in ("unpointed", "pointed")}
        result["unpointed"]["extra"] += (f'<small class="benchmark-fraction">{e(rt["interval_book"])}</small>'
                                         f'{tables.detail(s, cells["by_book"], places=2)}')
        return result

    row["figures"] = own(figures)
    if "literature-table" in best_models():   # on the pointed pages our best model has its own row
        row["figures"]["pointed"] = {"status": "own_row"}
    row["rank"] = row["figures"]["unpointed"]["value"]
    given = own(print_release()["sections"]["literature"]["defaults"])
    return out + [row, defaults_row(lang, "literature", row, given, given["unpointed"]["value"])]


def literature_section(lang, config, scores, version, release=None, data=None):
    t, rt = TEXT[lang], main_sets.rel.T[lang]
    columns = ("unpointed", "pointed")
    kept = (release or {}).get("kept", {}).get("literature")
    rows = mark_best(kept_literature_rows(lang, config, scores, release, data) if kept else literature_rows(lang, config, scores, version),
                     columns, config["families"])
    if kept:
        rows = with_best_model(lang, "literature-table", columns, rows)     # before the sort values below are read
        for row in rows:                      # its interval goes to the summary card too, as our other rows' does
            if row.get("best_model"):
                row["figures"]["pointed"]["interval"] = best_models()["literature-table"]["figures"]["pointed"]["interval"]
    table = render(lang, "literature-table", t["literature"], columns, [e(t["unpointed"]), e(t["pointed"])],
                   rows, lambda row, c: reader_cell(lang, row, c, rt["cell_more"]), config["families"])
    # each row carries its two figures, so the Show buttons can re-sort the rows on the visible column (script below)
    ordered_rows = main_sets.ordered(rows)
    head, _, body = table.partition("<tbody>")
    cells = iter(ordered_rows)
    def tag(match):
        row = next(cells)
        values = "".join(f' data-{k}="{float(row["figures"][c]["value"]):.6f}"' for k, c in (("u", "unpointed"), ("p", "pointed")) if "value" in row["figures"].get(c, {}))
        return match.group(0)[:-1] + values + ">"
    body = re.sub(r"<tr(?: class=\"[^\"]*\")?>", tag, body)
    table = head + "<tbody>" + body
    pbyh, pointed = scores["pbyh"], scores["pointed"]
    notes = notes_box(lang, [e(t["lit_favours"]), e(t["literature_uncertainty"]),
                             f'{e(t["unpointed"])}: {main_sets.set_line(lang, "pbyh", scores)}',
                             e(t["pbyh_intro"]), e(t["pbyh_intervals"]), e(rt["pbyh_masked"].format(masked=pbyh["masked_lines"])), e(rt["pbyh_refs"]),
                             f'{e(t["pointed"])}: {main_sets.set_line(lang, "pointed", scores)}',
                             e(rt["pointed_intro"]), e(rt["pointed_primary"]),
                             e(rt["pbyh_masked"].format(masked=pointed["masked_lines"]))])
    controls = ('<div class="controls">' + choice_inputs("lit", t["lit_show"], [("both", t["lit_both"]), ("unpointed", t["unpointed"]), ("pointed", t["pointed"])], "both") + "</div>")
    if kept:
        # the notes of the earlier 96-page set (its page and masked-line counts) are left out
        notes = notes_box(lang, [e(t["lit_favours"]), e(t["literature_uncertainty"]), e(t["pbyh_intro"]), e(t["pbyh_intervals"]), e(rt["pbyh_refs"]),
                                 f'{e(t["pointed"])}: {main_sets.set_line(lang, "pointed", scores)}',
                                 e(rt["pointed_intro"]), e(rt["pointed_primary"]), e(rt["pbyh_masked"].format(masked=pointed["masked_lines"]))])
        scope = (f'{t["lit_kept"].format(pages=kept["pages"], books=kept["books"], pointed=kept["pointed_pages"])} '
                 f'{t["lit_earlier"].format(pages=kept["earlier_pages"])}')
        return (f'<section id="literature" class="wrap domain">{anchors("literature")}'
                f'{heading(lang, "literature", "PBY-H v1 · PBY-H v0.1")}<p class="note">{e(scope)}</p>{controls}{table}{notes}</section>\n')
    historical = f'<p class="note">{e(t["literature_line"].format(pages=pbyh["pages"] + pointed["pages"]))}</p>{controls}{table}{notes}'
    if release:
        previous_lane = f'heocr-{release["previous_version"]}'
        caveats = [t["ours_lit_kind"], *[note[lang] for note in config["sets"]["pby-h-open"]["view_notes"][previous_lane][:2]]]
        historical = release_rows(lang, "literature", release, {col: t[col] for col in columns}, "release_literature", historical,
                                  caveats=caveats, shown=data["heocr_version"] if data else None)
    return (f'<section id="literature" class="wrap domain">{anchors("literature")}'
            f'{heading(lang, "literature", "PBY-H v1 · PBY-H v0.1")}{historical}</section>\n')


EXTERNAL_TEXT = {
    "he": {
        "title": "בנצ'מרקים חיצוניים",
        "full_details": "כל הפירוט",
        "paired": "שתי תצוגות המשפטים",
        "intro": "אחרים יצרו את הבנצ'מרקים האלה. הם אינם חלק מקבוצות הבחינה השמורות של HeOCR. מוצג כאן רק חומר מודפס בכתב עברי. אלא אם נאמר אחרת בכרטיס, את המערכות המוצגות הרצנו אנחנו.",
        "soon": "בקרוב",
        "no_printed": "אין בסט הזה עברית מודפסת",
        "checked": "נבדק ב־",
        "cell_overlap": "מרווח וחפיפה עם נתוני האימון",
    },
    "en": {
        "title": "External benchmarks",
        "full_details": "Full details",
        "paired": "Both sentence views",
        "intro": "Other teams created these benchmarks. They are separate from HeOCR’s held-out sets. Only printed Hebrew-script material is shown. Unless a card says otherwise, HeOCR ran the systems shown.",
        "soon": "TBA",
        "no_printed": "No printed Hebrew in this set",
        "checked": "Checked on ",
        "cell_overlap": "Interval and training overlap",
    },
}

EXTERNAL_SHORT_DESCRIPTIONS = {
    "dictarashi": {"he": "שורות בכתב רש״י", "en": "Rashi script lines"},
    "rivok": {"he": "ספרים ישנים וטקסט סינתטי", "en": "Old books and synthetic text"},
    "hebocrbench": {"he": "מסמכים מודפסים בעברית מודרנית", "en": "Modern Hebrew printed documents"},
    "glotocr": {"he": "סט סינתטי שבנו אחרים", "en": "Synthetic set made by others"},
    "omniparsebench": {"he": "תמונות וקובצי PDF", "en": "Page images and PDFs"},
    "metatr": {"he": "מסמכים במגוון שפות", "en": "Multilingual documents"},
    "churro-ds": {"he": "עמודים מאוספים היסטוריים", "en": "Pages from historical collections"},
    "cc-ocr-mtvqa-rrc-mlt": {"he": "טקסט בתמונות ובמסמכים", "en": "Text in images and documents"},
    "historical-hebrew-print-ocr": {"he": "ספרים ישנים בכתב רש״י ובכתב מרובע", "en": "Old books in Rashi and square script"},
}
# Different scoring rules for a part still count as one part.
EXTERNAL_PART_COUNTS = {"rivok": 3, "omniparsebench": 2, "cc-ocr-mtvqa-rrc-mlt": 3}
# Rivok's signed notes give the metric name shared by all of its part labels.
EXTERNAL_METRIC_NAMES = {"rivok": {"he": "שגיאות תווים", "en": "Character errors"}}


def is_heocr(row):
    """The full system ("ours"), or one of our released models or modes ("heocr_model")."""
    return bool(row.get("ours") or row.get("heocr_model"))


def external_metric(spec, rows, primary_index, selected, *, interval_places=1):
    """Rank the visible figures for one metric, with at most one HeOCR row."""
    higher = spec.get("higher", False)
    measured = []
    for row in rows:
        cell = row["cells"][primary_index] or {}
        if spec.get("format") == "ratio":
            cell = {**cell, "ratio": True}
        if not cell.get("not_shown") and cell.get("value") is not None:
            summary_overlap = next((block.get("summary") for block in row.get("cell_overlaps", ())
                                    if primary_index + 1 in block["columns"]), None)
            measured.append({"name": row["name"], "figure": cell, "ours": row is selected, "heocr": is_heocr(row),
                             "overlap": row.get("overlap"), "note": row.get("note"),
                             "summary_overlap": summary_overlap, "interval_places": row.get("interval_places", interval_places)})
    measured.sort(key=lambda row: Fraction(str(row["figure"]["value"])), reverse=higher)
    listed, measured = measured, [row for row in measured if row["ours"] or not row["heocr"]]
    previous = None
    for index, row in enumerate(measured, 1):
        value = row["figure"]["value"]
        if value != previous:
            rank = index
            previous = value
        row["rank"] = rank
    ours = next((row for row in measured if row["ours"]), None)
    other = next((row for row in measured if not row["ours"]), None)
    return {"label": spec["label"], "direction": "higher" if higher else "lower",
            "systems": measured, "listed": listed, "ours": ours, "other": other}


# Shay 2027-01-01: behind by at most this many percentage points is Close too. The key says so on the page.
CLOSE_POINTS = 2


def external_standing(metric, *, neutral=False, overlap_is_close=True):
    """First on the point estimate leads (Shay 12-17: never "Close" when ahead); behind with intersecting published
    intervals, or by at most CLOSE_POINTS percentage points, is Close; else Behind. In a set whose data says
    "overlap_is_close": false only the gap counts (eval 12-22: a large gap on the same lines)."""
    if not metric or not metric["ours"]:
        return "none"
    ours, other = metric["ours"], metric["other"]
    if not other:
        return "measured"
    if ours["rank"] == 1:
        return "measured" if neutral else "lead"
    intervals = [row["figure"].get("interval") for row in (ours, other)]
    if overlap_is_close and all(intervals) and max(bounds[0] for bounds in intervals) <= min(bounds[1] for bounds in intervals):
        return "close"
    figures = [row["figure"] for row in (ours, other)]
    if not any(figure.get("ratio") for figure in figures) and abs(
            Fraction(str(figures[0]["value"])) - Fraction(str(figures[1]["value"]))) <= CLOSE_POINTS:
        return "close"
    return "behind"


def _name_matches(name, wanted):
    names = set(name.values()) if isinstance(name, dict) else {name}
    return wanted in names


def lead_uncertainty(metric, difference, version):
    """Shay 12-17: a lead on the point estimate is "We lead*" unless it is clear. Clear means the paired interval of the
    difference (eval's, for this heocr version against this runner-up) excludes zero; without one, that the two published
    intervals do not meet. None for a clear lead; else what the asterisk's note says."""
    ours, other = metric["ours"], metric["other"]
    if (difference and difference.get("version") == version and _name_matches(other["name"], difference.get("vs"))
            and difference.get("interval")):
        low, high = difference["interval"]
        if low > 0 or high < 0:
            return None
        return {"paired": True, "difference": difference["difference"], "interval": [low, high], "vs": other["name"],
                "places": ours["interval_places"]}
    intervals = [row["figure"].get("interval") for row in (ours, other)]
    if all(intervals) and max(bounds[0] for bounds in intervals) > min(bounds[1] for bounds in intervals):
        return None
    difference = Fraction(str(ours["figure"]["value"])) - Fraction(str(other["figure"]["value"]))
    return {"paired": False, "difference": float(difference), "ours": intervals[0], "other": intervals[1], "vs": other["name"],
            "places": ours["interval_places"]}


def chosen_ours(results, current_release):
    """The one heocr row a card shows: the newest released version, its defaults first (what a user gets)."""
    # a set measured on a newer release than the page's other tables names it itself ("release")
    current = tuple(map(int, results.get("release", current_release).split(".")))
    released = []
    for row in results.get("rows", ()):
        if not row.get("ours") or row.get("best_model"):
            continue
        name = row["name"]["en"] if isinstance(row["name"], dict) else row["name"]
        match = re.fullmatch(r"heocr (\d+(?:\.\d+){2,3})(?:, (.+))?", name)
        if match:
            version = tuple(map(int, match[1].split(".")))
            if version <= current:
                released.append((version, match[2] in (None, "defaults"), match[1], row))
    return max(released, key=lambda row: row[:2], default=None)


def best_model_entry(card):
    """The set's best-model row (best-models.json) in the card's own row format, or nothing."""
    entry = best_models().get(f'external-{card["id"]}-table')
    if not entry:
        return []
    model = f'{entry["model"]} v{entry["version"]}'
    return [{"name": entry.get("name") or {lang: BEST_MODEL_LABEL[lang].format(model=model) for lang in ("he", "en")},
             "heocr_model": True, "cells": [entry["figures"].get(str(column)) for column in range(1, len(card["results"]["columns"]) + 1)],
             **({"interval_places": entry["interval_places"]} if "interval_places" in entry else {}),
             **{key: entry[source] for key, source in (("overlap", "overlap"), ("note", "settings")) if entry.get(source)}}]


def best_heocr(results, rows, system):
    """Shay 12-24: a card stands on HeOCR's best row on its main figure: the system, or one of our released models or
    modes. The system's row keeps a tie."""
    spec = (results.get("columns") or [{}])[0]
    measured = [row for row in rows if (row is system or (is_heocr(row) and (row.get("heocr_model") or row.get("best_model"))))
                and row["cells"] and (row["cells"][0] or {}).get("value") is not None and not row["cells"][0].get("not_shown")]
    sign = -1 if spec.get("higher", False) else 1
    return min(measured, key=lambda row: (sign * Fraction(str(row["cells"][0]["value"])), row is not system), default=system)


def with_lead_differences(cards):
    differences = glance.lead_differences("external")
    return [{**card, "lead_difference": differences[card["id"]]} if card["id"] in differences else card for card in cards]


def external_summaries(cards, current_release):
    """Summarize the signed card data using the same primary column as the table.

    The rank and denominator cover rows shown with a figure in that column.
    Count HeOCR once, by its best row; the newest release's defaults are given beside it when they are another row.
    Equal figures share a rank. Cell values and displayed counts are copied as-is.
    """
    current = tuple(map(int, current_release.split(".")))
    summaries = []
    for card in cards:
        results = card.get("results") or {}
        chosen = chosen_ours(results, current_release)
        system = chosen[3] if chosen else None
        # "table_only": a model of ours with a better successor of its kind stays in the full table and leaves the card
        rows = [row for row in results.get("rows", ()) if (row is system or not row.get("ours") or row.get("best_model")) and not row.get("table_only")]
        rows += best_model_entry(card) if results else []
        selected = best_heocr(results, rows, system) if chosen else None
        interval_places = results.get("interval_places", 1)
        metrics = [external_metric(spec, rows, index, selected, interval_places=interval_places)
                   for index, spec in enumerate(results.get("columns", ()))]
        primary = metrics[0] if metrics else None
        ours = primary["ours"] if primary else None
        other = primary["other"] if primary else None
        card_id = card["id"]
        neutral = results.get("neutral_comparison", False)
        no_row = card.get("no_row")
        status = "excluded" if no_row else external_standing(primary, neutral=neutral, overlap_is_close=results.get("overlap_is_close", True))
        lead_star = None
        if status == "lead" and other["rank"] != 1:
            # Eval's paired difference is the system's: when that lead is clear, so is the lead of our better row.
            # A model's row can carry its own, measured for that row alone.
            difference = card.get("lead_difference")
            of_row = {**selected["lead_difference"], "version": chosen[2]} if selected is not system and "lead_difference" in selected else None
            own = primary if selected is system else external_metric(results["columns"][0], [row for row in rows if row is system or not is_heocr(row)],
                                                                      0, system, interval_places=interval_places)
            clear = bool(difference and own["ours"] and own["ours"]["rank"] == 1 and own["other"] and lead_uncertainty(own, difference, chosen[2]) is None)
            lead_star = None if clear else lead_uncertainty(primary, difference if selected is system else of_row, chosen[2])
        summaries.append({
            "id": card_id,
            "name": card["name"],
            "description": EXTERNAL_SHORT_DESCRIPTIONS.get(card_id, card.get("description")),
            "detail_id": f"external-{card_id}",
            "ours": {"name": selected["name"], "version": chosen[2], "figure": ours["figure"] if ours else None,
                     # "card_note": a sentence that must stay with the figure on the closed card too
                     "note": selected.get("card_note")} if chosen else None,
            "defaults": system["cells"][0] if chosen and selected is not system and (system["cells"][0] or {}).get("value") is not None else None,
            # "beside": a second figure of our row that the set's own rule keeps in sight on the closed card, with its label
            "beside": {"label": results["beside"]["label"], "figure": metrics[results["beside"]["column"] - 1]["ours"]["figure"]} if chosen and "beside" in results else None,
            "rank": ours["rank"] if ours else None,
            "systems_measured": len(primary["systems"]) if primary else 0,
            "best_other": {"name": other["name"], "figure": other["figure"]} if other else None,
            "metric": primary,
            "metrics": metrics,
            "metric_name": EXTERNAL_METRIC_NAMES.get(card_id),
            "status": status,
            "lead_star": lead_star,
            "status_label": no_row["summary"] if no_row else None,
            "neutral_comparison": neutral,
            "notes": results.get("notes", ()),
            "part_count": EXTERNAL_PART_COUNTS.get(card_id, 0),
            "flags": {"overlap": bool(ours and (ours["overlap"] or ours["summary_overlap"])), "older_version": bool(chosen and chosen[0] < current),
                      "not_measured": ours is None, "several_parts": card_id in EXTERNAL_PART_COUNTS},
        })
    return summaries


def external_cell(lang, row, column):
    figure = row["figures"][column]
    if figure.get("not_shown"):
        return '<td class="num"><span class="not-shown">—</span></td>'
    if "count" in figure:
        passed, of = figure["count"]
        extra = main_sets.icon(figure["more"], figure["extra"]) if figure.get("extra") else ""
        return f'<td class="num"><strong class="benchmark-score"><bdi dir="ltr">{passed} / {of}</bdi></strong>{extra}</td>'
    label = EXTERNAL_TEXT[lang]["cell_overlap"] if figure.get("star") else figure.get("more") or tables.STR[lang]["cell_more_other"]
    return reader_cell(lang, row, column, label)


def external_table(lang, card, current_release, *, mark=False):
    """Read percentages and overlap wording from scorer's site data; one heocr row, as the summary chooses it. With
    ``mark``, the best figure of every column is marked as on the page's other tables (each column's own direction;
    ties all)."""
    chosen = chosen_ours(card["results"], current_release)
    results = {**card["results"], "rows": [row for row in card["results"]["rows"] if not row.get("ours") or (chosen and row is chosen[3])]}
    name = card["name"]
    if not re.fullmatch(r"[0-9a-f]{64}", results.get("source_sha256", "")):
        raise tables.DataError(f"{name}: external results need a scorer file SHA-256")
    specs = results["columns"]
    columns = list(range(1, len(specs) + 1))
    if not columns or not results["rows"]:
        raise tables.DataError(f"{name}: external results need columns and rows")
    labels = [spec["label"][lang] for spec in specs]
    table_id = f'external-{card["id"]}-table'
    spec_of = dict(zip(columns, specs))
    rows = []
    for i, entry in enumerate(results["rows"]):
        cells = entry["cells"]
        if len(cells) != len(columns) or all(cell is None for cell in cells):
            raise tables.DataError(f'{name}: invalid cells for {entry["name"]}')
        if "source_sha256" in entry and not re.fullmatch(r"[0-9a-f]{64}", entry["source_sha256"]):
            raise tables.DataError(f"{name}: invalid row scorer file SHA-256")
        cell_overlaps = {column: block[lang] for block in entry.get("cell_overlaps", ()) for column in block["columns"]}
        figures = {}
        for column, cell in zip(columns, cells):
            if cell is None:
                figures[column] = {"status": "not_measured"}
                continue
            if cell.get("not_shown"):
                figures[column] = {"status": "not_measured", "not_shown": True}
                continue
            # A "ratio" column (a publisher's own 0-1 metric) keeps its value as given and prints three decimals.
            ratio = spec_of[column].get("format") == "ratio"
            figure = {"value": Fraction(str(cell["value"])) if ratio else Fraction(str(cell["value"])) / 100}
            if ratio:
                figure["ratio"] = True
            if "count" in cell:
                passed, of = cell["count"]
                if not 0 <= passed <= of or abs(100 * passed / of - cell["value"]) > 0.01:
                    raise tables.DataError(f'{name}: a count that does not match its value for {entry["name"]}')
                figure["count"] = (passed, of)
            if "interval" in cell:
                figure["extra"] = tables.detail(tables.STR[lang], {**cell, "ratio": ratio}, places=entry.get("interval_places", results.get("interval_places", 1)))
            if entry.get("ours") and cell.get("evaluations_at_least"):    # 12-19: a lower bound from eval's merged result files, until a full count exists
                bound = {"en": "Evaluations on this set: N ≥ {n}<br>A lower bound: earlier reads are only in narrative records.",
                         "he": "הערכות על הקבוצה: ‎N ≥ {n}<br>גבול תחתון: קריאות קודמות מתועדות רק בתיאור."}[lang].format(n=cell["evaluations_at_least"])
                figure["extra"] = f'<small class="benchmark-fraction">{bound}</small>' + figure.get("extra", "")
            if entry.get("ours") and cell.get("evaluations") and not cell.get("evaluations_at_least"):    # 12-22: the full count from eval's counter (restricted-eval#3753): N = counted + pending
                count = {"en": "Evaluations on this set: {n}", "he": "הערכות על הקבוצה: {n}"}[lang].format(n=cell["evaluations"])
                figure["extra"] = f'<small class="benchmark-fraction">{count}</small>' + figure.get("extra", "")
                figure["more"] = tables.STR[lang]["cell_more" if "interval" in cell else "evaluations"]      # the icon says what is behind it
            if column in cell_overlaps:
                figure["star"] = True
                figure["extra"] = figure.get("extra", "") + f'<small class="benchmark-fraction">* {e(cell_overlaps[column])}</small>'
            figures[column] = figure
        overlap, note = entry.get("overlap"), entry.get("note")        # a note carries no asterisk
        disclosure = f'<small class="benchmark-fraction">* {e(overlap[lang])}</small>' if overlap else ""
        disclosure += f'<small class="benchmark-fraction">{e(note[lang])}</small>' if note else ""
        rows.append({"id": i, "family": str(i), "name": short(entry["name"][lang]) if isinstance(entry["name"], dict) else short(entry["name"]), "ours": is_heocr(entry),
                     "paid": entry.get("paid", False), "about": disclosure, "about_label": main_sets.TEXT[lang]["about"],
                     "star": bool(overlap), "visible": [],
                     "rank": figures[1].get("value"), "figures": figures,
                     "choice_rank": next(figure["value"] for figure in figures.values() if "value" in figure)})
    families = [row["family"] for row in rows]
    higher = specs[0].get("higher", False)
    if mark:   # Shay 12-10: every column's best, like the other tables (all rows are shown, so closed and open alike)
        for column, spec in zip(columns, specs):
            values = [row["figures"][column]["value"] for row in rows if "value" in row["figures"][column]]
            best = (max if spec.get("higher", False) else min)(values) if values else None
            for row in rows:
                if row["figures"][column].get("value") == best and best is not None:
                    row.setdefault("best", {})[column] = {"closed", "open"}
    rows = with_best_model(lang, table_id, columns, rows, higher=higher)     # before the sort values below are read
    families = [row["family"] for row in rows if row["family"] is not None]
    table = render(lang, table_id, name, columns, [e(label) for label in labels], rows,
                   lambda row, c: external_cell(lang, row, c), families, higher=higher)
    # "together": the columns are halves that are only ever read side by side, so there is nothing to choose or hide
    if len(columns) == 1 or results.get("together"):
        return table

    # Use each row's unrounded values for the Show buttons, and retain the initial order for ties.
    head, _, body = table.partition("<tbody>")
    ordered = iter(main_sets.ordered(rows, higher=higher))
    def sort_values(match):
        figures = next(ordered)["figures"]
        attrs = "".join(f' data-sort-{col}="{float(figures[col]["value"])}"' for col in columns if "value" in figures[col])
        return match.group(0)[:-1] + attrs + ">"

    table = head + "<tbody>" + re.sub(r'<tr(?: class="[^"]*")?>', sort_values, body)
    t = TEXT[lang]
    all_label = t["lit_both"] if len(columns) == 2 else t["choice_all"]
    paired = results.get("paired_columns")
    options = [("all", all_label), *zip(map(str, columns), labels)]
    if paired:
        options.insert(0, ("paired", EXTERNAL_TEXT[lang]["paired"]))
    controls = choice_inputs(f'external-{card["id"]}-metric', t["lit_show"],
                             options, "paired" if paired else "all")
    directions = " ".join(str(column) for column, spec in zip(columns, specs) if spec.get("higher", False))
    pair_attr = f' data-paired-columns="{e(" ".join(map(str, paired)))}"' if paired else ""
    return (f'<div class="controls external-controls" hidden data-higher="{directions}"{pair_attr}>{controls}</div>{table}')


def external_section(lang, cards, current_release):
    t = EXTERNAL_TEXT[lang]
    rendered = []
    for card in cards:
        name, card_id = card["name"], card["id"]
        description = f'<p class="note">{e(card["description"][lang])}</p>' if card.get("description") else ""
        links = ' · '.join(f'<a href="{e(url)}">{short(label)}</a>' for label, url in card["sources"].items())
        checked = card.get("no_printed_hebrew_checked")
        no_row = card.get("no_row")
        if checked or no_row:
            if card.get("results"):
                raise tables.DataError(f"{name}: an excluded set cannot have results")
            content = (f'<p>{e(no_row["text"][lang])}</p>' if no_row else
                       f'<p>{e(t["no_printed"])}.</p><p class="note">{e(t["checked"])}'
                       f'<time datetime="{e(checked)}" dir="ltr">{e(checked)}</time>.</p>')
        elif card.get("results"):
            content = external_table(lang, card, current_release)
            notes = card["results"].get("notes", [])
            if notes:
                content += notes_box(lang, [e(note[lang]) for note in notes])
        else:
            content = f'<p>{e(t["soon"])}</p>'
        rendered.append(f'<article class="external-card" id="external-{e(card_id)}"><h3>{short(name)}</h3>'
                        f'{description}{content}<p class="note external-sources">{links}</p></article>\n')
    return ('<section id="external-benchmarks" class="wrap domain">'
            f'<h2>{e(t["title"])}</h2><p class="note">{e(t["intro"])}</p>'
            f'{ext_summary.card(external_summaries(with_lead_differences(cards), current_release), lang)}'
            f'<details class="external-benchmarks"><summary>{ext_summary.CHEV}{e(t["full_details"])}</summary>'
            f'<div class="external-cards">{"".join(rendered)}</div></details></section>\n')


def script():
    """Links to a choice (#docs=hard&measure=O) and old links to a set. Without it the controls still switch the views."""
    return ("<script>(function(){var L=" + json.dumps({k: list(v) for k, v in LEGACY.items()}) + ";"
            "function pick(n,v){var i=document.getElementById(n+'-'+v);if(i)i.checked=true;}"
            "\nvar external = document.querySelector('details.external-benchmarks');\n"
            "function revealExternal(id) {\n"
            "  var target = document.getElementById(id);\n"
            "  if (!target || !external.contains(target) || !target.closest('.external-card')) return false;\n"
            "  external.open = true;\n"
            "  target.scrollIntoView();\n"
            "  return true;\n"
            "}\n"
            "function read(){var h=location.hash.slice(1);if(!h)return;"
            "if(revealExternal(h))return;"
            "if(L[h]){if(L[h][1])pick('docs',L[h][1]);return;}"
            "if(h.indexOf('=')<0)return;h.split('&').forEach(function(p){var kv=p.split('=');if(kv[0]==='docs'||kv[0]==='measure')pick(kv[0],kv[1]);});"
            "var s=document.getElementById('modern');if(s)s.scrollIntoView();}"
            "function write(){var d=document.querySelector('input[name=docs]:checked'),m=document.querySelector('input[name=measure]:checked');"
            "if(d&&m)history.replaceState(null,'','#docs='+d.value+'&measure='+m.value);}"
            "document.querySelectorAll('#modern .controls input').forEach(function(i){i.addEventListener('change',write);});"
            "\ndocument.querySelectorAll('.xs-tofull').forEach(function (link) {\n"
            "  link.addEventListener('click', function (event) {\n"
            "    if (location.hash === link.hash && event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {\n"
            "      revealExternal(link.hash.slice(1));\n"
            "    }\n"
            "  });\n"
            "});\n"
            "window.addEventListener('hashchange',read);read();})();"
            # Shay 12-10: a note marker in the at-a-glance rows opens on click, tap or keyboard focus, never the row.
            # The press decides (a tap can end beside the small marker), and the note is kept inside the window.
            "(function(){var notes=document.querySelectorAll('.xs-note');if(!notes.length)return;var pressed=null,was=false;"
            "function place(n){var b=n.querySelector('.xs-note-body'),row=n.closest('.xs-row, .glance');if(!row)return;"
            "var R=row.getBoundingClientRect(),M=n.getBoundingClientRect(),W=b.offsetWidth,rtl=getComputedStyle(row).direction==='rtl';"
            "var want=rtl?R.right-M.right:M.left-R.left;want=Math.max(8,Math.min(want,R.width-W-8));"
            "b.style.insetInlineStart=want+'px';b.style.top=(M.bottom-R.top+2)+'px';}"
            "function set(n,v){n.classList.toggle('open',v);n.setAttribute('aria-expanded',v?'true':'false');if(v)place(n);}"
            "document.addEventListener('pointerdown',function(){pressed=null;},true);"
            "notes.forEach(function(n){"
            "n.addEventListener('pointerdown',function(){pressed=n;was=n.classList.contains('open');});"
            "n.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();set(n,!n.classList.contains('open'));}"
            "else if(e.key==='Escape'){set(n,false);}});"
            "n.addEventListener('keyup',function(e){if(e.key===' '||e.key==='Enter')e.preventDefault();});"
            "n.addEventListener('focus',function(){set(n,true);});n.addEventListener('blur',function(){set(n,false);});});"
            "document.addEventListener('click',function(e){var n=pressed||(e.target.closest&&e.target.closest('.xs-note'));"
            "if(!n)return;var inBody=e.target.closest&&e.target.closest('.xs-note-body');var before=pressed?was:n.classList.contains('open');"
            "pressed=null;e.preventDefault();e.stopPropagation();if(!inBody)set(n,!before);},true);})();"
            """(function(){
function rearrange(body, rows, attribute, higher) {
  var ordered = rows.slice();
  if (attribute) ordered.sort(function (first, second) {
    var a = parseFloat(first.getAttribute(attribute)), b = parseFloat(second.getAttribute(attribute));
    if (isNaN(a)) return isNaN(b) ? 0 : 1;
    if (isNaN(b)) return -1;
    return higher ? b - a : a - b;
  });
  ordered.forEach(function (row) { body.appendChild(row); });
}
var literature = document.querySelector('#literature-table tbody');
if (literature) {
  var literatureRows = Array.from(literature.rows);
  function showLiterature() {
    var selected = document.querySelector('input[name=lit]:checked');
    var attributes = {unpointed: 'data-u', pointed: 'data-p'};
    rearrange(literature, literatureRows, selected && attributes[selected.value], false);
  }
  document.querySelectorAll('input[name=lit]').forEach(function (input) { input.addEventListener('change', showLiterature); });
  showLiterature();
}
document.querySelectorAll('.external-controls').forEach(function (controls) {
  var table = controls.nextElementSibling.querySelector('table');
  var body = table.tBodies[0], rows = Array.from(body.rows);
  var higher = controls.dataset.higher.split(' ');
  function showMetric() {
    var selected = controls.querySelector('input:checked').value;
    var all = selected === 'all';
    var paired = selected === 'paired';
    var visible = paired ? controls.dataset.pairedColumns.split(' ') : [selected];
    Array.from(table.rows).forEach(function (row) {
      Array.from(row.cells).forEach(function (cell, column) {
        cell.hidden = !all && column > 0 && !visible.includes(String(column));
      });
    });
    rearrange(body, rows, all || paired ? null : 'data-sort-' + selected, higher.includes(selected));
  }
  controls.addEventListener('change', showMetric);
  showMetric();
  controls.hidden = false;
});
})();</script>\n""")


def card_section(lang, card, current_release, section_id, *, mark=False):
    """One set drawn like an external card but as its own section (handwriting; Office files; PDF files)."""
    content = external_table(lang, card, current_release, mark=mark)
    notes = card["results"].get("notes", [])
    if notes:
        content += notes_box(lang, [e(note[lang]) for note in notes])
    links = ' · '.join(f'<a href="{e(url)}">{short(label)}</a>' for label, url in card.get("sources", {}).items())
    links = f'<p class="note external-sources">{links}</p>' if links else ""
    return (f'<section id="{section_id}" class="wrap domain"><h2>{e(card["title"][lang])} '
            f'<small class="set-code">{short(card["name"])}</small></h2>'
            f'<p class="note">{e(card["description"][lang])}</p>{content}{links}</section>\n')


def handwriting_section(lang, card, current_release):
    """Handwriting: one set made by others (ivrit.ai lines)."""
    return card_section(lang, card, current_release, "handwriting")


def page(lang, data, config, scores, combined):
    t, s = TEXT[lang], tables.STR[lang]
    version = combined["next_version"]
    toc = [(key, e(t[label]), e(code)) for key, label, code in (
        ("modern", "modern", "PH1 · PS-v1 · P-mod-open v0.1"), ("old-books", "old", "P-hist-open v0.1"),
        ("literature", "literature", "PBY-H v1 · PBY-H v0.1"))]
    toc.insert(1, ("wide", e(WIDE[lang]["title"]), "wide-modern v1"))
    handwriting = json.loads(HANDWRITING.read_text(encoding="utf-8"))
    toc.append(("handwriting", e(handwriting["title"][lang]), "ivrit.ai"))
    born_digital = json.loads(BORN_DIGITAL.read_text(encoding="utf-8"))
    toc.append(("office-files", e(born_digital["title"][lang]), "Office v1"))
    born_digital_pdf = json.loads(BORN_DIGITAL_PDF.read_text(encoding="utf-8"))
    toc.append(("pdf-files", e(born_digital_pdf["title"][lang]), "PDF-D T"))
    table_scans = json.loads(TABLE_SCANS.read_text(encoding="utf-8"))
    toc.append(("table-scans", e(table_scans["title"][lang]), "table-scans v1"))
    toc.append(("external-benchmarks", e(EXTERNAL_TEXT[lang]["title"]), None))
    external = json.loads(EXTERNAL.read_text(encoding="utf-8"))
    # the release check of 0.4.8 holds for a later version only when that version's runs are 0.4.8's (identical output)
    release = json.loads(RELEASE_CHECK.read_text(encoding="utf-8"))
    release = release if runs_version(data) == release["version"] else None
    literature_version = release["previous_version"] if release else version
    sections = [
        modern_section(lang, data, config, scores, combined), wide_section(lang, data, config, release=release),
        # UC-W (real reports) is off the site (Shay 12-09): its retained-page denominator kept only values the PDFs'
        # own text layer confirmed, so it measured nothing relevant; it returns with a relevant set and metric
        old_books_section(lang, data, config, scores, version),
        literature_section(lang, config, scores, literature_version, release, data),
        handwriting_section(lang, handwriting, data["heocr_version"]),
        card_section(lang, born_digital, data["heocr_version"], "office-files", mark=True),
        card_section(lang, born_digital_pdf, data["heocr_version"], "pdf-files", mark=True),
        card_section(lang, table_scans, data["heocr_version"], "table-scans", mark=True),
        external_section(lang, external, data["heocr_version"]),
    ]
    at_a_glance = glance.section(lang, data["heocr_version"], glance_specs(lang, config, handwriting, born_digital, born_digital_pdf, table_scans, modern=modern_version(data, combined),
                                                                                 wide=(release or {}).get("kept", {}).get("wide", {}).get("release")),
                                 RENDERED, external_summaries)
    return "".join([
        shell.head(lang, e(t["title"]), e(t["lede"]), "bench"), shell.header(lang, "bench"),
        '<main id="main" class="bench benchmark-page">\n',
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>{NEWEST_VERSION[lang]}' + cta.bench_lead(lang) + OPEN_BOARD[lang]),
        at_a_glance, shell.toc(lang, toc), *sections,
        f'<div class="wrap">{cta.next_help(lang, "bench_next")}</div>\n</main>\n', script(), shell.footer(lang), shell.tail(lang),
    ])


def glance_specs(lang, config, *cards, modern, wide=None):
    """Our held-out sets, one row each: the table on this page that holds the set and the column it ranks by."""
    t, codes = TEXT[lang], config["sets"]["p-hist-open"]["code"]
    character = t["col_filtered"]
    own = print_release()["version"]
    specs = [
        {"key": "modern", "anchor": "modern", "table": "modern-all-P", "column": "all", "title": t["modern"], "metric": character, "release": modern,
         "description": f'{t["choice_all"]} · {t["measure_P"]} · PH1 · PS-v1 · P-mod-open v0.1', "scale": 100},
        {"key": "wide", "anchor": "wide", "table": "wide-P", "column": "P", "title": WIDE[lang]["title"], "metric": character,
         "description": f'{t["measure_P"]} · wide-modern v1', "scale": 1, **({"release": wide} if wide else {})},
        {"key": "old-books", "anchor": "old-books", "table": "p-hist-open-table", "column": "filtered", "title": t["old"],
         "metric": character, "description": codes, "scale": 100, "release": own},
    ]
    for column in ("unpointed", "pointed"):
        specs.append({"key": f"literature-{column}", "anchor": "literature", "table": "literature-table", "column": column,
                      "title": f'{t["literature"]} · {t[column]}', "metric": character,
                      "description": "PBY-H v1 · PBY-H v0.1",
                      "scale": 100, "release": own})
    for card, anchor in zip(cards, ("handwriting", "office-files", "pdf-files", "table-scans")):
        specs.append({"key": anchor, "anchor": anchor, "card": card, "title": card["title"][lang], "description": card["name"]})
    return specs

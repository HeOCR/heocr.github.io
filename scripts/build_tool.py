"""Build the tool chooser page: which-tool.html and en/which-tool.html, from benchmarks/chooser.json.

Every table is written into the page; the script shows the one for the chosen case. Rows run from best to worst by the table's
main measure, the best figure of each column is marked, and the heocr row is emphasised.

  python3 scripts/build_tool.py          # write the pages
  python3 scripts/build_tool.py --check  # fail if a written page differs
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from html import escape as e
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sentence  # noqa: E402
import build_release_benchmark as rel  # noqa: E402
import build_system_tables as system_tables  # noqa: E402
import cta  # noqa: E402
import four_tables  # noqa: E402
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "chooser.json"
IVRIT_HANDWRITING_URL = "https://huggingface.co/datasets/ivrit-ai/hebrew-handwriting-ocr-benchmark"
AXES = (("doc", ("forms", "office", "literature", "pointed")), ("script", ("print", "handwriting")),
        ("age", ("new", "old")), ("capture", ("scanner", "phone", "pdf", "docx", "pptx", "xlsx")))
OFFICE_FILES = ("docx", "pptx", "xlsx")   # Office files read as files: measured on recent office documents only (Office v1)
PDF_TABLE = "pdf_text_layer"
PDF_CASES = ("office|print|new|pdf", "forms|print|new|pdf")

STR = {
    "he": {
        "title": "באיזה כלי חילוץ טקסט כדאי לי להשתמש?",
        "desc": "בוחרים סוג מסמך, כתב, גיל ודרך צילום, ורואים מה מדדנו על מסמכים כאלה.",
        "labels": {"doc": "סוג המסמך", "script": "סוג הכתב", "age": "חדש או ישן", "capture": "איך צולם"},
        "doc": {"forms": "טפסים וטבלאות", "office": "מסמכים משרדיים ומכתבים", "literature": "ספרי פרוזה ושירה", "pointed": "ספרים מנוקדים", "hand": "שורות בודדות"},
        "script": {"print": "בדפוס", "handwriting": "בכתב יד"},
        "age": {"new": "חדשים", "old": "ישנים"},
        "capture": {"scanner": "שנסרקו בסורק", "phone": "שצולמו בטלפון", "pdf": "מקובץ PDF דיגיטלי",
                    "docx": "מקובץ Word", "pptx": "מקובץ PowerPoint", "xlsx": "מקובץ Excel"},
        "none": "את הצירוף הזה עוד לא מדדנו.", "near": "הטבלה הקרובה ביותר שיש לנו:",
        "system": "מערכת", "paid": "בתשלום", "best": "הטוב בעמודה", "more": "פרטים", "preset": "ההגדרה של heocr למקרה הזה:",
        "low": "נמוך עדיף", "high": "גבוה עדיף", "main": "המדד הראשי",
        "all": "לכל מדדי הביצועים", "footer": "HeOCR: קוד, מודלים ונתונים פתוחים לקריאת עברית.",
        "pdf_scope": "ההשוואה כוללת סוגים שונים של מסמכים בעברית עם שכבת טקסט.",
        "pdf_benchmark": "להשוואת קובצי PDF בעמוד מדדי הביצועים",
        "noscript": "העמוד מציג את הטבלה המתאימה בעזרת JavaScript. כל המדידות נמצאות גם בעמוד מדדי הביצועים.",
        "ivrit_licence": "מבוסס על CC BY 4.0, עם תנאים נוספים",
    },
    "en": {
        "title": "Which text extraction tool should I use?",
        "desc": "Choose the kind of document, writing, age and capture, and see what we measured on documents like these.",
        "labels": {"doc": "Kind of document", "script": "Kind of writing", "age": "Recent or old", "capture": "How it was captured"},
        "doc": {"forms": "forms and tables", "office": "office documents and letters", "literature": "literature: prose and poetry", "pointed": "pointed (niqqud) literature", "hand": "single lines"},
        "script": {"print": "print", "handwriting": "handwriting"},
        "age": {"new": "recent", "old": "old"},
        "capture": {"scanner": "and were scanned", "phone": "and were photographed by phone", "pdf": "and come as a digital PDF",
                    "docx": "and come as a Word file", "pptx": "and come as a PowerPoint file", "xlsx": "and come as an Excel file"},
        "none": "We have not measured this combination yet.", "near": "The nearest table we have:",
        "system": "System", "paid": "paid", "best": "best in the column", "more": "Details", "preset": "The heocr setting for this case:",
        "low": "lower is better", "high": "higher is better", "main": "main measure",
        "all": "All benchmarks", "footer": "HeOCR: open code, models and data for reading Hebrew.",
        "pdf_scope": "The comparison pools several kinds of Hebrew documents with a text layer.",
        "pdf_benchmark": "PDF comparison on the benchmarks page",
        "noscript": "This page shows the matching table with JavaScript. Every measurement is also on the benchmarks page.",
        "ivrit_licence": "CC BY 4.0-based, with additional conditions",
    },
}
# Which words can stand together. The kind of writing decides the others: the only handwriting set is single lines of recent
# writing photographed by phone, so with handwriting there is one document word ("hand") and one age and capture.
RULES = {"driver": "script",
         "allowed": {"print": {"doc": ["forms", "office", "literature", "pointed"], "age": ["new", "old"],
                               "capture": ["scanner", "phone", "pdf", *OFFICE_FILES]},
                     "handwriting": {"doc": ["hand"], "age": ["new"], "capture": ["phone"]}},
         "fallback": {"doc": "office"}}
HAND_CASE = "office|handwriting|new|phone"            # the signed file's case that the one handwriting choice shows
DEFAULT = {"doc": "office", "script": "print", "age": "new", "capture": "scanner"}


class DataError(ValueError):
    pass


def rules(lang: str) -> dict:
    """The page's rules, with the words that change form: "שורות" is feminine, so with handwriting "new" is "חדשות"."""
    forms = {"handwriting": {"age": {"new": "חדשות"}}} if lang == "he" else {}
    return RULES | {"forms": forms}


def keys() -> list[str]:
    """The signed file's cases: every scanned, photographed or PDF combination, and the Office files measured (recent
    office documents in print). Other Office-file combinations show the nearest of those (``load``)."""
    axes = [values if name != "capture" else tuple(v for v in values if v not in OFFICE_FILES) for name, values in AXES]
    return ["|".join(k) for k in itertools.product(*axes)] + [f"office|print|new|{kind}" for kind in OFFICE_FILES]


def load(path: Path = DATA) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if set(data["cases"]) != set(keys()):
        raise DataError("the cases are not the 48 combinations and the 3 Office files")
    for key, case in data["cases"].items():
        for ident in [case["table"], *case.get("also", [])]:
            if ident is not None and ident not in data["tables"]:
                raise DataError(f"{key}: no table {ident}")
        if case["exact"] and case["table"] is None:
            raise DataError(f"{key}: exact without a table")
    for ident, table in data["tables"].items():
        columns = [m["key"] for m in table["metrics"]]
        ids = [row["id"] for row in table["rows"]]
        if table["main"] not in columns or not ids or len(set(ids)) != len(ids):
            raise DataError(f"{ident}: no main measure, no rows, or a row id twice")
        if set(table["best"]) - set(columns) or any(set(v) - set(ids) for v in table["best"].values()):
            raise DataError(f"{ident}: a best mark for a column or row the table does not have")
        higher = next(m["better"] == "high" for m in table["metrics"] if m["key"] == table["main"])
        ranked = [row["values"][table["main"]] for row in table["rows"] if row["values"].get(table["main"]) is not None]
        if ranked != sorted(ranked, reverse=higher):
            raise DataError(f"{ident}: rows are not from best to worst by the main measure")
        for row in table["rows"]:
            if set(row["values"]) - set(columns):
                raise DataError(f"{ident}: a row has a column the table does not")
    # An Office file of another kind or age than those measured: the measured table for that file kind, as the nearest
    for doc, script, age in itertools.product(*(values for name, values in AXES if name != "capture")):
        for kind in OFFICE_FILES:
            key = f"{doc}|{script}|{age}|{kind}"
            if key not in data["cases"]:
                data["cases"][key] = {"table": data["cases"][f"office|print|new|{kind}"]["table"], "exact": False}
    # Derive these routes from the published PDF-D card, whose results pool document kinds.
    # Keep the signed chooser data on disk unchanged.
    for key in PDF_CASES:
        data["cases"][key].update(
            table=PDF_TABLE, exact=False,
            why_en=STR["en"]["pdf_scope"], why_he=STR["he"]["pdf_scope"],
        )
    return data


def figure(value: float | None) -> str:
    if value is None:
        return "–"
    return f"{value:.2f}%" if value < 20 else f"{value:.1f}%"


def set_line(table: dict, lang: str) -> str:
    """The line under the title. A table with a source address (a licence credit) shows it as a link."""
    text, url = table["set_" + lang], table.get("source_url")
    if url == IVRIT_HANDWRITING_URL:
        text = text.replace("(CC BY 4.0,", f'({STR[lang]["ivrit_licence"]},', 1)
    if not url:
        return e(text)
    if not url.startswith("https://"):
        raise DataError(f"source address is not https: {url}")
    link = f'<a class="source" href="{e(url)}" dir="ltr">{e(url.removeprefix("https://"))}</a>'
    return link.join(e(part) for part in text.split(url)) if url in text else f"{e(text)} · {link}"


NOTES = {"he": "הערות ({n})", "en": "Notes ({n})"}        # as on the benchmarks page


def render_table(lang: str, ident: str, table: dict) -> str:
    """Rows in the file's order (best to worst); the file also says which figures are marked."""
    t, metrics, main = STR[lang], table["metrics"], table["main"]
    head = f'<th scope="col">{e(t["system"])}</th>' + "".join(
        f'<th scope="col">{e(m["label_" + lang])}{"*" if m["key"] == main else ""}<span class="dir{" up" if m["better"] == "high" else ""}">{e(t["high" if m["better"] == "high" else "low"])}</span></th>'
        for m in metrics)
    body, footnotes = [], []
    for row in table["rows"]:
        marks = ""
        for note in row.get("notes_" + lang) or []:
            if note not in footnotes:
                footnotes.append(note)
            marks += f'<sup>({footnotes.index(note) + 1})</sup>'
        detail = row.get("detail_" + lang)
        about = (f'<details class="cell-more"><summary title="{e(t["more"])}" aria-label="{e(t["more"])}"></summary>'
                 f'<small class="benchmark-fraction">{"<br>".join(e(part.strip()) for part in detail.split("|"))}</small></details>') if detail else ""
        paid = f' <span class="reader-access">{e(t["paid"])}</span>' if row.get("paid") else ""
        cells = ""
        for m in metrics:
            text = figure(row["values"].get(m["key"]))
            if row["id"] in table["best"].get(m["key"], []):
                text = f'<span class="benchmark-best">{text}<span class="benchmark-sr-only"> ({e(t["best"])})</span></span>'
            cells += f'<td class="num"><strong class="benchmark-score">{text}</strong></td>'
        ours = ' class="ours"' if row["heocr"] else ""
        body.append(f'<tr{ours}><th scope="row"><bdi>{e(row["system_" + lang])}</bdi>{marks}{about}{paid}</th>{cells}</tr>')
    wide = " many-columns" if len(metrics) > 2 else ""            # too many to squeeze: the box scrolls sideways
    items = [f'<p class="note">({i}) {e(note)}</p>' for i, note in enumerate(footnotes, 1)]
    items += [f'<p class="note">{e(note)}</p>' for note in table.get("notes_" + lang) or []]
    notes = rel.notes_details(NOTES[lang].format(n=len(items)), "".join(items), "table") + "\n" if items else ""       # the same box as the benchmarks page
    return (f'<section data-table="{e(ident)}" hidden>\n<h2>{e(table["title_" + lang])}</h2>\n<p class="note">{set_line(table, lang)}</p>\n'
            f'<div class="benchmark-table{wide}"><div class="tablewrap"><table><caption class="benchmark-sr-only">{e(table["title_" + lang])}</caption>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div></div>\n'
            f'<p class="note">* {e(t["main"])}</p>\n{notes}</section>\n')


def render_pdf_comparison(lang: str) -> str:
    """Reuse the live PDF card's rows, rounding and notes in the chooser."""
    card = json.loads(four_tables.BORN_DIGITAL_PDF.read_text(encoding="utf-8"))
    current_release = json.loads(system_tables.DATA.read_text(encoding="utf-8"))["heocr_version"]
    card["results"]["together"] = True  # Keep all columns visible without the benchmarks page's filters.
    table = four_tables.external_table(lang, card, current_release, mark=True)
    notes = four_tables.notes_box(lang, [e(note[lang]) for note in card["results"].get("notes", [])])
    return (
        f'<section data-table="{PDF_TABLE}" hidden>\n'
        f'<h2>{e(card["title"][lang])} <small class="set-code">{four_tables.short(card["name"])}</small></h2>\n'
        f'<p class="note">{e(card["description"][lang])}</p>\n{table}{notes}\n'
        f'<p><a href="benchmarks.html#pdf-files">{e(STR[lang]["pdf_benchmark"])}</a></p>\n</section>\n'
    )


def build(lang: str, data: dict) -> str:
    t = STR[lang]
    picks = [sentence.pick(name, t["labels"][name], [(v, t[name][v]) for v in (*values, *(("hand",) if name == "doc" else ()))], DEFAULT[name])
             for name, values in AXES]
    if lang == "he":                                  # "מ" is a prefix: it stays glued to the document word
        words = f'אני רוצה לחלץ טקסט <span class="glue">מ{picks[0]}</span> ' + " ".join(picks[1:])
    else:
        words = f'I want to extract text from {picks[0]} in {picks[1]} that are {picks[2]} {picks[3]}'
    cases = {k: {"table": c["table"], "exact": c["exact"], "also": c.get("also") or [], "why": c.get("why_" + lang),
                 "preset": c.get("preset_" + lang)} for k, c in data["cases"].items()}
    cases["hand|handwriting|new|phone"] = cases[HAND_CASE]
    main = (
        f'<div class="stage">\n<h1 class="sentence">{words}</h1>\n</div>\n<div class="tool-result">\n'
        f'<p class="warn" id="none" hidden>{e(t["none"])}</p>\n<p class="note" id="why" hidden></p>\n<p id="preset" hidden><strong>{e(t["preset"])}</strong> <span></span></p>\n'
        f'<p class="note" id="near" hidden><strong>{e(t["near"])}</strong></p>\n<div id="tables">\n'
        + "".join(render_table(lang, i, table) for i, table in data["tables"].items())
        + render_pdf_comparison(lang)
        + f'</div>\n<noscript><p class="warn">{e(t["noscript"])}</p></noscript>\n<p><a href="benchmarks.html">{e(t["all"])}</a></p>\n</div>\n'
        + cta.next_help(lang, "tool_next")
        + sentence.data_block("tool-data", cases)
        + sentence.data_block("sentence-rules", rules(lang))
    )
    return sentence.page(lang, "tool", t["title"], t["desc"], main, [f'<p>{e(t["footer"])}</p>'], ["sentence.js", "tool.js"], listed=shell.HELP_LIVE)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    data, stale = load(), []
    for lang in shell.LANGS:
        path = ROOT / shell.site_path(lang, "tool")
        new = build(lang, data)
        if not path.exists() or path.read_text(encoding="utf-8") != new:
            if a.check:
                stale.append(path.name)
            else:
                path.write_text(new, encoding="utf-8")
    if stale:
        raise SystemExit(f"out of date: {', '.join(stale)}; run python3 scripts/build_tool.py")


if __name__ == "__main__":
    main()

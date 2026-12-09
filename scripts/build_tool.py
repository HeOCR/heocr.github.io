"""Build the tool chooser pages from the signed chooser and external benchmark data.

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
import cta  # noqa: E402
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "chooser.json"
EXTERNAL_DATA = ROOT / "benchmarks" / "external-benchmarks.json"
IVRIT_HANDWRITING_URL = "https://huggingface.co/datasets/ivrit-ai/hebrew-handwriting-ocr-benchmark"
AXES = (("doc", ("forms", "office", "literature", "pointed")), ("script", ("print", "handwriting")),
        ("age", ("new", "old")), ("capture", ("scanner", "phone", "pdf")))

STR = {
    "he": {
        "title": "באיזה כלי חילוץ טקסט כדאי לי להשתמש?",
        "desc": "בוחרים סוג מסמך, כתב, גיל ודרך צילום, ורואים מה מדדנו על מסמכים כאלה.",
        "labels": {"doc": "סוג המסמך", "script": "סוג הכתב", "age": "חדש או ישן", "capture": "איך צולם"},
        "doc": {"forms": "טפסים וטבלאות", "office": "מסמכים משרדיים ומכתבים", "literature": "ספרי פרוזה ושירה", "pointed": "ספרים מנוקדים", "hand": "שורות בודדות"},
        "script": {"print": "בדפוס", "handwriting": "בכתב יד"},
        "age": {"new": "חדשים", "old": "ישנים"},
        "capture": {"scanner": "שנסרקו בסורק", "phone": "שצולמו בטלפון", "pdf": "מקובץ PDF דיגיטלי"},
        "none": "את הצירוף הזה עוד לא מדדנו.", "near": "הטבלה הקרובה ביותר שיש לנו:",
        "system": "מערכת", "paid": "בתשלום", "best": "הטוב בעמודה", "more": "פרטים", "preset": "ההגדרה של heocr למקרה הזה:",
        "low": "נמוך עדיף", "high": "גבוה עדיף", "main": "המדד הראשי",
        "all": "לכל מדדי הביצועים", "footer": "HeOCR: קוד, מודלים ונתונים פתוחים לקריאת עברית.",
        "noscript": "העמוד מציג את הטבלה המתאימה בעזרת JavaScript. כל המדידות נמצאות גם בעמוד מדדי הביצועים.",
        "ivrit_licence": "מבוסס על CC BY 4.0, עם תנאים נוספים",
        "digital": "קובץ דיגיטלי", "pending_read": "עוד לא נמדד",
        "formats": {"DOCX": "מסמך Word", "PPTX": "מצגת PowerPoint", "XLSX": "גיליון Excel", "PDF": "עם שכבת טקסט"},
        "pdf_scope": "החלק בכתב עברי, כולל יידיש. ההשוואה למערכות אחרות היא בבדיקות התמונה בלבד.",
    },
    "en": {
        "title": "Which text extraction tool should I use?",
        "desc": "Choose the kind of document, writing, age and capture, and see what we measured on documents like these.",
        "labels": {"doc": "Kind of document", "script": "Kind of writing", "age": "Recent or old", "capture": "How it was captured"},
        "doc": {"forms": "forms and tables", "office": "office documents and letters", "literature": "literature: prose and poetry", "pointed": "pointed (niqqud) literature", "hand": "single lines"},
        "script": {"print": "print", "handwriting": "handwriting"},
        "age": {"new": "recent", "old": "old"},
        "capture": {"scanner": "and were scanned", "phone": "and were photographed by phone", "pdf": "and come as a digital PDF"},
        "none": "We have not measured this combination yet.", "near": "The nearest table we have:",
        "system": "System", "paid": "paid", "best": "best in the column", "more": "Details", "preset": "The heocr setting for this case:",
        "low": "lower is better", "high": "higher is better", "main": "main measure",
        "all": "All benchmarks", "footer": "HeOCR: open code, models and data for reading Hebrew.",
        "noscript": "This page shows the matching table with JavaScript. Every measurement is also on the benchmarks page.",
        "ivrit_licence": "CC BY 4.0-based, with additional conditions",
        "digital": "Digital file", "pending_read": "not measured yet",
        "formats": {"DOCX": "Word document", "PPTX": "PowerPoint presentation", "XLSX": "Excel workbook", "PDF": "with a text layer"},
        "pdf_scope": "Hebrew-script subset, including Yiddish. The benchmark card compares systems on image tests only.",
    },
}
# Which words can stand together. The kind of writing decides the others: the only handwriting set is single lines of recent
# writing photographed by phone, so with handwriting there is one document word ("hand") and one age and capture.
RULES = {"driver": "script",
         "allowed": {"print": {"doc": ["forms", "office", "literature", "pointed"], "age": ["new", "old"], "capture": ["scanner", "phone", "pdf"]},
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
    return ["|".join(k) for k in itertools.product(*(values for _, values in AXES))]


def load(path: Path = DATA) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if set(data["cases"]) != set(keys()):
        raise DataError("the cases are not the 48 combinations")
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


def render_pdf_result(lang: str) -> str:
    cards = json.loads(EXTERNAL_DATA.read_text(encoding="utf-8"))
    card = next(card for card in cards if card["id"] == "omniparsebench")
    results = card["results"]
    column, metric = next(
        (index, metric) for index, metric in enumerate(results["columns"])
        if metric["label"]["en"] == "PDF tests passed (text layer, not OCR)"
    )
    row = next(row for row in results["rows"]
               if row.get("ours") and row["name"]["en"] == "heocr 0.4.6, defaults")
    passed, total = row["cells"][column]["count"]
    return (
        f'<p><bdi dir="ltr">{e(row["name"][lang])}</bdi> · '
        f'<strong><bdi dir="ltr">{passed} / {total}</bdi></strong> · {e(metric["label"][lang])}</p>'
        f'<p class="note">{e(STR[lang]["pdf_scope"])} '
        f'<a href="benchmarks.html#external-{e(card["id"])}"><bdi dir="ltr">{e(card["name"])}</bdi></a></p>'
    )


def render_digital_files(lang: str) -> str:
    t = STR[lang]
    measured = {"PDF": render_pdf_result(lang)}
    unmeasured = f'<p>{e(t["pending_read"])}</p>'
    choices = "".join(
        f'<details class="method" name="digital-format"><summary><bdi>{e(fmt)}</bdi> · {e(label)}</summary>'
        f'<div class="benchmark-details-body">{measured.get(fmt, unmeasured)}</div></details>\n'
        for fmt, label in t["formats"].items()
    )
    return (f'<section class="tool-result" aria-labelledby="digital-file">\n'
            f'<h2 id="digital-file">{e(t["digital"])}</h2>\n{choices}</section>\n')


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
        f'<div class="stage">\n<h1 class="sentence">{words}</h1>\n'
        f'<p><a href="#digital-file">{e(t["digital"])}</a></p>\n</div>\n<div class="tool-result">\n'
        f'<p class="warn" id="none" hidden>{e(t["none"])}</p>\n<p class="note" id="why" hidden></p>\n<p id="preset" hidden><strong>{e(t["preset"])}</strong> <span></span></p>\n'
        f'<p class="note" id="near" hidden><strong>{e(t["near"])}</strong></p>\n<div id="tables">\n'
        + "".join(render_table(lang, i, table) for i, table in data["tables"].items())
        + f'</div>\n<noscript><p class="warn">{e(t["noscript"])}</p></noscript>\n<p><a href="benchmarks.html">{e(t["all"])}</a></p>\n</div>\n'
        + render_digital_files(lang)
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

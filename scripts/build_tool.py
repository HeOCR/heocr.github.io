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
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "chooser.json"
AXES = (("doc", ("forms", "office", "literature", "pointed")), ("script", ("print", "handwriting")),
        ("age", ("new", "old")), ("capture", ("scanner", "phone", "pdf")))

STR = {
    "he": {
        "title": "באיזה כלי חילוץ טקסט כדאי לי להשתמש?",
        "desc": "בוחרים סוג מסמך, כתב, גיל ודרך צילום, ורואים מה מדדנו על מסמכים כאלה.",
        "labels": {"doc": "סוג המסמך", "script": "סוג הכתב", "age": "חדש או ישן", "capture": "איך צולם"},
        "doc": {"forms": "טפסים וטבלאות", "office": "מסמכים משרדיים ומכתבים", "literature": "ספרות: פרוזה ושירה", "pointed": "ספרות מנוקדת"},
        "script": {"print": "בדפוס", "handwriting": "בכתב יד"},
        "age": {"new": "חדשים", "old": "ישנים"},
        "capture": {"scanner": "שנסרקו בסורק", "phone": "שצולמו בטלפון", "pdf": "מקובץ PDF דיגיטלי"},
        "none": "את הצירוף הזה עוד לא מדדנו.", "near": "הטבלה הקרובה ביותר שיש לנו:",
        "system": "מערכת", "best": "הטוב בעמודה", "more": "פרטים", "preset": "ההגדרה של heocr למקרה הזה:",
        "low": "נמוך עדיף", "high": "גבוה עדיף", "main": "המדד הראשי",
        "all": "לכל מדדי הביצועים", "footer": "HeOCR: קוד, מודלים ונתונים פתוחים לקריאת עברית.",
        "noscript": "העמוד מציג את הטבלה המתאימה בעזרת JavaScript. כל המדידות נמצאות גם בעמוד מדדי הביצועים.",
    },
    "en": {
        "title": "Which text extraction tool should I use?",
        "desc": "Choose the kind of document, writing, age and capture, and see what we measured on documents like these.",
        "labels": {"doc": "Kind of document", "script": "Kind of writing", "age": "Recent or old", "capture": "How it was captured"},
        "doc": {"forms": "forms and tables", "office": "office documents and letters", "literature": "literature: prose and poetry", "pointed": "pointed (niqqud) literature"},
        "script": {"print": "print", "handwriting": "handwriting"},
        "age": {"new": "recent", "old": "old"},
        "capture": {"scanner": "and were scanned", "phone": "and were photographed by phone", "pdf": "and come as a digital PDF"},
        "none": "We have not measured this combination yet.", "near": "The nearest table we have:",
        "system": "System", "best": "best in the column", "more": "Details", "preset": "The heocr setting for this case:",
        "low": "lower is better", "high": "higher is better", "main": "main measure",
        "all": "All benchmarks", "footer": "HeOCR: open code, models and data for reading Hebrew.",
        "noscript": "This page shows the matching table with JavaScript. Every measurement is also on the benchmarks page.",
    },
}
DEFAULT = {"doc": "office", "script": "print", "age": "new", "capture": "scanner"}


class DataError(ValueError):
    pass


def keys() -> list[str]:
    return ["|".join(k) for k in itertools.product(*(values for _, values in AXES))]


def load(path: Path = DATA) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if set(data["cases"]) != set(keys()):
        raise DataError("the cases are not the 48 combinations")
    for key, case in data["cases"].items():
        if case["table"] is not None and case["table"] not in data["tables"]:
            raise DataError(f"{key}: no table {case['table']}")
        if case["exact"] and case["table"] is None:
            raise DataError(f"{key}: exact without a table")
    for ident, table in data["tables"].items():
        columns = [m["key"] for m in table["metrics"]]
        if table["main"] not in columns or not table["rows"]:
            raise DataError(f"{ident}: no main measure or no rows")
        for row in table["rows"]:
            if set(row["values"]) - set(columns):
                raise DataError(f"{ident}: a row has a column the table does not")
    return data


def render_table(lang: str, ident: str, table: dict) -> str:
    t, metrics = STR[lang], table["metrics"]
    higher = {m["key"]: m["better"] == "high" for m in metrics}
    best = {}
    for key in higher:
        values = [r["values"].get(key) for r in table["rows"] if r["values"].get(key) is not None]
        best[key] = (max if higher[key] else min)(values) if values else None
    main = table["main"]
    sign = -1 if higher[main] else 1
    rows = sorted(table["rows"], key=lambda r: (r["values"].get(main) is None, sign * (r["values"].get(main) or 0)))
    head = f'<th scope="col">{e(t["system"])}</th>' + "".join(
        f'<th scope="col">{e(m["label_" + lang])}{"*" if m["key"] == main else ""}<span class="dir{" up" if higher[m["key"]] else ""}">{e(t["high" if higher[m["key"]] else "low"])}</span></th>'
        for m in metrics)
    body = []
    for row in rows:
        detail = row.get("detail_" + lang)
        about = (f'<details class="cell-more"><summary title="{e(t["more"])}" aria-label="{e(t["more"])}"></summary>'
                 f'<small class="benchmark-fraction">{e(detail)}</small></details>') if detail else ""
        cells = ""
        for m in metrics:
            value = row["values"].get(m["key"])
            if value is None:
                text = "–"
            else:
                text = f"{value:.1f}%"
                if value == best[m["key"]]:
                    text = f'<span class="benchmark-best">{text}<span class="benchmark-sr-only"> ({e(t["best"])})</span></span>'
            cells += f'<td class="num"><strong class="benchmark-score">{text}</strong></td>'
        ours = ' class="ours"' if row["heocr"] else ""
        body.append(f'<tr{ours}><th scope="row"><bdi>{e(row["system_" + lang])}</bdi>{about}</th>{cells}</tr>')
    wide = " benchmark-table-wide" if len(metrics) > 3 else ""
    preset = f'<p class="note"><strong>{e(t["preset"])}</strong> <bdi>{e(table["preset_" + lang])}</bdi></p>\n' if table.get("preset_" + lang) else ""
    return (f'<section data-table="{e(ident)}" hidden>\n<h2>{e(table["title_" + lang])}</h2>\n<p class="note">{e(table["set_" + lang])}</p>\n'
            f'<div class="benchmark-table{wide}"><div class="tablewrap"><table><caption class="benchmark-sr-only">{e(table["title_" + lang])}</caption>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div></div>\n'
            f'<p class="note">* {e(t["main"])}</p>\n{preset}</section>\n')


def build(lang: str, data: dict) -> str:
    t = STR[lang]
    picks = [sentence.pick(name, t["labels"][name], [(v, t[name][v]) for v in values], DEFAULT[name]) for name, values in AXES]
    if lang == "he":                                  # "מ" is a prefix: it stays glued to the document word
        words = f'אני רוצה לחלץ טקסט <span class="glue">מ{picks[0]}</span> ' + " ".join(picks[1:])
    else:
        words = f'I want to extract text from {picks[0]} in {picks[1]} that are {picks[2]} {picks[3]}'
    cases = {k: {"table": c["table"], "exact": c["exact"], "why": c.get("why_" + lang)} for k, c in data["cases"].items()}
    main = (
        f'<div class="stage">\n<h1 class="sentence">{words}</h1>\n</div>\n<div class="tool-result">\n'
        f'<p class="warn" id="none" hidden>{e(t["none"])}</p>\n<p class="note" id="why" hidden></p>\n<p class="note" id="near" hidden><strong>{e(t["near"])}</strong></p>\n'
        + "".join(render_table(lang, i, table) for i, table in data["tables"].items())
        + f'<noscript><p class="warn">{e(t["noscript"])}</p></noscript>\n<p><a href="benchmarks.html">{e(t["all"])}</a></p>\n</div>\n'
        + sentence.data_block("tool-data", cases)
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

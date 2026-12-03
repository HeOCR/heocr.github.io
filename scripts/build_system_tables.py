"""Preview of the modern-print benchmark tables with heocr shown as a system (lead's proposal of 2 Dec 2026, not yet confirmed).

One data file, `benchmarks/system-tables.json`, holds everything that may change: the systems and their parts, the benchmarks, the
capture types, the dedicated-mode rows, the recognizers, and the cells (value, number of evaluations, interval). Every cell is a
placeholder (null, shown as "–") until the release run fills it. Wording is in STR below, one language per page, Hebrew and English.

  python3 scripts/build_system_tables.py           # writes benchmarks-systems-preview.html and en/benchmarks-systems-preview.html
  python3 scripts/build_system_tables.py --check   # fails if a written page differs from the data file and this script

Layout, per benchmark: a main table (one row per system on its own defaults, one column per capture type; each row's parts and each
cell's number of evaluations and interval sit behind the small grey icon); under it, only where the data names one, rows for a dedicated
mode a user can choose by document type; and, once at the end and only once it has figures, one collapsed table for the recognizers alone."""
from __future__ import annotations

import argparse
import json
import sys
from html import escape as e
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main_sets  # noqa: E402
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "system-tables.json"
OUTPUT = {"he": "benchmarks.html", "en": "en/benchmarks.html"}
MODELS_PAGE = "benchmarks-models.html"       # the older per-model tables, written by build_benchmarks.py
# The ids of the old per-model page. benchmarks.html used to be that page: a link with one of these ids as its #fragment still works,
# because the small script on the new page sends it to the same id on benchmarks-models.html.
OLD_ANCHORS = (["unified", "open", "p-mod-open", "p-mod-open-filtered-pooled", "p-mod-open-alternatives", "p-mod-open-filtered", "p-mod-open-filtered-scanner", "p-mod-open-filtered-phone", "p-mod-open-filtered-issuer-render", "p-mod-open-filtered-archive", "p-mod-open-all", "p-mod-open-all-pooled", "p-mod-open-all-scanner", "p-mod-open-all-phone", "p-mod-open-all-issuer-render", "p-mod-open-all-archive", "p-hist-open", "p-hist-open-scores-filtered-pooled", "p-hist-open-scores-alternatives", "p-hist-open-scores-all-pooled", "pby-h-open", "pby-h-open-scores-pooled", "pby-h-open-scores-pooled-earlier-models", "pby-h-open-scores-pooled-earlier", "pby-h-v0-history", "pby-h-v0", "pby-h-v0-scores-pooled", "pby-h-v0-scores-pooled-earlier-models", "pby-h-v0-scores-pooled-earlier", "pby-h-pointed", "pby-h-pointed-scores-pooled", "pby-h-pointed-scores-pooled-earlier-models", "pby-h-pointed-scores-pooled-earlier", "closed"])
PLACEHOLDER = "–"
PARTS = ("detector", "updown", "recognizer", "order", "tables")

STR = {
    "en": {
        "title": "Benchmarks: heocr as a system",
        "lede": "In the first four sets our row is heocr on its defaults, the way a user would run it. In the other sets our row is one of our reading models, marked “model alone”.",
        "preview": "Preview of the table layout. Every figure is a placeholder (–) until the release run; nothing is measured yet.",
        "reading": "Open the small ⓘ beside a row name to see what is in the system, and beside a figure to see what stands behind it: evaluations and interval where we have them.",
        "families": "Each set shows our row and the best of each other family; the button under a table shows everything measured on the set. Rows are in the order of the result.",
        "system": "System",
        "parts": "What is in this system", "cell_more": "Evaluations and interval",
        "evaluations": "Evaluations on this set", "interval": "Interval", "interval_plain": "Plain interval",
        "interval_adjusted": "Adjusted interval (for up to {of} evaluations)",
        "part": {"detector": "Finding the text", "updown": "Which way up", "recognizer": "Reading model", "order": "Order of the text", "tables": "Tables"},
        "modes": "A dedicated mode, chosen by document type and fixed before testing", "example": "layout example",
        "recognizers": "Reading models alone (for researchers)", "recognizers_note": "The reading model of each system on its own, without the rest of the system.",
        "recognizer": "Reading model", "toc_recognizers": "Reading models alone",
        "models_title": "Older per-model tables", "models_text": "The earlier tables, one row per model and per set, are still here.", "models_link": "Open the per-model tables",
        "caption": "{name}",
    },
    "he": {
        "title": "מדדי ביצועים: heocr כמערכת",
        "lede": "בארבע הקבוצות הראשונות השורה שלנו היא heocr על ברירות המחדל שלה, כפי שמשתמש היה מפעיל אותה. בשאר הקבוצות השורה שלנו היא אחד ממודלי הקריאה שלנו, ומסומנת „מודל בלבד”.",
        "preview": "תצוגה מקדימה של פריסת הטבלאות. כל נתון הוא מקום שמור (–) עד לריצת השחרור; עדיין לא נמדד דבר.",
        "reading": "ליד שם השורה אפשר לפתוח את ⓘ הקטן כדי לראות מה במערכת, וליד נתון כדי לראות על מה הוא מבוסס: מספר ההערכות והמרווח, היכן שיש.",
        "families": "בכל קבוצה מוצגים השורה שלנו והטוב ביותר מכל משפחה אחרת; הכפתור שמתחת לטבלה מציג את כל מה שנמדד על הקבוצה. השורות מסודרות לפי התוצאה.",
        "system": "מערכת",
        "parts": "מה במערכת", "cell_more": "הערכות ומרווח",
        "evaluations": "הערכות על הקבוצה", "interval": "מרווח", "interval_plain": "מרווח רגיל",
        "interval_adjusted": "מרווח מותאם (עד {of} הערכות)",
        "part": {"detector": "איתור הטקסט", "updown": "איזה צד למעלה", "recognizer": "מודל הקריאה", "order": "סדר הטקסט", "tables": "טבלאות"},
        "modes": "מצב ייעודי, נבחר לפי סוג המסמך ונקבע לפני הבדיקה", "example": "דוגמת פריסה",
        "recognizers": "מודלי הקריאה לבדם (לחוקרים)", "recognizers_note": "מודל הקריאה של כל מערכת לבדו, בלי יתר המערכת.",
        "recognizer": "מודל הקריאה", "toc_recognizers": "מודלי הקריאה לבדם",
        "models_title": "הטבלאות הקודמות לפי מודל", "models_text": "הטבלאות הקודמות, שורה לכל מודל ולכל קבוצה, עדיין כאן.", "models_link": "לטבלאות לפי מודל",
        "caption": "{name}",
    },
}


class DataError(ValueError):
    pass


def load(path: Path = DATA) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "heocr.system_tables.v1":
        raise DataError("not a system tables file")
    for key, cell in data.get("cells", {}).items():         # no figure typed by hand: a value needs the file it was read from
        source = cell.get("source") or {}
        if cell.get("value") is not None and not (source.get("path") and len(source.get("sha256", "")) == 64 and source.get("pointers")):
            raise DataError(f"cell {key} has a value but no source (fill_system_tables.py is the only writer)")
    ids = [s["id"] for s in data["systems"]]
    if len(ids) != len(set(ids)):
        raise DataError("duplicate system id")
    return data


def rich(text: str) -> str:
    """Escape, then turn {{Latin name}} into a left-to-right isolate, so a Latin name keeps its place inside Hebrew text."""
    return "".join(f'<bdi dir="ltr">{e(part)}</bdi>' if i % 2 else e(part) for i, part in enumerate(_split(text)))


def _split(text: str) -> list[str]:
    out, rest = [], text
    while "{{" in rest:
        before, _, after = rest.partition("{{")
        inner, _, rest = after.partition("}}")
        out += [before, inner]
    return out + [rest]


def cell_key(benchmark: str, row: str, capture: str) -> str:
    return f"{benchmark}|{row}|{capture}"


def figure(cell: dict | None) -> str:
    value = (cell or {}).get("value")
    return PLACEHOLDER if value is None else f"{value:.1f}%"


def detail(t: dict, cell: dict | None) -> str:
    cell = cell or {}
    n, interval = cell.get("evaluations"), cell.get("interval")
    interval_text = PLACEHOLDER if not interval else f"{interval[0]:.1f}–{interval[1]:.1f}%"
    adjusted = cell.get("adjusted_interval")
    extra = ""
    if adjusted:                                  # shown only where the scorer's file has one; the plain one is then named as plain
        label = t["interval_adjusted"].format(of=cell.get("adjusted_of", "–"))
        extra = f'<br>{e(label)}: {adjusted[0]:.1f}–{adjusted[1]:.1f}%'
    return (f'<small class="benchmark-fraction">{e(t["evaluations"])}: {PLACEHOLDER if n is None else n}<br>'
            f'{e(t["interval_plain"] if adjusted else t["interval"])}: {interval_text}{extra}</small>')


def parts_detail(t: dict, lang: str, parts: dict, note: dict | None = None) -> str:
    def value(p):
        v = parts.get(p)
        return PLACEHOLDER if not v else (v[lang] if isinstance(v, dict) else v)
    items = "".join(f'<li>{e(t["part"][p])}: {rich(value(p))}</li>' for p in PARTS)
    extra = f'<li class="system-note">{rich(note[lang])}</li>' if note else ""
    return f'<small class="benchmark-fraction"><strong>{e(t["parts"])}</strong><ul class="system-parts">{items}{extra}</ul></small>'


def more(label: str, inner: str) -> str:
    return f'<details class="cell-more"><summary title="{e(label)}" aria-label="{e(label)}"></summary>{inner}</details>'


def row_html(t, lang, data, bench, row_id, name, parts, *, tag="", row_class="", note=None):
    benchmark = bench["id"]
    cells = "".join(
        f'<td class="num"><strong class="benchmark-score">{figure(data["cells"].get(cell_key(benchmark, row_id, c)))}</strong>'
        f'{more(t["cell_more"], detail(t, data["cells"].get(cell_key(benchmark, row_id, c))))}</td>'
        for c in (col["id"] for col in bench["columns"]))
    label = f'{rich(name[lang])}{more(t["parts"], parts_detail(t, lang, parts, note)) if parts is not None else ""}{tag}'
    return f'<tr{f" class={chr(34)}{row_class}{chr(34)}" if row_class else ""}><th scope="row">{label}</th>{cells}</tr>'


def head_row(t, lang, bench, first=None):
    return (f'<tr><th scope="col">{e(first or t["system"])}</th>'
            + "".join(f'<th scope="col">{e(c["label"][lang])}</th>' for c in bench["columns"]) + "</tr>")


def table(t, table_id, caption, head, rows):
    return (f'<div id="{table_id}" class="benchmark-table"><div class="tablewrap"><table>'
            f'<caption class="benchmark-sr-only">{e(caption)}</caption><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div></div>\n')


def view_notes(lang, data, bench_id, system):
    """A row's notes in view on a set. Every count in them is a filled cell read from a file; none is typed here."""
    out = []
    for note in system.get("view_notes", []):
        if note["set"] != bench_id:
            continue
        counts = {}
        for name in note["values"]:
            value = data["cells"].get(cell_key(bench_id, system["id"], "n:" + name), {}).get("value")
            if value is None:
                raise DataError(f"{bench_id} {system['id']}: the note's count {name} is not filled")
            counts[name] = int(value)
        for name, expected in note.get("expect", {}).items():           # a sentence that says "one" holds only while it is one
            if counts[name] != expected:
                raise DataError(f"{bench_id} {system['id']}: the note says {expected} {name}, the file says {counts[name]}")
        out.append(f'<span class="row-note">{rich(note[lang].format(**counts))}</span>')
    return out


def system_rows(t, lang, data, bench):
    """One dict per system for the set's table; a system with no figure on the set has no row (once the set has any)."""
    rows = []
    for s in data["systems"]:
        columns = [c["id"] for c in bench["columns"]]
        has = any(data["cells"].get(cell_key(bench["id"], s["id"], c), {}).get("value") is not None for c in columns)
        rank = data["cells"].get(cell_key(bench["id"], s["id"], bench.get("rank_column", columns[0])), {}).get("value")
        about = (f'<small class="benchmark-fraction">{rich(s["about"][lang])}</small>' if s.get("about")      # a service: its settings
                 else parts_detail(t, lang, s["parts"], s.get("note")))
        rows.append({"id": s["id"], "name": rich(s["name"][lang]), "ours": s["id"] == "heocr", "family": s.get("family"),
                     "paid": bool(s.get("paid")), "partial": s["id"] in bench.get("partial", {}), "rank": rank, "has": has,
                     "about": about, "about_label": main_sets.TEXT[lang]["about"] if s.get("about") else t["parts"],
                     "visible": ([e(main_sets.TEXT[lang]["partial"].format(n=bench["partial"][s["id"]]))]
                                 if s["id"] in bench.get("partial", {}) else []) + (view_notes(lang, data, bench["id"], s) if has else [])})
    return [r for r in rows if r["has"]] if any(r["has"] for r in rows) else rows


def leaders_differ(data, bench, rows):
    """True when a set shows two error measures (``measures``) and they put different systems first."""
    leaders = set()
    for column in bench.get("measures", []):
        figures = [(data["cells"].get(cell_key(bench["id"], row["id"], column), {}).get("value"), row["id"]) for row in rows]
        figures = [(value, row_id) for value, row_id in figures if value is not None]
        if figures:
            leaders.add(min(figures)[1])
    return len(leaders) > 1


def set_lines(lang, data, bench, rows):
    """The lines a set carries around its table: (above, below)."""
    text = main_sets.TEXT[lang]
    above = f'<p class="note set-statement">{e(text["disagree"])}</p>' if leaders_differ(data, bench, rows) else ""
    below = f'<p class="note">{e(text["o_note_last"])}</p>' if bench.get("measures") and above else ""
    if any(row["family"] == "claude" and row["has"] for row in rows):           # a Claude model is compared here: say who scored
        below += f'<p class="note">{e(text["scored_by"])}</p>'
    return above, below


def benchmark_section(t, lang, data, bench, families=()):
    def cell(row, column):
        found = data["cells"].get(cell_key(bench["id"], row["id"], column["id"]))
        return (f'<td class="num"><strong class="benchmark-score">{figure(found)}</strong>'
                f'{more(t["cell_more"], detail(t, found))}</td>')

    rows = system_rows(t, lang, data, bench)
    above, below = set_lines(lang, data, bench, rows)
    main = above + main_sets.render_table(lang, f'{bench["id"]}-systems', t["caption"].format(name=bench["title"][lang]),
                                  [e(t["system"]), *[e(c["label"][lang]) for c in bench["columns"]]],
                                  rows, bench["columns"], cell,
                                  higher=bool(bench.get("higher_is_better")), families=families) + below
    mode_rows = []
    for mode in bench.get("modes", []):
        tag = f'<small class="benchmark-flag-tag">{e(t["example"])}</small>' if mode.get("preview_example") else ""
        mode_rows.append(row_html(t, lang, data, bench, mode["id"], mode["name"], mode["parts"], tag=tag, row_class="ours"))
    modes = (f'<p class="benchmark-table-caption">{e(t["modes"])}</p>'
             + table(t, f'{bench["id"]}-modes', t["modes"], head_row(t, lang, bench), mode_rows)) if mode_rows else ""
    return (f'<section id="{bench["id"]}" class="wrap domain"><h2>{e(bench["title"][lang])} <small class="set-code">{e(bench["code"])}</small></h2>'
            f'<p class="note">{e(bench["line"][lang])}</p>{main}{modes}</section>\n')


def has_recognizer_figures(data) -> bool:
    """The reading-models-alone table is left out until some figure for it exists (lead, 2026-12-03): no empty table."""
    return any("|rec:" in key and cell.get("value") is not None for key, cell in data.get("cells", {}).items())


def recognizers_section(t, lang, data):
    if not has_recognizer_figures(data):
        return ""
    inner = []
    for bench in data["benchmarks"]:
        rows = [row_html(t, lang, data, bench, "rec:" + r["id"], r["name"], None) for r in data["recognizers"]]
        inner.append(f'<h3>{e(bench["title"][lang])} <small class="set-code">{e(bench["code"])}</small></h3>'
                     + table(t, f'{bench["id"]}-recognizers', t["caption"].format(name=bench["title"][lang]),
                             head_row(t, lang, bench, t["recognizer"]), rows))
    body = f'<p class="note">{e(t["recognizers_note"])}</p>{"".join(inner)}'
    return (f'<section id="recognizers" class="wrap domain"><details class="method benchmark-details"><summary>{e(t["recognizers"])}</summary>'
            f'<div class="benchmark-details-body">{body}</div></details></section>\n')


def models_section(t):
    return (f'<section id="models" class="wrap domain"><h2>{e(t["models_title"])}</h2><p>{e(t["models_text"])} '
            f'<a href="{MODELS_PAGE}">{e(t["models_link"])}</a></p></section>\n')


def redirect_script(lang):
    """Old links like benchmarks.html#p-mod-open: send a known old id to the same id on the per-model page."""
    return ("<script>(function(){var h=location.hash.slice(1),o=" + json.dumps(list(OLD_ANCHORS)) +
            ";if(h&&o.indexOf(h)>-1&&!document.getElementById(h)){location.replace(\"" + MODELS_PAGE + "#\"+h)}})();</script>\n")


def page(lang: str, data: dict, config: dict | None = None, scores: dict | None = None) -> str:
    t = STR[lang]
    config = main_sets.load_config() if config is None else config
    scores = main_sets.load_scores() if scores is None else scores
    benches = {b["id"]: b for b in data["benchmarks"]}
    toc, sections = [], []
    for set_id in config["order"]:
        if set_id in benches:
            bench = benches[set_id]
            toc.append((set_id, e(bench["title"][lang]), e(bench["code"])))
            sections.append(benchmark_section(t, lang, data, bench, config["families"]))
        else:
            title, code = main_sets.set_title(lang, config, set_id)
            toc.append((set_id, e(title), e(code)))
            sections.append(main_sets.model_section(lang, config, scores, set_id))
    if has_recognizer_figures(data):
        toc.append(("recognizers", e(t["toc_recognizers"]), None))
    return "".join([
        shell.head(lang, e(t["title"]), e(t["lede"]), "bench"), shell.header(lang, "bench"),
        '<main id="main" class="bench benchmark-page">\n',
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p><p>{e(t["families"])}</p><p>{e(t["reading"])}</p>'
                        + ("" if data.get("status") == "measured" else f'<p class="note">{e(t["preview"])}</p>')),
        shell.toc(lang, toc),
        "".join(sections),
        recognizers_section(t, lang, data), models_section(t),
        "</main>\n", redirect_script(lang), shell.footer(['<p><a href="./">HeOCR</a></p>'], lang), shell.tail(lang),
    ])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    data, stale = load(args.data), []
    for lang in shell.LANGS:
        path, text = args.root / OUTPUT[lang], page(lang, data)
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(OUTPUT[lang])
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    if stale:
        parser.error("out of date: " + ", ".join(stale) + ". Run python3 scripts/build_system_tables.py.")


if __name__ == "__main__":
    main()

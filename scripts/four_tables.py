"""The main benchmarks page as four sections (approved by Shay, 2026-12-03): modern documents, real reports, old books, literature.

Section 1 puts PH1, PS-v1 and P-mod-open in one table under two controls: which documents, and what is measured. Its combined
figure (every printed page counted once) comes from scorer's file in benchmarks/modern-documents.json and is never computed here;
until it is there, the combined cells say they are in preparation. The single-set choices show the figures already published.
Every view is in the page: without JavaScript the controls still switch them (CSS), and where CSS :has is missing all views show.
"""
from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path

import build_system_tables as tables
import main_sets
import reader_access
import shell

ROOT = Path(__file__).resolve().parents[1]
COMBINED = ROOT / "benchmarks" / "modern-documents.json"
e = tables.e

DOCS = ("all", "office", "official", "hard")
MEASURES = ("P", "O")
COLUMNS = {"all": ("all", "photo", "scan"), "office": ("all", "photo", "scan"),
           "official": ("all", "photo", "scan", "digital"), "hard": ("all", "flat", "angle", "crumpled", "lowlight")}
SET_OF = {"office": "ph1", "official": "p-mod-open", "hard": "psv1"}
# one system's key (also the key in scorer's combined file) -> its id on PH1 / PS-v1 and its lane on P-mod-open
SYSTEMS = {
    "heocr-0.4.0": ("heocr", "heocr-0.4.0"), "rivok-full": ("rivok_tesseract", "rivok-full"),
    "rivok-lite": ("rivok_tesseract_lite", "rivok-lite"), "rivok-paddle": ("rivok_paddle", "rivok-paddle-native"),
    "tessdata-best": ("stock_tesseract", "best"), "tessdata-fast": ("tesseract_fast", "fast"),
    "claude-haiku-5-5": ("claude_haiku", "claude-haiku-5-5"), "gemini-3-8-flash": ("gemini_flash", "gemini-3-8-flash"),
    "google-vision": ("google_vision", "google-vision"), "google-docai": ("google_docai", "google-docai"),
}
PH1_COLUMN = {("all", "P"): "all", ("all", "O"): "all_o", ("photo", "P"): "phone", ("scan", "P"): "scanner"}
PSV1_COLUMN = {"all": "all", "flat": "flat", "angle": "angle", "crumpled": "crumpled", "lowlight": "lowlight"}
PMOD_CAPTURE = {"photo": ("phone-a", "phone-b"), "scan": ("scanner",), "digital": ("issuer-render",)}

TEXT = {
    "en": {
        "lede": "Four kinds of documents. In each table heocr's row is marked by colour, every other family shows its best, and a button shows everything tested. The best figure in each column is marked.",
        "modern": "Modern documents", "reports": "Real reports", "old": "Old books", "literature": "Literature",
        "docs": "Documents", "measure": "What is measured",
        "choice_all": "All", "choice_office": "Office documents (PH1)", "choice_official": "Official publications (P-mod-open)", "choice_hard": "Photos in hard conditions (PS-v1)",
        "measure_P": "Full reading, order included", "measure_O": "Letters only, no order",
        "col_all": "All", "col_photo": "Photographed", "col_scan": "Scanned", "col_digital": "Digital", "col_flat": "Flat", "col_angle": "Angle", "col_crumpled": "Crumpled", "col_lowlight": "Dark",
        "count": "{pages} printed pages, {images} images.",
        "combined": "In the combined figure every printed page counts once, however often it was photographed.",
        "after": "The combined figure was set after the results were known.",
        "pending": "in preparation", "not_measured": "not tested",
        "show": "Show everything tested", "hide": "Show the best of each family",
        "o_note": "In this measure the reference lines are first put in the order the reader read them, and spaces are ignored: line order and word spacing don't count.",
        "office_prefix": "Office documents: ", "lower": "Character error rate, lower is better.",
        "unpointed": "Unpointed", "pointed": "Pointed", "model_alone": "HeOCR, model alone",
        "columns_models": "Unpointed: the literature model · Pointed: the pointed model",
        "literature_line": "Page character error rate (CER), lower is better; the pointed column keeps vowel points.",
        "toc": "On this page",
        "refs": "Had a part in building some of the reference texts.", "best": "Best in this column",
        "ours_old": "heocr, old print named", "ours_lit": "heocr, kind of print named",
        "ours_old_about": "heocr as a system, with old print named by the user. Its figures on this set are in preparation.",
        "ours_lit_about": "heocr as a system, with the kind of print named by the user: unpointed literature for one column, pointed for the other. Its figures on these sets are in preparation.",
    },
    "he": {
        "lede": "ארבעה סוגי מסמכים. בכל טבלה השורה של heocr מסומנת בצבע, מכל משפחה אחרת מוצגת הטובה ביותר, וכפתור מציג את כל מה שנבדק. הנתון הטוב ביותר בכל עמודה מסומן.",
        "modern": "מסמכים מודרניים", "reports": "דוחות אמיתיים", "old": "ספרים ישנים", "literature": "ספרות",
        "docs": "מסמכים", "measure": "מה נמדד",
        "choice_all": "הכול", "choice_office": "מסמכי משרד (PH1)", "choice_official": "פרסומים רשמיים (P-mod-open)", "choice_hard": "צילום בתנאים קשים (PS-v1)",
        "measure_P": "קריאה מלאה, כולל סדר", "measure_O": "אותיות בלבד, בלי סדר",
        "col_all": "הכול", "col_photo": "צילום", "col_scan": "סריקה", "col_digital": "דיגיטלי", "col_flat": "שטוח", "col_angle": "בזווית", "col_crumpled": "מקומט", "col_lowlight": "חשוך",
        "count": "{pages} עמודים מודפסים, {images} תמונות.",
        "combined": "במדד המשוקלל כל עמוד מודפס נספר פעם אחת, לא משנה כמה פעמים צולם.",
        "after": "המדד המשוקלל נקבע אחרי שהתוצאות כבר היו ידועות.",
        "pending": "בהכנה", "not_measured": "לא נמדד",
        "show": "הצגת כל מה שנבדק", "hide": "הצגת הטוב ביותר מכל משפחה",
        "o_note": "במדד הזה שורות הייחוס מסודרות תחילה לפי הסדר שבו המנוע קרא אותן, והרווחים לא נספרים: סדר השורות והרווחים בין המילים לא משפיעים.",
        "office_prefix": "מסמכי משרד: ", "lower": "שיעור שגיאות תווים, נמוך עדיף.",
        "unpointed": "ללא ניקוד", "pointed": "מנוקד", "model_alone": "HeOCR, מודל בלבד",
        "columns_models": "ללא ניקוד: מודל הספרות · מנוקד: המודל המנוקד",
        "literature_line": "שגיאת תווים בעמוד (CER), נמוך עדיף; בעמודת המנוקד הניקוד נספר.",
        "toc": "בעמוד הזה",
        "refs": "היה לו חלק בבניית חלק מטקסטי הייחוס.", "best": "הטוב ביותר בעמודה",
        "ours_old": "heocr, בציון דפוס ישן", "ours_lit": "heocr, בציון סוג הדפוס",
        "ours_old_about": "heocr כמערכת, כשהמשתמש מציין שזה דפוס ישן. הנתונים שלו על הקבוצה הזו בהכנה.",
        "ours_lit_about": "heocr כמערכת, כשהמשתמש מציין את סוג הדפוס: ספרות ללא ניקוד לעמודה אחת, ומנוקדת לאחרת. הנתונים שלו על הקבוצות האלה בהכנה.",
    },
}
# where an old link to one set should land: its section, and for section 1 the choice that shows the set
LEGACY = {"ph1": ("modern", "office"), "psv1": ("modern", "hard"), "p-mod-open": ("modern", "official"), "ucw": ("reports", None),
          "p-hist-open": ("old-books", None), "pby-h-open": ("literature", None), "pby-h-pointed": ("literature", None)}


def load_combined(path: Path = COMBINED) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "heocr.benchmark.modern_documents.v1":
        raise tables.DataError("not a modern documents file")
    for docs, view in data.get("views", {}).items():
        for column, systems in view.get("columns", {}).items():
            for system, measures in systems.items():
                for measure, figure in measures.items():
                    if "ratio" in figure and not len((data.get("source") or {}).get("sha256", "")) == 64:
                        raise tables.DataError(f"{docs}/{column}/{system}/{measure}: a figure without the file it came from")
    return data


def _from_cell(cell):
    return None if not cell or cell.get("value") is None else {"value": Fraction(str(cell["value"])) / 100, "detail": cell}


def _from_counts(edits, chars):
    return None if not chars else {"value": Fraction(edits, chars), "fraction": f"{edits:,} / {chars:,}"}


def published(docs, column, system, measure, data, config, scores):
    """The figure already published for a single set, or None (then the cell is in preparation)."""
    sys_id, lane = SYSTEMS[system]
    if docs == "office":
        name = PH1_COLUMN.get((column, measure))
        return _from_cell(data["cells"].get(tables.cell_key("ph1", sys_id, name))) if name else None
    if docs == "hard":
        return _from_cell(data["cells"].get(tables.cell_key("psv1", sys_id, column))) if measure == "P" else None
    if docs == "official":
        if column == "all":
            return _from_cell(config["cells"].get(f"p-mod-open|{lane}|{measure}"))
        old = config["sets"]["p-mod-open"]["lanes"].get(lane, {}).get("old")
        return old_capture(scores, old, column) if old and measure == "P" else None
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


def figure_of(docs, column, system, measure, data, config, scores, combined):
    """scorer's combined file first; for a single set, else the published figure; else its status."""
    given = combined.get("views", {}).get(docs, {}).get("columns", {}).get(column, {}).get(system, {}).get(measure)
    if given:
        if "ratio" in given:
            cell = {"evaluations": combined.get("n_evaluations"), "interval": [100 * x for x in given["ci95"]] if "ci95" in given else None}
            if "adjusted_ci95" in given:
                cell.update(adjusted_interval=[100 * x for x in given["adjusted_ci95"]], adjusted_of=combined.get("n_evaluations"))
            return {"value": Fraction(str(given["ratio"])), "detail": cell}
        return {"status": given["status"]}
    found = published(docs, column, system, measure, data, config, scores) if docs != "all" else None
    return found or {"status": "pending"}


def system_label(lang, data, config, system):
    sys_id, _ = SYSTEMS[system]
    entry = {s["id"]: s for s in data["systems"]}[sys_id]
    about = (f'<small class="benchmark-fraction">{tables.rich(entry["about"][lang])}</small>' if entry.get("about")
             else tables.parts_detail(tables.STR[lang], lang, entry["parts"], entry.get("note")))
    return entry, {"id": system, "name": tables.rich(entry["name"][lang]), "ours": system == "heocr-0.4.0", "family": entry.get("family"),
                   "paid": bool(entry.get("paid")), "partial": False, "about": about,
                   "about_label": main_sets.TEXT[lang]["about"] if entry.get("about") else tables.STR[lang]["parts"]}


def star_notes(lang, docs, data, system, entry):
    """A row's notes in this choice. Closed, the table shows only an asterisk beside the name; opened, the notes under the row."""
    t, out = TEXT[lang], []
    if docs in ("office", "all"):
        for note in tables.view_notes(lang, data, "ph1", entry):
            out.append(note if docs == "office" else note.replace('<span class="row-note">', f'<span class="row-note">{e(t["office_prefix"])}'))
    if docs in ("official", "all") and system == "gemini-3-8-flash":
        out.append(f'<span class="row-note">{e(t["refs"])}</span>')
    return out


def extra_pmod_rows(lang, config, scores):
    """Readers measured only on P-mod-open that are not an older version of something shown and not ours: rows of the section's
    "all" and "official" choices."""
    set_config = config["sets"]["p-mod-open"]
    older = main_sets.pmod_rows(config, lang, scores, set_config)
    taken = {spec.get("old") for spec in set_config["lanes"].values()}
    superseded = set(set_config.get("earlier", {}))                      # an earlier run of a reader that has a newer one
    return [{**row, "ours": False} for row in older if row["id"] not in taken | superseded and not row["heocr"]]


def mark_best(rows, columns, *, higher=False):
    """Per column, the rows holding the best figure (ties all), whoever they are."""
    for column in columns:
        values = [row["figures"][column]["value"] for row in rows if "value" in row["figures"].get(column, {})]
        best = (max if higher else min)(values) if values else None
        for row in rows:
            figure = row["figures"].get(column, {})
            if "value" in figure:
                row.setdefault("best", {})[column] = figure["value"] == best
    return rows


def score(lang, text, best):
    if best:
        return f'<span class="benchmark-best">{text}<span class="benchmark-sr-only"> ({e(TEXT[lang]["best"])})</span></span>'
    return text


def cell_html(lang, row, column):
    t = TEXT[lang]
    figure = row["figures"][column]
    if "status" in figure:
        return f'<td class="num"><span class="pending">{e(t[figure["status"]])}</span></td>'
    extra = ""
    if figure.get("detail"):
        extra = tables.more(tables.STR[lang]["cell_more"], tables.detail(tables.STR[lang], figure["detail"]))
    elif figure.get("fraction"):
        extra = tables.more(main_sets.rel.T[lang]["cell_detail"], f'<small class="benchmark-fraction">{figure["fraction"]}</small>')
    value = f'{float(100 * figure["value"]):.1f}%'
    return f'<td class="num"><strong class="benchmark-score">{score(lang, value, row.get("best", {}).get(column))}</strong>{extra}</td>'


def modern_rows(lang, docs, measure, data, config, scores, combined):
    columns = COLUMNS[docs]
    rows = []
    for system in SYSTEMS:
        entry, row = system_label(lang, data, config, system)
        row["figures"] = {c: figure_of(docs, c, system, measure, data, config, scores, combined) for c in columns}
        row["rank"] = row["figures"]["all"].get("value")
        row["choice_rank"] = figure_of(docs, "all", system, "P", data, config, scores, combined).get("value")   # chosen on the main measure
        row["visible"], row["notes"] = [], star_notes(lang, docs, data, system, entry)
        rows.append(row)
    for old in extra_pmod_rows(lang, config, scores):
        if docs not in ("official", "all"):
            continue
        figures = {}
        for column in columns:
            found = None
            if docs == "official" and measure == "P":
                found = ({"value": old["values"]["cer"]} if column == "all" else old_capture(scores, old["id"], column))
            figures[column] = found or {"status": "pending" if docs == "official" else "not_measured"}
        rows.append({**old, "figures": figures, "rank": figures["all"].get("value"),
                     "choice_rank": old["values"]["cer"] if docs == "official" else None, "notes": []})
    return mark_best(rows, columns)


def leaders_line(lang, docs, data, config, combined, scores):
    """The sentence for a choice whose two measures put different readers first."""
    leaders = set()
    for measure in MEASURES:
        found = [(figure_of(docs, "all", s, measure, data, config, scores, combined).get("value"), s) for s in SYSTEMS]
        found = [pair for pair in found if pair[0] is not None]
        if found:
            leaders.add(min(found)[1])
    return f'<p class="note set-statement">{e(main_sets.TEXT[lang]["disagree"])}</p>' if len(leaders) > 1 else ""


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


def render(lang, table_id, caption, columns, labels, rows, cell, families, higher=False):
    t = TEXT[lang]
    return main_sets.render_table(lang, table_id, caption, [e(main_sets.TEXT[lang]["system"]), *labels], rows, columns, cell,
                                  families=families, higher=higher, labels=(t["show"], t["hide"]))


def heading(lang, key, codes):
    return f'<h2>{e(TEXT[lang][key])} <small class="set-code">{e(codes)}</small></h2>'


def anchors(section):
    return "".join(f'<span class="legacy-anchor" id="{old}"></span>' for old, (target, _) in LEGACY.items() if target == section)


def modern_section(lang, data, config, scores, combined):
    t, shared = TEXT[lang], main_sets.TEXT[lang]
    number = counts(data, scores, combined)
    views = []
    for docs in DOCS:
        columns = COLUMNS[docs]
        for measure in MEASURES:
            rows = modern_rows(lang, docs, measure, data, config, scores, combined)
            above = f'<p class="note view-count">{e(t["count"].format(pages=number[docs][0], images=number[docs][1]))}</p>'
            above += f'<p class="view-title">{e(t["choice_" + docs])} · {e(t["measure_" + measure])}</p>'
            above += leaders_line(lang, docs, data, config, combined, scores)
            table = render(lang, f"modern-{docs}-{measure}", f'{t["choice_" + docs]} · {t["measure_" + measure]}', columns,
                           [e(t["col_" + c]) for c in columns], rows, lambda row, c: cell_html(lang, row, c), config["families"])
            below = ""
            if measure == "O":
                below += f'<p class="note">{e(t["o_note"])}</p>'
            if docs == "all":
                below += f'<p class="note">{e(t["combined"])} {e(t["after"])}</p>'
            if docs in ("office", "official", "all"):                                       # a Claude model is compared there
                below += f'<p class="note">{e(shared["scored_by"])}</p>'
            views.append(f'<div class="view" data-docs="{docs}" data-measure="{measure}">{above}{table}{below}</div>')
    controls = ('<div class="controls">'
                + choice_inputs("docs", t["docs"], [(d, t["choice_" + d]) for d in DOCS], "all")
                + choice_inputs("measure", t["measure"], [(m, t["measure_" + m]) for m in MEASURES], "P") + "</div>")
    return (f'<section id="modern" class="wrap domain">{anchors("modern")}{heading(lang, "modern", "PH1 · PS-v1 · P-mod-open v0")}'
            f'<p class="note">{e(t["lower"])}</p>{controls}{"".join(views)}</section>\n')


def reports_section(lang, data, config):
    bench = {b["id"]: b for b in data["benchmarks"]}["ucw"]
    s, columns = tables.STR[lang], [c["id"] for c in bench["columns"]]
    rows = tables.system_rows(s, lang, data, bench)
    for row in rows:
        found = {c: data["cells"].get(tables.cell_key("ucw", row["id"], c)) for c in columns}
        row["figures"] = {c: {"value": Fraction(str(f["value"])) / 100, "detail": f} for c, f in found.items() if f and f.get("value") is not None}
        for column in columns:
            row["figures"].setdefault(column, {"status": "pending"})
        row["notes"] = []
    mark_best(rows, columns, higher=True)
    table = render(lang, "ucw-systems", bench["title"][lang], columns, [e(c["label"][lang]) for c in bench["columns"]], rows,
                   lambda row, c: cell_html(lang, row, c), config["families"], higher=True)
    return (f'<section id="reports" class="wrap domain">{anchors("reports")}{heading(lang, "reports", "UC-W")}'
            f'<p class="note">{e(bench["line"][lang])}</p>{table}</section>\n')


def pending_row(lang, name_key, columns):
    """Our row where heocr as a system has no figure yet: one row, its cells in preparation."""
    t = TEXT[lang]
    return {"id": "heocr", "name": e(t[name_key]), "plain": "heocr", "family": None, "paid": False, "ours": True, "heocr": True,
            "partial": False, "rank": None, "figures": {c: {"status": "pending"} for c in columns}, "notes": [], "visible": [],
            "about": f'<small class="benchmark-fraction">{e(t[name_key + "_about"])}</small>', "about_label": main_sets.TEXT[lang]["about"]}


def reader_cell(lang, row, column, label):
    figure = row["figures"][column]
    if "status" in figure:
        return f'<td class="num"><span class="pending">{e(TEXT[lang][figure["status"]])}</span></td>'
    extra = figure.get("extra", "")
    if extra.startswith('<small class="benchmark-fraction">'):
        extra = main_sets.icon(label, extra)
    return (f'<td class="num"><strong class="benchmark-score">{score(lang, main_sets.rel.percentage(figure["value"]), row.get("best", {}).get(column))}'
            f'</strong>{extra}</td>')


def old_books_section(lang, config, scores):
    set_config = config["sets"]["p-hist-open"]
    rt, columns = main_sets.rel.T[lang], ("cer", "wer")
    rows = [r for r in main_sets.phist_rows(config, lang, scores, set_config) if not r["heocr"]]
    for row in rows:
        row["figures"] = {c: {"value": row["values"][c], "extra": row["extras"].get(c, "")} for c in columns}
        row["notes"], row["ours"] = [], False
    rows.append(pending_row(lang, "ours_old", columns))
    mark_best(rows, columns)
    table = render(lang, "p-hist-open-table", TEXT[lang]["old"], columns, [e(rt[c]) for c in columns], rows,
                   lambda row, c: reader_cell(lang, row, c, rt["cell_detail"]), config["families"])
    return (f'<section id="old-books" class="wrap domain">{anchors("old-books")}{heading(lang, "old", set_config["code"])}'
            f'<p class="note">{main_sets.set_line(lang, "phist", scores)}</p>{table}{main_sets.rel.ranking_line(lang, "full")}'
            f'{set_notes(lang, "phist", scores)}</section>\n')


def set_notes(lang, loader, scores):
    """The set's notes box, without the sentences that are only about our older model rows (the page no longer shows them)."""
    rt, caveat, data = main_sets.rel.T[lang], main_sets.rel.caveat, scores[loader]
    if loader == "phist":
        view = rt["historical_views"][0][2].format(eligible=data["eligible_lines"], filtered=data["filtered_lines"], total=data["reference_lines"])
        texts = [rt["historical_intro"], view, rt["historical_numbers_note"], rt["cloud_note"]]
    elif loader == "pbyh":
        texts = [rt["pbyh_v1_intro"], rt["pbyh_v1_intervals"], rt["pbyh_masked"].format(masked=data["masked_lines"]), rt["pbyh_refs"]]
    else:
        texts = [rt["pointed_intro"], rt["pointed_primary"], rt["pointed_editions"], rt["pbyh_masked"].format(masked=data["masked_lines"])]
    return main_sets.rel.table_notes(rt, f"main-{loader}", [], caveats=[caveat(x) for x in texts if x])


# readers are matched across the two literature sets by their public name
def literature_rows(lang, config, scores):
    t, columns = TEXT[lang], ("unpointed", "pointed")
    merged = {}
    for column, rows, primary in (("unpointed", main_sets.pbyh_rows(config, lang, scores, config["sets"]["pby-h-open"]), "cer_b"),
                                  ("pointed", main_sets.pointed_rows(config, lang, scores, config["sets"]["pby-h-pointed"]), "cer")):
        for row in rows:
            if row["heocr"]:
                continue
            key = row["plain"]
            entry = merged.setdefault(key, {**row, "id": key, "ours": False, "name": main_sets._name(key), "figures": {},
                                            "about_parts": [], "visible": [], "notes": []})
            entry["figures"][column] = {"value": row["values"][primary], "extra": row["extras"].get(primary, "")}
            if row["about"]:
                entry["about_parts"].append(f'<strong>{e(t[column])}:</strong> {row["about"]}')
    out = [pending_row(lang, "ours_lit", columns)]
    for entry in merged.values():
        entry["about"] = "".join(entry["about_parts"])
        for column in columns:
            entry["figures"].setdefault(column, {"status": "not_measured"})
        entry["rank"] = entry["figures"]["unpointed"].get("value")      # a family's row is chosen on the first column, the larger set
        entry.pop("choice_rank", None)
        out.append(entry)
    return mark_best(out, columns)


def literature_section(lang, config, scores):
    t, rt = TEXT[lang], main_sets.rel.T[lang]
    columns = ("unpointed", "pointed")
    table = render(lang, "literature-table", t["literature"], columns, [e(t["unpointed"]), e(t["pointed"])],
                   literature_rows(lang, config, scores), lambda row, c: reader_cell(lang, row, c, rt["cell_more"]), config["families"])
    notes = set_notes(lang, "pbyh", scores) + set_notes(lang, "pointed", scores).replace("main-pointed", "main-literature-pointed")
    lines = "".join(f'<p class="note">{e(t[key])}: {main_sets.set_line(lang, loader, scores)}</p>'
                    for key, loader in (("unpointed", "pbyh"), ("pointed", "pointed")))
    return (f'<section id="literature" class="wrap domain">{anchors("literature")}{heading(lang, "literature", "PBY-H v1 · PBY-H v0.1")}'
            f'<p class="note">{e(t["literature_line"])}</p>{lines}{table}{main_sets.rel.ranking_line(lang, "first")}{notes}</section>\n')


def script():
    """Links to a choice (#docs=hard&measure=O) and old links to a set. Without it the controls still switch the views."""
    return ("<script>(function(){var L=" + json.dumps({k: list(v) for k, v in LEGACY.items()}) + ";"
            "function pick(n,v){var i=document.getElementById(n+'-'+v);if(i)i.checked=true;}"
            "function read(){var h=location.hash.slice(1);if(!h)return;"
            "if(L[h]){if(L[h][1])pick('docs',L[h][1]);return;}"
            "if(h.indexOf('=')<0)return;h.split('&').forEach(function(p){var kv=p.split('=');if(kv[0]==='docs'||kv[0]==='measure')pick(kv[0],kv[1]);});"
            "var s=document.getElementById('modern');if(s)s.scrollIntoView();}"
            "function write(){var d=document.querySelector('input[name=docs]:checked'),m=document.querySelector('input[name=measure]:checked');"
            "if(d&&m)history.replaceState(null,'','#docs='+d.value+'&measure='+m.value);}"
            "document.querySelectorAll('.controls input').forEach(function(i){i.addEventListener('change',write);});"
            "window.addEventListener('hashchange',read);read();})();</script>\n")


def page(lang, data, config, scores, combined):
    t, s = TEXT[lang], tables.STR[lang]
    toc = [(key, e(t[label]), e(code)) for key, label, code in (
        ("modern", "modern", "PH1 · PS-v1 · P-mod-open v0"), ("reports", "reports", "UC-W"), ("old-books", "old", "P-hist-open v0.1"),
        ("literature", "literature", "PBY-H v1 · PBY-H v0.1"))]
    return "".join([
        shell.head(lang, e(s["title"]), e(t["lede"]), "bench"), shell.header(lang, "bench"),
        '<main id="main" class="bench benchmark-page">\n',
        shell.page_head(e(s["title"]), f'<p class="lede">{e(t["lede"])}</p><p>{e(s["reading"])}</p>'),
        shell.toc(lang, toc),
        modern_section(lang, data, config, scores, combined), reports_section(lang, data, config),
        old_books_section(lang, config, scores), literature_section(lang, config, scores),
        tables.models_section(s),
        "</main>\n", tables.redirect_script(lang), script(), shell.footer(['<p><a href="./">HeOCR</a></p>'], lang), shell.tail(lang),
    ])

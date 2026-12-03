"""The main benchmarks page's sets (lead, 2026-12-03, layout decided by Shay).

Every set has one table. By default it shows heocr's row and the better row of each family (Google, Rivok, Tessdata, Claude,
Gemini, OpenAI); a button under the table opens it to everything measured on the set. "Better" is computed here from the figures,
never typed. Rows come from two places, and no figure from anywhere else:

* system sets (PH1, PS-v1, UC-W): benchmarks/system-tables.json, whose cells fill_system_tables.py reads from scorer's files;
* model sets (P-mod-open, P-hist-open, PBY-H): the signed score files the per-model page already pins by SHA-256.

benchmarks/main-tables.json holds the order, the families and which of our models is the set's; it holds no figure except a later
"heocr as a system" row, filled the same way as the system sets.
"""
from __future__ import annotations

import hashlib
import json
from fractions import Fraction
from pathlib import Path

import benchmark_release_data
import build_benchmarks as sources
import build_release_benchmark as rel
import reader_access
import shell

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "benchmarks" / "main-tables.json"
e = rel.e

TEXT = {
    "en": {
        "show": "Show everything measured ({n} more)", "hide": "Show only the main rows",
        "alone": "model alone", "alone_about": "A single reading model measured on this set, not heocr on its defaults.",
        "flagged": "flagged diagnostic", "built_refs": "Took part in building the references", "model_link": "Model page", "about": "About this row",
        "primary": "Page character error rate (CER), lower is better.", "filtered": "Filtered view.",
        "primary_pointed": "Page CER with vowel points kept, lower is better.",
        "system": "System or model",
        "col_P": "CER", "col_O": "CER, order and spacing ignored",
        "o_note": "The second figure first puts the reference lines in the order the reader read them, and ignores spaces: line order and word spacing don't count in it.",
        "disagree": "The two measures disagree about which reader leads on this set.",
        "o_note_last": "The last column first puts the reference lines in the order the reader read them, and ignores spaces: line order and word spacing don't count in it.",
        "scored_by": "Scored and checked by Claude sessions; one of the compared readers is a Claude model.",
        "chosen": "Shown when closed: best of its family",
        "choice_note": "Each family's row is chosen by its result on this same set, which favours the other readers against our row.",
        "partial": "Partial: on {n} pages; never chosen as its family's row",
    },
    "he": {
        "show": "להצגת כל מה שנמדד (עוד {n})", "hide": "להצגת השורות העיקריות בלבד",
        "alone": "מודל בלבד", "alone_about": "מודל קריאה בודד שנמדד על הקבוצה הזו, ולא heocr על ברירות המחדל שלה.",
        "flagged": "מדידה לאבחון בלבד (מסומנת)", "built_refs": "השתתף בבניית טקסטי הייחוס", "model_link": "לדף המודל", "about": "על השורה הזו",
        "primary": "שגיאת תווים בעמוד (CER), נמוך עדיף.", "filtered": "תצוגה מסוננת.",
        "primary_pointed": "שגיאת תווים בעמוד (CER) כולל ניקוד, נמוך עדיף.",
        "system": "מערכת או מודל",
        "col_P": "CER", "col_O": "CER בלי תלות בסדר וברווחים",
        "o_note": "בנתון השני שורות הייחוס מסודרות תחילה לפי הסדר שבו המנוע קרא אותן, והרווחים לא נספרים: סדר השורות והרווחים בין המילים לא משפיעים עליו.",
        "disagree": "שני המדדים חלוקים בשאלה איזה מנוע מוביל על קבוצה זו.",
        "o_note_last": "בעמודה האחרונה שורות הייחוס מסודרות תחילה לפי הסדר שבו המנוע קרא אותן, והרווחים לא נספרים: סדר השורות והרווחים בין המילים לא משפיעים עליה.",
        "scored_by": "הניקוד והבדיקה נעשו בסשנים של Claude; אחד המנועים המושווים הוא מודל Claude.",
        "chosen": "מוצגת בתצוגה הסגורה: הטובה ביותר במשפחה",
        "choice_note": "השורה של כל משפחה נבחרה לפי התוצאה שלה על אותה קבוצה עצמה, וזה מטיב עם המנועים האחרים לעומת השורה שלנו.",
        "partial": "חלקי: על {n} עמודים; לא נבחר לייצג את המשפחה",
    },
}
# Hebrew for row notes the per-model page never showed (its tables left these rows out). Keyed by the file's exact English, so a
# changed note fails the build until its translation is updated.
NOTES_HE = {
    "Off-domain model, run as a model file in this set's direct Tesseract setup; this isn't a measurement of the heocr package. "
    "No exact image match was found with the project's own training lists for it; the data behind the model it was started from "
    "isn't known. Whether its training text overlaps these pages' text is unknown.":
        "מודל מחוץ לתחום הייעודי שלו, שהורץ כקובץ מודל ישירות ב-Tesseract על הקבוצה הזו; זו לא מדידה של חבילת heocr. לא נמצאה "
        "תמונה זהה ברשימות האימון של הפרויקט עבורו; הנתונים שמאחורי המודל שממנו התחיל אינם ידועים. לא ידוע אם טקסט האימון "
        "שלו חופף לטקסט של העמודים האלה.",
}
TITLE_KEY = {"pmod": "modern", "phist": "historical", "pbyh": "pbyh", "pointed": "pointed"}
ANCHOR_COLUMNS = {"pmod": ("cer", "wer", "numbers"), "phist": ("cer", "wer"), "pbyh": ("cer_b", "cer_a"),
                  "pointed": ("cer", "cer_letters", "wer", "mark_recall")}


class SetError(ValueError):
    pass


def load_config(path: Path = CONFIG) -> dict:
    config = json.loads(path.read_text(encoding="utf-8"))
    if config.get("schema") != "heocr.main_tables.v1":
        raise SetError("not a main tables file")
    for key, cell in config.get("cells", {}).items():
        source = cell.get("source") or {}
        if cell.get("value") is not None and not (source.get("path") and len(source.get("sha256", "")) == 64 and source.get("pointers")):
            raise SetError(f"cell {key} has a value but no source (fill_system_tables.py is the only writer)")
    return config


def load_scores() -> dict:
    """The signed score files, through the same loaders and hash pins as the per-model page."""
    data = benchmark_release_data.load(sources.PUBLISHED_V0, sources.PUBLISHED_V0_SHA256)
    data["open"].update(reference_lines=sources.MODERN_REFERENCE_LINES, matched_pages=sources.MODERN_MATCHED_PAGES)
    raw = sources.HISTORICAL_V01.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sources.HISTORICAL_V01_SHA256:
        raise SetError("historical aggregate SHA-256 mismatch")
    return {
        "pmod": data["open"], "phist": json.loads(raw),
        "pbyh": benchmark_release_data.load_pbyh_v1(sources.PBYH_V1, sources.PBYH_V1_SHA256),
        "pointed": benchmark_release_data.load_pbyh_pointed(sources.PBYH_POINTED, sources.PBYH_POINTED_SHA256),
        "notes": benchmark_release_data.load_row_notes(sources.ROW_NOTES, sources.ROW_NOTES_SHA256, sources.PUBLISHED_V0_SHA256),
    }


def family_of(config: dict, reader: str) -> str | None:
    if reader.startswith("heocr"):
        return None
    if reader not in config["readers"]:
        raise SetError(f"reader {reader} is not listed in main-tables.json")
    return config["readers"][reader]


def shown_by_default(rows: list[dict], families: list[str], *, higher: bool = False) -> set[str]:
    """The ids shown while the table is closed: our row (``ours``), and per family the best on the primary figure.

    A partial row is never the family's choice; a family with nothing measured has no row; equal figures are both shown."""
    chosen = {row["id"] for row in rows if row.get("ours")}
    for family in families:
        candidates = [r for r in rows if r.get("family") == family and not r.get("partial") and r.get("rank") is not None]
        if candidates:
            best = (max if higher else min)(r["rank"] for r in candidates)
            chosen |= {r["id"] for r in candidates if r["rank"] == best}
    return chosen


def ordered(rows: list[dict], *, higher: bool = False) -> list[dict]:
    def key(row):
        rank = row.get("rank")
        return rank is None, 0 if rank is None else (-rank if higher else rank), row["id"]
    return sorted(rows, key=key)


def _about(parts: list[str]) -> str:
    return f'<small class="benchmark-fraction">{"<br>".join(parts)}</small>' if parts else ""


def _name(text: str) -> str:
    return f'<bdi dir="ltr">{e(text)}</bdi>'


def model_row(config, lang, loader, reader, label, values, *, extras=None, about=(), visible=(), url=None, set_config=None):
    t = TEXT[lang]
    heocr = reader.startswith("heocr")
    alone = reader == set_config["heocr_model"]
    ours = alone and not set_config.get("lanes")                           # a measured system row takes our place
    label = config.get("names", {}).get(reader, label)                      # the page's own name, e.g. Tesseract and its data file
    name = _name(label)
    about = list(about)
    partial = set_config.get("partial", {})
    visible = list(visible) + ([e(t["partial"].format(n=partial[reader]))] if reader in partial else [])
    if alone:
        name += f', {e(t["alone"])}'
        about.insert(0, e(t["alone_about"]))
    if url:
        about.append(f'<a href="{e(url)}">{e(t["model_link"])}</a>')
    access = reader_access.classify(label)
    if access is None:
        raise SetError(f"no access classification for {label}")
    columns = ANCHOR_COLUMNS[loader]
    return {"id": reader, "name": name, "plain": label, "family": family_of(config, reader), "paid": access == "paid", "ours": ours,
            "heocr": heocr, "partial": reader in partial, "values": dict(zip(columns, values, strict=True)),
            "rank": values[0], "extras": extras or {}, "about": _about(about), "about_label": t["about"], "visible": visible}


def _google(lang, set_key, reader):
    return [rel.google_run(lang, set_key, rel.GOOGLE_PRODUCT[reader])] if reader in rel.GOOGLE_PRODUCT else []


def _detail_fraction(fraction: str) -> str:
    return f'<small class="benchmark-fraction">{fraction.removeprefix("<br>")}</small>' if fraction else ""


def pmod_rows(config, lang, scores, set_config):
    data, notes = scores["pmod"], scores["notes"]
    rt, rows = rel.T[lang], []
    group = data["views"]["filtered"]["pooled"]
    rel.registered(group["readers"], "p-mod-open", "reader_id")
    for row in group["readers"]:
        reader = row["reader_id"]
        note = notes["rows"].get(reader)
        if reader in rel.C1_HOSTED and note is None:
            raise SetError(f"no required row note for {reader}")
        label = "HeOCR modern MEASURED v1.0" if reader == rel.HEOCR_ROLE["p-mod-open"] else rel.CANON.get(reader, row["reader"])
        cells = [rel.error_rate(row["edits"], row["chars"]), rel.error_rate(row["word_edits"], row["words"]),
                 rel.error_rate(row["missed_numbers"], row["ref_numbers"])]
        about = [e(rel.page_text(lang, note["note"], {**rel.C1_HE, **NOTES_HE}))] if note else []
        about += _google(lang, "c1", reader)
        if reader == rel.HEOCR_ROLE["p-mod-open"] and rt["show_verdict"]:       # as on the per-model page: the registered verdict
            about.append(e(rel.split_table_notes(notes)[0]))
        visible = []
        if note and note.get("flagged_diagnostic"):
            visible = [e(TEXT[lang]["flagged"]), e(TEXT[lang]["built_refs"])]
        rows.append(model_row(config, lang, "pmod", reader, label, [c[0] for c in cells],
                              extras={column: _detail_fraction(c[1]) for column, c in zip(ANCHOR_COLUMNS["pmod"], cells)},
                              about=about, visible=visible, set_config=set_config,
                              url=rel.MODERN_MODEL if reader == rel.HEOCR_ROLE["p-mod-open"] else None))
    return rows


def phist_rows(config, lang, scores, set_config):
    data, rt, rows = scores["phist"], rel.T[lang], []
    for row in data["readers"]:
        reader = row["id"]
        label = rel.MODEL_NAMES.get(reader, rel.CANON.get(reader, row["name"]))
        cells = rel.text_score_cells(row["filtered"])
        about = [e(rt["descriptive"])] if row["descriptive"] and not reader.startswith("heocr") else []
        about += _google(lang, "c2", reader)
        rows.append(model_row(config, lang, "phist", reader, label, [c[0] for c in cells],
                              extras={column: _detail_fraction(c[1]) for column, c in zip(ANCHOR_COLUMNS["phist"], cells)},
                              about=about, set_config=set_config,
                              url=rel.HISTORICAL_MODEL if reader == "heocr-p-hist-v1-1" else None))
    return rows


def pbyh_rows(config, lang, scores, set_config):
    data, rt, rows = scores["pbyh"], rel.T[lang], []
    for row in data["readers"]:
        if row["status"] != "scored":
            continue                                           # no run, no row
        reader = row["id"]
        label, url = rel.PBYH_V1_NAMES.get(reader, (rel.CANON.get(rel.ALIASES.get(reader, reader), row["label"]), None))
        low_w, high_w = row["ci_work"]
        low_b, high_b = row["ci_book"]
        interval = (f'{e(rt["interval_work"])}{rel.numbers(f"{low_w}–{high_w}")}<br>'
                    f'{e(rt["interval_book"])}{rel.numbers(f"{low_b}–{high_b}")}')
        extras = {"cer_b": _detail_fraction(interval)}
        if row["a_pages"]:
            extras["cer_a"] = f'<small class="cell-scope">{e(rt["on_pages"].format(count=row["a_pages"]))}</small>'
        rows.append(model_row(config, lang, "pbyh", reader, label,
                              [Fraction(row["cer_b"]) / 100, Fraction(row["cer_a"]) / 100], extras=extras,
                              about=_google(lang, "pbyh_v1", reader), set_config=set_config, url=url))
    return rows


def pointed_rows(config, lang, scores, set_config):
    data, rows = scores["pointed"], []
    for row in data["rows"]:
        reader = row["lane"]
        label = rel.MODEL_NAMES.get(reader, rel.CANON.get(reader, row["reader"]))
        rows.append(model_row(config, lang, "pointed", reader, label,
                              [Fraction(row[key]) for key in ANCHOR_COLUMNS["pointed"]],
                              about=_google(lang, "pointed", reader), set_config=set_config, url=rel.POINTED_URLS.get(reader)))
    return rows


ROWS = {"pmod": pmod_rows, "phist": phist_rows, "pbyh": pbyh_rows, "pointed": pointed_rows}


def lane_cell(config, set_id, lane, column):
    return config["cells"].get(f"{set_id}|{lane}|{column}")


def lane_rows(config, lang, set_id, set_config, older):
    """A model set whose lanes were measured again, as systems and services: figures from the file's cells (data/main-tables.json,
    filled from scorer's file), names and row notes kept from the older row of the same reader. Older rows stay under the button."""
    import build_system_tables as tables                                    # imported here: that module imports this one
    t = TEXT[lang]
    by_id = {row["id"]: row for row in older}
    system_data = {s["id"]: s for s in tables.load()["systems"]}
    rows, replaced = [], set()
    for lane, spec in set_config["lanes"].items():
        values, cells = {}, {}
        for column in set_config["columns"]:
            cell = lane_cell(config, set_id, lane, column)
            if not cell or cell.get("value") is None:
                raise SetError(f"{set_id}: lane {lane} has no {column} figure")
            cells[column] = cell
            values[column] = Fraction(str(cell["value"])) / 100
        if spec.get("system"):
            source = system_data[spec["system"]]
            row = {"id": lane, "name": tables.rich(source["name"][lang]), "plain": source["name"]["en"], "family": None, "paid": False,
                   "ours": True, "heocr": True, "about": tables.parts_detail(tables.STR[lang], lang, source["parts"]),
                   "about_label": tables.STR[lang]["parts"], "visible": []}
        elif spec.get("old"):
            if spec["old"] not in by_id:
                raise SetError(f"{set_id}: no older row {spec['old']}")
            replaced.add(spec["old"])
            row = {**by_id[spec["old"]], "id": lane}
        else:
            row = {"id": lane, "name": _name(spec["name"]), "plain": spec["name"], "family": spec["family"], "paid": False,
                   "ours": False, "heocr": False, "about": "", "about_label": t["about"], "visible": []}
        row.update(partial=lane in set_config.get("partial", {}), values=values, rank=values[set_config["primary"]],
                   extras={column: tables.detail(tables.STR[lang], cell) for column, cell in cells.items()})
        rows.append(row)
    primary = ANCHOR_COLUMNS[set_config["loader"]][0]
    for row in older:
        if row["id"] in replaced:
            continue
        note = set_config.get("earlier", {}).get(row["id"])
        rows.append({**row, "family": None, "ours": False, "values": {set_config["primary"]: row["values"][primary]},
                     "rank": row["rank"], "extras": {set_config["primary"]: row["extras"].get(primary, "")},
                     "visible": row["visible"] + ([e(note[lang])] if note else [])})
    return rows


def measures_disagree(config, set_id, set_config):
    """True when the two measures put different readers first (a flagged diagnostic never counts as leading)."""
    flagged = {"gemini-3-8-flash"}
    lanes = [lane for lane in set_config["lanes"] if lane not in flagged]
    leaders = {min(lanes, key=lambda lane: lane_cell(config, set_id, lane, column)["value"]) for column in set_config["columns"]}
    return len(leaders) > 1


def set_notes(lang, loader, scores, extra=()):
    """The eval-passed notes of the per-model page for this set, in one closed box under the table."""
    rt = rel.T[lang]
    caveat = rel.caveat
    if loader == "pmod":
        _, kept = rel.split_table_notes(scores["notes"])
        notes = [caveat(rt["modern_intro"], css="benchmark-intro"), caveat(rt["primary_cer"]),
                 caveat(rt["capture_notes"]["pooled"]), caveat(rt["c1_reference_note"]),
                 caveat(benchmark_release_data.C1_ORDER_NOTE[lang]), caveat(rt["modern_notes"]),
                 *[caveat(rel.page_text(lang, note, rel.C1_HE)) for note in kept]]
    elif loader == "phist":
        data = scores["phist"]
        view_note = rt["historical_views"][0][2].format(eligible=data["eligible_lines"], filtered=data["filtered_lines"],
                                                        total=data["reference_lines"])
        notes = [caveat(rt["historical_intro"], css="benchmark-intro"), caveat(view_note), caveat(rt["historical_numbers_note"]),
                 caveat(rt["cloud_note"]), *([caveat(rt["historical_caveat"])] if rt["historical_caveat"] else [])]
    elif loader == "pbyh":
        data = scores["pbyh"]
        texts = [rt["pbyh_v1_runs"], rt["pbyh_v1_intervals"], rt["pbyh_masked"].format(masked=data["masked_lines"]), rt["pbyh_refs"]]
        items = "".join(f"<li>{e(note)}</li>" for note in rt["pbyh_v1_notes"])
        box = (f'<div class="note benchmark-footnotes"><p><strong>{e(rt["pbyh_v1_notes_title"])}</strong></p><ol>{items}</ol></div>',
               len(rt["pbyh_v1_notes"]))
        notes = [caveat(rt["pbyh_v1_intro"], css="benchmark-intro"), *[caveat(x) for x in texts if x], box]
    else:
        data = scores["pointed"]
        texts = [rt["pointed_primary"], rt["pointed_editions"], rt["pbyh_masked"].format(masked=data["masked_lines"]),
                 rt["pointed_higher"], rt["pointed_paired"], rt["pointed_caveat"]]
        notes = [caveat(rt["pointed_intro"], css="benchmark-intro"), *[caveat(x) for x in texts if x]]
    return rel.table_notes(rt, f"main-{loader}", [], caveats=[*notes, *[caveat(x) for x in extra]])


def set_line(lang, loader, scores):
    rt, t = rel.T[lang], TEXT[lang]
    data = scores[loader]
    if loader == "pmod":
        counts = [("page_count", data["pages"]), ("capture_count", data["carriers"])]
        primary = f'{t["filtered"]} {t["primary"]}'
    elif loader == "phist":
        counts = [("page_count", data["leaves"]), ("region_count", data["regions"])]
        primary = f'{t["filtered"]} {t["primary"]}'
    elif loader == "pbyh":
        counts = [("page_count", data["pages"]), ("work_count", data["works"]), ("book_count", data["books"])]
        primary = t["primary"]
    else:
        counts = [("page_count", data["pages"]), ("work_count", data["works"])]
        primary = t["primary_pointed"]
    return " · ".join(e(rt[key].format(count=count)) for key, count in counts) + f". {e(primary)}"


def paid_mark(lang):
    return f' <span class="reader-access reader-access-paid">{e(reader_access.LABEL[lang]["paid"])}</span>'


def icon(label, inner):
    return f'<details class="cell-more"><summary title="{e(label)}" aria-label="{e(label)}"></summary>{inner}</details>'


def row_label(lang, row):
    label = row["name"]
    if row["about"]:
        label += icon(row["about_label"], row["about"])
    if row["paid"]:
        label += paid_mark(lang)
    if row["visible"]:
        # sentences get a line each; short tags share one
        separator = "" if row["visible"][0].startswith('<span class="row-note">') else " · "
        label += f'<small class="benchmark-flag-tag">{separator.join(row["visible"])}</small>'
    return label


def render_table(lang, table_id, caption, head_cells, rows, columns, cell_html, *, higher=False, families=()):
    """One table with every row; the rows outside the default view carry ``extra`` and the closed button hides them."""
    t = TEXT[lang]
    rows = ordered(rows, higher=higher)
    default = shown_by_default(rows, list(families), higher=higher) if any(r.get("rank") is not None for r in rows) else {r["id"] for r in rows}
    # A family with more than one measured row had a choice: its shown member is marked in the opened table, and the page says so.
    measured = [r.get("family") for r in rows if r.get("family") and r.get("rank") is not None]
    contested = {family for family in measured if measured.count(family) > 1}
    body = []
    for row in rows:
        mark = f'<small class="shown-mark">{e(t["chosen"])}</small>' if row.get("family") in contested and row["id"] in default else ""
        classes = [c for c, on in (("ours", row.get("ours")), ("extra", row["id"] not in default)) if on]
        attr = f' class="{" ".join(classes)}"' if classes else ""
        cells = "".join(cell_html(row, column) for column in columns)
        body.append(f'<tr{attr}><th scope="row">{row_label(lang, row)}{mark}</th>{cells}</tr>')
    extra = sum(1 for row in rows if row["id"] not in default)
    button = (f'<details class="show-all"><summary><span class="when-closed">{e(t["show"].format(n=extra))}</span>'
              f'<span class="when-open">{e(t["hide"])}</span></summary></details>') if extra else ""
    wide = " benchmark-table-wide" if len(columns) > 3 else ""
    head = "".join(f'<th scope="col">{label}</th>' for label in head_cells)
    return (f'<div class="set-block"><div id="{table_id}" class="benchmark-table{wide}"><div class="tablewrap"><table>'
            f'<caption class="benchmark-sr-only">{e(caption)}</caption><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div></div>{button}</div>\n'
            + (f'<p class="note choice-note">{e(t["choice_note"])}</p>\n' if contested else ""))


def model_section(lang, config, scores, set_id):
    set_config = config["sets"][set_id]
    loader = set_config["loader"]
    rt, t = rel.T[lang], TEXT[lang]
    rows = ROWS[loader](config, lang, scores, set_config)
    if set_config.get("lanes"):
        columns = tuple(set_config["columns"])
        labels = [t[f"col_{column}"] for column in columns]
        rows = lane_rows(config, lang, set_id, set_config, rows)
    else:
        columns = ANCHOR_COLUMNS[loader]
        labels = [rt[column] for column in columns]
    if not any(row["ours"] for row in rows):
        raise SetError(f"{set_id}: no row of ours among the set's rows")

    def cell(row, column):
        value = row["values"].get(column)
        if value is None:
            return '<td class="num">—</td>'
        extra = row["extras"].get(column, "")
        if extra.startswith('<small class="benchmark-fraction">'):             # detail sits behind the grey icon
            extra = icon(rt["cell_more"] if column == "cer_b" or set_config.get("lanes") else rt["cell_detail"], extra)
        return f'<td class="num"><strong class="benchmark-score">{rel.percentage(value)}</strong>{extra}</td>'

    title = rt[TITLE_KEY[loader]]
    head = [e(t["system"]), *[e(label) for label in labels]]
    table = render_table(lang, f"{set_id}-table", title, head, rows, columns, cell, families=config["families"])
    disagree = ""
    if set_config.get("lanes") and measures_disagree(config, set_id, set_config):
        disagree = f'<p class="note set-statement">{e(t["disagree"])}</p>'
    notes = set_notes(lang, loader, scores, extra=[t["o_note"], t["scored_by"]] if set_config.get("lanes") else [])
    # with intervals on the rows, the per-model page's "no per-reader interval" sentence no longer holds: keep its first sentence
    claim = "first" if loader == "pbyh" or set_config.get("lanes") else "full"
    return (f'<section id="{set_id}" class="wrap domain"><h2>{e(title)} <small class="set-code">{e(set_config["code"])}</small></h2>'
            f'<p class="note">{set_line(lang, loader, scores)}</p>{disagree}{table}'
            f'{rel.ranking_line(lang, claim)}{notes}</section>\n')


def set_title(lang, config, set_id):
    set_config = config["sets"][set_id]
    return rel.T[lang][TITLE_KEY[set_config["loader"]]], set_config["code"]

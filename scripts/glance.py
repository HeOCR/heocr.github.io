"""Our held-out sets at a glance (Shay 12-10): one lean row per set, read from the rows its own full table on the page renders.

Columns: set · heocr (the set's main figure: the column its full table ranks by) · place · the best other system and its figure ·
a link to the full table. No intervals and no explanations in the cells: every note is a small marker that opens on click,
tap or keyboard focus (the same marker as the external benchmarks' summary), and its words are the full table's own.
"""
from __future__ import annotations

from fractions import Fraction
from html import escape as e

TEXT = {
    "en": {"title": "At a glance", "set": "Set", "place": "Place", "best_other": "Best other system", "best_short": "Best other", "full": "Full table",
           "to_full": "The full table: {name}", "rank": "{n} of {m}", "note": "Note", "lower": "lower = better",
           "higher": "higher = better"},
    "he": {"title": "במבט אחד", "set": "קבוצה", "place": "מקום", "best_other": "המערכת הטובה מלבדנו", "best_short": "הטובה מלבדנו", "full": "טבלה מלאה",
           "to_full": "לטבלה המלאה: {name}", "rank": "{n} מתוך {m}", "note": "הערה", "lower": "נמוך = טוב",
           "higher": "גבוה = טוב"},
}
DOWN = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.5v10M3.5 8.5L8 13l4.5-4.5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>'
DASH = "—"


def marker(label, lines):
    """The external summary's note marker: the site's grey ⓘ; its words open on click, tap or keyboard focus."""
    lines = [line for line in lines if line]
    if not lines:
        return ""
    body = "".join(f'<span class="xs-note-line">{line}</span>' for line in lines)
    return (f'<span class="xs-note" tabindex="0" role="button" aria-expanded="false" aria-label="{e(label)}">'
            f'<span class="xs-note-body" role="note">{body}</span></span>')


def percent(value, places, scale):
    value = Fraction(str(value)) * scale
    return f'<bdi dir="ltr">{float(value):.{places}f}%</bdi>'


def standing(table, column):
    """Our row, our place among every row measured in the column (ties share a place), and the best other rows (ties all)."""
    higher = table["higher"]
    measured = [row for row in table["rows"] if "value" in row["figures"].get(column, {})]
    ours = [row for row in measured if row.get("ours")]
    if len(ours) > 1:
        raise ValueError(f'{table["id"]}: more than one heocr row')
    others = [row for row in measured if not row.get("ours")]
    value = lambda row: row["figures"][column]["value"]
    better = (lambda a, b: a > b) if higher else (lambda a, b: a < b)
    best = None
    if others:
        top = (max if higher else min)(value(row) for row in others)
        best = [row for row in others if value(row) == top]
    if not ours:
        return None, None, len(measured), best
    mine = ours[0]
    place = 1 + sum(1 for row in measured if better(value(row), value(mine)))
    return mine, place, len(measured), best


def row_notes(row, spec):
    notes = list(row.get("notes") or [])
    if spec.get("about_is_note") and row.get("about"):
        notes.append(row["about"])
    return notes


def name_of(row):
    return row["name"]


def glance_row(lang, version, spec, table):
    t = TEXT[lang]
    column = spec["column"]
    mine, place, count, best = standing(table, column)
    fmt = lambda row: percent(row["figures"][column]["value"], spec["places"], spec["scale"])
    direction = t["higher" if table["higher"] else "lower"]
    about = [f'<b>{e(spec["metric"])}</b> · {direction}', e(spec["scope"]) if spec.get("scope") else "",
             f'<bdi dir="ltr">{e(spec["codes"])}</bdi>' if spec.get("codes") else ""]
    name = f'<a class="glance-set" href="#{e(spec["anchor"])}">{e(spec["title"])}</a>{marker(t["note"], about)}'
    ours = place_html = DASH
    if mine is not None:
        ours = f'<strong class="glance-figure">{fmt(mine)}</strong>{marker(t["note"], row_notes(mine, spec))}'
        place_html = t["rank"].format(n=place, m=count)
    other = DASH
    if best:
        names = " · ".join(name_of(row) for row in best)
        notes = [note for row in best for note in row_notes(row, spec)]
        other = f'<span class="glance-sys">{names}{marker(t["note"], notes)}</span> <strong>{fmt(best[0])}</strong>'
    link = (f'<a class="glance-to" href="#{e(spec["anchor"])}" aria-label="{e(t["to_full"].format(name=spec["title"]))}"'
            f' title="{e(t["full"])}">{DOWN}</a>')
    return (f'<tr><th scope="row">{name}</th><td class="num" data-label="heocr {e(version)}">{ours}</td>'
            f'<td class="glance-place">{place_html}</td>'
            f'<td class="glance-other" data-label="{e(t["best_short"])}">{other}</td><td class="glance-link">{link}</td></tr>')


def section(lang, version, specs, rendered):
    """``rendered``: the tables the page has drawn, by id (columns, rows, direction), so every figure is the full table's own."""
    t = TEXT[lang]
    rows = "".join(glance_row(lang, version, spec, rendered[(lang, spec["table"])]) for spec in specs)
    head = (f'<thead><tr><th scope="col">{t["set"]}</th><th scope="col" class="num">heocr <bdi dir="ltr">{e(version)}</bdi></th>'
            f'<th scope="col">{t["place"]}</th><th scope="col">{t["best_other"]}</th>'
            f'<th scope="col" class="glance-link">{t["full"]}</th></tr></thead>')
    return (f'<section id="at-a-glance" class="wrap glance-wrap"><h2>{t["title"]}</h2>'
            f'<div class="glance"><table class="glance-table" aria-label="{e(t["title"])}">{head}<tbody>{rows}</tbody></table></div>'
            '</section>\n')

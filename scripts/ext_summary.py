"""Render the external-benchmark summary from the full cards' signed figures."""

from decimal import Decimal
from html import escape

import build_system_tables as tables
import main_sets


TEXT = {
    "he": {
        "title": "במבט אחד",
        "primary": "המדד הראשי", "overlap": "חפיפה אפשרית עם נתוני האימון",
        "key_close": "קרובים: מאחור, ומרווחי הסמך חופפים או שההפרש הוא עד 2 נקודות אחוז",
        "key_lead_star": "מובילים*: לפני כולם בהערכה הנקודתית, אך מרווח הסמך של ההפרש חוצה את האפס",
        "lead_star_label": "מובילים בהערכה הנקודתית",
        "lead_star_paired": "לפני כולם בהערכה הנקודתית. ההפרש, HeOCR פחות {vs}: {d} [{lo}, {hi}] (מרווח סמך 95%), והמרווח חוצה את האפס.",
        "lead_star_overlap": "לפני כולם בהערכה הנקודתית: HeOCR פחות {vs} הוא {d}. אין מרווח סמך מזווג להפרש, ומרווחי הסמך שפורסמו חופפים: HeOCR {ours}, {vs} {other}.",
        "lead_star_unknown": "לפני כולם בהערכה הנקודתית; לפחות לאחת משתי התוצאות אין מרווח סמך פומבי.",
        "key_scale": "כל פס בקנה מידה משלו", "key_rank": "הדירוג לפי המערכות המוצגות; HeOCR נספר פעם אחת, לפי התוצאה הטובה ביותר שלו",
        "standing": "מצב", "benchmark": "בנצ'מרק", "place": "מקום",
        "lead": "מובילים", "tie": "שוויון במקום הראשון", "close": "קרובים", "behind": "מאחור",
        "none": "לא נמדד עדיין", "measured": "אין השוואה", "soon": "בקרוב",
        "rank": "{n} מתוך {m}", "systems": "מערכות",
        "best_other": "הטובה מלבדנו", "runner_up": "השנייה",
        "comparison_system": "מערכת להשוואה", "measured_result": "נמדד",
        "better": "טוב יותר", "side": "הימני", "lower": "נמוך = טוב", "higher": "גבוה = טוב",
        "defaults": "בהגדרות ברירת המחדל: {figure}", "older": "{v} · לא הנוכחית", "version": "גרסה {v}", "defaults_version": "הנתון בהגדרות ברירת המחדל: heocr {v}", "parts": "{n} חלקים", "metrics": "{n} מדדים",
        "primary_part": "המדד הראשי: {label}", "details": "פרטים",
        "all_metrics": "כל המדדים", "primary_systems": "המערכות במדד הראשי",
        "metric": "מדד", "system": "מערכת", "result": "תוצאה", "notes": "הערות",
        "no_interval": "לפחות לאחת משתי התוצאות במדד הראשי אין מרווח סמך פומבי.",
        "to_full": "לכרטיס המלא של {name}", "note": "הערה",
        "strip": "בפס: HeOCR {ours}, {label} {other}. הקצה {side} הוא הטוב יותר.",
    },
    "en": {
        "title": "At a glance",
        "primary": "primary figure", "overlap": "possible overlap with training data",
        "key_close": "Close: behind, and the confidence intervals overlap or the gap is at most 2 percentage points",
        "key_lead_star": "We lead*: ahead on the point estimate, but the interval of the difference crosses zero",
        "lead_star_label": "Ahead on the point estimate",
        "lead_star_paired": "Ahead on the point estimate. Difference, HeOCR minus {vs}: {d} [{lo}, {hi}] (95% interval), which crosses zero.",
        "lead_star_overlap": "Ahead on the point estimate: HeOCR minus {vs} is {d}. There is no paired interval of the difference, and the published intervals overlap: HeOCR {ours}, {vs} {other}.",
        "lead_star_unknown": "Ahead on the point estimate; a published confidence interval is unavailable for one or both results.",
        "key_scale": "Each strip has its own scale", "key_rank": "Ranks cover the systems shown; HeOCR counts once, by its best result",
        "standing": "Standing", "benchmark": "Benchmark", "place": "Place",
        "lead": "We lead", "tie": "Tied for first", "close": "Close", "behind": "Behind",
        "none": "Not measured", "measured": "No comparison", "soon": "Soon",
        "rank": "{n} of {m}", "systems": "systems",
        "best_other": "Best other", "runner_up": "Runner-up",
        "comparison_system": "Comparison system", "measured_result": "Measured",
        "better": "better", "side": "left", "lower": "lower = better", "higher": "higher = better",
        "defaults": "default settings: {figure}", "older": "{v} · older version", "version": "version {v}", "defaults_version": "default settings figure: heocr {v}", "parts": "{n} parts", "metrics": "{n} metrics",
        "primary_part": "Primary metric: {label}", "details": "Details",
        "all_metrics": "All metrics", "primary_systems": "Systems on the primary metric",
        "metric": "Metric", "system": "System", "result": "Result", "notes": "Notes",
        "no_interval": "Published confidence intervals are unavailable for one or both primary results.",
        "to_full": "The full {name} card", "note": "Note",
        "strip": "On the strip: HeOCR {ours}, {label} {other}. The {side} end is better.",
    },
}
CHEV = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 6l4.5 4.5L12.5 6" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>'
ARROW = '<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M9 5H1.5M4.5 2L1.5 5l3 3" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>'
DOWN = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.5v10M3.5 8.5L8 13l4.5-4.5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>'
DASH = "—"


def localized(value, lang):
    return value[lang] if isinstance(value, dict) else value


def direction(text):
    """A name with Hebrew words reads from the right, wherever its Latin parts stand; figures and Latin names from the left."""
    return "rtl" if any("א" <= letter <= "ת" for letter in str(text)) else "ltr"


def ltr(value):
    return f'<bdi dir="{direction(value)}">{escape(str(value))}</bdi>'


def figure_text(cell):
    if not cell:
        return DASH
    if "count" in cell:
        return " / ".join(map(str, cell["count"]))
    if cell.get("ratio"):
        return f'{Decimal(str(cell["value"])):.3f}'
    return f'{Decimal(str(cell["value"])):.2f}%'


def place_text(metric, t):
    if not metric["ours"] or not metric["other"]:
        return DASH
    return t["rank"].format(n=metric["ours"]["rank"], m=len(metric["systems"]))


def overlap_text(system, lang):
    note = system and system.get("summary_overlap")
    return f'<small class="xs-overlap-note">* {escape(note[lang])}</small>' if note else ""


def overlap_star(t):
    return f'<span class="xs-star" title="{t["overlap"]}" aria-label="{t["overlap"]}">*</span>'


def note_marker(label, body, star=False):
    """Shay 12-10: a note in the summary row is only a small marker (the site's grey ⓘ, or * for training-data overlap);
    its words, unchanged, open on click, tap or keyboard focus without opening the row."""
    if not body:
        return ""
    mark = "*" if star else ""
    return (f'<span class="xs-note{" star" if star else ""}" tabindex="0" role="button" aria-expanded="false" aria-label="{escape(label)}">'
            f'{mark}<span class="xs-note-body" role="note">{body}</span></span>')


def strip(row, t, other_label):
    metric = row["metric"]
    if row["status"] == "none":
        return f'<span class="xs-strip none" aria-hidden="true"><span class="soon">{t["soon"]}</span><span class="track"></span></span>'
    if not metric or not metric["other"]:
        return ""
    ours, other = metric["ours"], metric["other"]
    best, worst = (Decimal(str(metric["systems"][i]["figure"]["value"])) for i in (0, -1))

    def position(system):
        value = Decimal(str(system["figure"]["value"]))
        return (value - best) / (worst - best) if worst != best else Decimal(0)

    a, b = position(ours), position(other)
    lo, hi = sorted((a, b))
    label = t["strip"].format(ours=figure_text(ours["figure"]), other=figure_text(other["figure"]),
                               label=other_label, side=t["side"])
    dots = "".join(f'<i class="m rest" style="inset-inline-start:{position(s):.1%}"></i>'
                   for s in metric["systems"] if s is not ours and s is not other)
    return (f'<span class="xs-strip" role="img" aria-label="{escape(label)}">'
            f'<span class="better">{ARROW}{t["better"]}</span><span class="track"></span><span class="worse-end"></span>'
            f'<span class="gap" style="inset-inline-start:{lo:.1%};inline-size:{hi - lo:.1%}"></span>{dots}'
            f'<i class="m other" style="inset-inline-start:{b:.1%}"></i><i class="m ours" style="inset-inline-start:{a:.1%}"></i></span>')


def signed(value, places):
    return f"{Decimal(str(value)):+.{places}f}".replace("-", "\u2212")


def bounds(interval, places):
    return ltr(f"[{signed(interval[0], places).lstrip('+')}, {signed(interval[1], places).lstrip('+')}]")


def lead_star_text(star, t, lang):
    """The words behind "We lead*" (Shay 12-17): the paired interval of the difference, or else both published intervals."""
    vs, places = escape(localized(star["vs"], lang)), star["places"]
    if star["paired"]:
        lo, hi = (signed(x, places) for x in star["interval"])
        return escape(t["lead_star_paired"]).format(vs=ltr(vs), d=ltr(signed(star["difference"], places)),
                                                    lo=ltr(lo), hi=ltr(hi))
    if star["ours"] and star["other"]:
        return escape(t["lead_star_overlap"]).format(vs=ltr(vs), d=ltr(signed(star["difference"], 2)),   # as the figures: 2 places
                                                     ours=bounds(star["ours"], places), other=bounds(star["other"], places))
    return escape(t["lead_star_unknown"])


def figure_with_details(system, lang):
    if not system:
        return DASH
    cell = system["figure"]
    value = ltr(figure_text(cell))
    if system.get("summary_overlap"):
        value += overlap_star(TEXT[lang])
    if cell.get("interval"):
        labels = tables.STR[lang]
        value += main_sets.icon(labels["cell_more_other"], tables.detail(labels, cell, places=system["interval_places"]))
    return value


def detail_table(headers, body, label):
    head = "".join(f'<th scope="col">{header}</th>' for header in headers)
    return (f'<div class="tablewrap" tabindex="0" role="region" aria-label="{escape(label)}">'
            f'<table aria-label="{escape(label)}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def detail(row, t, lang):
    metric = row["metric"]
    comparison = t["comparison_system"] if row["neutral_comparison"] else t["best_other"]
    out = []
    if len(row["metrics"]) > 1:
        parts = []
        for part in row["metrics"]:
            label = escape(part["label"][lang])
            if part is metric:
                label = f'<span class="xs-primary" aria-label="{t["primary"]}">✦</span> {label}'
            other = part["other"]
            best = (f'{ltr(localized(other["name"], lang))} <b>{figure_with_details(other, lang)}</b>' if other else DASH)
            parts.append(f'<tr><th scope="row">{label}</th><td class="num">{figure_with_details(part["ours"], lang)}</td>'
                         f'<td>{place_text(part, t)}{overlap_text(part["ours"], lang)}</td><td>{best}</td></tr>')
        out.append(f'<h4>{t["all_metrics"]}</h4>' + detail_table(
            (t["metric"], "HeOCR", t["place"], comparison), "".join(parts), t["all_metrics"]))
    if metric and metric["systems"]:
        systems = []
        for system in metric["listed"]:
            name = ltr(localized(system["name"], lang))
            disclosure = []
            if system["overlap"]:
                name += f'<span class="xs-star" aria-label="{t["overlap"]}">*</span>'
                disclosure.append("* " + localized(system["overlap"], lang))
            if system["note"]:
                disclosure.append(localized(system["note"], lang))
            if disclosure:
                body = "<br>".join(map(escape, disclosure))
                name += main_sets.icon(main_sets.TEXT[lang]["about"], f'<small class="benchmark-fraction">{body}</small>')
            attrs = ' class="ours"' if system["heocr"] else ""
            systems.append(f'<tr{attrs}><td>{system.get("rank", DASH)}{overlap_text(system, lang)}</td><th scope="row">{name}</th>'
                           f'<td class="num">{figure_with_details(system, lang)}</td></tr>')
        out.append(f'<h4>{t["primary_systems"]}</h4>' + detail_table(
            (t["place"], t["system"], t["result"]), "".join(systems), t["primary_systems"])
                   + main_sets.ours_legend(lang, sum(system["heocr"] for system in metric["listed"])))
    notes = [localized(note, lang) for note in row["notes"]]
    if metric and metric["ours"] and metric["other"] and not all(s["figure"].get("interval") for s in (metric["ours"], metric["other"])):
        notes.append(t["no_interval"])
    if notes:
        body = "".join(f'<p>{escape(note)}</p>' for note in notes)
        out.append(main_sets.rel.notes_details(t["notes"], body, "table"))
    out.append(f'<a class="xs-tofull" href="#{escape(row["detail_id"])}">{DOWN}{t["to_full"].format(name=ltr(row["name"]))}</a>')
    return f'<div class="xs-detail">{"".join(out)}</div>'


def row_html(row, t, lang, prefix="xs"):
    status, metric = row["status"], row["metric"]
    state_label = escape(localized(row["status_label"], lang)) if row["status_label"] else t[status]
    other_label = t["comparison_system"] if row["neutral_comparison"] else t["best_other"]
    if status == "measured" and row["neutral_comparison"] and metric["other"]:
        state_label = t["measured_result"]
    if status == "lead":
        if metric["other"]["rank"] == 1:
            state_label = t["tie"]
        else:
            other_label = t["runner_up"]
            if row.get("lead_star"):
                state_label += note_marker(t["lead_star_label"], lead_star_text(row["lead_star"], t, lang), star=True)
    description = escape(localized(row["description"] or "", lang))
    primary_label = metric["label"][lang] if metric else ""
    figure_label = f'{row["metric_name"][lang]} ({primary_label})' if row["metric_name"] else primary_label
    tag = ""
    if row["part_count"] > 1 or len(row["metrics"]) > 1:
        label = t["parts"].format(n=row["part_count"]) if row["part_count"] else t["metrics"].format(n=len(row["metrics"]))
        tip = f' title="{escape(t["primary_part"].format(label=primary_label))}"' if primary_label else ""
        tag = f'<span class="xs-tag parts"{tip}>{label}</span>'
    bench_note = "".join(f'<span class="xs-note-line">{part}</span>' for part in (description, tag) if part)
    bench = (f'<span class="xs-bench"><span class="xs-name">{ltr(row["name"])}'
             f'{note_marker(t["note"], bench_note)}</span></span>')
    ours = f'<span class="xs-ours"><span class="xs-figure">{DASH}</span></span>'
    place = f'<span class="xs-place">{DASH}</span>'
    other = ""
    if status not in ("none", "excluded"):
        disclosure = overlap_text(metric["ours"], lang)
        version = ltr(row["ours"]["version"])
        version_html = (f'<span class="xs-tag older">{t["older"].format(v=version)}</span>'
                        if row["flags"]["older_version"] else t["version"].format(v=version))
        if row["defaults"] and not row["flags"]["older_version"] and row["ours"]["version"] not in localized(row["ours"]["name"], "en"):
            # the figure is a separate model's, not a mode of the release: the release number is the defaults' only
            version_html = t["defaults_version"].format(v=version)
        if disclosure and not row["flags"]["older_version"]:
            version_html = ltr(localized(row["ours"]["name"], lang))
        lines = [f'<b>{escape(figure_label)}</b> · {t[metric["direction"]]}', version_html]
        if disclosure:
            lines.append(disclosure)
        elif row["flags"]["overlap"]:
            lines.append(f'* {t["overlap"]}')
        if row["ours"].get("note"):
            lines.append(escape(localized(row["ours"]["note"], lang)))
        figure_note = "".join(f'<span class="xs-note-line">{line}</span>' for line in lines)
        best_row = ""
        if row["defaults"]:                        # the figure is a released model's or mode's: name it, and keep the defaults in sight
            best_row = (f'<span class="xs-row-name">{ltr(localized(row["ours"]["name"], lang))}</span>'
                        f'<span class="xs-defaults">{t["defaults"].format(figure=ltr(figure_text(row["defaults"])))}</span>')
        if row.get("beside"):
            beside = localized(row["beside"]["label"], lang).format(figure=ltr(figure_text(row["beside"]["figure"])))
            best_row += f'<span class="xs-defaults">{beside}</span>'
        ours = (f'<span class="xs-ours"><span class="xs-figure"><span class="xs-primary" aria-label="{t["primary"]}">✦</span>'
                f'{ltr(figure_text(row["ours"]["figure"]))}'
                f'{note_marker(t["overlap"] if row["flags"]["overlap"] else t["note"], figure_note, star=row["flags"]["overlap"])}'
                f'</span>{best_row}</span>')
        if metric["other"]:
            place = f'<span class="xs-place">{place_text(metric, t)}</span>'
            best = row["best_other"]
            other = (f'<span class="xs-other"><span class="xs-label">{other_label}</span>'
                     f'<span class="xs-sys">{ltr(localized(best["name"], lang))} <b>{ltr(figure_text(best["figure"]))}</b></span></span>')
        elif disclosure:
            place = f'<span class="xs-place">{place_text(metric, t)}</span>'
    mark = f'<span class="xs-status {status}"><i aria-hidden="true"></i>{state_label}</span>'
    summary = (f'<summary><span class="xs-row">{mark}{bench}{ours}{place}'
               f'<span class="xs-gapcol">{strip(row, t, other_label)}{other}</span>'
               f'<span class="xs-open" title="{t["details"]}">{CHEV}</span></span></summary>')
    return f'<li class="xs-item" id="{prefix}-{escape(row["id"])}"><details name="{prefix}">{summary}{detail(row, t, lang)}</details></li>\n'


def card(rows, lang, *, prefix="xs", text=None):
    """``prefix`` keeps a second card's ids and open-one-at-a-time group apart; ``text`` overrides labels (our sets' card)."""
    t = {**TEXT[lang], **(text or {})}
    key = (f'<ul class="xs-key"><li><span class="xs-primary">✦</span>{t["primary"]}</li>'
           + (f'<li><span class="xs-star">*</span>{t["overlap"]}</li>' if any(row["flags"]["overlap"] for row in rows) or prefix == "xs" else "")
           + (f'<li>{t["key_lead_star"]}</li>' if any(row.get("lead_star") for row in rows) else "")
           + f'<li>{t["key_close"]}</li><li>{t["key_rank"]}</li><li>{t["key_scale"]}</li></ul>')
    cols = (f'<div class="xs-cols" aria-hidden="true"><span>{t["standing"]}</span><span>{t["benchmark"]}</span>'
            f'<span>HeOCR <span class="xs-primary">✦</span></span><span>{t["place"]}</span><span></span></div>')
    items = "".join(row_html(row, t, lang, prefix) for row in rows)
    return (f'<div class="xs" role="region" aria-labelledby="{prefix}-title"><div class="xs-head">'
            f'<h3 id="{prefix}-title"><span class="bb" data-tag="h3 · summary">{t["title"]}</span></h3>{key}</div>'
            f'{cols}<ul class="xs-list">\n{items}</ul></div>\n')

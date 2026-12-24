"""Our held-out sets at a glance (Shay 12-10): the external benchmarks' summary card, row for row, for our own sets.

Each set becomes one card in the external summary's format and goes through the same summary and the same renderer
(``four_tables.external_summaries``, ``ext_summary.card``): standing chip (same rule: first, or published intervals
that meet the best other's, or behind), ✦ main figure, place, the gap strip, the best other system, markers and the
expanding detail. The figures are the rows the set's own full table on this page draws; the main figure is the column
that table ranks by. Handwriting, Office and PDF files are cards already and go in as they are.
"""
from __future__ import annotations

import json
import re
from html import unescape
from pathlib import Path

import ext_summary

LEAD_DIFFERENCES = Path(__file__).resolve().parents[1] / "benchmarks" / "lead-differences.json"


def lead_differences(kind):
    """Eval's paired intervals of the difference, heocr minus the best other system, per card (Shay 12-17: what the
    asterisk of "We lead*" shows). ``kind``: "glance" (keyed by our set's key) or "external" (by card id)."""
    if not LEAD_DIFFERENCES.exists():
        return {}
    return json.loads(LEAD_DIFFERENCES.read_text(encoding="utf-8")).get(kind, {})

TEXT = {
    "en": {"title": "At a glance", "benchmark": "Set", "to_full": "The full table: {name}"},
    "he": {"title": "במבט אחד", "benchmark": "קבוצה", "to_full": "לטבלה המלאה: {name}"},
}


def plain(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html or ""))).strip()


def interval_of(figure):
    detail = figure.get("detail") if isinstance(figure.get("detail"), dict) else {}
    interval = figure.get("interval") or detail.get("interval")
    return [float(interval[0]), float(interval[1])] if interval else None


def card_from_table(spec, table, version):
    """A card in external-benchmarks.json's shape from the rows a table on this page drew (values in percent)."""
    column, rows = spec["column"], []
    has_defaults = any(row["id"] == "heocr-defaults" for row in table["rows"])       # beside it stands a row with a print kind chosen
    for row in table["rows"]:
        figure = row["figures"].get(column, {})
        if "value" not in figure:
            continue
        cell = {"value": round(float(figure["value"]) * spec["scale"], 4)}
        interval = interval_of(figure)
        if interval:
            cell["interval"] = interval
        mode = bool(row.get("ours")) and (row.get("best_model") or (has_defaults and row["id"] != "heocr-defaults"))
        entry = {"name": f"heocr {version}" if row.get("ours") and not mode else plain(row["name"]) + (f', {row["tag"]}' if mode and row.get("tag") else ""),
                 "ours": bool(row.get("ours")) and not mode, "heocr_model": mode, "cells": [cell]}
        note = plain(" ".join(row.get("notes") or []))
        if note:
            entry["note"] = note
        rows.append(entry)
    label = {"he": spec["metric"], "en": spec["metric"]}
    return {"id": spec["anchor"], "name": spec["title"], "description": spec["description"],
            "results": {"columns": [{"label": label, "higher": table["higher"]}], "rows": rows, "interval_places": 1,
                        **({"release": version} if "release" in spec else {})}}


def section(lang, version, specs, rendered, summaries):
    """``summaries``: four_tables.external_summaries (the external card's own summary)."""
    cards, differences = [], lead_differences("glance")
    for spec in specs:
        if spec.get("card"):
            card = {**spec["card"], "description": spec["description"]}
        else:
            card = card_from_table(spec, rendered[(lang, spec["table"])], spec.get("release", version))
        if spec["key"] in differences:
            card = {**card, "lead_difference": differences[spec["key"]]}
        cards.append((spec, card))
    rows = []
    for (spec, card), summary in zip(cards, summaries([card for _, card in cards], version)):
        summary.update(id=spec["key"], name=spec["title"], detail_id=spec["anchor"], metric_name=None, part_count=0)
        summary["flags"]["several_parts"] = False
        rows.append(summary)
    return (f'<section id="at-a-glance" class="wrap glance-wrap">'
            f'{ext_summary.card(rows, lang, prefix="xso", text=TEXT[lang])}</section>\n')

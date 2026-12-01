"""Read the evaluation owner's release-safe aggregate bundle, pinned by byte digest."""

from __future__ import annotations

import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

SCHEMA = "heocr.benchmark.scores.v1"
PMOD_OPEN_V0_DOI_URL = "https://doi.org/10.5281/zenodo.24505278"
VIEW_IDS = ("all", "filtered")
CARRIER_IDS = ("pooled", "archive", "phone-a", "issuer-render", "issuer-scan", "phone-b", "scanner")
PRIVATE_CARRIER_IDS = {"phone-a": "iphone", "phone-b": "pixel"}
LEGACY_CARRIERS = tuple(PRIVATE_CARRIER_IDS.get(key, key) for key in CARRIER_IDS)


def require(condition, where):
    if not condition:
        raise ValueError(f"Invalid release data at {where}")


def fields(value, names, where):
    require(isinstance(value, dict) and value.keys() == set(names.split()), where)


def count(value, where, minimum=0):
    require(type(value) is int and value >= minimum, where)


def number(value, where, *, signed=False):
    require(type(value) in (Decimal, int) and (signed or 0 <= value), where)


def interval(value, where, *, signed=False):
    require(isinstance(value, list) and len(value) == 2, where)
    lo, hi = value
    number(lo, where, signed=signed)
    number(hi, where, signed=signed)
    require(lo <= hi, where)


def reader_names(rows):
    require(isinstance(rows, list) and bool(rows), "readers")
    names = {}
    for row in rows:
        fields(row, "id label", "reader")
        key, label = row["id"], row["label"]
        require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_.-]+", key), "reader id")
        require(isinstance(label, str) and 0 < len(label) <= 96 and label.isprintable(), "reader label")
        require(key not in names and label not in names.values(), "unique readers")
        names[key] = label
    return names


def open_row(row, names):
    fields(row, "reader cer chars edits wer words word_edits missed_numbers ref_numbers", "open result")
    require(isinstance(row["reader"], str) and row["reader"] in names, "open reader id")
    for key in ("chars", "words"):
        count(row[key], key, minimum=1)
    for key in ("edits", "word_edits", "missed_numbers", "ref_numbers"):
        count(row[key], key)
    require(row["missed_numbers"] <= row["ref_numbers"], "numeric misses")
    for key, numerator, denominator in (("cer", "edits", "chars"), ("wer", "word_edits", "words")):
        number(row[key], key)
        exact = Decimal(row[numerator]) / row[denominator]
        require(abs(row[key] - exact) < Decimal("1e-12"), key)
    return {**row, "reader_id": row["reader"], "reader": names[row["reader"]]}


def open_panel(value, names):
    required = set("aggregate_sha256 carriers category_order dataset issue_clusters line_cer metric pages score_scope view_labels views".split())
    require(isinstance(value, dict) and required <= value.keys() <= required | {"decision", "sources"}, "modern_print")
    require(value["category_order"] == 1 and value["metric"] == "page_cer" and value["line_cer"] is None, "registered metric")
    count(value["pages"], "registered pages", minimum=1)
    count(value["carriers"], "registered carriers", minimum=1)
    count(value["issue_clusters"], "issue_clusters", minimum=1)
    fields(value["views"], " ".join(VIEW_IDS), "registered views")
    views = {}
    panel = None
    for view_id in VIEW_IDS:
        groups = value["views"][view_id]
        legacy = isinstance(groups, dict) and groups.keys() == set(LEGACY_CARRIERS)
        keys = LEGACY_CARRIERS if legacy else CARRIER_IDS
        fields(groups, " ".join(keys), "view carrier coverage")
        views[view_id] = {}
        for group_id, source_key in zip(CARRIER_IDS, keys, strict=True):
            group = groups[source_key]
            fields(group, "carriers readers", "carrier result")
            count(group["carriers"], "carriers")
            rows = group["readers"]
            require(isinstance(rows, list) and (len(rows) >= 2 if group["carriers"] else not rows), "panel size")
            if not rows:
                views[view_id][group_id] = {"carriers": 0, "readers": []}
                continue
            rows = [open_row(row, names) for row in rows]
            reader_ids = {row["reader_id"] for row in rows}
            require(len(reader_ids) == len(rows) and (panel is None or panel == reader_ids), "open reader panel")
            panel = reader_ids
            views[view_id][group_id] = {"carriers": group["carriers"], "readers": rows}
        actual = sum(groups[key]["carriers"] for key in keys if key != "pooled")
        require(actual == groups["pooled"]["carriers"] == value["carriers"], "carrier census")
    return {"pages": value["pages"], "carriers": value["carriers"], "views": views}


def closed_panel(value, names):
    fields(value, "benchmark field_value_occurrences metric paddle_status page_cer pages readers reports score_scope", "closed aggregate")
    require(value["metric"] == "field_recall_pct" and value["page_cer"] is None, "closed metric")
    for key in ("pages", "reports", "field_value_occurrences"):
        count(value[key], key, minimum=1)
    rows = []
    seen = set()
    require(isinstance(value["readers"], list) and bool(value["readers"]), "closed reader rows")
    for row in value["readers"]:
        required = {"reader", "hits", "field_recall_pct", "ci95"}
        paired = {"delta_vs_rivok_full_pp", "paired_ci95_vs_rivok_full"}
        require(isinstance(row, dict) and row.keys() in (required, required | paired), "closed result")
        key = row["reader"]
        # The closed (welfare) panel is not rendered and keeps its v0 reader ids.
        require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_.-]+", key) and key not in seen, "closed reader id")
        seen.add(key)
        count(row["hits"], "hits")
        number(row["field_recall_pct"], "field recall")
        exact = Decimal(row["hits"] * 100) / value["field_value_occurrences"]
        require(0 <= exact <= 100 and abs(row["field_recall_pct"] - exact) < Decimal("1e-12"), "field recall")
        interval(row["ci95"], "field recall interval")
        require(row["ci95"][1] <= 100, "field recall interval")
        if paired <= row.keys():
            number(row["delta_vs_rivok_full_pp"], "paired change", signed=True)
            interval(row["paired_ci95_vs_rivok_full"], "paired interval", signed=True)
        rows.append({**row, "reader": names.get(key, key)})
    return {
        "pages": value["pages"], "reports": value["reports"],
        "field_value_occurrences": value["field_value_occurrences"], "results": rows,
    }


def validate(data):
    fields(data, "schema readers modern_print welfare_reports", "release")
    require(data["schema"] == SCHEMA, "schema")
    names = reader_names(data["readers"])
    return {"open": open_panel(data["modern_print"], names), "closed": closed_panel(data["welfare_reports"], names)}


def load_hosted(path: Path, sha256: str):
    """Hosted-reader C1 bundle (eval #1937): same counts per reader, pooled over the 56 original-equivalent inputs."""
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha256, "hosted SHA-256")
    data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_keys)
    require(data.get("schema") == SCHEMA and "modern_print_hosted" in data, "hosted schema")
    value = data["modern_print_hosted"]
    names = reader_names(value["readers"])
    require(not any(key.startswith("heocr") for key in names), "no HeOCR lane on the hosted scope")
    views = {}
    for view in VIEW_IDS:
        rows = [open_row(row, names) for row in value["views"][view]["pooled"]["readers"]]
        require({row["reader_id"] for row in rows} == names.keys(), "hosted panel")
        views[view] = rows
    return {"carriers": value["carriers"], "views": views, "notes": value.get("notes") or {}}


PBYH_SCHEMA = "heocr.benchmark.pbyh.v0"


def pbyh_reader(row):
    require(isinstance(row, dict) and row.get("status") in ("scored", "not_run"), "pbyh reader")
    require(isinstance(row.get("id"), str) and re.fullmatch(r"[A-Za-z0-9_.-]+", row["id"]), "pbyh reader id")
    require(isinstance(row.get("label"), str) and 0 < len(row["label"]) <= 96, "pbyh reader label")
    if row["status"] == "not_run":
        require(isinstance(row.get("reason"), str) and row["reason"], "pbyh not-run reason")
        return {"id": row["id"], "label": row["label"], "status": "not_run", "reason": row["reason"]}
    for key in ("chars", "words"):
        count(row[key], key, minimum=1)
    for key in ("edits", "word_edits"):
        count(row[key], key)
    paired = row.get("paired_vs_heocr")
    if paired is not None:
        fields(paired, "delta_pct ub975_pct", "pbyh paired bound")
        number(paired["delta_pct"], "pbyh paired change", signed=True)
        number(paired["ub975_pct"], "pbyh paired bound", signed=True)
    return {key: row[key] for key in ("id", "label", "status", "edits", "chars", "word_edits", "words")} | {
        "paired": paired}


def load_pbyh(path: Path, sha256: str):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha256, "PBY-H SHA-256")
    data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_keys)
    require(isinstance(data, dict) and data.get("schema") == PBYH_SCHEMA, "PBY-H schema")
    for key in ("pages", "works", "scored_lines", "masked_lines", "chars"):
        count(data[key], key, minimum=0)
    readers = [pbyh_reader(row) for row in data["readers"]]
    scored = [row for row in readers if row["status"] == "scored"]
    require(sum(row["id"].startswith("heocr-") and row["paired"] is None for row in scored) == 1,
            "one HeOCR candidate row")
    require(all(row["paired"] is not None for row in scored if not row["id"].startswith("heocr-")),
            "PBY-H comparators carry paired bounds")
    require(all(row["chars"] == data["chars"] for row in scored), "PBY-H shared denominator")
    return {key: data[key] for key in ("dataset", "stratum", "pages", "works", "scored_lines", "masked_lines",
                                       "chars")} | {"readers": readers}


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), "duplicate JSON key")
    return obj


def reject_constant(_value):
    raise ValueError("Nonfinite number in release data")


def load(path: Path, sha256: str):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha256, "SHA-256")
    data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_keys)
    return validate(data)


ROW_NOTES_SCHEMA = "heocr.benchmark.c1.row_notes.v1"
# The reference line-order caveat shown beside every public C1 v0 (P-mod-open v0) figure: eval's wording, byte for byte
# (restricted-eval#2628, records/eval_c1_v0_reference_order_ruling_2026-12-01 §3).
C1_ORDER_NOTE = {
    "en": "Reference line order: on 16 of the 31 pages, the reference may order some lines across columns or margins rather than in reading order (an automatic flag, which also catches tables). The effect hasn't been measured; it may affect page-level scores and comparisons between readers that order text differently.",
    "he": "סדר השורות בטקסט הייחוס: ב־16 מתוך 31 העמודים ייתכן שחלק מהשורות מסודרות לרוחב טורים או שוליים ולא בסדר הקריאה (סימון אוטומטי, שמסמן גם טבלאות). ההשפעה לא נמדדה; היא עשויה להשפיע על ציון העמוד ועל השוואה בין קוראים שמסדרים טקסט באופן שונה.",
}


def load_row_notes(path: Path, sha256: str, scores_sha256: str):
    """Eval-passed notes that must render with the C1 rows. They name the exact scores file they apply to."""
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha256, "row notes SHA-256")
    data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_keys)
    require(isinstance(data, dict) and data.get("schema") == ROW_NOTES_SCHEMA, "row notes schema")
    require(data.get("applies_to_sha256") == scores_sha256, "row notes apply to another scores file")
    rows, table = data.get("rows"), data.get("table")
    require(isinstance(rows, dict) and all(isinstance(row, dict) and isinstance(row.get("note"), str)
                                           and row["note"].strip() for row in rows.values()), "row notes rows")
    require(isinstance(table, list) and bool(table) and all(isinstance(note, str) and note.strip() for note in table),
            "row notes table")
    return {"rows": rows, "table": table}


UNIFIED_SCHEMA = "heocr.unified_unpointed_print.v1.public"


def load_unified(path: Path, sha256: str):
    """Scorer's unified unpointed-print summary. The site shows its figures and notes as they are, and computes
    nothing, so the file must already list the figures in ascending order, with readers without one after them."""
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha256, "SHA-256")
    data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_keys)
    require(isinstance(data, dict) and data.get("schema") == UNIFIED_SCHEMA, "unified schema")
    for key in ("note", "settings_note", "interval"):
        require(isinstance(data.get(key), str) and data[key].strip(), "unified " + key)
    rows = data.get("readers")
    require(isinstance(rows, list) and bool(rows), "unified readers")
    ids, figures, without = set(), [], False
    for row in rows:
        require(isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"] not in ids, "unified reader id")
        ids.add(row["id"])
        require(isinstance(row.get("label"), str) and row["label"].strip(), "unified reader label")
        require("note" not in row or isinstance(row["note"], str) and row["note"].strip(), "unified row note")
        value, ci = row.get("unified_cer"), row.get("ci95")
        if value is None:
            require(ci is None and "note" not in row and isinstance(row.get("reason"), str) and row["reason"].strip(),
                    "unified reader without a figure")
            without = True
            continue
        require(not without, "unified figures come first")
        figures.append(rate(value, "unified figure"))
        if ci is not None:
            require(isinstance(ci, list) and len(ci) == 2, "unified interval")
            require(rate(ci[0], "unified interval") <= rate(ci[1], "unified interval"), "unified interval order")
    require(bool(figures) and figures == sorted(figures), "unified figures ascend")
    return {key: data[key] for key in ("note", "settings_note", "interval", "readers")}


PBYH_POINTED_SCHEMA = "heocr.benchmark.pbyh.v01.pointed"


def rate(value, label, *, upper=Decimal(5)):
    require(isinstance(value, Decimal) and Decimal(0) <= value <= upper, label)
    return value


def load_pbyh_pointed(path: Path, sha256: str):
    """PBY-H v0.1 pointed rows (eval restricted-eval#1969): rates only, one HeOCR candidate."""
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha256, "PBY-H pointed SHA-256")
    data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_keys)
    require(isinstance(data, dict) and data.get("schema") == PBYH_POINTED_SCHEMA, "PBY-H pointed schema")
    scope = data["scope"]
    for key in ("pages", "works", "lines", "masked_lines"):
        count(scope[key], key, minimum=0)
    candidate = data["candidate"]["name"]
    rows = []
    for row in data["rows"]:
        require(isinstance(row.get("reader"), str) and 0 < len(row["reader"]) <= 96, "pointed reader")
        require(isinstance(row.get("lane"), str) and re.fullmatch(r"[A-Za-z0-9_.-]+", row["lane"]), "pointed lane")
        rows.append({
            "reader": row["reader"], "lane": row["lane"],
            "cer": rate(row["cer_kept"], "pointed CER"), "cer_letters": rate(row["cer_consonantal"], "letters CER"),
            "wer": rate(row["wer_kept"], "pointed WER"), "mark_recall": rate(row["mark_recall"], "mark recall", upper=Decimal(1)),
            "candidate": row["candidate_relative_change"] is None,
        })
    require(sum(row["candidate"] for row in rows) == 1, "one pointed candidate")
    require(next(row for row in rows if row["candidate"])["reader"] == candidate, "pointed candidate name")
    require(len({row["lane"] for row in rows}) == len(rows), "unique pointed lanes")
    return {"pages": scope["pages"], "works": scope["works"], "lines": scope["lines"],
            "masked_lines": scope["masked_lines"], "drive_not_run": "not run" in str(data.get("drive", "")),
            "rows": rows}


PBYH_V1_SCHEMA = "heocr.benchmark.pbyh.v1.unpointed"


def percent(value, label):
    require(isinstance(value, str) and re.fullmatch(r"\d{1,3}\.\d{2}", value), label)
    return Decimal(value)


def load_pbyh_v1(path: Path, sha256: str):
    """PBY-H v1 unpointed rows (approved draft, restricted-eval PR 2046): version B decides, version A is beside it.

    Values are the draft's rounded percentages, stored as text so they are never re-rounded."""
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha256, "PBY-H v1 SHA-256")
    data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_keys)
    require(isinstance(data, dict) and data.get("schema") == PBYH_V1_SCHEMA, "PBY-H v1 schema")
    for key in ("pages", "works", "books", "lines", "masked_lines"):
        count(data[key], key, minimum=1)
    require(data["masked_lines"] < data["lines"], "PBY-H v1 masked lines")
    readers = []
    for row in data["readers"]:
        require(isinstance(row.get("id"), str) and re.fullmatch(r"[A-Za-z0-9_.-]+", row["id"]), "pbyh v1 reader id")
        require(isinstance(row.get("label"), str) and 0 < len(row["label"]) <= 96, "pbyh v1 reader label")
        require(row.get("status") in ("scored", "not_run") and isinstance(row.get("heocr"), bool), "pbyh v1 status")
        if row["status"] == "not_run":
            require(isinstance(row.get("reason"), str) and row["reason"], "pbyh v1 not-run reason")
            readers.append({"id": row["id"], "label": row["label"], "status": "not_run", "heocr": row["heocr"]})
            continue
        item = {"id": row["id"], "label": row["label"], "status": "scored", "heocr": row["heocr"],
                "cer_b": percent(row["cer_b"], "pbyh v1 CER B"), "cer_a": percent(row["cer_a"], "pbyh v1 CER A"),
                "a_pages": row.get("cer_a_pages")}
        for key in ("ci_work", "ci_book"):
            lo, hi = (percent(x, f"pbyh v1 {key}") for x in row[key])
            require(lo <= item["cer_b"] <= hi, f"pbyh v1 {key} brackets the rate")
            item[key] = (row[key][0], row[key][1])
        require(item["a_pages"] is None or count(item["a_pages"], "pbyh v1 pages", minimum=1) is None, "pbyh v1 A pages")
        readers.append(item)
    require(len({row["id"] for row in readers}) == len(readers), "unique pbyh v1 readers")
    return {key: data[key] for key in ("dataset", "pages", "works", "books", "lines", "masked_lines")} | {
        "readers": readers}

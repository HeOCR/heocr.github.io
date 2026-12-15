"""Numeric-only projection of the approved aggregate inventory. Never copy names or notes."""

import hashlib
import json
from pathlib import Path

SNAPSHOT = Path(__file__).with_name("lab_counts.json")
AS_OF = "2026-12-15"
# The digest binds row order as well as contents. Review mappings before accepting a new file.
APPROVED = "2731bba5787385f7c4f1eb8dca4e65e78400c0ed8a47fbde9544b2cbff9cb306"

# Source group, split, display fields, generic labels. No work, writer or set identifiers.
ROWS = (
    ("handwriting", "TEST", "lines writers", "שורות כתב יד", "Handwriting lines"),
    ("handwriting", "TEST", "pages lines", "כתבי יד היסטוריים", "Historic handwriting"),
    ("handwriting", "DEV", "pages lines page_clusters", "בחירת גרסה", "Reader selection"),
    ("handwriting", "DEV", "pages lines", "מתוך קבוצת הבחירה", "Subset of selection panel"),
    ("handwriting", "DEV", "lines writers", "כתב יד של מבוגרים · א", "Adult sample A"),
    ("handwriting", "DEV", "lines writers", "כתב יד של מבוגרים · ב", "Adult sample B"),
    ("handwriting", "DEV", "pages lines", "דפים היסטוריים", "Historic pages"),
    ("handwriting", "DEV", "lines documents", "כתב יד של ילדים", "Children’s handwriting"),
    ("mobile", "DEV", "pages lines page_clusters", "בחירת קורא לאנדרואיד", "Android reader selection"),
    ("forms", "DEV", "form_families target_lines_per_side", "טפסים במילוי ידני", "Hand-filled forms"),
    ("forms", "TEST", "form_families target_lines_per_side", "טפסים במילוי ידני", "Hand-filled forms"),
    ("print", "DEV", "pages lines page_clusters scored_lines masked_lines", "דפוס מנוקד", "Pointed print"),
    ("print", "DEV", "lines printings", "כתב רש״י", "Rashi script"),
    ("tables", "DEV", "pages", "טבלאות סטטיסטיות", "Statistical tables"),
    ("tables", "DEV", "pages table_families verified_cells", "אימות תאים", "Cell verification"),
    ("tables", "DEV", "pages variants pages_per_variant", "הדפסה וסריקה", "Print and scan"),
    ("tables", "TEST", "pages print_and_scan_pages simulated_pages", "טבלאות סרוקות", "Scanned tables"),
    ("print", "TEST", "pages documents publishers", "אתרים ומסמכים", "Websites and documents"),
)

# A repeated panel is displayed in context, never summed across tracks or with its subset.
TRACK_ROWS = {
    "handwriting": range(8),
    "nc": range(8),
    "mobile": (8,),
    "forms": (9, 10),
    "pointed": (11,),
    "historical": (12,),
    "tables": (13, 14, 15, 16),
    "modern": (17,),
}


def project(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != APPROVED:
        raise ValueError("Unapproved Lab inventory or changed ordering")
    data = json.loads(raw)
    if data["schema"] != "heocr.lab-public-counts.v1" or data["as_of"] != AS_OF:
        raise ValueError("Unexpected Lab counts schema")
    result = []
    for record, (group, split, fields, *_) in zip(data["sets"], ROWS, strict=True):
        if (record["group"], record["split"]) != (group, split):
            raise ValueError("Unexpected group or split")
        result.append({key: record[key] for key in fields.split()})
    validate(result)
    return result


def validate(rows):
    for values, (_, _, fields, *_) in zip(rows, ROWS, strict=True):
        if not isinstance(values, dict) or set(values) != set(fields.split()):
            raise ValueError("Unexpected Lab count fields")
        if any(type(n) is not int or n < 0 for n in values.values()):
            raise ValueError("Expected nonnegative integer counts")
    if rows[2] != rows[8] or any(rows[3][k] > rows[2][k] for k in rows[3]):
        raise ValueError("Inconsistent shared selection panel or subset")
    if rows[11]["lines"] != rows[11]["scored_lines"] + rows[11]["masked_lines"]:
        raise ValueError("Inconsistent pointed counts")
    if rows[15]["pages"] != rows[15]["variants"] * rows[15]["pages_per_variant"]:
        raise ValueError("Inconsistent scan variants")
    if rows[16]["pages"] != rows[16]["simulated_pages"] + rows[16]["print_and_scan_pages"]:
        raise ValueError("Inconsistent scan totals")


def groups(track, rows, lang):
    result = {"DEV": [], "TEST": []}
    for idx in TRACK_ROWS.get(track, ()):
        _, split, fields, he, en = ROWS[idx]
        values = {k: rows[idx][k] for k in fields.split()}
        if idx in (4, 5, 7):
            values = {"pages": None, **values}
        if idx == 14:
            values["total_cells"] = None
        result[split].append(((he, en)[lang], values))
    if track == "mobile":
        result["DEV"].append(
            (("כתב יד מודרני סינתטי", "Synthetic modern handwriting")[lang], {"lines": None})
        )
    return result

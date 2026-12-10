"""Read previously published reader comparisons for the open leaderboard."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTERNAL_SOURCE = ROOT / "benchmarks" / "external-benchmarks.json"
REGISTERED_SOURCE = ROOT / "leaderboard" / "results.json"

# Scope and column labels from the published benchmark cards. Only full set-v1
# subsets and both GlotOCR renders are comparable to the HeOCR figures shown here.
VIEWS = {
    "dictarashi-test": (
        "dictarashi", "Character errors, our measure", "Character errors, authors' scorer",
    ),
    "glotocr-heb": (
        "glotocr", "All 100 sentences · Both renders · Our character error",
        "All 100 sentences · Both renders · Authors’ character error",
    ),
    "rivok-v1-oldbooks": ("rivok", "Old books, ours", "Old books, theirs"),
    "rivok-v1-mixed-he": ("rivok", "Synthetic, ours", "Synthetic, theirs"),
    "rivok-v1-pages": ("rivok", "9 pages, ours", "9 pages, theirs"),
    "omniparse-heb": ("omniparsebench", "Image tests passed (OCR)", None),
}
UNMEASURED = {"churro-ds-heb", "metatr"}


def external_readers():
    cards = {card["id"]: card for card in json.loads(EXTERNAL_SOURCE.read_bytes())}
    groups = {}
    for key, (card_id, main, owner) in VIEWS.items():
        results = cards[card_id]["results"]
        columns = [col["label"]["en"] for col in results["columns"]]
        main_index = columns.index(main)
        owner_index = columns.index(owner) if owner else None
        pdf_index = columns.index("PDF tests passed (text layer, not OCR)") if card_id == "omniparsebench" else None
        rows = []
        for row in results["rows"]:
            if row.get("ours"):
                continue
            score = row["cells"][main_index]
            if score is None or score.get("not_shown"):
                continue
            detail = row.get("overlap", {}) if card_id == "dictarashi" else {}
            name = row["name"]
            if pdf_index is not None:
                pdf_score = row["cells"][pdf_index] or {}
                if not pdf_score.get("not_shown") and "count" in pdf_score:
                    raise ValueError("Review the published OmniParse reader scopes before adding PDF figures")
                if "used in creating and verifying" in row.get("note", {}).get("en", ""):
                    detail = row["note"]
            rows.append({
                "name": name,
                "score": score,
                "owner": row["cells"][owner_index] if owner_index is not None else None,
                "detail": detail,
            })
        groups[key] = (card_id, rows)
    return groups


def registered_readers():
    """Two earlier P-mod-open v0 figures with input scopes distinct from intake."""
    data = json.loads(REGISTERED_SOURCE.read_bytes())
    benchmark = data["benchmark"]
    if benchmark["dataset"] != "HeOCR/p-mod-open-v0" or benchmark["carriers"] != 65:
        raise ValueError("The published registered board no longer contains P-mod-open v0")
    rows = {row["id"]: row for row in data["rows"]}
    for key in ("paddle", "claude-haiku-4-5-v0"):
        row = rows[key]
        counts = row["views"]["filtered"]["pooled"]
        scope = row.get("diagnostic", {}).get("paired_carriers", benchmark["carriers"])
        if scope != (65 if key == "paddle" else 56):
            raise ValueError(f"The registered scope changed for {key}")
        yield row["reader"], row["version"], 100 * counts["edits"] / counts["chars"], scope

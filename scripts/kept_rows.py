"""Turn eval's signed kept-page result for wide-modern into the "kept" block of benchmarks/release-0.4.8.json.

    python scripts/kept_rows.py wide RESULT.json SHA256        # writes release-0.4.8.json["kept"]["wide"]

The result is the scorer's layout (renderings.scan.by_document.lanes[lane][P|O]), reproduced and
signed by eval. Only eval's signed file may be used: the sha256 given must match its bytes.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE = ROOT / "benchmarks" / "release-0.4.8.json"
EARLIER_WIDE_PAGES = 474

# the scorer's lane ids -> the row ids of benchmarks/wide-scan.json
WIDE_LANES = {
    "defaults": "heocr", "rivok-full": "rivok-full", "rivok-lite": "rivok-lite", "rivok-paddle-native": "rivok-paddle",
    "tesseract-best": "tessdata-best", "tesseract-fast": "tessdata-fast", "claude-haiku-5-5": "claude-haiku-5-5",
    "gemini-3-8-flash": "gemini-3-8-flash", "google-vision": "google-vision", "google-docai": "google-docai",
    "openai-gpt-6.1-terra": "gpt-6.1-terra", "mistral-ocr-4": "mistral-ocr-4",
    "heocr-0.4.7": "heocr-0.4.7", "heocr-0.4.6": "heocr-0.4.6",
}
# earlier heocr versions on the same pages: the published wheel each was read with (PyPI)
WHEELS = {
    "heocr-0.4.7": "2de990ea13641defcd284b9c49b1c4976c3004842f6942b3d8f9d86c22fff8b7",
    "heocr-0.4.6": "f9567a423f649b58bf3156af55b9f253a4d11aec79d572800a3a7661b417572e",
}


def wheel_note(site_id):
    version, digest = site_id.split("-", 1)[1], WHEELS[site_id]
    return {"en": f"The published heocr {version} wheel from PyPI (sha256 {digest[:12]}…), on the same pages.",
            "he": f"קובץ ה-wheel של heocr {version} שפורסם ב-PyPI (sha256 {digest[:12]}…), על אותם עמודים."}


def percent(pair):
    return [round(100 * value, 4) for value in pair] if pair else None


# eval, restricted-eval#3191: the three runs emit the same text on the kept scan pages, so their rows are equal
SAME_TEXT = {"en": "heocr 0.4.6, 0.4.7 and 0.4.8 give identical text on these pages.",
             "he": "heocr 0.4.6, 0.4.7 ו-0.4.8 מפיקות טקסט זהה בעמודים האלה."}


def wide_block(result, source):
    view = result["renderings"]["scan"]["by_document"]
    rows = {}
    for lane, site_id in WIDE_LANES.items():
        figures = view["lanes"].get(lane)
        if figures is None:
            continue                                   # not run on the kept pages: no row
        rows[site_id] = {"notes": [wheel_note(site_id)]} if site_id in WHEELS else {}
        for measure in ("P", "O"):
            cell = figures[measure]
            rows[site_id][measure] = {"value": round(100 * cell["value"], 4), "interval": percent(cell["ci95"])}
            if cell.get("adjusted_ci95"):
                rows[site_id][measure]["adjusted"] = percent(cell["adjusted_ci95"])
    missing = set(view["lanes"]) - set(WIDE_LANES)
    assert all(lane.startswith("heocr-") for lane in missing), f"unmapped lanes: {sorted(missing)}"
    block = {"pages": result["kept_pages"], "documents": view["units"], "earlier_pages": EARLIER_WIDE_PAGES,
             "evaluations": result["n_evaluations"], "rows": rows, "source": source}
    ours = [rows.get(r) for r in ("heocr", "heocr-0.4.7", "heocr-0.4.6")]
    if all(ours) and all({m: r[m] for m in ("P", "O")} == {m: ours[0][m] for m in ("P", "O")} for r in ours):
        block["lines"] = [SAME_TEXT]                     # equal figures alone would not say it: eval's record does
    return block


# PBY-H v1 (literature, unpointed): the scorer's lane ids -> the literature table's row keys; heocr lanes -> versions
LIT_LANES = {
    "best": "Tesseract (Best)", "fast": "Tesseract (Fast)", "rivok-full": "Rivok Full", "rivok-lite": "Rivok Lite",
    "paddle": "Rivok Paddle", "google-vision": "Google Vision", "google-docai": "Google Document AI",
    "claude-haiku-5-5": "Claude Haiku 5.5", "gemini-3-8-flash": "Gemini 3.8 Flash", "gpt-6.1-terra": "OpenAI gpt-6.1-terra",
    "mistral-ocr-4": "Mistral OCR 4.1",
}
LIT_OURS = {"heocr-0.4.8-candidate": "0.4.8", "heocr-0.4.7-candidate": "0.4.7", "heocr-0.4.6-candidate": "0.4.6"}
EARLIER_LIT_PAGES = 96


def same_text(versions):
    """The line saying the listed heocr versions read these pages alike (only written when their counts are equal)."""
    names = ", ".join(versions[:-1]) + " and " + versions[-1]
    names_he = ", ".join(versions[:-1]) + " ו־" + versions[-1]
    return {"en": f"heocr {names} give identical text on these pages.", "he": f"heocr {names_he} מפיקות טקסט זהה בעמודים האלה."}


def literature_block(pbyh, pointed, source, pointed_source):
    rows, ours = {}, {}
    for lane, key in LIT_LANES.items():
        if lane in pbyh["lanes"]:
            c = pbyh["lanes"][lane]["consonantal"]
            rows[key] = {"unpointed": {"value": round(100 * c["cer"], 4), "work": percent(c["cer_ci95_by_work"]),
                                       "book": percent(c["cer_ci95_by_book"])}}
            if pbyh["lanes"][lane].get("blocked"):      # images the service refused, among the retained pages
                rows[key]["blocked"] = pbyh["lanes"][lane]["blocked"]
    counts = {}
    for lane, version in LIT_OURS.items():
        c, p = pbyh["lanes"][lane]["consonantal"], pointed["lanes"][lane]["niqqud_kept"]
        counts[version] = (c["edits"], c["chars"], pbyh["lanes"][lane]["kept"]["edits"], p["edits"], p["chars"])
        ours[version] = {
            "unpointed": {"value": round(100 * c["cer"], 4), "evaluations": pbyh["n_evaluations"],
                          "interval": percent(c["cer_ci95_by_work"]), "adjusted_interval": percent(c["adjusted_ci95_by_work"]),
                          "adjusted_of": pbyh["n_evaluations"]},
            "by_book": {"value": round(100 * c["cer"], 4), "evaluations": pbyh["n_evaluations"],
                        "interval": percent(c["cer_ci95_by_book"]), "adjusted_interval": percent(c["adjusted_ci95_by_book"]),
                        "adjusted_of": pbyh["n_evaluations"]},
            "pointed": {"value": round(100 * p["cer"], 4), "evaluations": pointed["n_evaluations"], "interval": percent(p["ci95"]),
                        "adjusted_interval": percent(p["adjusted_ci95"]), "adjusted_of": pointed["n_evaluations"]},
        }
        if "heocr-" + version in WHEELS:
            ours[version]["notes"] = [wheel_note("heocr-" + version)]
    block = {"pages": pbyh["pages"], "books": pbyh["books"], "evaluations": pbyh["n_evaluations"], "earlier_pages": EARLIER_LIT_PAGES,
             "pointed_pages": pointed["pages"], "rows": rows, "ours": ours, "source": source, "pointed_source": pointed_source}
    alike = [v for v in LIT_OURS.values() if counts[v] == counts["0.4.8"]]
    if len(alike) > 1:
        block["lines"] = [same_text(alike)]          # equal edits and characters in every count; eval checks the texts
    return block


UCW_LANES = ("rivok-full", "rivok-lite", "rivok-paddle", "tessdata-best", "tessdata-fast", "claude-haiku-5-5", "gemini-3-8-flash",
             "google-vision", "google-docai", "gpt-6.1-terra", "mistral-ocr-4")
EARLIER_UCW_PAGES = 335


def ucw_block(result, source):
    """UC-W on the retained pages: field recall (already in percent) per reader, and heocr 0.4.8, 0.4.7 and 0.4.6."""
    lanes = result["lanes"]
    rows = {lane: {"value": lanes[lane]["field_recall_pct"], "interval": list(lanes[lane]["ci95"])}
            for lane in UCW_LANES if lane in lanes}          # a reader with no lane in the file gets no row, as before
    ours, hits = {}, {}
    for lane, version in LIT_OURS.items():
        cell = lanes[lane]
        hits[version] = (cell["hits"], cell["blank_pages"])
        ours[version] = {"value": cell["field_recall_pct"], "evaluations": result["n_evaluations"], "interval": list(cell["ci95"])}
        if cell.get("adjusted_ci95"):                          # the file has it for this release only
            ours[version].update(adjusted_interval=list(cell["adjusted_ci95"]), adjusted_of=result["n_evaluations"])
        if "heocr-" + version in WHEELS:
            ours[version]["notes"] = [wheel_note("heocr-" + version)]
    block = {"pages": result["counts"]["pages"], "reports": result["counts"]["reports"], "values": result["counts"]["values"],
             "evaluations": result["n_evaluations"], "earlier_pages": EARLIER_UCW_PAGES, "rows": rows, "ours": ours, "source": source}
    alike = [v for v in LIT_OURS.values() if hits[v] == hits["0.4.8"]]
    if len(alike) > 1:
        block["lines"] = [same_text(alike)]          # equal counts here; eval compared the texts (0 differing pages)
    return block


def checked(path, digest):
    body = Path(path).read_bytes()
    assert hashlib.sha256(body).hexdigest() == digest, "not the signed bytes"
    return json.loads(body), {"path": Path(path).name, "sha256": digest}


def main(argv):
    section, path, digest, *more = argv
    release = json.loads(RELEASE.read_text(encoding="utf-8"))
    if section == "wide":
        block = wide_block(*checked(path, digest))
    elif section == "literature":        # PBY-H kept result, then the release's pointed result (24 pages, not resized)
        (pbyh, source), (pointed, pointed_source) = checked(path, digest), checked(*more)
        block = literature_block(pbyh, pointed, source, pointed_source)
    elif section == "reports":
        block = ucw_block(*checked(path, digest))
    else:
        raise SystemExit(f"not wired: {section}")
    release.setdefault("kept", {})[section] = block
    RELEASE.write_text(json.dumps(release, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])

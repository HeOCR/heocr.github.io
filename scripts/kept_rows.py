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


def main(argv):
    section, path, digest = argv
    body = Path(path).read_bytes()
    assert hashlib.sha256(body).hexdigest() == digest, "not the signed bytes"
    assert section == "wide", "only wide-modern is wired so far"
    release = json.loads(RELEASE.read_text(encoding="utf-8"))
    release.setdefault("kept", {})[section] = wide_block(json.loads(body), {"path": Path(path).name, "sha256": digest})
    RELEASE.write_text(json.dumps(release, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])

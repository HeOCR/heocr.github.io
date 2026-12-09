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
}


def percent(pair):
    return [round(100 * value, 4) for value in pair] if pair else None


def wide_block(result, source):
    view = result["renderings"]["scan"]["by_document"]
    rows = {}
    for lane, site_id in WIDE_LANES.items():
        figures = view["lanes"].get(lane)
        if figures is None:
            continue                                   # not run on the kept pages: no row
        rows[site_id] = {}
        for measure in ("P", "O"):
            cell = figures[measure]
            rows[site_id][measure] = {"value": round(100 * cell["value"], 4), "interval": percent(cell["ci95"])}
            if cell.get("adjusted_ci95"):
                rows[site_id][measure]["adjusted"] = percent(cell["adjusted_ci95"])
    missing = set(view["lanes"]) - set(WIDE_LANES)
    assert all(lane.startswith("heocr-") for lane in missing), f"unmapped lanes: {sorted(missing)}"
    return {"pages": result["kept_pages"], "documents": view["units"], "earlier_pages": EARLIER_WIDE_PAGES,
            "evaluations": result["n_evaluations"], "rows": rows, "source": source}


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

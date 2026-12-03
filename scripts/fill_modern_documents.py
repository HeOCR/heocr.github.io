"""Copy scorer's combined figure for the main page's first section into benchmarks/modern-documents.json.

    python3 scripts/fill_modern_documents.py RESULT.json --sha256 HEX [--shown-path PATH] [--check]

Nothing is computed: every value, interval and capped count is the file's own, rearranged by choice, column, system and measure.
The data file records the file's SHA-256 and a path without local folder names. `--check` fails if the data file differs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "modern-documents.json"
CHOICES = {"all": "all", "office_ph1": "office", "official_pmod": "official", "hard_conditions_ps_v1": "hard"}
MEASURES = ("P", "O")


def views_of(result: dict, version: str) -> dict:
    """``version``: the one heocr release the page shows; other heocr systems in the file are not copied."""
    if result.get("schema") not in ("heocr.combined_modern.v1", "heocr.combined_modern.v2"):
        raise SystemExit("fill_modern_documents: not scorer's combined file")
    views = {}
    for name, docs in CHOICES.items():
        choice = result["choices"][name]
        columns: dict = {}
        for system, entry in choice["systems"].items():
            if system.startswith("heocr-") and system != f"heocr-{version}":
                continue
            for measure in MEASURES:
                for column, figure in entry[measure].items():
                    cell = columns.setdefault(column, {}).setdefault(system, {})
                    cell[measure] = {"ratio": figure["value"], "ci95": figure["ci95"]}
                    cell.setdefault("capped_captures", {})[measure] = entry["capped_captures"][measure]
        views[docs] = {"pages": choice["pages"], "images": choice["images"], "columns": columns}
    return views


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("result", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--shown-path", default="results-041/combined/result.json")
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    raw = args.result.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != args.sha256:
        raise SystemExit(f"fill_modern_documents: the file has sha256 {digest}, not the pinned {args.sha256}")
    result = json.loads(raw)
    data = json.loads(args.data.read_text(encoding="utf-8"))
    version = json.loads((args.data.parent / "system-tables.json").read_text(encoding="utf-8"))["heocr_version"]
    filled = {**data, "source": {"path": args.shown_path, "sha256": digest, "definition_commit": result["definition_commit"]},
              "views": views_of(result, version)}
    if args.check:
        if filled != data:
            sys.exit("fill_modern_documents: the data file differs from scorer's file")
    else:
        args.data.write_text(json.dumps(filled, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{len(filled['views'])} choices filled")


if __name__ == "__main__":
    main()

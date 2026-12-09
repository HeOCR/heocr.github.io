"""Copy scorer's combined figure for the main page's first section into benchmarks/modern-documents.json.

    python3 scripts/fill_modern_documents.py RESULT.json --sha256 HEX [--shown-path PATH] [--add FILE HEX SHOWN_PATH] [--check]

``--add`` (repeatable): a later scorer file with one more reader's figure for some choices, computed on top of RESULT.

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


def add_reader(filled: dict, raw: bytes, shown: str) -> None:
    """One more reader from scorer's addition file, into choices the combined file already has, on the very same pages."""
    added = json.loads(raw)
    def refuse(why):
        raise SystemExit(f"fill_modern_documents: {shown}: {why}")
    if added.get("schema") != "heocr.combined_modern.addition.v1":
        refuse("not an addition file")
    if added["definition_commit"] != filled["source"]["definition_commit"]:
        refuse("computed under another definition")
    if not filled["source"]["sha256"].startswith(added["pins"]["base_result"]):
        refuse("computed on top of another combined file")
    for docs, view in added["views"].items():
        base = filled["views"].get(docs)
        if not base or (base["pages"], base["images"]) != (view["pages"], view["images"]) or set(base["columns"]) != set(view["columns"]):
            refuse(f"{docs}: not the pages, images and columns of the combined file")
        for column, systems in view["columns"].items():
            for system, entry in systems.items():
                if system in base["columns"][column]:
                    refuse(f"{docs}/{column}: {system} already has a figure")
                base["columns"][column][system] = {
                    **{m: {"ratio": entry[m]["ratio"], "ci95": entry[m]["ci95"]} for m in MEASURES},
                    "capped_captures": {m: entry["capped_captures"][m] for m in MEASURES}}
    filled.setdefault("added", []).append({"path": shown, "sha256": hashlib.sha256(raw).hexdigest()})


def pinned(path: Path, sha256: str) -> bytes:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise SystemExit(f"fill_modern_documents: {path.name} has sha256 {hashlib.sha256(raw).hexdigest()}, not the pinned {sha256}")
    return raw


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("result", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--shown-path", default="results-041/combined/result.json")
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--add", nargs=3, action="append", default=[], metavar=("FILE", "SHA256", "SHOWN_PATH"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    raw = pinned(args.result, args.sha256)
    digest = args.sha256
    result = json.loads(raw)
    data = json.loads(args.data.read_text(encoding="utf-8"))
    tables = json.loads((args.data.parent / "system-tables.json").read_text(encoding="utf-8"))
    version = tables.get("heocr_runs", {}).get("version", tables["heocr_version"])      # the version whose runs are in scorer's file
    filled = {**{k: v for k, v in data.items() if k != "added"}, "source": {"path": args.shown_path, "sha256": digest, "definition_commit": result["definition_commit"]},
              "views": views_of(result, version)}
    for path, sha256, shown in args.add:
        add_reader(filled, pinned(Path(path), sha256), shown)
    if args.check:
        if filled != data:
            sys.exit("fill_modern_documents: the data file differs from scorer's file")
    else:
        args.data.write_text(json.dumps(filled, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{len(filled['views'])} choices filled")


if __name__ == "__main__":
    main()

"""Fill benchmarks/system-tables.json from scorer's result files, by path, checking every value against its file.

No figure is typed by hand: every cell with a value carries `source` (the file's path, its SHA-256 and the JSON pointers read), and this
script is the only thing that writes it. The builder refuses a value without a source; `--check` here re-reads every file and fails if
a cell differs from what its file says, if a file's hash changed, or if a value has no source.

SOURCES.json (kept in the repository, no figures in it):
  {"schema": "heocr.system_tables.sources.v1",
   "files": {"<name>": {"path": "/absolute/path/to/scorer/result.json", "sha256": "<hex>",
                       "shown_path": "results-040/ph1/result.json"}},
   "cells": {"<benchmark>|<system>|<column>": {"file": "<name>", "value": "/json/pointer", "scale": 100,
                                               "evaluations": "/json/pointer", "interval": ["/lo/pointer", "/hi/pointer"]}}}
`shown_path` (optional) is the path written into the data file instead of the local one, so no local folder name is published. `scale` multiplies the value and the interval ends (use 100 for a fraction shown as a percentage; default 1). `evaluations` and
`interval` are optional, as are `adjusted_interval` (two pointers, the scorer's adjusted bounds) and `adjusted_of` (the number of evaluations of the set the bound is adjusted for, e.g. scorer's /n_evaluations).

  python3 scripts/fill_system_tables.py SOURCES.json            # fill, then run the page builder
  python3 scripts/fill_system_tables.py SOURCES.json --check    # fail if any cell differs from its file or has no source
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as tables  # noqa: E402
import main_sets  # noqa: E402

SCHEMA = "heocr.system_tables.sources.v1"


class FillError(Exception):
    pass


def pointer(document, path: str, label: str):
    node = document
    for part in [p.replace("~1", "/").replace("~0", "~") for p in path.split("/")[1:]] if path else []:
        try:
            node = node[int(part)] if isinstance(node, list) else node[part]
        except (KeyError, IndexError, ValueError, TypeError):
            raise FillError(f"{label}: {path} is not in the file") from None
    return node


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise FillError(f"{label}: not a finite number")
    return value


def read_files(sources: dict) -> dict:
    files = {}
    for name, spec in sources["files"].items():
        path = Path(spec["path"])
        try:
            raw = path.read_bytes()
        except OSError:
            raise FillError(f"{name}: cannot read {path}") from None
        digest = hashlib.sha256(raw).hexdigest()
        if digest != spec["sha256"]:
            raise FillError(f"{name}: {path} has sha256 {digest}, not the pinned {spec['sha256']}")
        files[name] = (spec, [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
                       if spec.get("format") == "jsonl" else json.loads(raw))
    return files


def build_cells(sources: dict) -> dict:
    if sources.get("schema") != SCHEMA:
        raise FillError("not a system tables sources file")
    files = read_files(sources)
    cells = {}
    for key, spec in sorted(sources["cells"].items()):
        if spec["file"] not in files:
            raise FillError(f"{key}: unknown file {spec['file']}")
        file_spec, document = files[spec["file"]]
        if "count" in spec:                      # a count of the file's entries that match, e.g. how many images a log says were resized
            entries = pointer(document, spec["count"], key)
            if not isinstance(entries, list):
                raise FillError(f"{key}: {spec['count'] or '/'} is not a list")
            total = sum(all(entry.get(k) == v for k, v in spec["where"].items()) for entry in entries)
            cells[key] = {"value": total, "source": {"path": file_spec.get("shown_path", file_spec["path"]), "sha256": file_spec["sha256"],
                                                      "pointers": {"count": spec["count"], "where": spec["where"]}}}
            continue
        scale = spec.get("scale", 1)
        cell = {"value": number(pointer(document, spec["value"], key), key) * scale}
        pointers = {"value": spec["value"], "scale": scale}
        if "evaluations" in spec:
            cell["evaluations"] = int(number(pointer(document, spec["evaluations"], key), key))
            pointers["evaluations"] = spec["evaluations"]
        if "interval" in spec:
            cell["interval"] = [number(pointer(document, p, key), key) * scale for p in spec["interval"]]
            pointers["interval"] = spec["interval"]
        if "adjusted_interval" in spec:       # the scorer's multiplicity-adjusted bounds (Sidak), where its file has them for this figure
            cell["adjusted_interval"] = [number(pointer(document, p, key), key) * scale for p in spec["adjusted_interval"]]
            pointers["adjusted_interval"] = spec["adjusted_interval"]
            if "adjusted_of" in spec:
                cell["adjusted_of"] = int(number(pointer(document, spec["adjusted_of"], key), key))
                pointers["adjusted_of"] = spec["adjusted_of"]
        cell["source"] = {"path": file_spec.get("shown_path", file_spec["path"]), "sha256": file_spec["sha256"], "pointers": pointers}
        cells[key] = cell
    return cells


def status_of(data: dict, cells: dict) -> str:
    """"measured" when our row is filled on every set and every system that has a figure on a set has all its columns there. A
    system with no run on a set has no row there, so it is not wanted."""
    filled = {k for k, v in cells.items() if v.get("value") is not None}
    wanted = set()
    for b in data["benchmarks"]:
        for s in data["systems"]:
            keys = {tables.cell_key(b["id"], s["id"], c["id"]) for c in b["columns"]}
            if s["id"] == "heocr" or keys & filled:
                wanted |= keys
    return "measured" if wanted and wanted <= filled else "partial"


def fill_model_sets(args):
    """Cells of a model set whose lanes were measured again (main-tables.json): only the lanes and columns it names."""
    data = main_sets.load_config(args.data)
    cells = build_cells(json.loads(args.sources.read_text(encoding="utf-8")))
    known = {tables.cell_key(set_id, lane, column) for set_id, spec in data["sets"].items()
             for lane in spec.get("lanes", {}) for column in spec.get("columns", [])}
    known |= {tables.cell_key(set_id, lane, "n:" + name) for set_id, spec in data["sets"].items()
              for lane, notes in spec.get("view_notes", {}).items() for note in notes for name in note["values"]}
    unknown = sorted(set(cells) - known)
    if unknown:
        raise FillError("cells that are not in the page: " + ", ".join(unknown))
    if args.check:
        if data["cells"] != cells:
            raise FillError("cells differ from their files: " + ", ".join(sorted(k for k in set(data["cells"]) | set(cells)
                                                                                 if data["cells"].get(k) != cells.get(k))))
    else:
        data["cells"] = cells
        args.data.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{len(cells)} cells filled")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sources", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--data", type=Path, default=tables.DATA)
    args = parser.parse_args(argv)
    try:
        if json.loads(args.data.read_text(encoding="utf-8")).get("schema") == "heocr.main_tables.v1":
            return fill_model_sets(args)
        data = tables.load(args.data)
        cells = build_cells(json.loads(args.sources.read_text(encoding="utf-8")))
        known = {tables.cell_key(b["id"], s["id"], c["id"]) for b in data["benchmarks"] for s in data["systems"] for c in b["columns"]}
        # a set may rank on a figure it doesn't show as a column (all images, where the columns split them)
        known |= {tables.cell_key(b["id"], s["id"], b["rank_column"]) for b in data["benchmarks"] for s in data["systems"] if b.get("rank_column")}
        known |= {tables.cell_key(b["id"], "rec:" + r["id"], c["id"]) for b in data["benchmarks"] for r in data["recognizers"] for c in b["columns"]}
        known |= {tables.cell_key(b["id"], m["id"], c["id"]) for b in data["benchmarks"] for m in b["modes"] for c in b["columns"]}
        # figures a set holds that are not columns of its per-set table (the other measure, per condition)
        known |= {tables.cell_key(b["id"], s["id"], extra) for b in data["benchmarks"] for s in data["systems"] for extra in b.get("extra_cells", [])}
        # counts a row's note in view is written from
        known |= {tables.cell_key(note["set"], s["id"], "n:" + name) for s in data["systems"] for note in s.get("view_notes", [])
                  for name in note["values"]}
        unknown = sorted(set(cells) - known)
        if unknown:
            raise FillError("cells that are not in the page: " + ", ".join(unknown))
        if args.check:
            if data["cells"] != cells:
                diff = sorted(k for k in set(data["cells"]) | set(cells) if data["cells"].get(k) != cells.get(k))
                raise FillError("cells differ from their files: " + ", ".join(diff))
            if data["status"] != status_of(data, cells):
                raise FillError(f"status is {data['status']}, the cells say {status_of(data, cells)}")
        else:
            data["cells"] = cells
            data["status"] = status_of(data, cells)
            args.data.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"{len(cells)} cells filled, status {data['status']}")
    except (FillError, tables.DataError, main_sets.SetError, KeyError, json.JSONDecodeError) as error:
        raise SystemExit(f"fill_system_tables: {error}") from None


if __name__ == "__main__":
    main()

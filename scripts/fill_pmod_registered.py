"""Copy the P-mod-open v0.1 pooled figures per capture type (scan, photo, digital) into benchmarks/pmod-registered-v01.json.

    python3 scripts/fill_pmod_registered.py RESULT.json --sha256 HEX [--check]

RESULT is the eval-reproduced scorer file (new-modern-ph1-ps_v1-pmod.json). Nothing is computed: every number is read from
/pmod/lanes/<lane>/P/filtered/<column>/{edits,chars,cer}. The page shows them as "the set's registered figure, pooled" beside
the combined figure's cells (scan = scanner + archive + issuer-scan, photo = iphone + pixel, digital = issuer-render).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "benchmarks" / "pmod-registered-v01.json"
COLUMNS = ("scan", "photo", "digital")
RENAME = {"heocr-0.4.4-candidate": "heocr-0.4.4"}            # the release wheel differs from the candidate only in version strings
SKIP = {"heocr-0.4.0", "heocr-0.4.1", "heocr-0.4.2", "heocr-0.4.3"}     # one heocr row per table: the newest release


def build(raw: bytes, digest: str) -> dict:
    result = json.loads(raw)
    lanes = {}
    for lane, body in result["pmod"]["lanes"].items():
        if lane in SKIP:
            continue
        figures = body["P"]["filtered"]
        lanes[RENAME.get(lane, lane)] = {c: {"edits": figures[c]["edits"], "chars": figures[c]["chars"], "cer": figures[c]["cer"]} for c in COLUMNS}
    return {"schema": "heocr.pmod_registered.v1", "source": {"path": "heldout-044/modern.json", "sha256": digest,
            "pointer": "/pmod/lanes/<lane>/P/filtered/<column>/{edits,chars,cer}", "references": "P-mod-open v0.1",
            "columns": {"scan": "scanner + archive + issuer-scan", "photo": "iphone + pixel", "digital": "issuer-render"}}, "lanes": lanes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("result", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    raw = args.result.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.sha256:
        raise SystemExit("fill_pmod_registered: the file is not the pinned one")
    text = json.dumps(build(raw, args.sha256), ensure_ascii=False, indent=1) + "\n"
    if args.check:
        if not args.data.is_file() or args.data.read_text(encoding="utf-8") != text:
            sys.exit("fill_pmod_registered: the data file differs from scorer's file")
    else:
        args.data.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()

"""Refresh the public release metadata in scripts/release_notes.json from GitHub (needs the gh CLI, public data only).

    python3 scripts/fetch_release_notes.py [--since 2026-12-10]

Keeps every existing Hebrew/English line, adds new published releases (no drafts, no rehearsals) with empty lines, and
prints the keys that still need a line; build_release_notes.py refuses to build until they have one.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

DATA = Path(__file__).resolve().parent / "release_notes.json"
REPOS = ("heocr", "heocr-desktop", "heocr-proofreader")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-12-10")
    a = ap.parse_args()
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
    for repo in REPOS:
        out = subprocess.run(["gh", "api", f"repos/HeOCR/{repo}/releases?per_page=100", "--paginate"], check=True,
                             capture_output=True, text=True).stdout
        for x in json.loads(out):
            if x["draft"] or "rehearsal" in x["tag_name"] or x["published_at"] < a.since:
                continue
            key = f"{repo}:{x['tag_name']}"
            old = data.get(key, {})
            data[key] = {"repo": repo, "tag": x["tag_name"], "date": x["published_at"][:10], "prerelease": x["prerelease"],
                         "url": x["html_url"], **{k: old[k] for k in ("he", "en", "benchmark") if k in old}}
            data[key].setdefault("he", "")
            data[key].setdefault("en", "")
    # entries of repos not on GitHub (ios) are kept as they are
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("need a line:", [k for k, x in data.items() if not (x["he"] and x["en"])])


if __name__ == "__main__":
    main()

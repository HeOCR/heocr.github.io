#!/usr/bin/env python3
"""Check that open-leaderboard/results.json is the published results data.

The board's data file is the HF dataset's results.json at `source.revision`
plus keys only the board uses. This fetches that published file, checks its
SHA-256 against `source.results_sha256`, and checks that every published key
is byte-for-byte the same value here.
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

BOARD_ONLY = {"links", "score_command", "script", "history", "source"}
URL = "https://huggingface.co/datasets/{dataset}/resolve/{revision}/results.json"


def check(local: dict, published_raw: bytes) -> list:
    src = local["source"]
    problems = []
    digest = hashlib.sha256(published_raw).hexdigest()
    if digest != src["results_sha256"]:
        problems.append(f"published results.json is {digest}, source says {src['results_sha256']}")
    published = json.loads(published_raw)
    if set(published) & BOARD_ONLY:
        problems.append(f"published file has board-only keys: {sorted(set(published) & BOARD_ONLY)}")
    if set(local) - BOARD_ONLY != set(published):
        problems.append(f"keys differ: here {sorted(set(local) - BOARD_ONLY)}, published {sorted(published)}")
    for k in sorted(set(published) & set(local)):
        if local[k] != published[k]:
            problems.append(f"'{k}' differs from the published file")
    return problems


def main(argv=None) -> int:
    path = Path((argv or sys.argv[1:] or ["open-leaderboard/results.json"])[0])
    local = json.loads(path.read_text(encoding="utf-8"))
    src = local["source"]
    req = urllib.request.Request(URL.format(**src), headers={"User-Agent": "research-crawler/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        problems = check(local, r.read())
    for p in problems:
        print(p, file=sys.stderr)
    if not problems:
        print(f"{path} matches {src['dataset']}@{src['revision'][:8]}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

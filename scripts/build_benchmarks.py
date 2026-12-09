"""Generate the English and Hebrew benchmark status reports from the public results file."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import benchmark_release_data
import build_release_benchmark
import leaderboard_results

ROOT = Path(__file__).resolve().parents[1]
# C1 public rows (eval, restricted-eval #1936/#1937, built by build_public_scores.py 7c54fcf1): the HeOCR lane is the
# capture-only 1k model (receipt #1916); comparator bytes equal the v0 release; Kraken and Qwen appended.
PUBLISHED_V0 = ROOT / "benchmarks" / "c1-public-scores.json"
PUBLISHED_V0_SHA256 = "574b6188a6d290faefb1b8f56d4da5a4911cf088ce34a8cd44834c805282b5f6"
# Required row and table notes for that file (restricted-eval #2148). The notes pin the scores they apply to.
ROW_NOTES = ROOT / "benchmarks" / "c1-public-row-notes.json"
ROW_NOTES_SHA256 = "194dd531db54c6b3a179cd50d58b1dbbb00888d05f8f6ce53c30d3fc62cc8267"
# Per-set figures from #2015, published as the source of unified v4's modern-print cells; no page renders it yet.
C1_PER_SET = ROOT / "benchmarks" / "c1-unified-public-scores.json"
C1_PER_SET_SHA256 = "42c2a64c7ec684492bd60e3b3723ca7ba22c1d006d32e5449b6f91b59bdfa877"
# Hosted readers on the 56 original-equivalent C1 inputs (eval #1937, build_hosted_scores.py 05283760); Shay approved.
HOSTED_56 = ROOT / "benchmarks" / "c1-hosted-56-public-scores.json"
HOSTED_56_SHA256 = "deb3ef1174df5982ba607e4b53b76a3557a3594acddfdb84b258a5f0797901c2"
# PBY-H v0 stratum U public rows with HeOCR literature-measured v1.0 (eval restricted-eval#1969,
# PUBLIC_ROW_PBYH_V0_LITERATURE.md 5bbb479e; score #1942, registration #1941 on set #1880).
PBYH_V0 = ROOT / "benchmarks" / "pby-h-v0-arm-a-public-scores.json"
PBYH_V0_SHA256 = "6f13131433e6db5e91db1492130cb68e1a03be1d0b17cfabe5e5bf454c51f724"
# PBY-H v1 unpointed stratum, approved draft rows (eval, HeOCR/heocr-restricted-eval PR 2046,
# PUBLIC_ROW_PBYH_V1_U.md 6b390c31): version B decides, sealed version A beside it. The pointed stratum is held.
PBYH_V1 = ROOT / "benchmarks" / "pby-h-v1-unpointed-public-scores.json"
PBYH_V1_SHA256 = "b1290164ee555af304f9c1c364f70314925cb670e2b1c347c93457ffb858a23e"
# PBY-H v0.1 stratum P (pointed) rows with HeOCR pointed-measured v1.0 (eval restricted-eval#1969,
# PUBLIC_ROW_PBYH_V01_POINTED.md 5793fe47; score #1964, registration #1958 on set #1898).
PBYH_POINTED = ROOT / "benchmarks" / "pby-h-v01-arm-c-public-scores.json"
PBYH_POINTED_SHA256 = "360f8bcfcc3be59c7caa8a361f723ca43413b7d326605cc65525038a5ed706f9"

# Counted once per source page from the published manifest at HF revision
# 54d637d0. Manifest SHA-256 f173417a49f960f8bdd2bf9950a9e676d2070aeb6d6a3b0066887af6a11190.
MODERN_REFERENCE_LINES = 1863
MODERN_MATCHED_PAGES = 17

HISTORICAL_V01 = ROOT / "benchmarks" / "phist-open-v0.1-scores.json"
# Release-safe aggregate projection of the deciding measures and Google lanes.
# Receipts cb8ce168, ed96179e and 723180b1. The C2 registered verdict
# stays bound to the original comparator set.
HISTORICAL_V01_SHA256 = "24d136103135a0a9f3e85a3b4480e3047caa0553d8ca7f6e2233290f906b11dc"
# Scorer's unified unpointed-print summary v4, byte for byte (restricted-eval #2152). v4 adds modern-print cells to
# four rows without a unified figure; the page shows no per-set cell. Eval's condition if it ever does: each of those
# rows shows its cell_note with the cell, and Gemini is also shown as a flagged diagnostic that took part in building
# the references.
UNIFIED = ROOT / "benchmarks" / "unified-unpointed-v4.json"
UNIFIED_SHA256 = "c6791ddc76fd86321665f46a651addd20cb7c730a8ab06c73a008a8e94b6a32a"
LEADERBOARD = ROOT / "leaderboard" / "results.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        data = benchmark_release_data.load(PUBLISHED_V0, PUBLISHED_V0_SHA256)
        data["open"].update(reference_lines=MODERN_REFERENCE_LINES, matched_pages=MODERN_MATCHED_PAGES)
        historical_raw = HISTORICAL_V01.read_bytes()
        if hashlib.sha256(historical_raw).hexdigest() != HISTORICAL_V01_SHA256:
            raise ValueError("Historical aggregate SHA-256 mismatch")
        historical = json.loads(historical_raw)
        leaderboard = leaderboard_results.read_results(LEADERBOARD)
        pbyh_v0 = benchmark_release_data.load_pbyh(PBYH_V0, PBYH_V0_SHA256)
        pbyh = benchmark_release_data.load_pbyh_v1(PBYH_V1, PBYH_V1_SHA256)
        pointed = benchmark_release_data.load_pbyh_pointed(PBYH_POINTED, PBYH_POINTED_SHA256)
        # No longer rendered (lead, 2026-11-29); the record stays, and stays pinned.
        benchmark_release_data.load_hosted(HOSTED_56, HOSTED_56_SHA256)
        unified = benchmark_release_data.load_unified(UNIFIED, UNIFIED_SHA256)
        row_notes = benchmark_release_data.load_row_notes(ROW_NOTES, ROW_NOTES_SHA256, PUBLISHED_V0_SHA256)
        if hashlib.sha256(C1_PER_SET.read_bytes()).hexdigest() != C1_PER_SET_SHA256:
            raise ValueError("C1 per-set SHA-256 mismatch")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    api_rows = tuple(row for row in leaderboard["rows"] if "diagnostic" in row)
    stale = build_release_benchmark.write_pages(
        ROOT, data, public_pages=31, check=args.check, historical=historical, api_rows=api_rows, pbyh=pbyh,
        strict=True, pointed=pointed, pbyh_v0=pbyh_v0, unified=unified,
        row_notes=row_notes,
    )
    if stale:
        parser.error("Out of date: " + ", ".join(stale) + ". Run python3 scripts/build_benchmarks.py.")


if __name__ == "__main__":
    main()

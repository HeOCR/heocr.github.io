"""Write the frozen snapshot of the benchmarks page as it stood on 29 Nov 2026 (EN + HE).

Lead, 2026-11-29: the page that last showed the earlier hosted tables, kept readable. It is the published page at
SOURCE_COMMIT, unchanged except for a one-line banner, ``noindex`` and the removal of the disclaimers in REMOVED
(Shay, 2026-12-09: no note on the site says a choice was made after results were known). It is not in the navigation. Its relative
links gain one "../" because it sits one folder deeper, and it uses its own copies of that day's stylesheet and
table script, so later changes to the site can't change it.

    python3 scripts/build_archive_snapshot.py [--check]      (reads SOURCE_COMMIT from this repository's history)
"""
from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_COMMIT = "b8e8f423c056a6e03888d8080b3635462790820f"
NAME = "benchmarks-2026-11-29"
BANNER_TEXT = "Archived snapshot of 29 Nov 2026; current results: "
ROBOTS = '<meta name="robots" content="noindex">'
# snapshot path -> (source path at SOURCE_COMMIT, the path from the snapshot's folder to archive/)
PAGES = {
    f"archive/{NAME}.html": ("benchmarks.html", ""),
    f"en/archive/{NAME}.html": ("en/benchmarks.html", "../../archive/"),
}
COPIES = {f"archive/{NAME}.css": "site.css", f"archive/{NAME}.js": "benchmark-controls.js"}
ABSOLUTE = re.compile(r"(?:[a-z][a-z0-9+.-]*:|#|/)", re.I)
# Shay, 2026-12-09: "chosen after results were known" disclaimers are off the site, this snapshot included.
REMOVED = (" A summary defined after those results were known.", " זהו סיכום שהוגדר אחרי שהתוצאות האלה כבר היו ידועות.")


def source(path):
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{SOURCE_COMMIT}:{path}"], check=True,
                          capture_output=True).stdout.decode("utf-8")


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected exactly one {old!r} in the archived page")
    return text.replace(old, new)


def deeper(match):
    attribute, url = match.group(1), match.group(2)
    if ABSOLUTE.match(url):
        return match.group(0)
    return f'{attribute}="../{"" if url == "./" else url}"'


def without_disclaimers(text):
    for sentence in REMOVED:
        text = text.replace(sentence, "")
    return text


def snapshot(text, assets):
    text = without_disclaimers(text)
    text = re.sub(r'\b(href|src)="([^"]*)"', deeper, text)
    for original, copy_name in (("site.css", f"{NAME}.css"), ("benchmark-controls.js", f"{NAME}.js")):
        pattern = re.compile(rf'(href|src)="(?:\.\./)+{re.escape(original)}"')
        text, count = pattern.subn(rf'\1="{assets}{copy_name}"', text)
        if count != 1:
            raise ValueError(f"expected one reference to {original}")
    charset = re.search(r'<meta charset="[^"]+">', text).group(0)
    text = once(text, charset, charset + ROBOTS)
    # One line at the top, in English on both pages (the approved wording).
    banner = ('<p class="archive-banner" lang="en" dir="ltr" style="margin:0;padding:6px 16px;text-align:center;'
              'border-block-end:1px solid var(--line-strong);background:var(--synth-soft);color:var(--synth-ink)">'
              f'{BANNER_TEXT}<a href="../benchmarks.html" style="color:inherit;text-decoration:underline">'
              'benchmarks.html</a></p>')
    return once(text, '<body class="site">', '<body class="site">' + banner)


def outputs():
    result = {path: snapshot(source(original), assets) for path, (original, assets) in PAGES.items()}
    result.update({path: source(original) for path, original in COPIES.items()})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    stale = []
    for relative, content in outputs().items():
        path = ROOT / relative
        if args.check:
            if not path.is_file() or path.read_bytes() != content.encode("utf-8"):
                stale.append(relative)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
    if stale:
        parser.error("Out of date: " + ", ".join(stale) + ". Run python3 scripts/build_archive_snapshot.py.")


if __name__ == "__main__":
    main()

"""Build the release-notes pages (release-notes.html, en/release-notes.html) from scripts/release_notes.json.

    python3 scripts/build_release_notes.py           # write the pages
    python3 scripts/build_release_notes.py --check   # exit 1 if a page is out of date or a release has no line

The data file holds, per published GitHub release of heocr, the desktop and Android apps, and HeOCR Proofreader, its
public metadata (tag, date, link) and one short user-facing line in Hebrew and English. scripts/fetch_release_notes.py
refreshes the metadata and lists releases that still need a line; drafts and rehearsals are never listed.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "scripts" / "release_notes.json"
e = html.escape

GROUPS = [  # (id, repos, tag test)
    ("engine", "heocr", lambda tag: True),
    ("desktop", "heocr-desktop", lambda tag: not tag.startswith("android-")),
    ("android", "heocr-desktop", lambda tag: tag.startswith("android-")),
    ("ios", "ios", lambda tag: True),    # not on GitHub: entered by hand, listed only once "pending" is removed (App Review passed)
    ("proofreader", "heocr-proofreader", lambda tag: True),
]

LINKED = {"engine", "ios"}  # developers read the engine's GitHub page; an iOS entry links to the App Store. App users stay on our site.

T = {
    "en": {
        "title": "Release notes", "desc": "What changed for users in each HeOCR release: the engine, the desktop and Android apps, and HeOCR Proofreader.",
        "lede": "One line per release, newest first. For developers: the full text of each engine version is on GitHub.",
        "groups": {"engine": "Engine (heocr, Python)", "desktop": "Desktop app (Windows and macOS)", "android": "Android app", "ios": "iPhone and iPad app",
                   "proofreader": "HeOCR Proofreader"},
        "pre": "pre-release", "bench": "Benchmark pages",
        "note": "Why some engine versions never moved a benchmark row: a release can leave the reading of every test page "
                "unchanged, and then its row, and the figures in it, stay as they were. Where the output was compared, the line says so.",
    },
    "he": {
        "title": "הערות גרסה", "desc": "מה השתנה למשתמשים בכל גרסה של HeOCR: המנוע, אפליקציות המחשב והאנדרואיד, ו־HeOCR Proofreader.",
        "lede": "שורה אחת לכל גרסה, החדשה ראשונה. למפתחים: הטקסט המלא של כל גרסת מנוע נמצא ב־GitHub.",
        "groups": {"engine": "המנוע (heocr, פייתון)", "desktop": "אפליקציית המחשב (Windows ו־macOS)", "android": "אפליקציית האנדרואיד", "ios": "אפליקציית האייפון והאייפד",
                   "proofreader": "HeOCR Proofreader"},
        "pre": "גרסת ניסיון", "bench": "דפי המדדים",
        "note": "למה יש גרסאות מנוע שלא הזיזו שורה בטבלאות המדדים: גרסה יכולה להשאיר את הקריאה של כל עמודי המבחן בדיוק כמו קודם, "
                "ואז השורה והנתונים בה נשארים כפי שהיו. איפה שהפלט הושווה, השורה אומרת זאת.",
    },
}


def load() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def version_key(entry: dict):
    return entry["date"], entry["tag"]


def label(entry: dict) -> str:
    return entry["tag"].removeprefix("android-").removeprefix("v")


def section(lang: str, gid: str, items: list[dict]) -> str:
    t = T[lang]
    rows = []
    for x in sorted(items, key=version_key, reverse=True):
        pre = f' <small class="muted">{e(t["pre"])}</small>' if x.get("prerelease") else ""
        bench = f'<br><small class="muted">{e(x["benchmark"][lang])}</small>' if x.get("benchmark") else ""
        name = f'<bdi dir="ltr">{e(label(x))}</bdi>'
        name = f'<a href="{e(x["url"])}">{name}</a>' if x["url"] and gid in LINKED else name
        rows.append(f'<li>{name} '
                    f'<time datetime="{x["date"]}">{x["date"]}</time>{pre} — {e(x[lang])}{bench}</li>\n')
    return f'<section id="{gid}">\n<h2>{e(t["groups"][gid])}</h2>\n<ul class="release-notes">\n{"".join(rows)}</ul>\n</section>\n'


def page(lang: str, data: dict) -> str:
    t = T[lang]
    w = [shell.head(lang, e(t["title"]), e(t["desc"]), "releases"), shell.header(lang, "releases"),
         shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>'), '<main id="main" class="wrap doc">\n']
    for gid, repo, test in GROUPS:
        items = [x for x in data.values() if x["repo"] == repo and test(x["tag"]) and not x.get("pending")]
        if items:
            w.append(section(lang, gid, items))
    w.append(f'<p class="muted">{e(t["note"])}</p>\n</main>\n')
    w.append(shell.footer(['<p><a href="https://github.com/HeOCR">github.com/HeOCR</a> · <a href="./">HeOCR</a></p>'], lang))
    w.append(shell.tail(lang))
    return "".join(w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    data = load()
    missing = [k for k, x in data.items() if not (x.get("he") and x.get("en"))]
    if missing:
        print("releases without a Hebrew and an English line:", ", ".join(missing), file=sys.stderr)
        sys.exit(1)
    stale = []
    for lang, path in (("he", ROOT / "release-notes.html"), ("en", ROOT / "en" / "release-notes.html")):
        s = page(lang, data)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_release_notes.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

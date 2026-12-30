"""Build the Lab post on generated lines for print (synthetic-print.html, en/synthetic-print.html), linked from the Lab page.

    python3 scripts/build_print_synthetic.py           # write the pages
    python3 scripts/build_print_synthetic.py --check   # exit 1 if a page is out of date

The text is scripts/print_synthetic.{he,en}.md, in a small part of Markdown: one title, a bold opening paragraph, a dated
note, then sections with paragraphs, bullet lists and tables. {{chart}} marks the place of the chart, whose figures come
from scripts/print_synthetic.json. Aggregate scores only: no page image or line text from the test sets.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
D = json.loads((HERE / "print_synthetic.json").read_text(encoding="utf-8"))
KEY = "print-synthetic"
NEXT = ("What we tried next", "מה ניסינו אחר כך")

T = {
    "en": {
        "date": "25 December 2026",
        "desc": "We trained the same Hebrew print reader on real lines only, and on real and computer-generated lines together. Together made fewer errors on both test sets.",
        "line": "We trained the same reader with and without computer-generated lines, and compared the two on two test sets.",
        "cap": "Character errors beyond those of v1.1, in points. The dot is the difference, the line is its 95% interval. Right of zero means more errors than v1.1.",
        "th": ("Compared with v1.1", "Difference", "Difference and 95% interval"),
        "sets": {"pmod": "Official publications (P-mod-open)", "ph1": "Office documents (PH1), phone photos"},
        "rows": {"real": "Real lines only", "again": "Second run of v1.1’s recipe"},
    },
    "he": {
        "date": "25 בדצמבר 2026",
        "desc": "אימנו אותו קורא דפוס עברי על שורות אמיתיות בלבד, ועל שורות אמיתיות ושורות שנוצרו במחשב יחד. יחד היו פחות שגיאות בשתי קבוצות המבחן.",
        "line": "אימנו אותו קורא עם שורות שנוצרו במחשב ובלעדיהן, והשווינו בין השניים בשתי קבוצות מבחן.",
        "cap": "שגיאות תווים מעבר לאלה של v1.1, בנקודות האחוז. הנקודה היא ההפרש, והקו הוא רווח הסמך 95%. מימין לאפס: יותר שגיאות מ־v1.1.",
        "th": ("בהשוואה ל־v1.1", "ההפרש", "ההפרש ורווח הסמך 95%"),
        "sets": {"pmod": "פרסומים רשמיים (P-mod-open)", "ph1": "מסמכי משרד (PH1), צילומי טלפון"},
        "rows": {"real": "שורות אמיתיות בלבד", "again": "אימון שני לפי המתכון של v1.1"},
    },
}

# A figure, or an interval of figures. Isolated, so that signs and intervals keep their order inside Hebrew text.
FIGURE = re.compile(r"(?<![\w.-])[+−]?\d[\d,.]*(?<![,.])%?(?:(?:–|, (?=[+−])| … )[+−]?\d[\d,.]*(?<![,.])%?)*")


def signed(v: float) -> str:
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.2f}"


def inline(s: str) -> str:
    out = []
    for part in re.split(r"(\[[^\]]+\]\([^)]+\))", s):
        if m := re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", part):
            out.append(f'<a href="{html.escape(m[2])}">{inline(m[1])}</a>')
        else:
            out.append(FIGURE.sub(lambda f: f'<bdi dir="ltr">{f[0]}</bdi>', html.escape(part, quote=False)))
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", "".join(out))


def table(lines: list[str]) -> str:
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in lines]
    head, body = rows[0], rows[2:]
    w = ['<div class="tablewrap"><table>\n<thead><tr>', f'<th scope="col">{inline(head[0])}</th>']
    w += [f'<th scope="col" class="num">{inline(c)}</th>' for c in head[1:]]
    w.append("</tr></thead>\n<tbody>\n")
    for r in body:
        cells = "".join(f'<td class="num">{re.sub(r" ([(].*[)])", r"<span> \1</span>", inline(c))}</td>' for c in r[1:])   # the interval sits under its figure
        w.append(f'<tr><th scope="row">{inline(r[0])}</th>{cells}</tr>\n')
    w.append("</tbody></table></div>\n")
    return "".join(w)


def chart(t: dict) -> str:
    lo, hi = D["axis"]
    at = lambda v: 100 * (v - lo) / (hi - lo)  # noqa: E731
    ticks = "".join(f'<span style="left:{at(v / 10):.1f}%">{signed(v / 10).rstrip("0").rstrip(".") or "0"}</span>' for v in range(round(lo * 10), round(hi * 10) + 1))
    w = [f'<figure class="ps-figure"><figcaption class="note">{inline(t["cap"])}</figcaption>\n<table class="ps-chart">\n<thead><tr><th scope="col">{inline(t["th"][0])}</th>'
         f'<th scope="col"><span class="benchmark-sr-only">{t["th"][1]}</span><div class="ps-scale" dir="ltr" aria-hidden="true">{ticks}</div></th><th scope="col" class="num">{inline(t["th"][2])}</th></tr></thead>\n']
    for s in D["sets"]:
        w.append(f'<tbody>\n<tr><th scope="rowgroup" colspan="3" class="ps-set">{t["sets"][s["id"]]}</th></tr>\n')
        for r in s["rows"]:
            a, b = r["ci"]
            w.append(f'<tr class="ps-{r["id"]}"><th scope="row">{t["rows"][r["id"]]}</th><td class="ps-plot"><div class="ps-track" dir="ltr" aria-hidden="true">'
                     f'<span class="ps-zero" style="left:{at(0):.1f}%"></span><span class="ps-range" style="left:{at(a):.1f}%;width:{at(b) - at(a):.1f}%"></span>'
                     f'<span class="ps-point" style="left:{at(r["diff"]):.1f}%"></span></div></td>'
                     f'<td class="num"><strong><bdi dir="ltr">{signed(r["diff"])}</bdi></strong><span><bdi dir="ltr">{signed(a)} … {signed(b)}</bdi></span></td></tr>\n')
        w.append("</tbody>\n")
    w.append("</table></figure>\n")
    return "".join(w)


def read(lang: str) -> dict:
    blocks = [b.strip() for b in (HERE / f"print_synthetic.{lang}.md").read_text(encoding="utf-8").split("\n\n") if b.strip()]
    title, lede, note = blocks[:3]
    if not (title.startswith("# ") and lede.startswith("**") and note.startswith(T[lang]["date"])):
        raise ValueError(f"{lang}: a title, a bold opening and a dated note come first")
    return {"title": title[2:], "lede": lede.strip("*"), "note": note, "body": blocks[3:]}


def body(lang: str, blocks: list[str]) -> str:
    w, inside = [], False
    for b in blocks:
        if b.startswith("## "):
            anchor = ' id="next"' if b[3:] in NEXT else ""   # the dated note links here
            w.append(("</section>\n" if inside else "") + f"<section{anchor}>\n<h2>{inline(b[3:])}</h2>\n")
            inside = True
        elif b == "{{chart}}":
            w.append(chart(T[lang]))
        elif b.startswith("|"):
            w.append(table(b.splitlines()))
        elif b.startswith("- "):
            w.append("<ul>\n" + "".join(f"<li>{inline(i[2:])}</li>\n" for i in b.splitlines()) + "</ul>\n")
        else:
            w.append(f"<p>{inline(b)}</p>\n")
    return "".join(w) + "</section>\n"


def page(lang: str) -> str:
    t, x, p = T[lang], read(lang), shell.prefix(lang)
    return "".join([
        shell.head(lang, html.escape(x["title"]), html.escape(t["desc"]), KEY).replace(
            "</head>", f'<link rel="stylesheet" href="{p}{shell._versioned("print-synthetic.css")}">\n</head>'),
        shell.header(lang, KEY),
        shell.page_head(html.escape(x["title"]), f'<p class="lede">{inline(x["lede"])}</p>\n<p class="note">{inline(x["note"])}</p>'),
        '<main id="main" class="wrap doc ps">\n',
        body(lang, x["body"]),
        "</main>\n",
        shell.footer(lang),
        shell.tail(lang),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang in shell.LANGS:
        path = ROOT / shell.site_path(lang, KEY)
        s = page(lang)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "- run python3 scripts/build_print_synthetic.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

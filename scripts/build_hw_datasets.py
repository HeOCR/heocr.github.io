"""Build the handwriting-dataset map (handwriting-datasets.html, en/handwriting-datasets.html), linked from the Lab page.

    python3 scripts/build_hw_datasets.py           # write the pages
    python3 scripts/build_hw_datasets.py --check   # exit 1 if a page is out of date

The data is scripts/hw_datasets.json: public datasets only, one object per dataset, counts taken from the
owner's own page. A missing count is null and shown as "—"; it is never estimated. The totals are the sum of the
counts that are stated, per licence category, next to the number of datasets that state them.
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
DATA = json.loads((Path(__file__).resolve().parent / "hw_datasets.json").read_text(encoding="utf-8"))
e = html.escape
CATS = ("free", "sa", "nc", "unc")
METRICS = ("pages", "lines", "letters")

T = {
    "en": {
        "title": "Handwriting datasets in Hebrew letters",
        "desc": "Every public handwriting dataset in Hebrew letters that we found: owner, size and licence as stated, with totals per licence category.",
        "lede": "Public handwriting datasets in Hebrew letters: modern and medieval Hebrew, Yiddish and others. Counts and licences are copied from each owner’s page; a dash means the owner states no figure, and we never estimate one.",
        "checked": "Last checked 2026-12-22. Nothing was downloaded: only pages and metadata were read.",
        "h_totals": "Totals by licence category",
        "totals_note": "Each figure adds only the counts the owners state. “n of m” is how many datasets in the category state it, so the rest are unknown, not zero. A set that only repackages others (CHURRO) is shown in the table but not added. Other overlaps are in the notes, so do not add the categories together; one unit is sometimes columns or images, not pages.",
        "h_table": "The datasets",
        "table_note": "Click a column heading to sort. Each figure links to the page it was taken from. The licence column quotes the owner’s own wording; where a label and the text disagree, the stricter one is used.",
        "h_other": "Checked, not usable or not counted",
        "h_missing": "Searched, nothing public found",
        "h_unchecked": "Search coverage and what could not be read",
        "cat": {"free": "Commercial use OK (CC0, CC BY, public domain)", "sa": "Share-alike (CC BY-SA)",
                "nc": "Non-commercial or research only", "unc": "Unclear or on request"},
        "cat_short": {"free": "Commercial OK", "sa": "Share-alike", "nc": "Non-commercial", "unc": "Unclear"},
        "cols": {"name": "Dataset", "owner": "Owner", "lang": "Language and period", "kind": "Type", "pages": "Pages", "lines": "Lines",
                 "letters": "Letters", "words": "Words", "writers": "Writers", "licence": "Licence as stated", "note": "Note"},
        "sets": "datasets", "of": "of", "sort": "Sort by", "none": "no figure stated",
        "back": "Lab", "foot": "The data file is scripts/hw_datasets.json in the site repository.",
    },
    "he": {
        "title": "מאגרי כתב יד באותיות עבריות",
        "desc": "כל מאגר כתב יד פומבי באותיות עבריות שמצאנו: בעלים, גודל ורישיון כפי שהם מצוינים, עם סיכומים לפי סוג רישיון.",
        "lede": "מאגרי כתב יד פומביים באותיות עבריות: עברית מודרנית ועברית מימי הביניים, יידיש ועוד. המספרים והרישיונות מועתקים מעמוד הבעלים של כל מאגר; מקף פירושו שהבעלים לא מציינים מספר, ואנחנו אף פעם לא מעריכים.",
        "checked": "נבדק לאחרונה: 2026-12-22. לא הורדנו דבר: רק קראנו עמודים ומטא־דאטה.",
        "h_totals": "סיכומים לפי סוג רישיון",
        "totals_note": "כל מספר מחבר רק את הספירות שהבעלים מציינים. „n מתוך m” הוא מספר המאגרים בקטגוריה שמציינים את הנתון; השאר לא ידועים, לא אפס. מאגר שרק אורז מחדש אחרים (CHURRO) מוצג בטבלה ולא מתווסף. חפיפות אחרות מפורטות בהערות, ולכן אין לחבר את הקטגוריות זו לזו; לפעמים היחידה היא טורים או תמונות ולא עמודים.",
        "h_table": "המאגרים",
        "table_note": "לחיצה על כותרת עמודה ממיינת. כל מספר מקשר לעמוד שממנו נלקח. עמודת הרישיון מצטטת את הנוסח של הבעלים; כשהתווית והטקסט סותרים, נבחר המחמיר.",
        "h_other": "נבדקו, לא שמישים או לא נספרו",
        "h_missing": "חיפשנו ולא מצאנו מאגר פומבי",
        "h_unchecked": "כיסוי החיפוש ומה שלא ניתן היה לקרוא",
        "cat": {"free": "שימוש מסחרי מותר (CC0‏, CC BY‏, נחלת הכלל)", "sa": "שיתוף בתנאים זהים (CC BY-SA)",
                "nc": "לא מסחרי או למחקר בלבד", "unc": "לא ברור או לפי בקשה"},
        "cat_short": {"free": "מסחרי מותר", "sa": "שיתוף זהה", "nc": "לא מסחרי", "unc": "לא ברור"},
        "cols": {"name": "מאגר", "owner": "בעלים", "lang": "שפה ותקופה", "kind": "סוג", "pages": "עמודים", "lines": "שורות",
                 "letters": "אותיות", "words": "מילים", "writers": "כותבים", "licence": "רישיון כפי שמצוין", "note": "הערה"},
        "sets": "מאגרים", "of": "מתוך", "sort": "מיון לפי", "none": "אין מספר מצוין",
        "back": "מעבדה", "foot": "קובץ הנתונים הוא scripts/hw_datasets.json במאגר האתר.",
    },
}


def fmt(n) -> str:
    return "—" if n is None else f"{n:,}"


def totals() -> dict:
    out = {}
    for c in CATS:
        rs = [r for r in DATA["rows"] if r["cat"] == c and not r.get("dup")]   # a repackaging of other rows is shown, not added
        d = {"sets": len(rs)}
        for m in METRICS:
            known = [r[m] for r in rs if r[m] is not None]
            d[m] = (sum(known) if known else None, len(known), len(rs))
        out[c] = d
    return out


def totals_html(t: dict, tot: dict) -> str:
    mx = {m: max((tot[c][m][0] or 0) for c in CATS) for m in METRICS}
    w = ['<div class="tablewrap"><table class="hw-totals">\n<thead><tr>'
         f'<th scope="col">{e(t["h_totals"])}</th><th scope="col">{e(t["sets"])}</th>'
         + "".join(f'<th scope="col">{e(t["cols"][m])}</th>' for m in METRICS) + "</tr></thead>\n<tbody>\n"]
    for c in CATS:
        d = tot[c]
        cells = []
        for m in METRICS:
            v, k, n = d[m]
            pct = 0 if not v or not mx[m] else max(2, round(100 * v / mx[m]))
            cells.append(f'<td class="hw-m"><span class="hw-bar hw-{c}" style="width:{pct}%" aria-hidden="true"></span>'
                         f'<span class="hw-v">{fmt(v)}</span><span class="hw-n">{k} {e(t["of"])} {n}</span></td>')
        w.append(f'<tr><th scope="row"><span class="hw-dot hw-{c}" aria-hidden="true"></span>{e(t["cat"][c])}</th>'
                 f'<td class="num">{d["sets"]}</td>' + "".join(cells) + "</tr>\n")
    w.append("</tbody></table></div>\n")
    return "".join(w)


def table_html(lang: str, t: dict) -> str:
    c = t["cols"]
    cols = [("name", "s"), ("owner", ""), ("lang", ""), ("kind", ""), ("pages", "n"), ("lines", "n"), ("letters", "n"), ("words", "n"),
            ("writers", "n"), ("licence", "c"), ("note", "")]
    head = "".join(
        f'<th scope="col" data-type="{ty}"><button type="button" class="hw-sort" aria-label="{e(t["sort"])}: {e(c[k])}">{e(c[k])}</button></th>' if ty
        else f'<th scope="col">{e(c[k])}</th>' for k, ty in cols)
    body = []
    for r in DATA["rows"]:
        nm = r["name_" + lang]
        licl = f'<a href="{e(r["licence_url"])}">{e(r["licence_" + lang])}</a>'
        cells = [
            f'<th scope="row" data-v="{e(nm.lower())}"><a href="{e(r["url"])}">{e(nm)}</a></th>',
            f'<td class="txt"><a href="{e(r["owner_url"])}">{e(r["owner"])}</a></td>',
            f'<td class="txt">{e(r["lang_" + lang])}</td>',
            f'<td class="txt">{e(r["kind_" + lang])}</td>',
        ]
        for m in ("pages", "lines", "letters", "words", "writers"):
            v = r[m]
            src = r.get("basis", {}).get(m)       # where the figure comes from: the figure links to it
            shown = f'<a href="{e(src)}">{fmt(v)}</a>' if src and v is not None else fmt(v)
            cells.append(f'<td class="num" data-v="{-1 if v is None else v}">{shown}</td>')
        order = CATS.index(r["cat"])
        cells.append(f'<td class="txt hw-lic" data-v="{order}"><span class="hw-tag hw-{r["cat"]}">{e(t["cat_short"][r["cat"]])}</span> {licl}</td>')
        cells.append(f'<td class="txt hw-note">{e(r["note_" + lang])}</td>')
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (f'<div class="tablewrap"><table class="hw-table" id="hw-table">\n<thead><tr>{head}</tr></thead>\n<tbody>\n'
            + "\n".join(body) + "\n</tbody></table></div>\n")


def page(lang: str) -> str:
    t = T[lang]
    p = shell.prefix(lang)
    tot = totals()
    other = "".join(f'<li><strong>{e(o[lang])}.</strong> {e(o["why_" + lang])}'
                    + (f' <a href="{e(o["url"])}">↗</a>' if o.get("url") else "") + "</li>\n" for o in DATA["other"])
    w = [
        shell.head(lang, e(t["title"]), e(t["desc"]), "hw-datasets").replace(
            '</head>', f'<link rel="stylesheet" href="{p}{shell._versioned("hw-datasets.css")}">\n</head>'),
        shell.header(lang, "hw-datasets"),
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>\n<p class="note">{e(t["checked"])}</p>'),
        '<main id="main" class="wrap doc hw">\n',
        f'<section>\n<h2>{e(t["h_totals"])}</h2>\n<p class="note">{e(t["totals_note"])}</p>\n{totals_html(t, tot)}</section>\n',
        f'<section>\n<h2>{e(t["h_table"])}</h2>\n<p class="note">{e(t["table_note"])}</p>\n{table_html(lang, t)}</section>\n',
        f'<section>\n<h2>{e(t["h_other"])}</h2>\n<ul class="hw-other">\n{other}</ul>\n</section>\n',
        f'<section>\n<h2>{e(t["h_missing"])}</h2>\n<p>{e(DATA["searched_" + lang])}.</p>\n</section>\n',
        f'<section>\n<h2>{e(t["h_unchecked"])}</h2>\n<p>{e(DATA["unchecked_" + lang])}</p>\n</section>\n',
        "</main>\n",
        shell.footer([f'<p><a href="{shell._rel(lang, lang, "lab")}">{e(t["back"])}</a> · {e(t["foot"])}</p>'], lang),
        f'<script src="{p}{shell._versioned("hw-datasets.js")}" defer></script>\n',
        shell.tail(lang),
    ]
    return "".join(w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang, path in (("he", ROOT / "handwriting-datasets.html"), ("en", ROOT / "en" / "handwriting-datasets.html")):
        s = page(lang)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_hw_datasets.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

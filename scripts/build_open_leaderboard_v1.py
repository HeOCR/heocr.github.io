"""Build the open leaderboard v1 pages: open-leaderboard.html (the board) and open-leaderboard-submit.html (how to submit),
Hebrew at the root and English under en/. Generated: do not edit the pages by hand.

    python3 scripts/build_open_leaderboard_v1.py           # write the pages
    python3 scripts/build_open_leaderboard_v1.py --check   # exit 1 if a page is out of date

The rows come from open-leaderboard/rows-v1.json, a copy of board/rows-v1.json of HeOCR/open-leaderboard-public, which CI
writes after it scores every merged entry with the pinned scorer (see ``heocr-bench submission``). Nothing here is typed in by hand.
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
DATA = ROOT / "open-leaderboard" / "rows-v1.json"
OUT = {"board": {"he": ROOT / "open-leaderboard.html", "en": ROOT / "en" / "open-leaderboard.html"},
       "submit": {"he": ROOT / "open-leaderboard-submit.html", "en": ROOT / "en" / "open-leaderboard-submit.html"}}
OLP = "https://github.com/HeOCR/open-leaderboard-public"
BENCH = "https://github.com/HeOCR/heocr-bench"
e = html.escape

SETS = {"p-mod-open-v0": {"he": "מסמכים מודרניים (P-mod-open v0)", "en": "Modern documents (P-mod-open v0)"}}
TYPES = {"open": {"he": "קוד פתוח", "en": "Open weights"}, "free-closed": {"he": "סגור, חינמי", "en": "Closed, free"},
         "paid": {"he": "בתשלום", "en": "Paid"}}
T = {
    "he": {"title": "הלוח הפתוח", "desc": "ציוני קריאה בעברית של כל מי שמגיש: הפלט של הקורא על קבוצות ציבוריות, ציון עם אותו מדד נעוץ.",
           "lede": "כל אחד יכול להגיש את הפלט של קורא על קבוצת מבחן ציבורית. ציון נקבע אוטומטית באותו מדד נעוץ, והשורה מתווספת ללוח.",
           "rank": "#", "reader": "קורא", "type": "סוג", "license": "רישיון", "cer": "שיעור שגיאת תווים בעמוד", "wer": "שגיאת מילים",
           "digest": "קובץ", "empty": "עדיין אין שורות בלוח.", "submit": "איך מגישים", "spec": "מבנה קובץ ההגשה",
           "note": "שיעור שגיאת תווים בעמוד: נמוך יותר טוב יותר. המדד והנרמול נעוצים בגרסה של המדד שבעמודה ‏“מדד”. התמונות הציבוריות של הקבוצה עם הסמל הממלכתי מוסתר, ולכן המספרים אינם ניתנים להשוואה עם ציוני v0 המלאים.",
           "scorer": "מדד", "by": "ההגשות נבדקות ב־CI במאגר", "only": "רק קבוצות ציבוריות: קבוצות סגורות וחסויות לא מתקבלות כאן.",
           "set": "קבוצה", "bench_link": "הקוד של המדד"},
    "en": {"title": "Open leaderboard", "desc": "Hebrew OCR scores for any reader anyone submits: its outputs on public sets, scored by one pinned scorer.",
           "lede": "Anyone can submit a reader's outputs on a public test set. CI scores them with the same pinned scorer and adds the row to the board.",
           "rank": "#", "reader": "Reader", "type": "Type", "license": "License", "cer": "Page character error rate", "wer": "Word error rate",
           "digest": "File", "empty": "No rows on the board yet.", "submit": "How to submit", "spec": "The submission file format",
           "note": "Page character error rate: lower is better. The metric and normalization are pinned to the scorer version in the Scorer column. The set's public images have the state emblem masked, so these numbers are not comparable with the full v0 scores.",
           "scorer": "Scorer", "by": "Submissions are checked by CI in", "only": "Public sets only: closed and sealed sets are never accepted here.",
           "set": "Set", "bench_link": "The scorer's code"},
}

SUBMIT = {
    "he": {"title": "הגשה ללוח הפתוח", "desc": "איך מגישים פלט של קורא ללוח הפתוח: קובץ JSON אחד, בקשת משיכה אחת.",
           "lede": "מריצים את הקורא על התמונות הציבוריות, כותבים את הטקסטים לקובץ JSON אחד, ופותחים בקשת משיכה. אין צורך בחשבון אצלנו ואין כלי נעול.",
           "steps": ("מורידים את התמונות הציבוריות של הקבוצה. P-mod-open v0 מכילה 65 תמונות (31 עמודים) בגרסה הנעוצה במאגר הנתונים.",
                     "מריצים את הקורא שלכם על כל תמונה ושומרים את הטקסט בסדר קריאה לוגי. ‏<code dir='ltr'>heocr-bench reproduce</code> מראה איך מריצים מערכות נפוצות.",
                     "כותבים קובץ אחד בפורמט למטה. בודקים אותו מקומית: <code dir='ltr'>heocr-bench submission check FILE</code>, ומחשבים את השורה: <code dir='ltr'>heocr-bench submission score FILE</code>.",
                     "פותחים בקשת משיכה שמוסיפה בדיוק קובץ אחד, <code dir='ltr'>entries/SET/NAME-VERSION.json</code>. שם הקובץ נגזר משם הקורא והגרסה. הוא לא משנה שום קובץ אחר.",
                     "CI בודק ומחשב את הציון עם הגרסה הנעוצה של המדד, ומציג את התוצאה בבקשה. אחרי המיזוג השורה עולה ללוח."),
           "fmt": "פורמט הקובץ", "fields": "שדות", "rules": "כללים",
           "rule_list": ("בדיוק שישה שדות. שדה נוסף נדחה.", "<code dir='ltr'>predictions</code>: יחידה אחת לכל מזהה של הקבוצה, בלי חסרים ובלי עודפים. טקסט ריק מותר.",
                         "UTF-8 בלי תווי בקרה: עד 400,000 תווים ליחידה ו־24 מגה־בייט בסך הכול.",
                         "<code dir='ltr'>settings</code>: 20 עד 4,000 תווים, מספיק כדי שמישהו אחר יריץ מחדש: גרסה, קבצי מודל, פקודה ופרומפט.",
                         "ההגשה והפלט ציבוריים בבקשה. לכן רק קבוצות שהרישיון שלהן מתיר זאת מתקבלות: היום P-mod-open v0 בלבד.",
                         "אין להגיש פלט שנוצר מקבוצות סגורות או חסויות, ואין לאמן על הקבוצה הציבורית ולהציג זאת כציון בלתי תלוי."),
           "back": "חזרה ללוח", "example": "דוגמה", "ref": "מדריך מלא בקוד: ", "typeinfo": "<code dir='ltr'>type</code>: ‏<code dir='ltr'>open</code> (משקלים פתוחים), <code dir='ltr'>free-closed</code> (סגור וחינמי), <code dir='ltr'>paid</code>. ‏<code dir='ltr'>weights</code>: ‏<code dir='ltr'>open</code> או <code dir='ltr'>closed</code>."},
    "en": {"title": "Submit to the open leaderboard", "desc": "How to submit a reader's outputs to the open leaderboard: one JSON file, one pull request.",
           "lede": "Run your reader on the public images, write the texts into one JSON file, and open a pull request. No account with us, no locked tool.",
           "steps": ("Download the set's public images. P-mod-open v0 has 65 images (31 pages) at the revision pinned in the dataset repository.",
                     "Run your reader on each image and keep the text in logical reading order. <code dir='ltr'>heocr-bench reproduce</code> shows how to run common systems.",
                     "Write one file in the format below. Check it locally with <code dir='ltr'>heocr-bench submission check FILE</code> and compute the row with <code dir='ltr'>heocr-bench submission score FILE</code>.",
                     "Open a pull request that adds exactly one file, <code dir='ltr'>entries/SET/NAME-VERSION.json</code>. The file name comes from the reader name and version. It changes no other file.",
                     "CI checks the file and scores it with the pinned scorer, and shows the result on the pull request. After the merge the row appears on the board."),
           "fmt": "File format", "fields": "Fields", "rules": "Rules",
           "rule_list": ("Exactly six fields. Any other field is refused.", "<code dir='ltr'>predictions</code>: one entry for each unit id of the set, none missing, none extra. Empty text is allowed.",
                         "UTF-8 without control characters: at most 400,000 characters per unit and 24 MB in all.",
                         "<code dir='ltr'>settings</code>: 20 to 4,000 characters, enough for someone else to rerun it: version, model files, command and prompt.",
                         "The file and its outputs are public in the pull request, so only sets whose terms allow that are accepted: today P-mod-open v0 only.",
                         "Never submit outputs produced on closed or sealed sets, and do not train on the public set and present the result as an independent score."),
           "back": "Back to the board", "example": "Example", "ref": "Full guide in the code: ", "typeinfo": "<code dir='ltr'>type</code>: <code dir='ltr'>open</code> (open weights), <code dir='ltr'>free-closed</code> (closed but free), <code dir='ltr'>paid</code>. <code dir='ltr'>weights</code>: <code dir='ltr'>open</code> or <code dir='ltr'>closed</code>."},
}
EXAMPLE = json.dumps({"schema": "heocr.submission.v1", "set": "p-mod-open-v0",
                      "reader": {"name": "Example OCR", "version": "1.2", "license": "Apache-2.0", "weights": "open", "type": "open",
                                 "url": "https://example.org/ocr"},
                      "settings": "example-ocr 1.2 from PyPI, defaults: example-ocr run IMAGE --lang he",
                      "text_format": "plain", "predictions": {"pmod-001-archive": "…", "pmod-001-scanner": "…"}},
                     indent=2, ensure_ascii=False)


def pct(value) -> str:
    return "–" if value is None else f"{value * 100:.2f}%"


def rows() -> dict:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if data.get("schema") != "heocr.board-rows.v1":
        raise SystemExit(f"{DATA}: unexpected schema")
    return data


def board(lang: str) -> str:
    t, data = T[lang], rows()
    w = [shell.head(lang, e(t["title"]), e(t["desc"]), "olb"), shell.header(lang, "olb"),
         shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>\n<p class="note">{e(t["only"])}</p>'),
         '<main id="main" class="wrap doc">\n',
         f'<p><a href="{shell._rel(lang, lang, "olb_submit")}">{e(t["submit"])}</a></p>\n']
    for set_id in dict.fromkeys(r["set"] for r in data["rows"]) or ():
        sel = [r for r in data["rows"] if r["set"] == set_id]
        w.append(f'<section id="{e(set_id)}">\n<h2>{e(SETS.get(set_id, {}).get(lang, set_id))}</h2>\n'
                 '<div class="benchmark-table"><div class="tablewrap"><table>\n<thead><tr>'
                 + "".join(f"<th>{e(t[k])}</th>" for k in ("rank", "reader", "type", "license", "cer", "wer", "scorer", "digest"))
                 + "</tr></thead>\n<tbody>\n")
        for i, r in enumerate(sel, 1):
            reader = r["reader"]
            name = f'{e(reader["name"])} <span dir="ltr">{e(reader["version"])}</span>'
            if reader.get("url"):
                name = f'<a href="{e(reader["url"])}">{name}</a>'
            head = r["headline"]
            w.append(f'<tr><td>{i}</td><th scope="row">{name}</th><td>{e(TYPES[reader["type"]][lang])}</td>'
                     f'<td dir="ltr">{e(reader["license"])}</td><td dir="ltr">{pct(head["value"])}</td><td dir="ltr">{pct(head.get("wer"))}</td>'
                     f'<td dir="ltr">{e(r["scorer"]["version"])}</td>'
                     f'<td><a href="{OLP}/blob/main/{e(r["entry"])}" dir="ltr">{e(r["submission_sha256"][:8])}</a></td></tr>\n')
        w.append("</tbody></table></div></div>\n</section>\n")
    if not data["rows"]:
        w.append(f'<p>{e(t["empty"])}</p>\n')
    w.append(f'<p class="note">{e(t["note"])}</p>\n<p class="note">{e(t["by"])} <a href="{OLP}">HeOCR/open-leaderboard-public</a>. '
             f'<a href="{BENCH}">{e(t["bench_link"])}</a>.</p>\n</main>\n')
    w.append(shell.footer([f'<p><a href="{shell._rel(lang, lang, "bench")}">{e(shell.STR[lang]["nav"]["bench"])}</a> · <a href="./">HeOCR</a></p>'], lang))
    w.append(shell.tail(lang))
    return "".join(w)


def submit(lang: str) -> str:
    t = SUBMIT[lang]
    w = [shell.head(lang, e(t["title"]), e(t["desc"]), "olb_submit"), shell.header(lang, "olb_submit"),
         shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>'), '<main id="main" class="wrap doc">\n',
         "<ol>\n" + "".join(f"<li>{s}</li>\n" for s in t["steps"]) + "</ol>\n",
         f'<h2>{e(t["fmt"])}</h2>\n<p>{t["typeinfo"]}</p>\n<h3>{e(t["example"])}</h3>\n<pre dir="ltr"><code>{e(EXAMPLE)}</code></pre>\n',
         f'<h3>{e(t["rules"])}</h3>\n<ul>\n' + "".join(f"<li>{s}</li>\n" for s in t["rule_list"]) + "</ul>\n",
         f'<p>{e(t["ref"])}<a href="{BENCH}/blob/main/docs/submission.md">docs/submission.md</a></p>\n',
         f'<p><a href="{shell._rel(lang, lang, "olb")}">{e(t["back"])}</a></p>\n</main>\n',
         shell.footer([f'<p><a href="{OLP}">HeOCR/open-leaderboard-public</a> · <a href="./">HeOCR</a></p>'], lang), shell.tail(lang)]
    return "".join(w)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for kind, build in (("board", board), ("submit", submit)):
        for lang, path in OUT[kind].items():
            text = build(lang)
            if a.check:
                if not path.exists() or path.read_text(encoding="utf-8") != text:
                    stale.append(str(path.relative_to(ROOT)))
            else:
                path.write_text(text, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "- run python3 scripts/build_open_leaderboard_v1.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

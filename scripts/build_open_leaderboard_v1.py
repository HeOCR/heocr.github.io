"""Build the open leaderboard v1 pages: open-leaderboard.html (the board) and open-leaderboard-submit.html (how to submit),
Hebrew at the root and English under en/. Generated: do not edit the pages by hand.

    python3 scripts/build_open_leaderboard_v1.py           # write the pages
    python3 scripts/build_open_leaderboard_v1.py --check   # exit 1 if a page is out of date

The three files in open-leaderboard/ are copies of board/ in HeOCR/open-leaderboard-entries. rows-v1.json: CI writes it after it scores
every merged entry with the pinned scorer (see ``heocr-bench submission``). notes.json: text about a set or a reader.
exposure.json: what each reader saw of a set in training; a set listed there is shown in name order, without ranks, and a
reader with no text there stops the build. No figure here is typed in by hand.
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

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "open-leaderboard" / "rows-v1.json"
NOTES, EXPOSURE = DATA.with_name("notes.json"), DATA.with_name("exposure.json")
OUT = {"board": {"he": ROOT / "open-leaderboard.html", "en": ROOT / "en" / "open-leaderboard.html"},
       "submit": {"he": ROOT / "open-leaderboard-submit.html", "en": ROOT / "en" / "open-leaderboard-submit.html"}}
OLB = "https://github.com/HeOCR/open-leaderboard-entries"
BENCH = "https://github.com/HeOCR/heocr-bench"
RIVOK = '<a href="https://github.com/RivoksLab/hebrew-ocr-benchmark"><bdi dir="ltr">Rivok Labs</bdi></a>'
e = html.escape

# In page order. "take": the set accepts submissions; the others show our own runs only.
SETS = {
    "p-mod-open-v0": {"take": True, "he": "מסמכים מודרניים", "en": "Modern documents", "code": "P-mod-open v0"},
    "hw-lines-kids-dev-v1": {"take": True, "he": "שורות בכתב יד של ילד", "en": "A child's handwritten lines", "code": "hw-lines-kids-dev-v1"},
    "rivok-v1-pages": {"take": False, "he": "עמודים של Rivok Labs", "en": "Rivok Labs pages", "code": "set-v1"},
    "rivok-v1-oldbooks": {"take": False, "he": "שורות מספרים ישנים של Rivok Labs", "en": "Rivok Labs old-book lines", "code": "set-v1"},
    "rivok-v1-mixed-he": {"take": False, "he": "שורות סינתטיות בעברית ובאנגלית של Rivok Labs", "en": "Rivok Labs synthetic Hebrew-English lines", "code": "set-v1"},
}
TYPES = {"open": {"he": "משקלים פתוחים", "en": "Open weights"}, "free-closed": {"he": "סגור, חינמי", "en": "Closed, free"},
         "paid": {"he": "בתשלום", "en": "Paid"}}
# The short word in the "Seen in training" column, by how the reader's exposure text (English) begins. The full text is one tap away.
SEEN = (("Trained on this set", {"he": "אומן על הקבוצה", "en": "Trained on it"}),
        ("At least ", {"he": "חלק מהטקסט", "en": "Some of the text"}),
        ("None of these images", {"he": "חלק מהטקסט", "en": "Some of the text"}),
        ("Cannot be checked", {"he": "לא פורסם", "en": "Not published"}),
        ("Unknown", {"he": "לא ידוע", "en": "Unknown"}))
METRICS = {"micro_page_cer", "micro_cer"}
# The site's phone tables give a third of the width to the first column; here that is the rank.
WIDTHS = {"rank": ' style="width:3.4rem"', "reader": ' style="width:auto;text-align:start"', "cer": ' style="width:5.2rem"', "wer": ' style="width:5.2rem"',
          "seen": ' style="width:7rem"'}
T = {
    "he": {"title": "הלוח הפתוח", "desc": "ציוני קריאה בעברית של כל מי שמגיש: הפלט של הקורא על קבוצות ציבוריות, ציון עם אותו מדד נעוץ.",
           "lede": "כל אחד יכול להגיש את הפלט של קורא על קבוצת מבחן ציבורית. הציון נקבע אוטומטית באותו מדד נעוץ, והשורה מתווספת ללוח.",
           "rank": "מקום", "reader": "קורא", "license": "רישיון", "cer": "שגיאת תווים", "wer": "שגיאת מילים", "seen": "נראה באימון",
           "nc": "לא מסחרי", "entry": "קובץ ההגשה", "empty": "עדיין אין שורות בלוח.", "submit": "איך מגישים", "about_row": "על השורה הזו", "about_seen": "מה הקורא ראה באימון",
           "about_set": "עוד על הקבוצה", "version": "גרסה", "type": "סוג", "scorer": "מדד", "settings": "הגדרות",
           "note": "שיעור השגיאה: נמוך יותר טוב יותר. הוא יכול לעבור 100% כשהקורא מוסיף טקסט שאינו בתמונה.",
           "ours": "גרסאות וקוראים של HeOCR",
           "unranked": "לפי סדר השמות, בלי דירוג. הרצות שלנו; הקבוצה אינה פתוחה להגשות.",
           "by": "ההגשות נבדקות אוטומטית במאגר", "only": "רק קבוצות ציבוריות: קבוצות סגורות וחסויות לא מתקבלות כאן.",
           "bench_link": "הקוד של המדד",
           "no_rivok": "קבוצות המבחן של {} אינן בלוח: חלק מהן חופף לנתוני האימון של הקוראים שלנו, וההשוואה לא הייתה הוגנת. נוסיף אותן אחרי שנאמן את הקוראים מחדש בלי התמונות האלה."},
    "en": {"title": "Open leaderboard", "desc": "Hebrew OCR scores for any reader anyone submits: its outputs on public sets, scored by one pinned scorer.",
           "lede": "Anyone can submit a reader's outputs on a public test set. The same pinned scorer scores them automatically, and the row is added to the board.",
           "rank": "Rank", "reader": "Reader", "license": "License", "cer": "Character errors", "wer": "Word errors", "seen": "Seen in training",
           "nc": "Non-commercial", "entry": "Entry file", "empty": "No rows on the board yet.", "submit": "How to submit", "about_row": "About this row", "about_seen": "What the reader saw in training",
           "about_set": "More about this set", "version": "Version", "type": "Type", "scorer": "Scorer", "settings": "Settings",
           "note": "Error rate: lower is better. It can pass 100% when a reader adds text that is not in the image.",
           "ours": "HeOCR versions and readers",
           "unranked": "In name order, not ranked. Our own runs; this set is not open to submissions.",
           "by": "Submissions are checked automatically in", "only": "Public sets only: closed and sealed sets are never accepted here.",
           "bench_link": "The scorer's code",
           "no_rivok": "The test sets of {} are not on this board: parts of them overlap with our readers' training data, so the comparison would not be fair. We will add them after we retrain those readers without these images."},
}

SUBMIT = {
    "he": {"title": "הגשה ללוח הפתוח", "desc": "איך מגישים פלט של קורא ללוח הפתוח: קובץ JSON אחד, בקשת משיכה אחת.",
           "lede": "מריצים את הקורא על התמונות הציבוריות, כותבים את הטקסטים לקובץ JSON אחד, ופותחים בקשת משיכה. אין צורך בחשבון אצלנו ואין כלי נעול.",
           "steps": ("מורידים את התמונות הציבוריות של הקבוצה, בגרסה שהמדד נועץ: <a href='https://huggingface.co/datasets/HeOCR/p-mod-open-v0'><code dir='ltr'>p-mod-open-v0</code></a> (65 תמונות של 31 עמודים) או <a href='https://huggingface.co/datasets/HeOCR/hebrew-handwriting-lines-v1'><code dir='ltr'>hw-lines-kids-dev-v1</code></a> (90 שורות בכתב יד). פקודות ההורדה במדריך המלא למטה. ‏<code dir='ltr'>heocr-bench units --set SET</code> מציג את המזהה של כל תמונה.",
                     "מריצים את הקורא שלכם על כל תמונה ושומרים את הטקסט בסדר קריאה לוגי. ‏<code dir='ltr'>heocr-bench reproduce</code> מראה איך מריצים מערכות נפוצות.",
                     "כותבים קובץ אחד בפורמט למטה. בודקים אותו מקומית: <code dir='ltr'>heocr-bench submission check FILE</code>, ומחשבים את השורה: <code dir='ltr'>heocr-bench submission score FILE</code>.",
                     "פותחים בקשת משיכה שמוסיפה בדיוק קובץ אחד, <code dir='ltr'>entries/SET/NAME-VERSION.json</code>. שם הקובץ נגזר משם הקורא והגרסה. הוא לא משנה שום קובץ אחר.",
                     "CI בודק ומחשב את הציון עם הגרסה הנעוצה של המדד, ומציג את התוצאה בבקשה. אחרי המיזוג השורה עולה ללוח."),
           "fmt": "פורמט הקובץ", "fields": "שדות", "rules": "כללים",
           "rule_list": ("בדיוק שישה שדות. שדה נוסף נדחה.", "<code dir='ltr'>predictions</code>: יחידה אחת לכל מזהה של הקבוצה, בלי חסרים ובלי עודפים. טקסט ריק מותר.",
                         "UTF-8 בלי תווי בקרה: עד 400,000 תווים ליחידה ו־24 מגה־בייט בסך הכול.",
                         "<code dir='ltr'>settings</code>: 20 עד 4,000 תווים, מספיק כדי שמישהו אחר יריץ מחדש: גרסה, קבצי מודל, פקודה ופרומפט.",
                         "ההגשה והפלט ציבוריים בבקשה. לכן רק קבוצות שהרישיון שלהן מתיר זאת מתקבלות: היום <code dir='ltr'>p-mod-open-v0</code> ו־<code dir='ltr'>hw-lines-kids-dev-v1</code>.",
                         "אין להגיש פלט שנוצר מקבוצות סגורות או חסויות, ואין לאמן על הקבוצה הציבורית ולהציג זאת כציון בלתי תלוי."),
           "back": "חזרה ללוח", "example": "דוגמה", "ref": "מדריך מלא בקוד: ", "typeinfo": "<code dir='ltr'>type</code>: ‏<code dir='ltr'>open</code> (משקלים פתוחים), <code dir='ltr'>free-closed</code> (סגור וחינמי), <code dir='ltr'>paid</code>. ‏<code dir='ltr'>weights</code>: ‏<code dir='ltr'>open</code> או <code dir='ltr'>closed</code>."},
    "en": {"title": "Submit to the open leaderboard", "desc": "How to submit a reader's outputs to the open leaderboard: one JSON file, one pull request.",
           "lede": "Run your reader on the public images, write the texts into one JSON file, and open a pull request. No account with us, no locked tool.",
           "steps": ("Download the set's public images at the revision the scorer pins: <a href='https://huggingface.co/datasets/HeOCR/p-mod-open-v0'><code dir='ltr'>p-mod-open-v0</code></a> (65 images of 31 pages) or <a href='https://huggingface.co/datasets/HeOCR/hebrew-handwriting-lines-v1'><code dir='ltr'>hw-lines-kids-dev-v1</code></a> (90 handwritten lines). The full guide below has the download commands. <code dir='ltr'>heocr-bench units --set SET</code> lists each image's id.",
                     "Run your reader on each image and keep the text in logical reading order. <code dir='ltr'>heocr-bench reproduce</code> shows how to run common systems.",
                     "Write one file in the format below. Check it locally with <code dir='ltr'>heocr-bench submission check FILE</code> and compute the row with <code dir='ltr'>heocr-bench submission score FILE</code>.",
                     "Open a pull request that adds exactly one file, <code dir='ltr'>entries/SET/NAME-VERSION.json</code>. The file name comes from the reader name and version. It changes no other file.",
                     "CI checks the file and scores it with the pinned scorer, and shows the result on the pull request. After the merge the row appears on the board."),
           "fmt": "File format", "fields": "Fields", "rules": "Rules",
           "rule_list": ("Exactly six fields. Any other field is refused.", "<code dir='ltr'>predictions</code>: one entry for each unit id of the set, none missing, none extra. Empty text is allowed.",
                         "UTF-8 without control characters: at most 400,000 characters per unit and 24 MB in all.",
                         "<code dir='ltr'>settings</code>: 20 to 4,000 characters, enough for someone else to rerun it: version, model files, command and prompt.",
                         "The file and its outputs are public in the pull request, so only sets whose terms allow that are accepted: today <code dir='ltr'>p-mod-open-v0</code> and <code dir='ltr'>hw-lines-kids-dev-v1</code>.",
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
    unknown = {r["set"] for r in data["rows"]} - SETS.keys()
    if unknown or {r["headline"]["metric"] for r in data["rows"]} - METRICS:
        raise SystemExit(f"{DATA}: a set or metric this page has no words for: {sorted(unknown)}")
    return data


def texts(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def of(table: dict, reader: dict, lang: str) -> str | None:
    """The text for this exact version, or else for this reader."""
    for key in (f"{reader['name']} {reader['version']}", reader["name"]):
        if key in table:
            return table[key][lang == "en"]
    return None


def short_name(reader: dict) -> str:
    """Name and version as they fit on the row; the full version is in the row's details. A model file name or, for a model
    with its own name, the Tesseract version says little here, so it is left to the details. A long hash is cut to eight."""
    name, first = reader["name"], reader["version"].split(",")[0]
    if first.startswith("tesseract "):
        first = first.split()[1] if name.startswith("Tesseract") else ""
    if first.endswith(".gguf"):
        first = ""
    return f"{name} {first[:8] if re.fullmatch(r'[0-9a-f]{12,}', first) else first}".strip()


def more(label: str, parts: list[str]) -> str:
    inner = "".join(f'<small class="benchmark-fraction" style="overflow-wrap:anywhere">{p}</small>' for p in parts)
    return f'<details class="cell-more"><summary title="{e(label)}" aria-label="{e(label)}"></summary>{inner}</details>'


def seen_cell(t: dict, lang: str, exposure: dict, reader: dict) -> str:
    english, text = of(exposure, reader, "en"), of(exposure, reader, lang)
    if not text:
        raise SystemExit(f"{EXPOSURE}: no text for {reader['name']} {reader['version']}")
    word = next((w[lang] for start, w in SEEN if english.startswith(start)), None)
    if word is None:
        raise SystemExit(f"{EXPOSURE}: no short word for: {english}")
    return f'<td>{e(word)}{more(t["about_seen"], [e(text)])}</td>'


def table(lang: str, set_id: str, sel: list[dict], notes: dict, exposure: dict | None) -> str:
    t, ranked, wer = T[lang], exposure is None, any(r["headline"].get("wer") is not None for r in sel)
    if not ranked:
        sel = sorted(sel, key=lambda r: (r["reader"]["name"].lower(), r["reader"]["version"]))
    cols = (["rank"] if ranked else []) + ["reader", "cer"] + (["wer"] if wer else []) + ([] if ranked else ["seen"])
    w = [f'<div class="set-block"><div class="benchmark-table"><div class="tablewrap"><table aria-label="{e(SETS[set_id][lang])}">\n<thead><tr>'
         + "".join(f'<th scope="col"{WIDTHS.get(c, "")}>{e(t[c])}</th>' for c in cols) + "</tr></thead>\n<tbody>\n"]
    for i, r in enumerate(sel, 1):
        reader, head = r["reader"], r["headline"]
        name = f'<bdi dir="ltr">{e(short_name(reader))}</bdi>'
        if reader.get("url"):
            name = f'<a href="{e(reader["url"])}">{name}</a>'
        if "-NC" in reader["license"]:
            name += f' <span class="reader-access">{e(t["nc"])}</span>'
        about = [e(x) for x in (of(notes, reader, lang),) if x]
        about += [f'{e(t["version"])}: <bdi dir="ltr">{e(reader["version"])}</bdi>. {e(t["type"])}: {e(TYPES[reader["type"]][lang])}. '
                  f'{e(t["license"])}: <bdi dir="ltr">{e(reader["license"])}</bdi>. '
                  f'{e(t["scorer"])}: <bdi dir="ltr">{e(r["scorer"]["package"])} {e(r["scorer"]["version"])}</bdi>.',
                  f'{e(t["settings"])}: <bdi dir="ltr">{e(r["settings"])}</bdi>']
        if SETS[set_id]["take"]:   # the other sets are figures only: their entry files hold the pages' text, so no link
            about.append(f'{e(t["entry"])}: <a href="{OLB}/blob/main/{e(r["entry"])}"><bdi dir="ltr">{e(r["submission_sha256"][:8])}</bdi></a>')
        cells = [f'<td style="min-width:0">{i}</td>'] if ranked else []
        cells += [f'<th scope="row" style="white-space:normal;overflow-wrap:break-word">{name}{more(t["about_row"], about)}</th>', f'<td class="num"><bdi dir="ltr">{pct(head["value"])}</bdi></td>']
        cells += [f'<td class="num"><bdi dir="ltr">{pct(head.get("wer"))}</bdi></td>'] if wer else []
        cells += [] if ranked else [seen_cell(t, lang, exposure, reader)]
        w.append(f'<tr{" class=" + chr(34) + "ours" + chr(34) if reader["name"].startswith("heocr") else ""}>{"".join(cells)}</tr>\n')
    return "".join(w) + "</tbody></table></div></div></div>\n"


def section(lang: str, set_id: str, sel: list[dict], notes: dict, exposure: dict | None) -> str:
    t, x = T[lang], SETS[set_id]
    w = [f'<section id="{e(set_id)}">\n<h2>{e(x[lang])} <small class="set-code"><bdi dir="ltr">{e(x["code"])}</bdi></small></h2>\n']
    about = notes.get("set", ("", ""))[lang == "en"]
    if about:
        first, _, rest = about.partition(". ")
        w.append(f'<p class="note">{e(first)}{"." if rest else ""}{" " + e(t["unranked"]) if exposure is not None else ""}</p>\n')
    w.append(table(lang, set_id, sel, notes, exposure))
    if about and rest:
        w.append(f'<details class="note"><summary>{e(t["about_set"])}</summary><p>{e(rest)}</p></details>\n')
    return "".join(w) + "</section>\n"


def board(lang: str) -> str:
    t, data, notes, exposure = T[lang], rows(), texts(NOTES), texts(EXPOSURE)
    w = [shell.head(lang, e(t["title"]), e(t["desc"]), "olb"), shell.header(lang, "olb"),
         shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>\n<p class="note">{e(t["only"])}</p>'),
         '<main id="main" class="wrap doc">\n',
         f'<p><a href="{shell._rel(lang, lang, "olb_submit")}">{e(t["submit"])}</a></p>\n']
    if data["rows"]:
        w.append(f'<p class="note">{e(t["note"])}</p>\n<p class="note ours-legend"><i></i>{e(t["ours"])}</p>\n')
    for set_id in SETS:
        sel = [r for r in data["rows"] if r["set"] == set_id]
        if sel:
            w.append(section(lang, set_id, sel, notes.get(set_id, {}), exposure.get(set_id)))
    if not data["rows"]:
        w.append(f'<p>{e(t["empty"])}</p>\n')
    if not any(r["set"].startswith("rivok-") for r in data["rows"]):
        w.append(f'<p class="note" id="rivok-sets">{e(t["no_rivok"]).format(RIVOK)}</p>\n')
    w.append(f'<p class="note">{e(t["by"])} <a href="{OLB}"><bdi dir="ltr">HeOCR/open-leaderboard-entries</bdi></a>. '
             f'<a href="{BENCH}">{e(t["bench_link"])}</a>.</p>\n'
             f'<p><a href="{shell._rel(lang, lang, "bench")}">{e(shell.STR[lang]["nav"]["bench"])}</a></p>\n</main>\n')
    w.append(shell.footer(lang))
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
         f'<p><a href="{shell._rel(lang, lang, "olb")}">{e(t["back"])}</a> · <a href="{OLB}">HeOCR/open-leaderboard-entries</a></p>\n</main>\n',
         shell.footer(lang), shell.tail(lang)]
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

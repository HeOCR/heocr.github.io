"""Build htext.html (Hebrew, root) and en/htext.html from htext/corpora.json.

    python3 scripts/build_htext.py                       # write both pages
    python3 scripts/build_htext.py --check               # exit 1 if a committed page is out of date
    python3 scripts/build_htext.py --import-card pby PATH/corpus_card.json
                                                         # refresh one corpus's counts from its htext card, then build

Standard library only. The markup follows the "Bounding Box" design (design/brand-handover/site/htext.html): styles are
site.css and the shell is scripts/shell.py, as on every page.
When htext publishes a corpus or a new version, add or update its entry in corpora.json (counts come from the
corpus card in HeOCR/htext, data/<corpus>/<version>/corpus_card.json), then rebuild.

Line counts follow one rule, shared with index.html and datasets (FIX-03, site review 2): a repository's lines are
the sum over its live releases (not withdrawn, not superseded by a later release's `previous`) of every published
file, pointed and unpointed counted separately, leaving out the Israel + US variant (a subset of the Israel files).
The builder writes the result to htext/line_counts.json (`repositories[<HF repo id>]`: lines, unpointed, pointed,
by_subset, releases); --check fails if it is stale. Other page builders should read the counts from there.
"""
from __future__ import annotations

import argparse, html, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_datasets import load_catalog, release_links, statistic, version_history, version_name
import shell  # noqa: E402  (head, header, footer: one source for every page)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "htext" / "corpora.json"
COUNTS = ROOT / "htext" / "line_counts.json"

T = {
    "en": {
        "title": "htext",
        "desc": "htext: openly licensed Hebrew text for training Hebrew OCR, in three releases (CC0, CC BY, CC BY-SA), with a rights record for every entry.",
        "lede_strong": "Open Hebrew text for training OCR recognizers.",
        "lede_pointer": "Looking to extract text from a file or an image? Go to the <a href=\"download.html\">download page</a>. This page is for people who build or train models.",
        "lede": "htext holds {lines} lines of Hebrew text, plain and with niqqud. Every work or document carries its own rights record: its status in Israel and in the US, its licence and its credit line. htext is published as three releases, one per licence (CC0, CC BY, CC BY-SA), so you can pick the terms you need; the core release, htext-cc0, can be used without conditions.",
        "total_note": "The total adds the line counts of the three published releases (htext-cc0, htext-by, htext-by-sa); they are de-duplicated builds from component versions that differ slightly from today’s source repositories (they include 98,682 lines of a withdrawn Project Ben-Yehuda version; the Knesset-laws part comes from an older commit and the BY-SA release is de-duplicated), so the per-source counts add up to 12,182 fewer in net.",
        "updated": "Updated {d}. Figures come from each corpus card and are rebuilt from <a href=\"{json}\">corpora.json</a>.",
        "toc": [("releases", "Releases"), ("what", "What htext is"), ("corpora", "Corpora"), ("rights", "Rights"), ("use", "Download and use"),
                ("credit", "Credit"), ("licence", "Licence")],
        "what_p": [
            "htext collects Hebrew text whose rights are clear enough to publish openly, and turns it into training lines for "
            "<a href=\"https://github.com/HeOCR/hocrsyngen\">hocrsyngen</a>, HeOCR's synthetic page generator. The generator "
            "renders each line onto synthetic pages, so the recognizers learn real Hebrew vocabulary, spelling and punctuation, "
            "not only made-up text.",
            "Each source has its own builder, its own corpus and its own card. A build reads a pinned copy of the source, "
            "computes rights per entry, cleans and cuts the text, and checks that no line overlaps HeOCR's evaluation text. "
            "Only the files a card lists are published.",
        ],
        "stat_lines": "lines", "stat_works": "works", "stat_works_laws": "works and laws", "stat_works_laws_books": "works, laws and books", "stat_corpora": "corpus versions", "stat_corpus": "corpus version", "stat_bytes": "of text",
        "corpora_h": "Text sources",
        "versions": "Versions",
        "releases_h": "Releases",
        "releases_p": "Choose a collection by licence. Each source keeps its own release history and rights record.",
        "tier_pending": "Publication pending",
        "c_in": "Release",
        "planned_h": "Planned sources",
        "planned_p": "Sources being prepared. Each is published only after its rights are checked entry by entry.",
        "repo_lines": "{n} lines ({u} unpointed + {p} pointed)", "repo_lines_plain": "{n} lines", "repo_versions": "{k} versions", "repo_latest": "latest {t}", "count_rule": "Per-corpus line counts add up every live version of a repository as built, pointed and unpointed lines counted separately; the Israel + US variant is a subset and is not added. They can differ slightly from a release’s published total, which counts the merged release after de-duplication and rights checks.",
        "c_source": "Source", "c_release": "Release", "c_card": "Corpus card", "c_prev": "Earlier version", "c_issues": "known issues", "c_withdrawn": "withdrawn {d}: its files overlapped HeOCR's evaluation text", "c_withdrawn_rights": "withdrawn {d}: replaced after a rights re-check of some works", "c_status_withdrawn": "withdrawn", "c_zenodo": "Zenodo (DOI)", "c_zenodo_all": "all versions", "c_hf": "Hugging Face", "c_hf_filtered": "Corrected check: zero shared 6-grams across 16 evaluation pools for these exact text files", "c_hf_same": "the same files as the GitHub release", "c_works": "{w} of {c} catalogue works have lines in this corpus; {u} also in the Israel + US variant.",
        "th_file": "File", "th_variant": "Variant", "th_subset": "Subset", "th_lines": "Lines", "th_works": "Works", "th_laws": "Laws", "th_books": "Books", "th_size": "Size",
        "th_pages": "Articles", "th_sittings": "Sittings",
        "c_privacy": "The private-name filter removed {lines} lines before publication.",
        "c_laws": "{w} of {c} laws in the catalogue have lines in this corpus.",
        "c_books": "All {w} books have lines in this corpus, in both forms. The pointed and plain files hold the same verses; the totals count both files, shown as pointed and unpointed parts.",
        "c_quality": {"transcription": "Text: transcribed by people.",
                      "ocr_layer": "Text: the OCR layer of the scans, filtered against a lexicon. An eye check of {k} random lines against the scans found an error in {l} ({lr}) and {ww} wrong words of {sw} ({wr})."},
        "total": "Total",
        "variant": {"il": "Israel", "il_us": "Israel + US"},
        "subset": {"plain": "plain", "niqqud": "niqqud", "ocr_layer": "OCR layer", "transcription": "transcription"},
        "variants_note": "<b>Israel</b>: every line comes from a work that is public domain in Israel. <b>Israel + US</b>: the subset that is also public domain in the US. <b>niqqud</b> lines are pointed; <b>plain</b> lines carry no points.",
        "rights_h": "Rights",
        "rights_p": [
            "Every entry has a rights record with two fields, <code>pd_israel</code> and <code>pd_us</code>, each with the basis it was computed from and the year it holds for. A corpus variant includes an entry only if its record passes that variant's rule. The records are published with each corpus.",
            "A translation counts as public domain only if both its author and its translator are. Every entry also records its source licence and credit line, so each release can be rebuilt and filtered. No release takes text under a non-commercial (NC) or no-derivatives (ND) licence, and text never crosses releases: a CC0 build never contains a CC BY or CC BY-SA line.",
            "The rights fields are the project's reading of the law, not legal advice.",
        ],
        "rights_basis": "Basis, {n}",
        "use_h": "Download and use",
        "use_p": "Use the release links above to download the text files. The corpus cards and SHA-256 checksums are in the source repository. Every file is UTF-8 with one line per row, NFC normalised, with no blank lines.",
        "use_steps": "Download the files and check them against the published checksums:",
        "use_gen": "Use a file as training text for hocrsyngen, which records it as <code>external:sha256:&lt;hex&gt;</code>:",
        "use_build": "Or rebuild a corpus from its source: each corpus has a build guide in the repository, for example <a href=\"{doc}\">the PBY guide</a>.",
        "credit_h": "Credit",
        "credit_p": "Follow the attribution terms for CC BY and CC BY-SA material. For CC0 material, HeOCR also asks that you carry these acknowledgements into dataset or model cards. Each source is listed once; the NOTICE and edition files of every version are linked after its credit line.",
        "licence_h": "Licence",
        "licence_p": "Each release carries its own licence, listed under <a href=\"#releases\">Releases</a>; the CC BY and CC BY-SA terms bind the source text. HeOCR's own processing and metadata, meaning the rights and line indexes, exclusion lists, cards and checksums, are dedicated to the public domain under <a href=\"https://creativecommons.org/publicdomain/zero/1.0/\">CC0 1.0</a> in every release, as far as they can be separated from the text. The builder code is under the <a href=\"https://github.com/HeOCR/htext/blob/main/LICENSE\">MIT licence</a>.",
        "footer": "Created by <a href=\"http://www.shaypalachy.com/\">Shay Palachy Affek</a> and the HeOCR maintainers.",
        "mb": "{x} MB",
    },
    "he": {
        "title": "htext",
        "desc": "htext: טקסט עברי ברישיונות פתוחים לאימון OCR עברי, בשלוש גרסאות (CC0,‏ CC BY,‏ CC BY-SA), עם רישום זכויות לכל פריט.",
        "lede_strong": "טקסט עברי פתוח לאימון מנועי זיהוי תווים (OCR).",
        "lede_pointer": "מחפשים לחלץ טקסט מקובץ או מתמונה? עברו ל<a href=\"download.html\">עמוד ההורדה</a>. העמוד הזה מיועד למי שבונה או מאמן מודלים.",
        "lede": "htext מרכז {lines} שורות טקסט עברי, עם ניקוד ובלעדיו. לכל יצירה או מסמך יש רישום זכויות משלו: מעמדו בישראל ובארה\"ב, הרישיון שלו ושורת הקרדיט שלו. htext מתפרסם בשלוש גרסאות, אחת לכל רישיון (CC0,‏ CC BY,‏ CC BY-SA), כדי שתוכלו לבחור את התנאים שמתאימים לכם; גרסת הליבה, htext-cc0, ניתנת לשימוש בלי תנאים.",
        "total_note": "הסכום מחבר את מספרי השורות של שלוש הגרסאות שפורסמו (htext-cc0, htext-by, htext-by-sa); אלה בניות ללא כפילויות מגרסאות רכיבים שנבדלות מעט ממאגרי המקור של היום (הן כוללות 98,682 שורות מגרסה שנסגרה של פרויקט בן־יהודה; החלק של חוקי הכנסת מגיע מקומיט ישן יותר, וגרסת BY-SA נבנתה ללא כפילויות), ולכן סכום המספרים לפי מקור נמוך ב־12,182 שורות בסך הכול.",
        "updated": "עודכן ב־{d}. המספרים לקוחים מכרטיס כל מאגר ונבנים מחדש מתוך <a href=\"{json}\">corpora.json</a>.",
        "toc": [("releases", "גרסאות"), ("what", "מה זה htext"), ("corpora", "מאגרים"), ("rights", "זכויות"), ("use", "הורדה ושימוש"),
                ("credit", "קרדיט"), ("licence", "רישיון")],
        "what_p": [
            "htext אוסף טקסט עברי שזכויותיו ברורות דיין לפרסום פתוח, והופך אותו לשורות אימון עבור "
            "<a href=\"https://github.com/HeOCR/hocrsyngen\">hocrsyngen</a>, מחולל העמודים הסינתטיים של HeOCR. המחולל "
            "מצייר כל שורה על עמודים סינתטיים, כך שמנועי הזיהוי לומדים אוצר מילים, כתיב ופיסוק עבריים אמיתיים, "
            "ולא רק טקסט מומצא.",
            "לכל מקור יש בונה משלו, מאגר משלו וכרטיס משלו. בנייה קוראת עותק נעוץ של המקור, מחשבת זכויות לכל פריט, "
            "מנקה וחותכת את הטקסט, ובודקת ששום שורה אינה חופפת לטקסט ההערכה של HeOCR. "
            "רק הקבצים שהכרטיס מונה מתפרסמים.",
        ],
        "stat_lines": "שורות", "stat_works": "יצירות", "stat_works_laws": "יצירות וחוקים", "stat_works_laws_books": "יצירות, חוקים וספרים", "stat_corpora": "גרסאות מאגר", "stat_corpus": "גרסת מאגר", "stat_bytes": "טקסט",
        "corpora_h": "מקורות הטקסט",
        "versions": "גרסאות",
        "releases_h": "גרסאות",
        "releases_p": "בחרו אוסף לפי רישיון. לכל מקור נשמרים היסטוריית הגרסאות ורישום הזכויות שלו.",
        "tier_pending": "טרם פורסם",
        "c_in": "גרסת htext",
        "planned_h": "מקורות מתוכננים",
        "planned_p": "מקורות בהכנה. כל אחד מתפרסם רק אחרי שזכויותיו נבדקו פריט אחר פריט.",
        "repo_lines": "{n} שורות ({u} ללא ניקוד + {p} מנוקדות)", "repo_lines_plain": "{n} שורות", "repo_versions": "{k} גרסאות", "repo_latest": "אחרונה: {t}", "count_rule": "מספרי השורות לכל מאגר מחברים את כל הגרסאות הפעילות שלו כפי שנבנו, ושורות מנוקדות ולא מנוקדות נספרות בנפרד; גרסת ישראל + ארה\"ב היא תת־קבוצה ואינה נוספת. ייתכן שהם יהיו שונים מעט מהסכום שמפורסם לכל גרסה, שסופר את הגרסה המאוחדת אחרי הסרת כפילויות ובדיקות זכויות.",
        "c_source": "מקור", "c_release": "גרסה", "c_card": "כרטיס המאגר", "c_prev": "גרסה קודמת", "c_issues": "בעיות ידועות", "c_withdrawn": "הוסרה ב־{d}: הקבצים שלה חפפו לטקסט ההערכה של HeOCR", "c_withdrawn_rights": "הוסרה ב־{d}: הוחלפה אחרי בדיקה חוזרת של הזכויות בחלק מהיצירות", "c_status_withdrawn": "הוסר", "c_zenodo": "Zenodo (DOI)", "c_zenodo_all": "כל הגרסאות", "c_hf": "Hugging Face", "c_hf_filtered": "בבדיקה המתוקנת נמצאו אפס רצפים משותפים של שש מילים מול 16 מאגרי הערכה, עבור קובצי הטקסט האלה", "c_hf_same": "אותם קבצים כמו בגרסה ב־GitHub", "c_works": "ל־{w} מתוך {c} יצירות בקטלוג יש שורות במאגר; ל־{u} מהן גם בגרסת ישראל + ארה\"ב.",
        "th_file": "קובץ", "th_variant": "גרסה", "th_subset": "סוג", "th_lines": "שורות", "th_works": "יצירות", "th_laws": "חוקים", "th_books": "ספרים", "th_size": "גודל",
        "th_pages": "ערכים", "th_sittings": "ישיבות",
        "c_privacy": "מסנן השמות של אנשים פרטיים הסיר {lines} שורות לפני הפרסום.",
        "c_laws": "ל־{w} מתוך {c} חוקים בקטלוג יש שורות במאגר.",
        "c_books": "לכל {w} הספרים יש שורות במאגר, בשתי הצורות. שני הקבצים, המנוקד והלא־מנוקד, מכילים את אותם פסוקים; הסיכומים סופרים את שני הקבצים, ומציגים בנפרד את החלק המנוקד ואת החלק הלא־מנוקד.",
        "c_quality": {"transcription": "טקסט: הוקלד בידי אנשים.",
                      "ocr_layer": "טקסט: שכבת ה־OCR של הסריקות, מסוננת מול מילון. בבדיקה בעין של {k} שורות אקראיות מול הסריקות נמצאה טעות ב־{l} ({lr}), ו־{ww} מילים שגויות מתוך {sw} ({wr})."},
        "total": "סה\"כ",
        "variant": {"il": "ישראל", "il_us": "ישראל + ארה\"ב"},
        "subset": {"plain": "ללא ניקוד", "niqqud": "מנוקד", "ocr_layer": "שכבת OCR", "transcription": "תעתיק"},
        "variants_note": "<b>ישראל</b>: כל שורה לקוחה מיצירה שבנחלת הכלל בישראל. <b>ישראל + ארה\"ב</b>: תת־הקבוצה שבנחלת הכלל גם בארה\"ב. שורות <b>מנוקדות</b> כוללות ניקוד; שורות <b>ללא ניקוד</b> אינן כוללות.",
        "rights_h": "זכויות",
        "rights_p": [
            "לכל פריט יש רישום זכויות עם שני שדות, <code>pd_israel</code> ו־<code>pd_us</code>, וכל אחד מציין את הבסיס שלפיו חושב ואת השנה שבה הוא תקף. גרסת מאגר כוללת פריט רק אם הרישום שלו עומד בכלל של אותה גרסה. הרישומים מתפרסמים עם כל מאגר.",
            "תרגום נחשב נחלת הכלל רק אם גם המחבר וגם המתרגם בנחלת הכלל. כל פריט מתעד גם את רישיון המקור ואת שורת הקרדיט שלו, כך שאפשר לבנות ולסנן כל גרסה מחדש. אף גרסה אינה כוללת טקסט ברישיון לא־מסחרי (NC) או ללא יצירות נגזרות (ND), וטקסט לעולם אינו עובר בין גרסאות: בנייה של CC0 לעולם אינה כוללת שורה ב־CC BY או ב־CC BY-SA.",
            "שדות הזכויות הם קריאת הפרויקט את החוק, ולא ייעוץ משפטי.",
        ],
        "rights_basis": "בסיס, {n}",
        "use_h": "הורדה ושימוש",
        "use_p": "להורדת קובצי הטקסט השתמשו בקישורי הגרסאות למעלה. כרטיסי המאגרים וסיכומי SHA-256 נמצאים במאגר הקוד. כל קובץ הוא UTF-8, שורה אחת לכל רשומה, מנורמל ל־NFC וללא שורות ריקות.",
        "use_steps": "הורידו את הקבצים ובדקו אותם מול סיכומי הביקורת שפורסמו:",
        "use_gen": "השתמשו בקובץ כטקסט אימון ל־hocrsyngen, שמתעד אותו כ־<code>external:sha256:&lt;hex&gt;</code>:",
        "use_build": "או בנו מאגר מחדש מהמקור: לכל מאגר יש מדריך בנייה במאגר הקוד, למשל <a href=\"{doc}\">המדריך של פרויקט בן־יהודה</a>.",
        "credit_h": "קרדיט",
        "credit_p": "יש לפעול לפי תנאי הייחוס של רישיונות CC BY ו־CC BY-SA. גם בשימוש בחומר ברישיון CC0, ‏HeOCR מבקש לציין את הקרדיט בכרטיס מאגר הנתונים או המודל. כל מקור מופיע פעם אחת; קובצי ה־NOTICE והמהדורות של כל גרסה מקושרים אחרי שורת הקרדיט שלה.",
        "licence_h": "רישיון",
        "licence_p": "לכל גרסה יש רישיון משלה, כמפורט תחת <a href=\"#releases\">גרסאות</a>; תנאי CC BY ו־CC BY-SA חלים על טקסט המקור. העיבוד והמטא־דאטה של HeOCR, כלומר אינדקסי הזכויות והשורות, רשימות ההחרגה, הכרטיסים וסיכומי הביקורת, מוקדשים לנחלת הכלל ברישיון <a href=\"https://creativecommons.org/publicdomain/zero/1.0/deed.he\">CC0 1.0</a> בכל הגרסאות, ככל שאפשר להפריד אותם מהטקסט. קוד הבנייה ברישיון <a href=\"https://github.com/HeOCR/htext/blob/main/LICENSE\">MIT</a>.",
        "footer": "נוצר בידי <a href=\"http://www.shaypalachy.com/\">שי פלצ'י אפק</a> ומתחזקי HeOCR.",
        "mb": "{x} MB",
    },
}

e = html.escape


def n(x: int) -> str:
    return f"{x:,}"


def mb(lang: str, b: int) -> str:
    return '<span dir="ltr">' + T[lang]["mb"].format(x=f"{b / 1e6:,.1f}") + "</span>"


def table(head, rows, total=None):
    s = ['<div class="tablewrap"><table>\n<thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead>\n<tbody>\n"]
    for r in rows:
        s.append("<tr>" + "".join(f'<td{" class=\"num\"" if num else ""}>{v}</td>' for v, num in r) + "</tr>\n")
    if total:
        s.append('<tr class="total">' + "".join(f'<td{" class=\"num\"" if num else ""}>{v}</td>' for v, num in total) + "</tr>\n")
    s.append("</tbody></table></div>\n")
    return "".join(s)


def zenodo_item(c: dict, t: dict) -> str:
    if not (record := c.get("zenodo")):
        return ""
    doi = e(record["doi"])
    link = f'<a href="https://doi.org/{doi}"><span dir="ltr">{doi}</span></a>'
    if concept := record.get("concept_doi"):
        concept = e(concept)
        link += f' ({t["c_zenodo_all"]}: <a href="https://doi.org/{concept}"><span dir="ltr">{concept}</span></a>)'
    return f'<li>{t["c_zenodo"]}: {link}</li>\n'


def corpus_version(c: dict, rel: dict, lang: str) -> str:
    t = T[lang]
    out = []
    w = out.append
    w(f'<h4 id="{e(c["id"])}">{e(c["name"][lang])}</h4>\n')
    if c.get("withdrawn"):
        w(f'<span class="status">{e(t["c_status_withdrawn"])}</span>\n')
        w(f'<p class="note">{e(c["withdrawal_reason"][lang])}</p>\n')
        return "".join(out)
    w(f'<span class="status">{e(c["release"]["tag"])}</span><span class="status">{e(rel[c["htext_release"]]["name"])}</span>\n')
    w(f'<p>{e(c["description"][lang])}</p>\n')
    unit = c.get("unit", "works")
    count_key = "works" if unit in {"works", "laws", "books"} else unit
    show_counts = all(count_key in f for f in c["files"])
    show_variant = any("variant" in f for f in c["files"])
    headers = [t["th_file"]]
    if show_variant:
        headers.append(t["th_variant"])
    headers.extend([t["th_subset"], t["th_lines"]])
    if show_counts:
        headers.append(t[f"th_{unit}"])
    rows = []
    for f in c["files"]:
        row = [(f'<code>{e(f["name"])}</code>', False)]
        if show_variant:
            row.append((e(t["variant"].get(f.get("variant"), "—")), False))
        row.extend([(e(t["subset"][f["subset"]]), False), (n(f["lines"]), True)])
        if show_counts:
            row.append((n(f[count_key]), True))
        rows.append(row + [(mb(lang, f["bytes"]), True)])
    w(table([*headers, t["th_size"]], rows))
    if any(f.get("variant") == "il_us" for f in c["files"]):
        w(f'<p class="note">{t["variants_note"]}</p>\n')
    q = c.get("text_quality")
    if q == "ocr_layer":
        k = c["eye_check"]
        quality = t["c_quality"][q].format(k=n(k["lines_checked"]), l=n(k["lines_with_error"]), lr=f'{k["lines_with_error"] / k["lines_checked"]:.0%}',
                                           ww=n(k["words_wrong"]), sw=n(k["sample_words"]), wr=f'{k["words_wrong"] / k["sample_words"]:.1%}')
    else:
        quality = t["c_quality"][q] if q else ""
    count = ""
    if "works_in_corpus" in c:
        count = (t[f"c_{unit}"].format(w=n(c["works_in_corpus"]), c=n(c["catalogue_works"])) if unit != "works"
             else t["c_works"].format(w=n(c["works_in_corpus"]), c=n(c["catalogue_works"]), u=n(c["works_in_il_us"])))
    release = rel[c["htext_release"]]
    licence = release["licence"]
    hf = c.get("hf", {})
    w('<ul class="facts">\n'
      f'<li>{t["c_in"]}: {e(release["name"])} (<a href="{e(licence["url"])}">{e(licence["name"])}</a>)</li>\n'
      f'<li>{t["c_source"]}: <a href="{e(c["source"]["url"])}">{e(c["source"]["name"][lang])}</a> ({e(c["source_licence"][lang])})</li>\n'
      f'<li>{t["c_release"]}: <a href="{e(c["release"]["url"])}">{e(c["release"]["tag"])}</a>, {e(c["release"]["date"])}</li>\n'
      f'<li>{t["c_card"]}: <a href="{e(c["card_url"])}">{e(c["card_url"].rsplit("/", 1)[-1])}</a></li>\n'
      + "".join(f'<li>{t["c_prev"]}: '
                + (f'{e(p["tag"])}, {e(t["c_withdrawn_rights" if p.get("reason") == "rights" else "c_withdrawn"].format(d=p["withdrawn"]))}' if p.get("withdrawn") else f'<a href="{e(p["url"])}">{e(p["tag"])}</a>')
                + (f' (<a href="{e(p["known_issues_url"])}">{t["c_issues"]}</a>)' if p.get("known_issues_url") else "")
                + "</li>\n" for p in c.get("previous", []))
      + zenodo_item(c, t)
      + (f'<li>{t["c_hf"]}: <a href="{e(c["release"]["url"] if hf.get("revision") else "https://huggingface.co/datasets/" + hf["repo"])}">{e(hf["repo"])}</a> '
         f'({e(t["c_hf_filtered"] if hf["filtered"] else t["c_hf_same"])})</li>\n' if "filtered" in hf else "")
      + (f'<li>{e(quality)}</li>\n' if quality else '')
      + (f'<li>{e(count)}</li>\n' if count else '')
      + (f'<li>{e(t["c_privacy"].format(lines=n(c["privacy_lines_dropped"])))}</li>\n'
         if "privacy_lines_dropped" in c else '')
      + "</ul>\n")
    return "".join(out)


def repo_line(r: dict, lang: str) -> str:
    t = T[lang]
    if r["pointed"] and r["unpointed"]:
        return t["repo_lines"].format(n=n(r["lines"]), u=n(r["unpointed"]), p=n(r["pointed"]))
    return t["repo_lines_plain"].format(n=n(r["lines"]))


def source_card(versions: list[dict], rel: dict, lang: str, counts: dict) -> str:
    t = T[lang]
    versions = sorted(
        versions,
        key=lambda c: (c["release"]["date"], tuple(map(int, re.findall(r"\d+", c["version"])))),
        reverse=True,
    )
    first = versions[0]
    title = first["source"]["name"][lang]
    latest = {}
    for c in versions:
        if not c.get("withdrawn"):
            latest.setdefault(repo_of(c), c)

    versions_label = e(t["versions"])
    out = [f'<article class="card source-card"><h3>{e(title)}</h3>\n']
    for repo, c in latest.items():
        r = counts["repositories"][repo]
        label = e(rel[c["htext_release"]]["licence"]["name"])
        name = repo.split("/", 1)[-1]
        link = f'https://huggingface.co/datasets/{repo}' if "/" in repo else c["release"]["url"]
        k = len(r["releases"])
        more = (f' · {e(t["repo_versions"].format(k=k))}, {e(t["repo_latest"].format(t=c["release"]["tag"]))}' if k > 1 else "")
        out.append(f'<p class="source-release"><a href="{e(link)}"><bdi dir="ltr">{e(name)}</bdi></a> · {label} · '
                   f'{repo_line(r, lang)}{more}</p>\n')
    out.append(f'<details class="versions"><summary>{versions_label}</summary>\n')
    out.extend(f'<div class="source-version">\n{corpus_version(c, rel, lang)}</div>\n'
               for c in versions)
    out.append('</details></article>\n')
    return "".join(out)


def full_files(corpora: list[dict]) -> list[dict]:
    # The IL+US variant and alternate forms repeat text.
    return [f for c in corpora for f in c["files"]
            if f.get("variant") != "il_us" and not f.get("same_text_as")]


def grouped(corpora: list[dict]) -> list[list[dict]]:
    groups: dict[str, list[dict]] = {}
    for c in corpora:
        groups.setdefault(c.get("source_group", c["id"]), []).append(c)
    return [sorted(g, key=lambda c: (c["release"]["date"], tuple(map(int, re.findall(r"\d+", c["version"])))), reverse=True)
            for g in groups.values()]


def repo_of(c: dict) -> str:
    return c.get("hf", {}).get("repo") or c["id"]


def line_counts(R: dict) -> dict:
    """The one line-count rule (see the module docstring), per repository and in total."""
    live = [c for c in R["corpora"] if not c.get("withdrawn")]
    superseded = {p["tag"] for c in live for p in c.get("previous", [])}
    repos: dict[str, dict] = {}
    for c in live:
        if c["release"]["tag"] in superseded:
            continue
        r = repos.setdefault(repo_of(c), {"lines": 0, "unpointed": 0, "pointed": 0, "by_subset": {}, "releases": []})
        r["releases"].append(c["release"]["tag"])
        for f in c["files"]:
            if f.get("variant") == "il_us":
                continue
            r["lines"] += f["lines"]
            r["pointed" if f["subset"] == "niqqud" else "unpointed"] += f["lines"]
            r["by_subset"][f["subset"]] = r["by_subset"].get(f["subset"], 0) + f["lines"]
    for r in repos.values():
        r["by_subset"] = dict(sorted(r["by_subset"].items()))
    total = {k: sum(r[k] for r in repos.values()) for k in ("lines", "unpointed", "pointed")}
    return {"schema": "htext_line_counts.v1", "updated": R["updated"],
            "rule": "per repository: sum over live releases (not withdrawn, not superseded) of every published file, "
                    "pointed and unpointed counted separately; the Israel + US variant (a subset) is left out",
            "total": total, "repositories": dict(sorted(repos.items()))}


def tier_cards(releases: list[dict], catalog: dict, lang: str) -> str:
    t = T[lang]
    by_id = {row["id"]: row for row in catalog["datasets"]}
    out = [f'<section id="releases">\n<h2>{e(t["releases_h"])}</h2>\n'
           f'<p>{e(t["releases_p"])}</p>\n<div class="grid">\n']
    for release in releases:
        name = release["name"]
        licence = release["licence"]
        row = by_id.get(f"HeOCR/{name}")
        version = version_name(row) if row else ""
        edition = f' · <bdi dir="ltr">{e(version)}</bdi>' if version else ""
        out.append(f'<article class="card catalog-card"><h3><bdi dir="ltr">{e(name)}</bdi></h3>\n'
                   f'<p>{e(release["contents"][lang])}</p>\n'
                   f'<div class="catalog-licence"><a href="{e(licence["url"])}">'
                   f'{e(licence["name"])}</a>{edition}</div>\n')
        if row:
            if row["counts"]["lines"] is not None:
                out.append(f'<div class="meta"><span>{statistic("lines", row["counts"]["lines"], lang)}</span></div>\n')
            out.append(f'<div class="row" dir="ltr">{release_links(row, latest_only=True)}</div>\n')
            out.append(version_history(row, [], lang))
        else:
            out.append(f'<div class="catalog-licence">{e(t["tier_pending"])}</div>\n')
        out.append('</article>\n')
    out.append('</div>\n</section>\n')
    return "".join(out)


def page(lang: str, R: dict, catalog: dict) -> str:
    t = T[lang]
    pre = shell.prefix(lang)
    json_href = f"{pre}htext/corpora.json"
    C = R["corpora"]
    live = [c for c in C if not c.get("withdrawn")]
    counts = line_counts(R)
    by_id = {row["id"]: row for row in catalog["datasets"]}
    published = [by_id.get(f"HeOCR/{r['name']}") for r in R["releases"]]
    if all(row and row["counts"]["lines"] is not None for row in published):       # the headline is the three published releases' own totals
        counts = {**counts, "total": {**counts["total"], "lines": sum(row["counts"]["lines"] for row in published)}}
    out = []
    w = out.append
    w(shell.head(lang, e(t["title"]), e(t["desc"]), "htext"))
    w(shell.header(lang, "htext"))
    w(shell.page_head(e(t["title"]), f'<p class="lede"><b>{e(t["lede_strong"])}</b></p>\n'
                                      f'<p class="note">{t["lede_pointer"]}</p>\n'
                                      f'<p class="lede">{e(t["lede"].format(lines=n(counts["total"]["lines"])))}</p>\n'
                                      f'<p class="note">{t["updated"].format(d=e(R["updated"]), json=json_href)}</p>'))
    w(shell.toc(lang, [(i, e(h), None) for i, h in t["toc"]]))
    w('<main id="main" class="wrap doc ht">\n')
    files = full_files(live)
    lines = counts["total"]["lines"]
    bytes_ = sum(f["bytes"] for f in files)
    works = sum(c.get("works_in_corpus", 0) for c in live)
    all_works_known = all("works_in_corpus" in c for c in live)
    units = {c.get("unit", "works") for c in live}
    works_label = t["stat_works_laws_books"] if "books" in units else t["stat_works_laws"] if "laws" in units else t["stat_works"]
    w(tier_cards(R["releases"], catalog, lang))
    # --- 1. What
    w(f'<section id="what">\n<h2>{e(dict(t["toc"])["what"])}</h2>\n')
    for p in t["what_p"]:
        w(f"<p>{p}</p>\n")
    w('<div class="stats">'
      f'<div class="stat"><b>{n(lines)}</b><span>{t["stat_lines"]}</span></div>'
      + (f'<div class="stat"><b>{n(works)}</b><span>{works_label}</span></div>' if all_works_known else '')
      + f'<div class="stat"><b>{mb(lang, bytes_)}</b><span>{t["stat_bytes"]}</span></div>'
      f'<div class="stat"><b>{len(live)}</b><span>{t["stat_corpus"] if len(live) == 1 else t["stat_corpora"]}</span></div>'
      "</div>\n")
    w(f'<p class="note">{e(t["total_note"])}</p>\n</section>\n')
    rel = {r["id"]: r for r in R["releases"]}
    # --- 2. Corpora
    w(f'<section id="corpora">\n<h2>{e(t["corpora_h"])}</h2>\n')
    sources = {}
    for c in C:
        sources.setdefault(c.get("source_group", c["id"]), []).append(c)
    w('<div class="source-list">\n')
    for versions in sources.values():
        w(source_card(versions, rel, lang, counts))
    w('</div>\n')
    w(f'<p class="note">{e(t["count_rule"])}</p>\n')
    if R.get("planned"):
        w(f'<h3 id="planned">{e(t["planned_h"])}</h3>\n<p>{e(t["planned_p"])}</p>\n<ul class="facts">\n')
        for p in R["planned"]:
            w(f'<li><b>{e(p["name"][lang])}</b>: {e(p["note"][lang])}</li>\n')
        w("</ul>\n")
    w("</section>\n")
    # --- 3. Rights
    w(f'<section id="rights">\n<h2>{e(t["rights_h"])}</h2>\n')
    for p in t["rights_p"]:
        w(f"<p>{p}</p>\n")
    w('<ul class="facts">\n')
    for group in grouped(live):
        bases: dict[str, list[str]] = {}
        for c in group:
            bases.setdefault(c["rights_basis"][lang], []).append(c["release"]["tag"])
        name = e(group[0]["source"]["name"][lang])
        if len(bases) == 1:
            w(f'<li><b>{name}</b>: {e(next(iter(bases)))}</li>\n')
        else:
            w(f'<li><b>{name}</b>\n<ul>\n' + "".join(
                f'<li><bdi dir="ltr">{e(", ".join(tags))}</bdi>: {e(text)}</li>\n' for text, tags in bases.items()) + "</ul></li>\n")
    w("</ul>\n</section>\n")
    # --- 4. Use
    first = next((c for c in live if c["release"]["url"].startswith("https://github.com/")), live[0])
    sums = first["sha256sums_url"].replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")
    w(f'<section id="use">\n<h2>{e(t["use_h"])}</h2>\n<p>{t["use_p"]}</p>\n<p>{t["use_steps"]}</p>\n')
    w("<pre><code>" + e(f"gh release download {first['release']['tag']} -R HeOCR/htext\n"
                         f"curl -LO {sums}\n"
                         f"grep -E '_{first['version']}\\.txt$' SHA256SUMS | sha256sum -c") + "</code></pre>\n")
    w(f'<p>{t["use_gen"]}</p>\n')
    w("<pre><code>" + e(f"hocrsyngen ... --text-corpus {first['files'][0]['name']}") + "</code></pre>\n")
    w(f'<p>{t["use_build"].format(doc="https://github.com/HeOCR/htext/blob/main/docs/pby_corpus.md")}</p>\n</section>\n')
    # --- 5. Credit
    w(f'<section id="credit">\n<h2>{e(t["credit_h"])}</h2>\n<p>{e(t["credit_p"])}</p>\n')
    for group in grouped([c for c in live if c.get("credit")]):
        texts: dict[tuple, list[tuple]] = {}
        for c in group:
            texts.setdefault((c["credit"]["text"]["en"], c["credit"]["text"]["he"]), []).append((c["release"]["tag"], c["credit"]["url"]))
        w(f'<div class="credit-source"><h3>{e(group[0]["source"]["name"][lang])}</h3>\n')
        for (en_text, he_text), links in texts.items():
            notices = " · ".join(f'<a href="{e(u)}"><bdi dir="ltr">{e(tag)}</bdi></a>' for tag, u in links)
            w(f'<p class="credit">Credit: {e(en_text)}'
              + (f' · קרדיט: {e(he_text)}' if lang == "he" else "")
              + f' ({notices})</p>\n')
        w('</div>\n')
    w("</section>\n")
    # --- 6. Licence
    w(f'<section id="licence">\n<h2>{e(t["licence_h"])}</h2>\n<p>{t["licence_p"]}</p>\n</section>\n')
    w("</main>\n")
    w(shell.footer([f"<p>{t['footer']}</p>",
                    f'<p><a href="{R["repository"]}">HeOCR/htext</a> · <a href="{json_href}">corpora.json</a> · <a href="./">HeOCR</a></p>'], lang))
    w(shell.tail(lang))
    return "".join(out)


def import_card(R: dict, cid: str, path: Path) -> None:
    """Refresh one corpus entry's file counts from an htext corpus_card.json."""
    card = json.loads(path.read_text(encoding="utf-8"))
    entry = next((c for c in R["corpora"] if c["id"] == cid), None)
    if entry is None:
        sys.exit(f"no corpus '{cid}' in corpora.json: add its entry (names, source, rights, credit, release) first")
    if entry.get("withdrawn"):
        sys.exit(f"cannot import files for withdrawn corpus {cid}")
    previous = {f["name"]: f for f in entry["files"]}
    files = []
    for name, info in card["files"].items():
        row = {**previous.get(name, {}), "name": name}
        row.update({k: info[k] for k in ("lines", "bytes", "sha256")})
        row.update({k: info[k] for k in ("variant", "subset", "works", "pages", "sittings") if k in info})
        if "text_quality" in info:
            row.setdefault("subset", info["text_quality"])
        files.append(row)
    entry["files"] = files
    rights = card.get("rights", {})
    if "catalogue_rows" in card["source"]:
        entry["catalogue_works"] = card["source"]["catalogue_rows"]
    for key in ("works_in_corpus", "works_in_il_us"):
        if key in rights:
            entry[key] = rights[key]
    privacy = card.get("privacy", {})
    if "lines_dropped" in privacy:
        entry["privacy_lines_dropped"] = privacy["lines_dropped"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--import-card", nargs=2, metavar=("CORPUS_ID", "CARD_JSON"))
    a = ap.parse_args()
    R = json.loads(DATA.read_text(encoding="utf-8"))
    if a.import_card:
        import_card(R, a.import_card[0], Path(a.import_card[1]))
        DATA.write_text(json.dumps(R, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    stale = []
    counts_text = json.dumps(line_counts(R), ensure_ascii=False, indent=2) + "\n"
    if a.check:
        if not COUNTS.exists() or COUNTS.read_text(encoding="utf-8") != counts_text:
            stale.append(str(COUNTS.relative_to(ROOT)))
    else:
        COUNTS.write_text(counts_text, encoding="utf-8")
    catalog = load_catalog()
    for lang, path in (("he", ROOT / "htext.html"), ("en", ROOT / "en" / "htext.html")):
        s = page(lang, R, catalog)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_htext.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

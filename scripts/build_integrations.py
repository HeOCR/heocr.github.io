"""Build the Integrations pages (integrations.html, en/integrations.html): HeOCR inside other tools.

    python3 scripts/build_integrations.py           # write the pages
    python3 scripts/build_integrations.py --check   # exit 1 if a page is out of date

Every command below was checked against the code of HeOCR/heocr main (integrations/*/README.md, pyproject.toml, the
CLIs and compose files). The two plugins are on PyPI (ocrmypdf-heocr 0.1.0, docling-heocr 0.1.0).
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/HeOCR/heocr"
SRC = f"{REPO}/tree/main/integrations"
e = html.escape

# (id, source link, he/en heading, he/en text, snippet, he/en note)
TOOLS = (
    ("ocrmypdf", f"{SRC}/ocrmypdf-heocr",
     {"en": "OCRmyPDF plugin", "he": "תוסף ל־OCRmyPDF"},
     {"en": "Makes a Hebrew scan searchable with HeOCR's local readers: OCRmyPDF keeps doing the PDF work, HeOCR reads the text. The plugin does nothing unless you load it with <code dir='ltr'>--plugin</code>.",
      "he": "הופך סריקה בעברית לקובץ PDF שאפשר לחפש בו, בקריאה המקומית של HeOCR: OCRmyPDF ממשיך לטפל ב־PDF, ו־HeOCR קורא את הטקסט. התוסף לא עושה דבר אלא אם טוענים אותו עם <code dir='ltr'>--plugin</code>."},
     'pip install ocrmypdf-heocr\nocrmypdf --plugin ocrmypdf_heocr -l heb in.pdf out.pdf',
     {"en": "Needs Python 3.11 or newer, OCRmyPDF's prerequisites and Tesseract with Hebrew data. Add <code dir='ltr'>--sidecar out.txt</code> for a plain-text copy. Package: <a href='https://pypi.org/project/ocrmypdf-heocr/'>ocrmypdf-heocr on PyPI</a>.",
      "he": "דורש Python 3.11 ומעלה, את דרישות המערכת של OCRmyPDF ו־Tesseract עם נתוני עברית. אפשר להוסיף <code dir='ltr'>--sidecar out.txt</code> לקובץ טקסט רגיל. החבילה: <a href='https://pypi.org/project/ocrmypdf-heocr/'>ocrmypdf-heocr ב־PyPI</a>."}),
    ("docling", f"{SRC}/docling-heocr",
     {"en": "Docling plugin", "he": "תוסף ל־Docling"},
     {"en": "Uses HeOCR as the Hebrew OCR engine inside Docling's PDF pipeline. It runs on the CPU and returns positioned text to Docling.",
      "he": "משתמש ב־HeOCR כמנוע זיהוי הטקסט בעברית בתוך זרימת העבודה של Docling ל־PDF. הוא רץ על המעבד ומחזיר ל־Docling טקסט עם מיקומים."},
     'pip install docling-heocr\ndocling --allow-external-plugins --ocr-engine heocr scan.pdf',
     {"en": "Needs Python 3.11 or newer and Tesseract with Hebrew data. Loading external plugins runs third-party code, so use a trusted environment. Package: <a href='https://pypi.org/project/docling-heocr/'>docling-heocr on PyPI</a>.",
      "he": "דורש Python 3.11 ומעלה ו־Tesseract עם נתוני עברית. טעינת תוספים חיצוניים מריצה קוד של צד שלישי, ולכן כדאי לעשות זאת בסביבה מהימנה. החבילה: <a href='https://pypi.org/project/docling-heocr/'>docling-heocr ב־PyPI</a>."}),
    ("paperless", f"{SRC}/ocrmypdf-heocr/paperless",
     {"en": "Paperless-ngx recipe (Docker Compose)", "he": "מתכון ל־Paperless-ngx (Docker Compose)"},
     {"en": "A ready Docker Compose stack of Paperless-ngx whose OCR step uses the OCRmyPDF plugin in Hebrew. The documents, database and index stay on your machine.",
      "he": "ערימת Docker Compose מוכנה של Paperless-ngx, ששלב הזיהוי בה משתמש בתוסף OCRmyPDF בעברית. המסמכים, מסד הנתונים והאינדקס נשארים אצלכם."},
     "git clone https://github.com/HeOCR/heocr.git\n"
     "cd heocr/integrations/ocrmypdf-heocr/paperless\n"
     "(umask 077; set -C; printf 'PAPERLESS_SECRET_KEY=%s\\n' \"$(openssl rand -hex 48)\" > .env)\n"
     "docker compose up -d --build\n"
     "docker compose exec webserver python manage.py createsuperuser",
     {"en": "Needs Docker Compose v2. Sign in at localhost:8000 and upload an image-only Hebrew PDF. Stop with <code dir='ltr'>docker compose down</code>.",
      "he": "דורש Docker Compose v2. נכנסים ל־localhost:8000 ומעלים PDF עברי שכולו תמונה. עוצרים עם <code dir='ltr'>docker compose down</code>."}),
    ("immich", f"{SRC}/immich-heocr",
     {"en": "Immich local proxy", "he": "פרוקסי מקומי ל־Immich"},
     {"en": "An experimental local proxy that lets Immich's OCR search find Hebrew text in photos. Immich keeps its own upload, search and viewer, and no change to the Immich server is needed.",
      "he": "פרוקסי מקומי ניסיוני שמאפשר לחיפוש הטקסט של Immich למצוא עברית בתמונות. Immich ממשיך לטפל בהעלאה, בחיפוש ובתצוגה, ואין צורך לשנות את השרת שלו."},
     "git clone https://github.com/HeOCR/heocr.git\n"
     "cd heocr/integrations/immich-heocr\n"
     "export DB_PASSWORD=\"$(openssl rand -hex 24)\"\n"
     "docker compose up -d --build\n"
     "# then set Immich's machine learning URL to http://immich-heocr:3003",
     {"en": "Tested with Immich v3.4.3. Try it on a disposable library first: the setting applies to the whole instance, so every photo is read as Hebrew.",
      "he": "נבדק עם Immich גרסה 3.4.3. כדאי לנסות קודם על ספרייה לדוגמה: ההגדרה חלה על כל המופע, ולכן כל התמונות נקראות כעברית."}),
    ("escriptorium", f"{SRC}/escriptorium-heocr",
     {"en": "eScriptorium worker", "he": "עובד ל־eScriptorium"},
     {"en": "A one-shot worker that reads the pages of one eScriptorium document through its REST API and adds the text as a new transcription layer. A dry run reads without writing.",
      "he": "עובד חד־פעמי שקורא את העמודים של מסמך אחד ב־eScriptorium דרך ה־API שלו ומוסיף את הטקסט כשכבת תמלול חדשה. הרצת ניסיון קוראת בלי לכתוב."},
     "git clone https://github.com/HeOCR/heocr.git && cd heocr\n"
     "python -m pip install ./integrations/escriptorium-heocr\n"
     "read -rs -p 'eScriptorium token: ' ESCRIPTORIUM_TOKEN; export ESCRIPTORIUM_TOKEN\n"
     "escriptorium-heocr https://scribe.example.org 42 --dry-run",
     {"en": "Replace the address and the document number. Set the document's reading direction to right to left first. Each run adds a separate layer. Keep a backup of the document.",
      "he": "מחליפים את הכתובת ואת מספר המסמך. קודם מגדירים במסמך כיוון קריאה מימין לשמאל. כל הרצה מוסיפה שכבה נפרדת. כדאי לשמור גיבוי של המסמך."}),
    ("ocrd", f"{SRC}/ocrd-heocr",
     {"en": "OCR-D processor (PAGE-XML)", "he": "מעבד ל־OCR-D (PAGE-XML)"},
     {"en": "An OCR-D processor that reads one file group of a workspace and writes a new one of PAGE-XML, with line and word polygons and Unicode text in logical order.",
      "he": "מעבד ל־OCR-D שקורא קבוצת קבצים אחת בסביבת עבודה וכותב קבוצה חדשה של PAGE-XML, עם מצולעים לשורות ולמילים וטקסט יוניקוד בסדר לוגי."},
     "git clone https://github.com/HeOCR/heocr.git && cd heocr\n"
     "python -m pip install ./integrations/ocrd-heocr\n"
     "# in a workspace that has mets.xml:\n"
     "ocrd-heocr-recognize -I OCR-D-SEG -O OCR-D-HEOCR",
     {"en": "Needs Python 3.11 or newer and Tesseract with Hebrew data. Word boxes are estimates. Existing text is protected unless you ask to re-recognize it.",
      "he": "דורש Python 3.11 ומעלה ו־Tesseract עם נתוני עברית. תיבות המילים הן הערכה. טקסט קיים מוגן אלא אם מבקשים לזהות מחדש."}),
    ("hocr-alto", f"{REPO}#hocr-and-alto-for-digital-collections",
     {"en": "hOCR and ALTO export", "he": "ייצוא hOCR ו־ALTO"},
     {"en": "The heocr command writes hOCR or ALTO 4.4 with the reading order and the logical Hebrew text, for digital-collection tools that take either format.",
      "he": "הפקודה heocr כותבת hOCR או ALTO 4.4 עם סדר הקריאה והטקסט העברי בסדר לוגי, לכלי ספריות דיגיטליות שמקבלים אחד משני הפורמטים."},
     "pip install heocr\n"
     "heocr page_001.jpg --format hocr -o page_001.hocr\n"
     "heocr page_001.jpg --format alto -o page_001.xml",
     {"en": "In Python use <code dir='ltr'>doc.to_hocr(...)</code> or <code dir='ltr'>doc.to_alto(...)</code> on the result of <code dir='ltr'>heocr.extract</code>. Word boxes are estimates where ink touches.",
      "he": "ב־Python קוראים ל־<code dir='ltr'>doc.to_hocr(...)</code> או ל־<code dir='ltr'>doc.to_alto(...)</code> על התוצאה של <code dir='ltr'>heocr.extract</code>. תיבות המילים הן הערכה כשהדיו נוגע."}),
)

T = {
    "en": {
        "title": "Integrations",
        "desc": "Use HeOCR's local Hebrew reading inside OCRmyPDF, Docling, Paperless-ngx, Immich, eScriptorium and OCR-D, or export hOCR and ALTO.",
        "lede": "HeOCR's Hebrew reading inside other tools. Everything runs on your own machine.",
        "intro": f'Each add-on has its source and tests in <a href="{SRC}">HeOCR/heocr, under <code dir="ltr">integrations/</code></a>. The commands below follow each tool\'s README on main.',
        "source": "Source and full instructions",
    },
    "he": {
        "title": "שילובים",
        "desc": "הקריאה המקומית של HeOCR בעברית בתוך OCRmyPDF, Docling, Paperless-ngx, Immich, eScriptorium ו־OCR-D, וייצוא ל־hOCR ול־ALTO.",
        "lede": "הקריאה של HeOCR בעברית בתוך כלים אחרים. הכול רץ על המחשב שלכם.",
        "intro": f'לכל תוסף יש קוד מקור ובדיקות ב<a href="{SRC}">HeOCR/heocr, בתיקייה <code dir="ltr">integrations/</code></a>. הפקודות כאן לפי ה־README של כל כלי בענף הראשי.',
        "source": "קוד המקור והוראות מלאות",
    },
}


def page(lang: str) -> str:
    t = T[lang]
    w = [
        shell.head(lang, e(t["title"]), e(t["desc"]), "integrations"),
        shell.header(lang, "integrations"),
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>'),
        '<main id="main" class="wrap doc">\n',
        f'<p>{t["intro"]}</p>\n',
    ]
    for ident, link, name, text, snippet, note in TOOLS:
        w.append(
            f'<section id="{ident}">\n<h2>{e(name[lang])}</h2>\n<p>{text[lang]}</p>\n'
            f'<pre><code>{e(snippet)}</code></pre>\n<p>{note[lang]}</p>\n'
            f'<p><a href="{link}">{e(t["source"])}</a></p>\n</section>\n')
    w.append("</main>\n")
    w.append(shell.footer([f'<p><a href="{REPO}">HeOCR/heocr</a> · <a href="./">HeOCR</a></p>'], lang))
    w.append(shell.tail(lang))
    return "".join(w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang, path in (("he", ROOT / "integrations.html"), ("en", ROOT / "en" / "integrations.html")):
        s = page(lang)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_integrations.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

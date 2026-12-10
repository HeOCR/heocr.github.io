"""Build the public bilingual overview of heocr_document.v1."""
from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import shell

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = 'https://github.com/HeOCR/heocr/blob/main/docs/record.md'
SCHEMA = 'https://github.com/HeOCR/heocr/blob/main/src/heocr/schemas/heocr_document.v1.schema.json'
CONTRACT = 'https://github.com/HeOCR/heocr/blob/main/docs/contract-v1.md'
TEXT = {
    'en': {
        'title': 'The HeOCR document record',
        'lede': 'A structured JSON record of extracted text, its origin and what could not be read.',
        'intro': 'HeOCR returns heocr_document.v1 through doc.to_dict(), doc.to_json(), or the command line with heocr -f json. The record describes both text and structure, along with the routes used to read them.',
        'heading': 'What is in the record',
        'items': [
            ('schema and producer', 'The schema name, HeOCR version, and versions or hashes of tools and models used.'),
            ('document and options', 'The input hash, size and detected format, plus the extraction options. The record does not contain the input file name or path.'),
            ('pages', 'Page, slide or image-frame information, including reading route, coverage and flags when available.'),
            ('blocks', 'Text in reading order, with kinds such as heading, list item and table; roles, sources, and positions are included when available.'),
            ('unread and flags', 'What could not be read and warnings about the reading. A successful export can still contain unread entries.'),
        ],
        'detail': 'Tables contain rows of cells. In right-to-left tables, cells are in logical order, starting at the right. Coordinates, when present, use the page frame; the reference describes rotation and exceptions.',
        'links': 'The complete record reference', 'schema': 'JSON Schema', 'contract': 'Version 1 compatibility contract',
    },
    'he': {
        'title': 'רשומת המסמך של HeOCR',
        'lede': 'רשומת JSON מובנית של הטקסט שחולץ, מקורו ומה שלא נקרא.',
        'intro': 'HeOCR מחזיר את heocr_document.v1 באמצעות doc.to_dict(), doc.to_json() או בשורת הפקודה עם heocr -f json. הרשומה מתארת טקסט ומבנה וגם את דרכי הקריאה.',
        'heading': 'מה ברשומה',
        'items': [
            ('schema ו־producer', 'שם הסכמה, גרסת HeOCR וגרסאות או גיבובים של הכלים והמודלים שבהם נעשה שימוש.'),
            ('document ו־options', 'גיבוב הקלט, גודלו והפורמט שזוהה, לצד אפשרויות החילוץ. הרשומה אינה מכילה את שם הקובץ או את הנתיב שלו.'),
            ('pages', 'מידע על עמוד, שקופית או מסגרת תמונה, כולל מסלול הקריאה, הכיסוי ודגלים כשהם זמינים.'),
            ('blocks', 'טקסט בסדר קריאה, עם סוגים כמו כותרת, פריט רשימה וטבלה; תפקידים, מקורות ומיקומים נכללים כשהם זמינים.'),
            ('unread ו־flags', 'מה שלא ניתן היה לקרוא ואזהרות על הקריאה. גם ייצוא שהצליח עשוי לכלול רשומות unread.'),
        ],
        'detail': 'טבלאות מכילות שורות של תאים. בטבלה מימין לשמאל התאים בסדר לוגי, החל מימין. קואורדינטות, כשהן קיימות, משתמשות במסגרת העמוד; מסמך הייחוס מסביר סיבוב וחריגים.',
        'links': 'תיאור הרשומה המלא', 'schema': 'סכמת JSON', 'contract': 'חוזה התאימות של גרסה 1',
    },
}

def page(lang: str) -> str:
    t = TEXT[lang]
    items = ''.join(f'<li><strong><bdi>{escape(name)}</bdi></strong> — {escape(desc)}</li>' for name, desc in t['items'])
    links = ' · '.join(f'<a href="{url}">{escape(t[key])}</a>' for key, url in [('links', REFERENCE), ('schema', SCHEMA), ('contract', CONTRACT)])
    return ''.join([shell.head(lang, escape(t['title']), escape(t['lede']), 'record'), shell.header(lang, 'record'),
        shell.page_head(escape(t['title']), f'<p class="lede">{escape(t["lede"])}</p>'),
        f'<main id="main" class="wrap doc"><section><p>{escape(t["intro"])}</p><h2>{escape(t["heading"])}</h2><ul>{items}</ul><p>{escape(t["detail"])}</p><p>{links}</p></section></main>\n',
        shell.footer(['<p><a href="./">HeOCR</a></p>'], lang), shell.tail(lang)])

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    stale = []
    for lang in ('he', 'en'):
        path = ROOT / shell.site_path(lang, 'record')
        content = page(lang)
        if args.check:
            if not path.exists() or path.read_text() != content:
                stale.append(str(path))
        else:
            path.write_text(content)
    if stale:
        print('Out of date: ' + ', '.join(stale))
        return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())

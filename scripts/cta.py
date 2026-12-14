"""The two entry points ("I want to help!" and "Which tool should I use?"), from Shay's design (heocr-cta.css).

Markup is the design's own snippets (component/snippets.he.html, snippets.en.html), parameterised by language; the texts are
the design README's. help.html and which-tool.html sit in the same folder as every page that links them, so the links are plain.
"""
from __future__ import annotations

from html import escape as e

T = {
    "he": {
        "help": "אני רוצה לעזור!",
        "contribute": "לתרום",
        "help_line": "מדפיסים כמה עמודים, מצלמים בטלפון ומעלים. התמונות שלכם מלמדות את HeOCR לקרוא עברית.",
        "ask": "באיזה כלי כדאי לי להשתמש?",
        "sentence": 'אני רוצה לחלץ טקסט מ<span class="cta-pick">מסמכים משרדיים</span> <span class="cta-pick">בדפוס חדש</span>',
        "go": "תשובה קצרה וטבלת השוואה",
        "download_lead": "לא בטוחים באיזה מצב לבחור?",
        "bench_lead": "מעדיפים תשובה ישירה למסמכים שלכם?",
        "bench_next": "רוצים לעזור לנו להשתפר?",
        "datasets_lead": "המאגרים האלה נבנים מעבודה של אנשים. רוצים להוסיף עמודים?",
        "proofreader_next": "אפשר לעזור גם בלי להגיה: מדפיסים ומצלמים עמודים.",
        "tool_next": "מצאתם את הכלי? עזרו לנו לשפר אותו.",
        "help_next": "רוצים לדעת מה עובד הכי טוב?",
    },
    "en": {
        "help": "I want to help!",
        "contribute": "Contribute",
        "help_line": "Print a few pages, photograph them with your phone and upload them. Your photos teach HeOCR to read Hebrew.",
        "ask": "Which tool should I use?",
        "sentence": 'I want to extract text from <span class="cta-pick">office documents</span> <span class="cta-pick">in modern print</span>',
        "go": "A short answer and a comparison table",
        "download_lead": "Not sure which mode to choose?",
        "bench_lead": "Rather get a direct answer for your documents?",
        "bench_next": "Want to help us improve?",
        "datasets_lead": "These datasets grow from people’s work. Want to add pages?",
        "proofreader_next": "You can help without proofreading too: print and photograph pages.",
        "tool_next": "Found your tool? Help us improve it.",
        "help_next": "Want to know what works best?",
    },
}
ARROW = '<svg class="cta-arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
ICON_FULL = ('<svg class="cta-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 3h10v14h-10z"/><path d="M6.5 7h4M6.5 10h4M6.5 13h2"/>'
             '<path d="M12.5 9h8v12.5h-8z" style="fill:var(--cta-ico-fill, var(--cta-accent))"/><path d="M15.5 11.5h2"/></svg>')
ICON_SMALL = ('<svg class="cta-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 3h10v14h-10z"/><path d="M6.5 7h4M6.5 10h4"/>'
              '<path d="M12.5 9h8v12.5h-8z" style="fill:var(--cta-ico-fill)"/></svg>')


def help_full(lang):
    t = T[lang]
    return (f'<a class="cta-help" href="help.html">{ICON_FULL}<span class="cta-body"><span class="cta-title">{t["help"]}</span>'
            f'<span class="cta-line">{t["help_line"]}</span></span>{ARROW}</a>')


def ask_full(lang):
    t = T[lang]
    return (f'<a class="cta-ask" href="which-tool.html"><span class="cta-q" aria-hidden="true">?</span><span class="cta-body">'
            f'<span class="cta-title">{t["ask"]}</span><span class="cta-sentence" aria-hidden="true">{t["sentence"]}</span>'
            f'<span class="cta-go">{t["go"]} {ARROW}</span></span></a>')


def help_small(lang, current=False):
    return (f'<a class="cta-help-sm" href="help.html"{" aria-current=\"page\"" if current else ""}>{ICON_SMALL}{T[lang]["help"]}</a>')


def contribute(lang):
    return f'<a class="btn" href="https://review.heocr.org/app/?lang={lang}#open">{T[lang]["contribute"]}</a>'


def ask_small(lang):
    t = T[lang]
    return (f'<a class="cta-ask-sm" href="which-tool.html"><span class="cta-q" aria-hidden="true">?</span>'
            f'<span class="cta-t">{t["ask"]}</span>{ARROW}</a>')


def doors(lang):
    """Home hero: both, full size."""
    return f'<div class="cta-doors">{ask_full(lang)}{help_full(lang)}</div>\n'


def lead(lang, key, small, boxed=False):
    return f'<p class="cta-lead{" boxed" if boxed else ""}"><span>{T[lang][key]}</span>{small}</p>\n'


def download_lead(lang):
    return lead(lang, "download_lead", ask_small(lang), boxed=True)


def bench_lead(lang):
    return lead(lang, "bench_lead", ask_small(lang))


def datasets_lead(lang):
    return lead(lang, "datasets_lead", help_small(lang))


def next_help(lang, key):
    text = T[lang][key]
    return f'<aside class="cta-next" aria-label="{e(text)}"><p>{text}</p>{help_full(lang)}</aside>\n'


def next_ask(lang, key):
    text = T[lang][key]
    return f'<aside class="cta-next" aria-label="{e(text)}"><p>{text}</p>{ask_full(lang)}</aside>\n'

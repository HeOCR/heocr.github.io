"""Shared pieces of the one-big-sentence pages (help page, tool chooser)."""
from __future__ import annotations

import hashlib
import json
from html import escape as e
from pathlib import Path

import shell

ROOT = Path(__file__).resolve().parents[1]


def versioned(name: str) -> str:
    """The file's name with its content's digest, so a browser never runs an old script with a new page."""
    return f"{name}?v={hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:10]}"


def pick(name: str, label: str, options: list[tuple[str, str]], chosen: str) -> str:
    """A dropdown word in the sentence: the visible words, with a real select laid over them."""
    opts = "".join(f'<option value="{e(v)}"{" selected" if v == chosen else ""}>{e(t)}</option>' for v, t in options)
    text = dict(options)[chosen]
    return f'<span class="pick"><span class="pick-text" aria-hidden="true">{e(text)}</span><select name="{name}" aria-label="{e(label)}">{opts}</select></span>'


def data_block(ident: str, data: object) -> str:
    """Data for the page's script, inline; "<" is escaped so no string can close the element."""
    return f'<script type="application/json" id="{ident}">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n"


def page(lang: str, page_key: str, title: str, desc: str, main: str, footer_lines: list[str], scripts: list[str], *,
         listed: bool, styles: tuple[str, ...] = (), main_class: str = "wrap") -> str:
    p = shell.prefix(lang)
    head = shell.head(lang, title, desc, page_key)
    extra = "".join(f'<link rel="stylesheet" href="{p}{versioned(style)}">\n' for style in ("sentence.css", *styles))
    if not listed:
        extra += '<meta name="robots" content="noindex">\n'
    head = head.replace("</head>", extra + "</head>", 1).replace('<body class="site">', '<body class="site sentence-page">')
    js = "".join(f'<script src="{p}{versioned(s)}"></script>\n' for s in scripts)
    return (head + shell.header(lang, page_key) + f'<main id="main" class="{e(main_class)}">\n{main}</main>\n'
            + shell.footer(footer_lines, lang) + js + shell.tail(lang))

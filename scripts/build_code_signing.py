"""Build the code-signing policy pages (code-signing.html, en/code-signing.html) for the HeOCR desktop app.

    python3 scripts/build_code_signing.py           # write the pages
    python3 scripts/build_code_signing.py --check   # exit 1 if a page is out of date

Site review 2, ARCH-04 / COPY-10: the policy moved here from the home page, which links to it from its
footer and its apps section. It names no signing provider: no Windows certificate is issued yet.
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402

from build_download import DESKTOP_READY, DESKTOP_VERSION  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/HeOCR/heocr-desktop"
RELEASES = f"{REPO}/releases"
POLICY = f"{REPO}/blob/main/docs/code-signing-policy.md"
SHAY = '<a href="https://github.com/shaypal5">@shaypal5</a>'
e = html.escape

T = {
    "en": {
        "title": "Code signing policy",
        "desc": "How the HeOCR desktop app for macOS and Windows is built and signed.",
        "lede": "For the HeOCR desktop app for macOS and Windows.",
        "sections": [
            ("Status", [
                f'Version {DESKTOP_VERSION} is available from the <a href="{RELEASES}">releases page</a>. '
                'The macOS app is signed and notarized, and from version 0.4.24 the Windows app and installer are signed too.'
                if DESKTOP_READY else f'Available installers and their release notes are on the <a href="{RELEASES}">releases page</a>.',
            ]),
            ("What is signed", [
                "Only installers built from the public source are signed, and each signing is approved by hand.",
                "macOS: signed with an Apple Developer ID and notarized by Apple.",
                "Windows: built by GitHub Actions and signed from version 0.4.24 on. The signer shown is “Open Source Developer Shay Palacci Affek”; "
                "the certificate is held by Shay Palachy Affek and issued by Certum. Earlier versions are not signed.",
            ]),
            ("Team roles", [
                f"Committers and reviewers: Shay Palachy Affek ({SHAY}), with AI coding agents that work through reviewed pull "
                "requests. Approver: Shay Palachy Affek.",
            ]),
            ("Privacy", [
                "Reading never touches the network, and the app sends nothing about its user or their documents. "
                "At launch, at most once a day, the desktop app asks GitHub (api.github.com) for the latest release. The request "
                "carries no documents, file names or user or device identifiers, and it can be turned off in the About window. "
                "Automatic installation of signed updates is off by default, and new reading models are downloaded only after "
                "the user agrees. The Android, iPhone and iPad apps make no network connections. "
                f"See also the <a href=\"privacy.html\">privacy policy</a> and <a href=\"{POLICY}\">the full signing policy</a>.",
            ]),
        ],
    },
    "he": {
        "title": "מדיניות חתימת קוד",
        "desc": "איך נבנית ונחתמת אפליקציית HeOCR למחשב, ל־macOS ול־Windows.",
        "lede": "לאפליקציית HeOCR למחשב, ל־macOS ול־Windows.",
        "sections": [
            ("מצב", [
                f'גרסה {DESKTOP_VERSION} זמינה ב<a href="{RELEASES}">עמוד הגרסאות</a>. '
                'האפליקציה ל־macOS חתומה ומאושרת (notarized), ומגרסה 0.4.24 גם האפליקציה והמתקין ל־Windows חתומים.'
                if DESKTOP_READY else f'המתקינים הזמינים והערות הגרסה נמצאים ב<a href="{RELEASES}">עמוד הגרסאות</a>.',
            ]),
            ("מה נחתם", [
                "נחתמים רק מתקינים שנבנו מקוד המקור הפומבי, וכל חתימה מאושרת ידנית.",
                "macOS: חתומה ב־Apple Developer ID ומאושרת (notarized) על ידי Apple.",
                "Windows: נבנית ב־GitHub Actions וחתומה מגרסה 0.4.24. שם החותם שמוצג הוא <bdi dir=\"ltr\">Open Source Developer Shay Palacci Affek</bdi>. בתעודה מחזיק שי פלצ'י אפק, והנפיקה אותה חברת Certum. גרסאות קודמות אינן חתומות.",
            ]),
            ("תפקידים בצוות", [
                f"כותבי קוד ובודקים: שי פלצ'י אפק ({SHAY}), עם סוכני קוד מבוססי בינה מלאכותית שעובדים דרך בקשות משיכה "
                "שנבדקות. מאשר חתימות: שי פלצ'י אפק.",
            ]),
            ("פרטיות", [
                "הקריאה אף פעם לא משתמשת ברשת, והתוכנה לא שולחת שום מידע על המשתמש או על המסמכים שלו. "
                "כשאפליקציית המחשב נפתחת, לכל היותר פעם ביום, היא שואלת את GitHub ‏(api.github.com) מהי הגרסה האחרונה. "
                "בבקשה אין מסמכים, שמות קבצים או מזהי משתמש או מכשיר, ואפשר לכבות אותה בחלון „אודות”. "
                "התקנה אוטומטית של עדכונים חתומים כבויה כברירת מחדל, ומודלים חדשים לקריאה יורדים רק אחרי שהמשתמש מסכים. "
                "האפליקציות לאנדרואיד, לאייפון ולאייפד לא מתחברות לרשת בכלל. "
                f"ראו גם את <a href=\"privacy.html\">מדיניות הפרטיות</a> ואת <a href=\"{POLICY}\">מדיניות החתימה המלאה</a>.",
            ]),
        ],
    },
}


def page(lang: str) -> str:
    t = T[lang]
    w = [
        shell.head(lang, e(t["title"]), e(t["desc"]), "code-signing"),
        shell.header(lang, "code-signing"),
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p>'),
        '<main id="main" class="wrap doc">\n',
    ]
    for heading, paragraphs in t["sections"]:
        w.append(f"<section>\n<h2>{e(heading)}</h2>\n" + "".join(f"<p>{p}</p>\n" for p in paragraphs) + "</section>\n")
    w.append("</main>\n")
    w.append(shell.footer(lang))
    w.append(shell.tail(lang))
    return "".join(w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang, path in (("he", ROOT / "code-signing.html"), ("en", ROOT / "en" / "code-signing.html")):
        s = page(lang)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "— run python3 scripts/build_code_signing.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

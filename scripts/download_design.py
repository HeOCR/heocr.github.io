"""Bilingual copy and artwork for the approved download page."""

T = {
 "he": {
  "title": "הורדת HeOCR", "tag": "h1 · 0.99",
  "lede": "HeOCR מוציא טקסט עברי מצילומים, מסריקות ומקובצי PDF. חינמי וקוד פתוח, עובד בלי אינטרנט, ושום דבר לא עולה לשום מקום.",
  "promises": [("open-source", "חינמי וקוד פתוח"), ("offline", "עובד בלי אינטרנט"), ("private", "הקבצים נשארים אצלכם")],
  "hero": {"mac": "הורדה ל־Mac", "win": "הורדה ל־Windows", "android": "הורדה ל־Android", "ios": "בקרוב ב־App Store"},
  "hero_beta": "בטא", "approx": "כ־", "other": "מערכות אחרות", "choose": "בחרו את המערכת שלכם:",
  "ios_meanwhile": "HeOCR לאייפון עוד לא יצא. בינתיים אפשר <a href=\"#app-mac\">במחשב</a> או <a href=\"#app-android\">ב־Android</a>.",
  "apps_h": "האפליקציות", "apps_sub": "אותו HeOCR בכל מערכת. בוחרים את שלכם ומורידים.",
  "name": {"mac": "HeOCR ל־Mac", "win": "HeOCR ל־Windows", "android": "HeOCR ל־Android", "ios": "HeOCR לאייפון ולאייפד", "proof": "HeOCR Proofreader"},
  "for": {"mac": "למחשבי Mac", "win": "למחשבי Windows", "android": "לטלפונים ולטאבלטים", "ios": "iPhone ו־iPad", "proof": "תיקון טקסטים סרוקים"},
  "yours": "המערכת שלכם", "beta": "בטא", "soon": "בקרוב", "trial": "גרסת ניסיון",
  "k_version": "גרסה", "k_size": "גודל", "k_needs": "דרישות", "k_file": "קובץ",
  "needs": {"mac": "macOS 13 ומעלה · Apple silicon ו־Intel", "win": "Windows 10 או 11 · 64 ביט", "android": "Android 7.0 ומעלה · ARM64", "ios": "—", "proof": "macOS 13 ומעלה · Apple silicon ו־Intel"},
  "file": {"mac": "קובץ ‎.dmg", "win": "מתקין ‎.msi", "android": "קובץ ‎.apk", "proof": "קובץ ‎.dmg"},
  "btn": {"mac": "הורדה ל־Mac", "win": "הורדת המתקין", "android": "הורדת קובץ APK", "proof": "הורדה ל־Mac"},
  "whatsnew": "מה חדש", "next": "{v} בקרוב", "apk_small": "או קובץ APK", "ios_soon_btn": "בקרוב ב־App Store", "ios_soon_note": "עוד לא זמין. הגרסה לאייפון בהכנה.",
  "proof_win": "גם ל־Windows", "more_label": "כלי נוסף", "more_text": "לתיקון טקסטים סרוקים ארוכים. נפרד מ־HeOCR, ועדיין בניסיון.",
  "steps_h": "צעדים ראשונים",
  "steps": [("מורידים", "לוחצים על כפתור ההורדה של המערכת שלכם."), ("פותחים", "ב־Mac גוררים את HeOCR לתיקיית היישומים. ב־Windows מריצים את המתקין."), ("גוררים פנימה", "צילום, סריקה או PDF, ומקבלים את הטקסט.")],
  "warn_mac": "macOS שואלת אם לפתוח?", "warn_mac_body": "זו שאלה רגילה לאפליקציה שהורדה מהאינטרנט. HeOCR ל־Mac חתומה ומאושרת. לוחצים <kbd>Open</kbd> / <kbd>פתיחה</kbd>.",
  "warn_win": "Windows מציגה אזהרה?", "warn_win_body": "המתקין חתום, אבל החתימה חדשה, ולכן Windows עשויה עדיין להזהיר.<ol><li>אם תרצו, בודקים את הקובץ מול ה־SHA-256 שבתחתית הדף.</li><li>לוחצים <kbd>More info</kbd>.</li><li>לוחצים <kbd>Run anyway</kbd>.</li></ol>",
  "warn_android": "התקנה מקובץ APK", "warn_android_body": "<ol><li>פותחים את הקובץ בטלפון.</li><li>אם Android מבקשת, מאפשרים זמנית התקנה מהדפדפן או ממנהל הקבצים.</li><li>חוזרים להתקנה. אחר כך אפשר לכבות שוב את ההרשאה.</li></ol>",
  "dev_h": "למפתחים", "dev_hint": "חבילת פייתון ומודלים לזיהוי תווים",
  "pip_h": "חבילת הפייתון", "pip_p": "קוראת מסמך שלם מהקוד שלכם. דורשת Python 3.11 ומעלה.", "copy": "העתקה", "copied": "הועתק",
  "models_h": "מודלי קריאה ל־Tesseract", "models_p": "קובצי traineddata למי שמריץ Tesseract בעצמו. האפליקציות וחבילת הפייתון לא צריכות אותם.",
  "th": ["מודל", "גרסה", "גודל", "רישיון", ""], "get": "הורדה",
  "choose_model": "איזה לבחור? בדרך כלל <code>heocr-tess-oldprint</code>: אליו שייכות התוצאות שפרסמנו. <code>heocr-tess-oldprint-full</code> אומן גם על עמודים ממערכי המבחן הפומביים, ולכן אין לו ציון בלתי תלוי.",
  "links": [("repo", "הקוד ב־GitHub", "https://github.com/HeOCR/heocr"), ("model", "המודלים ב־Hugging Face", "https://huggingface.co/HeOCR"), ("terminal", "PyPI", "https://pypi.org/project/heocr/")],
  "lic": "קוד ומודלים ברישיון Apache-2.0 · נתונים פתוחים ב־CC0", "all": "מה חדש בכל גרסה", "sums": "SHA-256", "sum_none": "בדף הגרסה",
 },
 "en": {
  "title": "Download HeOCR", "tag": "h1 · 0.99",
  "lede": "HeOCR gets Hebrew text out of photos, scans and PDFs. Free and open source, it works offline, and nothing is uploaded.",
  "promises": [("open-source", "Free and open source"), ("offline", "Works offline"), ("private", "Your files stay with you")],
  "hero": {"mac": "Download for Mac", "win": "Download for Windows", "android": "Download for Android", "ios": "Coming soon on the App Store"},
  "hero_beta": "beta", "approx": "about ", "other": "Other systems", "choose": "Choose your system:",
  "ios_meanwhile": "HeOCR for iPhone isn't out yet. Meanwhile, use it <a href=\"#app-mac\">on a computer</a> or <a href=\"#app-android\">on Android</a>.",
  "apps_h": "The apps", "apps_sub": "The same HeOCR on every system. Pick yours and download.",
  "name": {"mac": "HeOCR for Mac", "win": "HeOCR for Windows", "android": "HeOCR for Android", "ios": "HeOCR for iPhone and iPad", "proof": "HeOCR Proofreader"},
  "for": {"mac": "For Mac computers", "win": "For Windows PCs", "android": "For phones and tablets", "ios": "iPhone and iPad", "proof": "Correcting scanned texts"},
  "yours": "Your system", "beta": "Beta", "soon": "Coming soon", "trial": "Trial version",
  "k_version": "Version", "k_size": "Size", "k_needs": "Needs", "k_file": "File",
  "needs": {"mac": "macOS 13 or later · Apple silicon and Intel", "win": "Windows 10 or 11 · 64-bit", "android": "Android 7.0 or later · ARM64", "ios": "—", "proof": "macOS 13 or later · Apple silicon and Intel"},
  "file": {"mac": ".dmg file", "win": ".msi installer", "android": ".apk file", "proof": ".dmg file"},
  "btn": {"mac": "Download for Mac", "win": "Download the installer", "android": "Download the APK file", "proof": "Download for Mac"},
  "whatsnew": "What's new", "next": "{v} coming soon", "apk_small": "or the APK file", "ios_soon_btn": "Coming soon on the App Store", "ios_soon_note": "Not available yet. The iPhone version is in the works.",
  "proof_win": "Also for Windows", "more_label": "Another tool", "more_text": "For correcting long scanned texts. Separate from HeOCR, and still a trial.",
  "steps_h": "First steps",
  "steps": [("Download", "Press your system's download button."), ("Open", "On a Mac, drag HeOCR to Applications. On Windows, run the installer."), ("Drop it in", "A photo, a scan or a PDF, and get the text.")],
  "warn_mac": "macOS asks whether to open it?", "warn_mac_body": "That's the usual question for an app downloaded from the internet. HeOCR for Mac is signed and notarized. Press <kbd>Open</kbd>.",
  "warn_win": "Windows shows a warning?", "warn_win_body": "The installer is signed, but the signature is new, so Windows may still warn.<ol><li>If you like, check the file against the SHA-256 at the bottom of this page.</li><li>Press <kbd>More info</kbd>.</li><li>Press <kbd>Run anyway</kbd>.</li></ol>",
  "warn_android": "Installing from an APK file", "warn_android_body": "<ol><li>Open the file on your phone.</li><li>If Android asks, allow installing from your browser or file manager for now.</li><li>Return to the installer. You can turn the permission off again afterwards.</li></ol>",
  "dev_h": "For developers", "dev_hint": "Python package and reading models",
  "pip_h": "The Python package", "pip_p": "Reads a whole document from your code. Needs Python 3.11 or later.", "copy": "Copy", "copied": "Copied",
  "models_h": "Reading models for Tesseract", "models_p": "traineddata files for people who run Tesseract themselves. The apps and the Python package don't need them.",
  "th": ["Model", "Version", "Size", "Licence", ""], "get": "Download",
  "choose_model": "Which one? Usually <code>heocr-tess-oldprint</code>: our published results belong to it. <code>heocr-tess-oldprint-full</code> was also trained on pages from our public test sets, so it has no independent score.",
  "links": [("repo", "Code on GitHub", "https://github.com/HeOCR/heocr"), ("model", "Models on Hugging Face", "https://huggingface.co/HeOCR"), ("terminal", "PyPI", "https://pypi.org/project/heocr/")],
  "lic": "Code and models under Apache-2.0 · open data under CC0", "all": "What’s new in each version", "sums": "SHA-256", "sum_none": "on the release page",
 },
}


ICONS = {
    'laptop': '<rect x="4.5" y="5" width="15" height="10"/><path d="M2 18.5h20"/>',
    'desktop': '<rect x="3" y="4" width="18" height="12"/><path d="M9 20h6M12 16v4"/><path d="M3 8h18"/>',
    'phone': '<rect x="7" y="2.5" width="10" height="19"/><path d="M11 18.5h2"/>',
    'phone-tablet': '<rect x="2.5" y="4" width="12" height="16"/><rect x="15" y="8.5" width="6.5" height="11.5"/><path d="M7.5 17h2M17.5 17.5h1.5"/>',
    'proofread': '<path d="M5 3h9l4 4v6"/><path d="M5 3v18h7"/><path d="M8 8h5M8 12h6M8 16h3"/><path d="M14.5 21l1-3.5 5-5 2.5 2.5-5 5z"/>',
    'download': '<path d="M12 3.5v11.5M7 10.5l5 5 5-5"/><path d="M4 20h16"/>',
    'external': '<path d="M11 5H5v14h14v-6"/><path d="M14 4h6v6M20 4l-9 9"/>',
    'copy': '<path d="M9 9h11v11H9z"/><path d="M15 9V4H4v11h5"/>',
    'check': '<path d="M4.5 12.5l5 5L19.5 7"/>',
    'chevron-down': '<path d="M6 9l6 6 6-6"/>',
    'private': '<rect x="5" y="10" width="14" height="10"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    'offline': '<path d="M2.5 9a14 14 0 0 1 19 0M6 12.5a9 9 0 0 1 12 0M9.5 16a4 4 0 0 1 5 0"/><path d="M12 19.5v.5"/><path d="M3 3l18 18"/>',
    'open-source': '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>',
    'terminal': '<rect x="3" y="4" width="18" height="16"/><path d="M7 9l3 3-3 3M12 15h5"/>',
    'repo': '<path d="M5 4h11v16H5z"/><path d="M16 4h3v16h-3"/><path d="M8 8h5M8 11h5"/>',
    'model': '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
    'shield': '<path d="M12 3l8 3v6c0 4.5-3.5 7.8-8 9-4.5-1.2-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    'clock': '<rect x="3.5" y="3.5" width="17" height="17"/><path d="M12 7v5h4"/>',
}


def ico(name: str, extra: str = "") -> str:
    classes = "ico flip" if name == "external" else "ico"
    if extra:
        classes += f" {extra}"
    return f'<svg class="{classes}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def hero_art(lang):
    lines = ["ועד הבית: ניקיון חדר המדרגות", "שלום לכל הדיירים,", "בשבוע הבא נתחיל בניקיון", "יסודי של חדר המדרגות.", "נבקש לפנות חפצים", "מהמסדרון עד יום רביעי."]
    page = "".join(f'<rect x="{70 + (i % 3) * 6}" y="{78 + i * 26}" width="{150 - (i % 3) * 22}" height="{9 if i else 13}" fill="#8b93a7" transform="skewY(-3)"/>' for i in range(8))
    text = "".join(f'<text x="578" y="{118 + i * 32}" text-anchor="start" font-family="Noto Sans Hebrew" font-weight="{700 if i == 0 else 400}" font-size="{16 if i == 0 else 15}" fill="var(--text)" direction="rtl">{l}</text>'
                   for i, l in enumerate(lines))
    h = lambda x, y: f'<rect x="{x-5}" y="{y-5}" width="10" height="10" fill="var(--accent)"/>'
    # in Hebrew the picture reads right to left: the page on the right, the text on the left
    pg, tx, ar = ("translate(300 0)", "translate(-332 0)", "M300 205h-40M270 195l-12 10 12 10") if lang == "he" else ("", "", "M300 205h40M330 195l12 10-12 10")
    return (f'<svg viewBox="0 0 600 480" aria-hidden="true">'
            f'<g transform="{pg}"><rect x="30" y="40" width="250" height="330" fill="var(--bg)" stroke="var(--line-strong)" transform="rotate(-4 155 205)"/>'
            f'<g transform="rotate(-4 155 205)">{page}</g>'
            f'<rect x="40" y="48" width="232" height="316" fill="none" stroke="var(--accent)" stroke-width="2" transform="rotate(-4 155 205)"/>'
            f'<g transform="rotate(-4 155 205)">{h(40,48)}{h(272,48)}{h(40,364)}{h(272,364)}</g>'
            f'<rect x="34" y="18" width="86" height="18" fill="var(--accent)"/><text x="40" y="31" font-family="JetBrains Mono" font-size="11" fill="var(--on-accent)" direction="ltr">page · 0.98</text></g>'
            f'<path d="{ar}" stroke="var(--muted)" stroke-width="2" fill="none"/>'
            f'<g transform="{tx}"><rect x="342" y="80" width="250" height="240" fill="var(--surface)" stroke="var(--line)"/>{text}'
            f'<rect x="342" y="80" width="250" height="240" fill="none" stroke="var(--line-strong)"/></g></svg>')


def step_art(i):
    a = "var(--accent)"
    if i == 0:   # download
        return (f'<svg viewBox="0 0 320 200" aria-hidden="true"><rect x="40" y="30" width="240" height="140" fill="var(--bg)" stroke="var(--line-strong)"/><path d="M40 52h240" stroke="var(--line)"/>'
                f'<rect x="110" y="80" width="100" height="40" fill="{a}"/><path d="M160 88v18M152 99l8 8 8-8" stroke="var(--on-accent)" stroke-width="2.5" fill="none"/>'
                f'<rect x="120" y="134" width="80" height="6" fill="var(--line-strong)"/></svg>')
    if i == 1:   # open: the app window with the mark
        return (f'<svg viewBox="0 0 320 200" aria-hidden="true"><rect x="40" y="30" width="240" height="140" fill="var(--bg)" stroke="var(--line-strong)"/><path d="M40 52h240" stroke="var(--line)"/>'
                f'<g transform="translate(136 76) scale(1)"><rect x="7" y="7" width="34" height="34" fill="none" stroke="{a}" stroke-width="2.5"/>'
                + "".join(f'<rect x="{x}" y="{y}" width="6" height="6" fill="{a}"/>' for x, y in ((4, 4), (38, 4), (4, 38), (38, 38)))
                + '<path d="M16 18H32V32.5M16 24.5V32.5" stroke="var(--text)" stroke-width="3" fill="none"/></g>'
                f'<text x="160" y="150" text-anchor="middle" font-family="JetBrains Mono" font-weight="700" font-size="15" fill="var(--text)">He<tspan fill="{a}">OCR</tspan></text></svg>')
    # drop a page in
    return (f'<svg viewBox="0 0 320 200" aria-hidden="true"><rect x="40" y="30" width="240" height="140" fill="var(--bg)" stroke="var(--line-strong)"/>'
            f'<rect x="64" y="58" width="192" height="92" fill="none" stroke="{a}" stroke-width="1.5" stroke-dasharray="6 5"/>'
            f'<g transform="rotate(-8 170 96)"><rect x="140" y="60" width="62" height="80" fill="var(--bg)" stroke="var(--line-strong)"/>'
            + "".join(f'<rect x="{150 + (k % 2) * 6}" y="{72 + k * 11}" width="{40 - (k % 2) * 8}" height="4" fill="#8b93a7"/>' for k in range(6))
            + f'</g><path d="M214 128l14 14-5 1 4 8-4 2-4-8-4 4z" fill="var(--text)"/></svg>')

"""The models table shared by the home page and the download page: what a page is read with, where each model lives (pinned
revisions, as in heocr 0.4.27), whether it ships in the package, and its licence."""
from __future__ import annotations

import html

T = {
    "en": {
        "models_head": ("What", "Model", "In the package?", "Licence"),
        "models_package": "In the package", "models_download": "One-time download", "models_app": "In the app",
        "models_rows": ("Reading modern documents", "Old print, Rashi and literature", "Pointed text", "Handwriting", "Tesseract for modern documents", "Tesseract for old print, literature and pointed",
                        "Flattening a curled sheet", "Finding lines in photos", "Finding tables on scans", "Reading table cells", "Reading order", "Reading for the proofreading app"),
    },
    "he": {
        "models_head": ("מה", "מודל", "בחבילה?", "רישיון"),
        "models_package": "בחבילה", "models_download": "הורדה חד־פעמית", "models_app": "באפליקציה",
        "models_rows": ("קריאת מסמכים מודרניים", "דפוס ישן, רש\"י וספרות", "טקסט מנוקד", "כתב יד", "Tesseract למסמכים מודרניים", "Tesseract לדפוס ישן, לספרות ולמנוקד",
                        "יישור דף מקופל", "איתור שורות בצילומים", "איתור טבלאות בסריקות", "קריאת תאי טבלאות", "סדר קריאה", "קריאה לאפליקציית ההגהה"),
    },
}

HF = "https://huggingface.co/HeOCR"
OLD_PRINT_HUB = f"{HF}/heocr-tess-oldprint"
OLD_PRINT_REVISION = "d0b76e181a541ff8f94fab0b00fe95bd95a4f284"
# The old-print model inside the heocr 0.4.15 and 0.4.16 packages (v1.2); the stand-alone quick start keeps v1.1 and its DOI.
PACKAGE_OLD_PRINT_REVISION = "57d1addb7dd5bfc4c1ef94c0862f4a75990a75ba"
SCAN_TABLES_REVISION = "cb91b9437bc4bde535e12232f04a9e10fe76c93b"
# Names and model card revisions from pipeline's 0.4.6 naming handoff. The order network ships inside the wheel.
MODEL_ROWS = (
    ((("heocr-reader-modern v1.1", f"{HF}/heocr-reader-modern/tree/7ca65fcb8852730958cdcaa22084f0a135b40292"),), "package", "Apache-2.0"),
    ((("heocr-reader-print v1.1", f"{HF}/heocr-reader-print/tree/b273382ed4cdfe4c8939ed9f3192dbf9f1c366af"),), "package", "Apache-2.0"),
    ((("heocr-reader-pointed v2.0", f"{HF}/heocr-reader-pointed/tree/b99dfddcf22816d9bbdd36ebac5519787ac2864e"),), "download", "Apache-2.0"),
    ((("heocr-reader-handwriting v1.2", f"{HF}/heocr-reader-handwriting/tree/72cf80e96d29636979009efa5e55132e67104677"),), "package", "Apache-2.0"),
    ((("heocr-tess-modern v1.0", f"{HF}/heocr-tess-modern/tree/e1467be8efaba0b2878a31d878eb2085eb70548c"),), "package", "Apache-2.0"),
    ((("heocr-tess-oldprint v1.2", f"{OLD_PRINT_HUB}/tree/{PACKAGE_OLD_PRINT_REVISION}"),
      ("heocr-tess-literature v1.1", f"{HF}/heocr-tess-literature/tree/ccac07846d66dcf6d408df3633a561916ea0b6b8"),
      ("heocr-tess-pointed v1.0", f"{HF}/heocr-tess-pointed/tree/729d1dd7202b29dae8985bcaa229788aa13c0256")), "package", "Apache-2.0"),
    ((("heocr-flatten-uvdoc v1.0", f"{HF}/heocr-flatten-uvdoc/tree/0ba4107b4c4fbd58336e398a102c027c9e6276af"), "UVDOC"), "package", "MIT"),
    ((("PP-OCRv5 mobile", "https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/tree/e6f4fa85f00e168c862bc462aebca69eef9b3d3d"), "PADDLE"), "package", "Apache-2.0"),
    # New in 0.4.16. SCAN_TABLES_REVISION: the model card commit, filled in when HeOCR/heocr-scan-table-detector is published.
    ((("heocr-scan-table-detector v1.3", f"{HF}/heocr-scan-table-detector/tree/{SCAN_TABLES_REVISION}"),), "package", "Apache-2.0"),
    # New in 0.4.17: the table reader, fetched on first use at this pinned revision (heocr#633).
    ((("heocr-reader-table v1.2", f"{HF}/heocr-reader-table/tree/823f29079553903ebbebc3d8dff60ea280f7d646"),), "download", "Apache-2.0"),
    ((("heocr-order v1.0", "https://github.com/HeOCR/heocr/blob/v0.4.6/src/heocr/models_data/order.onnx"),), "package", "Apache-2.0"),
    ((("heocr-reader-literature v1.0", f"{HF}/heocr-reader-literature/tree/63cf8292158e39846b64795730564657df670491"),), "app", "Apache-2.0"),
)




def table(lang: str) -> str:
    t = T[lang]
    base = {"he": "(על בסיס UVDoc)", "en": "(based on UVDoc)"}[lang]
    pad = {"he": "(PaddlePaddle)", "en": "(PaddlePaddle)"}[lang]
    rows = ""
    for label, (parts, where, licence) in zip(t["models_rows"], MODEL_ROWS):
        names = []
        for part in parts:
            if isinstance(part, tuple):
                names.append(f'<a href="{part[1]}"><bdi dir="ltr">{html.escape(part[0])}</bdi></a>')
            elif part == "UVDOC":
                names.append(base)
            elif part == "PADDLE":
                names.append(f'<bdi dir="ltr">{pad}</bdi>')
            else:
                names.append(f'<bdi dir="ltr">{html.escape(part)}</bdi>')
        model = " ".join(names) if len(parts) != 3 else '<bdi dir="ltr">' + ", ".join(names) + "</bdi>"
        rows += (f'        <tr><th scope="row">{html.escape(label)}</th><td>{model}</td>'
                 f'<td>{html.escape(t["models_" + where])}</td><td><bdi dir="ltr">{licence}</bdi></td></tr>\n')
    head = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in t["models_head"])
    return (f'<div class="tablewrap models-table"><table>\n      <thead><tr>{head}</tr></thead>\n      <tbody>\n{rows}      </tbody>\n    </table></div>\n')

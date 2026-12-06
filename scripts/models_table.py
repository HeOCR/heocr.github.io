"""The models table shared by the home page and the download page: what a page is read with, where each model lives (pinned
revisions from heocr 0.4.5's models.py), whether it ships in the package, and its licence."""
from __future__ import annotations

import html

T = {
    "en": {
        "models_head": ("What", "Model", "In the package?", "Licence"),
        "models_package": "In the package", "models_download": "One-time download", "models_app": "In the app",
        "models_rows": ("Reading modern documents", "Old print, Rashi, literature and pointed", "Tesseract for modern documents", "Tesseract for old print, literature and pointed",
                        "Flattening a curled sheet", "Finding lines in photos", "Reading order (experimental, off by default)", "Reading for the proofreading app"),
    },
    "he": {
        "models_head": ("מה", "מודל", "בחבילה?", "רישיון"),
        "models_package": "בחבילה", "models_download": "הורדה חד־פעמית", "models_app": "באפליקציה",
        "models_rows": ("קריאת מסמכים מודרניים", "דפוס ישן, רש\"י, ספרות ומנוקד", "Tesseract למסמכים מודרניים", "Tesseract לדפוס ישן, לספרות ולמנוקד",
                        "יישור דף מקופל", "איתור שורות בצילומים", "סדר קריאה (ניסיוני, כבוי כברירת מחדל)", "קריאה לאפליקציית ההגהה"),
    },
}

HF = "https://huggingface.co/HeOCR"
# (names with their links, where, licence): the pins of heocr 0.4.5's models.py; "order" ships inside the wheel (no Hugging Face repo), n2 is the proofreader's, at its repo's current revision
MODEL_ROWS = (
    ((("heocr-lines-modern", f"{HF}/heocr-lines-modern/tree/9d25e1cbe2dcfea9a436e52e2617c31d744fcf8d"),), "package", "Apache-2.0"),
    ((("heocr-lines-print", f"{HF}/heocr-lines-print/tree/bc8d98f74892b8d7b8365a956a54cebb1ac99b0c"),), "download", "Apache-2.0"),
    ((("heocr modern MEASURED", f"{HF}/heocr-modern-measured/tree/4641f621ca4a212c5acf1d007f72b716bc2ca10f"),), "package", "Apache-2.0"),
    ((("P-hist", f"{HF}/heocr-p-hist-measured/tree/43999beffe4e4cd88ee80317f237194ce782123b"),
      ("literature", f"{HF}/heocr-literature-measured/tree/93cf3723b25ba9ca91a67d90d25add7dcc3b3954"),
      ("pointed", f"{HF}/heocr-pointed-measured/tree/b95796498e6049fdda45af1faf6afba455524019"), "MEASURED"), "download", "Apache-2.0"),
    ((("heocr-uvdoc-int8", f"{HF}/heocr-uvdoc-int8/tree/38c989780fa2738c9797c0b43f47287e4bd7638d"), "UVDOC"), "package", "MIT"),
    ((("PP-OCRv5 mobile", "https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/tree/e6f4fa85f00e168c862bc462aebca69eef9b3d3d"), "PADDLE"), "package", "Apache-2.0"),
    ((("order", "https://github.com/HeOCR/heocr/blob/v0.4.5/src/heocr/models_data/order.onnx"),), "package", "Apache-2.0"),
    ((("heocr-lines-n2", f"{HF}/heocr-lines-n2/tree/5b66854542f8f5561bd4212e465cffc0139741e5"),), "app", "Apache-2.0"),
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
        model = " ".join(names) if len(parts) != 4 else '<bdi dir="ltr">' + ", ".join(names[:3]) + " " + names[3] + "</bdi>"
        rows += (f'        <tr><th scope="row">{html.escape(label)}</th><td>{model}</td>'
                 f'<td>{html.escape(t["models_" + where])}</td><td><bdi dir="ltr">{licence}</bdi></td></tr>\n')
    head = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in t["models_head"])
    return (f'<div class="tablewrap models-table"><table>\n      <thead><tr>{head}</tr></thead>\n      <tbody>\n{rows}      </tbody>\n    </table></div>\n')

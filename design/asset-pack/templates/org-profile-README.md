<!-- For HeOCR/.github at profile/README.md. The Hebrew is approved wording only: the tagline, the maintainers' one-liners (tools/repos.json) and the lines the owner approved on 2026-11-20. -->
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/HeOCR/heocr.github.io/main/design/asset-pack/banners/master/banner-he-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/HeOCR/heocr.github.io/main/design/asset-pack/banners/master/banner-he-light.png">
    <img src="https://raw.githubusercontent.com/HeOCR/heocr.github.io/main/design/asset-pack/banners/master/banner-he-light.png" width="640" alt="HeOCR: טקסט עברי מכל מסמך">
  </picture>
</p>

<div dir="rtl">

‏HeOCR הוא פרויקט קוד פתוח שמחלץ טקסט בעברית מכל סוג של מסמך — קובצי PDF ו-Office, דפי אינטרנט, סריקות וצילומים. הקוד, המודלים והנתונים זמינים לכולם, והכול רץ מקומית על המחשב או הטלפון שלכם.

‏**האתר:** [heocr.org](https://heocr.org) · **מודלים:** [Hugging Face](https://huggingface.co/HeOCR) · **פרסומים:** [Zenodo](https://zenodo.org/communities/heocr)

‏**כלים**
- ‏[heocr](https://github.com/HeOCR/heocr): חבילת Python וכלי CLI לחילוץ טקסט בעברית מקובצי PDF, מסמכי Office, דפי אינטרנט, סריקות וצילומים.
- ‏[heocr-desktop](https://github.com/HeOCR/heocr-desktop): האפליקציות של HeOCR ל-macOS, ל-Windows ול-Android — חילוץ טקסט עברי ממסמכים, לגמרי אופליין.

‏**מודלים ונתונים**
- ‏[heocr-engine](https://github.com/HeOCR/heocr-engine): המודלים: אימון ואריזה של מודלי זיהוי טקסט עברי.
- ‏[htext](https://github.com/HeOCR/htext): אוסף טקסטים בעברית בנחלת הכלל וברישיון פתוח, המשמש לאימון מודלי OCR.
- ‏[hocrsyngen](https://github.com/HeOCR/hocrsyngen): מחולל נתונים סינתטיים (שורות ועמודים) לאימון מודלי OCR בעברית.
- ‏[hdocsyngen](https://github.com/HeOCR/hdocsyngen): מחולל מסמכי Office ו-PDF סינתטיים בעברית עם מבנה מוגדר ומדויק.

‏**בדיקה ותשתית**
- ‏[heocr-review](https://github.com/HeOCR/heocr-review): ממשק לבדיקה ותיקון של טקסט עברי מול סריקות מקוריות, שורה אחר שורה.
- ‏[heocr-compute](https://github.com/HeOCR/heocr-compute): כלי להרצת אימוני המודלים של HeOCR על שרתי ענן שכורים — על נתונים פתוחים בלבד ותחת מגבלת תקציב.

‏**רוצים לתרום לפרויקט?** פתחו Issue או Pull Request באחד המאגרים שלנו ב-GitHub.

</div>

---

HeOCR is an open project for getting Hebrew text out of any document: PDF and Office files, web pages, scans and photos. The code, the models and the data are open, and the tools run on your own computer or phone.

**Website:** [heocr.org/en](https://heocr.org/en/) · **Models:** [Hugging Face](https://huggingface.co/HeOCR) · **Publications:** [Zenodo](https://zenodo.org/communities/heocr)

**Tools**
- [heocr](https://github.com/HeOCR/heocr): Python package and CLI: Hebrew text out of PDFs, Office files, web pages, scans and photos.
- [heocr-desktop](https://github.com/HeOCR/heocr-desktop): HeOCR's apps for Mac, Windows and Android: Hebrew text out of documents, fully offline.

**Models and data**
- [heocr-engine](https://github.com/HeOCR/heocr-engine): The models: training and packaging Hebrew OCR models.
- [htext](https://github.com/HeOCR/htext): Public-domain and openly licensed Hebrew text, for training Hebrew OCR.
- [hocrsyngen](https://github.com/HeOCR/hocrsyngen): A generator of synthetic Hebrew OCR training data: lines and pages.
- [hdocsyngen](https://github.com/HeOCR/hdocsyngen): A generator of synthetic Hebrew documents: Office files and PDFs, with exact structure.

**Review and infrastructure**
- [heocr-review](https://github.com/HeOCR/heocr-review): Check and correct Hebrew text against page scans, line by line.
- [heocr-compute](https://github.com/HeOCR/heocr-compute): Runs HeOCR's training jobs on rented machines: open data only, within a budget.

**Want to help?** Open an issue or a pull request in any of the repositories.

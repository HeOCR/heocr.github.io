"""Build bilingual benchmark release pages in a local staging directory."""
from __future__ import annotations

import argparse
import html
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import benchmark_release_data
import build_methodology
import reader_access
import shell

ROOT = Path(__file__).resolve().parents[1]
e = html.escape
DATASET = "https://huggingface.co/datasets/HeOCR/p-mod-open-v0"
HISTORICAL_MODEL = "https://huggingface.co/HeOCR/heocr-p-hist-measured/tree/v1.1"
MODERN_MODEL = "https://huggingface.co/HeOCR/heocr-modern-measured/tree/v1.0"
MODERN_MODEL_ID = "heocr-modern-capture-1k"
LITERATURE_MODEL = "https://huggingface.co/HeOCR/heocr-literature-measured/tree/v1.0"
POINTED_MODEL = "https://huggingface.co/HeOCR/heocr-pointed-measured/tree/v1.0"
# The earlier hosted tables (56 images; 9 artwork-masked) stay readable in a frozen snapshot of the page that last
# showed them (build_archive_snapshot.py; lead, 2026-11-29). The path is the same from either language's page.
ARCHIVE_PAGE = "archive/benchmarks-2026-11-29.html"
# Public names for eval's PBY-H lanes (restricted-eval#1969 public rows).
# One public name per model (site review 2, FIX-05 / COPY-11), keyed by eval's reader id or lane, so
# eval's score files stay as eval wrote them. The form matches the download page and the HF repos.
PHIST_V11 = "HeOCR P-hist MEASURED v1.1"
# Training steps that used synthetic lines with DEV-chosen scan settings (eval, restricted-eval#2084).
MODEL_NAMES = {
    "heocr-p-hist-a-full-35k": "HeOCR literature MEASURED v1.0",
    "heocr-p-hist-v1-1": PHIST_V11, "heocr-v1-1": PHIST_V11,
    "heocr-v1-0": "HeOCR P-hist MEASURED v1.0",
    "heocr-arm-c-pointed-60k": "HeOCR pointed MEASURED v1.0",
}
PBYH_NAMES = {"heocr-p-hist-a-full-35k": (MODEL_NAMES["heocr-p-hist-a-full-35k"], LITERATURE_MODEL),
              "heocr-p-hist-v1-1": (PHIST_V11, HISTORICAL_MODEL)}
# PBY-H v1 unpointed rows (approved draft, restricted-eval PR 2046): public name and model page per eval reader id.
PBYH_V1_NAMES = {
    "heocr-literature-measured-v1-0": ("HeOCR literature MEASURED v1.0", LITERATURE_MODEL),
    "heocr-pointed-measured-v1-0": ("HeOCR pointed MEASURED v1.0", POINTED_MODEL),
    "heocr-old-print-v1-1": (PHIST_V11, HISTORICAL_MODEL),
    "heocr-old-print-v1-0": ("HeOCR P-hist MEASURED v1.0", None),
}
POINTED_URLS = {"heocr-arm-c-pointed-60k": POINTED_MODEL, "heocr-v1-1": HISTORICAL_MODEL}
HIGHER_BETTER = {"mark_recall"}
T = {
    "en": {
        "lang": "en",
        "title": "Older per-model benchmarks", "lede": "Older per-model tables: earlier Tesseract model files, scored before heocr 0.4, on the first versions of the test sets (for example P-mod-open v0, not v0.1). The current system results, for heocr 0.4.4 and every other reader, are on the benchmarks page. A comparison of Hebrew OCR engines on real documents set aside for testing.",
        "open": "Open held-out sets", "open_text": "Open sets are designed so others can evaluate their readers independently.",
        "closed": "Closed held-out sets", "closed_text": "Closed sets may include private sources. They will also be reported, but cannot be independently reproduced in full.",
        "modern": "Modern unpointed print",
        "historical": "Historical unpointed print",
        "more_sets": "More sets in progress",
        "in_progress": ("Pointed modern print", "Pointed historical print", "Historical handwriting", "Modern handwriting", "Weighted scores"),
        "evaluation_view": "Evaluation view",
        "capture": "Capture type",
        "alternatives": "Other views and captures",
        "all_images": "All ({count})",
        # The text-view toggle (owner, 2026-11-28): two short pills and one sentence on the same line.
        "modern_views": (("filtered", "Filtered view", ""), ("all", "All scored lines", "")),
        "historical_views": (("filtered", "Filtered view", ""), ("all", "All scored lines", "")),
        "view_explain": "Filtered view: the same reference lines for every reader, leaving out lines with known overlap with the training text checked when the view was fixed (on some sets, also unverified or already public lines); this doesn’t show that no reader saw the rest. All scored lines: every reference line the set scores, including lines with known training overlap; lines a set leaves out as unscorable are in neither view.",
        "modern_model_note": "Modern unpointed print",
        "historical_model_note": "Historical unpointed print",
        "carriers": {"scanner": "Scanner", "phone": "Phone", "issuer-render": "Digital render", "archive": "Archive", "issuer-scan": "Publisher scan"},
        "method": "Read the benchmark methodology", "systems_back": "Main benchmarks: heocr as a system", "preview": "Layout preview. Release figures are pending.",
        "open_result": "P-mod-open v0 results", "dataset": "Download the benchmark dataset", "doi": "Cite the dataset (Zenodo DOI)", "closed_missing": "No figure published here",
        "scope_pending": "The public dataset scope is pending source-rights review. The figures use the registered scope.",
        "published": "The public dataset includes {public} of the {registered} scored pages. The figures use the registered scope.",
        "numbers": "Numbers missed",
        "summary_title": "Combined results by test set",
        "notes_count": "Notes ({count})",
        # Lead, 2026-11-29: this line replaces the older hosted tables. (text before the link, link text, text after)
        "show_verdict": True,
        "summary_note_label": "<bdi>P-mod-open v0 · {name}</bdi>",
        "archive_line": ("Earlier hosted runs on different 56-image and 9-image (artwork-masked) input sets are ",
                         "archived in the records", "."),
        "flag_tag": "flagged diagnostic", "kept_vowels": "vowel points kept",
        "summary_line": "Character error rate per test set; lower is better. Full detail in the tables below.",
        "summary_heocr": "HeOCR models",
        "modern_intro": "Official gazettes, legal notices and other public documents in modern unpointed Hebrew.",
        "phone_matched_note": "Two different phones photographed the same {pages} pages; results are pooled.",
        "modern_capture_design": "A scanner and two phones captured the same {matched} printed pages, scored against the same text for each page. Other images come from archives or publishers’ PDFs.",
        "reading": "All measures are error rates. Lower is better.",
        "primary_cer": "The primary metric is page character error rate (CER).",
        "page_count": "{count:,} pages", "capture_count": "{count:,} images",
        "reference_count": "{count:,} reference lines", "region_count": "{count:,} image regions",
        "capture_notes": {
            "pooled": "Combines the images from all capture types.",
            "scanner": "Office scans of the printed pages also photographed by both phones.",
            "phone": "Results are pooled across the phones.",
            "issuer-render": "Page images rendered directly from the publishers’ PDFs.",
            "archive": "Page images obtained from archives.",
            "issuer-scan": "Scanned images supplied by the publishers.",
        },
        "metric_help": {
            "cer": "Character replacements, omissions and insertions divided by the number of reference characters.",
            "wer": "Word replacements, omissions and insertions divided by the number of reference words.",
            "numbers": "Share of number occurrences in the reference with no exact match in the OCR output.",
            "cer_letters": "Character error rate after removing vowel points and cantillation marks (U+0591–U+05C7) from both the reference and the output.",
            "cer_b": "Corrected result, the one that decides: character edits divided by reference characters, pooled over pages, after the failures of our own test harness were fixed.",
            "cer_a": "First result, before the harness was fixed: same measure. Google Document AI’s figure is on the 94 pages it returned.",
            "mark_recall": "Share of the reference’s vowel points and other marks that the reader reproduces on the right letter. Higher is better.",
        },
        "closed_nav": "Closed sets",
        "historical_intro": "Public-domain scans of pre-modern Hebrew print without vowel marks. The benchmark scores selected regions of the scanned pages.",
        "historical_caveat": "HeOCR P-hist MEASURED v1.1 is a fine-tune of Rivok Full. The v0.1 references came from two independent AI transcriptions and adjudication. A re-score with human-proofread references is coming.",
        "descriptive": "Descriptive",
        "historical_numbers_note": "P-hist-open v0.1 (C2) contains only 8 numbers; number recall is not compared on this set.",
        "cloud_note": "Google’s descriptive scores use the same eligible and filtered lines. The registered result was decided before these comparisons.",
        "primary": "Primary",
        "best": "Lowest error",
        "reader": "Reader", "cer": "CER", "wer": "Word error",
        "pbyh": "Modern unpointed literature",
        "pbyh_title": "PBY-H v0 results",
        "pbyh_v0_history": "Earlier version: PBY-H v0",
        "pbyh_v0_note": "PBY-H v0 figures keep vowel marks and cantillation on both sides, so they are not comparable with the v1 figures above, which remove them.",
        "pbyh_v1_title": "PBY-H v1 results",
        "pbyh_v1_intro": "Pages from public-domain Hebrew works in Project Ben-Yehuda, from printed books imaged from Internet Archive or Wikimedia Commons scans of the exact editions. The text has no vowel marks, and vowel marks and cantillation are removed from both sides before scoring. Held-out results only.",
        "book_count": "{count:,} printed books",
        "cer_b": "CER, corrected (B)", "cer_a": "CER, first run (A)",
        "cell_more": "95% intervals", "cell_detail": "Details", "interval_work": "95% interval by work: ", "interval_book": "by printed book: ", "on_pages": "on {count} pages",
        "pbyh_v1_runs": "Two results are shown. In the first run (A), all four HeOCR versions returned nothing on one page and Google Document AI returned nothing on two. Both were failures of our own test harness: it blocked a call the HeOCR software makes while reading a table cell, and its time limit cut Document AI off. After seeing A, we wrote a rule for deciding whether a failure was ours, applied it, fixed the harness and re-ran only those six page readings. The corrected result (B) is the one that counts.",
        "pbyh_v1_intervals": "Intervals are 95%, from resampling works (28; the registered test) and, separately, printed books (12; the more cautious check). Pooled page CER, vowel marks and cantillation removed from both sides.",
        "pbyh_v1_notes_title": "Read this with the figures",
        "pbyh_v1_notes": (
            "Version B decides. The rule for deciding whether a failure was ours was written after we had seen A, so B is not blind.",
            "One page drives Project Ben-Yehuda’s bar (outdo both Tesseract best and Google, with both upper bounds below zero): with that page removed for every reader, no HeOCR version meets it.",
            "Intervals by printed book (12 books) are wider than by work (28 works), and resampled by printed book the bar is not met.",
            "Google’s figures are dominated by two-column reading order. On the four pages of one two-column work, Google’s readers find 84–94% of the reference words, yet their CER is 62–76% (first run); the likely cause is that they return the text in a different order from the reference. We judged this from word counts, without looking at the pages, so these figures do not measure Google’s character accuracy there.",
            "We tested four HeOCR versions, with no correction for testing several.",
        ),
        "pbyh_intro": "Pages from public-domain Hebrew literary works in Project Ben-Yehuda, imaged from scans of the exact printed editions. The text has no vowel marks.",
        "work_count": "{count:,} works", "scored_lines": "{count:,} scored lines",
        "pbyh_masked": "{masked:,} lines where the printed edition and the reference text differ are left out for every reader.",
        "pbyh_refs": "The reference is Project Ben-Yehuda’s volunteer-proofread reading text, not a diplomatic transcription.",
        "pbyh_caveat": "HeOCR literature MEASURED v1.0 is a fine-tune of Rivok Tesseract Full. It was picked on a development set under a rule registered before training, and scored on this set once. Other Project Ben-Yehuda text is public and may be in any reader’s training data, ours included. The other readers’ training data is unknown.",
        "pointed": "Pointed literature",
        "pointed_title": "PBY-H v0.1 pointed results",
        "pointed_intro": "Pages from public-domain pointed Hebrew works (poetry) in Project Ben-Yehuda, imaged from Internet Archive scans of two printed editions. The reference is Project Ben-Yehuda’s typed text, with the vowel points as typed there.",
        "pointed_primary": "The primary metric is page character error rate (CER) with vowel points kept.",
        "pointed_editions": "These results come from two printed editions, with 21 of the 24 pages from one (Katzenelson, Warsaw 1910), so they may not carry over to other pointed editions.",
        "pointed_paired": "Differences are tested with a paired bootstrap by work (8 works).",
        "pointed_higher": "Mark recall is the only measure here where higher is better.",
        "pointed_caveat": "HeOCR pointed MEASURED v1.0 is a fine-tune of HeOCR P-hist MEASURED v1.1 and is slower (median 2.2 s per page, against 1.4 s). None of the 8 works is in its fine-tuning data. It was picked on a development set under a rule registered before training, and scored on this set once.",
        "cer_letters": "CER, letters only", "mark_recall": "Mark recall", "best_high": "Highest",
        "not_run": "Not run",
        "earlier": "Earlier HeOCR models",
        "earlier_note": "Shown for reference. Highlights in the table above count only the readers shown there.",
        "not_run_reason": "Google Drive’s built-in OCR was not run: its API refused Hebrew as an OCR language.",
        "pbyh_paired": "Differences are tested with a paired bootstrap by work (12 works).",
        # C1 reference check (eval's corrected wording, 2026-11-29; counts in restricted-eval#2178).
        "c1_reference_note": "Some C1 reference words haven't been verified. On 26 of the 31 pages, an automated check couldn't confirm 6% of the words it tested (7% of those counted in the Filtered view) against the source PDFs' text. This doesn't show they're wrong.",
        "modern_notes": "HeOCR’s model is a fine-tune of Rivok Full. A CER above 100% means the reader inserted text that is not on the page. The other readers’ training data is unknown, and these pages may be on the public web.",
    },
    "he": {
        "lang": "he",
        "title": "מדדי ביצועים ישנים לפי מודל", "lede": "טבלאות ישנות לפי מודל: קובצי מודל קודמים של Tesseract, שנמדדו לפני heocr 0.4, על הגרסאות הראשונות של מערכי המבחן (למשל P-mod-open v0, לא v0.1). התוצאות הנוכחיות של המערכת, heocr 0.4.4 וכל מנוע אחר, נמצאות בעמוד מדדי הביצועים. השוואה בין מנועי OCR לעברית על מסמכים אמיתיים שנשמרו במיוחד לבדיקה (ולא שימשו לאימון).",
        "open": "קבוצות פתוחות שהוחזקו בצד", "open_text": "קבוצות פתוחות נועדו לאפשר הערכה עצמאית של מנועי זיהוי.",
        "closed": "קבוצות סגורות שהוחזקו בצד", "closed_text": "מערכי בדיקה סגורים עשויים לכלול מסמכים פרטיים. נפרסם גם את התוצאות שלהם, אך לא ניתן יהיה לשחזר את הבדיקה באופן עצמאי ומלא.",
        "modern": "דפוס מודרני ללא ניקוד",
        "historical": "דפוס היסטורי ללא ניקוד",
        "more_sets": "מערכי מבחן נוספים בהכנה",
        "in_progress": ("דפוס מודרני מנוקד", "דפוס היסטורי מנוקד", "כתב יד היסטורי", "כתב יד מודרני", "ציונים משוקללים"),
        "evaluation_view": "איזה טקסט נבדק",
        "capture": "סוג תמונה",
        "alternatives": "תוצאות לפי טקסט או סוג תמונה",
        "all_images": "הכול ({count})",
        "modern_views": (("filtered", "תצוגה מסוננת", ""), ("all", "כל השורות שנמדדו", "")),
        "historical_views": (("filtered", "תצוגה מסוננת", ""), ("all", "כל השורות שנמדדו", "")),
        "view_explain": "תצוגה מסוננת: כוללת בדיוק את אותן שורות בדיקה לכל המנועים, בניכוי שורות שידוע לנו שהופיעו בנתוני האימון (ובחלק מהמבחנים גם בלי שורות שלא אומתו או שכבר פורסמו בעבר). זה כמובן לא מבטיח שמנועים אחרים לא נחשפו לשאר הטקסט. כל השורות שנמדדו: כולל את כל השורות שניתן היה לבדוק במבחן, גם כאלה שיש להן חפיפה ידועה לנתוני האימון (שורות שלא ניתן למדוד הוסרו משתי התצוגות).",
        "modern_model_note": "לדפוס מודרני ללא ניקוד",
        "historical_model_note": "לדפוס היסטורי ללא ניקוד",
        "carriers": {"scanner": "סורק", "phone": "טלפון", "issuer-render": "תמונה דיגיטלית", "archive": "ארכיון", "issuer-scan": "סריקה של הגוף המפרסם"},
        "method": "לשיטת בניית המבחנים", "systems_back": "מדדי הביצועים הראשיים: heocr כמערכת", "preview": "תצוגה מקדימה של המבנה. נתוני ההערכה יתווספו לקראת הפרסום.",
        "open_result": "תוצאות P-mod-open v0", "dataset": "להורדת מערך המבחן", "doi": "ציטוט מערך הנתונים (Zenodo DOI)", "closed_missing": "אין כאן תוצאה שפורסמה",
        "scope_pending": "היקף מערך הנתונים הציבורי ייקבע לאחר בדיקת זכויות המקור. התוצאות מחושבות לפי הקבוצה הרשומה.",
        "published": "מערך הנתונים הציבורי כולל {public} מתוך {registered} העמודים שהוערכו. התוצאות מחושבות לפי הקבוצה הרשומה.",
        "numbers": "מספרים שלא זוהו",
        "summary_title": "תוצאות מאוחדות לפי מערך מבחן",
        "notes_count": "הערות ({count})",
        # Owner review: the Hebrew page drops the registered-verdict note and the pointer to the earlier hosted tables.
        "show_verdict": False,
        "summary_note_label": '<bdi>{name}</bdi> (במבחן <bdi dir="ltr">P-mod-open v0</bdi>)',
        "archive_line": None,
        "flag_tag": "בדיקה אבחונית מסומנת", "kept_vowels": "כולל ניקוד",
        "summary_line": "אחוז שגיאות התווים (CER) בכל מערך בדיקה — ככל שהמספר נמוך יותר, הביצועים טובים יותר. הפירוט המלא מופיע בטבלאות בהמשך.",
        "summary_heocr": "מודלי HeOCR",
        "modern_intro": "פרסומים רשמיים, הודעות משפטיות ומסמכים ציבוריים בדפוס עברי מודרני ללא ניקוד.",
        "phone_matched_note": "שני טלפונים שונים צילמו את אותם {pages} עמודים. התוצאות מחושבות יחד.",
        "modern_capture_design": "{matched} מהעמודים גם נסרקו וגם צולמו בשני טלפונים שונים, וכל גרסה של אותו עמוד נבדקה מול אותו טקסט מקור. שאר התמונות הגיעו מארכיונים או מקובצי PDF מקוריים.",
        "reading": "כל הנתונים מציגים אחוזי שגיאה — ככל שהמספר נמוך יותר, המנוע מדויק יותר.",
        "primary_cer": "המדד הראשי הוא שיעור שגיאות התווים בעמוד (CER).",
        "page_count": "{count:,} עמודים", "capture_count": "{count:,} תמונות",
        "reference_count": "{count:,} שורות ייחוס", "region_count": "{count:,} אזורים בתמונות",
        "capture_notes": {
            "pooled": "כל התמונות, מכל סוגי המקורות.",
            "scanner": "סריקות של אותם עמודים מודפסים שצולמו גם בשני הטלפונים.",
            "phone": "התוצאות מחושבות יחד לכל התמונות מהטלפונים.",
            "issuer-render": "תמונות שהופקו ישירות מקובצי PDF של הגופים המפרסמים.",
            "archive": "תמונות עמודים שמקורן בארכיונים.",
            "issuer-scan": "סריקות שסיפקו הגופים המפרסמים.",
        },
        "metric_help": {
            "cer": "אחוז התווים השגויים (ששונו, הושמטו או נוספו בטעות) מתוך סך התווים בטקסט המקורי.",
            "wer": "אחוז המילים השגויות (ששונו, הושמטו או נוספו בטעות) מתוך סך המילים בטקסט המקורי.",
            "numbers": "אחוז המספרים בטקסט המקורי שהמנוע לא זיהה בצורה מדויקת.",
            "cer_letters": "אחוז שגיאות התווים לאחר הסרת כל סימני הניקוד והטעמים (U+0591–U+05C7) מטקסט המקור ומפלט המנוע.",
            "cer_b": "התוצאה הקובעת (אחרי תיקון באגים במערכת הבדיקה שלנו): אחוז שגיאות התווים המצטבר על פני כל העמודים.",
            "cer_a": "תוצאות ההרצה הראשונה, לפני תיקון הבאגים במערכת הבדיקה. הנתון של Google Document AI מתייחס ל-94 העמודים שעבורם התקבל פלט.",
            "mark_recall": "אחוז סימני הניקוד והטעמים בטקסט המקורי שהמנוע זיהה ומיקם על האות הנכונה — כאן, ככל שהאחוז גבוה יותר, הביצועים טובים יותר.",
        },
        "closed_nav": "קבוצות סגורות",
        "historical_intro": "סריקות של דפוס עברי היסטורי ללא ניקוד מתוך נחלת הכלל. הבדיקה מתבצעת על אזורים נבחרים מתוך העמודים הסרוקים.",
        "historical_caveat": None,  # dropped from the Hebrew page (owner review)
        "descriptive": "תיאורי",
        "historical_numbers_note": "במערך P-hist-open v0.1 (C2) מופיעים 8 מספרים בלבד, ולכן לא מדדנו כאן דיוק בזיהוי מספרים.",
        "cloud_note": "התוצאות של Google חושבו בדיוק על אותן שורות מסוננות, להמחשה בלבד — המסקנות הרשמיות של המבחן כבר נקבעו לפני ההשוואה הזו.",
        "primary": "ראשי",
        "best": "שיעור השגיאות הנמוך ביותר",
        "reader": "מנוע זיהוי", "cer": "CER", "wer": "שגיאות מילים",
        "pbyh": "ספרות בדפוס מודרני ללא ניקוד",
        "pbyh_title": "תוצאות PBY-H v0",
        "pbyh_v0_history": "גרסה קודמת: PBY-H v0",
        "pbyh_v0_note": "תוצאות PBY-H v0 כוללות סימני ניקוד וטעמים (בטקסט המקור ובפלט), ולכן אי אפשר להשוות אותן ישירות לגרסה v1 שבה הסימנים האלה הוסרו.",
        "pbyh_v1_title": "תוצאות PBY-H v1",
        "pbyh_v1_intro": "עמודים מיצירות ספרות עבריות (ללא ניקוד) מפרויקט בן-יהודה, שמקורם בסריקות של המהדורות המקוריות ב-Internet Archive וב-Wikimedia Commons. לפני חישוב הציונים הוסרו סימני ניקוד וטעמים הן מטקסט המקור והן מפלט המנועים. כל התוצאות נמדדו על מערך בדיקה סגור.",
        "book_count": "{count:,} ספרים מודפסים",
        "cer_b": "CER, מתוקן (B)", "cer_a": "CER, ההרצה הראשונה (A)",
        "cell_more": "רווחי סמך 95%", "cell_detail": "פרטים", "interval_work": "רווח סמך 95% לפי יצירה: ", "interval_book": "לפי ספר מודפס: ", "on_pages": "על {count} עמודים",
        "pbyh_v1_runs": None,  # dropped from the Hebrew page (owner review)
        "pbyh_v1_intervals": "רווחי הסמך הם ברמת ביטחון של 95%, וחושבו בשתי דרכים: לפי יצירות (28 יצירות — המבחן שהוגדר מראש) ובנפרד לפי ספרים (12 ספרים — בדיקה שמרנית יותר). שיעור השגיאות (CER) מחושב במצטבר לפי עמוד, לאחר הסרת סימני ניקוד וטעמים משני הצדדים.",
        "pbyh_v1_notes_title": "יש לקרוא זאת יחד עם הנתונים",
        "pbyh_v1_notes": (
            "גרסה B היא הקובעת, אך חשוב לציין שהקריטריון לסינון תקלות תשתית נוסח בדיעבד (לאחר צפייה בתוצאות A), כך שהבדיקה אינה \"עיוורת\" לחלוטין.",
            "עמוד אחד בלבד מכריע את העמידה ברף המובהקות של המבחן (יתרון מובהק סטטיסטית על פני Tesseract best ועל פני Google): אם מסירים את העמוד הזה מהחישוב לכל המנועים, אף גרסה של HeOCR לא חוצה את הרף.",
            "רווחי הסמך לפי ספרים (12 ספרים) רחבים יותר מאלה שלפי יצירות (28 יצירות), ובחישוב לפי ספרים הרף הסטטיסטי לא מתקיים.",
            "הציון של Google מושפע מאוד מסדר הקריאה בעמודים בעלי שני טורים. בארבעת העמודים של יצירה דו-טורית אחת, מנועי Google זיהו 84%–94% מהמילים נכון, אך בכל זאת קיבלו CER של 62%–76% (בהרצה A) — כנראה מפני שסדר הטקסט שהוחזר שונה מסדר טקסט הייחוס. המסקנה הזו מבוססת על ספירת מילים אוטומטית ללא בדיקה ידנית של העמודים, כך שנתוני ה-CER שם אינם משקפים את דיוק זיהוי האותיות של Google.",
            "בדקנו ארבע גרסאות HeOCR, בלי תיקון לריבוי הבדיקות.",
        ),
        "pbyh_intro": "עמודים מיצירות ספרות עבריות (ללא ניקוד) בנחלת הכלל מתוך פרויקט בן-יהודה, שמקורם בסריקות של המהדורות המודפסות המקוריות.",
        "work_count": "{count:,} יצירות", "scored_lines": "{count:,} שורות שנבדקו",
        "pbyh_masked": "{masked:,} שורות שבהן התגלה הבדל בין המהדורה המודפסת לבין טקסט הייחוס הוצאו מהבדיקה עבור כל המנועים.",
        "pbyh_refs": "טקסט הייחוס הוא גרסת הקריאה של פרויקט בן-יהודה (לאחר הגהה של מתנדבים), ולא תעתיק מדויק תו-לתו של הדפוס המקורי.",
        "pbyh_caveat": None,  # dropped from the Hebrew page (owner review)
        "pointed": "ספרות בדפוס מנוקד",
        "pointed_title": "תוצאות PBY-H v0.1 מנוקד",
        "pointed_intro": "עמודי שירה מנוקדים בנחלת הכלל מפרויקט בן-יהודה, שנסרקו משתי מהדורות מודפסות ב-Internet Archive. טקסט הייחוס הוא הטקסט המוקלד מהפרויקט, כולל הניקוד המקורי שלו.",
        "pointed_primary": "המדד העיקרי כאן הוא אחוז שגיאות התווים (CER) לעמוד, כולל סימני ניקוד.",
        "pointed_editions": "המדידה מתבססת על שתי מהדורות בלבד, כש-21 מתוך 24 העמודים לקוחים מאותו ספר (כצנלסון, ורשה 1910) — כך שהתוצאות לא בהכרח מייצגות דפוס מנוקד אחר.",
        "pointed_paired": "ההבדלים נבדקו בשיטת Bootstrap מזווגת ברמת היצירה (על פני 8 יצירות).",
        "pointed_higher": "בניגוד לשאר הטבלה, ב\"זיהוי סימני ניקוד\" אחוז גבוה יותר מעיד על ביצועים טובים יותר.",
        "pointed_caveat": "HeOCR pointed MEASURED v1.0 אומן (fine-tuning) על בסיס HeOCR P-hist MEASURED v1.1 והוא מעט איטי ממנו (זמן עיבוד חציוני של 2.2 שניות לעמוד, לעומת 1.4 שניות). אף אחת משמונה היצירות במבחן לא הופיעה בנתוני האימון שלו. המודל נבחר לפי ביצועיו במערך הפיתוח על סמך קריטריון שנקבע מראש, ונמדד כאן פעם אחת בלבד.",
        "cer_letters": "CER ללא ניקוד", "mark_recall": "זיהוי סימני ניקוד", "best_high": "השיעור הגבוה ביותר",
        "not_run": "לא נבדק",
        "earlier": "מודלים קודמים של HeOCR",
        "earlier_note": "מוצג לעיון בלבד. ההדגשות בטבלה הראשית מתייחסות רק למנועים שמופיעים בה.",
        "not_run_reason": None,  # dropped from the Hebrew page (owner review)
        "pbyh_paired": "ההבדלים נבדקו בשיטת Bootstrap מזווגת ברמת היצירה (על פני 12 יצירות).",
        # C1 reference check (eval's corrected wording, 2026-11-29; counts in restricted-eval#2178).
        "c1_reference_note": "חלק מהמילים בטקסט הייחוס של C1 לא עברו אימות אוטומטי: ב-26 מתוך 31 העמודים, ההשוואה מול קובצי ה-PDF המקוריים לא הצליחה לאשר 6% מהמילים (7% בתצוגה המסוננת). חשוב להדגיש שזה לא אומר שהמילים האלה שגויות.",
        "modern_notes": "המודל של HeOCR הוא גרסה מאומנת (fine-tuning) על בסיס Rivok Full. שיעור שגיאות תווים של מעל 100% אומר שהמנוע \"המציא\" והוסיף טקסט שלא קיים בכלל בעמוד. אין לנו מידע על נתוני האימון של שאר המנועים, וייתכן שחלק מהעמודים האלה זמינים ברשת.",
    },
}


def numbers(value):
    return f'<bdi dir="ltr">{value}</bdi>'


def percentage(value):
    return numbers(f"{Decimal(value.numerator) * 100 / value.denominator:.2f}%")


def error_rate(edits, denominator):
    if denominator == 0:
        return None, ""
    return Fraction(edits, denominator), numbers(f"{edits:,} / {denominator:,}")


# Each table shows its set's registered HeOCR candidate (lead and eval, 2026-11-29). Picking the row by held-out
# score would select on the test set, so the role is fixed here and a missing row fails the build.
# One name for Gemini wherever it appears on this page: eval's label, with its flag.
GEMINI_ID = "gemini-3-8-flash"
GEMINI_VERSION = "Gemini 3.8 Flash"
GEMINI_NAME = "Gemini 3.8 Flash (Vertex), flagged diagnostic"
HEOCR_ROLE = {
    "p-mod-open": "heocr-modern-capture-1k",
    "p-hist-open": "heocr-p-hist-v1-1",
    "pby-h-open": "heocr-literature-measured-v1-0",
    "pby-h-v0": "heocr-p-hist-a-full-35k",
    "pby-h-pointed": "heocr-arm-c-pointed-60k",
}
# How each test set's Google rows were produced (lead and eval, 2026-11-29: what is needed to replicate the run).
# Each entry is read from THAT set's own run record; they are kept apart even where they agree. All paths are in
# HeOCR/heocr-restricted-eval. Google's project and processor ids are in those records and are never published.
GOOGLE_VISION_REST = {"feature": "DOCUMENT_TEXT_DETECTION", "model": "builtin/stable",
                      "transport": "REST (images:annotate)", "hint": None}
GOOGLE_VISION_GRPC = {"feature": "DOCUMENT_TEXT_DETECTION", "model": "builtin/stable",
                      "transport": "gRPC (Vision v1)", "hint": "he"}
GOOGLE_RUNS = {
    # P-mod-open v0 (C1, #2015): records/c1_unified_2015_assembly_2026-11-29, hosted_lanes.py 49dec2bd (the request
    # bodies) and hosted-plan.json 1849b9b9 (endpoints), both pinned by records/c1_unified_2015_final_go_2026-11-29.
    "c1": {"vision": GOOGLE_VISION_REST,
           "docai": {"version": "pretrained-ocr-v2.1-2024-08-07", "imageless": True, "hint_checked": True}},
    # P-hist-open v0.1 (C2): records/c2_v01_google_comparators_2026-11-27/execution-readback.json.
    "c2": {"vision": GOOGLE_VISION_GRPC,
           "docai": {"version": "pretrained-ocr-v2.1-2024-08-07", "imageless": False, "hint_checked": False}},
    # PBY-H v1: records/pby_h_v1_assembly_2026-11-28/assembly/lane-plan.json. Version B's Document AI re-run was
    # identical (records/pby_h_v1_a7_docai_rerun_2026-11-28, request_identical_to_original).
    "pbyh_v1": {"vision": GOOGLE_VISION_GRPC,
                "docai": {"version": "pretrained-ocr-v2.1-2024-08-07", "imageless": True, "hint_checked": False}},
    # PBY-H v0 (#1880): the run's lane plan, sha256 6f01d559, sealed by
    # records/pby_h_v0_1880_score_2026-11-27/score-receipt.json (the plan itself is in the runner's private files).
    "pbyh_v0": {"vision": GOOGLE_VISION_GRPC,
                "docai": {"version": "pretrained-ocr-v2.1-2024-08-07", "imageless": True, "hint_checked": False}},
    # PBY-H v0.1 pointed (#1898): its lane plan, sha256 2af289de, sealed by
    # records/pby_h_v01_1898_score_2026-11-27/score-receipt.json (private, as above).
    "pointed": {"vision": GOOGLE_VISION_GRPC,
                "docai": {"version": "pretrained-ocr-v2.1-2024-08-07", "imageless": True, "hint_checked": False}},
}
GOOGLE_PRODUCT = {"google-vision": "vision", "google-docai": "docai", "google-docai-ocr": "docai"}
# The unified table's three component sets, as scorer's file names them.
UNIFIED_RUN_SETS = (("P-mod-open v0", "c1"), ("P-hist-open v0.1", "c2"), ("PBY-H v1", "pbyh_v1"))
GOOGLE_TEXT = {
    "en": {"vision": "Run settings: Cloud Vision {feature}, model {model}; {transport}; {hint}.",
           "docai": "Run settings: Document AI OCR, processor version {version}; REST; field mask {mask}{extra}; {hint}.",
           "imageless": "; imageless mode; human review skipped",
           "hint": "language hint {hint}", "no_hint": "no language hint",
           "unnamed_hint": "the run record names no language hint"},
    "he": {"vision": "הגדרות ההרצה: Cloud Vision, תכונה {feature}, מודל {model}; {transport}; {hint}.",
           "docai": "הגדרות ההרצה: Document AI OCR, גרסת מעבד {version}; REST; מסכת שדות {mask}{extra}; {hint}.",
           "imageless": "; מצב imageless; בלי בדיקה אנושית",
           "hint": "עם רמז לשפה {hint}", "no_hint": "בלי רמז לשפה",
           "unnamed_hint": "ברשומת ההרצה לא מצוין רמז לשפה"},
}


def google_run(lang, set_key, product, *, markup=True):
    """One set's replication line for a Google row. With ``markup``, the technical names are set left to right."""
    spec, text = GOOGLE_RUNS[set_key][product], GOOGLE_TEXT[lang]
    token = (lambda v: f'<bdi dir="ltr">{e(v)}</bdi>') if markup else (lambda v: v)
    if product == "vision":
        hint = text["hint"].format(hint=token(spec["hint"])) if spec["hint"] else text["no_hint"]
        return text["vision"].format(feature=token(spec["feature"]), model=token(spec["model"]),
                                     transport=token(spec["transport"]), hint=hint)
    return text["docai"].format(version=token(spec["version"]), mask=token("text,pages.pageNumber"),
                                extra=text["imageless"] if spec["imageless"] else "",
                                hint=text["no_hint" if spec["hint_checked"] else "unnamed_hint"])


# Hosted readers on the C1 table. Each must carry a note before it can be shown.
C1_HOSTED = ("claude-haiku-5-5", "gemini-3-8-flash", "google-vision", "google-docai")


def registered(rows, table, key="id"):
    """The one row of ``table``'s registered HeOCR candidate."""
    found = [row for row in rows if row[key] == HEOCR_ROLE[table]]
    if len(found) != 1:
        raise ValueError(f"{table}: expected one registered HeOCR row, {HEOCR_ROLE[table]}")
    return found[0]


# Notes stay out of the reading flow (owner, 2026-11-29): each is collapsed, and every one still renders wherever
# its row appears (eval). A row with a note carries a small number that links into its table's notes.
def notes_details(summary, content, kind):
    return (f'<details class="benchmark-notes benchmark-notes-{kind}"><summary>{e(summary)}</summary>'
            f'<div class="benchmark-notes-body">{content}</div></details>')


def note_mark(table_id, number, text):
    """The number beside a row. ``text`` is the note in the page's language, shown on hover."""
    ref = f"{table_id}-note-{number}"
    return (f'<sup class="benchmark-note-mark"><a href="#{ref}" title="{e(text)}" '
            f'aria-describedby="{ref}">{number}</a></sup>')


def table_notes(t, table_id, row_notes, general=(), caveats=()):
    """The one notes box under a table (lead, 2026-11-29): row notes, then table-wide notes, then the set's caveats.
    ``row_notes``: rendered content per marked row, in mark order. ``caveats``: (markup, notes it holds)."""
    count = len(row_notes) + len(general) + sum(n for _, n in caveats)
    if not count:
        return ""
    numbered = "".join(f'<li id="{table_id}-note-{number}" class="note">{content}</li>'
                       for number, content in enumerate(row_notes, 1))
    plain = "".join(f'<li class="note">{content}</li>' for content in general)
    content = ((f"<ol>{numbered}</ol>" if numbered else "") + (f"<ul>{plain}</ul>" if plain else "")
               + "".join(markup for markup, _ in caveats))
    return notes_details(t["notes_count"].format(count=count), content, "table")


def caveat(text, *, css="note", identifier=None):
    attr = f' id="{identifier}"' if identifier else ""
    return f'<p class="{css}"{attr}>{e(text)}</p>', 1


def archive_link(lang):
    """The pointer to the frozen snapshot of the earlier hosted tables; "" where the page's language drops it."""
    if T[lang]["archive_line"] is None:
        return ""
    before, label, after = T[lang]["archive_line"]
    return f'{e(before)}{link(ARCHIVE_PAGE, label)}{e(after)}'


# Eval, 2026-11-29 (binding): wherever a table highlights or orders readers, this stays visible. A table that
# prints per-reader intervals shows the first sentence only: "No per-reader interval is registered" isn't true there.
class PartialScope(str):
    """A score on a different page set than its column: its scope stays visible on the score's line (eval)."""


class Expandable(str):
    """Cell detail shown only on request: a small grey icon on the score's line opens it in the same cell."""


RANKING_NOTE = "A table in the order of a figure isn't a ranking claim. No per-reader interval is registered."
# The registered-verdict note stays collapsed, with a mark on HeOCR's modern row.
VERDICT_START = "The registered verdict for HeOCR's modern model (#1916"


def ranking_line(lang, claim):
    if claim is None:
        return ""
    text = page_text(lang, RANKING_NOTE, C1_HE)
    if claim == "first":
        text = text.split(". ", 1)[0] + "."
    return f'<p class="benchmark-claim">{e(text)}</p>'


def split_table_notes(row_notes):
    """The C1 file's table-wide notes: the registered-verdict note, and those that stay in the table's notes. The
    ranking sentence is shown as its own visible line. A changed or missing sentence fails the build."""
    notes = list(row_notes["table"])
    verdict = [note for note in notes if note.startswith(VERDICT_START)]
    if len(verdict) != 1 or notes.count(RANKING_NOTE) != 1:
        raise ValueError("C1 table notes: expected one ranking sentence and one registered-verdict note")
    return verdict[0], [note for note in notes if note not in (verdict[0], RANKING_NOTE)]


def note_paragraphs(notes):
    return "".join(f'<p class="note">{e(note)}</p>' for note in notes)


def result_table(t, table_id, caption, columns, rows, *, highlight=True, general_notes=(), claim="full",
                 view_caption=None, caveats=()):
    # Use exact ratios so display rounding cannot change the order or winners.
    def order(row):
        value = row["cells"][0][0]
        return value is None, value, row["name"].casefold()

    def extreme(column, candidates):
        pick = max if column in HIGHER_BETTER else min
        i = columns.index(column)
        return pick((row["cells"][i][0] for row in candidates if row["cells"][i][0] is not None), default=None)

    # A flagged diagnostic row is never highlighted and doesn't count when finding a column's lowest figure: it
    # neither takes a mark nor withholds one (lead, 2026-11-29). The legend says so.
    counted = [row for row in rows if not row.get("flagged")]
    best = [extreme(column, counted) if highlight else None for column in columns]
    open_rows = [row for row in counted if reader_access.classify(row["name"]) == "open"]
    best_open = [extreme(column, open_rows) if highlight else None for column in columns]
    headers = []
    for i, column in enumerate(columns):
        definition = e(t["metric_help"][column])
        label = t[column]
        # Owner 2026-11-29: a blue star on the label's line marks the primary measure (no extra line).
        primary = (f'<span class="benchmark-primary" title="{e(t["primary"])}">✦'
                   f'<span class="benchmark-sr-only"> ({e(t["primary"])})</span></span>') if i == 0 else ""
        headers.append(
            f'<th scope="col"><details class="benchmark-metric-help" name="{table_id}-metrics">'
            f'<summary title="{definition}">{e(label)}{primary}'
            '<span class="benchmark-help-icon" aria-hidden="true">?</span></summary>'
            f'<span class="benchmark-tooltip">{definition}</span></details></th>'
        )
    body = []
    row_notes = []
    for row in sorted(rows, key=order):
        ours = row.get("ours", False)
        marker = row.get("note")
        label = f'<bdi>{e(row["name"])}</bdi>'
        if row.get("model_url"):
            label = f'<a href="{e(row["model_url"])}">{label}</a>'
        if row.get("detail") or row.get("run"):
            parts, spoken = [], []
            if row.get("detail"):
                text = page_text(t["lang"], row["detail"], C1_HE)
                parts.append(e(text))
                spoken.append(text)
            if row.get("run"):
                parts.append(google_run(t["lang"], *row["run"]))
                spoken.append(google_run(t["lang"], *row["run"], markup=False))
            row_notes.append(f'<bdi>{e(row["name"])}</bdi>: ' + "<br>".join(parts))
            label += note_mark(table_id, len(row_notes), " ".join(spoken))
        label += reader_access.badge(row["name"], t["lang"])
        is_open = reader_access.classify(row["name"]) == "open"
        if marker:
            label += f'<small class="benchmark-reader-note">{e(marker)}</small>'
        cells = []
        for column, (value, fraction), lowest, lowest_open in zip(columns, row["cells"], best, best_open, strict=True):
            if value is None:
                cells.append('<td class="num">—</td>')
                continue
            score = percentage(value)
            high = column in HIGHER_BETTER
            if row.get("flagged"):
                pass
            elif value == lowest:
                score = (f'<span class="benchmark-best">{score}'
                         f'<span class="benchmark-sr-only"> ({e(t["best_high" if high else "best"])})</span></span>')
            elif is_open and value == lowest_open:
                open_label = (reader_access.BEST_OPEN_HIGH if high else reader_access.BEST_OPEN)[t["lang"]]
                score = (f'<span class="benchmark-best-open">{score}<span class="benchmark-sr-only"> '
                         f'({e(open_label)})</span></span>')
            # Owner 2026-11-29: every secondary line in a score cell sits behind a small grey icon on the score's line.
            if isinstance(fraction, PartialScope):
                # Different page set than the column: shown inline, on the score's line (eval, 2026-11-29).
                small = f'<small class="cell-scope">{fraction}</small>'
            elif fraction:
                more = t["cell_more"] if isinstance(fraction, Expandable) else t["cell_detail"]
                small = (f'<details class="cell-more"><summary title="{e(more)}" aria-label="{e(more)}">'
                         f'</summary><small class="benchmark-fraction">{fraction.removeprefix("<br>")}</small></details>')
            else:
                small = ""
            if row.get("flagged") or row["name"] == GEMINI_NAME:
                small += f'<small class="benchmark-flag-tag">{e(t["flag_tag"])}</small>'
            cells.append(f'<td class="num"><strong class="benchmark-score">{score}</strong>{small}</td>')
        row_class = ' class="ours"' if ours else ""
        body.append(f'<tr{row_class}><th scope="row">{label}</th>{"".join(cells)}</tr>')
    # What the figures are. A view's name is also on its pill; without the script the caption is the only label.
    heading = ""
    if view_caption:
        heading += f'<p class="benchmark-table-caption benchmark-view-caption">{e(view_caption)}</p>'
    return (
        f'<div id="{table_id}" class="benchmark-table{" benchmark-table-wide" if len(columns) > 3 else ""}">'
        f'{heading}<div class="tablewrap"><table><caption class="benchmark-sr-only">{e(caption)}</caption>'
        f'<thead><tr><th scope="col">{e(t["reader"])}</th>{"".join(headers)}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div>'
        f'{ranking_line(t["lang"], claim)}{table_notes(t, table_id, row_notes, general_notes, caveats)}</div>\n'
    )


def heocr_table(t, table_id, caption, columns, rows, role, *, claim="full", caveats=()):
    """A score table that shows one HeOCR row (owner, 2026-11-28): the set's registered candidate (HEOCR_ROLE,
    2026-11-29), never the row with the lowest held-out error.

    The other HeOCR rows go to a collapsed "Earlier HeOCR models" block under the table, without highlights. The
    table's column marks are computed over the rows it shows."""
    chosen = registered([row for row in rows if row.get("heocr")], role)
    shown = [row for row in rows if not row.get("heocr") or row is chosen]
    earlier = [{**row, "ours": False} for row in rows if row.get("heocr") and row is not chosen]
    out = result_table(t, table_id, caption, columns, shown, claim=claim, caveats=caveats)
    if earlier:
        out += disclosure(t["earlier"], f'<p class="note">{e(t["earlier_note"])}</p>'
                          + result_table(t, f"{table_id}-earlier", t["earlier"], columns, earlier, highlight=False,
                                         claim=claim),
                          identifier=f"{table_id}-earlier-models")
    return out


def link(target, label):
    return f'<a href="{e(target)}">{e(label)}</a>'


def disclosure(summary, content, *, identifier=None, group=None):
    attr = f' id="{identifier}"' if identifier else ""
    if group:
        attr += f' name="{group}"'
    return (f'<details class="method benchmark-details"{attr}><summary>{e(summary)}</summary>'
            f'<div class="benchmark-details-body">{content}</div></details>\n')


def radio_group(panel_id, dimension, legend, options, note=""):
    items = []
    for i, (key, label, _) in enumerate(options):
        checked = " checked" if i == 0 else ""
        items.append(
            f'<label><input type="radio" name="{panel_id}-{dimension}" '
            f'data-score-{dimension} value="{key}"{checked}><span>{e(label)}</span></label>'
        )
    # The explanation opens from a small toggle beside the pills; its accessible name is the group's own label.
    note = (f'<details class="benchmark-info"><summary aria-label="{e(legend)}" title="{e(legend)}">'
            f'<span aria-hidden="true">ⓘ</span></summary><span class="benchmark-options-note">{e(note)}</span>'
            '</details>') if note else ""
    return (f'<fieldset class="benchmark-options"><legend>{e(legend)}</legend>'
            f'<div class="benchmark-pills">{"".join(items)}</div>{note}</fieldset>')


def score_panel(t, panel_id, views, captures, tables, *, view_label, alternatives):
    """Render the default and native disclosures from the same score tables."""
    first_view = views[0][0]
    first_capture = captures[0][0]
    explain = t["view_explain"] if any(key == "filtered" for key, *_ in views) else ""
    controls = [radio_group(panel_id, "view", view_label, views, explain)]
    if len(captures) > 1:
        controls.append(radio_group(panel_id, "capture", t["capture"], captures))
    fallback = []
    for view, title, note in views:
        options = []
        for capture, capture_label, capture_note in captures:
            if (view, capture) == (first_view, first_capture):
                continue
            table = tables[view, capture]
            if len(captures) > 1:
                explanation = f'<p class="note">{e(capture_note)}</p>'
                table = disclosure(capture_label, explanation + table, group=f"{panel_id}-{view}-captures")
            options.append(table)
        if options and len(captures) > 1:
            explanation = f'<p class="note">{e(note)}</p>' if note else ""
            fallback.append(disclosure(title, explanation + "".join(options), identifier=f"{panel_id}-{view}"))
        elif options:
            explanation = f'<p class="note">{e(note)}</p>' if note else ""
            fallback.append(explanation + "".join(options))
    return "".join([
        f'<div class="benchmark-selector" data-score-panel="{panel_id}">',
        f'<div class="benchmark-controls" data-score-controls hidden>{"".join(controls)}</div>',
        '<p class="benchmark-sr-only" role="status" data-score-status></p>',
        f'<div data-score-active>{tables[first_view, first_capture]}</div>',
        disclosure(alternatives, (f'<p class="note">{e(explain)}</p>' if explain else "") + "".join(fallback),
                   identifier=f"{panel_id}-alternatives"),
        '</div>\n',
    ])


def text_score_cells(row):
    return [
        error_rate(row["edits"], row["chars"]),
        error_rate(row["word_edits"], row["words"]),
    ]


def modern_rows(t, group, notes, verdict=None):
    rows = []
    for row in group["readers"]:
        reader = row["reader_id"]
        ours = reader == HEOCR_ROLE["p-mod-open"]
        if reader.startswith("heocr-") and not ours:
            continue
        cells = [*text_score_cells(row), error_rate(row["missed_numbers"], row["ref_numbers"])]
        # Google's readers keep the names the other tables use; the flagged label stays as the file has it.
        result = {"name": CANON.get(reader, row["reader"]), "cells": cells}
        note = notes.get(reader)
        if reader in C1_HOSTED and note is None:
            raise ValueError(f"No required row note for {reader}")
        if note is not None:
            result["detail"] = note["note"]
            result["flagged"] = bool(note.get("flagged_diagnostic"))
        if reader in GOOGLE_PRODUCT:
            result["run"] = ("c1", GOOGLE_PRODUCT[reader])
        if ours:
            result.update(name="HeOCR modern MEASURED v1.0", model_url=MODERN_MODEL, ours=True,
                          note=t["modern_model_note"])
            if verdict and t["show_verdict"]:
                result["detail"] = verdict
        rows.append(result)
    registered(group["readers"], "p-mod-open", "reader_id")
    return rows


def benchmark_metadata(t, counts, links=()):
    metadata = [e(t[label].format(count=count)) for label, count in counts]
    return f'<p class="benchmark-meta">{" · ".join([*metadata, *links])}</p>'


def pool_phone_captures(groups):
    streams = (groups["phone-a"], groups["phone-b"])
    fields = ("edits", "chars", "word_edits", "words", "missed_numbers", "ref_numbers")
    readers = {}
    for stream in streams:
        for row in stream["readers"]:
            total = readers.setdefault(row["reader_id"], {
                "reader_id": row["reader_id"], "reader": row["reader"], **dict.fromkeys(fields, 0),
            })
            for field in fields:
                total[field] += row[field]
    return {"carriers": sum(stream["carriers"] for stream in streams), "readers": list(readers.values())}


def open_results(t, data, public_pages, api_rows, row_notes=None):
    counts = [("page_count", data["pages"]), ("capture_count", data["carriers"])]
    if "reference_lines" in data:
        counts.append(("reference_count", data["reference_lines"]))
    links = []
    if public_pages is not None:
        links = [link(DATASET, t["dataset"]), link(benchmark_release_data.PMOD_OPEN_V0_DOI_URL, t["doi"])]
    intro = t["modern_intro"]
    if "matched_pages" in data:
        intro += " " + t["modern_capture_design"].format(matched=data["matched_pages"])
    # The reference-check note is in every view's notes box; the script points the mark at the box on screen.
    reference_id = f'p-mod-open-{t["modern_views"][0][0]}-pooled-reference-note'
    marker = (f'<sup class="benchmark-note-mark"><a href="#{reference_id}" title="{e(t["c1_reference_note"])}" '
              f'aria-describedby="{reference_id}" data-note-panel="p-mod-open">†</a></sup>')
    out = [
        f'<article class="benchmark-result" id="p-mod-open"><h3><bdi>{e(t["open_result"])}</bdi>{marker}</h3>',
        benchmark_metadata(t, counts, links),
        note_paragraphs([t["primary_cer"]]),
    ]
    about = [caveat(intro, css="benchmark-intro")]
    if public_pages is None:
        about.append(caveat(t["scope_pending"]))
    elif public_pages != data["pages"]:
        note = t["published"].format(public=public_pages, registered=data["pages"])
        about.append(caveat(note))

    views = {view: {**groups, "phone": pool_phone_captures(groups)}
             for view, groups in data["views"].items()}
    capture_notes = t["capture_notes"].copy()
    if "matched_pages" in data:
        capture_notes["phone"] = t["phone_matched_note"].format(pages=data["matched_pages"])
    captures = [("pooled", t["all_images"].format(count=data["carriers"]), capture_notes["pooled"])]
    for key, label in t["carriers"].items():
        count = views["all"][key]["carriers"]
        if count:
            captures.append((key, f"{label} ({count})", capture_notes[key]))
    # No verdict boxes on this page (owner, 2026-11-28): the tables and their highlights speak for themselves.
    notes = (row_notes or {}).get("rows", {})
    verdict, kept = split_table_notes(row_notes) if row_notes else (None, [])
    general = [e(page_text(t["lang"], note, C1_HE)) for note in kept]
    columns = ("cer", "wer", "numbers")
    panel_id = "p-mod-open"
    # The earlier hosted tables are gone from the page; one line points to where they are kept.
    archived = [(f'<p class="note">{archive_link(t["lang"])}</p>', 1)] if api_rows and archive_link(t["lang"]) else []

    def set_caveats(table_id, capture_note):
        return [*about, caveat(capture_note),
                caveat(t["c1_reference_note"], identifier=f"{table_id}-reference-note"),
                caveat(benchmark_release_data.C1_ORDER_NOTE[t["lang"]]),
                caveat(t["modern_notes"]), *archived]

    tables = {
        (view, capture): result_table(t, f"{panel_id}-{view}-{capture}", f"{view_label} · {title}", columns,
                                      modern_rows(t, views[view][capture], notes, verdict),
                                      general_notes=general, view_caption=view_label,
                                      caveats=set_caveats(f"{panel_id}-{view}-{capture}", capture_note))
        for view, view_label, _ in t["modern_views"]
        for capture, title, capture_note in captures
    }
    out.append(score_panel(t, panel_id, t["modern_views"], captures, tables,
                           view_label=t["evaluation_view"], alternatives=t["alternatives"]))
    out.append("</article>\n")
    return "".join(out)


def historical_results(t, data):
    views = [
        (view, label, note.format(eligible=data["eligible_lines"], filtered=data["filtered_lines"],
                                 total=data["reference_lines"]))
        for view, label, note in t["historical_views"]
    ]
    panel_id = "p-hist-open-scores"
    columns = ("cer", "wer")
    tables = {}
    for view, label, _ in views:
        rows = []
        for row in data["readers"]:
            ours = row["id"].startswith("heocr-")
            note = t["historical_model_note"] if ours else t["descriptive"] if row["descriptive"] else None
            model_url = HISTORICAL_MODEL if row["id"] == "heocr-p-hist-v1-1" else None
            rows.append({"name": MODEL_NAMES.get(row["id"], row["name"]), "ours": ours, "model_url": model_url,
                         "note": note, "cells": text_score_cells(row[view]),
                         "run": ("c2", GOOGLE_PRODUCT[row["id"]]) if row["id"] in GOOGLE_PRODUCT else None})
        tables[view, "pooled"] = result_table(
            t, f"{panel_id}-{view}-pooled", label, columns, rows, view_caption=label,
            caveats=[caveat(t["historical_intro"], css="benchmark-intro"),
                     *([caveat(note)] if note and note != label else []),
                     caveat(t["historical_numbers_note"]), caveat(t["cloud_note"]),
                     *([caveat(t["historical_caveat"])] if t["historical_caveat"] else [])])

    return "".join([
        f'<article class="benchmark-result" id="p-hist-open"><h3><bdi>{e(data["dataset"])}</bdi></h3>',
        benchmark_metadata(t, [("page_count", data["leaves"]), ("region_count", data["regions"]),
                               ("reference_count", data["reference_lines"])]),
        note_paragraphs([t["primary_cer"]]),
        score_panel(t, panel_id, views, (("pooled", "", ""),), tables, view_label=t["evaluation_view"],
                    alternatives=views[1][1]),
        "</article>\n",
    ])


def pbyh_v1_results(t, data):
    panel_id = "pby-h-open-scores"
    columns = ("cer_b", "cer_a")
    rows = []
    for row in data["readers"]:
        if row["status"] == "not_run":
            rows.append({"name": row["label"], "note": t["not_run"], "cells": [(None, "")] * len(columns)})
            continue
        name, url = PBYH_V1_NAMES.get(row["id"], (row["label"], None))
        low_w, high_w = row["ci_work"]
        low_b, high_b = row["ci_book"]
        interval = Expandable(f'{e(t["interval_work"])}{numbers(f"{low_w}–{high_w}")}<br>'
                              f'{e(t["interval_book"])}{numbers(f"{low_b}–{high_b}")}')
        first = PartialScope(e(t["on_pages"].format(count=row["a_pages"]))) if row["a_pages"] else ""
        rows.append({"id": row["id"], "name": name, "ours": row["id"] == HEOCR_ROLE["pby-h-open"], "model_url": url,
                     "heocr": row["heocr"],
                     "run": ("pbyh_v1", GOOGLE_PRODUCT[row["id"]]) if row["id"] in GOOGLE_PRODUCT else None,
                     "cells": [(Fraction(row["cer_b"]) / 100, interval), (Fraction(row["cer_a"]) / 100, first)]})
    notes = [t["pbyh_v1_runs"], t["pbyh_v1_intervals"], t["pbyh_masked"].format(masked=data["masked_lines"]),
             t["pbyh_refs"]]
    if any(row["status"] == "not_run" for row in data["readers"]):
        notes.append(t["not_run_reason"])
    notes = [note for note in notes if note]  # the Hebrew page drops some notes (owner review)
    footnotes = "".join(f"<li>{e(note)}</li>" for note in t["pbyh_v1_notes"])
    box = (f'<div class="note benchmark-footnotes"><p><strong>{e(t["pbyh_v1_notes_title"])}</strong></p>'
           f'<ol>{footnotes}</ol></div>', len(t["pbyh_v1_notes"]))
    table = heocr_table(t, f"{panel_id}-pooled", t["pbyh_v1_title"], columns, rows, "pby-h-open", claim="first",
                        caveats=[caveat(t["pbyh_v1_intro"], css="benchmark-intro"), *map(caveat, notes), box])
    return "".join([
        f'<article class="benchmark-result" id="pby-h-open"><h3><bdi>{e(t["pbyh_v1_title"])}</bdi></h3>',
        benchmark_metadata(t, [("page_count", data["pages"]), ("work_count", data["works"]),
                               ("book_count", data["books"]),
                               ("scored_lines", data["lines"] - data["masked_lines"])]),
        note_paragraphs([t["primary_cer"]]),
        table,
        "</article>\n",
    ])


def pbyh_results(t, data):
    """PBY-H v0, kept as history under the v1 results."""
    panel_id = "pby-h-v0-scores"
    rows = []
    for row in data["readers"]:
        if row["status"] == "not_run":
            rows.append({"id": row["id"], "name": row["label"], "note": t["not_run"], "cells": [(None, ""), (None, "")]})
            continue
        candidate = row["id"] == HEOCR_ROLE["pby-h-v0"]
        name, url = PBYH_NAMES.get(row["id"], (None, None))
        rows.append({"id": row["id"], "name": name or row["label"], "ours": candidate, "model_url": url,
                     "heocr": row["id"].startswith("heocr-"), "cells": text_score_cells(row),
                     "run": ("pbyh_v0", GOOGLE_PRODUCT[row["id"]]) if row["id"] in GOOGLE_PRODUCT else None})
    notes = [t["pbyh_masked"].format(masked=data["masked_lines"]), t["pbyh_refs"], t["pbyh_paired"]]
    if any(row["status"] == "not_run" for row in data["readers"]):
        notes.append(t["not_run_reason"])
    notes.append(t["pbyh_caveat"])
    notes = [note for note in notes if note]  # the Hebrew page drops some notes (owner review)
    table = heocr_table(t, f"{panel_id}-pooled", t["pbyh_title"], ("cer", "wer"), rows, "pby-h-v0",
                        caveats=[caveat(t["pbyh_intro"], css="benchmark-intro"), *map(caveat, notes)])
    return "".join([
        f'<article class="benchmark-result" id="pby-h-v0"><h3><bdi>{e(t["pbyh_title"])}</bdi></h3>',
        benchmark_metadata(t, [("page_count", data["pages"]), ("work_count", data["works"]),
                               ("scored_lines", data["scored_lines"])]),
        note_paragraphs([t["primary_cer"], t["pbyh_v0_note"]]),
        table,
        "</article>\n",
    ])


def pointed_results(t, data):
    columns = ("cer", "cer_letters", "wer", "mark_recall")
    rows = []
    for row in data["rows"]:
        rows.append({"id": row["lane"], "name": MODEL_NAMES.get(row["lane"], row["reader"]),
                     "ours": row["lane"] == HEOCR_ROLE["pby-h-pointed"],
                     "model_url": POINTED_URLS.get(row["lane"]), "heocr": row["lane"].startswith("heocr-"),
                     "run": ("pointed", GOOGLE_PRODUCT[row["lane"]]) if row["lane"] in GOOGLE_PRODUCT else None,
                     "cells": [(Fraction(row[key]), "") for key in columns]})
    if data["drive_not_run"]:
        rows.append({"name": "Google Drive built-in OCR", "note": t["not_run"],
                     "cells": [(None, "")] * len(columns)})
    notes = [t["pointed_editions"], t["pbyh_masked"].format(masked=data["masked_lines"]),
             t["pointed_higher"], t["pointed_paired"]]
    if data["drive_not_run"]:
        notes.append(t["not_run_reason"])
    notes.append(t["pointed_caveat"])
    notes = [note for note in notes if note]  # the Hebrew page drops some notes (owner review)
    table = heocr_table(t, "pby-h-pointed-scores-pooled", t["pointed_title"], columns, rows, "pby-h-pointed",
                        caveats=[caveat(t["pointed_intro"], css="benchmark-intro"), *map(caveat, notes)])
    return "".join([
        f'<article class="benchmark-result" id="pby-h-pointed"><h3><bdi>{e(t["pointed_title"])}</bdi></h3>',
        benchmark_metadata(t, [("page_count", data["pages"]), ("work_count", data["works"]),
                               ("scored_lines", data["lines"] - data["masked_lines"])]),
        note_paragraphs([t["pointed_primary"]]),
        table,
        "</article>\n",
    ])


# Combined table (owner, 2026-11-28): one row per reader seen in at least two sets, from the same rows the per-set
# tables use. Eval's reader ids differ by set, so each maps to one canonical reader here.
SUMMARY_SETS = (("modern", "p-mod-open", "P-mod-open v0"), ("historical", "p-hist-open", "P-hist-open v0.1"),
                ("pbyh", "pby-h-open", "PBY-H v1 (B)"), ("pointed", "pby-h-pointed", "PBY-H v0.1 P"))
CANON = {
    "rivok-full": "Rivok Full", "rivok-lite": "Rivok Lite",
    "tessdata-best": "Tessdata Best Hebrew", "best": "Tessdata Best Hebrew",
    "tessdata-fast": "Tessdata Fast Hebrew", "fast": "Tessdata Fast Hebrew",
    "paddle-rivok": "Rivok PaddleOCR",
    "google-docai": "Google Document AI OCR", "google-docai-ocr": "Google Document AI OCR",
    "google-vision": "Google Cloud Vision", GEMINI_ID: GEMINI_NAME,
}
ALIASES = {"paddle": "paddle-rivok"}


# Unified unpointed-print table (eval, 2026-11-29: restricted-eval #2108/#2116/#2146). One figure per reader, as in
# scorer's file, in its order. No highlight, winner or significance wording anywhere in this table. Every reader in
# the file is listed, the HeOCR versions without a figure included (registration #2108 §4); the one-HeOCR-row rule is
# for the per-set tables only. The site writes no cell wording of its own: a reader without a figure shows the
# file's reason.
UNIFIED_HEOCR = {
    "heocr-old-print-v1-1": PHIST_V11,
    "heocr-old-print-v1-0": PBYH_V1_NAMES["heocr-old-print-v1-0"][0],
    "heocr-modern-capture-1k": "HeOCR modern MEASURED v1.0",
    "heocr-literature-measured-v1-0": "HeOCR literature MEASURED v1.0",
    "heocr-pointed-measured-v1-0": "HeOCR pointed MEASURED v1.0",
}
UNIFIED_COPY = {
    "en": {
        "line": "Character error rate averaged over three unpointed-print test sets (modern, old print, literature); "
                "lower is better.",
        "title": "Unpointed print: mean over three test sets",
        "figure": "CER, mean of three sets",
    },
    "he": {
        "line": "ממוצע שגיאות התווים (CER) בשלושה מערכי בדיקה של דפוס ללא ניקוד (מודרני, היסטורי וספרות) — ככל שהמספר נמוך יותר, הביצועים טובים יותר.",
        "title": "דפוס לא מנוקד: ממוצע על שלושה מערכי מבחן",
        "figure": "CER, ממוצע של שלושה מערכים",
    },
}
# Hebrew renderings of the file's English strings, keyed by the exact text: a changed note fails the build until
# its translation is updated.
UNIFIED_HE = {
    "95% stratified cluster bootstrap interval": "רווח סמך 95%, ‏bootstrap מרובד לפי אשכולות",
    "different input scope on modern print; not run on old print, literature":
        "נבדק על אוסף תמונות שונה במבחן הדפוס המודרני, ולא הורץ כלל על דפוס היסטורי וספרות.",
    "not run on old print, literature": "לא הורץ בדפוס ישן ובספרות",
    "not run on modern print, literature": "לא הורץ בדפוס מודרני ובספרות",
    "not run on old print": "לא הורץ בדפוס ישן",
    "not run on modern print": "לא הורץ בדפוס מודרני",
    "Mean of the page error rates on three held-out sets (modern print, old print, literature), equal weights. "
    "A summary defined after those results were known.":
        "ממוצע השגיאות לעמוד בשלושת מערכי הבדיקה הסגורים (דפוס מודרני, דפוס היסטורי וספרות), במשקל שווה לכל מערך. שימו לב שמדד הסיכום הזה נקבע בדיעבד, אחרי שהתוצאות כבר היו בידינו.",
    "Google's request settings differ between the component sets; see each Google row.":
        "שימו לב: הגדרות הבקשה בשירותי Google השתנו בין מערכי הבדיקה — לפרטים ראו את ההערות בכל שורה רלוונטית.",
    "Modern print: the model in C1's direct Tesseract lane, off-domain, not the heocr package; its text exposure to "
    "C1's reference lines is unknown. Old print and literature: the heocr package route.":
        "בדפוס מודרני המודל הורץ ישירות דרך Tesseract (ולא דרך חבילת heocr) — מחוץ לתחום הייעודי שלו, ולא ברור אם נחשף בעבר לטקסטים שבמבחן C1. בדפוס היסטורי ובספרות המודל הורץ כרגיל דרך חבילת heocr.",
    "Hosted, dated snapshots. Google's request settings differ between the sets: no language hint on modern print "
    "(REST); a Hebrew language hint on old print and literature (gRPC). On modern print the response names no model "
    "as recorded.":
        "שירות ענן — התוצאות משקפות את הביצועים במועד הבדיקה בלבד. אופן הפנייה לשירות השתנה בין המערכים: בדפוס מודרני נשלחו בקשות REST ללא הגדרת שפה (וגם שם המודל לא הופיע בתשובה), ואילו בדפוס היסטורי ובספרות נשלחו בקשות gRPC עם הגדרה מפורשת לעברית.",
    "Hosted, dated snapshots. The same processor version on all three; request settings differ between the sets (no "
    "language hint on modern print; neither other record names one). On modern print the response names no model as "
    "recorded.":
        "שירות ענן — התוצאות נכונות למועד הבדיקה בלבד. נעשה שימוש באותה גרסת מעבד בכל שלושת המערכים, אך הגדרות הבקשה השתנו ביניהם (בדפוס מודרני לא הוגדרה שפה מראש והשירות לא החזיר שם מודל; גם בשני המערכים האחרים לא מתועדת הגדרת שפה).",
}


def page_text(lang, text, hebrew):
    """A pinned English string in the page's language (owner, 2026-11-29: one language per page). The Hebrew page
    shows the approved translation. A string without one fails the build."""
    return hebrew[text] if lang == "he" else text


# Hebrew renderings of the C1 row and table notes, keyed by the exact English text.
C1_HE = {
    "Hosted, run 2026-11-29, one image per request. Output cap 4,096 tokens; 0 of 65 answers reached it.":
        "שירות ענן שנבדק ב-29.11.2026, בשליחת תמונה אחת בכל בקשה.",
    "Hosted, run 2026-11-29. Flagged diagnostic with no launch weight: Gemini took part in building the references. "
    "Outside the test. Output cap 65,536 tokens; 0 of 65 answers reached it. Not the configuration of the 2026-11-24 "
    "Gemini diagnostic.":
        "שירות ענן שנבדק ב-29.11.2026. הרצה זו משמשת לבדיקה פנימית בלבד ולא נכללת בהשוואה הרשמית או בשיקולי השקה, מכיוון ש-Gemini היה מעורב בהכנת טקסטי הייחוס.",
    "Hosted, run 2026-11-29. REST requests with no language hint, each image in its own media type. Google's request "
    "settings differ between HeOCR's test sets. The response names no model.":
        "שירות ענן שנבדק ב-29.11.2026 באמצעות קריאות REST ללא הגדרת שפה מראש, כשכל תמונה נשלחה בפורמט המקורי שלה. שימו לב שפרמטרי הבקשה ל-Google משתנים בין מערכי הבדיקה השונים, והשירות אינו מחזיר בתשובה את שם הגרסה המדויקת של המודל.",
    "Run on CPU: the sealed output of the #1916 run.": "הורץ על מעבד (CPU), על בסיס הפלט המתועד מהרצה #1916.",
    "Hosted rows are dated snapshots.": "שורות השירותים המקוונים הן תוצאות מתאריך מסוים.",
    "Run times aren't speed measurements.": "זמני ההרצה אינם מדידות מהירות.",
    "A table in the order of a figure isn't a ranking claim. No per-reader interval is registered.":
        "סדר השורות בטבלה הוא לפי התוצאה בלבד. לא חושב רווח סמך נפרד לכל מנוע.",
    "The registered verdict for HeOCR's modern model (#1916, five comparators) is unchanged: the claim isn't "
    "supported.":
        "ההכרעה הרשומה לגבי המודל המודרני של HeOCR (‎#1916, מול חמישה מנועים להשוואה) לא השתנתה: הטענה לא נתמכה.",
    "Left out: reference lines that weren't independently checked or couldn't be checked, lines already exposed "
    "publicly, and lines with known text overlap with project training for the models in the earlier registered runs. "
    "The view wasn't rebuilt for models added later; for the three added HeOCR models, whether their training text "
    "overlaps these pages' reference text is unknown.":
        "מה הוסר מהתצוגה המסוננת? שורות שלא אומתו עצמאית או שלא ניתן היה לבדוק, שורות שפורסמו בעבר, ושורות שהופיעו בנתוני האימון של המודלים מהרצות קודמות. הסינון לא חושב מחדש עבור מודלים שהתווספו בהמשך — ולכן לגבי שלושת מודלי HeOCR שנוספו מאוחר יותר, לא בדקנו אם הייתה חפיפה בין נתוני האימון שלהם לעמודים הללו.",
}


def unified_name(row):
    """The reader's name as the other tables on this page write it. A new HeOCR version fails the build."""
    if row["id"].startswith("heocr-"):
        return UNIFIED_HEOCR[row["id"]]
    return CANON.get(ALIASES.get(row["id"], row["id"]), row["label"])


def unified_table(t, unified, archived=False):
    if unified is None:
        return ""
    lang = t["lang"]
    copy = UNIFIED_COPY[lang]
    interval = unified["interval"]
    heading = e(page_text(lang, interval, UNIFIED_HE))
    body = []
    row_notes = []
    for row in unified["readers"]:
        name = unified_name(row)
        value, ci = row["unified_cer"], row["ci95"]
        figure = "—" if value is None else f'<strong class="benchmark-score">{percentage(Fraction(value))}</strong>'
        bounds = "—" if ci is None else numbers("–".join(
            f"{Decimal(bound) * 100:.2f}%" for bound in ci))
        mark = ""
        text = row["reason"] if value is None else row.get("note")
        if text is not None:
            text = page_text(lang, text, UNIFIED_HE)
            content = f'<bdi>{e(name)}</bdi>: {e(text)}'
            # Eval, 2026-11-29: this wording refers to the removed tables, so it says where they are kept.
            if archived and row.get("reason", "").startswith("different input scope on modern print"):
                content += f'<br>{archive_link(lang)}' if archive_link(lang) else ""
            spoken = [text]
            if row["id"] in GOOGLE_PRODUCT:
                # One line per component set, each from that set's own run record.
                for set_name, set_key in UNIFIED_RUN_SETS:
                    content += (f'<br><bdi dir="ltr">{e(set_name)}</bdi>: '
                                + google_run(lang, set_key, GOOGLE_PRODUCT[row["id"]]))
                    spoken.append(f'{set_name}: {google_run(lang, set_key, GOOGLE_PRODUCT[row["id"]], markup=False)}')
            row_notes.append(content)
            mark = note_mark("unified", len(row_notes), " ".join(spoken))
        body.append(f'<tr><th scope="row"><bdi>{e(name)}</bdi>{mark}{reader_access.badge(name, lang)}</th>'
                    f'<td class="num">{figure}</td><td class="num">{bounds}</td></tr>')
    # Owner (2026-11-29): the combined table stays the page's top table; this summary sits below it, collapsed.
    inner = (
        f'<p class="benchmark-summary-line">{e(copy["line"])}</p>'
        + note_paragraphs([page_text(lang, unified["note"], UNIFIED_HE)]) +
        '<div class="benchmark-table benchmark-summary benchmark-unified">'
        f'<div class="tablewrap"><table><caption class="benchmark-sr-only">{e(copy["title"])}</caption>'
        f'<thead><tr><th scope="col">{e(t["reader"])}</th><th scope="col">{e(copy["figure"])}</th>'
        f'<th scope="col">{heading}</th></tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div>{ranking_line(lang, "first")}'
        f'{table_notes(t, "unified", row_notes, caveats=[caveat(page_text(lang, unified["settings_note"], UNIFIED_HE)), caveat("P-mod-open v0: " + benchmark_release_data.C1_ORDER_NOTE[lang])])}'
        '</div>'
    )
    return ('<section id="unified" class="wrap domain">' + disclosure(copy["title"], inner) + "</section>\n")


def summary_sets(data, historical, pbyh, pointed, row_notes=None):
    """Per set: its shown rows as (canonical name, exact CER), and its registered HeOCR model as (name, CER)."""
    sets = {}
    if data is not None:
        rows = []
        heocr = None
        notes = (row_notes or {}).get("rows", {})
        flagged, details = set(), {}
        readers = data["open"]["views"]["filtered"]["pooled"]["readers"]
        chosen = registered(readers, "p-mod-open", "reader_id")
        for row in readers:
            value = Fraction(row["edits"], row["chars"])
            if row["reader_id"].startswith("heocr-"):
                if row is chosen:
                    heocr = ("HeOCR modern MEASURED v1.0", value)
                continue
            name = CANON.get(ALIASES.get(row["reader_id"], row["reader_id"]), row["reader"])
            rows.append((name, value))
            note = notes.get(row["reader_id"])
            if note is not None:
                details[name] = note["note"]
                if note.get("flagged_diagnostic"):
                    flagged.add(name)
        if row_notes:
            details["HeOCR"] = split_table_notes(row_notes)[0]
        sets["modern"] = (rows, heocr, flagged, details)
    if historical is not None:
        rows, heocr = [], None
        for row in historical["readers"]:
            value = Fraction(row["filtered"]["edits"], row["filtered"]["chars"])
            if row["id"].startswith("heocr-"):
                if row["id"] == HEOCR_ROLE["p-hist-open"]:
                    heocr = (MODEL_NAMES.get(row["id"], row["name"]), value)
                continue
            rows.append((CANON.get(ALIASES.get(row["id"], row["id"]), row["name"]), value))
        sets["historical"] = (rows, heocr)
    if pbyh is not None:
        rows, heocr = [], None
        for row in pbyh["readers"]:
            if row["status"] != "scored":
                continue
            value = Fraction(row["cer_b"]) / 100
            if row["heocr"]:
                if row["id"] == HEOCR_ROLE["pby-h-open"]:
                    heocr = (PBYH_V1_NAMES.get(row["id"], (row["label"],))[0], value)
                continue
            rows.append((CANON.get(ALIASES.get(row["id"], row["id"]), row["label"]), value))
        sets["pbyh"] = (rows, heocr)
    if pointed is not None:
        rows, heocr = [], None
        for row in pointed["rows"]:
            value = Fraction(row["cer"])
            if row["lane"].startswith("heocr-"):
                if row["lane"] == HEOCR_ROLE["pby-h-pointed"]:
                    heocr = (MODEL_NAMES.get(row["lane"], row["reader"]), value)
                continue
            rows.append((CANON.get(ALIASES.get(row["lane"], row["lane"]), row["reader"]), value))
        sets["pointed"] = (rows, heocr)
    return sets


def summary_table(t, sets):
    columns = [(key, anchor, label) for key, anchor, label in SUMMARY_SETS if key in sets]
    if len(columns) < 2:
        return ""
    readers = {}
    for key, *_ in columns:
        for name, value in sets[key][0]:
            readers.setdefault(name, {})[key] = value
    heocr = {key: sets[key][1] for key, *_ in columns if sets[key][1] is not None}
    # A reader is listed when it is measured in at least two sets; the order follows the per-set tables
    # (lowest error first in the earliest set that measured it).
    listed = {name: cells for name, cells in readers.items() if len(cells) >= 2}
    first = [key for key, *_ in columns]
    def order(name):
        k = next(k for k in first if k in listed[name])
        return first.index(k), listed[name][k], name.casefold()

    ordered = sorted(listed, key=order)
    # Highlights count every row the set's own table shows, as those tables do.
    best, best_open = {}, {}
    for key, *_ in columns:
        flagged = sets[key][2] if len(sets[key]) > 2 else set()
        pool = [(name, value) for name, value in sets[key][0] if name not in flagged]
        if key in heocr:
            pool.append(("HeOCR", heocr[key][1]))
        best[key] = min((value for _, value in pool), default=None)
        best_open[key] = min((value for name, value in pool if reader_access.classify(name) == "open"), default=None)

    details = sets["modern"][3] if "modern" in sets and len(sets["modern"]) > 3 else {}
    footnotes = []

    def cell(key, name, value, model=None):
        if value is None:
            return '<td class="num">—</td>'
        score = percentage(value)
        mark = ""
        if key == "modern" and name in details and (name != "HeOCR" or t["show_verdict"]):
            text = page_text(t["lang"], details[name], C1_HE)
            footnotes.append(f'{t["summary_note_label"].format(name=e(model or name))}: {e(text)}')
            mark = note_mark("summary", len(footnotes), text)
        if key == "modern" and len(sets["modern"]) > 2 and name in sets["modern"][2]:
            pass
        elif value == best[key]:
            score = (f'<span class="benchmark-best">{score}'
                     f'<span class="benchmark-sr-only"> ({e(t["best"])})</span></span>')
        elif reader_access.classify(name) == "open" and value == best_open[key]:
            score = (f'<span class="benchmark-best-open">{score}<span class="benchmark-sr-only"> '
                     f'({e(reader_access.BEST_OPEN[t["lang"]])})</span></span>')
        small = f'<small class="benchmark-fraction"><bdi>{e(model)}</bdi></small>' if model else ""
        return f'<td class="num"><strong class="benchmark-score">{score}</strong>{mark}{small}</td>'

    # What each column's figures are: the view for the sets that have two, and kept vowel points for the pointed set.
    measured = {"modern": t["modern_views"][0][1], "historical": t["historical_views"][0][1],
                "pointed": t["kept_vowels"]}
    heads = "".join(
        f'<th scope="col"><a href="#{anchor}"><bdi>{e(label)}</bdi></a>'
        + (f'<small class="benchmark-column-note">{e(measured[key])}</small>' if key in measured else "")
        + "</th>" for key, anchor, label in columns)
    own = "".join(cell(key, "HeOCR", heocr[key][1] if key in heocr else None,
                       heocr[key][0] if key in heocr else None) for key, *_ in columns)
    body = [f'<tr class="ours"><th scope="row"><bdi>{e(t["summary_heocr"])}</bdi>'
            f'{reader_access.badge("HeOCR", t["lang"])}</th>{own}</tr>']
    for name in ordered:
        body.append(f'<tr><th scope="row"><bdi>{e(name)}</bdi>{reader_access.badge(name, t["lang"])}</th>'
                    + "".join(cell(key, name, listed[name].get(key)) for key, *_ in columns) + "</tr>")
    return (
        '<section id="summary" class="wrap domain">'
        f'<p class="benchmark-summary-line">{e(t["summary_line"])}</p>'
        '<div class="benchmark-table benchmark-summary">'
        f'<div class="tablewrap"><table><caption class="benchmark-sr-only">{e(t["summary_title"])}</caption>'
        f'<thead><tr><th scope="col">{e(t["reader"])}</th>{heads}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div>{ranking_line(t["lang"], "full")}'
        f'{table_notes(t, "summary", footnotes)}</div>'
        "</section>\n"
    )


def page(lang, data, public_pages=None, *, historical=None, api_rows=(), pbyh=None, pointed=None,
         pbyh_v0=None, unified=None, row_notes=None):
    t = T[lang]
    toc = []
    open_panels = []
    if data is not None:
        toc.append(("p-mod-open", e(t["modern"]), None))
        open_panels.append(open_results(t, data["open"], public_pages, api_rows, row_notes))
    if historical is not None:
        toc.append(("p-hist-open", e(t["historical"]), None))
        open_panels.append(historical_results(t, historical))
    if pbyh is not None:
        toc.append(("pby-h-open", e(t["pbyh"]), None))
        open_panels.append(pbyh_v1_results(t, pbyh))
        if pbyh_v0 is not None:
            open_panels.append(disclosure(t["pbyh_v0_history"], pbyh_results(t, pbyh_v0), identifier="pby-h-v0-history"))
    if pointed is not None:
        toc.append(("pby-h-pointed", e(t["pointed"]), None))
        open_panels.append(pointed_results(t, pointed))
    if not toc:
        toc.append(("open", e(t["open"]), None))
    toc.append(("closed", e(t["closed_nav"]), None))
    preview_note = f'<p class="note">{e(t["preview"])}</p>' if data is None else ""
    badges = "".join(f"<li>{e(category)}</li>" for category in t["in_progress"])
    return "".join([
        shell.head(lang, e(t["title"]), e(t["lede"]), "bench_models"), shell.header(lang, "bench_models"),
        '<main id="main" class="bench benchmark-page">\n',
        shell.page_head(e(t["title"]), f'<p class="lede">{e(t["lede"])}</p><p>{e(t["reading"])} {link("methodology.html", t["method"])}</p><p>{link("benchmarks.html", t["systems_back"])}</p>{preview_note}'
                        + reader_access.compact_legend(lang)),
        shell.toc(lang, toc),
        summary_table(t, summary_sets(data, historical, pbyh, pointed, row_notes)),
        unified_table(t, unified, archived=bool(api_rows)),
        f'<section id="open" class="wrap domain"><h2 class="benchmark-sr-only">{e(t["open"])}</h2>',
        "".join(open_panels),
        "</section>\n",
        '<section id="closed" class="wrap domain">',
        disclosure(t["closed"], f'<p>{e(t["closed_text"])}</p><p class="note">{e(t["closed_missing"])}</p>'),
        "</section>\n",
        '<section class="wrap benchmark-progress" aria-labelledby="benchmark-progress-title">',
        f'<h2 id="benchmark-progress-title">{e(t["more_sets"])}</h2><ul>{badges}</ul>',
        '</section>\n</main>\n',
        shell.footer(['<p><a href="./">HeOCR</a></p>'], lang),
        f'<script src="{shell.prefix(lang)}benchmark-controls.js" defer></script>',
        shell.tail(lang),
    ])


def write_pages(output_dir, data, public_pages, *, check, historical=None, api_rows=(), pbyh=None,
                strict=False, pointed=None, pbyh_v0=None, unified=None, row_notes=None):
    stale = []
    for lang in shell.LANGS:
        benchmark = page(lang, data, public_pages, historical=historical, api_rows=api_rows, pbyh=pbyh,
                         pointed=pointed, pbyh_v0=pbyh_v0, unified=unified, row_notes=row_notes)
        if strict:
            reader_access.check_classified(benchmark)
        for key, output in (("methodology", build_methodology.page(lang)),):          # the per-model page is retired: its address redirects (build_redirects.py)
            relative = shell.site_path(lang, key)
            path = output_dir / relative
            if check:
                if not path.is_file() or path.read_text(encoding="utf-8") != output:
                    stale.append(relative)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(output, encoding="utf-8")
    return stale


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--release-data", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--public-pages", type=int)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if (args.release_data is None) != (args.sha256 is None):
        parser.error("--release-data and --sha256 must be provided together")
    if args.public_pages is not None and args.release_data is None:
        parser.error("--public-pages requires --release-data")
    output_dir = args.out_dir.resolve()
    if output_dir.is_relative_to(ROOT):
        parser.error("--out-dir must be outside this site checkout")
    try:
        data = benchmark_release_data.load(args.release_data, args.sha256) if args.release_data else None
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.public_pages is not None and not 1 <= args.public_pages <= data["open"]["pages"]:
        parser.error("--public-pages exceeds the registered page scope or is zero")
    stale = write_pages(output_dir, data, args.public_pages, check=args.check)
    if stale:
        print("out of date: " + ", ".join(stale), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

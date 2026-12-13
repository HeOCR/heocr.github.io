"""The open leaderboard's texts and its small links on other pages (Shay's design, 2026-12-06; texts.md in the design package).

Nothing here is a result: the board is rendered by build_open_leaderboard.py from a data file of real, eval-signed results.
The small links are written into the other pages only while shell.OPEN_LB_LIVE is True.
"""
from __future__ import annotations

from html import escape as esc

T = {
 "he": {
  "title": "טבלת הדירוג הפתוחה", "tag": "h1 · open", "kicker": "זירה פתוחה · כל אחד יכול להגיש",
  "lede": "מי הכי טוב בזיהוי טקסט עברי עכשיו? חוקרים, חברות ופרויקטים אחרים מגישים כאן תוצאות, ולכל מערך יש גרסת ניקוד קבועה לכל המערכות.",
  "submit": "הגשת תוצאה", "getsets": "הורדת המערכים", "format": "הפורמט וסקריפט הניקוד",
  "leader_k": "בראש הטבלה עכשיו", "avg": "דירוג ממוצע", "leader_sub": "דירוג ממוצע {a} · {v}",
  "verified_word": "אומת", "notverified_word": "לא אומת עדיין",
  "stats": "{n} מערכות · {v} אומתו · עודכן {d}",
  "caveat": 'אלה מערכים פתוחים, ולכן אף שורה כאן אינה עדות לביצועים על עמודים שלא נראו. התוצאות על מערכים חתומים שאינם מפורסמים נמצאות ב<a href="benchmarks.html">עמוד מדדי הביצועים</a>.',
  "example": "נתוני דוגמה: כל השמות והמספרים בעמוד הזה הומצאו לצורך העיצוב.",
  "filters": "סינון", "f_open": "פתוחות בלבד", "f_local": "רצות מקומית", "f_nopaid": "בלי מערכות בתשלום",
  "count": "מוצגות {n} מתוך {t} מערכות", "sortby": "מיון לפי",
  "metric": "<b>המדד בכל המערכים:</b> שיעור שגיאות התווים, כולל סדר הקריאה. נמוך עדיף. הטבלה ממוינת לפי הדירוג הממוצע; אפשר למיין לפי כל עמודה.",
  "caption": "תוצאות טבלת הדירוג הפתוחה: שיעור שגיאות התווים בכל מערך, ודירוג ממוצע",
  "pos": "מקום", "system": "מערכת", "size": "גודל", "date": "הוגש",
  "type": {"open": "פתוח", "restricted": "רישיון מוגבל", "free-closed": "חינמי, סגור", "paid": "בתשלום"}, "run": {"local": "מקומי", "cloud": "בענן"},
  "notes_for": "הערות על {name}", "n_settings": "הגדרות", "n_weights_license": "רישיון המשקולות", "n_by": "הגיש", "n_date": "הוגש", "n_verified": "אומת",
  "n_verified_yes": "שוחזר בידי צוות HeOCR ב־{d}", "n_trained": "אימון על המערכים",
  "trained": {"no": "לא, לפי ההצהרה", "unknown": "לא צוין"}, "trained_yes": "כן: {s}", "n_files": "קובצי הפלט",
  "files": "ב־Hugging Face", "nosize": "לא פורסם", "best": "הנמוך בעמודה",
  "unranked": "צריך תוצאות בשני מערכים לפחות",
  "legend_best": "הנמוך בעמודה, מבין המוצגות", "legend_ok": "שחזרנו את התוצאה בעצמנו", "legend_none": "לא הוגשה תוצאה", "legend_overlap": "חפיפה עם נתוני האימון של heocr: הפירוט בהערות השורה", "n_overlap": "חפיפה עם נתוני האימון", "n_cell_notes": "הערות על התוצאות", "legend_avg": "דירוג ממוצע: המקום הממוצע בין המערכים שהמערכת הגישה, משניים ומעלה",
  "bottom": "רוצים לראות את המערכת שלכם כאן?", "bottom_sub": "מריצים על מערך פתוח ומגישים את קובץ התוצאות.",
  "page_title": "טבלת הדירוג הפתוחה",
  "desc": "טבלת דירוג פתוחה למערכות זיהוי טקסט בעברית: כל אחד יכול להגיש, על מערכים פתוחים.",
  "s_title": "הגשת תוצאה", "s_tag": "h1 · submit",
  "s_page_title": "הגשת תוצאה לטבלת הדירוג הפתוחה",
  # cross-links
  "x_bench_lead": "רוצים להשוות מערכת משלכם?", "x_bench": "טבלת הדירוג הפתוחה",
  "x_help_lead": "יש לכם מערכת OCR?", "x_help": "הגישו תוצאה לטבלת הדירוג הפתוחה",
  "x_chip": "בשימוש בטבלת הדירוג הפתוחה", "x_footer": "טבלת הדירוג הפתוחה",
 },
 "en": {
  "title": "Open leaderboard", "tag": "h1 · open", "kicker": "An open arena · anyone can submit",
  "lede": "Who’s best at Hebrew OCR right now? Researchers, companies and other projects submit results here, and each set uses the same pinned scorer for every system.",
  "submit": "Submit a result", "getsets": "Download the sets", "format": "Format and scoring script",
  "leader_k": "On top right now", "avg": "Average rank", "leader_sub": "Average rank {a} · {v}",
  "verified_word": "Verified", "notverified_word": "Not verified yet",
  "stats": "{n} systems · {v} verified · updated {d}",
  "caveat": 'These are open sets, so no row here is evidence of performance on unseen pages. Results on sealed sets, which are not published, are on the <a href="benchmarks.html">benchmarks page</a>.',
  "example": "Example data: every name and number on this page is invented for the design.",
  "filters": "Show", "f_open": "Open only", "f_local": "Runs locally", "f_nopaid": "No paid systems",
  "count": "Showing {n} of {t} systems", "sortby": "Sort by",
  "metric": "<b>The measure on every set:</b> character error rate, reading order included. Lower is better. Sorted by average rank; any column can be sorted.",
  "caption": "Open leaderboard results: character error rate on each set, and average rank",
  "pos": "Place", "system": "System", "size": "Size", "date": "Submitted",
  "type": {"open": "Open", "restricted": "Restricted license", "free-closed": "Free, closed", "paid": "Paid"}, "run": {"local": "Local", "cloud": "Cloud"},
  "notes_for": "Notes on {name}", "n_settings": "Settings", "n_weights_license": "Weights license", "n_by": "Submitted by", "n_date": "Submitted", "n_verified": "Verified",
  "n_verified_yes": "Reproduced by the HeOCR team on {d}", "n_trained": "Trained on these sets",
  "trained": {"no": "No, as declared", "unknown": "Not stated"}, "trained_yes": "Yes: {s}", "n_files": "Output files",
  "files": "On Hugging Face", "nosize": "Not published", "best": "lowest in the column",
  "unranked": "Needs results on at least two sets",
  "legend_best": "Lowest in the column, among those shown", "legend_ok": "We reproduced the result ourselves", "legend_none": "No result submitted", "legend_overlap": "Overlaps heocr's training data: details in the row's notes", "n_overlap": "Overlap with training data", "n_cell_notes": "Notes on the results", "legend_avg": "Average rank: the mean place across the sets a system submitted, two or more",
  "bottom": "Want to see your system here?", "bottom_sub": "Run on an open set and submit the results JSON.",
  "page_title": "Open leaderboard",
  "desc": "An open leaderboard for Hebrew OCR systems: anyone can submit, on open sets.",
  "s_title": "Submit a result", "s_tag": "h1 · submit",
  "s_page_title": "Submit a result to the open leaderboard",
  "x_bench_lead": "Want to compare your own system?", "x_bench": "The open leaderboard",
  "x_help_lead": "Have an OCR system?", "x_help": "Submit a result to the open leaderboard",
  "x_chip": "Used in the open leaderboard", "x_footer": "Open leaderboard",
 },
}


T["he"].update({
  "metric": "<b>המדד:</b> שגיאות תווים כולל סדר הקריאה (נמוך עדיף). הטבלה ממוינת לפי הדירוג הממוצע; אפשר למיין לפי כל עמודה.",
  "metric_line": "ב{s}: שגיאות תווים בשורה.",
  "trained_flag": "אומנה", "trained_flag_title": "הוצהר שהמערכת אומנה על המערך הזה: מוצגת, לא מדורגת",
  "training_unknown": "אימון לא ידוע",
  "metric_single": "<b>המדד:</b> שיעור שגיאות התווים כולל סדר הקריאה (נמוך עדיף). הטבלה ממוינת לפי שיעור השגיאות.",
  "caption_single": "תוצאות טבלת הדירוג הפתוחה: שיעור שגיאות התווים",
  "ours_measured": "נמדד בידי HeOCR (המערכת שלנו)", "run_by_us": "הורצה בידי HeOCR", "self_reported": "דיווח עצמי", "self_reported_long": "דיווח עצמי: טרם שוחזר",
  "run_by_us_long": "HeOCR הריצה את המערכת מהפלטים השמורים שלה; לא שוחזר בנפרד",
  "trained": {"yes": "כן (לא מדורגת במערך הזה)", "no": "לא", "unknown": "לא ידוע"},
  "verified_word": "אומת", "legend_ok": "אומת: צוות ההערכה של HeOCR שחזר את הספירות מהפלטים החתומים",
  "n_verified_yes": "צוות ההערכה של HeOCR שחזר את הספירות מהפלטים החתומים ב־{d}",
  "prov_script": 'סקריפט הניקוד {v} (SHA-256 <bdi dir="ltr">{sha}</bdi>)', "prov_set": "{s}: גרסת המערך {r}",
  "outputs_cc0": "קובצי התוצאות, וקובצי פלט כשהוגשו, מתפרסמים ב־CC0.", "history_link": "היסטוריה: שורות שירדו",
  "history_h": "היסטוריה", "history_none": "עדיין לא ירדו שורות.",
})
T["en"].update({
  "metric": "<b>The measure:</b> character errors including reading order (lower is better). Sorted by average rank; any column can be sorted.",
  "metric_line": "On {s}: line character errors.",
  "trained_flag": "trained", "trained_flag_title": "Declared trained on this set: shown, not ranked",
  "training_unknown": "training unknown",
  "metric_single": "<b>The measure:</b> character error rate including reading order (lower is better). Ranked rows are sorted by character error rate.",
  "caption_single": "Open leaderboard results: character error rate",
  "ours_measured": "Measured by HeOCR (our own system)", "run_by_us": "run by HeOCR", "self_reported": "self-reported", "self_reported_long": "Self-reported: not reproduced yet",
  "run_by_us_long": "Run by HeOCR from its stored outputs; not reproduced separately",
  "trained": {"yes": "Yes (not ranked on this set)", "no": "No", "unknown": "Not known"},
  "verified_word": "verified", "legend_ok": "Verified: counts reproduced by HeOCR's evaluation team from the sealed outputs",
  "n_verified_yes": "Counts reproduced by HeOCR's evaluation team from the sealed outputs on {d}",
  "prov_script": 'Scoring script {v} (SHA-256 <bdi dir="ltr">{sha}</bdi>)', "prov_set": "{s}: set release {r}",
  "outputs_cc0": "Result files, and output files where submitted, are published under CC0.", "history_link": "History: rows that came down",
  "history_h": "History", "history_none": "No row has come down yet.",
})

SUBMIT = {
    "he": {
        "intro": "הריצו את מערכת זיהוי הטקסט שלכם על מערך פתוח שאושר, חשבו את הציון אצלכם והגישו את קובץ התוצאות לבדיקה.",
        "opening": 'אפשר להגיש תוצאות ל־<bdi dir="ltr">P-mod-open v0</bdi> ולמערכים החיצוניים שמסומנים כפתוחים להגשה.',
        "guide": "מדריך ההגשה ב־GitHub",
        "scorer": "הוראות סקריפט הניקוד הציבורי",
        "dataset_link": '<bdi dir="ltr">P-mod-open v0</bdi> ב־Hugging Face',
        "back": "לטבלת הדירוג",
        "steps": (
            "הורדת המערך והתקנת סקריפט הניקוד",
            "יצירת קובץ התוצאות",
            "פתיחת בקשת משיכה",
        ),
        "install": "הורידו את הגרסה המקושרת של המערך והתקינו את גרסת סקריפט הניקוד שמופיעה בפקודה למטה.",
        "version_note": 'ההגשה היא ל־<bdi dir="ltr">P-mod-open v0</bdi>. אי אפשר להשוות את התוצאות שלו לתוצאות של <bdi dir="ltr">v0.1</bdi> ב<a href="benchmarks.html">עמוד מדדי הביצועים</a>.',
        "mask_note": 'סמל המדינה מוסתר בתמונות הזמינות לציבור. התוצאות שפורסמו עבור <bdi dir="ltr">v0</bdi> נמדדו על תמונות המקור, שבהן הסמל גלוי.',
        "prepare": 'הריצו את המערכת על תמונות המערך. שמרו לכל מזהה תמונה קובץ טקסט בקידוד <bdi dir="ltr">UTF-8</bdi> ובסדר הקריאה של המערכת. אם המערכת לא החזירה טקסט, שמרו קובץ ריק. הוסיפו <code dir="ltr">metadata.json</code> לפי הוראות סקריפט הניקוד ושמרו את הקבצים מחוץ למאגר הקוד.',
        "score": 'מתיקיית מאגר ההגשות הריצו את הפקודה עם תיקיית הפלט והגדרות המערכת שלכם. בשדה <code dir="ltr">--trained</code> ציינו <code dir="ltr">yes</code>, <code dir="ltr">no</code> או <code dir="ltr">unknown</code> בהתאם לאימון על המערך. הדגל <code dir="ltr">--cc0</code> מציין הסכמה לפרסום התוצאה המסוכמת והייחוס הציבורי ב־<bdi dir="ltr">CC0</bdi>.',
        "result": 'הפקודה מדפיסה את נתיב קובץ ה־<bdi dir="ltr">JSON</bdi> שנוצר. הקובץ כולל את פרטי המערכת, הצהרת האימון, גרסאות המערך וסקריפט הניקוד, ספירות מסכמות וגיבוב <bdi dir="ltr">SHA-256</bdi> של התוצאה.',
        "check": "בדקו את קובץ התוצאות באמצעות הפקודה הבאה. החליפו את הנתיב בנתיב שהודפס בעת יצירת הקובץ.",
        "pr": 'פתחו בקשת משיכה לענף <code dir="ltr">main</code> ב־GitHub, בקשה נפרדת לכל מערך. צרפו רק את קובץ התוצאות שנוצר. השאירו את התמונות, קובצי הפלט וטקסט הייחוס אצלכם.',
        "review": "הבדיקה האוטומטית מאמתת את מבנה הקובץ, מזהי הגרסאות וסכום הביקורת. אנחנו בודקים את התוצאה לפני פרסומה בטבלה.",
        "self_reported": "תוצאה שהוגשה היא של המגיש; אנחנו בודקים את הקובץ, ולא בהכרח מריצים את המערכת מחדש.",
        "held": "אנחנו מנקדים את המערכים השמורים.",
    },
    "en": {
        "intro": "Run your OCR system on an approved open set, score it locally, and submit the results file for review.",
        "opening": "Submissions are open for P-mod-open v0 and for external sets marked Open.",
        "guide": "Submission guide on GitHub",
        "scorer": "Public scorer instructions",
        "dataset_link": "P-mod-open v0 on Hugging Face",
        "back": "Back to the leaderboard",
        "steps": (
            "Download the set and install the scorer",
            "Generate the results JSON",
            "Open a pull request",
        ),
        "install": "Download the linked release and use the command below to install the pinned scorer.",
        "version_note": 'Submissions use P-mod-open v0. Its figures are not comparable to the v0.1 figures on the <a href="benchmarks.html">benchmarks page</a>.',
        "mask_note": "The public images have the State emblem masked. The released v0 scores were run on unmasked originals.",
        "prepare": 'Run your system on the release images. Save a UTF-8 text file for each image ID in the system’s reading order. Use an empty file when the system returns no text. Add <code dir="ltr">metadata.json</code> as described in the scorer instructions. Keep these files outside the repository.',
        "score": 'Run this command from the leaderboard checkout using your prediction directory and settings. For <code dir="ltr">--trained</code>, choose <code dir="ltr">yes</code>, <code dir="ltr">no</code> or <code dir="ltr">unknown</code> to declare training exposure to the set. <code dir="ltr">--cc0</code> consents to CC0 publication of the aggregate result and public attribution.',
        "result": "The command prints the path of the generated JSON. The file contains the system details, training declaration, dataset and scorer versions, aggregate counts, and the result’s SHA-256 digest.",
        "check": "Check the results file with the command below, using the path printed by the scoring command.",
        "pr": 'Open a GitHub pull request against <code dir="ltr">main</code>, one per set. Include only the generated results JSON. Keep images, predictions and reference text outside the PR.',
        "review": "CI checks the schema, release pins and digest. We review results before they appear on the leaderboard.",
        "self_reported": "A submitted figure is the submitter's own; we check the file and may not re-run the system.",
        "held": "We score the held-out sets.",
    },
}


EXTERNAL = {
    "en": {
        "title": "External sets", "set": "Set", "script": "Script type", "units": "Units",
        "metric": "Ranking metric", "access": "Licence and access", "status": "Submissions",
        "printed": "Printed", "handwritten": "Handwritten", "pending": "Pending approval", "approved": "Open",
        "figures": "Published figures", "view_figures": "View figures", "unmeasured": "Not measured yet",
        "line": "lines", "image": "images", "page": "pages", "tests": "tests",
        "micro_cer": "Pooled CER", "test_pass": "Failure share",
        "gated": "Request access and download your copy.", "user-download": "Download your own copy.",
        "rank_metric": "Lower is better. OCR columns show character error rate. OmniParseBench shows the share of tests that failed.",
        "average": "Average rank counts CHURRO-DS and leaves METATR as a separate comparison.",
        "caption": "Open leaderboard scores by set",
        "overlap": "METATR’s 10 pages come from CHURRO-DS. The two sets are scored separately and never pooled.",
        "local": "Run the pinned scorer locally for each set. When the set is open for submissions, generate the aggregate JSON with the intake command.",
        "licence": {}, "pin": "Manifest SHA-256", "owner": "Owner metric",
        "omni": "Use Python 3.12+ for OmniParseBench and save page HTML as UTF-8 in each prediction file.",
        "local_only": "local readers only",
        "local_only_cell": "Not sent: the set states no licence, so hosted readers were not run on it",
    },
    "he": {
        "title": "מערכי הערכה חיצוניים", "set": "מערך", "script": "סוג כתב", "units": "יחידות",
        "metric": "מדד הדירוג", "access": "רישיון וגישה", "status": "הגשות",
        "printed": "דפוס", "handwritten": "כתב יד", "pending": "ממתין לאישור", "approved": "פתוח",
        "figures": "תוצאות שפורסמו", "view_figures": "לתוצאות", "unmeasured": "טרם נמדד",
        "line": "שורות", "image": "תמונות", "page": "עמודים", "tests": "מבחנים",
        "micro_cer": "שיעור שגיאות תווים מצרפי", "test_pass": "שיעור כישלון",
        "gated": "בקשו גישה והורידו עותק בעצמכם.", "user-download": "הורידו עותק בעצמכם.",
        "rank_metric": "ערך נמוך עדיף. עמודות זיהוי הטקסט מציגות את שיעור שגיאות התווים. OmniParseBench מציג את שיעור המבחנים שנכשלו.",
        "average": "הדירוג הממוצע כולל את CHURRO-DS. אפשר להשוות בנפרד את התוצאות ב־METATR.",
        "caption": "ציוני טבלת הדירוג הפתוחה לפי מערך",
        "overlap": "עשרת העמודים של METATR לקוחים מתוך CHURRO-DS. מחשבים ומציגים את ציוני המערכים בנפרד.",
        "local": "הריצו מקומית את גרסת הניקוד המוצמדת לכל מערך. כשהמערך פתוח להגשה, הפיקו קובץ תוצאות מסכם באמצעות פקודת ההגשה.",
        "licence": {
            "glotocr-heb": "להערכה בלבד. אין להשתמש במערך לאימון או להפיץ אותו.",
            "omniparse-heb": "המבחנים ברישיון CC BY 4.0. עמודי FinePDFs ברישיון ODC-BY. זכויות המסמכים האחרים תלויות במקור.",
            "churro-ds-heb": "לצורכי מחקר בלבד. HeOCR אינה מפיצה את המערך.",
            "metatr": "לא צוין רישיון. HeOCR אינה מפיצה את המערך. משתמשים בעותק מקומי לניקוד בלבד.",
        },
        "pin": "גיבוב SHA-256 של המניפסט", "owner": "המדד של יוצרי המערך",
        "omni": "ל־OmniParseBench נדרש Python בגרסה 3.12 ומעלה. שמרו בכל קובץ פלט את ה־HTML של העמוד בקידוד UTF-8.",
        "local_only": "קוראים מקומיים בלבד",
        "local_only_cell": "לא נשלח: למערך אין רישיון מוצהר, ולכן לא הרצנו עליו קוראים בענן",
    },
}


PUBLISHED = {
    "en": {
        "heading": "Published figures for {system}",
        "intro": "HeOCR’s own benchmark figures are shown separately from the submission rankings. The linked benchmark reports describe the scoring methods. Brackets show 95% intervals for character error rate.",
        "set": "Set", "figure": "Published figure", "details": "Scoring details",
        "cer": "Character error rate", "owner": "Owner’s character error rate",
        "omni": '<bdi dir="ltr">{images}</bdi> image OCR tests and <bdi dir="ltr">{pdfs}</bdi> PDF text layer tests passed. Uses <bdi dir="ltr">{version}</bdi> outputs, as documented in the published report.',
    },
    "he": {
        "heading": "תוצאות שפורסמו עבור {system}",
        "intro": "תוצאות המדידה של HeOCR מוצגות בנפרד מדירוג ההגשות. דוחות המדידה המקושרים מסבירים איך חושבו הציונים. בסוגריים מרובעים מופיעים רווחי סמך של 95% לשיעור שגיאות התווים.",
        "set": "מערך", "figure": "תוצאה שפורסמה", "details": "פרטי הניקוד",
        "cer": "שיעור שגיאות תווים", "owner": "שיעור שגיאות תווים לפי יוצרי המערך",
        "omni": 'עברו <bdi dir="ltr">{images}</bdi> מבחני זיהוי תווים בתמונות ו־<bdi dir="ltr">{pdfs}</bdi> מבחני שכבת טקסט ב־PDF. המדידה מבוססת על פלטי <bdi dir="ltr">{version}</bdi>, כמפורט בדוח שפורסם.',
    },
}


OTHER_READERS = {
    "en": {
        "heading": "Other published reader figures",
        "intro": "These figures come from the linked benchmark tables and sit outside the submission rankings. Brackets show 95% intervals where the source reports them.",
        "reader": "Reader", "cer": "CER", "owner_cer": "CER with authors’ scorer",
        "image_passes": "Image tests passed", "image_failures": "Image tests failed", "measurement": "Measurement and source",
        "source": "Published source", "measured": "Measured by HeOCR", "reported": "Reported by authors",
        "rescored": "HeOCR scored outputs published by Rivok Labs.",
        "omni_scope": "The authors report the 18 image OCR tests here. The PDF tests have a separate input scope.",
        "omni_overlap": "The authors say this model helped create or verify some benchmark tests.",
        "registered": "P-mod-open v0 · registered measurements",
        "registered_scope": "These earlier figures use the registered image scopes. The submission table uses the public release inputs.",
        "original": "{n} original carrier images", "matched": "{n} pixel-matched carrier images",
    },
    "he": {
        "heading": "תוצאות שפורסמו למנועים נוספים",
        "intro": "התוצאות לקוחות מטבלאות המדידה המקושרות ומוצגות בנפרד מדירוג ההגשות. רווחי סמך של 95% מופיעים בסוגריים מרובעים כאשר המקור מציג אותם.",
        "reader": "מנוע זיהוי", "cer": "שיעור שגיאות תווים", "owner_cer": "שיעור שגיאות תווים לפי מדד המחברים",
        "image_passes": "מבחני תמונה שעברו", "image_failures": "מבחני תמונה שנכשלו", "measurement": "מדידה ומקור",
        "source": "מקור התוצאה", "measured": "נמדד בידי HeOCR", "reported": "דווח בידי המחברים",
        "rescored": "צוות HeOCR חישב את הציונים מפלטים שפרסמה Rivok Labs.",
        "omni_scope": "המחברים פרסמו כאן תוצאות ל־18 מבחני זיהוי תווים בתמונות. מבחני ה־PDF מבוססים על קלט נפרד.",
        "omni_overlap": "לפי המחברים, המודל השתתף ביצירה או באימות של חלק ממבחני המערך.",
        "registered": "P-mod-open v0 · מדידות רשומות",
        "registered_scope": "התוצאות הקודמות מחושבות על קבוצות התמונות של המדידה הרשומה. טבלת ההגשות משתמשת בקלט של הגרסה הציבורית.",
        "original": "{n} תמונות מקור", "matched": "{n} תמונות תואמות פיקסלים",
    },
}


ARROW = '<svg class="arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'

def xlink(l, lead, label, href):
    ar = ARROW.replace(' class="arrow"', "")
    return f'<p class="lb-xlink"><span>{T[l][lead]}</span><a href="{href}">{T[l][label]}{ar}</a></p>'




# the dataset cards of the open sets the board uses (eval decides which; add a card id here when a set gets one)
OPEN_SET_DATASETS = ("HeOCR/p-mod-open-v0",)


def chip(l):
    return f'<a class="lb-chip" href="open-leaderboard.html">{T[l]["x_chip"]}</a>'

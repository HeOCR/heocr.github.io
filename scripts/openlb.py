"""The open leaderboard's texts and its small links on other pages (Shay's design, 2026-12-06; texts.md in the design package).

Nothing here is a result: the board is rendered by build_open_leaderboard.py from a data file of real, eval-signed results.
The small links are written into the other pages only while shell.OPEN_LB_LIVE is True.
"""
from __future__ import annotations

from html import escape as esc

T = {
 "he": {
  "title": "טבלת הדירוג הפתוחה", "tag": "h1 · open", "kicker": "זירה פתוחה · כל אחד יכול להגיש",
  "lede": "מי הכי טוב בזיהוי טקסט עברי עכשיו? חוקרים, חברות ופרויקטים אחרים מגישים כאן תוצאות, וכולם נבחנים על אותם מערכים פתוחים ובאותו מדד.",
  "submit": "הגשת תוצאה", "getsets": "הורדת המערכים", "format": "הפורמט וסקריפט הניקוד",
  "leader_k": "בראש הטבלה עכשיו", "avg": "דירוג ממוצע", "leader_sub": "דירוג ממוצע {a} · {v}",
  "verified_word": "אומת", "notverified_word": "לא אומת עדיין",
  "stats": "{n} מערכות · {v} אומתו · עודכן {d}",
  "caveat": 'אלה מערכים פתוחים: כל אחד יכול להתאמן עליהם, ולכן זה לא מבחן על נתונים שלא נראו. התוצאות על מערכים חתומים, שרק אנחנו מודדים, נמצאות ב<a href="benchmarks.html">עמוד מדדי הביצועים</a>.',
  "example": "נתוני דוגמה: כל השמות והמספרים בעמוד הזה הומצאו לצורך העיצוב.",
  "filters": "סינון", "f_open": "פתוחות בלבד", "f_local": "רצות מקומית", "f_nopaid": "בלי מערכות בתשלום",
  "count": "מוצגות {n} מתוך {t} מערכות", "sortby": "מיון לפי",
  "metric": "<b>המדד בכל המערכים:</b> שיעור שגיאות התווים, כולל סדר הקריאה. נמוך עדיף. הטבלה ממוינת לפי הדירוג הממוצע; אפשר למיין לפי כל עמודה.",
  "caption": "תוצאות טבלת הדירוג הפתוחה: שיעור שגיאות התווים בכל מערך, ודירוג ממוצע",
  "pos": "מקום", "system": "מערכת", "size": "גודל", "date": "הוגש",
  "type": {"open": "פתוח", "free-closed": "חינמי, סגור", "paid": "בתשלום"}, "run": {"local": "מקומי", "cloud": "בענן"},
  "notes_for": "הערות על {name}", "n_settings": "הגדרות", "n_by": "הגיש", "n_date": "הוגש", "n_verified": "אומת",
  "n_verified_yes": "שוחזר בידי צוות HeOCR ב־{d}", "n_trained": "אימון על המערכים",
  "trained": {"no": "לא, לפי ההצהרה", "unknown": "לא צוין"}, "trained_yes": "כן: {s}", "n_files": "קובצי הפלט",
  "files": "ב־Hugging Face", "nosize": "לא פורסם", "best": "הנמוך בעמודה",
  "unranked": "צריך תוצאות בשני מערכים לפחות",
  "legend_best": "הנמוך בעמודה, מבין המוצגות", "legend_ok": "שחזרנו את התוצאה בעצמנו", "legend_none": "לא הוגשה תוצאה", "legend_avg": "דירוג ממוצע: המקום הממוצע בין המערכים שהמערכת הגישה, משניים ומעלה",
  "bottom": "רוצים לראות את המערכת שלכם כאן?", "bottom_sub": "שלושה צעדים: מורידים את המערכים, מריצים, ומעלים ב־Space.",
  "page_title": "טבלת הדירוג הפתוחה",
  "desc": "טבלת דירוג פתוחה למערכות זיהוי טקסט בעברית: כל אחד יכול להגיש, על מערכים פתוחים.",
  # submit page
  "s_title": "הגשת תוצאה", "s_tag": "h1 · submit",
  "s_lede": "כל אחד יכול להגיש מערכת: חוקרים, חברות ופרויקטים אחרים. מורידים את המערכים, מריצים, ומעלים. ה־Space מנקד את הקבצים, והתוצאה נכנסת לטבלה.",
  "s_back": "לטבלת הדירוג", "step": "צעד",
  "s1": "הורדת המערכים", "s1p": "ארבעה מערכים פתוחים: תמונות של עמודים ומזהה לכל עמוד. מותר להתאמן עליהם, ובטופס מציינים אם עשיתם זאת.",
  "s1go": "כל המערכים ב־Hugging Face",
  "s2": "הרצה ושמירה בפורמט", "s2p": "מריצים את המערכת על כל עמוד ושומרים את הטקסט בסדר הקריאה: קובץ JSONL אחד לכל מערך, שורה לכל עמוד.",
  "s2check": "אפשר לבדוק את הציון אצלכם לפני שמגישים:", "s2fmt": "מפרט הפורמט", "s2score": "סקריפט הניקוד",
  "s3": "העלאה ב־Space", "s3p": "ב־Space ב־Hugging Face מעלים את קובצי הפלט וממלאים כמה פרטים, שיופיעו בטבלה:",
  "s3fields": ["שם וגרסה", "פתוחה או בתשלום", "מקומית או בענן", "גודל", "הגדרות", "האם אימנתם על המערכים", "שם המגיש"],
  "s3go": "פתיחת ה־Space",
  "after": "מה קורה אחר כך", "after_list": ["ה־Space מנקד את הקבצים ומראה לכם את הציון בכל מערך.", "אחרי בדיקה קצרה התוצאה נכנסת לטבלה, עם התאריך ושם המגיש.", "כשאנחנו משחזרים את התוצאה בעצמנו, היא מקבלת את הסימן ✓ אומת."],
  "rules": "כללים", "rules_list": ["כל גרסה של מערכת היא שורה משלה. גרסה חדשה לא מוחקת את הקודמת.", "מצהירים אם המערכת אומנה על המערכים האלה. ההצהרה מופיעה בהערות של השורה.", "תוצאה שלא נצליח לשחזר, או שלא הוגשה לפי הכללים, עשויה לרדת מהטבלה.", "התוצאות מתפרסמות ב־CC0, גם כמאגר נתונים."],
  "held": 'התוצאות על מערכים חתומים, שלא ניתן להתאמן עליהם, נמצאות ב<a href="benchmarks.html">עמוד מדדי הביצועים</a>. את אלה רק אנחנו מודדים.',
  "s_page_title": "הגשת תוצאה לטבלת הדירוג הפתוחה",
  # cross-links
  "x_bench_lead": "רוצים להשוות מערכת משלכם?", "x_bench": "טבלת הדירוג הפתוחה",
  "x_help_lead": "יש לכם מערכת OCR?", "x_help": "הגישו תוצאה לטבלת הדירוג הפתוחה",
  "x_chip": "בשימוש בטבלת הדירוג הפתוחה", "x_footer": "טבלת הדירוג הפתוחה",
 },
 "en": {
  "title": "Open leaderboard", "tag": "h1 · open", "kicker": "An open arena · anyone can submit",
  "lede": "Who’s best at Hebrew OCR right now? Researchers, companies and other projects submit results here, and every system is tested on the same open sets with the same measure.",
  "submit": "Submit a result", "getsets": "Download the sets", "format": "Format and scoring script",
  "leader_k": "On top right now", "avg": "Average rank", "leader_sub": "Average rank {a} · {v}",
  "verified_word": "Verified", "notverified_word": "Not verified yet",
  "stats": "{n} systems · {v} verified · updated {d}",
  "caveat": 'These are open sets: anyone can train on them, so this is not a held-out test. Results on sealed sets, which only we measure, are on the <a href="benchmarks.html">benchmarks page</a>.',
  "example": "Example data: every name and number on this page is invented for the design.",
  "filters": "Show", "f_open": "Open only", "f_local": "Runs locally", "f_nopaid": "No paid systems",
  "count": "Showing {n} of {t} systems", "sortby": "Sort by",
  "metric": "<b>The measure on every set:</b> character error rate, reading order included. Lower is better. Sorted by average rank; any column can be sorted.",
  "caption": "Open leaderboard results: character error rate on each set, and average rank",
  "pos": "Place", "system": "System", "size": "Size", "date": "Submitted",
  "type": {"open": "Open", "free-closed": "Free, closed", "paid": "Paid"}, "run": {"local": "Local", "cloud": "Cloud"},
  "notes_for": "Notes on {name}", "n_settings": "Settings", "n_by": "Submitted by", "n_date": "Submitted", "n_verified": "Verified",
  "n_verified_yes": "Reproduced by the HeOCR team on {d}", "n_trained": "Trained on these sets",
  "trained": {"no": "No, as declared", "unknown": "Not stated"}, "trained_yes": "Yes: {s}", "n_files": "Output files",
  "files": "On Hugging Face", "nosize": "Not published", "best": "lowest in the column",
  "unranked": "Needs results on at least two sets",
  "legend_best": "Lowest in the column, among those shown", "legend_ok": "We reproduced the result ourselves", "legend_none": "No result submitted", "legend_avg": "Average rank: the mean place across the sets a system submitted, two or more",
  "bottom": "Want to see your system here?", "bottom_sub": "Three steps: download the sets, run, and upload in the Space.",
  "page_title": "Open leaderboard",
  "desc": "An open leaderboard for Hebrew OCR systems: anyone can submit, on open sets.",
  "s_title": "Submit a result", "s_tag": "h1 · submit",
  "s_lede": "Anyone can submit a system: researchers, companies and other projects. Download the sets, run your system, upload. The Space scores the files and the result goes into the table.",
  "s_back": "Back to the leaderboard", "step": "Step",
  "s1": "Download the sets", "s1p": "Four open sets: page images with an id for each page. You may train on them; the form asks whether you did.",
  "s1go": "All sets on Hugging Face",
  "s2": "Run and save in the format", "s2p": "Run your system on every page and save the text in reading order: one JSONL file per set, one line per page.",
  "s2check": "You can check your score before submitting:", "s2fmt": "Format specification", "s2score": "Scoring script",
  "s3": "Upload in the Space", "s3p": "In the Hugging Face Space, upload the output files and fill in a few details, which appear in the table:",
  "s3fields": ["Name and version", "Open or paid", "Local or cloud", "Size", "Settings", "Trained on these sets?", "Submitted by"],
  "s3go": "Open the Space",
  "after": "What happens next", "after_list": ["The Space scores the files and shows you the score on each set.", "After a short check the result goes into the table, with the date and who submitted it.", "When we reproduce the result ourselves, it gets the ✓ Verified mark."],
  "rules": "Rules", "rules_list": ["Each version of a system is its own row. A new version doesn’t replace the old one.", "Declare whether the system was trained on these sets. The declaration shows in the row’s notes.", "A result we can’t reproduce, or one not submitted by the rules, may be taken down.", "Results are published under CC0, also as a dataset."],
  "held": 'Results on sealed sets, which can’t be trained on, are on the <a href="benchmarks.html">benchmarks page</a>. Only we measure those.',
  "s_page_title": "Submit a result to the open leaderboard",
  "x_bench_lead": "Want to compare your own system?", "x_bench": "The open leaderboard",
  "x_help_lead": "Have an OCR system?", "x_help": "Submit a result to the open leaderboard",
  "x_chip": "Used in the open leaderboard", "x_footer": "Open leaderboard",
 },
}


T["he"].update({
  "metric": "<b>המדד:</b> שגיאות תווים כולל סדר הקריאה (נמוך עדיף). הטבלה ממוינת לפי הדירוג הממוצע; אפשר למיין לפי כל עמודה.",
  "metric_line": "ב{s}: שגיאות תווים בשורה.",
  "caveat": 'אלה מערכים פתוחים, ולכן אף שורה כאן אינה עדות לביצועים על עמודים שלא נראו. התוצאות על מערכים חתומים נמצאות ב<a href="benchmarks.html">עמוד מדדי הביצועים</a>.',
  "trained_flag": "אומנה", "trained_flag_title": "הוצהר שהמערכת אומנה על המערך הזה: מוצגת, לא מדורגת",
  "training_unknown": "אימון לא ידוע",
  "metric_single": "<b>המדד:</b> שיעור שגיאות התווים כולל סדר הקריאה (נמוך עדיף). הטבלה ממוינת לפי שיעור השגיאות.",
  "caption_single": "תוצאות טבלת הדירוג הפתוחה: שיעור שגיאות התווים",
  "ours": "שלנו", "run_by_us": "הורצה בידי HeOCR", "self_reported": "דיווח עצמי", "self_reported_long": "דיווח עצמי: טרם שוחזר",
  "trained": {"yes": "כן (לא מדורגת במערך הזה)", "no": "לא", "unknown": "לא ידוע"},
  "verified_word": "אומת", "legend_ok": "אומת: שחזרנו את התוצאה בעצמנו",
  "n_verified_yes": "שוחזר בידי צוות HeOCR ב־{d}",
  "prov_script": 'סקריפט הניקוד {v} (SHA-256 <bdi dir="ltr">{sha}</bdi>)', "prov_set": "{s}: גרסת המערך {r}",
  "outputs_cc0": "קובצי הפלט מתפרסמים ב־CC0.", "history_link": "היסטוריה: שורות שירדו",
  "history_h": "היסטוריה", "history_none": "עדיין לא ירדו שורות.",
  "s1p": "המערכים הפתוחים: תמונות של עמודים ומזהה לכל תמונה. מותר להתאמן עליהם, ובהגשה מצהירים על כל מערך אם עשיתם זאת.",
  "s2p": "מריצים את המערכת על כל תמונה ושומרים את הקריאה המלאה בסדר הקריאה שלה: קובץ JSONL אחד לכל מערך, שורה לכל מזהה תמונה, כל מזהה פעם אחת. קובץ נוסף, system.json, מתאר את המערכת.",
  "s3p": "ב־Space מעלים את קובצי הפלט ואת system.json (עד 20 MB לקובץ, עד שלוש העלאות ביום לכל מגיש). הפרטים שיופיעו בטבלה:",
  "s3fields": ["שם וגרסה", "פתוחה, חינמית־סגורה או בתשלום", "מקומית או בענן", "הגדרות ופקודה או קונטיינר", "הצהרה על כל מערך: אומנה, לא אומנה או לא ידוע", "שם המגיש או הארגון", "אישור שהפלט ב־CC0"],
  "after_list": ["ה־Space בודק את הפורמט ומנקד בסקריפט הציבורי; תוצאה לא תקינה נדחית עם הסיבה.", "אחרי בדיקה קצרה השורה נכנסת לטבלה כ״דיווח עצמי״, עם התאריך ושם המגיש.", "אנחנו מנסים לשחזר אותה תוך 14 ימים. אם שחזרנו, היא מקבלת ✓ אומת; אם סירבנו או נכשלנו, היא מסומנת ״לא אומת״."],
  "rules_list": ["שורה אחת לכל גרסה של מערכת בכל מערך. הגשה חוזרת לפני האימות מחליפה את השורה; גרסה חדשה היא שורה חדשה.", "ההצהרה על אימון חובה לכל מערך: ״אומנה״ מוצגת ולא מדורגת, ללא סימן כחול; ״לא ידוע״ מוצגת כך.", "שורה יורדת אם השחזור נכשל, אם ההצהרה הוכחה כוזבת, אם הפלט אינו של המערכת שהוצהרה, לבקשת המגיש, בתלונת זכויות או כשהקובץ הפר את הכללים. הסיבה והתאריך מופיעים בהיסטוריה.", "קובצי הפלט מתפרסמים ב־CC0."],
})
T["en"].update({
  "metric": "<b>The measure:</b> character errors including reading order (lower is better). Sorted by average rank; any column can be sorted.",
  "metric_line": "On {s}: line character errors.",
  "caveat": 'These are open sets, so no row here is evidence of performance on unseen pages. Results on sealed sets are on the <a href="benchmarks.html">benchmarks page</a>.',
  "trained_flag": "trained", "trained_flag_title": "Declared trained on this set: shown, not ranked",
  "training_unknown": "training unknown",
  "metric_single": "<b>The measure:</b> character error rate including reading order (lower is better). Ranked rows are sorted by character error rate.",
  "caption_single": "Open leaderboard results: character error rate",
  "ours": "ours", "run_by_us": "run by HeOCR", "self_reported": "self-reported", "self_reported_long": "Self-reported: not reproduced yet",
  "trained": {"yes": "Yes (not ranked on this set)", "no": "No", "unknown": "Not known"},
  "verified_word": "verified", "legend_ok": "Verified: we reproduced the result ourselves",
  "n_verified_yes": "Reproduced by the HeOCR team on {d}",
  "prov_script": 'Scoring script {v} (SHA-256 <bdi dir="ltr">{sha}</bdi>)', "prov_set": "{s}: set release {r}",
  "outputs_cc0": "Output files are published under CC0.", "history_link": "History: rows that came down",
  "history_h": "History", "history_none": "No row has come down yet.",
  "s1p": "The open sets: page images with an id for each image. You may train on them; the submission asks you to declare, for each set, whether you did.",
  "s2p": "Run your system on every image and save its whole reading, in its own reading order: one JSONL file per set, one line per image id, every id once. A second file, system.json, describes the system.",
  "s3p": "In the Space, upload the output files and system.json (up to 20 MB per file, at most three uploads a day per submitter). The details that appear in the table:",
  "s3fields": ["Name and version", "Open, free-closed or paid", "Local or cloud", "Settings and command or container", "A declaration per set: trained, not trained or not known", "Submitter or organisation", "Confirmation that the output is CC0"],
  "after_list": ["The Space checks the format and scores with the public script; a malformed file is refused with the reason.", "After a short check the row enters the table as “self-reported”, with the date and who submitted it.", "We try to reproduce it within 14 days. If we do, it gets ✓ verified; if we decline or fail, it is marked “not verified”."],
  "rules_list": ["One row per system version per set. A resubmission before verification replaces the row; a new version is a new row.", "The training declaration is mandatory for every set: “trained” is shown and not ranked, with no blue mark; “not known” is shown as such.", "A row comes down if its reproduction fails, if its declaration is shown false, if the output is not from the declared system, at the submitter's request, on a rights complaint, or if the file broke the rules. The reason and date are in the history.", "Output files are published under CC0."],
})

T["he"].update({
  "s_lede": "כדי להגיש מערכת זיהוי טקסט, מורידים את גרסת המערך שמופיעה בטבלה, מריצים את המערכת ושולחים את הפלט לבדיקה.",
  "bottom_sub": "מורידים את המערך, מריצים את המערכת ושולחים את הפלט בטופס.",
  "s1p": "ההגשה הראשונה היא ל־P-mod-open v0.1. הורידו את התמונות ואת רשימת הקבצים של הגרסה הזו, ובדקו את סכומי הביקורת ב־SHA256SUMS. שמות קובצי הפלט מבוססים על מזהי התמונות ברשימה.",
  "s1go": "גרסת המערך ב־Hugging Face",
  "s1zenodo": "עותק ב־Zenodo",
  "s1pending": "קישורי הגרסה יופיעו כאן לאחר אישור הקבצים.",
  "s2p": "הריצו את המערכת על כל תמונה ושמרו את הפלט המלא בסדר הקריאה של המערכת. הכינו קובץ טקסט בקידוד UTF-8 לכל מזהה תמונה והכניסו את הקבצים ישירות ל־ZIP, בלי תיקיית מעטפת.",
  "zip_example": "submission.zip\n  <image-id-1>.txt\n  <image-id-2>.txt",
  "zip_rules": "עד 20 MB ל־ZIP, עם קובץ אחד לכל מזהה לכל היותר. תמונה שלא הוגש עבורה קובץ מנוקדת כפלט ריק. מזהים לא מוכרים, כפילויות וקבצים שאינם בפורמט הנדרש גורמים לדחייה.",
  "s3": "העלאה בטופס",
  "s3p": "העלו את ה־ZIP ומלאו את פרטי המערכת בטופס. הטופס יוצר את פרטי ההגשה ומתעלם מקובץ metadata.json בתוך ה־ZIP. אפשר להעלות עד שלוש פעמים ביום.",
  "s3go": "פתיחת טופס ההגשה",
  "s3fields": ["שם וגרסה", "פתוחה, חינמית־סגורה או בתשלום", "מקומית או בענן", "הגדרות", "פקודה או קונטיינר", "הצהרה על כל מערך: אומנה, לא אומנה או לא ידוע", "שם ציבורי של המגיש או הארגון", "הסכמה לפרסום הפלט ב־CC0"],
  "s3soon": "טופס ההגשה עדיין סגור",
  "demo_heading": "דוגמת הגשה עם heocr 0.4.6",
  "demo_intro": "ה־ZIP כולל פלט OCR של שני עמודי תרגול שהמצאנו. אפשר לפתוח אותו כדי לבדוק את המבנה. להגשה בטופס השתמשו בפלט שלכם על תמונות המערך הרשמי.",
  "demo_zip": "הורדת ZIP לדוגמה",
  "demo_sources": "עמודי התרגול:",
  "demo_manifest": "פקודת ההרצה וסכומי הביקורת",
  "after_list": ["הקובץ נבדק ומנוקד בסקריפט הציבורי. תמונות חסרות מנוקדות כפלט ריק. מזהה לא מוכר או חוזר, קובץ נוסף, גודל מעל 20 MB או פורמט שגוי יגרמו לדחייה עם הסבר.", "אחרי בדיקה קצרה השורה נכנסת לטבלה כ״דיווח עצמי״, עם התאריך ושם המגיש.", "אנחנו מנסים לשחזר אותה תוך 14 ימים. תוצאה ששוחזרה מסומנת ״אומת״. ניסיון שנכשל או שלא נערך מסומן ״לא אומת״."],
})
T["en"].update({
  "s_lede": "To submit an OCR system, download the set release listed on the board, run your system and upload the output for review.",
  "bottom_sub": "Download the set, run your system and send the output using the submission form.",
  "s1p": "The first set is P-mod-open v0.1. Download that release’s images and manifest, and verify the files against SHA256SUMS. Use the manifest’s image IDs to name your output files.",
  "s1go": "Set release on Hugging Face",
  "s1zenodo": "Copy on Zenodo",
  "s1pending": "The download links will appear here after release approval.",
  "s2p": "Run your system on each image and save its full output in the system’s reading order. Make one UTF-8 text file per image ID. Put the files directly inside the ZIP, without an enclosing folder.",
  "zip_example": "submission.zip\n  <image-id-1>.txt\n  <image-id-2>.txt",
  "zip_rules": "Use each image ID at most once and keep the ZIP to 20 MB. A missing file scores as empty output. Unknown IDs, duplicates and invalid files cause the upload to be refused.",
  "s3": "Upload using the form",
  "s3p": "Upload the ZIP and enter the system details in the form. The form creates the submission metadata and ignores any metadata.json inside the ZIP. Each submitter can upload up to three times a day.",
  "s3go": "Open the submission form",
  "s3fields": ["Name and version", "Open, free-closed or paid", "Local or cloud", "Settings", "Command or container", "A declaration per set: trained, not trained or not known", "Public name of the submitter or organisation", "Consent to publish the output under CC0"],
  "s3soon": "The submission form is still closed",
  "demo_heading": "Example submission with heocr 0.4.6",
  "demo_intro": "This ZIP contains OCR output from two invented practice pages. Open it to see the file layout. For an actual submission, use your own output on the official set images.",
  "demo_zip": "Download the example ZIP",
  "demo_sources": "Practice pages:",
  "demo_manifest": "Run command and checksums",
  "after_list": ["The upload is checked and scored with the public script. Missing images score as empty output. Uploads with unknown or repeated IDs, extra files, an invalid format or more than 20 MB are refused with a reason.", "After review the row enters the table as “self-reported”, with the date and who submitted it.", "We try to reproduce it within 14 days. Reproduced results are marked “verified”. Failed or declined attempts are marked “not verified”."],
})

ARROW = '<svg class="arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'

def xlink(l, lead, label, href):
    ar = ARROW.replace(' class="arrow"', "")
    return f'<p class="lb-xlink"><span>{T[l][lead]}</span><a href="{href}">{T[l][label]}{ar}</a></p>'




# the dataset cards of the open sets the board uses (eval decides which; add a card id here when a set gets one)
OPEN_SET_DATASETS = ("HeOCR/p-mod-open-v0",)


def chip(l):
    return f'<a class="lb-chip" href="open-leaderboard.html">{T[l]["x_chip"]}</a>'

"""Build the Lab post on generated handwriting (synthetic-handwriting.html, en/synthetic-handwriting.html), linked from the Lab page.

    python3 scripts/build_hw_synthetic.py           # write the pages
    python3 scripts/build_hw_synthetic.py --check   # exit 1 if a page is out of date

Every figure comes from scripts/hw_synthetic.json: aggregate scores only, with no page, line text or writer detail from
the internal development sets. The text quotes the same file, so a changed figure changes the charts, tables and text.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shell  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((Path(__file__).resolve().parent / "hw_synthetic.json").read_text(encoding="utf-8"))
e = html.escape
IVRIT = {r["id"]: r for r in D["ivritai"]}
DEV = {r["id"]: r for r in D["dev"]}
CURVE = ("t0", "t10", "t25", "t50", "t100")
CI_MAX = 40          # the interval chart in the first table runs from 0 to 40%
Y_MAX = 60           # both curve panels share one scale


def pct(v: float) -> str:
    return f'<bdi dir="ltr">{v:.2f}%</bdi>'


def signed(v: float) -> str:
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.2f}"


def num(n: int) -> str:
    return f'<bdi dir="ltr">{n:,}</bdi>'


def rng(ci, fmt="{:.1f}") -> str:
    return f'<bdi dir="ltr">{fmt.format(ci[0])}–{fmt.format(ci[1])}</bdi>'


def rng_signed(ci) -> str:
    return f'<bdi dir="ltr">{signed(ci[0])} … {signed(ci[1])}</bdi>'


def pair(vals) -> str:
    return '<bdi dir="ltr">' + " / ".join(f"{v:.2f}" for v in vals) + "</bdi>"


T10 = sum(DEV["t10"]["pinkas"]) / len(DEV["t10"]["pinkas"])
S, V, T100 = IVRIT["synth"], IVRIT["v14a"], IVRIT["tuned"]

T = {
    "en": {
        "title": "Can a reader learn handwriting without real handwritten lines?",
        "desc": "We trained a Hebrew handwriting reader on computer-generated lines only, then added a few real ones. Results on present-day and old handwriting, with the limits.",
        "lede": (f"We trained one on {num(D['generated_lines'])} computer-generated lines and no real handwritten lines. On a public benchmark of present-day handwriting "
                 f"it made fewer character errors than our current reader: {pct(S['cer'])} against {pct(V['cer'])}. On old community registers it got more than half of the characters wrong."),
        "status": "Experimental. These are research models, and they are not in the app. One of them, “Generated lines, then 971 real lines”, is on Hugging Face as heocr-reader-handwriting-experimental v0.1. “Our current reader” here is v1.4A. It’s on Hugging Face as heocr-reader-handwriting v1.4, but the app still uses v1.2. It learned from real and generated lines together, and began on real handwriting in other languages.",
        "h_today": "Present-day handwriting",
        "p_today": (f"The ivrit.ai benchmark has 225 handwritten lines in phone photos, by ten writers with one page each. We read it once per reader. After the generated lines alone, "
                    f"we trained the same reader further with {D['real_lines']} real lines mixed in, and it improved again, in characters and in words."),
        "th_reader": "Reader", "th_cer": "Character errors", "th_ci": "95% interval", "th_wer": "Word errors",
        "names": {"v14a": "Our current reader (v1.4A)", "synth": "Generated lines only", "tuned": f"Generated lines, then {D['real_lines']} real lines"},
        "short": {"v14a": "our current reader", "synth": "generated only", "tuned": f"with {D['real_lines']} real lines"},
        "diff_cap": "Differences, in points", "minus": "{a} minus {b}",
        "p_mind": "Two things to keep in mind: the mix of the newest generated lines was shaped by our own description of this benchmark’s conditions, so part of the gain may come from that. And some generated lines are faulty, so this isn’t the best that generated lines can do.",
        "p_diff": "Below zero means fewer errors. When the whole interval is on one side of zero, we count the difference as shown. For words, the reader trained on generated lines only shows no difference from our current reader.",
        "h_old": "Old handwriting, and one child",
        "p_old": (f"We also read two internal development sets, the kind we use to choose models. One is 156 lines from 5 pages of old community registers (the Pinkas dataset). "
                  f"The other is 86 lines by one child. On the registers, generated lines alone are not enough: {pct(DEV['synth']['pinkas'][0])} character errors, against {pct(DEV['v14a']['pinkas'][0])} for our current reader. "
                  f"Adding {DEV['t10']['real']} real lines brings that to about {T10:.0f}%, and each further step adds less. All stay behind our current reader."),
        "corrected_old": "<strong>Corrected on 25 December 2026:</strong> 25 of the 156 lines had a mistake in our reference text, almost always in the word order, which made every reader’s error rate on the registers look higher than it is. No conclusion changes.",
        "legend": ["Generated lines, then real ones (the line is the mean of two trainings, the dots are each one)", "Real lines only, no generated lines", "Our current reader (v1.4A)"],
        "pinkas_h": "Old registers", "pinkas_n": "5 pages, 156 lines", "child_h": "One child’s writing", "child_n": "one child, 86 lines",
        "y": "Character errors, %; lower is better", "x": "real lines added in training", "x_real": "real only",
        "read": "Point at a value, or move to it with Tab.",
        "tip_curve": "character errors with {n} real lines (two trainings)", "tip_real": "character errors with {n} real lines and no generated ones",
        "lab_ref": "current reader", "lab_curve": "generated, then real", "lab_real": "real only",
        "learn": [
            f"<strong>On the registers, the generated lines added nothing we can see.</strong> A reader trained only on the {D['real_lines']} real lines does about as well there ({pct(DEV['realonly']['pinkas'][0])}).",
            f"<strong>On the child’s writing it is the other way round.</strong> That reader gets {pct(DEV['realonly']['child'][0])} wrong, and every reader that began with generated lines gets 19% to 22%.",
            "<strong>The curve for the child is not clear.</strong> Two trainings of the same point differ by up to 1.6 points, as much as the gaps between the points.",
            f"<strong>On the registers it’s the real lines that help, not the extra training.</strong> The same extra steps without any real line left the score there where it was ({pair(DEV['t0']['pinkas'])}).",
        ],
        "all": "All figures for the two development sets",
        "th_real": "Real lines", "th_p": "Registers, %", "th_pd": "Minus v1.4A", "th_pci": "95% interval", "th_c": "Child, %", "th_cd": "Minus v1.4A",
        "dev_names": {"v14a": "Our current reader (v1.4A)", "synth": "Generated lines only", "t0": "Same extra steps, no real lines", "t10": "10% of the real lines", "t25": "25%", "t50": "50%", "t100": "All the real lines",
                      "realonly": "Real lines only, no generated lines"},
        "all_note": "Two figures are two trainings with different random seeds. The interval draws whole pages and averages the two trainings. The child’s set has no interval: one child can’t give one.",
        "h_limits": "What this doesn’t show",
        "limits": [
            "<strong>Part of the gain may come from a match we built in.</strong> The mix of the newest generated lines was shaped by our own description of the ivrit.ai benchmark’s conditions. The people who made the lines didn’t open the benchmark. We can’t tell how much this helped.",
            "<strong>It is ten writers with one page each,</strong> so it says nothing about handwriting in general. Adults writing today beyond this benchmark are still to be tested, on new writers.",
            "<strong>The benchmark figures come from one training of each reader.</strong> Chance between trainings is not measured there.",
            f"<strong>The register curve is partly learning that kind of writing.</strong> {D['real_pinkas']} of the {D['real_lines']} real lines come from other pages of the same registers. Our current reader also trained on other pages of them.",
            f"<strong>“Real lines only” is not what real data is worth.</strong> That reader had fewer training steps and very few lines. It shows only what these {D['real_lines']} lines give alone.",
            "<strong>We don’t claim that some share of real lines is enough,</strong> and we don’t call any point of the curve the best.",
            "<strong>Some generated lines are faulty.</strong> By a rough estimate that we haven’t measured, about 10 in 100 of the newest lines may still have a misread letter: a letter that looks like a different one from the letter in the text. Some of the older lines are faulty too.",
            "<strong>More than half of the generated lines are older, and to our eyes weaker.</strong> They come from our earlier generators and from plain renders of handwriting fonts, and to us they look less like real handwriting than the newest lines. Replacing them may give a better reader. We haven’t tested that.",
        ],
        "h_how": "How we did it",
        "how": [
            f"<strong>Generated lines: {num(D['generated_lines'])}.</strong> {num(D['batches']['letters'])} came from our two earlier generators, {num(D['batches']['open_fonts'])} were written in open handwriting fonts, and {num(D['batches']['newest'])} came from our newest generator, which uses handwriting fonts and blends of two fonts.",
            f"<strong>Training:</strong> {num(D['steps'])} steps from random weights, with no earlier model as a start.",
            f"<strong>Real lines: {D['real_lines']}.</strong> {D['real_pinkas']} from the Pinkas dataset and {D['real_today']} by {D['real_today_writers']} people writing today. We added 10%, 25%, 50% and all of them, with two trainings at each step.",
            "<strong>Rules set in advance:</strong> each comparison was written down before we read the new readers’ figures. The development sets were used to look at the curve, not to choose a winner.",
            "<strong>Reading:</strong> all readers use a letter model and a word list to choose between likely readings. On ivrit.ai all three used the same, older letter model, which also learned from the texts of the public CHURRO dataset. The benchmark’s own correct texts may be public too.",
        ],
        "samples": "Three lines from a test version of our newest generator, made a few hours before the version used in this experiment. No person wrote them, and this reader didn’t train on these three.",
        "alt": "Generated line of Hebrew handwriting: ",
        "h_credit": "Whose letters these are",
        "credit": [
            "“No real handwritten lines” doesn’t mean no real handwriting. Real people’s letters are behind the generated lines:",
        ],
        "credits": [
            '<strong>Letters of 15 writers:</strong> Arie Shaus (Tel Aviv University), <a href="https://doi.org/10.6084/m9.figshare.11423352.v1">Modern Hebrew dataset</a>, CC BY 4.0. We cut out, cleaned and resized the letters and joined them into new lines.',
            '<strong>119 fonts:</strong> the <a href="https://www.ot-hayim.co.il/en/">Ot.Hayim</a> project, fonts from the handwriting of people killed on 7 October 2023 and in the war that followed. We thank the project and the families.',
            "<strong>Drawn letters:</strong> in some of the older lines, a model that learned from these letters and fonts drew the letters.",
            "<strong>Open fonts:</strong> Gveret Levin (AlefAlefAlef), Playpen Sans Hebrew (TypeTogether), Miri (Elad Mizrahi and Miri Kosov), Solitreo (the Solitreo Project Authors) and Culmus fonts (Maxim Iorsh).",
            '<strong>Real lines and the register pages:</strong> <a href="https://doi.org/10.5281/zenodo.3569694">The Pinkas Dataset</a>, Irina Rabaev, Berat Kurar Barakat and Jihad El-Sana, CC BY 4.0, and people who gave us their handwriting.',
            '<strong>Benchmark:</strong> <a href="https://huggingface.co/datasets/ivrit-ai/hebrew-handwriting-ocr-benchmark">ivrit.ai hebrew-handwriting-ocr-benchmark</a>.',
        ],
        "influence": "An earlier reader of ours, which did learn from real lines, helped choose which letters to use. And our line finder, which learned from real pages, cut out the newest lines. So this reader never saw a real handwritten line in training, but it isn’t free of their influence.",
        "more": 'Two sets of our generated lines are public, for training only: <a href="https://huggingface.co/datasets/HeOCR/hebrew-handwriting-synthetic-lines-v1">older lines</a> and <a href="https://huggingface.co/datasets/HeOCR/hebrew-handwriting-synthetic-lines-v2">newer lines</a>. The newer lines come from a later version of the generator than the one used here, and this reader didn’t learn from them. The released readers are on the <a href="benchmarks.html">benchmarks page</a>.',
        "date": "24 December 2026",
        "corrected": "<strong>Corrected on 25 December 2026:</strong> our reader put marks and numbers from the end of a line at its start. We scored the same readings again in the right order. For one of the 675 lines (the 225 ivrit.ai lines, read by three readers) we used the text from the original run.",
    },
    "he": {
        "title": "האם אפשר ללמד מודל לקרוא כתב יד בלי שורות אמיתיות?",
        "desc": "אימנו מודל לקריאת כתב יד עברי רק על שורות שנוצרו במחשב, ואז הוספנו מעט שורות אמיתיות. התוצאות על כתב יד של היום ועל כתב יד ישן, והמגבלות.",
        "lede": (f"אימנו מודל כזה על {num(D['generated_lines'])} שורות שנוצרו במחשב, בלי אף שורה אמיתית בכתב יד. במבחן פומבי של כתב יד בן ימינו "
                 f"הוא טעה בפחות תווים מהקורא הנוכחי שלנו: {pct(S['cer'])} לעומת {pct(V['cer'])}. בפנקסי קהילה ישנים הוא טעה ביותר ממחצית התווים."),
        "status": "ניסיוני. אלה מודלים למחקר, והם לא באפליקציה. אחד מהם, „שורות שנוצרו במחשב, ואז 971 שורות אמיתיות”, נמצא ב־Hugging Face בשם heocr-reader-handwriting-experimental v0.1. „הקורא הנוכחי שלנו” כאן הוא v1.4A. הוא נמצא ב־Hugging Face בשם heocr-reader-handwriting v1.4, אבל האפליקציה עדיין משתמשת ב־v1.2. הוא התאמן על שורות אמיתיות ועל שורות שנוצרו במחשב גם יחד, והתחיל מכתב יד אמיתי בשפות אחרות.",
        "h_today": "כתב יד בן ימינו",
        "p_today": (f"במבחן של ivrit.ai יש 225 שורות בכתב יד בצילומי טלפון, מאת עשרה כותבים, עמוד אחד לכל כותב. כל קורא קרא אותו פעם אחת. אחרי האימון על השורות שנוצרו במחשב "
                    f"המשכנו לאמן את אותו קורא עם {D['real_lines']} שורות אמיתיות בתערובת, והוא השתפר שוב, גם בתווים וגם במילים."),
        "th_reader": "קורא", "th_cer": "שגיאות תווים", "th_ci": "רווח סמך 95%", "th_wer": "שגיאות מילים",
        "names": {"v14a": "הקורא הנוכחי שלנו (v1.4A)", "synth": "רק שורות שנוצרו במחשב", "tuned": f"שורות שנוצרו במחשב, ואז {D['real_lines']} שורות אמיתיות"},
        "short": {"v14a": "הקורא הנוכחי", "synth": "רק שורות שנוצרו", "tuned": f"עם {D['real_lines']} שורות אמיתיות"},
        "diff_cap": "הפרשים, בנקודות האחוז", "minus": "{a} פחות {b}",
        "p_mind": "שני דברים שחשוב לזכור: תערובת השורות החדשות ביותר נקבעה לפי תיאור שלנו של התנאים במבחן הזה, וייתכן שחלק מהשיפור נובע מכך. וחלק מהשורות שנוצרו במחשב פגומות, ולכן זה לא המיטב שאפשר להשיג משורות כאלה.",
        "p_diff": "מספר מתחת לאפס פירושו פחות שגיאות. כשכל רווח הסמך נמצא בצד אחד של האפס, אנחנו מתייחסים להפרש כאל הפרש ברור. במילים לא נמצא הפרש בין הקורא שלמד רק משורות שנוצרו במחשב לבין הקורא הנוכחי שלנו.",
        "h_old": "כתב יד ישן, וילד או ילדה אחת",
        "p_old": (f"קראנו גם שתי קבוצות פיתוח פנימיות, מהסוג שמשמש אותנו לבחירת מודלים. האחת היא 156 שורות מ־5 עמודים של פנקסי קהילה ישנים (מאגר Pinkas). "
                  f"השנייה היא 86 שורות בכתב ידו של ילד אחד או ילדה אחת. בפנקסים השורות שנוצרו במחשב לא מספיקות לבדן: {pct(DEV['synth']['pinkas'][0])} שגיאות תווים, לעומת {pct(DEV['v14a']['pinkas'][0])} לקורא הנוכחי שלנו. "
                  f"עם {DEV['t10']['real']} שורות אמיתיות השגיאה יורדת לכ־{T10:.0f}%, וכל תוספת נוספת עוזרת פחות מקודמתה. כולם נשארים מאחורי הקורא הנוכחי."),
        "corrected_old": "<strong>תוקן ב־25 בדצמבר 2026:</strong> ב־25 מתוך 156 השורות הייתה טעות בטקסט הנכון שלנו, כמעט תמיד בסדר המילים, ולכן שיעור השגיאות של כל הקוראים בפנקסים נראה גבוה ממה שהוא באמת. אף מסקנה לא השתנתה.",
        "legend": ["שורות שנוצרו במחשב ואז שורות אמיתיות (הקו הוא ממוצע של שני אימונים, הנקודות הן כל אימון לבדו)", "רק שורות אמיתיות, בלי שורות שנוצרו במחשב", "הקורא הנוכחי שלנו (v1.4A)"],
        "pinkas_h": "פנקסים ישנים", "pinkas_n": "5 עמודים, 156 שורות", "child_h": "כתב יד של ילד או ילדה", "child_n": "כותב או כותבת אחת, 86 שורות",
        "y": "שגיאות תווים באחוזים; נמוך יותר עדיף", "x": "שורות אמיתיות שנוספו באימון", "x_real": "רק אמיתיות",
        "read": "אפשר להצביע על ערך, או לעבור אליו עם Tab.",
        "tip_curve": "שגיאות תווים עם {n} שורות אמיתיות (שני אימונים)", "tip_real": "שגיאות תווים עם {n} שורות אמיתיות ובלי שורות שנוצרו במחשב",
        "lab_ref": "הקורא הנוכחי", "lab_curve": "נוצרו במחשב, ואז אמיתיות", "lab_real": "רק אמיתיות",
        "learn": [
            f"<strong>בפנקסים השורות שנוצרו במחשב לא הוסיפו דבר שאפשר לראות.</strong> קורא שלמד רק מ־{D['real_lines']} השורות האמיתיות מצליח שם בערך באותה מידה ({pct(DEV['realonly']['pinkas'][0])}).",
            f"<strong>בכתב היד של הילד או הילדה המצב הפוך.</strong> אותו קורא טועה ב־{pct(DEV['realonly']['child'][0])} מהתווים, וכל קורא שהתחיל משורות שנוצרו במחשב טועה ב־19% עד 22%.",
            "<strong>העקומה בקבוצה הזאת אינה ברורה.</strong> שני אימונים של אותה נקודה נבדלים בעד 1.6 נקודות האחוז, כמו הפערים בין הנקודות.",
            f"<strong>בפנקסים השורות האמיתיות הן שעוזרות, לא האימון הנוסף.</strong> אותם צעדי אימון נוספים בלי אף שורה אמיתית השאירו שם את התוצאה במקומה ({pair(DEV['t0']['pinkas'])}).",
        ],
        "all": "כל המספרים של שתי קבוצות הפיתוח",
        "th_real": "שורות אמיתיות", "th_p": "פנקסים, %", "th_pd": "פחות v1.4A", "th_pci": "רווח סמך 95%", "th_c": "ילד או ילדה, %", "th_cd": "פחות v1.4A",
        "dev_names": {"v14a": "הקורא הנוכחי שלנו (v1.4A)", "synth": "רק שורות שנוצרו במחשב", "t0": "אותם צעדים נוספים, בלי שורות אמיתיות", "t10": "10% מהשורות האמיתיות", "t25": "25%", "t50": "50%", "t100": "כל השורות האמיתיות",
                      "realonly": "רק שורות אמיתיות, בלי שורות שנוצרו במחשב"},
        "all_note": "שני מספרים הם שני אימונים עם זרעים אקראיים שונים. רווח הסמך דוגם עמודים שלמים וממצע את שני האימונים. לקבוצה של הילד או הילדה אין רווח סמך: אי אפשר לחשב אותו מכותב אחד או מכותבת אחת.",
        "h_limits": "מה התוצאות לא מראות",
        "limits": [
            "<strong>חלק מהשיפור יכול לנבוע מהתאמה שיצרנו בעצמנו.</strong> תערובת השורות החדשות ביותר נקבעה לפי תיאור שלנו של התנאים במבחן של ivrit.ai. מי שיצרו את השורות לא פתחו את המבחן. איננו יודעים כמה זה עזר.",
            "<strong>אלה עשרה כותבים עם עמוד אחד לכל אחד,</strong> ולכן אי אפשר ללמוד מכאן על כתב יד בכלל. את כתב ידם של מבוגרים בני ימינו מחוץ למבחן הזה עוד נבדוק, על כותבים חדשים.",
            "<strong>המספרים במבחן הפומבי הם מאימון אחד של כל קורא.</strong> המקריות שבין אימון לאימון לא נמדדה שם.",
            f"<strong>העקומה בפנקסים היא בחלקה למידה של סוג הכתב הזה.</strong> {D['real_pinkas']} מתוך {D['real_lines']} השורות האמיתיות באות מעמודים אחרים של אותם פנקסים. גם הקורא הנוכחי שלנו התאמן על עמודים אחרים שלהם.",
            f"<strong>„רק שורות אמיתיות” לא מודד כמה שווים נתונים אמיתיים.</strong> הקורא הזה קיבל פחות צעדי אימון ומעט מאוד שורות. הוא מראה רק מה נותנות {D['real_lines']} השורות האלה לבדן.",
            "<strong>איננו טוענים ששיעור מסוים של שורות אמיתיות מספיק,</strong> ואיננו מכריזים על אף נקודה בעקומה כטובה ביותר.",
            "<strong>חלק מהשורות שנוצרו במחשב פגומות.</strong> לפי הערכה גסה שלא מדדנו, בכ־10 מכל 100 מהשורות החדשות ביותר עדיין יכולה להיות אות שנקראת לא נכון: אות שנראית כמו אות אחרת מזו שבטקסט. גם חלק מהשורות הישנות יותר פגומות.",
            "<strong>יותר ממחצית השורות שנוצרו במחשב ישנות יותר, ולעינינו גם חלשות יותר.</strong> הן באות מהמחוללים הקודמים שלנו ומהדפסה פשוטה בגופני כתב יד, והן נראות לנו פחות דומות לכתב יד אמיתי מהשורות החדשות ביותר. ייתכן שהחלפתן תיתן קורא טוב יותר. לא בדקנו זאת.",
        ],
        "h_how": "איך עשינו את זה",
        "how": [
            f"<strong>שורות שנוצרו במחשב: {num(D['generated_lines'])}.</strong> {num(D['batches']['letters'])} משני המחוללים הקודמים שלנו, {num(D['batches']['open_fonts'])} בגופני כתב יד פתוחים, ו־{num(D['batches']['newest'])} מהמחולל החדש ביותר שלנו, שמשתמש בגופני כתב יד ובמיזוג של שני גופנים.",
            f"<strong>האימון:</strong> {num(D['steps'])} צעדים ממשקלים אקראיים, בלי מודל קודם כנקודת פתיחה.",
            f"<strong>שורות אמיתיות: {D['real_lines']}.</strong> {D['real_pinkas']} ממאגר Pinkas ו־{D['real_today']} מאת {D['real_today_writers']} אנשים שכותבים היום. הוספנו 10%, 25%, 50% ואת כולן, עם שני אימונים בכל שלב.",
            "<strong>כללים שנקבעו מראש:</strong> כל השוואה נכתבה לפני שקראנו את המספרים של הקוראים החדשים. קבוצות הפיתוח שימשו להסתכל על העקומה, לא לבחור מנצח.",
            "<strong>הקריאה:</strong> כל הקוראים משתמשים במודל אותיות וברשימת מילים כדי לבחור בין קריאות אפשריות. במבחן של ivrit.ai שלושתם השתמשו באותו מודל אותיות ישן יותר, שלמד גם מהטקסטים של המאגר הפומבי CHURRO. ייתכן שגם הטקסטים הנכונים של המבחן עצמו פומביים.",
        ],
        "samples": "שלוש שורות מגרסת ניסיון של המחולל החדש ביותר שלנו, שנוצרו כמה שעות לפני הגרסה ששימשה בניסוי הזה. אף אדם לא כתב אותן, והקורא הזה לא התאמן על שלוש השורות האלה.",
        "alt": "שורה בכתב יד עברי שנוצרה במחשב: ",
        "h_credit": "של מי האותיות",
        "credit": [
            "„בלי שורות אמיתיות” אינו „בלי כתב יד אמיתי”. מאחורי השורות שנוצרו במחשב יש אותיות של אנשים אמיתיים:",
        ],
        "credits": [
            '<strong>אותיות של 15 כותבים:</strong> Arie Shaus (אוניברסיטת תל אביב), <a href="https://doi.org/10.6084/m9.figshare.11423352.v1">Modern Hebrew dataset</a>, ‏CC BY 4.0. האותיות נחתכו, נוקו, שונו בגודלן וחוברו לשורות חדשות.',
            '<strong>119 גופנים:</strong> מיזם <a href="https://www.ot-hayim.co.il/">אות.חיים</a>, גופנים מכתב ידם של הנרצחים והנופלים ב־7 באוקטובר 2023 ובמלחמה שאחריו. תודה למיזם ולמשפחות.',
            "<strong>אותיות מצוירות:</strong> בחלק מהשורות הישנות יותר, מודל שלמד מהאותיות ומהגופנים האלה צייר את האותיות.",
            "<strong>גופנים פתוחים:</strong> גברת לוין (AlefAlefAlef), ‏Playpen Sans Hebrew ‏(TypeTogether), ‏Miri ‏(Elad Mizrahi ו־Miri Kosov), ‏Solitreo ‏(the Solitreo Project Authors) וגופנים של Culmus ‏(Maxim Iorsh).",
            '<strong>השורות האמיתיות ועמודי הפנקסים:</strong> <a href="https://doi.org/10.5281/zenodo.3569694">The Pinkas Dataset</a>, ‏Irina Rabaev, ‏Berat Kurar Barakat ו־Jihad El-Sana, ‏CC BY 4.0, ואנשים שמסרו לנו את כתב ידם.',
            '<strong>המבחן הפומבי:</strong> <a href="https://huggingface.co/datasets/ivrit-ai/hebrew-handwriting-ocr-benchmark">ivrit.ai hebrew-handwriting-ocr-benchmark</a>.',
        ],
        "influence": "קורא קודם שלנו, שכן התאמן על שורות אמיתיות, עזר לבחור באילו אותיות להשתמש. וכלי איתור השורות שלנו, שהתאמן על עמודים אמיתיים, חתך את השורות החדשות ביותר. לכן הקורא הזה לא ראה באימון אף שורה אמיתית בכתב יד, אבל הוא לא חף מהשפעתן.",
        "more": 'שני מאגרים של שורות שיצרנו במחשב פתוחים לציבור, לאימון בלבד: <a href="https://huggingface.co/datasets/HeOCR/hebrew-handwriting-synthetic-lines-v1">שורות ישנות יותר</a> ו<a href="https://huggingface.co/datasets/HeOCR/hebrew-handwriting-synthetic-lines-v2">שורות חדשות יותר</a>. השורות החדשות נוצרו בגרסה מאוחרת יותר של המחולל מזו ששימשה כאן, והקורא הזה לא למד מהן. הקוראים ששחררנו מופיעים ב<a href="benchmarks.html">עמוד מדדי הביצועים</a>.',
        "date": "24 בדצמבר 2026",
        "corrected": "<strong>תוקן ב־25 בדצמבר 2026:</strong> הקורא שלנו שם בתחילת השורה סימנים ומספרים שמקומם בסופה. חישבנו מחדש את הציונים של אותן קריאות, בסדר הנכון. בשורה אחת מתוך 675 (225 השורות של ivrit.ai, בשלושה קוראים) השתמשנו בטקסט מההרצה המקורית.",
    },
}
SAMPLES = (("generated-line-1.png", "הוא מכלכלם, מלמד את בניהם, מרפא את חוליה.", 939, 108), ("generated-line-2.png", "רעידת האדמה לא תבחר רק בגוש דן, אלא היא יכולה לפגוע בכל האזרחים.", 1280, 98), ("generated-line-3.png", "ואתה צודק גם שהיו ניסיונות לנצל את המצב, אם זה בפירות ואם זה בירקות.", 1280, 77))


def ivrit_table(t: dict) -> str:
    w = [f'<div class="tablewrap"><table class="hs-ivrit">\n<thead><tr><th scope="col">{t["th_reader"]}</th><th scope="col" class="num">{t["th_cer"]}</th>'
         f'<th scope="col"><div class="hs-scale" dir="ltr"><span>0</span><span>{CI_MAX // 2}%</span><span>{CI_MAX}%</span></div></th>'
         f'<th scope="col" class="num">{t["th_ci"]}</th><th scope="col" class="num">{t["th_wer"]}</th><th scope="col" class="num">{t["th_ci"]}</th></tr></thead>\n<tbody>\n']
    for r in D["ivritai"]:
        lo, hi = r["cer_ci"]
        f = 100 / CI_MAX
        w.append(f'<tr class="hs-{r["id"]}"><th scope="row">{t["names"][r["id"]]}</th><td class="num"><strong>{pct(r["cer"])}</strong></td>'
                 f'<td class="hs-ci"><div class="hs-track" dir="ltr" aria-hidden="true"><span class="hs-range" style="left:{lo * f:.2f}%;width:{(hi - lo) * f:.2f}%"></span>'
                 f'<span class="hs-point" style="left:{r["cer"] * f:.2f}%"></span></div></td>'
                 f'<td class="num">{rng(r["cer_ci"])}</td><td class="num">{pct(r["wer"])}</td><td class="num">{rng(r["wer_ci"])}</td></tr>\n')
    w.append("</tbody></table></div>\n")
    return "".join(w)


def diff_table(t: dict) -> str:
    w = [f'<div class="tablewrap"><table>\n<thead><tr><th scope="col">{t["diff_cap"]}</th><th scope="col" class="num">{t["th_cer"]}</th><th scope="col" class="num">{t["th_ci"]}</th>'
         f'<th scope="col" class="num">{t["th_wer"]}</th><th scope="col" class="num">{t["th_ci"]}</th></tr></thead>\n<tbody>\n']
    for r in D["ivritai_diff"]:
        name = t["minus"].format(a=t["short"][r["a"]], b=t["short"][r["b"]])
        w.append(f'<tr><th scope="row">{name[0].upper() + name[1:]}</th><td class="num"><bdi dir="ltr">{signed(r["cer"])}</bdi></td><td class="num">{rng_signed(r["cer_ci"])}</td>'
                 f'<td class="num"><bdi dir="ltr">{signed(r["wer"])}</bdi></td><td class="num">{rng_signed(r["wer_ci"])}</td></tr>\n')
    w.append("</tbody></table></div>\n")
    return "".join(w)


def dev_table(t: dict) -> str:
    dash = "–"
    w = [f'<div class="tablewrap"><table>\n<thead><tr><th scope="col">{t["th_reader"]}</th>'
         + "".join(f'<th scope="col" class="num">{t[k]}</th>' for k in ("th_real", "th_p", "th_pd", "th_pci", "th_c", "th_cd")) + "</tr></thead>\n<tbody>\n"]
    for r in D["dev"]:
        d = lambda k: f'<bdi dir="ltr">{signed(r[k])}</bdi>' if k in r else dash  # noqa: E731
        w.append(f'<tr><th scope="row">{t["dev_names"][r["id"]]}</th><td class="num">{dash if r["real"] is None else r["real"]}</td><td class="num">{pair(r["pinkas"])}</td>'
                 f'<td class="num">{d("pinkas_diff")}</td><td class="num">{rng_signed(r["pinkas_ci"]) if "pinkas_ci" in r else dash}</td>'
                 f'<td class="num">{pair(r["child"])}</td><td class="num">{d("child_diff")}</td></tr>\n')
    w.append("</tbody></table></div>\n")
    return "".join(w)


def panel(t: dict, key: str, head: str, sub: str) -> str:
    """One learning curve. The page's Hebrew labels sit in an SVG that runs left to right, so each is isolated."""
    W, H, L, R, TOP, BOT = 460, 300, 34, 372, 14, 250
    x = lambda n: L + 10 + (R - L - 10) * n / D["real_lines"]  # noqa: E731
    y = lambda v: BOT - (BOT - TOP) * v / Y_MAX                 # noqa: E731
    xr = 424
    iso = lambda s: f"\u2068{e(s)}\u2069"                       # noqa: E731
    mean = lambda vals: sum(vals) / len(vals)                   # noqa: E731
    w = [f'<div class="hs-panel"><h3>{head}</h3><p class="note">{sub}</p>\n<svg viewBox="0 0 {W} {H}" direction="ltr" role="group" aria-label="{e(head)}. {e(t["y"])}">']
    for v in range(0, Y_MAX + 1, 20):
        w.append(f'<line class="{"hs-base" if v == 0 else "hs-grid"}" x1="{L}" x2="{W}" y1="{y(v):.1f}" y2="{y(v):.1f}"/><text x="{L - 8}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    ref = DEV["v14a"][key][0]
    w.append(f'<line class="hs-refline" x1="{L}" x2="{W}" y1="{y(ref):.1f}" y2="{y(ref):.1f}"/>')
    pts = [(x(DEV[i]["real"]), DEV[i][key], DEV[i]["real"]) for i in CURVE]
    w.append('<polyline class="hs-curve" points="' + " ".join(f"{a:.1f},{y(mean(v)):.1f}" for a, v, _ in pts) + '"/>')
    for a, v, n in pts:
        w += [f'<circle class="hs-dot" cx="{a:.1f}" cy="{y(q):.1f}" r="4.5"/>' for q in v]
        w.append(f'<text x="{a:.1f}" y="{BOT + 18}" text-anchor="middle">{n}</text>')
    ro = DEV["realonly"][key][0]
    w.append(f'<path class="hs-real" d="M{xr} {y(ro) - 7:.1f}l7 7-7 7-7-7z"/>')
    w.append(f'<text x="{xr}" y="{BOT + 18}" text-anchor="middle">{iso(t["x_real"])}</text>')
    w.append(f'<text x="{(L + R) / 2:.0f}" y="{BOT + 38}" text-anchor="middle">{iso(t["x"])}</text>')
    # Direct labels: the reference under its line on the registers, above it for the child; the value stands beside each name.
    under = key == "pinkas"
    w.append(f'<text class="hs-lab" x="{x(485):.0f}" y="{y(ref) + (18 if under else -14):.1f}" text-anchor="middle">{iso(f'{t["lab_ref"]} {ref:.1f}')}</text>')
    if under:
        w.append(f'<text class="hs-lab" x="{x(97) + 14:.0f}" y="{y(36):.1f}">{iso(t["lab_curve"])}</text>')
    else:
        w.append(f'<text class="hs-lab" x="{x(485):.0f}" y="{y(mean(DEV["t50"][key])) + 26:.1f}" text-anchor="middle">{iso(t["lab_curve"])}</text>')
    w.append(f'<text class="hs-lab" x="{xr}" y="{y(ro) - 14:.1f}" text-anchor="middle">{ro:.1f}</text>')
    for a, v, n in pts:
        tip = t["tip_curve"].format(n=n)
        val = " / ".join(f"{q:.2f}%" for q in v)
        w.append(f'<rect class="hs-hit" x="{a - 16:.1f}" y="{TOP}" width="32" height="{BOT - TOP}" tabindex="0" role="img" aria-label="{val} {e(tip)}" data-value="{val}" data-name="{e(tip)}"/>')
    tip = t["tip_real"].format(n=D["real_lines"])
    w.append(f'<rect class="hs-hit" x="{xr - 24}" y="{TOP}" width="48" height="{BOT - TOP}" tabindex="0" role="img" aria-label="{ro:.2f}% {e(tip)}" data-value="{ro:.2f}%" data-name="{e(tip)}"/>')
    w.append(f'</svg>\n<p class="hs-read">{t["read"]}</p></div>\n')
    return "".join(w)


def legend(t: dict) -> str:
    keys = ('<line class="hs-curve" x1="0" x2="26" y1="7" y2="7"/><circle class="hs-dot" cx="13" cy="7" r="4.5"/>',
            '<path class="hs-real" d="M13 0l7 7-7 7-7-7z"/>', '<line class="hs-refline" x1="0" x2="26" y1="7" y2="7"/>')
    return '<ul class="hs-legend">' + "".join(f'<li><svg width="26" height="14" aria-hidden="true">{k}</svg><span>{s}</span></li>' for k, s in zip(keys, t["legend"], strict=True)) + "</ul>\n"


def page(lang: str) -> str:
    t, p = T[lang], shell.prefix(lang)
    ul = lambda items: "<ul>\n" + "".join(f"<li>{i}</li>\n" for i in items) + "</ul>\n"  # noqa: E731
    imgs = "".join(f'<img src="{p}assets/lab/{f}" alt="{e(t["alt"].strip(": ") if not s else t["alt"] + s)}" width="{w}" height="{h}" loading="lazy">\n' for f, s, w, h in SAMPLES)
    return "".join([
        shell.head(lang, e(t["title"]), e(t["desc"]), "hw-synthetic").replace(
            "</head>", f'<link rel="stylesheet" href="{p}{shell._versioned("hw-synthetic.css")}">\n</head>'),
        shell.header(lang, "hw-synthetic"),
        shell.page_head(e(t["title"]), f'<p class="lede">{t["lede"]}</p>\n<p class="note">{t["date"]}. {t["status"]}</p>\n<p class="note">{t["corrected"]}</p>'),
        '<main id="main" class="wrap doc hs">\n',
        f'<section>\n<h2>{t["h_today"]}</h2>\n<p>{t["p_today"]}</p>\n{ivrit_table(t)}<p>{t["p_mind"]}</p>\n<p>{t["p_diff"]}</p>\n{diff_table(t)}</section>\n',
        f'<section>\n<h2>{t["h_old"]}</h2>\n<p>{t["p_old"]}</p>\n<p class="note">{t["corrected_old"]}</p>\n<div class="hs-figure">\n<p class="note">{t["y"]}</p>\n{legend(t)}<div class="hs-panels">\n'
        f'{panel(t, "pinkas", t["pinkas_h"], t["pinkas_n"])}{panel(t, "child", t["child_h"], t["child_n"])}</div></div>\n{ul(t["learn"])}'
        f'<details>\n<summary>{t["all"]}</summary>\n{dev_table(t)}<p class="note">{t["all_note"]}</p>\n</details>\n</section>\n',
        f'<section>\n<h2>{t["h_limits"]}</h2>\n{ul(t["limits"])}</section>\n',
        f'<section>\n<h2>{t["h_how"]}</h2>\n<div class="hs-samples">\n{imgs}</div>\n<p class="note">{t["samples"]}</p>\n{ul(t["how"])}</section>\n',
        f'<section>\n<h2>{t["h_credit"]}</h2>\n<p>{t["credit"][0]}</p>\n{ul(t["credits"])}<p>{t["influence"]}</p>\n<p>{t["more"]}</p>\n</section>\n',
        "</main>\n",
        shell.footer(lang),
        f'<script src="{p}{shell._versioned("hw-synthetic.js")}" defer></script>\n',
        shell.tail(lang),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for lang in shell.LANGS:
        path = ROOT / shell.site_path(lang, "hw-synthetic")
        s = page(lang)
        if a.check:
            if not path.exists() or path.read_text(encoding="utf-8") != s:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(s, encoding="utf-8")
    if stale:
        print("out of date:", ", ".join(stale), "- run python3 scripts/build_hw_synthetic.py", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

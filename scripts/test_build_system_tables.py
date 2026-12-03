import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as b  # noqa: E402

SYSTEM_SETS = {**b.main_sets.load_config(), "order": ["ph1", "psv1", "ucw"]}   # these tests are about the system sets alone


def page(lang, data):
    return b.page(lang, data, SYSTEM_SETS)


class SystemTablesTest(unittest.TestCase):
    def setUp(self):
        self.live = b.load()
        self.data = json.loads(json.dumps(self.live))
        self.data["cells"] = {}                      # the structure tests run on the empty state, whatever figures the live file holds
        self.data["status"] = "placeholder"

    def test_every_live_figure_has_a_source_with_a_portable_path(self):
        for key, cell in self.live["cells"].items():
            if cell.get("value") is not None:
                self.assertTrue(cell.get("source", {}).get("sha256"), key)
                self.assertFalse(cell["source"]["path"].startswith("/"), key)             # no local folder name in the published file

    def test_every_figure_is_a_placeholder_and_no_number_is_in_a_cell(self):
        for lang in ("he", "en"):
            html = page(lang, self.data)
            cells = re.findall(r'<strong class="benchmark-score">([^<]*)</strong>', html)
            self.assertTrue(cells and all(c == b.PLACEHOLDER for c in cells), lang)
            self.assertEqual(re.findall(r"\d+(?:\.\d+)?%", html), [])                      # no percentage anywhere
            self.assertNotIn("benchmark-best", html)                                       # nothing is marked best

    def test_structure_four_systems_the_sets_own_columns_no_mode_row_and_no_empty_reading_models_table(self):
        html = page("en", self.data)
        self.assertEqual([x["code"] for x in self.data["benchmarks"]], ["PH1", "PS-v1", "UC-W"])
        for bench in self.data["benchmarks"]:
            main = re.search(rf'<div id="{bench["id"]}-systems".*?</table>', html, re.S).group(0)
            self.assertEqual(main.count("<tr"), 1 + 4)                                     # head + heocr, two Rivok, stock
            self.assertEqual(len(re.findall(r'<th scope="col">', main)), 1 + len(bench["columns"]))
            self.assertEqual(f'id="{bench["id"]}-modes"' in html, bool(bench["modes"]))
        self.assertEqual([len(x["columns"]) for x in self.data["benchmarks"]], [2, 5, 1])   # phone+scanner, five conditions, one measure
        self.assertNotIn("-modes", html)                                                    # no dedicated-mode row yet
        self.assertNotIn("old-print", html)
        self.assertEqual(html.count('<details class="method benchmark-details">'), 0)      # no reading-models table without figures
        self.assertNotIn('id="recognizers"', html)
        self.assertNotIn('href="#recognizers"', html)
        with_figure = json.loads(json.dumps(self.data))
        with_figure["cells"][b.cell_key("ph1", "rec:heocr", "phone")] = {"value": 1.0, "evaluations": 5, "interval": [0.5, 1.5]}
        html = page("en", with_figure)                                                   # it comes back once it has a figure, collapsed
        self.assertEqual(html.count('<details class="method benchmark-details">'), 1)
        self.assertIn('id="recognizers"', html)
        self.assertNotIn("<details class=\"method benchmark-details\" open", html)

    def test_no_template_marks_and_the_agreed_wording(self):
        for lang in ("he", "en"):
            html = page(lang, self.data)
            text = re.sub(r"<script>.*?</script>", "", html, flags=re.S)    # script code may close two braces in a row
            self.assertNotIn("{{", text)
            self.assertNotIn("}}", text.split("<main")[1])
        he = page("he", self.data)
        for old in ("דפוס עתיק", "המזהה", "חלקי המערכת"):
            self.assertNotIn(old, he)
        for new in ("מודל הקריאה", "מה במערכת"):
            self.assertIn(new, he)
        self.assertIn("עמודים מודפסים, כמה צלמים וסורק", he)
        self.assertIn('<small class="set-code">PH1</small>', he)

    def test_heocr_parts_and_the_others(self):
        en = page("en", self.data)
        import html as htmllib
        text = htmllib.unescape(re.sub(r"<[^>]+>", " ", en))
        for needle in ("PP-OCRv5 mobile detector for photos", "Tesseract's page segmentation for scans", "orient-v1",
                       "Modern MEASURED v1.0, a fine-tune of Rivok's Tesseract model", "heb_rivok 2.0, run by plain Tesseract",
                       "paddleocr-hebrew", "tessdata_best heb"):
            self.assertIn(needle, text)

    def test_no_partner_name_and_uc_w_says_only_what_was_agreed(self):
        for lang in ("he", "en"):
            html = page(lang, self.data)
            for word in ("CBS", "הלמ\"ס", "tender", "מכרז"):
                self.assertNotIn(word, html)
        uc = [x for x in self.data["benchmarks"] if x["code"] == "UC-W"][0]
        self.assertEqual(uc["line"]["en"], "10 real Hebrew reports, kept private; only totals are shown. One column: fields read correctly, higher is better."
                         " No cloud service is listed: these documents are private and aren't sent to anyone.")
        self.assertTrue(uc["line"]["he"].startswith("10 דוחות אמיתיים בעברית. הם נשמרים פרטיים, ומוצגים רק סיכומים"))
        for lang in ("he", "en"):
            html = page(lang, self.data)
            for word in ("supervision", "Supervision", "פיקוח"):
                self.assertNotIn(word, html)

    def test_eval_comments_ps_v1_counts_updown_none_and_paddle_arm64(self):
        en = page("en", self.data)
        self.assertIn("12 printed pages and 153 phone photos of them were scored: 144 in the main frames (one person with 3 phones", en)
        self.assertIn("9 retakes of 4 pages, reported apart", en)                           # scorer's file: 153 images, 144 headline frames, 9 take-2 extras
        import html as htmllib
        text = htmllib.unescape(re.sub(r"<[^>]+>", " ", en))
        self.assertEqual(len(re.findall(r"Which way up: none", text)), 3 * 2)                # Rivok Tesseract and stock, in each of 3 tables
        self.assertEqual(len(re.findall(r"Ran natively on\s+arm64", text)), 3)             # Rivok Paddle, in each of 3 tables

    def test_one_language_per_page_and_both_pages_render(self):
        he, en = page("he", self.data), page("en", self.data)
        self.assertIn('lang="he" dir="rtl"', he)
        self.assertIn('lang="en" dir="ltr"', en)
        self.assertEqual(re.findall(r"[֐-׿]", re.sub(r"<[^>]+>", "", en.split("<main")[1].split("</main>")[0])), [])

    def test_row_parts_and_cell_details_sit_behind_the_icon_and_cells_fill_from_the_data_file(self):
        html = page("en", self.data)
        self.assertIn("Evaluations on this set: –", html)
        self.assertIn("Finding the text", html)
        filled = json.loads(json.dumps(self.data))
        filled["cells"][b.cell_key("ph1", "heocr", "phone")] = {"value": 4.25, "evaluations": 12, "interval": [3.0, 5.5]}
        html = page("en", filled)
        self.assertIn(">4.2%</strong>", html)
        self.assertIn("Evaluations on this set: 12", html)
        self.assertIn("3.0–5.5%", html)

    def test_check_mode_detects_a_stale_page(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            b.main(["--root", str(root)])
            b.main(["--root", str(root), "--check"])
            (root / b.OUTPUT["en"]).write_text("changed", encoding="utf-8")
            with self.assertRaises(SystemExit):
                b.main(["--root", str(root), "--check"])


    def test_adjusted_interval_shows_beside_a_plain_one_only_where_the_cell_has_it(self):
        plain = json.loads(json.dumps(self.data))
        plain["cells"][b.cell_key("ph1", "heocr", "phone")] = {"value": 4.25, "evaluations": 5, "interval": [3.0, 5.5]}
        html = page("en", plain)
        self.assertIn("Interval: 3.0–5.5%", html)
        self.assertNotIn("Plain interval", html)
        self.assertNotIn("Adjusted interval", html)
        both = json.loads(json.dumps(plain))
        both["cells"][b.cell_key("ph1", "heocr", "phone")].update({"adjusted_interval": [2.5, 6.0], "adjusted_of": 50})
        en, he = page("en", both), page("he", both)
        self.assertIn("Plain interval: 3.0–5.5%", en)
        self.assertIn("Adjusted interval (for up to 50 evaluations): 2.5–6.0%", en)
        self.assertIn("מרווח רגיל: 3.0–5.5%", he)
        self.assertIn("מרווח מותאם (עד 50 הערכות): 2.5–6.0%", he)


if __name__ == "__main__":
    unittest.main()

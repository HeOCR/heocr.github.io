import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as b  # noqa: E402


class SystemTablesTest(unittest.TestCase):
    def setUp(self):
        self.data = b.load()

    def test_every_figure_is_a_placeholder_and_no_number_is_in_a_cell(self):
        for lang in ("he", "en"):
            html = b.page(lang, self.data)
            cells = re.findall(r'<strong class="benchmark-score">([^<]*)</strong>', html)
            self.assertTrue(cells and all(c == b.PLACEHOLDER for c in cells), lang)
            self.assertEqual(re.findall(r"\d+(?:\.\d+)?%", html), [])                      # no percentage anywhere
            self.assertNotIn("benchmark-best", html)                                       # nothing is marked best

    def test_structure_four_systems_two_capture_columns_modes_only_where_named_and_collapsed_recognizers(self):
        html = b.page("en", self.data)
        for bench in self.data["benchmarks"]:
            main = re.search(rf'<div id="{bench["id"]}-systems".*?</table>', html, re.S).group(0)
            self.assertEqual(main.count("<tr"), 1 + 4)                                     # head + heocr, two Rivok, stock
            self.assertEqual(len(re.findall(r'<th scope="col">', main)), 3)                # system + phone + scanner
            self.assertEqual(f'id="{bench["id"]}-modes"' in html, bool(bench["modes"]))
        self.assertEqual(html.count('<details class="method benchmark-details">'), 1)      # the recognizers table, collapsed
        self.assertNotIn("<details class=\"method benchmark-details\" open", html)
        self.assertIn("heocr 0.4.0, defaults", html.replace('<bdi dir="ltr">', "").replace("</bdi>", ""))

    def test_one_language_per_page_and_both_pages_render(self):
        he, en = b.page("he", self.data), b.page("en", self.data)
        self.assertIn('lang="he" dir="rtl"', he)
        self.assertIn('lang="en" dir="ltr"', en)
        self.assertEqual(re.findall(r"[֐-׿]", re.sub(r"<[^>]+>", "", en.split("<main")[1].split("</main>")[0])), [])

    def test_row_parts_and_cell_details_sit_behind_the_icon_and_cells_fill_from_the_data_file(self):
        html = b.page("en", self.data)
        self.assertIn("Evaluations on this set: –", html)
        self.assertIn("Detector", html)
        filled = json.loads(json.dumps(self.data))
        filled["cells"][b.cell_key("c1", "heocr", "phone")] = {"value": 4.25, "evaluations": 12, "interval": [3.0, 5.5]}
        html = b.page("en", filled)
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


if __name__ == "__main__":
    unittest.main()

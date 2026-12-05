import json
import unittest
from pathlib import Path

import build_help
import build_tool

ROOT = Path(__file__).resolve().parents[1]


class LaunchPages(unittest.TestCase):
    def test_pages_are_current(self):
        for lang, name in (("he", "help.html"), ("en", "en/help.html")):
            self.assertEqual((ROOT / name).read_text(encoding="utf-8"), build_help.build(lang, build_help.load()))
        for lang, name in (("he", "which-tool.html"), ("en", "en/which-tool.html")):
            self.assertEqual((ROOT / name).read_text(encoding="utf-8"), build_tool.build(lang, build_tool.load()))

    def test_every_print_choice_has_ten_packages(self):
        packages = build_help.load()["packages"]
        for size in build_help.SIZES:
            for device in build_help.DEVICES:
                got = [p for p in packages if p["verb"] == "print" and p["size"] == size and device in p["devices"]]
                self.assertGreaterEqual(len(got), 10, (size, device))

    def test_rows_are_ordered_and_best_marked(self):
        table = {"title_he": "t", "title_en": "t", "set_he": "s", "set_en": "s", "main": "c",
                 "metrics": [{"key": "c", "label_he": "c", "label_en": "c", "better": "low"}],
                 "rows": [{"system_he": "B", "system_en": "B", "heocr": False, "values": {"c": 5.0}},
                          {"system_he": "N", "system_en": "N", "heocr": False, "values": {}},
                          {"system_he": "A", "system_en": "A", "heocr": True, "values": {"c": 1.0}}]}
        html = build_tool.render_table("en", "x", table)
        self.assertLess(html.index(">A<"), html.index(">B<"))
        self.assertLess(html.index(">B<"), html.index(">N<"))
        self.assertEqual(html.count('class="benchmark-best"'), 1)
        self.assertIn('<tr class="ours">', html)


if __name__ == "__main__":
    unittest.main()

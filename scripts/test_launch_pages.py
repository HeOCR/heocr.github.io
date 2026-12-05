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

    def test_the_file_decides_the_marks_and_notes(self):
        table = {"title_he": "t", "title_en": "t", "set_he": "s", "set_en": "s", "main": "c", "best": {"c": []},
                 "metrics": [{"key": "c", "label_he": "c", "label_en": "c", "better": "low"}],
                 "rows": [{"id": "a", "system_he": "A", "system_en": "A", "heocr": True, "values": {"c": 1.234}, "notes_en": ["n"]},
                          {"id": "b", "system_he": "B", "system_en": "B", "heocr": False, "values": {"c": 41.26}, "notes_en": ["n"]}]}
        html = build_tool.render_table("en", "x", table)
        self.assertNotIn('class="benchmark-best"', html)
        self.assertIn("1.23%", html)
        self.assertIn("41.3%", html)
        self.assertEqual(html.count("<p class=\"note\">(1) n</p>"), 1)
        table["best"] = {"c": ["a"]}
        self.assertEqual(build_tool.render_table("en", "x", table).count('class="benchmark-best"'), 1)


if __name__ == "__main__":
    unittest.main()

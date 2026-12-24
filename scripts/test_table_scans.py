"""The table-scans v1 card (eval's records of 12-13): value recall, higher is better, scanned and simulated pages apart."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as tables  # noqa: E402
import four_tables as f  # noqa: E402
import main_sets as m  # noqa: E402


class TableScansTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data, config, scores = tables.load(), m.load_config(), m.load_scores()
        cls.pages = {lang: tables.page(lang, data, config, scores, f.load_combined()) for lang in ("he", "en")}

    def rows(self, lang):
        html = re.search(r'<div id="external-table-scans-v1-table".*?</table>', self.pages[lang], re.S).group(0)
        return {re.sub(r"<[^>]+>", "", name).split("  ")[0].strip(): cells
                for name, cells in re.findall(r'<tr[^>]*><th scope="row">(.*?)</th>(.*?)</tr>', html, re.S)}

    def test_three_readers_in_both_languages(self):
        for lang in ("he", "en"):
            names = " ".join(self.rows(lang))
            for reader in ("heocr 0.4.25", "Rivok Full", "Gemini 3.8 Flash"):
                self.assertIn(reader, names, lang)

    def test_the_highest_recall_is_marked_per_column(self):
        rows = {name.split()[0] + (" " + name.split()[1] if name.startswith("Gemini") else ""): cells
                for name, cells in self.rows("en").items()}
        cells = {name: re.findall(r"<td.*?</td>", value, re.S) for name, value in rows.items()}
        rivok = next(v for k, v in cells.items() if k.startswith("Rivok"))
        heocr = next(v for k, v in cells.items() if k.startswith("heocr"))
        self.assertIn("best-mark", heocr[0])      # scanned pages: heocr 0.4.25's 93.32 is highest (Rivok Full 88.8)
        self.assertNotIn("best-mark", rivok[0])
        self.assertIn("best-mark", heocr[1])      # simulated scans: heocr 98.1 is highest
        self.assertNotIn("best-mark", rivok[1])

    def test_on_the_page_and_in_its_contents(self):
        for lang in ("he", "en"):
            self.assertIn('href="#table-scans"', self.pages[lang])
            self.assertIn('id="table-scans"', self.pages[lang])


if __name__ == "__main__":
    unittest.main()

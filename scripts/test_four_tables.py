import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as tables  # noqa: E402
import four_tables as f  # noqa: E402
import main_sets as m  # noqa: E402

SECTIONS = ["modern", "reports", "old-books", "literature"]


class FourTablesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.config, cls.scores = tables.load(), m.load_config(), m.load_scores()
        cls.combined = f.load_combined()
        cls.pages = {lang: tables.page(lang, cls.data, cls.config, cls.scores, cls.combined) for lang in ("he", "en")}

    def section(self, key, lang="en"):
        return re.search(rf'<section id="{key}" .*?</section>', self.pages[lang], re.S).group(0)

    def view(self, docs, measure, lang="en"):
        section = self.section("modern", lang)
        start = section.index(f'<div class="view" data-docs="{docs}" data-measure="{measure}">')
        end = section.find('<div class="view" data-docs=', start + 10)
        return section[start:end if end > 0 else len(section)]

    def rows(self, html):
        return [(set(classes.split()), re.sub(r"<[^>]+>", "", label.split("<details")[0]).replace("*", ""), label, cells)
                for classes, label, cells in re.findall(r'<tr(?: class="([^"]*)")?><th scope="row">(.*?)</th>(.*?)</tr>', html, re.S)]

    def test_four_sections_and_old_links_still_land(self):
        for lang, html in self.pages.items():
            self.assertEqual(re.findall(r'<section id="([^"]+)" class="wrap domain">', html)[:4], SECTIONS, lang)
            for old in f.LEGACY:
                self.assertEqual(html.count(f'id="{old}"'), 1, (lang, old))

    def test_exactly_one_heocr_row_in_every_table_and_no_older_or_model_rows(self):
        for lang, html in self.pages.items():
            for table in re.findall(r"<table>.*?</table>", html, re.S):
                rows = self.rows(table)
                ours = [r for r in rows if "ours" in r[0]]
                self.assertEqual(len(ours), 1, (lang, [r[1] for r in rows]))
                self.assertNotIn("extra", ours[0][0])
                self.assertEqual([r[1] for r in rows if r[1].lower().startswith("heocr") and "ours" not in r[0]], [], lang)
        for word in ("model alone", "off-domain", "MEASURED v1"):
            main = re.sub(r"<script>.*?</script>", "", self.pages["en"], flags=re.S).split("<main")[1]
            self.assertNotIn(f"<bdi dir=\"ltr\">HeOCR {word}", main)

    def test_every_view_of_the_two_controls_is_in_the_page_with_its_columns(self):
        for docs in f.DOCS:
            for measure in f.MEASURES:
                view = self.view(docs, measure)
                head = re.search(r"<thead>.*?</thead>", view, re.S).group(0)
                self.assertEqual(len(re.findall('<th scope="col">', head)), 1 + len(f.COLUMNS[docs]), (docs, measure))
                self.assertIn(f'value="{docs}"', self.section("modern"))
        self.assertIn('id="measure-P" value="P" checked', self.section("modern"))
        self.assertIn('id="docs-all" value="all" checked', self.section("modern"))

    def test_the_combined_figure_is_never_made_up(self):
        for measure in f.MEASURES:
            for lang in ("he", "en"):
                view = self.view("all", measure, lang)
                body = view.split("<tbody>")[1].split("</tbody>")[0]
                self.assertNotRegex(re.sub(r"<details.*?</details>|<small.*?</small>|<th.*?</th>", "", body, flags=re.S), r"\d%")
                self.assertIn(f.TEXT[lang]["pending"], body)
                self.assertIn(f.TEXT[lang]["after"], view)
        self.assertIn("68 printed pages, 261 images.", self.view("all", "P"))
        self.assertEqual(self.combined["sets"]["ph1"]["images"], int(self.data["cells"]["ph1|claude_haiku|n:images"]["value"]))

    def test_a_delivered_combined_figure_shows_and_a_figure_without_its_file_is_refused(self):
        combined = copy.deepcopy(self.combined)
        combined["views"] = {"all": {"columns": {"all": {"heocr-0.4.0": {"P": {"ratio": 0.0321, "ci95": [0.02, 0.05]}}}}}}
        combined["source"] = {"sha256": "0" * 64}
        html = tables.page("en", self.data, self.config, self.scores, combined)
        self.assertRegex(html, r'class="benchmark-best">3\.2%<span')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.json"
            del combined["source"]
            path.write_text(json.dumps(combined), encoding="utf-8")
            with self.assertRaises(tables.DataError):
                f.load_combined(path)

    def test_closed_a_table_is_our_row_and_the_best_of_each_family(self):
        shown = [r[1] for r in self.rows(self.view("office", "P")) if "extra" not in r[0]]
        self.assertEqual([s.split(" (")[0].split(",")[0].split("Shown")[0] for s in shown],
                         ["heocr 0.4.0", "Rivok Tesseract", "Stock Tesseract", "Gemini 3.8 Flash", "Google Cloud Vision", "Claude Haiku 5.5"])
        letters = [r[1] for r in self.rows(self.view("office", "O")) if "extra" not in r[0]]
        self.assertEqual(sorted(shown), sorted(letters))                      # the family's row is chosen on the main measure

    def test_best_is_best_whoever_holds_it(self):
        def best_in(view, column):
            names = []
            for _, name, _, cells in self.rows(view):
                if 'class="benchmark-best"' in re.findall(r"<td.*?</td>", cells, re.S)[column]:
                    names.append(name)
            return names
        self.assertTrue(best_in(self.view("office", "P"), 0)[0].startswith("heocr"))
        self.assertTrue(best_in(self.view("office", "O"), 0)[0].startswith("Google Cloud Vision"))
        self.assertTrue(best_in(self.view("official", "P"), 0)[0].startswith("Claude Haiku"))
        self.assertTrue(best_in(self.section("reports"), 0)[0].startswith("heocr"))              # higher is better there
        data = copy.deepcopy(self.config)
        data["cells"]["p-mod-open|gemini-3-8-flash|P"]["value"] = 0.5
        html = tables.page("en", self.data, data, self.scores, self.combined)
        start = html.index('data-docs="official" data-measure="P"')
        gemini = re.search(r'<th scope="row"><bdi dir="ltr">Gemini.*?</tr>', html[start:], re.S).group(0)
        self.assertIn('class="benchmark-best"', gemini)                                          # a flagged model that leads is marked

    def test_notes_sit_behind_an_asterisk_and_are_read_when_the_table_is_opened(self):
        view = self.view("office", "P")
        for start in ("Claude Haiku", "Gemini", "Google Document AI"):
            label = next(r[2] for r in self.rows(view) if r[1].startswith(start))
            self.assertIn('<span class="star" aria-hidden="true">*</span>', label)
            self.assertIn("star-note", label)
        self.assertIn('<details class="show-all">', view)
        gemini = next(r[2] for r in self.rows(self.view("official", "P")) if r[1].startswith("Gemini"))
        self.assertIn("Had a part in building some of the reference texts.", gemini)
        css = (Path(tables.ROOT) / "site.css").read_text(encoding="utf-8")
        self.assertIn(".set-block .star-note { display: none; }", css)
        self.assertIn(".set-block:has(> details.show-all[open]) .star-note { display: block; }", css)
        self.assertIn("@supports not selector(:has(*)) { .set-block .star-note", css)

    def test_old_books_and_literature_say_ours_is_in_preparation(self):
        for key in ("old-books", "literature"):
            ours = next(r for r in self.rows(self.section(key)) if "ours" in r[0])
            self.assertEqual(set(re.sub(r"<[^>]+>", "", c) for c in re.findall(r"<td.*?</td>", ours[3], re.S)), {"in preparation"}, key)
        head = re.search(r"<thead>.*?</thead>", self.section("literature"), re.S).group(0)
        self.assertIn(">Unpointed</th>", head)
        self.assertIn(">Pointed</th>", head)

    def test_one_language_per_page(self):
        en = self.pages["en"].split("<main")[1].split("</main>")[0]
        self.assertEqual(re.findall(r"[֐-׿]", re.sub(r"<[^>]+>", "", en)), [])


if __name__ == "__main__":
    unittest.main()

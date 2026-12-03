import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as tables  # noqa: E402
import fill_modern_documents as copier  # noqa: E402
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
                self.assertTrue(ours[0][1].startswith("heocr 0.4.1"), ours[0][1])
                self.assertNotIn("0.4.0", ours[0][1])
        for word in ("model alone", "off-domain", "MEASURED v1"):
            main = re.sub(r"<script>.*?</script>", "", self.pages["en"], flags=re.S).split("<main")[1]
            self.assertNotIn(f"<bdi dir=\"ltr\">HeOCR {word}", main)

    def test_short_names_the_same_in_every_table_and_the_exact_ones_behind_the_icon(self):
        allowed = {"heocr 0.4.1", "Rivok Full", "Rivok Lite", "Rivok Paddle", "Tesseract (Best)", "Tesseract (Fast)", "Google Vision",
                   "Google Document AI", "Google Drive", "Claude Haiku 5.5", "OpenAI gpt-6.1-terra", "Gemini 3.8 Flash", "Kraken", "Qwen3-VL-2B",
                   "heocr 0.4.1"}
        for table in re.findall(r"<table>.*?</table>", self.pages["en"], re.S):
            for _, _, label, _ in self.rows(table):
                name = re.sub(r"<[^>]+>", "", re.split(r"<span class=\"star\"|<details|<span class=\"reader-access", label)[0]).strip()
                self.assertIn(name, allowed)
        self.assertIn("claude-haiku-5-5", self.section("modern"))
        self.assertIn('Rivok Tesseract</bdi>, defaults', self.section("modern"))

    def test_a_system_not_measured_on_all_three_sets_is_not_a_row_of_all(self):
        for name in ("Kraken", "Qwen"):
            self.assertNotIn(name, self.view("all", "P").split("<tbody>")[1])
            row = next(r for r in self.rows(self.view("official", "P")) if r[1].startswith(name))
            self.assertIn("extra", row[0])

    def test_a_system_measured_on_one_choice_so_far_is_a_row_only_where_it_has_a_figure(self):
        combined = copy.deepcopy(self.combined)
        for column in f.COLUMNS["office"]:                                    # a stand-in figure better than every other row
            figure = {"ratio": 0.001, "ci95": [0.0005, 0.002]}
            combined["views"]["office"]["columns"][column]["gpt-6.1-terra"] = {"P": figure, "O": figure, "capped_captures": {"P": 0, "O": 0}}
        without = copy.deepcopy(combined)
        for view in without["views"].values():
            for systems in view["columns"].values():
                systems.pop("gpt-6.1-terra", None)
        saved = self.pages
        try:
            self.pages = {lang: tables.page(lang, self.data, self.config, self.scores, without) for lang in ("he", "en")}
            self.assertNotIn("OpenAI gpt-6.1-terra", self.section("modern"))
            self.pages = {lang: tables.page(lang, self.data, self.config, self.scores, combined) for lang in ("he", "en")}
            for lang, paid in (("en", "paid"), ("he", "בתשלום")):
                for measure in f.MEASURES:
                    classes, _, label, cells = next(r for r in self.rows(self.view("office", measure, lang))
                                                    if r[1].startswith("OpenAI gpt-6.1-terra"))
                    self.assertNotIn("extra", classes)
                    self.assertIn(paid, label)
                    self.assertIn("reasoning effort: low", label)
                    self.assertEqual(cells.count("best-mark"), 3, (lang, measure))

        finally:
            self.pages = saved

    def test_an_added_reader_must_sit_on_the_same_combined_file_and_pages(self):
        base = {"source": {"sha256": "ab" * 32, "definition_commit": "d"},
                "views": {"office": {"pages": 25, "images": 52, "columns": {"all": {"x": {}}}}}}
        figure = {"ratio": 0.1, "ci95": [0.0, 0.2]}
        good = {"schema": "heocr.combined_modern.addition.v1", "definition_commit": "d", "pins": {"base_result": "abababab"},
                "views": {"office": {"pages": 25, "images": 52, "columns": {"all": {"y": {
                    "P": figure, "O": figure, "capped_captures": {"P": 0, "O": 0}}}}}}}
        filled = copy.deepcopy(base)
        copier.add_reader(filled, json.dumps(good).encode(), "added.json")
        self.assertEqual(filled["views"]["office"]["columns"]["all"]["y"]["P"], figure)
        self.assertEqual(filled["added"][0]["path"], "added.json")
        with self.assertRaises(SystemExit):                                          # the same reader twice
            copier.add_reader(filled, json.dumps(good).encode(), "added.json")
        for change in ({"pins": {"base_result": "cdcdcdcd"}}, {"definition_commit": "e"},
                       {"views": {"office": {**good["views"]["office"], "pages": 24}}}):
            with self.assertRaises(SystemExit):
                copier.add_reader(copy.deepcopy(base), json.dumps({**good, **change}).encode(), "added.json")

    def test_hard_photos_marks_by_the_figure_and_the_two_measures_still_disagree(self):
        def best(measure, column):
            return [name for _, name, _, cells in self.rows(self.view("hard", measure))
                    if "mk-c" in re.findall(r"<td.*?</td>", cells, re.S)[column]]
        self.assertEqual([n.startswith("OpenAI gpt-6.1-terra") for n in best("P", 0)], [True])
        self.assertEqual([n.startswith("Google Vision") for n in best("O", 0)], [True])
        row = next(r for r in self.rows(self.view("hard", "P")) if r[1].startswith("OpenAI gpt-6.1-terra"))
        self.assertNotIn('class="star"', row[2])                                     # no flag and no row note on this set
        self.assertIn(f'data-docs="hard">{m.TEXT["en"]["disagree"]}', self.section("modern"))

    def test_the_openai_rows_on_old_books_and_literature_are_marked_by_their_figures(self):
        for lang, paid in (("en", "Paid"), ("he", "בתשלום")):
            def row(section):
                return next(r for r in self.rows(self.section(section, lang)) if r[1].startswith("OpenAI gpt-6.1-terra"))
            for section, figures, best in (("old-books", ("13.36%",), (True,)), ("literature", ("2.91%", "35.89%"), (True, False))):
                classes, _, label, cells = row(section)
                self.assertNotIn("extra", classes, section)                       # alone in its family: shown closed
                self.assertIn(paid, label)
                self.assertIn("reasoning effort: low", label)
                tds = re.findall(r"<td.*?</td>", cells, re.S)
                self.assertEqual([x in re.sub(r"<[^>]+>", "", td) for x, td in zip(figures, tds)], [True] * len(figures), section)
                self.assertEqual(["mk-c mk-o" in td for td in tds], list(best), section)
            flag = {"en": "this model itself settled some of the disputed places", "he": "המודל הזה עצמו הכריע בחלק מהמקומות"}[lang]
            self.assertEqual(self.pages[lang].count(flag), 1)                     # flagged on old books only, behind its asterisk
            self.assertIn('class="star"', row("old-books")[2])
            self.assertNotIn('class="star"', row("literature")[2])

    def test_one_notes_box_per_section_and_the_page_opens_with_one_sentence(self):
        for key in SECTIONS:
            self.assertEqual(self.section(key).count('<details class="benchmark-notes benchmark-notes-table">'), 1, key)
        self.assertEqual(self.pages["he"].count(m.TEXT["he"]["choice_note"]), 3)
        self.assertEqual(self.section("literature", "he").count(f.TEXT["he"]["lit_favours"]), 1)
        self.assertNotIn("leads", self.section("literature").split("<details class=\"benchmark-notes")[0])
        head = self.pages["he"].split('<main id="main"')[1].split("<section")[0]
        self.assertIn("מדדי ביצועים", head)
        self.assertNotIn("ⓘ", head)
        self.assertNotIn("CER", re.sub(r"<details.*?</details>|<[^>]+>", "", self.section("old-books").split("<thead>")[1].split("</thead>")[0]))

    def test_every_view_of_the_two_controls_is_in_the_page_with_its_columns(self):
        for docs in f.DOCS:
            for measure in f.MEASURES:
                view = self.view(docs, measure)
                head = re.search(r"<thead>.*?</thead>", view, re.S).group(0)
                self.assertEqual(len(re.findall('<th scope="col">', head)), 1 + len(f.COLUMNS[docs]), (docs, measure))
                self.assertIn(f'value="{docs}"', self.section("modern"))
        self.assertIn('id="measure-P" value="P" checked', self.section("modern"))
        self.assertIn('id="docs-all" value="all" checked', self.section("modern"))

    def test_the_combined_figure_comes_from_scorers_file_and_is_never_made_up(self):
        self.assertEqual(len(self.combined["source"]["sha256"]), 64)
        for measure, wanted in (("P", "10.9%"), ("O", "3.3%")):
            row = next(r for r in self.rows(self.view("all", measure)) if "ours" in r[0])
            self.assertIn(wanted, row[3])
        empty = {**self.combined, "views": {}}
        html = tables.page("en", self.data, self.config, self.scores, empty)
        body = html.split('data-docs="all" data-measure="P"')[1].split("<tbody>")[1].split("</tbody>")[0]
        self.assertNotRegex(re.sub(r"<details.*?</details>|<small.*?</small>|<th.*?</th>", "", body, flags=re.S), r"\d%")
        self.assertIn("in preparation", body)
        self.assertIn("68 printed pages, 261 images.", self.view("all", "P"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.json"
            bad = {k: v for k, v in self.combined.items() if k != "source"}
            path.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(tables.DataError):
                f.load_combined(path)

    def test_every_choice_says_pages_count_once_and_the_rest_stands_in_the_notes(self):
        notes = re.search(r'<details class="benchmark-notes.*?</details>', self.section("modern"), re.S).group(0).replace("&#x27;", "'")
        self.assertIn(f.TEXT["en"]["combined"], notes)
        for docs in f.DOCS:
            view = self.view(docs, "P").split("<details class=\"benchmark-notes")[0].replace("&#x27;", "'")
            self.assertIn("images. Each printed page counts once.</p>", view, docs)
            self.assertNotIn("set after the results", view)
            self.assertNotIn(m.TEXT["en"]["disagree"], view)
        office = self.view("office", "P").replace("&#x27;", "'")
        self.assertIn("The set's registered figure, pooled: ", office)
        kraken = next(r for r in self.rows(self.view("official", "P")) if r[1].startswith("Kraken"))
        self.assertEqual(set(re.sub(r"<[^>]+>", "", c) for c in re.findall(r"<td.*?</td>", kraken[3], re.S)), {"not tested"})
        self.assertIn("registered figure", kraken[2].replace("&#x27;", "'"))

    def test_the_two_measures_disagree_in_the_notes_of_the_choice_and_the_family_rows_match_scorers(self):
        notes = re.search(r'<details class="benchmark-notes.*?</details>', self.section("modern"), re.S).group(0)
        for docs, said in (("all", False), ("office", False), ("official", False), ("hard", True)):     # by the combined file's leaders
            self.assertEqual(f'<p class="note docs-note" data-docs="{docs}">{m.TEXT["en"]["disagree"]}</p>' in notes, said, docs)
        css = (Path(tables.ROOT) / "site.css").read_text(encoding="utf-8")
        self.assertIn('#modern:has(#docs-all:checked) .docs-note[data-docs="all"] { display: block; }', css)
        shown = [r[1].split("Paid")[0].strip() for r in self.rows(self.view("all", "P")) if "extra" not in r[0]]
        self.assertEqual(sorted(s.replace("*", "") for s in shown),
                         sorted(["heocr 0.4.1", "Claude Haiku 5.5", "Gemini 3.8 Flash", "Google Vision", "OpenAI gpt-6.1-terra", "Rivok Full",
                                 "Tesseract (Best)"]))

    def test_closed_a_table_is_our_row_and_the_best_of_each_family(self):
        shown = [r[1].split("Shown")[0] for r in self.rows(self.view("office", "P")) if "extra" not in r[0]]
        self.assertEqual(sorted(re.split(r"Paid", s)[0].strip() for s in shown),            # the combined figure's family rows
                         sorted(["heocr 0.4.1", "Rivok Full", "Tesseract (Best)", "Gemini 3.8 Flash", "Google Vision", "Claude Haiku 5.5",
                                 "OpenAI gpt-6.1-terra"]))
        letters = [r[1] for r in self.rows(self.view("office", "O")) if "extra" not in r[0]]
        self.assertEqual(sorted(r[1] for r in self.rows(self.view("office", "P")) if "extra" not in r[0]), sorted(letters))

    def test_best_is_marked_closed_among_shown_rows_and_opened_among_all(self):
        def marked(view, column, kind):
            return [name for classes, name, _, cells in self.rows(view)
                    if f"mk-{kind}" in re.findall(r"<td.*?</td>", cells, re.S)[column]]
        for measure in f.MEASURES:                          # over everything the OpenAI reader leads, flagged for the official part
            for column in range(3):
                self.assertEqual([n.startswith("OpenAI gpt-6.1-terra") for n in marked(self.view("all", measure), column, "c")], [True])
            row = next(r for r in self.rows(self.view("all", measure)) if r[1].startswith("OpenAI gpt-6.1-terra"))
            self.assertIn("OpenAI models had a part in completing", row[2])
            self.assertIn("Office documents: 5 of 52 photos", row[2].replace("&#x27;", "'"))
        for measure in f.MEASURES:                      # the OpenAI reader leads the office documents, in every column: marked
            for column in range(3):
                for kind in ("c", "o"):
                    self.assertEqual([n.startswith("OpenAI gpt-6.1-terra") for n in marked(self.view("office", measure), column, kind)],
                                     [True], (measure, column, kind))
        for measure in f.MEASURES:                          # official publications: the OpenAI reader leads them as a whole, flagged
            self.assertEqual([n.startswith("OpenAI gpt-6.1-terra") for n in marked(self.view("official", measure), 0, "c")], [True])
            row = next(r for r in self.rows(self.view("official", measure)) if r[1].startswith("OpenAI gpt-6.1-terra"))
            self.assertIn("OpenAI models had a part in completing", row[2])
            self.assertIn('class="star"', row[2])
        self.assertNotIn("OpenAI models had a part in completing", self.view("office", "P"))
        self.assertTrue(marked(self.section("reports"), 0, "c")[0].startswith("heocr"))                 # higher is better there
        for column in (0, 1):                                                  # the pointed column too: closed and opened
            self.assertTrue(marked(self.section("literature"), column, "c"), column)
            self.assertTrue(marked(self.section("literature"), column, "o"), column)
        for kind in ("c", "o"):                                                 # Gemini leads the pointed column: shown and marked
            self.assertTrue(marked(self.section("literature"), 1, kind)[0].startswith("Gemini"), kind)
        combined = copy.deepcopy(self.combined)
        combined["views"]["official"]["columns"]["all"]["gemini-3-8-flash"]["P"]["ratio"] = 0.001
        html = tables.page("en", self.data, self.config, self.scores, combined)
        start = html.index('data-docs="official" data-measure="P"')
        gemini = re.search(r'<th scope="row"><bdi dir="ltr">Gemini.*?</tr>', html[start:], re.S).group(0)
        self.assertIn("mk-c mk-o", gemini)                                      # a flagged model that leads is marked

    def test_ps_v1_and_old_print_have_the_new_rows_with_their_notes(self):
        hard = self.view("hard", "P")
        names = " ".join(r[1] for r in self.rows(hard))
        for name in ("Claude Haiku", "Gemini", "Google Vision", "Google Document AI", "Rivok Lite", "Tesseract (Fast)"):
            self.assertIn(name, names)
        self.assertIn("refused 10 of 144", hard)
        self.assertIn(f'data-docs="hard">{m.TEXT["en"]["disagree"]}', self.section("modern"))
        old = self.section("old-books")
        self.assertIn("refused 4 of 30", old)
        self.assertIn(">24.25%", old.replace('<span class="best-mark mk-c mk-o">', ""))

    def test_notes_sit_behind_an_asterisk_and_are_read_when_the_table_is_opened(self):
        view = self.view("office", "P")
        for start in ("Claude Haiku", "Gemini", "Google Document AI"):
            label = next(r[2] for r in self.rows(view) if r[1].startswith(start))
            self.assertIn('<span class="star" aria-hidden="true">*</span>', label)
            self.assertIn("star-note", label)
        self.assertIn('<details class="show-all">', view)
        gemini = next(r[2] for r in self.rows(self.view("official", "P")) if r[1].startswith("Gemini"))
        self.assertIn("A Gemini model had a part in building some of the reference texts of the modern-print set.", gemini)
        css = (Path(tables.ROOT) / "site.css").read_text(encoding="utf-8")
        self.assertIn(".set-block .star-note { display: none; }", css)
        self.assertIn(".set-block:has(> details.show-all[open]) .star-note { display: block; }", css)
        self.assertIn("@supports not selector(:has(*)) { .set-block .star-note", css)

    def values(self, cells):
        return [re.sub(r"<[^>]+>", "", c.split("<details")[0]).split(" (")[0] for c in re.findall(r"<td.*?</td>", cells, re.S)]

    def test_0_4_1_figures_and_the_literature_model_by_itself(self):
        old = next(r for r in self.rows(self.section("old-books")) if "ours" in r[0])
        self.assertTrue(self.values(old[3])[0].startswith("13.60%"), self.values(old[3]))
        _, _, label, cells = next(r for r in self.rows(self.section("literature")) if "ours" in r[0])
        values = self.values(re.sub(r'<span class="reader-access row-tag figure-tag">[^<]*</span> ', "", cells))
        self.assertTrue(values[0].startswith("3.85%") and values[1].startswith("17.09%"), values)
        unpointed, pointed = re.findall(r"<td.*?</td>", cells, re.S)
        self.assertIn('<span class="reader-access row-tag figure-tag">model alone</span>', unpointed)     # the visible tag, no asterisk
        self.assertNotIn('class="star"', unpointed)
        self.assertNotIn("row-tag", pointed)
        self.assertIn("the model by itself, not the whole system", label)
        self.assertNotIn("mk-", unpointed)                                                   # no longer the column's best
        self.assertNotIn("5.54%", self.section("literature"))

    def test_the_model_alone_figure_is_labelled_by_asterisk_or_by_a_visible_tag_as_set(self):
        config = copy.deepcopy(self.config)
        config["sets"]["pby-h-open"]["model_alone_label"] = "asterisk"
        html = tables.page("he", self.data, config, self.scores, self.combined)
        section = re.search(r'<section id="literature" .*?</section>', html, re.S).group(0)
        cells = next(r for r in self.rows(section) if "ours" in r[0])[3]
        unpointed = re.findall(r"<td.*?</td>", cells, re.S)[0]
        self.assertIn('<span class="star" aria-hidden="true">*</span>', unpointed)
        self.assertNotIn("row-tag", unpointed)
        config["sets"]["pby-h-open"]["model_alone_label"] = "nothing"
        with self.assertRaises(m.SetError):
            tables.page("he", self.data, config, self.scores, self.combined)

    def test_0_4_1_has_a_figure_in_every_choice_and_0_4_0_is_gone(self):
        self.assertEqual([k for k in self.config["cells"] if "heocr-0.4.0" in k], [])
        self.assertNotIn("heocr-0.4.0", json.dumps(self.combined))
        for html in self.pages.values():
            self.assertNotIn("0.4.0", html.split('<main id="main"')[1].split("</main>")[0])
        for docs, wanted in (("all", "10.9%"), ("office", "0.9%"), ("official", "21.1%"), ("hard", "5.3%")):
            ours = next(r for r in self.rows(self.view(docs, "P")) if "ours" in r[0])
            self.assertTrue(self.values(ours[3])[0].startswith(wanted), (docs, self.values(ours[3])))
            self.assertNotIn("in preparation", ours[3])
        office = next(r for r in self.rows(self.view("office", "P")) if "ours" in r[0])
        self.assertIn("registered figure, pooled: 0.9%", office[3].replace("&#x27;", "'"))
        ucw = next(r for r in self.rows(self.section("reports")) if "ours" in r[0])
        self.assertTrue(self.values(ucw[3])[0].startswith("73.1%"), self.values(ucw[3]))
        for html in self.pages.values():                                               # no cell on the page waits for a figure
            self.assertNotIn('class="pending"', re.sub(r'<td class="num"><span class="pending">(?:not tested|לא נמדד)</span></td>', "",
                                                       html.split('<main id="main"')[1].split("</main>")[0]))
        self.assertNotIn("ahead of", self.pages["en"])
        self.assertNotIn("beats", self.pages["en"])

    def test_the_literature_services_have_both_columns_and_their_notes_name_the_column(self):
        section = self.section("literature").replace("&#x27;", "'")
        for start, unpointed, pointed in (("Claude Haiku", "4.88%", "20.19%"), ("Gemini", "6.52%", "7.44%")):
            classes, _, label, cells = next(r for r in self.rows(section) if r[1].startswith(start))
            self.assertNotIn("extra", classes, start)                            # alone in its family: shown closed
            values = self.values(cells)
            self.assertTrue(values[0].startswith(unpointed) and values[1].startswith(pointed), (start, values))
        self.assertIn("Unpointed: The service's safety filter refused 1 of 96 images", section)

    def test_no_note_is_about_how_we_worked(self):
        for lang, html in self.pages.items():
            body = html.split('<main id="main"')[1].split("</main>")[0].replace("&#x27;", "'")
            for words in ("rebuilt page list", "clean-up", "sent as high-quality JPEG", "run record", "Descriptive",
                          "registered test", "cautious check", "Held-out results only", "registered result", "automated check couldn't",
                          "Ran natively", "רשימת ההרצה", "JPEG", "ברשומת ההרצה", "תיאורי", "המבחן שהוגדר מראש", "מערך בדיקה סגור"):
                self.assertNotIn(words, body, (lang, words))
        for kept in ("safety filter refused", "were sent smaller", "repeated a few lines", "had a part in building", "low effort",
                     "model by itself", "print kind chosen"):
            self.assertIn(kept, self.pages["en"].replace("&#x27;", "'"), kept)

    def test_who_scored_is_said_once_in_the_first_section_notes(self):
        for lang in ("he", "en"):
            sentence = f.main_sets.TEXT[lang]["scored_by"]
            self.assertEqual(self.pages[lang].replace("&#x27;", "'").count(sentence), 1, lang)
            notes = re.search(r'<details class="benchmark-notes.*?</details>', self.section("modern", lang), re.S).group(0)
            self.assertIn(sentence, notes.replace("&#x27;", "'"))

    def test_literature_notes_say_which_figure_picks_the_family_row(self):
        for lang in ("he", "en"):
            notes = re.search(r'<details class="benchmark-notes.*?</details>', self.section("literature", lang), re.S).group(0)
            self.assertIn(f.TEXT[lang]["lit_choice"], notes.replace("&#x27;", "'"))

    def test_old_books_has_one_column_and_our_rows_carry_a_tag_with_the_kind_behind_the_icon(self):
        old = self.section("old-books")
        head = re.search(r"<thead>.*?</thead>", old, re.S).group(0)
        self.assertEqual(len(re.findall('<th scope="col">', head)), 2)
        self.assertIn("All lines: ", old)
        for key, kind in (("old-books", "Print kind chosen: old print."), ("literature", "literature; pointed column: pointed.")):
            label = next(r[2] for r in self.rows(self.section(key)) if "ours" in r[0])
            self.assertIn('<span class="reader-access row-tag">print kind chosen</span>', label)
            self.assertIn(kind, label.split("<details")[1])
        self.assertNotIn("shown-mark", self.pages["he"])
        self.assertNotIn("מוצגת בתצוגה הסגורה", self.pages["he"])

    def test_one_language_per_page(self):
        en = self.pages["en"].split("<main")[1].split("</main>")[0]
        self.assertEqual(re.findall(r"[֐-׿]", re.sub(r"<[^>]+>", "", en)), [])


if __name__ == "__main__":
    unittest.main()

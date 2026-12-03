import copy
import re
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as tables  # noqa: E402
import main_sets as m  # noqa: E402

FAMILIES = ["google", "rivok", "tesseract", "claude", "gemini", "openai"]


def row(id, family=None, rank=None, **extra):
    return {"id": id, "family": family, "rank": None if rank is None else Fraction(rank), **extra}


class FamilyChoiceTest(unittest.TestCase):
    def test_the_better_row_of_each_family_and_our_row_are_shown(self):
        rows = [row("ours", rank=9, ours=True), row("full", "rivok", 2), row("lite", "rivok", 3), row("kraken", rank=1)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES), {"ours", "full"})

    def test_a_tie_shows_both(self):
        rows = [row("vision", "google", 2), row("docai", "google", 2), row("drive", "google", 3)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES), {"vision", "docai"})

    def test_a_family_with_nothing_measured_has_no_row(self):
        rows = [row("ours", ours=True, rank=1), row("claude", "claude", None)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES), {"ours"})

    def test_a_partial_row_is_never_the_choice_even_when_it_is_the_best(self):
        rows = [row("part", "rivok", 1, partial=True), row("full", "rivok", 5)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES), {"full"})
        self.assertEqual(m.shown_by_default([row("part", "rivok", 1, partial=True)], FAMILIES), set())

    def test_higher_is_better_where_the_measure_says_so(self):
        rows = [row("a", "rivok", 60), row("b", "rivok", 70)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES, higher=True), {"b"})

    def test_rows_are_in_the_order_of_the_result_paid_or_not(self):
        rows = [row("mine", rank=5, ours=True), row("paid", "claude", 1, paid=True), row("none", "google")]
        self.assertEqual([r["id"] for r in m.ordered(rows)], ["paid", "mine", "none"])
        self.assertEqual([r["id"] for r in m.ordered(rows, higher=True)], ["mine", "paid", "none"])

    def test_an_unlisted_reader_fails_the_build(self):
        with self.assertRaises(m.SetError):
            m.family_of(m.load_config(), "somebody-new")


class PageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.config, cls.scores = tables.load(), m.load_config(), m.load_scores()
        cls.pages = {lang: tables.page(lang, cls.data, cls.config, cls.scores) for lang in ("he", "en")}

    def section(self, set_id, lang="en"):
        return re.search(rf'<section id="{set_id}" .*?</section>', self.pages[lang], re.S).group(0)

    def default_rows(self, set_id):
        rows = re.findall(r"<tr(?: class=\"([^\"]*)\")?><th scope=\"row\">(.*?)</th>", self.section(set_id), re.S)
        return [re.sub(r"<[^>]+>", "", label.split("<details")[0]) for classes, label in rows if "extra" not in classes.split()]

    def test_sets_in_the_agreed_order_one_table_each_and_the_old_links_still_land(self):
        for lang, html in self.pages.items():
            self.assertEqual(re.findall(r'<section id="([^"]+)" class="wrap domain">', html)[:7], self.config["order"], lang)
            for set_id in self.config["order"]:
                self.assertEqual(self.section(set_id, lang).count("<table>"), 1, (lang, set_id))
                self.assertIn(f'href="#{set_id}"', html)
        self.assertNotIn('id="pby-h-v0"', self.pages["en"])                       # the older literature set stays in the archive

    def test_the_closed_table_is_our_row_and_the_best_of_each_family(self):
        expected = {
            "ph1": ["heocr 0.4.0, defaults", "Rivok Tesseract, defaults", "Stock Tesseract (tessdata_best), defaults", "Gemini 3.8 Flash",
                    "Google Cloud Vision", "Claude Haiku"],
            "ucw": ["heocr 0.4.0, defaults", "Rivok Tesseract, defaults", "Stock Tesseract (tessdata_best), defaults"],
            "p-mod-open": ["Claude Haiku", "Gemini", "Rivok Full", "heocr 0.4.0", "Tesseract (Tessdata Fast)", "Google Cloud Vision"],
            "p-hist-open": ["HeOCR P-hist", "Rivok Full", "Google Document AI", "Tesseract (Tessdata Best)"],
            "pby-h-open": ["HeOCR literature", "Rivok Lite", "Tesseract (Tessdata Best)", "Google Cloud Vision"],
            "pby-h-pointed": ["Google Document AI", "HeOCR pointed", "Rivok Full", "Tesseract (Tessdata Fast)"],
        }
        for set_id, starts in expected.items():
            shown = self.default_rows(set_id)
            self.assertEqual(len(shown), len(starts), (set_id, shown))
            for label, start in zip(shown, starts):
                self.assertTrue(label.startswith(start), (set_id, label, start))

    def test_the_button_counts_the_rows_it_opens_and_needs_no_script(self):
        for set_id in self.config["order"]:
            section = self.section(set_id)
            hidden = len(re.findall(r'<tr class="[^"]*\bextra\b', section))
            self.assertGreater(hidden, 0, set_id)
            self.assertIn(f'<details class="show-all"><summary><span class="when-closed">Show everything measured ({hidden} more)', section)
        self.assertIn("Kraken", self.section("p-mod-open"))
        self.assertIn("Qwen", self.section("p-mod-open"))

    def test_no_untested_rows_no_best_marks_and_paid_services_marked(self):
        for lang, html in self.pages.items():
            for word in ("Not tested", "not run", "לא נבדק", "benchmark-best"):
                self.assertNotIn(word, re.sub(r'<details class="benchmark-notes.*?</details>', "", html, flags=re.S), (lang, word))
        claude = re.search(r"<th scope=\"row\"><bdi dir=\"ltr\">Claude.*?</th>", self.section("p-mod-open"), re.S).group(0)
        self.assertIn("reader-access-paid", claude)
        for set_id in ("psv1", "ucw"):
            for word in ("Google", "Claude", "Gemini"):
                self.assertNotIn(word, self.section(set_id).split("<tbody>")[1])

    def test_gemini_says_beside_its_row_that_it_took_part_in_the_references(self):
        gemini = re.search(r"<th scope=\"row\"><bdi dir=\"ltr\">Gemini.*?</th>", self.section("p-mod-open"), re.S).group(0)
        outside_icon = re.sub(r"<details.*?</details>", "", gemini, flags=re.S)
        self.assertIn("Took part in building the references", outside_icon)

    def test_each_model_table_carries_the_ranking_line_and_our_p_mod_row_the_registered_verdict(self):
        for set_id in self.config["sets"]:
            for lang in ("he", "en"):
                self.assertIn('<p class="benchmark-claim">', self.section(set_id, lang), (set_id, lang))
        self.assertIn("The registered verdict for HeOCR", self.section("p-mod-open"))

    def test_tesseract_is_one_family_and_each_row_names_its_data_file(self):
        for set_id in self.config["sets"]:
            section = self.section(set_id)
            names = [re.sub(r"<[^>]+>", "", n) for n in re.findall(r'<th scope="row"><bdi dir="ltr">(Tesseract[^<]*)</bdi>', section)]
            self.assertEqual(sorted(names), ["Tesseract (Tessdata Best)", "Tesseract (Tessdata Fast)"], set_id)
            self.assertEqual(len([n for n in self.default_rows(set_id) if n.startswith("Tesseract")]), 1, set_id)
        self.assertNotIn(">Tessdata", self.pages["en"].split("<main")[1])

    def test_the_shown_member_is_marked_and_the_page_says_the_choice_is_made_on_the_same_set(self):
        for set_id in self.config["order"]:
            for lang in ("he", "en"):
                section = self.section(set_id, lang)
                self.assertIn(m.TEXT[lang]["choice_note"], section.replace("&#x27;", "'"), (set_id, lang))
                for classes, label in re.findall(r"<tr(?: class=\"([^\"]*)\")?><th scope=\"row\">(.*?)</th>", section, re.S):
                    if "shown-mark" in label:
                        self.assertNotIn("extra", classes.split())
                        self.assertNotIn("ours", classes.split())
        self.assertEqual(self.section("p-mod-open").count('class="shown-mark"'), 3)       # Google, Rivok, Tesseract had a choice

    def test_a_partial_row_is_listed_with_its_count(self):
        config = copy.deepcopy(self.config)
        config["sets"]["p-mod-open"]["partial"] = {"rivok-full": 12}
        html = m.model_section("en", config, self.scores, "p-mod-open")
        full = re.search(r'<tr class="extra"><th scope="row"><bdi dir="ltr">Rivok Full.*?</th>', html, re.S)
        self.assertIsNotNone(full)
        self.assertIn("Partial: on 12 pages", full.group(0))

    def test_gemini_is_flagged_once_in_view(self):
        gemini = re.search(r"<th scope=\"row\"><bdi dir=\"ltr\">Gemini.*?</th>", self.section("p-mod-open"), re.S).group(0)
        self.assertEqual(re.sub(r"<details.*?</details>", "", gemini, flags=re.S).count("flagged diagnostic"), 1)

    def test_a_system_has_a_row_only_on_the_sets_it_ran_on(self):
        for set_id, count in (("ph1", 10), ("psv1", 4), ("ucw", 6)):
            self.assertEqual(len(re.findall(r"<tr(?: class=\"[^\"]*\")?><th scope=\"row\">", self.section(set_id))), count, set_id)
        for name in ("Rivok Tesseract Lite", "tessdata_fast"):
            self.assertIn(name, self.section("ucw"))
            self.assertNotIn(name, self.section("psv1"))

    def test_ph1_service_rows_say_in_view_what_happened_to_their_images_and_claim_no_lead(self):
        section = self.section("ph1")
        def in_view(start):
            label = re.search(rf'<th scope="row"><bdi dir="ltr">{start}.*?</th>', section, re.S).group(0)
            return re.sub(r"<[^>]+>", " ", re.sub(r"<details.*?</details>", "", label, flags=re.S)).replace("&#x27;", "'")
        self.assertIn("On one photo the model repeated a few lines until it was cut off", in_view("Claude Haiku"))
        self.assertIn("5 of 52 photos were over the service's size limit and were sent smaller", in_view("Claude Haiku"))
        self.assertIn("10 of 52 images were sent as high-quality JPEG", in_view("Claude Haiku"))
        self.assertIn("refused 4 of 52 images", in_view("Gemini"))
        self.assertIn("5 of 52 photos", in_view("Google Document AI"))
        for word in ("ahead of", "beats", "slightly"):
            self.assertNotIn(word, section)

    def test_ph1_says_the_two_measures_disagree_and_that_a_claude_model_is_compared(self):
        for lang in ("he", "en"):
            ph1 = self.section("ph1", lang).replace("&#x27;", "'")
            for key in ("disagree", "o_note_last", "scored_by"):
                self.assertEqual(ph1.count(m.TEXT[lang][key]), 1, (lang, key))
            for set_id in ("psv1", "ucw"):                       # same leader or one measure, and no Claude row
                for key in ("disagree", "scored_by"):
                    self.assertNotIn(m.TEXT[lang][key], self.section(set_id, lang), (set_id, key))
        data = copy.deepcopy(self.data)
        data["cells"]["ph1|heocr|all_o"]["value"] = 0.1                          # same leader on both: the line goes away
        html = tables.page("en", data, self.config, self.scores)
        ph1 = re.search(r'<section id="ph1" .*?</section>', html, re.S).group(0)
        self.assertNotIn(m.TEXT["en"]["disagree"], ph1)

    def test_a_note_without_its_count_or_with_another_count_fails_the_build(self):
        for change in (lambda c: c.pop("ph1|gemini_flash|n:blocked"), lambda c: c["ph1|claude_haiku|n:capped"].update(value=2)):
            data = copy.deepcopy(self.data)
            change(data["cells"])
            with self.assertRaises(tables.DataError):
                tables.page("en", data, self.config, self.scores)

    def test_our_row_on_a_model_set_is_named_model_alone(self):
        for set_id in (k for k, v in self.config["sets"].items() if not v.get("lanes")):
            ours = re.findall(r'<tr class="ours[^"]*"><th scope="row">(.*?)<details', self.section(set_id), re.S)
            self.assertEqual(len(ours), 1, set_id)
            self.assertIn("model alone", ours[0])
            self.assertIn("מודל בלבד", self.section(set_id, "he"))

    def test_our_row_on_a_model_set_is_the_registered_model_whatever_its_rank(self):
        config = copy.deepcopy(self.config)
        config["sets"]["pby-h-open"]["heocr_model"] = "heocr-old-print-v1-0"        # not the lowest of ours: it is still our row
        html = m.model_section("en", config, self.scores, "pby-h-open")
        ours = re.findall(r'<tr class="ours[^"]*"><th scope="row">(.*?)<details', html, re.S)
        self.assertEqual(len(ours), 1)
        self.assertIn("P-hist MEASURED v1.0", ours[0])
        for set_id, set_config in self.config["sets"].items():
            self.assertEqual(set_config["heocr_model"], m.rel.HEOCR_ROLE[set_id], set_id)

    def test_p_mod_shows_both_measures_with_the_system_row_ours_and_the_older_model_under_the_button(self):
        section = self.section("p-mod-open")
        self.assertIn('<th scope="col">CER</th><th scope="col">CER, order and spacing ignored</th>', section)
        self.assertRegex(section, r'<tr class="ours"><th scope="row"><bdi dir="ltr">heocr 0\.4\.0</bdi>, defaults')
        older = re.search(r'<tr class="extra"><th scope="row"><bdi dir="ltr">HeOCR modern MEASURED v1\.0</bdi>, model alone', section)
        self.assertIsNotNone(older)
        self.assertIn("Evaluations on this set: 1", section)
        self.assertIn("Adjusted interval (for up to 1 evaluations)", section)
        self.assertNotIn("No per-reader interval", section)
        self.assertIn("Earlier run on CPU", section)

    def test_the_sentence_that_the_measures_disagree_follows_the_figures_and_no_lead_is_claimed(self):
        self.assertIn(m.TEXT["en"]["disagree"], self.section("p-mod-open"))
        self.assertIn(m.TEXT["he"]["disagree"], self.section("p-mod-open", "he"))
        self.assertTrue(m.measures_disagree(self.config, "p-mod-open", self.config["sets"]["p-mod-open"]))
        agree = copy.deepcopy(self.config)
        agree["cells"]["p-mod-open|claude-haiku-5-5|O"]["value"] = 0.1
        self.assertFalse(m.measures_disagree(agree, "p-mod-open", agree["sets"]["p-mod-open"]))
        self.assertNotIn("ahead of", self.section("p-mod-open"))
        self.assertNotIn("beats", self.section("p-mod-open"))

    def test_who_scored_p_mod_is_said_in_the_notes_box_not_in_view(self):
        for lang in ("he", "en"):
            section = self.section("p-mod-open", lang)
            notes = re.search(r'<details class="benchmark-notes.*?</details>', section, re.S).group(0)
            self.assertIn(m.TEXT[lang]["scored_by"], notes.replace("&#x27;", "'"))
            self.assertEqual(section.count(m.TEXT[lang]["scored_by"]), 1)

    def test_every_p_mod_lane_figure_has_its_file(self):
        for key, cell in self.config["cells"].items():
            self.assertEqual(len(cell["source"]["sha256"]), 64, key)
            self.assertFalse(cell["source"]["path"].startswith("/"), key)

    def test_a_lane_without_a_figure_fails_the_build(self):
        config = copy.deepcopy(self.config)
        del config["cells"]["p-mod-open|heocr-0.4.0|O"]
        with self.assertRaises(m.SetError):
            m.model_section("en", config, self.scores, "p-mod-open")


if __name__ == "__main__":
    unittest.main()

import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as tables  # noqa: E402
import ext_summary  # noqa: E402
import fill_modern_documents as copier  # noqa: E402
import four_tables as f  # noqa: E402
import main_sets as m  # noqa: E402

SECTIONS = ["modern", "wide", "old-books", "literature"]         # UC-W off the site (Shay 12-09)


SITE_ROWS = "04a01e1e7cc74ffd4102554b3687288e967d82b08ff2eca21ce8484388808d60"      # eval's file with every 0.4.30 figure (restricted-eval #4928)
WHEEL = "fc33d1e6"      # 0.4.30's published wheel

POINTED_MODEL = "heocr-reader-fullypointed v1.0"          # our best model on the pointed pages, a row of its own


class FourTablesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.config, cls.scores = tables.load(), m.load_config(), m.load_scores()
        cls.combined = f.load_combined()
        cls.release = json.loads(f.RELEASE_CHECK.read_text(encoding="utf-8"))
        cls.current = cls.data["heocr_version"]                                  # the release every table names
        cls.current_reader = f'heocr {cls.current}'
        cls.previous_reader = f'heocr {cls.release["previous_version"]}'
# sets that name their own release (eval 12-22, 12-24), by page section
        cls.own_readers = {key: f'heocr {results["release"]}' for key, path in (("handwriting", f.HANDWRITING), ("office-files", f.BORN_DIGITAL), ("pdf-files", f.BORN_DIGITAL_PDF), ("table-scans", f.TABLE_SCANS))
                           if (results := json.loads(path.read_text(encoding="utf-8"))["results"]).get("release")}
        cls.print_release = f.print_release()                                     # old books and literature: a chosen-kind row and a defaults row
        cls.own_readers["old-books"] = cls.print_reader = f'heocr {cls.print_release["version"]}'
        cls.own_readers["modern"] = cls.modern_reader = f'heocr {cls.combined["heocr_release"]["version"]}'      # its own data file
        cls.pages = {lang: tables.page(lang, cls.data, cls.config, cls.scores, cls.combined) for lang in ("he", "en")}

    def section(self, key, lang="en"):
        return re.search(rf'<section id="{key}" .*?</section>', self.pages[lang], re.S).group(0)

    def earlier_comparison(self, key, lang="en"):
        return self.section(key, lang).split('<details class="method historical-benchmark">', 1)[1]

    def view(self, docs, measure, lang="en"):
        section = self.section("modern", lang)
        start = section.index(f'<div class="view" data-docs="{docs}" data-measure="{measure}">')
        end = section.find('<div class="view" data-docs=', start + 10)
        return section[start:end if end > 0 else len(section)]

    def rows(self, html):
        return [(set(classes.split()), re.sub(r"<[^>]+>", "", label.split("<details")[0]).replace("*", ""), label, cells)
                for classes, label, cells in re.findall(r'<tr(?: class="([^"]*)")?(?: data-[a-z0-9-]+="[^"]*")*><th scope="row">(.*?)</th>(.*?)</tr>', html, re.S)]

    def test_four_sections_and_old_links_still_land(self):
        for lang, html in self.pages.items():
            self.assertEqual(re.findall(r'<section id="([^"]+)" class="wrap domain">', html)[:4], SECTIONS, lang)
            for old in f.LEGACY:
                self.assertEqual(html.count(f'id="{old}"'), 1, (lang, old))

    def test_external_benchmarks_are_below_ours_and_in_the_requested_order(self):
        expected = ["dictarashi", "hebocrbench", "glotocr", "omniparsebench", "metatr", "churro-ds", "cc-ocr-mtvqa-rrc-mlt",
                    "docatlas-hebrew", "hazefira-historical-press", "historical-hebrew-print-ocr"]
        cards = json.loads(f.EXTERNAL.read_text(encoding="utf-8"))
        for lang, html in self.pages.items():
            self.assertIn('href="#external-benchmarks"', html)
            self.assertLess(html.index('id="literature"'), html.index('id="external-benchmarks"'))
            section = self.section("external-benchmarks", lang)
            self.assertRegex(section, r'^<section id="external-benchmarks" class="wrap domain"><h2>.+?</h2><p class="note">')
            disclosure = '<details class="external-benchmarks"><summary>'
            self.assertLess(section.index('aria-labelledby="xs-title"'), section.index(disclosure))
            full_cards = section.split(disclosure, 1)[1]
            self.assertIn(('כל הפירוט' if lang == 'he' else 'Full details') + '</summary>', full_cards)
            self.assertEqual(full_cards.count('<article class="external-card"'), len(expected))
            self.assertEqual(re.findall(r'<article class="external-card" id="external-([^"]+)">', section), expected)
            self.assertEqual(section.count('class="note external-sources"'), len(expected))
            placeholder = "בקרוב" if lang == "he" else "TBA"
            for card in cards:
                if not (card.get("results") or card.get("no_printed_hebrew_checked") or card.get("no_row")):
                    article = section.split(f'id="external-{card["id"]}">', 1)[1].split("</article>", 1)[0]
                    self.assertIn(f"<p>{placeholder}</p>", article)

    def test_external_no_row_cards_and_summary_use_their_dispositions(self):
        cards = json.loads(f.EXTERNAL.read_text(encoding="utf-8"))
        excluded = {"metatr", "cc-ocr-mtvqa-rrc-mlt"}
        self.assertTrue(excluded.issubset(card["id"] for card in cards if card.get("no_row")))
        for card in (card for card in cards if card["id"] in excluded):
            for lang in self.pages:
                section = self.section("external-benchmarks", lang)
                row = section.split(f'id="xs-{card["id"]}">', 1)[1].split("</li>", 1)[0]
                article = section.split(f'id="external-{card["id"]}">', 1)[1].split("</article>", 1)[0]
                self.assertIn(f'<p>{card["no_row"]["text"][lang]}</p>', article)
                self.assertIn(f'{card["no_row"]["summary"][lang]}</span>', row)
                self.assertNotIn('class="xs-strip none"', row)
                self.assertNotIn("<table>", row + article)

    def test_external_results_keep_partial_rows_visible_and_put_overlap_behind_an_icon(self):
        card = {"id": "fixture", "name": "Fixture", "results": {
            "source_sha256": "a" * 64,
            "columns": [{"label": {"en": "First"}}, {"label": {"en": "Second"}, "higher": True}],
            "rows": [{"name": "Reader A", "cells": [{"value": 0}, {"value": 0}]},
                     {"name": "Reader B", "cells": [None, {"value": 0}], "overlap": {"en": "<checked wording>"}}],
        }}
        table = f.external_table("en", card, "0.4.8")
        self.assertIn('data-higher="2"', table)
        self.assertIn('data-sort-2="0.0"', table)
        self.assertNotIn('class="extra"', table)
        self.assertIn('<span class="star" aria-hidden="true">*</span>', table)
        self.assertIn('<details class="cell-more"><summary title="About this row" aria-label="About this row"></summary>'
                      '<small class="benchmark-fraction">* &lt;checked wording&gt;</small></details></th>', table)

    def test_dictarashi_notes_below_the_table_are_collapsed(self):
        for lang in self.pages:
            card = self.section("external-benchmarks", lang).split('id="external-dictarashi">', 1)[1].split("</article>", 1)[0]
            self.assertIn('<details class="benchmark-notes benchmark-notes-table"><summary>', card.split("</table>", 1)[1])

    def test_the_rivok_labs_set_is_withdrawn_and_its_open_model_shows_only_our_own_runs(self):
        cards = json.loads(f.EXTERNAL.read_text(encoding="utf-8"))   # Shay 2026-12-13: Rivok Labs' own set and its results, taken down
        self.assertNotIn("rivok", [card["id"] for card in cards])
        # Shay 2026-12-25: the open model is back on these cards, as our own runs at a pinned revision. OmniParseBench waits.
        shown = {}
        for card in cards:
            for row in (card.get("results") or {}).get("rows", ()):
                if "rivok" in json.dumps(row["name"]).lower():
                    shown[card["id"]] = row
        self.assertEqual(set(shown), {"dictarashi", "glotocr", "churro-ds", "docatlas-hebrew", "hazefira-historical-press"})
        # Text overlap with the training data Rivok published (for its Tesseract models) is marked; HaZefira has none (eval 12-25)
        self.assertEqual({card for card, row in shown.items() if row.get("overlap")}, set(shown) - {"hazefira-historical-press"})
        self.assertIn("26 of the 100 lines", shown["glotocr"]["overlap"]["en"])
        for card, row in shown.items():
            self.assertEqual(row["name"]["en"], "Rivok Paddle", card)
            for lang, words in (("en", ("7643e390", "our own run", "not a result Rivok published", "hasn't published this model's training data")),
                                ("he", ("7643e390", "זו הרצה שלנו", "ולא תוצאה ש־Rivok פרסמה", "נתוני האימון של המודל הזה לא פורסמו"))):
                for text in words:
                    self.assertIn(text, row["note"][lang], card)
        for lang, html in self.pages.items():
            self.assertNotIn("external-rivok", html, lang)
            self.assertNotIn("rivoklabs.com", html, lang)

    def test_glotocr_shows_our_row_and_rivok_paddle(self):
        card = next(card for card in json.loads(f.EXTERNAL.read_text(encoding="utf-8")) if card["id"] == "glotocr")
        self.assertEqual([row.get("ours") for row in card["results"]["rows"]], [True, False])
        summary, = f.external_summaries([card], self.current)
        self.assertEqual(summary["status"], "measured")
        self.assertEqual((summary["ours"]["name"]["en"], summary["defaults"]["value"]), ("heocr 0.4.30, modern documents chosen", 19.59))
        for lang in self.pages:
            section = self.section("external-benchmarks", lang)
            row = section.split('id="xs-glotocr">', 1)[1].split("</li>", 1)[0]
            article = section.split('id="external-glotocr">', 1)[1].split("</article>", 1)[0]
            self.assertIn('<span class="xs-status measured">', row)
            for block in (row, article):
                self.assertIn(f.e(card["results"]["notes"][0][lang]), block)
            # 12-24, eval (restricted-eval #4928): the second heocr row, one print kind chosen, names its setting
            ours = [r for r in self.rows(article) if "ours" in r[0]]
            self.assertEqual([self.values(r[3])[0] for r in sorted(ours, key=lambda r: "chosen" in r[1] or "נבחרו" in r[1])], ["19.59%", "19.08%"])
            self.assertEqual(article.count("--ocr-model modern-documents"), 1)
            self.assertIn("19.08", row.split('class="xs-row-name"', 1)[0])                       # Shay 12-24: the card shows our best row, the defaults beside it
            self.assertIn("19.59%", row.split('class="xs-defaults"', 1)[1].split("</span>", 1)[0])
            self.assertTrue(all('class="star"' in r[2] for r in ours))           # one reader, one overlap note

    def test_hazefira_shows_the_defaults_and_old_print_chosen(self):
        # 12-24, eval (restricted-eval FIGURES-11.json, and its training-overlap check of both old-print models)
        card = next(card for card in f.with_lead_differences(json.loads(f.EXTERNAL.read_text(encoding="utf-8"))) if card["id"] == "hazefira-historical-press")
        summary, = f.external_summaries([card], self.current)
        self.assertEqual((summary["ours"]["name"]["en"], summary["ours"]["figure"]["value"], summary["defaults"]["value"]), ("heocr 0.4.30, old print chosen", 95.76, 95.37))
        self.assertEqual((summary["status"], summary["rank"], summary["systems_measured"], summary["lead_star"]), ("lead", 1, 5, None))    # the defaults' own lead is clear
        for lang in self.pages:
            article = self.section("external-benchmarks", lang).split('id="external-hazefira-historical-press">', 1)[1].split("</article>", 1)[0]
            ours = [r for r in self.rows(article) if "ours" in r[0]]
            self.assertEqual([self.values(r[3]) for r in ours], [["95.76%", "16.24%"], ["95.37%", "20.08%"]])
            self.assertIn("--ocr-model old-print", ours[0][2])

    def test_the_old_hebrew_print_set_shows_every_system_and_no_lead(self):
        # eval 01-01 (restricted-eval #4925, #4928): the benchmark author's 29 systems, three Claude models ahead of heocr
        card = next(card for card in json.loads(f.EXTERNAL.read_text(encoding="utf-8")) if card["id"] == "historical-hebrew-print-ocr")
        self.assertEqual(len(card["results"]["rows"]), 30)
        summary, = f.external_summaries([card], self.current)
        self.assertEqual((summary["ours"]["figure"]["value"], summary["defaults"]["value"]), (1.94, 2.66))
        self.assertEqual((summary["status"], summary["rank"], summary["systems_measured"], summary["best_other"]["name"]), ("close", 4, 30, "Claude Opus 5.6"))
        for lang in self.pages:
            article = self.section("external-benchmarks", lang).split('id="external-historical-hebrew-print-ocr">', 1)[1].split("</article>", 1)[0]
            ours = [r for r in self.rows(article) if "ours" in r[0]]
            self.assertEqual([self.values(r[3]) for r in ours], [["1.94%", "1.56%", "2.78%"], ["2.66%", "2.37%", "3.28%"]])
            self.assertEqual(len(self.rows(article)), 31)
            for text in ("huggingface.co/datasets/moshe-kraft/historical-hebrew-print-ocr", "creativecommons.org/licenses/by-sa/4.0/", "Moshe Kraft"):
                self.assertIn(text, article)
            self.assertNotIn("<img", article)

    def test_dictarashi_shows_the_defaults_and_literature_chosen(self):
        # 12-24, eval (restricted-eval #4156, FIGURES-12.json): behind DictaRashi's own model by a measurable gap; Close since 2027-01-01 by the size of the gap (CLOSE_POINTS)
        card = next(card for card in json.loads(f.EXTERNAL.read_text(encoding="utf-8")) if card["id"] == "dictarashi")
        summary, = f.external_summaries([card], self.current)
        self.assertEqual((summary["ours"]["name"]["en"], summary["ours"]["figure"]["value"], summary["defaults"]["value"]), ("heocr 0.4.30, literature chosen", 0.99, 1.63))
        self.assertEqual((summary["status"], summary["rank"], summary["systems_measured"], summary["best_other"]["name"]), ("close", 2, 5, "DictaRashi"))
        for lang in self.pages:
            article = self.section("external-benchmarks", lang).split('id="external-dictarashi">', 1)[1].split("</article>", 1)[0]
            ours = [r for r in self.rows(article) if "ours" in r[0]]
            self.assertEqual([self.values(r[3]) for r in ours], [["0.99%", "3.14%", "1.37%", "4.61%", "73.39%"], ["1.63%", "5.17%", "1.99%", "6.90%", "63.21%"]])
            self.assertIn("--ocr-model modern-literature", ours[0][2])

    def test_external_evaluation_counts_stand_on_our_rows_only_and_the_icon_names_them(self):
        def card(*cells, ours=True):
            return {"id": "x", "name": "X", "results": {"source_sha256": "0" * 64, "columns": [{"label": {"en": "A", "he": "A"}}],
                    "rows": [{"name": "heocr 0.4.19" if ours else "Other", "ours": ours, "cells": list(cells)}]}}
        for cell, label in (({"value": 50.0, "count": [9, 18], "evaluations": 11}, "Evaluations on this set"),
                            ({"value": 50.0, "evaluations": 11}, "Evaluations on this set"),
                            ({"value": 50.0, "interval": [40.0, 60.0], "evaluations": 11}, "Evaluations and interval")):
            html = f.external_table("en", card(cell), "0.4.19")
            self.assertEqual(html.count("Evaluations on this set: 11"), 1)
            self.assertIn(f'aria-label="{label}"', html)
            self.assertNotIn("Evaluations on this set: ", f.external_table("en", card(cell, ours=False), "0.4.19"))
        self.assertNotIn("Evaluations", f.external_table("en", card({"value": 50.0, "count": [9, 18]}), "0.4.19"))

    def test_external_summary_keeps_card_order_and_uses_signed_primary_figures(self):
        cards = json.loads(f.EXTERNAL.read_text(encoding="utf-8"))
        summaries = f.external_summaries(cards, self.current)
        self.assertEqual([row["id"] for row in summaries], [card["id"] for card in cards])
        for card, summary in zip(cards, summaries):
            self.assertTrue(all(summary["description"][lang] for lang in self.pages))
            self.assertEqual(summary["detail_id"], f'external-{summary["id"]}')
            results = card.get("results")
            if results:
                primary = results["columns"][0]
                self.assertEqual(summary["metric"]["label"], primary["label"])
                for key, our_row in (("ours", True), ("best_other", False)):
                    if summary[key] and summary[key]["figure"] is not None:
                        self.assertTrue(any(summary[key]["name"] == row["name"] and summary[key]["figure"] == row["cells"][0]
                                            for row in results["rows"] + f.best_model_entry(card) if f.is_heocr(row) == our_row))
            else:
                self.assertTrue(summary["flags"]["not_measured"])
                self.assertIsNone(summary["rank"])
                self.assertIsNone(summary["best_other"])
                self.assertEqual(summary["systems_measured"], 0)

    def test_external_summary_ranks_defaults_with_ties_and_missing_scores(self):
        for higher, best in ((False, 0), (True, 100)):
            card = {"id": "rivok", "name": "Fixture", "results": {
                "columns": [{"label": {"he": "מדד", "en": "Metric"}, "higher": higher}, {"label": {"en": "Other"}}],
                "rows": [
                    {"name": "heocr 0.4.10, direct line input", "ours": True, "cells": [{"value": best}, None]},
                    {"name": "heocr 0.4.10, defaults", "ours": True, "overlap": {"en": "Checked"}, "cells": [{"value": 50}, None]},
                    {"name": "heocr 0.4.9, defaults", "ours": True, "cells": [{"value": best}, None]},
                    {"name": "heocr 0.4.11, defaults", "ours": True, "cells": [None, {"value": best}]},
                    {"name": "Tied", "cells": [{"value": 50}, None]},
                    {"name": "Best", "cells": [{"value": best}, None]},
                    {"name": "No primary", "cells": [None, {"value": best}]},
                    {"name": "Not shown", "cells": [{"not_shown": True}, {"value": best}]},
                ],
            }}
            summary, = f.external_summaries([card], "0.4.10")
            self.assertEqual(summary["ours"]["name"], "heocr 0.4.10, defaults")
            self.assertEqual((summary["rank"], summary["systems_measured"]), (2, 3))
            self.assertEqual(summary["best_other"], {"name": "Best", "figure": {"value": best}})
            self.assertEqual(summary["metric"]["direction"], "higher" if higher else "lower")
            self.assertEqual(summary["flags"], {"overlap": True, "older_version": False, "not_measured": False, "several_parts": True})
            later, = f.external_summaries([card], "0.4.12")
            self.assertEqual(later["ours"]["version"], "0.4.11")
            self.assertTrue(later["flags"]["older_version"])
            self.assertTrue(later["flags"]["not_measured"])
            self.assertIsNone(later["rank"])

    def test_external_summary_close_by_the_size_of_the_gap(self):
        def status(ours, other, **extra):
            card = {"id": "rivok", "name": "Fixture", "results": {"columns": [{"label": {"en": "Metric"}, **extra}], "overlap_is_close": False,
                    "rows": [{"name": "heocr 0.4.6, defaults", "ours": True, "cells": [{"value": ours}]}, {"name": "Leader", "cells": [{"value": other}]}]}}
            return f.external_summaries([card], "0.4.6")[0]["status"]
        self.assertEqual([status(2.1, 0.1), status(2.11, 0.1), status(0.1, 2.1)], ["close", "behind", "lead"])
        self.assertEqual(status(50.0, 52.0, higher=True), "close")
        self.assertEqual(status(10, 11, higher=True, format="ratio"), "behind")

    def test_external_summary_close_by_intersecting_published_intervals(self):
        for higher, ours, other in ((False, 5, 2), (True, 2, 5)):
            card = {"id": "rivok", "name": "Fixture", "results": {
                "columns": [{"label": {"en": "Metric"}, "higher": higher}],
                "rows": [
                    {"name": "heocr 0.4.6, defaults", "ours": True, "cells": [{"value": ours, "interval": [2, 5]}]},
                    {"name": "Leader", "cells": [{"value": other, "interval": [1, 2] if other == 2 else [5, 6]}]},
                ],
            }}
            summary, = f.external_summaries([card], "0.4.6")
            self.assertEqual(summary["status"], "close")  # touching endpoints
            card["results"]["rows"][1]["cells"][0]["interval"] = [0, 1] if other == 2 else [6, 7]
            summary, = f.external_summaries([card], "0.4.6")
            self.assertEqual(summary["status"], "behind")
            card["results"]["rows"][1]["cells"][0].pop("interval")
            summary, = f.external_summaries([card], "0.4.6")
            self.assertEqual(summary["status"], "behind")

    def test_external_summary_only_renders_signed_results_and_closed_details(self):
        for lang, unmeasured in (("he", "לא נמדד עדיין"), ("en", "Not measured")):
            section = self.section("external-benchmarks", lang)
            summary, details = section.split('<div class="external-cards">', 1)
            self.assertEqual(re.findall(r'<li class="xs-item" id="xs-([^"]+)">', summary),
                             re.findall(r'<article class="external-card" id="external-([^"]+)">', details))
            self.assertEqual(summary.count('<details name="xs">'), 10)
            self.assertNotIn('<details name="xs" open', summary)
            self.assertIn(f'{unmeasured}</span>', summary)
            self.assertIn('aria-label="primary figure">✦' if lang == "en" else 'aria-label="המדד הראשי">✦', summary)
            self.assertNotIn("xs-example", summary)

    def test_each_table_has_one_heocr_system_row_from_its_own_run(self):
        for lang, html in self.pages.items():
            our_tables = html.split('<section id="external-benchmarks"', 1)[0]
            wide = re.search(r'<section id="wide" .*?</section>', our_tables, re.S).group(0)
            literature = re.search(r'<section id="literature" .*?</section>', our_tables, re.S).group(0)
            for table in re.findall(r"<table>.*?</table>", wide, re.S):   # one heocr row: this release (Shay 12-09)
                self.assertEqual([r[1].split(" ")[1] for r in self.rows(table) if r[1].startswith("heocr")], [self.release["kept"]["wide"]["release"]])
            for table in re.findall(r"<table>.*?</table>", literature, re.S):   # the print kind chosen, and the defaults (Shay 12-13, 12-17)
                self.assertEqual([r[1].split(" ")[1] for r in self.rows(table) if r[1].startswith("heocr ")], [self.print_release["version"]] * 2)
                self.assertEqual([r[1] for r in self.rows(table) if r[1].startswith("heocr-")], [r[1] for r in self.rows(table) if r[1].startswith(POINTED_MODEL)])
                self.assertEqual(sum(r[1].startswith(POINTED_MODEL) for r in self.rows(table)), 1)
            our_tables = our_tables.replace(wide, "").replace(literature, "")
            own = {key: re.search(rf'<section id="{key}" .*?</section>', our_tables, re.S).group(0) for key in self.own_readers}
            external = html.split('<section id="external-benchmarks"', 1)[1]
            for table in re.findall(r"<table>.*?</table>", external, re.S):
                chosen = [entry["name"][lang] for entry in f.best_models().values()]      # the second row, one print kind chosen
                ours = [r[1] for r in self.rows(table) if "ours" in r[0]]
                self.assertLessEqual(len([name for name in ours if not any(name.startswith(c) for c in chosen)]), 1, lang)
                self.assertLessEqual(len(ours), 2, lang)
            for table in re.findall(r"<table>.*?</table>", our_tables, re.S):
                rows = self.rows(table)
                ours = [r for r in rows if "ours" in r[0]]
                if table in our_tables.split('<section id="handwriting"', 1)[1].split("</section>", 1)[0]:      # our released handwriting models are ours too
                    ours = [r for r in ours if "(HeOCR" not in r[1]]
                self.assertEqual(len(ours), 2 if table in own["old-books"] else 1, (lang, [r[1] for r in rows]))
                self.assertFalse(any("extra" in r[0] for r in ours))
                self.assertEqual([r[1] for r in rows if r[1].lower().startswith("heocr") and "ours" not in r[0]], [], lang)
                named = tuple(self.own_readers[key] for key in own if table in own[key]) or (self.current_reader, self.previous_reader)
                self.assertTrue(ours[0][1].startswith(named), ours[0][1])
                self.assertNotIn("0.4.0", ours[0][1])
        for word in ("model alone", "off-domain", "MEASURED v1"):
            main = re.sub(r"<script>.*?</script>", "", self.pages["en"], flags=re.S).split("<main")[1]
            self.assertNotIn(f"<bdi dir=\"ltr\">HeOCR {word}", main)

    def test_the_current_release_row_with_the_runs_of_0_4_12(self):
        # 12-17: eval's 0.4.17 reads (published wheel 7be3da77; comparator: the 0.4.16 read). Byte-identical to 0.4.16 on PH1, PS-v1,
        # the pointed pages (default route too), P-hist-open, PBY-H v1, wide photo and DictaRashi: figures stay. DocAtlas: scored content
        # = 0.4.16's. OmniParseBench and CHURRO-DS score equal: figures stay. P-mod-open: the registered pooled figures are 0.4.17's,
        # the combined ones stay at 0.4.12 with a note. Wide (scan rendering), HaZefira, GlotOCR, ivrit.ai, PDF-D T and table-scans take
        # 0.4.17's own figures; Office v1 equals 0.4.14 on every measure, its character-error figures stay.
        self.assertEqual(self.current, "0.4.27")
        self.assertEqual(f.runs_version(self.data), self.release["version"])           # the 0.4.12 release check still applies
        self.assertEqual(self.release["version"], "0.4.12")
        self.assertEqual(f.HEOCR, f'heocr-{f.runs_version(self.data)}')
        self.assertEqual(set(self.data["heocr_runs"]["sections"]), {"wide", "old-books", "literature"})
        identical = {"en": "gives exactly the same text output as heocr 0.4.16, 0.4.15, 0.4.14, 0.4.13 and 0.4.12", "he": "מפיקה בדיוק את אותו טקסט כמו heocr 0.4.16, 0.4.15, 0.4.14, 0.4.13 ו־0.4.12"}
        for lang, html in self.pages.items():
            for key in SECTIONS:
                note = f.runs_note(self.data, key)[lang].replace("{{", "").replace("}}", "")
                self.assertIn(WHEEL if key == "wide" else "f387c08e", note)
                self.assertNotIn("c0bce78b", note)
                self.assertEqual(identical[lang] in note, key in ("modern", "literature"), (lang, key))   # PH1 and PS-v1; the pointed pages
                self.assertEqual("PBY-H v1" in note, key == "literature", (lang, key))
                self.assertEqual("P-mod-open" in note, key == "modern", (lang, key))              # where 0.4.17's text differs from 0.4.16's
                self.assertEqual("0.4.12" in note, key != "wide", (lang, key))                 # wide: 0.4.30's own figures
                section = re.sub(r"<[^>]+>", "", self.section(key, lang))
                ours = [r for r in self.rows(self.section(key, lang)) if "ours" in r[0] and not r[1].startswith(POINTED_MODEL)]
                self.assertTrue(ours and all(r[1].startswith({"modern": self.modern_reader, "wide": "heocr 0.4.30"}.get(key, self.print_reader)) for r in ours), (lang, key))
                self.assertEqual(f.e(note) in section, key == "wide", (lang, key))            # the others have their own release's note
        # every card row is named 0.4.17, names its wheel and says how its output relates to the figures shown, in both languages
        phrases = {}
        cards = json.loads(f.EXTERNAL.read_text(encoding="utf-8")) + [json.loads(path.read_text(encoding="utf-8")) for path in (f.BORN_DIGITAL, f.BORN_DIGITAL_PDF, f.TABLE_SCANS)]     # handwriting has its own release and test
        for card in cards:
            for row in (card.get("results") or {}).get("rows", ()):
                if row.get("ours") and "release" not in card["results"]:           # a set with its own release has its own test
                    self.assertTrue(row["name"]["en"].startswith("heocr 0.4.19"), (card["id"], row["name"]))
                    self.assertTrue(row["name"]["he"].startswith("heocr 0.4.19"), (card["id"], row["name"]))
                    for lang in ("en", "he"):
                        self.assertIn("7be3da77", row["note"][lang])
                        self.assertNotIn("bundled models only", row["note"][lang])
                        self.assertNotIn("המודלים המצורפים בלבד", row["note"][lang])
                        self.assertNotIn("c78f8e44", row["note"][lang])
                    if card["id"] in phrases:
                        self.assertIn(phrases[card["id"]], row["note"]["en"])
                    else:
                        self.assertIn(identical["en"], row["note"]["en"])
                        self.assertIn(identical["he"], row["note"]["he"])
        self.assertNotIn("37 of the 48", json.dumps(cards))                     # RUN.json's looser count is not the site's (34)
        # Lead 12-09: every table shows the latest version; no external summary carries the "older version" flag
        cards = [card for card in json.loads(f.EXTERNAL.read_text(encoding="utf-8")) if card.get("results")]
        for summary in f.external_summaries(cards, self.current):
            self.assertFalse(summary["flags"]["older_version"], summary)

    def test_the_handwriting_section_shows_0_4_30_from_eval_s_scoring(self):
        card = json.loads(f.HANDWRITING.read_text(encoding="utf-8"))
        self.assertEqual(card["results"]["source_sha256"], "ca6eb588ace919f5a35cd3bc876988c9ca676cdf5e08354591632d5e7555fcd1")
        row = next(row for row in card["results"]["rows"] if row.get("ours"))
        self.assertEqual(row["source_sha256"], SITE_ROWS)
        self.assertIn(WHEEL, row["note"]["en"])
        # 12-24, eval (restricted-eval #4125): 24.94% was an experimental reader that never shipped, not heocr 0.4.18's
        self.assertNotIn("8730e15a52ae693de226436c05bb4ed839743310ebedd418e508ce455b783058", json.dumps(card))
        summarize = lambda results: f.external_summaries([{**card, "results": results}], self.current)[0]["status"]
        # Lead 12-26: the best NC reader takes the card's non-commercial row, and heads the card; "best other" is never one of our models; the defaults stay beside it
        summary, = f.external_summaries([card], self.current)
        self.assertEqual((summary["status"], summary["rank"], summary["systems_measured"]), ("lead", 1, 4))
        self.assertEqual(summary["ours"]["name"]["en"], "Experimental handwriting reader NC v0.1 (HeOCR, NC licence)")
        self.assertEqual((summary["ours"]["figure"]["value"], summary["defaults"]["value"]), (16.99, 27.61))
        self.assertTrue(summary["best_other"]["name"]["en"].startswith("Mishkefet v1 (third-party"))
        # eval 12-26 (restricted-eval #4372): the paired range against Mishkefet excludes zero, so this row's lead has no asterisk;
        # the difference is that row's alone: with it gone the intervals overlap and the asterisk is back
        self.assertIsNone(summary["lead_star"])
        for change in ({"lead_difference": None}, {"heocr_model": False}):
            rows = [{k: v for k, v in {**r, **change}.items() if v is not None and v is not False} if "lead_difference" in r else r for r in card["results"]["rows"]]
            rows = [r for r in rows if "heocr_model" in r or "NC v0.1" not in str(r["name"])]
            other, = f.external_summaries([{**card, "results": {**card["results"], "rows": rows}}], self.current)
            self.assertFalse(other["lead_star"]["paired"])
        system = {**card["results"], "rows": [r for r in card["results"]["rows"] if not r.get("heocr_model")]}
        self.assertEqual(summarize(system), "behind")                           # eval 12-22: overlap alone doesn't make this gap close
        self.assertEqual(summarize({**system, "overlap_is_close": True}), "close")
        self.assertIsNone(f.chosen_ours({**card["results"], "release": "0.4.26"}, "0.4.26"))     # only the set's own "release" lets a newer row in
        for lang, html in self.pages.items():
            section = html.split('<section id="handwriting"', 1)[1].split("</section>", 1)[0]
            ours = [r for r in self.rows(section) if "ours" in r[0]]
            # Shay 12-24: every row of ours is blue, and the table says so. Shay 12-25: one per kind. Lead 12-26: the table also keeps NC v1.2
            self.assertEqual([self.values(r[3])[0] for r in ours], ["16.99%", "18.52%", "19.10%", "27.61%"])
            self.assertEqual([r[1] for r in self.rows(section) if "HeOCR" in r[1] and "ours" not in r[0]], [])
            self.assertEqual(section.count("ours-legend"), 1)
            system, = (r for r in ours if r[1].startswith("heocr 0.4.30"))
            self.assertEqual(self.values(system[3])[:2], ["27.61%", "73.62%"])
            self.assertIn('href="#handwriting"', html)
            # the headline reader isn't inside the release, so the closed card gives 0.4.30 to the default settings figure only
            closed = html.split('id="xso-handwriting"', 1)[1].split('class="xs-place"', 1)[0]
            self.assertIn({"en": "default settings figure: heocr ", "he": "הנתון בהגדרות ברירת המחדל: heocr "}[lang] + '<bdi dir="ltr">0.4.30</bdi>', closed)
            self.assertNotIn({"en": "version <bdi", "he": "גרסה <bdi"}[lang], closed)
            # eval 12-26 (restricted-eval #4370): how some training lines were chosen stays with the figure, on the closed card and in the table
            for part in (closed, section):
                self.assertIn({"en": "chosen from a description of this benchmark&#x27;s pages. No page or text from it was used.",
                               "he": "נבחרו לפי תיאור של הדפים במבחן הזה. לא השתמשנו באף דף או טקסט ממנו."}[lang], part)
            # the opened card lists three rows of ours; NC v1.2 is in the full table only, and no page shows the internal name
            opened = html.split('id="xso-handwriting"', 1)[1].split("</li>\n", 1)[0]
            self.assertEqual([figure in opened for figure in ("16.99%", "18.52%", "27.61%", "19.10%")], [True, True, True, False])
            self.assertNotIn("NC v1.3", html)

    def test_churro_ds_shows_the_pages_with_no_overlap_beside_all_pages(self):
        # 12-24, eval (restricted-eval #4165, FIGURES-13.json): the rule filed for this set since 0.4.9. No claim of a gain.
        card = next(card for card in json.loads(f.EXTERNAL.read_text(encoding="utf-8")) if card["id"] == "churro-ds")
        self.assertEqual(card["results"]["source_sha256"], "3c66c248164158d7b99cff246c536f6d35f4419197c1bb1403ab8ed397fefccb")
        row, = (row for row in card["results"]["rows"] if row.get("ours"))
        self.assertEqual({cell["evaluations"] for cell in row["cells"]}, {44})
        # Lead 12-24: the pages with no overlap lead, in the table and on the card; the figure over all pages says what it includes
        self.assertEqual([cell["value"] for cell in row["cells"]], [76.66, 64.37, 0.353, 0.514])
        summary, = f.external_summaries([card], self.current)
        self.assertEqual((summary["ours"]["figure"]["value"], summary["beside"]["figure"]["value"], summary["flags"]["overlap"]), (76.66, 64.37, False))
        self.assertIn(WHEEL, row["note"]["en"])
        for lang, words in (("en", ("the 21 pages with no overlap", "9 of its 30")), ("he", ("21 העמודים ללא חפיפה", "9 מתוך 30"))):
            article = self.section("external-benchmarks", lang).split('id="external-churro-ds">', 1)[1].split("</article>", 1)[0]
            for text in words + ("64.37%", "76.66%", "0.514", "0.353", "56.73–72.24%", "70.77–82.17%", "0.407–0.624<", "0.272–0.445<"):
                self.assertIn(text, article)
            self.assertIsNone(re.search(r"improv|better than heocr|השתפר|שיפור", article))
            closed = self.pages[lang].split('id="xs-churro-ds">', 1)[1].split("</summary>", 1)[0]
            self.assertLess(closed.index("76.66%"), closed.index("64.37%"))
            self.assertIn({"en": "including 9 the same as, or close to, pages we trained on", "he": "כולל 9 זהים או כמעט זהים לעמודים שאימנו עליהם"}[lang], closed)
        plain = {"value": 5.0, "interval": [4.0, 6.0]}
        self.assertIn("4.0–6.0%", f.tables.detail(f.tables.STR["en"], plain))    # a percentage keeps its sign

    def test_sets_read_on_0_4_30_name_its_wheel_and_eval_s_file(self):
        # eval 12-24, figures now from restricted-eval #4928; the other sets follow as they are read
        cards = {card["id"]: card["results"] for card in json.loads(f.EXTERNAL.read_text(encoding="utf-8")) + [json.loads(path.read_text(encoding="utf-8")) for path in (f.BORN_DIGITAL, f.BORN_DIGITAL_PDF)] if card.get("results")}
        self.assertEqual({key for key, results in cards.items() if results.get("release") == "0.4.30"}, {"churro-ds", "dictarashi", "docatlas-hebrew", "glotocr", "hazefira-historical-press", "historical-hebrew-print-ocr", "omniparsebench", "office-v1", "pdf-d-t"})
        for key, evaluations in (("omniparsebench", 28), ("office-v1", 21), ("pdf-d-t", 22), ("glotocr", 65), ("hazefira-historical-press", 56),
                                 ("dictarashi", 61), ("docatlas-hebrew", 30), ("churro-ds", 44), ("historical-hebrew-print-ocr", 2)):
            row, = (row for row in cards[key]["rows"] if row.get("ours"))
            self.assertEqual(row["source_sha256"], SITE_ROWS)
            self.assertEqual({cell["evaluations"] for cell in row["cells"]}, {evaluations})
            for lang in ("en", "he"):
                self.assertTrue(row["name"][lang].startswith("heocr 0.4.30"))
                self.assertIn(WHEEL, row["note"][lang])
        self.assertEqual([cell["count"] for cell in cards["omniparsebench"]["rows"][0]["cells"]], [[10, 18], [12, 12]])
        self.assertEqual([cell["value"] for cell in cards["hazefira-historical-press"]["rows"][0]["cells"]], [95.37, 20.08])
        for key, values in (("dictarashi", [1.63, 5.17, 1.99, 6.9, 63.21]), ("docatlas-hebrew", [39.89, 25.75, 5.53, 18.43])):
            self.assertEqual([cell["value"] for row in cards[key]["rows"] if row.get("ours") for cell in row["cells"]], values)
        self.assertEqual([cell["value"] for cell in cards["glotocr"]["rows"][0]["cells"]], [19.59, 17.0, 11.38, 9.66, 27.8, 24.34, 21.98, 18.52, 11.43, 9.38, 32.52, 27.66])

    def test_the_office_files_section_shows_0_4_30_from_its_scorer_file(self):
        # Lead 12-09: Office v1 (eval's drawn 17 files) on the site, one heocr row, each format its own column
        card = json.loads(f.BORN_DIGITAL.read_text(encoding="utf-8"))
        self.assertEqual(card["results"]["source_sha256"], "13be04f49df052789c3ea6b9b4c86c206a99d8158c81f27c157260c9b673a93a")
        for lang, html in self.pages.items():
            section = html.split('<section id="office-files"', 1)[1].split("</section>", 1)[0]
            ours = [r for r in self.rows(section) if "ours" in r[0]]
            self.assertEqual(len(ours), 1)
            self.assertTrue(ours[0][1].startswith("heocr 0.4.30"), ours)
            self.assertEqual(self.values(ours[0][3]), ["0.48%", "1.71%", "3.08%"])
            self.assertEqual(len(self.rows(section)), 10)
            self.assertIn('href="#office-files"', html)

    def test_the_pdf_files_section_shows_0_4_30_from_its_scorer_file(self):
        # Lead 12-09: PDF-D T small set (eval's drawn 40 documents) next to the Office files, one heocr row
        card = json.loads(f.BORN_DIGITAL_PDF.read_text(encoding="utf-8"))
        self.assertEqual(card["results"]["source_sha256"], "c412573c2e1c4beb0fb77aa168a5332cf84fdd0694e70a3ccae1e0d76ccdf41c")
        for lang, html in self.pages.items():
            section = html.split('<section id="pdf-files"', 1)[1].split("</section>", 1)[0]
            ours = [r for r in self.rows(section) if "ours" in r[0]]
            self.assertEqual(len(ours), 1)
            self.assertTrue(ours[0][1].startswith("heocr 0.4.30"), ours)
            self.assertEqual(self.values(ours[0][3]), ["2.97%", "93.77%", "95.97%", "76.24%"])
            self.assertEqual(len(self.rows(section)), 10)
            self.assertIn('href="#pdf-files"', html)

    def test_the_office_and_pdf_files_tables_mark_every_columns_best(self):
        # Shay 12-10: the best cell of every column, as on the other tables; error lowest, found/related highest; ties all
        import re
        expected = {"office-files": {1: "heocr 0.4.30", 2: "Docling", 3: "heocr 0.4.30"},
                    "pdf-files": {1: "Gemini 3.8 Flash", 2: "Gemini 3.8 Flash", 3: "Azure Read", 4: "heocr 0.4.30"}}
        for lang, html in self.pages.items():
            for section_id, best in expected.items():
                section = html.split(f'<section id="{section_id}"', 1)[1].split("</section>", 1)[0]
                marked = {}
                for row in re.findall(r"<tr[^>]*>(.*?)</tr>", section, re.S)[1:]:
                    cells = re.findall(r'<td class="num">(.*?)</td>', row, re.S)
                    for column, cell in enumerate(cells, 1):
                        if "best-mark" in cell:
                            marked.setdefault(column, []).append(row)
                self.assertEqual(sorted(marked), sorted(best), (lang, section_id))
                for column, name in best.items():
                    self.assertEqual(len(marked[column]), 1, (lang, section_id, column))
                    self.assertIn(name, marked[column][0], (lang, section_id, column))

    def test_no_note_says_a_choice_was_made_after_results_were_known(self):
        # Shay 12-09: every ML system iterates after seeing benchmark results; such disclaimers are off the site.
        root = Path(__file__).resolve().parents[1]
        words = ("was known", "were known", "not independent support", "tuned on calibration pages", "shaped after development",
                 "informed by held-out", "heldout-informed", "הייתה ידועה", "היו ידועות", "בלתי תלויה", "כוונו על עמודי כיול",
                 "הסתמך על תוצאות", "נקבע בדיעבד")
        files = [*root.glob("*.html"), *root.glob("en/*.html"), *root.glob("benchmarks/*.html"), *root.glob("en/benchmarks/*.html"), *root.glob("archive/*.html"), *root.glob("en/archive/*.html"),
                 *root.glob("benchmarks/*.json")]
        for file in files:
            text = file.read_text(encoding="utf-8")
            for word in words:
                self.assertNotIn(word, text, (file.relative_to(root), word))

    def test_uc_w_is_off_the_site(self):
        for lang, html in self.pages.items():
            self.assertNotIn('id="reports"', html)
            for word in ("UC-W", "ucw", "Real reports", "דוחות אמיתיים", 'href="#reports"'):
                self.assertNotIn(word, html, (lang, word))

    def test_the_wide_scan_section_shows_every_reader_once_on_the_kept_pages(self):
        kept = self.release["kept"]["wide"]
        for lang, unpaired, sent in (("he", "לא הושוותה בזוגות", "תמונות העמודים נשלחו לשירות"),
                                     ("en", "was not compared in pairs", "page images were sent to the service")):
            section = self.section("wide", lang)
            self.assertNotIn("historical-benchmark", section)
            self.assertNotIn({"en": "give identical text on these pages", "he": "מפיקות טקסט זהה"}[lang], section)
            order, letters = section.split('<div class="view" data-measure="O">')
            for part, measure in ((order, "P"), (letters, "O")):
                found = self.rows(part)
                self.assertEqual(len(found), len([s for s in kept["rows"] if not s.startswith("heocr-")]))
                for version in ("0.4.7", "0.4.6"):                           # older releases are off every table
                    self.assertFalse(any(r[1].startswith(f"heocr {version}") for r in found), version)
                ours = next(r for r in found if r[1].startswith(f'heocr {kept["release"]}'))
                self.assertEqual(self.values(ours[3])[0].rstrip("%"), f'{kept["rows"]["heocr"][measure]["value"]:.1f}')
                self.assertEqual(part.count(unpaired), 0)                    # pair sentences of the earlier pages are gone
            self.assertEqual(section.count(sent), 12)                       # six paid readers, in each of the two views
            self.assertNotIn("0.4.19", section)
            self.assertEqual(re.findall(r"heocr-reader-modern v[\d.]+\d", re.sub(r"<[^>]+>", "", section)), ["heocr-reader-modern v1.1"] * 4)     # the reader this release carries, and the note on why it has no row of its own
        # 12-24, eval (restricted-eval #4928): 0.4.30's own, with ranges that hold for up to 50 evaluations
        self.assertEqual({m: (c["value"], c["interval"], c["adjusted"], c["evaluations"]) for m, c in kept["rows"]["heocr"].items()},
                         {"P": (8.15, [6.47, 10.15], [5.5, 11.64], 39), "O": (7.17, [5.47, 9.2], [4.61, 10.86], 39)})
        self.assertNotIn("wide", self.section("modern").split("<h2>")[0].replace('id="modern" class="wrap domain"', ""))

    def test_short_names_the_same_in_every_table_and_the_exact_ones_behind_the_icon(self):
        allowed = {POINTED_MODEL, self.current_reader, self.previous_reader, *self.own_readers.values(), "heocr 0.4.7", "Rivok Full", "Rivok Lite", "Rivok Paddle", "Tesseract (Best)", "Tesseract (Fast)", "Google Vision",
                   "Google Document AI", "Google Drive", "Claude Haiku 5.5", "OpenAI gpt-6.1-terra", "Gemini 3.8 Flash", "Kraken", "Qwen3-VL-2B",
                   "Mistral OCR 4.1", "DictaRashi", "Gemma 4 31B", "Mishkefet v1 (third-party, non-commercial licence)",
                   "Experimental handwriting reader NC v0.1 (HeOCR, NC licence)", "Experimental handwriting reader v0.1 (HeOCR, commercial licence)", "Handwriting reader NC v1.2 (HeOCR, NC licence)",
                   "unstructured", "LibreOffice", "Docling", "MarkItDown", "pandoc", "Azure Read", "Azure Layout", "pdftotext", "pymupdf4llm"}
        our_tables = self.pages["en"].split('<section id="external-benchmarks"', 1)[0]
        for table in re.findall(r"<table>.*?</table>", our_tables, re.S):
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
            view.pop("all_lines_note", None)              # a sentence that names every system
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

    def test_hard_photos_mark_the_lowest_measured_error_in_each_view(self):
        def best(measure, column):
            return [name for _, name, _, cells in self.rows(self.view("hard", measure))
                    if "mk-c" in re.findall(r"<td.*?</td>", cells, re.S)[column]]
        self.assertEqual([n.startswith(self.modern_reader) for n in best("P", 0)], [True])
        self.assertEqual([n.startswith(self.modern_reader) for n in best("O", 0)], [True])
        row = next(r for r in self.rows(self.view("hard", "P")) if r[1].startswith("OpenAI gpt-6.1-terra"))
        self.assertNotIn('class="star"', row[2])                                     # no flag and no row note on this set

    def test_the_openai_rows_on_old_books_and_literature_are_marked_by_their_figures(self):
        for lang, paid in (("en", "Paid"), ("he", "בתשלום")):
            def row(section):
                return next(r for r in self.rows(self.section(section, lang)) if r[1].startswith("OpenAI gpt-6.1-terra"))
            for section, figures, best in (("old-books", ("13.36%",), (False,)), ("literature", ("3.65%", "35.89%"), (True, False))):
                classes, _, label, cells = row(section)
                self.assertNotIn("extra", classes, section)                       # alone in its family: shown closed
                self.assertIn(paid, label)
                self.assertIn("reasoning effort: low", label)
                tds = re.findall(r"<td.*?</td>", cells, re.S)
                self.assertEqual([x in re.sub(r"<[^>]+>", "", td) for x, td in zip(figures, tds)], [True] * len(figures), section)
                self.assertEqual(["mk-c mk-o" in td for td in tds], list(best), section)
            flag = {"en": "this model itself settled some of the disputed places", "he": "המודל הזה עצמו הכריע בחלק מהמקומות"}[lang]
            glance_part = re.search(r'<section id="at-a-glance".*?</section>', self.pages[lang], re.S).group(0)
            self.assertEqual(self.pages[lang].replace(glance_part, "").count(flag), 1)   # flagged on old books only, behind its asterisk
            self.assertEqual(glance_part.count(flag), 1)                         # and, word for word, behind the summary's marker
            self.assertIn('class="star"', row("old-books")[2])
            self.assertNotIn('class="star"', row("literature")[2])

    def test_the_page_opens_with_our_sets_at_a_glance_drawn_as_the_external_summary(self):
        """Shay 12-10: our sets' summary is the external summary card, row for row, read from each set's own full table."""
        for lang, html in self.pages.items():
            part = re.search(r'<section id="at-a-glance".*?</section>', html, re.S).group(0)
            self.assertLess(html.index('id="at-a-glance"'), html.index('id="modern"'))
            self.assertIn('<div class="xs" role="region" aria-labelledby="xso-title">', part)
            items = re.findall(r'<li class="xs-item" id="xso-([^"]+)"><details name="xso">(.*?)</details></li>', part, re.S)
            self.assertEqual([key for key, _ in items], ["modern", "wide", "old-books", "literature-unpointed", "literature-pointed",
                                                         "handwriting", "office-files", "pdf-files", "table-scans"])
            for key, body in items:
                summary = body.split("</summary>", 1)[0]
                self.assertRegex(summary, r'<span class="xs-status (lead|close|behind)">')
                self.assertIn('<span class="xs-primary"', summary)
                self.assertIn('class="xs-strip"', summary)
                figure = re.search(r'<span class="xs-primary"[^>]*>✦</span><bdi dir="ltr">([\d.]+)%</bdi>', summary).group(1)
                anchor = re.search(r'<a class="xs-tofull" href="#([^"]+)"', body).group(1)
                section = re.search(rf'<section id="{anchor}" .*?</section>', html, re.S).group(0)
                mine = [r for r in self.rows(section) if "ours" in r[0]]
                shown = [x for r in mine for x in re.findall(r"\d+\.\d+", re.sub(r"<[^>]+>", "", r[3]))]           # Shay 12-24: our best row's
                self.assertTrue(any(abs(float(x) - float(figure)) < 0.051 for x in shown), (key, figure, shown))   # the full table's own figure
                self.assertNotIn("HeOCR", re.sub(r"<[^>]+>", "", summary.split('class="xs-other"', 1)[1]), key)      # never one of our own models
                listed = body.split("</summary>", 1)[1]
                self.assertEqual("ours-legend" in listed, listed.count('<tr class="ours">') > 1, key)
        standing = {key: re.search(r'xs-status (\w+)', body).group(1) for key, body in re.findall(
            r'<li class="xs-item" id="xso-([^"]+)"><details name="xso">(.*?)</details></li>', self.pages["en"], re.S)}
        self.assertEqual((standing["old-books"], standing["handwriting"]), ("lead", "lead"))      # our best rows: old print chosen; NC v1.2

    def test_one_notes_box_per_section_and_the_page_opens_with_one_sentence(self):
        for key in SECTIONS:
            self.assertEqual(self.section(key).count('<details class="benchmark-notes benchmark-notes-table">'), 1, key)
        self.assertEqual(self.pages["he"].count(m.TEXT["he"]["choice_note"]), 2)       # UC-W, the third, is off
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
        for measure in ("P", "O"):
            value = self.combined["views"]["all"]["columns"]["all"][f.HEOCR][measure]["ratio"]
            row = next(r for r in self.rows(self.view("all", measure)) if "ours" in r[0])
            self.assertIn(f"{value:.1%}", row[3])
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

    def test_order_uncertainty_is_visible_in_both_languages_and_family_rows_are_preserved(self):
        for lang in ("en", "he"):
            for gone in ("אינם חד־משמעיים", "אינו חד־משמעי", "are unresolved", "is unresolved"):          # Shay, 2026-12-06: removed everywhere
                self.assertNotIn(gone, self.pages[lang])
        shown = [r[1].split("Paid")[0].strip() for r in self.rows(self.view("all", "P")) if "extra" not in r[0]]
        self.assertEqual(sorted(s.replace("*", "") for s in shown),
                         sorted([self.modern_reader, "Claude Haiku 5.5", "Gemini 3.8 Flash", "Google Vision", "OpenAI gpt-6.1-terra", "Mistral OCR 4.1", "Rivok Full",
                                 "Tesseract (Best)"]))

    def test_closed_a_table_is_our_row_and_the_best_of_each_family(self):
        shown = [r[1].split("Shown")[0] for r in self.rows(self.view("office", "P")) if "extra" not in r[0]]
        self.assertEqual(sorted(re.split(r"Paid", s)[0].strip() for s in shown),            # the combined figure's family rows
                         sorted([self.modern_reader, "Mistral OCR 4.1", "Rivok Full", "Tesseract (Best)", "Gemini 3.8 Flash", "Google Vision", "Claude Haiku 5.5",
                                 "OpenAI gpt-6.1-terra"]))
        letters = [r[1] for r in self.rows(self.view("office", "O")) if "extra" not in r[0]]
        self.assertEqual(sorted(r[1] for r in self.rows(self.view("office", "P")) if "extra" not in r[0]), sorted(letters))

    def test_best_is_marked_closed_among_shown_rows_and_opened_among_all(self):
        def marked(view, column, kind):
            return [name for classes, name, _, cells in self.rows(view)
                    if f"mk-{kind}" in re.findall(r"<td.*?</td>", cells, re.S)[column]]
        openai, ours = "OpenAI gpt-6.1-terra", self.modern_reader
        expected = {
            ("all", "P"): (openai, openai, openai),
            ("all", "O"): (ours, ours, openai),
            ("office", "P"): (ours, ours, ours),
            ("office", "O"): (ours, ours, ours),
            ("official", "P"): (openai, openai, openai, ours),
            ("official", "O"): (ours, {ours, "Claude Haiku 5.5"}, openai, ours),        # both show 2.6%
        }
        for (docs, measure), winners in expected.items():
            view = self.view(docs, measure)
            for column, winner in enumerate(winners):
                for kind in ("c", "o"):
                    actual = marked(view, column, kind)
                    self.assertEqual({n.removesuffix(" Paid") for n in actual}, winner if isinstance(winner, set) else {winner}, (docs, measure, column, kind))
        for measure in f.MEASURES:
            all_row = next(r for r in self.rows(self.view("all", measure)) if r[1].startswith(openai))
            self.assertIn("OpenAI models had a part in completing", all_row[2])
            official_row = next(r for r in self.rows(self.view("official", measure)) if r[1].startswith(openai))
            self.assertIn("OpenAI models had a part in completing", official_row[2])
            self.assertIn('class="star"', official_row[2])
        self.assertNotIn("OpenAI models had a part in completing", self.view("office", "P"))
        lowest = {0: "OpenAI gpt-6.1-terra", 1: "Gemini 3.8 Flash"}                        # literature, retained pages
        for column, winner in lowest.items():
            for kind in ("c", "o"):
                self.assertEqual([n.removesuffix(" Paid") for n in marked(self.section("literature"), column, kind)], [winner], (column, kind))

    def test_rows_that_show_the_same_best_figure_all_get_the_mark(self):
        def marks(values, **options):
            rows = [{"id": str(i), "figures": {"c": {"value": v}}} for i, v in enumerate(values)]
            with mock.patch.object(f.main_sets, "_choice", return_value=None):
                return ["best" in row for row in f.mark_best(rows, ["c"], [], **options)]
        self.assertEqual(marks([0.026320, 0.026331, 0.0272], places=1), [True, True, False])
        self.assertEqual(marks([0.0263, 0.0268], places=1), [True, False])           # 2.6% and 2.7%
        self.assertEqual(marks([0.0263, 0.0264]), [True, False])                     # shown apart with two decimals

    def test_ps_v1_and_old_print_have_the_new_rows_with_their_notes(self):
        hard = self.view("hard", "P")
        names = " ".join(r[1] for r in self.rows(hard))
        for name in ("Claude Haiku", "Gemini", "Google Vision", "Google Document AI", "Rivok Lite", "Tesseract (Fast)"):
            self.assertIn(name, names)
        self.assertIn("refused 10 of 144", hard)
        old = self.section("old-books")
        self.assertIn("refused 4 of 30", old)
        self.assertIn(">24.25%", old.replace('<span class="best-mark mk-c mk-o">', ""))

    def test_notes_sit_behind_an_asterisk_and_are_read_when_the_table_is_opened(self):
        view = self.view("office", "P")
        for start in ("Claude Haiku", "Gemini"):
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

    def test_literature_rows_carry_their_figures_for_the_filter_sort(self):
        for lang in ("en", "he"):
            section = self.section("literature", lang)
            tbody = section.split("<tbody>")[1]
            trs = re.findall(r"<tr[^>]*>", tbody)
            self.assertTrue(trs)
            self.assertEqual(sum("data-u=" not in tr for tr in trs), 2, "only DictaRashi and our pointed model were not run on the unpointed pages")
            self.assertTrue(all("data-u=" in tr or "data-p=" in tr for tr in trs))
            self.assertIn("data-p=", tbody)
            self.assertIn("input[name=lit]", self.page_script(lang))

    def test_rows_of_the_readers_added_later(self):
        for lang, label, note in (("en", "Made for Rashi script", "paid service; run by HeOCR"),
                                  ("he", "נבנה לדפוס רש", "שירות בתשלום; הורץ על ידי HeOCR")):
            for name in ("old-books", "literature"):
                section = self.section(name, lang)
                dicta = next(tr for tr in re.findall(r"<tr[^>]*>.*?</tr>", section, re.S) if "DictaRashi" in tr)
                self.assertIn(label, dicta)
                self.assertIn("CC BY-NC 4.0", dicta)
                self.assertNotIn('class="reader-access', dicta)                  # a free model, not a paid service
                mistral = next(tr for tr in re.findall(r"<tr[^>]*>.*?</tr>", section, re.S) if "Mistral OCR 4.1" in tr)
                self.assertEqual(mistral.count(note), 1, name)                    # once, though it holds for both columns

    def test_gemma_is_a_row_of_the_official_publications_only(self):
        for lang, label, cap in (("en", "not trained for Hebrew OCR by us", "Errors are capped at 100% per image"),
                                 ("he", "שלא אומן על ידינו", "השגיאה בכל תמונה מוגבלת")):
            section = self.section("modern", lang)
            rows = [tr for tr in re.findall(r"<tr[^>]*>.*?</tr>", section, re.S) if "Gemma 4 31B" in tr.split("<details")[0]]
            self.assertEqual(len(rows), 2)                                       # one view of documents, two measures
            for tr in rows:
                self.assertEqual((tr.count(label), tr.count(cap)), (1, 1))
                self.assertNotIn('class="reader-access', tr)                      # an open model, not a paid service
                self.assertNotIn('class="pending"', tr)
            for docs in ("all", "office", "hard"):
                self.assertNotIn("Gemma 4 31B", self.view(docs, "P"))

    def test_old_books_and_literature_are_0_4_30s_own_with_the_kind_chosen_and_with_defaults(self):
        # 12-24, eval (restricted-eval #4928)
        self.assertEqual(self.print_release["version"], "0.4.30")
        cells, columns = self.config["cells"], self.combined["views"]
        kept = self.release["kept"]["literature"]["ours"][self.print_release["version"]]
        self.assertEqual(round(self.release["kept"]["literature"]["ours"]["0.4.12"]["unpointed"]["value"], 2), 3.88)    # its own entry stays
        self.assertEqual({kept[c]["value"] for c in ("unpointed", "by_book")}, {cells[f"pby-h-open|{f.HEOCR}|consonantal"]["value"]})
        for lang, tags in (("en", ("print kind chosen", "defaults")), ("he", ("סוג הדפוס נבחר", "ברירות מחדל"))):
            for section, wanted in (("old-books", (["12.64%"], ["13.70%"])), ("literature", (["3.94%", f.TEXT[lang]["own_row"]], ["4.52%", "11.74%"], [f.TEXT[lang]["not_measured"], "11.47%"]))):
                ours = [r for r in self.rows(self.section(section, lang)) if "ours" in r[0]]
                self.assertEqual([self.values(r[3]) for r in ours], [list(w) for w in wanted], (lang, section))
                for row, tag in zip(ours, tags):
                    self.assertIn(tag, row[1] + row[2])
            for flag in ("--ocr-model old-print", "--ocr-model modern-literature", "--ocr-model pointed"):      # each chosen row names its setting
                self.assertIn(flag, self.section("old-books", lang) + self.section("literature", lang))
            glance = re.search(r'<section id="at-a-glance".*?</section>', self.pages[lang], re.S).group(0)      # Shay 12-24: our best row, and the defaults beside it
            for key, value, chosen in (("old-books", "13.70%", "12.64%"), ("literature-unpointed", "4.52%", "3.94%")):
                row = glance.split(f'id="xso-{key}">', 1)[1].split("</summary>", 1)[0]
                self.assertIn(chosen, row.split('class="xs-row-name"', 1)[0])
                self.assertIn(value, row.split('class="xs-defaults"', 1)[1].split("</span>", 1)[0])
            card = glance.split('id="xso-literature-pointed">', 1)[1]                  # restricted-eval #4872: our best model leads the card
            row = card.split("</summary>", 1)[0]
            self.assertIn("11.47%", row.split('class="xs-row-name"', 1)[0])
            self.assertIn("11.74%", row.split('class="xs-defaults"', 1)[1].split("</span>", 1)[0])
            self.assertNotIn("heocr 0.4.30, ", card.split("</li>", 1)[0])              # it took the place of the row with the kind chosen
            pointed = next(r for r in self.rows(self.section("literature", lang)) if r[1].startswith(POINTED_MODEL))
            self.assertIn('class="star"', pointed[2])                                  # a lead over our earlier model isn't shown, both halves given
            for figure in ("−0.27", "−0.51", "+0.08", "12.37%", "12.01%"):
                self.assertIn(figure, pointed[2])
            self.assertIn("7.85–14.74%", re.sub(r"<[^>]+>", "", pointed[3]))
            self.assertNotIn("--ocr-model", pointed[2])                                # no release has an option for it yet
        for lang in ("en", "he"):
            note = f.e(columns["official"]["all_lines_note"][lang])                # every line counted: once, on the ordered measure
            self.assertEqual(self.pages[lang].count(note), 1)
            self.assertIn(note, self.view("official", "P", lang))

    def test_the_notes_that_say_why_a_table_has_no_row_for_a_single_model(self):
        # eval 12-30, counted in 0.4.30's outputs: behind the icon of heocr's row, and never on CHURRO-DS
        single = {"en": "so there's no separate row for that model", "he": "ולכן אין שורה נפרדת למודל הזה"}
        several = {"en": "so there's no row for a single model", "he": "ולכן אין שורה למודל יחיד"}
        cards = {c["id"]: c["results"] for c in json.loads(f.EXTERNAL.read_text(encoding="utf-8")) if c.get("results")}
        note = lambda key, lang: next(r for r in cards[key]["rows"] if r.get("ours"))["note"][lang]
        pointed = "heocr-reader-pointed v2.0"
        for lang in ("en", "he"):
            wide, modern = self.data["heocr_runs"]["sections"]["wide"][lang], self.combined["heocr_release"]["note"][lang]
            for text, uses_pointed in ((modern, True), (wide, True), (note("docatlas-hebrew", lang), True), (note("omniparsebench", lang), False)):
                self.assertIn(single[lang], text)
                self.assertEqual(pointed in text, uses_pointed)
            tables = json.loads((f.ROOT / "benchmarks" / "table-scans.json").read_text(encoding="utf-8"))["results"]["rows"][0]["note"][lang]
            self.assertIn(several[lang], tables)
            self.assertNotIn(single[lang], note("churro-ds", lang))
            self.assertNotIn({"en": "Letters only, no order", "he": "אותיות בלבד, בלי סדר"}[lang], self.pages[lang])    # punctuation counts there

    def test_the_modern_documents_are_0_4_30s_own_in_every_view(self):
        # 12-24, eval (restricted-eval #4928): all 30 cells; the registered figures from the score files beside it
        release = self.combined["heocr_release"]
        self.assertEqual(release["version"], "0.4.30")
        self.assertTrue(release["source"]["sha256"].startswith("bab4f299"))
        own = lambda docs, measure: round(100 * self.combined["views"][docs]["columns"]["all"][f.HEOCR][measure]["ratio"], 2)
        self.assertEqual([(own(d, "P"), own(d, "O")) for d in f.DOCS], [(5.84, 2.02), (0.34, 0.35), (11.34, 2.91), (3.13, 3.18)])
        for lang in ("en", "he"):
            section = self.section("modern", lang)
            self.assertNotIn("0.4.19", section)
            self.assertIn(WHEEL, section)
            for docs, counted in (("office", "42"), ("hard", "41"), ("official", "84"), ("all", "PH1 42, PS-v1 41, P-mod-open 84")):
                for measure in f.MEASURES:
                    ours, = [r for r in self.rows(self.view(docs, measure, lang)) if "ours" in r[0]]
                    self.assertTrue(ours[1].startswith("heocr 0.4.30"))
                    self.assertIn(counted, re.sub(r"<[^>]+>", "", ours[3]))
            for docs, figure in (("office", "0.32%"), ("hard", "2.80%"), ("official", "6.87%")):
                self.assertIn(figure, self.view(docs, "P", lang).split("<table")[0])
        ours, = [r for r in self.rows(self.view("hard", "P")) if "ours" in r[0]]
        self.assertEqual(ours[3].count("registered figure, pooled"), 1)      # per condition eval gave none: left out, not 0.4.19's

    def test_mistral_on_the_modern_documents_views(self):
        for lang, note in (("en", "paid service; run by HeOCR"), ("he", "שירות בתשלום; הורץ על ידי HeOCR")):
            section = self.section("modern", lang)
            rows = [tr for tr in re.findall(r"<tr[^>]*>.*?</tr>", section, re.S) if "Mistral OCR 4.1" in tr.split("<details")[0]]
            self.assertEqual(len(rows), 8)                                       # four choices of documents, two measures
            for tr in rows:
                self.assertEqual(tr.count(note), 1)                              # the fixed note, once on every view
                self.assertNotIn('class="pending"', tr)

    def page_script(self, lang):
        return f.script()

    def test_old_books_and_literature_show_only_full_system_figures(self):
        old = next(r for r in self.rows(self.section("old-books")) if "ours" in r[0])
        value = self.config["cells"][f"p-hist-open|{f.HEOCR}|filtered"]["value"]
        self.assertTrue(self.values(old[3])[0].startswith(f"{value:.2f}%"), self.values(old[3]))
        for lang in self.pages:
            _, _, label, cells = next(r for r in self.rows(self.section("literature", lang)) if "ours" in r[0])
            values = [self.release["sets"]["literature"][column]["value"] for column in ("unpointed",)]
            self.assertEqual(self.values(cells), [f"{values[0]:.2f}%", f.TEXT[lang]["own_row"]])
            self.assertNotIn("figure-tag", cells)
            self.assertNotIn("model alone", label)

    def test_latest_heocr_has_a_figure_in_every_choice(self):
        self.assertEqual([k for k in self.config["cells"] if re.search(r"\|heocr-0\.4\.[01]\|", k)], [])
        for docs in f.DOCS:
            value = self.combined["views"][docs]["columns"]["all"][f.HEOCR]["P"]["ratio"]
            ours = next(r for r in self.rows(self.view(docs, "P")) if "ours" in r[0])
            self.assertTrue(self.values(ours[3])[0].startswith(f"{value:.1%}"), (docs, self.values(ours[3])))
            self.assertNotIn("in preparation", ours[3])
        office = next(r for r in self.rows(self.view("office", "P")) if "ours" in r[0])
        value = 100 * self.combined["heocr_release"]["registered"]["office"]["all"]["P"]
        self.assertIn(f"registered figure, pooled: {value:.1f}%", office[3].replace("&#x27;", "'"))
        for html in self.pages.values():
            self.assertNotIn('class="pending"', re.sub(r'<td class="num"><span class="pending">(?:not tested|לא נמדד)</span></td>', "",
                                                       html.split('<main id="main"')[1].split("</main>")[0]))
        self.assertNotIn("ahead of", self.pages["en"])
        self.assertNotIn("beats", self.pages["en"])

    def test_kept_pages_give_one_wide_table_with_every_reader_and_this_release(self):
        wide = json.loads(f.WIDE_SCAN.read_text(encoding="utf-8"))
        # invented figures: only the layout is under test
        rows = {system: {m: {"value": 10.0 + i, "interval": [9.0 + i, 11.0 + i]} for m in f.MEASURES}
                for i, system in enumerate(wide["rows"])}
        release = {**self.release, "kept": {"wide": {"pages": 150, "documents": 100, "earlier_pages": 474, "evaluations": 9, "rows": rows}}}
        for lang in ("en", "he"):
            with self.subTest(lang=lang):
                html = f.wide_section(lang, self.data, self.config, release=release)
                self.assertNotIn("historical-benchmark", html)
                self.assertEqual(html.count("<table"), len(f.MEASURES))
                self.assertIn("474", html)
                self.assertIn("150", html)
                table_rows = self.rows(html.split('data-measure="P"', 1)[1].split('<div class="view"', 1)[0])
                self.assertEqual(len(table_rows), len(wide["rows"]))
                self.assertTrue(any(r[1].startswith(self.current_reader) for r in table_rows))
                self.assertIn('id="wide-measure-P" value="P" checked', html)

    def test_kept_literature_is_one_table_with_this_release_and_its_caveats(self):
        kept = self.release["kept"]["literature"]
        for lang in ("en", "he"):
            with self.subTest(lang=lang):
                html = self.section("literature", lang)
                self.assertNotIn("historical-benchmark", html)
                self.assertEqual(html.count("<table"), 1)
                self.assertIn(str(kept["earlier_pages"]), html)
                ours = {r[1].split(" ")[1]: r for r in reversed(self.rows(html)) if "ours" in r[0] and not r[1].startswith(POINTED_MODEL)}      # the row with the print kind chosen
                self.assertEqual(sorted(ours), [self.print_release["version"]])
                self.assertNotIn("identical text" if lang == "en" else "טקסט זהה", html)
                caveat = self.config["sets"]["pby-h-open"]["view_notes"][f'heocr-{self.release["previous_version"]}'][0][lang]
                self.assertIn(f.e(caveat), ours[self.print_release["version"]][2])
                for version, row in ours.items():                            # the shown release's own figures
                    self.assertEqual(self.values(row[3])[:1], [f'{kept["ours"][self.print_release["version"]]["unpointed"]["value"]:.2f}%'])

    def test_the_identical_text_line_needs_equal_counts(self):
        import kept_rows
        lane = lambda edits: {"consonantal": {"cer": edits / 1000, "edits": edits, "chars": 1000, "cer_ci95_by_work": [.01, .1],
                                              "cer_ci95_by_book": [.01, .1], "adjusted_ci95_by_work": [.01, .1], "adjusted_ci95_by_book": [.01, .1]},
                              "kept": {"edits": edits}}
        pointed_lane = {"niqqud_kept": {"cer": .1, "edits": 10, "chars": 100, "ci95": [.05, .2], "adjusted_ci95": [.04, .3]}}
        for edits, line in (((40, 40, 40), "0.4.8, 0.4.7 and 0.4.6"), ((40, 40, 41), "0.4.8 and 0.4.7"), ((40, 41, 42), None)):
            versions = dict(zip(kept_rows.LIT_OURS, edits))                                 # invented counts
            pbyh = {"pages": 55, "books": 12, "n_evaluations": 11, "lanes": {lane_id: lane(n) for lane_id, n in versions.items()}}
            pointed = {"pages": 24, "n_evaluations": 11, "lanes": {lane_id: pointed_lane for lane_id in versions}}
            block = kept_rows.literature_block(pbyh, pointed, {}, {})
            self.assertEqual(block["lines"][0]["en"] if "lines" in block else None,
                             line and f"heocr {line} give identical text on these pages.")

    def test_the_scorer_layout_maps_onto_every_wide_row(self):
        import kept_rows
        wide = json.loads(f.WIDE_SCAN.read_text(encoding="utf-8"))
        lane = lambda i: {m: {"value": .1 + i / 100, "ci95": [.09, .11], **({"adjusted_ci95": [.08, .12]} if i < 3 else {})} for m in ("P", "O")}
        lanes = {name: lane(i) for i, name in enumerate([*kept_rows.WIDE_LANES, "heocr-0.4.7"])}        # invented figures
        result = {"kept_pages": 150, "n_evaluations": 8, "renderings": {"scan": {"by_document": {"units": 100, "lanes": lanes}}}}
        block = kept_rows.wide_block(result, {"path": "result.json", "sha256": "0" * 64})
        self.assertEqual(set(block["rows"]), set(wide["rows"]) | {"heocr-0.4.7", "heocr-0.4.6"})
        self.assertIn("2de990ea1364", block["rows"]["heocr-0.4.7"]["notes"][0]["en"])
        self.assertEqual(block["rows"]["heocr"]["P"], {"value": 10.0, "interval": [9.0, 11.0], "adjusted": [8.0, 12.0]})
        html = f.wide_section("en", self.data, self.config, release={**self.release, "kept": {"wide": block}})
        self.assertIn("150 retained scan pages from 100 documents.", html)

    def test_the_literature_services_have_both_columns_and_their_notes_name_the_column(self):
        section = self.section("literature").replace("&#x27;", "'")
        for start, unpointed, pointed in (("Claude Haiku", "6.12%", "20.19%"), ("Gemini", "5.51%", "7.44%")):     # retained pages
            classes, _, label, cells = next(r for r in self.rows(section) if r[1].startswith(start))
            self.assertNotIn("extra", classes, start)                            # alone in its family: shown closed
            values = self.values(cells)
            self.assertTrue(values[0].startswith(unpointed) and values[1].startswith(pointed), (start, values))
        self.assertIn("Unpointed: The service's safety filter refused 1 of 55 images", section)
        self.assertNotIn("of 96 images", section)

    def test_no_note_is_about_how_we_worked(self):
        for lang, html in self.pages.items():
            body = html.split('<main id="main"')[1].split("</main>")[0].replace("&#x27;", "'")
            for words in ("rebuilt page list", "clean-up", "sent as high-quality JPEG", "run record", "Descriptive",
                          "registered test", "cautious check", "Held-out results only", "registered result", "automated check couldn't",
                          "Ran natively", "רשימת ההרצה", "JPEG", "ברשומת ההרצה", "תיאורי", "המבחן שהוגדר מראש", "מערך בדיקה סגור"):
                self.assertNotIn(words, body, (lang, words))
        for kept in ("safety filter refused", "repeated a few lines", "had a part in building", "low effort",
                     "full system", "print kind chosen"):
            self.assertIn(kept, self.pages["en"].replace("&#x27;", "'"), kept)

    def test_public_notes_describe_measurement_and_uncertainty(self):
        for lang in ("he", "en"):
            modern = self.section("modern", lang)
            literature = self.section("literature", lang)
            self.assertIn(f.TEXT[lang]["c1_v01_order"], modern)
            self.assertIn(f.TEXT[lang]["official_source"], modern)
            self.assertIn(f.TEXT[lang]["literature_uncertainty"], literature)
            for words in ("Codex", "Claude sessions", "candidate commit", "model by itself"):
                self.assertNotIn(words, modern + literature)

    def test_old_books_has_one_column_and_our_rows_carry_a_tag_with_the_kind_behind_the_icon(self):
        old = self.section("old-books")
        head = re.search(r"<thead>.*?</thead>", old, re.S).group(0)
        self.assertEqual(len(re.findall('<th scope="col">', head)), 2)
        self.assertIn("All lines: ", old)
        for key, kind in (("old-books", "Print kind chosen: old print."), ("literature", "Print kind chosen: literature.")):
            label = next(r[2] for r in self.rows(self.section(key)) if "ours" in r[0])
            self.assertIn('<span class="reader-access row-tag">print kind chosen</span>', label)
            self.assertIn(kind, label.split("<details")[1])
        self.assertNotIn("shown-mark", self.pages["he"])
        self.assertNotIn("מוצגת בתצוגה הסגורה", self.pages["he"])

    def test_one_language_per_page(self):
        en = self.pages["en"].split("<main")[1].split("</main>")[0]
        self.assertEqual(re.findall(r"[֐-׿]", re.sub(r"<[^>]+>", "", en)), [])


class RatioColumnTest(unittest.TestCase):
    def test_a_ratio_column_prints_the_publisher_metric_as_given(self):
        card = {"id": "ratio-fixture", "name": "Fixture", "results": {"source_sha256": "a" * 64, "together": True,
                "columns": [{"label": {"en": "Character errors", "he": "x"}},
                            {"label": {"en": "Similarity", "he": "y"}, "format": "ratio", "higher": True}],
                "rows": [{"name": {"en": "Other", "he": "Other"}, "cells": [{"value": 50.0}, {"value": 0.5}]}]}}
        html = f.external_table("en", card, "0.4.14")
        scores = re.findall(r'benchmark-score">(?:<bdi dir="ltr">)?([^<]+)<', html)
        self.assertEqual(scores, ["50.00%", "0.500"])

class LeadStarTest(unittest.TestCase):
    """Shay 12-17: first on the point estimate is "We lead"; with an asterisk unless the lead is clear."""

    def card(self, ours, other, difference=None, higher=True):
        rows = [{"name": "heocr 0.4.17", "ours": True, "cells": [ours]}, {"name": "Reader B", "cells": [other]}]
        card = {"id": "set-x", "name": "Set X", "results": {"columns": [{"label": {"en": "F", "he": "F"}, "higher": higher}],
                                                             "rows": rows}}
        if difference:
            card["lead_difference"] = difference
        return f.external_summaries([card], "0.4.17")[0]

    def test_a_lead_whose_paired_interval_crosses_zero_has_the_asterisk_and_its_interval(self):
        diff = {"version": "0.4.17", "vs": "Reader B", "difference": 4.2, "interval": [-1.5, 9.9]}
        summary = self.card({"value": 93.0, "interval": [88.0, 97.0]}, {"value": 88.8, "interval": [83.4, 92.8]}, diff)
        self.assertEqual(summary["status"], "lead")
        self.assertTrue(summary["lead_star"]["paired"])
        html = ext_summary.card([summary], "en")
        self.assertIn('class="xs-note star"', html.split('class="xs-bench"')[0])
        self.assertIn("+4.2", html)
        self.assertIn("−1.5", html)
        self.assertIn(ext_summary.TEXT["en"]["key_lead_star"], html)

    def test_a_clear_lead_stays_plain(self):
        diff = {"version": "0.4.17", "vs": "Reader B", "difference": 6.0, "interval": [1.0, 11.0]}
        summary = self.card({"value": 95.0, "interval": [90.0, 98.0]}, {"value": 89.0, "interval": [85.0, 93.0]}, diff)
        self.assertEqual((summary["status"], summary["lead_star"]), ("lead", None))
        self.assertNotIn('class="xs-note star"', ext_summary.card([summary], "en").split('class="xs-bench"')[0])

    def test_without_a_paired_interval_overlap_gives_the_asterisk_and_apart_intervals_do_not(self):
        overlapping = self.card({"value": 5.0, "interval": [3.0, 7.0]}, {"value": 6.0, "interval": [4.0, 8.0]}, higher=False)
        self.assertEqual(overlapping["status"], "lead")
        self.assertFalse(overlapping["lead_star"]["paired"])
        self.assertIn("HeOCR minus <bdi dir=\"ltr\">Reader B</bdi> is <bdi dir=\"ltr\">\u22121.00</bdi>", ext_summary.card([overlapping], "en"))
        apart = self.card({"value": 2.0, "interval": [1.0, 3.0]}, {"value": 6.0, "interval": [4.0, 8.0]}, higher=False)
        self.assertIsNone(apart["lead_star"])

    def test_a_difference_for_another_version_or_system_is_not_used(self):
        old = {"version": "0.4.16", "vs": "Reader B", "difference": 6.0, "interval": [1.0, 11.0]}
        summary = self.card({"value": 93.0, "interval": [88.0, 97.0]}, {"value": 88.8, "interval": [83.4, 92.8]}, old)
        self.assertFalse(summary["lead_star"]["paired"])

    def test_close_only_when_behind(self):
        behind = self.card({"value": 88.0, "interval": [83.0, 93.0]}, {"value": 90.0, "interval": [85.0, 95.0]})
        self.assertEqual(behind["status"], "close")
        self.assertIsNone(behind["lead_star"])


if __name__ == "__main__":
    unittest.main()

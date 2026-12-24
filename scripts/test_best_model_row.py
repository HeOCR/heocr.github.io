"""Shay 12-13: every benchmark table shows two heocr rows, the system (newest release, defaults) and our best single model
read directly on that set, drawn from benchmarks/best-models.json. These tests use fixture figures, never eval's."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as tables  # noqa: E402
import four_tables as f  # noqa: E402
import main_sets as m  # noqa: E402

SHA = "ab" * 32
FIXTURE = {
    # an external card (columns are numbered), a reader_cell table (named columns) and a wide table (percent values)
    "external-ivritai-handwriting-table": {"model": "heocr-reader-handwriting", "version": "9.9", "source_sha256": SHA,
                                           "figures": {"1": {"value": 0.5, "interval": [0.1, 0.9], "evaluations": 3}}},
    "p-hist-open-table": {"model": "heocr-reader-phist", "version": "9.8", "source_sha256": SHA,
                          "figures": {"filtered": {"value": 99.5, "interval": [99.0, 99.9]}}},
    "wide-P": {"model": "heocr-reader-modern", "version": "9.7", "source_sha256": SHA,
               "figures": {"P": {"value": 0.25, "interval": [0.2, 0.3], "evaluations": 2}}},
}


def table(page, table_id):
    return re.search(rf'<div id="{table_id}" class="benchmark-table.*?</table>', page, re.S).group(0)


def ours_rows(html):
    return re.findall(r'<tr class="ours[^"]*"><th scope="row">(.*?)</th>(.*?)</tr>', html, re.S)


class BestModelRowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f.BEST_MODEL_DATA = FIXTURE
        f.RENDERED.clear()
        data, config, scores = tables.load(), m.load_config(), m.load_scores()
        cls.version = data["heocr_version"]
        # the handwriting set names its own release
        cls.versions = {"wide-P": json.loads(f.RELEASE_CHECK.read_text(encoding="utf-8"))["kept"]["wide"]["release"],
                        "external-ivritai-handwriting-table": json.loads(f.HANDWRITING.read_text(encoding="utf-8"))["results"]["release"],
                        "p-hist-open-table": f.print_release()["version"]}
        cls.pages = {lang: tables.page(lang, data, config, scores, f.load_combined()) for lang in ("he", "en")}
        f.BEST_MODEL_DATA = {}
        f.RENDERED.clear()
        cls.plain = tables.page("en", data, config, scores, f.load_combined())
        f.BEST_MODEL_DATA = None

    def test_two_heocr_rows_where_the_data_has_a_best_model(self):
        for table_id, entry in FIXTURE.items():
            rows = ours_rows(table(self.pages["en"], table_id))
            # old books also has our row with default settings; handwriting, our five released handwriting readers and systems
            extra = {"p-hist-open-table": 1, "external-ivritai-handwriting-table": 5}.get(table_id, 0)
            self.assertEqual(len(rows), 2 + extra, table_id)
            labels = [label for label, _ in rows]
            self.assertTrue(any(f'heocr best model: {entry["model"]} v{entry["version"]}' in label for label in labels), table_id)
            self.assertTrue(any(f"heocr {self.versions.get(table_id, self.version)}" in label for label in labels), table_id)
            self.assertEqual(len(ours_rows(table(self.plain, table_id))), 1 + extra, table_id)

    def test_hebrew_label(self):
        html = table(self.pages["he"], "p-hist-open-table")
        self.assertIn('<bdi dir="rtl">heocr – המודל הטוב ביותר שלנו לסט זה</bdi>', html)

    def test_no_disclaimer_and_the_figure_as_given(self):
        html = table(self.pages["en"], "external-ivritai-handwriting-table")
        label, cells = next(row for row in ours_rows(html) if "best model" in row[0])
        self.assertIn("0.5", cells)
        self.assertNotIn("*", re.sub(r"<[^>]+>", "", label))
        wide = next(row for row in ours_rows(table(self.pages["en"], "wide-P")) if "best model" in row[0])
        self.assertIn("0.2%", wide[1])

    def test_a_best_figure_takes_the_mark(self):
        best = next(row for row in ours_rows(table(self.pages["en"], "wide-P")) if "best model" in row[0])
        self.assertIn("best-mark", best[1])
        # the mark moved: no other row of that column keeps it
        self.assertEqual(table(self.pages["en"], "wide-P").count("best-mark"), 1)
        # a card that marks no best figure stays unmarked
        self.assertNotIn("best-mark", table(self.pages["en"], "external-ivritai-handwriting-table"))
        # a worse figure (99.5% on old books) is not marked
        worse = next(row for row in ours_rows(table(self.pages["en"], "p-hist-open-table")) if "best model" in row[0])
        self.assertNotIn("best-mark", worse[1])

    def test_tables_without_an_entry_are_unchanged(self):
        for table_id in ("modern-all-P", "literature-table", "external-churro-ds-table"):
            self.assertEqual(table(self.pages["en"], table_id), table(self.plain, table_id), table_id)

    def test_summaries_count_heocr_once(self):
        card = {"id": "x", "name": "X", "results": {"columns": [{"label": {"en": "CER", "he": "CER"}}], "rows": [
            {"name": f"heocr {self.version}", "ours": True, "cells": [{"value": 5.0}]},
            {"name": "heocr best model: m v1.0", "ours": True, "best_model": True, "cells": [{"value": 1.0}]},
            {"name": "Other", "cells": [{"value": 3.0}]}]}}
        summary = f.external_summaries([card], self.version)[0]
        self.assertEqual(summary["ours"]["name"], "heocr best model: m v1.0")                    # Shay 12-24: the card stands on our best row
        self.assertEqual((summary["rank"], summary["systems_measured"], summary["best_other"]["name"]), (1, 2, "Other"))
        self.assertEqual(summary["defaults"], {"value": 5.0})
        card["results"]["rows"][1]["cells"] = [{"value": 5.0}]                                   # a tie stays the system's
        summary = f.external_summaries([card], self.version)[0]
        self.assertEqual((summary["ours"]["name"], summary["defaults"], summary["rank"]), (f"heocr {self.version}", None, 2))

    def test_a_best_model_entry_needs_the_signed_file(self):
        f.BEST_MODEL_DATA = {"p-hist-open-table": {**FIXTURE["p-hist-open-table"], "source_sha256": "x"}}
        try:
            with self.assertRaises(tables.DataError):
                f.with_best_model("en", "p-hist-open-table", ["filtered"], [])
        finally:
            f.BEST_MODEL_DATA = None


if __name__ == "__main__":
    unittest.main()

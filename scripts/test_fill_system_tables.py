import copy
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_system_tables as tables  # noqa: E402
import fill_system_tables as fill  # noqa: E402


class FillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data = tables.load()
        self.data["cells"] = {}                      # start from the empty state, whatever figures the live file holds
        for system in self.data["systems"]:
            system.pop("view_notes", None)           # notes need their counts; these tests are about filling figures
        self.data["status"] = "placeholder"
        self.data_path = self.root / "system-tables.json"
        self.data_path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        # invented result files: a fraction, an evaluation count and an interval
        self.result = {"lanes": {"x": {"phone": {"cer": 0.04125, "n": 12, "ci": [0.03, 0.055]}}}, "other": [1, 2]}
        self.result_path = self.root / "result.json"
        self.result_path.write_text(json.dumps(self.result), encoding="utf-8")
        self.sha = hashlib.sha256(self.result_path.read_bytes()).hexdigest()
        self.sources = {"schema": fill.SCHEMA, "files": {"r": {"path": str(self.result_path), "sha256": self.sha}},
                        "cells": {"ph1|heocr|phone": {"file": "r", "value": "/lanes/x/phone/cer", "scale": 100,
                                                      "evaluations": "/lanes/x/phone/n", "interval": ["/lanes/x/phone/ci/0", "/lanes/x/phone/ci/1"]}}}
        self.sources_path = self.root / "sources.json"
        self.write_sources()

    def tearDown(self):
        self.tmp.cleanup()

    def write_sources(self):
        self.sources_path.write_text(json.dumps(self.sources), encoding="utf-8")

    def run_fill(self, *extra):
        fill.main([str(self.sources_path), "--data", str(self.data_path), *extra])

    def test_a_cell_is_read_from_its_file_with_its_source_and_the_page_shows_it(self):
        self.run_fill()
        data = json.loads(self.data_path.read_text(encoding="utf-8"))
        cell = data["cells"]["ph1|heocr|phone"]
        self.assertAlmostEqual(cell["value"], 4.125)
        self.assertEqual((cell["evaluations"], cell["source"]["sha256"]), (12, self.sha))
        self.assertAlmostEqual(cell["interval"][1], 5.5)
        self.assertEqual(data["status"], "partial")                       # the other cells are still placeholders
        self.run_fill("--check")
        html = tables.page("en", data)
        self.assertIn("4.1%", html)
        import four_tables                                                 # the tables on this page now come from kept results:
        pending = four_tables.cell_html("en", {"figures": {"c": {"status": "pending"}}}, "c")
        self.assertIn("in preparation", pending)                           # an unfilled cell says so; no figure is invented

    def test_a_changed_file_a_missing_pointer_and_a_hand_edit_are_all_refused(self):
        self.run_fill()
        self.result_path.write_text(json.dumps({**self.result, "other": [3]}), encoding="utf-8")
        with self.assertRaises(SystemExit) as error:
            self.run_fill("--check")
        self.assertIn("pinned", str(error.exception))
        self.result_path.write_text(json.dumps(self.result), encoding="utf-8")
        self.sources["cells"]["ph1|heocr|phone"]["value"] = "/lanes/x/phone/missing"
        self.write_sources()
        with self.assertRaises(SystemExit) as error:
            self.run_fill()
        self.assertIn("not in the file", str(error.exception))
        self.sources["cells"]["ph1|heocr|phone"]["value"] = "/lanes/x/phone/cer"
        self.write_sources()
        self.run_fill()
        data = json.loads(self.data_path.read_text(encoding="utf-8"))
        data["cells"]["ph1|heocr|phone"]["value"] = 1.0                    # typed by hand
        self.data_path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(SystemExit) as error:
            self.run_fill("--check")
        self.assertIn("differ", str(error.exception))

    def test_the_builder_refuses_a_value_with_no_source(self):
        data = copy.deepcopy(self.data)
        data["cells"]["ph1|heocr|phone"] = {"value": 3.0}
        path = self.root / "bad.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(tables.DataError):
            tables.load(path)

    def test_a_file_is_a_cell_of_the_page_and_all_cells_filled_means_measured(self):
        sources = {"schema": fill.SCHEMA, "files": self.sources["files"], "cells": {}}
        for bench in self.data["benchmarks"]:
            for system in self.data["systems"]:
                for column in bench["columns"]:
                    sources["cells"][tables.cell_key(bench["id"], system["id"], column["id"])] = {"file": "r", "value": "/lanes/x/phone/cer", "scale": 100}
        self.sources = sources
        self.write_sources()
        self.run_fill()
        data = json.loads(self.data_path.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "measured")
        for lang in ("he", "en"):
            html = tables.page(lang, data)
            self.assertNotIn(tables.STR[lang]["preview"], html)
            main_tables = html.split('id="recognizers"')[0]                # the reading models table is filled separately
            self.assertEqual(re.findall(r'<strong class="benchmark-score">([^<]*)</strong>', main_tables).count(tables.PLACEHOLDER), 0)
        self.sources["cells"]["nope|heocr|phone"] = {"file": "r", "value": "/lanes/x/phone/cer"}
        self.write_sources()
        with self.assertRaises(SystemExit):
            self.run_fill()


    def test_shown_path_is_what_the_data_file_records_and_the_local_path_is_not_published(self):
        self.sources["files"]["r"]["shown_path"] = "results-040/r.json"
        self.write_sources()
        self.run_fill()
        cell = json.loads(self.data_path.read_text(encoding="utf-8"))["cells"]["ph1|heocr|phone"]
        self.assertEqual(cell["source"]["path"], "results-040/r.json")
        self.assertNotIn(str(self.root), self.data_path.read_text(encoding="utf-8"))
        self.run_fill("--check")                                                       # the check still reads the real file


    def test_adjusted_interval_is_read_from_its_pointers_with_the_cap_and_checked(self):
        self.result["adj"] = {"lo": 0.02, "hi": 0.06, "of": 50}
        self.result_path.write_text(json.dumps(self.result), encoding="utf-8")
        self.sources["files"]["r"]["sha256"] = hashlib.sha256(self.result_path.read_bytes()).hexdigest()
        self.sources["cells"]["ph1|heocr|phone"].update({"adjusted_interval": ["/adj/lo", "/adj/hi"], "adjusted_of": "/adj/of"})
        self.write_sources()
        self.run_fill()
        cell = json.loads(self.data_path.read_text(encoding="utf-8"))["cells"]["ph1|heocr|phone"]
        self.assertEqual(cell["adjusted_interval"], [2.0, 6.0])
        self.assertEqual(cell["adjusted_of"], 50)
        self.assertEqual(cell["source"]["pointers"]["adjusted_interval"], ["/adj/lo", "/adj/hi"])
        self.run_fill("--check")


    def test_a_model_sets_cells_are_filled_only_for_the_lanes_it_names(self):
        config = {"schema": "heocr.main_tables.v1", "order": [], "families": [], "readers": {}, "cells": {},
                  "sets": {"p-mod-open": {"loader": "pmod"}}}
        self.data_path.write_text(json.dumps(config), encoding="utf-8")
        self.sources["cells"] = {"p-mod-open|x|P": self.sources["cells"]["ph1|heocr|phone"]}
        self.write_sources()
        with self.assertRaises(SystemExit):
            self.run_fill()
        config["sets"]["p-mod-open"].update(lanes={"x": {}}, columns=["P"])
        self.data_path.write_text(json.dumps(config), encoding="utf-8")
        self.run_fill()
        self.assertEqual(json.loads(self.data_path.read_text(encoding="utf-8"))["cells"]["p-mod-open|x|P"]["value"], 4.125)
        self.run_fill("--check")


if __name__ == "__main__":
    unittest.main()

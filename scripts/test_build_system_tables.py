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

    def test_every_live_figure_has_a_source_with_a_portable_path(self):
        for key, cell in self.data["cells"].items():
            if cell.get("value") is not None:
                self.assertTrue(cell.get("source", {}).get("sha256"), key)
                self.assertFalse(cell["source"]["path"].startswith("/"), key)             # no local folder name in the published file

    def test_a_value_without_its_file_is_refused(self):
        data = json.loads(json.dumps(self.data))
        data["cells"]["ph1|heocr|phone"] = {"value": 1.0}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "s.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(b.DataError):
                b.load(path)

    def test_a_cell_detail_names_the_adjusted_interval_only_where_there_is_one(self):
        t = b.STR["en"]
        plain = {"value": 4.25, "evaluations": 5, "interval": [3.0, 5.5]}
        self.assertIn("Interval: 3.0–5.5%", b.detail(t, plain))
        self.assertNotIn("Plain interval", b.detail(t, plain))
        both = {**plain, "adjusted_interval": [2.5, 6.0], "adjusted_of": 50}
        self.assertIn("Plain interval: 3.0–5.5%", b.detail(t, both))
        self.assertIn("Evaluations on this set: 5", b.detail(t, both, ours=True))
        self.assertIn("Adjusted interval (for up to 50 evaluations): 2.5–6.0%", b.detail(t, both, ours=True))

    def test_the_number_of_evaluations_is_written_on_our_rows_only(self):
        both = {"value": 4.25, "evaluations": 5, "interval": [3.0, 5.5], "adjusted_interval": [2.5, 6.0], "adjusted_of": 50}
        for lang in ("en", "he"):
            t = b.STR[lang]
            other = b.detail(t, both)
            self.assertNotIn(t["evaluations"], other)
            self.assertNotIn("50", other)
            self.assertIn(f'{t["interval_adjusted_other"]}: 2.5–6.0%', other)
        for page, label in (("en/benchmarks.html", "Evaluations on this set"), ("benchmarks.html", "הערכות על הקבוצה")):
            rows = [row for row in re.findall(r"<tr[ >].*?</tr>", (b.ROOT / page).read_text(encoding="utf-8"), re.S) if label in row]
            self.assertTrue(rows)
            for row in rows:
                self.assertIn("heocr 0.4", re.sub(r"<[^>]+>", " ", row))

    def test_a_note_without_its_count_or_with_another_count_fails(self):
        entry = next(s for s in self.data["systems"] if s["id"] == "claude_haiku")
        for change in (lambda c: c.pop("ph1|claude_haiku|n:resized"), lambda c: c["ph1|claude_haiku|n:capped"].update(value=2)):
            data = json.loads(json.dumps(self.data))
            change(data["cells"])
            with self.assertRaises(b.DataError):
                b.view_notes("en", data, "ph1", entry)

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

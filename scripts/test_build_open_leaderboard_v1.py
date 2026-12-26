"""The open leaderboard v1 builder: rows from the scorer's file become the page, nothing typed by hand."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_open_leaderboard_v1 as b

ROW = {"set": "p-mod-open-v0", "entry": "entries/p-mod-open-v0/example-ocr-1.2.json", "submission_sha256": "ab" * 32,
       "reader": {"name": "Example <OCR>", "version": "1.2", "license": "MIT", "weights": "open", "type": "open", "url": "https://example.org/x"},
       "headline": {"metric": "micro_page_cer", "view": "filtered", "value": 0.1234, "wer": 0.3}, "scorer": {"package": "heocr-bench", "version": "0.2.0"}}


class OpenLeaderboardV1Tests(unittest.TestCase):
    def rows(self, rows):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "rows.json"
        path.write_text(json.dumps({"schema": "heocr.board-rows.v1", "scorers": [], "rows": rows}))
        patcher = patch.object(b, "DATA", path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_row_is_rendered_and_escaped(self):
        self.rows([ROW])
        for lang in ("he", "en"):
            page = b.board(lang)
            for needle in ("12.34%", "30.00%", "Example &lt;OCR&gt;", "entries/p-mod-open-v0/example-ocr-1.2.json", f'lang="{lang}"'):
                self.assertIn(needle, page)
            self.assertNotIn("<OCR>", page)

    def test_empty_board_says_so(self):
        self.rows([])
        self.assertIn("No rows", b.board("en"))
        self.assertIn("עדיין אין", b.board("he"))

    def test_submit_page_names_the_format_and_path(self):
        for lang in ("he", "en"):
            page = b.submit(lang)
            self.assertIn("heocr.submission.v1", page)
            self.assertIn("entries/SET/NAME-VERSION.json", page)

    def test_committed_pages_are_current(self):
        for kind, build in (("board", b.board), ("submit", b.submit)):
            for lang, path in b.OUT[kind].items():
                if kind == "board":
                    continue  # depends on rows-v1.json, checked by the builder's --check
                self.assertEqual(path.read_text(encoding="utf-8"), build(lang), path)


if __name__ == "__main__":
    unittest.main()

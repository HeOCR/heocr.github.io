"""The open leaderboard v1 builder: rows from the scorer's file become the page, nothing typed by hand."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_open_leaderboard_v1 as b

ROW = {"set": "p-mod-open-v0", "entry": "entries/p-mod-open-v0/example-ocr-1.2.json", "submission_sha256": "ab" * 32,
       "reader": {"name": "Example <OCR>", "version": "1.2", "license": "MIT", "weights": "open", "type": "open", "url": "https://example.org/x"},
       "settings": "example <run>", "headline": {"metric": "micro_page_cer", "view": "filtered", "value": 0.1234, "wer": 0.3},
       "scorer": {"package": "heocr-bench", "version": "0.2.0"}}


def row(set_id, name, value, version="1.0", **reader):
    return {**ROW, "set": set_id, "reader": {**ROW["reader"], "name": name, "version": version, **reader},
            "headline": {"metric": "micro_cer", "view": "all", "value": value}}


class OpenLeaderboardV1Tests(unittest.TestCase):
    def rows(self, rows, notes=None, exposure=None):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        data = {"DATA": {"schema": "heocr.board-rows.v1", "scorers": [], "rows": rows}, "NOTES": notes or {}, "EXPOSURE": exposure or {}}
        for name, value in data.items():
            path = Path(folder.name) / f"{name}.json"
            path.write_text(json.dumps(value))
            patcher = patch.object(b, name, path)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_row_is_rendered_and_escaped(self):
        self.rows([ROW], {"p-mod-open-v0": {"set": ["א. ב", "First. <Rest>"], "Example <OCR>": ["הערה", "A <note>"]}})
        for lang in ("he", "en"):
            page = b.board(lang)
            for needle in ("12.34%", "30.00%", "Example &lt;OCR&gt;", "example &lt;run&gt;", "HeOCR/open-leaderboard-entries/blob/main/entries/p-mod-open-v0/example-ocr-1.2.json", f'lang="{lang}"'):
                self.assertIn(needle, page)
            self.assertNotIn("<OCR>", page)
            self.assertNotIn("open-leaderboard-public", page)
        for needle in ("A &lt;note&gt;", "First.</p>", "<p>&lt;Rest&gt;</p>"):
            self.assertIn(needle, page)

    def test_every_set_has_its_section_and_words(self):
        self.rows([row(s, "Reader", 0.5) for s in b.SETS], exposure={s: {"Reader": ["לא ידוע", "Unknown"]} for s in b.SETS if s.startswith("rivok")})
        for lang in ("he", "en"):
            page = b.board(lang)
            for set_id, words in b.SETS.items():
                self.assertIn(f'<section id="{set_id}">\n<h2>{b.e(words[lang])} ', page)

    def test_set_with_exposure_is_in_name_order_without_ranks(self):
        seen = {"Alpha": ["אומן", "Trained on this set: all"], "Beta 1.0": ["לא ידוע", "Unknown: not checked"]}
        self.rows([row("rivok-v1-pages", "Beta", 0.1), row("rivok-v1-pages", "Alpha", 0.9)], exposure={"rivok-v1-pages": seen})
        page = b.board("en")
        self.assertLess(page.index("Alpha 1.0"), page.index("Beta 1.0"))
        self.assertNotIn(">Rank<", page)
        self.assertNotIn("/blob/main/entries/", page)   # figures only: the entry files hold the pages' text
        for needle in ("Trained on it", "Trained on this set: all", "Seen in training"):
            self.assertIn(needle, page)

    def test_missing_or_unknown_exposure_text_stops_the_build(self):
        for seen in ({"Other": ["x", "Unknown"]}, {"Alpha": ["x", "Something new"]}):
            self.rows([row("rivok-v1-pages", "Alpha", 0.9)], exposure={"rivok-v1-pages": seen})
            with self.assertRaises(SystemExit):
                b.board("he")

    def test_the_line_on_rivoks_sets_shows_only_while_they_are_out(self):
        self.rows([ROW])
        for lang in ("he", "en"):
            self.assertIn('id="rivok-sets"', b.board(lang))
            self.assertIn('href="https://github.com/RivoksLab/hebrew-ocr-benchmark"', b.board(lang))
        self.rows([row("rivok-v1-pages", "Alpha", 0.9)], exposure={"rivok-v1-pages": {"Alpha": ["לא ידוע", "Unknown"]}})
        self.assertNotIn('id="rivok-sets"', b.board("en"))

    def test_unknown_set_stops_the_build(self):
        self.rows([row("another-set", "Alpha", 0.9)])
        with self.assertRaises(SystemExit):
            b.board("en")

    def test_short_names_and_the_non_commercial_tag(self):
        for name, version, short in (("Tesseract heb", "tesseract 5.5.3, dbaa827aea6b", "Tesseract heb 5.5.3"), ("heb4", "tesseract 5.5.3, a1", "heb4"),
                                     ("Model-9B", "Model-9B-Q8.gguf, 38", "Model-9B"), ("DS", "a" * 40, "DS aaaaaaaa"), ("heocr", "0.4.22", "heocr 0.4.22")):
            self.assertEqual(b.short_name({"name": name, "version": version}), short)
        self.rows([row("hw-lines-kids-dev-v1", "Alpha", 0.2, license="CC-BY-NC-SA-4.0"), row("hw-lines-kids-dev-v1", "Beta", 0.3)])
        self.assertEqual(b.board("en").count("Non-commercial"), 1)

    def test_empty_board_says_so(self):
        self.rows([])
        self.assertIn("No rows", b.board("en"))
        self.assertIn("עדיין אין", b.board("he"))

    def test_submit_page_names_the_format_and_path(self):
        for lang in ("he", "en"):
            page = b.submit(lang)
            self.assertIn("heocr.submission.v1", page)
            self.assertIn("entries/SET/NAME-VERSION.json", page)
            for set_id, words in b.SETS.items():
                self.assertEqual(set_id in page, words["take"], set_id)

    def test_committed_pages_are_current(self):
        for kind, build in (("board", b.board), ("submit", b.submit)):
            for lang, path in b.OUT[kind].items():
                if kind == "board":
                    continue  # depends on rows-v1.json, checked by the builder's --check
                self.assertEqual(path.read_text(encoding="utf-8"), build(lang), path)


if __name__ == "__main__":
    unittest.main()

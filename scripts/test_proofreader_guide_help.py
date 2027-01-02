"""The guide takes its help topics from the app's own file, with the names of the buttons filled in."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import build_proofreader_guide as guide


class GuideHelp(unittest.TestCase):
    def test_every_topic_is_on_the_page_without_a_key_left_over(self):
        topics = json.loads(guide.HELP.read_text(encoding="utf-8"))
        html = guide.page()
        self.assertEqual(len({topic["id"] for topic in topics}), len(topics))
        for topic in topics:
            self.assertEqual(html.count(f'id="help-{topic["id"]}"'), 1)
            for text in (topic["title"], topic["lead"], *topic["steps"], topic["more"]):
                self.assertNotRegex(text, r"[{}]")
                self.assertIn(guide.e(text), html)

    def test_sync_writes_what_the_button_says(self):
        with tempfile.TemporaryDirectory() as folder:
            window = Path(folder, "src", "heocr_proofreader", "window", "ui")
            window.mkdir(parents=True)
            topic = {"title": "חיתוך", "lead": "לפני הכול.", "steps": ["לוחצים על „{cut}”.", "זהו."], "more": "„{cut}” שוב."}
            (window / "strings.json").write_text(json.dumps({"he": {"cut": "גזירה"}, "en": {"cut": "Cut"}}), encoding="utf-8")
            (window / "help.json").write_text(json.dumps([{"id": "cut", "he": topic, "en": {}}]), encoding="utf-8")
            with mock.patch.object(guide, "HELP", Path(folder, "help.json")):
                guide.sync_help(Path(folder))
                [copied] = json.loads(guide.HELP.read_text(encoding="utf-8"))
        self.assertEqual(copied, {"id": "cut", "title": "חיתוך", "lead": "לפני הכול.",
                                  "steps": ["לוחצים על „גזירה”.", "זהו."], "more": "„גזירה” שוב."})


if __name__ == "__main__":
    unittest.main()

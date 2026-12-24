"""The text corpora live on the datasets page; the old htext.html addresses lead there."""

import collections
import json
import re
import unittest

import build_datasets
import build_htext
import shell

ROOT = build_datasets.ROOT


class TextSection(unittest.TestCase):
    def setUp(self):
        self.data = build_datasets.load_catalog()
        self.pages = {lang: build_datasets.page(self.data, lang) for lang in shell.LANGS}

    def test_old_anchors_and_unique_ids(self):
        old = {"releases", "what", "corpora", "rights", "use", "credit", "licence", "text"}
        old |= {c["id"] for c in json.loads(build_htext.DATA.read_text(encoding="utf-8"))["corpora"]}
        for lang, page in self.pages.items():
            ids = collections.Counter(re.findall(r'\bid="([^"]+)"', page))
            self.assertEqual([i for i, n in ids.items() if n > 1], [], lang)
            self.assertLessEqual(old, set(ids), lang)
            for target in re.findall(r'href="#([^"]+)"', page):
                self.assertIn(target, ids)

    def test_every_text_release_is_linked(self):
        for page in self.pages.values():
            for row in self.data["datasets"]:
                if row["group"] == "text":
                    self.assertIn(f'https://huggingface.co/datasets/{row["id"]}', page)

    def test_old_addresses_redirect(self):
        for path, target in (("htext.html", "datasets.html"), ("en/htext.html", "datasets.html"), ("he/htext.html", "../datasets.html")):
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn(f'content="0; url={target}#text"', text)
            self.assertIn(f'location.replace("{target}"+', text)
        self.assertNotIn("htext", shell.NAV)

    def test_totals_match_the_catalog(self):
        totals = json.loads((ROOT / "datasets" / "site-totals.json").read_text(encoding="utf-8"))
        self.assertEqual(totals["images"], sum(totals["images_parts"].values()))
        rows = {row["id"]: row for row in self.data["datasets"]}
        for name, parts in (("hebrew-line-pairs-cc0", (926, 201289, 133337, 18926, 17815, 8854, 3027, 2214, 1528)),
                            ("hebrew-handwriting-synthetic-lines-v2", (79935, 32543)),
                            ("hebrew-print-pack-captures", (5655, 2641)),
                            ("pointed-synthetic-train", (31408, 47574, 13962))):
            row = rows["HeOCR/" + name]
            self.assertEqual(row["counts"]["lines"], sum(parts))
            for part in parts:
                for lang in ("en", "he"):
                    self.assertIn(f"{part:,}", row["description"][lang])

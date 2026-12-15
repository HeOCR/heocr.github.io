import json
import re
import unittest

import build_lab_datamap as lab
import lab_sources


class LabMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lock = json.loads(lab.LOCK.read_text())
        cls.version, cls.tests = lab.benchmarks()

    def test_aggregate_boundary(self):
        for invalid in (
            {"lines": "5"},
            {"pages": -1},
            {"pages": True},
            {"ids": 1},
            {"files": ["sample"]},
            {"lines": 3, "detail": "text"},
        ):
            with self.assertRaises(ValueError):
                lab.numbers(invalid, 0)
        for record in self.lock["training"].values():
            self.assertNotIn("test", record)
            self.assertLessEqual(set(record["dev"]), {"pages", "lines"})
            lab.numbers(record["dev"], 0)
        for _, counts in self.tests.values():
            self.assertLessEqual(counts.keys(), {"pages", "lines", "images", "files"})
            lab.numbers(counts, 1)

    def test_public_sources_only(self):
        self.assertEqual(self.version, self.lock["engine"])
        for name, record in self.lock["cards"].items():
            self.assertRegex(record["sha256"], r"^[0-9a-f]{64}$")
            if "repo" in record:
                self.assertNotIn("-full", record["repo"])
                self.assertRegex(record["revision"], r"^[a-f0-9]{40}$")
        for record in self.lock["manifests"].values():
            self.assertEqual(set(record), {"public_rows", "revision", "sha256"})
            self.assertIs(type(record["public_rows"]), int)
        with self.assertRaises(ValueError):
            lab_sources.count("unrelated 37", r"(\d+) lines")

    def test_shell_rows_and_graphs(self):
        for lang in lab.shell.LANGS:
            page = lab.page(lang, self.lock, self.tests)
            self.assertEqual(page, (lab.ROOT / lab.shell.site_path(lang, "lab") / "index.html").read_text())
            self.assertIn('href="../lab/" aria-current="page"', page)
            self.assertNotIn("eval_refs", page)
            self.assertNotIn("restricted-eval", page)
            self.assertNotIn("foot-partner", page)
            self.assertEqual(page.count('role="tab"'), len(lab.TRACKS))
            bench = (lab.ROOT / lab.shell.site_path(lang, "bench")).read_text()
            for fragment in re.findall(r'benchmarks.html#([^"]+)', page):
                self.assertIn(f'id="{fragment}"', bench)
            for article in re.findall(r"<article.*?</article>", page, re.S):
                edges = re.findall(r'data-id="(.*?)" data-to="(.*?)"', article)
                ids = dict(edges)
                self.assertEqual(len(ids), len(edges))
                self.assertEqual(ids["out"], "")
                for source, targets in edges:
                    for target in targets.split():
                        self.assertIn(target, ids)
                        self.assertEqual(source == "counts", target in ("dev", "test"))

    def test_stages_and_units(self):
        training = self.lock["training"]
        self.assertIn("samples", training["reader-modern"]["train"])
        self.assertNotIn("lines", training["reader-modern"]["train"])
        for key in ("reader-pointed", "reader-handwriting-mobile", "tess-modern"):
            self.assertEqual(
                training[key]["train"]["lines"], sum(x["lines"] for x in training[key]["sources"].values())
            )
        self.assertEqual(set(self.lock["mobile"]), {"android", "ios"})

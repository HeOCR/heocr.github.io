import copy
import json
import re
import unittest

import build_lab_datamap as lab
import lab_counts
import lab_sources
import lab_training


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
            self.assertNotIn("dev", record)
        for anchor in self.tests.values():
            self.assertRegex(anchor, r"^[a-z-]+$")

    def test_training_projections(self):
        data = json.loads(lab_training.SNAPSHOT.read_text())
        for bad in ({"ids": ["example"]}, {"lines": False}, {"lines": -1}, {"documents": 0}):
            corrupt = copy.deepcopy(data)
            corrupt["reader-print"]["pairs"].update(bad)
            with self.assertRaises(ValueError):
                lab_training.apply(copy.deepcopy(self.lock), corrupt)
        with self.assertRaises(ValueError):
            lab_training.project(lab_counts.SNAPSHOT, "reader-print")
        stale = copy.deepcopy(self.lock)
        stale["cards"]["reader-print"]["sha256"] = "a" * 64
        with self.assertRaises(ValueError):
            lab_training.apply(stale, data)
        for lang in lab.shell.LANGS:
            html = lab.page(lang, self.lock, self.tests)
            for n in [
                537004,
                11817,
                594255,
                333672,
                123858,
                58728,
                109,
                42658,
                29172,
                969,
                588216,
                10086,
                5686,
                3200,
                128,
                19219,
                557,
                468,
                23998,
                156611,
                7624,
            ]:
                self.assertIn(f">{n:,}<", html)

    def test_public_inventory(self):
        rows = json.loads(lab_counts.SNAPSHOT.read_text())
        lab_counts.validate(rows)
        self.assertEqual(len(rows), 18)
        self.assertEqual(set().union(*map(set, lab_counts.TRACK_ROWS.values())), set(range(len(rows))))
        for invalid in ({"ids": 1}, {"note": "private"}, {"lines": True}, {"lines": -1}, {"lines": "225"}):
            with self.assertRaises(ValueError):
                lab_counts.validate([{**rows[0], **invalid}, *rows[1:]])
        with self.assertRaises(ValueError):
            lab_counts.validate(rows[:-1])
        with self.assertRaises(ValueError):
            lab_counts.project(lab_counts.SNAPSHOT)
        for idx in (3, 8, 11, 15, 16):
            bad = [dict(row) for row in rows]
            bad[idx]["lines" if idx == 11 else "pages"] += 100
            with self.assertRaises(ValueError):
                lab_counts.validate(bad)

    def test_sizes_are_scoped_and_incomplete_counts_stay_unknown(self):
        rows = json.loads(lab_counts.SNAPSHOT.read_text())
        for i in range(2):
            sizes, forms = lab.inventory("forms", rows, i)
            planned = ("מתוכנן", "Planned")[i]
            self.assertEqual(sizes, {"DEV": planned, "TEST": planned})
            self.assertEqual(forms.count(">250<"), 2)
            self.assertEqual(forms.count(">8<"), 2)
            sizes, mobile = lab.inventory("mobile", rows, i)
            self.assertIn(">156<", sizes["DEV"])
            self.assertIn("—", mobile)
            self.assertNotIn("1,929", mobile)
            _, hw = lab.inventory("nc", rows, i)
            self.assertEqual(hw.count("—"), 3)
            for n in (225, 266, 156, 78, 39, 31, 76, 29):
                self.assertIn(f">{n}<", hw)
            _, tables = lab.inventory("tables", rows, i)
            self.assertIn(">9,125<", tables)
            self.assertIn("—", tables)
            self.assertIn(">474<", lab.inventory("modern", rows, i)[1])
            self.assertIn(">364<", lab.inventory("historical", rows, i)[1])
            self.assertIn(">593<", lab.inventory("pointed", rows, i)[1])

    def test_public_sources_only(self):
        self.assertEqual(lab.HELD.get(self.version, self.version), self.lock["engine"])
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
            self.assertIn('<a href="../about.html">', page)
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

    def test_posts_list(self):
        for lang in lab.shell.LANGS:
            page = lab.page(lang, self.lock, self.tests)
            block = re.search(r'<nav class="posts".*?</nav>', page, re.S)[0]
            self.assertLess(page.index(block), page.index("<h1>"))
            dates = re.findall(r'datetime="([^"]+)"', block)
            self.assertEqual(dates, sorted(dates, reverse=True))
            self.assertEqual(re.findall(r'href="([^"]+)"', block), ["../synthetic-print.html", "../synthetic-handwriting.html", "#data-map"])
            self.assertIn(' id="data-map"', page)
            for key in ("hw-synthetic", "print-synthetic"):
                post = (lab.ROOT / lab.shell.site_path(lang, key)).read_text()
                self.assertIn('<a href="lab/" aria-current="page">', post)

    def test_stages_and_units(self):
        training = self.lock["training"]
        self.assertIn("samples", training["reader-modern"]["train"])
        for model in lab_training.PINS:
            rec = training[model]
            self.assertEqual(rec["train"]["lines"], sum(v["lines"] for v in rec["sources"].values()))
            self.assertLess(rec["train"]["lines"], rec["train"]["samples"])
        for key in ("reader-modern", "reader-pointed", "reader-handwriting-nc", "reader-handwriting-mobile", "tess-modern"):
            self.assertEqual(
                training[key]["train"]["lines"], sum(x["lines"] for x in training[key]["sources"].values())
            )
        self.assertEqual(set(self.lock["mobile"]), {"android", "ios"})

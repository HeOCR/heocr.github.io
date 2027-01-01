import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build_help
import build_tool

ROOT = Path(__file__).resolve().parents[1]


class LaunchPages(unittest.TestCase):
    def test_pages_are_current(self):
        for lang, name in (("he", "help.html"), ("en", "en/help.html")):
            self.assertEqual((ROOT / name).read_text(encoding="utf-8"), build_help.build(lang, build_help.load()))
        for lang, name in (("he", "which-tool.html"), ("en", "en/which-tool.html")):
            self.assertEqual((ROOT / name).read_text(encoding="utf-8"), build_tool.build(lang, build_tool.load()))

    def test_every_choice_has_ten_packages(self):
        data = build_help.load()
        packages = data["packages"]
        if not packages and not data["upload_open"]:
            self.skipTest("waiting for the published package list")
        for verb in ("print",):
            for size in build_help.SIZES:
                for device in build_help.DEVICES:
                    got = [p for p in packages if p["verb"] == verb and p["size"] == size and device in p["devices"]]
                    self.assertGreaterEqual(len(got), 10, (verb, size, device))

    def test_writing_goes_to_the_signed_in_picker_without_legacy_links(self):
        data = build_help.load()
        self.assertFalse(any(row["verb"] == "write" for row in data["packages"]))
        for lang in ("he", "en"):
            html = build_help.build(lang, data)
            self.assertIn("https://review.heocr.org/write/print", html)
            self.assertIn(build_help.STR[lang]["choose_genre"], html)
            self.assertNotIn("/write/W-", html)

    def test_help_has_one_open_contribution_link_and_three_ways(self):
        for lang in ("he", "en"):
            with self.subTest(lang=lang):
                html = build_help.build(lang, build_help.load())
                self.assertEqual(html.count('class="way-card"'), 3)
                self.assertEqual(html.count(f'href="{build_help.LABEL_URL}"'), 1)
                self.assertIn('href="#label"', html)
                self.assertNotIn('id="donate"', html)
                self.assertNotIn('class="bb"', html.split('<main id="main"', 1)[1].split("</main>", 1)[0])

    def test_donation_url_enables_the_card_and_section(self):
        with patch.object(build_help, "DONATION_URL", "https://example.org/donate"):
            for lang in ("he", "en"):
                with self.subTest(lang=lang):
                    html = build_help.build(lang, build_help.load())
                    self.assertEqual(html.count('class="way-card"'), 4)
                    self.assertIn('id="donate"', html)
                    self.assertIn('href="https://example.org/donate"', html)

    def test_new_choices_keep_the_designer_ids_and_require_admitted_train_assets(self):
        data = build_help.load()
        data["packages"] = [p for p in data["packages"] if p["verb"] in build_help.VERBS]
        kinds = {"fill_form": "FB", "scan_form": "FF", "scan_table": "T"}
        self.assertNotIn('value="fill_form"', build_help.build("en", data))
        for kind, prefix in kinds.items():
            code = f"{prefix}-02-01"
            data["packages"].append(dict(id=code, verb=kind, size=2, pages=2, devices=["phone", "scanner", "copier"],
                url="https://example.invalid/pack.pdf",code=code,split="train",origin="own_synthetic",
                manifest_sha256="a"*64,admission_sha256="b"*64,pdf_sha256="c"*64))
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "packs.json"
            path.write_text(json.dumps(data),encoding="utf-8")
            admitted = build_help.load(path)
            for lang in ("he", "en"):
                html = build_help.build(lang, admitted)
                for ident in ("get", "another", "upload", "none", "package", "pkg-name", "help-data"):
                    self.assertIn(f'id="{ident}"', html)
                for verb in kinds:
                    self.assertNotIn(f'value="{verb}"', html)
                    self.assertIn(f'"{verb}": "{build_help.STR[lang]["verb"][verb]}"', html)
                    self.assertIn(f'data-steps="{verb}-scanner"', html)
                self.assertIn('"size": ["2"]', html)
            data["packages"][-1]["split"] = "dev"
            path.write_text(json.dumps(data),encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "admitted TRAIN pack"):
                build_help.load(path)

    def test_the_file_decides_the_marks_and_notes(self):
        table = {"title_he": "t", "title_en": "t", "set_he": "s", "set_en": "s", "main": "c", "best": {"c": []},
                 "metrics": [{"key": "c", "label_he": "c", "label_en": "c", "better": "low"}],
                 "rows": [{"id": "a", "system_he": "A", "system_en": "A", "heocr": True, "values": {"c": 1.234}, "notes_en": ["n"]},
                          {"id": "b", "system_he": "B", "system_en": "B", "heocr": False, "values": {"c": 41.26}, "notes_en": ["n"]}]}
        html = build_tool.render_table("en", "x", table)
        self.assertNotIn('class="benchmark-best"', html)
        self.assertIn("1.23%", html)
        self.assertIn("41.3%", html)
        self.assertEqual(html.count("<p class=\"note\">(1) n</p>"), 1)
        table["best"] = {"c": ["a"]}
        self.assertEqual(build_tool.render_table("en", "x", table).count('class="benchmark-best"'), 1)

    def test_a_licence_credit_keeps_its_link(self):
        table = {"set_en": "set, CC BY 4.0: https://example.org/x · 3 lines", "source_url": "https://example.org/x"}
        line = build_tool.set_line(table, "en")
        self.assertIn('href="https://example.org/x"', line)
        self.assertIn("CC BY 4.0", line)
        self.assertTrue(line.endswith("· 3 lines"))

    def test_ivrit_licence_credit_discloses_additional_conditions(self):
        table = build_tool.load()["tables"]["handwriting_lines"]
        for lang, label in (("he", "מבוסס על CC BY 4.0, עם תנאים נוספים"),
                            ("en", "CC BY 4.0-based, with additional conditions")):
            with self.subTest(lang=lang):
                line = build_tool.set_line(table, lang)
                self.assertIn(label, line)
                self.assertIn(f'href="{table["source_url"]}"', line)
                self.assertIn("https://www.ivrit.ai/en/the-license/", line)

    def test_the_chooser_data_is_the_signed_file(self):
        import hashlib
        digest = hashlib.sha256((ROOT / "benchmarks" / "chooser.json").read_bytes()).hexdigest()
        self.assertEqual(digest, "54bc2df3cd11a906697d312ec81ac56a15913fdb307f0013fae4e63b3d519bee",     # 01-01: heocr 0.4.31 (eval, heocr-0431-site-rows.json); 01-01: heocr 0.4.30 (eval, heocr-0430-site-rows.json); 12-30: heocr 0.4.29 (eval, heocr-0429-site-rows.json); 12-28: heocr 0.4.28 (eval, heocr-0428-site-rows.json); 12-26: heocr 0.4.27 (eval, heocr-0427-site-rows.json); 12-26: heocr 0.4.26 (eval, heocr-0426-site-rows.json); 12-24: heocr 0.4.25 on Office files (eval, FIGURES-10.json); 12-24: heocr 0.4.25 on old print and literature (eval, FIGURES-8.json); 12-24: heocr 0.4.25 on PH1, PS-v1 and P-mod-open (eval, FIGURES-7.json); 12-24: heocr 0.4.25 on the handwriting lines (eval, restricted-eval FIGURES-2.json); 12-22: official publications, old print and unpointed literature take 0.4.19's own figures (eval's hand-off of 12-22), and the counts on old print and literature are eval's of 12-22; 12-20: heocr 0.4.19 rows (text identical to 0.4.18 except PBY-H pointed, whose figure is 0.4.19's own; counters per eval's 12-20 table); 12-19: heocr 0.4.18 rows (outputs identical to 0.4.17 on every set that carries a figure; counters per lead's 12-19 ruling); 12-17: heocr 0.4.17 rows; ivrit.ai lines take 0.4.17's own figures (31.99/79.97); P-mod-open registered figures per capture type are 0.4.17's, combined figures unchanged; Office v1 equals 0.4.14 on every measure; counts unchanged
                         "benchmarks/chooser.json changed: check the new data, then update this digest")

    def test_every_possible_sentence_has_a_case(self):
        import itertools
        cases = set(build_tool.load()["cases"]) | {"hand|handwriting|new|phone"}
        for script, allowed in build_tool.RULES["allowed"].items():
            for doc, age, capture in itertools.product(allowed["doc"], allowed["age"], allowed["capture"]):
                self.assertIn(f"{doc}|{script}|{age}|{capture}", cases)
        self.assertNotIn("pointed", build_tool.RULES["allowed"]["handwriting"]["doc"])
        self.assertNotIn("pdf", build_tool.RULES["allowed"]["handwriting"]["capture"])

    def test_office_files_are_exact_only_where_measured(self):
        cases = build_tool.load()["cases"]
        for kind in build_tool.OFFICE_FILES:
            self.assertTrue(cases[f"office|print|new|{kind}"]["exact"])
            self.assertEqual(cases[f"office|print|new|{kind}"]["table"], f"office_{kind}")
            self.assertFalse(cases[f"forms|print|old|{kind}"]["exact"])
            self.assertEqual(cases[f"forms|print|old|{kind}"]["table"], f"office_{kind}")

    def test_recent_office_and_forms_pdfs_use_the_pooled_pdf_benchmark(self):
        data = build_tool.load()
        for doc in ("office", "forms"):
            case = data["cases"][f"{doc}|print|new|pdf"]
            self.assertEqual(case["table"], "pdf_text_layer")
            self.assertFalse(case["exact"])
        self.assertEqual(data["cases"]["office|print|old|pdf"]["table"], "old_print")


if __name__ == "__main__":
    unittest.main()

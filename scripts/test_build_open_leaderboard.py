import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build_open_leaderboard as board


def example():
    def row(name, score, ours=False):
        return {'id': name, 'name': name, 'version': '1.0', 'scores': {'modern': score},
                'trained': {'modern': 'no'}, 'type': 'open', 'run': 'local',
                'ours': ours, 'verified': None, 'settings': 'default settings' if ours else 'run', 'by': 'team',
                'params': None, 'date': '2026-12-01'}
    return {'sets': [{'k': 'modern', 'id': 'P-mod-open v0.1', 'en': 'Modern', 'he': 'מודרני', 'release': 'test'}],
            'systems': [row('slower', 9), row('ours', 1, True), row('external', 3)],
            'script': {'version': 'test', 'sha256': '0' * 64}, 'history': []}


class OpenLeaderboardTests(unittest.TestCase):
    def test_single_set_sorts_and_hides_average(self):
        data = example()
        board.prepare(data)
        self.assertEqual([x['id'] for x in board.SYS], ['ours', 'external', 'slower'])
        self.assertEqual({x['id']: x['ranks'].get('modern') for x in board.SYS},
                         {'ours': 1, 'external': 2, 'slower': 3})
        html = board.table('en')
        self.assertNotIn('data-k="avg"', html)
        self.assertNotIn('Average rank', html)
        self.assertIn('data-v="1" data-trained="no" data-eligible="true"', html)
        self.assertIn('Measured by HeOCR (our own system)', html)
        self.assertEqual(board.BEST['modern'], 1)

    def test_surya_restricted_weights_are_disclosed_in_both_languages(self):
        data = example()
        surya = data["systems"][2]
        surya.update(id="surya-2-5", name="surya", version="2.5", run_by="heocr")
        board.prepare(data)
        for lang in ("en", "he"):
            with self.subTest(lang=lang):
                html = board.table(lang)
                start = html.index('<tbody class="lb-entry" role="rowgroup" data-type="restricted"')
                row = html[start:html.index("</tbody>", start)]
                self.assertIn('data-v="3"', row)
                self.assertIn('Modified AI Pubs Open RAIL-M', row)
                self.assertIn('/bb8e8dc4ee1dd3609bf31b3f738d70589ffb7ec2/LICENSE', row)
                self.assertNotIn('reader-access-open', row)
        self.assertEqual(surya["type"], "open")

    def test_only_the_newest_own_row_is_shown(self):
        data = example()
        older = dict(data['systems'][1], id='ours-old', version='0.9.10')
        newer = dict(data['systems'][1], id='ours-new', version='0.10.1')
        custom = dict(newer, id='ours-custom', version='0.11.0', settings='custom model')
        unmeasured = dict(newer, id='ours-empty', version='0.12.0', scores={})
        prerelease = dict(newer, id='ours-rc', version='0.13.0-rc1')
        data['systems'] = [data['systems'][0], older, newer, custom, unmeasured, prerelease, data['systems'][2]]
        board.prepare(data)
        self.assertEqual([x['id'] for x in board.SYS], ['ours-new', 'external', 'slower'])

    def test_trained_score_stays_visible_and_out_of_ranking(self):
        data = example()
        data['systems'][0]['trained']['modern'] = 'yes'
        data['systems'][0]['scores']['modern'] = 0
        data['systems'][2]['trained']['modern'] = 'unknown'
        board.prepare(data)
        self.assertEqual([x['id'] for x in board.SYS], ['ours', 'external', 'slower'])
        self.assertEqual([x['ranks'] for x in board.SYS], [{'modern': 1}, {'modern': 2}, {}])
        self.assertEqual(board.BEST['modern'], 1)
        html = board.table('en')
        self.assertIn('data-v="0" data-trained="yes" data-eligible="false"', html)
        self.assertIn('>trained</span>', html)
        self.assertNotIn('training unknown', html)                       # not shown (Shay, 2026-12-09)
        self.assertNotIn('Not known', html)

    def test_requires_training_declaration(self):
        for declaration in ('maybe', None):
            data = example()
            data['systems'][0]['trained']['modern'] = declaration
            with self.subTest(declaration=declaration), self.assertRaises(ValueError):
                board.prepare(data)

    def test_bilingual_preview_and_closed_publication(self):
        data = example()
        data.update(updated='2026-12-01', links={'sets': 'https://example.com/set',
                    'zenodo': 'https://example.com/archive', 'score': 'https://example.com/score'},
                    score_command='score --check submission.zip')
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'example.json'
            source.write_text(json.dumps(data), encoding='utf-8')
            with patch.object(sys, 'argv', ['builder', '--data', str(source)]), \
                    patch.object(board.shell, 'OPEN_LB_LIVE', False):
                with self.assertRaisesRegex(SystemExit, 'publication is closed'):
                    board.main()
            with patch.object(sys, 'argv', ['builder', '--data', str(source), '--preview', str(board.ROOT)]):
                with self.assertRaisesRegex(SystemExit, 'outside the site checkout'):
                    board.main()
            preview = Path(tmp) / 'preview'
            args = ['builder', '--data', str(source), '--preview', str(preview)]
            with patch.object(sys, 'argv', args):
                with self.assertRaisesRegex(SystemExit, '--sha256 is required'):
                    board.main()
            with patch.object(sys, 'argv', args + ['--sha256', '0' * 64]):
                with self.assertRaisesRegex(SystemExit, 'SHA-256 does not match'):
                    board.main()
            args += ['--sha256', hashlib.sha256(source.read_bytes()).hexdigest()]
            with patch.object(sys, 'argv', args):
                board.main()
            with patch.object(sys, 'argv', args + ['--check']):
                board.main()
            for lang in ('he', 'en'):
                with self.subTest(lang=lang):
                    guide = (preview / board.OUTPUT_SUBMIT[lang]).read_text(encoding='utf-8')
                    self.assertIn(f'{board.SUBMISSIONS}SUBMITTING.md', guide)
                    self.assertNotIn('heocr-0.4.6-example.zip', guide)

    def test_external_columns_gate_scores_and_rank_omni_by_failure_share(self):
        data = example()
        catalog = json.loads(board.CATALOG_PATH.read_text())
        key = "omniparse-heb"
        pin = catalog[key]
        data["sets"].append({"k": key, "id": pin["display_id"], "en": pin["en"], "he": pin["he"],
                             "release": pin["dataset_revision"], "metric": pin["metric"],
                             "script_type": pin["script_type"]})
        rows = [x for x in data["systems"] if not x["ours"]]
        for row, passed in zip(rows, (27, 24)):
            row["scores"][key] = 100 * (pin["tests"] - passed) / pin["tests"]
            row["trained"][key] = "unknown"
            proof_fields = ("dataset_revision", "manifest_sha256", "bench_commit", "scorer_version",
                            "headline_view", "carriers", "tests")
            row["provenance"] = {key: {**{field: pin[field] for field in proof_fields}, "passed": passed}}
        with patch.object(board, "CATALOG", catalog):
            self.assertIn("Pending approval", board.external_sets("en"))
            self.assertIn("כתב יד", board.external_sets("he"))
            with self.assertRaisesRegex(ValueError, "pending approval"):
                board.add_catalog(data)
            pin["approved"] = True
            board.prepare(board.add_catalog(data))
            self.assertEqual(board.BEST[key], 10)
            self.assertEqual(rows[0]["ranks"][key], 1)
            html = board.table("en")
            self.assertIn("Failure share", html)
            self.assertIn('data-v="10.0"', html)
            rows[0]["scores"][key] = 90
            with self.assertRaisesRegex(ValueError, "differs from its counts"):
                board.add_catalog(data)

    def test_primary_measurement_stays_on_one_ranked_row_in_both_languages(self):
        data = json.loads(board.DATA.read_bytes())
        catalog = json.loads(board.CATALOG_PATH.read_text())
        key = "p-mod-open-v0"
        with patch.object(board, "CATALOG", catalog):
            expected = max(
                (row for row in data["systems"] if row.get("ours") and key in row["scores"]),
                key=lambda row: tuple(map(int, row["version"].split("."))),
            )
            data["systems"].append({**expected, "id": "own-external-only", "version": "100.0.0", "scores": {}})
            board.prepare(board.add_catalog(data))
            own, = [row for row in board.SYS if row.get("ours")]
            self.assertEqual(own["id"], expected["id"])
            rank = own["ranks"][key]
            self.assertEqual(rank, 1 + sum(row["scores"].get(key, float("inf")) < own["scores"][key]
                                           for row in board.SYS if row["trained"].get(key) != "yes"))
            for lang, label in (
                ("en", "Measured by HeOCR (our own system)"),
                ("he", "נמדד בידי HeOCR (המערכת שלנו)"),
            ):
                markup = board.main_board(lang, "")
                row, = [row for row in markup.split('<tbody class="lb-entry"') if label in row]
                # The place column shows the average-rank position once two or more sets rank, else the set's own rank.
                shown = (1 + sum(r["avg"] is not None and r["avg"] < own["avg"] for r in board.SYS)
                         if board.multi_rank() and own["avg"] is not None else rank)
                self.assertIn(f'<span>{shown:g}</span>', row)
                self.assertIn(f'<span class="lb-ver">{expected["version"]}</span>', row)
                self.assertIn('data-eligible="true"', row)
                self.assertNotIn('class="lb-self"', row)
                self.assertIn("8/30 (26.67%)", row)  # published reference, in the same row's notes
                self.assertNotIn('id="published-heocr"', markup)

    def test_own_results_are_eligible_across_scored_columns(self):
        data = example()
        data["sets"].append({"k": "second", "en": "Second", "he": "שני", "id": "Second", "release": "test"})
        for row, score in zip(data["systems"], (2, 3, 1), strict=True):
            row["scores"]["second"] = score
            row["trained"]["second"] = "no"
        board.prepare(data)
        own, = [row for row in board.SYS if row.get("ours")]
        self.assertEqual(own["ranks"], {"modern": 1, "second": 3})
        self.assertEqual(own["avg"], 2)

    def test_other_published_figures_keep_their_source_and_scope(self):
        data = example()
        catalog = json.loads(board.CATALOG_PATH.read_text())
        with patch.object(board, "CATALOG", catalog):
            board.prepare(board.add_catalog(data))
            html = board.published_comparisons("en")
            dicta = html.split('id="published-readers-dictarashi-test"', 1)[1].split("</table>", 1)[0]
            self.assertIn("1.44% [1.11, 1.81]", dicta)
            self.assertIn("Measured by HeOCR", dicta)
            self.assertIn('href="benchmarks.html#external-dictarashi"', dicta)
            mixed = html.split('id="published-readers-rivok-v1-mixed-he"', 1)[1].split("</table>", 1)[0]
            self.assertIn("Rivok Paddle", mixed)
            self.assertIn("3.87%", mixed)
            self.assertIn("HeOCR scored outputs published by Rivok Labs.", html)
            omni = html.split('id="published-readers-omniparse-heb"', 1)[1].split("</table>", 1)[0]
            self.assertIn("Reported by authors", omni)
            self.assertIn("17/18", omni)
            self.assertIn("1/18 (5.56%)", omni)
            self.assertNotIn("/30", omni)
            self.assertIn("65 original carrier images", html)
            self.assertIn("56 pixel-matched carrier images", html)
            self.assertNotIn("Indra OCR", board.table("en"))

    def test_handwriting_catalog_shows_unmeasured_and_open_separately(self):
        data = example()
        catalog = json.loads(board.CATALOG_PATH.read_text())
        with patch.object(board, "CATALOG", catalog):
            board.prepare(board.add_catalog(data))
            for language, labels in (
                ("en", ("Handwritten", "Not measured yet", "Open")),
                ("he", ("כתב יד", "טרם נמדד", "פתוח")),
            ):
                catalog_html = board.external_sets(language)
                for key in ("churro-ds-heb", "metatr"):
                    row = catalog_html.split(catalog[key]["dataset"], 1)[1].split("</tr>", 1)[0]
                    for label in labels:
                        self.assertIn(label, row)
                self.assertIn('data-k="metatr"', board.table(language))

    def test_metatr_column_says_hosted_readers_were_not_run(self):
        data = example()
        catalog = json.loads(board.CATALOG_PATH.read_text())
        data["systems"].append({**data["systems"][2], "id": "hosted", "name": "hosted", "run": "cloud", "type": "paid"})
        with patch.object(board, "CATALOG", catalog):
            board.prepare(board.add_catalog(data))
            for language in ("en", "he"):
                table = board.table(language)
                self.assertIn(board.EXTERNAL[language]["local_only"], table)
                hosted = table.split('dir="ltr">hosted ', 1)[1].split("</tr>", 1)[0]
                local = table.split('dir="ltr">external ', 1)[1].split("</tr>", 1)[0]
                self.assertIn(board.EXTERNAL[language]["local_only_cell"], hosted)
                self.assertNotIn(board.EXTERNAL[language]["local_only_cell"], local)

    def test_a_cell_note_shows_in_the_row_details(self):
        data = example()
        row = data["systems"][2]
        key = next(k for k in row["scores"] if row["scores"][k] is not None)
        row.setdefault("provenance", {}).setdefault(key, {})["note"] = {"en": "On 2 of 9 lines the reader returned markup.", "he": "ב־2 מתוך 9 שורות הוחזר סימון."}
        board.prepare(data)
        for language, text in (("en", "On 2 of 9 lines the reader returned markup."), ("he", "ב־2 מתוך 9 שורות הוחזר סימון.")):
            table = board.table(language)
            self.assertIn(board.T[language]["n_cell_notes"], table)
            self.assertIn(text, table)

    def test_submit_only_builds_two_guides_without_results_or_a_live_board(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = ['builder', '--submit-only', '--data', str(root / 'absent.json')]
            with patch.object(board, 'ROOT', root), patch.object(board.shell, 'OPEN_LB_LIVE', False):
                with patch.object(sys, 'argv', args):
                    board.main()
                with patch.object(sys, 'argv', [*args, '--check']):
                    board.main()
            self.assertEqual({p.relative_to(root).as_posix() for p in root.rglob('*.html')},
                             set(board.OUTPUT_SUBMIT.values()))
            for lang, direction in (('he', 'rtl'), ('en', 'ltr')):
                with self.subTest(lang=lang):
                    guide = (root / board.OUTPUT_SUBMIT[lang]).read_text(encoding='utf-8')
                    self.assertIn(f'<html lang="{lang}" dir="{direction}">', guide)
                    self.assertIn(f'{board.SUBMISSIONS}SUBMITTING.md', guide)
                    self.assertIn('python -m openlb.public_results score', guide)
                    self.assertIn('python -m openlb.public_results check', guide)
                    self.assertIn(board.SUBMIT[lang]['held'], guide)
                    self.assertNotIn('href="open-leaderboard.html"', guide)
                    self.assertNotIn('class="lb-table"', guide)

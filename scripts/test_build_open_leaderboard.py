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
        return {'id': name, 'name': name, 'version': '1', 'scores': {'modern': score},
                'trained': {'modern': 'no'}, 'type': 'open', 'run': 'local',
                'ours': ours, 'verified': None, 'settings': 'run', 'by': 'team',
                'params': None, 'date': '2026-12-01'}
    return {'sets': [{'k': 'modern', 'id': 'P-mod-open v0.1', 'en': 'Modern', 'he': 'מודרני', 'release': 'test'}],
            'systems': [row('slower', 9), row('ours', 1, True), row('external', 3)],
            'script': {'version': 'test', 'sha256': '0' * 64}, 'history': []}


class OpenLeaderboardTests(unittest.TestCase):
    def test_single_set_sorts_and_hides_average(self):
        data = example()
        board.prepare(data)
        self.assertEqual([x['id'] for x in board.SYS], ['ours', 'external', 'slower'])
        html = board.table('en')
        self.assertNotIn('data-k="avg"', html)
        self.assertNotIn('Average rank', html)
        self.assertIn('data-eligible="false"', html)
        self.assertEqual(board.BEST['modern'], 3)

    def test_trained_score_stays_visible_and_out_of_ranking(self):
        data = example()
        data['systems'][0]['trained']['modern'] = 'yes'
        data['systems'][0]['scores']['modern'] = 0
        data['systems'][2]['trained']['modern'] = 'unknown'
        board.prepare(data)
        self.assertEqual([x['id'] for x in board.SYS], ['ours', 'external', 'slower'])
        self.assertEqual(board.SYS[1]['ranks'], {'modern': 2})
        self.assertEqual(board.SYS[2]['ranks'], {})
        self.assertEqual(board.BEST['modern'], 3)
        html = board.table('en')
        self.assertIn('data-v="0" data-trained="yes" data-eligible="false"', html)
        self.assertIn('>trained</span>', html)
        self.assertIn('>training unknown</span>', html)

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
            with patch.object(sys, 'argv', ['builder', '--data', str(source)]):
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
            with patch.object(sys, 'argv', args + ['--check']), patch.object(board.shell, 'OPEN_LB_LIVE', True):
                board.main()
            for lang in ('he', 'en'):
                with self.subTest(lang=lang):
                    guide = (preview / board.OUTPUT_SUBMIT[lang]).read_text(encoding='utf-8')
                    self.assertIn(f'{board.shell.prefix(lang)}{board.EXAMPLE}heocr-0.4.6-example.zip', guide)
                    self.assertIn(f'{board.shell.prefix(lang)}{board.EXAMPLE}manifest.json', guide)

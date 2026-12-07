import copy
import unittest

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

    def test_requires_training_attestation(self):
        for declaration in ('yes', 'unknown', None):
            data = copy.deepcopy(example())
            data['systems'][0]['trained']['modern'] = declaration
            with self.subTest(declaration=declaration), self.assertRaises(ValueError):
                board.prepare(data)

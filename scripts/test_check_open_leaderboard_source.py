import json
import unittest

import check_open_leaderboard_source as c


def pair():
    published = {"systems": [{"id": "a", "scores": {"s": 1.0}}], "sets": [{"k": "s"}], "schema": 1}
    raw = json.dumps(published).encode()
    local = dict(published, links={}, history=[],
                 source={"dataset": "d", "revision": "r", "results_sha256": c.hashlib.sha256(raw).hexdigest()})
    return local, raw


class SourceCheckTests(unittest.TestCase):
    def test_equal_data_passes(self):
        local, raw = pair()
        self.assertEqual(c.check(local, raw), [])

    def test_changed_row_fails(self):
        local, raw = pair()
        local["systems"] = [{"id": "a", "scores": {"s": 0.5}}]
        self.assertTrue(any("'systems'" in p for p in c.check(local, raw)))

    def test_wrong_hash_fails(self):
        local, raw = pair()
        local["source"]["results_sha256"] = "0" * 64
        self.assertTrue(any("source says" in p for p in c.check(local, raw)))

    def test_missing_or_extra_key_fails(self):
        local, raw = pair()
        del local["sets"]
        self.assertTrue(any("keys differ" in p for p in c.check(local, raw)))


if __name__ == "__main__":
    unittest.main()

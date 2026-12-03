import re
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main_sets as m  # noqa: E402

FAMILIES = ["google", "rivok", "tesseract", "claude", "gemini", "openai"]


def row(id, family=None, rank=None, **extra):
    return {"id": id, "family": family, "rank": None if rank is None else Fraction(rank), **extra}


class FamilyChoiceTest(unittest.TestCase):
    def test_the_better_row_of_each_family_and_our_row_are_shown(self):
        rows = [row("ours", rank=9, ours=True), row("full", "rivok", 2), row("lite", "rivok", 3), row("kraken", rank=1)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES), {"ours", "full"})

    def test_a_tie_shows_both(self):
        rows = [row("vision", "google", 2), row("docai", "google", 2), row("drive", "google", 3)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES), {"vision", "docai"})

    def test_a_family_with_nothing_measured_has_no_row(self):
        rows = [row("ours", ours=True, rank=1), row("claude", "claude", None)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES), {"ours"})

    def test_a_partial_row_is_never_the_choice_even_when_it_is_the_best(self):
        rows = [row("part", "rivok", 1, partial=True), row("full", "rivok", 5)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES), {"full"})
        self.assertEqual(m.shown_by_default([row("part", "rivok", 1, partial=True)], FAMILIES), set())

    def test_higher_is_better_where_the_measure_says_so(self):
        rows = [row("a", "rivok", 60), row("b", "rivok", 70)]
        self.assertEqual(m.shown_by_default(rows, FAMILIES, higher=True), {"b"})

    def test_rows_are_in_the_order_of_the_result_paid_or_not(self):
        rows = [row("mine", rank=5, ours=True), row("paid", "claude", 1, paid=True), row("none", "google")]
        self.assertEqual([r["id"] for r in m.ordered(rows)], ["paid", "mine", "none"])
        self.assertEqual([r["id"] for r in m.ordered(rows, higher=True)], ["mine", "paid", "none"])

    def test_an_unlisted_reader_fails_the_build(self):
        with self.assertRaises(m.SetError):
            m.family_of(m.load_config(), "somebody-new")

if __name__ == "__main__":
    unittest.main()

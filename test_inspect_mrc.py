import unittest
from pathlib import Path
from inspect_mrc import classify, inspect


class TestInspection(unittest.TestCase):
    def test_dev(self):
        path = Path(__file__).parent / "drcd" / "DRCD_dev.json"
        row = inspect(path, "drcd", "dev", path.name)
        self.assertTrue(row["extractive_ready"])
        self.assertEqual((row["questions"], row["matched"]), (3524, 7048))

    def test_offsets(self):
        for start, text, expected in [
            (1, "乙", "matched"), (True, "乙", "invalid"),
            (2, "乙", "mismatched"), (3, "", "invalid"), (-2, "乙", "invalid"),
            (-1, "YES", "yes_no"), (-1, "", "no_span"), (-1, "乙", "unlocated"),
        ]:
            with self.subTest(start=start, text=text):
                ans = {"text": text, "answer_start": start}
                self.assertEqual(classify("😀乙", ans, "cail"), expected)
        self.assertEqual(classify("字", {"answer_start": -1, "text": "NO"}, "cmrc2018"), "unlocated")

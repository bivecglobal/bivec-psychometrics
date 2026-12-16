import csv
import tempfile
import unittest
from pathlib import Path

from bivec_psychometrics import score_bf_es, score_bf_es_csv


class TestBfEs(unittest.TestCase):
    def test_midpoint_all_3_inversions_and_straightlining(self):
        # All 3s -> every reversed item is 6 - 3 = 3 -> every facet = 12, every domain = 72
        res = score_bf_es([3] * 120, baremo="general")
        for code in ("N", "E", "O", "A", "C"):
            self.assertEqual(res["domains"][code]["raw_score"], 72)
            self.assertAlmostEqual(res["domains"][code]["pomp"], 50.0, places=2)
        self.assertEqual(res["validity"]["longstring"], 120)
        self.assertEqual(res["validity"]["irv"], 0.0)
        self.assertEqual(res["validity"]["status"], "Revisar")

    def test_valid_varied_protocol_and_inversions(self):
        # Pattern 1,2,3,4,5 repeated -> varied responses, LongString=1, IRV ~ 1.42
        vec = [(i % 5) + 1 for i in range(120)]
        res = score_bf_es(vec, baremo="mujeres")
        self.assertEqual(res["validity"]["omissions"], 0)
        self.assertEqual(res["validity"]["longstring"], 1)
        self.assertEqual(res["validity"]["status"], "Conforme")
        self.assertEqual(len(res["facets"]), 30)
        # Item 1 is positive (val=1), Item 9 is negative (val=4 -> 6-4=2)
        self.assertIsNotNone(res["domains"]["N"]["t_score"])

    def test_proration_with_one_missing_item(self):
        vec = [4] * 120
        vec[0] = None  # N1_Ansiedad items (1,31,61,91): 3 valid of 4 -> prorated = 16
        res = score_bf_es(vec, baremo="varones")
        self.assertEqual(res["facets"]["N1_Ansiedad"], 16)
        self.assertEqual(res["validity"]["omissions"], 1)

    def test_csv_batch_bf_es(self):
        with tempfile.TemporaryDirectory() as td:
            inp = Path(td) / "bf_in.csv"
            out = Path(td) / "bf_out.csv"
            cols = ["ID"] + [f"i{i}" for i in range(1, 121)]
            with inp.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(cols)
                w.writerow(["S01"] + [((i % 5) + 1) for i in range(120)])
            n = score_bf_es_csv(str(inp), str(out), baremo="general")
            self.assertEqual(n, 1)
            with out.open("r", encoding="utf-8") as fout:
                rows = list(csv.DictReader(fout))
            self.assertEqual(rows[0]["ID"], "S01")
            self.assertEqual(rows[0]["Validez_Protocolo"], "Conforme")


if __name__ == "__main__":
    unittest.main()

import csv
import importlib.resources as res
import json
import tempfile
import unittest
from pathlib import Path

from bivec_psychometrics import (
    build_fhir_observation_bundle,
    calc_longitudinal_change,
    list_strata,
    lookup_norm,
    score_phq_gad,
    score_phq_gad_csv,
)


class TestPhqGadGolden(unittest.TestCase):
    def test_28_golden_vectors_exact_parity(self):
        gv_path = res.files("bivec_psychometrics.data").joinpath("golden_vectors_25.json")
        gv = json.loads(gv_path.read_text(encoding="utf-8"))
        vectors = gv["vectors"]
        self.assertGreaterEqual(len(vectors), 28)
        for v in vectors:
            inp = v["input"]
            exp = v["expected"]
            got = score_phq_gad(
                phq=inp.get("phq"),
                gad=inp.get("gad"),
                total_sec=inp.get("total_sec", 90.0),
                median_rt_ms=inp.get("median_rt_ms", 2500.0),
                pct_fast=inp.get("pct_fast", 0.0),
                phq_t1=inp.get("phq_t1"),
                days_between=inp.get("days_between", 28),
            )
            self.assertEqual(got, exp, msg=f"Golden Vector mismatch: {v['id']}")

    def test_item9_crisis_lines_never_suppressed(self):
        # Fast careless response + Item 9 = 1 -> Bit 1 + Bit 16 both present, crisis protocol returned
        res_out = score_phq_gad(
            phq=[0, 0, 0, 0, 0, 0, 0, 0, 1],
            total_sec=5.0,
            include_crisis_lines=True,
        )
        self.assertTrue(res_out["item9_alert"])
        self.assertTrue(res_out["validity_bitmask"] & 16)
        self.assertTrue(res_out["validity_bitmask"] & 1)
        self.assertIn("crisis_protocol", res_out)
        countries = res_out["crisis_protocol"]["countries"]
        self.assertEqual(len([c for c in countries if c["iso"] != "INT"]), 22)

    def test_norms_lookup_and_strata(self):
        strata = list_strata()
        self.assertIn("phq9", strata)
        self.assertIn("gad7", strata)
        n = lookup_norm("phq9", 12, "CALI_UNIV_selfreport")
        self.assertAlmostEqual(n["promis_t_prosetta"], 62.3, places=1)
        self.assertGreater(n["percentile_midrank"], 50.0)

    def test_longitudinal_rci_gad7(self):
        chg = calc_longitudinal_change(15, 7, scale="gad7", days_between=28)
        self.assertTrue(chg["mcid_20pct_met"])
        self.assertTrue(chg["response_50pct_met"])
        self.assertTrue(chg["remission_lt10_met"])
        self.assertTrue(chg["irt_rci95_improved"])
        self.assertFalse(chg["shrout_initial_elevation_warning"])

    def test_fhir_bundle_generation(self):
        scored = score_phq_gad(phq=[2, 2, 1, 1, 1, 1, 1, 0, 1], gad=[2, 2, 1, 1, 1, 1, 0])
        bundle = build_fhir_observation_bundle(scored)
        self.assertEqual(bundle["resourceType"], "Bundle")
        types = [e["resource"]["resourceType"] for e in bundle["entry"]]
        self.assertIn("Observation", types)
        self.assertIn("DetectedIssue", types)

    def test_csv_batch_scorer(self):
        with tempfile.TemporaryDirectory() as td:
            inp = Path(td) / "in.csv"
            out = Path(td) / "out.csv"
            cols = ["ID"] + [f"PHQ{i}" for i in range(1, 10)] + [f"GAD{i}" for i in range(1, 8)]
            with inp.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(cols)
                w.writerow(["P01"] + [1] * 9 + [2] * 7)
            n = score_phq_gad_csv(str(inp), str(out))
            self.assertEqual(n, 1)
            with out.open("r", encoding="utf-8") as fout:
                rows = list(csv.DictReader(fout))
            self.assertEqual(rows[0]["PHQ9_Total"], "9")
            self.assertEqual(rows[0]["GAD7_Total"], "14")
            self.assertEqual(rows[0]["Item9_Alerta"], "1")


if __name__ == "__main__":
    unittest.main()

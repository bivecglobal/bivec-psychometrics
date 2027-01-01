import json
import math
import tempfile
import unittest
from pathlib import Path

from bivec_psychometrics import (
    analyze_psychometric_network,
    analyze_support_network_health,
    calc_longitudinal_change,
    gini_coefficient,
    lookup_norm,
    route_crisis_by_country,
    score_bf_es,
    score_cbi19,
    score_phq_gad,
    score_phq_gad_csv,
)
from bivec_psychometrics.bf_es import _calc_longstring, _parse_item
from bivec_psychometrics.mcp_server import handle_message


class TestChaosHardeningV124(unittest.TestCase):
    def test_network_extreme_scale_no_sign_flip_or_nan(self):
        # 1e160 scale previously overflowed sum(x*x) to inf and flipped signs / leaked NaN
        base = [
            [1.0, 2.0, 5.0],
            [2.0, 3.9, 4.1],
            [3.0, 6.2, 3.0],
            [4.0, 8.1, 2.1],
            [5.0, 9.8, 0.9],
            [6.0, 12.1, -0.1],
            [7.0, 14.0, -1.2],
            [8.0, 15.9, -2.0],
            [9.0, 18.2, -3.1],
            [10.0, 20.0, -4.0],
            [11.0, 22.1, -5.0],
            [12.0, 23.9, -6.1],
        ]
        scaled = [[v * 1e160 for v in row] for row in base]
        res = analyze_psychometric_network(
            rows=scaled,
            labels=["A", "B", "C"],
            corr_method="pearson",
            estimator="ebic_glasso",
        )
        # Ensure strict JSON serialization (no NaN/Infinity)
        serialized = json.dumps(res, allow_nan=False)
        self.assertIn("edges", serialized)
        from bivec_psychometrics.network_psychometrics import _pearson_corr_matrix
        cols = [[row[j] for row in scaled] for j in range(3)]
        S = _pearson_corr_matrix(cols)
        self.assertGreater(S[0][1], 0.95)
        self.assertLess(S[0][2], -0.95)

    def test_network_parameter_validation(self):
        rows = [[1, 2, 3]] * 12
        with self.assertRaises(ValueError):
            analyze_psychometric_network(rows, ["A", "B", "C"], gamma=float("nan"))
        with self.assertRaises(ValueError):
            analyze_psychometric_network(rows, ["A", "B", "C"], gamma=1.5)
        with self.assertRaises(ValueError):
            analyze_psychometric_network(rows, ["A", "B", "C"], n_lambda=0)
        with self.assertRaises(ValueError):
            analyze_psychometric_network(rows, ["A", "B", "C"], min_lambda_ratio=0.0)
        with self.assertRaises(ValueError):
            analyze_psychometric_network(rows, ["A", "B", "C"], edge_threshold=-0.1)

    def test_cbi19_rejects_mixed_or_0_to_4_scale(self):
        # Mixing 0 with 1..4 previously corrupted scores silently
        with self.assertRaises(ValueError):
            score_cbi19([0, 1, 2, 3, 4] * 3 + [0, 1, 2, 3])
        with self.assertRaises(ValueError):
            score_cbi19([25, 50, 3, 4, 5] + [50] * 14)

    def test_bf_es_longstring_resets_on_none_and_rejects_fractional_floats(self):
        self.assertEqual(_calc_longstring([3.0, 3.0, None, 3.0, 3.0]), 2)
        self.assertIsNone(_parse_item(2.5))
        self.assertEqual(_parse_item(3.0), 3.0)
        self.assertIsNone(_parse_item(float("inf")))

    def test_phq_gad_empty_not_flagged_straightlining_and_csv_na_safe(self):
        empty = score_phq_gad(phq=None, gad=None)
        self.assertEqual(empty["validity_bitmask"], 0)
        with self.assertRaises(ValueError):
            calc_longitudinal_change(True, 5, "phq9")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            calc_longitudinal_change(5.5, 2, "phq9")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            lookup_norm("phq9", True)  # type: ignore[arg-type]

        with tempfile.TemporaryDirectory() as td:
            inp = Path(td) / "in.csv"
            outp = Path(td) / "out.csv"
            inp.write_text(
                "PHQ1,PHQ2,PHQ3,PHQ4,PHQ5,PHQ6,PHQ7,PHQ8,PHQ9\n"
                "1,2,NA,1,0,1,1,0,0\n"
                "1.5,2,0,1,0,1,1,0,0\n",
                encoding="utf-8",
            )
            n_rows = score_phq_gad_csv(str(inp), str(outp))
            self.assertEqual(n_rows, 2)
            out_txt = outp.read_text(encoding="utf-8")
            self.assertIn("PHQ9_Total", out_txt)

    def test_network_safety_and_mcp_hardening(self):
        self.assertEqual(gini_coefficient([1, float("nan"), float("inf"), 3]), gini_coefficient([1, 3]))
        r = route_crisis_by_country(123)  # type: ignore[arg-type]
        self.assertTrue(r["is_fallback"])
        with self.assertRaises(ValueError):
            analyze_support_network_health([{"author_hash": "a", "channel_type": "chat", "hour_local": True}])

        # MCP unhashable protocolVersion and explicit JSON null optional args
        init = handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": ["bad"]}})
        self.assertIsNotNone(init)
        self.assertIn("result", init)
        call = handle_message({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "score_phq_gad",
                "arguments": {"phq": [1, 1, 0, 0, 0, 0, 0, 0, 0], "days_between": None},
            },
        })
        self.assertFalse(call["result"]["isError"])


if __name__ == "__main__":
    unittest.main()

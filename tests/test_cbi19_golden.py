import unittest

from bivec_psychometrics import (
    __version__,
    route_crisis_by_country,
    score_cbi19,
    score_phq9,
    score_phq_gad,
)
from bivec_psychometrics.mcp_server import SUPPORTED_PROTOCOLS, handle_message


class TestCbi19AndV123Parity(unittest.TestCase):
    def test_cbi19_wb7_reverse_only_not_wb4(self):
        # All 1 (=0) except wb4 (idx 9)=5 (=100) and wb7 (idx 12)=5 (reversed -> 0)
        resp = [1] * 19
        resp[9] = 5   # wb4 direct -> 100
        resp[12] = 5  # wb7 reverse -> 0
        out = score_cbi19(resp)
        self.assertEqual(out["scores"]["PB"], 0.0)
        # WB values: [0,0,0,100,0,0,0] -> 100/7 = 14.2857 -> 14.3
        self.assertEqual(out["scores"]["WB"], 14.3)
        self.assertEqual(out["scores"]["CB"], 0.0)

        # Invert: all 1 (=0) with wb7 (idx 12)=1 (reversed -> 100) and wb4 (idx 9)=1 (direct -> 0)
        resp2 = [1] * 19
        out2 = score_cbi19(resp2)
        # WB values: [0,0,0,0,0,0,100] -> 100/7 = 14.3
        self.assertEqual(out2["scores"]["WB"], 14.3)

    def test_cbi19_max_and_min_burnout_profiles(self):
        # Maximum burnout: all direct items = 5 (100), wb7 = 1 (reversed -> 100)
        high = [5] * 19
        high[12] = 1
        out_hi = score_cbi19(high)
        self.assertEqual(out_hi["scores"], {"PB": 100.0, "WB": 100.0, "CB": 100.0})
        self.assertTrue(out_hi["safety_alert_pb75"])

        # Zero burnout: all direct items = 1 (0), wb7 = 5 (reversed -> 0)
        low = [1] * 19
        low[12] = 5
        out_lo = score_cbi19(low)
        self.assertEqual(out_lo["scores"], {"PB": 0.0, "WB": 0.0, "CB": 0.0})
        self.assertFalse(out_lo["safety_alert_pb75"])

    def test_cbi19_direct_0_100_and_13_item_mode(self):
        # Direct 0/25/50/75/100 coding with 13 items (no Client Burnout)
        resp13 = [75, 75, 75, 75, 75, 75, 50, 50, 50, 100, 50, 50, 0]
        # wb7=0 reversed -> 100; WB=[50,50,50,100,50,50,100] -> 450/7 = 64.2857 -> 64.3
        out = score_cbi19(resp13, include_client=True)
        self.assertEqual(out["scores"]["PB"], 75.0)
        self.assertEqual(out["scores"]["WB"], 64.3)
        self.assertIsNone(out["scores"]["CB"])
        self.assertTrue(out["safety_alert_pb75"])

    def test_cbi19_round_half_up_and_missing_thresholds(self):
        # 5 valid PB items summing to 125 -> 25.0; 4 valid PB: [25, 0, 0, 0] -> 6.25 -> 6.3 (ROUND_HALF_UP!)
        # Note Python round(6.25, 1) gives 6.2 (banker's rounding); CBI19 spec requires ROUND_HALF_UP -> 6.3!
        resp = [25, 0, 0, 0, None, None, 50, 50, 50, 50, None, None, None, 0, 0, None, None, None, None]
        out = score_cbi19(resp)
        self.assertEqual(out["scores"]["PB"], 6.3)
        self.assertEqual(out["scores"]["WB"], 50.0)
        self.assertIsNone(out["scores"]["CB"])  # < 3 valid CB items

    def test_cbi19_rejects_bool_and_invalid_values(self):
        with self.assertRaises(ValueError):
            score_cbi19([True] + [1] * 18)
        with self.assertRaises(ValueError):
            score_cbi19([99] + [1] * 18)

    def test_score_phq9_wrapper_matches_score_phq_gad(self):
        vec = [2, 2, 1, 1, 1, 1, 1, 0, 1]
        self.assertEqual(score_phq9(vec), score_phq_gad(phq=vec))

    def test_mcp_protocol_negotiation_and_invalid_frame_guards(self):
        r_future = handle_message({
            "jsonrpc": "2.0",
            "id": 101,
            "method": "initialize",
            "params": {"protocolVersion": "2028-01-01"},
        })
        self.assertEqual(r_future["result"]["protocolVersion"], max(SUPPORTED_PROTOCOLS))

        r_bad_root = handle_message([1, 2, 3])
        self.assertEqual(r_bad_root["error"]["code"], -32600)

        r_bad_params = handle_message({"jsonrpc": "2.0", "id": 102, "method": "ping", "params": "invalid"})
        self.assertEqual(r_bad_params["error"]["code"], -32602)

    def test_crisis_lines_22_jurisdictions_incl_gq_and_ar_135(self):
        gq = route_crisis_by_country("GQ")
        self.assertEqual(gq["matched_iso"], "GQ")
        self.assertFalse(gq["is_fallback"])
        self.assertEqual(gq["total_jurisdictions_supported"], 22)

        ar = route_crisis_by_country("AR")
        self.assertIn("0800-999-0091", ar["helpline"])
        self.assertIn("135", ar["helpline"])

        do_r = route_crisis_by_country("DO")
        self.assertIn("811", do_r["helpline"])
        self.assertEqual(__version__, "1.2.5")


if __name__ == "__main__":
    unittest.main()

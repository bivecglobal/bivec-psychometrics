import unittest

from bivec_psychometrics import (
    __version__,
    analyze_support_network_health,
    get_bivec_psy_standard,
    get_crisis_lines,
    gini_coefficient,
    route_crisis_by_country,
)


class TestNetworkAndStandard(unittest.TestCase):
    def test_version_and_22_crisis_jurisdictions(self):
        self.assertEqual(__version__, "1.2.5")
        cl = get_crisis_lines()
        isos = [c["iso"] for c in cl["countries"]]
        self.assertEqual(len([x for x in isos if x != "INT"]), 22)
        self.assertEqual(len(isos), 23)
        for required in ("AR", "BO", "CL", "CO", "EC", "ES", "GQ", "MX", "PE", "PY", "VE", "US", "INT"):
            self.assertIn(required, isos)

    def test_crisis_geo_routing_never_leaks_us_988_to_latam(self):
        bo = route_crisis_by_country("BO")
        self.assertEqual(bo["matched_iso"], "BO")
        self.assertFalse(bo["is_fallback"])
        self.assertIn("800 11 3040", bo["helpline"])
        self.assertTrue(bo["us_988_forbidden_for_country"])
        self.assertNotIn("988", bo["helpline"])
        self.assertEqual(bo["lines"][0]["hours"]["type"], "limited")
        self.assertEqual(bo["lines"][0]["status"], "verificada")
        self.assertTrue(bo["lines"][0]["source_url"].startswith("https://"))

        ec = route_crisis_by_country("Ecuador")
        self.assertEqual(ec["matched_iso"], "EC")
        self.assertIn("171", ec["helpline"])
        self.assertEqual(ec["lines"][0]["status"], "conflicto")

        gq = route_crisis_by_country("GQ")
        self.assertEqual(gq["matched_iso"], "GQ")
        self.assertEqual(gq["lines"], [])
        self.assertEqual(gq["emergency"]["tel"], "112")

        mx = route_crisis_by_country("México")
        self.assertEqual(mx["matched_iso"], "MX")
        self.assertIn("800 911 2000", mx["helpline"])

        omitted = route_crisis_by_country(None)
        self.assertEqual(omitted["matched_iso"], "INT")
        self.assertTrue(omitted["is_fallback"])
        self.assertTrue(omitted["us_988_forbidden_for_country"])
        self.assertNotIn("988", omitted["helpline"])

        unknown = route_crisis_by_country("ZZ")
        self.assertEqual(unknown["matched_iso"], "INT")
        self.assertTrue(unknown["is_fallback"])
        self.assertIn("findahelpline.com", unknown["helpline"])
        vs = unknown["validation_summary"]
        self.assertEqual(vs["national_jurisdictions"], 22)
        self.assertEqual(vs["verified_24_7"], 12)
        self.assertEqual(vs["limited_hours"], 4)
        self.assertEqual(vs["source_conflict"], 3)
        self.assertEqual(vs["pending"], 1)
        self.assertEqual(vs["emergency_only"], 2)
        self.assertTrue(vs["commercial_clean"])
        self.assertFalse(vs["volunteer_cc_by_nc_mixed"])

    def test_gini_edge_cases_and_concentration(self):
        self.assertEqual(gini_coefficient([]), 0.0)
        self.assertEqual(gini_coefficient([10, 10, 10, 10]), 0.0)
        high = gini_coefficient([0, 0, 0, 0, 0, 0, 0, 0, 0, 100])
        self.assertGreaterEqual(high, 0.85)

    def test_analyze_support_network_health_flags(self):
        events = []
        # 100 chat messages across 50 users
        for i in range(100):
            events.append({"author_hash": f"u_{i % 50}", "hour_local": (i * 3) % 24, "channel_type": "chat", "word_count": 12})
        # 20 crisis openings: 10 in madrugada (<=10 words, 6 orphaned), 10 daytime (100 words, answered by 1 hub)
        for t in range(10):
            events.append({"author_hash": f"s_{t}", "hour_local": 3, "channel_type": "crisis_open", "word_count": 9, "thread_id": f"mad_{t}"})
            if t < 4:
                events.append({"author_hash": "hub_1", "hour_local": 9, "channel_type": "crisis_reply", "word_count": 40, "thread_id": f"mad_{t}"})
        for t in range(10):
            events.append({"author_hash": f"d_{t}", "hour_local": 14, "channel_type": "crisis_open", "word_count": 95, "thread_id": f"day_{t}"})
            for r in range(3):
                events.append({"author_hash": "hub_1" if r < 2 else f"peer_{t}", "hour_local": 15, "channel_type": "crisis_reply", "word_count": 45, "thread_id": f"day_{t}"})

        out = analyze_support_network_health(events)
        self.assertTrue(out["zero_text_zero_pii"])
        self.assertEqual(out["validation_status"], "heuristic_unvalidated")
        self.assertIsNone(out["empirical_reference"])
        self.assertEqual(out["counts"]["orphan_threads"], 6)
        self.assertAlmostEqual(out["metrics"]["orphan_rate"], 0.30, places=4)
        self.assertAlmostEqual(out["metrics"]["short_opening_share"], 0.50, places=4)
        self.assertEqual(out["metrics"]["madrugada_supply_demand_ratio"], 0.0)
        flag_names = {f["flag"] for f in out["risk_flags"]}
        self.assertIn("NOCTURNAL_ORPHAN_GAP", flag_names)
        self.assertIn("HIGH_ORPHAN_ABANDONMENT_RISK", flag_names)
        self.assertIn("TELEGRAPH_SHORT_MESSAGE_BLINDSPOT", flag_names)
        self.assertIn("DISTRESS_SEDIMENTATION_ALERT", flag_names)

    def test_bivec_psy_standard_schema(self):
        std = get_bivec_psy_standard()
        self.assertEqual(std["standard_id"], "BIVEC-PSY")
        self.assertEqual(len(std["risks"]), 8)
        codes = [r["code"] for r in std["risks"]]
        self.assertEqual(codes, [f"BIVEC-0{i}" for i in range(1, 9)])


if __name__ == "__main__":
    unittest.main()

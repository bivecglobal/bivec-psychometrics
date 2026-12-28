import math
import random
import unittest

from bivec_psychometrics.network_psychometrics import (
    _invert_symmetric_pd,
    _precision_to_partial_corr,
    analyze_psychometric_network,
    graphical_lasso,
)


def _synth_bridge_dataset(n: int = 300, seed: int = 42):
    """
    Generate a clean 2-community symptom network where:
      - Community A (PHQ): A1, A2, A3_Insomnio (BRIDGE!)
      - Community B (CBI): B1_Agotamiento (BRIDGE!), B2, B3
      - Strong intra-community correlations + explicit strong A3 <-> B1 bridge
      - Node P_Autoestima has a protective NEGATIVE link to A1
    """
    rng = random.Random(seed)
    labels = ["PHQ_Animo", "PHQ_Anhedonia", "PHQ_Insomnio", "CBI_Agotamiento", "CBI_Frustracion", "CBI_Desgaste"]
    comms = ["PHQ9", "PHQ9", "PHQ9", "CBI19", "CBI19", "CBI19"]
    rows = []
    for _ in range(n):
        f_dep = rng.gauss(0, 1)
        f_burn = rng.gauss(0, 1)
        f_bridge = rng.gauss(0, 1)
        a1 = 0.85 * f_dep + rng.gauss(0, 0.45)
        a2 = 0.85 * f_dep + rng.gauss(0, 0.45)
        # Bridge node connects depression and burnout via shared f_bridge
        a3 = 0.65 * f_dep + 0.75 * f_bridge + rng.gauss(0, 0.35)
        b1 = 0.65 * f_burn + 0.75 * f_bridge + rng.gauss(0, 0.35)
        b2 = 0.85 * f_burn + rng.gauss(0, 0.45)
        b3 = 0.85 * f_burn + rng.gauss(0, 0.45)
        rows.append([round(x, 4) for x in (a1, a2, a3, b1, b2, b3)])
    return rows, labels, comms


class TestPsychometricNetworkEngine(unittest.TestCase):
    def test_glasso_converges_to_exact_inverse_as_rho_approaches_zero(self):
        S = [
            [1.0, 0.62, 0.35, 0.10],
            [0.62, 1.0, 0.58, 0.22],
            [0.35, 0.58, 1.0, 0.64],
            [0.10, 0.22, 0.64, 1.0],
        ]
        exact_theta = _invert_symmetric_pd(S)
        exact_p = _precision_to_partial_corr(exact_theta, zero_tol=0.0)

        gl_theta, _ = graphical_lasso(S, rho=1e-7, tol=1e-7, max_iter=150)
        gl_p = _precision_to_partial_corr(gl_theta, zero_tol=0.0)

        for i in range(4):
            for j in range(4):
                self.assertAlmostEqual(gl_p[i][j], exact_p[i][j], places=4)

    def test_detects_planted_bridge_symptoms_between_communities(self):
        rows, labels, comms = _synth_bridge_dataset(n=320, seed=7)
        res = analyze_psychometric_network(rows, labels, communities=comms, corr_method="pearson", gamma=0.5)

        self.assertEqual(res["summary"]["n_complete"], 320)
        self.assertEqual(res["summary"]["n_nodes"], 6)
        self.assertGreater(res["summary"]["n_edges"], 4)
        self.assertGreater(res["summary"]["mean_predictability_r2"], 0.4)

        top_bridges = [n["label"] for n in res["top_bridge_symptoms"][:2]]
        self.assertIn("PHQ_Insomnio", top_bridges)
        self.assertIn("CBI_Agotamiento", top_bridges)

        # Bridge edge between PHQ_Insomnio and CBI_Agotamiento must be strong & positive
        bridge_edge = next(
            (e for e in res["edges"] if {e["source_label"], e["target_label"]} == {"PHQ_Insomnio", "CBI_Agotamiento"}),
            None,
        )
        self.assertIsNotNone(bridge_edge)
        self.assertTrue(bridge_edge["is_bridge"])
        self.assertGreater(bridge_edge["weight"], 0.20)

    def test_negative_protective_edges_separate_strength_from_expected_influence(self):
        rng = random.Random(99)
        rows = []
        for _ in range(250):
            z = rng.gauss(0, 1)
            dep = 0.8 * z + rng.gauss(0, 0.4)
            anx = 0.8 * z + rng.gauss(0, 0.4)
            # Protective self-esteem inversely correlated with distress
            est = -0.8 * z + rng.gauss(0, 0.4)
            sat = -0.75 * z + rng.gauss(0, 0.45)
            rows.append([dep, anx, est, sat])

        res = analyze_psychometric_network(
            rows,
            ["PHQ_Dep", "GAD_Anx", "RSES_Estima", "BIEN_Satisf"],
            communities=["Malestar", "Malestar", "Protector", "Protector"],
            corr_method="spearman",
            gamma=0.25,
        )
        self.assertGreater(res["summary"]["negative_edges"], 0)
        dep_node = next(n for n in res["nodes"] if n["label"] == "PHQ_Dep")
        # Because dep has negative bridge edges to protective nodes, bridge_expected_influence < 0
        self.assertLess(dep_node["bridge_expected_influence"], 0.0)
        self.assertGreater(dep_node["bridge_strength"], abs(dep_node["expected_influence"]) * 0.1)

    def test_auto_detects_communities_from_prefixes_and_handles_missing_rows(self):
        rows, labels, _ = _synth_bridge_dataset(n=120, seed=13)
        rows_with_na = rows + [[1.0, None, 2.0, 3.0, 1.0, 2.0], [float("nan"), 1, 1, 1, 1, 1]]
        res = analyze_psychometric_network(rows_with_na, labels, communities=None, corr_method="spearman")
        self.assertEqual(res["summary"]["n_complete"], 120)
        self.assertEqual(res["summary"]["n_dropped_missing"], 2)
        comm_names = {c["community"] for c in res["communities"]}
        self.assertEqual(comm_names, {"PHQ", "CBI"})
        self.assertEqual(len(res["intervention_simulation"]), 6)


if __name__ == "__main__":
    unittest.main()

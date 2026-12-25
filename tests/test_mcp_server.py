import json
import subprocess
import sys
import unittest


class TestMcpStdioServer(unittest.TestCase):
    def _run_session(self, requests):
        proc = subprocess.Popen(
            [sys.executable, "-m", "bivec_psychometrics.mcp_server"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in requests) + "\n"
        out, err = proc.communicate(payload, timeout=15)
        self.assertEqual(proc.returncode, 0, msg=f"MCP stderr: {err}")
        return [json.loads(line) for line in out.strip().splitlines() if line.strip()]

    def test_full_mcp_handshake_all_7_tools_and_4_resources(self):
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1.0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "list_bivec_instruments", "arguments": {"include_planned": True}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "score_phq_gad", "arguments": {"phq": [2, 2, 1, 1, 1, 1, 1, 0, 1], "gad": [2, 2, 1, 1, 1, 1, 1], "stratum_phq": "CALI_UNIV_selfreport"}}},
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "calculate_phq_gad_rci", "arguments": {"scale": "phq9", "t1": 18, "t2": 8, "days_between": 28}}},
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "lookup_spanish_norms", "arguments": {"scale": "gad7", "raw_score": 10, "stratum_id": "NHIS_US_ES_weighted"}}},
            {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "score_big_five_bf_es", "arguments": {"responses": [((i % 5) + 1) for i in range(120)], "baremo": "general"}}},
            {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "get_apa7_and_ethics", "arguments": {"instrument_id": "phq-gad-es-1.0"}}},
            {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "build_fhir_observation_bundle", "arguments": {"phq": [2, 2, 1, 1, 1, 1, 1, 0, 1], "gad": [1, 1, 1, 0, 0, 0, 0]}}},
            {"jsonrpc": "2.0", "id": 11, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 12, "method": "resources/read", "params": {"uri": "bivec://catalog/instruments"}},
            {"jsonrpc": "2.0", "id": 13, "method": "resources/read", "params": {"uri": "bivec://norms/phq-gad-strata"}},
            {"jsonrpc": "2.0", "id": 14, "method": "resources/read", "params": {"uri": "bivec://safety/crisis-lines-es"}},
            {"jsonrpc": "2.0", "id": 15, "method": "resources/read", "params": {"uri": "bivec://standards/loinc-fhir"}},
            {"jsonrpc": "2.0", "id": 16, "method": "tools/call", "params": {"name": "score_rosenberg", "arguments": {"responses": [4, 4, 1, 4, 1, 4, 4, 1, 1, 1]}}},
            {"jsonrpc": "2.0", "id": 17, "method": "tools/call", "params": {"name": "score_cbi19", "arguments": {"responses": [4, 4, 4, 4, 4, 4, 3, 3, 3, 2, 3, 3, 3, 2, 2, 2, 2, 2, 2]}}},
            {"jsonrpc": "2.0", "id": 18, "method": "tools/call", "params": {"name": "score_holland", "arguments": {"responses": [5, 4, 3, 2, 1, 2] * 5}}},
        ]
        resps = self._run_session(reqs)
        by_id = {r["id"]: r for r in resps}

        # 18 responses (notification id=None produces no response)
        self.assertEqual(len(resps), 18)
        self.assertEqual(by_id[1]["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(len(by_id[3]["result"]["tools"]), 10)
        self.assertEqual(len(by_id[11]["result"]["resources"]), 4)

        # Verify tool outputs parsed cleanly & non-error
        for tid in [4, 5, 6, 7, 8, 9, 10, 16, 17, 18]:
            self.assertFalse(by_id[tid]["result"]["isError"], msg=f"Tool call id={tid} failed")
            data = json.loads(by_id[tid]["result"]["content"][0]["text"])
            self.assertIsInstance(data, dict)

        rses = json.loads(by_id[16]["result"]["content"][0]["text"])
        self.assertEqual(rses["total"], 40)
        cbi = json.loads(by_id[17]["result"]["content"][0]["text"])
        self.assertEqual(cbi["scores"]["PB"], 75.0)
        self.assertTrue(cbi["safety_alert_pb75"])
        hol = json.loads(by_id[18]["result"]["content"][0]["text"])
        self.assertEqual(hol["holland_code_3"], "RIA")

        # Verify Item 9 crisis protocol present on tool id=5
        phq_out = json.loads(by_id[5]["result"]["content"][0]["text"])
        self.assertTrue(phq_out["item9_alert"])
        self.assertIn("crisis_protocol", phq_out)
        self.assertIn("norm_phq9", phq_out)

        # Verify all 4 resources return valid JSON
        for rid in range(12, 16):
            txt = by_id[rid]["result"]["contents"][0]["text"]
            json.loads(txt)


if __name__ == "__main__":
    unittest.main()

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
            {"jsonrpc": "2.0", "id": 19, "method": "tools/call", "params": {"name": "get_spanish_crisis_lines", "arguments": {"country_iso": "BO"}}},
            {"jsonrpc": "2.0", "id": 20, "method": "tools/call", "params": {"name": "analyze_support_network_health", "arguments": {"events": [{"author_hash": "u1", "hour_local": 3, "channel_type": "crisis_open", "word_count": 10, "thread_id": "t1"}, {"author_hash": "u2", "hour_local": 10, "channel_type": "chat", "word_count": 12}]}}},
            {"jsonrpc": "2.0", "id": 21, "method": "tools/call", "params": {"name": "get_bivec_psy_standard", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 22, "method": "resources/read", "params": {"uri": "bivec://standards/bivec-psy-v1"}},
            {"jsonrpc": "2.0", "id": 23, "method": "tools/call", "params": {"name": "analyze_psychometric_network", "arguments": {"labels": ["PHQ_A", "PHQ_B", "CBI_C", "CBI_D"], "rows": [[i % 4, (i + 1) % 4, (i % 4) * 0.9 + (i % 3) * 0.2, (i % 5) * 0.5 + (i % 4) * 0.7] for i in range(40)]}}},
        ]
        resps = self._run_session(reqs)
        by_id = {r["id"]: r for r in resps}

        # 23 responses (notification id=None produces no response)
        self.assertEqual(len(resps), 23)
        self.assertEqual(by_id[1]["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(len(by_id[3]["result"]["tools"]), 14)
        self.assertEqual(len(by_id[11]["result"]["resources"]), 9)

        # Verify tool outputs parsed cleanly & non-error
        for tid in [4, 5, 6, 7, 8, 9, 10, 16, 17, 18, 19, 20, 21, 23]:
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

        bo_route = json.loads(by_id[19]["result"]["content"][0]["text"])
        self.assertEqual(bo_route["matched_iso"], "BO")
        self.assertEqual(bo_route["total_jurisdictions_supported"], 22)

        net = json.loads(by_id[20]["result"]["content"][0]["text"])
        self.assertTrue(net["zero_text_zero_pii"])
        self.assertEqual(net["counts"]["orphan_threads"], 1)

        std = json.loads(by_id[21]["result"]["content"][0]["text"])
        self.assertEqual(len(std["risks"]), 8)

        pnet = json.loads(by_id[23]["result"]["content"][0]["text"])
        self.assertEqual(pnet["summary"]["n_nodes"], 4)
        self.assertEqual(pnet["summary"]["n_complete"], 40)

        # Verify Item 9 crisis protocol present on tool id=5
        phq_out = json.loads(by_id[5]["result"]["content"][0]["text"])
        self.assertTrue(phq_out["item9_alert"])
        self.assertIn("crisis_protocol", phq_out)
        self.assertIn("norm_phq9", phq_out)

        # Verify all 5 resources return valid JSON
        for rid in [12, 13, 14, 15, 22]:
            txt = by_id[rid]["result"]["contents"][0]["text"]
            json.loads(txt)

    def test_mcp_annotations_and_registry_guards(self):
        from pathlib import Path
        from bivec_psychometrics import __version__
        from bivec_psychometrics.mcp_server import TOOLS, SUPPORTED_PROTOCOLS, SERVER_INFO

        self.assertIn("2025-06-18", SUPPORTED_PROTOCOLS)
        self.assertIn("2025-11-25", SUPPORTED_PROTOCOLS)
        self.assertEqual(SERVER_INFO["version"], __version__)
        self.assertTrue(SERVER_INFO.get("websiteUrl", "").startswith("https://"))

        self.assertEqual(len(TOOLS), 14)
        for tool in TOOLS:
            self.assertTrue(tool.get("title"), msg=f"Missing title on {tool['name']}")
            ann = tool.get("annotations")
            self.assertIsInstance(ann, dict, msg=f"Missing annotations on {tool['name']}")
            self.assertEqual(ann.get("title"), tool["title"])
            self.assertIs(ann.get("readOnlyHint"), True)
            self.assertIs(ann.get("destructiveHint"), False)
            self.assertIs(ann.get("idempotentHint"), True)
            self.assertIs(ann.get("openWorldHint"), False)

        repo_root = Path(__file__).resolve().parent.parent
        server_json = json.loads((repo_root / "server.json").read_text(encoding="utf-8"))
        self.assertLessEqual(
            len(server_json["description"]),
            100,
            msg=f"server.json description exceeds 100 chars ({len(server_json['description'])})",
        )
        self.assertEqual(server_json["version"], __version__)
        self.assertEqual(server_json["packages"][0]["version"], __version__)
        self.assertEqual(server_json["packages"][0]["runtimeHint"], "uvx")

        readme_first = (repo_root / "README.md").read_text(encoding="utf-8").splitlines()[0].strip()
        self.assertEqual(
            readme_first,
            "<!-- mcp-name: io.github.bivecglobal/bivec-psychometrics -->",
            msg="README.md line 1 must preserve MCP Registry PyPI ownership marker",
        )

        inst_data = json.loads(
            (repo_root / "src" / "bivec_psychometrics" / "data" / "instruments.json").read_text(encoding="utf-8")
        )
        for item in inst_data["instruments"]:
            for key in ("apply_url", "guide_url", "docs_url"):
                self.assertTrue(
                    item[key].startswith("https://somosbivec.com/"),
                    msg=f"Relative URL in instruments.json {item['id']}.{key}: {item[key]}",
                )

    def test_mcp_tdqs_5_of_5_schema_coverage(self):
        from bivec_psychometrics.mcp_server import TOOLS, handle_message

        def _assert_all_props_described(schema, path):
            props = schema.get("properties")
            if isinstance(props, dict):
                for prop_name, prop_def in props.items():
                    self.assertIsInstance(prop_def, dict, msg=f"{path}.{prop_name} not an object")
                    desc = prop_def.get("description", "")
                    self.assertTrue(
                        isinstance(desc, str) and len(desc.strip()) >= 15,
                        msg=f"Missing or terse description at {path}.{prop_name}: {desc!r}",
                    )
                    _assert_all_props_described(prop_def, f"{path}.{prop_name}")
            items = schema.get("items")
            if isinstance(items, dict):
                _assert_all_props_described(items, f"{path}[]")

        self.assertEqual(len(TOOLS), 14)
        for tool in TOOLS:
            name = tool["name"]
            desc = tool.get("description", "")
            self.assertIn("Behavior:", desc, msg=f"{name} missing Behavior section")
            self.assertIn("Usage:", desc, msg=f"{name} missing Usage guidelines section")
            self.assertIn("zero-PII", desc, msg=f"{name} missing zero-PII disclosure")
            _assert_all_props_described(tool["inputSchema"], f"{name}.inputSchema")

            out_schema = tool.get("outputSchema")
            self.assertIsInstance(out_schema, dict, msg=f"{name} missing outputSchema")
            self.assertEqual(out_schema.get("type"), "object")
            self.assertTrue(out_schema.get("properties"), msg=f"{name} outputSchema has no properties")
            _assert_all_props_described(out_schema, f"{name}.outputSchema")

        # Verify structuredContent matches text JSON and satisfies required outputSchema keys
        sample_calls = [
            ("list_bivec_instruments", {"include_planned": False}),
            ("score_phq_gad", {"phq": [1, 1, 1, 0, 0, 0, 0, 0, 0], "gad": [1, 1, 0, 0, 0, 0, 0]}),
            ("calculate_phq_gad_rci", {"scale": "phq9", "t1": 16, "t2": 6, "days_between": 28}),
            ("lookup_spanish_norms", {"scale": "phq9", "raw_score": 10}),
            ("score_big_five_bf_es", {"responses": [3] * 120, "baremo": "general"}),
            ("get_apa7_and_ethics", {"instrument_id": "cbi-19-es-1.0"}),
            ("build_fhir_observation_bundle", {"phq": [1, 1, 0, 0, 0, 0, 0, 0, 0]}),
            ("score_rosenberg", {"responses": [3] * 10}),
            ("score_cbi19", {"responses": [2] * 19, "include_client": True}),
            ("score_holland", {"responses": [3] * 30}),
            ("get_spanish_crisis_lines", {"country_iso": "EC"}),
            ("analyze_support_network_health", {"events": [{"author_hash": "u1", "hour_local": 2, "channel_type": "crisis_open", "word_count": 8, "thread_id": "t1"}]}),
            ("get_bivec_psy_standard", {}),
            ("analyze_psychometric_network", {"labels": ["A", "B", "C", "D"], "rows": [[i % 4, (i + 1) % 4, (i % 4) * 0.8 + (i % 3) * 0.2, (i % 5) * 0.4 + (i % 4) * 0.6] for i in range(30)]}),
        ]
        schema_by_name = {t["name"]: t["outputSchema"] for t in TOOLS}
        for idx, (tname, targs) in enumerate(sample_calls, start=100):
            resp = handle_message({"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": {"name": tname, "arguments": targs}})
            res = resp["result"]
            self.assertFalse(res["isError"], msg=f"{tname} returned isError: {res}")
            self.assertIn("structuredContent", res, msg=f"{tname} missing structuredContent")
            parsed = json.loads(res["content"][0]["text"])
            self.assertEqual(res["structuredContent"], parsed)
            for req_key in schema_by_name[tname].get("required", []):
                self.assertIn(req_key, parsed, msg=f"{tname} output missing required outputSchema key {req_key}")

    def test_mcp_apps_ui_resources_and_cbi_alias(self):
        from bivec_psychometrics.mcp_apps import MCP_APP_MIME, UI_APPS
        from bivec_psychometrics.mcp_server import handle_message

        # Verify all 4 MCP Apps ui:// views render clean, compact (<35 KB), zero-CDN HTML
        self.assertEqual(len(UI_APPS), 4)
        for idx, uri in enumerate(UI_APPS, start=200):
            resp = handle_message({"jsonrpc": "2.0", "id": idx, "method": "resources/read", "params": {"uri": uri}})
            item = resp["result"]["contents"][0]
            self.assertEqual(item["uri"], uri)
            self.assertEqual(item["mimeType"], MCP_APP_MIME)
            html = item["text"]
            self.assertTrue(html.startswith("<!DOCTYPE html>"))
            self.assertLess(len(html.encode("utf-8")), 35_000, msg=f"{uri} exceeds 35 KB cap")
            self.assertNotIn("http://", html)
            self.assertNotIn("https://", html)

        # Verify backwards-compatible remote alias score_cbi_19 matches score_cbi19 identically
        r1 = handle_message({"jsonrpc": "2.0", "id": 301, "method": "tools/call", "params": {"name": "score_cbi19", "arguments": {"responses": [3] * 19}}})
        r2 = handle_message({"jsonrpc": "2.0", "id": 302, "method": "tools/call", "params": {"name": "score_cbi_19", "arguments": {"responses": [3] * 19}}})
        self.assertFalse(r2["result"]["isError"])
        self.assertEqual(r1["result"]["structuredContent"], r2["result"]["structuredContent"])


if __name__ == "__main__":
    unittest.main()

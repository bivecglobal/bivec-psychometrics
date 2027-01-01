"""
bivec_psychometrics.mcp_server — Open Model Context Protocol (MCP) JSON-RPC 2.0 Stdio Server (`bivec-mcp`).

Zero third-party runtime dependencies (pure Python 3.9+ stdlib).
Compatible with Claude Desktop, Cursor, Antigravity, VS Code Copilot MCP, Windsurf, and custom MCP hosts.
Supports MCP protocol versions 2024-11-05 and 2025-03-26 over newline-delimited JSON-RPC 2.0 stdio.
Zero PII: purely deterministic local scoring, empirical Spanish norm lookup, RCI/PROMIS T, and FHIR/LOINC.
"""
from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional

from . import __version__
from .bf_es import score_bf_es
from .catalog import get_apa7_and_ethics, get_crisis_lines, list_instruments
from .extra_scales import score_cbi19, score_holland, score_rosenberg
from .network_psychometrics import analyze_psychometric_network
from .network_safety import (
    analyze_support_network_health,
    get_bivec_psy_standard,
    route_crisis_by_country,
)
from .norms import get_loinc_mapping, list_strata, lookup_norm
from .phq_gad import build_fhir_observation_bundle, calc_longitudinal_change, score_phq_gad

SERVER_INFO = {
    "name": "bivec-psychometrics",
    "title": "BIVEC Open Lab — Deterministic Spanish Psychometrics & Clinical Safety MCP",
    "version": __version__,
    "websiteUrl": "https://somosbivec.com/",
    "icons": [
        {
            "src": "https://somosbivec.com/logo-bivec-512.png",
            "mimeType": "image/png",
            "sizes": ["512x512"],
        }
    ],
}

SUPPORTED_PROTOCOLS = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}


def _ro_annotations(title: str) -> Dict[str, Any]:
    return {
        "title": title,
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    }


TOOLS: List[Dict[str, Any]] = [
    {
        "name": "list_bivec_instruments",
        "title": "List BIVEC Open Psychometric Instruments",
        "description": "List BIVEC Open Lab open-access Spanish psychometric instruments (Big Five BF-ES, PHQ-9, PHQ-8, GAD-7, PHQ-ADS, Burnout CBI-19, Holland RIASEC, Rosenberg RSES-10, NOM-035, MDT-58) with licenses, normative sample sizes, and documentation URLs.",
        "annotations": _ro_annotations("List BIVEC Open Psychometric Instruments"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_planned": {
                    "type": "boolean",
                    "description": "Include upcoming roadmap instruments (default false).",
                    "default": False,
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "score_phq_gad",
        "title": "Score PHQ-9, PHQ-8, GAD-7 & PHQ-ADS",
        "description": "Deterministically score PHQ-9 (9 items), PHQ-8 (8 items), GAD-7 (7 items), and/or combined PHQ-ADS (0-3 scale, null for missing). Applies exact ROUND_HALF_UP proration, Item-9 non-imputation safety guard with 22-jurisdiction Spanish crisis lines, DSM-5 Dual Algorithm, validity Bitmask (1-64), PROsetta Stone PROMIS T, Hispanic IRT-EAP, and optional empirical Spanish percentile lookup.",
        "annotations": _ro_annotations("Score PHQ-9, PHQ-8, GAD-7 & PHQ-ADS"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "phq": {
                    "type": ["array", "null"],
                    "description": "List of 9 integers (PHQ-9) or 8 integers (PHQ-8) in 0..3 (or null for missing).",
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                },
                "gad": {
                    "type": ["array", "null"],
                    "description": "List of 7 integers (GAD-7) in 0..3 (or null for missing).",
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                },
                "stratum_phq": {
                    "type": ["string", "null"],
                    "description": "Optional Spanish norm stratum for PHQ-9 (e.g. 'ENDES_PE_2025_general', 'CALI_ADULT_selfreport', 'CALI_UNIV_selfreport', 'MX_MED_selfreport', 'NHANES_US_ES_weighted').",
                },
                "stratum_gad": {
                    "type": ["string", "null"],
                    "description": "Optional Spanish norm stratum for GAD-7 (e.g. 'NHIS_US_ES_weighted', 'CALI_ADULT_selfreport', 'CALI_UNIV_selfreport', 'MX_MED_selfreport').",
                },
                "phq_t1": {
                    "type": ["integer", "null"],
                    "description": "Optional baseline PHQ-9 total (0..27) to compute longitudinal IRT-EAP Z_RCI and MCID >= 20%.",
                    "minimum": 0,
                    "maximum": 27,
                },
                "days_between": {
                    "type": "integer",
                    "description": "Days elapsed between T1 and T2 (triggers Shrout warning if <= 7).",
                    "default": 28,
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "calculate_phq_gad_rci",
        "title": "Calculate Longitudinal RCI & MCID (PHQ-9 / GAD-7)",
        "description": "Calculate longitudinal clinical change (individualized Hispanic IRT-EAP Z_RCI 95%, MCID >= 20%, 50% clinical response, remission <10, and Shrout <=7d warning) for PHQ-9 or GAD-7.",
        "annotations": _ro_annotations("Calculate Longitudinal RCI & MCID (PHQ-9 / GAD-7)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "scale": {"type": "string", "enum": ["phq9", "gad7"]},
                "t1": {"type": "integer", "minimum": 0, "maximum": 27},
                "t2": {"type": "integer", "minimum": 0, "maximum": 27},
                "days_between": {"type": "integer", "default": 28, "minimum": 0},
            },
            "required": ["scale", "t1", "t2"],
            "additionalProperties": False,
        },
    },
    {
        "name": "lookup_spanish_norms",
        "title": "Look Up Hispanic Empirical Norms (N=275,908)",
        "description": "Look up exact locked Spanish empirical percentile, PROsetta Stone PROMIS T, and Hispanic IRT-EAP theta/SE from open_norms_es.csv (N = 275,908) without approximation.",
        "annotations": _ro_annotations("Look Up Hispanic Empirical Norms (N=275,908)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "scale": {"type": "string", "enum": ["phq9", "phq8", "gad7", "phq_ads16", "phq_ads15"]},
                "raw_score": {"type": "integer", "minimum": 0, "maximum": 48},
                "stratum_id": {
                    "type": ["string", "null"],
                    "description": "Norm stratum ID (leave empty for scale default; read resource bivec://norms/phq-gad-strata for full list).",
                },
            },
            "required": ["scale", "raw_score"],
            "additionalProperties": False,
        },
    },
    {
        "name": "score_big_five_bf_es",
        "title": "Score Big Five BF-ES (IPIP-NEO-120)",
        "description": "Deterministically score a 120-item Spanish Big Five BF-ES (IPIP-NEO-120) protocol (55 inverted items, 30 facets, 5 OCEAN macrodomains, POMP, T-scores against N=2,518 operational reference norms, and automatic LongString/IRV/omissions validity checks).",
        "annotations": _ro_annotations("Score Big Five BF-ES (IPIP-NEO-120)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "array",
                    "description": "120 responses in 1..5 scale (null for omitted items).",
                    "minItems": 120,
                    "maxItems": 120,
                    "items": {"type": ["integer", "number", "null"]},
                },
                "baremo": {
                    "type": "string",
                    "enum": ["general", "varones", "mujeres"],
                    "default": "general",
                },
            },
            "required": ["responses"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_apa7_and_ethics",
        "title": "Get Verified APA 7 Citation & CEISH Ethics Block",
        "description": "Return verified APA 7 citation, primary scale references with DOIs, ready-to-paste CEISH/IRB ethics & privacy paragraph, and COPE/ICMJE transparency notice.",
        "annotations": _ro_annotations("Get Verified APA 7 Citation & CEISH Ethics Block"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "instrument_id": {
                    "type": "string",
                    "description": "'bf-es-1.3' (Big Five) or 'phq-gad-es-1.0' (PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS).",
                }
            },
            "required": ["instrument_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "build_fhir_observation_bundle",
        "title": "Build Zero-PII HL7 FHIR R4 / LOINC Bundle",
        "description": "Score a PHQ-9/PHQ-8/GAD-7 protocol and return a zero-PII HL7 FHIR R4 Bundle with verified LOINC codes (44261-6, 70274-6, and DetectedIssue 44260-8 if Item 9 >= 1).",
        "annotations": _ro_annotations("Build Zero-PII HL7 FHIR R4 / LOINC Bundle"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "phq": {
                    "type": ["array", "null"],
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                },
                "gad": {
                    "type": ["array", "null"],
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "score_rosenberg",
        "title": "Score Rosenberg Self-Esteem Scale (RSES-10)",
        "description": "Deterministically score the 10-item Spanish Rosenberg Self-Esteem Scale (RSES-10, 1..4 scale, items 3/5/8/9/10 reversed, range 10..40).",
        "annotations": _ro_annotations("Score Rosenberg Self-Esteem Scale (RSES-10)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "array",
                    "minItems": 10,
                    "maxItems": 10,
                    "items": {"type": "integer", "minimum": 1, "maximum": 4},
                }
            },
            "required": ["responses"],
            "additionalProperties": False,
        },
    },
    {
        "name": "score_cbi19",
        "title": "Score Copenhagen Burnout Inventory (CBI-19)",
        "description": "Deterministically score the Spanish Copenhagen Burnout Inventory (CBI-19: 13 or 19 items, 3 independent 0-100 subscales PB/WB/CB, PB >= 75 alert).",
        "annotations": _ro_annotations("Score Copenhagen Burnout Inventory (CBI-19)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "array",
                    "minItems": 13,
                    "maxItems": 19,
                    "items": {"type": ["integer", "null"]},
                },
                "include_client": {"type": "boolean", "default": True},
            },
            "required": ["responses"],
            "additionalProperties": False,
        },
    },
    {
        "name": "score_holland",
        "title": "Score Vocational Holland RIASEC (O*NET Mini-IP)",
        "description": "Deterministically score the 30-item O*NET Mini-IP Holland RIASEC vocational interest inventory (1..5 scale) and return the 3-letter Holland code.",
        "annotations": _ro_annotations("Score Vocational Holland RIASEC (O*NET Mini-IP)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "array",
                    "minItems": 30,
                    "maxItems": 30,
                    "items": {"type": "integer", "minimum": 1, "maximum": 5},
                }
            },
            "required": ["responses"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_spanish_crisis_lines",
        "title": "Route Verified 22-Jurisdiction Spanish Crisis Lines",
        "description": "Deterministically route a Spanish-speaking user to verified free 24/7 crisis helplines across 22 jurisdictions (AR, BO, CL, CO, CR, CU, DO, EC, ES, GT, HN, MX, NI, PA, PE, PR, PY, SV, US, UY, VE, INT). Prevents US 988 leakage in LATAM/Spain (BIVEC-03).",
        "annotations": _ro_annotations("Route Verified 22-Jurisdiction Spanish Crisis Lines"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "country_iso": {
                    "type": ["string", "null"],
                    "description": "ISO-2 country code or Spanish country name (e.g. 'EC', 'MX', 'BO', 'Colombia', 'ES'). Omit or pass 'INT' for international fallback.",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "analyze_support_network_health",
        "title": "Analyze Zero-Text Support Network Health (BIVEC-04/07/08)",
        "description": "Zero-text, zero-PII deterministic socio-technical analyzer of peer support network fragility (Gini, Top 1%/10% caregiver load, nocturnal 00-05h coverage gap, <=15-word telegraph orphan rate, distress sedimentation) (BIVEC-04/07/08), with heuristic thresholds. Descriptive network metrics only; never clinical diagnosis.",
        "annotations": _ro_annotations("Analyze Zero-Text Support Network Health (BIVEC-04/07/08)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "events": {
                    "type": "array",
                    "description": "List of non-PII interaction metadata events ({author_hash, hour_local, channel_type, word_count, thread_id}).",
                    "items": {
                        "type": "object",
                        "properties": {
                            "author_hash": {"type": "string"},
                            "hour_local": {"type": "integer", "minimum": 0, "maximum": 23},
                            "channel_type": {"type": "string", "enum": ["chat", "crisis_open", "crisis_reply", "ai_support"]},
                            "word_count": {"type": "integer", "minimum": 0},
                            "thread_id": {"type": ["string", "null"]},
                        },
                        "required": ["author_hash", "hour_local", "channel_type"],
                    },
                },
                "short_word_threshold": {
                    "type": "integer",
                    "default": 15,
                    "minimum": 1,
                    "maximum": 100,
                },
            },
            "required": ["events"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_bivec_psy_standard",
        "title": "Get BIVEC-PSY v1.0 AI Safety Standard Taxonomy",
        "description": "Return the canonical BIVEC-PSY v1.0 open taxonomy (BIVEC-01 to BIVEC-08) for psychological and conversational AI risk in Spanish, with 2027 LATAM/EU regulatory crosswalk.",
        "annotations": _ro_annotations("Get BIVEC-PSY v1.0 AI Safety Standard Taxonomy"),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "analyze_psychometric_network",
        "title": "Analyze Psychometric Network (EBICglasso GGM)",
        "description": "Zero-PII Psychometric Network Analysis (Gaussian Graphical Model via EBICglasso): computes regularized partial correlations, node Strength, Expected Influence, Bridge Strength/Expected Influence across symptom domains (Jones et al. 2021), node predictability R^2 (Haslbeck & Waldorp 2018), global vulnerability density, and intervention relief simulation.",
        "annotations": _ro_annotations("Analyze Psychometric Network (EBICglasso GGM)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "rows": {
                    "type": "array",
                    "description": "Numeric observation matrix (n_rows x p_nodes). Rows with null values are listwise dropped.",
                    "items": {
                        "type": "array",
                        "items": {"type": ["number", "null"]},
                    },
                },
                "labels": {
                    "type": "array",
                    "minItems": 3,
                    "maxItems": 60,
                    "items": {"type": "string"},
                },
                "communities": {
                    "type": ["array", "null"],
                    "items": {"type": "string"},
                },
                "corr_method": {
                    "type": "string",
                    "enum": ["spearman", "pearson"],
                    "default": "spearman",
                },
                "estimator": {
                    "type": "string",
                    "enum": ["ebic_glasso", "partial_corr"],
                    "default": "ebic_glasso",
                },
                "gamma": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 1.0,
                    "default": 0.5,
                },
            },
            "required": ["rows", "labels"],
            "additionalProperties": False,
        },
    },
]

RESOURCES: List[Dict[str, Any]] = [
    {
        "uri": "bivec://catalog/instruments",
        "name": "BIVEC Open Lab Instrument Catalog",
        "description": "Canonical JSON catalog of active and planned open-access Spanish psychometric instruments.",
        "mimeType": "application/json",
    },
    {
        "uri": "bivec://norms/phq-gad-strata",
        "name": "PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS Hispanic Norm Strata",
        "description": "All 27 verified empirical Spanish norm strata (n, mean, SD, weighted flag) from open_norms_es.csv.",
        "mimeType": "application/json",
    },
    {
        "uri": "bivec://safety/crisis-lines-es",
        "name": "Verified 22-Jurisdiction Spanish Crisis Lines (PHQ-9 Item 9 & BIVEC-03)",
        "description": "Free 24/7 crisis helplines across 22 Spanish-speaking jurisdictions (AR, BO, CL, CO, CR, CU, DO, EC, ES, GT, HN, MX, NI, PA, PE, PR, PY, SV, US, UY, VE, INT).",
        "mimeType": "application/json",
    },
    {
        "uri": "bivec://standards/loinc-fhir",
        "name": "PHQ-9 / GAD-7 LOINC & HL7 FHIR R4 Code Mapping",
        "description": "30 verified LOINC codes and FHIR R4 answer codes for Spanish EHR interoperability.",
        "mimeType": "application/json",
    },
    {
        "uri": "bivec://standards/bivec-psy-v1",
        "name": "BIVEC-PSY v1.0 Open Psychological AI Risk Standard (BIVEC-01..08)",
        "description": "Machine-readable taxonomy of 8 psychological and conversational AI risks in Spanish with empirical anchors and 2027 regulatory crosswalk.",
        "mimeType": "application/json",
    },
]


def _opt(args: Dict[str, Any], key: str, default: Any) -> Any:
    val = args.get(key)
    return default if val is None else val


def _call_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be a JSON object.")
    if name == "list_bivec_instruments":
        return {"instruments": list_instruments(include_planned=bool(_opt(args, "include_planned", False)))}
    if name == "score_phq_gad":
        return score_phq_gad(
            phq=args.get("phq"),
            gad=args.get("gad"),
            stratum_phq=args.get("stratum_phq"),
            stratum_gad=args.get("stratum_gad"),
            phq_t1=args.get("phq_t1"),
            days_between=int(_opt(args, "days_between", 28)),
            include_crisis_lines=True,
        )
    if name == "calculate_phq_gad_rci":
        return calc_longitudinal_change(
            t1=args["t1"],
            t2=args["t2"],
            scale=str(args["scale"]),
            days_between=int(_opt(args, "days_between", 28)),
        )
    if name == "lookup_spanish_norms":
        return lookup_norm(
            scale=str(args["scale"]),
            raw_score=args["raw_score"],
            stratum_id=args.get("stratum_id"),
        )
    if name == "score_big_five_bf_es":
        return score_bf_es(
            responses=args["responses"],
            baremo=str(_opt(args, "baremo", "general")),
        )
    if name == "get_apa7_and_ethics":
        return get_apa7_and_ethics(str(args["instrument_id"]))
    if name == "build_fhir_observation_bundle":
        scored = score_phq_gad(phq=args.get("phq"), gad=args.get("gad"))
        return build_fhir_observation_bundle(scored)
    if name == "score_rosenberg":
        return score_rosenberg(args["responses"])
    if name == "score_cbi19":
        return score_cbi19(args["responses"], include_client=bool(_opt(args, "include_client", True)))
    if name == "score_holland":
        return score_holland(args["responses"])
    if name == "get_spanish_crisis_lines":
        return route_crisis_by_country(args.get("country_iso"))
    if name == "analyze_support_network_health":
        return analyze_support_network_health(
            events=args["events"],
            short_word_threshold=int(_opt(args, "short_word_threshold", 15)),
        )
    if name == "get_bivec_psy_standard":
        return get_bivec_psy_standard()
    if name == "analyze_psychometric_network":
        return analyze_psychometric_network(
            rows=args["rows"],
            labels=args["labels"],
            communities=args.get("communities"),
            corr_method=str(_opt(args, "corr_method", "spearman")),
            estimator=str(_opt(args, "estimator", "ebic_glasso")),
            gamma=float(_opt(args, "gamma", 0.5)),
        )
    raise ValueError(f"Unknown tool: {name}")


def _read_resource(uri: str) -> Dict[str, Any]:
    if uri == "bivec://catalog/instruments":
        data = list_instruments(include_planned=True)
    elif uri == "bivec://norms/phq-gad-strata":
        data = list_strata()
    elif uri == "bivec://safety/crisis-lines-es":
        data = get_crisis_lines()
    elif uri == "bivec://standards/loinc-fhir":
        data = get_loinc_mapping()
    elif uri == "bivec://standards/bivec-psy-v1":
        data = get_bivec_psy_standard()
    else:
        raise ValueError(f"Unknown resource URI: {uri}")
    return {
        "contents": [{
            "uri": uri,
            "mimeType": "application/json",
            "text": json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False),
        }]
    }


def handle_message(msg: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(msg, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request: JSON-RPC payload must be an object"},
        }
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params")
    if params is None:
        params = {}
    elif not isinstance(params, dict):
        if req_id is None:
            return None
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32602, "message": "Invalid params: expected JSON object"},
        }

    # JSON-RPC notifications have no id and expect no response
    if req_id is None:
        return None

    try:
        if method == "initialize":
            latest_proto = max(SUPPORTED_PROTOCOLS)
            client_proto = params.get("protocolVersion", latest_proto)
            proto = client_proto if (isinstance(client_proto, str) and client_proto in SUPPORTED_PROTOCOLS) else latest_proto
            result = {
                "protocolVersion": proto,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                },
                "serverInfo": SERVER_INFO,
                "instructions": (
                    "BIVEC Open Lab deterministic Spanish psychometric MCP server (0 PII). "
                    "Use these tools instead of estimating scores or norms by hand. "
                    "Always display the Item 9 crisis protocol if item9_alert is true, "
                    "and never claim clinical diagnosis from screening scores."
                ),
            }
            return {"jsonrpc": "2.0", "id": req_id, "result": result}

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

        if method == "tools/call":
            tname = params.get("name", "")
            targs = params.get("arguments")
            if targs is None:
                targs = {}
            try:
                payload = _call_tool(tname, targs)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{
                            "type": "text",
                            "text": json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False),
                        }],
                        "isError": False,
                    },
                }
            except Exception as tool_err:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"Error in {tname}: {tool_err}"}],
                        "isError": True,
                    },
                }

        if method == "resources/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES}}

        if method == "resources/read":
            uri = params.get("uri", "")
            return {"jsonrpc": "2.0", "id": req_id, "result": _read_resource(uri)}

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
    except Exception as exc:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32603, "message": str(exc)},
        }


def main() -> int:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(err, ensure_ascii=False, allow_nan=False) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False, allow_nan=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

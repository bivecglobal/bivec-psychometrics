"""
bivec_psychometrics.mcp_server — Open Model Context Protocol (MCP) JSON-RPC 2.0 Stdio Server (`bivec-mcp`).

Zero third-party runtime dependencies (pure Python 3.10+ stdlib).
Compatible with Claude Desktop, Cursor, Antigravity, VS Code Copilot MCP, Windsurf, and custom MCP hosts.
Supports MCP protocol versions 2024-11-05, 2025-03-26, 2025-06-18, and 2025-11-25 over newline-delimited
JSON-RPC 2.0 stdio, including typed outputSchema declarations and structuredContent responses.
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
from .mcp_apps import MCP_APP_MIME, get_ui_app_html, list_ui_resources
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
        "description": (
            "List BIVEC Open Lab open-access Spanish psychometric instruments (Big Five BF-ES, PHQ-9, PHQ-8, "
            "GAD-7, PHQ-ADS, Burnout CBI-19, Holland RIASEC, Rosenberg RSES-10, NOM-035, MDT-58) with IDs, "
            "licenses, normative sample sizes, and canonical URLs. "
            "Behavior: read-only, zero-PII, deterministic local catalog lookup; no network calls, auth, rate limits, or side effects. "
            "Usage: call first to discover valid instrument_id values before calling get_apa7_and_ethics or scoring tools; "
            "do NOT use to compute item scores (use score_* tools instead)."
        ),
        "annotations": _ro_annotations("List BIVEC Open Psychometric Instruments"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_planned": {
                    "type": "boolean",
                    "description": "When true, includes upcoming roadmap instruments in addition to active instruments. Defaults to false (active instruments only).",
                    "default": False,
                }
            },
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "instruments": {
                    "type": "array",
                    "description": "Array of instrument metadata objects containing id, name, status, license, apply_url, guide_url, and docs_url.",
                    "items": {"type": "object"},
                }
            },
            "required": ["instruments"],
            "additionalProperties": True,
        },
    },
    {
        "name": "score_phq_gad",
        "title": "Score PHQ-9, PHQ-8, GAD-7 & PHQ-ADS",
        "description": (
            "Deterministically score item-level PHQ-9 (9 items), PHQ-8 (8 items), GAD-7 (7 items), and combined "
            "PHQ-ADS protocols on the 0-3 frequency scale. Applies exact ROUND_HALF_UP proration, blocks Item-9 "
            "imputation, triggers 22-jurisdiction Spanish crisis helplines when Item 9 >= 1, and computes DSM-5 "
            "dual algorithm flags, validity bitmask (1-64), PROsetta Stone PROMIS T, Hispanic IRT-EAP theta/SE, "
            "and optional empirical norms or longitudinal change. "
            "Behavior: read-only, zero-PII, deterministic local computation; no auth or side effects; returns isError=true on invalid array lengths or values outside 0..3; screening aid only, never a clinical diagnosis. "
            "Usage: use when you have item-level response arrays; do NOT use when you only have an already-summed total score (use lookup_spanish_norms or calculate_phq_gad_rci) or need HL7 FHIR R4 output (use build_fhir_observation_bundle)."
        ),
        "annotations": _ro_annotations("Score PHQ-9, PHQ-8, GAD-7 & PHQ-ADS"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "phq": {
                    "type": ["array", "null"],
                    "description": "Optional array of 9 integers (PHQ-9) or 8 integers (PHQ-8) in 0..3 (0=not at all to 3=nearly every day; null for missing items). Item 9 (index 8) is never prorated or imputed. Provide at least one of phq or gad.",
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                },
                "gad": {
                    "type": ["array", "null"],
                    "description": "Optional array of 7 integers (GAD-7) in 0..3 (0=not at all to 3=nearly every day; null for missing items). Provide at least one of phq or gad.",
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                },
                "stratum_phq": {
                    "type": ["string", "null"],
                    "description": "Optional empirical Spanish norm stratum ID for PHQ-9 percentile/T lookup (e.g., 'ENDES_PE_2025_general', 'CALI_ADULT_selfreport', 'CALI_UNIV_selfreport', 'MX_MED_selfreport', 'NHANES_US_ES_weighted'). Read resource bivec://norms/phq-gad-strata for all 27 strata; null skips norm lookup.",
                },
                "stratum_gad": {
                    "type": ["string", "null"],
                    "description": "Optional empirical Spanish norm stratum ID for GAD-7 percentile/T lookup (e.g., 'NHIS_US_ES_weighted', 'CALI_ADULT_selfreport', 'CALI_UNIV_selfreport', 'MX_MED_selfreport'). Read resource bivec://norms/phq-gad-strata for all strata; null skips norm lookup.",
                },
                "phq_t1": {
                    "type": ["integer", "null"],
                    "description": "Optional baseline (T1) PHQ-9 raw total score in 0..27 used to compute longitudinal Hispanic IRT-EAP Z_RCI and MCID >= 20% against the current PHQ-9 total. Omit or pass null if scoring a single time point.",
                    "minimum": 0,
                    "maximum": 27,
                },
                "days_between": {
                    "type": "integer",
                    "description": "Non-negative number of days elapsed between baseline phq_t1 and current measurement (default 28). Values <= 7 trigger the Shrout initial-elevation attenuation warning.",
                    "default": 28,
                    "minimum": 0,
                },
            },
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "Scoring status indicator (e.g., 'ok')."},
                "phq9_score": {"type": ["integer", "null"], "description": "PHQ-9 total score (0..27) or null if unavailable."},
                "phq9_band": {"type": ["string", "null"], "description": "Severity band for PHQ-9."},
                "phq9_prorated": {"type": ["boolean", "null"], "description": "Whether PHQ-9 used ROUND_HALF_UP proration."},
                "phq8_score": {"type": ["integer", "null"], "description": "PHQ-8 total score (0..24) or null."},
                "phq8_band": {"type": ["string", "null"], "description": "Severity band for PHQ-8."},
                "phq8_prorated": {"type": ["boolean", "null"], "description": "Whether PHQ-8 used ROUND_HALF_UP proration."},
                "phq2_score": {"type": ["integer", "null"], "description": "PHQ-2 depression screen subtotal (0..6)."},
                "gad7_score": {"type": ["integer", "null"], "description": "GAD-7 total score (0..21) or null."},
                "gad7_band": {"type": ["string", "null"], "description": "Severity band for GAD-7."},
                "gad7_prorated": {"type": ["boolean", "null"], "description": "Whether GAD-7 used ROUND_HALF_UP proration."},
                "gad2_score": {"type": ["integer", "null"], "description": "GAD-2 anxiety screen subtotal (0..6)."},
                "phq_ads16_score": {"type": ["integer", "null"], "description": "Combined PHQ-9 + GAD-7 score (0..48)."},
                "phq_ads16_band": {"type": ["string", "null"], "description": "Severity band for PHQ-ADS-16."},
                "phq_ads15_score": {"type": ["integer", "null"], "description": "Combined PHQ-8 + GAD-7 score (0..45)."},
                "phq_ads15_band": {"type": ["string", "null"], "description": "Severity band for PHQ-ADS-15."},
                "quadrant": {"type": ["string", "null"], "description": "Comorbidity quadrant across depression and anxiety cutoffs."},
                "item9_alert": {"type": "boolean", "description": "True whenever PHQ-9 Item 9 >= 1; requires displaying crisis_protocol immediately."},
                "item9_missing_blocked": {"type": "boolean", "description": "True when PHQ-9 Item 9 was missing and proration of Item 9 was blocked."},
                "dsm_nuclear_present": {"type": ["boolean", "null"], "description": "Whether DSM-5 core symptom criterion (Item 1 or Item 2 >= 2) is met."},
                "dsm_mds_algorithm": {"type": ["boolean", "null"], "description": "Whether the provisional PHQ-9 Major Depressive Syndrome algorithm is met."},
                "dsm_somatic_only_flag": {"type": ["boolean", "null"], "description": "Flag when high score is driven primarily by somatic items without nuclear symptoms."},
                "validity_bitmask": {"type": "integer", "description": "Bitmask encoding response validity flags (0 = clean)."},
                "promis_t_phq9": {"type": ["number", "null"], "description": "PROsetta Stone PROMIS Depression T-score for PHQ-9."},
                "promis_t_gad7": {"type": ["number", "null"], "description": "PROsetta Stone PROMIS Anxiety T-score for GAD-7."},
                "eap_theta_phq9_pe25": {"type": ["number", "null"], "description": "Hispanic IRT-EAP theta estimate for PHQ-9."},
                "eap_se_phq9_pe25": {"type": ["number", "null"], "description": "Standard error of Hispanic IRT-EAP theta for PHQ-9."},
                "eap_theta_gad7_nhis": {"type": ["number", "null"], "description": "Hispanic IRT-EAP theta estimate for GAD-7."},
                "eap_se_gad7_nhis": {"type": ["number", "null"], "description": "Standard error of Hispanic IRT-EAP theta for GAD-7."},
                "longitudinal_phq9": {"type": ["object", "null"], "description": "Longitudinal RCI/MCID block when phq_t1 is supplied."},
                "crisis_protocol": {"type": ["object", "null"], "description": "22-jurisdiction Spanish crisis helpline protocol when item9_alert is true."},
                "norm_phq9": {"type": ["object", "null"], "description": "Empirical Spanish norm lookup when stratum_phq is supplied."},
                "norm_gad7": {"type": ["object", "null"], "description": "Empirical Spanish norm lookup when stratum_gad is supplied."},
            },
            "required": ["status", "item9_alert", "item9_missing_blocked", "validity_bitmask"],
            "additionalProperties": True,
        },
    },
    {
        "name": "calculate_phq_gad_rci",
        "title": "Calculate Longitudinal RCI & MCID (PHQ-9 / GAD-7)",
        "description": (
            "Calculate longitudinal clinical change between baseline (t1) and follow-up (t2) totals on PHQ-9 or "
            "GAD-7: raw delta, percentage reduction, MCID >= 20% (Kounali et al. 2022), 50% response, remission "
            "(<10), individualized Hispanic IRT-EAP Z_RCI 95%, and Shrout <= 7-day elevation warning. "
            "Behavior: read-only, zero-PII, deterministic local computation; no auth or side effects; returns isError=true if t1/t2 exceed the scale maximum (27 for phq9, 21 for gad7). "
            "Usage: use when comparing two already-computed totals (T1 vs T2); do NOT use for raw item arrays (use score_phq_gad) or single-point percentile lookups (use lookup_spanish_norms)."
        ),
        "annotations": _ro_annotations("Calculate Longitudinal RCI & MCID (PHQ-9 / GAD-7)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "scale": {
                    "type": "string",
                    "enum": ["phq9", "gad7"],
                    "description": "Target clinical scale: 'phq9' (valid totals 0..27) or 'gad7' (valid totals 0..21).",
                },
                "t1": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 27,
                    "description": "Baseline (Time 1) integer raw total score: 0..27 for 'phq9', or 0..21 for 'gad7'.",
                },
                "t2": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 27,
                    "description": "Follow-up (Time 2) integer raw total score: 0..27 for 'phq9', or 0..21 for 'gad7'.",
                },
                "days_between": {
                    "type": "integer",
                    "default": 28,
                    "minimum": 0,
                    "description": "Non-negative days elapsed between t1 and t2 (default 28). Values <= 7 set shrout_initial_elevation_warning=true.",
                },
            },
            "required": ["scale", "t1", "t2"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "scale": {"type": "string", "description": "Evaluated scale ('phq9' or 'gad7')."},
                "t1": {"type": "integer", "description": "Baseline total score."},
                "t2": {"type": "integer", "description": "Follow-up total score."},
                "delta_raw": {"type": "integer", "description": "Raw score change (t2 - t1; negative indicates symptom reduction)."},
                "pct_reduction": {"type": "number", "description": "Percentage reduction relative to t1."},
                "mcid_20pct_met": {"type": "boolean", "description": "True when minimal clinically important difference (>= 20% reduction) is achieved."},
                "response_50pct_met": {"type": "boolean", "description": "True when >= 50% symptom reduction is achieved."},
                "remission_lt10_met": {"type": "boolean", "description": "True when t2 falls below clinical remission threshold (< 10)."},
                "z_rci_irt": {"type": "number", "description": "Individualized Hispanic IRT-EAP Reliable Change Index Z-score."},
                "irt_rci95_improved": {"type": "boolean", "description": "True when IRT-EAP Z_RCI indicates statistically reliable 95% improvement."},
                "irt_rci95_deteriorated": {"type": "boolean", "description": "True when IRT-EAP Z_RCI indicates statistically reliable 95% deterioration."},
                "shrout_initial_elevation_warning": {"type": "boolean", "description": "True when days_between <= 7 (short retest interval bias warning)."},
            },
            "required": [
                "scale",
                "t1",
                "t2",
                "delta_raw",
                "pct_reduction",
                "mcid_20pct_met",
                "response_50pct_met",
                "remission_lt10_met",
                "z_rci_irt",
                "irt_rci95_improved",
                "irt_rci95_deteriorated",
                "shrout_initial_elevation_warning",
            ],
            "additionalProperties": True,
        },
    },
    {
        "name": "lookup_spanish_norms",
        "title": "Look Up Hispanic Empirical Norms (N=275,908)",
        "description": (
            "Look up exact locked Spanish empirical mid-rank percentile, PROsetta Stone PROMIS T-score, and "
            "Hispanic IRT-EAP theta/SE from open_norms_es.csv (N = 275,908 across 27 strata) with zero interpolation "
            "approximation. "
            "Behavior: read-only, zero-PII, deterministic local table lookup; no auth or side effects; returns isError=true if raw_score is out of bounds for the selected scale or stratum_id does not exist. "
            "Usage: use when converting an existing total raw_score into empirical Spanish percentiles/T-scores; read resource bivec://norms/phq-gad-strata first if you need to choose a specific country/modality stratum; do NOT use to score item arrays (use score_phq_gad)."
        ),
        "annotations": _ro_annotations("Look Up Hispanic Empirical Norms (N=275,908)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "scale": {
                    "type": "string",
                    "enum": ["phq9", "phq8", "gad7", "phq_ads16", "phq_ads15"],
                    "description": "Target scale code and valid raw_score domain: 'phq9' (0..27), 'phq8' (0..24), 'gad7' (0..21), 'phq_ads16' (0..48), or 'phq_ads15' (0..45).",
                },
                "raw_score": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 48,
                    "description": "Exact integer raw total score within the selected scale's bounds: 0..27 for phq9, 0..24 for phq8, 0..21 for gad7, 0..48 for phq_ads16, 0..45 for phq_ads15.",
                },
                "stratum_id": {
                    "type": ["string", "null"],
                    "description": "Optional empirical norm stratum ID (e.g., 'ENDES_PE_2025_general', 'NHIS_US_ES_weighted', 'CALI_ADULT_selfreport', 'CALI_UNIV_selfreport', 'MX_MED_selfreport'). Omit or pass null to use the scale's locked default stratum; read resource bivec://norms/phq-gad-strata for the complete list.",
                },
            },
            "required": ["scale", "raw_score"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "scale": {"type": "string", "description": "Queried scale identifier."},
                "stratum_id": {"type": "string", "description": "Matched empirical stratum identifier."},
                "weighted": {"type": "boolean", "description": "Whether survey sampling weights were applied in the stratum."},
                "n_stratum": {"type": "integer", "description": "Sample size N of the normative stratum."},
                "stratum_mean": {"type": "number", "description": "Empirical mean raw score in the stratum."},
                "stratum_sd": {"type": "number", "description": "Empirical standard deviation in the stratum."},
                "raw_score": {"type": "integer", "description": "Queried raw total score."},
                "percentile_midrank": {"type": "number", "description": "Exact empirical mid-rank percentile (0..100)."},
                "promis_t_prosetta": {"type": "number", "description": "PROsetta Stone equated PROMIS T-score."},
                "eap_theta_hisp": {"type": "number", "description": "Hispanic IRT-EAP latent trait theta."},
                "eap_se_theta": {"type": "number", "description": "Standard error of Hispanic IRT-EAP theta."},
                "t_hisp_eap": {"type": "number", "description": "T-scaled Hispanic IRT-EAP score (50 + 10*theta)."},
            },
            "required": [
                "scale",
                "stratum_id",
                "weighted",
                "n_stratum",
                "stratum_mean",
                "stratum_sd",
                "raw_score",
                "percentile_midrank",
                "promis_t_prosetta",
                "eap_theta_hisp",
                "eap_se_theta",
                "t_hisp_eap",
            ],
            "additionalProperties": True,
        },
    },
    {
        "name": "score_big_five_bf_es",
        "title": "Score Big Five BF-ES (IPIP-NEO-120)",
        "description": (
            "Deterministically score a 120-item Spanish Big Five BF-ES (IPIP-NEO-120) personality protocol: "
            "auto-reverses all 55 keyed negative items, computes 30 facets and 5 OCEAN macrodomains (raw, POMP, "
            "T-scores, percentiles against N=2,518 operational Spanish norms), and runs LongString, IRV, and "
            "omission response-validity checks. "
            "Behavior: read-only, zero-PII, deterministic local computation; no auth or side effects; returns isError=true if responses length != 120 or non-null items fall outside 1..5; descriptive personality profile only, not clinical diagnosis. "
            "Usage: use for complete or near-complete 120-item IPIP-NEO-120 Spanish protocols; do NOT use for 50-item IPIP-50 or vocational Holland RIASEC inventories (use score_holland for RIASEC)."
        ),
        "annotations": _ro_annotations("Score Big Five BF-ES (IPIP-NEO-120)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "array",
                    "description": "Ordered array of exactly 120 responses on the 1..5 accuracy scale (1=very inaccurate to 5=very accurate; null permitted for omitted items, >10 omissions flags validity warning). Negative items are reversed automatically.",
                    "minItems": 120,
                    "maxItems": 120,
                    "items": {"type": ["integer", "number", "null"], "minimum": 1, "maximum": 5},
                },
                "baremo": {
                    "type": "string",
                    "enum": ["general", "varones", "mujeres"],
                    "default": "general",
                    "description": "Spanish operational reference norm table (N=2,518): 'general' (pooled all-sex, default), 'varones' (male reference), or 'mujeres' (female reference).",
                },
            },
            "required": ["responses"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "instrument_id": {"type": "string", "description": "Canonical instrument identifier ('bf-es-1.3')."},
                "baremo": {"type": "string", "description": "Norm table applied ('general', 'varones', or 'mujeres')."},
                "norm_note": {"type": "string", "description": "Methodological transparency note on reference norms."},
                "domains": {"type": "object", "description": "Scores, POMP, T-scores, and bands for N, E, O, A, C macrodomains."},
                "facets": {"type": "object", "description": "Scores and norms for all 30 Big Five facets."},
                "validity": {"type": "object", "description": "Automated LongString, IRV, and omission quality-control diagnostics."},
            },
            "required": ["instrument_id", "baremo", "norm_note", "domains", "facets", "validity"],
            "additionalProperties": True,
        },
    },
    {
        "name": "get_apa7_and_ethics",
        "title": "Get Verified APA 7 Citation & CEISH Ethics Block",
        "description": (
            "Return verified APA 7th edition citations, permanent Zenodo/Figshare DOIs, primary scale references, "
            "ready-to-paste CEISH/IRB ethics & privacy paragraphs, and COPE/ICMJE AI-disclosure statements for "
            "documented BIVEC technical manuals. "
            "Behavior: read-only, zero-PII, deterministic local lookup; no auth or side effects; returns isError=true on unsupported instrument_id. "
            "Usage: use when drafting thesis methodology, IRB/CEISH protocols, or peer-reviewed papers citing BF-ES, PHQ/GAD, Holland Mini-IP, or CBI-19; call list_bivec_instruments to inspect available catalog metadata."
        ),
        "annotations": _ro_annotations("Get Verified APA 7 Citation & CEISH Ethics Block"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "instrument_id": {
                    "type": "string",
                    "description": "Canonical BIVEC manual ID: 'bf-es-1.3' (Big Five BF-ES), 'phq-gad-es-1.0' (PHQ-9/PHQ-8/GAD-7/PHQ-ADS), 'onet-mini-ip-es-1.0' (Vocational Holland RIASEC), or 'cbi-19-es-1.0' (Burnout CBI-19). Common aliases like 'big-five', 'phq9', 'holland', or 'cbi19' are also accepted.",
                }
            },
            "required": ["instrument_id"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "instrument_id": {"type": "string", "description": "Normalized canonical instrument identifier."},
                "doi": {"type": "string", "description": "Permanent Zenodo or Figshare/DataCite DOI."},
                "apa7_bivec": {"type": "string", "description": "Verified APA 7 citation for the BIVEC technical manual."},
                "apa7_primary_sources": {
                    "type": "array",
                    "description": "Mandatory original author references in APA 7 format.",
                    "items": {"type": "string"},
                },
                "ceish_irb_snippet": {"type": "string", "description": "Ready-to-paste Spanish CEISH/IRB ethics and 0-PII privacy paragraph."},
                "verification_tier": {"type": "string", "description": "Verification and deterministic parity tier."},
                "ai_disclosure_cope_icmje": {"type": "string", "description": "COPE/ICMJE transparency statement."},
                "docs_url": {"type": "string", "description": "Canonical documentation URL on somosbivec.com."},
            },
            "required": [
                "instrument_id",
                "doi",
                "apa7_bivec",
                "apa7_primary_sources",
                "ceish_irb_snippet",
                "verification_tier",
                "ai_disclosure_cope_icmje",
                "docs_url",
            ],
            "additionalProperties": True,
        },
    },
    {
        "name": "build_fhir_observation_bundle",
        "title": "Build Zero-PII HL7 FHIR R4 / LOINC Bundle",
        "description": (
            "Score item-level PHQ-9/PHQ-8 and/or GAD-7 responses and build a standards-compliant, zero-PII HL7 FHIR "
            "R4 collection Bundle with verified LOINC codes (PHQ-9 total 44261-6, GAD-7 total 70274-6, and "
            "DetectedIssue 44260-8 automatically emitted when PHQ-9 Item 9 >= 1). "
            "Behavior: read-only, zero-PII (no Patient resource or personal identifiers), deterministic local generation; no auth or side effects; returns isError=true on invalid array lengths or values outside 0..3. "
            "Usage: use for EHR/HL7 FHIR R4 clinical interoperability payloads; read resource bivec://standards/loinc-fhir for the full 30-code LOINC table; use score_phq_gad instead when you want percentiles, PROMIS T, IRT-EAP, or crisis helplines."
        ),
        "annotations": _ro_annotations("Build Zero-PII HL7 FHIR R4 / LOINC Bundle"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "phq": {
                    "type": ["array", "null"],
                    "description": "Optional array of 9 integers (PHQ-9) or 8 integers (PHQ-8) in 0..3 (null for missing items). Emits LOINC 44261-6 Observation and LOINC 44260-8 DetectedIssue if Item 9 >= 1.",
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                },
                "gad": {
                    "type": ["array", "null"],
                    "description": "Optional array of 7 integers (GAD-7) in 0..3 (null for missing items). Emits LOINC 70274-6 Observation.",
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 3},
                },
            },
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "resourceType": {"type": "string", "description": "Always 'Bundle'."},
                "type": {"type": "string", "description": "HL7 FHIR R4 Bundle type (e.g., 'collection')."},
                "meta": {"type": "object", "description": "FHIR metadata tags and profile markers."},
                "entry": {
                    "type": "array",
                    "description": "Array of FHIR R4 Observation and optional DetectedIssue bundle entries.",
                    "items": {"type": "object"},
                },
            },
            "required": ["resourceType", "type", "meta", "entry"],
            "additionalProperties": True,
        },
    },
    {
        "name": "score_rosenberg",
        "title": "Score Rosenberg Self-Esteem Scale (RSES-10)",
        "description": (
            "Deterministically score the 10-item Spanish Rosenberg Self-Esteem Scale (RSES-10) on the 1..4 Likert "
            "scale, automatically reversing negative items 3, 5, 8, 9, and 10 (1-indexed), and returning the total "
            "(10..40), positive/inverted subtotals, and descriptive self-esteem band. "
            "Behavior: read-only, zero-PII, deterministic local computation; no auth or side effects; returns isError=true if responses length != 10 or any value is outside 1..4; non-diagnostic screening/research score only. "
            "Usage: use exclusively for 10-item RSES-10 protocols scored 1..4 (not 0..3; add +1 first if your input is 0..3)."
        ),
        "annotations": _ro_annotations("Score Rosenberg Self-Esteem Scale (RSES-10)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "array",
                    "description": "Ordered array of exactly 10 integers in 1..4 (1=strongly disagree to 4=strongly agree) matching canonical RSES-10 item order. Items 3, 5, 8, 9, and 10 (1-indexed) are reversed automatically.",
                    "minItems": 10,
                    "maxItems": 10,
                    "items": {"type": "integer", "minimum": 1, "maximum": 4},
                }
            },
            "required": ["responses"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "instrument_id": {"type": "string", "description": "Canonical instrument identifier ('rses-10-es-1.0')."},
                "total": {"type": "integer", "description": "RSES-10 total score in 10..40."},
                "range": {
                    "type": "array",
                    "description": "Valid scale range [10, 40].",
                    "items": {"type": "integer"},
                },
                "positive_items_sum": {"type": "integer", "description": "Sum of direct-keyed positive items (1, 2, 4, 6, 7)."},
                "inverted_items_sum": {"type": "integer", "description": "Sum of reverse-scored negative items (3, 5, 8, 9, 10)."},
                "level": {"type": "string", "description": "Descriptive self-esteem interpretation band."},
                "scored_items": {
                    "type": "array",
                    "description": "Item-by-item scored values after reverse coding.",
                    "items": {"type": "integer"},
                },
            },
            "required": ["instrument_id", "total", "range", "positive_items_sum", "inverted_items_sum", "level", "scored_items"],
            "additionalProperties": True,
        },
    },
    {
        "name": "score_cbi19",
        "title": "Score Copenhagen Burnout Inventory (CBI-19)",
        "description": (
            "Deterministically score the Spanish Copenhagen Burnout Inventory (CBI-19, 13 or 19 items using either "
            "1..5 Likert or 0/25/50/75/100 scale) into 3 strictly independent 0-100 subscales — Personal Burnout "
            "(PB, 6 items), Work-Related Burnout (WB, 7 items with item 13 / wb7 auto-reversed), and optional "
            "Client-Related Burnout (CB, 6 items) — with ROUND_HALF_UP 1-decimal precision, Borritz/Creedy severity "
            "bands, and PB >= 75 safety alert. "
            "Behavior: read-only, zero-PII, deterministic local computation; no auth or side effects; returns isError=true if item count is not 13/19, scales are mixed, or 0..4 values are passed; never computes a forbidden global 19-item sum. "
            "Usage: use for occupational burnout screening/research; if safety_alert_pb75 is true, consider screening depression/anxiety via score_phq_gad and routing local crisis lines via get_spanish_crisis_lines."
        ),
        "annotations": _ro_annotations("Score Copenhagen Burnout Inventory (CBI-19)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "array",
                    "description": "Ordered array of 19 integers (or 13 when include_client=false). Provide ALL non-null values consistently as EITHER 1..5 Likert (mapped to 0, 25, 50, 75, 100) OR direct 0/25/50/75/100 values (mixing scales or passing 0..4 is rejected). PB items 1-6, WB items 7-13 (item 13/wb7 auto-reversed), CB items 14-19; null allowed for missing items within proration minima (PB>=3, WB>=4, CB>=3).",
                    "minItems": 13,
                    "maxItems": 19,
                    "items": {"type": ["integer", "null"], "minimum": 0, "maximum": 100},
                },
                "include_client": {
                    "type": "boolean",
                    "default": True,
                    "description": "Set true (default) to score all 3 subscales (PB, WB, CB; expects 19 items). Set false for non-client-facing roles without direct public/patient contact (expects 13 items; CB returned as null).",
                },
            },
            "required": ["responses"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "instrument_id": {"type": "string", "description": "Canonical instrument identifier ('cbi-19-es-1.0')."},
                "scores": {"type": "object", "description": "Independent 0-100 subscale scores for keys PB, WB, and CB (null if omitted/insufficient)."},
                "bands": {"type": "object", "description": "Published severity bands (Bajo, Moderado, Alto, Severo) per subscale."},
                "safety_alert_pb75": {"type": "boolean", "description": "True when Personal Burnout (PB) >= 75.0, signaling high distress follow-up."},
                "note": {"type": "string", "description": "Methodological note confirming independent subscales and rounding."},
            },
            "required": ["instrument_id", "scores", "bands", "safety_alert_pb75", "note"],
            "additionalProperties": True,
        },
    },
    {
        "name": "score_holland",
        "title": "Score Vocational Holland RIASEC (O*NET Mini-IP)",
        "description": (
            "Deterministically score the 30-item O*NET Mini Interest Profiler (Mini-IP) Holland RIASEC vocational "
            "interest inventory on the 1..5 liking scale, returning all 6 domain scores (R, I, A, S, E, C; range "
            "5..25 each), full ranked order, and the 3-letter Holland code. "
            "Behavior: read-only, zero-PII, deterministic local computation; no auth or side effects; returns isError=true if responses length != 30 or values fall outside 1..5; vocational guidance aid only. "
            "Usage: use for 30-item O*NET Mini-IP RIASEC protocols; do NOT use for personality traits (use score_big_five_bf_es)."
        ),
        "annotations": _ro_annotations("Score Vocational Holland RIASEC (O*NET Mini-IP)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "array",
                    "description": "Ordered array of exactly 30 integers in 1..5 (1=strongly dislike to 5=strongly like) following canonical O*NET Mini-IP interleaved RIASEC order (5 items per scale).",
                    "minItems": 30,
                    "maxItems": 30,
                    "items": {"type": "integer", "minimum": 1, "maximum": 5},
                }
            },
            "required": ["responses"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "instrument_id": {"type": "string", "description": "Canonical instrument identifier ('onet-mini-ip-es-1.0')."},
                "scores": {"type": "object", "description": "Raw totals (5..25) for R, I, A, S, E, and C scales."},
                "range_per_scale": {
                    "type": "array",
                    "description": "Valid score bounds per scale [5, 25].",
                    "items": {"type": "integer"},
                },
                "holland_code_3": {"type": "string", "description": "Top 3-letter Holland vocational code (e.g., 'RIA')."},
                "ranking": {
                    "type": "array",
                    "description": "Ordered list of all 6 RIASEC dimensions from highest to lowest score.",
                    "items": {"type": "object"},
                },
            },
            "required": ["instrument_id", "scores", "range_per_scale", "holland_code_3", "ranking"],
            "additionalProperties": True,
        },
    },
    {
        "name": "get_spanish_crisis_lines",
        "title": "Route 22-Jurisdiction Spanish Crisis Lines (v2.0.0)",
        "description": (
            "Deterministically route a Spanish-speaking user to Spanish-language mental-health crisis helplines "
            "across 22 national jurisdictions (AR, BO, CL, CO, CR, CU, DO, EC, ES, GQ, GT, HN, MX, NI, PA, PE, PR, PY, SV, US, "
            "UY, VE) plus international fallback (INT), preventing US-988 leakage outside US/PR (BIVEC-03 safety rule). "
            "Audit status (v2.0.0): 12 verified 24/7, 4 limited-hours, 3 source-conflict, 1 pending, 2 emergency-only; every line includes explicit hours, status, source_url, and checked_on. "
            "Behavior: read-only, zero-PII, deterministic local routing; falls back safely to 'INT' (findahelpline.com) when country is omitted or unrecognized. "
            "Usage: call whenever a user expresses crisis/suicidal distress or PHQ-9 Item 9 >= 1; read resource bivec://safety/crisis-lines-es if you need the full directory at once."
        ),
        "annotations": _ro_annotations("Route 22-Jurisdiction Spanish Crisis Lines (v2.0.0)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "country_iso": {
                    "type": ["string", "null"],
                    "description": "ISO 3166-1 alpha-2 country code (e.g., 'EC', 'MX', 'BO', 'CO', 'ES', 'GQ', 'US') or Spanish country name (e.g., 'Colombia', 'Perú'). Omit, pass null, or pass 'INT' for the international fallback directory.",
                },
                "country": {
                    "type": ["string", "null"],
                    "description": "Optional alias for country_iso (for REST /v1/crisis-lines?country= compatibility).",
                },
            },
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "requested_country": {"type": ["string", "null"], "description": "Original input value passed by caller."},
                "matched_iso": {"type": "string", "description": "Resolved ISO-2 jurisdiction code (or 'INT')."},
                "country": {"type": "string", "description": "Human-readable jurisdiction name in Spanish."},
                "helpline": {"type": "string", "description": "Formatted local crisis helpline summary and emergency number."},
                "emergency": {"type": ["object", "null"], "description": "Local emergency numbers (pending independent verification)."},
                "timezone": {"type": ["string", "null"], "description": "IANA timezone when schedule is limited or unconfirmed."},
                "lines": {"type": "array", "description": "Structured v2.0.0 helplines with hours, status, source_url, source_type, checked_on."},
                "fallback_url": {"type": "string", "description": "International directory fallback URL (findahelpline.com)."},
                "validation_summary": {"type": "object", "description": "Honest audit summary across all 22 national jurisdictions (verified_24_7, limited_hours, source_conflict, pending, emergency_only, commercial_clean)."},
                "is_fallback": {"type": "boolean", "description": "True if input was omitted or could not be matched to a national jurisdiction and fell back to INT."},
                "total_jurisdictions_supported": {"type": "integer", "description": "Total number of national Spanish-speaking jurisdictions (22)."},
                "us_988_forbidden_for_country": {"type": "boolean", "description": "True for all non-US/PR jurisdictions to block US 988 hallucinations."},
                "disclaimer": {"type": "string", "description": "Emergency and clinical boundary disclaimer."},
                "standard_ref": {"type": "string", "description": "Reference to BIVEC-PSY safety rule BIVEC-03."},
            },
            "required": [
                "matched_iso",
                "country",
                "helpline",
                "is_fallback",
                "total_jurisdictions_supported",
                "us_988_forbidden_for_country",
                "disclaimer",
                "standard_ref",
            ],
            "additionalProperties": True,
        },
    },
    {
        "name": "analyze_support_network_health",
        "title": "Analyze Zero-Text Support Network Health (BIVEC-04/07/08)",
        "description": (
            "Compute zero-text, zero-PII socio-technical fragility metrics for peer support or moderation communities "
            "(BIVEC-04/07/08): Gini inequality, Top 1%/10% caregiver concentration, nocturnal 00:00-05:59 coverage "
            "gap, <=15-word telegraph orphan crisis rate, and distress sedimentation, with heuristic risk flags. "
            "Behavior: read-only, strictly zero-text/zero-PII (never pass message bodies or real names), deterministic local computation; no auth or side effects; descriptive community telemetry only, never clinical diagnosis. "
            "Usage: use for peer-support community load/orphan-thread monitoring; do NOT use for symptom correlation matrices (use analyze_psychometric_network instead)."
        ),
        "annotations": _ro_annotations("Analyze Zero-Text Support Network Health (BIVEC-04/07/08)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "events": {
                    "type": "array",
                    "description": "Non-empty array of zero-text, non-PII interaction metadata records. Never include message text, emails, or real names.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "author_hash": {
                                "type": "string",
                                "description": "Non-PII salted pseudonymous participant hash (e.g., 'u1' or SHA-256 prefix) identifying unique contributors without exposing identity.",
                            },
                            "hour_local": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 23,
                                "description": "Local 24-hour clock hour (0..23) when the interaction occurred; hours 0..5 quantify the nocturnal support coverage gap.",
                            },
                            "channel_type": {
                                "type": "string",
                                "enum": ["chat", "crisis_open", "crisis_reply", "ai_support"],
                                "description": "Interaction role: 'chat' (general peer message), 'crisis_open' (distress thread opener), 'crisis_reply' (human peer response to crisis thread), or 'ai_support' (automated assistant reply).",
                            },
                            "word_count": {
                                "type": "integer",
                                "minimum": 0,
                                "description": "Non-negative integer word count of the message (text itself is never ingested); values <= short_word_threshold flag ultra-short telegraph crisis openers.",
                            },
                            "thread_id": {
                                "type": ["string", "null"],
                                "description": "Optional non-PII thread identifier linking 'crisis_open' and 'crisis_reply' events to detect unanswered orphan threads; pass null for standalone messages.",
                            },
                        },
                        "required": ["author_hash", "hour_local", "channel_type"],
                    },
                },
                "short_word_threshold": {
                    "type": "integer",
                    "default": 15,
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Word-count cutoff (1..100, default 15) at or below which a 'crisis_open' event is classified as a high-risk telegraph opener.",
                },
            },
            "required": ["events"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "schema_version": {"type": "string", "description": "Schema version of the network health report."},
                "zero_text_zero_pii": {"type": "boolean", "description": "Always true confirming zero message text and zero PII processed."},
                "events_processed": {"type": "integer", "description": "Total number of metadata events analyzed."},
                "counts": {"type": "object", "description": "Aggregated counts of channels, unique authors, nocturnal events, and orphan threads."},
                "metrics": {"type": "object", "description": "Computed Gini, caregiver load concentration, nocturnal gap, and orphan rate metrics."},
                "risk_flags": {
                    "type": "array",
                    "description": "List of triggered BIVEC-04/07/08 socio-technical risk flags.",
                    "items": {"type": "object"},
                },
                "empirical_reference": {"type": ["object", "null"], "description": "Reference benchmark metadata when applicable."},
                "scope_disclaimer": {"type": "string", "description": "Non-diagnostic descriptive scope notice."},
            },
            "required": [
                "schema_version",
                "zero_text_zero_pii",
                "events_processed",
                "counts",
                "metrics",
                "risk_flags",
                "scope_disclaimer",
            ],
            "additionalProperties": True,
        },
    },
    {
        "name": "get_bivec_psy_standard",
        "title": "Get BIVEC-PSY v1.0 AI Safety Standard Taxonomy",
        "description": (
            "Return the canonical BIVEC-PSY v1.0 open taxonomy (8 risk classes BIVEC-01 through BIVEC-08) for "
            "psychological and conversational AI safety in Spanish, including empirical anchors, licenses, and "
            "2027 LATAM/EU AI Act regulatory crosswalk. Takes no input parameters. "
            "Behavior: read-only, zero-PII, deterministic local specification lookup; no network calls, auth, rate limits, or side effects. "
            "Usage: call when auditing conversational AI safety policies, mapping BIVEC-01..08 risk codes, or citing the standard; also readable as resource bivec://standards/bivec-psy-v1."
        ),
        "annotations": _ro_annotations("Get BIVEC-PSY v1.0 AI Safety Standard Taxonomy"),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "standard_id": {"type": "string", "description": "Canonical standard ID ('BIVEC-PSY')."},
                "version": {"type": "string", "description": "Standard version (e.g., '1.0')."},
                "published_date": {"type": "string", "description": "ISO publication date."},
                "title": {"type": "string", "description": "Full title of the standard."},
                "author": {"type": "string", "description": "Author name and ORCID."},
                "organization": {"type": "string", "description": "Maintaining organization ('BIVEC Open Lab')."},
                "url": {"type": "string", "description": "Canonical standard documentation URL."},
                "license_spec": {"type": "string", "description": "License for the taxonomy specification."},
                "license_eval_public": {"type": "string", "description": "License for the public evaluation benchmark."},
                "license_code": {"type": "string", "description": "License for reference code."},
                "scope_note": {"type": "string", "description": "Scope and boundary statement."},
                "empirical_anchors": {"type": "object", "description": "Empirical datasets and sample sizes anchoring the taxonomy."},
                "risks": {
                    "type": "array",
                    "description": "All 8 BIVEC-PSY risk definitions (BIVEC-01 through BIVEC-08).",
                    "items": {"type": "object"},
                },
            },
            "required": [
                "standard_id",
                "version",
                "published_date",
                "title",
                "author",
                "organization",
                "url",
                "risks",
            ],
            "additionalProperties": True,
        },
    },
    {
        "name": "analyze_psychometric_network",
        "title": "Analyze Psychometric Network (EBICglasso GGM)",
        "description": (
            "Estimate a zero-PII Psychometric Gaussian Graphical Model (GGM) via EBICglasso or partial correlations: "
            "computes regularized edge weights, node Strength and Expected Influence, cross-domain Bridge Strength "
            "and Bridge Expected Influence (Jones et al. 2021), node predictability R^2 (Haslbeck & Waldorp 2018), "
            "global vulnerability density, and deterministic intervention-relief simulations. "
            "Behavior: read-only, zero-PII, deterministic pure-Python local matrix estimation; no auth or side effects; listwise drops rows with null values; returns isError=true if labels length < 3, column widths mismatch, or too few complete rows remain. "
            "Usage: use for symptom/item cross-sectional network psychometrics (3..60 numeric variables); do NOT use for peer chat/event logs (use analyze_support_network_health)."
        ),
        "annotations": _ro_annotations("Analyze Psychometric Network (EBICglasso GGM)"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "rows": {
                    "type": "array",
                    "description": "2D numeric observation matrix (n_rows x p_nodes) where each inner array has exactly len(labels) numeric values (or null; rows containing null are listwise excluded). Provide at least p+2 complete rows (n >= 20 recommended).",
                    "items": {
                        "type": "array",
                        "items": {"type": ["number", "null"]},
                    },
                },
                "labels": {
                    "type": "array",
                    "description": "Ordered list of 3..60 unique variable/symptom labels matching the exact column order of rows (e.g., ['PHQ_Anhedonia', 'PHQ_Mood', 'GAD_Worry', 'CBI_Fatigue']).",
                    "minItems": 3,
                    "maxItems": 60,
                    "items": {"type": "string"},
                },
                "communities": {
                    "type": ["array", "null"],
                    "description": "Optional list of domain/construct group labels with the exact same length as labels (e.g., ['Depression', 'Depression', 'Anxiety', 'Burnout']) used to calculate cross-domain Bridge centrality. Omit or pass null to disable bridge grouping.",
                    "items": {"type": "string"},
                },
                "corr_method": {
                    "type": "string",
                    "enum": ["spearman", "pearson"],
                    "default": "spearman",
                    "description": "Correlation matrix estimator: 'spearman' (rank-order default, recommended for ordinal Likert scales) or 'pearson' (linear, for continuous approximately normal variables).",
                },
                "estimator": {
                    "type": "string",
                    "enum": ["ebic_glasso", "partial_corr"],
                    "default": "ebic_glasso",
                    "description": "Network estimation method: 'ebic_glasso' (L1-regularized Graphical Lasso tuned by EBIC, default) or 'partial_corr' (unregularized precision-matrix partial correlations).",
                },
                "gamma": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 1.0,
                    "default": 0.5,
                    "description": "EBIC sparsity hyperparameter in 0.0..1.0 (default 0.5 per Foygel & Drton 2010; higher values produce sparser networks with fewer false-positive edges; ignored when estimator='partial_corr').",
                },
            },
            "required": ["rows", "labels"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "schema": {"type": "string", "description": "Output schema identifier."},
                "privacy": {"type": "string", "description": "Zero-PII local processing statement."},
                "summary": {"type": "object", "description": "Global network stats (n_nodes, n_complete, density, optimal lambda, EBIC)."},
                "top_central_symptoms": {"type": "array", "description": "Highest centrality nodes ranked by Strength/Expected Influence.", "items": {"type": "object"}},
                "top_bridge_symptoms": {"type": "array", "description": "Top cross-community bridge nodes when communities are provided.", "items": {"type": "object"}},
                "communities": {"type": "array", "description": "Assigned community/domain labels per node.", "items": {"type": "string"}},
                "nodes": {"type": "array", "description": "Per-node Strength, Expected Influence, Bridge metrics, and predictability R^2.", "items": {"type": "object"}},
                "edges": {"type": "array", "description": "Non-zero regularized partial-correlation edges.", "items": {"type": "object"}},
                "intervention_simulation": {"type": "array", "description": "Deterministic single-node alleviation impact rankings.", "items": {"type": "object"}},
                "weight_matrix": {"type": "array", "description": "Symmetric p x p regularized partial-correlation weight matrix.", "items": {"type": "array"}},
                "corr_matrix": {"type": "array", "description": "Symmetric p x p zero-order correlation matrix.", "items": {"type": "array"}},
                "lambda_trace": {"type": "array", "description": "EBIC regularization path across candidate lambda penalties.", "items": {"type": "object"}},
                "methodological_note": {"type": "string", "description": "Cross-sectional GGM interpretation and reproducibility note."},
            },
            "required": [
                "schema",
                "privacy",
                "summary",
                "top_central_symptoms",
                "top_bridge_symptoms",
                "nodes",
                "edges",
                "intervention_simulation",
                "weight_matrix",
                "corr_matrix",
                "methodological_note",
            ],
            "additionalProperties": True,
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
        "name": "22-Jurisdiction Spanish Crisis Lines (v2.0.0 Audit · PHQ-9 Item 9 & BIVEC-03)",
        "description": "Spanish-language crisis helplines across 22 national jurisdictions (AR, BO, CL, CO, CR, CU, DO, EC, ES, GQ, GT, HN, MX, NI, PA, PE, PR, PY, SV, US, UY, VE) plus INT fallback, with per-line hours, status (12 verified 24/7, 4 limited, 3 conflict, 1 pending, 2 emergency-only), source_url, and checked_on.",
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
    *list_ui_resources(),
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
    if name in ("score_cbi19", "score_cbi_19"):
        return score_cbi19(args["responses"], include_client=bool(_opt(args, "include_client", True)))
    if name in ("score_holland", "score_vocational_holland"):
        return score_holland(args["responses"])
    if name == "get_spanish_crisis_lines":
        return route_crisis_by_country(args.get("country_iso") if args.get("country_iso") is not None else args.get("country"))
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
    if uri.startswith("ui://bivec/"):
        return {
            "contents": [{
                "uri": uri,
                "mimeType": MCP_APP_MIME,
                "text": get_ui_app_html(uri),
            }]
        }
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
                    "BIVEC Open Lab deterministic Spanish psychometric & clinical safety MCP server (0 PII, read-only, local). "
                    "Never estimate psychometric totals, percentiles, RCI, or crisis helplines by hand. "
                    "Tool routing: use score_phq_gad for item-level PHQ-9/8 & GAD-7 arrays, lookup_spanish_norms for total-score percentiles/T-scores (read bivec://norms/phq-gad-strata for stratum IDs), "
                    "calculate_phq_gad_rci for T1 vs T2 clinical change, build_fhir_observation_bundle for HL7 FHIR R4/LOINC output, "
                    "score_big_five_bf_es / score_rosenberg / score_cbi19 / score_holland for personality, self-esteem, burnout, and RIASEC, "
                    "get_spanish_crisis_lines for 22-country crisis routing (never output US 988 outside US/PR), "
                    "analyze_psychometric_network for EBICglasso symptom matrices, analyze_support_network_health for zero-text peer community telemetry, "
                    "and get_apa7_and_ethics / get_bivec_psy_standard for verified citations and safety taxonomy. "
                    "Always display the crisis protocol whenever item9_alert is true, and never state a clinical diagnosis from screening scores."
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
                        "structuredContent": payload,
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

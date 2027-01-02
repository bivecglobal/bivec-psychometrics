<!-- mcp-name: io.github.bivecglobal/bivec-psychometrics -->
# `bivec-psychometrics` v1.2.5 — Deterministic Spanish Psychometrics, 22-Country Crisis Routing & Open MCP Server

[![PyPI](https://img.shields.io/pypi/v/bivec-psychometrics?color=0F766E&style=flat-square)](https://pypi.org/project/bivec-psychometrics/)
[![License: MIT](https://img.shields.io/badge/License-MIT-142B47?style=flat-square)](https://github.com/bivecglobal/bivec-psychometrics/blob/main/LICENSE)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.bivecglobal%2Fbivec--psychometrics-1e3a8a?style=flat-square)](https://registry.modelcontextprotocol.io/v0.1/servers?search=bivec)
[![Glama MCP](https://img.shields.io/badge/Glama-MCP_Directory-0F766E?style=flat-square)](https://glama.ai/mcp/servers/bivecglobal/bivec-psychometrics)
[![Hugging Face](https://img.shields.io/badge/Hugging_Face-bivec--open--lab-FFD21E?style=flat-square&logoColor=black)](https://huggingface.co/bivec-open-lab)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0001--3526--946X-475569?style=flat-square)](https://orcid.org/0009-0001-3526-946X)

**English summary:** Zero-PII, zero-dependency Python library and **Model Context Protocol (MCP) server** (`bivec-mcp` v1.2.5: **14 read-only local stdio tools** with typed `outputSchema` & `structuredContent` + **5 resources**, plus **15 remote Streamable HTTP tools** at `https://api.somosbivec.com/mcp`) by [BIVEC Open Lab](https://somosbivec.com/). Provides deterministic scoring for **PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS** (Hispanic norms $N = 275{,}908$, PROsetta PROMIS T, IRT-EAP RCI/MCID, HL7 FHIR R4 / LOINC), **Big Five IPIP-NEO-120** ($N = 2{,}518$), **Copenhagen Burnout Inventory (CBI-19)**, **Holland O*NET Mini-IP RIASEC**, **Rosenberg RSES-10**, **22-jurisdiction Spanish crisis helpline routing (`BIVEC-03`)**, **BIVEC-PSY v1.0 clinical AI safety standard**, **zero-text support network health telemetry**, and **EBICglasso psychometric network analysis**.

---

Paquete Python abierto (**0 dependencias externas**, MIT) y **Servidor MCP (`bivec-mcp`)** de [BIVEC Open Lab](https://somosbivec.com/) para:

1. **Calificación psicométrica determinista sin alucinaciones (`0.0000`):** Big Five (`BF-ES` / IPIP-NEO-120), `PHQ-9` / `PHQ-8` / `GAD-7` / `PHQ-ADS` (`ROUND_HALF_UP`, PROMIS T, TRI-EAP, RCI/MCID, HL7 FHIR R4 / LOINC), Burnout `CBI-19`, Orientación Vocacional Holland (`O*NET Mini-IP`) y Autoestima Rosenberg (`RSES-10`).
2. **Enrutamiento de crisis verificado para 22 jurisdicciones hispanohablantes (`BIVEC-03`):** `AR, BO, CL, CO, CR, CU, DO, EC, ES, GQ, GT, HN, MX, NI, PA, PE, PR, PY, SV, US, UY, VE` + respaldo `INT` (evita la fuga del `988` de EE. UU. a usuarios en Latinoamérica, España o Guinea Ecuatorial).
3. **Estándar abierto `BIVEC-PSY v1.0` (`BIVEC-01` a `BIVEC-08`), telemetría 0-texto / 0-PII de salud de redes de apoyo** (`analyze_support_network_health`) y **psicometría de redes `EBICglasso`** (`analyze_psychometric_network`).

**Autor:** Jaime Alexander Imbaquingo Castro ([ORCID `0009-0001-3526-946X`](https://orcid.org/0009-0001-3526-946X)) · **Versión:** `1.2.5` · **Licencia código:** MIT.  
**Alcance clínico y legal:** Utilidad determinista de investigación, tamizaje y evaluación técnica sin PII; no sustituye evaluación médica o psiquiátrica ni constituye certificación regulatoria estatal.

---

## Instalación rápida / Quick Install

```bash
pip install bivec-psychometrics
```

## MCP Quick-Connect & TDQS Tool Matrix

[![Glama MCP](https://img.shields.io/badge/Glama-MCP_Directory-0F766E?style=flat-square)](https://glama.ai/mcp/servers/bivecglobal/bivec-psychometrics)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.bivecglobal%2Fbivec--psychometrics-1e3a8a?style=flat-square)](https://registry.modelcontextprotocol.io/v0.1/servers?search=bivec)

- **Local stdio server (`bivec-mcp` v1.2.5):** **14 read-only tools** + **5 MCP resources** (`bivec://catalog/instruments`, `bivec://norms/phq-gad-strata`, `bivec://safety/crisis-lines-es`, `bivec://standards/loinc-fhir`, `bivec://standards/bivec-psy-v1`). Negotiates MCP `2024-11-05`, `2025-03-26`, `2025-06-18`, and `2025-11-25`.
- **Full TDQS Schema & Contract Coverage (`14/14` tools):** Every local tool ships with MCP 2025 safety `annotations` (`readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`), explicit `Behavior:` / `Usage:` / `zero-PII` guidance, 100% documented `inputSchema` properties, **typed JSON Schema `outputSchema`**, and machine-validated **`structuredContent`** on every `tools/call` response (`allow_nan=False`).
- **Remote Streamable HTTP (no install, no API key — 15 tools):** `https://api.somosbivec.com/mcp` ([Server Card SEP-2127](https://somosbivec.com/.well-known/mcp/server-card.json) · [OpenAPI 3.1](https://api.somosbivec.com/openapi.json))

### Claude Desktop / Cursor (`stdio` via `uvx`)

```json
{
  "mcpServers": {
    "bivec-psychometrics": {
      "command": "uvx",
      "args": ["--from", "bivec-psychometrics", "bivec-mcp"]
    }
  }
}
```

### VS Code (`.vscode/mcp.json`)

```json
{
  "servers": {
    "bivec-psychometrics": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "bivec-psychometrics", "bivec-mcp"]
    }
  }
}
```

### Remote Streamable HTTP (no install)

```json
{
  "mcpServers": {
    "bivec-psychometrics-remote": {
      "url": "https://api.somosbivec.com/mcp"
    }
  }
}
```

### TDQS Tool Matrix — Local Stdio MCP Tools (`14/14` Typed `outputSchema` & `structuredContent`)

| Tool | Deterministic Capability (0-PII) | Required Inputs | Key `outputSchema` / `structuredContent` Fields | Annotations |
|---|---|---|---|---|
| `list_bivec_instruments` | Canonical catalog of open Spanish instruments, licenses, norms & URLs | *(optional)* `include_planned` | `instruments[]` (id, status, norms, license, URLs) | RO · Idem · Closed |
| `score_phq_gad` | PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS (`ROUND_HALF_UP`), Item-9 guard, crisis lines, PROMIS T, IRT-EAP | *(optional)* `phq`, `gad`, `stratum_*` | `status`, `item9_alert`, `item9_missing_blocked`, `validity_bitmask`, `crisis_protocol`, `norm_*` | RO · Idem · Closed |
| `calculate_phq_gad_rci` | Longitudinal change: Hispanic IRT-EAP Z-RCI 95%, MCID ≥ 20%, 50% response, Shrout ≤ 7d alert | `scale`, `t1`, `t2` | `delta_raw`, `pct_reduction`, `mcid_20pct_met`, `z_rci_irt`, `irt_rci95_improved`, `shrout_initial_elevation_warning` | RO · Idem · Closed |
| `lookup_spanish_norms` | Exact lookup across 27 locked Hispanic norm strata (`open_norms_es.csv`, `N = 275,908`) | `scale`, `raw_score` | `stratum_id`, `weighted`, `n_stratum`, `percentile_midrank`, `promis_t_prosetta`, `eap_theta_hisp`, `t_hisp_eap` | RO · Idem · Closed |
| `score_big_five_bf_es` | IPIP-NEO-120 (55 inverted items, 30 facets, OCEAN domains, POMP, T on `N = 2,518`, LongString/IRV) | `responses` (120 items) | `instrument_id`, `baremo`, `norm_note`, `domains`, `facets`, `validity` | RO · Idem · Closed |
| `score_cbi19` | Copenhagen Burnout Inventory (PB, WB with `wb7` reverse key, CB; `ROUND_HALF_UP`, PB ≥ 75 alert) | `responses` (13 or 19 items) | `instrument_id`, `scores`, `bands`, `safety_alert_pb75`, `note` | RO · Idem · Closed |
| `score_holland` | O*NET Mini-IP (30 RIASEC items, 3-letter Holland code & ranked profile) | `responses` (30 items) | `instrument_id`, `scores`, `range_per_scale`, `holland_code_3`, `ranking` | RO · Idem · Closed |
| `score_rosenberg` | Rosenberg Self-Esteem Scale (RSES-10, 5 reversed items, 10–40 band) | `responses` (10 items) | `instrument_id`, `total`, `range`, `positive_items_sum`, `inverted_items_sum`, `level`, `scored_items` | RO · Idem · Closed |
| `build_fhir_observation_bundle` | Zero-PII HL7 FHIR R4 Bundle with verified LOINC codes (`44261-6`, `70274-6`, `44260-8`) | *(optional)* `phq`, `gad`, `mode` | `resourceType`, `type`, `meta`, `entry[]` | RO · Idem · Closed |
| `get_apa7_and_ethics` | Verified APA 7 citations, primary DOIs, CEISH/IRB ethics block & COPE/ICMJE disclosure | `instrument_id` | `doi`, `apa7_bivec`, `apa7_primary_sources`, `ceish_irb_snippet`, `verification_tier`, `ai_disclosure_cope_icmje` | RO · Idem · Closed |
| `get_spanish_crisis_lines` | Source-audited crisis geo-routing across **22 national Spanish jurisdictions** + `INT` (`BIVEC-03`: 12 verified 24/7, 4 limited, 3 conflict, 1 pending, 2 emergency-only) | *(optional)* `country_iso` | `matched_iso`, `country`, `helpline`, `is_fallback`, `total_jurisdictions_supported`, `us_988_forbidden_for_country` | RO · Idem · Closed |
| `analyze_support_network_health` | Zero-text / 0-PII support network fragility (Gini, 00–05h gap, orphan threads, sedimentation; `BIVEC-04/07/08`) | `events[]` | `schema_version`, `zero_text_zero_pii`, `events_processed`, `counts`, `metrics`, `risk_flags`, `scope_disclaimer` | RO · Idem · Closed |
| `get_bivec_psy_standard` | Full JSON specification of `BIVEC-PSY v1.0` clinical AI safety standard (`BIVEC-01`..`BIVEC-08`) | *(none)* | `standard_id`, `version`, `published_date`, `title`, `author`, `organization`, `url`, `risks[]` | RO · Idem · Closed |
| `analyze_psychometric_network` | Regularized `EBICglasso` GGM: strength, expected influence, bridge symptoms, $R^2$ predictability & simulation | `rows`, `labels` | `schema`, `privacy`, `summary`, `top_central_symptoms`, `top_bridge_symptoms`, `nodes`, `edges`, `intervention_simulation`, `weight_matrix`, `corr_matrix`, `methodological_note` | RO · Idem · Closed |

---

## Uso rápido en Python

```python
from bivec_psychometrics import (
    score_phq_gad,
    route_crisis_by_country,
    analyze_support_network_health,
    analyze_psychometric_network,
    get_bivec_psy_standard,
)

# 1. Calificación PHQ-9 + GAD-7
res = score_phq_gad(phq=[2, 2, 1, 2, 1, 1, 1, 0, 1], gad=[2, 2, 1, 1, 1, 1, 1], stratum_phq="CALI_UNIV_selfreport")

# 2. Enrutamiento determinista de crisis en 22 jurisdicciones (sin fuga del 988)
route = route_crisis_by_country("BO")  # Bolivia -> Línea 800 11 3040

# 3. Telemetría 0-texto / 0-PII de salud de red de apoyo
health = analyze_support_network_health([
    {"author_hash": "u_a1b2", "hour_local": 3, "channel_type": "crisis_open", "word_count": 10, "thread_id": "t1"},
    {"author_hash": "u_c3d4", "hour_local": 10, "channel_type": "chat", "word_count": 14},
])

# 4. Psicometría de Redes (EBICglasso, síntomas puente y predictibilidad R^2)
net = analyze_psychometric_network(rows=matrix_n_by_p, labels=["PHQ_Animo", "PHQ_Insomnio", "CBI_Agotamiento", "CBI_Desgaste"])

# 5. Estándar BIVEC-PSY v1.0 (BIVEC-01..08)
std = get_bivec_psy_standard()
```

## Pruebas deterministas

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Ecosistema y referencias

- **Portal BIVEC Open Lab:** https://somosbivec.com/ · [Developers & API](https://somosbivec.com/developers/)
- **Estándar BIVEC-PSY v1.0:** https://somosbivec.com/estandar/ · [English](https://somosbivec.com/en/bivec-psy/)
- **Datasets en Hugging Face:** [`bivec-open-lab/open-norms-es`](https://huggingface.co/datasets/bivec-open-lab/open-norms-es) · [`bivec-open-lab/bivec-psy-latam-eval-es`](https://huggingface.co/datasets/bivec-open-lab/bivec-psy-latam-eval-es) · [`bivec-open-lab/bivec-clinical-safety-eval-es`](https://huggingface.co/datasets/bivec-open-lab/bivec-clinical-safety-eval-es) · [Space Interactivo](https://huggingface.co/spaces/bivec-open-lab/psychometrics-es)
- **Manuales con DOI:** Big Five [`10.5281/zenodo.25072172`](https://doi.org/10.5281/zenodo.25072172) · PHQ/GAD [`10.6084/m9.figshare.35444722`](https://doi.org/10.6084/m9.figshare.35444722) · Holland [`10.6084/m9.figshare.35481298`](https://doi.org/10.6084/m9.figshare.35481298) · Burnout CBI-19 [`10.6084/m9.figshare.35481310`](https://doi.org/10.6084/m9.figshare.35481310)

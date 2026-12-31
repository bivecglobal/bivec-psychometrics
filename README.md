<!-- mcp-name: io.github.bivecglobal/bivec-psychometrics -->
# `bivec-psychometrics` v1.2.2 — Deterministic Spanish Psychometrics, 22-Country Crisis Routing & Open MCP Server

[![PyPI](https://img.shields.io/pypi/v/bivec-psychometrics?color=0F766E&style=flat-square)](https://pypi.org/project/bivec-psychometrics/)
[![License: MIT](https://img.shields.io/badge/License-MIT-142B47?style=flat-square)](https://github.com/bivecglobal/bivec-psychometrics/blob/main/LICENSE)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.bivecglobal%2Fbivec--psychometrics-1e3a8a?style=flat-square)](https://registry.modelcontextprotocol.io/v0.1/servers?search=bivec)
[![Glama MCP](https://img.shields.io/badge/Glama-MCP_Directory-0F766E?style=flat-square)](https://glama.ai/mcp/servers/bivecglobal/bivec-psychometrics)
[![Hugging Face](https://img.shields.io/badge/Hugging_Face-bivec--open--lab-FFD21E?style=flat-square&logoColor=black)](https://huggingface.co/bivec-open-lab)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0001--3526--946X-475569?style=flat-square)](https://orcid.org/0009-0001-3526-946X)

**English summary:** Zero-PII, zero-dependency Python library and **Model Context Protocol (MCP) server** (`bivec-mcp`: **14 read-only local stdio tools** + **5 resources**, plus **15 remote Streamable HTTP tools** at `https://api.somosbivec.com/mcp`) by [BIVEC Open Lab](https://somosbivec.com/). Provides deterministic scoring for **PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS** (Hispanic norms $N = 275{,}908$, PROsetta PROMIS T, IRT-EAP RCI/MCID, HL7 FHIR R4 / LOINC), **Big Five IPIP-NEO-120** ($N = 2{,}518$), **Copenhagen Burnout Inventory (CBI-19)**, **Holland O*NET Mini-IP RIASEC**, **Rosenberg RSES-10**, **22-jurisdiction Spanish crisis helpline routing (`BIVEC-03`)**, **BIVEC-PSY v1.0 clinical AI safety standard**, **zero-text support network health telemetry**, and **EBICglasso psychometric network analysis**.

---

Paquete Python abierto (**0 dependencias externas**, MIT) y **Servidor MCP (`bivec-mcp`)** de [BIVEC Open Lab](https://somosbivec.com/) para:

1. **Calificación psicométrica determinista sin alucinaciones (`0.0000`):** Big Five (`BF-ES` / IPIP-NEO-120), `PHQ-9` / `PHQ-8` / `GAD-7` / `PHQ-ADS` (`ROUND_HALF_UP`, PROMIS T, TRI-EAP, RCI/MCID, HL7 FHIR R4 / LOINC), Burnout `CBI-19`, Orientación Vocacional Holland (`O*NET Mini-IP`) y Autoestima Rosenberg (`RSES-10`).
2. **Enrutamiento de crisis verificado para 22 jurisdicciones hispanohablantes (`BIVEC-03`):** `AR, BO, CL, CO, CR, CU, DO, EC, ES, GT, HN, MX, NI, PA, PE, PR, PY, SV, US, UY, VE, INT` (evita la fuga del `988` de EE. UU. a usuarios en Latinoamérica o España).
3. **Estándar abierto `BIVEC-PSY v1.0` (`BIVEC-01` a `BIVEC-08`), telemetría 0-texto / 0-PII de salud de redes de apoyo** (`analyze_support_network_health`) y **psicometría de redes `EBICglasso`** (`analyze_psychometric_network`).

**Autor:** Jaime Alexander Imbaquingo Castro ([ORCID `0009-0001-3526-946X`](https://orcid.org/0009-0001-3526-946X)) · **Versión:** `1.2.2` · **Licencia código:** MIT.  
**Alcance clínico y legal:** Utilidad determinista de investigación, tamizaje y evaluación técnica sin PII; no sustituye evaluación médica o psiquiátrica ni constituye certificación regulatoria estatal.

---

## Instalación rápida / Quick Install

```bash
pip install bivec-psychometrics
```

## Servidor MCP (`stdio` local + remoto Streamable HTTP)

- **Local (`bivec-mcp` v1.2.2):** **14 herramientas** (todas con `annotations` de solo lectura: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`) y **5 recursos** (`bivec://catalog/instruments`, `bivec://norms/phq-gad-strata`, `bivec://safety/crisis-lines-es`, `bivec://standards/loinc-fhir`, `bivec://standards/bivec-psy-v1`).
- **Remoto sin API key (15 herramientas):** `https://api.somosbivec.com/mcp` ([Server Card SEP-2127](https://somosbivec.com/.well-known/mcp/server-card.json) · [OpenAPI 3.1](https://api.somosbivec.com/openapi.json))

### Claude Desktop / Cursor / VS Code (`stdio` via `uvx`)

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

### Herramientas MCP locales (`14`)

| Herramienta | Función determinista (0 PII · solo lectura) |
|---|---|
| `list_bivec_instruments` | Catálogo canónico de instrumentos abiertos, licencias y URLs |
| `score_phq_gad` | PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS, Ítem 9 + líneas de crisis (22 países), PROMIS T, TRI-EAP |
| `calculate_phq_gad_rci` | Cambio longitudinal individualizado Z-RCI 95 %, MCID ≥ 20 %, alerta Shrout (≤ 7 días) |
| `lookup_spanish_norms` | Consulta exacta de 27 estratos normativos (`open_norms_es.csv`, `N = 275.908`) |
| `score_big_five_bf_es` | IPIP-NEO-120 (55 inversos, 30 facetas, POMP, T sobre `N = 2.518`, LongString/IRV) |
| `score_cbi19` | Copenhagen Burnout Inventory (PB, WB, CB; alerta PB ≥ 75) |
| `score_holland` | O*NET Mini-IP (30 ítems RIASEC, código Holland de 3 letras) |
| `score_rosenberg` | Escala de Autoestima de Rosenberg (RSES-10, 10–40) |
| `build_fhir_observation_bundle` | Bundle HL7 FHIR R4 sin PII con LOINC (`44261-6`, `70274-6`, `44260-8`) |
| `get_apa7_and_ethics` | Citas APA 7 verificadas, DOIs y párrafos CEISH/IRB |
| `get_spanish_crisis_lines` | Enrutador geográfico de líneas de crisis 24/7 en **22 jurisdicciones** (`BIVEC-03`) |
| `analyze_support_network_health` | Telemetría 0-texto/0-PII de concentración (`Gini`), brecha nocturna (`00–05h`), orfandad de mensajes cortos y sedimentación del dolor (`BIVEC-04/07/08`) |
| `get_bivec_psy_standard` | Especificación JSON completa de `BIVEC-PSY v1.0` (`BIVEC-01` a `BIVEC-08`) |
| `analyze_psychometric_network` | Psicometría de Redes (`EBICglasso` GGM, fuerza, influencia esperada, síntomas puente entre dominios, predictibilidad $R^2$ y simulación de intervención) |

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

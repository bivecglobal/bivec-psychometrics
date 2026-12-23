<!-- mcp-name: io.github.bivecglobal/bivec-psychometrics -->

> **4 Manuales Técnicos Oficiales con DOI:** Big Five [`10.5281/zenodo.25072172`](https://doi.org/10.5281/zenodo.25072172) · PHQ-9/GAD-7 [`10.6084/m9.figshare.35444722`](https://doi.org/10.6084/m9.figshare.35444722) · Holland Vocacional [`10.6084/m9.figshare.35481298`](https://doi.org/10.6084/m9.figshare.35481298) · Burnout CBI-19 + REGEMA [`10.6084/m9.figshare.35481310`](https://doi.org/10.6084/m9.figshare.35481310) · Remote MCP (11 herramientas): `https://api.somosbivec.com/mcp`

# `bivec-psychometrics`: Motor Psicométrico Determinístico en Español y Servidor MCP Abierto

*Paquete Python unificado (cero dependencias externas) y Servidor Model Context Protocol (MCP) oficial de BIVEC Open Lab para calificación exacta sin alucinaciones, baremos hispanos auditados, PROMIS T, RCI/MCID e interoperabilidad HL7 FHIR R4 / LOINC.*

[![License: MIT](https://img.shields.io/badge/Licencia-MIT-0F766E?style=flat-square)](https://github.com/bivecglobal/bivec-psychometrics/blob/main/LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-142B47?style=flat-square)](https://pypi.org/project/bivec-psychometrics/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencias-0_externas-166534?style=flat-square)](https://github.com/bivecglobal/bivec-psychometrics/blob/main/pyproject.toml)
[![MCP Compatible](https://img.shields.io/badge/MCP-2024--11--05_%7C_2025--03--26-1e3a8a?style=flat-square)](https://github.com/bivecglobal/bivec-psychometrics/blob/main/server.json)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0001--3526--946X-475569?style=flat-square)](https://orcid.org/0009-0001-3526-946X)
[![Portal BIVEC](https://img.shields.io/badge/Portal-somosbivec.com-0F766E?style=flat-square)](https://somosbivec.com/)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bivecglobal/bivec-psychometrics/blob/main/notebooks/BIVEC_Calificador_Tesis_Colab.ipynb)
[![Instalar en Cursor](https://img.shields.io/badge/Cursor-Instalar_BIVEC_MCP-000000?style=flat-square)](cursor://anysphere.cursor-deeplink/mcp/install?name=bivec&config=eyJ0eXBlIjoiaHR0cCIsInVybCI6Imh0dHBzOi8vYXBpLnNvbW9zYml2ZWMuY29tL21jcCJ9)
[![Instalar en VS Code](https://img.shields.io/badge/VS_Code-Instalar_BIVEC_MCP-007ACC?style=flat-square)](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522bivec%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fapi.somosbivec.com%252Fmcp%2522%257D)

| Qué necesitas hacer ahora | Recurso Oficial | Contenido |
| :--- | :--- | :--- |
| **Instalar en Python (CLI / API)** | [`pip install bivec-psychometrics`](#instalación-rápida) | Calificación determinista Big Five (BF-ES) y PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS sin dependencias externas. |
| **Conectar a tu agente IA (MCP)** | [**Endpoint remoto `api.somosbivec.com/mcp`**](#uso-como-servidor-mcp-claude-desktop-cursor-antigravity-vs-code) | 7 herramientas MCP locales (`bivec-mcp` v0.1.0) y 11 herramientas en el endpoint remoto para evitar alucinaciones de baremos o percentiles. |
| **Calificar tesis sin instalar nada** | [**Abrir Notebook Oficial en Google Colab**](https://colab.research.google.com/github/bivecglobal/bivec-psychometrics/blob/main/notebooks/BIVEC_Calificador_Tesis_Colab.ipynb) | Sube tu CSV de respuestas y descarga puntajes, percentiles y controles de calidad en 1 clic. |
| **Aplicar tests en navegador (0 PII)** | [**Portal Web BIVEC Open Lab (`somosbivec.com`)**](https://somosbivec.com/) | Aplicadores gratuitos, manuales PDF con DOI y 17 calculadoras APA 7 para tesis. |
| **Descargar datasets en Hugging Face** | [**`open-norms-es`**](https://huggingface.co/datasets/bivec-open-lab/open-norms-es) · [**Space `psychometrics-es`**](https://huggingface.co/spaces/bivec-open-lab/psychometrics-es) | Baremos abiertos en CSV/Parquet (PHQ-9/GAD-7, Big Five, RIASEC y REGEMA CBI-19) y demo interactiva 0 PII. |

**Autor:** Jaime Alexander Imbaquingo Castro · **BIVEC Open Lab** (Ecuador, 2026) · **Versión:** 0.1.0

> **Alcance clínico y legal:** Herramienta abierta para investigación académica, tesis, docencia, tamizaje estandarizado e ingeniería clínica reproducible (utilidad de calificación con arquitectura **0 PII**; no constituye historia clínica ni diagnóstico médico o psiquiátrico).

---

## Instrumentos integrados (`v0.1.0`)

| Instrumento | Ítems | Baremos / Referencia | Estándares y salidas | Documentación |
| :--- | :---: | :--- | :--- | :--- |
| **Big Five (BF-ES / IPIP-NEO-120)** | 120 (55 inversos) | Muestra operativa hispanohablante (*N* = 2.518, 15 países; General, Varones, Mujeres) | 5 macrodominios, 30 facetas, POMP, T, LongString, IRV, omisiones | [Manual y baremos](https://somosbivec.com/test-big-five-es/recursos.html) |
| **PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS** | 7 a 16 | Baremos hispanos estratificados (*N* = 275.908; ENDES Perú, INE España, Colombia, México, EE. UU.) | `ROUND_HALF_UP`, alerta Ítem 9 + líneas crisis 10 países, PROMIS T, IRT-EAP, RCI 95 %, MCID ≥ 20 %, FHIR R4 / LOINC | [Manual y baremos](https://somosbivec.com/test-phq-gad-es/recursos.html) |

*(Este repositorio es el motor unificado de BIVEC Open Lab: cada nuevo instrumento abierto se añade en la siguiente versión sin romper compatibilidad).*

---

## Instalación rápida

```bash
pip install bivec-psychometrics
```

O directo desde GitHub (sin esperar publicación):

```bash
pip install "git+https://github.com/bivecglobal/bivec-psychometrics.git"
```

---

## Uso como Servidor MCP (Claude Desktop, Cursor, Antigravity, VS Code)

Evita que los modelos de lenguaje aproximen o alucinen baremos, percentiles o inversiones de ítems. Conecta `bivec-mcp` por transporte estándar `stdio`:

```json
{
  "mcpServers": {
    "bivec-psychometrics": {
      "command": "bivec-mcp"
    }
  }
}
```

O sin instalación permanente usando `uvx`:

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

### Herramientas MCP expuestas (7)
1. `list_bivec_instruments`: Catálogo canónico de instrumentos abiertos, licencias DSpace y metadatos.
2. `score_phq_gad`: Calificación exacta PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS (`ROUND_HALF_UP`), alerta innegociable Ítem 9 + líneas de crisis en 10 países, algoritmo dual DSM-5, PROMIS T y percentil hispano.
3. `calculate_phq_gad_rci`: Seguimiento longitudinal: *Z*-RCI individualizado por TRI-EAP (95 %), MCID ≥ 20 %, respuesta ≥ 50 %, remisión (< 10) y advertencia Shrout (≤ 7 días).
4. `lookup_spanish_norms`: Consulta exacta de los 27 estratos normativos bloqueados en `open_norms_es.csv`.
5. `score_big_five_bf_es`: Calificación exacta de 120 ítems (55 inversos), 30 facetas, 5 dominios OCEAN, POMP, T y controles de validez (`LongString`, `IRV`, omisiones).
6. `get_apa7_and_ethics`: Cita APA 7 verificada, DOIs primarios y párrafo CEISH/IRB listo para copiar en protocolos de tesis.
7. `build_fhir_observation_bundle`: Genera un `Bundle` HL7 FHIR R4 sin PII con códigos LOINC (`44261-6`, `70274-6`, y `DetectedIssue` `44260-8` si Ítem 9 ≥ 1).

### Recursos MCP expuestos (4)
* `bivec://catalog/instruments`
* `bivec://norms/phq-gad-strata`
* `bivec://safety/crisis-lines-es`
* `bivec://standards/loinc-fhir`

---

## Uso en Python y línea de comandos (CLI)

```python
from bivec_psychometrics import score_phq_gad, calc_longitudinal_change, lookup_norm, score_bf_es

# 1. Calificación PHQ-9 + GAD-7 con percentil hispano exacto
res = score_phq_gad(
    phq=[2, 2, 1, 2, 1, 1, 1, 0, 0],
    gad=[2, 2, 2, 1, 1, 2, 1],
    stratum_phq="CALI_UNIV_selfreport",
    stratum_gad="CALI_UNIV_selfreport",
    phq_t1=16,
)
print(res["phq9_score"], res["promis_t_phq9"], res["norm_phq9"]["percentile_midrank"])

# 2. Consulta directa de baremo bloqueado
print(lookup_norm("phq9", 10, "ENDES_PE_2025_general"))

# 3. Calificación Big Five BF-ES (120 ítems en escala 1..5)
bf = score_bf_es([3, 4, 2, 5] * 30, baremo="general")
print(bf["domains"]["O"], bf["validity"])
```

### Calificación por lotes desde CSV (tesis / Google Forms / papel)

```bash
# Big Five (columnas i1..i120 en escala 1-5)
bivec-score bf-es respuestas_bfes.csv calificado_bfes.csv --baremo general

# PHQ-9 / GAD-7 (columnas PHQ1..PHQ9 y/o GAD1..GAD7 en escala 0-3)
bivec-score phq-gad respuestas_phq.csv calificado_phq.csv --stratum-phq CALI_UNIV_selfreport --stratum-gad CALI_UNIV_selfreport
```

---

## Verificación determinística y pruebas

```bash
python -m unittest discover -s tests -v
```

* **28/28 Vectores de Oro** de `BIVEC-MT-02 v1.0` (`ROUND_HALF_UP`, prorrateo, bloqueo de imputación del Ítem 9, Bitmask 1–64, algoritmo dual DSM-5, PROMIS T, TRI-EAP y RCI) con tolerancia `0.0000`.
* **Paridad Big Five BF-ES v1.3.0** (inversión de 55 ítems, 30 facetas, 5 dominios, POMP, T, LongString e IRV).
* **Prueba real de protocolo MCP `stdio`** (handshake JSON-RPC 2.0, las 7 herramientas y los 4 recursos).

---

## Transparencia metodológica y declaración de uso de IA (COPE / ICMJE)

* **Nivel de verificación:** Nivel 1 (código y baremos 100 % auditables públicamente con pruebas determinísticas abiertas). Los manuales asociados constituyen documentación técnica abierta independiente.
* **Declaración de asistencia con IA (COPE / ICMJE):** Se emplearon modelos de lenguaje como apoyo en desarrollo de software, pruebas automatizadas y edición técnica. Ningún sistema de IA figura como autor; el responsable técnico (Jaime Alexander Imbaquingo Castro, ORCID `0009-0001-3526-946X`) verificó determinísticamente todas las claves de calificación, normas y referencias primarias y asume el 100 % de la responsabilidad.

## Licencias y citación

* **Código y servidor MCP:** MIT License.
* **Ítems originales (no re-licenciados):** IPIP-NEO-120 en dominio público (`CC0 1.0`; Johnson, 2014; Goldberg et al., 2006); PHQ-9 y GAD-7 liberados para uso libre sin regalías ni permiso previo por Pfizer Inc. (2010; Kroenke et al., 2001, 2016; Spitzer et al., 2006).
* **Citación sugerida (APA 7):**
  > Imbaquingo Castro, J. A. (2026). *bivec-psychometrics: Deterministic Spanish Psychometric Scoring Engine & Open MCP Server* (Versión 0.1.0) [Software]. BIVEC Open Lab. https://github.com/bivecglobal/bivec-psychometrics

---

## Ecosistema BIVEC Open Lab

| Módulo | Enlace Web Oficial | Repositorio / Dataset |
| :--- | :--- | :--- |
| **Portal Principal BIVEC Open Lab** | [somosbivec.com](https://somosbivec.com/) | [bivecglobal/bivecglobal.github.io](https://github.com/bivecglobal/bivecglobal.github.io) |
| **Personalidad Big Five (BF-ES · DOI Zenodo)** | [somosbivec.com/big-five/](https://somosbivec.com/big-five/) | [bivecglobal/test-big-five-es](https://github.com/bivecglobal/test-big-five-es) |
| **Depresión y Ansiedad (PHQ-9 / GAD-7 · DOI Figshare)** | [somosbivec.com/phq-gad/](https://somosbivec.com/phq-gad/) | [bivecglobal/bivec-phq-ads-es](https://github.com/bivecglobal/bivec-phq-ads-es) |
| **Orientación Vocacional (Holland RIASEC + Big Five)** | [somosbivec.com/orientacion-vocacional/](https://somosbivec.com/orientacion-vocacional/) | [bivecglobal/bivec-vocacional-riasec-es](https://github.com/bivecglobal/bivec-vocacional-riasec-es) |
| **Burnout Laboral (CBI-19 + REGEMA · DOI Figshare)** | [somosbivec.com/burnout-laboral/](https://somosbivec.com/burnout-laboral/) | [bivecglobal/bivec-burnout-cbi19-es](https://github.com/bivecglobal/bivec-burnout-cbi19-es) |
| **17 Calculadoras APA 7 y Verificador `/v/`** | [somosbivec.com/herramientas/](https://somosbivec.com/herramientas/) | [somosbivec.com/v/](https://somosbivec.com/v/) |
| **Dataset y Space en Hugging Face** | [open-norms-es](https://huggingface.co/datasets/bivec-open-lab/open-norms-es) | [psychometrics-es](https://huggingface.co/spaces/bivec-open-lab/psychometrics-es) |

---
title: 'bivec-psychometrics: A Zero-Dependency Deterministic Psychometric Scoring, Empirical Norming, and AI-Safety MCP Library'
tags:
  - Python
  - psychometrics
  - mental health
  - clinical assessment
  - open science
  - network psychometrics
  - Model Context Protocol
  - HL7 FHIR
authors:
  - name: Jaime Alexander Imbaquingo Castro
    orcid: 0009-0001-3526-946X
    corresponding: true
    affiliation: 1
affiliations:
  - name: BIVEC Open Lab, Quito, Ecuador
    index: 1
date: 01 January 2027
bibliography: paper.bib
---

# Summary

`bivec-psychometrics` is a zero-dependency Python package and Model Context Protocol (MCP) server for deterministic psychometric scoring, Hispanic empirical norming, psychometric network estimation, clinical interoperability, and crisis geo-routing. Designed under an anonymous-by-design (`0-PII`) architecture, the library eliminates external runtime dependencies (`dependencies = []`) and runs identically across command-line research workflows (`bivec-score`), Python analysis pipelines, and AI agent integrations (`bivec-mcp`). It implements deterministic Python scoring engines for widely used open-license psychological instruments—PHQ-9, PHQ-8, GAD-7, PHQ-ADS, IPIP-NEO-120 (Big Five, 30 facets), O\*NET Mini-IP (Holland RIASEC), Copenhagen Burnout Inventory (CBI-19), and Rosenberg Self-Esteem Scale (RSES-10)—alongside structured catalog metadata for Latin American occupational risk standards (Mexico NOM-035 and Ecuador MDT-58, scored via the companion BIVEC remote MCP endpoint), HL7 FHIR R4 / LOINC serialization, Reliable Change Index (RCI) tracking, EBICglasso psychometric network analysis, zero-text support network health telemetry, and 22-jurisdiction Spanish-speaking crisis helpline routing.

# Statement of need

Applied psychological assessment, clinical research, and occupational health in Latin America and Spanish-speaking settings face three persistent technical bottlenecks. First, open-license instruments such as PHQ-9 [@Kroenke2001], GAD-7 [@Spitzer2006], IPIP personality markers [@Goldberg1992; @Johnson2014], and CBI-19 [@Kristensen2005] are routinely re-implemented from scratch in ad-hoc spreadsheets, introducing silent reverse-scoring bugs, inconsistent missing-item handling, and non-reproducible percentiles. Second, clinicians and researchers frequently lack programmatic access to documented Spanish-speaking reference distributions, longitudinal RCI/MCID thresholds, and standardized healthcare outputs (HL7 FHIR R4 / LOINC). Third, the rapid adoption of large language models (LLMs) in mental-health workflows introduces acute risks: generative models stochastically miscalculate psychometric totals, fabricate normative percentiles, and route users expressing self-harm risk (e.g., PHQ-9 Item 9 > 0) to incorrect or foreign emergency numbers such as the U.S. `988` line.

`bivec-psychometrics` addresses these gaps by decoupling deterministic psychometric computation from probabilistic language generation. Researchers can reproduce scoring directly in Python or via CLI with zero third-party packages, while AI assistants can invoke the exact same deterministic functions through the standardized Model Context Protocol (`bivec-mcp`), guaranteeing reproducible scores, auditable norm lookups, typed JSON output contracts, and deterministic crisis escalation across 22 national Spanish-speaking jurisdictions plus an international fallback.

# State of the field

## Comparison with existing Python and R psychometric packages

General-purpose statistical and psychometric modeling is well served in both R and Python, yet existing packages target latent-variable estimation rather than deterministic applied scoring, Spanish clinical norming, and AI-safety interoperability:

- **R ecosystem:** `psych` [@Revelle2024] offers comprehensive classical reliability, factor analysis, and scale scoring; `qgraph` and `bootnet` [@Epskamp2018] provide Gaussian Graphical Model (GGM) estimation with polychoric correlations and nonparametric bootstrap stability; and `mirt` [@Chalmers2012] supports multidimensional item response theory (IRT). All require an R runtime and compiled dependency stacks, and none package ready-to-score Spanish clinical cut-offs with locked Hispanic norm strata, HL7 FHIR R4 / LOINC serialization, 22-jurisdiction crisis geo-routing, or MCP server interfaces.
- **Python ecosystem:** `pingouin` [@Vallat2018] provides statistical tests and reliability indices (e.g., Cronbach's $\alpha$) built on NumPy, SciPy, pandas, and statsmodels; `semopy` [@Igolkina2020] implements structural equation modeling; and libraries such as `factor_analyzer` and `girth` cover factor analysis and IRT parameter estimation. None are designed as a zero-dependency applied psychometric and clinical safety layer shipping instrument-specific reverse-coding keys, response-validity guards, locked Spanish reference tables, FHIR/LOINC payloads, or machine-verifiable MCP tool contracts (`outputSchema` / `structuredContent`).
- **Commercial platforms:** Proprietary web assessment portals place scoring logic behind closed paywalls and server-side personal data collection, creating reproducibility barriers and conflicting with regional data-protection mandates (Ecuador's LOPDP, Brazil's LGPD, Mexico's LFPDPPP, and the EU GDPR).

## Build-vs-contribute rationale and architectural trade-offs

Building `bivec-psychometrics` as a standalone pure-Python package rather than contributing submodules to `pingouin`, `psych`, or `qgraph` reflects two architectural requirements. First, contributing to scientific-stack packages inherits heavy native dependencies (NumPy/SciPy/pandas or R), preventing single-step installation inside lightweight `uvx` MCP stdio servers, air-gapped clinical containers, and browser WebAssembly (Pyodide) documentation while complicating bit-for-bit `ROUND_HALF_UP` numerical parity with companion browser-side JavaScript engines. Second, general statistical libraries intentionally avoid instrument-specific clinical cut-offs, regional norm lookup tables, healthcare interoperability payloads (HL7 FHIR/LOINC), and emergency helpline geo-routing (`BIVEC-03`).

This zero-dependency design entails explicit, documented trade-offs: `bivec-psychometrics` intentionally scopes out full-information maximum-likelihood CFA/SEM, polychoric correlation matrices, and nonparametric network bootstrap stability (`bootnet`), referring researchers who require iterative latent-variable or stability estimation back to `psych`, `bootnet`, `mirt`, `pingouin`, and `semopy`.

# Software design

The library is structured into modular, pure-Python 3.10+ components with zero external runtime dependencies (`dependencies = []` in `pyproject.toml`):

- **Clinical and Dimensional Scoring (`phq_gad.py`, `bf_es.py`, `extra_scales.py`):** Deterministic item validation, automatic reverse-coding (including 55 reversed IPIP-NEO-120 items, CBI-19 item 13 `wb7`, and 5 reversed RSES-10 items), exact `ROUND_HALF_UP` subscale aggregation, clinical severity bands, longitudinal RCI/MCID calculations with Shrout initial-elevation warnings, mixed-scale guards, and response-validity diagnostics (gap-aware long-string and intra-individual response variability).
- **Empirical Norms and Open Data (`norms.py`, `data/`):** Bundled summary reference distributions documented with persistent DOIs—Hispanic PHQ-9/PHQ-8/GAD-7/PHQ-ADS strata ($N = 275{,}908$) [@Imbaquingo2026PHQ], BF-ES IPIP-NEO-120 Spanish-speaking reference norms ($N = 2{,}518$) [@Imbaquingo2026BF], Holland RIASEC crosswalks [@Imbaquingo2026Voc], and CBI-19 reliability generalization benchmarks [@Imbaquingo2026CBI].
- **Psychometric Networks and Zero-Text Support Health (`network_psychometrics.py`, `network_safety.py`):** Pure-Python regularized partial-correlation network estimation (EBICglasso GGM over Pearson or Spearman correlations, overflow-safe correlation scaling, centrality, bridge metrics, and $R^2$ predictability) alongside zero-text socio-technical support network metrics (`BIVEC-04/07/08`, explicitly flagged in code as heuristic reference thresholds without external clinical validation).
- **Interoperability, CLI, and MCP Server (`cli.py`, `mcp_server.py`, `catalog.py`):** Exports zero-PII HL7 FHIR R4 `Observation` bundles with verified LOINC codes, enforces immediate 22-jurisdiction Spanish crisis helpline routing (`AR` through `VE`, including `GQ`, plus `INT` fallback) whenever self-harm indicators trigger, and exposes 14 read-only `stdio` MCP tools (all annotated with MCP 2025 safety hints, typed `outputSchema`, and validated `structuredContent` under strict `allow_nan=False` JSON-RPC) plus 5 MCP resources aligned with `BIVEC-PSY v1.0`.

## Data provenance and ethics

All normative reference tables bundled in `bivec-psychometrics` derive exclusively from secondary aggregation of publicly available, previously anonymized datasets; no new primary human-subjects data collection was conducted for this software. The 27 locked Hispanic PHQ-9/PHQ-8/GAD-7/PHQ-ADS strata ($N = 275{,}908$, `open_norms_es.csv`) were compiled from public-use population health microdata—Peru's INEI ENDES national survey, U.S. CDC/NCHS NHIS and NHANES Spanish/Hispanic strata—and openly released Colombian and Mexican adult, university, and medical cohorts [@Imbaquingo2026PHQ]. The Spanish-speaking BF-ES IPIP-NEO-120 reference norms ($N = 2{,}518$ across 15 countries, `bf_es.py`) summarize secondary public-domain records from the anonymized international IPIP-NEO-120 archive [@Johnson2014; @Imbaquingo2026BF] and are explicitly labeled as operational convenience-sample reference norms rather than nationally representative clinical standards. The distributed package contains *only* aggregate summary lookup rows (stratum means, standard deviations, mid-rank percentiles, PROsetta PROMIS T crosswalks, and IRT-EAP $\theta$/SE mappings)—never individual-level microdata or personally identifiable information—supporting secondary-use principles under the Declaration of Helsinki, CIOMS guidelines, and regional privacy statutes (LOPDP, LGPD, LFPDPPP, GDPR).

## Quality control and verification

The repository maintains a 36-test automated verification suite (`pytest` and `unittest`, executed in GitHub Actions across Python 3.10–3.13) covering golden-vector PHQ-9/GAD-7/PHQ-ADS scoring, CBI-19 `wb7` reverse-coding and `ROUND_HALF_UP` parity, BF-ES reverse-coding and batch CSV scoring, chaos-math overflow and malformed-input guards, EBICglasso estimation, zero-text network safety metrics, 22-jurisdiction crisis geo-routing, and end-to-end JSON-RPC `stdio` MCP handshakes verifying `annotations`, `outputSchema`, and `structuredContent` across all 14 tools and 5 resources. Zero external dependencies ensure bit-for-bit reproducibility across Linux, macOS, and Windows.

# Research impact statement

<!-- Submission gate note: staged manuscript; per JOSS 2026 development-history and adoption guidelines, do not submit to JOSS before July 2027. -->

`bivec-psychometrics` (`v1.2.4`) is implemented as a release-ready open-science research artifact distributed via PyPI, GitHub, the Official MCP Registry (`io.github.bivecglobal/bivec-psychometrics`), and Glama, paired with four permanently archived technical manuals on Zenodo and Figshare [@Imbaquingo2026BF; @Imbaquingo2026PHQ; @Imbaquingo2026Voc; @Imbaquingo2026CBI] and openly licensed norm and clinical AI safety datasets on Hugging Face. Its immediate technical contribution is providing reproducible, dependency-free Spanish psychometric scoring and deterministic crisis geo-routing callable from both traditional Python research scripts and LLM agent pipelines without exposing personally identifiable data.

Because the repository was first published in late December 2026, external community adoption is intentionally distinguished from software readiness: the project does not yet claim independent peer-reviewed citations, multi-site clinical validation, or broad third-party contributor activity. Ahead of formal journal submission (scheduled no earlier than July 2027 to satisfy sustained public development history and community-review gates), planned adoption milestones include independent parity audits by external Latin American psychology and biostatistics researchers, open-science package peer review (e.g., pyOpenSci), integration into reproducible Spanish thesis workflows, and empirical evaluation of LLM clinical-scoring and 22-country crisis-routing error mitigation.

# AI usage disclosure

Generative AI coding and editing assistants (large language models operated interactively in the author's development environment during December 2026–January 2027) were used to assist with software boilerplate scaffolding, JSON Schema (`inputSchema`/`outputSchema`) and docstring drafting, unit and fuzz/chaos test-case expansion, and English/Spanish documentation and manuscript copy-editing.

Sole human scientific, clinical, and editorial authorship and responsibility rest with Jaime Alexander Imbaquingo Castro (`ORCID 0009-0001-3526-946X`), who conceived the architecture, directed all design choices, and reviewed every line of code and text. All psychometric scoring formulas, reverse-scoring keys, `ROUND_HALF_UP` rounding rules, clinical severity thresholds, empirical normative tables, HL7 FHIR/LOINC mappings, and 22-jurisdiction crisis helpline entries were derived directly from primary peer-reviewed literature or official health-authority sources, manually audited by the author, and verified through deterministic golden-vector tests. Generative AI tools were not used to generate or fabricate empirical data, normative parameters, clinical cut-offs, or bibliographic citations. Specific model and tool version metadata will be finalized in the author checklist prior to formal July 2027 submission.

# Acknowledgements

The author acknowledges the open-science contributors behind the International Personality Item Pool (IPIP), the O\*NET Career Exploration Tools, the Copenhagen Burnout Inventory, and the public-domain PHQ/GAD instrument developers, whose open licensing made independent multilingual infrastructure possible.

# References

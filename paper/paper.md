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

`bivec-psychometrics` is a zero-dependency Python package and Model Context Protocol (MCP) server for deterministic psychometric scoring, Hispanic empirical norming, psychometric network estimation, clinical interoperability, and crisis geo-routing. Designed under an anonymous-by-design (`0-PII`) architecture, the library eliminates external runtime dependencies and runs identically across command-line research workflows (`bivec-score`), Python analysis pipelines, and AI agent integrations (`bivec-mcp`). It implements deterministic Python scoring engines for widely used open-license psychological instruments—PHQ-9, PHQ-8, GAD-7, PHQ-ADS, IPIP-NEO-120 (Big Five, 30 facets), O\*NET Mini-IP (Holland RIASEC), Copenhagen Burnout Inventory (CBI-19), and Rosenberg Self-Esteem Scale (RSES-10)—alongside structured catalog metadata for Latin American occupational risk standards (Mexico NOM-035 and Ecuador MDT-58, scored via the companion BIVEC remote MCP endpoint), HL7 FHIR R4 / LOINC serialization, Reliable Change Index (RCI) tracking, EBICglasso psychometric network analysis, and 22-jurisdiction Spanish-speaking crisis helpline routing.

# Statement of need

Applied psychological assessment, clinical research, and occupational health in Latin America and Spanish-speaking settings face three persistent technical bottlenecks. First, open-license instruments such as PHQ-9 [@Kroenke2001], GAD-7 [@Spitzer2006], IPIP personality markers [@Goldberg1992], and CBI-19 [@Kristensen2005] are routinely re-implemented from scratch in ad-hoc spreadsheets, introducing silent reverse-scoring bugs, inconsistent missing-item handling, and non-reproducible percentiles. Second, clinicians and researchers frequently lack programmatic access to documented Spanish-speaking reference distributions, longitudinal RCI/MCID thresholds, and standardized healthcare outputs (HL7 FHIR R4 / LOINC). Third, the rapid adoption of large language models (LLMs) in mental-health workflows introduces acute risks: generative models stochastically miscalculate psychometric totals, fabricate normative percentiles, and route users expressing self-harm risk (e.g., PHQ-9 Item 9 > 0) to incorrect or foreign emergency numbers.

`bivec-psychometrics` addresses these gaps by decoupling deterministic psychometric computation from probabilistic language generation. Researchers can reproduce scoring directly in Python or via CLI with zero third-party packages, while AI assistants can invoke the exact same deterministic functions through the standardized Model Context Protocol (`bivec-mcp`), guaranteeing reproducible scores, auditable norm lookups, and deterministic crisis escalation across 22 Spanish-speaking jurisdictions.

# State of the field

In the R ecosystem, mature packages such as `psych` [@Revelle2024] and `qgraph`/`bootnet` [@Epskamp2018] provide broad general-purpose factor analysis and network psychometrics, but they require an R runtime, carry substantial dependency trees, and do not ship ready-to-score Spanish clinical cut-offs with Hispanic empirical norms, HL7 FHIR/LOINC clinical payloads, 22-jurisdiction crisis geo-routing, or MCP interfaces for LLM safety auditing. Commercial web testing platforms bundle proprietary scoring behind closed paywalls and server-side personal data collection, conflicting with institutional data-protection mandates (such as Ecuador's LOPDP, Brazil's LGPD, and the EU GDPR). `bivec-psychometrics` fills this gap by providing a lightweight, pure-Python, MIT-licensed reference engine that bridges open psychometric research, clinical interoperability, and deterministic AI tooling without transmitting personally identifiable information.

# Software design and architecture

The library is structured into modular, pure-Python 3.10+ components with zero runtime dependencies (`dependencies = []` in `pyproject.toml`):

- **Clinical and Dimensional Scoring (`phq_gad.py`, `bf_es.py`, `extra_scales.py`):** Deterministic item validation, automatic reverse-coding, subscale aggregation (`ROUND_HALF_UP`), clinical severity bands, longitudinal Reliable Change Index (RCI) and Minimal Clinically Important Difference (MCID) calculations, and response-validity diagnostics (e.g., long-string and intra-individual response variability).
- **Empirical Norms and Open Data (`norms.py`, `data/`):** Bundled summary norms documented with persistent DOIs—including Hispanic PHQ-9/GAD-7 reference distributions ($N = 275{,}908$) [@Imbaquingo2026PHQ], BF-ES IPIP-NEO-120 Spanish-speaking reference norms ($N = 2{,}518$) [@Imbaquingo2026BF], Holland RIASEC crosswalks [@Imbaquingo2026Voc], and CBI-19 reliability generalization benchmarks [@Imbaquingo2026CBI].
- **Psychometric Networks and Zero-Text Support Health (`network_psychometrics.py`, `network_safety.py`):** Pure-Python regularized partial-correlation network estimation (EBICglasso-style precision matrix regularization, node centrality, and bridge symptoms) alongside zero-text community support network metrics designed to evaluate crisis-response concentration without ingesting message text.
- **Interoperability, CLI, and MCP Server (`cli.py`, `mcp_server.py`, `catalog.py`):** Exports HL7 FHIR R4 `Observation` resources with official LOINC codes, enforces immediate 22-jurisdiction Spanish crisis helpline routing whenever self-harm indicators are triggered, and exposes 14 deterministic tools and 5 resources over `stdio` MCP (`bivec-mcp`) aligned with the BIVEC-PSY safety specification.

# Quality control and verification

The repository includes an automated test suite (`pytest` / `unittest`, covering golden-vector PHQ-9/GAD-7/PHQ-ADS scoring, CBI-19 `wb7` reverse-coding and `ROUND_HALF_UP` parity, BF-ES reverse-coding and CSV batch scoring, psychometric network estimation, zero-text network safety metrics, 22-country crisis geo-routing, and full JSON-RPC MCP stdio handshakes across all tools and resources). Because the package has zero runtime dependencies, results remain bit-for-bit reproducible across Python 3.10–3.14 environments on Linux, macOS, and Windows.

# AI usage disclosure

Portions of boilerplate scaffolding, test-case expansion, and documentation editing for `bivec-psychometrics` were assisted by generative AI coding tools under direct human supervision. All psychometric scoring formulas, reverse-scoring keys, normative parameters, clinical cut-off thresholds, crisis-routing phone numbers, and verification tests were manually specified, audited against primary peer-reviewed literature, and validated by the author.

# Acknowledgements

The author acknowledges the open-science contributors behind the International Personality Item Pool (IPIP), the O\*NET Career Exploration Tools, the Copenhagen Burnout Inventory, and the public-domain PHQ/GAD instrument developers, whose open licensing made independent multilingual infrastructure possible.

# References

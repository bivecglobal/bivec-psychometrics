# Changelog

All notable changes to `bivec-psychometrics` are documented in this file.

## [1.2.3] — 2027-01-01
### Fixed
- **Scientific scoring fix (`extra_scales.score_cbi19`):** Corrected the Work Burnout reverse-scored item from index `9` (`wb4`) to index `12` (`wb7`, item 13: *"enough energy for family and friends during leisure time"*) per Kristensen et al. (2005), Molinero Ruiz et al. (2013), and `CBI19_Clave_Correccion_v1.0.json`, and switched subscale rounding from banker's rounding to exact `ROUND_HALF_UP`.
- **MCP protocol negotiation & validation (`mcp_server.py`):** Unknown future `protocolVersion` values now negotiate to the latest supported protocol (`max(SUPPORTED_PROTOCOLS)`) instead of downgrading to `2024-11-05`; non-object JSON-RPC frames and invalid `params` now return standard `-32600` / `-32602` JSON-RPC errors.
- **22-jurisdiction crisis directory parity (`data/crisis_lines.json`, `network_safety.py`):** Synced canonical crisis helplines (including Equatorial Guinea `GQ`, Dominican Republic `811`, Guatemala `1582`, El Salvador `7071-1302`, and Argentina CAS `135 / 0800-345-1435` alongside `0800-999-0091`).
- **JOSS & package hygiene:** Added `CONTRIBUTING.md`, `.well-known/funding-manifest-urls`, `score_phq9` convenience export, schema-compliant `codemeta.json`, aligned `paper/paper.md` claims strictly to Python-implemented modules, and bumped `requires-python` to `>=3.10`.

## [1.2.2] — 2026-12-31
### Added
- Full MCP 2025 safety `annotations` (`title`, `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`) on all 14 local stdio MCP tools.
- `SERVER_INFO` metadata (`title`, `websiteUrl`, `icons`) and MCP protocol version `2025-06-18` support.
- `Dockerfile`, `.dockerignore`, `smithery.yaml`, `codemeta.json`, and active GitHub Actions CI workflow (`.github/workflows/ci.yml`).
- Regression tests enforcing `server.json` description length (`<= 100` chars), `README.md` MCP Registry PyPI ownership marker, and MCP tool safety annotations.

### Fixed
- Shortened `server.json` `description` to comply with Official MCP Registry `2025-12-11` schema (`maxLength: 100`), added `icons` and `runtimeHint: "uvx"`.
- Restored `<!-- mcp-name: io.github.bivecglobal/bivec-psychometrics -->` on line 1 of `README.md` for Official MCP Registry PyPI ownership verification.
- Canonicalized `https://somosbivec.com/...` URLs inside `src/bivec_psychometrics/data/instruments.json`.
- Synced `llms.txt` and `CITATION.cff` to all 14 local MCP tools, 22 crisis jurisdictions, and 4 technical manual DOIs.

## [1.2.1] — 2026-12-29
- Refined documentation and removed unvalidated external study wording while keeping all 14 deterministic tools and 5 MCP resources.

## [1.2.0] — 2026-12-28
- Added 22-jurisdiction Spanish crisis geo-routing (`get_spanish_crisis_lines`, `BIVEC-03`), `BIVEC-PSY v1.0` standard (`get_bivec_psy_standard`), zero-text support network health telemetry (`analyze_support_network_health`), and EBICglasso psychometric network analysis (`analyze_psychometric_network`).

## [1.1.0] — 2026-12-25
- Added Rosenberg RSES-10, Burnout CBI-19, and Vocational Holland O*NET Mini-IP scorers plus MCP `2025-11-25` support.

## [0.1.0] — 2026-12-23
- Initial PyPI and Official MCP Registry release: PHQ-9/8, GAD-7, PHQ-ADS, Big Five BF-ES, Hispanic norms (`N = 275,908`), IRT-EAP RCI, and HL7 FHIR R4 / LOINC bundles.

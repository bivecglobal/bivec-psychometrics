# `bivec-psychometrics` — Agent Playbook

Zero-dependency deterministic Python SDK and local MCP stdio server for **BIVEC Open Lab** (`https://somosbivec.com`).

## Core Rules
- **Zero External Runtime Dependencies:** Keep core scoring, norms, LOINC/FHIR R4 mapping, and 22-country crisis helpline routing strictly stdlib Python (no pandas/numpy/scipy required at install time).
- **Exact Parity with Web JS:** Every scoring cutoff, reverse-scored item, and EBICglasso/statistical calculation MUST match `somosbivec.com` (`bivecglobal.github.io`) deterministically.
- **0-PII & Clinical Safety:** Never log or transmit respondent PII. Keep `src/bivec_psychometrics/data/crisis_lines.json` and `instruments.json` synchronized with `somosbivec.com` and Hugging Face (`bivec-open-lab`).
- **Editorial & Branding:** Preserve `"BIVEC Open Lab"` naming. Never mention FLACSO/Discord endorsements. Only public-domain / open-license scales.
- **JOSS Submission Gate:** `paper/paper.md` and `paper/paper.bib` are staged as a draft; per JOSS 2026 rules (> 6 months public GitHub history + external adoption), do NOT submit to JOSS before **July 2027**.
- **CI Matrix:** GitHub Actions runs on Ubuntu 26.04 with Python `3.10`–`3.13` (Python 3.9 is EOL).

## Verification Gate
```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

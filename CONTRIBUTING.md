# Contributing to `bivec-psychometrics`

Thank you for helping strengthen open, zero-PII, deterministic psychometric software and AI safety tooling.

## Ground Rules

1. **Zero external runtime dependencies:** All modules inside `src/bivec_psychometrics/` must use the Python 3.10+ standard library only (`dependencies = []` in `pyproject.toml`).
2. **Zero PII:** Never transmit, log, or require personally identifiable information (names, emails, national IDs, raw free-text clinical notes).
3. **Scientific traceability:** Every scoring rule, reverse-coded item, clinical cutoff, and normative parameter must cite a peer-reviewed primary source (DOI) and include deterministic golden-vector tests under `tests/`.
4. **Crisis helpline updates:** Any change to `data/crisis_lines.json` must cite an official Ministry of Health or primary helpline operator URL and be verified across `route_crisis_by_country()` tests.

## Local Development & Verification

```bash
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
```

## Reporting Bugs or Psychometric Discrepancies

Please open a GitHub Issue at https://github.com/bivecglobal/bivec-psychometrics/issues including:
- Exact input vector and expected reference output (e.g. R `psych`, SPSS, or published scoring key),
- Python version (`python3 --version`),
- Observed output vs. expected output.

For security or clinical-safety issues (e.g., incorrect crisis routing), email `lab@somosbivec.com`.

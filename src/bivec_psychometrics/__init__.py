"""
bivec_psychometrics — Open-source deterministic Spanish psychometric scoring engine
and Model Context Protocol (MCP) server by BIVEC Open Lab (https://somosbivec.com/).
"""
from __future__ import annotations

__version__ = "1.2.0"

from .bf_es import score_bf_es, score_bf_es_csv
from .catalog import get_apa7_and_ethics, get_crisis_lines, list_instruments
from .extra_scales import score_cbi19, score_holland, score_rosenberg
from .network_psychometrics import analyze_psychometric_network, graphical_lasso
from .network_safety import (
    FLACSO_REFERENCE_BASELINES,
    analyze_support_network_health,
    get_bivec_psy_standard,
    gini_coefficient,
    route_crisis_by_country,
)
from .norms import get_loinc_mapping, list_strata, lookup_norm
from .phq_gad import (
    build_fhir_observation_bundle,
    calc_longitudinal_change,
    score_phq_gad,
    score_phq_gad_csv,
)

__all__ = [
    "__version__",
    "score_bf_es",
    "score_bf_es_csv",
    "score_phq_gad",
    "score_phq_gad_csv",
    "score_cbi19",
    "score_holland",
    "score_rosenberg",
    "calc_longitudinal_change",
    "build_fhir_observation_bundle",
    "lookup_norm",
    "list_strata",
    "get_loinc_mapping",
    "list_instruments",
    "get_crisis_lines",
    "get_apa7_and_ethics",
    "FLACSO_REFERENCE_BASELINES",
    "gini_coefficient",
    "route_crisis_by_country",
    "analyze_support_network_health",
    "get_bivec_psy_standard",
    "analyze_psychometric_network",
    "graphical_lasso",
]

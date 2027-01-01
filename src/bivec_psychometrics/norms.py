"""
bivec_psychometrics.norms — Locked Hispanic empirical norms & LOINC registry loader.
Reads packaged CSV/JSON files via importlib.resources with zero external dependencies.
"""
from __future__ import annotations

import csv
import importlib.resources as res
import json
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple


@lru_cache(maxsize=1)
def _load_norms_index() -> Tuple[Dict[Tuple[str, str, int], Dict[str, Any]], Dict[str, List[Dict[str, Any]]]]:
    lookup: Dict[Tuple[str, str, int], Dict[str, Any]] = {}
    strata_meta: Dict[str, Dict[str, Dict[str, Any]]] = {}

    data_file = res.files("bivec_psychometrics.data").joinpath("open_norms_es.csv")
    with data_file.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            scale = row["scale"].strip()
            stratum = row["stratum_id"].strip()
            raw = int(row["raw_score"])
            entry = {
                "scale": scale,
                "stratum_id": stratum,
                "weighted": row["weighted"].strip().lower() in ("true", "1", "yes"),
                "n_stratum": int(float(row["n_stratum"])),
                "stratum_mean": float(row["stratum_mean"]),
                "stratum_sd": float(row["stratum_sd"]),
                "raw_score": raw,
                "percentile_midrank": float(row["percentile_midrank"]),
                "promis_t_prosetta": float(row["promis_t_prosetta"]) if row.get("promis_t_prosetta", "").strip() else None,
                "eap_theta_hisp": float(row["eap_theta_hisp"]) if row.get("eap_theta_hisp", "").strip() else None,
                "eap_se_theta": float(row["eap_se_theta"]) if row.get("eap_se_theta", "").strip() else None,
                "t_hisp_eap": float(row["T_hisp_eap"]) if row.get("T_hisp_eap", "").strip() else None,
            }
            lookup[(scale, stratum, raw)] = entry
            strata_meta.setdefault(scale, {})[stratum] = {
                "stratum_id": stratum,
                "weighted": entry["weighted"],
                "n_stratum": entry["n_stratum"],
                "mean": entry["stratum_mean"],
                "sd": entry["stratum_sd"],
            }

    strata_by_scale = {
        sc: sorted(m.values(), key=lambda x: x["stratum_id"])
        for sc, m in sorted(strata_meta.items())
    }
    return lookup, strata_by_scale


def list_strata(scale: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
    """Return all verified empirical strata available in open_norms_es.csv."""
    _, strata_by_scale = _load_norms_index()
    if scale is None:
        return strata_by_scale
    sc = scale.strip().lower()
    if sc not in strata_by_scale:
        raise ValueError(f"Unknown scale '{scale}'. Valid scales: {list(strata_by_scale.keys())}")
    return {sc: strata_by_scale[sc]}


def lookup_norm(scale: str, raw_score: int, stratum_id: Optional[str] = None) -> Dict[str, Any]:
    """Look up exact locked Spanish percentile, PROMIS T, and Hispanic IRT-EAP for a raw score."""
    sc = scale.strip().lower()
    lookup, strata_by_scale = _load_norms_index()
    if sc not in strata_by_scale:
        raise ValueError(f"Unknown scale '{scale}'. Valid scales: {list(strata_by_scale.keys())}")

    default_strata = {
        "phq9": "ENDES_PE_2025_general",
        "phq8": "ENDES_PE_2025_general",
        "gad7": "NHIS_US_ES_weighted",
        "phq_ads16": "CALI_ADULT_selfreport",
        "phq_ads15": "CALI_ADULT_selfreport",
    }
    if isinstance(raw_score, bool) or not isinstance(raw_score, int):
        raise ValueError("raw_score must be a strict integer (not bool or float).")
    st = stratum_id.strip() if stratum_id else default_strata[sc]
    key = (sc, st, raw_score)
    if key not in lookup:
        valid_strata = [s["stratum_id"] for s in strata_by_scale[sc]]
        raise ValueError(
            f"No norm entry for scale='{sc}', stratum_id='{st}', raw_score={raw_score}. "
            f"Valid strata for '{sc}': {valid_strata}"
        )
    return dict(lookup[key])


@lru_cache(maxsize=1)
def get_loinc_mapping() -> Dict[str, Any]:
    data_file = res.files("bivec_psychometrics.data").joinpath("loinc_mapping.json")
    return json.loads(data_file.read_text(encoding="utf-8"))

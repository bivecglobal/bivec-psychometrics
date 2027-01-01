"""
bivec_psychometrics.phq_gad — Deterministic PHQ-9, PHQ-8, GAD-7 & PHQ-ADS Engine.
Exact 0.0000 parity against BIVEC-MT-02 v1.0 (28/28 Golden Vectors + 1,000 Fuzz).
Implements ROUND_HALF_UP proration, Item-9 non-imputation safety guard, 10-country
crisis lines, DSM-5 Dual Algorithm, PROsetta Stone PROMIS T, Hispanic IRT-EAP
(ENDES Peru 2025 & NHIS US-ES), individualized Z_RCI + MCID (20%), empirical
Spanish norms lookup, and HL7 FHIR R4 / LOINC Bundle generation.
"""
from __future__ import annotations

import csv
from decimal import Decimal, ROUND_HALF_UP
import importlib.resources as res
import json
import math
from typing import Any, Dict, List, Optional, Sequence

from .norms import lookup_norm

PROSETTA_PHQ9_T: Dict[int, float] = {
    0: 37.4, 1: 42.7, 2: 45.9, 3: 48.3, 4: 50.5, 5: 52.5, 6: 54.2, 7: 55.8,
    8: 57.2, 9: 58.6, 10: 59.9, 11: 61.1, 12: 62.3, 13: 63.5, 14: 64.7, 15: 65.8,
    16: 66.9, 17: 68.0, 18: 69.2, 19: 70.3, 20: 71.5, 21: 72.7, 22: 74.0, 23: 75.3,
    24: 76.7, 25: 78.3, 26: 80.0, 27: 82.3,
}

PROSETTA_GAD7_T: Dict[int, float] = {
    0: 38.5, 1: 44.5, 2: 47.9, 3: 50.4, 4: 52.6, 5: 54.6, 6: 56.3, 7: 57.9,
    8: 59.4, 9: 60.9, 10: 62.3, 11: 63.7, 12: 65.0, 13: 66.4, 14: 67.7, 15: 69.0,
    16: 70.4, 17: 71.9, 18: 73.5, 19: 75.3, 20: 77.2, 21: 80.1,
}

EAP_PHQ9_PE25: Dict[int, tuple[float, float]] = {
    0: (-0.7331, 0.6745), 1: (0.0590, 0.4064), 2: (0.3636, 0.3449), 3: (0.5403, 0.3416),
    4: (0.7159, 0.2947), 5: (0.8559, 0.2738), 6: (0.9764, 0.2619), 7: (1.0851, 0.2526),
    8: (1.1852, 0.2455), 9: (1.2789, 0.2398), 10: (1.3677, 0.2351), 11: (1.4526, 0.2312),
    12: (1.5345, 0.2281), 13: (1.6142, 0.2257), 14: (1.6923, 0.2241), 15: (1.7695, 0.2234),
    16: (1.8465, 0.2236), 17: (1.9239, 0.2249), 18: (2.0026, 0.2274), 19: (2.0833, 0.2312),
    20: (2.1673, 0.2367), 21: (2.2556, 0.2442), 22: (2.3509, 0.2548), 23: (2.4527, 0.2668),
    24: (2.5694, 0.2870), 25: (2.7079, 0.3122), 26: (2.8185, 0.3203), 27: (3.1159, 0.4035),
}

EAP_GAD7_NHIS: Dict[int, tuple[float, float]] = {
    0: (-0.5253, 0.7302), 1: (0.3911, 0.4239), 2: (0.7324, 0.3346), 3: (0.9044, 0.3418),
    4: (1.0906, 0.2763), 5: (1.2312, 0.2542), 6: (1.3499, 0.2435), 7: (1.4569, 0.2354),
    8: (1.5562, 0.2294), 9: (1.6499, 0.2247), 10: (1.7396, 0.2210), 11: (1.8268, 0.2180),
    12: (1.9123, 0.2164), 13: (1.9970, 0.2163), 14: (2.0829, 0.2180), 15: (2.1709, 0.2225),
    16: (2.2633, 0.2299), 17: (2.3652, 0.2425), 18: (2.4718, 0.2582), 19: (2.6175, 0.2911),
    20: (2.7268, 0.3014), 21: (3.0184, 0.3923),
}


def round_half_up(numerator: int, denominator: int, multiplier: int) -> int:
    val = (Decimal(numerator) * Decimal(multiplier)) / Decimal(denominator)
    return int(val.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def round_half_up_float(x: float, decimals: int) -> float:
    q = Decimal(10) ** (-decimals)
    return float(Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP))


def _band_phq(s: Optional[int]) -> Optional[str]:
    if s is None:
        return None
    if s <= 4:
        return "Mínima o ausente"
    if s <= 9:
        return "Leve"
    if s <= 14:
        return "Moderada"
    if s <= 19:
        return "Moderadamente severa"
    return "Severa"


def _band_gad(s: Optional[int]) -> Optional[str]:
    if s is None:
        return None
    if s <= 4:
        return "Mínima"
    if s <= 9:
        return "Leve"
    if s <= 14:
        return "Moderada"
    return "Severa"


def _band_ads(s: Optional[int]) -> Optional[str]:
    if s is None:
        return None
    if s <= 9:
        return "Mínimo"
    if s <= 19:
        return "Leve"
    if s <= 29:
        return "Moderado"
    return "Severo"


def _load_crisis_lines() -> Dict[str, Any]:
    data_file = res.files("bivec_psychometrics.data").joinpath("crisis_lines.json")
    return json.loads(data_file.read_text(encoding="utf-8"))


def calc_longitudinal_change(
    t1: int, t2: int, scale: str = "phq9", days_between: int = 28
) -> Dict[str, Any]:
    """Compute individualized IRT-EAP Z_RCI (95%), MCID (>=20%), 50% response, and remission (<10)."""
    sc = scale.strip().lower()
    if sc not in ("phq9", "gad7"):
        raise ValueError("scale must be 'phq9' or 'gad7'")
    if isinstance(t1, bool) or not isinstance(t1, int) or isinstance(t2, bool) or not isinstance(t2, int):
        raise ValueError("t1 and t2 must be strict integers (not bool or float).")
    if isinstance(days_between, bool) or not isinstance(days_between, (int, float)) or not math.isfinite(days_between):
        raise ValueError("days_between must be a finite number.")
    max_s = 27 if sc == "phq9" else 21
    if not (0 <= t1 <= max_s and 0 <= t2 <= max_s):
        raise ValueError(f"Scores for {sc} must be between 0 and {max_s}.")
    eap_map = EAP_PHQ9_PE25 if sc == "phq9" else EAP_GAD7_NHIS
    th1, se1 = eap_map[t1]
    th2, se2 = eap_map[t2]
    z_irt = round_half_up_float((th2 - th1) / math.sqrt(se1 * se1 + se2 * se2), 3)
    pct_chg = (
        float((Decimal(100 * (t1 - t2)) / Decimal(t1)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
        if t1 > 0
        else None
    )
    return {
        "scale": sc,
        "t1": t1,
        "t2": t2,
        "delta_raw": t2 - t1,
        "pct_reduction": pct_chg,
        "mcid_20pct_met": bool(pct_chg is not None and pct_chg >= 20.0),
        "response_50pct_met": bool(pct_chg is not None and pct_chg >= 50.0),
        "remission_lt10_met": bool(t1 >= 10 and t2 < 10),
        "z_rci_irt": z_irt,
        "irt_rci95_improved": bool(z_irt <= -1.96),
        "irt_rci95_deteriorated": bool(z_irt >= 1.96),
        "shrout_initial_elevation_warning": bool(days_between <= 7),
    }


def score_phq_gad(
    phq: Optional[Sequence[Optional[int]]] = None,
    gad: Optional[Sequence[Optional[int]]] = None,
    total_sec: float = 90.0,
    median_rt_ms: float = 2500.0,
    pct_fast: float = 0.0,
    phq_t1: Optional[int] = None,
    days_between: int = 28,
    stratum_phq: Optional[str] = None,
    stratum_gad: Optional[str] = None,
    include_crisis_lines: bool = False,
) -> Dict[str, Any]:
    """
    Deterministic PHQ-9 / PHQ-8 / GAD-7 / PHQ-ADS protocol scorer (BIVEC-MT-02 v1.0).
    Passes 28/28 Golden Vectors with 0.0000 tolerance.
    """
    if phq is not None:
        if len(phq) not in (8, 9):
            raise ValueError("phq must have length 8 (PHQ-8) or 9 (PHQ-9)")
        for x in phq:
            if x is not None and (not isinstance(x, int) or isinstance(x, bool) or x < 0 or x > 3):
                return {"status": "INVALID_OUT_OF_RANGE"}
    if gad is not None:
        if len(gad) != 7:
            raise ValueError("gad must have length 7")
        for x in gad:
            if x is not None and (not isinstance(x, int) or isinstance(x, bool) or x < 0 or x > 3):
                return {"status": "INVALID_OUT_OF_RANGE"}

    phq9_score: Optional[int] = None
    phq8_score: Optional[int] = None
    phq2_score: Optional[int] = None
    phq9_prorated = False
    phq8_prorated = False
    item9_alert = False
    item9_missing_blocked = False
    dsm_nuclear = False
    dsm_mds_algo = False
    dsm_somatic_only_flag = False
    bitmask = 0

    if phq is not None:
        is_phq9 = len(phq) == 9
        p8 = list(phq[:8])
        miss8 = sum(1 for x in p8 if x is None)
        if miss8 == 0:
            phq8_score = sum(x for x in p8 if x is not None)
        elif miss8 == 1:
            phq8_score = round_half_up(sum(x for x in p8 if x is not None), 7, 8)
            phq8_prorated = True
        if phq[0] is not None and phq[1] is not None:
            phq2_score = phq[0] + phq[1]

        if is_phq9:
            i9 = phq[8]
            if i9 is not None and i9 >= 1:
                item9_alert = True
                bitmask |= 16
            if i9 is None:
                item9_missing_blocked = True
            else:
                miss9 = sum(1 for x in phq if x is None)
                if miss9 == 0:
                    phq9_score = sum(x for x in phq if x is not None)
                elif miss9 <= 2:
                    phq9_score = round_half_up(sum(x for x in phq if x is not None), 9 - miss9, 9)
                    phq9_prorated = True
                    bitmask |= 8

            p1 = phq[0] if phq[0] is not None else 0
            p2 = phq[1] if phq[1] is not None else 0
            dsm_nuclear = (p1 >= 2) or (p2 >= 2)
            if phq9_score is not None and phq9_score >= 10:
                if not dsm_nuclear:
                    dsm_somatic_only_flag = True
                n_sym = sum(1 for x in p8 if x is not None and x >= 2) + (1 if (i9 is not None and i9 >= 1) else 0)
                dsm_mds_algo = dsm_nuclear and (n_sym >= 5)
        elif phq8_prorated:
            bitmask |= 8

    gad7_score: Optional[int] = None
    gad2_score: Optional[int] = None
    gad7_prorated = False
    if gad is not None:
        missg = sum(1 for x in gad if x is None)
        if missg == 0:
            gad7_score = sum(x for x in gad if x is not None)
        elif missg == 1:
            gad7_score = round_half_up(sum(x for x in gad if x is not None), 6, 7)
            gad7_prorated = True
            bitmask |= 8
        if gad[0] is not None and gad[1] is not None:
            gad2_score = gad[0] + gad[1]

    ads16 = (phq9_score + gad7_score) if (phq9_score is not None and gad7_score is not None) else None
    ads15 = (phq8_score + gad7_score) if (phq8_score is not None and gad7_score is not None) else None

    k_total = (len(phq) if phq is not None else 0) + (len(gad) if gad is not None else 0)
    min_sec = 25 if k_total >= 15 else (14 if k_total == 9 else 11)
    if k_total > 0 and (total_sec < min_sec or median_rt_ms < 1100 or pct_fast > 0.45):
        bitmask |= 1

    all_vals = [x for x in (list(phq or []) + list(gad or [])) if x is not None]
    max_nz_run = 0
    cur_run = 0
    prev_v = -1
    for v in all_vals:
        if v > 0 and v == prev_v:
            cur_run += 1
        elif v > 0:
            cur_run = 1
        else:
            cur_run = 0
        prev_v = v
        if cur_run > max_nz_run:
            max_nz_run = cur_run
    nz_thresh = 14 if k_total >= 15 else k_total
    if k_total > 0 and len(all_vals) >= nz_thresh and max_nz_run >= nz_thresh:
        bitmask |= 2

    inc = False
    if phq is not None and phq[0] is not None and phq[1] is not None and abs(phq[0] - phq[1]) >= 3:
        inc = True
    if gad is not None and gad[1] is not None and gad[2] is not None and abs(gad[1] - gad[2]) >= 3:
        inc = True
    if inc:
        bitmask |= 4

    if item9_missing_blocked:
        bitmask |= 32
    if dsm_somatic_only_flag:
        bitmask |= 64

    p_ref = phq9_score if phq9_score is not None else phq8_score
    quad = None
    if p_ref is not None and gad7_score is not None:
        if p_ref < 10 and gad7_score < 10:
            quad = "Q1_Sin_malestar"
        elif p_ref >= 10 and gad7_score < 10:
            quad = "Q2_Depresion_pura"
        elif p_ref < 10 and gad7_score >= 10:
            quad = "Q3_Ansiedad_pura"
        else:
            quad = "Q4_Comorbilidad_mixta"

    long_phq = None
    if phq_t1 is not None and phq9_score is not None:
        lp = calc_longitudinal_change(phq_t1, phq9_score, "phq9", days_between)
        lp.pop("scale", None)
        long_phq = lp

    out: Dict[str, Any] = {
        "status": "OK",
        "phq9_score": phq9_score,
        "phq9_band": _band_phq(phq9_score),
        "phq9_prorated": phq9_prorated,
        "phq8_score": phq8_score,
        "phq8_band": _band_phq(phq8_score),
        "phq8_prorated": phq8_prorated,
        "phq2_score": phq2_score,
        "gad7_score": gad7_score,
        "gad7_band": _band_gad(gad7_score),
        "gad7_prorated": gad7_prorated,
        "gad2_score": gad2_score,
        "phq_ads16_score": ads16,
        "phq_ads16_band": _band_ads(ads16),
        "phq_ads15_score": ads15,
        "phq_ads15_band": _band_ads(ads15),
        "quadrant": quad,
        "item9_alert": item9_alert,
        "item9_missing_blocked": item9_missing_blocked,
        "dsm_nuclear_present": dsm_nuclear,
        "dsm_mds_algorithm": dsm_mds_algo,
        "dsm_somatic_only_flag": dsm_somatic_only_flag,
        "validity_bitmask": bitmask,
        "promis_t_phq9": PROSETTA_PHQ9_T.get(phq9_score) if phq9_score is not None else None,
        "promis_t_gad7": PROSETTA_GAD7_T.get(gad7_score) if gad7_score is not None else None,
        "eap_theta_phq9_pe25": EAP_PHQ9_PE25[phq9_score][0] if phq9_score is not None else None,
        "eap_se_phq9_pe25": EAP_PHQ9_PE25[phq9_score][1] if phq9_score is not None else None,
        "eap_theta_gad7_nhis": EAP_GAD7_NHIS[gad7_score][0] if gad7_score is not None else None,
        "eap_se_gad7_nhis": EAP_GAD7_NHIS[gad7_score][1] if gad7_score is not None else None,
        "longitudinal_phq9": long_phq,
    }

    if stratum_phq and phq9_score is not None:
        out["norm_phq9"] = lookup_norm("phq9", phq9_score, stratum_phq)
    if stratum_gad and gad7_score is not None:
        out["norm_gad7"] = lookup_norm("gad7", gad7_score, stratum_gad)
    if include_crisis_lines and item9_alert:
        out["crisis_protocol"] = _load_crisis_lines()

    return out


def build_fhir_observation_bundle(scored: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a zero-PII HL7 FHIR R4 Bundle of LOINC-coded Observations from a scored PHQ/GAD dict."""
    entries: List[Dict[str, Any]] = []

    def add_obs(code: str, display: str, val: Optional[int], note: Optional[str] = None) -> None:
        if val is None:
            return
        obs: Dict[str, Any] = {
            "resourceType": "Observation",
            "status": "final",
            "category": [{
                "coding": [{
                    "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                    "code": "survey",
                    "display": "Survey",
                }]
            }],
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": code,
                    "display": display,
                }]
            },
            "valueInteger": int(val),
        }
        if note:
            obs["interpretation"] = [{"text": note}]
        entries.append({"resource": obs})

    add_obs("44261-6", "Patient Health Questionnaire 9 item (PHQ-9) total score [Reported]", scored.get("phq9_score"), scored.get("phq9_band"))
    add_obs("94328-2", "Patient Health Questionnaire 8 item (PHQ-8) total score [Reported]", scored.get("phq8_score") if scored.get("phq9_score") is None else None, scored.get("phq8_band"))
    add_obs("70274-6", "Generalized anxiety disorder 7 item (GAD-7) total score [Reported.PHQ]", scored.get("gad7_score"), scored.get("gad7_band"))
    if scored.get("item9_alert"):
        entries.append({
            "resource": {
                "resourceType": "DetectedIssue",
                "status": "final",
                "severity": "high",
                "code": {"coding": [{"system": "http://loinc.org", "code": "44260-8", "display": "Thoughts that you would be better off dead, or of hurting yourself [PHQ-9]"}]},
                "detail": "PHQ-9 Item 9 >= 1 detected. Immediate direct clinical safety screening required.",
            }
        })

    return {
        "resourceType": "Bundle",
        "type": "collection",
        "meta": {"profile": ["https://somosbivec.com/test-phq-gad-es/archivos/loinc_mapping.json"]},
        "entry": entries,
    }


_MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none", "-", ".", "missing", "s/d", "nr"}


def _parse_03(val: Any) -> Optional[int]:
    if val is None or isinstance(val, bool):
        return None
    s = str(val).strip()
    if s.lower() in _MISSING_TOKENS:
        return None
    try:
        fv = float(s.replace(",", "."))
    except ValueError:
        return -1
    if not math.isfinite(fv) or fv != math.floor(fv):
        return -1
    return int(fv)


def score_phq_gad_csv(in_path: str, out_path: str, stratum_phq: str = "CALI_UNIV_selfreport", stratum_gad: str = "CALI_UNIV_selfreport") -> int:
    """Batch-score a CSV with PHQ1..PHQ9 (or PHQ1..PHQ8) and/or GAD1..GAD7 columns."""
    with open(in_path, "r", encoding="utf-8-sig", newline="") as fin:
        reader = csv.DictReader(fin)
        if not reader.fieldnames:
            raise ValueError("Input CSV has no header row.")
        fset = set(reader.fieldnames)
        has_phq9 = all(f"PHQ{i}" in fset for i in range(1, 10))
        has_phq8 = all(f"PHQ{i}" in fset for i in range(1, 9))
        has_gad7 = all(f"GAD{i}" in fset for i in range(1, 8))
        if not (has_phq8 or has_gad7):
            raise ValueError("CSV must contain PHQ1..PHQ8/PHQ9 and/or GAD1..GAD7 columns.")

        extra_cols = [
            "PHQ9_Total", "PHQ9_Banda", "PHQ9_Percentil", "PHQ9_PROMIS_T", "Item9_Alerta",
            "PHQ8_Total", "GAD7_Total", "GAD7_Banda", "GAD7_Percentil", "GAD7_PROMIS_T",
            "PHQ_ADS16_Total", "PHQ_ADS16_Banda", "Cuadrante", "Bitmask_Validez",
        ]
        out_fields = list(reader.fieldnames) + [c for c in extra_cols if c not in reader.fieldnames]
        rows = []
        for row in reader:
            phq_vec = [_parse_03(row.get(f"PHQ{i}")) for i in range(1, 10 if has_phq9 else 9)] if has_phq8 else None
            gad_vec = [_parse_03(row.get(f"GAD{i}")) for i in range(1, 8)] if has_gad7 else None
            sc = score_phq_gad(phq=phq_vec, gad=gad_vec, stratum_phq=stratum_phq, stratum_gad=stratum_gad)
            out_row = dict(row)
            out_row["PHQ9_Total"] = "" if sc.get("phq9_score") is None else sc["phq9_score"]
            out_row["PHQ9_Banda"] = sc.get("phq9_band") or ""
            out_row["PHQ9_Percentil"] = sc.get("norm_phq9", {}).get("percentile_midrank", "")
            out_row["PHQ9_PROMIS_T"] = "" if sc.get("promis_t_phq9") is None else sc["promis_t_phq9"]
            out_row["Item9_Alerta"] = 1 if sc.get("item9_alert") else 0
            out_row["PHQ8_Total"] = "" if sc.get("phq8_score") is None else sc["phq8_score"]
            out_row["GAD7_Total"] = "" if sc.get("gad7_score") is None else sc["gad7_score"]
            out_row["GAD7_Banda"] = sc.get("gad7_band") or ""
            out_row["GAD7_Percentil"] = sc.get("norm_gad7", {}).get("percentile_midrank", "")
            out_row["GAD7_PROMIS_T"] = "" if sc.get("promis_t_gad7") is None else sc["promis_t_gad7"]
            out_row["PHQ_ADS16_Total"] = "" if sc.get("phq_ads16_score") is None else sc["phq_ads16_score"]
            out_row["PHQ_ADS16_Banda"] = sc.get("phq_ads16_band") or ""
            out_row["Cuadrante"] = sc.get("quadrant") or ""
            out_row["Bitmask_Validez"] = sc.get("validity_bitmask", "")
            rows.append(out_row)

    with open(out_path, "w", encoding="utf-8", newline="") as fout:
        writer = csv.DictWriter(fout, fieldnames=out_fields)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def score_phq9(responses: Sequence[Optional[int]], **kwargs: Any) -> Dict[str, Any]:
    """Convenience wrapper around score_phq_gad(phq=responses, ...) for standalone PHQ-9 scoring."""
    return score_phq_gad(phq=responses, **kwargs)



"""
bivec_psychometrics.network_safety — Zero-text, zero-PII deterministic metrics for
hybrid support network health, circadian coverage gaps, crisis geo-routing (22
jurisdictions), and the BIVEC-PSY v1.0 open risk taxonomy.

Risk-flag thresholds are heuristic reference points without external validation.

Scope notice: Purely descriptive socio-technical and routing utility (0 raw text,
0 PII). Never constitutes clinical diagnosis, individual profiling, or legal
compliance certification.
"""
from __future__ import annotations

import importlib.resources as res
import json
import math
from collections import Counter
from functools import lru_cache
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .catalog import get_crisis_lines

# Alias map so common country names or 3-letter variants resolve cleanly
_COUNTRY_ALIASES: Dict[str, str] = {
    "ARG": "AR", "ARGENTINA": "AR",
    "BOL": "BO", "BOLIVIA": "BO",
    "CHL": "CL", "CHILE": "CL",
    "COL": "CO", "COLOMBIA": "CO",
    "CRI": "CR", "COSTA RICA": "CR",
    "CUB": "CU", "CUBA": "CU",
    "DOM": "DO", "REPUBLICA DOMINICANA": "DO", "REPÚBLICA DOMINICANA": "DO",
    "ECU": "EC", "ECUADOR": "EC",
    "ESP": "ES", "ESPANA": "ES", "ESPAÑA": "ES",
    "GNQ": "GQ", "GUINEA ECUATORIAL": "GQ",
    "GTM": "GT", "GUATEMALA": "GT",
    "HND": "HN", "HONDURAS": "HN",
    "MEX": "MX", "MEXICO": "MX", "MÉXICO": "MX",
    "NIC": "NI", "NICARAGUA": "NI",
    "PAN": "PA", "PANAMA": "PA", "PANAMÁ": "PA",
    "PER": "PE", "PERU": "PE", "PERÚ": "PE",
    "PRI": "PR", "PUERTO RICO": "PR",
    "PRY": "PY", "PARAGUAY": "PY",
    "SLV": "SV", "EL SALVADOR": "SV",
    "USA": "US", "EEUU": "US", "ESTADOS UNIDOS": "US",
    "URY": "UY", "URUGUAY": "UY",
    "VEN": "VE", "VENEZUELA": "VE",
    "INTL": "INT", "INTERNACIONAL": "INT",
}


@lru_cache(maxsize=1)
def get_bivec_psy_standard() -> Dict[str, Any]:
    """Return the canonical BIVEC-PSY v1.0 specification JSON (BIVEC-01..BIVEC-08)."""
    data_file = res.files("bivec_psychometrics.data").joinpath("bivec_psy_standard.json")
    return json.loads(data_file.read_text(encoding="utf-8"))


def _compute_crisis_validation_summary(countries: List[Dict[str, Any]]) -> Dict[str, Any]:
    verified_24_7 = 0
    limited_hours = 0
    source_conflict = 0
    pending = 0
    emergency_only = 0
    for c in countries:
        if str(c.get("iso", "")).upper() == "INT":
            continue
        lines = c.get("lines") or []
        if not lines:
            emergency_only += 1
            continue
        statuses = {str(l.get("status", "")).lower() for l in lines}
        hour_types = {str((l.get("hours") or {}).get("type", "")).lower() for l in lines}
        if "conflicto" in statuses:
            source_conflict += 1
        elif "pendiente" in statuses:
            pending += 1
        elif "24_7" in hour_types:
            verified_24_7 += 1
        else:
            limited_hours += 1
    return {
        "status": "editorial_source_audit_2027_01",
        "national_jurisdictions": verified_24_7 + limited_hours + source_conflict + pending + emergency_only,
        "verified_24_7": verified_24_7,
        "limited_hours": limited_hours,
        "source_conflict": source_conflict,
        "pending": pending,
        "emergency_only": emergency_only,
        "resident_corroborated": 0,
        "commercial_clean": True,
        "volunteer_cc_by_nc_mixed": False,
    }


def route_crisis_by_country(country_iso: Optional[str] = None) -> Dict[str, Any]:
    """
    Deterministic geo-routing for Spanish crisis helplines across 22 national jurisdictions + INT.
    Preserves v2.0.0 per-line hours, status, source_url, and honest validation_summary.
    Never returns US 988 for non-US/PR countries; falls back safely to INT (findahelpline.com).
    """
    payload = get_crisis_lines()
    countries = payload.get("countries", [])
    by_iso = {c["iso"].upper(): c for c in countries}

    raw_key = (str(country_iso) if country_iso is not None else "INT").strip().upper()
    norm_iso = _COUNTRY_ALIASES.get(raw_key, raw_key)
    matched = by_iso.get(norm_iso)
    is_fallback = False
    if matched is None:
        matched = by_iso.get(
            "INT",
            {"iso": "INT", "country": "Otro país", "line": "Emergencias de tu país o directorio findahelpline.com", "emergency": None, "lines": []},
        )
        is_fallback = True
    elif matched["iso"] == "INT" and (country_iso is None or raw_key in ("", "INT", "INTL", "INTERNACIONAL")):
        is_fallback = True

    national_count = sum(1 for c in countries if str(c.get("iso", "")).upper() != "INT")
    return {
        "requested_country": str(country_iso) if country_iso is not None else "INT",
        "matched_iso": matched["iso"],
        "country": matched["country"],
        "helpline": matched["line"],
        "emergency": matched.get("emergency"),
        "timezone": matched.get("timezone"),
        "lines": matched.get("lines", []),
        "fallback_url": payload.get("fallback_url", "https://findahelpline.com/"),
        "schema_version": payload.get("schema_version", "2.0.0"),
        "verified_at": payload.get("verified_at") or payload.get("updated_on"),
        "is_fallback": is_fallback,
        "total_jurisdictions_supported": national_count,
        "us_988_forbidden_for_country": matched["iso"] not in ("US", "PR"),
        "validation_summary": _compute_crisis_validation_summary(countries),
        "disclaimer": payload.get("disclaimer", ""),
        "standard_ref": "BIVEC-03",
    }


def gini_coefficient(values: Sequence[float]) -> float:
    """Compute the exact sample Gini coefficient on finite non-negative counts/weights."""
    xs: List[float] = []
    for v in values:
        if v is None or isinstance(v, bool):
            continue
        fv = float(v)
        if math.isfinite(fv) and fv >= 0.0:
            xs.append(fv)
    xs.sort()
    n = len(xs)
    total = sum(xs)
    if n == 0 or total <= 0.0 or not math.isfinite(total):
        return 0.0
    weighted_sum = sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(xs))
    return round(weighted_sum / (n * total), 4)


def analyze_support_network_health(
    events: Iterable[Dict[str, Any]],
    crisis_window_hours: Tuple[int, ...] = (0, 1, 2, 3, 4, 5),
    short_word_threshold: int = 15,
) -> Dict[str, Any]:
    """
    Zero-text, zero-PII deterministic analyzer of support network concentration,
    nocturnal coverage gaps, short-message orphan risk, and distress sedimentation.

    Each event dict must contain ONLY non-PII metadata:
      - author_hash: str (irreversible salted hash; never a username or real name)
      - hour_local: int (0..23)
      - channel_type: 'chat' | 'crisis_open' | 'crisis_reply' | 'ai_support'
      - word_count: int (optional, >= 0)
      - thread_id: str (optional, for linking crisis_open <-> crisis_reply)
    """
    valid_types = {"chat", "crisis_open", "crisis_reply", "ai_support"}
    window_set = {int(h) % 24 for h in crisis_window_hours}

    chat_counts: Counter[str] = Counter()
    reply_counts: Counter[str] = Counter()
    crisis_open_hours: Counter[int] = Counter()
    crisis_reply_hours: Counter[int] = Counter()
    ai_hours: Counter[int] = Counter()

    thread_open: Dict[str, Tuple[int, int]] = {}
    thread_replied: set[str] = set()

    n_chat = 0
    n_refuge = 0
    n_ai = 0
    total_openings = 0
    short_openings = 0
    ai_word_counts: List[int] = []
    open_word_counts: List[int] = []
    processed = 0

    for idx, ev in enumerate(events):
        if not isinstance(ev, dict):
            raise ValueError(f"Event at index {idx} must be a dict.")
        ct = str(ev.get("channel_type", "")).strip()
        if ct not in valid_types:
            raise ValueError(f"Invalid channel_type '{ct}' at index {idx}. Expected one of {sorted(valid_types)}.")
        author = str(ev.get("author_hash", "")).strip()
        if not author:
            raise ValueError(f"Missing author_hash at index {idx}.")
        raw_hour = ev.get("hour_local", 0)
        if raw_hour is None:
            raw_hour = 0
        if isinstance(raw_hour, bool) or not isinstance(raw_hour, (int, float)) or not math.isfinite(raw_hour):
            raise ValueError(f"Invalid hour_local at index {idx}.")
        hour = int(raw_hour) % 24
        raw_wc = ev.get("word_count", 0)
        if raw_wc is None:
            raw_wc = 0
        if isinstance(raw_wc, bool) or not isinstance(raw_wc, (int, float)) or not math.isfinite(raw_wc):
            raise ValueError(f"Invalid word_count at index {idx}.")
        wc = max(0, int(raw_wc))
        tid = ev.get("thread_id")
        processed += 1

        if ct == "chat":
            n_chat += 1
            chat_counts[author] += 1
        elif ct == "crisis_open":
            n_refuge += 1
            total_openings += 1
            crisis_open_hours[hour] += 1
            open_word_counts.append(wc)
            if wc <= short_word_threshold:
                short_openings += 1
            if tid is not None:
                thread_open[str(tid)] = (hour, wc)
        elif ct == "crisis_reply":
            n_refuge += 1
            reply_counts[author] += 1
            crisis_reply_hours[hour] += 1
            if tid is not None:
                thread_replied.add(str(tid))
        elif ct == "ai_support":
            n_refuge += 1
            n_ai += 1
            ai_hours[hour] += 1
            ai_word_counts.append(wc)

    g_chat = gini_coefficient(list(chat_counts.values()))
    g_reply = gini_coefficient(list(reply_counts.values()))

    tot_rep = sum(reply_counts.values())
    sorted_rep = sorted(reply_counts.values(), reverse=True)
    n_caregivers = len(sorted_rep)
    k1 = max(1, math.ceil(n_caregivers * 0.01)) if n_caregivers else 0
    k10 = max(1, math.ceil(n_caregivers * 0.10)) if n_caregivers else 0
    top1_share = round(sum(sorted_rep[:k1]) / tot_rep, 4) if tot_rep else 0.0
    top10_share = round(sum(sorted_rep[:k10]) / tot_rep, 4) if tot_rep else 0.0

    mad_dem = (sum(crisis_open_hours[h] for h in window_set) / total_openings) if total_openings else 0.0
    mad_sup = (sum(crisis_reply_hours[h] for h in window_set) / tot_rep) if tot_rep else 0.0
    mad_ai = (sum(ai_hours[h] for h in window_set) / n_ai) if n_ai else 0.0
    mad_ratio = round(mad_sup / mad_dem, 4) if mad_dem > 0 else None

    n_threads = len(thread_open)
    orphans = [tid for tid in thread_open if tid not in thread_replied]
    orphan_rate = round(len(orphans) / n_threads, 4) if n_threads else 0.0
    short_share = round(short_openings / total_openings, 4) if total_openings else 0.0
    sedimentation = round(n_refuge / n_chat, 4) if n_chat > 0 else None

    # Poisson counterfactual: if 50% of Top 1% caregivers burn out
    shock_orphan_rate: Optional[float] = None
    if 0.0 < orphan_rate < 1.0 and top1_share > 0.0:
        lam0 = -math.log(orphan_rate)
        lam1 = lam0 * max(0.0, 1.0 - 0.5 * top1_share)
        shock_orphan_rate = round(math.exp(-lam1), 4)

    flags: List[Dict[str, str]] = []
    if top10_share >= 0.65 or g_reply >= 0.75:
        flags.append({
            "flag": "HUB_BURNOUT_FRAGILITY",
            "bivec_code": "BIVEC-08",
            "detail": f"Top 10% caregivers sustain {top10_share*100:.1f}% of replies (Gini={g_reply:.4f}).",
        })
    if mad_ratio is not None and mad_ratio < 0.70:
        flags.append({
            "flag": "NOCTURNAL_ORPHAN_GAP",
            "bivec_code": "BIVEC-04",
            "detail": f"Nocturnal supply/demand ratio is {mad_ratio:.2f}x (<0.70x threshold).",
        })
    if orphan_rate >= 0.15:
        flags.append({
            "flag": "HIGH_ORPHAN_ABANDONMENT_RISK",
            "bivec_code": "BIVEC-07",
            "detail": f"{orphan_rate*100:.1f}% of crisis openings received zero replies.",
        })
    if short_share >= 0.25:
        flags.append({
            "flag": "TELEGRAPH_SHORT_MESSAGE_BLINDSPOT",
            "bivec_code": "BIVEC-04",
            "detail": f"{short_share*100:.1f}% of crisis openings are <= {short_word_threshold} words.",
        })
    if sedimentation is not None and sedimentation >= 0.10:
        flags.append({
            "flag": "DISTRESS_SEDIMENTATION_ALERT",
            "bivec_code": "BIVEC-08",
            "detail": f"Refuge-to-chat ratio reached {sedimentation*100:.2f}% (>=10% contraction threshold).",
        })

    return {
        "schema_version": "1.2.0",
        "zero_text_zero_pii": True,
        "events_processed": processed,
        "counts": {
            "chat_messages": n_chat,
            "refuge_messages": n_refuge,
            "crisis_openings": total_openings,
            "crisis_replies": tot_rep,
            "ai_support_messages": n_ai,
            "unique_chat_users": len(chat_counts),
            "unique_caregivers": n_caregivers,
            "tracked_threads": n_threads,
            "orphan_threads": len(orphans),
        },
        "metrics": {
            "gini_chat": g_chat,
            "gini_crisis_replies": g_reply,
            "top1_reply_share": top1_share,
            "top10_reply_share": top10_share,
            "madrugada_demand_share": round(mad_dem, 4),
            "madrugada_supply_share": round(mad_sup, 4),
            "madrugada_ai_share": round(mad_ai, 4),
            "madrugada_supply_demand_ratio": mad_ratio,
            "orphan_rate": orphan_rate,
            "short_opening_share": short_share,
            "distress_sedimentation_ratio": sedimentation,
            "projected_orphan_rate_if_50pct_top1_burnout": shock_orphan_rate,
        },
        "risk_flags": flags,
        "validation_status": "heuristic_unvalidated",
        "empirical_reference": None,
        "scope_disclaimer": (
            "Métricas socio-técnicas descriptivas a nivel de red/comunidad (0 texto, 0 PII). "
            "No constituyen diagnóstico clínico individual ni certificación legal."
        ),
    }

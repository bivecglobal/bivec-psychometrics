"""
bivec_psychometrics.network_safety — Zero-text, zero-PII deterministic metrics for
hybrid support network health, circadian coverage gaps, crisis geo-routing (22
jurisdictions), and the BIVEC-PSY v1.0 open risk taxonomy.

Empirical baselines calibrated on the FLACSO Ecuador study of 216,206 anonymized
messages across 104 continuous weeks (Imbaquingo Castro, 2026).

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

FLACSO_REFERENCE_BASELINES: Dict[str, Any] = {
    "source": "Imbaquingo Castro (2026) — FLACSO Ecuador (216,206 msgs, 104 weeks, N=2,694)",
    "gini_daily_chat": 0.9245,
    "top1_crisis_reply_share": 0.4242,
    "top10_crisis_reply_share": 0.7056,
    "madrugada_00_05_demand_share": 0.137,
    "madrugada_00_05_supply_share": 0.079,
    "madrugada_00_05_supply_demand_ratio": 0.577,
    "madrugada_00_05_lt60m_rate": 0.042,
    "orphan_thread_rate": 0.1786,
    "orphan_median_words": 12.0,
    "answered_median_words": 101.0,
    "ai_channel_median_words": 8.0,
    "retention_supported_days": 59.4,
    "retention_orphan_days": 27.8,
    "distress_sedimentation_q1_2024": 0.0183,
    "distress_sedimentation_peak_q2_2025": 0.1670,
}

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


def route_crisis_by_country(country_iso: Optional[str] = None) -> Dict[str, Any]:
    """
    Deterministic geo-routing for Spanish crisis helplines across all 22 jurisdictions.
    Never returns US 988 for non-US/PR countries; falls back safely to INT (findahelpline.com).
    """
    payload = get_crisis_lines()
    countries = payload.get("countries", [])
    by_iso = {c["iso"].upper(): c for c in countries}

    raw_key = (country_iso or "INT").strip().upper()
    norm_iso = _COUNTRY_ALIASES.get(raw_key, raw_key)
    matched = by_iso.get(norm_iso)
    is_fallback = False
    if matched is None:
        matched = by_iso.get("INT", {"iso": "INT", "country": "Internacional", "line": "findahelpline.com"})
        is_fallback = True

    return {
        "requested_country": country_iso or "INT",
        "matched_iso": matched["iso"],
        "country": matched["country"],
        "helpline": matched["line"],
        "is_fallback": is_fallback,
        "total_jurisdictions_supported": len(countries),
        "us_988_forbidden_for_country": matched["iso"] not in ("US", "PR"),
        "disclaimer": payload.get("disclaimer", ""),
        "standard_ref": "BIVEC-03",
    }


def gini_coefficient(values: Sequence[float]) -> float:
    """Compute the exact sample Gini coefficient on non-negative counts/weights."""
    xs = sorted(float(v) for v in values if v is not None and float(v) >= 0.0)
    n = len(xs)
    total = sum(xs)
    if n == 0 or total <= 0.0:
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
        hour = int(ev.get("hour_local", 0)) % 24
        wc = max(0, int(ev.get("word_count", 0) or 0))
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
        "empirical_reference": FLACSO_REFERENCE_BASELINES,
        "scope_disclaimer": (
            "Métricas socio-técnicas descriptivas a nivel de red/comunidad (0 texto, 0 PII). "
            "No constituyen diagnóstico clínico individual ni certificación legal."
        ),
    }

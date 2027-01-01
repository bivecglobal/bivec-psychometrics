"""
bivec_psychometrics.extra_scales — Deterministic 0-PII scorers for:
- Rosenberg Self-Esteem Scale (RSES-10, Spanish validation Martín-Albo et al., 2007)
- Copenhagen Burnout Inventory (CBI-19-ES, Kristensen et al., 2005; Molinero Ruiz et al., 2013)
- Holland Vocational Interests (O*NET Mini-IP 30 items, RIASEC)
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Sequence


def _round_half_up_1(val: float) -> float:
    return float(Decimal(str(val)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def score_rosenberg(responses: Sequence[int]) -> Dict[str, Any]:
    """Deterministically score the 10-item Rosenberg Self-Esteem Scale (1..4)."""
    if len(responses) != 10:
        raise ValueError("Rosenberg RSES-10 requires exactly 10 integer responses (1..4).")
    rev_idx = {2, 4, 7, 8, 9}  # 0-based indices for items 3, 5, 8, 9, 10
    scored: List[int] = []
    pos_sum = 0
    neg_sum = 0
    for i, raw in enumerate(responses):
        if not isinstance(raw, int) or isinstance(raw, bool) or raw < 1 or raw > 4:
            raise ValueError(f"Item {i + 1} must be an integer between 1 and 4.")
        val = (5 - raw) if i in rev_idx else raw
        scored.append(val)
        if i in rev_idx:
            neg_sum += val
        else:
            pos_sum += val
    total = sum(scored)
    if total >= 30:
        level = "Autoestima elevada (30-40)"
    elif total >= 26:
        level = "Autoestima media (26-29)"
    else:
        level = "Autoestima baja (10-25)"
    return {
        "instrument_id": "rses-10-es-1.0",
        "total": total,
        "range": [10, 40],
        "positive_items_sum": pos_sum,
        "inverted_items_sum": neg_sum,
        "level": level,
        "scored_items": scored,
    }


def score_cbi19(responses: Sequence[Optional[int]], include_client: bool = True) -> Dict[str, Any]:
    """Deterministically score CBI-19 (19 items, or 13 items when include_client=False).
    Accepts either 1..5 Likert values (mapped to 0, 25, 50, 75, 100) or 0..100 values directly.
    Item 13 (0-based index 12, wb7: 'enough energy for family and friends during leisure time')
    is the sole reverse-scored item per Kristensen et al. (2005) and Molinero Ruiz et al. (2013).
    """
    if len(responses) not in (13, 19):
        raise ValueError(f"CBI-19 requires 13 or 19 responses (got {len(responses)}).")
    if include_client and len(responses) < 19:
        include_client = False

    non_null = [v for v in responses if v is not None]
    for v in non_null:
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError(f"Invalid CBI response value: {v}. Use int 1..5 or 0/25/50/75/100.")
    is_pct_scale = bool(non_null) and all(v in (0, 25, 50, 75, 100) for v in non_null)
    is_likert_scale = bool(non_null) and all(1 <= v <= 5 for v in non_null)
    if non_null and not (is_pct_scale or is_likert_scale):
        raise ValueError(
            "Mixed or invalid CBI-19 scale detected. Provide all responses consistently in 1..5 Likert OR 0/25/50/75/100."
        )

    def to_100(v: Optional[int], rev: bool = False) -> Optional[float]:
        if v is None:
            return None
        base = float(v) if is_pct_scale else float((v - 1) * 25)
        return 100.0 - base if rev else base

    pb_vals = [to_100(responses[i]) for i in range(0, 6)]
    wb_vals = [to_100(responses[i], rev=(i == 12)) for i in range(6, 13)]
    cb_vals = [to_100(responses[i]) for i in range(13, 19)] if include_client else []

    def mean_sub(vals: List[Optional[float]], min_valid: int) -> Optional[float]:
        ok = [x for x in vals if x is not None]
        if len(ok) < min_valid:
            return None
        return _round_half_up_1(sum(ok) / len(ok))

    def band(score: Optional[float]) -> Optional[str]:
        if score is None:
            return None
        if score >= 75.0:
            return "Alto / Severo (>= 75)"
        if score >= 50.0:
            return "Moderado (50-74.9)"
        return "Bajo (< 50)"

    pb = mean_sub(pb_vals, 3)
    wb = mean_sub(wb_vals, 4)
    cb = mean_sub(cb_vals, 3) if include_client else None
    return {
        "instrument_id": "cbi-19-es-1.0",
        "scores": {"PB": pb, "WB": wb, "CB": cb},
        "bands": {"PB": band(pb), "WB": band(wb), "CB": band(cb)},
        "safety_alert_pb75": bool(pb is not None and pb >= 75.0),
        "note": "CBI-19 subscales (0-100) are interpreted independently without a global sum.",
    }


def score_holland(responses: Sequence[int]) -> Dict[str, Any]:
    """Deterministically score the 30-item O*NET Mini-IP Holland RIASEC inventory (1..5)."""
    if len(responses) != 30:
        raise ValueError("Holland Mini-IP requires exactly 30 integer responses (1..5).")
    dims = ["R", "I", "A", "S", "E", "C"]
    totals = {d: 0 for d in dims}
    for i, raw in enumerate(responses):
        if not isinstance(raw, int) or isinstance(raw, bool) or raw < 1 or raw > 5:
            raise ValueError(f"Item {i + 1} must be an integer between 1 and 5.")
        totals[dims[i % 6]] += raw
    ordered = sorted(dims, key=lambda d: (-totals[d], dims.index(d)))
    return {
        "instrument_id": "onet-mini-ip-es-1.0",
        "scores": totals,
        "range_per_scale": [5, 25],
        "holland_code_3": "".join(ordered[:3]),
        "ranking": ordered,
    }

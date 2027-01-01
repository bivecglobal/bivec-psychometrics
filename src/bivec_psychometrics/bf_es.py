"""
bivec_psychometrics.bf_es — Deterministic Big Five (BF-ES / IPIP-NEO-120) Scorer.
Exact parity with BIVEC Open Lab Manual Tecnico BF-ES v1.3.0 (DOI: 10.5281/zenodo.25072172).
Items: IPIP-NEO-120 (public domain CC0 1.0; Johnson, 2014). Code: MIT License.
"""
from __future__ import annotations

import csv
import math
import statistics
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

NEG_ITEMS = frozenset({
    9, 19, 24, 30, 39, 40, 48, 49, 51, 53, 54, 60, 62, 67, 68, 69, 70, 73, 74, 75,
    78, 79, 80, 81, 83, 84, 85, 88, 89, 90, 92, 94, 96, 97, 98, 99, 100, 101, 102,
    103, 104, 105, 106, 107, 108, 109, 110, 111, 113, 114, 115, 116, 118, 119, 120,
})

FACETS: List[Tuple[str, Tuple[int, int, int, int]]] = [
    ("N1_Ansiedad", (1, 31, 61, 91)),
    ("N2_Enojo", (6, 36, 66, 96)),
    ("N3_Depresion", (11, 41, 71, 101)),
    ("N4_Autoconsciencia", (16, 46, 76, 106)),
    ("N5_Inmoderacion", (21, 51, 81, 111)),
    ("N6_Vulnerabilidad", (26, 56, 86, 116)),
    ("E1_Cordialidad", (2, 32, 62, 92)),
    ("E2_Gregarismo", (7, 37, 67, 97)),
    ("E3_Asertividad", (12, 42, 72, 102)),
    ("E4_NivelActividad", (17, 47, 77, 107)),
    ("E5_BusquedaEmociones", (22, 52, 82, 112)),
    ("E6_Alegria", (27, 57, 87, 117)),
    ("O1_Imaginacion", (3, 33, 63, 93)),
    ("O2_InteresesArtist", (8, 38, 68, 98)),
    ("O3_Emocionalidad", (13, 43, 73, 103)),
    ("O4_Aventura", (18, 48, 78, 108)),
    ("O5_Intelecto", (23, 53, 83, 113)),
    ("O6_Liberalismo", (28, 58, 88, 118)),
    ("A1_Confianza", (4, 34, 64, 94)),
    ("A2_Moralidad", (9, 39, 69, 99)),
    ("A3_Altruismo", (14, 44, 74, 104)),
    ("A4_Cooperacion", (19, 49, 79, 109)),
    ("A5_Modestia", (24, 54, 84, 114)),
    ("A6_Empatia", (29, 59, 89, 119)),
    ("C1_Autoeficacia", (5, 35, 65, 95)),
    ("C2_Orden", (10, 40, 70, 100)),
    ("C3_SentidoDeber", (15, 45, 75, 105)),
    ("C4_OrientacionLogro", (20, 50, 80, 110)),
    ("C5_Autodisciplina", (25, 55, 85, 115)),
    ("C6_Cautela", (30, 60, 90, 120)),
]

DOMAINS: List[Tuple[str, str, List[str]]] = [
    ("N", "PD_N_Neuroticismo", [f[0] for f in FACETS[0:6]]),
    ("E", "PD_E_Extraversion", [f[0] for f in FACETS[6:12]]),
    ("O", "PD_O_Apertura", [f[0] for f in FACETS[12:18]]),
    ("A", "PD_A_Amabilidad", [f[0] for f in FACETS[18:24]]),
    ("C", "PD_C_Responsabilidad", [f[0] for f in FACETS[24:30]]),
]

# Operational convenience-sample reference norms BF-ES v1.3.0 (N = 2,518 across 15 countries; Johnson 2014 archive)
BFES_NORMS: Dict[str, Dict[str, Tuple[float, float]]] = {
    "general": {
        "N": (64.27, 14.42),
        "E": (83.42, 13.09),
        "O": (86.62, 11.17),
        "A": (87.25, 11.65),
        "C": (88.23, 13.73),
    },
    "varones": {
        "N": (61.91, 13.79),
        "E": (83.07, 13.08),
        "O": (85.55, 11.24),
        "A": (85.37, 11.57),
        "C": (87.77, 13.84),
    },
    "mujeres": {
        "N": (67.03, 14.67),
        "E": (83.82, 13.10),
        "O": (87.87, 10.96),
        "A": (89.44, 11.35),
        "C": (88.77, 13.58),
    },
}


def _parse_item(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        if not math.isfinite(val):
            return None
        x = float(val)
    else:
        s = str(val).strip()
        if not s:
            return None
        try:
            x = float(s.replace(",", "."))
        except ValueError:
            return None
    if not math.isfinite(x) or x != math.floor(x):
        return None
    return x if 1.0 <= x <= 5.0 else None


def _round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5 + 1e-12))


def _calc_longstring(raw_vals: Sequence[Optional[float]]) -> Optional[int]:
    best = 0
    cur = 0
    prev: Optional[float] = None
    for v in raw_vals:
        if v is None:
            cur = 0
            prev = None
            continue
        if prev is not None and v == prev:
            cur += 1
        else:
            cur = 1
            prev = v
        if cur > best:
            best = cur
    return best if best > 0 else None


def _t_level(t_val: Optional[float]) -> Optional[str]:
    if t_val is None:
        return None
    if t_val < 35:
        return "Muy bajo"
    if t_val < 45:
        return "Bajo"
    if t_val <= 55:
        return "Promedio"
    if t_val <= 65:
        return "Alto"
    return "Muy alto"


def score_bf_es(
    responses: Union[Sequence[Optional[Union[int, float, str]]], Mapping[str, Any]],
    baremo: str = "general",
) -> Dict[str, Any]:
    """
    Score a single 120-item Big Five BF-ES (IPIP-NEO-120) protocol.

    Parameters
    ----------
    responses : sequence of length 120 (items 1..120 in 1-5 scale, None for missing)
                OR mapping with keys 'i1'..'i120'.
    baremo : 'general', 'varones', or 'mujeres'.
    """
    bkey = baremo.strip().lower()
    if bkey not in BFES_NORMS:
        raise ValueError(f"Unknown baremo '{baremo}'. Choose from: {list(BFES_NORMS.keys())}")
    norm = BFES_NORMS[bkey]

    if isinstance(responses, Mapping):
        raw = [_parse_item(responses.get(f"i{i}")) for i in range(1, 121)]
    else:
        if len(responses) != 120:
            raise ValueError(f"Expected 120 item responses, got {len(responses)}")
        raw = [_parse_item(v) for v in responses]

    proc = [
        (6.0 - v if (v is not None and idx in NEG_ITEMS) else v)
        for idx, v in enumerate(raw, start=1)
    ]

    facets: Dict[str, Optional[int]] = {}
    for fname, indices in FACETS:
        vals = [proc[i - 1] for i in indices if proc[i - 1] is not None]
        facets[fname] = _round_half_up((sum(vals) / len(vals)) * 4.0) if len(vals) >= 3 else None

    domains: Dict[str, Dict[str, Any]] = {}
    for code, pd_col, fnames in DOMAINS:
        fvals = [facets[f] for f in fnames if facets[f] is not None]
        pd = _round_half_up((sum(fvals) / len(fvals)) * 6.0) if len(fvals) >= 5 else None
        if pd is not None:
            mean_ref, sd_ref = norm[code]
            pomp = round(((pd - 24.0) / 96.0) * 100.0, 2)
            t_score = round(50.0 + 10.0 * ((pd - mean_ref) / sd_ref), 2)
        else:
            pomp = None
            t_score = None
        domains[code] = {
            "column": pd_col,
            "raw_score": pd,
            "pomp": pomp,
            "t_score": t_score,
            "level": _t_level(t_score),
        }

    valid_raw = [v for v in raw if v is not None]
    omissions = 120 - len(valid_raw)
    ls = _calc_longstring(raw)
    irv = round(statistics.stdev(valid_raw), 3) if len(valid_raw) >= 2 else None
    is_valid = (
        omissions <= 10
        and ls is not None
        and ls <= 15
        and irv is not None
        and 0.25 <= irv <= 1.60
    )

    return {
        "instrument_id": "bf-es-1.3",
        "baremo": bkey,
        "norm_note": "Baremo operativo de muestra de conveniencia hispanohablante (N = 2.518 en 15 países; Johnson, 2014). Uso de investigación, orientación y docencia; no diagnóstico clínico.",
        "domains": domains,
        "facets": facets,
        "validity": {
            "omissions": omissions,
            "longstring": ls,
            "irv": irv,
            "status": "Conforme" if is_valid else "Revisar",
        },
    }


def score_bf_es_csv(in_path: str, out_path: str, baremo: str = "general") -> int:
    """Batch-score a CSV containing columns i1..i120 (1..5 scale) and preserve all extra columns."""
    with open(in_path, "r", encoding="utf-8-sig", newline="") as fin:
        reader = csv.DictReader(fin)
        if not reader.fieldnames:
            raise ValueError("Input CSV has no header row.")
        missing = [f"i{i}" for i in range(1, 121) if f"i{i}" not in reader.fieldnames]
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing[:10])}")

        extra_cols = (
            [f[0] for f in FACETS]
            + [d[1] for d in DOMAINS]
            + [f"POMP_{d[0]}" for d in DOMAINS]
            + [f"T_{d[0]}" for d in DOMAINS]
            + ["Total_Omisiones", "LongString", "IRV_VarianzaIntraSujeto", "Validez_Protocolo"]
        )
        out_fields = list(reader.fieldnames) + [c for c in extra_cols if c not in reader.fieldnames]
        rows = []
        for row in reader:
            scored = score_bf_es(row, baremo=baremo)
            out_row: Dict[str, Any] = dict(row)
            for fn, val in scored["facets"].items():
                out_row[fn] = "" if val is None else val
            for code, pd_col, _ in DOMAINS:
                d = scored["domains"][code]
                out_row[pd_col] = "" if d["raw_score"] is None else d["raw_score"]
                out_row[f"POMP_{code}"] = "" if d["pomp"] is None else d["pomp"]
                out_row[f"T_{code}"] = "" if d["t_score"] is None else d["t_score"]
            v = scored["validity"]
            out_row["Total_Omisiones"] = v["omissions"]
            out_row["LongString"] = "" if v["longstring"] is None else v["longstring"]
            out_row["IRV_VarianzaIntraSujeto"] = "" if v["irv"] is None else v["irv"]
            out_row["Validez_Protocolo"] = v["status"]
            rows.append(out_row)

    with open(out_path, "w", encoding="utf-8", newline="") as fout:
        writer = csv.DictWriter(fout, fieldnames=out_fields)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)

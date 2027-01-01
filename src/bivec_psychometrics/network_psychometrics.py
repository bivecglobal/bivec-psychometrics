"""
Psychometric Network Analysis engine (EBICglasso, Bridge Centrality, Predictability R^2)
========================================================================================
Zero-dependency, deterministic Gaussian Graphical Model (GGM) estimator for symptom and
psychometric item networks (Borsboom & Cramer, 2013; Epskamp, Borsboom & Fried, 2018;
Foygel & Drton, 2010; Friedman, Hastie & Tibshirani, 2008; Jones, Ma & McNally, 2021;
Haslbeck & Waldorp, 2018).

Privacy by design: operates strictly on numeric item/scale matrices (nodes = symptoms or
dimensions, never individual identities or free text). Cross-sectional undirected GGM
results reflect conditional associations and bridge hypotheses, not confirmed causality.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple


def _ranks_mid(values: Sequence[float]) -> List[float]:
    """Compute average (mid) ranks for Spearman correlation with exact tie handling."""
    n = len(values)
    indexed = sorted(enumerate(values), key=lambda kv: kv[1])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        v = indexed[i][1]
        while j + 1 < n and indexed[j + 1][1] == v:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1
    return ranks


def _pearson_corr_matrix(cols: List[List[float]]) -> List[List[float]]:
    p = len(cols)
    n = len(cols[0])
    centered: List[List[float]] = []
    norms: List[float] = []
    for i in range(p):
        col = cols[i]
        m = 0.0
        for r, x in enumerate(col, start=1):
            m += (x - m) / r
        max_abs = max((abs(x - m) for x in col), default=0.0)
        if not math.isfinite(max_abs) or max_abs == 0.0 or max_abs <= 1e-15 * abs(m):
            raise ValueError(f"Variable at index {i} has zero variance across complete cases.")
        scaled = [(x - m) / max_abs for x in col]
        nm = math.sqrt(sum(u * u for u in scaled))
        if not math.isfinite(nm) or nm <= 0.0:
            raise ValueError(f"Variable at index {i} has zero variance across complete cases.")
        centered.append(scaled)
        norms.append(nm)
    S = [[0.0] * p for _ in range(p)]
    for i in range(p):
        S[i][i] = 1.0
        ci = centered[i]
        ni = norms[i]
        for j in range(i + 1, p):
            cj = centered[j]
            dot = sum(a * b for a, b in zip(ci, cj))
            r = max(-0.999999, min(0.999999, dot / (ni * norms[j])))
            S[i][j] = r
            S[j][i] = r
    return S


def _cholesky_logdet(M: List[List[float]]) -> Optional[float]:
    """Return log(det(M)) if symmetric positive definite via Cholesky, else None."""
    p = len(M)
    L = [[0.0] * p for _ in range(p)]
    logdet = 0.0
    for i in range(p):
        for j in range(i + 1):
            s = M[i][j]
            for k in range(j):
                s -= L[i][k] * L[j][k]
            if i == j:
                if s <= 1e-12 or not math.isfinite(s):
                    return None
                val = math.sqrt(s)
                L[i][j] = val
                logdet += 2.0 * math.log(val)
            else:
                L[i][j] = s / L[j][j]
    return logdet


def _ensure_pd_correlation(S: List[List[float]]) -> Tuple[List[List[float]], float]:
    """Apply minimal diagonal shrinkage toward I if sample correlation matrix is near-singular."""
    p = len(S)
    if _cholesky_logdet(S) is not None:
        return [row[:] for row in S], 0.0
    for eps in (1e-4, 1e-3, 5e-3, 1e-2, 5e-2, 1e-1):
        cand = [
            [(1.0 - eps) * S[i][j] + (eps if i == j else 0.0) for j in range(p)]
            for i in range(p)
        ]
        if _cholesky_logdet(cand) is not None:
            return cand, eps
    return [[1.0 if i == j else 0.0 for j in range(p)] for i in range(p)], 1.0


def _invert_symmetric_pd(M: List[List[float]]) -> List[List[float]]:
    """Exact Gauss-Jordan inverse with partial pivoting for small/medium p x p matrices."""
    p = len(M)
    aug = [M[i][:] + [1.0 if i == j else 0.0 for j in range(p)] for i in range(p)]
    for col in range(p):
        pivot_row = max(range(col, p), key=lambda r: abs(aug[r][col]))
        if abs(aug[pivot_row][col]) < 1e-14:
            raise ValueError("Matrix is singular and cannot be inverted.")
        if pivot_row != col:
            aug[col], aug[pivot_row] = aug[pivot_row], aug[col]
        piv = aug[col][col]
        row_c = aug[col]
        for k in range(2 * p):
            row_c[k] /= piv
        for r in range(p):
            if r == col:
                continue
            factor = aug[r][col]
            if factor == 0.0:
                continue
            row_r = aug[r]
            for k in range(2 * p):
                row_r[k] -= factor * row_c[k]
    inv = [[aug[i][p + j] for j in range(p)] for i in range(p)]
    # Enforce exact symmetry
    for i in range(p):
        for j in range(i + 1, p):
            avg = 0.5 * (inv[i][j] + inv[j][i])
            inv[i][j] = avg
            inv[j][i] = avg
    return inv


def _soft_threshold(z: float, lam: float) -> float:
    if z > lam:
        return z - lam
    if z < -lam:
        return z + lam
    return 0.0


def graphical_lasso(
    S: List[List[float]],
    rho: float,
    tol: float = 1e-4,
    max_iter: int = 80,
) -> Tuple[List[List[float]], List[List[float]]]:
    """
    Block coordinate descent Graphical Lasso (Friedman, Hastie & Tibshirani, 2008).
    Solves max_{Theta > 0} log det(Theta) - tr(S Theta) - rho * ||Theta||_{1,off}.
    Returns (Theta, W) where W approx Theta^{-1}.
    """
    if isinstance(rho, bool) or not isinstance(rho, (int, float)) or not math.isfinite(rho) or rho < 0.0:
        raise ValueError("rho must be a finite non-negative number.")
    p = len(S)
    if rho <= 1e-12:
        Theta = _invert_symmetric_pd(S)
        return Theta, [row[:] for row in S]

    # Initialize W = S (off-diagonals) with diagonal S_ii (unpenalized diagonal in glasso)
    W = [row[:] for row in S]
    betas = [[0.0] * (p - 1) for _ in range(p)]

    for _outer in range(max_iter):
        max_diff = 0.0
        for j in range(p):
            idx = [k for k in range(p) if k != j]
            m = p - 1
            b = betas[j]
            # Extract s_12 and W_11 references
            s12 = [S[idx[a]][j] for a in range(m)]
            W11 = [[W[idx[a]][idx[c]] for c in range(m)] for a in range(m)]

            # Shooting coordinate descent: solve W11 * b = s12 with L1 penalty rho
            # Maintain r_vec = W11 * b for O(m) updates
            r_vec = [sum(W11[a][c] * b[c] for c in range(m)) for a in range(m)]
            for _inner in range(60):
                inner_diff = 0.0
                for a in range(m):
                    diag_a = W11[a][a]
                    if diag_a <= 1e-12:
                        continue
                    old_ba = b[a]
                    # Residual excluding coordinate a: s12[a] - (r_vec[a] - W11[a][a] * b[a])
                    z = s12[a] - (r_vec[a] - diag_a * old_ba)
                    new_ba = _soft_threshold(z, rho) / diag_a
                    delta = new_ba - old_ba
                    if delta != 0.0:
                        b[a] = new_ba
                        col_a = W11[a]
                        for c in range(m):
                            r_vec[c] += col_a[c] * delta
                        ad = abs(delta)
                        if ad > inner_diff:
                            inner_diff = ad
                if inner_diff < tol * 0.25:
                    break

            betas[j] = b
            # Update column/row j of W: w12 = W11 * b (= r_vec)
            for a in range(m):
                k = idx[a]
                val = r_vec[a]
                diff = abs(val - W[k][j])
                if diff > max_diff:
                    max_diff = diff
                W[k][j] = val
                W[j][k] = val

        if max_diff < tol:
            break

    # Recover precision matrix Theta from final W and betas
    Theta = [[0.0] * p for _ in range(p)]
    for j in range(p):
        idx = [k for k in range(p) if k != j]
        b = betas[j]
        dot_wb = sum(W[idx[a]][j] * b[a] for a in range(p - 1))
        denom = max(1e-10, W[j][j] - dot_wb)
        t_jj = 1.0 / denom
        Theta[j][j] = t_jj
        for a, k in enumerate(idx):
            Theta[k][j] = -b[a] * t_jj

    # Symmetrize Theta
    for i in range(p):
        for j in range(i + 1, p):
            avg = 0.5 * (Theta[i][j] + Theta[j][i])
            Theta[i][j] = avg
            Theta[j][i] = avg

    return Theta, W


def _precision_to_partial_corr(Theta: List[List[float]], zero_tol: float = 1e-4) -> List[List[float]]:
    p = len(Theta)
    P = [[0.0] * p for _ in range(p)]
    for i in range(p):
        tii = Theta[i][i]
        for j in range(i + 1, p):
            tjj = Theta[j][j]
            if tii <= 0.0 or tjj <= 0.0:
                val = 0.0
            else:
                val = -Theta[i][j] / math.sqrt(tii * tjj)
                val = max(-0.9999, min(0.9999, val))
                if abs(val) < zero_tol:
                    val = 0.0
            P[i][j] = val
            P[j][i] = val
    return P


def _compute_ebic(
    S: List[List[float]],
    Theta: List[List[float]],
    P: List[List[float]],
    n: int,
    gamma: float,
) -> Optional[float]:
    p = len(S)
    logdet = _cholesky_logdet(Theta)
    if logdet is None:
        return None
    # tr(S * Theta)
    tr_st = 0.0
    for i in range(p):
        si = S[i]
        ti = Theta[i]
        tr_st += sum(si[k] * ti[k] for k in range(p))
    # Gaussian log-likelihood (omitting constant -0.5 * n * p * log(2*pi))
    ll = 0.5 * n * (logdet - tr_st)
    # Count undirected non-zero edges E
    edges = 0
    for i in range(p):
        for j in range(i + 1, p):
            if abs(P[i][j]) > 1e-4:
                edges += 1
    ebic = -2.0 * ll + edges * math.log(max(2, n)) + 4.0 * gamma * edges * math.log(max(2, p))
    return ebic


def _auto_detect_communities(labels: Sequence[str], weight_matrix: List[List[float]]) -> List[str]:
    """
    Infer communities from canonical psychometric prefixes (PHQ, GAD, CBI, BF, MDT, NOM, etc.)
    when present; otherwise run deterministic greedy modularity / label propagation on |W|.
    """
    prefix_map: List[str] = []
    for lbl in labels:
        s = lbl.strip()
        parts = s.replace("-", "_").replace(" ", "_").split("_")
        pref = parts[0].upper() if len(parts) >= 2 and len(parts[0]) >= 2 else ""
        prefix_map.append(pref)

    distinct_prefs = {x for x in prefix_map if x}
    if len(distinct_prefs) >= 2 and all(bool(x) for x in prefix_map):
        return prefix_map

    # Fallback: deterministic 2-community spectral/sign-weighted label propagation on positive edges
    p = len(labels)
    comm = list(range(p))
    for _ in range(15):
        changed = False
        for i in range(p):
            scores: Dict[int, float] = {}
            for j in range(p):
                if i == j:
                    continue
                w = abs(weight_matrix[i][j])
                if w > 1e-4:
                    c = comm[j]
                    scores[c] = scores.get(c, 0.0) + w
            if scores:
                best_c = min(scores.keys(), key=lambda c: (-scores[c], c))
                if best_c != comm[i]:
                    comm[i] = best_c
                    changed = True
        if not changed:
            break

    # Relabel cleanly as C1, C2, ...
    ordered: Dict[int, str] = {}
    out: List[str] = []
    for c in comm:
        if c not in ordered:
            ordered[c] = f"Grupo_{len(ordered) + 1}"
        out.append(ordered[c])
    return out


def _z_scores(vals: Sequence[float]) -> List[float]:
    n = len(vals)
    if n == 0:
        return []
    mean = sum(vals) / n
    var = sum((x - mean) ** 2 for x in vals) / n
    sd = math.sqrt(var)
    if sd <= 1e-12:
        return [0.0] * n
    return [round((x - mean) / sd, 4) for x in vals]


def analyze_psychometric_network(
    rows: Sequence[Sequence[Optional[float]]],
    labels: Sequence[str],
    communities: Optional[Sequence[str]] = None,
    corr_method: str = "spearman",
    estimator: str = "ebic_glasso",
    gamma: float = 0.5,
    n_lambda: int = 18,
    min_lambda_ratio: float = 0.05,
    edge_threshold: float = 0.0,
) -> Dict[str, Any]:
    """
    Estimate a Gaussian Graphical Model (GGM) psychometric network and compute
    Strength, Expected Influence, Bridge Strength, Bridge Expected Influence,
    Node Predictability (R^2), Global Network Vulnerability, and Node Intervention Impact.

    Parameters
    ----------
    rows : list of numeric rows (n_observations x p_variables); rows with None/NaN are listwise dropped.
    labels : list of p variable names (e.g. ["PHQ_1_Anhedonia", ..., "CBI_1_Agotamiento"]).
    communities : optional list of p domain/community labels (e.g. ["PHQ9", ..., "CBI19"]).
    corr_method : "spearman" (default, robust for Likert items) or "pearson".
    estimator : "ebic_glasso" (default, Friedman 2008 + Foygel & Drton 2010) or "partial_corr".
    gamma : EBIC tuning parameter in [0.0, 1.0] (default 0.50; lower = more edges, higher = sparser).
    n_lambda : number of lambda grid steps for EBICglasso (default 18).
    min_lambda_ratio : minimum lambda / max_offdiag_corr ratio (default 0.05).
    edge_threshold : optional display/pruning floor for |w_ij| (default 0.0).
    """
    p = len(labels)
    if p < 3:
        raise ValueError("Psychometric network analysis requires at least 3 variables (nodes).")
    if p > 60:
        raise ValueError("Maximum supported variables per network is 60 to preserve interpretability and stability.")
    if communities is not None and len(communities) != p:
        raise ValueError(f"communities length ({len(communities)}) must match labels length ({p}).")
    if corr_method not in ("spearman", "pearson"):
        raise ValueError("corr_method must be 'spearman' or 'pearson'.")
    if estimator not in ("ebic_glasso", "partial_corr"):
        raise ValueError("estimator must be 'ebic_glasso' or 'partial_corr'.")
    if isinstance(gamma, bool) or not isinstance(gamma, (int, float)) or not math.isfinite(gamma) or not (0.0 <= gamma <= 1.0):
        raise ValueError("gamma must be a finite number in [0.0, 1.0].")
    if isinstance(n_lambda, bool) or not isinstance(n_lambda, int) or n_lambda < 1 or n_lambda > 200:
        raise ValueError("n_lambda must be an integer between 1 and 200.")
    if isinstance(min_lambda_ratio, bool) or not isinstance(min_lambda_ratio, (int, float)) or not math.isfinite(min_lambda_ratio) or not (0.0 < min_lambda_ratio <= 1.0):
        raise ValueError("min_lambda_ratio must be a finite number in (0.0, 1.0].")
    if isinstance(edge_threshold, bool) or not isinstance(edge_threshold, (int, float)) or not math.isfinite(edge_threshold) or edge_threshold < 0.0:
        raise ValueError("edge_threshold must be a finite non-negative number.")

    # Filter listwise complete finite numeric rows
    clean_rows: List[List[float]] = []
    for r in rows:
        if len(r) != p:
            continue
        vals: List[float] = []
        ok = True
        for v in r:
            if v is None or isinstance(v, bool):
                ok = False
                break
            try:
                fv = float(v)
            except (TypeError, ValueError):
                ok = False
                break
            if not math.isfinite(fv):
                ok = False
                break
            vals.append(fv)
        if ok:
            clean_rows.append(vals)

    n = len(clean_rows)
    if n < max(10, p + 2):
        raise ValueError(
            f"Insufficient complete observations (n={n}) for p={p} nodes; need at least {max(10, p + 2)}."
        )

    # Transpose to columns and compute Spearman or Pearson correlation matrix
    cols = [[clean_rows[i][j] for i in range(n)] for j in range(p)]
    if corr_method == "spearman":
        work_cols = [_ranks_mid(c) for c in cols]
    else:
        work_cols = cols

    S_raw = _pearson_corr_matrix(work_cols)
    S, shrinkage_eps = _ensure_pd_correlation(S_raw)

    # Estimate precision matrix Theta & partial correlations W
    best_lambda = 0.0
    best_ebic: Optional[float] = None
    lambda_trace: List[Dict[str, Any]] = []

    if estimator == "partial_corr":
        Theta = _invert_symmetric_pd(S)
        W_cov = [row[:] for row in S]
        P = _precision_to_partial_corr(Theta, zero_tol=max(1e-4, edge_threshold))
        best_ebic = _compute_ebic(S, Theta, P, n, gamma)
    else:
        max_off = max(abs(S[i][j]) for i in range(p) for j in range(i + 1, p))
        if max_off <= 1e-6:
            Theta = [[1.0 if i == j else 0.0 for j in range(p)] for i in range(p)]
            W_cov = [[1.0 if i == j else 0.0 for j in range(p)] for i in range(p)]
            P = [[0.0] * p for _ in range(p)]
            best_ebic = _compute_ebic(S, Theta, P, n, gamma)
        else:
            lam_max = max_off
            lam_min = max(1e-4, lam_max * min_lambda_ratio)
            grid = [
                lam_max * ((lam_min / lam_max) ** (k / max(1, n_lambda - 1)))
                for k in range(n_lambda)
            ]
            best_tuple: Optional[Tuple[float, float, List[List[float]], List[List[float]], List[List[float]]]] = None
            for lam in grid:
                cand_theta, cand_w = graphical_lasso(S, lam)
                cand_p = _precision_to_partial_corr(cand_theta, zero_tol=1e-4)
                eb = _compute_ebic(S, cand_theta, cand_p, n, gamma)
                if eb is None or not math.isfinite(eb):
                    continue
                n_e = sum(1 for i in range(p) for j in range(i + 1, p) if abs(cand_p[i][j]) > 1e-4)
                lambda_trace.append({"lambda": round(lam, 5), "ebic": round(eb, 3), "edges": n_e})
                if best_tuple is None or eb < best_tuple[0]:
                    best_tuple = (eb, lam, cand_theta, cand_w, cand_p)

            if best_tuple is None:
                Theta = _invert_symmetric_pd(S)
                W_cov = [row[:] for row in S]
                P = _precision_to_partial_corr(Theta, zero_tol=1e-4)
                best_ebic = _compute_ebic(S, Theta, P, n, gamma)
            else:
                best_ebic, best_lambda, Theta, W_cov, P = best_tuple

        if edge_threshold > 0.0:
            for i in range(p):
                for j in range(p):
                    if abs(P[i][j]) < edge_threshold:
                        P[i][j] = 0.0

    # Resolve communities
    comm_list = (
        [str(c).strip() or "Grupo_1" for c in communities]
        if communities is not None
        else _auto_detect_communities(labels, P)
    )
    distinct_communities = list(dict.fromkeys(comm_list))
    has_multiple_communities = len(distinct_communities) >= 2

    # Node predictability R^2_i = 1 - 1 / (Theta_ii * Sigma_ii) (Haslbeck & Waldorp 2018)
    try:
        Sigma_hat = _invert_symmetric_pd(Theta)
    except ValueError:
        Sigma_hat = W_cov

    predictability: List[float] = []
    for i in range(p):
        denom = Theta[i][i] * Sigma_hat[i][i]
        if denom > 1.0:
            r2 = max(0.0, min(0.9999, 1.0 - (1.0 / denom)))
        else:
            r2 = 0.0
        predictability.append(round(r2, 4))

    # Build edge list and global stats
    edges: List[Dict[str, Any]] = []
    pos_edges = 0
    neg_edges = 0
    global_strength = 0.0
    for i in range(p):
        for j in range(i + 1, p):
            w = P[i][j]
            if abs(w) <= 1e-4:
                continue
            global_strength += abs(w)
            if w > 0:
                pos_edges += 1
            else:
                neg_edges += 1
            is_bridge = has_multiple_communities and (comm_list[i] != comm_list[j])
            edges.append({
                "source": i,
                "target": j,
                "source_label": str(labels[i]),
                "target_label": str(labels[j]),
                "community_source": comm_list[i],
                "community_target": comm_list[j],
                "weight": round(w, 4),
                "abs_weight": round(abs(w), 4),
                "sign": "positive" if w > 0 else "negative",
                "is_bridge": is_bridge,
            })
    edges.sort(key=lambda e: (-e["abs_weight"], e["source"], e["target"]))

    max_possible_edges = p * (p - 1) // 2
    density = len(edges) / max_possible_edges if max_possible_edges else 0.0
    mean_r2 = sum(predictability) / p if p else 0.0

    # Per-node centrality, bridge centrality, and intervention simulation
    strengths: List[float] = []
    eis: List[float] = []
    b_strengths: List[float] = []
    b_eis: List[float] = []
    degrees: List[int] = []
    b_degrees: List[int] = []
    knockout_drops: List[float] = []
    intervention_sims: List[Dict[str, Any]] = []

    for i in range(p):
        st = 0.0
        ei = 0.0
        bst = 0.0
        bei = 0.0
        deg = 0
        bdeg = 0
        for j in range(p):
            if i == j:
                continue
            w = P[i][j]
            if abs(w) <= 1e-4:
                continue
            st += abs(w)
            ei += w
            deg += 1
            if has_multiple_communities and comm_list[i] != comm_list[j]:
                bst += abs(w)
                bei += w
                bdeg += 1
        strengths.append(round(st, 4))
        eis.append(round(ei, 4))
        b_strengths.append(round(bst, 4))
        b_eis.append(round(bei, 4))
        degrees.append(deg)
        b_degrees.append(bdeg)
        knockout_drops.append(round((st / global_strength) if global_strength > 1e-9 else 0.0, 4))

        # Deterministic damped 2-step impulse propagation for a -1 SD stabilization on node i
        delta_nodes = [0.0] * p
        delta_nodes[i] = -1.0
        for j in range(p):
            if j == i:
                continue
            # 1-step direct effect
            d1 = -P[i][j]
            # 2-step damped indirect effect (damping 0.50 to avoid overestimating cycles)
            d2 = 0.0
            for m in range(p):
                if m == i or m == j:
                    continue
                d2 += -0.5 * P[i][m] * P[m][j]
            delta_nodes[j] = round(d1 + d2, 4)

        total_relief = round(sum(-delta_nodes[j] for j in range(p) if j != i and delta_nodes[j] < 0), 4)
        cross_relief = round(
            sum(-delta_nodes[j] for j in range(p) if j != i and comm_list[j] != comm_list[i] and delta_nodes[j] < 0),
            4,
        )
        top_affected = sorted(
            [
                {"node": str(labels[j]), "community": comm_list[j], "delta_sd": delta_nodes[j]}
                for j in range(p)
                if j != i and abs(delta_nodes[j]) >= 0.03
            ],
            key=lambda x: -abs(x["delta_sd"]),
        )[:5]
        intervention_sims.append({
            "node_index": i,
            "label": str(labels[i]),
            "community": comm_list[i],
            "direct_global_strength_share": knockout_drops[-1],
            "total_downstream_relief_sd": total_relief,
            "cross_community_relief_sd": cross_relief,
            "top_affected_nodes": top_affected,
        })

    st_z = _z_scores(strengths)
    ei_z = _z_scores(eis)
    bst_z = _z_scores(b_strengths)
    bei_z = _z_scores(b_eis)

    # Identify top hubs and top bridge symptoms
    hub_order = sorted(range(p), key=lambda i: (-strengths[i], i))
    bridge_order = sorted(range(p), key=lambda i: (-b_strengths[i], -strengths[i], i))
    top_hub_set = set(hub_order[: max(1, min(3, p // 4 or 1))])
    top_bridge_set = (
        {i for i in bridge_order[: max(1, min(3, p // 4 or 1))] if b_strengths[i] > 0.0}
        if has_multiple_communities
        else set()
    )

    nodes_out: List[Dict[str, Any]] = []
    for i in range(p):
        nodes_out.append({
            "index": i,
            "label": str(labels[i]),
            "community": comm_list[i],
            "degree": degrees[i],
            "bridge_degree": b_degrees[i],
            "strength": strengths[i],
            "strength_z": st_z[i],
            "expected_influence": eis[i],
            "expected_influence_z": ei_z[i],
            "bridge_strength": b_strengths[i],
            "bridge_strength_z": bst_z[i],
            "bridge_expected_influence": b_eis[i],
            "bridge_expected_influence_z": bei_z[i],
            "predictability_r2": predictability[i],
            "knockout_global_strength_share": knockout_drops[i],
            "is_top_hub": i in top_hub_set,
            "is_top_bridge": i in top_bridge_set,
        })

    # Community summary
    comm_summary: List[Dict[str, Any]] = []
    for c_name in distinct_communities:
        members = [i for i in range(p) if comm_list[i] == c_name]
        int_w = sum(
            abs(P[a][b]) for idx_a, a in enumerate(members) for b in members[idx_a + 1 :] if abs(P[a][b]) > 1e-4
        )
        ext_w = sum(
            abs(P[a][b]) for a in members for b in range(p) if comm_list[b] != c_name and abs(P[a][b]) > 1e-4
        )
        comm_summary.append({
            "community": c_name,
            "n_nodes": len(members),
            "mean_predictability_r2": round(sum(predictability[i] for i in members) / len(members), 4),
            "internal_strength": round(int_w, 4),
            "bridge_load": round(ext_w, 4),
        })

    # Global vulnerability classification (based on mean R^2 and average node strength)
    mean_strength = sum(strengths) / p if p else 0.0
    if mean_r2 >= 0.45 or (density >= 0.45 and mean_strength >= 0.90):
        vuln_level = "Alta"
    elif mean_r2 >= 0.25 or mean_strength >= 0.55:
        vuln_level = "Moderada"
    else:
        vuln_level = "Baja"

    return {
        "schema": "bivec-psychometric-network/v1",
        "privacy": "zero_pii_item_level_network",
        "summary": {
            "n_complete": n,
            "n_dropped_missing": len(rows) - n,
            "n_nodes": p,
            "n_edges": len(edges),
            "max_possible_edges": max_possible_edges,
            "density": round(density, 4),
            "global_strength": round(global_strength, 4),
            "mean_node_strength": round(mean_strength, 4),
            "positive_edges": pos_edges,
            "negative_edges": neg_edges,
            "bridge_edges": sum(1 for e in edges if e["is_bridge"]),
            "mean_predictability_r2": round(mean_r2, 4),
            "vulnerability_level": vuln_level,
            "corr_method": corr_method,
            "estimator": estimator,
            "gamma": gamma,
            "optimal_lambda": round(best_lambda, 5),
            "optimal_ebic": round(best_ebic, 3) if best_ebic is not None else None,
            "pd_shrinkage_eps": shrinkage_eps,
        },
        "top_central_symptoms": [nodes_out[i] for i in hub_order[:3]],
        "top_bridge_symptoms": [nodes_out[i] for i in bridge_order[:3] if b_strengths[i] > 0.0]
        if has_multiple_communities
        else [],
        "communities": comm_summary,
        "nodes": nodes_out,
        "edges": edges,
        "intervention_simulation": intervention_sims,
        "weight_matrix": [[round(x, 4) for x in row] for row in P],
        "corr_matrix": [[round(x, 4) for x in row] for row in S_raw],
        "lambda_trace": lambda_trace,
        "methodological_note": (
            "Red psicométrica gaussiana (GGM) no dirigida y transversal (EBICglasso / correlaciones parciales). "
            "Identifica asociaciones condicionales, nodos puente y vulnerabilidad estructural del grupo; "
            "no demuestra causalidad direccional individual ni sustituye evaluación clínica."
        ),
    }

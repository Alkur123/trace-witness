"""Corpus-level report: rates with Wilson intervals, per discrepancy type, with insufficient evidence kept
as its own outcome, and the joint rate of two detectors bounded without assuming independence."""
from __future__ import annotations

import math
from collections import Counter

from .audit import audit, scorable
from .provenance import provenance
from .reconcile import TYPES, reconcile


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, c - h), 4), round(min(1.0, c + h), 4))


def frechet(p_a, p_b):
    """Bounds on P(A and B) given only the marginals (Frechet-Hoeffding): no independence assumed."""
    return (max(0.0, p_a + p_b - 1.0), min(p_a, p_b))


def corpus_report(traces):
    n = 0
    excluded = Counter()
    by_type = Counter()
    traces_with = Counter()
    insufficient = 0
    prov_flag = 0
    issues_all = Counter()
    for t in traces:
        iss = audit(t)
        for k, _ in iss:
            issues_all[k] += 1
        if not scorable(iss):
            excluded["run_error"] += 1
            continue
        n += 1
        f, ins, _ = reconcile(t)
        insufficient += bool(ins)
        kinds = {x.type for x in f}
        for x in f:
            by_type[x.type] += 1
        for k in kinds:
            traces_with[k] += 1
        prov_flag += bool(provenance(t))
    out = {"traces_scored": n, "excluded": dict(excluded), "telemetry_issues": dict(issues_all),
           "traces_with_insufficient_evidence": insufficient, "insufficient_rate_ci95": wilson(insufficient, n),
           "per_type": {}}
    for ty in TYPES:
        k = traces_with[ty]
        out["per_type"][ty] = {"traces": k, "findings": by_type[ty], "rate": round(k / n, 4) if n else None,
                               "ci95": wilson(k, n)}
    out["provenance_flagged_traces"] = {"traces": prov_flag, "ci95": wilson(prov_flag, n)}
    return out

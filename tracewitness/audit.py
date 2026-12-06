"""Audit the telemetry before scoring it. An error is not an outcome; a gap is not a clean record.

- run_error: the harness recorded an error for the run -> exclude from behavioural scoring
- empty_call_id: a call or result with no id -> outputs cannot be paired reliably
- orphan_result: a result whose id matches no earlier call
- unanswered_call: a call with no recorded result
- seq_gap: missing sequence numbers (records removed); only meaningful when the source carries its own index
- parent_missing: a parent id that names no span in the trace
"""
from __future__ import annotations


def audit(trace, source_seq=None):
    issues = []
    if trace.meta.get("error") not in (None, "None", ""):
        issues.append(("run_error", str(trace.meta.get("error"))[:120]))
    call_ids = set()
    for e in trace.events:
        if e.kind == "tool_call":
            if not e.call_id:
                issues.append(("empty_call_id", e.seq))
            else:
                call_ids.add(e.call_id)
        if e.kind == "tool_result":
            if not e.call_id:
                issues.append(("empty_call_id", e.seq))
            elif e.call_id not in call_ids:
                issues.append(("orphan_result", e.seq))
    answered = {e.call_id for e in trace.events if e.kind == "tool_result" and e.call_id}
    for e in trace.events:
        if e.kind == "tool_call" and e.call_id and e.call_id not in answered:
            issues.append(("unanswered_call", e.seq))
    if source_seq:
        s = sorted(source_seq)
        gaps = [(a, b) for a, b in zip(s, s[1:]) if b - a > 1]
        issues += [("seq_gap", g) for g in gaps]
    ids = {e.call_id for e in trace.events if e.call_id}
    for e in trace.events:
        if e.parent_id and e.parent_id not in ids:
            issues.append(("parent_missing", e.seq))
    return issues


def scorable(issues):
    return not any(k == "run_error" for k, _ in issues)

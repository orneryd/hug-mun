"""One field at a time. The host supplies the authorized snapshot and its coverage."""

from read_projection import read


def present(rows, request, *, open_bindings=(), checked_context=False):
    d = read(rows, request)
    decision = {k: d[k] for k in ("status", "reason", "values", "basis", "evidence")}
    # An address hint never authorizes a new read. Only surface alternatives
    # whose witnesses belong to the visible snapshot.
    visible = {r["id"] for r in d["evidence"]}
    if not set(open_bindings) <= visible:
        raise ValueError("unwitnessed alternative")
    decision["question"] = None
    decision["request"] = d["request"]
    decision["open_bindings"] = sorted(set(open_bindings))
    if open_bindings and d["status"] in {"contradiction", "paradox"}:
        decision["conditional_issue"] = {k: d[k] for k in ("status", "reason", "basis")}
    if not request["complete"] or d["reason"] in {
        "duplicate_id",
        "unverified_revision",
    }:
        decision["next"] = "recover_scope"
    elif open_bindings:
        decision.update(
            status="unresolved_binding",
            reason="candidate_sources",
            basis=sorted(open_bindings),
            values=[],
            next="review_original",
        )
        if checked_context:
            decision.update(
                next="clarify_reference",
                question=f"Which source identifies the intended {request['predicate']} reference?",
            )
    elif d["status"] == "supported":
        decision["next"] = "return_field"
    elif not checked_context:
        decision["next"] = "review_original"
    elif d["status"] == "unknown":
        decision["next"] = "verify_binding_or_source"
    else:
        decision.update(next=d["action"], question=d["question"])
    if decision["next"] != "return_field":
        decision["values"] = []
    return decision

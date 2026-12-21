"""Propose a next action, then verify against the same authorized evidence snapshot."""

from pathlib import Path
import json, sys
from contract import decide

ACTIONS = {
    "supported": "answer",
    "contradiction": "clarify_conflict",
    "paradox": "clarify_order",
    "unknown": "clarify_missing",
}


def deliver(decision, proposal, authorized_slice):
    # Only the host passes a snapshot and request. Never take these from model text.
    checked = decide(authorized_slice, **decision["request"])
    if checked != decision:
        raise ValueError("decision changed, reread before release")
    action = ACTIONS[checked["status"]]
    if action == "answer":
        assert checked["basis"] and checked["values"] and not checked["question"]
    else:
        assert not checked["values"] and checked["question"]
    return dict(action=action, overridden=action != proposal, **checked)


def replay(root):
    cases = json.loads((root / "contract.json").read_text())
    attempts = json.loads((root / "follow.json").read_text())
    output = []
    for rec in attempts:
        if rec["mode"] != "decision":
            continue
        d = cases[rec["case"]]
        scores = rec["scores"]
        proposed = (
            list(ACTIONS.values())[(rec["offset"] + scores.index(max(scores))) % 4]
            if scores.count(max(scores)) == 1
            else None
        )
        result = deliver(d, proposed, d["evidence"])
        assert result["evidence"] == d["evidence"] and result["values"] == d["values"]
        output.append(
            dict(
                case=rec["case"],
                proposal=proposed,
                action=result["action"],
                overridden=result["overridden"],
            )
        )
    assert len(output) == 44
    print("checked", len(output), "overrides", sum(r["overridden"] for r in output))
    (root / "actions.json").write_text(json.dumps(output, indent=1) + "\n")


if __name__ == "__main__":
    replay(Path(sys.argv[1]))

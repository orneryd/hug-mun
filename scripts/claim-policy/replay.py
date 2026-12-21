"""Run the packed policy before host verification. No operator writes."""

import sys, json
from pathlib import Path
from policy import observe, choose
from stress import expand
from panel import panel
from learn import decide
from deliver import deliver


def suggest(w, req, rows):
    code = choose(observe(req, rows), w)
    return dict(
        A="answer", B="clarify_missing", C="clarify_conflict", D="clarify_order"
    ).get(code)


def checked(w, req, rows, reread):
    proposal = suggest(w, req, rows)
    decision = decide(rows, **req)
    return deliver(decision, proposal, reread())


def replay(root):
    w = expand((root / "small.bin").read_bytes())
    rows = []
    for c in panel():
        req = c["request"]
        reports = [r for r in c["rows"] if r["recorded"] <= req["known"]]
        d = checked(w, req, reports, lambda: list(reversed(reports)))
        assert (
            not d["overridden"]
            and d["values"] == c["key"][2]
            and d["basis"] == c["key"][1]
        )
        rows.append({k: d[k] for k in ("action", "basis", "values", "question")})
    prior = (
        Path(__file__).resolve().parents[2]
        / "notes/ai-generated/size-study/results/contract.json"
    )
    old = json.loads(prior.read_text())
    changes = []
    for i, c in enumerate(old):
        d = checked(w, c["request"], c["evidence"], lambda: c["evidence"])
        if d["overridden"]:
            changes.append(i)
    return dict(prior_cases=len(old), prior_overrides=changes, current=rows)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=1))

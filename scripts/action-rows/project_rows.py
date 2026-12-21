"""Materialize the selected evidence. Never return uncited text as an answer."""

import json
import sys
from collections import Counter
from pathlib import Path

from measure import save
from reply_score import tables


def project(text, selection, frames, reply, disputed):
    source, lo, hi, index = selection
    if not 0 <= lo <= hi <= len(text) or hi - lo > 240:
        raise ValueError("invalid display interval")
    row = {
        "source": source,
        "reply": reply,
        "start": lo,
        "stop": hi,
        "quote": text[lo:hi],
        "ordinal": index,
        "value": None,
        "disputes": list(disputed),
        "review": "check_dispute" if disputed else "check_source",
    }
    if index is None:
        return {**row, "kind": "unbound", "cues": []}
    if not 0 <= index < len(frames):
        raise ValueError("unknown mention")
    _, _, start, end, lemma, actor, obj, flags = frames[index]
    if not lo <= start < end <= hi:
        raise ValueError("missing predicate")

    def role(pair):
        if not pair:
            return None
        a, b = pair
        if not 0 <= a < b <= len(text):
            raise ValueError("invalid role")
        return {"start": a, "stop": b, "in_quote": lo <= a and b <= hi}

    return {
        **row,
        "kind": "provisional",
        "lemma": lemma,
        "predicate": role((start, end)),
        "subject": role(actor),
        "object": role(obj),
        "cues": flags,
    }


def run(s, out):
    conflict = json.loads((out / "disputes.json").read_text())
    chosen = tables(out, "selected.jsonl")
    totals = Counter()
    with (out / "evidence.jsonl").open("x") as dst:
        for scope, plans in chosen.items():
            g = json.loads((out / "spans" / (scope + ".json")).read_text())
            reports = {
                r["id"]: r["text"]
                for r in json.loads((out / "input" / (scope + ".json")).read_text())[
                    "reports"
                ]
            }
            pairs = json.loads(
                (
                    s / "claim-anchors-v1/verified/exchanges" / (scope + ".json")
                ).read_text()
            )
            replies = {p["user"]: p["reply"] for p in pairs}
            for i, (plan, hit) in enumerate(zip(plans, g["answers"], strict=True), 1):
                rows = []
                shown = {x[0] for x in plan["action"][:24]}
                assert all(x in conflict[scope] for x in hit["held"])
                for item in plan["action"][:24]:
                    key = item[0]
                    row = project(
                        reports[key],
                        item,
                        g["spans"][key],
                        replies.get(key),
                        conflict[scope].get(key, []),
                    )
                    rows.append(row)
                    totals.update(
                        rows=1,
                        guided_dispute=int(key in hit["held"]),
                        outside=int(bool(set(row["disputes"]) - shown)),
                        links=len(row["disputes"]),
                        chars=len(row["quote"]),
                        unbound=int(row["ordinal"] is None),
                        disputed=int(row["review"] == "check_dispute"),
                        both_in_quote=int(
                            all(
                                row.get(role) and row[role]["in_quote"]
                                for role in ("subject", "object")
                            )
                        ),
                    )
                print(
                    json.dumps(
                        {"scope": scope, "position": i, "rows": rows},
                        separators=(",", ":"),
                    ),
                    file=dst,
                )
    save(out / "projected.csv", [totals])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

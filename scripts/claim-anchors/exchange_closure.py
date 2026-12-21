"""Post-hoc analysis. Complete exchanges from frozen positions before scoring."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save

from reply_score import tables


def complete(positions, replies, edges):
    inverse = {a: u for u, a in edges.items()}
    assert len(inverse) == len(edges) and replies <= inverse.keys()
    core = positions | {edges[x] for x in positions if x in edges}
    both = core | replies
    return {
        "forward": core,
        "union": both,
        "back": both | {inverse[a] for a in replies},
    }


def evaluate(s, out):
    reports = tables(out, "refill.jsonl")
    replies = tables(out, "replies.jsonl")
    with (out / "exchanges.jsonl").open("x") as dst:
        for scope in sorted(reports):
            pairs = json.loads((out / "exchanges" / (scope + ".json")).read_text())
            edges = {x["user"]: x["reply"] for x in pairs}
            assert len(pairs) == len(edges)
            rows = []
            for p, r in zip(reports[scope], replies.pop(scope), strict=True):
                found = complete(set(p["Single2"]), set(r["Lexical"] or []), edges)
                assert set(r["Adjacent"] or []) <= found["forward"]
                assert len(found["forward"]) == len(p["Single2"]) + r["Available"]
                rows.append({k: sorted(v) for k, v in found.items()})
            print(json.dumps({"scope": scope, "answers": rows}), file=dst)
    assert not replies
    frozen = tables(out, "exchanges.jsonl")
    totals = defaultdict(Counter)
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        tasks = [
            (cat, q, alt)
            for cat, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[cat], strict=True)
        ]
        for (cat, q, alt), row in zip(tasks, frozen.pop(scope), strict=True):
            assert q["question"] == alt["question"] and q.get(
                "source_chat_ids"
            ) == alt.get("source_chat_ids")
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, index)
            refs = (
                {index[z][0] for z in flatten(raw)}
                if status in {"valid", "nonuser"}
                else set()
            )
            for name, addresses in row.items():
                missing = refs - set(addresses)
                for group in ("all", cat, status, scope.split("-")[0]):
                    c = totals[group, name]
                    c.update(
                        questions=1,
                        eligible=int(bool(refs)),
                        positions=len(addresses),
                        archive=len(turns),
                        all_read=int(len(addresses) == len(turns)),
                        targets=len(refs),
                        missing_user=sum(x.startswith("u") for x in missing),
                        missing_reply=sum(x.startswith("a") for x in missing),
                        complete=int(bool(refs) and not missing),
                    )
    assert not frozen and totals["all", "back"]["targets"] == 9894
    save(
        out / "exchange-closure.csv",
        [{"group": g, "method": m, **c} for (g, m), c in sorted(totals.items())],
    )


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))

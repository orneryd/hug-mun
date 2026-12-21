"""Score frozen exchange keys and the equal-depth reverse-hop control."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save

from decisions import decision
from possible import freeze
from reply_score import tables


def audit(s, out):
    runs = tables(out, "state.jsonl")
    totals = defaultdict(Counter)
    changed = defaultdict(Counter)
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
        for (cat, q, alt), row in zip(tasks, runs.pop(scope), strict=True):
            raw = q.get("source_chat_ids")
            assert q["question"] == alt["question"] and raw == alt.get(
                "source_chat_ids"
            )
            status, users = sources(raw, index)
            for name, addresses in row.items():
                base = "MoreDense" if name in {"Reverse", "MoreDense"} else "Raw"
                if name.endswith("Plus"):
                    base = "RawPlus"
                refs = (
                    {index[z][0] for z in flatten(raw)}
                    if base == "MoreDense" and status == "nonuser"
                    else users
                )
                assert len(set(addresses)) == len(addresses) == len(row[base])
                found = refs.intersection(addresses)
                hit = bool(refs and refs == found)
                prior = bool(refs and refs.issubset(row[base]))
                for group in ["all", cat, scope.split("-")[0]]:
                    c = totals[group, name]
                    c.update(
                        n=1,
                        eligible=int(bool(refs)),
                        positions=len(addresses),
                        replaced=len(set(addresses) - set(row[base])),
                        changed_sort=int(addresses != row[base]),
                        references=len(refs),
                        found=len(found),
                        complete=int(hit),
                        wins=int(hit and not prior),
                        losses=int(prior and not hit),
                    )
                    changed[group, name][scope] += int(hit) - int(prior)
    assert (
        not runs
        and totals["all", "Raw"]["complete"] == 1141
        and totals["all", "Reverse"]["complete"] == 1461
    )
    save(
        out / "state.csv",
        [
            {
                "group": g,
                "method": name,
                **c,
                "positive_conversations": sum(x > 0 for x in changed[g, name].values()),
                "negative_conversations": sum(x < 0 for x in changed[g, name].values()),
            }
            for (g, name), c in sorted(totals.items())
        ],
    )


def order_test(s):
    _, rounds = freeze(s)
    checked = 0
    for _, _, claims, _ in rounds:
        for ids, minutes, needed, possible in claims.values():
            for values in [ids, minutes, needed, possible]:
                ordered = sorted(values)
                assert decision(ordered) == decision(list(reversed(ordered)))
            checked += 1
    assert checked == 243


if __name__ == "__main__":
    s, out = map(Path, sys.argv[1:])
    order_test(s)
    audit(s, out)

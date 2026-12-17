"""Compare reach of ranked turns and their preceding events. Labels are read only after packing."""

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "notes/ai-generated/event-links"
sys.path.insert(0, str(HERE.parent / "ledger"))
from evaluate_ledger import plan, prev
from select_timeline import weave


def links(events, messages):
    last = {}
    result = {}
    for i, (role, prior, chars) in enumerate(events):
        assert 0 <= role < 6 and 3 <= chars <= 142
        k = messages[i][0], role
        assert prior == last.get(k)
        if prior is not None:
            result[i] = prior
        last[k] = i
    return result


def select(s):
    data = json.loads((OUT / (s + ".json")).read_text())
    old = json.loads((OUT.parent / "ledger" / (s + ".json")).read_text())
    selections = []
    for i, ((scope, costs, oldchoices), features) in enumerate(
        zip(plan(s), prev.read(s, "inputs"), strict=True)
    ):
        g = data[i // 2]
        msg = old[i // 2]["messages"]
        assert g["scope"] == scope == old[i // 2]["scope"] and len(costs) == len(msg) == len(
            g["events"]
        )
        rank = g["queries"][i % 2]
        earlier = links(g["events"], msg)
        assert len(rank) == len(set(rank)) == min(160, len(costs))
        expanded = list(dict.fromkeys(weave(rank, [earlier[p] for p in rank if p in earlier])))
        arms = {}
        for method in ("rrf", "base"):
            arms[method] = (oldchoices[method], costs)
        for method, order in (("turn", rank), ("previous", expanded)):
            arms[method] = (prev.fit(order, costs, 20000), costs)
            arms[method + "_open"] = (
                prev.candidates(costs, features["lengths"], order)["early_rounds"],
                costs,
            )
        for method, prices in (
            ("lead", [min(142, v) for v in costs]),
            ("classification", [r[2] for r in g["events"]]),
        ):
            arms[method] = (prev.fit(rank, prices, 20000), prices)
        selections.append((scope, arms))
    return selections


def main(dest):
    frozen = {s: select(s) for s in prev.SPLITS}
    details = []
    grouped = defaultdict(list)
    for s, cases in frozen.items():
        for q, ((scope, arms), ref) in enumerate(
            zip(cases, prev.read(s, "references"), strict=True), 1
        ):
            assert scope == ref["thread"]
            modes = (
                ["all"]
                if s == "500K"
                else ["lower", "upper"] + ([] if ref["ambiguous"] else ["unique"])
            )
            for mode in modes:
                for name, (idx, prices) in arms.items():
                    assert idx == sorted(set(idx))
                    chars = sum(prices[j] for j in idx)
                    assert chars <= 20000
                    hits, complete, _ = prev.score(ref["groups"], set(idx), mode != "upper")
                    baseline = prev.score(ref["groups"], set(arms["rrf"][0]), mode != "upper")[1]
                    r = {
                        "split": s,
                        "mode": mode,
                        "q": q,
                        "thread": scope,
                        "method": name,
                        "extent": "source_touched" if name in ("lead", "classification") else "whole",
                        "chars": chars,
                        "n": len(idx),
                        "groups": len(ref["groups"]),
                        "hits": hits,
                        "complete": complete,
                        "baseline": baseline,
                    }
                    details.append(r)
                    grouped[s, mode, name].append(r)
    totals = []
    for (s, mode, name), rows in grouped.items():
        assert len(rows) == (62 if mode == "unique" else 70)
        delta = prev.paired(rows) if name == "turn" and mode in ("all", "unique") else [""] * 6
        totals.append(
            {
                "split": s,
                "mode": mode,
                "method": name,
                "extent": rows[0]["extent"],
                "n": len(rows),
                "complete": sum(r["complete"] for r in rows),
                "hits": sum(r["hits"] for r in rows),
                "groups": sum(r["groups"] for r in rows),
                "wins": sum(r["complete"] > r["baseline"] for r in rows),
                "losses": sum(r["complete"] < r["baseline"] for r in rows),
                "delta_pp": delta[0],
                "lo_pp": delta[1],
                "hi_pp": delta[2],
                "p": delta[5],
            }
        )
    prev.write(dest, "summary.csv", totals)
    prev.write(dest, "by-question.csv", details)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(Path(sys.argv[1]))

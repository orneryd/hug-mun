"""Apply the field guard to full-priced fictional reports and dependent relays."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from contribution import request
from cover import select, union
from examples import NOTES
from fiction import police
from measure import save
from reports import table
from selection import verified

from bound_fields import POLICIES, load, masks_for


def run(s, t, w, x, z, u, base, ledger, out):
    first = police.prior(t / "one", "ordinary")
    prior = police.prior(u, "peak")
    raw = table(NOTES / "reports.csv")
    cases = {
        (case["stage"], case["source"]): case
        for case in police.propose(s / "evidence-stop-v1/native")
    }
    calls = Counter()
    coverage = {}

    def propose(key, order, pending, guided):
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        query = police.load(x / "queries" / name)
        q = request(query["reads"][0]["text"])

        shown = police.delivered(first[key])
        walk = police.load(x / "walks" / name)
        pairs = verified(x, name, walk)
        route = police.load(z / "routes" / name)[int(cap == 1024)]
        edges = [(a, b) for a, b in pairs if a in shown or b in shown]
        linked = {k for a, b in edges for k in (a, b) if k not in shown}
        assert linked == set(route["Linked"]) - shown and linked <= set(pending)
        hits = set(route["Guided"])
        assert hits == set(route["Linked"]) & set(walk["reads"][0]["pool"])
        view, overflow = police.deliver(raw, cases[stage, src], 10**7, "local")
        assert not overflow
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        for a, b in edges:
            for k in {a, b} - shown:
                r = raw[k]
                fees[k] = len(
                    police.wire(
                        [
                            "relay_link",
                            a,
                            b,
                            k,
                            r["source"],
                            int(r["received"]),
                            r["text"],
                        ]
                    )
                )
        old = police.delivered(prior[key])
        page = old - shown
        paid = sum(fees[k] for k in page)
        assert paid == prior[key]["bytes"] - first[key]["bytes"]
        docs = {
            r["id"]: {
                "content": r["text"],
                "role": raw[r["id"]]["source"],
                "time_anchor": int(raw[r["id"]]["received"]),
            }
            for r in query["reports"]
        }
        index = load(ledger, "fiction", docs, {b: a for a, b in pairs}, q[0])
        movable = page - prior[key]["links"].keys()
        tables, reward, counts = masks_for(q, index, order, movable)
        calls.update(counts)
        coverage[key] = tables, old
        candidates = linked - page
        rank = {
            k: 1000 * int(k in hits) + 100 * int(k in guided) + len(order) - i
            for i, k in enumerate(order)
        }
        calls.update(
            views=1,
            linked=len(linked),
            guided=len(hits & linked),
            no_link=int(not linked),
            candidates=len(candidates),
            no_candidate=int(not candidates),
        )
        result = {}
        for arm in POLICIES:
            m = tables[arm]
            take, drop, stats = select(
                old - movable,
                movable,
                candidates,
                m,
                reward,
                rank,
                fees,
                512 - paid,
                512,
                guard=True,
            )
            keep = (page - set(drop)) | set(take)
            calls.update(
                {arm + "_positive": stats["with_gain"], arm + "_accepted": len(take)}
            )
            result[arm] = sorted(pending, key=lambda k: (k not in keep, -rank[k]))
        return result

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    assert calls["views"] == 108
    assert police.prior(out, "cover") == police.prior(base, "cover")
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    for row in police.load(out / "incidents.json"):
        key = row["stage"], row["cap"], row["source"]
        old = prior[key]
        links = row["links"]
        tables, initial = coverage[key]
        m = tables.get(row["arm"], tables["cover"])
        before = union(initial, m)
        after = union(police.delivered(row), m)
        if row["arm"] in POLICIES:
            assert not before & ~after
            assert all(links[k] == v for k, v in old["links"].items())
        totals[key[:2] + (row["arm"],)].update(
            n=1,
            changed=int(police.delivered(row) != police.delivered(old)),
            lost_typed=len(old["links"].keys() - links.keys()),
            lost_signals=(before & ~after).bit_count(),
            ambiguous=sum(bool(alt) for _, alt, _ in links.values()),
            opposed=sum(len(set(alt)) > 1 for _, alt, _ in links.values()),
            cross_entity=sum(
                labels[k]["entity"] != labels[key[2]]["entity"] for k in links
            ),
        )
    save(
        out / "incident_detail.csv",
        [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in totals.items()],
    )
    save(out / "incident_calls.csv", [dict(calls)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

"""Rerank only authorized final-read candidates against their visible citation endpoints."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from contribution import contribution, features, request
from examples import NOTES
from fiction import police
from measure import save
from reports import table
from selection import verified


def run(s, t, w, x, z, out):
    first = police.prior(t / "one", "ordinary")
    prior = police.prior(z, "protected")
    calls = Counter()

    def propose(key, order, pending, guided):
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        query = police.load(x / "queries" / name)
        q = request(query["reads"][0]["text"])
        docs = {r["id"]: features(r["text"]) for r in query["reports"]}
        shown = police.delivered(first[key])
        walk = police.load(x / "walks" / name)
        pairs = verified(x, name, walk)
        route = police.load(z / "routes" / name)[int(cap == 1024)]
        edges = [(u, k) for a, b in pairs for u, k in ((a, b), (b, a)) if u in shown]
        assert sorted(k for u, k in edges) == sorted(route["Linked"])
        hits = set(route["Guided"])
        assert hits == set(route["Linked"]) & set(walk["reads"][0]["pool"])
        gain = Counter()
        for u, k in edges:
            if k in pending:
                gain[k] = max(gain[k], contribution(q, docs[u], docs[k]).total())
        fixed = prior[key]["links"]

        def rank(k):
            return (k not in hits, k not in gain, k not in guided)

        def boost(k):
            return (-gain[k], rank(k))

        baseline = sorted(pending, key=lambda k: (k not in fixed, rank(k)))
        selected = sorted(pending, key=lambda k: (k not in fixed, boost(k)))
        calls.update(
            views=1,
            empty=int(not gain),
            guided=sum(k in hits for k in gain),
            linked=len(gain),
            positive=sum(v > 0 for v in gain.values()),
            changed_order=int(selected != baseline),
        )
        return {
            "protected": baseline,
            "increment": selected,
            "unprotected": sorted(pending, key=boost),
        }

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    assert police.prior(out, "protected") == prior and calls["views"] == 108
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    for row in police.load(out / "incidents.json"):
        key = row["stage"], row["cap"], row["source"]
        old = prior[key]
        links = row["links"]
        if row["arm"] == "increment":
            assert all(links[k] == v for k, v in old["links"].items())
        totals[key[:2] + (row["arm"],)].update(
            n=1,
            changed=int(police.delivered(row) != police.delivered(old)),
            lost_typed=len(old["links"].keys() - links.keys()),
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

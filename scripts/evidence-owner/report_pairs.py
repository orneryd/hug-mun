"""Score only admitted report/citation pairs. A relay remains dependent evidence."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from examples import NOTES
from fiction import police
from measure import save
from owner_rank import ARMS, correction, exchange, extract, question, side
from reports import table
from selection import verified


def run(s, t, w, x, z, previous, out, *, arms=ARMS, rerank=None, planner=None):
    first = police.prior(t / "one", "ordinary")
    prior = police.prior(previous, "focused")
    raw = table(NOTES / "reports.csv")
    calls = Counter()
    kept = {}

    def propose(key, order, pending, guided):
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        text = police.load(x / "queries" / name)["reads"][0]["text"]
        assert text == raw[src]["text"]
        q = question(text)
        shown = police.delivered(first[key])
        old = police.delivered(prior[key])
        page = old - shown
        movable = page - prior[key]["links"].keys()
        walk = police.load(x / "walks" / name)
        pairs = verified(x, name, walk)
        route = police.load(z / "routes" / name)[int(cap == 1024)]
        links = {}
        for a, b in pairs:
            assert (
                a in order
                and b in order
                and int(raw[a]["received"]) <= int(raw[b]["received"])
            )
            for start, dest in ((a, b), (b, a)):
                if start in shown and dest not in shown:
                    assert dest not in links
                    links[dest] = (a, b, start)
        hits = set(route["Guided"])
        assert links.keys() == set(route["Linked"]) - shown and links.keys() <= set(
            pending
        )
        assert hits == set(route["Linked"]) & set(walk["reads"][0]["pool"])
        assert movable <= links.keys()
        available = links.keys() - old
        protected = {k for k in movable if correction(raw[k]["text"])}
        fees = {
            k: len(
                police.wire(
                    [
                        "relay_link",
                        a,
                        b,
                        k,
                        raw[k]["source"],
                        int(raw[k]["received"]),
                        raw[k]["text"],
                    ]
                )
            )
            for k, (a, b, _) in links.items()
        }

        def score(k):
            return side(q, extract(raw[k]["text"], q.words))

        scores = {k: (score(start), score(k)) for k, (_, _, start) in links.items()}
        plain = {k: len(order) - i for i, k in enumerate(order)}
        boost = {k: 1000 * int(k in hits) + 100 * int(k in guided) for k in order}
        calls.update(
            views=1,
            linked=len(links),
            no_link=int(not links),
            no_guided=int(not hits),
            eligible=len(available),
            to_original=sum(k == links[k][0] for k in available),
            to_relay=sum(k == links[k][1] for k in available),
        )
        result = {}
        for arm in arms:
            # A citation query needs a connection on both sides. No dialogue speaker assumed.
            policy, rank = (
                (arm, plain) if rerank is None else rerank(arm, key, available, plain)
            )
            take, drop, queue, _ = exchange(
                policy,
                "both",
                scores,
                available,
                movable,
                protected,
                fees,
                512 - prior[key]["bytes"] + first[key]["bytes"],
                hits,
                rank,
                boost,
                512,
                order=planner(arm, key, available, plain, boost, scores, links)
                if planner
                else None,
            )
            calls.update({arm + "_pass": len(queue), arm + "_take": len(take)})
            keep = (page - set(drop)) | set(take)
            kept[key, arm] = keep
            result[arm] = sorted(
                pending,
                key=lambda k: (
                    k not in keep,
                    -plain[k] - (0 if arm == "direct_pair" else boost[k]),
                ),
            )
        return result

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    assert calls["views"] == 108
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    for row in police.load(out / "incidents.json"):
        a = row["arm"]
        if a not in arms:
            continue
        key = row["stage"], row["cap"], row["source"]
        before = prior[key]
        current = police.delivered(row)
        assert kept[key, a] <= current
        assert all(row["links"][k] == v for k, v in before["links"].items())
        links = row["links"]
        totals[key[:2] + (a,)].update(
            n=1,
            changed=int(current != police.delivered(before)),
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

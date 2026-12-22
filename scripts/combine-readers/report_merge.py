"""Repack pending citation links from both frozen fictional queues at full wire cost."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from examples import NOTES
from fiction import police
from measure import save
from merge_reader import choose, signal
from owner_rank import correction, extract, question, side
from reports import table
from selection import verified

MODES = (
    "combined",
    "no_tie",
    "no_boost",
    "same_threshold",
    "penalty",
    "one_more",
    "require_guided",
)


def run(s, t, w, x, z, u, prior, out):
    initial = police.prior(t / "one", "ordinary")
    anchor = police.prior(u, "peak")
    paired = police.prior(prior, "neutral_pair")
    raw = table(NOTES / "reports.csv")
    calls = Counter()
    required = {}

    def propose(key, order, pending, guided):
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        walk = police.load(x / "walks" / name)
        edges = verified(x, name, walk)
        route = police.load(z / "routes" / name)[int(cap == 1024)]
        q = question(raw[src]["text"])
        visible = police.delivered(initial[key])
        old = police.delivered(anchor[key])
        page = old - visible
        movable = page - anchor[key]["links"].keys()
        prices = {}
        signals = {}
        for a, b in edges:
            assert (
                a in order
                and b in order
                and int(raw[a]["received"]) <= int(raw[b]["received"])
            )
            for k, l in ((b, a), (a, b)):
                if l not in visible or k in visible:
                    continue
                assert k not in prices
                r = raw[k]
                prices[k] = len(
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
                signals[k] = signal(
                    *(side(q, extract(raw[j]["text"], q.words)) for j in (l, k))
                )
        hits = set(route["Guided"])
        assert prices.keys() == set(route["Linked"]) - visible and hits == set(
            route["Linked"]
        ) & set(walk["reads"][0]["pool"])
        bids = (police.delivered(paired[key]) - old) & prices.keys()
        assert bids <= set(pending) and movable <= prices.keys()
        spent = anchor[key]["bytes"] - initial[key]["bytes"]
        rank = {k: len(order) - j for j, k in enumerate(order)}
        boost = {k: 1000 * int(k in hits) + 100 * int(k in guided) for k in order}
        pins = {k for k in movable if correction(raw[k]["text"])}
        calls.update(
            n=1,
            eligible=len(prices.keys() - old),
            proposed=len(bids),
            empty=int(not bids),
            relays=sum(b in bids for a, b in edges),
            guided=len(hits & bids),
        )
        result = {}
        for mode in MODES:
            take, drop, _ = choose(
                mode,
                "both",
                signals,
                bids,
                movable,
                pins,
                prices,
                512 - spent,
                spent,
                hits,
                rank,
                boost,
                512,
            )
            keep = (page - set(drop)) | set(take)
            required[key, mode] = keep
            calls[mode] += len(take)
            result[mode] = sorted(
                pending,
                key=lambda k: (
                    k not in keep,
                    -rank[k] - (0 if mode == "no_boost" else boost[k]),
                ),
            )
        return result

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    for row in police.load(out / "incidents.json"):
        mode = row["arm"]
        if mode not in MODES:
            continue
        key = row["stage"], row["cap"], row["source"]
        current = police.delivered(row)
        links = row["links"]
        assert required[key, mode] <= current
        assert all(links[k] == v for k, v in anchor[key]["links"].items())
        totals[key[:2] + (mode,)].update(
            n=1,
            diff_anchor=int(current != police.delivered(anchor[key])),
            diff_pair=int(current != police.delivered(paired[key])),
            ambiguous=sum(bool(alt) for _, alt, _ in links.values()),
            opposed=sum(len(set(alt)) > 1 for _, alt, _ in links.values()),
            cross_entity=sum(
                labels[k]["entity"] != labels[key[2]]["entity"] for k in links
            ),
        )
    assert calls["n"] == 108
    save(
        out / "incident_detail.csv",
        [
            dict(stage=stage, cap=cap, arm=a, **v)
            for (stage, cap, a), v in totals.items()
        ],
    )
    save(out / "incident_calls.csv", [dict(calls)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

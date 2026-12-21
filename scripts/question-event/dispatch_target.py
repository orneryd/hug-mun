"""Fictional request text identifies its source report. Only visible citation links count."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from examples import NOTES
from fiction import police
from measure import save
from reports import table
from selection import verified
from target import ARMS, actions, bind, compare, substantive


def run(s, t, w, x, z, u, previous, out):
    first = police.prior(t / "one", "ordinary")
    prior = police.prior(u, "peak")
    reference = police.prior(previous, "bound")
    raw = table(NOTES / "reports.csv")
    parsed = police.load(out / "questions.json")["fiction"]
    calls = Counter()
    kept = {}

    def propose(key, order, pending, guided):
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        query = police.load(x / "queries" / name)
        text, frames = parsed[src]
        assert text == query["reads"][0]["text"] == raw[src]["text"]
        shown = police.delivered(first[key])
        old = police.delivered(prior[key])
        page = old - shown
        movable = page - prior[key]["links"].keys()
        walk = police.load(x / "walks" / name)
        pairs = verified(x, name, walk)
        route = police.load(z / "routes" / name)[int(cap == 1024)]
        links = {}
        for a, b in pairs:
            for start, dest in ((a, b), (b, a)):
                if start in shown and dest not in shown:
                    links[dest] = (a, b)
        hits = set(route["Guided"])
        assert links.keys() == set(route["Linked"]) - shown and links.keys() <= set(
            pending
        )
        assert hits == set(route["Linked"]) & set(walk["reads"][0]["pool"])
        assert movable <= links.keys()
        by_verb = defaultdict(list)
        docs = {k: {"content": raw[k]["text"]} for k in order}
        for k in shown:
            for a in actions(k, *parsed[k]):
                by_verb[a.verb].append(a)
        addr, family, status = bind(text, frames, by_verb, shown)
        calls[status] += 1
        # Respect the request's report address, even if the parser prefers another report.
        neighbors = [k for k, pair in links.items() if src in pair and k not in old]
        options = [k for k in neighbors if substantive(raw[k]["text"], text)]
        target = options[0] if len(options) == 1 and addr and addr[0] == src else None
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
            for k, (a, b) in links.items()
        }
        related = {k for k, pair in links.items() if family.intersection(pair)}
        plain = {k: len(order) - i for i, k in enumerate(order)}
        rank = {
            k: plain[k] + 1000 * int(k in hits) + 100 * int(k in guided) for k in order
        }
        moves, stats = compare(
            text,
            docs,
            old,
            movable,
            related,
            target,
            hits,
            fees,
            512 - prior[key]["bytes"] + first[key]["bytes"],
            512,
            rank,
            plain,
        )
        calls.update(stats)
        calls.update(
            views=1,
            linked=len(links),
            no_link=int(not links),
            neighbors=len(neighbors),
            pending_links=len(links.keys() - page),
            no_guided=int(not hits),
        )
        result = {}
        for arm, move in moves.items():
            keep = (page - set(move[1:])) | set(move[:1])
            kept[key, arm] = keep
            result[arm] = sorted(
                pending,
                key=lambda k: (k not in keep, -(plain if arm == "direct" else rank)[k]),
            )
        return result

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    assert calls["views"] == 108
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    for row in police.load(out / "incidents.json"):
        a = row["arm"]
        if a not in ARMS:
            continue
        key = row["stage"], row["cap"], row["source"]
        before = prior[key]
        current = police.delivered(row)
        assert kept[key, a] <= current
        assert all(row["links"][k] == v for k, v in before["links"].items())
        links = row["links"]
        totals[key[:2] + (a,)].update(
            n=1,
            changed_vs_bound=int(current != police.delivered(reference[key])),
            changed_vs_peak=int(current != police.delivered(before)),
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

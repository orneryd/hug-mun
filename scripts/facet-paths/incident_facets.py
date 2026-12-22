"""Independent clue search over only the admitted report snapshot."""

from collections import Counter, defaultdict

from examples import NOTES
from facets import ARMS, Postings, features, graph
from fiction import police
from measure import save
from reports import table
from selection import verified


def fiction_trial(s, t, w, x, z, timelines, parsed, out):
    first = police.prior(t / "one", "ordinary")
    prior = police.prior(w, "guided_cursor")
    raw = table(NOTES / "reports.csv")
    stats = defaultdict(Counter)
    choices = {}

    def propose(key, order, pending, guided):
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        walk = police.load(x / "walks" / name)
        pairs = verified(x, name, walk)
        shown = police.delivered(first[key])
        route = police.load(z / "routes" / name)[int(cap == 1024)]
        linked = [v for a, b in pairs for u, v in ((a, b), (b, a)) if u in shown]
        assert route["Starts"] == len(shown) and sorted(linked) == sorted(
            route["Linked"]
        )
        boost = set(route["Guided"])
        assert boost == set(linked) & set(walk["reads"][0]["pool"])
        fixed = set(prior[key]["links"])
        available = set(pending) - fixed
        query = features(raw[src]["text"], parsed[raw[src]["text"]])
        idx = Postings({k: raw[k]["text"] for k in order}, [query])
        edges = graph(idx.scope, pairs, police.load(timelines / "streams" / name))
        base = {k: len(order) - j for j, k in enumerate(order)}
        queues, witness, _counts = idx.query(
            query,
            shown - {src},
            available,
            edges,
            base,
            {k: 100 for k in guided | boost},
        )
        ordinary = sorted(pending, key=lambda k: k not in guided)
        result = {}
        for a in ARMS:
            hot = queues[a]
            choices[key, a] = hot[:1]
            stats[stage, cap, a].update(
                requests=1,
                eligible=len(available),
                linked=len(set(linked) & available),
                guided=len((guided | boost) & available),
                offers=len(hot),
                activated=int(bool(hot)),
                paired=int(
                    bool(hot) and a == "intersect" and witness[hot[0]][4] == "pair"
                ),
                chained=int(
                    bool(hot) and a == "intersect" and witness[hot[0]][4] == "timeline"
                ),
            )
            result[a] = (
                sorted(ordinary, key=lambda k: (k not in fixed, k != hot[0]))
                if hot
                else ordinary
            )
        return result

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    rows = police.load(out / "incidents.json")
    assert [r for r in rows if r["arm"] not in ARMS] == police.load(
        w / "incidents.json"
    )
    for r in rows:
        a = r["arm"]
        if a not in ARMS:
            continue
        key = r["stage"], r["cap"], r["source"]
        old = prior[key]
        links = r["links"]
        assert all(links[k] == v for k, v in old["links"].items())
        chosen = choices[key, a]
        totals[key[:2] + (a,)].update(
            n=1,
            changed=int(police.delivered(r) != police.delivered(old)),
            ambiguous=sum(bool(alt) for _, alt, _ in links.values()),
            opposed=sum(len(set(alt)) > 1 for _, alt, _ in links.values()),
            cross_entity=sum(
                labels[k]["entity"] != labels[key[2]]["entity"] for k in links
            ),
            proposed_wrong=sum(
                labels[k]["entity"] != labels[key[2]]["entity"] for k in chosen
            ),
            delivered=sum(k in police.delivered(r) for k in chosen),
        )
    for file, rows in (("report_paths", stats), ("incident_detail", totals)):
        assert sum(
            v.get("requests", v.get("n", 0)) for v in rows.values()
        ) == 108 * len(ARMS)
        save(
            out / (file + ".csv"),
            [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in rows.items()],
        )

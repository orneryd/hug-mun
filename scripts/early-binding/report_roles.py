"""Reorder only the last admitted relay and report read."""

from collections import Counter, defaultdict

from examples import NOTES
from fiction import police
from follow_role import Fiction, gather, priorities
from measure import save
from reports import table
from scope_binding import extract
from selection import verified


def fiction_trial(s, t, w, x, z, questions, out):
    first = police.prior(t / "one", "ordinary")
    prior = police.prior(w, "guided_cursor")
    f = Fiction(
        questions,
        table(NOTES / "reports.csv"),
        {k: police.delivered(r) for k, r in first.items()},
    )

    def propose(key, order, pending, guided):
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        walk = police.load(x / "walks" / name)
        pairs = verified(x, name, walk)
        shown = f.shown[key]
        route = police.load(z / "routes" / name)[int(cap == 1024)]
        linked = [v for a, b in pairs for u, v in ((a, b), (b, a)) if u in shown]
        assert route["Starts"] == len(shown) and sorted(linked) == sorted(
            route["Linked"]
        )
        boost = set(route["Guided"])
        assert boost == set(linked) & set(walk["reads"][0]["pool"])
        fixed = set(prior[key]["links"])
        available = set(pending) - fixed
        assert available <= set(order)
        counts, hits = gather(
            f.index, extract(*f.rows[src]), shown, available, f.clock, f.clock[src]
        )
        f.stats[key[:2]].update(counts)
        f.stats[key[:2]].update(
            requests=1,
            eligible=len(available),
            linked=len(set(linked) & available),
            guided=len((guided | boost) & available),
            matches=len(hits),
            activated=int(bool(hits)),
        )
        ordinary = sorted(pending, key=lambda k: k not in guided)
        ranks = {k: len(order) - i for i, k in enumerate(order)}
        hot = priorities(hits, ranks, {k: 100 for k in boost | guided})
        if not hot:
            return {"early": ordinary}
        return {"early": sorted(ordinary, key=lambda k: (k not in fixed, k != hot[0]))}

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    rows = police.load(out / "incidents.json")
    assert [r for r in rows if r["arm"] != "early"] == police.load(w / "incidents.json")
    for r in rows:
        if r["arm"] != "early":
            continue
        key = r["stage"], r["cap"], r["source"]
        old = prior[key]
        links = r["links"]
        assert all(links[k] == v for k, v in old["links"].items())
        totals[key[:2]].update(
            n=1,
            changed=int(police.delivered(r) != police.delivered(old)),
            ambiguous=sum(bool(alt) for _, alt, _ in links.values()),
            opposed=sum(len(set(alt)) > 1 for _, alt, _ in links.values()),
            cross_entity=sum(
                labels[k]["entity"] != labels[key[2]]["entity"] for k in links
            ),
        )
    for file, stats in (("report_paths", f.stats), ("incident_detail", totals)):
        assert sum(v.get("requests", v.get("n", 0)) for v in stats.values()) == 108
        save(
            out / (file + ".csv"),
            [dict(stage=t, cap=c, **v) for (t, c), v in stats.items()],
        )

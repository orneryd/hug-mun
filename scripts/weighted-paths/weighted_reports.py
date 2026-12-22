"""Apply the same queue and guard to the admitted final fictional report read."""

import json
from collections import Counter, defaultdict

from examples import NOTES
from facets import Postings, features, graph
from fiction import police
from measure import save
from reports import table
from selection import verified
from weighting import ARMS, ORDER, exposed, ranked_paths, veto


def fiction_trial(s, t, w, x, z, timelines, parsed, out):
    first = police.prior(t / "one", "ordinary")
    prior = police.prior(w, "guided_cursor")
    raw = table(NOTES / "reports.csv")
    cases = {
        (c["stage"], c["source"]): c
        for c in police.propose(s / "evidence-stop-v1/native")
    }
    stats = defaultdict(Counter)
    chosen = {}
    expected = {}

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
        old = police.delivered(prior[key])
        available = set(pending) - fixed
        query = features(raw[src]["text"], parsed[raw[src]["text"]])
        idx = Postings({k: raw[k]["text"] for k in order}, [query])
        edges = graph(idx.scope, pairs, police.load(timelines / "streams" / name))
        base = {k: len(order) - j for j, k in enumerate(order)}
        bonus = {k: 100 for k in guided | boost}
        ranks = {k: base[k] + bonus.get(k, 0) for k in order}
        queues, joined, local, _ = ranked_paths(
            idx, query, shown - {src}, available, edges, base, bonus
        )
        ordinary = sorted(pending, key=lambda k: k not in guided)
        matched = exposed(idx, query, old)
        # Preview using the same whole-record wire costs as the cursor.
        case = cases[stage, src]
        view, overflow = police.deliver(raw, case, 10**7, "local")
        assert not overflow
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        active = [p for p in pairs if shown.intersection(p)]
        relay = {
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
            for a, b in active
            for k in {a, b} - shown
        }
        opts = police.options(case)
        result = {}
        for a in (*ARMS, "union"):
            o = ORDER.get(a, a)
            k = queues[o][0] if queues[o] else None
            proposal = (
                sorted(ordinary, key=lambda u: (u not in fixed, u != k))
                if k
                else ordinary
            )
            preview = police.follow(first[key], a, proposal, active, relay, fees, opts)
            got = police.delivered(preview)
            assert fixed <= got
            reason = veto(
                "weighted" if a == "union" else a,
                k if k in got - old else None,
                old - got,
                matched,
                base if o == "no_vote" else ranks,
            )
            result[a] = ordinary if reason else proposal
            expected[key, a] = old if reason else got
            chosen[key, a] = k
            hit = (local if o in ("rare", "local") else joined).get(k)
            stats[stage, cap, a].update(
                views=1,
                pending=len(available),
                offers=len(queues[o]),
                proposed=int(bool(k)),
                paired=int(bool(hit) and hit[4] == "pair"),
                chained=int(bool(hit) and hit[4] == "timeline"),
                blocked=int(bool(reason)),
                fallback=int(not k or bool(reason)),
                linked=len(set(linked) & available),
                guided=len((guided | boost) & available),
            )
        return result

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    rows = police.load(out / "incidents.json")
    assert [r for r in rows if r["arm"] not in (*ARMS, "union")] == police.load(
        w / "incidents.json"
    )
    for r in rows:
        a = r["arm"]
        if a not in (*ARMS, "union"):
            continue
        key = r["stage"], r["cap"], r["source"]
        old = prior[key]
        links = r["links"]
        got = police.delivered(r)
        assert got == expected[key, a]
        assert all(links[k] == v for k, v in old["links"].items())
        k = chosen[key, a]
        wrong = bool(k and labels[k]["entity"] != labels[key[2]]["entity"])
        extra = got - police.delivered(old)
        totals[key[:2] + (a,)].update(
            n=1,
            changed=int(got != police.delivered(old)),
            ambiguous=sum(bool(alt) for _, alt, _ in links.values()),
            opposed=sum(len(set(alt)) > 1 for _, alt, _ in links.values()),
            cross_entity=sum(
                labels[u]["entity"] != labels[key[2]]["entity"] for u in links
            ),
            wrong_offer=int(wrong),
            wrong_new=sum(
                labels[u]["entity"] != labels[key[2]]["entity"] for u in extra
            ),
            added=len(extra),
            removed=len(police.delivered(old) - got),
        )
    for file, data in (("report_paths", stats), ("incident_detail", totals)):
        assert sum(v.get("views", v.get("n", 0)) for v in data.values()) == 108 * (
            len(ARMS) + 1
        )
        save(
            out / (file + ".csv"),
            [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in data.items()],
        )

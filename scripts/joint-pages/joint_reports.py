"""Repack the two fictional report reads from frozen admission and walk records."""

import json
from collections import Counter, defaultdict

from examples import NOTES
from facets import Postings, features, graph
from fiction import police
from measure import save
from packing import POLICIES, Offer, Pages, protections
from reports import table
from selection import verified
from weighting import exposed, ranked_paths


def fiction_trial(s, t, w, x, z, timelines, parsed, out):
    initial = police.prior(s / "event-review-v1/clean/main", "initial")
    first = police.prior(t / "one", "ordinary")
    prior = police.prior(w, "guided_cursor")
    raw = table(NOTES / "reports.csv")
    cases = {
        (c["stage"], c["source"]): c
        for c in police.propose(s / "evidence-stop-v1/native")
    }
    rows = list(prior.values())
    assert len(prior) == 108 and initial.keys() == prior.keys() == first.keys()
    for key, record in prior.items():
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        start = police.delivered(initial[key])
        shown = police.delivered(first[key])
        old = police.delivered(record)
        assert start <= shown <= old
        left, right = shown - start, old - shown
        order = police.load(w / "native" / name)
        tick = lambda k: int(raw[k]["received"])
        assert order == sorted(
            (k for k in raw if stage != "arrival" or tick(k) <= tick(src)),
            key=lambda k: (tick(k), k),
        )
        walk = police.load(x / "walks" / name)
        pairs = verified(x, name, walk)
        route = police.load(z / "routes" / name)[int(cap == 1024)]
        boost = set(route["Guided"])
        linked = [v for a, b in pairs for u, v in ((a, b), (b, a)) if u in shown]
        assert sorted(linked) == sorted(route["Linked"])
        assert boost == set(linked) & set(walk["reads"][0]["pool"])
        guided = set(police.load(t / "one/walks" / name)["reads"][0]["guided"])
        case = cases[stage, src]
        opts = police.options(case)
        view, overflow = police.deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        assert not overflow and fees.keys() == opts.keys()
        active = [p for p in pairs if shown.intersection(p)]
        relay = {
            k: len(
                police.wire(
                    ["relay_link", a, b, k, raw[k]["source"], tick(k), raw[k]["text"]]
                )
            )
            for a, b in active
            for k in (a, b)
            if k not in shown or k in record["relays"]
        }
        price = fees | relay
        available = (opts.keys() | relay.keys()) - old
        assert old | available <= set(order)
        query = features(raw[src]["text"], parsed[raw[src]["text"]])
        idx = Postings({k: raw[k]["text"] for k in order}, [query])
        edges = graph(idx.scope, pairs, police.load(timelines / "streams" / name))
        base = {k: len(order) - j for j, k in enumerate(order)}
        bonus = {k: 100 for k in guided | boost}
        ranks = {k: base[k] + bonus.get(k, 0) for k in order}
        queues, hits, _, _ = ranked_paths(
            idx, query, shown - {src}, available, edges, base, bonus
        )
        # Preserve the path used to decode each relay, including the sending page.
        locked = {u for p in active if set(p) & set(record["relays"]) for u in p}
        pinned = locked | set(record["links"]) | exposed(idx, query, old)
        pages = Pages(
            left,
            right,
            price,
            (0, 0),
            512,
            locked,
            pinned,
            protections(old, left | right, edges),
        )
        assert initial[key]["bytes"] + pages.cost(left) == first[key]["bytes"]
        assert initial[key]["bytes"] + pages.total == record["bytes"]
        offers = {}
        for k, v in hits.items():
            anchors = {v[5]} if v[4] != "local" else set()
            if k in relay:
                anchors.update(u for p in active if k in p for u in p if u in shown)
            assert anchors <= shown
            offers[k] = Offer(k, frozenset([k]), frozenset(anchors), 0)
        for a in POLICIES:
            skip = a == "no_guide"
            queue = [offers[k] for k in queues["no_vote" if skip else "weighted"]]
            k, l, r, bill = pages.pack(queue, base if skip else ranks, a)
            got = start | l | r
            relays = (set(record["relays"]) | relay.keys()) & got
            links = {u: opts[u] for u in sorted(got - {src} - relays)}
            assert set(record["links"]) <= links.keys() and got <= set(order)
            assert not k or offers[k].anchors <= start | l
            assert record["decision"] is None and max(bill) <= 512
            rows.append(
                dict(
                    record,
                    arm=a,
                    links=links,
                    relays=sorted(relays),
                    pairs=[p for p in pairs if (start | l).intersection(p)],
                    bytes=initial[key]["bytes"] + sum(bill),
                    pages=[sorted(l), sorted(r)],
                    bills=bill,
                    offers=len(queue),
                    moved=len((left ^ l) & got),
                )
            )
    (out / "incidents.json").write_bytes(police.wire(rows))


def grade_reports(w, out):
    prior = police.prior(w, "guided_cursor")
    police.grade(out)
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    for r in police.load(out / "incidents.json"):
        key = r["stage"], r["cap"], r["source"]
        old = prior[key]
        links = r["links"]
        got = police.delivered(r)
        assert all(links[k] == v for k, v in old["links"].items())
        extra = got - police.delivered(old)
        totals[key[:2] + (r["arm"],)].update(
            n=1,
            changed=int(got != police.delivered(old)),
            offers=r.get("offers", 0),
            moved=r.get("moved", 0),
            ambiguous=sum(bool(alt) for _, alt, _ in links.values()),
            opposed=sum(len(set(alt)) > 1 for _, alt, _ in links.values()),
            cross_entity=sum(
                labels[u]["entity"] != labels[key[2]]["entity"] for u in links
            ),
            wrong_new=sum(
                labels[u]["entity"] != labels[key[2]]["entity"] for u in extra
            ),
            added=len(extra),
            removed=len(police.delivered(old) - got),
            abstain=int(r["decision"] is None),
        )
    save(
        out / "incident_detail.csv",
        [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in totals.items()],
    )

"""Produce both page depths before opening reference addresses."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from bound_search import rank
from field_view import FieldReader
from measure import save
from search_chain import permute

from requests_follow import forms

ARMS = ("walk", "repeat", "fragment", "pool", "wide_repeat", "new_whole", "new_part")
CHANNELS = {
    "repeat": ("whole", "guided"),
    "fragment": ("part", "guided"),
    "pool": ("part", "wide"),
    "wide_repeat": ("whole", "wide"),
    "new_whole": ("whole", "guided"),
    "new_part": ("part", "guided"),
}


def schedule(walk, cut, candidates, terms, documents):
    """Rank only unseen hits, returning the untouched prefix and a complete tail."""
    seen = set(walk[:cut])
    hits = set(candidates) - seen
    promoted = [i for i in walk if i in hits]
    promoted.sort(key=lambda i: -len(terms & documents[i]))
    selected = promoted[:8]
    return permute([*walk[:cut], *selected], walk), selected


def run(s, graph, out):
    totals = defaultdict(Counter)
    for cap in (96, 120):
        dest = out / str(cap)
        dest.mkdir()
        (dest / "orders").mkdir()
        (dest / "input").symlink_to(graph / "input", target_is_directory=True)
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            file = k + ".json"
            r = FieldReader(s / "chain-reader-v1/final/chains", g)
            raw = json.loads((graph / "input" / file).read_text())
            queries = json.loads((graph / "queries" / file).read_text())
            native = json.loads((graph / "projected" / file).read_text())
            assert (
                native["answers"]
                == json.loads(
                    (s / "name-register-v1/full/projected" / file).read_text()
                )["answers"]
            )
            second = json.loads((graph / "restart" / file).read_text())
            assert second["answers"] == native["answers"] and len(second["more"]) == 80
            documents = [forms(u["text"]) for u in raw["reports"]]
            assert r.keys == [u["id"] for u in raw["reports"]]
            prior = json.loads((s / "bound-reader-v1/replay/bound" / file).read_text())
            index = {u: i for i, u in enumerate(r.keys)}
            for cap in (96, 120):
                for arm in ARMS[1:]:
                    r.orders[arm] = np.empty_like(r.orders["walk"])
                decisions = []
                for qi, old in enumerate(prior["answers"]):
                    w = r.orders["walk"][qi]
                    cut = cap - 24
                    h = 2 * qi + int(cut == 96)
                    p = queries[h]
                    answer = native["more"][h]
                    assert (
                        p["cut"] == answer["cut"] == cut
                        and p["index"] == answer["index"] == qi
                    )
                    active = p["focus"] is not None
                    terms = (
                        {t for _, _, t in p["checks"][p["focus"]][0]}
                        if active
                        else set()
                    )
                    seen = set(w[:cut])
                    if active:
                        assert not any(terms <= documents[i] for i in seen)
                        assert len(p["base"]) == 4 and all(
                            index[u] in seen for u in p["base"]
                        )
                    else:
                        assert len(answer) == 2
                    traces = {}
                    fields = {}
                    for arm in ARMS:
                        hits = []
                        held = []
                        reached = 0
                        if arm != "walk" and active:
                            query, channel = CHANNELS[arm]
                            result = answer[query]
                            assert result["base"] == p["base"]
                            if arm.startswith("new_"):
                                unseen = [
                                    u for u in result["wide"] if index[u] not in seen
                                ]
                                step = second["more"][2 * h + int(query == "part")]
                                assert step["cut"] == cut and step["index"] == qi
                                if unseen:
                                    result = step["new"]
                                    assert result["base"] == unseen[:4]
                                    assert [
                                        u
                                        for u in result["wide"]
                                        if index[u] not in seen
                                    ] == unseen
                                else:
                                    assert "new" not in step
                                    result = {"guided": [], "held": [], "reached": 0}
                            hits = [index[u] for u in result[channel]]
                            if channel == "guided":
                                reached = result["reached"]
                                held = result["held"]
                                assert set(held) <= set(result[channel])
                        order, picked = schedule(w, cut, hits, terms, documents)
                        assert np.array_equal(order[:cut], w[:cut]) and np.array_equal(
                            np.sort(order), np.arange(len(w))
                        )
                        if arm != "walk":
                            r.orders[arm][qi] = order
                        rows = r.fetch(qi, count=cap, arm=arm)
                        assert rows["decision"] is None
                        if cap == 96 and np.array_equal(order[:cap], w[:cap]):
                            fields[arm] = old["ranking"]["bound"]
                        else:
                            fields[arm] = rank(
                                old["request"], rows, g["values"], prior["frames"]
                            )["ranking"]["bound"]
                        contributed = set(order[:cap]) - set(w[:cap])
                        assert contributed <= set(picked)
                        covered = active and any(
                            terms <= documents[i] for i in order[cut:cap]
                        )
                        totals[cap, arm].update(
                            n=1,
                            active=int(active),
                            no_request=int(not active),
                            guided_miss=int(
                                active
                                and arm
                                in ("repeat", "fragment", "new_whole", "new_part")
                                and reached == 0
                            ),
                            no_unseen=int(active and not picked),
                            selected=len(picked),
                            different=int(bool(contributed)),
                            added=len(contributed),
                            covered=int(covered),
                            held=len(held),
                        )
                        traces[arm] = {
                            "added": sorted(map(int, contributed)),
                            "selected": list(map(int, picked)),
                            "challenges": held,
                            "covered": covered,
                        }
                    decisions.append(
                        {
                            "fields": fields,
                            "active": active,
                            "paths": traces,
                            "decision": None,
                        }
                    )
                assert len(decisions) == 20
                prefix = out / str(cap) / "orders"
                (prefix / file).write_text(json.dumps(decisions, separators=(",", ":")))
                np.savez(prefix / (k + ".npz"), **{a: r.orders[a] for a in ARMS})
            print(k, flush=True)
    assert len(totals) == 2 * len(ARMS) and all(c["n"] == 2000 for c in totals.values())
    save(
        out / "flow.csv", [dict(cap=cap, arm=a, **v) for (cap, a), v in totals.items()]
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

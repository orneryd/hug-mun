"""Protect the guided reader's typed links, including every ambiguous direction."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from examples import NOTES
from measure import save
from reports import table
from selection import verified

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "logical-cursor"))
import police


def run(s, t, w, x, out):
    first = police.prior(t / "one", "ordinary")
    base = police.prior(w, "guided_cursor")
    totals = defaultdict(Counter)
    calls = Counter()
    choices = {}

    def propose(key, order, pending, guided):
        stage, cap, src = key
        name = f"fiction-{stage}-{src}.json"
        walk = police.load(x / "walks" / name)
        pairs = verified(x, name, walk)
        shown = police.delivered(first[key])
        route = police.load(out / "routes" / name)[int(cap == 1024)]
        expected = [k for a, b in pairs for u, k in ((a, b), (b, a)) if u in shown]
        assert route["Starts"] == len(shown) and sorted(expected) == sorted(
            route["Linked"]
        )
        assert set(route["Guided"]) == set(expected) & set(walk["reads"][0]["pool"])
        linked = set(expected) & set(pending)
        hit = set(route["Guided"]) & linked
        choices[key] = linked
        fixed = set(base[key]["links"])
        calls.update(
            starts=len(shown),
            checks=route["Checks"],
            linked=len(linked),
            guided=len(hit),
            no_link=int(not linked),
            no_guided=int(not hit),
        )

        def ranked(k):
            return k not in hit, k not in linked, k not in guided

        return {
            "protected": sorted(pending, key=lambda k: (k not in fixed, ranked(k))),
            "unprotected": sorted(pending, key=ranked),
            "no_guide": sorted(
                pending,
                key=lambda k: (k not in fixed, k not in linked, k not in guided),
            ),
        }

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    labels = table(NOTES / "routes-key.csv")
    rows = police.load(out / "incidents.json")
    assert len(rows) == 756 and len(choices) == 108
    assert [
        r for r in rows if r["arm"] not in ("protected", "unprotected", "no_guide")
    ] == police.load(w / "incidents.json")
    for row in rows:
        key = row["stage"], row["cap"], row["source"]
        arm = row["arm"]
        prior = base[key]
        if arm in ("protected", "no_guide"):
            assert all(row["links"][k] == v for k, v in prior["links"].items())
        seen = police.delivered(row)
        totals[key[:2] + (arm,)].update(
            n=1,
            possible=int(bool(choices[key])),
            completed=len(choices[key] & seen),
            changed=int(seen != police.delivered(prior)),
            lost_typed=len(prior["links"].keys() - row["links"].keys()),
            ambiguous=sum(bool(alt) for _, alt, _ in row["links"].values()),
            opposed=sum(len(set(alt)) > 1 for _, alt, _ in row["links"].values()),
            cross_entity=sum(
                labels[k]["entity"] != labels[key[2]]["entity"] for k in row["links"]
            ),
        )
    save(
        out / "incident_detail.csv",
        [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in totals.items()],
    )
    save(out / "incident_calls.csv", [dict(calls)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

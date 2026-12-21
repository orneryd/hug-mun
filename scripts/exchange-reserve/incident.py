"""Use checked citation edges to complete visible report pairs. Preserve open leads."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from examples import NOTES
from measure import save
from reports import table
from selection import verified

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "logical-cursor"))
import police


def run(s, t, w, out):
    first = police.prior(t / "one", "ordinary")
    choices = {}

    def propose(key, order, pending, guided):
        stage, _cap, src = key
        name = f"fiction-{stage}-{src}.json"
        visible = police.delivered(first[key])
        walks = police.load(out / "walks" / name)
        pairs = verified(out, name, walks)
        eligible = {
            k for pair in pairs if visible.intersection(pair) for k in pair
        } & set(pending)
        choices[key] = eligible
        return {
            "exchange": sorted(
                pending, key=lambda k: (k not in eligible, k not in guided)
            ),
            "link_only": sorted(pending, key=lambda k: k not in eligible),
        }

    police.run(s, t, out, native=w / "native", extra_orders=propose)
    rows = police.load(out / "incidents.json")
    assert len(choices) == 108 and len(rows) == 648
    assert [
        r for r in rows if r["arm"] not in ("exchange", "link_only")
    ] == police.load(w / "incidents.json")
    labels = table(NOTES / "routes-key.csv")
    totals = defaultdict(Counter)
    base = police.prior(w, "guided_cursor")
    for row in rows:
        key = row["stage"], row["cap"], row["source"]
        arm = row["arm"]
        seen = police.delivered(row)
        ctl = police.delivered(base[key])
        if arm == "exchange" and not choices[key]:
            assert row == dict(base[key], arm=arm)
        totals[key[:2] + (arm,)].update(
            n=1,
            possible=int(bool(choices[key])),
            completed=len(choices[key] & seen),
            changed=int(seen != ctl),
            ambiguous=sum(bool(alt) for _, alt, _ in row["links"].values()),
            opposed=sum(len(alt) > 1 for _, alt, _ in row["links"].values()),
            cross_entity=sum(
                labels[k]["entity"] != labels[key[2]]["entity"] for k in row["links"]
            ),
        )
    save(
        out / "incident_detail.csv",
        [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in totals.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

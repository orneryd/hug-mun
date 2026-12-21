"""Use direct, position-qualified plate matches only for ranking frozen evidence."""

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from examples import NOTES
from measure import save
from reports import table

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "logical-cursor"))
import police


def neighbors(streams, order, src):
    """A shared key is a provisional association. Never extend through a neighbor."""
    found = set()
    seen = set()
    for stream in streams:
        role, form, ids = stream["role"], stream["form"], stream["ids"]
        assert re.fullmatch(r"plate/[0-9]+", role) and len(form) >= 2
        assert (role, form) not in seen
        seen.add((role, form))
        members = set(ids)
        assert ids == [k for k in order if k in members]
        if src in members:
            found.update(members)
    return found - {src}


def select(s, t, w, out):
    leads = {}

    def rank(key, order, pending, guided):
        stage, _cap, src = key
        streams = police.load(out / "streams" / f"fiction-{stage}-{src}.json")
        direct = neighbors(streams, order, src)
        leads[key] = direct, direct.intersection(pending)
        return {
            "entity": sorted(pending, key=lambda k: k not in direct),
            "guided_entity": sorted(
                pending, key=lambda k: (k not in guided, k not in direct)
            ),
        }

    police.run(s, t, out, native=w / "native", extra_orders=rank)
    assert len(leads) == 108
    return leads


def score(t, w, out, leads):
    # All delivery decisions are already frozen on disk before reading identities.
    keys = table(NOTES / "routes-key.csv")
    first = police.prior(t / "one", "ordinary")
    old = police.load(w / "incidents.json")
    rows = police.load(out / "incidents.json")
    new = {"entity", "guided_entity"}
    assert [r for r in rows if r["arm"] not in new] == old
    for name in ("incidents.csv", "incident_coverage.csv"):
        with (out / name).open() as f, (w / name).open() as prior:
            assert [r for r in csv.DictReader(f) if r["arm"] not in new] == list(
                csv.DictReader(prior)
            )
    totals = defaultdict(Counter)
    reference = {
        "entity": police.prior(w, "cursor"),
        "guided_entity": police.prior(w, "guided_cursor"),
    }
    for row in rows:
        stage, cap, src = key = row["stage"], row["cap"], row["source"]
        arm = row["arm"]
        direct, pending = leads[key]
        delivered = police.delivered(row)
        extra = delivered - police.delivered(first[key])
        if arm in new and not pending:
            assert row == dict(reference[arm][key], arm=arm)

        def cross(ids, src=src):
            return sum(keys[k]["entity"] != keys[src]["entity"] for k in ids)

        totals[stage, cap, arm].update(
            n=1,
            no_match=int(not direct),
            no_pending_match=int(not pending),
            matches=len(direct),
            cross_matches=cross(direct),
            pending_matches=len(pending),
            cross_pending=cross(pending),
            added=len(extra),
            cross_added=cross(extra),
            added_matches=len(extra & direct),
            cross_added_matches=cross(extra & direct),
            typed=len(row["links"]),
            cross_typed=cross(row["links"]),
        )
    assert len(totals) == 36 and all(x["n"] == 18 for x in totals.values())
    save(
        out / "incident_associations.csv",
        [dict(stage=t, cap=c, arm=a, **v) for (t, c, a), v in totals.items()],
    )


if __name__ == "__main__":
    s, t, w, out = map(Path, sys.argv[1:])
    score(t, w, out, select(s, t, w, out))

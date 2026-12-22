"""Hold conflicting observations separately and test same-report before/after pairs."""

import sys
from collections import Counter
from pathlib import Path

from examples import NOTES
from fiction import police
from field_reports import signals
from measure import save
from reports import table
from schedule_reads import mask


def compatible(a, b):
    both = [(x, y) for x, y in zip(a, b, strict=True) if "?" not in (x, y)]
    return bool(both) and all(x == y for x, y in both)


def run(s, b, native, x, out):
    slots = {
        (r["stage"], r["id"]): r
        for r in police.load(s / "evidence-stop-v1/native/control/fiction/slots.json")
    }
    rows = []
    for stage, src, arm, at, total, stop, left, steps in police.load(
        b / "trial/view.json"
    ):
        if arm != "dynamic":
            continue

        def get(k, stage=stage):
            return slots[stage, k]

        base = get(src)
        file = f"fiction-{stage}-{src}.json"
        codes = {str(i) + c for i, c in enumerate(base["pattern"]) if c != "?"}
        matches = {
            k
            for g in police.load(native / "streams" / file)
            if g["role"] == "plate" and g["form"] in codes
            for k in g["ids"]
        }
        peers = {
            k
            for k in matches
            if k != src
            and get(k)["origin"] == k
            and compatible(base["pattern"], get(k)["pattern"])
        }
        source = {k for k in at if k in peers}
        gates = {"fields": stop, "bound": 0, "cursor": 0, "clear": 0}
        pairs = []
        if stop:
            for a in sorted(source):
                for z in sorted(source):
                    if a == z or not compatible(get(a)["pattern"], get(z)["pattern"]):
                        continue

                    def side(k, role, base=base, get=get):
                        target = mask(["plate", "site", role])
                        return signals(base, get(k))[2] & target == target

                    if side(a, "before") and side(z, "after"):
                        pairs.append((a, z))
        if pairs:
            gates["bound"] = max(stop, min(max(at[a], at[z]) for a, z in pairs))
            if peers <= at.keys():
                gates["cursor"] = max(gates["bound"], max(at[k] for k in peers))
                if all(
                    compatible(get(a)["pattern"], get(z)["pattern"])
                    for a in peers
                    for z in peers
                ):
                    gates["clear"] = gates["cursor"]
        rows.append([stage, src, at, total, gates, sorted(peers), pairs])
    assert len(rows) == 54
    (out / "views.json").write_bytes(police.wire(rows))


def grade(out):
    labels = table(NOTES / "routes-key.csv")
    stats = {}
    for stage, src, at, total, gates, peers, pairs in police.load(out / "views.json"):
        own = labels[src]["entity"]
        need = {
            k
            for k in at
            if k != src and labels[k]["origin"] == k and labels[k]["entity"] == own
        }
        for arm, when in gates.items():
            stop = when or total
            shown = {k for k in at if at[k] <= stop}
            v = stats.setdefault((stage, arm), Counter())
            v.update(
                n=1,
                triggered=int(when > 0),
                before_end=int(0 < when < total),
                premature=int(not need <= shown),
                missing=len(need - shown),
                same=len(need & shown),
                other=sum(labels[k]["entity"] != own for k in shown),
                scope_outside=len(set(peers) - at.keys()),
                mixed_pair=int(
                    bool(when and arm != "fields")
                    and any(
                        labels[k]["entity"] != own
                        for a, b in pairs
                        if max(at[a], at[b]) <= when
                        for k in (a, b)
                    )
                ),
                bytes_read=stop,
                bytes_total=total,
            )
    save(
        out / "fiction.csv",
        [dict(stage=t, arm=a, **v) for (t, a), v in sorted(stats.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

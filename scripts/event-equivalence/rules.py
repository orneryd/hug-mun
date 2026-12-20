"""Comparison evidence. A proposed association never edits the temporal ledger."""

from collections import defaultdict

from identity_slots_dates import verify
from measure import save, sha
from reader import load


def reject(left, right):
    def disjoint(a, b):
        return bool(a and b and not set(a).intersection(b))

    ta, tb = left["times"], right["times"]
    for tag in ("year", "day", "clock"):

        def kind(x):
            return "year" if x.isdigit() else "clock" if ":" in x else "day"

        if disjoint(
            [x for x in ta if kind(x) == tag], [x for x in tb if kind(x) == tag]
        ):
            return "time"
    pairs = [
        (a, b)
        for a in left["events"]
        for b in right["events"]
        if a["action"] == b["action"]
    ]
    if len(pairs) != 1:
        return ""
    a, b = pairs[0]
    for key in ("negative", "pending"):
        if a[key] != b[key]:
            return key
    for key in ("actor", "object"):
        if disjoint(a[key], b[key]):
            return key
    return ""


def outputs(notes, folder, kind):
    study = "event-equivalence/" + kind
    verify(notes, folder, "inputs.csv", study)
    inputs = load(folder / "text.json")
    parsed = load(folder / "frames.json")
    frames = dict(zip(dict.fromkeys(t for p in inputs for t in p), parsed, strict=True))
    votes = load(folder / "votes.json")
    assert len(votes) == len(inputs)
    results = []
    for r in load(folder / "rows.json"):
        i, j = r.pop("ab"), r.pop("ba")
        a, b = inputs[i]
        assert inputs[j] == [b, a]
        fa, fb = frames[a], frames[b]
        veto = reject(fa, fb)
        shared = sum(
            x["action"] == y["action"] for x in fa["events"] for y in fb["events"]
        )
        fwd, back = votes[i], votes[j]
        usable = bool(a and b and fwd is not None and back is not None)
        results.append(
            {
                **r,
                "valid": int(usable),
                "shared": shared,
                "veto": veto,
                "forward": int(usable and fwd == 1),
                "reverse": int(usable and back == 1),
                "both": int(usable and fwd == back == 1),
                "guard": int(usable and fwd == back == 1 and not veto),
            }
        )
    return results


def choose(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["name"], r["i"], r["arm"]].append(r)
    picks = []
    for (name, i, arm), candidates in groups.items():
        assert [r["rank"] for r in candidates] == list(range(len(candidates))) and len(
            candidates
        ) <= 4
        for rule in ("lexical", "support", "guarded", "mutual"):

            def good(r, rule=rule):
                if rule == "lexical":
                    return True
                if rule == "mutual":
                    return bool(r["guard"])
                return bool(r["forward"] and (rule == "support" or not r["veto"]))

            pool = [r for r in candidates if good(r)]
            winner = pool[0] if pool else candidates[0]
            picks.append(
                {
                    "name": name,
                    "i": i,
                    "arm": arm,
                    "method": rule,
                    "k": winner["turn"],
                    "j": winner["span"],
                    "rank": winner["rank"],
                    "fallback": int(not pool),
                }
            )
    return picks


def freeze(notes, folder, kind):
    rows = outputs(notes, folder, kind)
    save(folder / "predictions.csv", rows)
    names = ["predictions.csv"]
    if kind == "ground":
        save(folder / "picks.csv", choose(rows))
        names.extend(["picks.csv", "routing.csv"])
    save(folder / "seal.csv", [{"file": f, "sha256": sha(folder / f)} for f in names])


if __name__ == "__main__":
    import sys
    from pathlib import Path

    freeze(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])

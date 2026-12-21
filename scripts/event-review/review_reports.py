"""Keep reported order and cited relays separate, including late views."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from examples import NOTES
from incident_cursor import deliver, grade, options
from incident_follow import propose
from measure import save
from reports import table


def relay_pairs(native, raw, stage, src, visible):
    records = json.loads((native / "control/fiction/provenance.json").read_text())
    # At arrival the new report can cite an older report. For any later
    # seed, expose this link from either endpoint, still under the seed cutoff.
    return sorted(
        {
            (prior, r["source"])
            for r in records
            if r["stage"] == "arrival"
            for prior in r["links"]["cited"]
            if {prior, r["source"]} & visible
            and (
                stage != "arrival"
                or max(int(raw[k]["received"]) for k in (prior, r["source"]))
                <= int(raw[src]["received"])
            )
        }
    )


def read(native, prior, out, trial):
    raw = table(NOTES / "reports.csv")
    walks = defaultdict(Counter)
    initial = {
        (r["stage"], r["cap"], r["source"]): r
        for r in json.loads((prior / "incidents.json").read_text())
        if r["arm"] == "notice"
    }
    results = []
    for case in propose(native):
        src, stage = case["source"], case["stage"]
        opts = options(case)
        view, _ = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        for cap in (512, 1024):
            root = initial.pop((stage, cap, src))
            assert root["decision"] is None and not root["partial"]
            original = set(root["links"]) | {src}
            pairs = relay_pairs(native, raw, stage, src, original)
            path = trial / "walks" / f"fiction-{stage}-{src}.json"
            walk = json.loads(path.read_text())["seed"]
            assert walk["starts"] == [src] and not walk["held"]
            candidates = [
                k for k in walk["neighbors"] if k in fees and k not in original
            ]
            for arm in ("initial", "ordinary", "trace", "guided"):
                left = 0 if arm == "initial" else 512
                chosen = dict(root["links"])
                sent = []
                if arm == "trace":
                    for a, b in pairs:
                        unseen = [k for k in (a, b) if k not in original]
                        if not unseen:
                            continue
                        (k,) = unseen
                        row = raw[k]
                        cost = len(
                            wire(
                                [
                                    "relay_link",
                                    a,
                                    b,
                                    k,
                                    row["source"],
                                    int(row["received"]),
                                    row["text"],
                                ]
                            )
                        )
                        if cost <= left:
                            sent.append(k)
                            left -= cost
                order = (
                    dict.fromkeys(candidates + list(fees)) if arm == "guided" else fees
                )
                for k in order:
                    cost = fees[k]
                    if k not in chosen and k not in sent and cost <= left:
                        chosen[k] = opts[k]
                        left -= cost
                assert not set(sent) & set(chosen)
                if arm == "ordinary":
                    baseline = set(chosen)
                if arm == "guided":
                    walks[stage, cap].update(
                        seeds=1,
                        empty=int(not walk["neighbors"]),
                        no_candidate=int(not candidates),
                        changed_set=int(baseline != set(chosen)),
                    )
                results.append(
                    {
                        **root,
                        "arm": arm,
                        "links": chosen,
                        "relays": sent,
                        "pairs": pairs,
                        "bytes": root["bytes"]
                        + (0 if arm == "initial" else 512 - left),
                    }
                )
    assert not initial
    save(
        out / "fiction-walks.csv",
        [dict(stage=t, cap=b, **x) for (t, b), x in walks.items()],
    )
    (out / "incidents.json").write_text(json.dumps(results, sort_keys=True))


def check(out):
    keys = table(NOTES / "routes-key.csv")
    counts = defaultdict(Counter)
    for row in json.loads((out / "incidents.json").read_text()):
        src = row["source"]
        shown = set(row["links"]) | {src} | set(row["relays"])
        for a, b in row["pairs"]:
            assert keys[a]["origin"] == keys[b]["origin"]
        assert all(any(k in pair for pair in row["pairs"]) for k in row["relays"])
        counts[row["stage"], row["cap"], row["arm"]].update(
            n=1,
            extra_bytes=row.get("extra", 0),
            extra_pages=row.get("pages", 0),
            exposed=len(row["pairs"]),
            both=sum(set(p) <= shown for p in row["pairs"]),
            extra_relays=len(row["relays"]),
        )
    save(
        out / "provenance.csv",
        [dict(stage=t, cap=b, arm=a, **x) for (t, b, a), x in counts.items()],
    )
    grade(out)


if __name__ == "__main__":
    read(*map(Path, sys.argv[1:]))
    out = Path(sys.argv[3])
    check(out)

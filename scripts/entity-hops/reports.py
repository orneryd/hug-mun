"""Find earlier/later reports linked by provisional identity. Seal before scoring."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from fill_positions import CUTS, compare
from measure import save

MODES = ("place", "letters", "possible", "necessary", "receipt")


def sign(x):
    return int(x > 0) - int(x < 0)


def choices(pairs, site, overlap, receipt):
    assert pairs
    relations = {sign(b[1] - a[1]) if a[0] == b[0] else 0 for a, b in pairs}
    times = {sign(b[1] - a[1]) for a, b in pairs} - {0}
    return {
        "place": times if site else set(),
        "letters": times if overlap else set(),
        "possible": relations - {0},
        "necessary": relations if len(relations) == 1 and 0 not in relations else set(),
        "receipt": {receipt}
        if receipt and all(a[0] == b[0] for a, b in pairs)
        else set(),
    }


def table(path):
    with path.open() as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def prepare(root, notes):
    received = {k: int(r["received"]) for k, r in table(notes / "reports.csv").items()}
    sites = {
        (r["stage"], r["id"]): {x["place"] for x in r["options"]}
        for r in json.loads((root / "locations.json").read_text())
        if r["mode"] == "roles"
    }
    patterns = {
        (r["stage"], r["id"]): r["pattern"]
        for r in json.loads((root / "fragments.json").read_text())
    }
    joint = {
        (r["stage"], r["a"], r["b"]): r
        for r in json.loads((root / "joint.json").read_text())
    }
    direct = sorted({k for _, a, b in joint for k in (a, b)})
    assert len(direct) == 18 and len(received) == 20
    result = []
    for stage, t in CUTS.items():
        for a in direct:
            cut = (
                received[a]
                if stage == "arrival"
                else max(received.values())
                if stage == "final"
                else 31
            )
            options = {}
            for b in direct:
                if a == b or received[b] > cut:
                    continue
                r = joint[(stage, *sorted((a, b)))]
                assert r["cut"] == cut and r["decision"] is None
                worlds = r["joint"] if a < b else [(y, x) for x, y in r["joint"]]
                shared, disagree, _ = compare(patterns[t, a], patterns[t, b])
                answers = choices(
                    worlds,
                    bool(sites[stage, a] & sites[stage, b]),
                    bool(shared) and not disagree,
                    sign(received[b] - received[a]),
                )
                options[b] = {mode: sorted(v) for mode, v in answers.items()}
            result.append(
                {"source": a, "stage": stage, "options": options, "decision": None}
            )
    (root / "directed.json").write_text(json.dumps(result, sort_keys=True))


def score(root, notes):
    key = table(notes / "routes-key.csv")
    totals = defaultdict(Counter)
    for row in json.loads((root / "directed.json").read_text()):
        a = key[row["source"]]
        assert a["origin"] == a["id"] and row["decision"] is None
        for mode in MODES:
            c = totals[row["stage"], mode]
            want = set()
            got = set()
            uncertain = False
            for k, preds in row["options"].items():
                b = key[k]
                assert b["origin"] == k
                pred = preds[mode]
                ta, tb = int(a["minute"]), int(b["minute"])
                if min(ta, tb) < 0:
                    c.update(undated=1, undated_offers=int(bool(pred)))
                    uncertain = True
                    continue
                true = sign(tb - ta) if a["entity"] == b["entity"] else 0
                if true:
                    want.add((k, true))
                got.update((k, t) for t in pred)
                c.update(
                    pairs=1,
                    unrelated=int(bool(pred) and a["entity"] != b["entity"]),
                    simultaneous=int(
                        bool(pred) and a["entity"] == b["entity"] and ta == tb
                    ),
                    reversed=int(bool(true) and -true in pred),
                    ambiguous=int(len(pred) > 1),
                )
            c.update(
                requests=1,
                partial_scope=int(uncertain),
                with_target=int(bool(want)),
                needed=len(want),
                hits=len(want & got),
                wrong=len(got - want),
                abstain=int(not got),
                exact_nonempty=int(bool(want) and want == got),
                empty_correct=int(not want and not got),
            )
    save(
        root / "directed.csv",
        [dict(stage=t, mode=m, **v) for (t, m), v in totals.items()],
    )


if __name__ == "__main__":
    notes = (
        Path(__file__).resolve().parents[2] / "notes/ai-generated/temporal-agreement"
    )
    root = Path(sys.argv[1])
    prepare(root, notes)
    score(root, notes)

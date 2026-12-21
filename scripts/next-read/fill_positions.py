"""Ask for other accounts that supply a missing character. No writes to any account."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save

CUTS = {"arrival": "receipt", "final": "final", "later31": "later"}
MODES = ("site", "overlap", "possible", "necessary")


def compare(left, right):
    shared = []
    disagree = []
    offers = []
    for i, (x, y) in enumerate(zip(left, right, strict=True)):
        if y == "?":
            continue
        if x == "?":
            offers.append([i, y])
        elif x == y:
            shared.append(i)
        else:
            disagree.append(i)
    return shared, disagree, offers


def usable(mode, site, shared, disagree, identity):
    if mode == "site":
        return site
    if mode == "overlap":
        return bool(shared) and not disagree
    if mode == "possible":
        return True in identity
    if mode == "necessary":
        return identity == {True}
    raise ValueError(mode)


def prepare(notes, out):
    with (notes / "reports.csv").open() as f:
        receipts = {r["id"]: int(r["received"]) for r in csv.DictReader(f)}
    sites = {
        (r["stage"], r["id"]): {x["place"] for x in r["options"]}
        for r in json.loads((out / "locations.json").read_text())
        if r["mode"] == "roles"
    }
    patterns = {
        (r["stage"], r["id"]): r["pattern"]
        for r in json.loads((out / "fragments.json").read_text())
    }
    pairs = {
        (r["stage"], r["a"], r["b"]): r
        for r in json.loads((out / "joint.json").read_text())
    }
    assert len(pairs) == 459 and len(patterns) == 60 and len(sites) == 60
    direct = {i for _, a, b in pairs for i in (a, b)}
    rows = []
    for stage, fragment in CUTS.items():
        for src, time in receipts.items():
            cutoff = (
                time
                if stage == "arrival"
                else max(receipts.values())
                if stage == "final"
                else 31
            )
            source = patterns[fragment, src]
            leads = []
            if src in direct:
                for key, received in receipts.items():
                    if key == src or received > cutoff or key not in direct:
                        continue
                    pair = pairs[(stage, *sorted((src, key)))]
                    assert pair["cut"] == cutoff
                    shared, conflict, offer = compare(source, patterns[fragment, key])
                    if not offer and not conflict:
                        continue
                    same = {x[0] == y[0] for x, y in pair["joint"]}
                    site = bool(sites[stage, src] & sites[stage, key])
                    modes = [
                        m
                        for m in MODES
                        if offer and usable(m, site, shared, conflict, same)
                    ]
                    leads.append(
                        {
                            "source": key,
                            "positions": offer,
                            "conflicting": conflict,
                            "possible": sorted(same),
                            "modes": modes,
                        }
                    )
            rows.append(
                {
                    "stage": stage,
                    "source": src,
                    "known_at": cutoff,
                    "pattern": source,
                    "leads": leads,
                    "decision": None,
                    "eligible": src in direct,
                }
            )
    (out / "offers.json").write_text(json.dumps(rows, sort_keys=True))


def grade(notes, out):
    with (notes / "routes-key.csv").open() as f:
        refs = {r["id"]: r for r in csv.DictReader(f)}
    tags = {
        v: t for v, t, *_ in json.loads((notes / "map.json").read_text())["anchors"]
    }
    totals = defaultdict(Counter)
    for row in json.loads((out / "offers.json").read_text()):
        src = row["source"]
        ref = refs[src]
        assert (
            row["pattern"] == ref["pattern"]
            and row["decision"] is None
            and row["eligible"] == (ref["origin"] == src)
        )
        for mode in MODES:
            stat = totals[row["stage"], mode]
            if not row["eligible"]:
                assert not row["leads"]
                stat.update(relay=1)
                continue
            tag = tags[ref["entity"]]
            values = defaultdict(set)
            targets = {i for i, x in enumerate(row["pattern"]) if x == "?"}
            for x in row["leads"]:
                if mode not in x["modes"]:
                    continue
                same = refs[x["source"]]["entity"] == ref["entity"]
                stat.update(
                    candidates=1,
                    other_entity=int(not same),
                    disagreements=int(bool(x["conflicting"])),
                    ambiguous_links=int(len(x["possible"]) > 1),
                )
                for i, val in x["positions"]:
                    assert i in targets
                    values[i].add(val)
            stat.update(
                direct=1,
                missing=len(targets),
                absent=len(targets) - len(values),
                conflict=sum(len(v) > 1 for v in values.values()),
                correct_single=sum(v == {tag[i]} for i, v in values.items()),
                wrong_single=sum(
                    len(v) == 1 and tag[i] not in v for i, v in values.items()
                ),
                includes=sum(tag[i] in v for i, v in values.items()),
                filled=int(
                    bool(targets) and all(values.get(i) == {tag[i]} for i in targets)
                ),
            )
    for v in totals.values():
        assert (
            v["missing"]
            == v["absent"] + v["conflict"] + v["correct_single"] + v["wrong_single"]
        )
    save(
        out / "offers.csv",
        [dict(stage=stage, mode=mode, **v) for (stage, mode), v in totals.items()],
    )


if __name__ == "__main__":
    notes = (
        Path(__file__).resolve().parents[2] / "notes/ai-generated/temporal-agreement"
    )
    out = Path(sys.argv[1])
    prepare(notes, out)
    grade(notes, out)

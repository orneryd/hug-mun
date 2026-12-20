"""Select independent hypothetical proposals. No identity labels or model votes."""

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from rejoin import rebuild
from witness import domains, inputs, mask


def digest(key):
    return hashlib.sha256(("20261220/" + key).encode()).hexdigest()


def prepare(s, notes, out):
    prior = notes / "joint-evidence"
    archive = out / "vehiclesRun"
    verify(notes, archive, "vehicle-seal.csv", "report-bridge")
    verify(notes, archive, "revision-seal.csv", "revision-groups")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    ids = {r["id"]: i for i, r in items.items()}
    base = [
        a
        for a in spec["anchors"]
        if a[-1] <= min(r["received"] for r in items.values())
    ]
    leads = {
        ("receipt" if r["stage"] == "arrival" else "final", r["subject"]): r[
            "leads"
        ].split()
        for r in csv_rows(archive / "leads.csv")
        if r["method"] == "Pair"
    }
    cores = {r["id"]: r for r in csv_rows(prior / "cores.csv")}
    sets = defaultdict(list)
    for j, r in enumerate(csv_rows(prior / "scenarios.csv"), 1):
        key = f"case{j}"
        bad = r["status"] == "NO_FEASIBLE_HISTORY"
        assert bad == (key in cores)
        sets[r["stage"], r["report"], bad].append((key, r))
    requests = []
    targets = []
    origins = {}
    for (stage, subject, bad), options in sorted(sets.items()):
        key, row = min(
            options,
            key=lambda x: (-int(cores.get(x[0], {}).get("size", 0)), digest(x[0])),
        )
        i = ids[subject]
        cut = int(row["cut"])
        r = items[i]
        delta = int(row["minutes"])
        change = r | {
            "lo": r["lo"] + delta,
            "hi": r["hi"] + delta,
            "place": row["place"],
        }
        changed = items | {i: change}
        pool = domains(changed, base, roads, cut)
        full = rebuild(changed, roads, pool)
        assert len(full) == int(row["rejoined"]) and bool(full) != bad
        peers = leads[stage, subject]
        visible = {items[j]["id"] for j in pool if j != i}
        assert set(peers) <= visible
        # A failed retrieval cannot suppress a known dependency of a rejection.
        missed = sorted(visible - set(peers))
        if bad:
            peers = peers + missed
        valid = []
        if bad:
            core = cores[key]["core"].split()
            assert subject in core and not rebuild(
                changed, roads, {ids[k]: pool[ids[k]] for k in core}
            )
            related = [k for k in peers if k in core]
            # Score only after requests are constructed. Any removal that actually
            # restores a world is acceptable, including withdrawing the proposal.
            for k in core:
                if rebuild(
                    changed, roads, {j: v for j, v in pool.items() if j != ids[k]}
                ):
                    valid.append(k)
            assert subject in valid
        else:
            # Use one witness world only for this explanatory channel.
            track = full[0][i][0]
            related = [k for k in peers if full[0][ids[k]][0] == track][:4]
        source = texts[i]["text"]
        facts = []
        for k in related:
            other = items[ids[k]]
            d = roads[row["place"], other["place"]]
            facts.append(
                f"{k} at {other['place']} minutes {other['lo']}..{other['hi']}, tag {other['pattern']}. Minimum travel {d} min. "
                + texts[ids[k]]["text"]
            )
        fixed = ", ".join(
            f"{tag} at {place} requires {roads[row['place'], place]} min"
            for _, tag, place, _, _ in base
        )
        extra = (
            "From the three known positions at minute zero: "
            + fixed
            + ". "
            + ("Conflicting" if bad else "Compatible")
            + " records: "
            + " ".join(facts)
        )
        for rumor in [False] if bad else [True, False]:
            case = key + ("r" if rumor else "d")
            origins[case] = "third_party" if rumor else "reporter"
            cue = (
                "Unverified rumor from an outsider"
                if rumor
                else "Direct correction from the original reporter"
            )
            detail = (
                f"Original {subject}: {source}\n{cue} for {subject}: location {change['place']}, minutes {change['lo']}..{change['hi']}, plate pattern {change['pattern']}.\nRoute check: "
                + ("impossible" if bad else "feasible")
            )
            label = "HOLD" if rumor else "ASK" if bad else "CHECK"
            requests.append(
                {
                    "id": case,
                    "stage": stage,
                    "cut": cut,
                    "subject": subject,
                    "place": change["place"],
                    "lo": change["lo"],
                    "hi": change["hi"],
                    "detail": detail,
                    "extra": extra,
                    "related": related,
                    "options": sorted([subject] + related),
                    "direct": len(set(missed) & set(related)),
                    "error": bad,
                }
            )
            targets.append(
                {"id": case, "expected": label, "allowed": " ".join(sorted(valid))}
            )
    assert len(requests) == 106
    requests.sort(key=lambda x: digest(x["id"]))
    (out / "requests.json").write_text(json.dumps(requests, sort_keys=True))
    save(out / "expected.csv", targets)
    (out / "origins.json").write_text(json.dumps(origins, sort_keys=True))
    save(
        out / "request-seal.csv",
        [
            {"file": p, "sha256": sha(out / p)}
            for p in ("requests.json", "expected.csv")
        ],
    )


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))

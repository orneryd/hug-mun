"""After sealing, check packet cost, source intervals, and coverage ceilings."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from grade_gaps import metrics
from identity_slots_dates import verify
from measure import save
from packet import bank_for, checks
from reader import load
from reading import HEADER
from repeat import encode
from role_match_score import records
from source_inventory import arrangement
from timeline_axes import keywords

from protect import anchors, features, widen


def starter(bundle, old, path, full, arm):
    pool, t, _, fixed, guards, solo = bundle
    mandatory = (
        fixed
        | (guards if full else solo)
        | anchors(path, "flat" if arm == "flat" else "joint")
    )
    required = {r[0] for r in old["rows"]} - {k for k, _ in mandatory}
    for k, j in sorted(pool, key=lambda x: (len(t[x]), x)):
        if k in required:
            mandatory.add((k, j))
            required.remove(k)
    assert not required
    rows = arrangement([pool[x] for x in mandatory])
    return min(
        len(HEADER["lines"]) + sum(len(t[x]) + 1 for x in mandatory),
        len(encode_bank(t, rows)),
    )


def encode_bank(text, rows):
    # Reconstruct only the local text pieces supplied to the same repeat encoder.
    bank = defaultdict(dict)
    remapped = []
    for k, j, _, _ in rows:
        body = text[k, j]
        bank[k][j] = [0, len(body), body]
        remapped.append([k, j, 0, len(body)])
    return encode(bank, remapped, set())[0]


def protected(obs, page):
    return {
        (k, j, a, b, unit)
        for k, j, l, h in page["rows"]
        for a, b, unit, *_ in obs[k][j]
        if l <= a and b <= h
    }


def audit(s, saved, notes, out):
    verify(notes, out, "seal.csv", "preserve-paths")
    verify(notes, out / "minimal", "seal.csv", "preserve-paths/minimal")
    verify(notes, out / "retry", "seal.csv", "preserve-paths/retry")
    verify(notes, out / "base", "offers.csv", "preserve-paths")
    verify(notes, out / "base", "inventory.csv", "measure-paths")
    verify(notes, saved / "ground", "inputs.csv", "event-equivalence/ground")
    texts = load(saved / "ground/text.json")
    lines = defaultdict(dict)
    for r in load(saved / "ground/rows.json"):
        lines[r["name"]][r["i"]] = keywords(texts[r["ab"]][1])
    paths = load(out / "base/offers.json")
    graphs, _ = checks(notes)
    totals = defaultdict(Counter)
    failures = []
    original = {r["name"]: r for r in csv_rows(out / "minimal/paths.csv")}
    for sub, arms in (
        (".", ("Pair",)),
        ("minimal", ("narrow", "Pair")),
        ("retry", ("narrow", "Pair", "flat")),
    ):
        stats = {r["name"]: r for r in csv_rows(out / sub / "paths.csv")}
        for file in sorted((out / sub / "pack").glob("*.json")):
            previous = load(out / "minimal/pack" / file.name) if sub == "retry" else {}
            obs = load(out / "observations" / file.name)
            for n, record in load(file).items():
                old = record["prior"]
                earlier = protected(obs, old)
                for arm in arms:
                    if sub == "retry":
                        assert not any(
                            int(stats[n][arm + "_" + k])
                            for k in ("relaxed", "fallback", "sole_lost")
                        )
                        if not any(
                            int(original[n][arm + "_" + k])
                            for k in ("relaxed", "fallback")
                        ):
                            assert record[arm] == previous[n][arm]
                    later = protected(obs, record[arm])
                    assert earlier <= later
                    for k, mode in ((earlier, "old"), (later - earlier, "added")):
                        for category in ("values", "calendar"):
                            totals[sub, arm][category + "_" + mode] += sum(
                                (u == "calendar") == (category == "calendar")
                                for *_, u in k
                            )
                    for key in ("_fallback", "_relaxed"):
                        if not int(stats[n].get(arm + key, 0)):
                            continue
                        bank = bank_for(
                            s / "event-spans-v1", file.stem, graphs[file.stem]
                        )
                        other = record["second"]
                        if sub == "minimal" and arm == "Pair":
                            other = widen(old, other, record["direct"])
                        bundle = features(
                            bank, obs, old, other, paths[n], lines[n].values()
                        )
                        price = starter(bundle, old, paths[n], sub == ".", arm)
                        failures.append(
                            {
                                "trial": sub,
                                "method": arm,
                                "name": n,
                                "outcome": key[1:],
                                "chars": price,
                                "fits": int(price <= 32000),
                            }
                        )
    save(out / "fallback.csv", failures)
    save(
        out / "integrity.csv",
        [{"trial": k, "method": arm, **v} for (k, arm), v in totals.items()],
    )

    last = None
    rows = []
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if last != scope:
            data = load(out / "pack" / (scope + ".json"))
            last = scope
        record = data[name]
        pair = anchors(paths[name], "joint") | anchors(paths[name], "flat")
        source = {r[0] for r in record["prior"]["rows"]}
        earlier = {tuple(r[:2]): r for r in record["prior"]["rows"]}
        basic = earlier | {tuple(r[:2]): r for r in record["second"]["rows"]}
        for k, j in pair:
            basic[k, j] = [k, j, 0, len(bank[k][j][2])]
        extra = widen(record["prior"], record["second"], record["direct"])
        wide = basic.copy()
        for r in extra["rows"]:
            wide.setdefault(tuple(r[:2]), r)
        assert source <= {k for k, j in basic}
        full = {k for k, j in wide}
        cited = {k for g in groups for option in g for k in option}
        for mode, pool in (
            ("basic", basic),
            ("wide", wide),
            ("allReached", None),
            ("allCited", None),
        ):
            view = defaultdict(list)
            if pool is None:
                for k in full & cited if mode == "allReached" else cited:
                    view[k] = bank[k]
            else:
                for k, j, l, h in pool.values():
                    if k in cited:
                        view[k].append((l, h, bank[k][j][2][l:h]))
            hit = metrics(groups, ref, view)
            rows.append(
                {
                    "name": name,
                    "scope": mode,
                    "n": len(ref),
                    **hit,
                    "complete": int(hit["order"] == len(ref)),
                }
            )
    assert len(rows) == 800
    save(out / "ceilings.csv", rows)
    summary = []
    for mode in ("basic", "wide", "allReached", "allCited"):
        selected = [r for r in rows if r["scope"] == mode]
        summary.append(
            {
                "scope": mode,
                **{
                    k: sum(r[k] for r in selected)
                    for k in ("n", "strict", "order", "complete")
                },
            }
        )
    save(out / "pool.csv", summary)
    metrics_by_name = defaultdict(dict)
    for r in rows:
        metrics_by_name[r["name"]][r["scope"]] = r["order"]
    breakdown = []
    for r in csv_rows(out / "retry/timelines.csv"):
        if r["method"] != "Pair":
            continue
        levels = metrics_by_name.pop(r["name"])
        levels["selected"] = int(r["order"])
        n = int(r["n"])
        assert (
            levels["selected"]
            <= levels["wide"]
            <= levels["allReached"]
            <= levels["allCited"]
            <= n
        )
        first = next(
            (
                k
                for k in ("allCited", "allReached", "wide", "selected")
                if levels[k] < n
            ),
            "complete",
        )
        breakdown.append(
            {"name": r["name"], "n": n, **levels, "first_shortfall": first}
        )
    assert len(breakdown) == 200 and not metrics_by_name
    save(out / "shortfalls.csv", breakdown)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))

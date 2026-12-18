"""Keep competing partial identities. Only dated observations can yield elapsed days."""

import json
import sys
from itertools import groupby, product
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from epoch_trial import fit
from fields_trial import event, fits, gap, key, refs, supported
from joint_diagnostic import candidates
from joint_refs import allowed, hide, tokens
from leads_luna import write
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load

ARMS = ["pool", "fields", "partial", "timeline", "chain"]
CORE = ("actor", "action", "object")
PARTS = (*CORE, "count", "year", "month", "day")


def mix(original, extra):
    top = original[:2]
    return top + next(([x] for x in extra if x not in top), original[2:3])


def compatible(q, x):
    return bool(
        q["scope"]
        and q["scope"] == x["scope"]
        and x["turn"] > 0
        and q["safe"]
        and x["safe"]
        and all(not q[k] or not x[k] or q[k] == x[k] for k in PARTS)
        and not (q["plan"] and x["occurred"] or q["occurred"] and x["plan"])
        and (q["relation"] in ("", "in") or x["relation"] in ("", q["relation"]))
    )


def link(a, b):
    return bool(a["scope"] and a["scope"] == b["scope"] and 0 < a["turn"] < b["turn"])


def check(q, a, b, overlap, copy):
    witness = (
        (link(a, b) or link(b, a))
        and compatible(a, b)
        and compatible(b, a)
        and overlap >= 2
        and not copy
    )
    full = q | {k: a[k] for k in CORE}
    confirmed = (
        witness
        and compatible(q, a)
        and fits(full, a)
        and fits(a, b)
        and supported(b)
        and a["ordinal"] == b["ordinal"]
    )
    return [compatible(q, a), link(a, b), witness, confirmed]


def resolve(a, b, alternatives, left, right):
    blocked = (
        alternatives != 1
        or min(left, right) <= 0
        or len({left, right, a["turn"], b["turn"]}) != 4
    )
    return gap(a, b, blocked)


def verify(checks, decisions):
    for i in range(0, max(1, len(checks)), 1024):
        batch = checks[i : i + 1024]
        windows = decisions if not i else []
        assert proof("Partial", {"checks": batch, "decisions": windows}) == [
            [check(**row) for row in batch],
            [resolve(**r) for r in windows],
        ]


def choices(part, q, items, checks):
    wanted = tokens(hide(part))
    out = []
    for item in items:
        a = item["row"]
        common = {x for x in wanted & item["words"] if not x.startswith("@")}
        if len(common) < 2 and not fits(q, a):
            continue
        checks.append({"q": q, "a": a, "b": a, "overlap": 0, "copy": True})
        if not compatible(q, a):
            continue
        strength = sum(
            3 if x.startswith("id") else 2 if len(x) >= 6 else 1 for x in common
        )
        bonus = sum(bool(q[k] and q[k] == a[k]) for k in PARTS)
        score = (
            10 * strength
            + 3 * bonus
            + min(9, round(9 * len(common) / max(1, len(item["words"]))))
        )
        out.append(item | {"common": common, "value": score, "support": []})
    for u, v in product(out, repeat=2):
        if u["turn"] == v["turn"]:
            continue
        row = {
            "q": q,
            "a": u["row"],
            "b": v["row"],
            "overlap": len(u["common"] & v["common"]),
            "copy": u["text"].casefold() == v["text"].casefold(),
        }
        checks.append(row)
        _, _, ok, confirmed = check(**row)
        if ok:
            u["support"].append((v, confirmed))
    return out


def support(x, y, exact=False):
    return sorted(
        {
            v["turn"]
            for v, confirmed in x["support"]
            if v["turn"] != y["turn"]
            and v["text"].casefold() != y["text"].casefold()
            and (confirmed or not exact)
        }
    )


def signature(item):
    a = item["row"]
    if supported(a) and all(a[k] for k in CORE):
        return (
            "observation",
            a["scope"],
            *(a[k] for k in CORE),
            a["count"],
            a["ordinal"],
        )
    return ("mention", *key(item))


def graph(left, right, decisions):
    # One ordered path of report turns per question. A path can run against event order.
    turns = sorted({r["turn"] for r in left + right})
    order = {t: i for i, t in enumerate(turns)}
    result = []
    for a, b in product(left, right):
        if not allowed(a, b, True):
            continue
        x, y = a["row"], b["row"]
        distance = order[y["turn"]] - order[x["turn"]]
        observed = gap(x, y, False) is not None
        reversed_dates = gap(y, x, False) is not None and not observed
        bonus = (
            18 if observed else -18 if reversed_dates else (6 if distance > 0 else 0)
        )
        near = max(0, 4 - abs(distance))
        base = a["value"] + b["value"] + min(a["value"], b["value"])
        sa, sb = support(a, b), support(b, a)
        # One vote per side irrespective of how often a similar report recurs.
        result.append(
            {
                "a": a,
                "b": b,
                "partial": base,
                "timeline": base + bonus + near,
                "chain": base + bonus + near + 10 * (bool(sa) + bool(sb)),
                "sa": sa,
                "sb": sb,
                "steps": distance,
                "observed": observed,
                "reverse": reversed_dates,
                "days": None,
            }
        )
    if result:
        p = max(result, key=lambda r: r["chain"])
        a, b = p["a"], p["b"]
        l, r = next(
            (
                (l, r)
                for l, r in product(support(a, b, True), support(b, a, True))
                if l != r
            ),
            (0, 0),
        )
        row = {
            "a": a["row"],
            "b": b["row"],
            "alternatives": len(
                {(signature(o["a"]), signature(o["b"])) for o in result}
            ),
            "left": l,
            "right": r,
        }
        decisions.append(row)
        p["days"] = resolve(**row)
    return result


def make_packet(base, options, arm):
    p = options[0]
    a, b = p["a"]["turn"], p["b"]["turn"]
    tip = (
        f"Possible events in question order: T{a}, T{b}. {len(options)} possible pairs."
    )
    protect = {a, b}
    if arm != "partial":
        detail = (
            "dated in order"
            if p["observed"]
            else "dated in reverse"
            if p["reverse"]
            else "event order unknown"
        )
        tip += f" Report steps {p['steps']:+d}, {detail}."
    if arm == "chain":
        for i, k in enumerate(("sa", "sb"), 1):
            if p[k]:
                t = p[k][0]
                tip += f" Related report for event {i}: T{t}."
                protect.add(t)
        if p["days"] is not None:
            tip += f" Verified date difference {p['days']} days."
    text = fit(base["evidence"], tip + "\n", protect)
    assert all(excerpt(text, t) == excerpt(base["evidence"], t) for t in protect)
    return base | {"evidence": text}


def run(root, prior, lab):
    baseline = {a: load(lab / a / "packets.json") for a in ARMS[:2]}
    inventory = {r["scope"]: r for r in csv_rows(prior / "inventory.csv")}
    old = {(r["name"], r["arm"]): r for r in csv_rows(prior / "selection.csv")}
    dest = {a: {} for a in ARMS[2:]}
    checks, decisions, trace, records = [], [], [], {}
    for scope, names in groupby(baseline["pool"], key=lambda n: n.rsplit("-", 1)[0]):
        file = prior / "store" / (scope + ".json")
        path = root / "inputs" / file.name
        assert (
            sha(file) == inventory[scope]["store_sha"]
            and sha(path) == inventory[scope]["input_sha"]
        )
        raw = dict(load(path))
        index = {key(r): r for r in load(file)}
        for name in names:
            p = baseline["fields"][name]
            parsed = refs(scope, p["question"])
            eligible = bool(parsed and any(not q[k] for _, q in parsed for k in CORE))
            options = []
            sides = [[], []]
            if eligible:
                items = [
                    x | {"row": event(index[key(x)]), "words": tokens(x["text"])}
                    for x in candidates(scope, p, raw, "split")
                ]
                assert all(x["row"]["scope"] == scope for x in items)
                sides = [choices(part, q, items, checks) for part, q in parsed]
                options = graph(*sides, decisions)
                records[name] = [
                    [
                        [
                            key(x),
                            x["value"],
                            [(key(v), flag) for v, flag in x["support"]],
                        ]
                        for x in group
                    ]
                    for group in sides
                ]
            for arm in ARMS:
                ref = arm if arm in baseline else "fields"
                base = baseline[ref][name]
                prior_row = old[name, ref]
                assert prior_row["packet"] == digest(base["evidence"])
                ranked = sorted(options, key=lambda r: -r[arm]) if arm in dest else []
                data = make_packet(base, ranked, arm) if ranked else base
                if arm in dest:
                    dest[arm][name] = data
                text = data["evidence"]
                assert len(text) <= 16000
                top = ranked[0] if ranked else None
                pairs = (
                    " ".join(f"{r['a']['turn']}/{r['b']['turn']}" for r in ranked[:3])
                    if ranked
                    else prior_row["pairs"]
                )
                trace.append(
                    {
                        "name": name,
                        "arm": arm,
                        "eligible": int(eligible),
                        "left": len(sides[0]),
                        "right": len(sides[1]),
                        "options": len(options),
                        "supports": sum(bool(top[k]) for k in ("sa", "sb"))
                        if top
                        else 0,
                        "steps": top["steps"] if top else "",
                        "dated": int(top["observed"]) if top else 0,
                        "days": top["days"] if arm == "chain" and top else None,
                        "changed": int(text != p["evidence"]),
                        "chars": len(text),
                        "packet": digest(text),
                        "pairs": pairs,
                    }
                )
    assert len(trace) == 1000
    print("checks", len(checks), "decisions", len(decisions), flush=True)
    verify(checks, decisions)
    for a, data in dest.items():
        (lab / a).mkdir(exist_ok=True)
        write(lab / a / "packets.json", data)
    write(lab / "paths.json", json.loads(json.dumps(records)))
    save(lab / "selection.csv", trace)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

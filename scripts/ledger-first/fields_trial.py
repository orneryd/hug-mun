"""Resolve the frozen combined pool only after ingestion. Separate lexical leads and matches."""

import calendar
import sys
from collections import Counter
from datetime import date
from itertools import combinations, groupby
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from endpoint_refs import fragments
from epoch_trial import fit
from fields_ingest import parse
from joint_diagnostic import candidates
from joint_refs import hide, pairs, rank
from leads_luna import write
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load

ARMS = ["pool", "fields", "clarify"]
MASKS = ["actor", "action", "object", "count", "relation", "calendar"]


def event(x):
    ordinal = (
        date(x["year"], x["month"], x["day"]).toordinal()
        if x["precision"] == "full"
        else 0
    )
    return x | {"ordinal": ordinal}


def query(scope, text):
    return event(parse(text) | {"scope": scope, "turn": 0})


def fits(q, x, omit=None):
    return (
        bool(q["scope"])
        and q["scope"] == x["scope"]
        and x["turn"] > 0
        and q["safe"]
        and x["safe"]
        and all(
            k == omit or (bool(q[k]) and q[k] == x[k])
            for k in ("actor", "action", "object")
        )
        and (omit == "count" or not q["count"] or q["count"] == x["count"])
        and (not q["plan"] or x["plan"])
        and (not q["occurred"] or x["occurred"])
        and (
            omit == "relation"
            or q["relation"] in ("", "in")
            or q["relation"] == x["relation"]
        )
        and (
            omit == "calendar"
            or all(not q[k] or q[k] == x[k] for k in ("year", "month", "day"))
        )
    )


def conflict(matches):
    plans = [
        r
        for r in matches
        if r["plan"]
        and r["relation"] in ("by", "before")
        and r["month"]
        and r["day"]
        and r["count"]
    ]
    for a, b in combinations(plans, 2):
        if (
            a["turn"] != b["turn"]
            and a["count"] != b["count"]
            and (
                a["month"] != b["month"]
                or a["day"] != b["day"]
                or (a["year"] and b["year"] and a["year"] != b["year"])
            )
        ):
            return [a, b]
    return []


def gap(first, last, blocked):
    def supported(x):
        return (
            x["precision"] == "full"
            and min(x["day"], x["month"], x["year"]) > 0
            and x["occurred"]
            and not x["plan"]
            and x["relation"] == "on"
            and 0 < x["ordinal"] <= 3652059
        )

    if (
        not blocked
        and first["scope"]
        and first["scope"] == last["scope"]
        and first["turn"] != last["turn"]
        and supported(first)
        and supported(last)
        and first["ordinal"] <= last["ordinal"]
    ):
        return last["ordinal"] - first["ordinal"]
    return None


def select(q, reports, omit=None):
    passed = [fits(q, x, omit) for x in reports]
    matches = [x for x, ok in zip(reports, passed, strict=True) if ok]
    return passed, matches, conflict(matches)


def refs(scope, question):
    result = []
    for part in fragments(question) or []:
        i = question.lower().index(part)
        result.append((part, query(scope, question[i : i + len(part)])))
    return result


def key(r):
    return r["turn"], r["lo"], r["hi"]


def ordered(ref, items, accepted):
    if not accepted:
        return rank(ref, items)
    priority = {key(x) for x in accepted}
    # Retain lexical leads when a side lacks a confirmed match.
    good = [x for x in items if key(x) in priority]
    better = [x | {"score": x["score"] + 1000} for x in rank(ref, good)]
    return (better + [x for x in rank(ref, items) if key(x) not in priority])[:4]


def proposals(parsed, items, matched):
    return (
        pairs(
            *[
                ordered(hide(part), items, x)
                for (part, _), x in zip(parsed, matched, strict=True)
            ]
        )
        if parsed
        else []
    )


def words(r):
    if not r["month"]:
        return "date unknown"
    value = calendar.month_name[r["month"]]
    if r["day"]:
        value += " " + str(r["day"])
    value += (", " + str(r["year"])) if r["year"] else " (year unstated)"
    return (r["relation"] + " " + value).strip()


def describe(x):
    status = "plan" if x["plan"] else "reported" if x["occurred"] else "candidate"
    amount = f"count {x['count']}, " if x["count"] else ""
    return f"T{x['turn']} {status}, {amount}{words(x)}"


def headers(matched, competing, interval):
    tips = []
    protected = set()
    prompt = ""
    for label, hits, rivals in zip(["First", "Second"], matched, competing):
        if not hits:
            continue
        chosen = rivals or hits[:2]
        protected.update(x["turn"] for x in chosen)
        tips.append(label + " event? " + " / ".join(map(describe, chosen)))
        if rivals and not prompt:
            a, b = rivals
            prompt = (
                f"Which plan for the {label.lower()} event do you mean, the one for {a['count']} {words(a)} "
                f"(turn {a['turn']}) or the one for {b['count']} {words(b)} (turn {b['turn']})?"
            )
    if interval is not None:
        tips.append(f"Candidate interval {interval} days")
    return (" | ".join(tips) + "\n" if tips else ""), protected, prompt


def run(root, lab):
    inventory = {r["scope"]: r for r in csv_rows(lab / "inventory.csv")}
    source = load(lab / "pool/packets.json")
    dest = {a: {} for a in ARMS}
    expected = []
    trials = []
    windows = []
    trace = []
    filters = []
    guards = {}
    for scope, names in groupby(source, key=lambda n: n.rsplit("-", 1)[0]):
        file = lab / "store" / (scope + ".json")
        path = root / "inputs" / file.name
        assert (
            sha(file) == inventory[scope]["store_sha"]
            and sha(path) == inventory[scope]["input_sha"]
        )
        raw = dict(load(path))
        index = {key(r): r for r in load(file)}
        assert all(x["scope"] == scope for x in index.values())
        for name in names:
            p = source[name]
            question = p["question"]
            items = list(candidates(scope, p, raw, "split"))
            reports = [event(index[key(x)]) for x in items]
            parsed = refs(scope, question)
            matched = []
            conflicts = []
            for side, (_, q) in zip("AB", parsed):
                passed, hits, rivals = select(q, reports)
                matched.append(hits)
                conflicts.append(rivals)
                trials.append({"q": q, "reports": reports})
                expected.append([passed, bool(rivals)])
                filters.append(
                    {
                        "name": name,
                        "side": side,
                        "matches": len(hits),
                        "conflict": int(bool(rivals)),
                        **{
                            k: sum(fits(q, x, k) for x in reports) - len(hits)
                            for k in MASKS
                        },
                    }
                )
            interval = None
            if len(matched) == 2 and all(len(x) == 1 for x in matched):
                row = {
                    "first": matched[0][0],
                    "last": matched[1][0],
                    "blocked": any(conflicts),
                }
                interval = gap(**row)
                windows.append(row)
            note, protected, prompt = headers(matched, conflicts, interval)
            changed = fit(p["evidence"], note, protected)
            assert all(
                excerpt(changed, t) == excerpt(p["evidence"], t) for t in protected
            )
            ask = changed
            if prompt:
                ask = fit(
                    p["evidence"],
                    "Conflicting counts and deadlines. " + note,
                    protected,
                )
                assert ask != changed and all(
                    excerpt(ask, t) == excerpt(p["evidence"], t) for t in protected
                )
                guards[name] = prompt
            for arm, text in zip(ARMS, [p["evidence"], changed, ask], strict=True):
                assert len(text) <= 16000
                data = p | {"evidence": text}
                shown = list(candidates(scope, data, raw, "split"))
                options = proposals(
                    parsed, shown, [[] for _ in parsed] if arm == "pool" else matched
                )
                dest[arm][name] = data
                trace.append(
                    {
                        "name": name,
                        "arm": arm,
                        "matches": sum(map(len, matched)),
                        "sides": sum(map(bool, matched)),
                        "conflict": int(any(conflicts)),
                        "changed": int(text != p["evidence"]),
                        "days": interval,
                        "packet": digest(text),
                        "chars": len(text),
                        "pairs": " ".join(
                            f"{z['a']['turn']}/{z['b']['turn']}" for z in options
                        ),
                    }
                )
    assert len(trace) == 600
    print(
        "before checking",
        len(trials),
        sum(len(x["reports"]) for x in trials),
        len(windows),
        len(guards),
        flush=True,
    )
    for i in range(0, len(trials), 32):
        assert proof("Fields", {"trials": trials[i : i + 32], "windows": []}) == [
            expected[i : i + 32],
            [],
        ]
    assert proof("Fields", {"trials": [], "windows": windows}) == [
        [],
        [gap(**r) for r in windows],
    ]
    for arm, packets in dest.items():
        (lab / arm).mkdir(exist_ok=True)
        write(lab / arm / "packets.json", packets)
    write(lab / "guards.json", guards)
    save(lab / "filters.csv", filters)
    save(lab / "selection.csv", trace)
    print(Counter((x["arm"], x["sides"], x["changed"]) for x in trace))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

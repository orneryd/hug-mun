"""Post-score only. Measure required transfer with known reference IDs. Never rank here."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from inventory import addresses
from measure import save
from read_review import snapshot
from reports import sign, table
from review import required

from routes import SIZES


def price(target, base, parents, groups, fees):
    held = required(target | base, parents, groups)
    together = target | {k for group in held for k in group}
    return len(wire(["disputed" if held else "unverified", [], [], []])) + sum(
        fees[k] for k in together - base
    )


def beam(s, main, cost, out):
    totals = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        file = scope + ".json"
        r, _, parents, _, groups, fees = snapshot(s, scope, ts)
        ix, _ = addresses(ts)
        replies = dict(zip(r.keys, r.replies, strict=True))
        records = json.loads((main / "pages" / file).read_text())
        priced = json.loads((cost / "pages" / file).read_text())
        questions = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        for (cat, q), row, results in zip(questions, records, priced, strict=True):
            ids = q.get("source_chat_ids")
            if sources(ids, ix)[0] not in ("valid", "nonuser"):
                continue
            target = {ix[k][0] for k in flatten(ids)}
            for cap, packet in row.items():
                base = set(packet["seen"])
                missing = target - base
                if not missing:
                    continue
                need = price(target, base, parents, groups, fees)
                semantic = packet["runs"]["semantic"]["available"]
                eligible = {k for u in semantic for k in (u, replies[u]) if k}
                for size in SIZES:
                    result = results[cap]["runs"]["priced"]["results"][str(size)]
                    got = missing <= set(result["more"])
                    fit = need <= size
                    for key in (cat, "all"):
                        totals[cap, size, key].update(
                            incomplete=1,
                            fit=int(fit),
                            too_large=int(not fit),
                            fit_and_on_path=int(fit and missing <= eligible),
                            fit_but_missed=int(fit and not got),
                            recovered=int(got),
                            recovered_over=int(got and not fit),
                            only_reports=int(missing.isdisjoint(parents)),
                            only_replies=int(missing <= parents.keys()),
                        )
    save(
        out / "capacity.csv",
        [dict(cap=c, page=p, metric=k, **v) for (c, p, k), v in totals.items()],
    )


def reports(s, prior, out):
    keys = table(NOTES / "routes-key.csv")
    raw = table(NOTES / "reports.csv")
    initial = {
        (r["stage"], r["cap"], r["source"]): r
        for r in json.loads((prior / "main/incidents.json").read_text())
        if r["arm"] == "initial"
    }
    counts = defaultdict(Counter)
    for case in propose(s / "evidence-stop-v1/native"):
        src, stage = case["source"], case["stage"]
        a = keys[src]
        want = set()
        for k, b in keys.items():
            if b["origin"] != k or a["entity"] != b["entity"]:
                continue
            if stage == "arrival" and int(raw[k]["received"]) > int(
                raw[src]["received"]
            ):
                continue
            i, j = int(a["minute"]), int(b["minute"])
            if min(i, j) >= 0 and i != j:
                want.add((k, sign(j - i)))
        view, _ = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        choices = {
            k: {(k, d) for d in set(firm + opened)}
            for k, (firm, opened, _) in options(case).items()
        }
        for cap in (512, 1024):
            base = initial[stage, cap, src]["links"]
            shown = set().union(*(choices[k] for k in base))
            # Every required direction is carried by exactly one candidate report.
            add = {k for k, _ in want - shown}
            final = shown.union(*(choices.get(k, set()) for k in add))
            fit = want <= final and sum(fees[k] for k in add if k not in base) <= 512
            counts[stage, cap].update(
                seeds=1,
                required=len(want),
                fit=int(fit),
                can_be_exact=int(fit and final == want),
                already_extra=int(bool(shown - want)),
                missing_in_pool=int(not want <= final),
            )
    save(
        out / "fiction-capacity.csv",
        [dict(stage=t, cap=c, **v) for (t, c), v in counts.items()],
    )


if __name__ == "__main__":
    s, prior, main, cost, out = map(Path, sys.argv[1:])
    out.mkdir()
    beam(s, main, cost, out)
    reports(s, prior, out)

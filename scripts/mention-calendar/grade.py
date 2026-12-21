"""Scoring only. Freeze addresses and projections before opening either key."""

import ast
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import group_sources, save
from reply_score import tables
from results import verify_police
from sequence_score import chronology


def evaluate(s, notes, out, filename="additions.jsonl", prefix=""):
    native = {
        g["scope"]: g
        for g in map(json.loads, (out / "native.jsonl").read_text().splitlines())
    }
    extra = tables(out, filename)
    archives = tables(s / "claim-anchors-v1/verified", "exchanges.jsonl")
    counts = defaultdict(Counter)
    audit = Counter()
    stats = defaultdict(Counter)
    paired = defaultdict(lambda: defaultdict(list))
    rows = []
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        input_data = json.loads((out / "input" / (scope + ".json")).read_text())
        source = {
            r["id"]: [(0, len(r["text"]), r["text"])] for r in input_data["reports"]
        }
        graph = native.pop(scope)
        dated = {r for b in graph["claims"] or [] for r in b}
        audit.update(
            reports=len(source),
            episodes=len(graph["episodes"]),
            day_buckets=len(graph["dates"] or []),
            day_reports=len(dated),
            no_day=int(not dated),
        )
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        tasks = [
            (cat, q, alt)
            for cat, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[cat], strict=True)
        ]
        for pos, ((cat, q, alt), ask, hit, archive, added) in enumerate(
            zip(
                tasks,
                input_data["questions"],
                graph["answers"],
                archives.pop(scope),
                extra.pop(scope),
                strict=True,
            ),
            1,
        ):
            assert q["question"] == alt["question"] == ask["text"] and q.get(
                "source_chat_ids"
            ) == alt.get("source_chat_ids")
            status, _ = sources(q.get("source_chat_ids"), index)
            all_ids = (
                {index[x][0] for x in flatten(q.get("source_chat_ids"))}
                if status in ("valid", "nonuser")
                else set()
            )
            audit.update(
                questions=1,
                no_hit=int(not hit["reached"]),
                no_added=int(hit["before"] == len(hit["base"])),
            )
            order = cat == "event_ordering"
            if order:
                assert q == alt
                groups = group_sources(q, turns)
                units = [
                    {opts[0] for opts in group if len(opts) == 1} for group in groups
                ]
            for pool, initial in [
                ("guided", hit["guided"]),
                ("archive", archive["back"]),
            ]:
                core = set(initial)
                options = added[pool]
                assert len(set(map(len, options.values()))) == 1
                eligible = (
                    status == "valid" or pool == "archive" and status == "nonuser"
                )
                refs = all_ids if eligible else set()
                results = {}
                for arm, more in [("initial", []), *options.items()]:
                    chosen = core | set(more)
                    assert (
                        len(chosen) == len(core) + len(more)
                        and set(more) <= source.keys()
                    )
                    full = int(eligible and refs <= chosen)
                    for k in (cat, "all"):
                        counts[pool, k, arm].update(
                            questions=1,
                            eligible=int(eligible),
                            read=len(chosen),
                            extra=len(more),
                            all_read=int(
                                len(chosen)
                                == (len(source) if pool == "guided" else len(turns))
                            ),
                            found=len(refs & chosen),
                            targets=len(refs),
                            complete=full,
                        )
                    if not order:
                        continue
                    num, possible = chronology(
                        groups,
                        q["rubric"],
                        {i: source[i] for i in chosen if i in source},
                    )
                    covered = sum(bool(g & chosen) for g in units)
                    result = {
                        "pool": pool,
                        "scope": scope,
                        "position": pos,
                        "arm": arm,
                        "eligible": int(eligible),
                        "full": full,
                        "covered": covered,
                        "groups": len(units),
                        "ordered": num,
                        "targets": len(q["rubric"]),
                    }
                    rows.append(result)
                    results[arm] = result
                    stats[pool, arm].update(
                        questions=1,
                        groups=len(units),
                        covered=covered,
                        all_groups=int(covered == len(units)),
                        word_matches=possible,
                        ordered=num,
                        targets=len(q["rubric"]),
                        all_ordered=int(num == len(q["rubric"])),
                        eligible=int(eligible),
                        complete=full,
                    )
                if order and eligible:
                    for arm, r in results.items():
                        paired[pool, arm][scope].append(
                            r["full"] - results["dense"]["full"]
                        )
    assert not native and not archives and not extra and audit["questions"] == 2000
    assert (
        counts["guided", "all", "initial"]["complete"] == 835
        and counts["archive", "all", "initial"]["complete"] == 1461
    )
    assert (
        stats["guided", "initial"]["complete"] == 7
        and stats["archive", "initial"]["complete"] == 86
    )
    for key, blocks in paired.items():
        data = np.array([(len(v), sum(v)) for v in blocks.values()])
        sims = data[
            np.random.default_rng(20261221).integers(len(data), size=(5000, len(data)))
        ].sum(axis=1)
        lo, hi = np.percentile(100 * sims[:, 1] / sims[:, 0], [2.5, 97.5]).round(2)
        obs = [x for v in blocks.values() for x in v]
        stats[key].update(won=obs.count(1), lost=obs.count(-1), low_pp=lo, high_pp=hi)
    save(
        out / (prefix + "order.csv"),
        [{"pool": p, "arm": a, **v} for (p, a), v in stats.items()],
    )
    save(
        out / (prefix + "coverage.csv"),
        [
            {"pool": p, "category": k, "arm": a, **v}
            for (p, k, a), v in sorted(counts.items())
        ],
    )
    save(out / (prefix + "pairs.csv"), rows)
    save(out / (prefix + "audit.csv"), [audit])


def clocks(notes, out):
    verify_police(out, notes)
    with (notes / "temporal-agreement/routes-key.csv").open() as f:
        key = {
            r["id"]: int(r["truth_minute"])
            for r in csv.DictReader(f)
            if r["origin"] == r["id"]
        }
    data = json.loads((out / "domains.json").read_text())

    def sign(x, y):
        return int(x > y) - int(x < y)

    rows = []
    for pair, t in data["receipts"].items():
        if "/" not in pair:
            continue
        i, j = pair.split("/")
        mention = sign(data["receipts"][i], data["receipts"][j])
        target = sign(key[i], key[j])
        for stage, cut in [
            ("arrival", t),
            ("final", max(data["receipts"].values())),
            ("later", 31),
        ]:
            (v,) = [
                r["payload"]["order"]
                for r in data["series"][pair]
                if r["since"] <= cut and (r["until"] is None or cut < r["until"])
            ]
            rows.append(
                {
                    "stage": stage,
                    "pair": pair,
                    "arrival_order": mention,
                    "reference": target,
                    "projected": v["value"],
                    "open": int(v["value"] is None),
                    "different": int(mention != target),
                    "opposite": int(mention * target == -1),
                }
            )
    assert len(rows) == 459
    save(out / "clocks.csv", rows)


if __name__ == "__main__":
    s, notes, out = map(Path, sys.argv[1:])
    evaluate(s, notes, out)
    clocks(notes, out)

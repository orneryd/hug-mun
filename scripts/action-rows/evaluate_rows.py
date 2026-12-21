"""Read scoring metadata only after compact lists are frozen."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from assess import interval
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade import clocks
from measure import group_sources, save
from reply_score import tables
from sequence_score import chronology


def run(s, notes, out):
    selected = tables(out, "selected.jsonl")
    counters = defaultdict(Counter)
    detail = []
    changes = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for k, turns, labels in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        replies = json.loads(
            (s / "claim-anchors-v1/verified/exchanges" / (k + ".json")).read_text()
        )
        back = {r["user"]: r["reply"] for r in replies}
        assert all(
            int(x[1:]) + 1 == int(y[1:])
            and turns[int(y[1:]) - 1]["role"] == "assistant"
            for x, y in back.items()
        )
        native = json.loads((out / "spans" / (k + ".json")).read_text())
        spans = native["spans"]
        texts = {
            r["id"]: r["text"]
            for r in json.loads((out / "input" / (k + ".json")).read_text())["reports"]
        }
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
        )
        tasks = [
            (c, q, q2)
            for c, qs in ast.literal_eval(labels).items()
            for q, q2 in zip(qs, corrected[c], strict=True)
        ]
        for pos, ((cat, q, alt), answer, hit) in enumerate(
            zip(tasks, selected.pop(k), native["answers"], strict=True), 1
        ):
            raw = q.get("source_chat_ids")
            assert (
                raw == alt.get("source_chat_ids") and q["question"] == alt["question"]
            )
            status, users = sources(raw, index)
            target = (
                {index[x][0] for x in flatten(raw)}
                if status in {"valid", "nonuser"}
                else set()
            )
            order = cat == "event_ordering"
            if order:
                assert q == alt
                groups = group_sources(q, turns)
            stable = [x[0] for x in answer["prefix"]]
            assert all(
                [x[0] for x in answer[a]] == stable
                for a in ("clause", "lexical", "context")
            )
            for cap in (8, 24, 48):
                stats = {}
                for arm, rows in answer.items():
                    view = {}
                    actors = objects = both = flagged = bound = 0
                    for key, a, b, j in rows[:cap]:
                        doc = texts[key]
                        assert 0 <= a <= b <= len(doc) and b - a <= 240
                        assert key not in view
                        view[key] = [(a, b, doc[a:b])]
                        if j is not None:
                            _, _, start, end, _, actor, obj, flags = spans[key][j]
                            assert a <= start < end <= b
                            bound += 1
                            actors += bool(actor)
                            objects += bool(obj)
                            both += bool(actor and obj)
                            flagged += bool(flags)
                    assert len(view) == min(len(texts), cap)
                    stats[arm] = (view, bound, actors, objects, both, flagged)
                for arm in ("prefix", "action"):
                    view = stats[arm][0]
                    stats[arm + "_whole"] = (
                        {x: [(0, len(texts[x]), texts[x])] for x in view},
                        0,
                        0,
                        0,
                        0,
                        0,
                    )
                reference = None
                for arm, (view, bound, actors, objects, both, flagged) in stats.items():
                    keys = set(view)
                    paired = keys | {back[x] for x in keys if x in back}
                    count = sum(len(v[0][2]) for v in view.values())
                    for group in ("all", cat, k.split("-")[0]):
                        c = counters[cap, group, arm]
                        c.update(
                            questions=1,
                            rows=len(keys),
                            chars=count,
                            mentions=bound,
                            subject=actors,
                            object=objects,
                            both=both,
                            cues=flagged,
                            eligible=int(bool(users)),
                            complete=int(bool(users) and users <= keys),
                            found=len(users & keys),
                            targets=len(users),
                            with_reply_eligible=int(bool(target)),
                            with_reply_complete=int(bool(target) and target <= paired),
                            guided_only=len(
                                (set(hit["guided"]) - set(hit["base"])) & keys
                            ),
                        )
                    if not order:
                        continue
                    ordered, possible = chronology(groups, q["rubric"], view)
                    if arm == "prefix":
                        reference = ordered
                    # Compute pair differences after collecting the prefix outcome.
                    total = len(q["rubric"])
                    c = counters[cap, cat, arm]
                    c.update(
                        ordered=ordered,
                        possible=possible,
                        items=total,
                        all_ordered=int(total == ordered),
                    )
                    detail.append(
                        {
                            "scope": k,
                            "position": pos,
                            "cap": cap,
                            "arm": arm,
                            "ordered": ordered,
                            "possible": possible,
                            "items": total,
                            "chars": count,
                        }
                    )
                if not order:
                    continue
                assert reference is not None
                for row in detail[-len(stats) :]:
                    d = row["ordered"] - reference
                    method = row["arm"]
                    counters[cap, cat, method].update(won=int(d > 0), lost=int(d < 0))
                    agg = changes[cap, method][k]
                    agg[0] += d
                    agg[1] += row["items"]
    assert not selected
    coverage = []
    results = []
    for (cap, cat, arm), c in sorted(counters.items()):
        if cat == "event_ordering":
            low, high = interval(changes[cap, arm])
            results.append(dict(cap=cap, arm=arm, **c, lo_pp=low, hi_pp=high))
        coverage.append(
            dict(
                cap=cap,
                group=cat,
                arm=arm,
                **{
                    k: v
                    for k, v in c.items()
                    if k
                    not in {
                        "ordered",
                        "possible",
                        "items",
                        "all_ordered",
                        "won",
                        "lost",
                    }
                },
            )
        )
    save(out / "order.csv", results)
    save(out / "sources.csv", coverage)
    save(
        out / "pairs.csv",
        [r for r in detail if r["cap"] == 24 and r["arm"] in ("action", "prefix")],
    )
    clocks(notes, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

"""Post-seal evaluation. The source index never receives a rubric."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from assess import interval
from compare import BROAD
from dialogue_pack import chats
from dual_pack import flatten, sources
from line_evidence_audit import words
from measure import save
from page import Reader
from sequence_score import chronology
from timeline_axes import keywords


def maximum(options):
    """Longest increasing sequence of nonintersecting [start,end) evidence."""
    # For each attainable length, the earliest end dominates all later ends.
    ends = [0]
    for choices in options:
        old = ends[:]
        for a, b in choices:
            assert a < b
            for i, prev in enumerate(old):
                if prev > a:
                    break
                if i + 1 == len(ends):
                    ends.append(b)
                else:
                    ends[i + 1] = min(ends[i + 1], b)
    return len(ends) - 1


def matches(ref, parts):
    targets = [words(x) for x in ref]
    options = {
        k: [[] for _ in ref] for k in ["report", "passage", "action", "only_units"]
    }
    for a, b, content, action, whole in parts:
        keys = keywords(content)
        for i, wanted in enumerate(targets):
            if len(keys & wanted) < max(2, (len(wanted) + 1) // 2):
                continue
            for name, sets in options.items():
                if (name == "report" and not whole) or (name == "only_units" and whole):
                    continue
                if name == "action" and not (action or whole):
                    continue
                sets[i].append((a, b))
    return {k: maximum(v) for k, v in options.items()}


def units(texts, rows, ids):
    for key in ids:
        text = texts[key]
        if not text:
            continue
        base = int(key[1:]) << 32
        assert len(text) < 2**32
        yield base, base + len(text), text, False, True
        for a, b, heads in rows[key]["parts"]:
            yield base + a, base + b, text[a:b], bool(heads), False


def run(s, graph, out):
    seen = Counter()
    coverage = defaultdict(Counter)
    order = defaultdict(Counter)
    changes = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    flow = defaultdict(Counter)
    for k, turns, labels in chats(s, True):
        index = defaultdict(list)
        for i, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(i))
        r = Reader(s / "chain-reader-v1/final/chains", k)
        raw = json.loads((graph / "input" / (k + ".json")).read_text())
        texts = {x["id"]: x["text"] for x in raw["reports"]}
        rows = json.loads((graph / "projected" / (k + ".json")).read_text())["rows"]
        pages = json.loads((out / "pages" / (k + ".json")).read_text())
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
        )
        tasks = [
            (c, q, alt)
            for c, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[c], strict=True)
        ]
        back = {
            x: i
            for i, pair in enumerate(zip(r.keys, r.replies, strict=True))
            for x in pair
            if x
        }
        cost = np.array([1 + bool(x) for x in r.replies])
        for qi, ((cat, q, alt), request, page) in enumerate(
            zip(tasks, raw["questions"], pages, strict=True)
        ):
            ids = q.get("source_chat_ids")
            assert (
                ids == alt.get("source_chat_ids")
                and q["question"] == request["text"] == alt["question"]
            )
            status, refs = sources(ids, index)
            seen[status] += 1
            for group in ["all", cat]:
                flow[group].update(page["stats"])
            walk = r.orders["walk"][qi]
            assert page["sources"] == [r.keys[i] for i in sorted(walk[:96])]
            if status not in ("valid", "nonuser"):
                continue
            needed = [back[index[x][0]] for x in sorted(set(flatten(ids)))]
            inv = np.empty(len(walk), int)
            inv[walk] = np.arange(1, len(walk) + 1)
            for cap in [24, 48, 96, 192, 384, "broad"]:
                size = min(
                    len(walk),
                    (1536 if BROAD.search(q["question"]) else 384)
                    if cap == "broad"
                    else cap,
                )
                hits = int((inv[needed] <= size).sum())
                for group in ["all", cat]:
                    coverage[group, cap].update(
                        n=1,
                        complete=int(hits == len(needed)),
                        found=hits,
                        targets=len(needed),
                        read=int(cost[walk[:size]].sum()),
                        full=int(size == len(walk)),
                    )
            if cat != "event_ordering":
                continue
            assert q == alt and status == "valid"
            ref = q["rubric"]
            groups = [[[x] for x in sorted(refs)]]
            for cap in [24, 96, "oracle"]:
                available = (
                    refs if cap == "oracle" else refs & {r.keys[j] for j in walk[:cap]}
                )
                view = {x: [(0, len(texts[x]), texts[x])] for x in available}
                baseline, _possible = chronology(groups, ref, view)
                scores = matches(ref, units(texts, rows, sorted(available)))
                assert (
                    baseline
                    == scores["report"]
                    <= scores["action"]
                    <= scores["passage"]
                )
                for name, score in scores.items():
                    ok = int(score == len(ref))
                    delta = ok - int(baseline == len(ref))
                    order[cap, name].update(
                        n=1,
                        items=len(ref),
                        ordered=score,
                        complete=ok,
                        extra_items=score - baseline,
                        gained=int(delta > 0),
                        lost=int(delta < 0),
                        improved=int(score > baseline),
                        changed_complete_with_all_sources=int(
                            delta > 0 and available == refs
                        ),
                    )
                    sample = changes[cap, name][k]
                    sample[0] += delta
                    sample[1] += 1
    assert sum(seen.values()) == 2000
    save(out / "mapping.csv", [dict(sorted(seen.items()))])
    save(out / "flow.csv", [dict(group=k, **v) for k, v in flow.items()])
    save(
        out / "coverage.csv",
        [dict(group=g, cap=cap, **v) for (g, cap), v in coverage.items()],
    )
    results = []
    for (cap, name), bucket in order.items():
        lo, hi = interval(changes[cap, name])
        results.append(dict(cap=cap, arm=name, **bucket, low_pp=lo, high_pp=hi))
    save(out / "order.csv", results)
    assert coverage["all", 96]["complete"] == 1198
    assert (
        order[96, "report"]["complete"] == 20
        and order["oracle", "report"]["complete"] == 82
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

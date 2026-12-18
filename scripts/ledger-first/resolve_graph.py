"""Split sampled histories, keep original heads, and rebuild the affected paths."""

import json
import re
import subprocess
import sys
from pathlib import Path

from clauses import NOTES, csv_rows, tokens
from dual_graph import gate
from entity_check import points
from measure import save, sha
from reader import digest, load
from resolve_infer import EXAMPLES, LETTERS, process, replay, tracks

NOISE = {
    "the",
    "and",
    "you",
    "were",
    "was",
    "for",
    "my",
    "this",
    "that",
    "about",
    "have",
    "been",
    "with",
    "from",
    "what",
    "which",
    "some",
    "like",
    "really",
    "just",
    "thanks",
    "help",
    "very",
    "much",
    "more",
    "getting",
    "having",
    "these",
    "those",
    "into",
    "when",
    "how",
    "can",
    "could",
    "should",
    "would",
    "they",
    "there",
    "their",
    "them",
    "your",
    "feel",
    "feeling",
    "kinda",
    "need",
    "want",
    "today",
    "again",
}
TAG = re.compile(r"\b(?=\w*[a-z])(?=\w*\d)\w{4,}\b", re.IGNORECASE)


def witness(a, b):
    shared = (tokens(a) & tokens(b)) - NOISE
    return len(shared) >= 2 or any(TAG.fullmatch(t) for t in shared)


def choice(scope, topic, item, menu, label, guarded):
    def point(x):
        return {k: x[k] for k in ("id", "turn", "offset")} | {
            "scope": scope,
            "topic": topic,
        }

    group = menu.get(label, [])
    return {
        "incoming": point(item),
        "history": list(map(point, group)),
        "index": label if group else "",
        "label": label,
        "guarded": guarded,
        "witness": bool(group and witness(item["text"], group[-1]["text"])),
    }


def split(work, props, data, apply, rows, sample):
    mapping = {"same": {}, "witness": {}}
    scope = data["scope"]
    for topic, dated, seq in tracks(data):
        for parts in mapping.values():
            parts[seq[0]["id"]] = seq[0]["id"]
        for item, menu, label, matched in replay(work, None, props, scope, topic, seq):
            pos = item["id"]
            tasks = [
                choice(scope, topic, item, menu, label, mode == "witness")
                for mode in mapping
            ]
            accepted = apply(tasks)
            assert accepted == [bool(matched), tasks[1]["witness"]]
            for parts, ok in zip(mapping.values(), accepted, strict=True):
                parts[pos] = parts[matched[-1]["id"]] if ok else pos
            h = digest([scope, topic, pos])
            sample[h] = [
                item["text"],
                {k: [x["text"] for x in v] for k, v in menu.items()},
            ]
            rows.append(
                {
                    "scope": scope,
                    "track": topic,
                    "id": h,
                    "dated": dated,
                    "choices": len(menu),
                    "label": label,
                    "same": accepted[0],
                    "witness": accepted[1],
                }
            )
    return mapping


def rewalk(work, data, mapping):
    reduced = {
        "scope": data["scope"],
        "messages": [],
        "entities": [{"id": k} for k in sorted(set(mapping.values()))],
        "reports": [],
        "rewalk": True,
    }
    for m in data["messages"]:
        events = []
        for e in m["events"]:
            pos = f"e{m['turn']}.{e['offset']}"
            if pos in mapping:
                events.append(e | {"occurred": mapping[pos]})
        if events:
            reduced["messages"].append({"turn": m["turn"], "events": events})
    for r in data["reports"]:
        assert not r["revises"]
        if r["source"] in mapping:
            reduced["reports"].append(r | {"subject": mapping[r["source"]]})
    if not mapping:
        return {}
    run = subprocess.run(
        [str(work / "probe")],
        input=json.dumps(reduced),
        text=True,
        capture_output=True,
        check=True,
    )
    result = json.loads(run.stdout)[0]["Paths"]
    expected = {
        k: {f: [p["id"] for p in ps[:4]] for f, ps in g.items()}
        for k, g in points(reduced).items()
    }
    assert result == expected
    return result


def project(old, mapping, paths):
    updated = {}
    for topic, fields in old["paths"].items():
        changed = {}
        for field, seq in fields.items():
            hd = seq[0]
            if hd in mapping:
                new = paths[mapping[hd]][field]
                # Do not widen the frozen window after splitting.
                keep = [x for x in new if x in seq]
                assert keep == [x for x in seq if mapping[x] == mapping[hd]]
                changed[field] = keep
            else:
                assert not set(seq) & mapping.keys()
                changed[field] = seq
        updated[topic] = changed
    return old | {"paths": updated}


def build(work, out):
    prior = work / "previous"
    target = work / "verified"
    target.mkdir(exist_ok=True)
    props = load(work / "model.json")
    examples = []
    for i, (earlier, text, expected) in enumerate(EXAMPLES):
        label = process(
            work,
            None,
            props,
            "control",
            str(i),
            {"id": "test", "text": text},
            {k: [{"text": s}] for k, s in zip(LETTERS, earlier)},
        )
        examples.append({"case": i, "expected": expected, "qwen": label})
    save(out / "synthetic.csv", examples)
    stores = {x["scope"]: x for x in csv_rows(NOTES / "entity-first" / "stores.csv")}
    rows = []
    sample = {}
    graphs = []
    with gate("resolution") as apply:
        for path in sorted((prior / "inputs").glob("*.json")):
            scope = path.stem
            old = load(prior / "verified" / path.name)
            seal = stores.pop(scope)
            assert sha(path) == seal["source"] and digest(old) == seal["results"]
            data = load(path)
            mappings = split(work, props, data, apply, rows, sample)
            trials = {}
            for mode, mapping in mappings.items():
                paths = rewalk(work, data, mapping)
                trials[mode] = [project(x, mapping, paths) for x in old]
                graphs.append(
                    {
                        "scope": scope,
                        "mode": mode,
                        "observations": len(mapping),
                        "groups": len(paths),
                        "hash": digest(trials[mode]),
                    }
                )
            (target / path.name).write_text(json.dumps(trials))
            print(scope, flush=True)
    assert not stores
    save(out / "resolution.csv", rows)
    save(out / "graphs.csv", graphs)
    (work / "sample.json").write_text(
        json.dumps({h: sample[h] for h in sorted(sample)[:24]})
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

"""Matched reader diagnostics. A shared word does not establish entailment."""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from dialogue_pack import stream
from identity_slots_dates import verify
from intact_score import paired
from local_reader import digest
from measure import save
from reader import load
from repeat import unpack
from repeated_content import Content
from return_pack import core, excerpts
from span_read import bag

from coverage_stage import history
from exchange_pack import unpack as decode


def metrics(terms, other, claim, evidence):
    assert terms and other
    present = terms & claim
    return {
        "recovery": len(present) / len(terms),
        "shared": len(present & evidence) / len(terms),
        "available": len(terms & evidence) / len(terms),
        "rotated": len(other & claim) / len(other),
        "precision": len(present) / max(1, len(claim)),
        "terms": len(claim),
        "unseen": len(claim - evidence),
    }


def run(s, notes, trace, dialogue, topic, out):
    for file in ("prompt-seal", "answer-seal", "pack-seal"):
        verify(notes, out, file + ".csv", "source-balance")
    requests = load(out / "prompts.json")
    answers = [json.loads(r) for r in (out / "answers.jsonl").read_text().splitlines()]
    assert list(requests) == [a["key"] for a in answers] and len(requests) == 200
    data = defaultdict(dict)
    for r in answers:
        item = requests[r["key"]]
        assert digest(item["prompt"]) == r["prompt"]
        data[item["name"]][item["method"]] = r
    lookup = Content(s, s / "event-spans-v1", s / "selective-open-v1/trial")
    baseline = history(topic)["baseline"]
    stats = defaultdict(lambda: defaultdict(dict))
    for scope, _, _, bank, docs, records in stream(s, notes, trace, dialogue):
        f = scope + ".json"
        plans = load(topic / "pack" / f)
        layouts = load(out / "pack" / f)
        for name, _, old, _, cap in records:
            if name not in data:
                continue
            plan = plans[name]
            user = unpack(bank, core(old, plan))[2]
            shown = [p[2] for row in user.values() for p in row]
            shown.extend(text for _, _, text in excerpts(docs, plan, "guided"))
            wide, _, _ = decode(docs, layouts[name]["guided"], cap)
            for method in ("baseline", "guided"):
                r = data[name][method]
                info = requests[r["key"]]
                if method == "baseline":
                    assert all(
                        info[k] == baseline[name][k] for k in ("tokens", "chars")
                    )
                source = (
                    shown
                    if method == "baseline"
                    else [p[2] for row in wide.values() for p in row]
                )
                evidence = bag("\n".join(source))
                text = r["text"].strip()
                truncated = r["stop"] == "length"
                abstain = not text or text.upper().startswith("UNKNOWN")
                question = lookup.targets[name][1]
                claim = bag(text) - question if not (truncated or abstain) else set()
                for version, idx in (("original", 2), ("corrected", 3)):
                    target = lookup.targets[name][idx] - question
                    rotated = lookup.targets[lookup.other[name]][idx] - question
                    stats[version][method][name] = {
                        **metrics(target, rotated, claim, evidence),
                        "truncated": int(truncated),
                        "withheld": int(abstain),
                        "empty": int(not text),
                        "reply_tokens": r["usage"]["completion_tokens"],
                        "prompt_tokens": r["usage"]["prompt_tokens"],
                    }
    totals = []
    contrasts = []
    for version, methods in stats.items():
        base, wide = methods["baseline"], methods["guided"]
        assert base.keys() == wide.keys() and len(base) == 100
        for m, rows in methods.items():
            for group in ("all", "summary", "other", "both_stop"):
                part = [
                    r
                    for k, r in rows.items()
                    if group == "all"
                    or (
                        group == "both_stop"
                        and not base[k]["truncated"]
                        and not wide[k]["truncated"]
                    )
                    or (
                        group in ("summary", "other")
                        and (baseline[k]["cat"] == "summarization")
                        == (group == "summary")
                    )
                ]
                if not part:
                    continue
                totals.append(
                    {
                        "version": version,
                        "method": m,
                        "group": group,
                        "n": len(part),
                        **{
                            key: (
                                mean
                                if key
                                in (
                                    "recovery",
                                    "shared",
                                    "rotated",
                                    "available",
                                    "precision",
                                )
                                else sum
                            )(r[key] for r in part)
                            for key in part[0]
                        },
                    }
                )
        for group in ("all", "both_stop"):
            for field in (
                "recovery",
                "shared",
                "rotated",
                "available",
                "precision",
                "reply_tokens",
            ):
                contrasts.append(
                    {
                        "version": version,
                        "field": field,
                        "group": group,
                        **paired(
                            {
                                k: (r[field], wide[k][field])
                                for k, r in base.items()
                                if group == "all"
                                or (not r["truncated"] and not wide[k]["truncated"])
                            }
                        ),
                    }
                )
    save(out / "reader.csv", totals)
    save(out / "reader-changes.csv", contrasts)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

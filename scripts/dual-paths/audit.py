"""Post-scoring attribution only. Check the full measured replay against the Go totals."""
import collections
import csv
import json
import sys
from pathlib import Path

study = Path(__file__).resolve().parents[2] / "notes/ai-generated/dual-paths"


def flatten(value):
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for part in value:
            yield from flatten(part)
    else:
        yield str(value)


def audit(data, grade):
    scores = json.loads((data / "dual.json").read_text())["Totals"]
    out = {}
    for who in "AB":
        counts = collections.Counter()
        by_task = collections.defaultdict(collections.Counter)
        for n in ("01", "02"):
            name = "100K-" + n
            labels = json.loads((grade / (name+".json")).read_text())
            questions = json.loads((data / (name+".dials")).read_text())
            reads = json.loads((data / (who+n+".reads")).read_text())
            assert len(questions) == len(reads) == 32
            with (study / (who+n+".tsv")).open() as f:
                marks = {r["key"]:r for r in csv.DictReader(f, delimiter="\t")}
            addresses = {}
            for i, (address, key, _) in enumerate(labels["turns"]):
                assert address not in addresses
                addresses[address] = key
                if i % 2:
                    marks[key] = marks[labels["turns"][i-1][1]]
            for i, (category, question, sources) in enumerate(labels["questions"], 8):
                q, arms = questions[i], reads[i]["Bodies"]
                assert q["question"] == question and not q["days"]
                if category == "abstention":
                    continue
                ids = {addresses[x] for x in flatten(sources)}
                topics = {marks[k]["topic"] for k in arms["split"]}
                counts["required"] += len(ids)
                for k in ids:
                    if k in arms["primary"]:
                        counts["delivered"] += 1
                        continue
                    activity = marks[k]["topic"] in topics
                    intent = marks[k]["intent"] in q["intents"]
                    assert not (activity and intent)
                    reason = "topicOnly" if activity else "intentOnly" if intent else "neither"
                    counts[reason] += 1
                    by_task[category][reason] += 1
                    if k in arms["topic"]:
                        counts["inOriginalTopicExpansion"] += 1
                    if k in arms["splitEqual"]:
                        counts["inSplitEqual"] += 1
        total = scores["replay/"+who+"/primary"]
        assert (counts["required"], counts["delivered"]) == (total["required"], total["hits"])
        out[who] = dict(totals=counts, missedByTask=by_task)
    print(json.dumps(out, sort_keys=True, indent=2))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))

"""Descriptive audit after grading. Recheck saved message counts and record misses."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

study = Path(__file__).resolve().parents[2] / "notes/ai-generated/activity-tree"


def flatten(values):
    if isinstance(values, dict):
        values = list(values.values())
    if isinstance(values, list):
        for v in values:
            yield from flatten(v)
    else:
        yield str(values)


def audit(data, grade):
    scored = json.loads((data/"tree.json").read_text())
    results = {}
    for who in "AB":
        for n in ("08", "13", "01", "02"):
            panel = who + n
            reads = json.loads((data/(panel+".tree")).read_text())
            total = len((data/("100K-"+n+".jsonl")).read_text().splitlines())
            legacy = n in ("01", "02")
            if not legacy:
                with (study/(panel+".tsv")).open() as f:
                    owners = {row["key"]:row["topic"].split("/",1)[0]
                              for row in csv.DictReader(f, delimiter="\t")}
                original = json.loads((grade/("100K-"+n+".json")).read_text())
                ids_by_source = {a:k for a,k,_ in original["turns"]}
                for k in list(owners):
                    owners["a"+str(int(k[1:])+1)] = owners[k]
            for group in (["legacy"] if legacy else ["fresh", "replay"]):
                name = group + "/" + panel
                cases = scored["Cases"][name]
                counts = Counter()
                misses = []
                for case in cases:
                    i = case["ordinal"] - 1
                    arms = reads[i]["Bodies"]
                    counts["questions"] += 1
                    counts["allAvailable"] += total
                    for reader in ("tree", "all", "splitEqual", "dials"):
                        ids = arms[reader]
                        assert case[reader+"Volume"] == len(ids) == len(set(ids))
                        counts[reader+"Messages"] += len(ids)
                        if len(ids)*10 >= total*9:
                            counts[reader+"AtLeast90Percent"] += 1
                    if group == "replay":
                        need = {ids_by_source[k] for k in flatten(original["questions"][i-8][2])}
                        assert len(need) == case["need"]
                        assert len(need.intersection(arms["dials"])) == case["dials"]
                        remaining = {owners[k] for k in need.difference(arms["dials"])}
                        if not remaining:
                            counts["alreadyComplete"] += 1
                        elif "-" in remaining:
                            counts["missingUnbound"] += 1
                        elif len(remaining) == 1:
                            counts["missingOneParent"] += 1
                        else:
                            counts["missingSeveralParents"] += 1
                    if group == "fresh":
                        need = set(json.loads((study/(n+".gold")).read_text())[i]["ids"])
                        for reader, ids in arms.items():
                            assert len(need.intersection(ids)) == case[reader]
                            if need.difference(ids):
                                misses.append(dict(ordinal=i+1, arm=reader, missing=sorted(need.difference(ids))))
                        if i >= 4:
                            counts["multiComplete"] += need.issubset(arms["tree"])
                            parents = {owners[k] for k in need}
                            missing = {owners[k] for k in need.difference(arms["dials"])}
                            counts["multiSpansParents"] += len(parents - {"-"}) > 1
                            counts["multiNeedsSeveralNewParents"] += len(missing - {"-"}) > 1
                            counts["multiUngrouped"] += "-" in parents
                assert counts["treeMessages"] == scored["Totals"][name+"/tree"]["returned"]
                results[name] = dict(counts=counts, freshMisses=misses)
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))

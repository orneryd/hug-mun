"""Post hoc attrition at the cited turns only. Labels never flow into generation."""

import sys
from collections import Counter
from pathlib import Path

from fields_trial import event, fits, key, refs
from joint_diagnostic import candidates
from measure import save
from reader import load
from resolve_audit import labels


def audit(root, lab, base, notes):
    cases = load(lab / "pool/packets.json")
    result = []
    previous = None
    for name, _, _, groups in labels(base):
        if not groups:
            continue
        scope = name.rsplit("-", 1)[0]
        if previous != scope:
            index = {key(x): x for x in load(lab / "store" / (scope + ".json"))}
            raw = dict(load(root / "inputs" / (scope + ".json")))
            previous = scope
        packet = cases[name]
        parsed = refs(scope, packet["question"])
        rows = [event(index[key(r)]) for r in candidates(scope, packet, raw, "split")]
        for i, g in enumerate(groups):
            evidence = [x for x in rows if x["turn"] in g]
            status = "match"
            if not g.intersection(packet["ids"]):
                status = "turn_absent"
            elif not parsed:
                status = "question_not_split"
            elif not evidence:
                status = "no_visible_assertion"
            else:
                q = parsed[i][1]
                same = evidence
                for k in ("actor", "action", "object"):
                    if not q[k]:
                        status = "missing_question_" + k
                        break
                if status == "match":
                    same = [x for x in same if x["safe"] and q["safe"]]
                    if not same:
                        status = "wording_veto"
                    else:
                        for k in ("actor", "action", "object"):
                            known = [x for x in same if x[k]]
                            same = [x for x in known if x[k] == q[k]]
                            if not same:
                                status = (
                                    "different_" if known else "missing_report_"
                                ) + k
                                break
                        if same and not any(fits(q, x) for x in same):
                            status = "other_constraint"
                assert (status == "match") == any(fits(q, x) for x in evidence)
            result.append({"name": name, "side": "AB"[i], "first_stop": status})
    assert len(result) == 390
    save(notes / "attrition.csv", result)
    print(Counter(x["first_stop"] for x in result))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))

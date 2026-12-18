"""Scoring only. No source, prompts, answers or private keys in exported traces."""

import sys
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from clauses import csv_rows
from measure import save, sha
from observation_audit import verify_scores
from quantity_panel import MAIN, extra
from quantity_rules import FAMILY, decide
from quantity_trial import ARMS, KINDS, checked, request
from reader import load
from temporal_evaluate import compare


def unique(numbers):
    present = set(numbers) - {None}
    return present.pop() if len(present) == 1 else None


def controls(lab, notes):
    frozen = load(lab / "frozen.json")
    values = checked(lab)
    groups = defaultdict(list)
    changes = {x["i"]: x for x in load(lab / "sentence.json")}
    logs = []
    for i, r in enumerate(frozen):
        if r["fixture"]:
            groups[int(r["scope"][4:])].append(i)
        fields = (
            "scope",
            "turn",
            "offset",
            "report",
            "days",
            "cue",
            "prior",
            "role",
            "sourceRole",
            "key",
        )
        logs.append(
            {
                "id": i,
                **{k: r[k] for k in fields},
                "bound": int(bool(r["origin"] and r["target"])),
                "sentence": changes[i]["role"] if i in changes else "",
                "sentence_hash": changes[i]["key"] if i in changes else "",
            }
        )
    save(notes / "ingestion.csv", logs)
    out = []
    for y in csv_rows(notes / "expected.csv"):
        case = int(y["case"])
        ids = groups[case]
        assert ids
        for kind in KINDS:
            record = {
                "case": case,
                "type": kind,
                "expected": y[kind],
                "first": frozen[ids[0]]["days"],
            }
            for mode in ("model", "source", "guarded", "sentence"):
                proposals = []
                answers = []
                for i in ids:
                    r = frozen[i]
                    if mode == "sentence":
                        r = r | {"role": changes[i]["role"]}
                        prop, answer = decide(
                            request(r, "guarded", (kind, r["origin"], r["target"]), 1)
                        )
                    else:
                        prop, answer = values[i, mode, kind]
                    code = r["sourceRole"] if mode == "source" else r["role"]
                    if FAMILY.get(code) == kind:
                        proposals.append(prop)
                    answers.append(answer)
                record[mode + "_value"] = unique(proposals)
                record[mode + "_bound"] = unique(answers)
            out.append(record)
    assert len(out) == 102 and sum(bool(r["expected"]) for r in out) == 26
    save(notes / "controls.csv", out)
    for arm in list(out[0])[3:]:
        print(
            arm,
            Counter(
                ("correct" if str(r[arm]) == r["expected"] else "miss")
                if r["expected"]
                else ("false" if r[arm] is not None else "abstain")
                for r in out
            ),
        )
    beam = [r for r in logs if r["id"] not in changes]
    print(
        "source",
        Counter(r["sourceRole"] for r in beam),
        "agreed",
        Counter(r["role"] for r in beam if r["role"] == r["sourceRole"]),
    )
    print(
        "bound",
        sum(r["bound"] for r in beam),
        "direct",
        sum(
            v[1] is not None
            for (i, _, _), v in values.items()
            if not frozen[i]["fixture"]
        ),
    )
    print(
        "sentence",
        sum(r["sentence_hash"] != r["key"] for r in logs if r["sentence"]),
        sum(r["sentence"] != r["role"] for r in logs if r["sentence"]),
    )


def score(lab, prior, base, overlay, notes):
    controls(lab, notes)
    for file in ("coverage.csv", "grades.csv"):
        old = {r["name"]: r for r in csv_rows(prior / file) if r["arm"] == "observed"}
        assert old == {
            r["name"]: r for r in csv_rows(lab / file) if r["arm"] == "observed"
        }
    verify_scores(lab, prior, base, overlay, "grades.csv", None, MAIN)
    verify_scores(lab, prior, base, overlay, "extra.csv", extra(lab), ARMS)
    scores = []
    with TemporaryDirectory(dir=lab) as tmp:
        dest = Path(tmp)
        for f in ("coverage.csv", "grades.csv"):
            (dest / f).write_bytes((lab / f).read_bytes())
        for baseline in ("observed", "epoch", "plain"):
            compare(dest, MAIN, baseline_arm=baseline)
            for r in csv_rows(dest / "comparisons.csv"):
                if (
                    r["arm"] in ARMS
                    and r["arm"] != baseline
                    and r["metric"]
                    in ("complete", "all_dates", "original", "corrected")
                ):
                    scores.append(r)
    save(notes / "comparisons.csv", scores)
    for file in ("grades.csv", "extra.csv", "exposure.csv", "inventory.json"):
        (notes / file).write_bytes((lab / file).read_bytes())
    files = [
        "quantities.json",
        "frozen.json",
        "typed.json",
        "index.json",
        "cypher.json",
        "lean.json",
        "coverage.csv",
        "sentence.json",
    ] + [a + "/packets.json" for a in MAIN]
    save(notes / "hashes.csv", [{"artifact": f, "sha256": sha(lab / f)} for f in files])


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))

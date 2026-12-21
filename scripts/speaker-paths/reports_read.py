"""Control and attributed reads on frozen direction groups and explicit citations."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from examples import NOTES
from incident_cursor import deliver, grade, options
from incident_follow import propose
from measure import save
from reports import table
from review_reports import relay_pairs


def route(question):
    if "original report" in question:
        return "original"
    if "quoted account" in question:
        return "relay"
    return None


def run(s, prior, out):
    n = s / "evidence-stop-v1/native"
    initial = {
        (r["stage"], r["cap"], r["source"]): r
        for r in json.loads((prior / "main/incidents.json").read_text())
        if r["arm"] == "initial"
    }
    raw = table(NOTES / "reports.csv")
    records = []
    for case in propose(n):
        src = case["source"]
        stage = case["stage"]
        opts = options(case)
        view, _ = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        for cap in (512, 1024):
            base = initial.pop((stage, cap, src))
            visible = set(base["links"]) | {src}
            pairs = relay_pairs(n, raw, stage, src, visible)
            for question in (
                "Which reports may be earlier or later?",
                "Which original report is being repeated?",
                "Where is the quoted account?",
            ):
                intent = route(question)
                queue = {
                    k: (1 / (i + 25) / fees[k], fees[k])
                    for i, k in enumerate(k for k in fees if k not in visible)
                }
                traces = {}
                for a, b in pairs:
                    for k in (a, b):
                        if k in visible:
                            continue
                        r = raw[k]
                        size = len(
                            wire(
                                [
                                    "relay_link",
                                    a,
                                    b,
                                    k,
                                    r["source"],
                                    int(r["received"]),
                                    r["text"],
                                ]
                            )
                        )
                        traces[k] = (a, b)
                        queue[k] = (1 / (25 + len(queue)) / size, size)
                for mode in ("neutral", "speaker"):

                    def weight(k, mode=mode, intent=intent, queue=queue, traces=traces):
                        kind = (
                            "relay" if k in traces and traces[k][1] == k else "original"
                        )
                        return -queue[k][0] * (
                            4 if mode == "speaker" and intent == kind else 1
                        )

                    left = 512
                    chosen = dict(base["links"])
                    extra = []
                    for k in sorted(queue, key=weight):
                        if queue[k][1] > left:
                            continue
                        left -= queue[k][1]
                        if k in traces:
                            extra.append(k)
                        else:
                            chosen[k] = opts[k]
                    assert not set(extra) & set(chosen)
                    records.append(
                        {
                            **base,
                            "arm": mode + "_" + (intent or "both"),
                            "links": chosen,
                            "relays": extra,
                            "pairs": pairs,
                            "bytes": base["bytes"] + 512 - left,
                        }
                    )
    assert not initial
    (out / "incidents.json").write_bytes(wire(records))


def check(out):
    keys = table(NOTES / "routes-key.csv")
    groups = defaultdict(Counter)
    for r in json.loads((out / "incidents.json").read_text()):
        assert r["decision"] is None and r["bytes"] <= r["cap"] + 512
        shown = {r["source"]} | set(r["links"]) | set(r["relays"])
        for a, b in r["pairs"]:
            assert keys[b]["origin"] == a
        groups[r["stage"], r["cap"], r["arm"]].update(
            n=1,
            exposed=len(r["pairs"]),
            paired=sum(set(t) <= shown for t in r["pairs"]),
            retained_relays=len(r["relays"]),
            abstain=1,
        )
    save(
        out / "relays.csv",
        [dict(stage=t, cap=b, arm=a, **v) for (t, b, a), v in groups.items()],
    )
    grade(out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
    check(Path(sys.argv[3]))

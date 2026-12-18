"""Replay saved traversal outputs and add only source-matched hints at packing."""

import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

from measure import save
from reader import digest, load
from temporal_packets import render


def replay(prior, lab, base, hybrid):
    by_scope = defaultdict(dict)
    for item in load(lab / "bindings.json"):
        x = item["link"]
        assert x["turn"] not in by_scope[x["scope"]]
        by_scope[x["scope"]][x["turn"]] = item
    for arm in ("rules", "milestones"):
        directory = lab / arm
        directory.mkdir(exist_ok=True)
        shutil.copyfile(prior / "rules/live-hits.json", directory / "live-hits.json")
        panels = load(prior / "rules/panel.json")
        if arm == "milestones":
            for panel in panels:
                scope = panel["Scope"]
                messages = dict(load(base / "inputs" / (scope + ".json")))
                bindings = by_scope.pop(scope, {})
                for node in panel["Nodes"]:
                    if not node["metric"].startswith("date/"):
                        continue
                    turn = node["report"]
                    item = bindings.pop(turn, None)
                    if item:
                        assert digest(messages[turn]) == item["reportHash"]
                        assert node["scope"] == scope and node["value"] == item["span"]
                        if item["hint"]:
                            node["value"] += " / " + item["hint"]
                assert not bindings
            assert not by_scope
        (directory / "panel.json").write_text(json.dumps(panels))
        render(lab, hybrid, arm, base)
        if arm == "rules":
            for name in ("packets.json", "trace.csv"):
                assert (directory / name).read_bytes() == (
                    prior / arm / name
                ).read_bytes()
    before = load(lab / "rules/packets.json")
    rows = []
    for name, packet in load(lab / "milestones/packets.json").items():
        text = packet["evidence"]
        old = before[name]
        assert packet["question"] == old["question"] and len(text) <= 16000
        rows.append(
            {
                "name": name,
                "changed": int(text != old["evidence"]),
                "turns_changed": int(packet["ids"] != old["ids"]),
                "stated": text.count(" / stated date ("),
                "inferred": text.count(" / inferred "),
                "unknown": text.count('", start unknown'),
                "chars": len(text),
                "packet": digest(text),
            }
        )
    save(lab / "exposure.csv", rows)
    print(
        {
            k: sum(row[k] for row in rows)
            for k in ("changed", "turns_changed", "stated", "inferred", "unknown")
        }
    )


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))

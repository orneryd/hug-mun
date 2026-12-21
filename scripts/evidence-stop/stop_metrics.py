"""Grade sealed pages, keeping unavailable labels out of the reader."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import LIMITS
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_spans import evaluate
from inventory import addresses
from measure import save
from pack_source import dump

from report_stop import reports
from stop_pages import MODES, read
from stop_read import DEPTH, PAGE


def project(s, out):
    dest = out / "results"
    dest.mkdir()
    for path in sorted((out / "traces").glob("*.json")):
        payload = []
        for question in json.loads(path.read_text()):
            packet = {}
            for cap, trace in question.items():
                packet[cap] = {mode: read(trace, mode)[0] for mode in MODES}
            payload.append(packet)
        (dest / path.name).write_text(dump(payload))


def score(s, out):
    stops = defaultdict(Counter)
    depth = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        index, _ = addresses(ts)
        batches = json.loads((out / "traces" / (scope + ".json")).read_text())
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        for (cat, q), packet in zip(tasks, batches, strict=True):
            ids = q.get("source_chat_ids")
            status, _ = sources(ids, index)
            need = (
                {index[i][0] for i in flatten(ids)}
                if status in ("valid", "nonuser")
                else set()
            )
            for b in LIMITS:
                t = packet[str(b)]
                sets = {}
                for path in ("ordinary", "guided"):
                    opened = set(t["first"]["opened"])
                    sets[path] = []
                    for j, step in enumerate(t[path]):
                        assert len(opened) == step["n"]
                        sets[path].append(opened.copy())
                        if need:
                            depth[b, path, j].update(
                                n=1,
                                complete=int(need <= opened),
                                required=len(need),
                                found=len(need & opened),
                                bytes=step["bytes"],
                            )
                        opened.update(step.get("more", []))
                for mode in ("type", "anchored", "guided_stop"):
                    path = MODES[mode][0]
                    _, stopped, j = read(t, mode)
                    trace = t[path]
                    st = trace[j]["status"]
                    early = stopped is not None and j < DEPTH
                    actual = sets[path][j]
                    assert actual <= sets[path][-1]
                    if not need:
                        partitions = [
                            "abstention" if cat == "abstention" else "mapping"
                        ]
                    else:
                        partitions = [
                            "mapped",
                            status,
                            "typed" if st["supported"] else "untyped",
                        ]
                    for label in partitions:
                        row = stops[b, mode, label]
                        row.update(
                            n=1,
                            supported=int(st["supported"]),
                            early=int(early),
                            first=int(stopped == 0),
                            pages=j,
                            bytes=trace[j]["bytes"],
                            saved=trace[-1]["bytes"] - trace[j]["bytes"],
                            warning=int(st["flagged"]),
                            open_fields=int(bool(st["missing"])),
                            stop_with_gap=int(early and bool(st["missing"])),
                            stop_with_warning=int(early and st["flagged"]),
                            unread_candidates=int(trace[-1]["n"] > trace[j]["n"]),
                        )
                        if need:
                            row.update(
                                incomplete_stop=int(early and not need <= actual),
                                lost_same=int(
                                    not need <= actual and need <= sets[path][-1]
                                ),
                                lost_ordinary=int(
                                    not need <= actual and need <= sets["ordinary"][-1]
                                ),
                                complete=int(need <= actual),
                            )
    assert all(x["n"] == 1733 for x in depth.values())
    for row in stops.values():
        for name in ("incomplete_stop", "lost_same", "lost_ordinary", "complete"):
            row.setdefault(name, "")
    save(
        out / "stops.csv",
        [dict(cap=b, mode=m, group=g, **x) for (b, m, g), x in stops.items()],
    )
    save(
        out / "depth.csv",
        [dict(cap=b, path=p, step=j, **v) for (b, p, j), v in depth.items()],
    )


if __name__ == "__main__":
    s, native, out = map(Path, sys.argv[1:])
    project(s, out)
    evaluate(
        s,
        out,
        modes=MODES,
        allowances={k: j * PAGE for k, (_, j, _) in MODES.items()},
        may_add_starters=set(MODES) - {"protected"},
    )
    score(s, out)
    reports(native, out)

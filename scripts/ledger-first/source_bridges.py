"""Search distinctive words from original assertions, using no benchmark answers."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from action_dials import AXES, actions, select
from bridge_graph import project
from bridge_reader import PRIOR
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from repeated_pack import trial
from source_inventory import arrangement, check, vocab
from timeline_axes import keywords

ARMS = ("linked", "source", "loose", "open")


class Index:
    def __init__(self, bank, clock):
        self.bank = bank
        self.clock = clock
        self.terms, self.idf = vocab(bank)
        self.positions = {k: i for i, k in enumerate(bank)}
        self.words = {}
        self.postings = defaultdict(list)
        self.freq = defaultdict(int)
        for k, spans in bank.items():
            for w in self.terms[k]:
                self.freq[w] += 1
            for j, row in enumerate(spans):
                words = self.words[k, j] = keywords(row[2])
                for w in words:
                    self.postings[w].append((k, j))

    def score(self, addr, query):
        words = self.words[addr]
        return sum(self.idf[w] for w in sorted(words & query)) / math.sqrt(
            8 + len(words)
        )

    def proposals(self, parts, seed):
        taken = set()
        all_terms = set().union(*parts)
        for part in parts:
            candidates = [
                (k, j)
                for k in seed
                if k not in taken and len(self.terms[k] & part) >= 2
                for j in range(len(self.bank[k]))
                if len(self.words[k, j] & part) >= 2
            ]
            if not candidates:
                continue
            best = max(candidates, key=lambda a: self.score(a, part))
            taken.add(best[0])
            rare = {
                w
                for w in self.words[best] - all_terms
                if 2 <= self.freq[w] <= max(2, len(self.bank) // 10)
            }
            new = set(sorted(rare, key=lambda w: (self.freq[w], w))[:6])
            if not new:
                continue
            pool = {
                addr for w in new for addr in self.postings[w] if addr[0] != best[0]
            }

            def order(addr, part=part, new=new):
                return (-self.score(addr, part | new), self.positions[addr[0]], addr[1])

            targets = []
            used = set()
            for addr in sorted(pool, key=order):
                if addr[0] in used:
                    continue
                shared = len(self.words[addr] & part)
                fresh = len(self.words[addr] & new)
                if not shared and fresh < 2:
                    continue
                targets.append((addr, shared, fresh))
                used.add(addr[0])
                if len(targets) == 24:
                    break
            if targets:
                yield best, targets

    def traverse(self, bundles, exe, log, cut, checks):
        nodes = {}
        ids = {}
        links = []
        groups = {}

        def node(addr):
            if addr not in ids:
                i = ids[addr] = len(ids) + 1
                k, j = addr
                a, b = self.bank[k][j][:2]
                nodes[i] = {
                    "id": i,
                    "report": self.positions[k] + 1,
                    "seen": self.clock[k],
                    "lo": a,
                    "hi": b,
                }
            return ids[addr]

        output = {key: ([], [], []) for key in bundles}
        for key, (parts, seed) in bundles.items():
            for origin, targets in self.proposals(parts, seed):
                idx = len(groups) + 1
                groups[idx] = key
                a = node(origin)
                for pos, (target, old, new) in enumerate(targets):
                    links.append(
                        {
                            "a": a,
                            "b": node(target),
                            "trial": idx,
                            "pos": pos,
                            "shared": old,
                            "fresh": new,
                        }
                    )
        if not links:
            return output
        rows = project(exe, log, nodes, links, cut)
        lookup = {i: addr for addr, i in ids.items()}
        per = defaultdict(list)
        for idx, pos, a, b, old, new in rows:
            per[idx].append((a, b, old, new))
        for idx, edges in per.items():
            strict, relaxed, extra = output[groups[idx]]
            a = edges[0][0]
            origin = lookup[a]
            extra.append(self.bank[origin[0]][origin[1]][2])
            strict.append([lookup[b][0] for _, b, old, _ in edges if old])
            relaxed.append([lookup[b][0] for _, b, _, _ in edges])
            for anchor, b, old, new in edges:
                assert anchor == a
                left, right = nodes[a], nodes[b]
                checks.write(
                    json.dumps(
                        [
                            left["report"],
                            right["report"],
                            left["seen"],
                            right["seen"],
                            cut,
                            old,
                            new,
                            int(old > 0),
                        ]
                    )
                    + "\n"
                )
        return output


def allocate(bank, prior, plans, queries, baseline):
    strict, relaxed, extra = plans
    output = {"linked": baseline}
    traces = []
    for arm, queues in (("source", strict), ("loose", relaxed)):
        chosen, stream = select(prior, queues)
        traces.append((stream, chosen))

        def layout(terms, chosen=chosen):
            return arrangement(trial(bank, chosen, terms, ("value",))["value"][0])

        output[arm] = layout(queries) if chosen != prior else baseline
        if arm == "source":
            output["open"] = layout(queries + extra) if extra else baseline
    return output, traces


def build(s, notes, base, prev, axes, exe, out):
    verify(notes, prev, "seal.csv", PRIOR)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    cases = load(axes / "cases.json")
    graphs = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    folder = out / "pack"
    folder.mkdir()
    files = []
    rows = []
    with (
        (prev / "rotation.jsonl").open() as original,
        (out / "rotation.jsonl").open("w") as traces,
        (out / "checks.jsonl").open("w") as checks,
    ):
        for line in csv_rows(notes / "temporal-attention-window/results/inventory.csv"):
            scope = line["scope"]
            f = base / "graph" / (scope + ".json")
            assert sha(f) == graphs[scope]
            bank = {"u" + t: v for t, v in load(f)[1].items()}
            clock = {k: int(k[1:]) for k in bank}
            idx = Index(bank, clock)
            prior = load(prev / "pack" / (scope + ".json"))
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            bundles = {}
            inputs = {}
            for i, item in enumerate(blind, 1):
                name = f"{scope}-{i}"
                next(original)
                _, _, keys = json.loads(next(original))
                turns = ["u" + str(t) for t in keys]
                assert set(turns) == {r[0] for r in prior[name]["linked"]}
                q = item["question"]
                lines = cases.get(name, {}).get("lines", [])
                bundles[name] = (actions(q, lines), turns[:96])
                inputs[name] = turns, [q, *lines]
            hits = idx.traverse(
                bundles, exe, out / "links.log", max(clock.values()), checks
            )
            packets = {}
            for name, (turns, queries) in inputs.items():
                before = prior[name]["linked"]
                result, streams = allocate(bank, turns, hits[name], queries, before)
                record = {
                    "name": name,
                    "anchors": len(hits[name][2]),
                    "strict": sum(map(len, hits[name][0])),
                    "loose": sum(map(len, hits[name][1])),
                }
                for stream, chosen in streams:
                    traces.write(
                        json.dumps(
                            [
                                [clock[k] for k in seq]
                                for seq in (turns, stream, chosen)
                            ],
                            separators=(",", ":"),
                        )
                        + "\n"
                    )
                for arm in ARMS:
                    packet = result[arm]
                    cost, _ = check(bank, packet)
                    seen = {r[0] for r in packet}
                    assert len(seen) == len(turns) and set(turns[:96]) <= seen
                    record[arm + "_chars"] = cost
                    record[arm + "_new"] = len(seen - set(turns))
                packets[name] = result
                rows.append(record)
            dest = folder / (scope + ".json")
            dest.write_text(json.dumps(packets, separators=(",", ":")))
            files.append(dest)
            print(scope, flush=True)
        assert next(original, None) is None and len(files) == 100 and len(rows) == 2000
    save(out / "routing.csv", rows)
    files.extend(out / k for k in ("routing.csv", "checks.jsonl", "rotation.jsonl"))
    save(
        out / "seal.csv",
        [{"file": str(f.relative_to(out)), "sha256": sha(f)} for f in files],
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

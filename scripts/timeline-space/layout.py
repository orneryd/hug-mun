"""Round-robin the available slots without evicting old evidence."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from build import CONTROLS
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from pools import alternate
from reader import load

from legend import append, cost, prepare, raw, render

ARMS = ("independent", "hybrid", "unreserved", "flat", "Pair")


def headers(s, notes, base, out):
    verify(notes, base, "seal.csv", "chain-gaps")
    graphs, _ = checks(notes)
    prefix = {}
    for p in sorted((base / "pack").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", p.stem, graphs[p.stem])
        for name, pages in load(p).items():
            old = pages["prior"]
            cap, words, _compact, room, chars = prepare(bank, old)
            prefix[name] = [cap, words, room, chars]
    assert len(prefix) == 2000
    p = out / "headers.json"
    p.write_text(json.dumps(prefix, separators=(",", ":")))
    save(out / "headers-seal.csv", [{"file": p.name, "sha256": sha(p)}])


def queue(route, method):
    direct = list(map(tuple, route["rows"]))
    if method == "independent":
        order = direct
    else:
        guided = [
            tuple(route["paths"][i][1])
            for i in route["flat" if method == "flat" else "joint"]
        ]
        order = alternate(guided, direct)
    assert len(order) == len(direct) == len({k for k, j in order})
    if method == "unreserved":
        return order
    groups = defaultdict(list)
    for k, j in order:
        groups[route["slots"][k]].append((k, j))
    return alternate(*groups.values())


def run(s, notes, base, out):
    verify(notes, base, "seal.csv", "chain-gaps")
    for f in ("headers", "offers"):
        verify(notes, out, f + "-seal.csv", "timeline-space")
    graphs, _ = checks(notes)
    offers = load(out / "offers.json")
    limits = load(out / "headers.json")
    (out / "pack").mkdir()
    stats = []
    files = []
    for p in sorted((base / "pack").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", p.stem, graphs[p.stem])
        packets = {}
        for name, pages in load(p).items():
            old = pages["prior"]
            packets[name] = {k: pages[k] for k in CONTROLS}
            cap, words, room, chars = limits.pop(name)
            source = raw(bank, old)
            assert len(source) == chars and cost(source) == cap
            from repeat import encode

            compact = render(encode(bank, old["rows"], set())[0], words)
            assert cap - cost(compact) == room
            prep = (cap, words, compact, room, chars)
            candidates = offers.pop(name)
            row = {"name": name, "ceiling": cap, "old_chars": chars, "spare": room}
            chosen = {}
            for channel, route in candidates.items():
                row.update(
                    {
                        channel + "_links": len(route["paths"]),
                        channel + "_guided": int(bool(route["joint"])),
                        channel + "_different": int(route["joint"] != route["flat"]),
                        **{
                            channel + "_" + role: sum(
                                p[2] == role for p in route["paths"]
                            )
                            for role in ("new", "topic", "nearby")
                        },
                    }
                )
            memo = {}
            for m in ARMS:
                route = candidates["hybrid" if m == "hybrid" else "blend"]
                order = tuple(queue(route, m))
                if order not in memo:
                    memo[order] = append(bank, old, prep, order)
                page, details = memo[order]
                packets[name][m] = page
                added = {tuple(r[:2]) for r in page["rows"]} - {
                    tuple(r[:2]) for r in old["rows"]
                }
                assert (
                    details["chars"] <= 32000
                    and details["tokens"] <= cap
                    and len(added) == details["added"]
                )
                chosen[m] = added
                reached = (
                    {
                        tuple(route["paths"][i][1])
                        for i in route["flat" if m == "flat" else "joint"]
                    }
                    if m != "independent"
                    else set()
                )
                row.update({m + "_" + k: v for k, v in details.items()})
                row[m + "_linked"] = len(reached & added)
                row[m + "_bins"] = len({route["slots"][k] for k, j in added})
            for m in ARMS[:-1]:
                row["vs_" + m] = int(chosen[m] != chosen["Pair"])
            stats.append(row)
        file = out / "pack" / p.name
        file.write_text(json.dumps(packets, separators=(",", ":")))
        files.append(file)
        print(p.stem, flush=True)
    assert not limits and not offers and len(files) == 100 and len(stats) == 2000
    save(out / "paths.csv", stats)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    {"headers": headers, "pack": run}[sys.argv[1]](*map(Path, sys.argv[2:]))

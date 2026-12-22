"""Exploratory union of sealed selections. No changes to earlier choices."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from examples import NOTES
from fiction import police
from inventory import addresses
from measure import save
from read_events import load
from read_review import snapshot
from reports import table


def run(s, prior, out):
    stats = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        _, docs, _, _, _, fees = snapshot(s, scope, ts)
        ix, _ = addresses(ts)
        traces = load(out / "reads" / (scope + ".json"))
        with np.load(prior / "trial/order" / (scope + ".npz")) as z:
            assert z["ids"].tolist() == list(docs)
            times = z["dynamic"]
        qs = (q for cat in ast.literal_eval(meta).values() for q in cat)
        for q, r, at in zip(qs, traces, times, strict=True):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            need = {ix[k][0] for k in flatten(raw)}
            old = {k for k, v in zip(docs, at, strict=True) if v}
            a = old | set(r["added"]["activity"])
            n = old | set(r["added"]["near"])
            left = need - old
            for arm, shown in (
                ("activity", a),
                ("near", n),
                ("union", a | n),
                ("intersection", a & n),
            ):
                stats[arm].update(
                    n=1,
                    complete=need <= shown,
                    hits=len(need & shown),
                    messages=len(shown),
                    bytes=sum(fees[k] for k in shown),
                    entire=shown == docs.keys(),
                    rescued=bool(left) and need <= shown,
                    rescued_entire=bool(left)
                    and need <= shown
                    and shown == docs.keys(),
                    out_of_scope=len(left),
                    out_of_scope_hits=len(shown & left),
                    excluded=len(docs) - len(shown),
                )
    save(out / "union.csv", [{"arm": k, **v} for k, v in stats.items()])
    labels = table(NOTES / "routes-key.csv")
    groups = defaultdict(dict)
    for r in load(out / "incidents.json"):
        groups[r["stage"], r["source"]][r["arm"]] = r
    peer = defaultdict(Counter)
    for (stage, src), rows in groups.items():
        need = {
            k
            for k in police.delivered(rows["all"])
            if k != src
            and labels[k]["entity"] == labels[src]["entity"]
            and labels[k]["origin"] == k
        }
        for arm, keys in [
            ("broad", ["broad"]),
            ("activity", ["activity"]),
            ("near", ["near"]),
            ("union", ["activity", "near"]),
        ]:
            shown = set().union(*(police.delivered(rows[k]) for k in keys))
            early = set().union(*(rows[k]["early"] for k in keys))
            peer[stage, arm].update(
                n=1,
                required=len(need),
                hits=len(shown & need),
                other=sum(labels[k]["entity"] != labels[src]["entity"] for k in shown),
                size=len(shown),
                early=bool(early),
                early_full=bool(early) and need <= early,
                early_missing=len(need - early) if early else 0,
            )
    save(
        out / "peer_union.csv",
        [{"stage": s, "arm": a, **v} for (s, a), v in sorted(peer.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

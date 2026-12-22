"""Verify original text, role, address, and review edges after selection."""

import ast
import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from dual_pack import flatten, sources

from handoff import addresses, chats, load, resolve


def run(s, out, y):
    counts = Counter()
    root = out / "handoff"
    for name, ts, meta in chats(s, True):
        index, docs = addresses(ts)
        table = load(root / (name + ".json"))
        directory = table["records"]
        positions = {k: i for i, k in enumerate(directory)}
        assert list(directory) == list(docs)
        qs = [q for group in ast.literal_eval(meta).values() for q in group]
        newer = load(s / "event-spans-v1/corrected" / name / "rubrics.json")
        corrected = [q for group in newer.values() for q in group]
        with (
            np.load(out / "orders" / (name + ".npz")) as orders,
            (root / (name + ".rows")).open("rb") as f,
        ):
            for i, (q, b, request) in enumerate(
                zip(qs, corrected, load(root / (name + ".requests")), strict=True)
            ):
                assert request["question"] == q["question"] == b["question"]
                raw = q.get("source_chat_ids")
                assert raw == b.get("source_chat_ids")
                if sources(raw, index)[0] not in ("valid", "nonuser"):
                    counts["unmapped"] += 1
                    continue
                want = {index[j][0] for j in flatten(raw)}
                chosen = set(orders[f"{i}_int8"].tolist())
                assert {positions[k] for k in want} <= chosen
                counts.update(lists=1, all_history=int(len(chosen) == len(directory)))
                for k in want:
                    r = resolve(f, directory, k)
                    assert (r["original"], r["speaker"], r["recorded"]) == (
                        docs[k]["content"],
                        docs[k]["role"],
                        docs[k]["time_anchor"],
                    )
                    for other in r["review_with"]:
                        assert k in resolve(f, directory, other)["review_with"]
                    counts.update(
                        retrieved=1,
                        action_frames=bool(r["proposed_actions"]),
                        grammar_review=bool(r["checked_units"]),
                        review_links=bool(r["review_with"]),
                        with_cues=bool(r["review_reasons"]),
                    )
    print(counts)
    assert counts["lists"] == 1733 and counts["retrieved"] == 9894
    labels = {
        r["id"]: r
        for r in csv.DictReader(
            (
                Path(__file__).resolve().parents[2]
                / "notes/ai-generated/temporal-agreement/routes-key.csv"
            ).open()
        )
    }
    stats = Counter()
    for trial in load(y / "trial/incidents.json"):
        if trial["arm"] != "all":
            continue
        stage, key = trial["stage"], trial["source"]
        available = {key, *trial["links"], *trial["relays"]}
        rows = load(root / f"fiction-{stage}-{key}.json")["records"]
        need = {
            k
            for k in available
            if k != key
            and labels[k]["entity"] == labels[key]["entity"]
            and labels[k]["origin"] == k
        }
        assert need <= rows.keys() <= available
        assert all(r["identity"] == "unresolved" for r in rows.values())
        stats.update(
            views=1,
            peers=len(need),
            other=sum(labels[k]["entity"] != labels[key]["entity"] for k in rows),
        )
    print(stats)
    assert (stats["views"], stats["peers"]) == (54, 245)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

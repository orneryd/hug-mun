"""Post-seal checks. Do not count assistant claims toward user testimony."""

import ast
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from dual_pack import flatten, sources
from guided_events import PRIOR, STUDY
from guided_replies import ARMS
from identity_slots_dates import verify
from inventory_score import measure_packets
from measure import documents, files, save, unpack
from prewrite_score import unpack as decode
from reader import load
from repeated_content import Content
from role_match_score import rotated_references


def user_only(bank, selection):
    return decode(bank, selection[0])


def coverage(s, out, *, audit=None, methods=ARMS):
    src = s / "beam-full-2026-12-17/sources"
    costs = {(r["name"], r["method"]): r for r in csv_rows(out / "routing.csv")}
    rows = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            turns = list(unpack(raw["chat"]))
            docs = documents(turns)
            index = defaultdict(list)
            for i, t in enumerate(turns, 1):
                assert t["role"] in ("user", "assistant")
                index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(i))
            tasks = [
                (cat, q)
                for cat, qs in ast.literal_eval(raw["probing_questions"]).items()
                for q in qs
            ]
            cases = load(out / "pack" / (scope + ".json"))
            for i, (cat, q) in enumerate(tasks, 1):
                name = f"{scope}-{i}"
                data = q.get("source_chat_ids")
                status, refs = sources(data, index)
                if status == "nonuser":
                    refs = {index[k][0] for k in flatten(data)}
                    assert any(k.startswith("a") for k in refs)
                selection = cases.pop(name)
                assert set(selection) == set(methods)
                for method, (addresses, extra) in selection.items():
                    visible = {r[0] for r in addresses}
                    assistant = set()
                    cost = 0
                    for key, a, start, stop in extra:
                        seq, _, _, text = docs[key]
                        assert (
                            key in visible and a == f"a{seq + 1}" and a not in assistant
                        )
                        assert (
                            0 <= start < stop <= len(text) and 25 <= stop - start <= 420
                        )
                        cost += len(
                            f"[assistant {a} replying to {key}] {text[start:stop]}\n"
                        )
                        assistant.add(a)
                    bill = costs.pop((name, method))
                    user_cost = sum(
                        b - a + (3 if j < 36 else 4 if j < 1296 else 5)
                        for j, (_, _, a, b) in enumerate(addresses)
                    )
                    assert (
                        cost <= 8000 and cost + user_cost == int(bill["chars"]) <= 32000
                    )
                    assert len(assistant) == int(bill["replies"])
                    if not refs:
                        continue
                    if audit is not None and status == "nonuser":
                        audit(
                            name, cat, docs, refs, visible, assistant, method, q, extra
                        )
                    combined = visible | assistant
                    rows.append(
                        {
                            "name": name,
                            "method": method,
                            "category": cat,
                            "source": status,
                            "needed": len(refs),
                            "hits": len(refs & combined),
                            "complete": int(refs <= combined),
                        }
                    )
            assert not cases
    assert not costs and len(rows) == 1733 * len(methods)
    if audit is not None:
        return rows
    save(out / "role-cases.csv", rows)
    summary = []
    for category in ["combined", *sorted({r["category"] for r in rows})]:
        for method in methods:
            for label in ("valid", "nonuser", "both"):
                group = [
                    r
                    for r in rows
                    if (category == "combined" or r["category"] == category)
                    and r["method"] == method
                    and (label == "both" or r["source"] == label)
                ]
                if group:
                    summary.append(
                        {
                            "category": category,
                            "method": method,
                            "source": label,
                            "n": len(group),
                            **{
                                k: sum(r[k] for r in group)
                                for k in ("complete", "hits", "needed")
                            },
                        }
                    )
    save(out / "roles.csv", summary)


def run(s, notes, base, packets, out):
    verify(notes, out, "seal.csv", STUDY + "/replies")

    def prior(file):
        return {
            r["name"]: r
            for r in csv_rows(notes / PRIOR / "extra" / file)
            if r["method"] == "continue"
        }

    measure_packets(
        s,
        base,
        packets,
        out,
        Content(s, base, packets),
        rotated_references(s),
        ARMS,
        prior("ordering.csv"),
        prior("evidence.csv"),
        "continue",
        ARMS,
        (("joint", "paired"),),
        unpack_page=user_only,
    )
    coverage(s, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

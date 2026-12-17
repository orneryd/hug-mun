"""Audit the fixed packer without changing the reader or any retrieval decisions."""

import ast
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq
from clauses import LEGEND, LIMIT, NOTES, attach, csv_rows, encode, source
from measure import diagnostic, files, ids, numeric, save, unpack
from reader import digest, load, pack


def verify(rows, quotes, body, indices):
    assert body.startswith(LEGEND) and len(body) <= LIMIT
    # Lines use JSON escaping for newlines, including inside multiline clauses.
    unpacked = [json.loads(s) for s in body[len(LEGEND) :].split("\n") if s]
    assert len(unpacked) == len(rows)
    assert indices == [j for j, row in enumerate(unpacked) if len(row) == 8]
    for i, (record, before, quote) in enumerate(
        zip(unpacked, rows, quotes, strict=True)
    ):
        assert record == before + ([quote] if i in indices else [])
    return unpacked


def value_flags(q, turns, rows, quoted, unrestricted):
    names = ids(q["source_chat_ids"]["updated_info"])
    cited = {
        i: t["content"]
        for i, t in enumerate(turns, 1)
        if t["role"] == "user" and str(t["id"]) in names
    }
    assert len(cited) == len(names)
    required = (numeric(q["answer"]) - numeric(q["question"])) & numeric(
        "\n".join(cited.values())
    )

    def present(records):
        available = numeric(
            "\n".join(" ".join(r[2:]) for r in records if r[0] in cited)
        )
        return int(required <= available) if required else ""

    return {
        "required": len(required),
        "fields": present(rows),
        "clauses": present(quoted),
        "all_clauses": present(unrestricted),
        "turns": present(
            [[k, 0, v] for k, v in cited.items() if any(r[0] == k for r in rows)]
        ),
    }


def neighbors(index):
    links = {}
    previous = {}
    for turn, start in sorted(index):
        key = (turn, start)
        links[key] = []
        if turn in previous:
            prev = previous[turn]
            links[prev].append(key)
            links[key].append(prev)
        previous[turn] = key
    return links


def adjacent(body, rows, chosen, links, index, msgs, limit=LIMIT):
    legend = "\nNeighboring clauses [report turn, character offset, exact user clause]"
    used = {tuple(rows[i][:2]) for i in chosen}
    extras = []
    size = len(body) + len(legend)
    for row in rows:
        for pos in links[tuple(row[:2])]:
            if pos in used:
                continue
            used.add(pos)
            turn, start = pos
            assert turn == row[0]
            quote = msgs[turn][start : index[pos]["stop"]]
            cost = 1 + len(encode([turn, start, quote]))
            if size + cost <= limit:
                extras.append([turn, start, quote])
                size += cost
    if extras:
        body += legend + "".join("\n" + encode(item) for item in extras)
        assert size == len(body)
    assert len(body) <= limit
    return body, extras


def check(root, base, dest, out):
    src = base / "sources"
    expected = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(NOTES / "ledger-first" / "coverage.csv")
        if r["arm"] == "96"
    }
    values = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(NOTES / "ledger-first" / "numbers.csv")
    }
    meta = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    mock = {
        r["name"]: r
        for r in load(dest / "blind.json")
        if r["name"].endswith("-clauses")
    }
    report = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            key = f"{split}-{int(row['conversation_id']):02}"
            msgs, index, results = source(root, key, meta.pop(key))
            links = neighbors(index)
            turns = list(unpack(row["chat"]))
            assert msgs == {
                n: t["content"] for n, t in enumerate(turns, 1) if t["role"] == "user"
            }
            labels = [
                (cat, q)
                for cat, items in ast.literal_eval(row["probing_questions"]).items()
                for q in items
            ]
            texts = load(root / "questions" / (key + ".json"))
            for i, (text, arm, (cat, q)) in enumerate(
                zip(texts, results, labels, strict=True)
            ):
                assert text == q["question"]
                if cat not in ("event_ordering", "knowledge_update"):
                    continue
                ref = expected.pop((key, i))
                rows = arm["96"]
                assert digest(pack(rows)) == ref["evidence_sha"] and len(rows) == int(
                    ref["rows"]
                )
                quotes = [msgs[r[0]][r[1] : index[(r[0], r[1])]["stop"]] for r in rows]
                body, chosen = attach(rows, quotes, text)
                records = verify(rows, quotes, body, chosen)
                extended, extra = adjacent(body, rows, chosen, links, index, msgs)
                name = f"{key}-{i:02}-clauses"
                if name in mock:
                    item = mock.pop(name)
                    assert (
                        item["evidence"] == body
                        and item["question"] == text
                        and item["selected"] == chosen
                        and item["clauses_sha"] == digest(quotes)
                    )
                status, n, low, high = diagnostic(
                    cat, q, turns, {f"u{r[0]}" for r in rows}
                )
                assert [status, str(n), str(low), str(high)] == [
                    ref[k] for k in ("status", "groups", "low", "high")
                ]
                quoted = diagnostic(cat, q, turns, {f"u{rows[j][0]}" for j in chosen})
                assert quoted[2] <= low
                flags = dict.fromkeys(
                    ("required", "fields", "clauses", "all_clauses", "turns"), ""
                )
                extra_value = ""
                if cat == "knowledge_update" and status == "valid":
                    flags = value_flags(
                        q,
                        turns,
                        rows,
                        records,
                        [r + [s] for r, s in zip(rows, quotes, strict=True)],
                    )
                    extra_value = value_flags(q, turns, rows, records + extra, [])[
                        "clauses"
                    ]
                    old = values.pop((key, i))
                    for k in ("required", "fields", "turns"):
                        assert str(flags[k]) == old[k]
                report.append(
                    dict(
                        key=key,
                        index=i,
                        task=cat,
                        status=status,
                        rows=len(rows),
                        quoted=len(chosen),
                        chars=len(body),
                        groups=n,
                        hit=low,
                        quote_hit=quoted[2],
                        **flags,
                        evidence_sha=digest(body),
                        neighbors=len(extra),
                        extended_chars=len(extended),
                        extended_value=extra_value,
                        extended_sha=digest(extended),
                    )
                )
    assert not mock and not meta and not expected and not values and len(report) == 400
    save(out / "support.csv", report)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))

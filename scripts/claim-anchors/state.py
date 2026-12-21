"""Optional, per-exchange search representations. None of these update claims."""

import json
import sys
from pathlib import Path

import numpy as np
from span_read import inputs
from window_pack import matrix

from refill import fill
from reply_score import tables


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def recurrent(rows, adaptive):
    h = np.zeros(rows.shape[1], dtype=np.float32)
    states = np.empty_like(rows)
    for j, x in enumerate(rows):
        retain = 0.5
        if adaptive:
            similarity = (x @ h) / max(float(np.linalg.norm(h)), 1e-12)
            retain = 0.5 * min(max(float(similarity), 0), 1)
        h = retain * h + (1 - retain) * x
        states[j] = h
    return unit(states)


def compact(rows, ternary):
    scale = (
        np.mean(np.abs(rows), axis=1, keepdims=True)
        if ternary
        else np.max(np.abs(rows), axis=1, keepdims=True) / 127
    )
    limit = 1 if ternary else 127
    codes = np.clip(np.rint(rows / np.maximum(scale, 1e-12)), -limit, limit).astype(
        np.int8
    )
    if ternary:
        assert rows.shape[1] % 4 == 0
        digits = (codes + 1).astype(np.uint8)
        packed = (
            digits[:, ::4]
            | (digits[:, 1::4] << 2)
            | (digits[:, 2::4] << 4)
            | (digits[:, 3::4] << 6)
        )
        unpacked = np.empty_like(codes)
        for i in range(4):
            unpacked[:, i::4] = ((packed >> (i * 2)) & 3).astype(np.int8) - 1
        assert packed.nbytes * 16 == rows.nbytes and np.array_equal(unpacked, codes)
        codes = unpacked
    else:
        assert codes.nbytes * 4 == rows.nbytes
    # Uniform positive scale cancels in cosine similarity.
    return unit(codes.astype(np.float32))


def run(s, notes, out):
    ranks = tables(out, "refill.jsonl")
    linked = tables(out, "exchanges.jsonl")
    count = 0
    with (out / "state.jsonl").open("x") as dst:
        for scope, docs, _, sim in inputs(s, notes):
            with np.load(matrix(s, scope)) as archive:
                vectors = archive["a"]
            x = vectors[:-20]
            assert x.shape == (len(docs), 1024) and x.dtype == np.float32
            assert np.allclose(np.linalg.norm(x, axis=1), 1, atol=1e-5)
            # No question, time label, retrieval rank or citation enters these functions.
            index = {
                "Fixed": recurrent(x, False),
                "Gate": recurrent(x, True),
                "Int8": compact(x, False),
                "Ternary": compact(x, True),
            }
            index["Gate8"] = compact(index["Gate"], False)
            count += len(x)
            keys = list(docs)
            order = {
                name: np.argsort(-(vectors[-20:] @ keys2.T), axis=1, kind="stable")
                for name, keys2 in index.items()
            }
            result = []
            for i, (row, dual) in enumerate(
                zip(ranks.pop(scope), linked.pop(scope), strict=True)
            ):
                n = len(row["Dense"])
                chosen = {"Raw": row["Dense"]}
                raw = [keys[j] for j in np.argsort(-sim[i], kind="stable")]
                assert fill(row["Wide"], n, raw) == chosen["Raw"]
                for name, rank in order.items():
                    chosen[name] = fill(row["Wide"], n, [keys[j] for j in rank[i, :n]])
                    assert len(chosen[name]) == n
                m = min(n + 24, len(keys))
                chosen["RawPlus"] = fill(chosen["Raw"], m, raw)
                for method in ["Gate", "Gate8"]:
                    chosen[method + "Plus"] = fill(
                        chosen["Raw"], m, [keys[j] for j in order[method][i, :m]]
                    )
                    assert chosen[method + "Plus"][:n] == chosen["Raw"]
                chosen["Reverse"] = dual["back"]
                chosen["MoreDense"] = fill(dual["union"], len(dual["back"]), raw)
                assert len(chosen["MoreDense"]) == len(dual["back"])
                result.append(chosen)
            print(json.dumps({"scope": scope, "answers": result}), file=dst)
    assert count == 163559 and not ranks and not linked


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

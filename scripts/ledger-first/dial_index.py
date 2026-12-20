"""Trigger an embedded Heimdall fit from storage notifications on source-only writes."""

import json

import numpy as np

CREATE = """UNWIND $rows AS r
CREATE (m:IndexAction {ordinal:r.ordinal,frame:r.frame})
 -[:INDEX_SUPPORT]->(:IndexSource {ordinal:r.ordinal}) RETURN count(m)"""


def ingest(db, sources, models, export):
    records = sorted(
        (k, x) for (kind, k), (x, _) in sources.items() if kind == "source"
    )
    assert db.send({"begin_attention": True}).get("rows") is None
    for i in range(0, len(records), 16):
        rows = [
            {"ordinal": j, "frame": x.ravel().tolist()}
            for j, (_, x) in enumerate(records[i : i + 16], i)
        ]
        assert db.run(CREATE, {"rows": rows}) == [[len(rows)]]

    # Same random schedule as the Python control. All vectors used for
    # similarities and gradients come from write callbacks inside the plugin.
    bank = [x for _, x in records if x.any()]
    rng = np.random.default_rng(20261221)
    draws = []
    for i, x in enumerate(bank):
        fields = np.flatnonzero(x.any(axis=1))
        if len(fields) < 2:
            continue
        mask = int(rng.choice(fields))
        ids = rng.choice(len(bank) - 1, size=8, replace=False)
        draws.append([mask, *(ids + (ids >= i)).tolist()])
    plan = {"count": len(records), "initial": models[0], "draws": draws}
    result = db.send({"fit_attention": plan})
    assert "error" not in result, result.get("error")
    [(nodes, edges, active, masked, weights)] = result["rows"]
    assert (nodes, edges, active, masked) == (
        2 * len(records),
        len(records),
        len(bank),
        len(draws),
    )
    assert weights == models[1], np.subtract(weights, models[1])
    export.write_text(json.dumps(weights) + "\n")
    return {
        "nodes": nodes,
        "edges": edges,
        "active": active,
        "masked": masked,
        "matching_weights": len(weights),
    }

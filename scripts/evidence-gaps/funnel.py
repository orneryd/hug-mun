"""Post-seal oracle audit. Labels never enter the candidate function."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from identity_slots_dates import verify
from measure import save
from packet import bank_for, checks
from reader import load
from role_match_score import records
from span_read import inputs
from timeline_axes import keywords

from acquire import GENERIC, build_index, candidates, frame


def run(s, notes, base, out):
    verify(notes, out, "seal.csv", "evidence-gaps")
    eligible = {
        n: (cat, refs)
        for n, cat, width, status, refs, *_ in records(
            s, s / "event-spans-v1", s / "selective-open-v1/trial"
        )
        if width == 192 and status == "valid"
    }
    assert len(eligible) == 1444
    graphs, _ = checks(notes)
    table = defaultdict(Counter)
    for scope, docs, qs, sims in inputs(s, notes):
        fn = scope + ".json"
        pack = load(out / "pack" / fn)
        idx = None
        for n, (item, sim) in enumerate(zip(qs, sims, strict=True)):
            name = f"{scope}-{n + 1}"
            if name not in eligible:
                continue
            cat, refs = eligible.pop(name)
            pages = pack[name]
            old = pages["prior"]
            kept = {r[0] for r in old["rows"]}
            missing = refs - kept
            if not missing:
                continue
            if idx is None:
                bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
                obs = load(base / "observations" / fn)
                idx = build_index(bank, load(base / "actions" / fn))
            want = keywords(item["question"]) - GENERIC
            state = frame(idx, obs, old, want)
            trace = {}
            independent, edges = candidates(
                idx,
                obs,
                want,
                np.round(sim.astype(float), 6),
                state[4],
                state[5],
                trace,
            )
            trace["independent24"] = {a[0] for a in independent}
            trace["linked24"] = {p[1][0] for _, p, _ in edges}
            for method in ("independent", "proposal", "flat", "Pair"):
                added = {r[0] for r in pages[method]["rows"]} - kept
                assert (
                    added
                    <= trace["independent24" if method == "independent" else "linked24"]
                )
                if method in ("independent", "proposal"):
                    ordered = (
                        independent
                        if method == "independent"
                        else [p[1] for _, p, _ in edges]
                    )
                    assert added == {a[0] for a in ordered[: len(added)]}
                trace[method] = added
            length = sum(len(docs[k][2]) + 1 for k in refs)
            for group in ("all", cat, scope.split("-")[0]):
                for field, found in trace.items():
                    table[group, field].update(
                        questions=1,
                        missing=len(missing),
                        found=len(found & missing),
                        sets=int(missing <= found),
                        over12=int(len(missing) > 12),
                        raw_over_budget=int(length > 32000),
                    )
    assert not eligible
    save(
        out / "funnel.csv",
        [dict(group=g, stage=k, **v) for (g, k), v in sorted(table.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

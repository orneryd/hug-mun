"""Post-seal accounting. The optional private review cannot enter retrieval."""

import sys
from pathlib import Path

import numpy as np
from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from measure import save
from offer import pack, select
from prewrite import encode
from reader import load
from role_match_score import records
from source_inventory import vocab
from timeline_axes import keywords
from window_pack import matrix

from activity import annotate, candidates, family, protect
from grade_measures import observed, occurrences, tokens
from measured_spans import topics


def run(s, notes, prior, out):
    with graph(out / "anchor") as execute:
        diagnose(s, notes, prior, out, execute)


def diagnose(s, notes, prior, out, execute):
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, out, "seal.csv", "measure-paths")
    verify(notes, out / "combo", "seal.csv", "measure-paths/combo")
    verify(notes, prior, "input-seal.csv", "assertion-links")
    checked = {
        r["name"]: r
        for r in csv_rows(out / "bound-detail.csv")
        if r["version"] == "original" and r["method"] == "Pair"
    }
    logs = {r["name"]: r for r in csv_rows(out / "paths.csv")}
    summary = []
    base = s / "event-spans-v1"
    last = None
    for name, _, width, _, refs, bank, _, _, ref in records(
        s, base, s / "selective-open-v1/trial"
    ):
        if width != 192 or name not in checked:
            continue
        scope, n = name.rsplit("-", 1)
        if scope != last:
            path = scope + ".json"
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            obs = load(out / "observations" / path)
            links = load(prior / "links" / path)
            before = load(out / "pack" / path)
            combo = load(out / "combo/pack" / path)
            assert list(bank) == list(links) == list(obs)
            index = {k: i for i, k in enumerate(bank)}
            _, idf = vocab(bank)
            with np.load(matrix(s, scope)) as data:
                matrix_rows = data["a"]
                sims = matrix_rows[-20:] @ matrix_rows[:-20].T
            last = scope
        page = before[name]
        q = blind[int(n) - 1]["question"]
        evidence = list(occurrences(bank, obs, refs))
        target = (tokens(ref) - tokens([q])) & {d[0] for d in evidence}
        old = page["linked"]
        _, view = encode(bank, old)
        priority = {k: round(float(sims[int(n) - 1, index[k]]), 6) for k in view}
        options = candidates(bank, links, obs, old, q, idf, priority)
        assert len(options) == int(logs[name]["offers"])
        sources = {k for k in view if k in refs}

        def hits(rows, evidence=evidence, bank=bank, q=q, target=target):
            return observed(evidence, encode(bank, rows)[1], topics(q))[0] & target

        shown = hits(old)
        joint = hits(page["Pair"])
        previous = hits(page["source"])
        flat = hits(page["Flat"])
        combined = hits(combo[name]["Pair"])
        truth = checked.pop(name)
        assert (len(target), len(joint)) == (int(truth["targets"]), int(truth["found"]))
        offered = {
            (unit, value)
            for k, c in options.items()
            if k in sources
            for j in c[:2]
            for _, _, unit, value, _ in obs[k][j]
        }
        assert (
            joint - shown <= offered and flat - shown <= offered and joint <= combined
        )
        winners = set()
        if (target & offered) - joint:
            chosen, stats = select(
                execute,
                bank,
                options,
                q,
                matrix_rows[len(index) + int(n) - 1].tolist(),
                lambda k, matrix_rows=matrix_rows, index=index: matrix_rows[
                    index[k]
                ].tolist(),
                evidence=lambda k, j, bank=bank, obs=obs: annotate(bank, obs, k, j),
            )
            again, used = pack(
                bank,
                old,
                chosen["Pair"],
                keywords(q),
                idf,
                priority,
                conserve=True,
                retain=protect(obs, old),
            )
            assert (
                again == page["Pair"]
                and len(used) == int(logs[name]["Pair_used"])
                and stats["Pair"] == int(logs[name]["Pair"])
            )
            winners = {
                (unit, value)
                for k, a, b in chosen["Pair"]
                if k in sources
                for j in (a, b)
                for _, _, unit, value, _ in obs[k][j]
            }
        for key in sorted(target):
            relevant = [r for r in evidence if r[0] == key]
            if key in shown:
                stage = "visible"
            elif not any(k in sources for _, k, *_ in relevant):
                stage = "report_absent"
            elif key in offered:
                stage = (
                    "recovered"
                    if key in joint
                    else ("budget" if key in winners else "ranking_or_no_path")
                )
            elif any(
                x < b and a < y
                for _, k, a, b, *_ in relevant
                for x, y, _ in view.get(k, ())
            ):
                stage = "clipped"
            else:
                stage = "not_offered"
            if (key in joint) != (key in previous):
                print(name, "gain" if key in joint else "loss", q[:105], flush=True)
                for _, k, a, b, *_ in relevant[:2]:
                    print(
                        next(r[2][:188] for r in bank[k] if r[0] <= a < b <= r[1]),
                        flush=True,
                    )
            summary.append(
                {
                    "stage": stage,
                    "kind": family(key[0]),
                    "joint": int(key in joint),
                    "flat": int(key in flat),
                    "combined": int(key in combined),
                }
            )
    assert not checked
    grouped = []
    for stage in sorted({r["stage"] for r in summary}):
        cases = [r for r in summary if r["stage"] == stage]
        grouped.append(
            {
                "stage": stage,
                "targets": len(cases),
                **{m: sum(r[m] for r in cases) for m in ("joint", "flat", "combined")},
            }
        )
    save(out / "residuals.csv", grouped)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

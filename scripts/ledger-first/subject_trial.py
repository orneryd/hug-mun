"""Materialize candidate links, probe actor retrieval, then unblind source labels."""

import json
import re
import sys
from collections import Counter
from itertools import chain
from pathlib import Path

from clauses import LIMIT, csv_rows
from client import DB
from endpoint_refs import fragments
from independent_trial import MARK, TAIL
from measure import save, sha
from reader import digest, load
from resolve_audit import labels
from subject_index import ARMS, Index, alias
from subject_infer import controls, corpus

# Questions about the target action, without the answer identity.
VERBS = (
    "pay",
    "pay",
    "pay",
    "pay",
    "pay",
    "pay",
    "sign",
    "sign",
    "open",
    "sign",
    "open",
    "pay",
    "pay",
    "open",
    "arrive",
    "pick",
)


def index_cases(idx, source, decisions):
    seen = set()
    for scope, _, items in source:
        for info in items:
            key = scope, info["source"]
            assert key not in seen
            seen.add(key)
            idx.ingest(scope, info, decisions[key])
    assert seen == decisions.keys()


def rerank(ranked, rows):
    return list(dict.fromkeys([r[0] for r in rows] + ranked))[:24]


def pack(packet, raw, by_side, added):
    if not added:
        return packet
    text = packet["evidence"]
    marks = list(MARK.finditer(text))
    intro = text[: marks[0].start()]
    chunks = {
        int(m[1]): text[
            m.start() : marks[j + 1].start() if j + 1 < len(marks) else None
        ]
        for j, m in enumerate(marks)
    }
    priority = list(
        dict.fromkeys(t for pair in zip(*by_side, strict=False) for t in pair)
    )
    for t in added:
        if t not in chunks:
            chunks[t] = f"[Turn {t}] " + TAIL.sub("", raw[t]).strip()[:1000] + "\n"
    for t in sorted(
        chunks.keys() - added,
        key=lambda t: priority.index(t) if t in priority else 100,
        reverse=True,
    ):
        if len(intro) + sum(map(len, chunks.values())) <= LIMIT:
            break
        chunks.pop(t)
    result = intro + "".join(chunks[k] for k in sorted(chunks))
    assert len(result) <= LIMIT
    return packet | {"evidence": result, "ids": sorted(chunks)}


def panel(idx, prev, lab, f):
    frozen = {
        r["path"]: r["sha256"]
        for r in csv_rows(
            Path(__file__).resolve().parents[2]
            / "notes/ai-generated/temporal-independent/hashes.csv"
        )
    }
    for rel in ("ranks.json", "split/packets.json"):
        assert sha(prev / rel) == frozen[rel]
    ranks = load(prev / "ranks.json")
    packets = load(prev / "split/packets.json")
    results = []
    for name, packet in sorted(packets.items()):
        scope = name.rsplit("-", 1)[0]
        refs = fragments(packet["question"])
        assert len(packet["evidence"]) <= LIMIT
        for arm in ARMS:
            by_side = []
            added = set()
            sides = []
            for j, k in enumerate("AB"):
                old = ranks[name + k]["rrf"] if refs else []
                uid, verb = idx.compile(scope, refs[j]) if refs else ("", "")
                hits = idx.find(scope, arm, uid, verb)
                new = rerank(old, hits)
                assert len(old) <= 24 and len(new) <= 24
                by_side.append(new)
                added.update(r[0] for r in hits if r[0] in new)
                sides.append(
                    {
                        "side": k,
                        "bound": int(bool(uid)),
                        "hits": len(hits),
                        "changed": int(new != old),
                        "ranks": new,
                    }
                )
            raw = dict(load(f / "inputs" / (scope + ".json"))) if added else {}
            updated = pack(packet, raw, by_side, added)
            results.append(
                {
                    "name": name,
                    "arm": arm,
                    "packet": digest(updated["evidence"]),
                    "same": updated == packet,
                    "chars": len(updated["evidence"]),
                    "sides": sides,
                }
            )
    assert len(results) == 600
    return results


def probes(idx):
    rows = []
    for rec in idx.trace:
        if rec["scope"].startswith("c"):
            continue
        r = rec["reading"]
        scope = rec["scope"]
        out = {
            "scope": scope,
            "source": rec["source"],
            "arm": rec["arm"],
            "chosen": int(bool(rec["chosen"])),
            "parsed": int(bool(r)),
            "by_id": 0,
            "by_name": 0,
            "literal": 0,
        }
        if r:
            uid = r["subject"]
            name = idx.people[uid][1]
            resolved = idx.resolve(scope, name)

            def found(handle, rec=rec, r=r, scope=scope):
                return int(
                    any(
                        x[1] == rec["source"]
                        for x in idx.find(scope, rec["arm"], handle, r["action"])
                    )
                )

            out["by_id"] = found(uid)
            out["by_name"] = found(resolved)
        rows.append(out)
    return rows


def control_queries(idx):
    rows = []
    for j, verb in enumerate(VERBS, 1):
        scope = f"c{j}"
        people = [name for sc, name in idx.by_name if sc == scope]
        for arm in ARMS:
            returned = []
            for name in people:
                uid, act = idx.compile(scope, f"When did {name.capitalize()} {verb}?")
                if idx.find(scope, arm, uid, act):
                    returned.append(name)
            assert len(returned) <= 1
            rows.append({"id": str(j), "arm": arm, "found": next(iter(returned), "")})
    return rows


def run(f, prior, old, ref, prev, lab):
    decisions = {
        (r["scope"], r["source"]): r["decision"]
        for split in ("control", "native")
        for r in load(lab / (split + ".json"))
    }
    with DB(lab / "ledgerprobe", lab / "db.log") as db:
        idx = Index(db)
        index_cases(idx, chain(controls(ref), corpus(f, prior, old, ref)), decisions)
        # Do not write raw text to the database or publish model input.

        (lab / "readings.json").write_text(json.dumps(idx.trace))
        print(
            "handles",
            len(idx.people),
            "ambiguous",
            sum(len(u) > 1 for u in idx.by_name.values()),
            flush=True,
        )
        native = probes(idx)

        words = {
            (sc, a["source"]): a["raw"]
            for sc, _, xs in corpus(f, prior, old, ref)
            for a in xs
        }
        for r, rec in zip(
            native,
            [x for x in idx.trace if not x["scope"].startswith("c")],
            strict=True,
        ):
            if r["parsed"]:
                name = idx.people[rec["chosen"]][1]
                r["literal"] = int(
                    bool(
                        re.search(
                            r"\b" + re.escape(name) + r"\b",
                            words[r["scope"], r["source"]],
                            re.IGNORECASE,
                        )
                    )
                )
        assert all(alias(name) == name for _, name in idx.people.values())
        save(lab / "probes.csv", native)
        save(lab / "predicted.csv", control_queries(idx))
        results = panel(idx, prev, lab, f)
        (lab / "routed.json").write_text(json.dumps(results))


def grade(b, old, ref, lab, n):
    answers = old / "base/notes/temporal-compounds/credit.csv"
    assert sha(answers) == sha(ref.parent / "temporal-compounds/revised/credit.csv")
    base = {r["name"]: r for r in csv_rows(answers) if r["arm"] == "replace"}
    targets = {r["id"]: r["referent"] for r in csv_rows(ref / "context-labels.csv")}
    controls = []
    for r in csv_rows(lab / "predicted.csv"):
        truth = targets[r["id"]]
        controls.append(
            r
            | {
                "target": truth,
                "outcome": "withheld"
                if not r["found"]
                else "right"
                if r["found"] == truth
                else "wrong",
            }
        )
    save(n / "controls.csv", controls)
    print(Counter((r["arm"], r["outcome"]) for r in controls))
    native = csv_rows(lab / "probes.csv")
    save(n / "probes.csv", native)
    sources = {name: g for name, _, _, g in labels(b)}
    results = load(lab / "routed.json")
    scores = []
    for arm in ARMS:
        rows = [r for r in results if r["arm"] == arm]
        hits = eligible = 0
        sides = []
        for r in rows:
            g = sources[r["name"]]
            sides.extend(r["sides"])
            if r["same"]:
                assert base[r["name"]]["packet"] == r["packet"]
            if g:
                eligible += 2
                hits += sum(
                    bool(x & set(s["ranks"]))
                    for x, s in zip(g, r["sides"], strict=True)
                )
        assert eligible == 390
        unchanged = [base[r["name"]] for r in rows if r["same"]]
        summary = {
            "arm": arm,
            "n": len(rows),
            "bound": sum(s["bound"] for s in sides),
            "postings": sum(s["hits"] for s in sides),
            "changed_ranks": sum(s["changed"] for s in sides),
            "hit24": hits,
            "eligible": eligible,
            "unchanged": len(unchanged),
            "max_chars": max(r["chars"] for r in rows),
            **{
                k: sum(
                    float(x[k]) for x in unchanged if k != "source_hits" or x[k] != ""
                )
                for k in ("original", "corrected", "direct", "source_hits")
            },
        }
        scores.append(summary)
        print(summary)
        if arm != "explicit":
            print(
                arm,
                {
                    k: sum(int(x[k]) for x in native if x["arm"] == arm)
                    for k in ("chosen", "parsed", "by_id", "by_name", "literal")
                },
            )
    save(n / "scores.csv", scores)
    save(
        n / "hashes.csv",
        [
            {"file": key, "sha256": sha(lab / key)}
            for key in (
                "native.json",
                "control.json",
                "readings.json",
                "routed.json",
                "predicted.csv",
            )
        ],
    )


if __name__ == "__main__":
    {"run": run, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))

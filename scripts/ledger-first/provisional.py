"""Build versioned provisional groups in report order and project the latest view."""

import json
import subprocess
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

from chain_ingest import key, run
from clauses import NOTES, csv_rows
from identity import EXE, RISK, anchor
from reader import digest


@contextmanager
def graph():
    with subprocess.Popen(
        ["lean", "--run", "Graph.lean"],
        cwd=EXE.parent,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as child:

        def evaluate(streams):
            child.stdin.write(json.dumps(streams, ensure_ascii=False) + "\n")
            child.stdin.flush()
            reply = child.stdout.readline()
            if not reply:
                raise RuntimeError("graph evaluation failed")
            result = json.loads(reply)
            assert len(result) == len(streams)
            return result

        try:
            yield evaluate
        finally:
            child.stdin.close()
        if child.wait():
            raise RuntimeError("Lean failed")


def edit(pos, group, cert=None):
    return {
        "source": pos,
        "target": {"key": group, "named": cert is not None},
        "certificate": cert,
    }


def revision(seq, edits, reason, start=0, stop=None):
    return {
        "recorded": seq,
        "start": start,
        "stop": stop,
        "edits": edits,
        "reason": reason,
    }


def stream(scope, kind, rows, counts):
    sources = []
    revisions = []
    generic = []
    variants = {}
    current = {}
    for seq, pos, detail, flag, fingerprint in rows:
        sources.append({"id": pos, "day": seq, "seen": seq, "digest": fingerprint})
        changes = []
        if flag:
            variants.clear()
            generic.clear()
            group = "isolated/" + pos
            counts["risk"] += 1
        elif detail:
            if detail not in variants:
                variants[detail] = "qualified/" + pos
                if len(variants) <= 2 and generic:
                    split = len(variants) == 2
                    counts["split" if split else "attach"] += 1
                    for older in generic:
                        changed = "isolated/" + older if split else variants[detail]
                        if current[older] != changed:
                            changes.append(edit(older, changed))
                            current[older] = changed
                            counts["reassigned"] += 1
            group = variants[detail]
        else:
            generic.append(pos)
            group = (
                "generic/" + generic[0]
                if not variants
                else next(iter(variants.values()))
                if len(variants) == 1
                else "isolated/" + pos
            )
        changes.append(edit(pos, group))
        current[pos] = group
        revisions.append(revision(seq, changes, pos))
    times = [rows[i][0] for i in sorted({0, (len(rows) - 1) // 2, len(rows) - 1})]
    return {
        "registry": {
            "scope": scope,
            "owner": "speaker",
            "kind": kind,
            "sources": sources,
        },
        "revisions": revisions,
        "windows": [[t, t] for t in times],
    }, current


def streams_for(scope, msgs, records, counts):
    buckets = defaultdict(list)
    for seq, r in enumerate(records, 1):
        t, o = r["src"], r["start"]
        text = msgs[t][o : r["stop"]]
        item = anchor(r, text)
        if item:
            kind, detail = item
            pos = key(t, o)
            buckets[kind].append(
                (seq, pos, detail, bool(RISK.search(text)), digest([scope, pos, text]))
            )
    return [
        stream(scope, kind, rows, counts)
        for kind, rows in buckets.items()
        if len(rows) > 1
    ]


def audit(track, result):
    revisions = track["revisions"]
    assert result["retained"] == [r["recorded"] for r in revisions]
    src = track["registry"]["sources"]
    for (day, known), view in zip(track["windows"], result["views"], strict=True):
        expected = {}
        for r in revisions:
            if (
                r["recorded"] <= known
                and r["start"] <= day
                and (r["stop"] is None or day < r["stop"])
            ):
                expected.update((e["source"], e["target"]) for e in r["edits"])
        assert view == [expected.get(s["id"]) for s in src]


def experiment(root, work):
    (work / "stores").mkdir()
    with graph() as gate:

        def policy(scope, msgs, records, folder):
            counts = Counter()
            pairs = streams_for(scope, msgs, records, counts)
            tracks = [t for t, _ in pairs]
            replies = gate(tracks)
            groups = {}
            for (t, reference), res in zip(pairs, replies, strict=True):
                audit(t, res)
                kind = t["registry"]["kind"]
                counts["tracks"] += 1
                counts["mentions"] += res["count"]
                counts["windows"] += len(res["views"])
                for s, v in zip(
                    t["registry"]["sources"], res["views"][-1], strict=True
                ):
                    k = s["id"]
                    assert (
                        k not in groups and v["key"] == reference[k] and not v["named"]
                    )
                    groups[k] = [kind, v["key"]]
            (folder / "revisions.json").write_text(
                json.dumps(tracks, ensure_ascii=False)
            )
            (folder / "groups.json").write_text(json.dumps(groups, ensure_ascii=False))
            (folder / "audit.json").write_text(
                json.dumps(
                    {
                        "counts": dict(counts),
                        "revisions": digest(tracks),
                        "replies": digest(replies),
                        "groups": digest(groups),
                    }
                )
            )
            return {k: digest(v) for k, v in groups.items()}

        def order(m):
            split, num = m["key"].split("-")
            return (int(num) > 2, split, int(num))

        for m in sorted(csv_rows(NOTES / "ledger-query" / "datasets.csv"), key=order):
            print(*run(root, work, m, policy), flush=True)


if __name__ == "__main__":
    experiment(*map(Path, sys.argv[1:]))

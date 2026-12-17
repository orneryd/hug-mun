"""One discussion and one reported-event projection per isolated graph."""

import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from chain_ingest import key, run
from clauses import NOTES, csv_rows
from dual_infer import evidence
from event_frames import propose
from measure import save
from reader import digest, load

KINDS = {
    "G": "ATTEMPTED",
    "C": "CAUSED",
    "Z": "RESULTED_IN",
    "F": "RESULTED_IN",
    "P": "RESULTED_IN",
    "S": "RESULTED_IN",
}


@contextmanager
def gate(program="dual"):
    with subprocess.Popen(
        [str(Path(os.environ["LEAN_PATH"]) / program)],
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:

        def process(items):
            proc.stdin.write(json.dumps(items, ensure_ascii=False) + "\n")
            proc.stdin.flush()
            reply = json.loads(proc.stdout.readline())
            assert len(reply) == len(items)
            return reply

        try:
            yield process
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("admission error")


def deterministic(pair):
    codes = pair["support"]
    # Never derive causal precedence from chronology alone.
    return codes[0] if len(codes) == 1 else "N"


def decisions(items, apply):
    static = apply([{**x, "vote": deterministic(x)} for x in items])
    inferred = apply(items)
    for p, a, b in zip(items, static, inferred, strict=True):
        for row, code in ((a, deterministic(p)), (b, p["vote"])):
            if row:
                assert row == {
                    "scope": p["a"]["scope"],
                    "src": p["a"]["id"],
                    "dst": p["b"]["id"],
                    "recorded": p["b"]["seq"],
                    "code": code,
                }
        yield {
            "id": p["id"],
            "left": p["a"]["id"],
            "right": p["b"]["id"],
            "apart": p["apart"],
            "vote": p["vote"],
            "supported": "".join(p["support"]),
            "rule": a["code"] if a else "N",
            "linked": b["code"] if b else "N",
        }


def fixture(i, row):
    def ref(j, text):
        intent = (
            {7: "request", 15: "conditional", 23: "plan"}.get(i, "report")
            if j == 1
            else "report"
        )
        return {
            "scope": "demo",
            "seq": j,
            "turn": i + 1,
            "id": str(j),
            "text": text,
            "intent": intent,
            "happened": intent == "report",
            "tried": False,
            "start": j * 100,
            "stop": j * 100 + len(text),
        }

    return {
        "id": str(i),
        "a": ref(1, row["left"]),
        "b": ref(2, row["right"]),
        "apart": i == 6,
        "support": evidence(row["right"]),
    }


def fixtures(work, out, apply):
    table = csv_rows(out / "fixtures.csv")
    assert load(work / "synthetic.json") == [[r["left"], r["right"]] for r in table]
    votes = "".join(
        load(work / "votes" / f"fixture{i}.json")["labels"]
        for i in range(0, len(table), 8)
    )
    items = []
    for i, (row, vote) in enumerate(zip(table, votes, strict=True)):
        items.append({**fixture(i, row), "vote": vote})
    save(
        out / "controlled.csv",
        [
            {"index": i, "expected": r["expected"], **d}
            for i, (r, d) in enumerate(zip(table, decisions(items, apply), strict=True))
        ],
    )


def build(work, root, oc, out, *, provider=None, projector=None):
    dest = work / "db"
    (dest / "stores").mkdir(parents=True, exist_ok=True)
    if not (dest / "chain").exists():
        (dest / "chain").symlink_to(work / "dualprobe")
    previous = {r["key"]: r for r in csv_rows(NOTES / "occurrence" / "ingest.csv")}
    with gate() as apply:
        if provider is None:
            fixtures(work, out, apply)

        def policy(scope, msgs, records, folder):
            proposals = (
                provider(scope)
                if provider is not None
                else load(work / "pairs" / (scope + ".json"))["items"]
            )
            for p in proposals:
                for endpoint in (p["a"], p["b"]):
                    r = records[endpoint["seq"] - 1]
                    assert (
                        scope == endpoint["scope"]
                        and r["src"] == endpoint["turn"]
                        and endpoint["id"] == "e" + r["key"]
                    )
                    assert msgs[r["src"]][r["start"] : r["stop"]] == endpoint["text"]
                assert p["support"] == evidence(p["b"]["text"])
            accepted = (
                list(decisions(proposals, apply))
                if projector is None
                else projector(proposals)
            )
            (folder / "links.json").write_text(json.dumps(accepted))
            talk = {}
            for r in records:
                pos = key(r["src"], r["start"])
                span = propose(scope, r, msgs[r["src"]][r["start"] : r["stop"]])[
                    "subject"
                ]["text"]
                if span:
                    talk[pos] = digest([scope, span.lower()])
            return talk

        def enrich(scope, graph, lookup, expected):
            from measure import sha

            folder = dest / "stores" / scope
            src = oc / "occur" / "stores" / scope / "tracks.json"
            assert sha(src) == previous[scope]["tracks_sha"]
            occurred = {k: x for k, (x, h) in load(src).items() if h}
            pairs = load(folder / "links.json")
            rel = {x["right"]: x for x in pairs if x["linked"] != "N"}
            last = {}
            for msg in graph["messages"]:
                for ev in msg["events"]:
                    pos = key(msg["turn"], ev["offset"])
                    if pos in occurred:
                        group = occurred[pos]
                        ev["occurred"] = group
                        if group in last:
                            prev = last[group]
                            lookup[prev]["OccurredAfter"] = pos
                            lookup[pos]["OccurredBefore"] = prev
                            expected["NEXT_OCCURRED"] += 1
                        last[group] = pos
                    if pos in rel:
                        pair = rel[pos]
                        prev = pair["left"]
                        assert lookup[prev]["Next"] == pos
                        kind = (
                            pair["types"] if "types" in pair else KINDS[pair["linked"]]
                        )
                        ev["relation"] = kind
                        lookup[prev]["To"] = kind
                        lookup[pos]["From"] = kind
                        for label in kind.split("|"):
                            expected[label] += 1
            return {x[k] for x in pairs for k in ("left", "right")}

        rows = csv_rows(NOTES / "ledger-query" / "datasets.csv")
        if provider is None:
            rows.sort(key=lambda r: (int(r["key"].split("-")[1]) > 2, int(r["rows"])))
        for m in rows:
            print(*run(root, dest, m, policy, enrich), flush=True)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

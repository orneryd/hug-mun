"""Question-independent episode intervals on verified NEXT_REPORT order."""

from agreement_cypher import write_batches
from client import DB

READ = """MATCH (r:Entry)-[:IN_EPISODE]->(e:Discussion)-[:OPENS_AT]->(a:Entry)
WHERE a.seq=e.lo AND r.seq>=e.lo AND r.seq<e.hi AND r.seq<=$cut AND a.seq<=$cut
RETURN r.seq,a.seq,e.hi"""


def intervals(clock, edges):
    if not clock or len(edges) != len(clock) - 1 or clock != sorted(set(clock)):
        raise ValueError("broken chain")
    j = 0
    for i in range(1, len(clock) + 1):
        if i == len(clock) or i - j == 8 or edges[i - 1] < 0.55:
            yield clock[j], clock[i] if i < len(clock) else clock[-1] + 1, clock[j:i]
            j = i


def project(exe, log, clock, edges, cut, checks):
    windows = list(intervals(clock, edges))
    episodes = [{"lo": a, "hi": b} for a, b, _ in windows]
    entries = [{"seq": t, "lo": a} for a, _, members in windows for t in members]
    expected = [[t, a, b] for a, b, members in windows for t in members if t <= cut]
    with DB(exe, log) as db:
        db.run("CREATE CONSTRAINT entry_key FOR (r:Entry) REQUIRE r.seq IS NODE KEY")
        db.run(
            "CREATE CONSTRAINT discussion_key FOR (d:Discussion) REQUIRE d.lo IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT discussion_epoch FOR (d:Discussion) REQUIRE temporal.epoch(d.lo,d.hi) GROUP BY d.scope"
        )
        write_batches(
            db,
            "UNWIND $batch AS x CREATE (:Discussion {lo:x.lo,hi:x.hi,scope:1})",
            episodes,
        )
        write_batches(
            db,
            "UNWIND $batch AS x MATCH (d:Discussion {lo:x.lo}) CREATE (:Entry {seq:x.seq})-[:IN_EPISODE]->(d)",
            entries,
        )
        db.run(
            "MATCH (a:Entry)-[:IN_EPISODE]->(d:Discussion) WHERE a.seq=d.lo CREATE (d)-[:OPENS_AT]->(a)"
        )
        got = sorted(db.run(READ, {"cut": cut}))
        assert got == expected, (len(got), len(expected), got[:3], expected[:3])
    import json

    checks.write(json.dumps([cut, got], separators=(",", ":")) + "\n")
    return {f"u{t}": f"u{a}" for t, a, _ in got}

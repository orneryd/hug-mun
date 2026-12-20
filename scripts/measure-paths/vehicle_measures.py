"""Use real identifier observations rather than plate language alone."""

import sys
from contextlib import contextmanager
from pathlib import Path

from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from measure import save
from reader import load
from vehicle_fields import run as replay

from activity import MODES, annotate, candidates


@contextmanager
def anchored(out):
    # Preserve the ordinary ordering and check every primary block matches
    # an actual traversal. The shuffled call uses a separate set of links.
    checks = []
    with graph(out) as execute:

        def check(req):
            if not req["Adjacent"]:
                return execute(req)
            result = execute({**req, "ExpandFirst": True})
            hit = next(
                (i for i in result["Flat"] if any(i in edge for edge in req["Links"])),
                None,
            )
            expected = next((edge for edge in req["Links"] if hit in edge), [])
            actual = result.get("Expanded", [])
            assert expected == actual
            checks.append(
                {
                    "block": len(checks) + 1,
                    "expanded": int(bool(actual)),
                    "incoming": int(bool(actual) and hit == actual[1]),
                    "both_ranked": int(
                        bool(actual) and set(actual) <= set(result["Flat"])
                    ),
                    "guided": int(bool(result["Joint"])),
                }
            )
            return result

        yield check
    save(out / "hops.csv", checks)


def run(s, notes, prior, out, mode=Path("graph")):
    verify(notes, out, "inventory.csv", "measure-paths")
    obs = load(out / "observations/fiction.json")

    def matcher(bank, links, first, q, priority):
        choices = candidates(bank, links, obs, first, q, {}, priority, identifier=True)
        return choices, lambda k, j: annotate(bank, obs, k, j)

    assert str(mode) in ("anchor", "graph")
    replay(
        s,
        notes,
        prior,
        out / mode,
        matcher=matcher,
        session=anchored if str(mode) == "anchor" else graph,
    )
    if str(mode) == "anchor":
        assert (out / mode / "vehicles.csv").read_bytes() == (
            out / "graph/vehicles.csv"
        ).read_bytes()
        return
    # Unseal the earlier review key only after the paths are fixed.
    key = {
        r["id"]: int(r["index"])
        for r in csv_rows(notes / "missing-fields/fragments.csv")
    }
    details = list(csv_rows(out / "graph/vehicles.csv"))
    summary = []
    for stage in ("arrival", "final"):
        for m in MODES:
            cases = [r for r in details if r["stage"] == stage and r["method"] == m]
            assert len(cases) == 18 and set(key) == {r["report"] for r in cases}
            targets = [r for r in cases if key[r["report"]] > 0]
            summary.append(
                {
                    "stage": stage,
                    "method": m,
                    "groups": sum(int(r["groups"]) for r in cases),
                    "paths": sum(int(r["paths"]) for r in cases),
                    "hidden": len(targets),
                    "eligible": sum(int(r["eligible"]) for r in targets),
                    "found": sum(
                        int(r["destination"]) == key[r["report"]] for r in targets
                    ),
                    "wrong_span": sum(
                        int(r["own"]) and int(r["destination"]) != key[r["report"]]
                        for r in cases
                    ),
                    "max_chars": max(int(r["chars"]) for r in cases),
                }
            )
    save(out / "fragments.csv", summary)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

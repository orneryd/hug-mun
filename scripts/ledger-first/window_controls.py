"""Exercise the original report policy at both cutoffs and validate packed budgets."""

import shutil
import sys
from pathlib import Path

from clauses import csv_rows
from origin_early import distinct
from origin_intersection import verify
from origin_routes import routes
from parallel_search import combine, passage
from parallel_search import verify as proof
from reader import load
from requery import cost
from window_pack import CAPS


def run(s, notes, previous, lab):
    out = lab / "controls"
    out.mkdir(exist_ok=True)
    for f in ["sightings.csv", "routes.csv"]:
        shutil.copyfile(previous / "output" / f, out / f)
    tests = []
    routes(s, notes, out, tests, extra=distinct)
    verify(tests, [])
    assert (out / "distinct.csv").read_bytes() == (
        previous / "output/distinct.csv"
    ).read_bytes()
    packets = []
    last = None
    for row in csv_rows(lab / "windows.csv"):
        scope = row["name"].rsplit("-", 1)[0]
        if last != scope:
            docs = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
            last = scope
        ids = list(map(int, row["turns"].split()))
        sizes = {t: cost(t, passage(docs[t])) for t in ids}
        budget, slots = CAPS[row["arm"]]
        assert (
            combine(ids, [], sizes, packets, budget=budget, slots=slots or len(docs))[0]
            == ids
        )
    assert len(packets) == len(CAPS) * 200
    proof(packets)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

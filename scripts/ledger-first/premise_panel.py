"""Join frozen versions before evaluation. Keep the same three controls."""

import sys
from pathlib import Path

from clauses import csv_rows
from leads_luna import write
from measure import save
from partial_panel import main
from premise_trial import ARMS
from reader import load

ALL = ARMS + [v + "_" + a for v in ("specific", "guarded") for a in ARMS[3:]]


def join(lab):
    out = lab / "reader"
    out.mkdir(exist_ok=True)
    trace = []
    for arm in ALL:
        version, _, a = arm.rpartition("_")
        source = lab / version
        data = load(source / a / "packets.json")
        assert len(data) == 200
        if arm in ARMS[:3]:
            assert (
                data
                == load(lab / "specific" / a / "packets.json")
                == load(lab / "guarded" / a / "packets.json")
            )
        (out / arm).mkdir(exist_ok=True)
        write(out / arm / "packets.json", data)
        trace.extend(
            r | {"arm": arm}
            for r in csv_rows(source / "selection.csv")
            if r["arm"] == a
        )
    assert len(trace) == len(ALL) * 200
    save(out / "selection.csv", trace)


if __name__ == "__main__":
    if sys.argv[1] == "join":
        join(Path(sys.argv[2]))
    else:
        main(ALL)

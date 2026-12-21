"""Project bounded read traces without consulting expected records."""

from stop_read import DEPTH, PAGE

MODES = {
    "protected": ("ordinary", 0, None),
    "prior": ("ordinary", 1, None),
    "guided_one": ("guided", 1, None),
    "full": ("ordinary", DEPTH, None),
    "type": ("ordinary", DEPTH, "type"),
    "anchored": ("ordinary", DEPTH, "anchored"),
    "guided": ("guided", DEPTH, None),
    "guided_stop": ("guided", DEPTH, "anchored"),
}


def read(row, mode):
    path, depth, gate = MODES[mode]
    trace = row[path]
    first = row["first"]
    opened = first["opened"].copy()
    assert row["decision"] is None
    stop = None
    for j in range(depth + 1):
        step = trace[j]
        assert len(opened) == step["n"]
        if gate and step["status"][gate]:
            stop = j
            break
        if j == depth:
            break
        assert 0 <= trace[j + 1]["bytes"] - step["bytes"] <= PAGE
        opened.extend(step["more"])
    assert len(set(opened)) == len(opened)
    return (
        {"opened": opened, "spans": [], "preview": 0, "bytes": step["bytes"]},
        stop,
        j,
    )

"""Independent, manually bound controls. Never training material or benchmark labels."""

import sys
from pathlib import Path

from measure import save

from read_projection import claim, read, request


def observation(
    key,
    value,
    quote,
    subject="box",
    pred="bay",
    recorded=2,
    lo=1,
    hi=9,
    mode="assert",
    replaces="",
):
    return claim(
        "depot",
        key,
        "shift",
        f"line/{key}",
        quote,
        subject,
        pred,
        value,
        recorded,
        lo,
        hi,
        mode,
        replaces,
    )


def scenarios():
    a = observation("a", "north", "The box was in the north bay.")
    b = observation("b", "east", "The box was in the east bay.", recorded=7)
    c = observation(
        "c",
        "east",
        "Correction to a. The box moved to the east bay at tick four.",
        recorded=7,
        lo=4,
        replaces="a",
    )
    d = observation("d", "square", "The box was square.", pred="shape")
    first = observation("x", "scan", "Wrapping preceded the scan.", "wrap", "before")
    second = observation("y", "load", "The scan preceded loading.", "scan", "before")
    last = observation("z", "wrap", "Loading preceded wrapping.", "load", "before")
    req = request(a, 8, 5, complete=True)
    chain = request(first, 8, 5, "strict_order", True, "load")
    yield "simple", [a], req, "supported", "a", ["north"]
    yield "opposed", [a, b, d], req, "contradiction", "ab", []
    yield (
        "unaffected",
        [a, b, d],
        request(d, 8, 5, complete=True),
        "supported",
        "d",
        ["square"],
    )
    yield (
        "independent rule",
        [a, b],
        dict(req, rule="many"),
        "supported",
        "ab",
        ["east", "north"],
    )
    yield "before receipt", [a, c], dict(req, known=6), "supported", "a", ["north"]
    yield "before effect", [a, c], dict(req, at=3), "supported", "a", ["north"]
    yield "revised", [a, c], req, "supported", "c", ["east"]
    yield "lost predecessor", [c], req, "unknown", "c", []
    yield "missing page", [a], dict(req, complete=None), "unknown", "", []
    yield (
        "unbound",
        [dict(a, subject="")],
        dict(req, subject="", complete=False),
        "unknown",
        "",
        [],
    )
    yield "unknown date", [dict(a, since=None)], req, "unknown", "a", []
    yield (
        "forecast",
        [
            observation(
                "p", "north", "I plan to place the box in the north bay.", mode="intent"
            )
        ],
        req,
        "unknown",
        "p",
        [],
    )
    yield (
        "exclude",
        [
            a,
            observation("q", "north", "The box was not in the north bay.", mode="deny"),
        ],
        req,
        "contradiction",
        "aq",
        [],
    )
    yield "indirect", [first, second], chain, "supported", "xy", ["load"]
    yield "cycle", [first, second, last, d], chain, "paradox", "xyz", []
    yield (
        "separate fact",
        [first, second, last, d],
        request(d, 8, 5, complete=True),
        "supported",
        "d",
        ["square"],
    )
    yield "invalid range", [dict(a, until=0)], req, "paradox", "a", []
    yield (
        "same quote",
        [a, dict(a, id="m", address="line/m")],
        req,
        "supported",
        "am",
        ["north"],
    )


def panel(out):
    result = []
    for name, rows, req, status, basis, values in scenarios():
        verdict = read(rows, req)
        assert (verdict["status"], verdict["basis"], verdict["values"]) == (
            status,
            sorted(basis),
            values,
        ), name
        assert verdict["evidence"] == sorted(
            [
                r
                for r in rows
                if r["recorded"] <= req["known"]
                and r["predicate"] == req["predicate"]
                and (req["rule"] == "strict_order" or r["subject"] == req["subject"])
            ],
            key=lambda r: r["id"],
        )
        assert bool(verdict["question"]) == (status != "supported")
        # A plain selection has no decision field. Measure value candidates and
        # basis coverage only, never score it as a classifier.
        direct = [
            r
            for r in rows
            if r["recorded"] <= req["known"]
            and r["scope"] == req["scope"]
            and r["predicate"] == req["predicate"]
            and r["subject"] == req["subject"]
            and (not req["target"] or r["object"] == req["target"])
        ]
        result.append(
            {
                "case": name,
                "status": status,
                "lookup_rows": len(direct),
                "lookup_contains_basis": int(
                    bool(basis) and set(basis) <= {r["id"] for r in direct}
                ),
                "contract_basis": len(basis),
                "values": len(values),
                "exact": 1,
            }
        )
    save(out / "controls.csv", result)


if __name__ == "__main__":
    panel(Path(sys.argv[1]))

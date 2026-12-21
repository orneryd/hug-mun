"""A field projection over immutable inputs. The caller supplies visibility and provenance."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Assertion:
    uid: str
    slot: str
    value: str
    origin: str
    received: int
    start: int
    stop: int
    expires: int
    replaces: str = ""
    authorized: bool = False


def at(history, slot, known, effective):
    """An authorized same-origin correction applies only inside its valid interval.
    A stale correction must not bring its superseded predecessor back to life.
    """
    seen = {}
    retired = set()
    pending = set()
    for x in sorted(history, key=lambda r: (r.received, r.uid)):
        if x.received > known or x.slot != slot:
            continue
        if (
            not x.uid
            or x.uid in seen
            or not x.origin
            or not x.value
            or x.stop <= x.start
        ):
            raise ValueError("invalid assertion")
        if x.replaces:
            old = seen.get(x.replaces)
            if (
                x.authorized
                and old
                and old.origin == x.origin
                and old.received < x.received
                and old.uid not in pending
                and old.uid not in retired
                and old.start <= x.start < x.stop <= old.stop
            ):
                if x.start <= effective < x.stop:
                    retired.add(old.uid)
            else:
                pending.add(x.uid)
        seen[x.uid] = x
    retained = [
        x
        for x in seen.values()
        if x.start <= effective < x.stop and x.uid not in retired
    ]
    active = [x for x in retained if known < x.expires]
    values = sorted({x.value for x in active})
    roots = sorted({x.origin for x in active})
    if any(x.uid in pending for x in active):
        status, need = "review", "validate_correction"
    elif not active:
        status, need = (
            ("stale", "refresh_evidence") if retained else ("absent", "find_source")
        )
    elif len(values) > 1:
        status, need = "conflict", "check_disagreement"
    elif len(roots) < 2:
        status, need = "single_origin", "independent_source"
    else:
        status, need = "corroborated", "none"
    return {
        "status": status,
        "need": need,
        "value": values[0] if status == "corroborated" else None,
        "alternatives": values,
        "origins": roots,
        "sources": sorted(x.uid for x in active),
        "support": [
            {
                "value": v,
                "origin": o,
                "claims": sorted(
                    x.uid for x in active if x.origin == o and x.value == v
                ),
            }
            for v, o in sorted({(x.value, x.origin) for x in active})
        ],
        "retired": sorted(retired),
        "expired": sorted(x.uid for x in retained if x.expires <= known),
    }


def domain(values):
    """Project one requested field from all remaining possibilities."""
    choices = sorted(set(values))
    fixed = len(choices) == 1
    return {
        "status": "conditional" if fixed else "open" if choices else "inconsistent",
        "value": choices[0] if fixed else None,
        "alternatives": choices,
        "need": "none"
        if fixed
        else "distinguish_candidates"
        if choices
        else "recheck_constraints",
    }


def example():
    return [
        Assertion("a", "bike-7/repair/place", "Cedar", "witness", 1, 3, 10, 20),
        Assertion("quote", "bike-7/repair/place", "Cedar", "witness", 2, 3, 10, 4),
        Assertion("b", "bike-7/repair/place", "Cedar", "receipt", 3, 3, 10, 9),
        Assertion("c", "bike-7/repair/place", "Maple", "shop", 4, 3, 10, 20),
        Assertion("d", "bike-7/repair/place", "Cedar", "shop", 6, 3, 10, 8, "c", True),
    ]

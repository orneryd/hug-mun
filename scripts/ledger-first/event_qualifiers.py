"""Conservative exploratory sensitivity. Any difference after the date splits the key."""

import sys
from pathlib import Path

from event_evidence import identity
from event_spelling import folded
from event_stress import relays, stress
from event_trial import run


def qualified(scope, uid, span):
    tail = " ".join(span.partition("TARGET")[2].casefold().split())
    return (*identity(scope, uid, span), tail)


def compare(base, sn, prev, gn, qi, lab):
    run(base, sn, prev, gn, qi, lab, match=folded, identify=qualified)
    relays(gn, base, lab / "output")
    stress(lab / "output", qualified)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))

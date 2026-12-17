"""Exercise the checked resolver. All fields in 'facts' are host attestations."""

import itertools
import json
import subprocess
from contextlib import contextmanager

from identity import EXE


@contextmanager
def resolver():
    with subprocess.Popen(
        ["lean", "--run", "Resolve.lean"],
        cwd=EXE.parent,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as child:

        def evaluate(mentions=(), trials=(), relations=()):
            child.stdin.write(
                json.dumps(
                    {"mentions": mentions, "trials": trials, "relations": relations}
                )
                + "\n"
            )
            child.stdin.flush()
            line = child.stdout.readline()
            if not line:
                raise RuntimeError("Lean exited without a decision")
            out = json.loads(line)
            if (
                len(out["relations"]) != len(relations)
                or len(out["mentions"]) != len(mentions)
                or len(out["trials"]) != len(trials)
            ):
                raise ValueError("unaligned batch")
            return out

        try:
            yield evaluate
        finally:
            child.stdin.close()
        if child.wait() != 0:
            raise RuntimeError("resolver exited unsuccessfully")


def field(name, value):
    return {"name": name, "value": value}


def item(key, attributes=(), **changes):
    return {
        "id": key,
        "scope": "test",
        "owner": "speaker",
        "kind": "bike",
        "since": 0,
        "untilDay": None,
        "attributes": list(attributes),
        **changes,
    }


def mention(items, facts=(), *, complete=False, source="e1.0", day=1, **changes):
    context = {
        "scope": "test",
        "owner": "speaker",
        "kind": "bike",
        "source": source,
        "day": day,
        "complete": complete,
        "items": list(items),
        **changes,
    }
    return {"context": context, "facts": list(facts)}


def trial(a, b, *, vote="same", auth=(), prior=(), change=None):
    return {
        "a": a,
        "b": b,
        "vote": vote,
        "auth": auth,
        "prior": prior,
        "change": change,
    }


def subsets(seq):
    for n in range(len(seq) + 1):
        yield from itertools.combinations(seq, n)

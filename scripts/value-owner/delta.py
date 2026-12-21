"""Count exact changes after segmentation, independently of benchmark labels."""

import json
import sys
from collections import Counter
from pathlib import Path

from measure import save


def compare(base, split, dest):
    c = Counter()
    for f in sorted((base / "bindings").glob("*.json")):

        def pair(folder, file=f.name):
            return zip(
                *(json.loads((p / folder / file).read_text()) for p in (base, split)),
                strict=True,
            )

        for a, b in pair("bindings"):
            assert all(a[x] == b[x] for x in ("Source", "Lo", "Hi", "Unit", "Value"))
            c.update(
                n=1,
                scope=int("coordination" in b["Flags"]),
                crossed=int("crossing" in b["Flags"]),
                new_args=int(a["Spans"] != b["Spans"]),
                risk_change=int(set(a["Flags"]) != set(b["Flags"]) - {"coordination"}),
            )
        for a, b in pair("ranked"):
            for arm in ("frozen", "clause"):
                assert a["arms"][arm] == b["arms"][arm]
            x, y = [r["arms"]["argument"] for r in (a, b)]
            c.update(
                requests=1,
                rows_changed=int(x["fields"] != y["fields"]),
                top_changed=int(x["fields"][:12] != y["fields"][:12]),
                membership=int(set(x["fields"][:12]) != set(y["fields"][:12])),
                extra_order=int(x["extra"] != y["extra"]),
                extra_membership=int(set(x["extra"]) != set(y["extra"])),
            )
    assert c["requests"] == 2000
    save(dest, [dict(c)])


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))

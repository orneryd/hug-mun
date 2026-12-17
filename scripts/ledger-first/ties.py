"""Control the order of equal-score rows when rebuilding full-text indexes."""

import json
import sys
from pathlib import Path

from client import DB, query
from run_store import observed


def test(root):
    out = []
    for i in range(3):
        with DB(root / "probe", root / f"tie-{i}.log") as db:
            db.schema()
            data = [
                observed(
                    "one",
                    {
                        "src": n,
                        "key": str(n),
                        "start": 0,
                        "stop": 4,
                        "mode": "report",
                        "actor": "",
                        "action": "",
                        "target": "tire",
                        "terms": "tire",
                        "detail": "tire",
                    },
                    "tire",
                )
                for n in range(1, 301)
            ]
            db.run(query("observe"), {"scope": "one", "rows": data})
            params = {"scope": "one", "terms": "tire", "limit": 96}
            limited = query("timeline")
            complete = limited.replace(",{limit:160}", "")

            def ids(q, params=params):
                values = [r[0] for r in db.run(q, params)]
                assert len(values) == 96 and values == sorted(set(values))
                return values

            raw = ids(limited)
            stable = ids(complete)
            assert stable == list(range(1, 97))
            out.append({"capped": raw, "uncapped": stable})
    return out


if __name__ == "__main__":
    results = test(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(results) + "\n")
    print([len(set(row["capped"]) - set(results[0]["capped"])) for row in results])

"""Index the frozen graph projection by source without collapsing competing values."""

import json
from collections import defaultdict

from page import Reader


class FieldReader(Reader):
    def __init__(self, root, graph):
        super().__init__(root, graph["scope"])
        assert graph["disputes"] == self.links["challenges"]
        self.postings = defaultdict(list)
        for i, x in enumerate(graph["values"]):
            src, lo, hi, unit, value, _, qualified, _, _, _, quote = x
            assert src in self.episode and 0 <= lo < hi and len(quote) == hi - lo
            self.postings[src].append(
                {
                    "observation": i,
                    "start": lo,
                    "end": hi,
                    "unit": unit,
                    "value": value,
                    "quote": quote,
                    "qualified": bool(qualified),
                    "missing_year": unit == "calendar" and value.startswith("?"),
                    "status": "unverified",
                }
            )

    def fetch(self, *args, **kwargs):
        result = super().fetch(*args, **kwargs)
        for row in result["rows"]:
            row["observations"] = [dict(item) for item in self.postings[row["user"]]]
        return result


def graph_views(s, out):
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            yield FieldReader(out / "chains", graph)

"""Build paired requests from authorized, pre-encoded Hug-Mun inputs."""
import json
from pathlib import Path
import sys


def prepare(data, sections, rows):
    labels = {}
    for scope, parts in sections.items():
        assert len(parts) == 10 and all(parts)
        for i, part in enumerate(parts):
            for key in part:
                assert key not in labels
                labels[key] = (scope, f"{scope}Section{i}")
    for item in data["items"]:
        scope, item["section"] = labels.pop(item["id"])
        assert item["scope"] == scope
    assert not labels
    queries = []
    for i, row in enumerate(rows):
        q = data["queries"][row]
        scope = q["scope"]
        local = [dict(q, section=f"{scope}Section{j}", depth=4) for j in range(10)]
        whole = [dict(q, depth=40)]
        queries.extend(local + whole if i % 2 else whole + local)
    return dict(items=data["items"], queries=queries)


if __name__ == "__main__":
    source, split = map(Path, sys.argv[1:])
    indices = split / "original-indices.json"
    rows = json.loads(indices.read_text()) if indices.exists() else range(70)
    dataset = prepare(json.loads(source.read_text()), json.loads((split/"sections.json").read_text()), rows)
    assert len(dataset["queries"]) == 770
    json.dump(dataset, sys.stdout)

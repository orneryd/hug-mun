"""Post hoc placeholder audit. Read only literal strings and replacement names from pinned source."""

import ast
import sys
from pathlib import Path

from measure import save, sha

FILES = {
    "prompts.py": "81fe51ab2bcd7e8ad218b3a9a969a340c38d31f90ac2d93fa78a3bb890ba157b",
    "beam/main.py": "7134add9ad530a0c4e52fa6b74e375c0a3989a4e1a2877fe077dd0cc363c8dcb",
    "beam/ten_milion_pipeline.py": "2921a0d40916cd716c643ad56003156232fa0022f2a2387692ca6eb193dba1f1",
}


def audit(src, out):
    trees = {}
    for name, digest in FILES.items():
        assert sha(src / name) == digest
        trees[name] = ast.parse((src / name).read_text())
    templates = {
        x.targets[0].id: x.value.value
        for x in trees.pop("prompts.py").body
        if isinstance(x, ast.Assign)
        and isinstance(x.targets[0], ast.Name)
        and isinstance(x.value, ast.Constant)
    }
    rows = []
    for name, tree in trees.items():
        for x in sorted(
            (x for x in ast.walk(tree) if isinstance(x, ast.Assign)),
            key=lambda x: x.lineno,
        ):
            node = x.value
            pairs = []
            while (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "replace"
            ):
                pairs.append(node.args)
                node = node.func.value
            if not isinstance(node, ast.Name) or not node.id.startswith(
                (
                    "temporal_reasoning_probing_question_",
                    "event_ordering_probing_question_",
                )
            ):
                continue
            text = templates[node.id]
            assert len(pairs) == 2
            for old, new in reversed(pairs):
                assert new.id in ("bullet_texts", "chat_texts")
                text = text.replace(old.value, "MARKER_" + new.id)
            rows.append(
                {
                    "file": name,
                    "line": x.lineno,
                    "template": node.id,
                    "bullet_inserted": int("MARKER_bullet_texts" in text),
                    "turn_inserted": int("MARKER_chat_texts" in text),
                    "plural_remaining": int("<bullet_points>" in text),
                }
            )
    assert len(rows) == 12
    save(out / "templates.csv", rows)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))

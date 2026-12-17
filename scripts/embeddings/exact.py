"""Compare the observed dense search with exhaustive within-chat cosine."""

import numpy as np
from compare import MODELS, SPLITS, STUDY, read, score, write
from encode import lab, load, root, rows


def exhaustive(a, indices, q):
    docs = a[indices].astype(np.float64)
    query = a[q].astype(np.float64)
    sim = (docs @ query) / (np.linalg.norm(docs, axis=1) * np.linalg.norm(query))
    return np.argsort(-sim, kind="stable")[:40].tolist(), sim


def scan(split, model):
    folder = root / split
    a = np.load(folder / (model + ".npy"))
    table = list(rows(split))
    index = {key: j for j, (key, _, _) in enumerate(table[:-70])}
    sections = load(lab / "ordering" / split / "sections.json")
    observed = load(folder / model / "hits.json")
    for q, (_, scope, _) in enumerate(table[-70:]):
        positions = [index[k] for part in sections[scope] for k in part]
        assert all(table[j][1] == scope for j in positions)
        assert sum(c == scope for _, c, _ in table[:-70]) == len(positions)
        exact, sim = exhaustive(a, positions, q - 70)
        found = observed[q][2]
        gap = max(0.0, float(sim[exact[-1]] - min(sim[found])))
        yield {
            "split": split,
            "model": model,
            "q": q + 1,
            "found": found,
            "exact": exact,
            "overlap": len(set(exact) & set(found)),
            "gap": round(gap, 9),
        }


def main(out):
    scans = [r for s in SPLITS for m in MODELS for r in scan(s, m)]
    refs = {s: read(s, "references") for s in SPLITS}
    for r in scans:
        ref = refs[r["split"]][r["q"] - 1]
        r["ambiguous"] = int(ref["ambiguous"])
        for name in ("found", "exact"):
            r[name + "_hits"], r[name + "_complete"], _ = score(ref["groups"], set(r[name]))
    write(out, "exact.csv", scans)


if __name__ == "__main__":
    main(STUDY)

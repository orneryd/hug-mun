"""Post-lock opportunities for already aligned lines. Never used in selection."""

from collections import defaultdict

from clauses import csv_rows
from joint_assignment_citations import measure
from measure import save
from reader import load
from timeline_axes import keywords


def evidence(menu, groups, target):
    lookup = defaultdict(list)
    for t, _, _, body in menu:
        lookup["u" + str(t)].append(keywords(body))
    return measure(groups, [target], lookup, True)[1]


def audit(name, bank, groups, targets, canon, items):
    cited = {k for g in groups for option in g for k in option}
    lookup = {k: [keywords(x[2]) for x in bank[k]] for k in cited if k in bank}
    for i, target in enumerate(targets):
        matched = target in canon
        duplicate = targets.count(target) > 1 or canon.count(target) > 1
        row = {
            "name": name,
            "item": i + 1,
            "matched": int(matched),
            "duplicate": int(duplicate),
            "graph": measure(groups, [target], lookup, True)[1],
        }
        if matched and not duplicate:
            parent, rank, single, menu = items[canon.index(target)]
            row["picked"] = int(bool(single))
            for key, options in (
                ("parent", parent),
                ("rank", rank),
                ("single", single),
                ("menu", menu),
            ):
                row[key] = evidence(options, groups, target)
            assert row["rank"] <= row["menu"] and row["single"] <= row["menu"]
        else:
            row.update(
                dict.fromkeys(("picked", "parent", "rank", "single", "menu"), "")
            )
        yield row


def reachable(out, items):
    views = load(out / "relations.json")
    checks = []
    for r in csv_rows(out / "report-links.csv"):
        name = r["stage"] + "-" + r["report"]
        flags = views[name]["visible"]
        menus = items[name][0]
        row = {"name": name, "any": int("1" in flags.values())}
        for arm, menu in zip(("parent", "rank", "single", "menu"), menus, strict=True):
            row[arm] = int(any(flags[f"r{x[0]:02}"] == "1" for x in menu))
        assert row["menu"] <= row["any"] and row["single"] <= row["menu"]
        checks.append(row)
    save(out / "reachable.csv", checks)

"""Smaller delivery budgets on the exact recorded order."""

import json
from collections import Counter, defaultdict

from cursor import wire
from examples import NOTES
from grade_cursor import bootstrap
from grade_spans import delivered
from incident_cursor import deliver, grade, options
from incident_follow import propose
from measure import save
from reports import table

RATES = (10, 25, 50)


def limits(order, prices, total):
    used = i = 0
    for rate in RATES:
        while i < len(order) and (used + prices[order[i]]) * 100 <= total * rate:
            used += prices[order[i]]
            i += 1
        yield rate, set(order[:i]), used


class Prefixes:
    def __init__(self):
        self.sources = defaultdict(Counter)
        self.metrics = defaultdict(Counter)
        self.costs = defaultdict(Counter)
        self.hist = defaultdict(Counter)

    def inspect(
        self, scope, cap, base, paths, prices, total, need, choices, cat, panels
    ):
        results = {}
        for policy, pages in paths.items():
            order = base + [k for page in pages for k in page]
            for rate, seen, used in limits(order, prices, total):
                assert used * 100 <= rate * total and len(seen) < len(prices)
                self.costs[cap, rate, policy].update(
                    n=1,
                    bytes=used,
                    history=total,
                    opened=len(seen),
                    all_alternatives=int(
                        bool(choices) and all(x <= seen for x in choices)
                    ),
                    any_alternative=int(
                        bool(choices) and all(x & seen for x in choices)
                    ),
                )
                if not need:
                    continue
                hit = int(need <= seen)
                results[rate, policy] = hit
                for group in ("all", cat, scope.split("-")[0]):
                    self.sources[cap, rate, policy, group].update(
                        n=1,
                        complete=hit,
                        got=len(need & seen),
                        needed=len(need),
                        opened=len(seen),
                        bytes=used,
                    )
                for (v, m), panel in panels.items():
                    if panel:
                        got = sum(delivered(loc, seen, {}) for loc in panel.values())
                        self.metrics[cap, rate, policy, v, m].update(
                            n=1,
                            complete=int(got == len(panel)),
                            found=got,
                            targets=len(panel),
                        )
        if need:
            for rate in RATES:
                for other in ("fixed", "rank"):
                    self.hist[scope][cap, "wide_" + str(rate), other] += (
                        results[rate, "wide"] - results[rate, other]
                    )

    def finish(self, dest):
        dest.mkdir()
        save(
            dest / "sources.csv",
            [
                dict(cap=b, percent=x, policy=p, group=g, **d)
                for (b, x, p, g), d in self.sources.items()
            ],
        )
        save(
            dest / "details.csv",
            [
                dict(cap=b, percent=x, policy=p, version=v, metric=m, **d)
                for (b, x, p, v, m), d in self.metrics.items()
            ],
        )
        save(
            dest / "access.csv",
            [
                dict(cap=b, percent=x, policy=p, **d)
                for (b, x, p), d in self.costs.items()
            ],
        )
        bootstrap(self.hist, dest)


def report_limits(native, out):
    raw = table(NOTES / "reports.csv")
    rows = []
    for case in propose(native):
        src = case["source"]
        links = options(case)
        data, _ = deliver(raw, case, 10**7, "local")
        prices = {}
        for j, line in enumerate(data.splitlines()):
            item = json.loads(line)
            key = item[1][0] if not j else item[0][0]
            prices[key] = len(wire(item))
        assert len(prices) == 1 + len(links) and sum(prices.values()) == len(data)
        for cap in (512, 1024):
            first, _ = deliver(raw, case, cap, "local")
            order = [src] + [json.loads(line)[0][0] for line in first.splitlines()[1:]]
            for _ in range(4):
                left = 512
                for key, fee in prices.items():
                    if key not in order and fee <= left:
                        order.append(key)
                        left -= fee
            assert len(prices) == len(order)
            for rate, seen, used in limits(order, prices, len(data)):
                rows.append(
                    {
                        "stage": case["stage"],
                        "source": src,
                        "arm": "prefix_" + str(rate),
                        "cap": cap,
                        "overflow": src not in seen,
                        "bytes": used,
                        "decision": None,
                        "links": {k: links[k] for k in seen if k != src},
                    }
                )
    (out / "incidents.json").write_text(json.dumps(rows, sort_keys=True))
    grade(out)

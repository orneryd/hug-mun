"""The benchmark runner can see the catalog. A ranker sees only header matches."""

import json, subprocess
from contextlib import contextmanager


@contextmanager
def engine(binary):
    with subprocess.Popen(
        [str(binary), "-test.run=^TestCatalog$"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as p:
        try:

            def exchange(value):
                print(json.dumps(value), file=p.stdin, flush=True)
                if value == -1:
                    return
                for s in p.stdout:
                    if s.startswith("CHOICE "):
                        return json.loads(s[7:])
                    if "FAIL" in s or "panic:" in s:
                        print(s.strip())
                raise RuntimeError("reader exited")

            yield exchange
        finally:
            p.stdin.close()
            rest = p.stdout.read()
            if p.wait() != 0:
                raise RuntimeError(rest[-1500:])


def load(send, case):
    req = case["req"]
    text = "catalog " + case["question"] + " " + req["predicate"]
    pack = []
    for c in case["cards"]:
        bits = c["flags"]
        header = dict(flags=bits, owner=c["owner"])
        title = (
            "catalog " + c["owner"] + " " + (req["predicate"] if bits[2] else "other")
        )
        pack.append(
            dict(Title=title, Header=json.dumps(header), Record=json.dumps(c["row"]))
        )
    data = send(dict(Query=text, Cards=pack))
    assert {d["key"] for d in data} == {f"card{j}" for j in range(4)}
    return [dict(slot=int(d["key"][4:]), **json.loads(d["data"])) for d in data]


def read(send, index, menu, case):
    row = json.loads(send(index))
    assert row == case["cards"][menu[index]["slot"]]["row"]
    return row

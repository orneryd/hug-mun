"""A local parameterized JSONL client. The caller supplies only trusted query templates."""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def query(name):
    return (HERE / (name + ".cypher")).read_text().strip()


class DB:
    def __init__(self, exe, log):
        self.exe, self.log = exe, log

    def __enter__(self):
        self.err = self.log.open("wb")
        self.proc = subprocess.Popen(
            [str(self.exe.resolve())],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.err,
            text=True,
        )
        return self

    def send(self, request):
        self.proc.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        while line and not line.startswith('{"rows":'):
            self.err.write(line.encode())
            line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("See " + str(self.log))
        return json.loads(line)

    def run(self, q, params=None, **flags):
        result = self.send({"query": q, "params": params or {}, **flags})
        if result.get("error"):
            raise ValueError(result["error"])
        return result["rows"] or []

    def schema(self):
        for ddl in query("schema").split(";"):
            if ddl.strip():
                self.run(ddl)

    def __exit__(self, kind, *args):
        self.proc.stdin.close()
        self.proc.stdout.close()
        code = self.proc.wait()
        self.err.close()
        if code and kind is None:
            raise RuntimeError(code, self.log)

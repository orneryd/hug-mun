"""Create a fresh disposable metered fixture after the mixed-precision bridge build."""

import sys, subprocess, os
from pathlib import Path

root = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
src = root / "meter.go"
code = src.read_text()
for old, new, n in [
    ("copper lift", "pearl crane", 2),
    ("birch tram", "flint shuttle", 1),
    ("seed += 101", "seed += 353", 1),
]:
    assert code.count(old) == n
    code = code.replace(old, new)
if "--original" not in sys.argv:
    marker = "check(svc.BuildIndexes(ctx))"
    assert code.count(marker) == 1
    code = code.replace(
        marker,
        marker
        + """
    deadline := time.Now().Add(10*time.Second)
    for !svc.IsReady() || svc.BuildInProgress() {
        if time.Now().After(deadline) {panic("fixture index did not become ready")}
        time.Sleep(time.Millisecond)
    }
""",
    )
target = root / "citation.go"
target.write_text(code)
os.environ.update(GOWORK="off", GOFLAGS="-modfile=" + str(root / "graph/run.mod"))
for command in ("build", "vet"):
    args = ["go", command, "-mod=readonly", "-tags", "noui,nolocalllm,hugmunlive"]
    if command == "build":
        args += ["-o", root / "driver"]
    subprocess.run(
        args + [target], cwd=here.parents[1] / "evidence/heimdall-assistant", check=True
    )

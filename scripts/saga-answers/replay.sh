#!/bin/bash
# Run from Hug-Mun. Keep model checkout read-only. Paths must be absolute.
set -euo pipefail
umask 077
peer=$1
out=$2
mod=$3
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$peer" GOWORK=off GOMAXPROCS=3
mkdir -p "$out/work" "$out/original" "$out/changed"
for path in mlx4 qat1kd qat3kd gates.safetensors qat1kd-pool.safetensors qat3kd-pool.safetensors; do
    ln -s "$peer/work/$path" "$out/work/$path"
done
sed 's/for i := 0; i < count; i++/for i := 0; i < count + 7; i++/' "$peer/fixture/main.go" >"$out/changed.go"
cd evidence
go build -mod=readonly -modfile="$mod/run.mod" -tags noui,nolocalllm -o "$out/work/changed" "$out/changed.go"
cd "$out"
for variant in original changed; do
    if [[ $variant = original ]]; then ln -s "$peer/work/fixture" work/fixture
    else ln -sfn changed work/fixture; fi
    "$peer/.venv/bin/python" - "$variant" <<'PY'
import sys, grounded
from pathlib import Path
grounded.OUT = Path(sys.argv[1])
for model in ('qat1kd','mlx4','qat3kd'):
    grounded.compressed(model)
PY
done

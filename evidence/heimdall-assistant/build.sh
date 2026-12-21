#!/usr/bin/env bash
# Usage: bash build.sh /absolute/path/to/router-8.json /absolute/path/to/assistant.so
set -euo pipefail
model=$1
output=$2
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 - "$model" "$tmp" <<'PY'
import hashlib,json,sys,pathlib,re
data=pathlib.Path(sys.argv[1]).read_bytes()
tmp=pathlib.Path(sys.argv[2])
allowed=re.findall(r'const digest[28]\s*=\s*"([0-9a-f]{64})"',pathlib.Path("model.go").read_text())
if hashlib.sha256(data).hexdigest() not in allowed:
    raise SystemExit("Model checksum mismatch")
(tmp/"artifact.go").write_text("package main\nconst artifact = "+json.dumps(data.decode())+"\n")
(tmp/"overlay.json").write_text(json.dumps({"Replace":{str(pathlib.Path("artifact.go").resolve()):str(tmp/"artifact.go")}}))
PY
GOWORK=off go build -tags "${TAGS:-noui,nolocalllm}" -mod=readonly -overlay "$tmp/overlay.json" -buildmode=plugin -o "$output" .

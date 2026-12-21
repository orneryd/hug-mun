#!/bin/bash
# Run in a private, built copy of the pre-frozen external access fixture.
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
py=${1:?assistant python} dest=${2:?new external results folder} out=${3:?completed retrieval directory}
shasum -a 256 -c "$base/../../notes/ai-generated/word-bridges/external.sha256" >/dev/null
mkdir -p "$dest/baseline" "$dest/contrast"
"$py" "$base/exercise.py" "$dest/baseline"
"$py" "$base/exercise.py" "$dest/contrast" contrast-qat1kd
"$py" "$base/transfer.py" "$dest"
"$py" "$base/handoff.py" "$out"
"$py" "$base/resume_check.py" "$dest"

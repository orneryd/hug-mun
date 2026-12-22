#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 out=$2 py=$3 workers=$4
if [[ ! -d "$out/input" ]];then
    "$py" "$front/replies.py" "$s" "$out/input"
fi
mkdir -p "$out/frames"
seq 0 "$((workers-1))" | xargs -P "$workers" -n 1 bash -c '"$1/event-equivalence-v1/parse-env/bin/python" "$2/../action-rows/extract.py" "$3/input" "$3/frames" "$5" "$4"' _ "$s" "$front" "$out" "$workers" > "$out/parse.log"
(cd "$out";export LC_ALL=C;shasum -a 256 input/*.json frames/*.json >frames.sha)

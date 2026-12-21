#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
s=$1 db=$2 out=$3 py=$4 prior=$5 parsed=$6
bash graph.sh "$s" "$db" "$out" "$parsed"
bash police.sh "$s" "$py" "$prior" "$out"
bash disputes.sh "$out"
bash read.sh "$s" "$py" "$prior" "$out"
bash project.sh "$s" "$py" "$out"

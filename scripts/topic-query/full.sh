#!/bin/bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
s=$1 db=$2 out=$3 py=$4 qa=$5 control=$6 vectors=$7
bash "$dir/rebuild.sh" "$s" "$db" "$out" "$py" "$qa" "$control"
bash "$dir/run.sh" "$s" "$vectors" "$control" "$out" "$py"

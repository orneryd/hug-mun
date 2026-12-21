#!/bin/bash
set -euo pipefail
export LC_ALL=C
for name in primary exploratory;do
  if [[ "$name" == primary ]];then root=$1;else root=$2;fi
  (
    cd "$root"
    echo "$name"
    for dir in typed frames; do
      if [[ -d "$dir" ]];then
        (cd "$dir";shasum -a 256 *.json)|shasum -a 256|sed "s/  -$/  $dir-files/"
      fi
    done
    shasum -a 256 *.jsonl plans.json domains.json views.json *.csv
    if [[ -f request-verbs.json ]];then shasum -a 256 request-verbs.json;fi
  )
done

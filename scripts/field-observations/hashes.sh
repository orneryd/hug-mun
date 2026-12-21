#!/bin/bash
set -euo pipefail
(cd "$1" && shasum -a 256 fields.jsonl answers.jsonl views.json domains.json witness.json incident.csv controlled.csv police.csv clocks.csv raw-fiction.csv witness.csv score.csv detail.csv paired.csv flow.csv)
(cd "$1-follow" && shasum -a 256 pages.jsonl requests.jsonl follow.csv addresses.csv coverage.csv breakdown.csv capacity.csv lookup.csv)

#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$1"
shasum -a 256 actions.jsonl disputes.json domains.json views.json evidence.jsonl selected.jsonl *.csv

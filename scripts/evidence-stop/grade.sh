#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" stop_metrics.py "$1" "$3" "$4"

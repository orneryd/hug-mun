#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" grade_spans.py "$1" "$3" "$4"

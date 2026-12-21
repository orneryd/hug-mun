#!/bin/bash
source "$(dirname "$0")/env.sh"
"$1/event-equivalence-v1/parse-env/bin/python" "$d/parse_questions.py" "$2" "$3"

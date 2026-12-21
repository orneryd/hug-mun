#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" -c 'from select_links import ARMS; from grade_topics import run; import sys; from pathlib import Path; run(*map(Path,sys.argv[1:]),policies=ARMS)' "$1" "$3" "$5" "$4"
"$2" ../topic-pages/check_topics.py ../../notes/ai-generated/evidence-stop "$4" "$5"

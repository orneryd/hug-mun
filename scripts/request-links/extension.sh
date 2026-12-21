#!/bin/bash
# Separate exploratory replay, including re-ingestion and readback.
source "$(dirname "$0")/env.sh"
s=$1 py=$2 db=$3 native=$4 prior=$5 main=$6 old=$7 out=$8
bash ../topic-pages/hashes.sh "$main" "$old" | diff - ../../notes/ai-generated/topic-pages/hashes.txt
"$py" -c 'from align import build; import sys; from pathlib import Path; build(*map(Path,sys.argv[1:]),polite=True)' "$s" "$main" "$out"
bash native.sh "$db" "$native" "$out"
"$py" -c 'from select_links import scan; import sys; from pathlib import Path; scan(*map(Path,sys.argv[1:]),expanded=True)' "$s" "$native" "$prior" "$main" "$old" "$out"
"$py" -c 'from select_links import EXTRA; from grade_topics import run; import sys; from pathlib import Path; run(*map(Path,sys.argv[1:]),policies=EXTRA)' "$s" "$prior" "$out" "$main"
"$py" ../topic-pages/check_topics.py ../../notes/ai-generated/evidence-stop "$main" "$out"
"$py" reach.py "$s" "$out" "$out/reach.csv"

#!/bin/bash
# Inputs are a prepared private scratch directory, the earlier ranks and probes,
# an isolated spaCy interpreter and a new absolute output path.
set -euo pipefail
umask 077
unset PYTHONOPTIMIZE OPENAI_API_KEY ALLOW_LUNA
export GOMAXPROCS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
s=${1:?private scratch}
old=${2:?verified find-prior directory}
parser=${3:?absolute path to parser Python}
out=${4:?absolute path to new run}
[[ "$s" == /* && "$old" == /* && "$parser" == /* && "$out" == /* ]]
code=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$code/../.." && pwd)
notes="$root/notes/ai-generated"
doc="$notes/claim-paths"
export PYTHONPATH="$code/../find-prior:$code/../ledger-first"
mkdir "$out"
ln -s "$old/probe" "$out/probe"
ln -s "$old/native" "$out/native"
cd "$code"
python3 -m unittest test_links
python3 source_text.py "$s" "$notes" "$old" "$out"
"$parser" parse_local.py "$out"
"$parser" contrasts.py prepare "$notes" "$out"
"$parser" name_test.py prepare "$out"
"$parser" calendar_probe.py "$doc" "$out"
cmp "$doc/calendar-check.csv" "$out/calendar-check.csv"
python3 - "$doc" "$out" <<'PY'
from measure import sha
from clauses import csv_rows
from pathlib import Path
import sys
for row in csv_rows(Path(sys.argv[1])/"inputs.csv"):
    assert sha(Path(sys.argv[2])/row["file"])==row["sha256"]
PY
python3 contrasts.py run "$notes" "$out"
python3 contrasts.py score "$notes" "$out" "$doc"
python3 name_test.py run "$out" "$notes"
python3 name_test.py score "$out" "$notes" "$doc"
python3 vehicles.py run "$s" "$notes" "$out"
python3 vehicles.py score "$notes" "$out" "$doc"
for arm in primary focused reserved early rrf;do
    python3 collect.py "$s" "$notes" "$old" "$out" "$arm"
    cmp "$out/$arm/seal.csv" "$doc/$arm/seal.csv"
    python3 ../find-prior/packet.py "$s" "$notes" "$out/$arm"
    python3 ../find-prior/prior_score.py "$s" "$notes" "$out/$arm" "$doc/$arm"
    for f in summary paths pairs suite coverage changes;do
        cmp "$doc/$arm/$f.csv" "$out/$arm/$f.csv"
    done
done
python3 diagnose.py "$s" "$notes" "$out" "$doc"
python3 audit_paths.py "$notes/find-prior" "$doc" "$out"
for f in paired funnel missing controls control-scores names name-scores vehicles witness;do
    cmp "$doc/$f.csv" "$out/$f.csv"
done
cd "$root/evidence/identity"
export LEAN_PATH="$out"
lean -DwarningAsError=true -o "$out/ClaimPaths.olean" ClaimPaths.lean
lean -DwarningAsError=true CheckClaimPaths.lean > "$out/axioms.txt"
python3 check_proofs.py "$out/axioms.txt" ClaimPaths ClaimPaths 6

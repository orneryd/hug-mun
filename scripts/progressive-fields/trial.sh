#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 t=$3 p=$4 w=$5 out=$6 py=$7
mkdir "$out"
bash "$volume_dir/verify.sh" "$p/trial"
bash "$front/../exchange-reserve/verify.sh" "$x"
bash "$front/../entity-timelines/verify.sh" "$t"
"$py" "$progressive_dir/read_fields.py" "$s" "$x" "$t" "$p" "$out"
"$py" "$progressive_dir/field_reports.py" "$s" "$x" "$p" "$w" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 order/*.npz routing.csv incidents.json pairs.json view.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$progressive_dir/grade_progress.py" "$s" "$p" "$out"
"$py" "$progressive_dir/audit_fields.py" "$s" "$out"

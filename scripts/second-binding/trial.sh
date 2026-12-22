#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 t=$2 w=$3 x=$4 z=$5 prior=$6 src=$7 out=$8 py=$9
mkdir "$out"
bash "$front/verify.sh" "$src/trial" "$src"
bash "$front/../exchange-reserve/verify.sh" "$x"
bash "$front/../reply-frontier/verify.sh" "$z"
bash "$front/../question-event/verify.sh" "$prior"
ln -s "$x/walks" "$out/walks"
"$py" "$binding_dir/second_read.py" "$s" "$t" "$w" "$x" "$z" "$prior" "$src" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 depth/*.npz trace.json incidents.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$binding_dir/grade_binding.py" "$s" "$src" "$out"

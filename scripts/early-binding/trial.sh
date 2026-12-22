#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 t=$2 w=$3 x=$4 z=$5 prior=$6 src=$7 prev=$8 out=$9 py=${10}
mkdir "$out"
bash "$binding_dir/verify.sh" "$prev/trial" "$prev/panel"
bash "$front/verify.sh" "$src/trial" "$src"
bash "$front/../exchange-reserve/verify.sh" "$x"
bash "$front/../reply-frontier/verify.sh" "$z"
bash "$front/../question-event/verify.sh" "$prior"
ln -s "$x/walks" "$out/walks"
"$py" "$early_dir/reserve_roles.py" "$s" "$t" "$w" "$x" "$z" "$prior" "$src" "$prev" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 depth/*.npz trace.json incidents.json >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$early_dir/grade_early.py" "$s" "$prev" "$out"

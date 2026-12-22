#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 x=$2 z=$3 prior=$4 out=$5 py=$6
bash "$combined_dir/check.sh" "$py"
for pair in "exchange-reserve:$x" "reply-frontier:$z" "evidence-owner:$prior";do
    bash "$combined_dir/../${pair%%:*}/verify.sh" "${pair#*:}"
done
ln -s "$x/walks" "$out/walks"
"$py" "$combined_dir/combine_pages.py" "$s" "$x" "$z" "$prior" "$out"
(cd "$out";export LC_ALL=C; shasum -a 256 depth/*.npz >sealed.sha)

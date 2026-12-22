#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 t=$2 w=$3 x=$4 z=$5 prior=$6 base=$7 src=$8 out=$9 py=${10}
mkdir "$out"
(cd "$src";shasum -a 256 -c parse.sha)
bash "$erg_dir/../evidence-owner/check.sh" "$py"
"$py" -m unittest test_reader
for pair in "exchange-reserve:$x" "reply-frontier:$z" "question-event:$prior" "evidence-owner:$base";do
    bash "$erg_dir/../${pair%%:*}/verify.sh" "${pair#*:}"
done
ln -s "$x/walks" "$out/walks"
"$py" "$erg_dir/grammar_vote.py" "$src" "$s" "$t" "$w" "$x" "$z" "$prior" "$base" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 depth/*.npz >sealed.sha;shasum -a 256 -c sealed.sha >/dev/null)
"$py" "$erg_dir/score_grammar.py" "$s" "$prior" "$out"

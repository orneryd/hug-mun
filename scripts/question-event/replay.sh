#!/bin/bash
source "$(dirname "$0")/env.sh"
s=$1 t=$2 w=$3 x=$4 z=$5 u=$6 prior=$7 out=$8 py=$9
mkdir "$out"
bash "$d/proof.sh" "$out/lean"
bash "$d/parse.sh" "$s" "$x" "$out"
bash "$d/select.sh" "$s" "$x" "$z" "$u" "$prior" "$out" "$py"
bash "$d/police.sh" "$s" "$t" "$w" "$x" "$z" "$u" "$prior" "$out" "$py"
bash "$d/score.sh" "$s" "$prior" "$out" "$py"
bash "$d/probe.sh" "$s" "$out" "$py"
bash "$d/verify.sh" "$out"

#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 x=$2 z=$3 u=$4 prior=$5 admission=$6 out=$7 py=$8
bash "$d/../reply-frontier/verify.sh" "$z"
bash "$d/../reply-assertions/verify.sh" "$u"
bash "$d/../field-cover/verify.sh" "$prior"
(cd "$admission";shasum -a 256 -c ledger.sha >/dev/null)
source "$d/env.sh"
(cd "$d";"$py" -m unittest test_witness test_cover test_local test_contribution test_protect test_reserve)
ln -s "$x/walks" "$out/walks"
"$py" "$d/replay_beam.py" "$s" "$x" "$z" "$u" "$prior" "$admission/ledger" "$out"
(cd "$out";export LC_ALL=C;shasum -a 256 depth/*.npz >sealed.sha)

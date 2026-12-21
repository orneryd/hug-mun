#!/bin/bash
set -euo pipefail
umask 077
d=$(cd "$(dirname "$0")" && pwd)
s=$1 x=$2 out=$3 py=$4
bash "$d/../exchange-reserve/verify.sh" "$x"
source "$d/env.sh"
"$py" "$d/admission.py" "$s" "$x" "$out"
(cd "$out"; export LC_ALL=C; shasum -a 256 ledger/*.gz >ledger.sha)

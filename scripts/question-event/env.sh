set -euo pipefail
umask 077
d=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$d/../field-cover/env.sh"
export PYTHONPATH="$d/../field-cover:$PYTHONPATH"
export PYTHONPATH="$d:$d/../event-witness:$PYTHONPATH"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1

set -euo pipefail
chains=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$chains/../field-observations/env.sh"
cd "$chains"
export PYTHONPATH="$chains:$PYTHONPATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1

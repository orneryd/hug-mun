cd "$(dirname "${BASH_SOURCE[0]}")"
entity=$PWD
source ../evidence-hold/paths.sh
cd "$entity"
export PYTHONPATH="$entity/../claim-anchors:$PYTHONPATH" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1

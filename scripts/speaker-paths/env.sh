set -euo pipefail
speaker_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$speaker_dir/../event-routes/env.sh"
cd "$speaker_dir"
export PYTHONPATH="$speaker_dir:$PYTHONPATH:$speaker_dir/../size-study"

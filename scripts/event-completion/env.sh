#!/bin/bash
set -euo pipefail
umask 077
completion_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$completion_dir/../progressive-fields/env.sh"
export PYTHONPATH="$completion_dir:$PYTHONPATH"

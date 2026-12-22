#!/bin/bash
set -euo pipefail
umask 077
joint_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$joint_dir/../weighted-paths/env.sh"
export PYTHONPATH="$joint_dir:$PYTHONPATH"

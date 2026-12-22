#!/bin/bash
set -euo pipefail
umask 077
activity_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$activity_dir/../event-completion/env.sh"
export PYTHONPATH="$activity_dir:$PYTHONPATH"

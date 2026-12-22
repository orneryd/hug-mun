#!/bin/bash
set -euo pipefail
umask 077
binding_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$binding_dir/../event-frontier/env.sh"
export PYTHONPATH="$binding_dir:$PYTHONPATH"

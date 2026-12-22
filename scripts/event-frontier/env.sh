#!/bin/bash
set -euo pipefail
umask 077
front=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$front/../erg-reader/env.sh"
export PYTHONPATH="$front:$PYTHONPATH"

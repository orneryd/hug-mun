#!/bin/bash
set -euo pipefail
umask 077
facet_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$facet_dir/../early-binding/env.sh"
export PYTHONPATH="$facet_dir:$PYTHONPATH"

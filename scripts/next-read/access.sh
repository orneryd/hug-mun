#!/bin/bash
# Execute from the private assistant fixture directory.
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
notes="$base/../../notes/ai-generated"
grep -v '  access_host.py$' "$notes/word-bridges/external.sha256"|shasum -a 256 -c - >/dev/null
shasum -a 256 -c "$notes/next-read/models.sha256" >/dev/null
"$1" "$base/check_selector.py" "$2"

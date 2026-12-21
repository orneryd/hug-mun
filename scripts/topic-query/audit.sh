#!/bin/bash
source "$(dirname "$0")/../mention-calendar/env.sh"
cd ../topic-query
"$3" remaining.py "$1" "$2"

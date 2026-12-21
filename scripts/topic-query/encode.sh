#!/bin/bash
source "$(dirname "$0")/../mention-calendar/env.sh"
"$2" ../topic-query/encode.py "$1" "$PWD/../../notes/ai-generated" "$3"

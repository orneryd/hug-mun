#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" exchange.py "$1" "$3"

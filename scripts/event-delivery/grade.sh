#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" incident_events.py "$1" "$3" "$4"
"$2" evaluate_events.py "$1" "$4"

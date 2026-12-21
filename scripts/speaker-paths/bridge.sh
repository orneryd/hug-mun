#!/bin/bash
source "$(dirname "$0")/env.sh"
PYTHONPATH="$speaker_dir/../size-study:$PYTHONPATH" "$1" read_projection.py "$2" "$3"
PYTHONPATH="$speaker_dir/../size-study:$PYTHONPATH" "$1" contract_panel.py "$3"

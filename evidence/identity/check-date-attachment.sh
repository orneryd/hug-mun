#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${LEAN_PATH:?Set LEAN_PATH to a private build directory}"
lean -DwarningAsError=true -o "$LEAN_PATH/DateAttachment.olean" DateAttachment.lean
lean -DwarningAsError=true DateAttachmentMain.lean
lean -DwarningAsError=true CheckDateAttachment.lean > "$LEAN_PATH/date-attachment.txt"
python3 check_proofs.py "$LEAN_PATH/date-attachment.txt" DateAttachment DateAttachment 9

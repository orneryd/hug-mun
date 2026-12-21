"""Additional control. Train the Qwen head on the same curriculum as both native candidates."""

from learn import examples
import qwen
from pathlib import Path
import sys, shutil

gguf, out, stage = sys.argv[1:]
root = Path(out)
matched = root / "matched"
matched.mkdir(exist_ok=True)
qwen.curriculum = examples
if stage == "predict":
    shutil.copy(root / "inputs.json", matched)
with qwen.server(gguf, matched, "adapter"):
    if stage == "fit":
        qwen.fit(matched)
    elif stage == "predict":
        qwen.predict(matched, "adapter")
        shutil.copy(matched / "adapter.json", root / "matched.json")
    else:
        raise ValueError(stage)

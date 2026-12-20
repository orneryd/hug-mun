"""Local bidirectional inference. The model has no access to labels or row IDs."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


def infer(model, path, out):
    tokenizer_path = model / "tokenizer.json"
    weights = model / "model_qint8_arm64.onnx"
    assert (
        hashlib.sha256(weights.read_bytes()).hexdigest()
        == "ef41fe8474f6070373f97fbe8362461d55108f387723280fcdb64f8015133db2"
    )
    assert (
        hashlib.sha256(tokenizer_path.read_bytes()).hexdigest()
        == "5124ef2ead1a10a717703bc436de7f353da76d6340e4587719b42b1693707964"
    )
    tok = Tokenizer.from_file(str(tokenizer_path))
    tok.no_padding()
    tok.no_truncation()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 3
    opts.inter_op_num_threads = 1
    sess = ort.InferenceSession(str(weights), opts, providers=["CPUExecutionProvider"])
    assert [x.name for x in sess.get_inputs()] == ["input_ids", "attention_mask"]
    pairs = json.loads(path.read_text())
    predictions = [None] * len(pairs)
    inputs = [tok.encode(a, b).ids for a, b in pairs]
    indices = sorted(range(len(inputs)), key=lambda i: len(inputs[i]))
    for j in range(0, len(indices), 16):
        block = [i for i in indices[j : j + 16] if len(inputs[i]) <= 512]
        if not block:
            break
        ids = np.full(
            (len(block), len(inputs[block[-1]])),
            tok.token_to_id("[PAD]"),
            dtype=np.int64,
        )
        mask = np.zeros_like(ids)
        for n, i in enumerate(block):
            ids[n, : len(inputs[i])] = inputs[i]
            mask[n, : len(inputs[i])] = 1
        logits = sess.run(None, {"input_ids": ids, "attention_mask": mask})[0]
        assert logits.shape == (len(block), 3) and np.isfinite(logits).all()
        for i, v in zip(block, logits, strict=True):
            predictions[i] = int(v.argmax())
        if j % 1024 == 0:
            print(j, len(indices), flush=True)
    assert all(
        (p is None) == (len(ids) > 512)
        for ids, p in zip(inputs, predictions, strict=True)
    )
    out.write_text(json.dumps(predictions))
    print(len(predictions), predictions.count(None), "over length")


if __name__ == "__main__":
    infer(*map(Path, sys.argv[1:]))

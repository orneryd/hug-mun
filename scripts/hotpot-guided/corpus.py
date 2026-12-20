import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


def model(name):
    tok = Tokenizer.from_file(name + "/tokenizer.json")
    tok.enable_truncation(256)
    tok.enable_padding()
    config = ort.SessionOptions()
    config.intra_op_num_threads = 4
    s = ort.InferenceSession(
        name + "/model_qint8_arm64.onnx", config, providers=["CPUExecutionProvider"]
    )

    def predict(items):
        batch = tok.encode_batch(items)
        x = {
            k: np.array([getattr(b, n) for b in batch], np.int64)
            for k, n in [
                ("input_ids", "ids"),
                ("attention_mask", "attention_mask"),
                ("token_type_ids", "type_ids"),
            ]
        }
        h = s.run(None, x)[0]
        if h.ndim == 2:
            return h[:, 0]
        mask = x["attention_mask"].astype(np.float32)[..., None]
        v = (h * mask).sum(1)
        return v / np.linalg.norm(v, axis=1, keepdims=True).clip(min=1e-9)

    return predict

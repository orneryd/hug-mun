set -eu
uv venv --python 3.12 venv
uv pip install --python venv/bin/python numpy==2.5.5 tokenizers==0.22.2 onnxruntime==1.32.0 pyarrow==26.0.1
mkdir -p sentence-transformers
for f in tokenizer.json onnx/model_qint8_arm64.onnx;do curl -fsSL --retry 2 "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/$f" -o "sentence-transformers/${f##*/}";done
curl -fsSL --retry 2 'https://huggingface.co/datasets/hotpotqa/hotpot_qa/resolve/1908d6afbbead072334abe2965f91bd2709910ab/distractor/validation-00000-of-00001.parquet' -o hotpot.parquet
shasum -a 256 -c "$(dirname "$0")/inputs.sha256"

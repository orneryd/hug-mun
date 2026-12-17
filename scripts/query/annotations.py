"""Count annotation fields without reinterpreting sources or changing scores."""
import ast
from pathlib import Path
import sys
from questions import strip_format
from check_source import HASHES
from hashlib import sha256


def describe(question):
    raw = question["source_chat_ids"]
    nested = sum(isinstance(item, list) for item in raw)
    shape = "nested" if nested == len(raw) else "mixed" if nested else "flat"
    return dict(requested=strip_format(question["question"])[1],
                total_mentions=question["total_mentions"], ordering=len(question["ordering_tested"]),
                rubric=len(question["rubric"]), references=len(question["conversation_references"]),
                groups=len(raw), shape=shape)


def audit(split, source):
    if sha256(source.read_bytes()).hexdigest() != HASHES[split]:
        raise ValueError("unexpected BEAM revision")
    import pyarrow.parquet as pq
    examples = pq.read_table(source, columns=["probing_questions"]).to_pylist()
    questions = [q for row in examples
                 for q in ast.literal_eval(row["probing_questions"])["event_ordering"]]
    if len(questions) != 70:
        raise ValueError("unexpected question count")
    return [dict(split=split, q=i, **describe(q)) for i, q in enumerate(questions, 1)]


if __name__ == "__main__":
    from score import write
    a, b, out = map(Path, sys.argv[1:])
    write(out, "annotations.csv", audit("500K", a)+audit("1M", b))

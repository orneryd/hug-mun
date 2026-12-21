"""Post-hoc formatting diagnostic. Never accept a second record or changed value."""

from compare import fixtures, Path, sys, json, re


def strip_label(text, name):
    text = text.strip()
    if text.startswith("**") and text.endswith("**"):
        text = text[2:-2].strip()
    return re.sub(r"^" + re.escape(name) + r":\s*", "", text, count=1, flags=re.I)


def count(cases, rows):
    exact = both = wrong = mixed = extra = 0
    for case, pair in zip(cases, rows, strict=True):
        key, value = case["lines"][0].split(": ")
        other = case["lines"][1].split(": ")[1]
        v, c = value.split(" [")
        x, y = other.split(" [")
        accepted = []
        for r in pair:
            raw = r["copy"]["text"].strip()
            text = strip_label(raw, key)
            accepted.append(text == value)
            exact += text == value
            extra += text == value and text != raw
            wrong += text == other
            mixed += text in [v + " [" + y, x + " [" + c]
        both += all(accepted)
    return [both, exact, extra, wrong, mixed]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    cases = json.loads((fixtures / "binding.json").read_text())
    print("model,formatted_both,formatted_single,additional_single,opposite,mixed")
    for arm in ("mixed", "q4", "q6", "q8", "base", "vocab", "ffn"):
        d = json.loads((root / f"result-{arm}.json").read_text())
        print(arm, *count(cases, d["cases"]), sep=",")

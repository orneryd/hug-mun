"""Run separately with the pinned parser and SQLite FTS5 enabled."""
import spacy
from extract import extract
from prepare import check, normalize

nlp = spacy.load("en_core_web_sm")
assert nlp.meta["version"] == "3.8.0"
assert normalize(["Bicycles. Racing!", ""]) == ["bicycl race", ""]
cases = [
    ("Alex drove a truck to Paris on Monday.", "Alex drove truck Paris Monday"),
    ("I did not meet Ada in London.", "I did not meet Ada London"),
    ("Tomorrow I might visit Toronto.", "Tomorrow I might visit Toronto"),
    ("Blue skies.", "Blue skies."),
    ("The flight was cancelled in Miami on Friday.", "flight was cancelled Miami Friday"),
    ("Nora called Ben. Will Jay visit Rome? Nina left Tuesday.", "Nora called Ben Nina left Tuesday"),
]
for text, expected in cases:
    record = extract(nlp(text))
    roles = check(text, record)
    assert record["text"] == expected
    print(record["text"], sorted(roles))

package main

import (
	"encoding/json"
	"path/filepath"
	"slices"
	"sort"
	"testing"
)

func frozenParses(t *testing.T, root, name string, in earlierGraph, totals map[string]int) parseIndex {
	var old struct{ Reports []body }
	var parsed map[string]json.RawMessage
	readData(t, filepath.Join(root, "main", "input", name+".json"), &old)
	readData(t, filepath.Join(root, "parsed", name+".json"), &parsed)
	if len(parsed) != len(in.Reports) || len(old.Reports) != len(parsed) {
		t.Fatal(name, "stale parse")
	}
	var records []parseRecord
	for i, r := range in.Reports {
		if old.Reports[i] != r {
			t.Fatal(name, "changed input", i)
		}
		v, e := decodeParse(r.ID, r.Text, parsed[r.ID])
		if e != nil {
			t.Fatal(name, r.ID, e)
		}
		records = append(records, v)
		if len(v.Predicates) > 0 {
			totals["reportsWithVerb"]++
		}
		for _, p := range v.Predicates {
			totals["predicates"]++
			if p.Actor != "" && p.Object != "" {
				totals["bothArguments"]++
			}
			if p.Use != "" {
				totals[p.Use]++
				if p.Use == "schedule change candidate" || p.Use == "correction candidate" {
					if len(p.Flags) == 0 {
						totals[p.Use+" without flags"]++
					}
					if p.Object != "" {
						totals[p.Use+" with object"]++
						if len(p.Flags) == 0 && p.Actor != "" {
							totals[p.Use+" both heads without flags"]++
						}
					}
				}
			}
		}
	}
	return indexParses(records)
}

// Decode import writes, check every projection against the pinned extractor,
// reconstruct the co-visible candidates and compare both actual read orders.
func verifySyntax(t *testing.T, key string, detail row, base []row, imported row, q string, load func(row) []row) ([]string, []row) {
	t.Helper()
	b, e := readBank()
	if e != nil {
		t.Fatal(e)
	}
	query, e := b.parse("question", q)
	{
		var got parseRecord
		data, _ := json.Marshal(detail["question"])
		if e != nil || json.Unmarshal(data, &got) != nil || digest(got) != digest(query) {
			t.Fatal(key, "query parse")
		}
	}
	texts := map[string]string{}
	var records []parseRecord
	for _, v := range imported["writes"].([]any) {
		w := v.(row)
		params := w["params"].(row)
		id := text(params["key"])
		switch w["kind"] {
		case "insert":
			texts[id] = params["text"].(string)
		case "parse":
			rec, e := b.parse(id, texts[id])
			if e != nil {
				t.Fatal(e)
			}
			var got parseRecord
			if json.Unmarshal([]byte(text(params["projection"])), &got) != nil || digest(rec) != digest(got) {
				t.Fatal(key, "projection")
			}
			records = append(records, got)
		}
	}
	if len(records) != len(texts) {
		t.Fatal(key, "missing parse")
	}
	if target(q) != "" {
		if detail["indexHash"] != nil || detail["comparisonRead"] != nil {
			t.Fatal(key, "cross-report")
		}
		return messageOrder(base), base
	}
	sort.Slice(records, func(i, j int) bool { return records[i].ID < records[j].ID })
	if digest(records) != detail["indexHash"] || detail["query"] != listParses {
		t.Fatal(key, "database read")
	}
	lex, syn := indexParses(records).selectMore(query, base)
	if digest(lex) != digest(detail["lexical"]) || digest(syn) != digest(detail["parsed"]) || len(lex) != len(syn) {
		t.Fatal(key, "ranking")
	}
	pool := map[string]row{}
	if len(syn) > 0 {
		for _, r := range load(detail["comparisonRead"].(row)) {
			pool[text(r["source"])] = r
		}
	}
	l, e := extend(base, rankedRows(t, pool, lex))
	if e != nil {
		t.Fatal(e)
	}
	s, e := extend(base, rankedRows(t, pool, syn))
	if e != nil {
		t.Fatal(e)
	}
	return messageOrder(l), s
}

func TestDependencyBounds(t *testing.T) {
	valid := json.RawMessage(`[[0,10,4,8,"like",[0,3],[9,10],["modal_cue"]]]`)
	v, e := decodeParse("a", "Zoë like B", valid)
	if e != nil || len(v.Predicates) != 1 || v.Predicates[0].Actor != "Zoë" || v.Predicates[0].Object != "B" || !slices.Contains(v.Predicates[0].Flags, "modal_cue") {
		t.Fatal(v, e)
	}
	for _, raw := range []json.RawMessage{nil, json.RawMessage("null"), json.RawMessage("[[1]]"), valid} {
		if _, e := decodeParse("a", "short", raw); e == nil {
			t.Fatal("bad offset")
		}
	}
	if _, e := parseRows([]row{{"source": "a", "owner": "b", "projection": "{}"}}); e == nil {
		t.Fatal("crossed owners")
	}
}
func TestMatchedExpansion(t *testing.T) {
	var rows []parseRecord
	for _, id := range []string{"c", "a", "b"} {
		rows = append(rows, parseRecord{ID: id, Words: []string{"alpha"}})
	}
	rows[0].Predicates = []predicate{{Lemma: "move", Object: "visit", Flags: []string{"negative_cue"}}}
	query := parseRecord{Words: []string{"alpha"}, Predicates: []predicate{{Lemma: "move", Object: "visit"}}}
	l, s := indexParses(rows).selectMore(query, []row{{"source": "b"}})
	if !slices.Equal(l, []string{"a", "c"}) || !slices.Equal(s, []string{"c", "a"}) {
		t.Fatal(l, s)
	}
}

func TestProtectedMatches(t *testing.T) {
	var records []parseRecord
	for i := 0; i < 16; i++ {
		records = append(records, parseRecord{ID: string(rune('a' + i)), Words: []string{"bike"}})
	}
	records[15].Predicates = []predicate{{Lemma: "reschedule"}}
	index := indexParses(records)
	q := parseRecord{Words: []string{"bike"}, Predicates: records[15].Predicates}
	first := []row{{"source": "a"}}
	lex, syn := index.selectMore(q, first)
	left, right := index.rankMore(q, first, true)
	if len(lex) != 12 || syn[0] != "p" || len(left) != 13 || len(right) != 13 ||
		!slices.Equal(left[:12], lex) || !slices.Equal(right[:12], lex) || left[12] != "n" || right[12] != "p" {
		t.Fatal(lex, syn, left, right)
	}
}

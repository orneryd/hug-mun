//go:build storykeys

package storykeys

import (
	"encoding/csv"
	"os"
	"path/filepath"
	"slices"
	"testing"
	"unicode/utf8"
)

const blind = "../../notes/ai-generated/blind-stories"

func blindMarks(t *testing.T, name string, rows []passage) []report {
	t.Helper()
	f, e := os.Open(filepath.Join(blind, name+".tsv"))
	must(e)
	defer f.Close()
	reader := csv.NewReader(f)
	reader.Comma = '\t'
	reader.FieldsPerRecord = 7
	lines, e := reader.ReadAll()
	must(e)
	if len(lines) != len(rows)/2+1 || len(rows)%2 != 0 {
		t.Fatal("incomplete exchange map")
	}
	var ms []mark
	for i, cols := range lines[1:] {
		p, reply := rows[2*i], rows[2*i+1]
		lo, hi := number(cols[5]), number(cols[6])
		if cols[0] != p.Key || p.Speaker != "user" || reply.Speaker != "assistant" || reply.Tick != p.Tick+1 || lo < 0 || hi <= lo || hi > int64(len(p.Text)) || !utf8.ValidString(p.Text[lo:hi]) {
			t.Fatal("invalid exchange", p.Key)
		}
		m := mark{ID: "claim-" + p.Key, Source: p.Key, Entity: cols[1], Event: cols[2], Role: cols[3], Anchor: p.Text[lo:hi], Precision: "unknown"}
		if cols[4] != "-" {
			m.Precision = "day"
			m.Time = cols[4]
		}
		ms = append(ms, m)
	}
	rs, e := bind(rows, ms)
	must(e)
	return rs
}

// Each annotation is a new isolated graph. Only source text and questions enter search.
// Run the same Cypher over every topic independently of which ones search discovers.
func TestBlindSearch(t *testing.T) {
	dir := os.Getenv("STORY_DIR")
	if dir == "" || os.Getenv("BLIND_RUN") != "1" {
		t.Skip("requires frozen inputs")
	}
	for _, suffix := range []string{"05", "14"} {
		name := "100K-" + suffix
		rows := sources(dir, name)
		for _, who := range []string{"A", "B"} {
			key := who + suffix
			t.Run(key, func(t *testing.T) {
				rs := blindMarks(t, key, rows)
				g := build(t, dir, name, rows, rs)
				byTopic := map[string][]report{}
				for _, r := range rs {
					byTopic[r.Claim.Entity] = append(byTopic[r.Claim.Entity], r)
				}
				if len(g.streams) != len(byTopic) {
					t.Fatal("missing scope")
				}
				var topics []string
				for k := range byTopic {
					topics = append(topics, k)
				}
				slices.Sort(topics)
				for _, topic := range topics {
					q := query{Entity: topic, Event: "*", Role: "*", Cutoff: 999}
					got := g.selectClaims(q, "none")
					verified := read(g.open(topic, q.Cutoff), g.ctx)
					if encode(got) != encode(byTopic[topic]) || encode(verified) != encode(got) {
						t.Fatal("membership mismatch", topic)
					}
				}
				g.retrieval(t, dir, name, rows, rs)
				for _, ext := range []string{".search", ".trace"} {
					must(os.Rename(filepath.Join(dir, name+ext), filepath.Join(dir, key+ext)))
				}
				t.Log(len(rs), "exchanges", len(topics), "topics")
			})
		}
	}
}

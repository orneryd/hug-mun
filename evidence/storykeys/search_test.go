//go:build storykeys

package storykeys

import (
	"encoding/json"
	"slices"
	"testing"
)

const visibleReplies = `MATCH (m:Passage) WHERE m.key IN $keys AND m.replyTick > 0 AND m.replyTick <= $cutoff
RETURN m.key AS parent,m.reply AS body`

func (g *graph) attach(rs []report, cutoff int64) {
	if len(rs) == 0 {
		return
	}
	var keys []any
	for _, r := range rs {
		keys = append(keys, r.Claim.Source)
	}
	for _, row := range g.run(visibleReplies, props{"keys": keys, "cutoff": cutoff}) {
		var p passage
		must(json.Unmarshal([]byte(row[1].(string)), &p))
		for i, r := range rs {
			if row[0] == r.Claim.Source {
				if p.Scope != r.Passage.Scope || p.Tick != r.Passage.Tick+1 || p.Tick > cutoff || p.Speaker != "assistant" || p.SHA256 != hash([]byte(p.Text)) {
					panic("reply mismatch")
				}
				rs[i].Reply = &p
			}
		}
	}
}

const retrieve = `CALL db.retrieve($request) YIELD node,search_method,fallback_triggered
RETURN node.key AS source,elementId(node) AS start,search_method,fallback_triggered`
const scopes = `MATCH (a:Topic)-[:REPORT]->(m:Passage) WHERE m.key IN $keys RETURN DISTINCT a.key AS topic ORDER BY topic`
const deliver = `MATCH (m:Passage) WHERE m.key IN $keys RETURN m.key AS source,m.content AS quote,m.replyKey AS response,m.reply AS body ORDER BY source`

type result struct {
	Flat, Direct, Guided, Sealed, Equal []string
	Walks, Empty, Streams               int
}

func (g *graph) retrieve(q, start string, n int64) [][]any {
	v := g.vectors[hash([]byte(q))]
	if len(v) != 1024 {
		panic("missing question vector")
	}
	req := props{"types": []any{"Passage"}, "embedding": v, "query": q, "limit": n, "rrfK": int64(60), "minSimilarity": 0.0, "minRRFScore": 0.0, "fallbackEnabled": false, "rerankEnabled": false}
	if start != "" {
		req["guided"] = props{"startId": start, "type": "SHARES_TOPIC", "direction": "both", "width": int64(16), "pool": int64(64), "maxDepth": int64(2)}
	}
	hits := g.run(retrieve, props{"request": req})
	for _, r := range hits {
		if r[2] != "rrf_hybrid" || r[3] != false {
			panic("unexpected search")
		}
	}
	return hits
}
func add(keys []any, key any) []any {
	if !slices.Contains(keys, key) {
		return append(keys, key)
	}
	return keys
}

func (g *graph) delivery(t *testing.T, rows []passage) func([]any) []string {
	src := map[string]string{}
	for _, p := range rows {
		src[p.Key] = p.Text
	}
	return func(keys []any) []string {
		var out []string
		bodies := g.run(deliver, props{"keys": keys})
		if len(bodies) != len(keys) {
			t.Fatal("missing passage")
		}
		for _, r := range bodies {
			id := r[0].(string)
			if src[id] != r[1] {
				t.Fatal("source bytes")
			}
			out = append(out, id)
			if r[2] != "" {
				var p passage
				must(json.Unmarshal([]byte(r[3].(string)), &p))
				if p.Key != r[2] || p.Text != src[p.Key] {
					t.Fatal("reply bytes")
				}
				out = append(out, p.Key)
			}
		}
		return out
	}
}

// Final-history search only. Historical requests use the cutoff-bound queries.
func (g *graph) retrieval(t *testing.T, dir, name string, rows []passage, rs []report) {
	var qs []string
	if name == "fiction" {
		qs = []string{"What colors were reported near Birch?", "What was seen at Canal?", "When did the report about the Old Mill arrive?"}
	} else {
		load(dir, name+".questions", &qs)
	}
	fetch := g.delivery(t, rows)
	var results []result
	for _, q := range qs {
		var res result
		seeds := g.retrieve(q, "", 6)
		if len(seeds) == 0 {
			t.Fatal("no seeds")
		}
		var keys []any
		for _, r := range seeds {
			keys = add(keys, r[0])
		}
		res.Flat = fetch(keys)
		expand := func(seed []any) ([]any, int) {
			extended := slices.Clone(seed)
			hits := g.run(scopes, props{"keys": seed})
			for _, k := range hits {
				for _, r := range read(g.open(k[0].(string), 999), g.ctx) {
					extended = add(extended, r.Claim.Source)
				}
			}
			return extended, len(hits)
		}
		direct, _ := expand(keys)
		res.Direct = fetch(direct)
		for _, s := range seeds[:min(2, len(seeds))] {
			hits := g.retrieve(q, s[1].(string), 6)
			res.Walks++
			if len(hits) == 0 {
				res.Empty++
			}
			for _, r := range hits {
				keys = add(keys, r[0])
			}
		}
		res.Guided = fetch(keys)
		keys, res.Streams = expand(keys)
		res.Sealed = fetch(keys)
		var equal []any
		for _, r := range g.retrieve(q, "", int64(len(keys))) {
			equal = add(equal, r[0])
		}
		res.Equal = fetch(equal)
		results = append(results, res)
	}
	save(dir, name+".search", results)
	if name == "fiction" {
		for _, r := range rs {
			for _, cut := range []int64{r.Passage.Tick, 31, 999} {
				visible := read(g.open(r.Claim.Entity, cut), g.ctx)
				var expected []report
				for _, m := range rs {
					if m.Claim.Entity == r.Claim.Entity && m.Passage.Tick <= cut {
						expected = append(expected, m)
					}
				}
				if encode(visible) != encode(expected) {
					t.Fatal("receipt coverage", r.Claim.ID, cut)
				}
			}
		}
	}
}

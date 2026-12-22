package main

import (
	"errors"
	"fmt"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"os"
	"regexp"
	"sort"
)

// Exact identifier candidates come from the question alone. Only the caller's
// database can establish whether a source with that key exists.
var address = regexp.MustCompile(`[\pL\pN_-]+`)

const byKey = `MATCH (m:Statement)
WHERE m.key IN $terms AND m.seq <= $cutoff
RETURN m.key AS source, m.seq AS seq ORDER BY seq, source`

const ranked = `CALL db.retrieve($request)
YIELD node, vector_rank, bm25_rank, rrf_score, search_method, fallback_triggered
RETURN node.key AS source, elementId(node) AS start, node.seq AS seq,
       vector_rank, bm25_rank, rrf_score, search_method, fallback_triggered`
const earlier = `MATCH ()-[seed:REPORTED]->(m:Statement {key:$key})
MATCH EDGE(seed)<-[path:NEXT_REPORT*1..12]-EDGE(other)
WHERE other.seq <= $cutoff
RETURN other.source AS source, other.seq AS seq, size(path) AS hops`
const later = `MATCH ()-[seed:REPORTED]->(m:Statement {key:$key})
MATCH EDGE(seed)-[path:NEXT_REPORT*1..12]->EDGE(other)
WHERE other.seq <= $cutoff
RETURN other.source AS source, other.seq AS seq, size(path) AS hops`
const evidence = `MATCH (s:Speaker)-[r:REPORTED]->(m:Statement)
WHERE m.key IN $keys AND r.seq <= $cutoff
RETURN m.key AS source, r.seq AS seq, s.name AS speaker, m.recorded AS recorded,
 m.content AS quote, m.replyKey AS replySource, m.reply AS reply
ORDER BY seq, source`

type call struct {
	Statement string `json:"statement"`
	Params    row    `json:"params"`
	Rows      []row  `json:"rows"`
}

func (s session) run(stmt string, args row) (call, error) {
	rows, e := s.query(stmt, args)
	if e != nil {
		return call{}, fmt.Errorf("%s: %w", stmt, e)
	}
	return call{stmt, args, rows}, nil
}
func intersect(guided []row, paths ...[]row) []string {
	seen := map[string]bool{}
	for _, rows := range paths {
		for _, r := range rows {
			seen[text(r["source"])] = true
		}
	}
	var keys []string
	for _, r := range guided {
		k := text(r["source"])
		if k != "" && seen[k] {
			keys = append(keys, k)
			delete(seen, k)
		}
	}
	sort.Strings(keys)
	return keys
}
func (p *dials) search(c h.ActionContext) (*h.ActionResult, error) {
	s, err := p.open(c, false)
	if err != nil {
		return nil, err
	}
	q := text(c.Params["question"])
	if q == "" || len(q) > 4096 {
		return nil, errors.New("invalid question")
	}
	cutoff := 1 << 30
	if v, ok := c.Params["cutoff"]; ok {
		cutoff, err = number(v)
		if err != nil || cutoff < 0 {
			return nil, errors.New("invalid cutoff")
		}
	}
	vec, e := embed(c.Context, []string{q})
	if e != nil {
		return nil, e
	}
	request := func(seed string) row {
		req := row{"query": q, "embedding": vec[0], "types": []any{"Statement"}, "limit": int64(6), "minRRFScore": 0.0, "minSimilarity": 0.0, "fallbackEnabled": false, "rerankEnabled": false, "rrfK": int64(60)}
		if seed != "" {
			req["guided"] = row{"startId": seed, "type": "SHARES_TERM", "direction": "both", "maxDepth": int64(2), "width": int64(16), "pool": int64(64)}
		}
		return row{"request": req}
	}
	initial, e := s.run(ranked, request(""))
	if e != nil {
		return nil, e
	}
	keys := []string{}
	kept := map[string]bool{}
	add := func(k string) {
		if k != "" && !kept[k] {
			keys = append(keys, k)
			kept[k] = true
		}
	}
	for _, r := range initial.Rows {
		n, e := number(r["seq"])
		if e != nil || n > cutoff {
			return nil, errors.New("out of scope initial result")
		}
		add(text(r["source"]))
	}
	var walks []row
	for _, seed := range initial.Rows[:min(2, len(initial.Rows))] {
		start := text(seed["start"])
		if start == "" {
			return nil, errors.New("missing start")
		}
		params := row{"key": seed["source"], "cutoff": int64(cutoff)}
		type result struct {
			v call
			e error
		}
		branch := func(stmt string, args row) <-chan result {
			ch := make(chan result, 1)
			go func() { v, e := s.run(stmt, args); ch <- result{v, e} }()
			return ch
		}
		g, b, f := branch(ranked, request(start)), branch(earlier, params), branch(later, params)
		guide, back, forward := <-g, <-b, <-f
		if e := errors.Join(guide.e, back.e, forward.e); e != nil {
			return nil, e
		}
		hits := intersect(guide.v.Rows, back.v.Rows, forward.v.Rows)
		for _, key := range hits {
			add(key)
		}
		walks = append(walks, row{"seed": seed["source"], "guided": guide.v, "earlier": back.v, "later": forward.v, "both": hits})
	}
	var direct *call
	if os.Getenv("DIAL_DIRECT") == "1" {
		r, e := s.run(byKey, row{"terms": address.FindAllString(q, -1), "cutoff": int64(cutoff)})
		if e != nil {
			return nil, e
		}
		direct = &r
		for _, x := range r.Rows {
			add(text(x["source"]))
		}
	}
	final, e := s.run(evidence, row{"keys": keys, "cutoff": int64(cutoff)})
	if e != nil {
		return nil, e
	}
	for _, r := range final.Rows {
		k := text(r["source"])
		if !kept[k] || text(r["quote"]) == "" {
			return nil, errors.New("unexpected evidence")
		}
		delete(kept, k)
	}
	if len(kept) > 0 {
		return nil, fmt.Errorf("missing returned sources: %d", len(kept))
	}
	out := row{"question": q, "initial": initial, "walks": walks, "final": final, "coverage": "unknown", "clock": "report order only"}
	if direct != nil {
		out["direct"] = *direct
	}
	return &h.ActionResult{Success: true, Data: out}, nil
}

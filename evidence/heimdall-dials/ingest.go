package main

import (
	"encoding/json"
	"errors"
	"fmt"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"os"
	"regexp"
	"sort"
	"strings"
)

const insert = `CREATE (s:Speaker {name:$speaker})-[r:REPORTED {source:$key,seq:$seq}]->(m:Statement {key:$key,content:$text,seq:$seq,recorded:$recorded,embedding:$embedding,replyKey:$replyKey,reply:$reply})
RETURN m.key AS source`
const connect = `MATCH (a:Statement {key:$left}), (b:Statement {key:$right})
CREATE (a)-[:SHARES_TERM {terms:$terms}]->(b)
RETURN b.key AS target`
const chain = `MATCH ()-[a:REPORTED]->(m:Statement {key:$left})
MATCH ()-[b:REPORTED]->(n:Statement {key:$right})
CREATE EDGE(a)-[:NEXT_REPORT]->EDGE(b)
RETURN b.source AS target`

var word = regexp.MustCompile(`[\pL\pN]+`)

// Connect consecutive mentions. A shared term is provisional, never an identity.
func terms(value string) []string {
	set := map[string]bool{}
	for _, t := range word.FindAllString(strings.ToLower(value), -1) {
		if len([]rune(t)) < 4 {
			continue
		}
		switch t {
		case "that", "when", "what", "would", "could", "with", "have", "about", "from", "been", "were", "there", "this", "which", "some", "more", "they", "into", "your", "just", "like", "only", "them", "does", "want", "also", "know", "think", "really", "should", "will", "because", "help", "much", "considering", "looking", "wondering":
			continue
		}
		set[t] = true
	}
	out := []string{}
	for t := range set {
		out = append(out, t)
	}
	sort.Strings(out)
	return out
}

// The reader treats reply addresses as independently citable sources.
func registerSources(seen map[string]bool, key, replyKey string) error {
	if key == "" || seen[key] || replyKey == key || replyKey != "" && seen[replyKey] {
		return errors.New("ambiguous source address")
	}
	seen[key] = true
	if replyKey != "" {
		seen[replyKey] = true
	}
	return nil
}
func (p *dials) ingest(c h.ActionContext) (*h.ActionResult, error) {
	s, err := p.open(c, true)
	if err != nil {
		return nil, err
	}
	items, ok := c.Params["messages"].([]any)
	if !ok || len(items) == 0 || len(items) > 4096 {
		return nil, errors.New("expected a bounded stream")
	}
	prior := map[string]string{}
	seen := map[string]bool{}
	last := ""
	seq := -1
	var writes []row
	histories := map[string][]account{}
	for _, v := range items {
		msg, ok := v.(row)
		k := text(msg["key"])
		n, e := number(msg["seq"])
		if !ok || k == "" || seen[k] || e != nil || n < seq || text(msg["text"]) == "" {
			return nil, errors.New("invalid or out-of-order message")
		}
		replyKey := ""
		if os.Getenv("DIAL_VIEWS") == "1" {
			replyKey = text(msg["replyKey"])
		}
		if e := registerSources(seen, k, replyKey); e != nil {
			return nil, e
		}
		seq = n
	}
	exists, e := s.query("MATCH (n:Statement) RETURN n.key AS source LIMIT 1", nil)
	if e != nil {
		return nil, e
	}
	if len(exists) > 0 {
		return nil, errors.New("expected empty statement graph")
	}
	for start := 0; start < len(items); start += 16 {
		batch := items[start:min(start+16, len(items))]
		texts := make([]string, len(batch))
		for i, v := range batch {
			texts[i] = v.(row)["text"].(string)
		}
		vectors, e := embed(c.Context, texts)
		if e != nil {
			return nil, e
		}
		for i, v := range batch {
			d := v.(row)
			key := text(d["key"])
			n, _ := number(d["seq"])
			args := row{"key": key, "text": texts[i], "seq": int64(n), "speaker": text(d["speaker"]), "recorded": text(d["recorded"]), "embedding": vectors[i], "reply": text(d["reply"]), "replyKey": text(d["replyKey"])}
			out, e := s.query(insert, args)
			if e != nil || len(out) != 1 || out[0]["source"] != key {
				return nil, fmt.Errorf("insert %s: %v", key, e)
			}
			delete(args, "embedding")
			writes = append(writes, row{"kind": "insert", "params": args, "rows": out})
			if os.Getenv("DIAL_VIEWS") == "1" {
				a, e := fields(key, texts[i], text(d["replyKey"]), text(d["reply"]))
				if e != nil {
					return nil, e
				}
				b, e := json.Marshal(a)
				if e != nil {
					return nil, e
				}
				params := row{"key": key, "spans": string(b)}
				records, e := s.query(attach, params)
				if e != nil || len(records) != 1 || records[0]["source"] != key {
					return nil, fmt.Errorf("failed field write %s: %v", key, e)
				}
				writes = append(writes, row{"kind": "fields", "statement": attach, "params": params, "rows": records})
			}
			if os.Getenv("DIAL_PARSE_FILE") != "" {
				write, e := writeParse(s, key, texts[i])
				if e != nil {
					return nil, e
				}
				writes = append(writes, write)
			}
			if os.Getenv("DIAL_COMPETE") == "1" {
				if a, ok := identify(key, text(d["speaker"]), text(texts[i]), n); ok {
					a = resolve(a, histories[a.Slot])
					histories[a.Slot] = append(histories[a.Slot], a)
					write, err := storeAccount(s, a, classify(histories[a.Slot]).State)
					if err != nil {
						return nil, err
					}
					writes = append(writes, write)
				}
			}
			link := func(kind, stmt, left string, via []string) error {
				params := row{"left": left, "right": key}
				if via != nil {
					params["terms"] = via
				}
				rows, e := s.query(stmt, params)
				if e != nil || len(rows) != 1 || rows[0]["target"] != key {
					return fmt.Errorf("link %s %s to %s: %v %d", kind, left, key, e, len(rows))
				}
				writes = append(writes, row{"kind": kind, "params": params, "rows": rows})
				return nil
			}
			if last != "" && os.Getenv("DIAL_OMIT_CHAIN") != "1" {
				if e := link("chain", chain, last, nil); e != nil {
					return nil, e
				}
			}
			bySource := map[string][]string{}
			for _, t := range terms(texts[i]) {
				if prev := prior[t]; prev != "" {
					bySource[prev] = append(bySource[prev], t)
				}
				prior[t] = key
			}
			keys := []string{}
			for k := range bySource {
				keys = append(keys, k)
			}
			sort.Strings(keys)
			for _, k := range keys {
				if e := link("connect", connect, k, bySource[k]); e != nil {
					return nil, e
				}
			}
			last = key
		}
	}
	return &h.ActionResult{Success: true, Data: row{"writes": writes, "queries": row{"insert": insert, "chain": chain, "connect": connect}}}, nil
}

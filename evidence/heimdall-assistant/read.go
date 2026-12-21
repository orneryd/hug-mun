package main

import (
	"context"
	"errors"
	"regexp"
	"sort"
	"strings"
	"time"

	"github.com/orneryd/nornicdb/pkg/auth"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
)

type row = map[string]any
type readFn func(string, row) ([]row, error)

var token = regexp.MustCompile(`[\pL\pN_'-]+`)
var slot = regexp.MustCompile(`"([^"\n]+)"|\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b`)
var veto = regexp.MustCompile(`(?i)\b(do not|don't|never mind|no need|cancel|skip|hold off|delete|remove|edit|update the|change the|save|write|create|insert|link to|send|ignore|forget|stop|withdraw|disregard|store)\b`)
var returnVerb = regexp.MustCompile(`(?i)\bsend\s+back\b`)
var wholeRecord = regexp.MustCompile(`(?i)\b(entire|entirety|full|whole|complete|every|all|attributes|properties|fields|field by field|recall)\b`)
var recordNoun = regexp.MustCompile(`(?i)\b(attributes|properties|fields?|entry|record|object|node|property|key-value|recall)\b`)
var wantsSource = regexp.MustCompile(`(?i)\b(sources?|evidence|cite|citation|quotation|quote|proof|reports?|support[a-z]*|passages?|backs? up|how (do )?we know|where .+ come from|excerpt|original text)\b`)
var prior = regexp.MustCompile(`(?i)\b(it|its|that|this)\b`)

const lookup = "MATCH (a:Alias {term:$term})-[:DENOTES]->(e:Entity) RETURN e.key AS entity, e.title AS title LIMIT 2"
const timeline = "MATCH (e:Entity {key:$key})-[:START]->(f:Claim)-[:NEXT*0..8]->(c:Claim) RETURN c.key AS claim, c.since AS lo, c.until AS hi, c.state AS state ORDER BY lo, claim LIMIT 9"
const supporting = "MATCH (c:Claim {key:$claim})-[:SUPPORTED_BY]->(s:Evidence) RETURN s.key AS source, s.content AS quote LIMIT 2"
const guided = "CALL db.retrieve($request) YIELD node RETURN node.key AS claim"
const mentions = "MATCH (a:Alias)-[:DENOTES]->(e:Entity) WHERE a.term IN $terms RETURN a.term AS term, e.key AS entity LIMIT 2"
const anchor = "MATCH (e:Entity {key:$key})-[:MARKS]->(m:Marker {term:$term}) RETURN m.day AS day LIMIT 2"

var direct = map[string]string{
	"list":    "MATCH (e:Entity {kind:$term}) RETURN e.key AS entity ORDER BY entity LIMIT 65",
	"count":   "MATCH (e:Entity {kind:$term}) RETURN count(e) AS total",
	"related": "MATCH (e:Entity {key:$key})-[:RELATED]->(n:Entity) RETURN n.key AS entity ORDER BY entity LIMIT 65",
	"recall":  "MATCH (e:Entity {key:$key}) RETURN properties(e) AS properties LIMIT 2",
	"schema":  "CALL db.labels() YIELD label RETURN label ORDER BY label LIMIT 65",
}

func result(kind string, rows ...row) row { return row{"result": kind, "rows": rows} }
func (p *assistant) ask(c h.ActionContext) (*h.ActionResult, error) {
	r := p.model.Load()
	if r == nil || p.Status() != h.StatusRunning || c.Context == nil || c.Database == nil || c.DatabaseAccessMode == nil || c.ResolvedAccess == nil {
		return nil, errors.New("assistant requires an authorized caller")
	}
	if err := c.Err(); err != nil {
		return nil, err
	}
	name, err := c.Database.ResolveDatabase(c.Database.DefaultDatabaseName())
	if err != nil || name == "" {
		return nil, errors.New("database unavailable")
	}
	visible, readable := auth.ResolveDatabaseReadAccess(c.DatabaseAccessMode, c.ResolvedAccess, name)
	if !visible || !readable {
		return nil, errors.New("read denied")
	}
	q, _ := c.Params["question"].(string)
	subject, _ := c.Params["subject"].(string)
	if len(q) > 1024 || len(subject) > 256 || strings.TrimSpace(q) == "" {
		return nil, errors.New("invalid question")
	}
	ctx, cancel := context.WithTimeout(c.Context, 5*time.Second)
	defer cancel()
	data, err := answer(r, q, subject, time.Now().UTC().Format(time.DateOnly), func(stmt string, args row) ([]row, error) {
		return c.Database.Query(ctx, name, stmt, args)
	})
	if err != nil {
		return nil, errors.New("graph read failed")
	}
	return &h.ActionResult{Success: true, Message: data["result"].(string), Data: data}, nil
}

func answer(r *router, q, subject, today string, read readFn) (row, error) {
	var terms, dates []string
	masked := slot.ReplaceAllStringFunc(q, func(s string) string {
		if s[0] == '"' {
			terms = append(terms, s[1:len(s)-1])
			return "[term]"
		}
		dates = append(dates, s)
		return "[date]"
	})
	if strings.ContainsAny(masked, "\"\n\r") || len(dates) > 1 {
		return result("clarify"), nil
	}
	if veto.MatchString(returnVerb.ReplaceAllString(masked, "return")) {
		return result("blocked"), nil
	}
	op := r.choose(returnVerb.ReplaceAllString(masked, "return"))

	if len(terms) == 0 && op != "schema" && !blocked(op) {
		// A bounded, single glossary read for an unquoted reference.
		fields := token.FindAllStringIndex(q, -1)
		if len(fields) > 64 {
			return result("clarify"), nil
		}
		phrases := []any{}
		for i := range fields {
			for j := i + 1; j <= len(fields) && j <= i+6; j++ {
				phrases = append(phrases, q[fields[i][0]:fields[j-1][1]])
			}
		}
		refs, err := read(mentions, row{"terms": phrases})
		if err != nil {
			return nil, err
		}
		if len(refs) > 1 {
			return result("ambiguous"), nil
		}
		if len(refs) == 0 {
			if subject == "" || !prior.MatchString(q) {
				return result("unknown"), nil
			}
			terms = []string{subject}
		} else {
			term, _ := refs[0]["term"].(string)
			if term == "" || strings.Count(masked, term) != 1 {
				return result("clarify"), nil
			}
			terms = []string{term}
			masked = strings.Replace(masked, term, "[term]", 1)
			op = r.choose(returnVerb.ReplaceAllString(masked, "return"))
		}
	}
	if blocked(op) {
		return result("blocked"), nil
	}
	if op == "recall" && (!wholeRecord.MatchString(masked) || !recordNoun.MatchString(masked)) {
		return result("clarify"), nil
	}
	if op == "clarify" || op == "discover" || (op == "evidence" && !wantsSource.MatchString(masked)) {
		return result("clarify"), nil
	}
	if (op == "at") != (len(dates) == 1) {
		return result("clarify"), nil
	}
	n := 1
	if op == "schema" {
		n = 0
	} else if op == "before" || op == "after" {
		n = 2
	}
	if len(terms) != n {
		return result("clarify"), nil
	}
	params := row{}
	if n > 0 {
		params["term"] = terms[0]
	}
	if op != "schema" && op != "list" && op != "count" {
		var matches []row
		index := 0
		for i, t := range terms {
			refs, err := read(lookup, row{"term": t})
			if err != nil {
				return nil, err
			}
			if len(refs) > 0 {
				index = i
				matches = append(matches, refs...)
			}
		}
		if len(matches) == 0 {
			return result("unknown"), nil
		}
		if len(matches) > 1 {
			return result("ambiguous"), nil
		}
		key, _ := matches[0]["entity"].(string)
		if key == "" {
			return result("unverified"), nil
		}
		if op == "resolve" {
			return result(op, matches...), nil
		}
		params["key"] = key
		if n == 2 {
			a, err := read(anchor, row{"term": terms[1-index], "key": key})
			if err != nil {
				return nil, err
			}
			if len(a) > 1 {
				return result("ambiguous"), nil
			}
			if len(a) == 0 {
				return result("unknown"), nil
			}
			day, _ := a[0]["day"].(string)
			d, err := time.Parse(time.DateOnly, day)
			if err != nil {
				return result("unverified"), nil
			}
			delta := 1
			if op == "before" {
				delta = -1
			}
			today = d.AddDate(0, 0, delta).Format(time.DateOnly)
		}
	}
	if stmt := direct[op]; stmt != "" {
		rows, err := read(stmt, params)
		if err != nil {
			return nil, err
		}
		if len(rows) > 64 {
			return result("bound"), nil
		}
		if op == "recall" && len(rows) > 1 {
			return result("ambiguous"), nil
		}
		if len(rows) == 0 {
			return result("unknown"), nil
		}
		return result(op, rows...), nil
	}
	if len(dates) == 1 {
		today = dates[0]
		if _, err := time.Parse(time.DateOnly, today); err != nil {
			return result("clarify"), nil
		}
	}
	return temporal(op, params["key"].(string), today, read)
}
func blocked(op string) bool { return op == "store" || op == "link" || op == "tasks" || op == "skip" }
func temporal(op, key, day string, read readFn) (row, error) {
	rows, err := read(timeline, row{"key": key})
	if err != nil {
		return nil, err
	}
	if len(rows) >= 9 {
		return result("bound"), nil
	}
	if len(rows) == 0 {
		return result("unknown"), nil
	}
	live := map[string]row{}
	var ids []string
	seen := map[string]bool{}
	for _, v := range rows {
		id, _ := v["claim"].(string)
		lo, _ := v["lo"].(string)
		hi, _ := v["hi"].(string)
		_, lerr := time.Parse(time.DateOnly, lo)
		_, herr := time.Parse(time.DateOnly, hi)
		if id == "" || seen[id] || lo >= hi || lerr != nil || herr != nil || v["state"] == nil {
			return result("unverified"), nil
		}
		seen[id] = true
		if lo <= day && day < hi {
			live[id] = v
			ids = append(ids, id)
		}
	}
	if op == "history" {
		return result("history", rows...), nil
	}
	if op != "now" && op != "before" && op != "after" && op != "at" && op != "evidence" {
		return result("clarify"), nil
	}
	req := row{"query": "observation", "types": []any{"Claim"}, "limit": 16, "minRRFScore": 0.0, "guided": row{"startId": key, "type": "TRACK", "maxDepth": 2, "width": 16, "pool": 64, "asOf": day}}
	path, err := read(guided, row{"request": req})
	if err != nil {
		return nil, err
	}
	if len(path) != len(live) {
		return result("disagreement"), nil
	}
	found := map[string]bool{}
	for _, v := range path {
		k, _ := v["claim"].(string)
		if live[k] == nil || found[k] {
			return result("disagreement"), nil
		}
		found[k] = true
	}
	if len(ids) == 0 {
		return result("unknown"), nil
	}
	if len(ids) > 1 {
		sort.Strings(ids)
		return row{"result": "conflict", "claims": ids}, nil
	}
	id := ids[0]
	sources, err := read(supporting, row{"claim": id})
	if err != nil {
		return nil, err
	}
	if len(sources) != 1 {
		return result("unverified"), nil
	}
	source, _ := sources[0]["source"].(string)
	quote, _ := sources[0]["quote"].(string)
	if source == "" || quote == "" {
		return result("unverified"), nil
	}
	value := live[id]["state"]
	kind := "status"
	if op == "evidence" {
		kind = "evidence"
		value = quote
	}
	return result(kind, row{"entity": key, "day": day, "claim": id, "source": source, "value": value}), nil
}

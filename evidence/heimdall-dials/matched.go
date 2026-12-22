package main

import (
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"reflect"

	h "github.com/orneryd/nornicdb/pkg/heimdall"
)

// Read only the question and retrieval projections, never the older answer.
// They select keys and check equivalence. Luna receives fresh database rows.
func priorRows(folder, q, scope string) ([]row, error) {
	files, e := filepath.Glob(filepath.Join(folder, "*-recheck-both.json"))
	if e != nil {
		return nil, e
	}
	var wanted []row
	for _, path := range files {
		var d struct {
			Question string
			Input    []row
			Extra    struct{ Input []row }
		}
		b, e := os.ReadFile(path)
		if e != nil {
			return nil, e
		}
		if e = json.Unmarshal(b, &d); e != nil {
			return nil, e
		}
		if d.Question != q {
			continue
		}
		if wanted != nil {
			return nil, errors.New("duplicate question")
		}
		wanted, e = extend(scopedRows(d.Input, scope), scopedRows(d.Extra.Input, scope))
		if e != nil {
			return nil, e
		}
	}
	if len(wanted) == 0 {
		return nil, errors.New("missing prior inputs")
	}
	return wanted, nil
}

func align(prior, live []row) ([]row, error) {
	byID := map[string]row{}
	for _, r := range live {
		byID[text(r["source"])] = r
	}
	if len(byID) != len(live) || len(prior) != len(live) {
		return nil, errors.New("different counts")
	}
	ordered := make([]row, 0, len(prior))
	for _, r := range prior {
		k := text(r["source"])
		if byID[k] == nil {
			return nil, errors.New("absent row")
		}
		ordered = append(ordered, byID[k])
		delete(byID, k)
	}
	// Normalize structured Go fields to the JSON representation of the capture.
	b, e := json.Marshal(ordered)
	if e != nil {
		return nil, e
	}
	var decoded []row
	if json.Unmarshal(b, &decoded) != nil || !reflect.DeepEqual(prior, decoded) {
		return nil, errors.New("different evidence")
	}
	return ordered, nil
}

type matchedResult struct {
	trace   row
	attempt attempt
}

func (p *dials) matched(c h.ActionContext, q, folder, scope string, cutoff any, initial, expanded []row, first, final attempt) (matchedResult, error) {
	var result matchedResult
	prior, e := priorRows(folder, q, scope)
	if e != nil {
		return result, e
	}
	keys := []string{}
	for _, r := range prior {
		keys = append(keys, text(r["source"]))
	}
	s, e := p.open(c, false)
	if e != nil {
		return result, e
	}
	reopen := func() ([]row, error) {
		read, e := s.run(evidence, row{"keys": keys, "cutoff": cutoff})
		if e != nil {
			return nil, e
		}
		out := row{"final": read}
		if e = p.project(c, out, "both"); e != nil {
			return nil, e
		}
		return align(prior, out["input"].([]row))
	}
	live, e := reopen()
	if e != nil {
		return result, e
	}
	reuse := "separate"
	switch {
	case reflect.DeepEqual(live, expanded):
		result.attempt = final
		reuse = "final"
	case reflect.DeepEqual(live, initial):
		result.attempt = first
		reuse = "first"
	default:
		result.attempt, e = askLuna(c, q, live)
		if e != nil {
			return result, e
		}
	}
	current, e := reopen()
	if e != nil {
		return result, e
	}
	d, why := decision(result.attempt, scope, live, q)
	after, again := decision(result.attempt, scope, current, q)
	if again != why || !reflect.DeepEqual(d, after) || !reflect.DeepEqual(live, current) {
		return result, errors.New("unstable paired read")
	}
	result.trace = summary(result.attempt, d, why)
	result.trace["reuse"] = reuse
	result.trace["before"] = live
	result.trace["after"] = current
	if why == "conflict" || why == "supported" {
		result.trace["claims"] = d.Claims
	}
	return result, nil
}

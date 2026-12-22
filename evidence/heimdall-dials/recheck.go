package main

import (
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"reflect"

	h "github.com/orneryd/nornicdb/pkg/heimdall"
)

type attempt struct {
	Body  string `json:"body"`
	Usage row    `json:"usage"`
}

func askLuna(c h.ActionContext, q string, rows []row) (attempt, error) {
	body, e := json.Marshal(row{"question": q, "reports": rows})
	if e != nil {
		return attempt{}, e
	}
	answer, usage, e := request(c.Context, []row{{"role": "user", "content": string(body)}}, verifyPrompt)
	return attempt{answer, usage}, e
}
func decision(a attempt, scope string, rows []row, q string) (proposal, string) {
	return inspectPolicy(a.Body, text(a.Usage["status"]), scope, rows, q, os.Getenv("DIAL_REVISED") == "1")
}
func summary(a attempt, d proposal, reason string) row {
	return row{"usage": a.Usage, "decision": reason, "claimHash": digest(d.Claims)}
}

// Return the target report without neighboring witnesses in a single-report
// question. The surrounding retrieval path stays available for measurement.
func scopedRows(rows []row, id string) []row {
	if id == "" {
		return rows
	}
	for _, r := range rows {
		if text(r["source"]) == id {
			return []row{r}
		}
	}
	return nil
}
func (p *dials) extraEvidence(c h.ActionContext, base row, scope, query string) (row, error) {
	if scope != "" {
		s, e := p.open(c, false)
		if e != nil {
			return nil, e
		}
		params := row{"keys": []string{scope}, "cutoff": base["final"].(call).Params["cutoff"]}
		fresh, e := s.run(evidence, params)
		if e != nil {
			return nil, e
		}
		out := row{"final": fresh}
		return out, p.project(c, out, "both")
	}
	cutoff := c.Params["cutoff"]
	c.Params = row{"question": query, "cutoff": cutoff}
	result, e := h.ExecuteAction("heimdall_dials_search", c)
	if e != nil {
		return nil, e
	}
	if !result.Success {
		return nil, errors.New("extra search failed")
	}
	return result.Data, p.project(c, result.Data, "both")
}

func unchanged(want, now []row) bool {
	if len(want) != len(now) {
		return false
	}
	seen := map[string]string{}
	for _, r := range want {
		seen[text(r["source"])] = digest(r)
	}
	for _, r := range now {
		k := text(r["source"])
		if seen[k] != digest(r) {
			return false
		}
		delete(seen, k)
	}
	return len(seen) == 0
}

// This experiment owns a private per-attempt log. The public result carries
// no model-generated prose unless it passed all release checks.
func (p *dials) recheck(c h.ActionContext, q string, out row) (row, error) {
	dir := os.Getenv("DIAL_RECHECK_LOG")
	if dir == "" || os.Getenv("DIAL_DIRECT") != "1" || os.Getenv("DIAL_CLAUSES") != "1" {
		return nil, errors.New("missing research configuration")
	}
	scope := target(q)
	initial := scopedRows(out["input"].([]row), scope)
	if len(initial) == 0 {
		return nil, errors.New("missing initial scope")
	}
	if _, e := sources(initial); e != nil {
		return nil, e
	}
	compete := os.Getenv("DIAL_COMPETE") == "1"
	if dir := os.Getenv("DIAL_ACCOUNT_REPEAT"); compete && dir != "" {
		return p.repeatAccounts(c, q, out, dir)
	}
	first, e := askLuna(c, q, initial)
	if e != nil {
		return nil, e
	}
	start, why := decision(first, scope, initial, q)
	trigger, phrase := cue(q, start, why, initial)
	expanded := initial
	control, final := first, first
	order := "none"
	if trigger != "" {
		extra, e := p.extraEvidence(c, out, scope, phrase)
		if e != nil {
			return nil, e
		}
		expanded, e = extend(initial, scopedRows(extra["input"].([]row), scope))
		if e != nil {
			return nil, e
		}
		// The generated search text is private, as are unverified drafts.
		redactQuery(extra)
		out["extra"] = extra
	}
	if compete {
		return p.compareAccounts(c, q, out, first, initial, expanded, trigger)
	}
	if trigger != "" {
		if len(expanded) == len(initial) {
			order = "shared"
			control, e = askLuna(c, q, initial)
			final = control
		} else if sha256.Sum256([]byte(q))[0]%2 == 0 {
			order = "control-first"
			control, e = askLuna(c, q, initial)
			if e == nil {
				final, e = askLuna(c, q, expanded)
			}
		} else {
			order = "expanded-first"
			final, e = askLuna(c, q, expanded)
			if e == nil {
				control, e = askLuna(c, q, initial)
			}
		}
		if e != nil {
			return nil, e
		}
	}
	retry, retryWhy := decision(control, scope, initial, q)
	candidate, finalWhy := decision(final, scope, expanded, q)
	// Every potentially released reference must still resolve in an authorized
	// read after generation. Recheck all delivered evidence including roles,
	// recorded time, linked reply and structured fields.
	keys := make([]string, len(expanded))
	for i, r := range expanded {
		keys[i] = text(r["source"])
	}
	s, e := p.open(c, false)
	if e != nil {
		return nil, e
	}
	fresh, e := s.run(evidence, row{"keys": keys, "cutoff": out["final"].(call).Params["cutoff"]})
	if e != nil {
		return nil, e
	}
	current := row{"final": fresh}
	if e = p.project(c, current, "both"); e != nil {
		return nil, e
	}
	now := current["input"].([]row)
	stable := unchanged(expanded, now)
	again, reason := decision(final, scope, now, q)
	out["release"] = "withheld"
	if stable && reason == finalWhy && reflect.DeepEqual(candidate, again) && (reason == "supported" || reason == "conflict") {
		out["release"] = reason
		out["claims"] = candidate.Claims
	} else if !stable {
		out["release"] = "changed"
	} else if finalWhy == "unknown" {
		out["release"] = "unknown"
	}
	out["fresh"] = current
	out["initialDraft"] = summary(first, start, why)
	out["retry"] = summary(control, retry, retryWhy)
	out["lastDraft"] = summary(final, candidate, finalWhy)
	out["trigger"], out["order"], out["added"] = trigger, order, len(expanded)-len(initial)
	out["scope"] = scope
	out["revised"] = os.Getenv("DIAL_REVISED") == "1"
	log := row{"initial": first, "retry": control, "final": final, "phrase": phrase}
	if folder := os.Getenv("DIAL_MATCHED"); folder != "" {
		if os.Getenv("DIAL_REASONING") != "medium" {
			return nil, errors.New("missing reasoning setting")
		}
		paired, e := p.matched(c, q, folder, scope, out["final"].(call).Params["cutoff"], initial, expanded, first, final)
		if e != nil {
			return nil, e
		}
		log["matched"] = paired.attempt
		out["matched"] = paired.trace
	}
	b, e := json.Marshal(log)
	if e != nil {
		return nil, e
	}
	key := fmt.Sprintf("%x", sha256.Sum256(b))

	if e = os.WriteFile(filepath.Join(dir, key+".json"), b, 0600); e != nil {
		return nil, e
	}
	out["logHash"] = key
	return out, nil
}
func extraWalks(out row) []row { walks, _ := out["walks"].([]row); return walks }
func redactQuery(extra row) {
	delete(extra, "question")
	for _, w := range extraWalks(extra) {
		delete(w["guided"].(call).Params["request"].(row), "query")
	}
	if v, ok := extra["initial"].(call); ok {
		delete(v.Params["request"].(row), "query")
	}
	if v, ok := extra["direct"].(*call); ok && v != nil {
		delete(v.Params, "terms")
	}
}

package main

import (
	"encoding/json"
	"errors"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"os"
	"path/filepath"
	"reflect"
	"sort"
	"strings"
)

// Rebuild each matching slot from its authorized source rows and check the
// persisted decisions. Completeness is relative to the visible index.
func checkAccounts(stored, rows []row, receipts bool) ([]contest, error) {
	invalid := errors.New("inconsistent account projection")
	byID := map[string]row{}
	for _, r := range stored {
		id := text(r["source"])
		if id == "" || byID[id] != nil {
			return nil, invalid
		}
		byID[id] = r
	}
	groups := map[string][]account{}
	for _, r := range rows {
		a, ok := accountOf(r)
		if !ok {
			return nil, invalid
		}
		a = resolve(a, groups[a.Slot])
		b := byID[a.ID]
		var v account
		if json.Unmarshal([]byte(text(b["detail"])), &v) != nil || v != a || b["slot"] != a.Slot || b["replaces"] != a.Replaces {
			return nil, invalid
		}
		delete(byID, a.ID)
		groups[a.Slot] = append(groups[a.Slot], a)
		if receipts && b["assessment"] != classify(groups[a.Slot]).State {
			return nil, invalid
		}
	}
	if len(byID) != 0 {
		return nil, invalid
	}
	var slots []string
	for k := range groups {
		slots = append(slots, k)
	}
	sort.Strings(slots)
	var out []contest
	for _, k := range slots {
		if x := classify(groups[k]); x.State != "" {
			out = append(out, x)
		}
	}
	return out, nil
}

func (p *dials) related(c h.ActionContext, s session, cutoff any, q string, base []row) ([]row, []contest, row, error) {
	slots := requestedSlots(q, base)
	if len(slots) == 0 {
		return base, nil, nil, nil
	}
	index, e := s.run(readAccounts, row{"slots": slots, "cutoff": cutoff})
	if e != nil {
		return nil, nil, nil, e
	}
	ids := []string{}
	seen := map[string]bool{}
	for _, r := range index.Rows {
		k := text(r["source"])
		ids = append(ids, k)
		seen[k] = true
	}
	for _, r := range base {
		if a, ok := accountOf(r); ok {
			for _, slot := range slots {
				if slot == a.Slot && !seen[a.ID] {
					return nil, nil, nil, errors.New("missing account for delivered source")
				}
			}
		}
	}
	raw, e := s.run(evidence, row{"keys": ids, "cutoff": cutoff})
	if e != nil {
		return nil, nil, nil, e
	}
	trace := row{"index": index, "final": raw}
	if e = p.project(c, trace, "both"); e != nil {
		return nil, nil, nil, e
	}
	more := trace["input"].([]row)
	links, e := checkAccounts(index.Rows, more, true)
	if e != nil {
		return nil, nil, nil, e
	}
	union, e := extend(base, more)
	return union, links, trace, e
}

func annotate(rows []row, links []contest) []row {
	if len(links) == 0 {
		return rows
	}
	out := append([]row{}, rows...)
	first := row{}
	for k, v := range out[0] {
		first[k] = v
	}
	first["comparisonAcrossReports"] = links
	out[0] = first
	return out
}

func citedValue(d proposal, a account) bool {
	for _, cl := range d.Claims {
		for _, ref := range cl.Refs {
			if ref.ID != a.ID {
				continue
			}
			if a.Role == "possible vehicle" {
				for _, v := range colorWord.FindAllString(ref.Quote, -1) {
					if strings.EqualFold(v, a.Value) {
						return true
					}
				}
			} else {
				for _, v := range clockWord.FindAllString(ref.Quote, -1) {
					if v == a.Value {
						return true
					}
				}
			}
		}
	}
	return false
}
func guarded(d proposal, why string, links []contest) string {
	if why != "supported" && why != "conflict" {
		return why
	}
	for _, g := range links {
		if g.State == "explicit correction" {
			if why != "supported" {
				return "stale conflict"
			}
		} else if why != "conflict" {
			return "unresolved"
		}
		for _, a := range activeAccounts(g.Accounts) {
			if !citedValue(d, a) {
				return "missing alternative"
			}
		}
	}
	return why
}
func released(why string) string {
	switch why {
	case "unknown", "supported", "conflict":
		return why
	}
	return "withheld"
}

// Share follow-up discovery and freeze row membership before comparing the two
// readers. Reuse identical requests and keep unverified drafts off the wire.
func (p *dials) compareAccounts(c h.ActionContext, q string, out row, first attempt, initial, expanded []row, trigger string) (row, error) {
	if os.Getenv("DIAL_REASONING") != "medium" || os.Getenv("DIAL_REVISED") != "1" {
		return nil, errors.New("requires revised medium reader")
	}
	s, e := p.open(c, false)
	if e != nil {
		return nil, e
	}
	scope := target(q)
	cutoff := out["final"].(call).Params["cutoff"]
	rows, links, trace, e := p.related(c, s, cutoff, q, expanded)
	if e != nil {
		return nil, e
	}
	plain, marked := first, first
	repeat := first.Usage == nil
	if repeat {
		if len(links) == 0 || len(rows) != len(initial) {
			return nil, errors.New("expected identical exposed rows")
		}
		marked, e = askLuna(c, q, annotate(rows, links))
		if e == nil {
			plain, e = askLuna(c, q, rows)
		}
		first = plain
	} else {
		if len(rows) != len(initial) {
			plain, e = askLuna(c, q, rows)
		}
		marked = plain
		if e == nil && len(links) > 0 {
			marked, e = askLuna(c, q, annotate(rows, links))
		}
	}
	if e != nil {
		return nil, e
	}
	keys := []string{}
	for _, r := range rows {
		keys = append(keys, text(r["source"]))
	}
	fresh, e := s.run(evidence, row{"keys": keys, "cutoff": cutoff})
	if e != nil {
		return nil, e
	}
	current := row{"final": fresh}
	if e = p.project(c, current, "both"); e != nil {
		return nil, e
	}
	now := current["input"].([]row)
	_, checked, again, e := p.related(c, s, cutoff, q, expanded)
	if e != nil {
		return nil, e
	}
	if !unchanged(rows, now) || !reflect.DeepEqual(links, checked) || digest(trace) != digest(again) {
		return nil, errors.New("changed during generation")
	}
	a, why := decision(plain, scope, now, q)
	b, reason := decision(marked, scope, now, q)
	rule := guarded(b, reason, checked)
	out["competition"] = links
	out["related"] = trace
	out["reopened"] = again
	out["fresh"] = current
	out["trigger"] = trigger
	out["added"] = len(expanded) - len(initial)
	out["linked"] = len(rows) - len(expanded)
	out["baseline"] = summary(plain, a, why)
	out["marked"] = summary(marked, b, reason)
	out["plainGuard"] = guarded(a, why, checked)
	out["guard"] = rule
	out["release"] = released(rule)
	if rule == "supported" || rule == "conflict" {
		out["claims"] = b.Claims
	}
	log := map[string]attempt{"first": first}
	if len(rows) != len(initial) {
		log["plain"] = plain
	}
	if len(links) > 0 {
		log["marked"] = marked
	}
	data, e := json.Marshal(log)
	if e != nil {
		return nil, e
	}
	key := digest(log)
	if e = os.WriteFile(filepath.Join(os.Getenv("DIAL_RECHECK_LOG"), key+".json"), data, 0600); e != nil {
		return nil, e
	}
	out["logHash"] = key
	return out, nil
}

// Reopen the same evidence in the same order. Only the study operator can
// set the private capture directory. No previous answer enters either call.
func (p *dials) repeatAccounts(c h.ActionContext, q string, out row, folder string) (row, error) {
	prior, e := priorRows(folder, q, target(q))
	if e != nil {
		return nil, e
	}
	s, e := p.open(c, false)
	if e != nil {
		return nil, e
	}
	keys := []string{}
	for _, r := range prior {
		keys = append(keys, text(r["source"]))
	}
	raw, e := s.run(evidence, row{"keys": keys, "cutoff": out["final"].(call).Params["cutoff"]})
	if e != nil {
		return nil, e
	}
	fresh := row{"final": raw}
	if e = p.project(c, fresh, "both"); e != nil {
		return nil, e
	}
	aligned, e := align(prior, fresh["input"].([]row))
	if e != nil {
		return nil, e
	}
	out["matchedRead"] = fresh
	out["orderDigest"] = digest(aligned)
	return p.compareAccounts(c, q, out, attempt{}, aligned, aligned, "reverse")
}
